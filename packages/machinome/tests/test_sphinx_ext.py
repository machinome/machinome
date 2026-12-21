# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Tests for the Sphinx extension (machinome.sphinx): the
``.. machinome::`` directive embeds a `machinome export` directory in the
built HTML as an <iframe> onto the widget's index.html.

The tests build tiny Sphinx projects in a temp dir against a fake
export directory -- no OpenSCAD or npm artifacts are needed."""

import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from sphinx.testing.util import SphinxTestApp
    HAS_SPHINX = True
except ImportError:
    HAS_SPHINX = False


CONF_PY = """
extensions = ['machinome.sphinx']
"""


@unittest.skipUnless(HAS_SPHINX, 'sphinx not installed')
class SphinxExtBaseTest(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.srcdir = os.path.join(self.root, 'source')
        self.builddir = os.path.join(self.root, 'build')
        os.makedirs(self.srcdir)
        with open(os.path.join(self.srcdir, 'conf.py'), 'w') as fh:
            fh.write(CONF_PY)

    def write_doc(self, name, content):
        path = os.path.join(self.srcdir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w') as fh:
            fh.write(content)

    def make_export(self, relpath, widget=True):
        """A fake `machinome export` output directory under srcdir."""
        export_dir = os.path.join(self.srcdir, relpath)
        models = os.path.join(export_dir, 'models')
        os.makedirs(models, exist_ok=True)
        manifest = {
            'format': 'machinome-export',
            'version': 1,
            'animation': {'fps': 30, 'frames': 360},
            'root': {'name': 'part', 'type': 'Machinome',
                     'color': None, 'operations': [],
                     'model': 'models/part.stl'},
        }
        with open(os.path.join(export_dir, 'manifest.json'), 'w') as fh:
            json.dump(manifest, fh)
        with open(os.path.join(models, 'part.stl'), 'w') as fh:
            fh.write('solid part\nendsolid part\n')
        if widget:
            with open(os.path.join(export_dir, 'index.html'), 'w') as fh:
                fh.write('<html>widget page</html>')
            with open(os.path.join(export_dir, 'machinome-viewer.js'),
                      'w') as fh:
                fh.write('// bundle')
        return export_dir

    def build(self):
        """Runs a full HTML build, returning accumulated warnings.
        SphinxTestApp (rather than plain Sphinx) restores docutils'
        global node registrations on cleanup, so several builds can
        run in one test process without cross-talk warnings."""
        warnings = io.StringIO()
        app = SphinxTestApp(
            srcdir=Path(self.srcdir), builddir=Path(self.builddir),
            status=io.StringIO(), warning=warnings,
        )
        try:
            app.build()
        finally:
            app.cleanup()
        self.outdir = str(app.outdir)
        return warnings.getvalue()

    def html(self, name='index.html'):
        with open(os.path.join(self.outdir, name)) as fh:
            return fh.read()


@unittest.skipUnless(HAS_SPHINX, 'sphinx not installed')
class ManifestFormatSyncTest(unittest.TestCase):

    def test_extension_constant_matches_core(self):
        # machinome.sphinx duplicates the constant so it imports
        # without the CAD stack -- they must never drift apart
        from machinome import sphinx as ext
        from machinome.core import export as core
        self.assertEqual(ext.MANIFEST_FORMAT, core.MANIFEST_FORMAT)


class DirectiveTest(SphinxExtBaseTest):

    def test_emits_iframe_and_copies_export(self):
        self.make_export('spinner_export')
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
        ))

        warnings = self.build()

        self.assertEqual(warnings, '')
        html = self.html()
        self.assertIn('<iframe', html)
        self.assertIn('src="_machinome/spinner_export/index.html"',
                      html)
        # the viewer shows its full-screen control only where the frame
        # permits full screen (allow-embedded-fullscreen)
        self.assertIn('allowfullscreen', html)

        copied = os.path.join(self.outdir, '_machinome',
                              'spinner_export')
        for name in ('manifest.json', 'index.html', 'machinome-viewer.js',
                     os.path.join('models', 'part.stl')):
            self.assertTrue(
                os.path.exists(os.path.join(copied, name)),
                f'{name} not copied to output',
            )

    def test_default_height_is_applied(self):
        self.make_export('spinner_export')
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
        ))

        self.build()

        self.assertIn('height: 480px', self.html())

    def test_height_option(self):
        self.make_export('spinner_export')
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
            '   :height: 300px\n'
        ))

        self.build()

        self.assertIn('height: 300px', self.html())

    def test_time_is_elapsed_seconds(self):
        """Ruling 10: `:t:` is elapsed seconds, the machine run from rest
        to that instant, and goes verbatim into the page's `?t=`."""
        self.make_export('spinner_export')
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
            '   :t: 2.5\n'
        ))

        warnings = self.build()

        self.assertEqual(warnings, '')
        self.assertIn(
            'src="_machinome/spinner_export/index.html?t=2.5"',
            self.html(),
        )

    def test_autoplay_is_refused_naming_what_to_write(self):
        """A machine runs from the moment it is loaded: `:autoplay:` is
        gone, and an instant is `:t:`."""
        self.make_export('spinner_export')
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
            '   :autoplay: no\n'
        ))

        warnings = self.build()

        self.assertIn(':autoplay:', warnings)
        self.assertIn('runs from the moment it is loaded', warnings)
        self.assertIn(':t:', warnings)
        self.assertNotIn('autoplay=0', self.html())

    def test_document_in_subdirectory_gets_relative_src(self):
        self.make_export('spinner_export')
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. toctree::\n\n'
            '   sub/page\n'
        ))
        self.write_doc('sub/page.rst', (
            'Page\n====\n\n'
            '.. machinome:: /spinner_export\n'
        ))

        warnings = self.build()

        self.assertEqual(warnings, '')
        self.assertIn(
            'src="../_machinome/spinner_export/index.html"',
            self.html(os.path.join('sub', 'page.html')),
        )

    def test_two_directives_share_one_copy(self):
        self.make_export('spinner_export')
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n\n'
            '.. machinome:: spinner_export\n'
            '   :t: 0.5\n'
        ))

        warnings = self.build()

        self.assertEqual(warnings, '')
        self.assertEqual(self.html().count('<iframe'), 2)
        exports = os.listdir(os.path.join(self.outdir, '_machinome'))
        self.assertEqual(exports, ['spinner_export'])


class DirectiveErrorTest(SphinxExtBaseTest):

    def test_missing_export_dir_warns_with_hint(self):
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: not_there\n'
        ))

        warnings = self.build()

        self.assertIn('not_there', warnings)
        self.assertIn('machinome export', warnings)

    def test_directory_without_manifest_warns(self):
        os.makedirs(os.path.join(self.srcdir, 'not_an_export'))
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: not_an_export\n'
        ))

        warnings = self.build()

        self.assertIn('manifest.json', warnings)

    def test_invalid_time_option_warns(self):
        self.make_export('spinner_export')
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
            '   :t: -1\n'
        ))

        warnings = self.build()

        self.assertIn('t', warnings)
        self.assertNotIn('?t=-1', self.html())


def web_viewer():
    """The web viewer, as the extension asks the seam for it."""
    import machinome.viewer as viewers
    return viewers.viewer('web')


class WidgetlessExportTest(SphinxExtBaseTest):
    """Exports made with --no-widget: the extension completes them
    from the files the web viewer embeds, asked through the seam, at build
    time."""

    def embedding(self, bundle, index):
        web = web_viewer()
        return (patch.object(web, 'describe', return_value={}),
                patch.object(web, 'files', return_value={
                    'index.html': Path(index),
                    'machinome-viewer.js': Path(bundle)}))

    def fake_widget(self):
        widget_dir = os.path.join(self.root, 'widget')
        os.makedirs(widget_dir)
        bundle = os.path.join(widget_dir, 'machinome-viewer.js')
        index = os.path.join(widget_dir, 'index.html')
        with open(bundle, 'w') as fh:
            fh.write('// package bundle')
        with open(index, 'w') as fh:
            fh.write('<html>package page</html>')
        return bundle, index

    def test_completed_from_package(self):
        self.make_export('spinner_export', widget=False)
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
        ))
        bundle, index = self.fake_widget()

        described, files = self.embedding(bundle, index)
        with described, files:
            warnings = self.build()

        self.assertEqual(warnings, '')
        copied = os.path.join(self.outdir, '_machinome',
                              'spinner_export')
        with open(os.path.join(copied, 'machinome-viewer.js')) as fh:
            self.assertEqual(fh.read(), '// package bundle')
        with open(os.path.join(copied, 'index.html')) as fh:
            self.assertEqual(fh.read(), '<html>package page</html>')

    def test_export_widget_wins_over_package(self):
        self.make_export('spinner_export', widget=True)
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
        ))
        bundle, index = self.fake_widget()

        described, files = self.embedding(bundle, index)
        with described, files:
            self.build()

        copied = os.path.join(self.outdir, '_machinome',
                              'spinner_export')
        with open(os.path.join(copied, 'machinome-viewer.js')) as fh:
            self.assertEqual(fh.read(), '// bundle')

    def test_no_widget_anywhere_warns_with_the_install_hint(self):
        self.make_export('spinner_export', widget=False)
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
        ))

        import machinome.viewer as viewers
        with patch.object(viewers, 'viewer',
                          side_effect=viewers.absent('web')):
            warnings = self.build()

        self.assertIn('machinome: the web viewer needs machinome.viewer.web, '
                      'which is not installed; install it with \'pip install '
                      '"machinome[viewer]"\'', warnings)

    def test_a_viewer_without_its_bundle_warns_with_its_remedy(self):
        self.make_export('spinner_export', widget=False)
        self.write_doc('index.rst', (
            'Test\n====\n\n'
            '.. machinome:: spinner_export\n'
        ))

        with patch.object(web_viewer(), 'describe',
                          side_effect=FileNotFoundError(
                              'Viewer bundle not found at /x.js. A source '
                              'checkout builds it')):
            warnings = self.build()

        self.assertIn('machinome: Viewer bundle not found at /x.js. A '
                      'source checkout builds it', warnings)
