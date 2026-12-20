# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

import os
import io
import re
import sys
import time
import inspect
import hashlib
import json
import logging
import tempfile
import numpy as np
from decimal import Decimal
from subprocess import CalledProcessError
from machinome import currency
from machinome._artifact import (ArtifactChanged, ArtifactSnapshot,
                                  artifact_cache_key)
from machinome.extras import ExtraUnavailable
from machinome.source_generation import current_census, track_sources
from .frames import resolve_declared_frames
from .presentation import ArtifactImport, Color, described, reanchored
from .markings import DEFAULT_DEFLECTION, declared_markings
from .sources import source_closure, source_scope
from . import phase as _phase
from .declarative import (ChildDeclaration, NodeMeta, StructureError,
                          identity_values, in_class_body, is_declarative,
                          realize_children, resolve_parameters)


logger = logging.getLogger('node.base')


def _seconds(mtime_ns):
    """Integer nanoseconds as the float `os.stat().st_mtime` would report.

    Not `mtime_ns / 1e9`: at the current epoch that integer is past 2**53,
    so converting it to a double before dividing rounds to a different
    last bit than the OS does for 27% of timestamps. CPython builds
    st_mtime as `sec + 1e-9 * nsec`, and the published viewer document
    records this value -- so it is computed the same way here, and stays
    bit-identical to what every existing reader has always seen.
    """
    seconds, nanoseconds = divmod(mtime_ns, 10 ** 9)
    return seconds + nanoseconds * 1e-9


def _with_recipe(value, recipe):
    """A source digest or fingerprint with a node's `source_recipe` folded
    in: the value itself when either is None, so a node declaring no
    recipe -- and a source set that cannot be read -- answer exactly as
    they did before recipes existed."""
    if value is None or recipe is None:
        return value
    folded = hashlib.sha256()
    folded.update(value.encode('ascii'))
    folded.update(b'\0source-recipe\0')
    folded.update(recipe.encode('utf-8', 'surrogatepass'))
    return folded.hexdigest()


def _atomic_write_bytes(path, content, mtime_ns, digest=None,
                        fingerprint=None, recipe=None):
    """Publish a binary artifact: written to a temporary file beside it,
    stamped, and put in place with its record (`currency.publish`).

    The stamp is applied before the rename, so the file at `path` is never
    a half-written mesh and never carries a build-time mtime that would
    make it look newer than the source it came from.
    """
    directory = os.path.dirname(path) or '.'
    os.makedirs(directory, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        prefix=f'.{os.path.basename(path)}.', suffix='.tmp', dir=directory)
    try:
        with os.fdopen(descriptor, 'wb') as output:
            output.write(content)
        os.utime(temporary, ns=(time.time_ns(), mtime_ns))
        currency.publish(temporary, path, digest, fingerprint, recipe)
    except Exception:
        if os.path.exists(temporary):
            os.remove(temporary)
        raise


# Module-level cache of loaded base meshes (no operations applied),
# keyed on the STL's complete observable filesystem identity --
# skill-repo docs/performance-improvement.md
# fix 1. Before this cache, AbstractBaseNode.mesh called trimesh.load()
# on EVERY access; a single real STL can take over a second to load
# (the v8-engine camshaft, 660k faces), and a test suite hits `.mesh`
# thousands of times. Keying on mtime (not just path) means a rebuilt
# STL is picked up automatically -- and any stale entry under the
# file's old strong observation is evicted on the next access under its new
# one, so even same-size content replacement with a restored mtime cannot
# reuse stale geometry and a rebuild loop cannot accumulate stale entries.
_base_mesh_cache = {}


# trimesh costs 0.64 s to import and cached_base_mesh below is the only
# thing in this module that reads a mesh, so the library is imported on
# first use rather than at module scope: every command that merely
# touches a node module used to pay for a mesh library it never asked a
# question of. It stays a REQUIRED dependency -- a missing one raises
# ImportError here, uncaught and unsubstituted, at the point of use.
#
# The resolution is published into globals() so the name behaves exactly
# as the module-scope import made it behave: one shared binding, readable
# as `machinome.node.base.trimesh`, which is the target
# tests/test_node_mesh_cache.py patches to count disk loads. Reading the
# global first (rather than re-importing) is what preserves that -- a
# caller that replaces the binding keeps its replacement.
def _mesh_library():
    """The mesh library, imported on first use and shared thereafter."""
    try:
        return globals()['trimesh']
    except KeyError:
        import trimesh
        globals()['trimesh'] = trimesh
        return trimesh


def __getattr__(name):
    """Resolve the deferred `trimesh` binding on attribute access (PEP
    562), so reading `machinome.node.base.trimesh` works in a process
    that has not yet loaded a mesh. Without it the deferral would break
    every by-name reference to the module's mesh library, patching
    included, in exactly the runs that never call cached_base_mesh
    first."""
    if name == 'trimesh':
        return _mesh_library()
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')


def cached_base_mesh(stl_file, observation=None):
    """The node's immutable base mesh (STL geometry, no operations
    applied), loaded once per strong artifact observation and shared across
    every caller. Returns the cached object itself -- callers that need a
    mutable copy (AbstractBaseNode.mesh) must .copy() it; callers that
    only read it (e.g. the AABB broad-phase's local .bounds) can use it
    directly. ``observation`` lets a higher cache require the decode to come
    from exactly the identity that keyed its own miss; a mismatch raises
    rather than storing mixed geometry under the earlier identity."""
    key = (os.fspath(stl_file), observation) if observation is not None \
        else artifact_cache_key(stl_file)
    cached = _base_mesh_cache.get(key)
    if cached is None:
        for stale_key in [k for k in _base_mesh_cache if k[0] == stl_file]:
            del _base_mesh_cache[stale_key]
        # The cache identity and decoded geometry must describe one open file,
        # not two resolutions of a path an atomic publisher can replace.
        with ArtifactSnapshot(stl_file) as snapshot:
            if snapshot.observation != key[1]:
                raise ArtifactChanged(
                    f'Artifact changed before mesh decode: {stl_file}')
            cached = _mesh_library().load(
                io.BytesIO(snapshot.read_bytes()), file_type='stl')
            snapshot.validate()
        _base_mesh_cache[key] = cached
    return cached


def _compose_matrix(node, stop_before):
    """Compose operations until ``stop_before(current)`` is true.

    Computed fresh on EVERY call, never cached: operation values can be
    solid2 animated expressions that change with the keyframe
    (Rotation/Translation.matrix() resolves them via as_number() at
    access time), and node.operations can be mutated in place (the
    perturbation assertions in machinome/test.py insert an operation
    and remove it in a finally) -- a cached matrix would silently miss
    both.
    """
    matrix = np.eye(4)
    current = node
    while current is not None and not stop_before(current):
        for operation in current.operations:
            matrix = operation.matrix() @ matrix
        current = getattr(current, '_parent', None)
    return matrix


def _compose_world_matrix(node):
    """The node's placement in WORLD coordinates: its own operations
    then each ancestor's, walking node -> parent -> ... -- the same
    composition the shared viewer applies, so mesh and viewer placement
    share one semantics (ADR-028). Later operations are outermost (each
    op's matrix is premultiplied onto the running total).

    This is the right frame for COLLISION: whether two separately
    placed parts clash is a world-framed, time-dependent question. It
    is the wrong frame for connectivity -- see _compose_solid_matrix.
    """
    return _compose_matrix(node, lambda current: False)


def _topmost_rigid_ancestor(node):
    """Return the rigid root of the solid containing ``node``: walk up
    while the parent is rigid, so the result is the node whose STL is
    the whole printed part. A node directly under an assembly is its
    own solid."""
    current = node
    while True:
        parent = getattr(current, '_parent', None)
        if parent is None or not parent.rigid:
            return current
        current = parent


def _topmost_rigid_nodes(node):
    """Yield each printed solid below ``node``.

    A rigid node is already the complete printed solid for its branch, so the
    walk stops there rather than inspecting its rigid ingredients.
    """
    if node.rigid:
        yield node
        return
    for child in node.children:
        yield from _topmost_rigid_nodes(child)


def _enclosing_solid(node):
    """The topmost rigid ancestor of an ASSEMBLED node, or None when
    the node is not linked into a tree at all.

    The distinction matters for the same-solid guard in assertJoined:
    two unlinked nodes (mesh-only test doubles, or geometry examined
    before assemble()) are not evidence of two different parts, while
    two linked nodes resolving to different solids are.
    """
    if getattr(node, '_parent', None) is None:
        return None
    return _topmost_rigid_ancestor(node)


def _compose_solid_matrix(node):
    """The node's placement WITHIN its enclosing solid: operations
    below the topmost rigid ancestor only, stopping before that node's
    own operations, which are pose of the whole body.

    This is the right frame for CONNECTIVITY: whether two features of
    one part meet is local and timeless, invariant under the rigid
    placement an assembly applies to the part as a whole. Composing no
    further also means no animated ancestor operation is ever resolved,
    so the question has the same answer at every instant.
    """
    solid = _topmost_rigid_ancestor(node)
    return _compose_matrix(node, lambda current: current is solid)


# While an AssemblyNode lifecycle method runs, the phase stack
# (machinome.node.phase) says which one. An operation applied through
# rotate()/translate() during simulate() is MOTION: it goes at the head
# of the node's operations, before every rest placement, so the part
# moves in its own frame and is then carried by its placement; it is
# tagged with the assembly simulating it (operation._animator) and that
# assembly is registered on the node in its persistent _animated_nodes
# set, so before its next simulate() the assembly sweeps each animated
# node's operations, dropping only the ones IT tagged. Poses are
# absolute per instant instead of accumulating -- even when a SECOND,
# independent assembly also simulates the same node instance (a wheel
# spun by its axle and steered by the steering assembly): each animator
# only ever touches its own tagged operations, never the other's.
#
# The motion block itself has TWO parts, and they are ordered by what
# the class says rather than by what ran first (ADR-093):
#
#     [ joint 1 ][ joint 2 ] ... [ hand-written, in call order ][ rest ]
#
# innermost on the left. Joint n is the n-th joint DECLARED on the
# node's class -- `declared_joints` order, base classes before the
# subclass, a redeclaration keeping the base's position -- and it goes
# in at its own slot through `apply_joint_motion`, as one contiguous
# run, however many operations its placement produced and whatever
# order the coordinates were bound in. Hand-written motion goes to the
# end of the whole motion block through `_insert_motion`, so it lands
# outside every joint and keeps its call order among itself.
#
# Why: when both joints of a body are bound by relations, the order
# they were APPLIED in is the couplings solver's pass order, a property
# of where the relations were written and not of the class carrying the
# joints. A reader of the class body could not see it, a derived
# coordinate could silently change it, and a sweep and re-bind could
# reverse it between two runs. Declaration order is visible, stable
# across runs, and independent of which assembly animates which joint.
#
# An operation applied during render() is appended and tagged too, and
# the lifecycle wrapper decides what it was once the render returns: a
# render that read no driver is rest placement, run once, and its
# operations are untagged so they persist; a render that read one is a
# legacy render, re-run and swept per binding as it always was. An
# operation applied outside any phase (placement in __init__, a test
# perturbation poked into node.operations) is untagged and never swept.
#
# The tag is named for ANIMATION, not for driving: ADR-056 reserves
# "driver" for a simulation input bound through set_state, and one word
# cannot mean both without misleading every later reader.
_render_stack = _phase._stack


def _insert_motion(node, operation):
    """Put `operation` at the end of the node's motion block: after the
    motion already applied, before every rest operation, so the part
    moves in its own frame and is then carried by its placement, and so
    successive calls keep their call order at the head of the list.

    This is the HAND-WRITTEN motion path. Joints have their own seam --
    `apply_joint_motion`, which inserts by declaration slot at the head
    of the motion block -- so a hand-written rotate()/translate() lands
    at the end of the whole motion block and therefore OUTSIDE the joint
    block, whichever was applied first."""
    operation._motion = True
    index = 0
    for existing in node.operations:
        if not getattr(existing, '_motion', False):
            break
        index += 1
    node.operations.insert(index, operation)


def _tag_operation(node, operation, phase):
    assembly = phase.assembly
    operation._animator = assembly
    if not hasattr(assembly, '_animated_nodes'):
        assembly._animated_nodes = set()
    assembly._animated_nodes.add(node)
    phase.applied.append(operation)


def _place_operation(node, operation):
    phase = _phase.current()
    if phase is None:
        node.operations.append(operation)
        return
    if phase.kind == _phase.SIMULATE:
        _insert_motion(node, operation)
    else:
        node.operations.append(operation)
    _tag_operation(node, operation, phase)


def apply_joint_motion(node, operations, slot):
    """Place a joint's `operations` on `node` as one contiguous run of
    MOTION at the position its declaration `slot` dictates, whatever
    phase is current, and return them. The joint seam, and nothing
    else's.

    `_place_operation` appends when no lifecycle phase is running, which
    is right for a placement stated in the parent's frame and wrong for
    a joint: a joint's axis and anchor were carried into the node's own
    frame, so an operation appended after the rest placement would be
    read in the parent's frame instead -- a body turned about the wrong
    line, silently. A joint therefore never goes through the plain
    rotate()/translate() path.

    `slot` is the joint's index in `declared_joints(type(node))`, and it
    is what decides WHERE the run goes: the insertion index is the
    length of the prefix of `node.operations` whose entries are motion,
    carry a `_joint_slot`, and whose slot is <= this one. Equivalently:
    after every joint of an earlier-or-equal slot, before the first
    joint of a later slot, before every hand-written motion, before
    every rest operation. So the composition a reader sees is the
    DECLARATION order of the class -- first declared innermost -- and
    not the order the coordinates happened to be bound in, which for a
    relation-bound joint is the couplings solver's pass order and is
    invisible in the class body (ADR-093).

    The run is inserted at ONE index rather than one operation at a
    time, so contiguity is an invariant this seam enforces instead of
    one every caller has to preserve: a `Revolute` at an off-origin
    anchor emits three operations and they are one unit at one slot.

    The scan is tolerant of a missing operation in exactly the way
    `Joint.clear` is: an operation a sweep or a checkpoint restore has
    dropped is simply not there.

    Under a simulate phase nothing else changes: each operation is
    tagged with the simulating assembly and swept before its next run,
    exactly as a hand-written rotation there is. Outside any phase they
    are marked as motion but untagged, so no sweep touches them and
    re-binding the joint is what keeps it absolute.
    """
    index = 0
    for existing in node.operations:
        if not getattr(existing, '_motion', False):
            break
        existing_slot = getattr(existing, '_joint_slot', None)
        if existing_slot is None or existing_slot > slot:
            break
        index += 1
    phase = _phase.current()
    for offset, operation in enumerate(operations):
        operation._motion = True
        operation._joint_slot = slot
        # Keep complete-block identity on the operations themselves, like
        # their slot: a checkpoint may replace the list and a sweep may
        # remove a subset. Contiguity alone cannot detect a cut-off pivot.
        operation._joint_index = offset
        operation._joint_length = len(operations)
        node.operations.insert(index + offset, operation)
        if phase is not None:
            _tag_operation(node, operation, phase)
    return operations


# Filesystem-safe charset for the readable prefix: anything outside this
# set (spaces, brackets, quotes -- whatever str() on a list/dict produces)
# is replaced, so the prefix can never itself break a path component.
_UNSAFE_PREFIX_CHARS = re.compile(r'[^A-Za-z0-9_,=.-]')

# How much of the canonical serialization to keep in the readable prefix.
# Purely decorative (a glance-friendly hint); identity lives in the hash,
# so this bound is what keeps the basename length independent of
# parameter size (e.g. a 200-element float list kwarg).
_PREFIX_LEN = 60

# Hex digits of the sha256 kept in the artifact key. Short enough to stay
# out of the way, long enough that accidental collisions are not a
# practical concern for a single project's build tree.
_HASH_LEN = 12


def _canonical_serialization(klass, args, kwargs, *, origin=None):
    """The full, order-stable string identifying a call's identity:
    the node class's __qualname__ (skill-repo improvements.md #22),
    then positional args in call order, then kwargs sorted by key (so
    kwarg order never affects it), comma-joined. This is the string
    that is HASHED for identity; unlike the readable prefix derived
    from it, it is never truncated, so it still distinguishes calls
    that only differ deep inside a long value.

    Leading with the class is what makes two DIFFERENT node classes,
    called with identical (possibly empty) args/kwargs, get distinct
    ids -- before #22 identity was args/kwargs only, so two different
    no-arg classes defined in the same file both got the empty
    canonical serialization and silently shared the bare-script-name
    artifact (one served the other's stale geometry).

    Only a built-in external-file adapter supplies `origin`: the defining
    Python source relative to its asset's project root qualifies the class
    component. Ordinary Python node serialization remains byte-for-byte
    unchanged; source content and times remain currency, never identity.
    """
    # Ordinary Python producers retain their exact historical bytes. External
    # wrappers share the asset's directory, so their class component also
    # names the defining Python source, with unambiguous string boundaries.
    component = (klass.__qualname__ if origin is None else
                 json.dumps([klass.__qualname__, origin], separators=(',', ':')))
    parts = [component]
    parts += [str(a) for a in args]
    parts += [f'{k}={v}' for k, v in sorted(kwargs.items())]
    return ','.join(parts)


def _build_uniq_id(klass, args, kwargs, *, origin=None):
    """The artifact key for a node instance: ALWAYS derived from its
    class plus its constructor parameters, never from name= (name
    only addresses the node in the tree/tests -- see
    AbstractBaseNode.__init__). The class is always present in the
    canonical serialization (see _canonical_serialization), so the
    key is never empty -- even a no-arg node gets one, keyed off its
    class.

    The key is:

        <readable-prefix>-<shorthash>

    where <shorthash> is the first _HASH_LEN hex digits of the sha256
    of _canonical_serialization(klass, args, kwargs) -- the FULL
    serialization, so any parameter change (including one buried in a
    long value) or a different class changes the id -- and
    <readable-prefix> is that same serialization, sanitized to
    filesystem-safe characters and truncated to _PREFIX_LEN chars. The
    prefix is decoration only; identity lives entirely in the hash, so
    the total basename length is bounded regardless of parameter
    values (fixes the OSError: File name too long a long list-valued
    kwarg used to cause when it serialized verbatim into the
    filename).

    An external-file adapter additionally qualifies its class component by
    defining-source `origin`, without changing the parameter encoding.
    """
    canonical = _canonical_serialization(klass, args, kwargs, origin=origin)
    digest = hashlib.sha256(canonical.encode()).hexdigest()[:_HASH_LEN]
    prefix = _UNSAFE_PREFIX_CHARS.sub('_', canonical)[:_PREFIX_LEN]
    return f'{prefix}-{digest}'


def binding_hash(values):
    """The artifact key of one parameter binding, beside `_build_uniq_id`.

    A flexible leaf's geometry is a function of its bound ports, so a
    snapshot of it is addressed by those values as well as by the node
    that rendered it. `uniq_id` stays structural -- a continuously
    varying value must never mint a new node identity (ADR-026) -- and
    this key is what makes a changed binding a DIFFERENT file rather
    than a rewrite of one whose mtime already says it is current.

    Names are sorted and values serialized through repr, so the key
    depends on the binding and not on the order it was collected in, and
    two floats that print alike but are not equal still key apart.
    """
    canonical = ','.join(f'{name}={value!r}'
                         for name, value in sorted(values.items()))
    return hashlib.sha256(canonical.encode()).hexdigest()[:_HASH_LEN]


def _node_look(node):
    """The look `node` shows by its own declarations, or None
    (`machinome.material._look`). While `machinome.material` is not
    imported no class can hold a material, so a node whose `color` is
    None shows none and nothing is imported."""
    material = sys.modules.get('machinome.material')
    if material is None:
        colour = node.color
        if colour is None:
            return None
        from machinome import material
        return material._look(node, colour)
    return material._look(node)


class AbstractBaseNode(metaclass=NodeMeta):
    """A mechanical project in machinome is represented by a
    tree, and this is the abstract base class for all nodes.
    Above this class, there are two other base classes:
    LeafNode and InternalNode.
    """

    # The part's surface: a `machinome.material.SurfaceMaterial`, such as
    # `Color('#RRGGBB')`, a choice of two made by `when`, or None. A
    # string is deprecated and means `Color(string)`.
    color = None

    # The part's material and surface this class declares: the one
    # `machinome.material.Material` and the one `SurfaceMaterial` its body,
    # its bases' or a mixin's declared, under any name, found by
    # `NodeMeta` (OpenSpec change `make-a-part-of-a-material`). A class
    # with none reads None.
    _declared_material = None
    _declared_surface = None

    # The layers this class is on: what its body and its bases' bodies
    # declared under `layers`, collected by `NodeMeta` (OpenSpec change
    # `declare-a-parts-layers`). A class that declares none reads ().
    _declared_layers = ()

    # The model's app this class has: the one `machinome.app.App` its body,
    # its bases' or a mixin's declared, under any name, found by `NodeMeta`
    # (OpenSpec change `declare-an-app-object`). A class with none reads
    # None.
    _declared_app = None

    # This determines if stl can be generated for this Node
    rigid = True

    # Whether this node's geometry is a function of its bound ports
    # rather than a solid it can hand over. Fixed by type beside `rigid`,
    # and for the same reason: it says what KIND of thing the node is,
    # which is what the serialized document publishes it as. Only
    # `FlexibleNode` sets it (see machinome/node/flexible.py).
    flexible = False

    # All children nodes, initialized as tuple for compliance
    children = tuple()

    # The internal node this node was assembled under, set by the
    # parent's present(). Used to compose ancestor operations into
    # this node's mesh.
    _parent = None

    # Set to false for a presentation to carry what this node rendered
    # instead of importing its optimized STL; such a node is prepared on
    # every build.
    optimize = True

    #: What decides this node's artifacts beyond its tracked files, as a
    #: string, or None. A node whose geometry also depends on something no
    #: tracked file holds -- a native tool's interpretation of a document,
    #: say -- states it here, and the core folds it into the source digest
    #: and fingerprint of every artifact the node publishes, so changing
    #: it alone makes them stale. Read whenever the core computes either,
    #: so a node may raise `machinome.source_generation.SourceChanged`
    #: from it to refuse a source generation that is no longer the one it
    #: was built from. None, the default, changes nothing: the digest and
    #: fingerprint are exactly those of the tracked files (ADR-163).
    source_recipe = None

    # Whether the render in progress left this node out of the machine.
    # Set by omit(), cleared by the parent's render before it runs.
    _omitted = False

    def __setattr__(self, name, value):
        # Only `color` is looked at (OpenSpec change
        # `make-a-part-of-a-material`, design Decisions 4 and 6), then the
        # assignment goes on as any other, a node type's own setter
        # included: a colour string is checked and warned once at the
        # assigning line, and a Material, or any colour beside a surface
        # the class declares under another name, is refused.
        if name == 'color' and value is not None:
            material = sys.modules.get('machinome.material')
            if isinstance(value, str):
                if material is None:
                    from machinome import material
                material._from_string(value, f'{type(self).__name__}.color')
                material._warn_assignment(self, value)
            if material is not None:
                material._check_assigned(self, value)
        super().__setattr__(name, value)

    def __new__(cls, *args, **kwargs):
        # A call in a node class body is a declaration, never an
        # instance: a class attribute is one object shared by every
        # parent instance, so building the node here would give eight
        # cylinder units one piston. Returning something that is not an
        # instance of `cls` also makes Python skip __init__, which is
        # exactly right -- the declaration is realized, per parent, when
        # the parent is constructed (see declarative.realize_children).
        if in_class_body():
            return ChildDeclaration(cls, args, kwargs)
        return super().__new__(cls)

    def __init__(self, *args, name=None, **kwargs):
        # self.uniq_id is the artifact key: always derived from this
        # instance's CLASS plus its constructor parameters via
        # _build_uniq_id (skill-repo improvements.md #22 adds the
        # class; #3/#13 established parameters), so a parameter change
        # -- or building a different class -- always produces a new
        # artifact. self.name is purely for tree/test addressing and
        # never influences uniq_id -- naming a node used to REPLACE its
        # parameter-based key, so two same-named instances with
        # different parameters collided on one stl file and one of
        # them served the other's stale geometry.
        #
        # self._explicit_name records whether name= was actually passed,
        # so the parent-attribute-derived name (see _link_child below,
        # skill-repo improvements.md #16) only ever overrides the
        # class-name default -- never an explicit name=, which always
        # wins.
        self._explicit_name = name is not None
        self.name = name or self.__class__.__name__
        declarative = is_declarative(type(self))
        if declarative:
            # Declaration order is a reading order, not a call order.
            if args:
                raise TypeError(
                    f'{type(self).__name__} takes no positional arguments: '
                    f'its parameters are declared, pass them by name')
            # Every declared parameter resolved -- coerced, checked,
            # derived -- before anything else reads one. The private key
            # keeps _attr_name_for's scan of __dict__ seeing what it saw.
            self.__dict__['_parameters'] = resolve_parameters(
                type(self), kwargs)
            # The author's guards over several parameters at once, now
            # that each reads as a plain value and before anything is
            # built or realized on their strength.
            self.check()
            # Identity is the class plus the resolved declared values:
            # the same function and the same serialization the
            # constructor form hashes, fed the COMPLETE map rather than
            # whatever an author remembered to forward.
            self.uniq_id = _build_uniq_id(
                self.__class__, (),
                identity_values(type(self), self.__dict__['_parameters']))
        else:
            self.uniq_id = _build_uniq_id(self.__class__, args, kwargs)

        # Where this node may move, resolved against this instance:
        # after its parameters and its check(), and before any child is
        # realized (below), so a joint argument that cannot resolve
        # names the class, the joint and the argument at the earliest
        # point a value could be wrong and a refused instance has built
        # nothing. Imported here rather than at module scope:
        # machinome.motion.joints imports machinome.motion.ports,
        # which imports this package.
        from machinome.motion.joints import resolve_declared_joints
        resolve_declared_joints(self)
        # Where on this node other parts attach, resolved at the same
        # moment and for the same reason: a frame follows the joint
        # argument rule, and one that cannot resolve refuses the node
        # before it has realized anything, whether or not a mate names
        # it (OpenSpec change ``place-parts-by-mate``).
        resolve_declared_frames(self)

        # A list of rotations and translations to be applied to object
        # after rendering. Operations done this way will be applied after
        # optimization.
        self.operations = []

        # An index on self.operations to which the state can be restored to
        self.checkpoint = None

        # The source file for this Node is stored and used as
        # a base for its artifact paths.
        #
        # Resolved, because every path it is measured against is: the
        # project root is discovered as a resolved path, and the source
        # closure, the content digest and the adapters' own sources all
        # resolve. `inspect.getfile` is the module's `__file__` as it was
        # imported, so a project reached through a symbolic link (a
        # symlinked PYTHONPATH) would measure the build directory from the
        # link to the resolved root and climb out of the build root. One
        # resolved anchor also gives both spellings the same build
        # directory (OpenSpec change ``sim-through-a-symlink``).
        self.src = os.path.realpath(self.get_source_file())

        # Local import avoids the loader -> node.base import cycle, the same
        # way sources.py reaches project discovery.
        from machinome.core.builder import get_build_dir
        from machinome.core.loader import project_root

        self.basedir = os.path.dirname(self.src)

        # Artifacts mirror the project's source tree inside the one project
        # build directory. Both halves anchor on the project root, never on
        # the working directory: a node's artifact path must not depend on
        # the directory the command happened to run from, or a build from a
        # subdirectory publishes a second, private tree.
        root = self._project_root = project_root(self.src)
        origin = self._external_identity_origin(root)
        if origin is not None:
            # Do this only after existing source validation and project
            # discovery, preserving their refusal order and accepted roots.
            values = (identity_values(type(self), self.__dict__['_parameters'])
                      if declarative else kwargs)
            self.uniq_id = _build_uniq_id(type(self), () if declarative else args,
                                        values, origin=origin)
        self.build_dir = os.path.normpath(os.path.join(
            get_build_dir(self.src),
            os.path.relpath(self.basedir, root),
        ))

        script = self.src.split('/')[-1]
        script = '.'.join(script.split('.')[:-1])  # remove extension
        # uniq_id is never empty (it always includes the class -- see
        # _build_uniq_id), so basename always carries it.
        basename = f'{script}-{self.uniq_id}'
        basepath = os.path.join(self.build_dir, basename)

        # The rendered stl and B-rep geometry, without transformations,
        # used for building and assembling on parent node
        self.stl_file = f'{basepath}.stl'
        self.brep_file = f'{basepath}.brep'

        # Lock file for stl, for concurrency management (not implemented yet)
        self.lock_file = f'{basepath}.stl.lock'

        # Used to build a local path for importing relative stls
        self.local_stl = f'{basename}.stl'
        self.basepath = basepath

        # Track source of this node and all children. The node's own
        # source is not the whole story: a module it imports for its
        # dimensions decides its geometry just as much, so the set is
        # the project-local import closure (see sources.py). Internal
        # nodes union in their children's sets while assembling.
        self.files = source_closure(self.src)

        # The files this node's OWN source reaches, taken here before any
        # subclass or child adds more. digest-only-what-the-node-names'
        # whole-file set (design.md D6) is everything in `self.files`
        # outside this snapshot -- an StlNode's or StepNode's wrapper
        # module closure, added after this constructor returns, or a file
        # a subclass appends to `files` directly.
        self._own_source_files = frozenset(self.files)

        # What this node can see of its own file, for the content-verified
        # digest: its own class, so siblings defined in the same file do
        # not invalidate it when they change. Internal nodes union in
        # their children's scopes beside their files.
        self.scope = source_scope(self.src, self.__class__)

        # Files a child's own whole-file set tracks that stay whole in
        # every ancestor's digest too, unioned in by internal.py beside
        # the scope (design.md D6).
        self.whole_files = set()

        # Holds the result of render()
        self.model = None

        # Native preparation is independent of presentation.  The
        # rendered value belongs to this instance only; artifact currency is
        # still on disk and no prepared tree is shared globally.
        self._prepared = False
        self._prepared_rendered = None

        self.root = self.basedir

        # Assembled is done only once
        self._assembled = False

        self._make_build_dirs()

        # Last, so a child is constructed by a parent that already knows
        # its own name, source and artifact paths -- the reverse of the
        # constructor form, where children are built before super().
        if declarative:
            realize_children(self)

        # Every relation this class states, resolved against this
        # instance, and every law= callable called once -- at the END of
        # construction, after the children are realized, because an end
        # may be a child or a descendant of one. Imported here for the
        # reason the joints import is: machinome.motion.couplings
        # imports machinome.motion.ports, which imports this package.
        from machinome.motion.couplings import (
            resolve_declared_commitments, resolve_declared_relations)
        resolve_declared_relations(self)
        # And every committing relation, at the same moment and for the
        # same reason (OpenSpec change ``declare-the-state``): a target
        # may be a state declared on a child.
        resolve_declared_commitments(self)
        if getattr(type(self), '_declared_constraints', ()):
            from machinome.motion.constraints import resolve_constraints
            resolve_constraints(self)

    def check(self):
        """Refuse this instance by raising.

        Called by the framework on a declarative node once its
        parameters are resolved and before any child is realized, so a
        guard over several parameters at once -- `stop` must exceed
        `stem` -- has one place to live and a refused root builds no
        subtree. The base does nothing, so `super().check()` chains.
        A class that declares nothing is not called: its attributes do
        not exist yet when this constructor runs.
        """

    def omit(self):
        """Leave this node out of the machine.

        Called from the parent's render() on a declared child: the part
        is not linked, built, exported, fused or serialized -- a
        different mass, a different BOM, absent from a fused solid.
        Structure is decided at rest: a once-only render() decides it
        for the instance, a legacy render clears the mark before it
        runs and records what was omitted, and simulate() -- which only
        moves -- may not call this at all. Structure may vary with
        parameters, never with time.
        """
        phase = _phase.current()
        if phase is not None and phase.kind == _phase.SIMULATE:
            owner = phase.assembly
            raise StructureError(
                f"{type(owner).__name__} '{owner.name}' called omit() on "
                f"'{self.name}' in simulate(): structure is decided at "
                f"rest, in render(); simulate() only moves.")
        self._omitted = True

    def _external_identity_origin(self, root):
        """Ordinary Python producers need no source-qualified class component."""
        return None

    def get_source_file(self):
        """The file this node's build directory and artifact names are
        anchored on: the module defining its class, by default.

        A leaf whose part comes from a file outside Python returns that
        file, and sets whatever attribute declares it before calling the
        base constructor, which reads it.
        """
        return inspect.getfile(self.__class__)

    @property
    def time(self):
        raise NotImplementedError

    def set_keyframe(self, time):
        """Set a fixed time for keyframes and tests.
        No-op for non-animated nodes; overridden by AssemblyNode."""
        pass

    def clear_keyframe(self):
        """Drop a fixed time, returning to symbolic animation time.
        No-op for non-animated nodes; overridden by AssemblyNode."""
        pass

    def set_state(self, **states):
        """Bind named driver values for this instant.
        No-op for non-animated nodes; overridden by AssemblyNode.

        The no-op is what lets an assembly propagate a snapshot into
        whatever its render() returned without asking what each child
        is -- the same tolerance set_keyframe has always had."""
        pass

    def clear_state(self, *names):
        """Drop bound driver values, all of them when given no names.
        No-op for non-animated nodes; overridden by AssemblyNode."""
        pass

    def _receive_state(self, entries, path, declared, saved,
                       coordinates=None, states=None):
        """This node's share of a set_state propagation.
        No-op for non-animated nodes; overridden by AssemblyNode --
        except that under a RUNNING root an entry addressed to a leaf's
        own joint coordinate binds it, because a joint may be declared
        on a leaf and the run owns every joint coordinate of the tree
        (OpenSpec change ``run-owns-the-coordinates``). The delivery
        object is the assembly layer's; this node only hands itself to
        it, so nothing about the motion layer is imported here."""
        if coordinates is not None:
            coordinates.deliver(self, entries, path, declared)

    def _receive_clear(self, names):
        """This node's share of a clear_state propagation.
        No-op for non-animated nodes; overridden by AssemblyNode."""
        pass

    def assemble(self, root=None):
        """Prepare this node and return its presentation: a description in
        the core's own types (`machinome.node.presentation`), with its
        optimized imports, its colour and every operation applied in order.

        It writes no presentation file, at this node or any other, and
        needs no modelling technology: an installed node package writes a
        presentation only where a path reads it, under the
        `backend-neutral-materialization` capability.
        """
        if self._assembled:
            return self._assembled

        self._prepare(root)

        if self.optimize and self.rigid and self._up_to_date(self.stl_file):
            # Everything below would recompute an artifact that is
            # already on disk and already current. import_optimized()
            # imports it instead. self.model becomes the node's
            # presentation of that current artifact: its import for
            # most nodes, or, for a node that answers None, unset and
            # rendered by _require_model() when something asks for it.
            if self.model is None:
                self.model = self._current_artifact_presentation()
            assembled = self.import_optimized()
        else:
            rendered = self._require_rendered()
            self.model = self.present(rendered)
            if not self.optimize:
                self.model = self._colorize(self.model)

            if self.optimize:
                assembled = self.import_optimized()
            else:
                assembled = described(self.model)

        for operation in self.operations:
            assembled = operation.presented(assembled)

        self._assembled = assembled

        return assembled

    def _prepare(self, root=None):
        """Prepare native structure and geometry without presenting it.

        Every declared marking is visited here too, AFTER and
        INDEPENDENTLY of the solid's skip decision: the pass sits
        outside the `_prepare_can_be_skipped()` block, so a part whose
        STL is current still has its decals checked and a lost one
        always comes back, and each is guarded by its own currency over
        its own tracked set, so a stale decal never re-derives a solid.
        It sits after the `_prepared` early return, so it runs once per
        node per process, which is the guarantee the solid's own
        materialization has.
        """
        track_sources(self.files)
        if root:
            self.root = root
        if self._prepared:
            return self
        if not self._prepare_can_be_skipped():
            rendered = self.render()
            self.validate(rendered)
            self._prepared_rendered = rendered
            self.materialize(rendered)
            self._materialized()
        self._build_markings()
        self._prepared = True
        return self

    def _require_rendered(self):
        if self._prepared_rendered is None:
            rendered = self.render()
            self.validate(rendered)
            self._prepared_rendered = rendered
        return self._prepared_rendered

    def materialize(self, rendered):
        """Produce this node's own artifacts from one validated render.

        Called by the core when the node is prepared and its artifacts are
        not all current -- on every build for a node declaring
        `optimize = False` -- so each artifact is still produced only when
        it is stale: `publish_artifact` checks. A mesh leaf that
        produces its own STL implements it, publishing through
        `publish_artifact`; a leaf on another base may extend it, calling
        the base's.
        """

    def _prepare_can_be_skipped(self):
        return False

    def _materialized(self):
        """Called once this node's own `materialize`, a subclass's
        included, has returned in its preparation. Nothing here; the B-rep
        leaf base checks its kept artifacts."""

    def _require_model(self):
        """This node's own presentation.

        A leaf whose artifact was already current never rendered, so
        self.model is unset. Nothing in the build path needs it -- the
        parent imports the STL -- but a caller that genuinely wants the
        presentation gets it rendered on demand rather than getting None.
        """
        if self.model is None:
            self._prepare()
            rendered = self._require_rendered()
            self.model = self.present(rendered)
            if not self.optimize:
                self.model = self._colorize(self.model)
        return self.model

    def _current_artifact_presentation(self):
        """This node's presentation when its STL is already current, for a
        caller that asks for it after `assemble()` took the up-to-date
        branch: the import of that STL, which is what the node is. None
        leaves the model unset, to be rendered on demand by
        `_require_model()`."""
        return self.artifact_import(self.local_stl)

    def artifact_import(self, local_path):
        """The presentation description of the anchored import of one of
        THIS node's own artifact files (`machinome.node.presentation.
        ArtifactImport`) -- `local_path` relative to `self.build_dir`, as
        every caller already spells it (`self.local_stl`,
        `self.local_snapshot_stl(values)`). A leaf presenting its own
        artifact returns it from `present` as it is; it is not an authored
        object and is not composed into one.

        Anchored on `get_build_dir(self.src)`, the build directory of the
        whole build -- the same anchor the published document already
        names artifacts relative to (design.md) -- never on
        `self.build_dir`, this node's own subdirectory mirroring its
        package. A parent inlines this path UNCHANGED when it assembles
        this node (`InternalNode.present` -> `child.assemble()`); only
        `presentation()`, a node's OWN presentation, re-anchors it onto
        this node's own build directory (ADR-116).
        """
        # Local import avoids the loader -> node.base import cycle (see
        # the same import in __init__).
        from machinome.core.builder import get_build_dir
        build_dir = get_build_dir(self.src)
        anchored = os.path.relpath(
            os.path.join(self.build_dir, local_path), build_dir)
        return ArtifactImport(anchored)

    def presentation(self):
        """This node's own presentation description, with every framework
        artifact import re-anchored from the build-wide anchor onto THIS
        node's own build directory -- the directory a file holding it,
        written beside the node's artifacts, will actually sit in
        (ADR-116).

        `reanchored` is a pure function over the core's own description:
        it shares every node holding no artifact import and never enters
        authored geometry, so a project's own `import_stl` is left exactly
        as written. Nothing to do when this node's build directory already
        IS the build-wide anchor (a root declared at the top of the source
        tree).
        """
        model = described(self._require_model())
        from machinome.core.builder import get_build_dir
        build_dir = os.path.normpath(get_build_dir(self.src))
        own_build_dir = os.path.normpath(self.build_dir)
        if build_dir == own_build_dir:
            return model
        return reanchored(model, build_dir, own_build_dir)

    def import_optimized(self):
        if self.rigid and self._up_to_date(self.stl_file):
            return self._colorize(self.artifact_import(self.local_stl))
        return self._colorize(self.model)

    def _colorize(self, presented):
        """`presented` in this node's look, as a description: its base
        colour, and what passes through as alpha (OpenSpec change
        `make-a-part-of-a-material`, design Decision 9)."""
        look = _node_look(self)
        if look is None:
            return described(presented)
        from machinome.material import _described_colour
        rgb, alpha = _described_colour(look)
        return Color(rgb, alpha, described(presented))

    @property
    def stl(self):
        if not self.rigid:
            raise Exception(f'{self.name} is not rigid, cannot generate stl')
        if not self._up_to_date(self.stl_file):
            return
        return self.stl_file

    def _tracked_mtime_ns(self, files):
        """The maximum mtime over one tracked source set, as integer
        nanoseconds.

        The set is a parameter because a node has more than one: its own
        (`self.files`, what `mtime_ns` answers over) and, per declared
        marking, that set together with the artwork file. Everything
        else about currency is identical, so it is written once here and
        the three properties below are the node's own case of it.
        """
        census = current_census()
        if census is not None:
            return max(census[path].mtime_ns for path in files)
        return max(os.stat(path).st_mtime_ns for path in files)

    def _own_whole_files(self):
        """Files this node alone (ignoring any child) always digests
        whole (design.md D6, digest-only-what-the-node-names): every
        tracked file when it has no Python source of its own, since it
        then has no seed to start the fixpoint from; otherwise every file
        outside the closure its own source reached at construction --
        an StlNode's or StepNode's wrapper-module closure, or a file a
        subclass added to `files` after `super().__init__()` returned."""
        if not self.scope:
            return frozenset(self.files)
        return frozenset(self.files) - self._own_source_files

    def _effective_whole_files(self):
        """This node's own whole-file set, unioned with every child's
        (design.md D6); `whole_files` is what internal.py unions in
        beside the scope."""
        return self._own_whole_files() | self.whole_files

    def _tracked_digest(self, files):
        """What one tracked source set says, as one digest, with this
        node's `source_recipe` folded in when it declares one."""
        recipe = self._declared_recipe()
        return _with_recipe(currency.source_digest(
            files, self._project_root, self.scope,
            whole=self._effective_whole_files()), recipe)

    def _tracked_previous_digest(self, files):
        """What one tracked source set says under ADR-071's rule, the one
        a version 2 or 3 record -- or the legacy digest-only form -- was
        taken under (design.md D9)."""
        recipe = self._declared_recipe()
        return _with_recipe(currency.previous_source_digest(
            files, self._project_root, self.scope), recipe)

    def _previous_rule_carries(self, files):
        """Whether ADR-071's rule left out, of one tracked source set,
        only spans the current rule also leaves out (design.md D9) --
        the extra condition that makes a previous-rule record's match
        safe to carry forward as this rule's own."""
        return currency.previous_rule_carries(
            files, self._project_root, self.scope,
            self._effective_whole_files())

    def _tracked_fingerprint(self, files):
        """The observable metadata state of one tracked source set, with
        this node's `source_recipe` folded in when it declares one."""
        recipe = self._declared_recipe()
        return _with_recipe(currency.source_fingerprint(
            files, self._project_root), recipe)

    def _declared_recipe(self):
        """`source_recipe`, read once per digest or fingerprint, and
        refused unless it is a string or None."""
        recipe = self.source_recipe
        if recipe is not None and not isinstance(recipe, str):
            raise TypeError(
                f'{self.name}.source_recipe must be a string or None, not '
                f'{type(recipe).__name__}')
        return recipe

    @property
    def mtime_ns(self):
        """Maximum mtime in source file of all nodes rendered inside this
        one, as integer nanoseconds.

        This is the value the build stamps onto artifacts and compares
        them against. It is an int, not a float, and that is the whole
        point: a float timestamp cannot survive the round trip through
        os.utime, which floors it to a timespec a nanosecond or two low.
        A nanosecond filesystem stores those low bits harmlessly, but a
        coarser one truncates them across a quantum boundary about half
        the time and a whole quantum disappears -- so the artifact lands
        below the stamp it was given and never reports current again
        (ADR-006). An integer read from the filesystem and written back
        unchanged is a fixed point at any resolution.
        """
        return self._tracked_mtime_ns(self.files)

    @property
    def source_digest(self):
        """What this node's tracked sources say, as one digest.

        Computed over exactly the set `mtime_ns` is the maximum of, so it
        answers precisely the question the timestamp was standing in for:
        would re-deriving this artifact reproduce it? Recorded beside an
        artifact when it is written and consulted when either the artifact
        timestamp or source-set fingerprint differs (see `_up_to_date`).

        Scoped to this node across its whole tracked set, not only its own
        file (ADR-186): a top-level definition in any tracked Python file
        that nothing this node's retained text ever names contributes
        nothing here, so an edit to a sibling class, a helper function, a
        constant or an import this node never reaches does not change the
        answer (see `currency.source_digest`). A file this node tracks
        beyond its own source's closure -- an StlNode's or StepNode's
        wrapper module, a file a subclass added to `files` -- is always
        retained whole (`_own_whole_files`).

        None when any tracked source cannot be read -- an answer, not an
        error: nothing can be vouched for, so nothing is current.
        """
        return self._tracked_digest(self.files)

    @property
    def source_fingerprint(self):
        """Observable metadata state of every tracked source.

        This never opens source contents. It guards the settled path against
        a changed contributor hidden beneath the same maximum mtime; any
        disagreement falls through to the content digest.
        """
        return self._tracked_fingerprint(self.files)

    @property
    def mtime(self):
        """Maximum mtime in source file of all nodes rendered inside this one.

        Public and float, as it has always been: the published viewer
        document records it per node. Derived from mtime_ns rather than
        computed beside it, so the two can never disagree about which
        source file won. Nothing in the build path decides currency from
        this value.
        """
        return _seconds(self.mtime_ns)

    def render(self):
        """What this node is made of.

        A leaf returns one object of its modelling library -- never a
        list, never None -- and the core turns it into the leaf's
        artifacts; an internal node returns its children. Every node type
        implements it.
        """
        raise NotImplementedError

    @property
    def brep(self):
        """Whether this node exposes B-rep (boundary-representation)
        geometry."""
        return False

    def shape(self):
        raise RuntimeError(f'{self.name} does not expose B-rep geometry')

    def present(self, rendered):
        """This node's presentation of what render() returned: a
        presentation description (`machinome.node.presentation`), or the
        object a leaf authored, which the core holds as `Authored`."""
        raise NotImplementedError

    def kept_artifacts(self):
        """The paths of the artifacts beyond its STL, BREP and markings
        that a build keeps for this node while it is in the published tree.
        None here."""
        return ()

    def as_number(self, n):
        if type(n) not in (int, float, Decimal):
            raise TypeError(f'{n!r} is not a number')
        return n

    def trigger_stl(self):
        self._prepare()
        logger.info('Triggering children')
        for child in self.children:
            child.trigger_stl()
        logger.info('Generating stl')
        self.generate_stl()

    @property
    def _stl_generation_locked(self):
        try:
            fh = open(self.lock_file)
        except FileNotFoundError:
            return False

        try:
            pid = int(fh.read())
        except ValueError:
            return False

        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            # No permission to signal the process, but it does exist.
            return True

    def generate_stl(self):
        """Make this node's STL current.

        Nothing when it is current, the node is not rigid or another
        process holds its render lock. A leaf whose tool runs in a
        subprocess starts it here and raises `StlRenderStart`; otherwise a
        rigid node's STL is its materialization's, and one still not
        current after it is refused, naming the node, before any process
        is started (`ArtifactNotProduced`).
        """
        if self._up_to_date(self.stl_file):
            return logger.info('STL up to date')
        if not self.rigid:
            return logger.info('Non rigid node, no STL to generate')
        if self._stl_generation_locked:
            return logger.info('Cannot generate, locked')
        raise ArtifactNotProduced(self)

    ##############################################
    # Child naming (skill-repo improvements.md #16)
    #
    # Two children of the same class under one parent used to collide
    # in the viewer's name-addressed tree, because node.name defaulted
    # to the class name for every instance. The fix: a child's name is
    # derived from the attribute name the PARENT instance holds it
    # under -- introspected off the parent's __dict__ -- unless an
    # explicit name= was given (that always wins) or the child cannot
    # be found in the parent's __dict__ at all (then it receives its
    # class-name fallback afresh).
    def _link_child(self, child, name_index=None):
        """Link `child` to this node as its parent, and derive its
        name from the attribute holding it. Called from the same spot
        the tree links parent/child today (InternalNode.present) and
        from the shared viewer serializer, which walks render() output
        directly without a full assemble(). Idempotent: re-deriving
        the same attribute mapping twice (e.g. a second assemble())
        always recomputes the identical name -- it overwrites rather
        than appends, so nothing stacks."""
        child._parent = self
        if child._explicit_name:
            return
        found = (self._attr_name_for(child) if name_index is None
                 else name_index.get(id(child)))
        child.name = found if found is not None else type(child).__name__

    def _link_children(self, children):
        """Link one sibling batch from one parent-attribute snapshot."""
        if not children:
            return
        name_index = self._child_name_index()
        for child in children:
            self._link_child(child, name_index)

    def _child_name_index(self):
        """Map child identity to its name from one attribute snapshot.

        Public direct attributes are indexed first, in insertion order, so
        they beat every sequence alias.  Public list/tuple contents are
        copied while taking the snapshot and indexed second, also first-win.
        The copy fixes the naming observation for the whole sibling batch if
        recursive user code later mutates the live sequence.
        """
        attributes = []
        for attr, value in self.__dict__.items():
            if attr.startswith('_') or attr == 'children':
                continue
            members = tuple(value) if isinstance(value, (list, tuple)) else ()
            attributes.append((attr, value, members))

        found = {}
        for attr, value, _ in attributes:
            found.setdefault(id(value), attr)
        for attr, _, members in attributes:
            for index, item in enumerate(members):
                found.setdefault(id(item), f'{attr}-{index}')
        return found

    def _attr_name_for(self, child):
        """The attribute name (or `<attr>-<index>` for a list/tuple
        member) under which `self.__dict__` holds `child`, scanned in
        definition order. A plain attribute is always preferred over a
        list/tuple membership, even if the list hit comes first in
        definition order (two passes, not one). Private attributes
        (leading underscore) are skipped, and so is `children`, the
        framework's own linked list (InternalNode.present): an
        assembly's rest render is kept and returned again, so the
        same instances are in that list on every later link and would
        otherwise be renamed `children-<index>`. Returns None if
        `child` isn't referenced by any (non-private) attribute at
        all."""
        return self._child_name_index().get(id(child))

    ##############################################
    # Transformations that can be applied to Node
    # model or mesh
    def rotate(self, angle, axis):
        # Deferred for the same reason as trimesh in cached_base_mesh, and
        # to the same end: operations.py imports trimesh at ITS module
        # scope, so importing it from here at module scope would import the
        # mesh library through the back door and undo the deferral above.
        from .operations import Rotation
        _place_operation(self, Rotation(angle, axis, self))
        return self

    def translate(self, translation):
        from .operations import Translation
        _place_operation(self, Translation(translation, self))
        return self

    def base_mesh(self):
        """The node's geometry in its OWN frame, as a fresh mutable copy.

        The one seam every framed view goes through -- `mesh` here, and
        the test runner's `_mesh_in_frame`, which needs the same geometry
        in the solid frame instead. A node kind whose geometry is not a
        cached artifact overrides this single method rather than each
        framing separately: a flexible leaf (`FlexibleNode`) evaluates
        its current binding here, because it has no cached rigid STL to
        read and its shape is not time-invariant.
        """
        return cached_base_mesh(self.stl_file).copy()

    @property
    def mesh(self):
        """The node's mesh in WORLD coordinates: its own operations
        applied first, then each ancestor's, up the assembled tree —
        the same composition the viewer renders. The base geometry is
        loaded once per strong artifact observation (see
        ``cached_base_mesh``) and
        always returned as a fresh COPY with a single composed world
        matrix applied (see _compose_world_matrix) -- callers are free
        to mutate the result; the cached base mesh never is."""
        mesh = self.base_mesh()
        mesh.apply_transform(_compose_world_matrix(self))
        return mesh

    def build_stls(node):
        while True:
            try:
                node.trigger_stl()
                return
            except StlRenderStart as job:
                job.wait()

    def save_checkpoint(self):
        """Sets a checkpoint on self.operations, so that state can
        be restored to that point"""
        self.checkpoint = len(self.operations)

    def restore_checkpoint(self):
        """Restore the state of self.operations, and return the
        discarded operations, in reverse order"""
        to_revert = self.operations[self.checkpoint:]
        self.operations = self.operations[:self.checkpoint]
        return reversed(to_revert)


    def _up_to_date(self, path, sources=None):
        """Exact artifact equality guarded by every source's metadata.

        `sources` names the tracked set to answer over, defaulting to
        this node's own. A marking's artifact is checked here, over its
        own set, through exactly this predicate and exactly this
        producer-recipe hook -- so the solid's currency and a decal's
        are one piece of code answering two questions, and neither can
        drift from the other.

        Equality and not tolerance: a window wide enough to absorb a
        filesystem's quantum is exactly a window in which a real edit
        becomes invisible, and ADR-033 ranks a stale model above a
        spurious rebuild for good reason.

        A matching maximum alone loses information about older contributors,
        so the settled path also requires the source-set fingerprint recorded
        when the artifact was written. This stats sources and reads one small
        sidecar, but does not open source contents. Any disagreement invokes
        the existing stronger content proof.
        """
        if sources is None:
            sources = self.files
        if not os.path.exists(path):
            return False
        expected_recipe = self._artifact_recipe(path)
        if (expected_recipe is not None
                and currency.recorded_recipe(path) != expected_recipe):
            return False
        artifact_mtime_ns = os.stat(path).st_mtime_ns
        node_mtime_ns = self._tracked_mtime_ns(sources)
        fingerprint = self._tracked_fingerprint(sources)
        if (fingerprint is not None
                and artifact_mtime_ns == node_mtime_ns
                and currency.recorded_fingerprint(path) == fingerprint):
            return True
        return self._content_verified(path, fingerprint, sources)

    def _content_verified(self, path, fingerprint=None, sources=None):
        """Whether `path` was produced from the sources that are here now.

        The timestamp or contributor fingerprint moved -- a clone, a branch
        switch, a stash pop, a copy, a formatter rewriting a file byte for
        byte, or an edit hidden below the maximum mtime. If the digest
        recorded when this artifact was written is the digest of the
        sources on disk, then re-deriving it would reproduce it, which is
        a strictly stronger claim than the equality that just failed.

        The record says which rule its digest was taken under (design.md
        D8, D9): a current-rule (version 4) record is compared with the
        current digest, exactly as before this change; a previous-rule
        record (version 2, 3, or the legacy digest-only form) is compared
        with ADR-071's digest of the sources now present, and only verifies
        when, beside that match, ADR-071's rule left out nothing the
        current rule retains (`_previous_rule_carries`) -- otherwise the
        previous match says nothing about what THIS rule would keep, and
        the artifact is rebuilt. Either way a match re-records the
        artifact's CURRENT digest, so a settled build directory migrates
        to version 4 without ever re-deriving geometry for it.

        Anything less says no: no record, an unrecognised version, an
        unreadable source, or any disagreement at all. The artifact is
        then rebuilt exactly as it always was.

        The restamp is a deliberate side effect inside a predicate, and it
        is the same `os.utime` a build performs: it moves the artifact
        onto the fast path so no later build pays for this again. It is
        best effort, and the answer does not depend on it -- where the
        filesystem cannot store the exact stamp, the artifact is still
        current for this build on the strength of the digest, and the
        fallback is simply consulted again next time.
        """
        if sources is None:
            sources = self.files
        recorded = currency.recorded_digest(path)
        if recorded is None:
            return False
        rule = currency.recorded_rule(path)
        if rule == 'current':
            digest = self._tracked_digest(sources)
            if digest is None or digest != recorded:
                return False
        elif rule == 'previous':
            previous = self._tracked_previous_digest(sources)
            if (previous is None or previous != recorded
                    or not self._previous_rule_carries(sources)):
                return False
            digest = self._tracked_digest(sources)
            if digest is None:
                return False
        else:
            return False
        currency.restamp(path, self._tracked_mtime_ns(sources))
        if fingerprint is None:
            fingerprint = self._tracked_fingerprint(sources)
        currency.record(path, digest, fingerprint,
                        self._artifact_recipe(path))
        return True

    ##############################################
    # Markings: what this part CARRIES, and is not made of

    def marking_file(self, name):
        """The artifact of the marking declared as `name`.

        Beside the part's own `.stl` and under the same basename, with
        the attribute name in the path, so two markings on one part
        never collide and the file says which declaration wrote it.
        """
        return f'{self.basepath}.marking-{name}.stl'

    def declared_markings(self):
        """Every marking this node's class declares, by attribute, in
        declaration order.

        Memoized per INSTANCE, under a private key the child-naming scan
        already skips: an instance's class never changes, `_up_to_date`
        asks on every artifact of every node, and a develop-mode reload
        builds new instances of the reloaded class.
        """
        cached = self.__dict__.get('_markings')
        if cached is None:
            cached = self.__dict__['_markings'] = declared_markings(
                type(self))
        return cached

    def marking_sources(self, marking):
        """What a marking's artifact is derived from: this node's own
        tracked sources TOGETHER WITH the artwork file.

        The artwork is deliberately not in `node.files`. Putting it
        there would be the one-line version of this feature and would
        break the invariant it exists for: `node.files` is what
        `mtime_ns`, `source_digest` and `source_fingerprint` are
        computed over, so an artwork edit would invalidate the STL, the
        BREP, every artifact the node keeps and, through the parent's
        union, every ancestor.
        """
        artwork = marking.artwork.resolved
        return self.files | ({artwork} if artwork else set())

    def marking_tolerance(self):
        """The precision a decal of this part is meshed at: the part's
        own declared linear deflection where it declares one, and the
        framework's default where it does not (an `StlNode` declares
        none)."""
        return getattr(self, 'linear_deflection', DEFAULT_DEFLECTION)

    def marking_mtime_ns(self, marking):
        """The stamp a marking's artifact carries: the maximum over its
        own tracked set, so an artwork edit moves it and the node's own
        stamp stays where it was."""
        return self._tracked_mtime_ns(self.marking_sources(marking))

    def marking_mtime(self, marking):
        """The same stamp as the float the document records, derived the
        way `mtime` is derived from `mtime_ns` so the two can never
        disagree about how a nanosecond becomes a second."""
        return _seconds(self.marking_mtime_ns(marking))

    def _build_markings(self):
        """Write every marking of this node that is not already the file
        its sources would produce.

        Never reached for a non-rigid node: a marking is refused on one
        at class creation, so there is nothing to visit.

        Reducing a stale marking's artwork needs the `build123d` extra (the
        markings' artwork seam); without it the refusal is raised again
        naming this part's class, the marking and its artwork, before any
        marking artifact is written. A current marking resolves no reducer.
        """
        for name, marking in self.declared_markings().items():
            path = self.marking_file(name)
            sources = self.marking_sources(marking)
            if self._up_to_date(path, sources):
                continue
            try:
                content = marking.mesh_bytes(self.marking_tolerance())
            except ExtraUnavailable as absent:
                raise ExtraUnavailable(
                    absent.extra,
                    f'marking {name} of {type(self).__qualname__} '
                    f'(artwork {marking.artwork.path})',
                    absent.name) from absent
            _atomic_write_bytes(
                path, content, self._tracked_mtime_ns(sources),
                self._tracked_digest(sources),
                self._tracked_fingerprint(sources),
                self._artifact_recipe(path),
            )
            logger.info('%s generated with %s!', path,
                        _seconds(self._tracked_mtime_ns(sources)))

    def _artifact_recipe(self, path):
        """Private producer revision expected for an affected artifact.

        A marking artifact records one, because the rule that produced
        it is not entirely in its sources: a part that declares no
        `linear_deflection` is meshed at a framework default that lives
        in the framework and in no project file, so without this,
        changing that default -- or the meshing rule itself -- would
        leave every existing decal certified current and go on serving
        chords where the new rule wants arcs. Every other artifact
        defers to `super()` and records nothing, as it always has.
        """
        # The prefix test first, so the common path -- the STL, the
        # BREP, every kept artifact, asked about on every currency check
        # of every node -- costs one string comparison and enumerates
        # nothing.
        if (path.startswith(f'{self.basepath}.marking-')
                and path in self._marking_files()):
            return f'marking-svg-v1:{self.marking_tolerance()}'
        return None

    def _marking_files(self):
        """The artifact of every marking still declared.

        By the declarations rather than by the path shape: the artifact
        of a marking whose declaration was deleted is not this node's to
        vouch for, and the build's sweep removes it.
        """
        return {self.marking_file(name)
                for name in self.declared_markings()}

    @property
    def geometry_recipe(self):
        """Stable ingredient revision used by enclosing fusion recipes."""
        return f'{type(self).__module__}.{type(self).__qualname__}:native-v1'

    def _make_build_dirs(self):
        # The build directory is absolute once anchored on the project root,
        # so create the whole chain at once rather than walking it.
        os.makedirs(self.build_dir, exist_ok=True)


class ArtifactNotProduced(RuntimeError):
    """A rigid node whose STL is not current after its materialization: it
    published nothing, and no tool of the core produces it in its place."""

    def __init__(self, node):
        self.node = node
        super().__init__(
            f'node {node.name} ({type(node).__qualname__}) produced no STL: '
            f'its materialization published nothing at {node.stl_file}')


class StlRenderStart(Exception):

    def __init__(self, proc, stl_file, temporary_file, mtime_ns, lock_file,
                 digest=None, fingerprint=None):
        super().__init__()
        self.proc = proc
        self.stl_file = stl_file
        self.temporary_file = temporary_file
        self.mtime_ns = mtime_ns
        self.lock_file = lock_file
        # The source record this render was started from, carried across the
        # subprocess so finish() can vouch for what it publishes. Read
        # when the render began, not when it ended: an edit that lands
        # mid-render must not be recorded as the thing that produced
        # this artifact.
        self.digest = digest
        self.fingerprint = fingerprint

    @property
    def mtime(self):
        return _seconds(self.mtime_ns)

    def finish(self):
        os.utime(self.temporary_file, ns=(time.time_ns(), self.mtime_ns))
        currency.publish(self.temporary_file, self.stl_file, self.digest,
                         self.fingerprint)
        logger.info(f"{self.stl_file} generated with {self.mtime}!")
        if os.path.exists(self.lock_file):
            os.remove(self.lock_file)

    def _discard(self):
        """Remove the private files of a render that cannot be published."""
        for path in (self.temporary_file, self.lock_file):
            try:
                os.remove(path)
            except FileNotFoundError:
                pass

    def wait(self, checkpoint=None):
        logger.info(f"waiting for {self.stl_file} ...")
        changed = None
        if checkpoint is not None:
            try:
                checkpoint(label='render_wait_pre')
            except Exception as error:
                # The subprocess is already running.  Reap it before carrying
                # the source-change outcome out, but never publish its output.
                changed = error
        returncode = self.proc.wait()
        if changed is not None:
            self._discard()
            raise changed
        if returncode:
            self._discard()
            raise CalledProcessError(returncode, self.proc.args)
        if checkpoint is not None:
            try:
                checkpoint(label='render_wait_post')
            except Exception:
                self._discard()
                raise
        logger.info(f"{self.stl_file} done!")
        self.finish()
