# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Exports a node tree as a static, embeddable artifact: a manifest.json
describing the tree (with raw, unevaluated operation expressions, so a
viewer can animate $t client-side) plus the STL meshes of every rigid
node, deduplicated. This is the data layer of the export widget; the
serialization mirrors what the published build snapshot serves to
the live web app, but frozen on disk with no server.

Those unevaluated expressions are guaranteed here rather than assumed
of the caller: export clears any keyframe on the node first. The
serializer cannot do it -- an operation records whatever value render()
already computed, so a keyframed tree has no symbolic form left to
recover -- and the serializer must not do it, because the web-snapshot
producer keyframes deliberately and bakes its one instant through
machinome.math, the ADR-022 source of truth."""

import json
import logging
import os
import shutil
import subprocess
import tempfile

from machinome._artifact import ArtifactChanged
from machinome.manifest import project_root
from . import one_layer
from .serializer import (
    DOCUMENT_FORMAT, DOCUMENT_VERSION, compiled_clocked, compiled_controls,
    compiled_program, document_body, layer_table,
    drivers_table, instructions_table, serialize_node, symbolic_document,
)
from .app import (AppRefused, bundle, bundler, checked_entry, declared_app,
                  widgetless_refusal)
from .builder import get_build_dir, project_build_lock
from .pieces import PieceInventory
from machinome import viewer as viewers


logger = logging.getLogger('core.export')

MANIFEST_FORMAT = DOCUMENT_FORMAT
# The version a manifest without flexible content declares. A manifest
# carrying a flexible part needs the shape only a later version knows, so
# what each export declares is read off the tree it just serialized.
MANIFEST_VERSION = DOCUMENT_VERSION

class WidgetBundleMissing(Exception):
    """The viewer whose files an export embeds is not installed, or carries
    no usable bundle; the message is its refusal and the way around it."""

    def __init__(self, refusal):
        refusal = str(refusal).rstrip()
        if not refusal.endswith('.'):
            refusal += '.'
        super().__init__(
            f'{refusal} Or pass --no-widget to export only the manifest and '
            'models.'
        )


def embedder(name=None):
    """The viewer whose files an export embeds, `name` or the default of
    embedding, asked through the seam and its report answered: an absent
    viewer or one without a usable bundle is `WidgetBundleMissing`; an
    unknown name, a viewer that does not embed or one of another contract
    is the seam's own refusal."""
    try:
        provider = viewers.require(name or viewers.DEFAULTS['embed'],
                                   'embed', 'machinome export')
    except ImportError as error:
        raise WidgetBundleMissing(error) from None
    try:
        provider.describe()
    except (OSError, RuntimeError) as error:
        # No bundle built, or a stale one the viewer cannot rebuild: the
        # viewer's own words.
        raise WidgetBundleMissing(error) from None
    return provider


class ExportAppRefused(Exception):
    """The exported root's app cannot be carried: it cannot be bundled,
    or the export carries no widget. The message is the sentence; nothing
    is written (OpenSpec change `declare-a-models-app`)."""


class ExportLayerRefused(Exception):
    """The layer asked for cannot be exported: the model declares none, it
    does not declare that key, or the layer holds no part. The message is
    the sentence; nothing is written (OpenSpec change `export-one-layer`)."""


class _PendingPiece:
    """What a rigid entry's `piece` holds in a one-layer export until the
    cut is made: a part that is dropped is never registered, so it is not
    counted, not read and not pinned."""

    def __init__(self, node, model):
        self.node = node
        self.model = model


class ExportModelPathError(Exception):
    """A rigid artifact is outside the build directory that owns it."""

    def __init__(self, artifact, build_dir):
        super().__init__(
            f'Cannot export model artifact {artifact}: its canonical path is '
            f'outside build directory {build_dir}'
        )


def _copy_artifact(source, target):
    """Copy one artifact into the export atomically.

    A marking is deliberately not a registered piece, so
    `PieceInventory.copy_artifact` -- which serves only paths it
    registered (`core/pieces.py:273-276`) -- is not the copier for it.
    The write is still atomic, for the reason every other artifact write
    is: a reader must never find a half-copied mesh.
    """
    directory = os.path.dirname(target) or '.'
    os.makedirs(directory, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        prefix=f'.{os.path.basename(target)}.', suffix='.tmp', dir=directory)
    os.close(descriptor)
    try:
        shutil.copyfile(source, temporary)
        os.replace(temporary, target)
    except Exception:
        if os.path.exists(temporary):
            os.remove(temporary)
        raise


def export_node(node, output_dir, fps=30, frames=360, widget=True,
                viewer=None, layer=None):
    """Builds all STLs for `node`, then writes into `output_dir`:

    - manifest.json: the serialized node tree plus animation parameters
    - models/: one STL per distinct rigid artifact, keyed by its path
      relative to the build dir (so same-named scripts in different
      directories never collide, and identical instances deduplicate)
    - unless widget=False: index.html plus the machinome-viewer.js bundle,
      making the directory a self-contained, embeddable viewer, the files
      the viewer named `viewer` (by default the web viewer) embeds, asked
      through the seam `machinome.viewer` before anything is written

    The manifest always carries symbolic $t operations, and symbolic
    named-driver operations beside them. Preserving both is this
    producer's guarantee, not the caller's obligation: `node` is
    returned to symbolic animation time before it is serialized, and
    every declared driver in its tree is bound to its qualified token
    for the duration of the walk, so a host that keyframed or stepped
    it -- to read a mesh, run a test, or render one instant -- still
    publishes the animated document rather than the constants that
    keyframe or snapshot computed.

    `node` is left in symbolic time afterwards; a previously set
    keyframe is NOT restored, because an assembly's children can be
    recreated objects on each render, so the only safe restore would
    flatten a non-uniform nested keyframe. A caller wanting a numeric
    pose back applies set_keyframe again. Driver bindings ARE restored,
    because there is nothing to flatten: the symbolic mode binds every
    declared driver of the tree by qualified id and puts back exactly
    the per-instance snapshot each node held. A static PRESENTATION of an
    export needs no frozen document: the widget's ?t= and ?autoplay=0
    options render any instant of an animated one.

    The manifest also records the revision it was made from, as
    `source: {revision, dirty}`, when the project root is inside a Git
    work tree with a commit checked out; see `_source_record`. It is
    taken here, before the build, so the export's own artifacts cannot
    mark it dirty.

    When the root declares an app, the viewer that bundles (chosen with
    the embedding one) bundles it after the build into a directory of its
    own, and its files are copied beside `manifest.json`, which names them
    as `app`. An app that cannot be bundled is `ExportAppRefused`, and so
    is a widget-less export of such a root, before anything is built;
    either way no output directory is created or modified.

    `layer`, the key of a layer the model declares, exports the parts on
    that layer only: the tree is cut on the serialized whole tree (see
    `one_layer`), every driver, state, instruction, program and clocked
    object of the whole model is kept, the controls follow the cut tree, the
    models and pieces of the parts dropped are never registered, pinned or
    copied, and the document carries a top-level `layer`. A key the model
    does not declare, a model that declares no layer and a layer holding no
    part are `ExportLayerRefused`, checked once the model is built, and
    nothing is written. A whole export is unchanged in every byte.

    Returns the manifest dict."""
    refusal = None if widget else widgetless_refusal(node)
    if refusal is not None:
        raise ExportAppRefused(refusal)
    provider = embedder(viewer) if widget else None
    app = None
    if widget and declared_app(node) is not None:
        try:
            entry, project = checked_entry(node)
            app = (bundler(node, 'machinome export', viewer, node.src),
                   entry, project)
        except AppRefused as refused:
            raise ExportAppRefused(str(refused)) from None
    node.clear_keyframe()
    source = _source_record(project_root(node.src))

    with project_build_lock():
        node.build_stls()

    staging = None
    record = None
    if app is not None:
        # Bundled before the output exists, so a refusal writes nothing.
        staging = tempfile.mkdtemp(prefix='machinome-export-app-')
        try:
            record, _inputs = bundle(node, app[0], app[1], app[2], staging)
        except AppRefused as refused:
            shutil.rmtree(staging, ignore_errors=True)
            raise ExportAppRefused(str(refused)) from None
    try:
        manifest = _write_export(node, output_dir, fps, frames, viewer,
                                 source, record, staging, layer)
    finally:
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)

    if widget:
        _copy_widget(provider, output_dir)

    return manifest


def _write_export(node, output_dir, fps, frames, viewer, source, app,
                  staging, layer=None):
    """The manifest and the models of `export_node`, and the app's files
    bundled into `staging` when `app` names them. With `layer`, the
    document of that one layer: see `_cut_one_layer`."""
    # An external atomic writer is not required to take the project lock.
    # Retry a changed path from a wholly fresh inventory so copied bytes and
    # facts can never come from different artifact identities.
    for attempt in range(3):
        try:
            with PieceInventory() as inventory:
                # Maps each rigid node's stl_file to its manifest-relative path
                models = {}
                # Each marking artifact the manifest names, and where it
                # is copied to: beneath `models/`, under the same
                # portability rules and the same containment guard as a
                # model, so the export stays self-contained.
                markings = {}
                # Compiled BEFORE the symbolic walk, off the NUMERIC rest
                # render, and `(None, None)` under any root but a running
                # one -- so a model that declares no running time loads
                # none of the simulation compiler.
                program, initial = compiled_program(node)
                # And the CLOCKED machine beside it, `(None, None)`
                # under any root but a clocked one -- so a model that
                # declares no `State` loads none of the clocked
                # compiler (OpenSpec change
                # ``publish-the-clocked-machine``, design section 15).
                clocked, bank = compiled_clocked(node)
                with symbolic_document(node) as (declarations, instructions):
                    root = serialize_node(
                        node,
                        lambda rigid_node: models.setdefault(
                            rigid_node.stl_file, _model_path(rigid_node),
                        ),
                        inventory.register if layer is None
                        else _PendingPiece,
                        graph_values=True,
                        marking_path=lambda rigid_node, artifact:
                            markings.setdefault(
                                artifact,
                                _artifact_model_path(artifact, rigid_node),
                            ),
                    )
                    drivers = drivers_table(declarations)
                    events = instructions_table(
                        instructions,
                        version_five_or_above=(program is not None
                                               or clocked is not None))

                controls = compiled_controls(
                    program, initial if program is not None else bank,
                    clocked)
                if layer is not None:
                    root, controls = _cut_one_layer(
                        node, root, controls, layer, inventory, models,
                        markings)
                manifest = document_body(
                    node, root, drivers, events, program,
                    initial if program is not None else bank, fps, frames,
                    controls=controls, clocked=clocked, app=app)
                if layer is not None:
                    # Producer-owned, as `source` is: `document_body` does
                    # not write it, so `viewer.json` never carries it.
                    manifest['layer'] = layer
                manifest['root'] = root
                manifest['pieces'] = inventory.pieces()
                if source is not None:
                    # Last, and absent outside a repository, so a
                    # document without it is byte-identical to one
                    # published before the record existed.
                    manifest['source'] = source
                _warn_unreadable(manifest['version'],
                                 viewer or viewers.DEFAULTS['embed'])

                os.makedirs(output_dir, exist_ok=True)
                for stl_file, model_path in models.items():
                    target = os.path.join(output_dir, model_path)
                    inventory.copy_artifact(stl_file, target)
                    logger.info(f'{stl_file} -> {target}')
                for artifact, marking_path in markings.items():
                    target = os.path.join(output_dir, marking_path)
                    _copy_artifact(artifact, target)
                    logger.info(f'{artifact} -> {target}')
                for key in ('script', 'stylesheet'):
                    if app is not None and key in app:
                        bundled = os.path.join(staging, app[key])
                        target = os.path.join(output_dir, app[key])
                        _copy_artifact(bundled, target)
                        logger.info(f'{bundled} -> {target}')

                inventory.validate()
                manifest_path = os.path.join(output_dir, 'manifest.json')
                with open(manifest_path, 'w') as fh:
                    json.dump(manifest, fh, indent=2)
                logger.info(f'{manifest_path} written')
            break
        except ArtifactChanged:
            if attempt == 2:
                raise
    return manifest


def _cut_one_layer(node, root, controls, layer, inventory, models, markings):
    """The serialized tree `root` and the `controls` table cut to the layer
    `layer`, with the pieces of the kept parts registered, and `models` and
    `markings` restricted to the files a kept entry names.

    The key is checked against the WHOLE tree's layers, before anything is
    cut, so a model with two layers of one key is refused as its whole
    export is, though the parts that declare them are dropped here.
    """
    model = type(node).__name__
    table = layer_table(root)
    if not table:
        raise ExportLayerRefused(
            f'{model} declares no layer, so it has no layer {layer!r} to '
            'export')
    declared = {entry['key']: entry['label'] for entry in table}
    if layer not in declared:
        raise ExportLayerRefused(
            f'{model} declares no layer {layer!r}; it declares the layers '
            + ', '.join(declared))
    if not one_layer.kept_parts(root, layer):
        raise ExportLayerRefused(
            f'the layer {layer!r} ({declared[layer]}) of {model} holds no '
            'part, so its export would hold nothing')
    joints = one_layer.joint_groups(root, layer, controls)
    cut, paths = one_layer.cut_tree(root, layer, declared[layer], joints)

    kept_models = set()
    kept_markings = set()

    def register(entry):
        if 'model' in entry:
            kept_models.add(entry['model'])
            for marking in entry.get('markings', ()):
                kept_markings.add(marking['model'])
            pending = entry.get('piece')
            if isinstance(pending, _PendingPiece):
                entry['piece'] = inventory.register(pending.node,
                                                    pending.model)
        for child in entry.get('children', ()):
            register(child)

    register(cut)
    for stl_file in [stl for stl, path in models.items()
                     if path not in kept_models]:
        del models[stl_file]
    for artifact in [one for one, path in markings.items()
                     if path not in kept_markings]:
        del markings[artifact]
    return cut, one_layer.rewrite_controls(controls, paths)


def _source_record(root):
    """The revision `root`'s work tree has checked out, and whether the
    tree differs from it: `{'revision': <full hash>, 'dirty': <bool>}`.

    `dirty` is true when `git status --porcelain` lists anything: a
    tracked file changed, or an untracked file that is not ignored.
    `--untracked-files=normal` is explicit so a user's
    `status.showUntrackedFiles=no` cannot hide one. Status covers the
    whole work tree, because the revision names the whole repository's
    commit. Git runs with `GIT_OPTIONAL_LOCKS=0`, so `status` does not
    refresh the index: recording the revision writes nothing in `.git`.

    None, silently, whenever Git cannot answer: `root` outside a work
    tree, a repository with no commit, or no `git` to run. An export
    outside version control is normal, and its document must be the one
    published before this record existed. A dirty tree is never refused.
    """
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS='0')

    def git(*arguments):
        return subprocess.run(
            ['git', *arguments], cwd=root, env=environment,
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
        )

    try:
        head = git('rev-parse', '--verify', '--quiet', 'HEAD')
        if head.returncode != 0:
            return None
        status = git('status', '--porcelain', '--untracked-files=normal')
        if status.returncode != 0:
            return None
    except OSError:
        return None
    return {'revision': head.stdout.strip(), 'dirty': bool(status.stdout)}


def _warn_unreadable(version, viewer):
    """Say, once, that the installed viewer cannot read what was just
    written -- and write it anyway.

    An export is an artifact that may be opened by a LATER viewer, so it
    is never refused; the document's own refusal is the consumer's to
    make, and a browser that cannot render changes nothing about the
    models beside it.
    """
    message = viewers.unreadable(version, viewer)
    if message is not None:
        logger.warning(
            f'{message}. The export is written anyway: an export is an '
            f'artifact a LATER viewer may open, and a viewer that cannot '
            f'read it refuses it by name rather than rendering part of a '
            f'machine it does not understand. A browser that runs the '
            f'machine is the viewer package\'s own next release.')


def _copy_widget(provider, output_dir):
    for name, source in provider.files().items():
        target = os.path.join(output_dir, name)
        shutil.copy2(source, target)
        logger.info(f'{source} -> {target}')


def _model_path(node):
    """The manifest-relative path for a rigid node's STL, preserving
    its position under the selected build dir for uniqueness."""
    return _artifact_model_path(node.stl_file, node)


def _artifact_model_path(artifact, node):
    """The manifest-relative path of one artifact of `node`.

    A marking's artifact goes through exactly this: it sits beside the
    part's own mesh, under the same basename, so preserving its position
    under the build root gives it a unique path under `models/` with no
    parent traversal, and the containment guard refuses one that lies
    outside -- BEFORE the output directory is created, since the walk
    that resolves it runs before anything is written.
    """
    build_root = os.path.realpath(get_build_dir(node.src))
    resolved = os.path.realpath(artifact)
    try:
        contained = os.path.commonpath((resolved, build_root)) == build_root
    except ValueError:
        # Different drives on Windows have no common path.
        contained = False
    if not contained:
        raise ExportModelPathError(resolved, build_root)
    return os.path.join(
        'models',
        os.path.relpath(resolved, build_root),
    )
