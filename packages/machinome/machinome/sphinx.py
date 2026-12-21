# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Sphinx extension embedding `machinome export` output in documentation.

Add ``'machinome.sphinx'`` to ``extensions`` in conf.py, then::

    .. machinome:: path/to/export_dir
       :height: 300px
       :t: 2.5

The argument is a directory produced by ``machinome export`` (relative to
the current document, or to the source dir with a leading ``/``). The
directory is copied into the build output and embedded as an <iframe>
onto the widget's index.html; ``:t:`` is elapsed seconds, the machine
run from rest to that instant. ``:autoplay:`` is refused: a machine runs
from the moment it is loaded.

Exports made with ``--no-widget`` are completed at build time from the
files the web viewer embeds, asked through the framework's seam of viewers
(``machinome.viewer``), so committed exports only need to carry
manifest.json and models/.
"""

import html
import json
import math
import os
import re
import shutil

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.util import logging
from sphinx.util.docutils import SphinxDirective
from sphinx.util.osutil import relative_uri

from machinome import __version__
from machinome import viewer as viewers

logger = logging.getLogger(__name__)

# Kept in sync with machinome.core.export.MANIFEST_FORMAT (asserted
# by tests); duplicated so the extension imports without the CAD stack
MANIFEST_FORMAT = 'machinome-export'

# Directory under the HTML output where exports are copied
OUTPUT_DIR = '_machinome'

WIDGET_FILES = ('index.html', 'machinome-viewer.js')

DEFAULT_HEIGHT = '480px'


def _time(argument):
    value = float(argument)
    if not (math.isfinite(value) and value >= 0):
        raise ValueError('expected elapsed seconds, a finite number not '
                         'below 0')
    # The original string goes verbatim into the query string
    return argument.strip()


def _autoplay(argument):
    """`:autoplay:`, refused naming what to write. Spelled here and not
    in the simulation's table of refusals: the extension imports nothing
    of the framework but its seam of viewers."""
    raise ValueError(':autoplay: is refused: a machine runs from the '
                     'moment it is loaded, and nothing plays it. For one '
                     'instant write `:t: SECONDS`, elapsed seconds from '
                     'rest.')


def _height(argument):
    value = directives.length_or_unitless(argument)
    if re.fullmatch(r'\d+(\.\d+)?', value):
        value += 'px'
    return value


class machinome_iframe(nodes.General, nodes.Element):
    pass


class Machinome(SphinxDirective):
    """Embeds a `machinome export` directory as an <iframe>."""

    required_arguments = 1
    option_spec = {
        'height': _height,
        't': _time,
        'autoplay': _autoplay,
    }

    def run(self):
        rel_path, abs_path = self.env.relfn2path(self.arguments[0])

        if not os.path.isdir(abs_path):
            raise self.error(
                f'machinome: no export directory at "{rel_path}". '
                'Generate it with: machinome export <node.py> -o '
                f'{rel_path}'
            )

        manifest_path = os.path.join(abs_path, 'manifest.json')
        if not os.path.isfile(manifest_path):
            raise self.error(
                f'machinome: "{rel_path}" has no manifest.json -- '
                'not a `machinome export` output directory'
            )
        try:
            with open(manifest_path) as fh:
                manifest = json.load(fh)
        except ValueError:
            manifest = None
        if not isinstance(manifest, dict) \
           or manifest.get('format') != MANIFEST_FORMAT:
            raise self.error(
                f'machinome: {rel_path}/manifest.json is not a '
                f'"{MANIFEST_FORMAT}" manifest'
            )

        self.warn_unreadable(rel_path, manifest)

        # Rebuild this document when the export is regenerated
        self.env.note_dependency(os.path.join(rel_path, 'manifest.json'))

        dest = re.sub(r'[^\w.-]+', '-', rel_path)
        exports = getattr(self.env, 'machinome_exports', None)
        if exports is None:
            exports = self.env.machinome_exports = {}
        info = exports.setdefault(
            dest, {'path': abs_path, 'docnames': set()},
        )
        if info['path'] != abs_path:
            raise self.error(
                f'machinome: exports "{info["path"]}" and '
                f'"{abs_path}" both map to output name "{dest}"'
            )
        info['docnames'].add(self.env.docname)

        params = []
        if 't' in self.options:
            params.append(f't={self.options["t"]}')

        node = machinome_iframe(
            docname=self.env.docname,
            dest=dest,
            query='?' + '&'.join(params) if params else '',
            height=self.options.get('height', DEFAULT_HEIGHT),
        )
        return [node]

    def warn_unreadable(self, rel_path, manifest):
        """Warn, without failing the build, about an embedded export the
        installed viewer cannot render.

        The export is a COMMITTED artifact the documentation build does
        not produce and cannot change, and the embedded widget refuses
        such a document in the page, visibly; this is what tells the
        author why, at build time, without failing a docs build over an
        artifact it does not own. The version is read off the manifest
        this directive already opened, and no CAD runtime is loaded to
        do it.
        """
        version = manifest.get('version')
        if not isinstance(version, int):
            return
        try:
            rendered = viewers.require(
                'web', 'embed', 'machinome.sphinx').document_versions()
        except (ImportError, LookupError, RuntimeError, OSError):
            # No viewer to embed and nothing to say about what it reads;
            # `copy_exports` reports the missing viewer where it matters.
            return
        if version in rendered:
            return
        logger.warning(
            f'machinome: the export "{rel_path}" declares document '
            f'version {version}, and the installed viewer renders '
            f'{", ".join(str(one) for one in rendered)}. The embedded '
            f'widget will refuse it in the page. The export is a '
            f'committed artifact this build does not produce: regenerate '
            f'it with a viewer that renders it, or install one.')


def visit_machinome_iframe(self, node):
    page = f'{OUTPUT_DIR}/{node["dest"]}/index.html'
    src = relative_uri(
        self.builder.get_target_uri(node['docname']), page,
    ) + node['query']
    self.body.append(
        f'<iframe src="{html.escape(src)}" '
        f'style="width: 100%; height: {node["height"]}; border: 0;" '
        'loading="lazy" allowfullscreen></iframe>\n'
    )
    raise nodes.SkipNode


def skip_node(self, node):
    raise nodes.SkipNode


def copy_exports(app):
    """html-collect-pages: copies every referenced export into the
    output, completing widget files from the package if the export
    was made with --no-widget."""
    exports = getattr(app.env, 'machinome_exports', {})
    for dest, info in exports.items():
        target = os.path.join(app.outdir, OUTPUT_DIR, dest)
        shutil.copytree(info['path'], target, dirs_exist_ok=True)
        _complete_widget(target)
    return []


def _complete_widget(target):
    missing = [
        name for name in WIDGET_FILES
        if not os.path.exists(os.path.join(target, name))
    ]
    if not missing:
        return
    # The web viewer, the one that embeds, asked through the seam: absent,
    # without its bundle or with a stale one, it is one warning, which a
    # documentation build run with -W turns into a failure naming the
    # remedy.
    try:
        web = viewers.require('web', 'embed', 'machinome.sphinx')
        web.describe()
    except (ImportError, LookupError, RuntimeError, OSError) as error:
        logger.warning(f'machinome: {error}')
        return
    sources = web.files()
    for name in missing:
        shutil.copy2(sources[name], os.path.join(target, name))


def purge_exports(app, env, docname):
    exports = getattr(env, 'machinome_exports', {})
    for dest in list(exports):
        exports[dest]['docnames'].discard(docname)
        if not exports[dest]['docnames']:
            del exports[dest]


def merge_exports(app, env, docnames, other):
    exports = getattr(env, 'machinome_exports', None)
    if exports is None:
        exports = env.machinome_exports = {}
    for dest, info in getattr(other, 'machinome_exports', {}).items():
        target = exports.setdefault(
            dest, {'path': info['path'], 'docnames': set()},
        )
        target['docnames'].update(info['docnames'])


def setup(app):
    app.add_directive('machinome', Machinome)
    app.add_node(
        machinome_iframe,
        # override: docutils registers visitors globally, so a second
        # Sphinx app in the same process (tests) would warn otherwise
        override=True,
        html=(visit_machinome_iframe, None),
        latex=(skip_node, None),
        text=(skip_node, None),
        man=(skip_node, None),
        texinfo=(skip_node, None),
    )
    app.connect('env-purge-doc', purge_exports)
    app.connect('env-merge-info', merge_exports)
    app.connect('html-collect-pages', copy_exports)
    return {
        'version': __version__,
        'parallel_read_safe': True,
        'parallel_write_safe': True,
    }
