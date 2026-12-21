# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

import io
import os
import sys
import shutil
import logging
import argparse
import tempfile
from unittest import TestCase
from unittest.mock import Mock, patch, MagicMock

from machinome.manager.snapshot import Snapshot, COLORSCHEMES, VIEW_OPTIONS
from machinome.node.openscad.writer import scad_file
from machinome.viewer import CaptureRequest, ViewerError, viewer
from machinome.viewer.openscad import OpenScadViewer
from tests.test_build_lock import lock_is_held


BASEDIR = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = os.path.join(BASEDIR, '_build')

os.environ['SOLID_BUILD_DIR'] = BUILD_DIR

PNG_MAGIC = b'\x89PNG\r\n\x1a\n'


def _is_valid_png(path):
    """A real, non-empty PNG file: exists, has content, and the right magic bytes."""
    if not os.path.isfile(path):
        return False
    if os.path.getsize(path) == 0:
        return False
    with open(path, 'rb') as f:
        return f.read(len(PNG_MAGIC)) == PNG_MAGIC


def _env_without_display():
    env = os.environ.copy()
    env.pop('DISPLAY', None)
    return env


def presenting(snapshot, node):
    """A stand-in for `_load_and_prepare_node` that loads `node` and has
    the chosen viewer present it as the OpenSCAD viewer does: the root
    itself is what it captures."""
    def prepared():
        snapshot.presented = node
        return node
    return prepared


class SnapshotImgsizeValidationTest(TestCase):
    """Test _validate_imgsize method for various formats"""

    def setUp(self):
        self.snapshot = Snapshot()

    def test_valid_imgsize_1920x1080(self):
        self.assertTrue(self.snapshot._validate_imgsize('1920x1080'))

    def test_valid_imgsize_800x600(self):
        self.assertTrue(self.snapshot._validate_imgsize('800x600'))

    def test_valid_imgsize_3840x2160(self):
        self.assertTrue(self.snapshot._validate_imgsize('3840x2160'))

    def test_valid_imgsize_uppercase_X(self):
        self.assertTrue(self.snapshot._validate_imgsize('1920X1080'))

    def test_invalid_imgsize_no_separator(self):
        self.assertFalse(self.snapshot._validate_imgsize('1920'))

    def test_invalid_imgsize_wrong_separator(self):
        self.assertFalse(self.snapshot._validate_imgsize('1920:1080'))

    def test_invalid_imgsize_text(self):
        self.assertFalse(self.snapshot._validate_imgsize('invalid'))

    def test_invalid_imgsize_zero_width(self):
        self.assertFalse(self.snapshot._validate_imgsize('0x1080'))

    def test_invalid_imgsize_zero_height(self):
        self.assertFalse(self.snapshot._validate_imgsize('1920x0'))

    def test_invalid_imgsize_negative(self):
        self.assertFalse(self.snapshot._validate_imgsize('-100x100'))

    def test_invalid_imgsize_float(self):
        self.assertFalse(self.snapshot._validate_imgsize('100.5x200'))

    def test_invalid_imgsize_empty(self):
        self.assertFalse(self.snapshot._validate_imgsize(''))

    def test_invalid_imgsize_three_parts(self):
        self.assertFalse(self.snapshot._validate_imgsize('100x200x300'))


class SnapshotTimeValidationTest(TestCase):
    """Test --time parameter validation in handle()"""

    def setUp(self):
        self.snapshot = Snapshot()
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)

    def tearDown(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)

    def _make_args(self, time_value):
        """Create mock args with specified time value"""
        args = argparse.Namespace(
            path='dummy/path',
            output='snapshot.png',
            time=time_value,
            camera=None,
            autocenter=False,
            viewall=False,
            imgsize='1920x1080',
            projection='perspective',
            colorscheme='Cornfield',
            render=True,
            preview=False,
            view=None,
        )
        return args

    def test_time_valid_zero(self):
        """Time value 0.0 should be valid"""
        args = self._make_args(0.0)
        # Should not raise or exit for valid time
        mock_node = Mock()
        mock_node.basepath = '/tmp/test'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):
            with patch('machinome.viewer.openscad.run'):
                self.snapshot.handle(args)

    def test_time_valid_one(self):
        """Time value 1.0 should be valid"""
        args = self._make_args(1.0)
        mock_node = Mock()
        mock_node.basepath = '/tmp/test'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):
            with patch('machinome.viewer.openscad.run'):
                self.snapshot.handle(args)

    def test_time_valid_half(self):
        """Time value 0.5 should be valid"""
        args = self._make_args(0.5)
        mock_node = Mock()
        mock_node.basepath = '/tmp/test'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):
            with patch('machinome.viewer.openscad.run'):
                self.snapshot.handle(args)

    def test_time_invalid_negative(self):
        """Negative time value should cause exit"""
        args = self._make_args(-0.1)
        with self.assertRaises(SystemExit) as cm:
            self.snapshot.handle(args)
        self.assertEqual(cm.exception.code, 1)

    def test_time_is_elapsed_seconds_beyond_one(self):
        """Ruling 10: `--time` is elapsed seconds, the machine run from
        rest to that instant; 1.5 and 3600 seconds are instants."""
        for seconds in (1.5, 3600.0):
            with self.subTest(seconds=seconds):
                args = self._make_args(seconds)
                mock_node = Mock()
                mock_node.basepath = '/tmp/test'
                mock_node.kept_artifacts.return_value = ()
                with patch.object(self.snapshot, '_load_and_prepare_node',
                                  side_effect=presenting(self.snapshot,
                                                         mock_node)):
                    with patch('machinome.viewer.openscad.run'):
                        self.snapshot.handle(args)
                self.assertEqual(self.snapshot.time, seconds)

    def test_a_time_that_is_not_finite_is_refused(self):
        for seconds in (float('inf'), float('nan')):
            with self.subTest(seconds=seconds):
                with self.assertRaises(SystemExit) as cm:
                    self.snapshot.handle(self._make_args(seconds))
                self.assertEqual(cm.exception.code, 1)


class SnapshotViewValidationTest(TestCase):
    """Test --view parameter validation"""

    def setUp(self):
        self.snapshot = Snapshot()

    def _make_args(self, view_value):
        """Create mock args with specified view value"""
        args = argparse.Namespace(
            path='dummy/path',
            output='snapshot.png',
            time=0.0,
            camera=None,
            autocenter=False,
            viewall=False,
            imgsize='1920x1080',
            projection='perspective',
            colorscheme='Cornfield',
            render=True,
            preview=False,
            view=view_value,
        )
        return args

    def test_view_valid_axes(self):
        """Valid view option 'axes'"""
        args = self._make_args('axes')
        mock_node = Mock()
        mock_node.basepath = '/tmp/test'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):
            with patch('machinome.viewer.openscad.run'):
                self.snapshot.handle(args)

    def test_view_valid_multiple(self):
        """Valid multiple view options"""
        args = self._make_args('axes,edges,wireframe')
        mock_node = Mock()
        mock_node.basepath = '/tmp/test'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):
            with patch('machinome.viewer.openscad.run'):
                self.snapshot.handle(args)

    def test_view_invalid_option(self):
        """Invalid view option should cause exit"""
        args = self._make_args('invalid_option')
        with self.assertRaises(SystemExit) as cm:
            self.snapshot.handle(args)
        self.assertEqual(cm.exception.code, 1)

    def test_view_invalid_mixed(self):
        """Mix of valid and invalid options should cause exit"""
        args = self._make_args('axes,invalid')
        with self.assertRaises(SystemExit) as cm:
            self.snapshot.handle(args)
        self.assertEqual(cm.exception.code, 1)


class SnapshotCommandBuildingTest(TestCase):
    """Test the OpenSCAD viewer's command construction."""

    def setUp(self):
        self.renderer = OpenScadViewer()
        self.output = 'test_output.png'
        self.mock_node = Mock()
        self.mock_node.basepath = '/tmp/test_node'
        self.mock_node.kept_artifacts.return_value = ()

    def _make_args(self, **kwargs):
        """Create args with defaults that can be overridden"""
        defaults = {
            'camera': None,
            'autocenter': False,
            'viewall': False,
            'imgsize': '1920x1080',
            'projection': 'perspective',
            'colorscheme': 'Cornfield',
            'preview': False,
            'view': None,
        }
        defaults.update(kwargs)
        return CaptureRequest(**defaults)

    def test_default_command(self):
        """Test default command generation"""
        args = self._make_args()
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        self.assertEqual(cmd[0], 'openscad')
        self.assertIn('-o', cmd)
        self.assertIn('test_output.png', cmd)
        self.assertIn('--imgsize', cmd)
        self.assertIn('1920,1080', cmd)
        self.assertIn('--projection', cmd)
        self.assertIn('p', cmd)
        self.assertIn('--colorscheme', cmd)
        self.assertIn('Cornfield', cmd)
        self.assertEqual(cmd[-1], '/tmp/test_node.scad')

    def test_projection_ortho(self):
        """Test ortho projection mapping"""
        args = self._make_args(projection='ortho')
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        idx = cmd.index('--projection')
        self.assertEqual(cmd[idx + 1], 'o')

    def test_projection_perspective(self):
        """Test perspective projection mapping"""
        args = self._make_args(projection='perspective')
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        idx = cmd.index('--projection')
        self.assertEqual(cmd[idx + 1], 'p')

    def test_camera_passthrough(self):
        """Test camera specification is passed through"""
        args = self._make_args(camera='0,0,100,0,0,0,500')
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        self.assertIn('--camera', cmd)
        self.assertIn('0,0,100,0,0,0,500', cmd)

    def test_autocenter_flag(self):
        """Test autocenter flag is added"""
        args = self._make_args(autocenter=True)
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        self.assertIn('--autocenter', cmd)

    def test_viewall_flag(self):
        """Test viewall flag is added"""
        args = self._make_args(viewall=True)
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        self.assertIn('--viewall', cmd)

    def test_preview_flag(self):
        """`--preview` selects OpenSCAD's ThrownTogether previewer, in the
        one-token form OpenSCAD 2021.01 accepts (`--preview arg
        [=throwntogether]`)"""
        args = self._make_args(preview=True)
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        self.assertIn('--preview=throwntogether', cmd)
        self.assertNotIn('--preview', cmd)

    def test_preview_never_takes_the_scad_path_for_its_value(self):
        """Given bare, OpenSCAD's `--preview` takes the next token as its
        value; the `.scad` path is the last token, so what precedes it
        must carry its own value."""
        args = self._make_args(preview=True)
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        self.assertTrue(cmd[-1].endswith('.scad'))
        self.assertEqual(cmd[-2], '--preview=throwntogether')

    def test_view_options(self):
        """Test view options are passed through"""
        args = self._make_args(view='axes,edges')
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        self.assertIn('--view', cmd)
        self.assertIn('axes,edges', cmd)

    def test_colorscheme_metallic(self):
        """Test different colorscheme"""
        args = self._make_args(colorscheme='Metallic')
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        self.assertIn('Metallic', cmd)

    def test_imgsize_conversion(self):
        """Test imgsize WxH is converted to W,H"""
        args = self._make_args(imgsize='800x600')
        cmd = self.renderer.build_command(self.mock_node, args, self.output)

        self.assertIn('800,600', cmd)
        self.assertNotIn('800x600', cmd)


class SnapshotNodePreparationTest(TestCase):
    """Test _load_and_prepare_node method"""

    def setUp(self):
        self.snapshot = Snapshot()
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)

    def tearDown(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)

    def test_load_node_is_called(self):
        """Test that load_node is called with correct path"""
        self.snapshot.path = '/test/path/node.py'
        self.snapshot.time = 0.5

        with patch('machinome.manager.snapshot.load_node') as mock_load:
            mock_node = Mock()
            mock_load.return_value = mock_node

            self.snapshot._load_and_prepare_node()

            mock_load.assert_called_once_with('/test/path/node.py',
                                              overrides=None)

    def test_set_keyframe_is_called(self):
        """Test that set_keyframe is called with correct time"""
        self.snapshot.path = '/test/path/node.py'
        self.snapshot.time = 0.75

        with patch('machinome.manager.snapshot.load_node') as mock_load:
            mock_node = Mock()
            mock_load.return_value = mock_node

            self.snapshot._load_and_prepare_node()

            mock_node.set_keyframe.assert_called_once_with(0.75)

    def test_assemble_is_called(self):
        """The chosen viewer presents the node, through the seam: the
        OpenSCAD viewer is what assembles it (`openscad-out`; the web
        viewer composes no presentation)."""
        self.snapshot.path = '/test/path/node.py'
        self.snapshot.time = 0.0
        self.snapshot.presenter = Mock()

        with patch('machinome.manager.snapshot.load_node') as mock_load:
            mock_node = Mock()
            mock_load.return_value = mock_node

            self.snapshot._load_and_prepare_node()

            self.snapshot.presenter.present.assert_called_once()
            node, build_dir = \
                self.snapshot.presenter.present.call_args.args
            self.assertIs(node, mock_node)
            self.assertTrue(os.path.isabs(build_dir))
            self.assertIs(self.snapshot.presented,
                          self.snapshot.presenter.present.return_value)


class SnapshotErrorHandlingTest(TestCase):
    """Test error handling scenarios"""

    def setUp(self):
        self.snapshot = Snapshot()
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)

    def tearDown(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)

    def _make_args(self, **kwargs):
        defaults = {
            'path': 'dummy/path',
            'output': 'snapshot.png',
            'time': 0.0,
            'camera': None,
            'autocenter': False,
            'viewall': False,
            'imgsize': '1920x1080',
            'projection': 'perspective',
            'colorscheme': 'Cornfield',
            'render': True,
            'preview': False,
            'view': None,
        }
        defaults.update(kwargs)
        return argparse.Namespace(**defaults)

    def test_node_load_failure(self):
        """Test handling of node load failure"""
        args = self._make_args()

        with patch('machinome.manager.snapshot.load_node') as mock_load:
            mock_load.side_effect = Exception("Failed to load node")

            with self.assertRaises(SystemExit) as cm:
                self.snapshot.handle(args)

            self.assertEqual(cm.exception.code, 1)

    def test_openscad_not_found(self):
        """Test handling when OpenSCAD is not found"""
        args = self._make_args()

        mock_node = Mock()
        mock_node.basepath = '/tmp/test'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):
            with patch('machinome.viewer.openscad.run') as mock_run:
                mock_run.side_effect = FileNotFoundError()

                with self.assertRaises(SystemExit) as cm:
                    self.snapshot.handle(args)

                self.assertEqual(cm.exception.code, 1)

    def test_openscad_render_failure(self):
        """Test handling of OpenSCAD render failure"""
        from subprocess import CalledProcessError

        args = self._make_args()

        mock_node = Mock()
        mock_node.basepath = '/tmp/test'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):
            with patch('machinome.viewer.openscad.run') as mock_run:
                error = CalledProcessError(1, 'openscad')
                error.stderr = "Render failed"
                mock_run.side_effect = error

                with patch('sys.stderr', new_callable=io.StringIO) as stderr:
                    with self.assertRaises(SystemExit) as cm:
                        self.snapshot.handle(args)

                self.assertEqual(cm.exception.code, 1)
                self.assertEqual(stderr.getvalue(),
                                 'Error: OpenSCAD rendering failed:\n'
                                 'Render failed\n')

    def test_invalid_imgsize_exits(self):
        """Test that invalid imgsize causes exit"""
        args = self._make_args(imgsize='invalid')

        with self.assertRaises(SystemExit) as cm:
            self.snapshot.handle(args)

        self.assertEqual(cm.exception.code, 1)

    def _output_path(self, name):
        path = os.path.join(tempfile.gettempdir(), name)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        return path

    def test_unopenable_import_stops_the_image(self):
        """OpenSCAD reports it could not open a file the design
        imports: the command exits non-zero, names the file and the
        `.scad`, and leaves no image behind -- even a stale one from an
        earlier, successful run (import-the-artifact-by-path)."""
        output_path = self._output_path(
            'machinome_test_missing_import.png')
        with open(output_path, 'wb') as handle:
            handle.write(b'stale')
        args = self._make_args(output=output_path)

        mock_node = Mock()
        mock_node.basepath = '/tmp/test_missing_import'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):
            stdout = ("WARNING: Can't open import file "
                      "'/tmp/does-not-exist.stl', import() at line 3\n"
                      "Compiling design (CSG Products normalization)...\n")

            with patch('machinome.viewer.openscad.run') as mock_run:
                mock_run.return_value = Mock(
                    returncode=0, stdout=stdout, stderr='')

                with patch('sys.stderr', new_callable=io.StringIO) as stderr:
                    with self.assertRaises(SystemExit) as cm:
                        self.snapshot.handle(args)

        self.assertEqual(cm.exception.code, 1)
        self.assertIn('does-not-exist.stl', stderr.getvalue())
        self.assertIn('test_missing_import.scad', stderr.getvalue())
        self.assertFalse(os.path.exists(output_path))

    def test_clean_render_still_succeeds_and_writes_image(self):
        """A render with nothing to report still writes the image and
        reports success, exactly as before."""
        output_path = self._output_path('machinome_test_clean_render.png')
        args = self._make_args(output=output_path)

        mock_node = Mock()
        mock_node.basepath = '/tmp/test_clean'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):

            stdout = ("Compiling design (CSG Products normalization)...\n"
                      "Geometries in cache: 2\n")

            def _fake_run(command, **kwargs):
                with open(output_path, 'wb') as handle:
                    handle.write(b'\x89PNG\r\n\x1a\n')
                return Mock(returncode=0, stdout=stdout, stderr='')

            with patch('machinome.viewer.openscad.run',
                       side_effect=_fake_run):
                self.snapshot.handle(args)

        self.assertTrue(os.path.exists(output_path))

    def test_unrelated_warning_is_logged_without_failing(self):
        """A warning OpenSCAD reports that is not an unopenable import
        reaches the operator's log; the render still succeeds."""
        output_path = self._output_path(
            'machinome_test_unrelated_warning.png')
        args = self._make_args(output=output_path)

        mock_node = Mock()
        mock_node.basepath = '/tmp/test_warn'
        mock_node.kept_artifacts.return_value = ()
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, mock_node)):

            stdout = "WARNING: Ignoring unknown module 'nonexistent'\n"

            def _fake_run(command, **kwargs):
                with open(output_path, 'wb') as handle:
                    handle.write(b'\x89PNG\r\n\x1a\n')
                return Mock(returncode=0, stdout=stdout, stderr='')

            with patch('machinome.viewer.openscad.run',
                       side_effect=_fake_run):
                with self.assertLogs('viewer.openscad',
                                     level='WARNING') as logs:
                    self.snapshot.handle(args)

        self.assertTrue(any('nonexistent' in message
                            for message in logs.output))
        self.assertTrue(os.path.exists(output_path))


class OpenScadViewerDiagnosticsTest(TestCase):
    """The OpenSCAD viewer's own contract, beneath `machinome snapshot` (its
    `draw`, whose failures `capture` reports): promote
    what OpenSCAD reports on either stream to a level a normal run
    shows, and raise a named error when a line reports a file it could
    not open (import-the-artifact-by-path)."""

    def setUp(self):
        self.renderer = OpenScadViewer()
        self.node = Mock()
        self.node.basepath = '/tmp/diagnostics'
        self.node.kept_artifacts.return_value = ()

    def _args(self):
        return CaptureRequest(
            camera=None, autocenter=False, viewall=False,
            imgsize='800x600', projection='perspective',
            colorscheme='Cornfield', preview=False, view=None)

    def test_unopenable_import_raises_named_error(self):
        from machinome.viewer.openscad import OpenScadImportError

        def runner(command, **kwargs):
            return Mock(
                returncode=0,
                stdout=("WARNING: Can't open import file "
                        "'/tmp/missing-part.stl', import() at line 5\n"),
                stderr='')

        with self.assertRaises(OpenScadImportError) as cm:
            self.renderer.draw(self.node, self._args(), 'out.png', runner)

        self.assertEqual(cm.exception.missing_file, '/tmp/missing-part.stl')
        self.assertEqual(cm.exception.scad_file, '/tmp/diagnostics.scad')

    def test_missing_import_on_stderr_is_caught_too(self):
        """The renderer inspects BOTH captured streams -- a future
        OpenSCAD build that writes this warning to stderr must not go
        unnoticed."""
        from machinome.viewer.openscad import OpenScadImportError

        def runner(command, **kwargs):
            return Mock(
                returncode=0, stdout='',
                stderr=("WARNING: Can't open import file "
                        "'/tmp/missing-part.stl', import() at line 5\n"))

        with self.assertRaises(OpenScadImportError):
            self.renderer.draw(self.node, self._args(), 'out.png', runner)

    def test_clean_render_raises_nothing(self):
        def runner(command, **kwargs):
            return Mock(
                returncode=0,
                stdout="Compiling design (CSG Products normalization)...\n",
                stderr='')

        self.renderer.draw(self.node, self._args(), 'out.png', runner)

    def test_unrelated_warning_is_promoted_to_warning_level(self):
        def runner(command, **kwargs):
            return Mock(
                returncode=0,
                stdout="WARNING: Ignoring unknown module 'nonexistent'\n",
                stderr='')

        with self.assertLogs('viewer.openscad', level='WARNING') as logs:
            self.renderer.draw(self.node, self._args(), 'out.png', runner)

        self.assertTrue(any('nonexistent' in m for m in logs.output))

    def test_progress_output_stays_at_debug(self):
        """Plain progress -- not a WARNING/ERROR/DEPRECATED line -- is
        still logged (so a caller asking for debug output sees it), but
        never promoted to a level a normal run shows."""
        def runner(command, **kwargs):
            return Mock(
                returncode=0, stdout="Geometries in cache: 2\n", stderr='')

        with self.assertLogs('viewer.openscad', level='DEBUG') as logs:
            self.renderer.draw(self.node, self._args(), 'out.png', runner)

        self.assertTrue(
            all(record.levelno < logging.WARNING for record in logs.records),
            logs.output)
        self.assertTrue(
            any(record.levelno == logging.DEBUG
                and 'Geometries in cache' in record.getMessage()
                for record in logs.records),
            logs.output)


class SnapshotArgumentParsingTest(TestCase):
    """Test add_arguments method"""

    def setUp(self):
        self.snapshot = Snapshot()
        self.parser = argparse.ArgumentParser()
        self.snapshot.add_arguments(self.parser)

    def test_default_output(self):
        """Test default output filename"""
        args = self.parser.parse_args([])
        self.assertIsNone(args.output)

    def test_custom_output(self):
        """Test custom output filename"""
        args = self.parser.parse_args(['-o', 'custom.png'])
        self.assertEqual(args.output, 'custom.png')

    def test_default_time(self):
        """Test default time value"""
        args = self.parser.parse_args([])
        self.assertEqual(args.time, 0.0)

    def test_custom_time(self):
        """Test custom time value"""
        args = self.parser.parse_args(['--time', '0.5'])
        self.assertEqual(args.time, 0.5)

    def test_default_imgsize(self):
        """Test default image size"""
        args = self.parser.parse_args([])
        self.assertEqual(args.imgsize, '1920x1080')

    def test_custom_imgsize(self):
        """Test custom image size"""
        args = self.parser.parse_args(['--imgsize', '800x600'])
        self.assertEqual(args.imgsize, '800x600')

    def test_default_projection(self):
        """A sentinel preserves whether the caller supplied the option."""
        args = self.parser.parse_args([])
        self.assertIsNone(args.projection)

    def test_ortho_projection(self):
        """Test ortho projection"""
        args = self.parser.parse_args(['--projection', 'ortho'])
        self.assertEqual(args.projection, 'ortho')

    def test_default_colorscheme(self):
        """A sentinel preserves whether the caller supplied the option."""
        args = self.parser.parse_args([])
        self.assertIsNone(args.colorscheme)

    def test_no_viewer_is_named_by_default(self):
        """The default is the seam's rule, read when the command runs:
        the project's viewer, else the OpenSCAD viewer."""
        args = self.parser.parse_args([])
        self.assertIsNone(args.viewer)

    def test_each_viewer_is_accepted(self):
        for name in ('openscad', 'web'):
            self.assertEqual(
                self.parser.parse_args(['--viewer', name]).viewer, name)

    def test_the_former_flag_is_parsed_to_be_refused(self):
        args = self.parser.parse_args(['--renderer', 'web'])
        self.assertEqual(args.renderer, 'web')
        self.assertNotIn('--renderer', self.parser.format_help())
        self.assertIn('--viewer', self.parser.format_help())


class SnapshotWebOptionValidationTest(TestCase):
    def setUp(self):
        self.snapshot = Snapshot()
        self.parser = argparse.ArgumentParser()
        self.snapshot.add_arguments(self.parser)

    def _args(self, **overrides):
        values = dict(
            path='model.py', output='shot.png', time=0.0, camera=None,
            autocenter=False, viewall=False, imgsize='100x100',
            projection=None, colorscheme=None, render=False, preview=False,
            view=None, viewer='web',
        )
        values.update(overrides)
        return argparse.Namespace(**values)

    def test_openscad_only_options_are_rejected_by_name(self):
        cases = (
            ('--projection', {'projection': 'ortho'}),
            ('--colorscheme', {'colorscheme': 'Metallic'}),
            ('--view', {'view': 'axes'}),
            ('--render', {'render': True}),
            ('--preview', {'preview': True}),
        )
        for option, values in cases:
            with self.subTest(option=option), patch('sys.stderr', new_callable=io.StringIO) as stderr:
                with self.assertRaises(SystemExit):
                    self.snapshot.handle(self._args(**values))
                self.assertEqual(
                    stderr.getvalue(),
                    f'Error: the web viewer does not support: {option}\n')

    def test_every_unsupported_option_is_named_at_once(self):
        with patch('sys.stderr', new_callable=io.StringIO) as stderr:
            with self.assertRaises(SystemExit) as raised:
                self.snapshot.handle(self._args(projection='ortho',
                                                colorscheme='Metallic'))
        self.assertEqual(raised.exception.code, 1)
        self.assertEqual(stderr.getvalue(),
                         'Error: the web viewer does not support: '
                         '--projection, --colorscheme\n')

    def test_sentinel_defaults_are_not_rejected(self):
        node = Mock()
        node.__class__.__name__ = 'Part'
        with patch.object(self.snapshot, '_load_and_prepare_node',
                          side_effect=presenting(self.snapshot, node)), \
             patch('machinome.viewer.web.capture') as captured, \
             patch('machinome.viewer.web.withdraw') as withdrawn:
            self.snapshot.handle(self._args())
        self.assertIs(self.snapshot.presenter, viewer('web'))
        captured.assert_called_once()
        withdrawn.assert_called_once_with(node)

    def test_custom_colorscheme(self):
        """Test custom colorscheme"""
        args = self.parser.parse_args(['--colorscheme', 'Metallic'])
        self.assertEqual(args.colorscheme, 'Metallic')

    def test_preview_flag(self):
        """Test preview flag"""
        args = self.parser.parse_args(['--preview'])
        self.assertTrue(args.preview)

    def test_default_render_is_false(self):
        """--render should default to False so --preview isn't a permanent no-op"""
        args = self.parser.parse_args([])
        self.assertFalse(args.render)

    def test_render_and_preview_are_mutually_exclusive(self):
        """Passing both --render and --preview should be rejected by argparse"""
        with self.assertRaises(SystemExit):
            self.parser.parse_args(['--render', '--preview'])

    def test_autocenter_flag(self):
        """Test autocenter flag"""
        args = self.parser.parse_args(['--autocenter'])
        self.assertTrue(args.autocenter)

    def test_viewall_flag(self):
        """Test viewall flag"""
        args = self.parser.parse_args(['--viewall'])
        self.assertTrue(args.viewall)

    def test_camera_option(self):
        """Test camera option"""
        args = self.parser.parse_args(['--camera', '0,0,100,0,0,0,500'])
        self.assertEqual(args.camera, '0,0,100,0,0,0,500')

    def test_view_option(self):
        """Test view option"""
        args = self.parser.parse_args(['--view', 'axes,edges'])
        self.assertEqual(args.view, 'axes,edges')


class SnapshotIntegrationTest(TestCase):
    """Integration tests using real nodes from flat_project"""

    def setUp(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)
        os.makedirs(BUILD_DIR, exist_ok=True)
        self.snapshot = Snapshot()

    def tearDown(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)

    def test_load_and_prepare_simple_cylinder(self):
        """Test loading a real SimpleCylinder node"""
        from tests import flat_project

        node_path = os.path.join(
            BASEDIR, 'flat_project', 'simple_cylinder.py'
        )
        self.snapshot.path = node_path
        self.snapshot.time = 0.0
        self.snapshot.presenter = viewer('openscad')

        node = self.snapshot._load_and_prepare_node()

        self.assertTrue(hasattr(node, 'scad_file'))
        self.assertTrue(os.path.exists(node.scad_file))

    def test_the_openscad_text_is_the_machine_at_its_instant(self):
        """The SCAD text is static: the machine run from rest to the
        instant `--time` states and posed before the text is written. A
        motor at six degrees a second, on from the start, stands at 12
        degrees two seconds in, and the text names no animation time."""
        node_path = os.path.join(BASEDIR, 'flat_project',
                                 'turning.py') + ':Turning'
        texts = {}
        for seconds in (0.0, 2.0):
            self.snapshot = Snapshot()
            self.snapshot.path = node_path
            self.snapshot.time = seconds
            self.snapshot.presenter = viewer('openscad')
            node = self.snapshot._load_and_prepare_node()
            self.assertEqual(node.arm.turn.value, 6.0 * seconds)
            with open(scad_file(node)) as handle:
                texts[seconds] = handle.read()
        self.assertNotIn('$t', texts[0.0] + texts[2.0])
        self.assertIn('12', texts[2.0])
        self.assertNotEqual(texts[0.0], texts[2.0])

    def test_load_and_prepare_assembly_node(self):
        """Test loading a real AssemblyNode (TwoCylinders)"""
        node_path = os.path.join(
            BASEDIR, 'flat_project', 'two_cylinders.py'
        )
        self.snapshot.path = node_path
        self.snapshot.time = 0.0
        # The root's SCAD is written on demand for the OpenSCAD viewer
        # only (`scad-presentation`), as `handle` resolves it through the
        # seam.
        self.snapshot.presenter = viewer('openscad')

        node = self.snapshot._load_and_prepare_node()

        self.assertTrue(os.path.exists(scad_file(node)))

    def test_load_and_prepare_for_the_web_viewer_writes_no_root_scad(self):
        """(`scad-presentation`) The web viewer reads no SCAD, so none is
        written for the root: it builds the STLs and stages its document."""
        node_path = os.path.join(
            BASEDIR, 'flat_project', 'two_cylinders.py'
        )
        self.snapshot.path = node_path
        self.snapshot.time = 0.0
        self.snapshot.presenter = viewer('web')

        node = self.snapshot._load_and_prepare_node()
        self.addCleanup(self.snapshot.presenter.withdraw,
                        self.snapshot.presented)

        self.assertTrue(os.path.isfile(
            os.path.join(self.snapshot.presented, 'viewer.json')))
        self.assertFalse(os.path.exists(scad_file(node)))

    def test_assembly_node_with_time(self):
        """Test that set_keyframe works with AssemblyNode"""
        node_path = os.path.join(
            BASEDIR, 'flat_project', 'two_cylinders.py'
        )
        self.snapshot.path = node_path
        self.snapshot.time = 0.5

        node = self.snapshot._load_and_prepare_node()

        # The instant is one entry of the snapshot; no model reads it.
        self.assertEqual(node._states['time'], 0.5)

    def test_command_building_with_real_node(self):
        """Test command building with a real node"""
        node_path = os.path.join(
            BASEDIR, 'flat_project', 'simple_cylinder.py'
        )
        self.snapshot.path = node_path
        self.snapshot.time = 0.0
        self.snapshot.output = 'test.png'

        node = self.snapshot._load_and_prepare_node()

        args = CaptureRequest(
            camera=None,
            autocenter=True,
            viewall=True,
            imgsize='800x600',
            projection='ortho',
            colorscheme='Metallic',
            preview=False,
            view='axes',
        )

        cmd = OpenScadViewer().build_command(node, args, 'test.png')

        self.assertEqual(cmd[0], 'openscad')
        self.assertIn('-o', cmd)
        self.assertIn('test.png', cmd)
        self.assertIn('--autocenter', cmd)
        self.assertIn('--viewall', cmd)
        self.assertIn('800,600', cmd)
        self.assertIn('o', cmd)  # ortho projection
        self.assertIn('Metallic', cmd)
        self.assertIn('axes', cmd)
        self.assertTrue(cmd[-1].endswith('.scad'))


class SnapshotXvfbWrappingTest(TestCase):
    """Unit tests for the OpenSCAD viewer's decision of whether to prefix
    the OpenSCAD invocation with `xvfb-run -a`."""

    def setUp(self):
        self.renderer = OpenScadViewer()
        self.base_cmd = ['openscad', '-o', 'out.png', '/tmp/test.scad']

    def test_no_wrapping_with_display_present(self):
        """A working DISPLAY: command is returned unchanged, no xvfb-run."""
        with patch.dict(os.environ, {'DISPLAY': ':0'}):
            cmd = self.renderer.wrap_command(self.base_cmd)

        self.assertEqual(cmd, self.base_cmd)
        self.assertNotIn('xvfb-run', cmd)

    def test_wraps_with_xvfb_run_when_headless_and_available(self):
        """No DISPLAY, xvfb-run on PATH: prefix cmd with `xvfb-run -a`."""
        with patch.dict(os.environ, _env_without_display(), clear=True):
            with patch.object(self.renderer, 'find_xvfb_run', return_value='/usr/bin/xvfb-run'):
                cmd = self.renderer.wrap_command(self.base_cmd)

        self.assertEqual(cmd, ['/usr/bin/xvfb-run', '-a'] + self.base_cmd)

    def test_errors_when_headless_and_xvfb_run_missing(self):
        """No DISPLAY, no xvfb-run: one sentence the command writes after
        `Error: `, no wrapping attempted."""
        with patch.dict(os.environ, _env_without_display(), clear=True):
            with patch.object(self.renderer, 'find_xvfb_run', return_value=None):
                with self.assertRaises(ViewerError) as cm:
                    self.renderer.wrap_command(self.base_cmd)

        self.assertEqual(
            str(cm.exception),
            "no DISPLAY and 'xvfb-run' not found on PATH. Install xvfb "
            "(e.g. `apt-get install -y xvfb`) or run this command under "
            "`xvfb-run -a`.")

    def test_empty_display_treated_as_headless(self):
        """An empty DISPLAY value (broken display) is treated the same as unset."""
        with patch.dict(os.environ, {'DISPLAY': ''}):
            with patch.object(self.renderer, 'find_xvfb_run', return_value='/usr/bin/xvfb-run'):
                cmd = self.renderer.wrap_command(self.base_cmd)

        self.assertEqual(cmd, ['/usr/bin/xvfb-run', '-a'] + self.base_cmd)


class SnapshotHeadlessRenderTest(TestCase):
    """End-to-end: machinome snapshot against a real fixture node, under a
    simulated headless environment (no DISPLAY)."""

    def setUp(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)
        os.makedirs(BUILD_DIR, exist_ok=True)
        self.snapshot = Snapshot()
        self.output_dir = tempfile.mkdtemp(prefix='solid_snapshot_test_')
        self.output_path = os.path.join(self.output_dir, 'snapshot.png')

    def tearDown(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def _make_args(self, **overrides):
        defaults = dict(
            path=os.path.join(BASEDIR, 'flat_project', 'simple_cylinder.py'),
            output=self.output_path,
            time=0.0,
            camera=None,
            autocenter=True,
            viewall=False,
            imgsize='160x120',
            projection='perspective',
            colorscheme='Cornfield',
            render=True,
            preview=False,
            view=None,
        )
        defaults.update(overrides)
        return argparse.Namespace(**defaults)

    def test_snapshot_renders_valid_png_without_display(self):
        """The bug this issue fixes: headless (no DISPLAY), xvfb-run present
        on PATH (it is, on this machine) -- `machinome snapshot` must transparently
        render a real, non-empty PNG with zero extra flags from the caller."""
        args = self._make_args()

        with patch.dict(os.environ, _env_without_display(), clear=True):
            self.snapshot.handle(args)

        self.assertTrue(
            _is_valid_png(self.output_path),
            f"expected a valid PNG at {self.output_path}"
        )

    def test_headless_without_xvfb_run_fails_cleanly(self):
        """Headless AND xvfb-run unavailable: nonzero exit, no PNG left behind
        (never a silent empty-file 'success')."""
        args = self._make_args()

        with patch.dict(os.environ, _env_without_display(), clear=True):
            with patch(
                'machinome.viewer.openscad.OpenScadViewer.find_xvfb_run',
                return_value=None,
            ):
                with self.assertRaises(SystemExit) as cm:
                    self.snapshot.handle(args)

        self.assertEqual(cm.exception.code, 1)
        self.assertFalse(os.path.exists(self.output_path))


class SnapshotBuildLockTest(TestCase):
    """Task 5.4: node preparation takes the project build lock and
    releases it before the OpenSCAD render begins, so a snapshot never
    blocks a rebuild while an image is being produced --
    `_load_and_prepare_node` wraps only load_node/set_keyframe/assemble
    in `with project_build_lock():`. Mirrors
    tests/test_build_lock.py::LockParticipantsTest, which covers the
    same contract for the test runner and export."""

    def setUp(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)
        self.snapshot = Snapshot()

    def tearDown(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)

    def test_lock_is_held_during_preparation_and_released_before_render(self):
        node = Mock()
        presenter = Mock()
        node.basepath = '/tmp/test'
        node.kept_artifacts.return_value = ()
        observed = {}
        presenter.present.side_effect = lambda node, build_dir: observed.update(
            held=lock_is_held(build_dir))

        self.snapshot.path = 'model.py'
        self.snapshot.time = 0.0
        self.snapshot.presenter = presenter

        with patch('machinome.manager.snapshot.load_node', return_value=node):
            self.snapshot._load_and_prepare_node()

        self.assertTrue(
            observed.get('held'),
            'node preparation ran without the project build lock held')
        self.assertFalse(
            lock_is_held(BUILD_DIR),
            'the lock is still held after preparation -- the OpenSCAD '
            'render would block a rebuild of the same project')


class SnapshotOutputDefaultTest(TestCase):
    """Task 5.4: `-o` defaults from the resolved node's class name, not
    the fixed `snapshot.png` it used to -- so two snapshots taken
    without `-o`, of two different nodes, never silently overwrite each
    other."""

    def setUp(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)
        self.snapshot = Snapshot()

    def tearDown(self):
        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)

    def test_default_output_name_is_derived_from_the_resolved_node(self):
        args = argparse.Namespace(
            path=os.path.join(BASEDIR, 'flat_project', 'simple_cylinder.py'),
            output=None,
            time=0.0,
            camera=None,
            autocenter=False,
            viewall=False,
            imgsize='1920x1080',
            projection='perspective',
            colorscheme='Cornfield',
            render=True,
            preview=False,
            view=None,
        )

        with patch('machinome.viewer.openscad.run'):
            self.snapshot.handle(args)

        self.assertEqual(self.snapshot.output, 'simplecylinder.png')
        self.assertNotEqual(self.snapshot.output, 'snapshot.png')


class SnapshotConstantsTest(TestCase):
    """Test module constants"""

    def test_colorschemes_list(self):
        """Test COLORSCHEMES contains expected values"""
        self.assertIn('Cornfield', COLORSCHEMES)
        self.assertIn('Metallic', COLORSCHEMES)
        self.assertIn('DeepOcean', COLORSCHEMES)
        self.assertGreater(len(COLORSCHEMES), 5)

    def test_view_options_list(self):
        """Test VIEW_OPTIONS contains expected values"""
        self.assertIn('axes', VIEW_OPTIONS)
        self.assertIn('edges', VIEW_OPTIONS)
        self.assertIn('wireframe', VIEW_OPTIONS)
        self.assertEqual(len(VIEW_OPTIONS), 5)


class SnapshotDriveTest(TestCase):
    """(8.1, 8.2) `--drive` poses a declared driver for a still, and a
    running root has no timeline for `--time` to be a position on."""

    def setUp(self):
        from tests.base import BUILD_DIR as TESTS_BUILD_DIR

        if os.path.exists(TESTS_BUILD_DIR):
            shutil.rmtree(TESTS_BUILD_DIR)
        self.addCleanup(shutil.rmtree, TESTS_BUILD_DIR, ignore_errors=True)

    def prepared(self, node, drives=(), time=0.0):
        snapshot = Snapshot.__new__(Snapshot)
        snapshot.path = 'model.py'
        snapshot.time = time
        snapshot.overrides = []
        snapshot.drives = list(drives)
        with patch('machinome.manager.snapshot.load_node',
                   return_value=node), \
             patch('machinome.manager.snapshot.project_build_lock'), \
             patch.object(node, 'assemble'):
            return snapshot._load_and_prepare_node()

    def test_a_declared_driver_is_posed_and_the_rest_stand_at_defaults(self):
        from tests.running_project.machine import TrainBody

        node = TrainBody()
        self.prepared(node, drives=['crank=30'])
        self.assertEqual(node.crank, 30.0)
        self.assertEqual(node.lever, 100.0)

    def test_a_root_with_a_motor_is_posed_at_its_rest_pose(self):
        from machinome.motion.ports import get_coordinate
        from tests.running_project.machine import Train

        node = Train()
        self.prepared(node, drives=['crank=30'])
        self.assertEqual(node.crank, 30.0)
        self.assertEqual(get_coordinate(node.first, 'turn')._value, 60.0)

    def test_a_name_that_is_no_declared_driver_lists_the_drivers(self):
        from machinome.manager.snapshot import SnapshotOptionError
        from tests.running_project.machine import TrainBody

        node = TrainBody()
        with self.assertRaises(SnapshotOptionError) as raised:
            self.prepared(node, drives=['crnak=3'])
        message = str(raised.exception)
        self.assertIn('crnak', message)
        self.assertIn('crank', message)
        self.assertIn('lever', message)

    def test_a_joint_coordinate_is_refused_by_name(self):
        from machinome.manager.snapshot import SnapshotOptionError
        from tests.running_project.machine import Train

        node = Train()
        with self.assertRaises(SnapshotOptionError) as raised:
            self.prepared(node, drives=['first.turn=99'])
        message = str(raised.exception)
        self.assertIn('first.turn', message)
        self.assertIn('crank', message)

    def test_a_non_numeric_value_is_refused(self):
        from machinome.manager.snapshot import SnapshotOptionError
        from tests.running_project.machine import TrainBody

        with self.assertRaises(SnapshotOptionError):
            self.prepared(TrainBody(), drives=['crank=sideways'])

    def test_a_missing_equals_sign_is_refused(self):
        from machinome.manager.snapshot import SnapshotOptionError
        from tests.running_project.machine import TrainBody

        with self.assertRaises(SnapshotOptionError):
            self.prepared(TrainBody(), drives=['crank'])

    def test_the_default_time_on_a_root_with_a_motor_keyframes_zero(self):
        from tests.running_project.machine import Train

        node = Train()
        with patch.object(node, 'set_keyframe') as keyframe:
            self.prepared(node, time=0.0)
        keyframe.assert_called_once_with(0.0)

    def test_the_command_writes_no_image_when_an_option_is_refused(self):
        from tests.running_project.machine import Train

        node = Train()
        errors = io.StringIO()
        args = argparse.Namespace(
            path='model.py', output='shot.png', time=0.0, camera=None,
            autocenter=False, viewall=False, imgsize='100x100',
            projection=None, colorscheme=None, render=False, preview=False,
            view=None, viewer='openscad', drive=['crnak=3'], set=None)
        snapshot = Snapshot()
        with patch('machinome.manager.snapshot.select_model') as selected, \
             patch('machinome.manager.snapshot.load_node',
                   return_value=node), \
             patch('machinome.manager.snapshot.project_build_lock'), \
             patch('machinome.viewer.openscad.capture') as drawn, \
             patch.object(node, 'assemble'), \
             patch.object(sys, 'stderr', errors):
            selected.return_value.reference = 'model.py'
            with self.assertRaises(SystemExit) as raised:
                snapshot.handle(args)
        self.assertEqual(raised.exception.code, 1)
        drawn.assert_not_called()
        self.assertIn('--drive', errors.getvalue())


class MachineSnapshotTest(TestCase):
    """(7.4) `machinome snapshot --viewer openscad` on a model with a `State`
    renders the INITIAL BANK -- every state at its declared default --
    and is otherwise untouched by the document cycle: it never reaches a
    document body at all.

    OpenSpec change the machine's publication, design section 15.
    """

    def setUp(self):
        from tests.base import BUILD_DIR as TESTS_BUILD_DIR

        if os.path.exists(TESTS_BUILD_DIR):
            shutil.rmtree(TESTS_BUILD_DIR)
        self.addCleanup(shutil.rmtree, TESTS_BUILD_DIR, ignore_errors=True)

    def prepared(self, node, drives=()):
        snapshot = Snapshot.__new__(Snapshot)
        snapshot.path = 'model.py'
        snapshot.time = 0.0
        snapshot.overrides = []
        snapshot.drives = list(drives)
        with patch('machinome.manager.snapshot.load_node',
                   return_value=node), \
             patch('machinome.manager.snapshot.project_build_lock'), \
             patch.object(node, 'assemble'):
            return snapshot._load_and_prepare_node()

    def test_the_initial_bank_is_what_is_photographed(self):
        from machinome.simulation.enumeration import bind_declared_defaults
        from tests.machine_project.register import DIGIT, Register

        node = Register()
        # What the loader's own `assemble` does, which this test patches
        # out: bind every declared default, states included.
        bind_declared_defaults(node)
        self.prepared(node)
        self.assertEqual(node.crank, 0)
        self.assertEqual(node.ring, 0.0)
        for wheel in (node.w0, node.w1, node.w2):
            self.assertEqual(wheel.digit, 0)
            self.assertEqual(wheel.face.turn.value, 0.0 * DIGIT)

    def test_a_declared_driver_is_posed_and_the_states_stand(self):
        from tests.machine_project.register import Register

        node = Register()
        self.prepared(node, drives=['ring=120'])
        self.assertEqual(node.ring, 120.0)
        self.assertEqual(node.w0.digit, 0)

    def test_a_state_named_there_is_refused_by_name(self):
        from machinome.manager.snapshot import SnapshotOptionError
        from tests.machine_project.register import Register

        node = Register()
        with self.assertRaises(SnapshotOptionError) as raised:
            self.prepared(node, drives=['w0.digit=4'])
        message = str(raised.exception)
        self.assertIn('w0.digit', message)
        self.assertIn('crank', message)
        self.assertIn('ring', message)


#: R4 of `openscad-out` design.md Decision 8, with R1 inside it, spelled out
#: here rather than read from the code under test.
R4 = ('Error: machinome snapshot --viewer openscad needs the openscad '
      'extra: machinome.node.openscad (OpenScadNode and the OpenSCAD writer) '
      'needs solid2, which is not installed; install it with '
      '\'pip install "machinome[openscad]"\'; or use --viewer web')

#: The refusal of the former flag (`cli`, "Snapshot command").
RENAMED = ('Error: machinome snapshot --renderer is --viewer since '
           'Machinome 0.9: write --viewer web')

#: `machinome snapshot` in a subprocess with `load_node` replaced by a
#: refusal, so a run that reaches it fails loudly; the arguments follow.
SNAPSHOT_WITHOUT_LOADING = '''
import sys
from unittest.mock import patch
import machinome.manager.snapshot as snapshot

def refuse(*arguments, **keywords):
    raise AssertionError('load_node was called')

sys.argv = ['machinome', 'snapshot', *{arguments!r}]
with patch.object(snapshot, 'load_node', refuse):
    from machinome.cli import manage
    manage()
'''


class SnapshotViewerFromTheSeamTest(TestCase):
    """(`viewer-seam`) The viewers are the seam's: `--viewer` names one,
    the default is the project's viewer else the OpenSCAD viewer, the
    snapshot reads no table of node types, and a viewer that cannot be
    imported is refused before the node is loaded, naming its extra. The
    former `--renderer` is refused naming `--viewer`. The web viewer
    composes no presentation."""

    def test_the_help_names_the_seam_s_viewers_and_default(self):
        import machinome.viewer as viewers
        parser = argparse.ArgumentParser()
        Snapshot().add_arguments(parser)
        action = next(action for action in parser._actions
                      if action.dest == 'viewer')
        self.assertIsNone(action.choices)
        self.assertIsNone(action.default)
        self.assertEqual(
            action.help,
            'The viewer that takes the image: openscad or web (default: the '
            "project's viewer, else openscad)")
        self.assertEqual(viewers.DEFAULTS['capture'], 'openscad')

    def test_the_snapshot_reads_no_table_of_node_types(self):
        import machinome.manager.snapshot as module
        source = open(module.__file__).read()
        self.assertNotIn('node.supported', source)
        self.assertNotIn('NODE_TYPES', source)
        self.assertNotIn("'web'", source)

    def assert_refused_before_loading(self, *arguments, expected=R4,
                                      absent=('solid2',), code=1):
        from tests.brep_engine_absent import run_python
        build_dir = tempfile.mkdtemp(prefix='snapshot-refused-')
        self.addCleanup(shutil.rmtree, build_dir, ignore_errors=True)
        output = os.path.join(build_dir, 'shot.png')
        run = run_python(
            SNAPSHOT_WITHOUT_LOADING.format(arguments=[
                os.path.join(BASEDIR, 'flat_project', 'simple_cylinder.py'),
                '-o', output, *arguments]),
            absent=absent, blocked=bool(absent), build_dir=build_dir)
        self.assertEqual(run.returncode, code, run.output)
        self.assertEqual(run.stderr.strip().splitlines()[-1], expected,
                         run.output)
        self.assertNotIn('load_node was called', run.output)
        written = [os.path.join(root, name)
                   for root, _, names in os.walk(build_dir)
                   for name in names if name.endswith('.scad')]
        self.assertEqual(written, [])
        self.assertFalse(os.path.exists(output))

    def test_the_default_viewer_is_refused_naming_its_extra(self):
        self.assert_refused_before_loading()

    def test_the_named_viewer_is_refused_naming_its_extra(self):
        self.assert_refused_before_loading('--viewer', 'openscad')

    def test_the_former_flag_is_refused_naming_the_new_one(self):
        self.assert_refused_before_loading('--renderer', 'web',
                                           expected=RENAMED, absent=(),
                                           code=2)

    def test_an_unknown_viewer_is_refused_before_loading(self):
        self.assert_refused_before_loading(
            '--viewer', 'povray', absent=(),
            expected="Error: no viewer is named 'povray'; the viewers are "
                     'openscad, web')

    def test_the_web_viewer_absent_is_refused_naming_its_extra(self):
        self.assert_refused_before_loading(
            '--viewer', 'web', absent=('machinome.viewer.web',),
            expected='Error: machinome snapshot --viewer web needs the '
                     'viewer extra: the web viewer needs '
                     'machinome.viewer.web, which is not installed; install '
                     'it with \'pip install "machinome[viewer]"\'; or use '
                     '--viewer openscad')

    def test_the_project_s_viewer_takes_the_image(self):
        project = tempfile.mkdtemp(prefix='snapshot-project-viewer-')
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        with open(os.path.join(project, 'pyproject.toml'), 'w') as stream:
            stream.write('[tool.machinome]\nmodel = "demo:Demo"\n'
                         'viewer = "web"\n')
        open(os.path.join(project, 'demo.py'), 'w').close()
        args = argparse.Namespace(
            path=os.path.join(project, 'demo.py'), output='shot.png',
            time=0.0, camera=None, autocenter=False, viewall=False,
            imgsize='100x100', projection=None, colorscheme=None,
            render=False, preview=False, view=None, viewer=None)
        snapshot = Snapshot()
        node = Mock()
        with patch.object(snapshot, '_load_and_prepare_node',
                          side_effect=presenting(snapshot, node)), \
             patch('machinome.viewer.web.capture') as web, \
             patch('machinome.viewer.web.withdraw'), \
             patch('machinome.viewer.openscad.capture') as other:
            snapshot.handle(args)
        web.assert_called_once()
        other.assert_not_called()
        presented, request, output = web.call_args.args
        self.assertIs(presented, node)
        self.assertEqual(request.imgsize, '100x100')
        self.assertEqual(output, 'shot.png')

    def test_a_failed_capture_withdraws_and_writes_one_line(self):
        args = argparse.Namespace(
            path='model.py', output='shot.png', time=0.0, camera=None,
            autocenter=False, viewall=False, imgsize='100x100',
            projection=None, colorscheme=None, render=False, preview=False,
            view=None, viewer='web')
        snapshot = Snapshot()
        node = Mock()
        with patch.object(snapshot, '_load_and_prepare_node',
                          side_effect=presenting(snapshot, node)), \
             patch('machinome.viewer.web.capture',
                   side_effect=ViewerError('browser missing')), \
             patch('machinome.viewer.web.withdraw') as withdrawn, \
             patch('machinome.viewer.openscad.capture') as other, \
             patch('sys.stderr', new_callable=io.StringIO) as stderr:
            with self.assertRaises(SystemExit) as raised:
                snapshot.handle(args)
        self.assertEqual(raised.exception.code, 1)
        self.assertEqual(stderr.getvalue(), 'Error: browser missing\n')
        withdrawn.assert_called_once_with(node)
        other.assert_not_called()

    def test_the_web_viewer_composes_no_presentation(self):
        from tests.flat_project.two_cylinders import TwoCylinders
        node = TwoCylinders()
        snapshot = Snapshot.__new__(Snapshot)
        snapshot.path = 'model.py'
        snapshot.time = 0.0
        snapshot.overrides = []
        snapshot.drives = []
        snapshot.presenter = viewer('web')

        def refuse():
            raise AssertionError('assemble() was called')

        with patch('machinome.manager.snapshot.load_node',
                   return_value=node), \
             patch.object(node, 'assemble', side_effect=refuse), \
             patch.object(node, 'build_stls'), \
             patch('machinome.viewer.web.stage.stage',
                   return_value='/staged') as staged:
            self.assertIs(snapshot._load_and_prepare_node(), node)
        staged.assert_called_once()
        self.assertEqual(snapshot.presented, '/staged')
