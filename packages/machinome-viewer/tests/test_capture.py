# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

import importlib
import json
import math
import os
import tempfile
import urllib.request
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from machinome.viewer.web.bundle import BundleStale
from machinome.viewer.web.capture import Capture, CaptureError, mount_options

# The module, not the package's operation of the same name (`viewer-seam`).
capture_module = importlib.import_module('machinome.viewer.web.capture')

from .support import (
    HAS_PIL, HAS_PLAYWRIGHT, SPINNER, needs_bundle, needs_pil,
    needs_playwright, published_build, published_calculator, published_marked,
    strip_markings,
)

if HAS_PLAYWRIGHT:
    from playwright.sync_api import sync_playwright

if HAS_PIL:
    from PIL import Image


class MountOptionsTest(TestCase):
    def test_no_camera_means_the_viewer_frames_the_model(self):
        # The chrome is suppressed: a photograph is of the model, and a
        # panel drawn over the canvas would be in the picture -- opaque
        # pixels the transparent background promises are not there.
        # Every still is drawn on demand: the machine stands stopped from its
        # load, and only the capture's run lets time pass.
        self.assertEqual(mount_options(),
                         {'renderMode': 'on-demand',
                          'driverControls': 'none',
                          'partControls': 'none'})

    def test_a_camera_is_passed_through_verbatim(self):
        self.assertEqual(
            mount_options(view=((1, 2, 3), (0, 0, 0)), up=(0, 0, 1), fov=22.5),
            {'renderMode': 'on-demand',
             'driverControls': 'none',
             'partControls': 'none',
             'view': {'camera': [1, 2, 3], 'target': [0, 0, 0]},
             'up': [0, 0, 1], 'fov': 22.5})

    def test_no_option_of_a_timeline_is_given(self):
        # The viewer refuses each at mount: there is no timeline, and the
        # instant is the machine's time, run from rest.
        for key in ('animation', 'autoplay', 'time', 'run'):
            self.assertNotIn(key, mount_options())


class CaptureFailureTest(TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.capture = Capture(self.tempdir.name)

    def test_root_is_refused_without_disabling_the_sandbox(self):
        with patch('os.geteuid', return_value=0):
            with self.assertRaisesRegex(CaptureError, 'root.*sandbox'):
                self.capture.assert_not_root()

    def test_missing_playwright_names_both_install_steps(self):
        with patch.dict('sys.modules', {'playwright': None, 'playwright.sync_api': None}):
            with self.assertRaises(CaptureError) as raised:
                self.capture.playwright()
        message = str(raised.exception)
        self.assertIn('machinome-viewer[snapshot]', message)
        self.assertIn('playwright install chromium', message)

    def test_missing_browser_has_an_actionable_install_message(self):
        browser_type = Mock()
        browser_type.launch.side_effect = Exception("Executable doesn't exist")
        with self.assertRaises(CaptureError) as raised:
            self.capture.launch(browser_type)
        self.assertIn('playwright install chromium', str(raised.exception))

    def test_a_missing_bundle_reuses_the_lookup_remedy(self):
        with patch.object(capture_module, 'has_bundle', return_value=False):
            with self.assertRaises(CaptureError) as raised:
                self.capture.add_viewer(mount_options())
        self.assertEqual(str(raised.exception), capture_module.missing_bundle_remedy())

    def test_the_bundle_is_made_current_before_it_is_staged(self):
        # ADR-059: a capture photographs the bundle it copies, so copying
        # a stale one photographs an old renderer refusing a correct
        # document -- with no one at a browser to notice.
        with patch.object(capture_module, 'ensure_current') as ensure, \
             patch.object(capture_module.shutil, 'copy2'), \
             patch.object(self.capture, 'write_mount_page'):
            self.capture.add_viewer(mount_options())
        ensure.assert_called_once()

    def test_a_stale_bundle_is_refused_and_nothing_is_staged(self):
        stale = BundleStale('bundle is older than src/viewer.ts: npm ci && npm run build')
        with patch.object(capture_module, 'ensure_current', side_effect=stale), \
             patch.object(capture_module.shutil, 'copy2') as copied:
            with self.assertRaises(CaptureError) as raised:
                self.capture.add_viewer(mount_options())
        self.assertIn('older than', str(raised.exception))
        copied.assert_not_called()

    def test_a_staging_without_a_document_is_refused_before_the_browser(self):
        with patch.object(self.capture, 'capture') as browser:
            with self.assertRaisesRegex(CaptureError, 'viewer.json'):
                self.capture.render('out.png', (10, 10), mount_options())
        browser.assert_not_called()


class StillCaptureSelectionTest(TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.capture = Capture(self.tempdir.name)

    def stage_options(self, document, options=None, time=0.25):
        Path(self.tempdir.name, 'viewer.json').write_text(json.dumps(document))
        supplied = mount_options() if options is None else options
        before = json.loads(json.dumps(supplied))
        with patch.object(self.capture, 'add_viewer') as stage, \
             patch.object(self.capture, 'capture'), \
             patch.object(self.capture, 'assert_not_root'):
            self.capture.render('out.png', (320, 240), supplied, time=time)
        self.assertEqual(supplied, before)
        return stage.call_args

    def test_every_staged_document_is_captured_on_demand(self):
        for document in ({'version': 18, 'machine': {}},
                         {'version': 18, 'machine': {}, 'instructions': {}},
                         {'version': 18, 'machine': {},
                          'instructions': {'Stroke': {}}},
                         'invalid document'):
            with self.subTest(document=document):
                staged = self.stage_options(document)
                options = staged.args[0]
                self.assertEqual(options['renderMode'], 'on-demand')
                self.assertEqual(options['driverControls'], 'none')
                self.assertEqual(options['partControls'], 'none')
                for key in ('animation', 'autoplay', 'time'):
                    self.assertNotIn(key, options)
                # The instant travels to the page, not to the mount.
                self.assertEqual(staged.kwargs, {'time': 0.25})

    def test_the_machine_is_run_to_the_instant_before_the_final_draw(self):
        self.capture.write_mount_page(mount_options(), 2.5)
        page = Path(self.tempdir.name, 'index.html').read_text()
        self.assertIn('machine().run(2.5)', page)
        self.assertLess(page.index('machine().run(2.5)'),
                        page.index('viewer.setView(viewer.view())'))
        self.assertLess(page.index('viewer.setView(viewer.view())'),
                        page.index("document.body.dataset.ready = '1'"))

    def test_at_rest_no_time_is_let_pass(self):
        self.capture.write_mount_page(mount_options(), 0.0)
        page = Path(self.tempdir.name, 'index.html').read_text()
        self.assertNotIn('.run(', page)


class InstantTest(TestCase):
    """What the capture refuses before any browser starts: an instant that
    is not elapsed seconds from rest, and a document of a version before
    the one form."""

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.staging = published_build(Path(self.tempdir.name) / 'staging')
        self.capture = Capture(str(self.staging))
        self.output = os.path.join(self.tempdir.name, 'shot.png')

    def refused(self, capture, time):
        with patch.object(capture, 'capture') as browser, \
             patch.object(capture, 'add_viewer') as staged:
            with self.assertRaises(CaptureError) as raised:
                capture.render(self.output, (320, 240), mount_options(),
                               time=time)
        browser.assert_not_called()
        staged.assert_not_called()
        self.assertFalse(os.path.exists(self.output))
        return str(raised.exception)

    def test_a_negative_or_non_finite_time_is_refused_before_any_browser(self):
        for time in (-1.0, -0.001, math.nan, math.inf, -math.inf):
            with self.subTest(time=time):
                message = self.refused(self.capture, time)
                self.assertIn('--time', message)
                self.assertIn(str(time), message)

    def test_an_instant_past_one_second_is_taken(self):
        with patch.object(self.capture, 'capture') as browser, \
             patch.object(self.capture, 'add_viewer') as staged:
            self.capture.render(self.output, (320, 240), mount_options(),
                                time=2.5)
        browser.assert_called_once_with(self.output, (320, 240))
        self.assertEqual(staged.call_args.kwargs, {'time': 2.5})

    def test_an_older_document_is_refused_naming_its_version(self):
        path = self.staging / 'viewer.json'
        document = json.loads(path.read_text())
        for version in (17, 16, 8, 5, 2):
            with self.subTest(version=version):
                path.write_text(json.dumps({**document, 'version': version}))
                message = self.refused(Capture(str(self.staging)), 0.0)
                self.assertIn(f'version {version}', message)
                self.assertIn('18', message)
                self.assertIn('export', message)

    def test_a_staging_without_a_document_is_still_named_first(self):
        empty = Capture(tempfile.mkdtemp(dir=self.tempdir.name))
        with self.assertRaisesRegex(CaptureError, 'viewer.json'):
            empty.render(self.output, (320, 240), mount_options(), time=-1)


class CanvasPhotographTest(TestCase):
    """How the photograph is taken, which a large model made load-bearing.

    Playwright caps an element screenshot's wait for a stable box at thirty
    seconds whatever timeout it is given, and a model big enough to take
    longer than that to settle never gets photographed. The page screenshot
    clipped to the canvas honours its timeout instead.
    """

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.capture = Capture(self.tempdir.name)
        self.box = {'x': 0, 'y': 0, 'width': 320, 'height': 240}
        self.page = Mock()
        self.page.locator.return_value.get_attribute.return_value = None
        self.page.locator.return_value.bounding_box.return_value = self.box
        browser = Mock()
        browser.new_context.return_value.new_page.return_value = self.page
        self.capture.launch = Mock(return_value=browser)
        runtime = Mock()
        runtime.__enter__ = Mock(return_value=runtime)
        runtime.__exit__ = Mock(return_value=False)
        self.capture.playwright = Mock(return_value=Mock(return_value=runtime))

    def test_the_canvas_is_photographed_through_a_clipped_page_screenshot(self):
        output = os.path.join(self.tempdir.name, 'shot.png')

        self.capture.capture(output, (320, 240))

        self.page.locator.return_value.screenshot.assert_not_called()
        self.page.screenshot.assert_called_once()
        arguments = self.page.screenshot.call_args.kwargs
        self.assertEqual(arguments['clip'], self.box)
        self.assertTrue(arguments['omit_background'])
        # Beyond the thirty seconds Playwright waits for a stable element.
        self.assertGreater(arguments['timeout'], 30_000)

    def test_a_page_without_a_canvas_is_named_rather_than_photographed(self):
        self.page.locator.return_value.bounding_box.return_value = None

        with self.assertRaisesRegex(CaptureError, 'canvas'):
            self.capture.capture(os.path.join(self.tempdir.name, 'shot.png'), (320, 240))


@needs_bundle
class StagedDocumentTest(TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.staging = published_build(Path(self.tempdir.name) / 'staging')
        self.capture = Capture(str(self.staging))

    def test_the_viewer_is_added_beside_the_document(self):
        self.capture.add_viewer(mount_options(fov=22.5), time=0.5)
        page = (self.staging / 'index.html').read_text()
        self.assertTrue((self.staging / 'machinome-viewer.js').is_file())
        self.assertIn("mount('#host', 'viewer.json'", page)
        self.assertIn(json.dumps(mount_options(fov=22.5)), page)
        self.assertIn('machine().run(0.5)', page)
        # A still photograph is the last place a hover affordance should
        # be able to appear (OpenSpec `drive-the-run-by-touch`, D14).
        self.assertIn('"partControls": "none"', page)

    def test_the_server_exposes_document_models_bundle_and_page(self):
        self.capture.add_viewer(mount_options())
        document = json.loads((self.staging / 'viewer.json').read_text())
        model = document['root']['children'][0]['model']
        with self.capture.serve() as url:
            for relative in ('viewer.json', model, 'machinome-viewer.js', 'index.html'):
                with urllib.request.urlopen(f'{url}/{relative}') as response:
                    self.assertEqual(response.status, 200, relative)


@needs_bundle
@needs_playwright
@needs_pil
class CaptureEndToEndTest(TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.staging = published_build(Path(self.tempdir.name) / 'staging')

    def test_the_photograph_has_a_transparent_border_and_an_opaque_model(self):
        output = os.path.join(self.tempdir.name, 'shot.png')
        Capture(str(self.staging)).render(output, (320, 240), mount_options())
        image = Image.open(output).convert('RGBA')
        alpha = image.getchannel('A')
        border = (
            list(alpha.crop((0, 0, image.width, 1)).getdata())
            + list(alpha.crop((0, image.height - 1, image.width, image.height)).getdata())
            + list(alpha.crop((0, 0, 1, image.height)).getdata())
            + list(alpha.crop((image.width - 1, 0, image.width, image.height)).getdata())
        )
        self.assertEqual(set(border), {0})
        self.assertIn(255, alpha.getdata())


@needs_bundle
@needs_playwright
@needs_pil
class MotorInstantCaptureTest(TestCase):
    """A machine is photographed at the instant `--time` names: the
    spinner's motor, on by default, turns its blades a full turn a second
    from rest, so 2.5 s carry them half a turn on, and no `--time`
    photographs them at rest."""

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)

    def photograph(self, name, time):
        staging = published_build(Path(self.tempdir.name) / name)
        capture = Capture(str(staging))
        output = os.path.join(self.tempdir.name, f'{name}.png')
        states = []

        def photograph(path, imgsize):
            with capture.serve() as base, sync_playwright() as runtime:
                browser = capture.launch(runtime.chromium)
                try:
                    page = browser.new_page(viewport={'width': 320, 'height': 240})
                    page.goto(f'{base}/index.html')
                    page.wait_for_function(
                        'document.body.dataset.ready || document.body.dataset.error')
                    body = page.locator('body')
                    self.assertIsNone(body.get_attribute('data-error'))
                    states.append(json.loads(body.get_attribute('data-state')))
                    page.screenshot(path=path, omit_background=True,
                                    clip=page.locator('canvas').bounding_box())
                finally:
                    browser.close()

        if time is None:
            options = {}
        else:
            options = {'time': time}
        with patch.object(capture, 'capture', side_effect=photograph):
            capture.render(output, (320, 240), mount_options(), **options)
        return states[0], Image.open(output).convert('RGBA')

    def test_a_default_on_motor_is_photographed_where_its_seconds_carry_it(self):
        rest, at_rest = self.photograph('rest', None)
        turned, at_two_and_a_half = self.photograph('turned', 2.5)
        self.assertEqual(rest, {'on': 1.0, 'time': 0.0})
        self.assertEqual(turned, {'on': 1.0, 'time': 2.5})
        self.assertNotEqual(at_rest.tobytes(), at_two_and_a_half.tobytes())


@needs_bundle
@needs_playwright
@needs_pil
class MarkedStagedDocumentTest(TestCase):
    """A staged document whose parts carry markings is photographed WITH
    them (design D10).

    `Capture.serve` serves the WHOLE staging directory, and the framework
    already stages marking artifacts beside the models it copies, so
    `machinome snapshot --renderer web` photographs markings the moment the
    widget draws them -- with no change to `capture.py` and none to
    `mount_options`. That is a claim, and this proves it with a marked
    staging rather than asserting it.

    The probe is `test_widget_e2e.MarkedDocumentPixelsTest`'s: both parts
    of this fixture declare no colour and render through
    `MeshNormalMaterial`, whose `normal * 0.5 + 0.5` output is NEUTRAL
    only where |nx| = |ny| = |nz| -- which a cylinder about z and an
    axis-aligned box never reach -- while both declared marking colours,
    `#FFFFFF` and `#C0C0C0`, are neutral under the scene's near-white
    lights.
    """

    NEUTRAL_SPREAD = 20
    NEUTRAL_FLOOR = 40

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)

    def photograph(self, staging):
        output = os.path.join(self.tempdir.name, f'{staging.name}.png')
        Capture(str(staging)).render(output, (480, 360), mount_options())
        return Image.open(output).convert('RGB')

    def marking_pixels(self, image):
        """Count the pixels showing a marking's own colour."""
        found = 0
        for red, green, blue in image.getdata():
            if (max(red, green, blue) - min(red, green, blue) <= self.NEUTRAL_SPREAD
                    and min(red, green, blue) >= self.NEUTRAL_FLOOR):
                found += 1
        return found

    def test_a_marked_model_is_photographed_with_its_markings(self):
        marked = published_marked(Path(self.tempdir.name) / 'marked')
        twin = published_marked(Path(self.tempdir.name) / 'twin')
        strip_markings(twin / 'viewer.json')

        with_markings = self.marking_pixels(self.photograph(marked))
        without = self.marking_pixels(self.photograph(twin))

        self.assertGreater(with_markings, 500,
                           'the photograph shows no marking')
        self.assertLess(without, 100,
                        'the same staging with its markings removed was '
                        'photographed with one anyway')


@needs_bundle
@needs_playwright
@needs_pil
class FullscreenCaptureTest(TestCase):
    """A capture never carries the full-screen control (OpenSpec
    `go-fullscreen`, `snapshot-capture` spec). The MARKED fixture declares
    no `$t` and no program, so its only placement is the bottom-right
    corner overlay (design D2) -- exactly the pixels a transparent
    photograph promises are not there, and exactly where the control
    would otherwise stand."""

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.staging = published_marked(Path(self.tempdir.name) / 'staging')
        self.capture = Capture(str(self.staging))

    def test_the_mount_page_shows_no_visible_fullscreen_control(self):
        self.capture.add_viewer(mount_options())
        with self.capture.serve() as base, sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=[
                '--no-sandbox', '--disable-gpu', '--use-angle=swiftshader',
            ])
            try:
                page = browser.new_page(viewport={'width': 320, 'height': 240})
                page.goto(f'{base}/index.html')
                page.wait_for_function(
                    'document.body.dataset.ready || document.body.dataset.error')
                self.assertIsNone(page.locator('body').get_attribute('data-error'))
                # Hidden by the mount page's own rule, not absent: proves
                # the CSS actually reaches the element it names, whether
                # or not this headless browser offers full screen at all.
                self.assertEqual(
                    page.locator('.machinome-fullscreen:visible').count(), 0)
            finally:
                browser.close()

    def test_the_photograph_has_a_transparent_bottom_right_corner(self):
        output = os.path.join(self.tempdir.name, 'shot.png')
        self.capture.render(output, (320, 240), mount_options())
        image = Image.open(output).convert('RGBA')
        # 36px is the corner control's own square (fullscreen.ts,
        # CORNER_BUTTON_STYLE); comfortably inside it without also
        # covering the whole canvas.
        size = 36
        corner = image.crop(
            (image.width - size, image.height - size, image.width, image.height))
        self.assertEqual(set(corner.getchannel('A').getdata()), {0})


@needs_bundle
@needs_playwright
@needs_pil
class StillCapturePageTest(TestCase):
    """Observe the page produced by render, using the shipped bundle.

    The wrapper only records public calls and RAF callbacks; it changes no
    viewer options, machine requests, layout or pixels.
    """

    OBSERVE = r"""
const mount = MachinomeViewer.mount;
MachinomeViewer = {...MachinomeViewer, mount: (...args) => mount(...args).then(viewer => {
  window.captureViewer = viewer;
  window.captureProbe = {options: args[2], view: viewer.view(), redraws: 0,
    requests: 0, runs: [], bank: viewer.machine().state()};
  const setView = viewer.setView;
  viewer.setView = view => { window.captureProbe.redraws++; return setView(view); };
  const machineOf = viewer.machine;
  viewer.machine = () => {
    const machine = machineOf();
    for (const name of ['signal', 'restore', 'reset']) {
      const original = machine[name];
      machine[name] = (...args) => { window.captureProbe.requests++; return original(...args); };
    }
    const run = machine.run;
    machine.run = (...args) => { window.captureProbe.runs.push(args[0]); return run(...args); };
    return machine;
  };
  return viewer;
})};
"""

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)

    def observe(self, staging, options, time=0.0):
        capture = Capture(str(staging))
        output = Path(self.tempdir.name) / f'{staging.name}.png'

        def photograph(path, imgsize):
            with capture.serve() as base, sync_playwright() as runtime:
                browser = capture.launch(runtime.chromium)
                try:
                    page = browser.new_page(viewport={'width': 320, 'height': 240})
                    page.add_init_script("""
                      window.captureFrames = 0;
                      const raf = window.requestAnimationFrame.bind(window);
                      window.requestAnimationFrame = callback => raf(time => {
                        window.captureFrames++; callback(time);
                      });
                    """)
                    bundle = (staging / 'machinome-viewer.js').read_text()
                    page.route('**/machinome-viewer.js', lambda route:
                               route.fulfill(body=bundle + '\n' + self.OBSERVE,
                                             content_type='text/javascript'))
                    page.goto(f'{base}/index.html')
                    page.wait_for_function(
                        'document.body.dataset.ready || document.body.dataset.error')
                    self.assertIsNone(page.locator('body').get_attribute('data-error'))
                    probe = page.evaluate('window.captureProbe')
                    actual_view = page.evaluate('captureViewer.view()')
                    # OrbitControls normalizes its spherical coordinates on
                    # every public setView; allow its sub-picometre rounding.
                    for field in ('camera', 'target', 'up'):
                        for axis in ('x', 'y', 'z'):
                            self.assertAlmostEqual(actual_view[field][axis],
                                                   probe['view'][field][axis], places=10)
                    self.assertEqual(actual_view['fov'], probe['view']['fov'])
                    if 'view' in options:
                        for field in ('camera', 'target'):
                            for axis, value in zip(('x', 'y', 'z'), options['view'][field]):
                                self.assertAlmostEqual(actual_view[field][axis], value, places=10)
                        self.assertEqual(actual_view['fov'], options['fov'])
                        self.assertEqual(list(actual_view['up'].values()), options['up'])
                    document = json.loads((staging / 'viewer.json').read_text())
                    # Loaded at rest: every input and state at its default
                    # and the clock at zero; then run for the instant alone.
                    expected = {name: declared['default'] for name, declared in
                                {**document['drivers'], **document['states']}.items()}
                    self.assertEqual(probe['bank'], {**expected, 'time': 0.0})
                    self.assertEqual(probe['runs'], [time] if time else [])
                    self.assertEqual(page.evaluate('captureViewer.machine().state().time'),
                                     time)
                    self.assertEqual(probe['requests'], 0)
                    frames = page.evaluate('captureFrames')
                    page.wait_for_timeout(160)
                    later = page.evaluate('captureFrames')
                    self.assertEqual(probe['options'].get('renderMode'), 'on-demand')
                    self.assertEqual(probe['redraws'], 1)
                    self.assertEqual(later, frames)
                    page.screenshot(path=path, omit_background=True,
                                    clip=page.locator('canvas').bounding_box())
                    return probe
                finally:
                    browser.close()

        with patch.object(capture, 'capture', side_effect=photograph):
            capture.render(str(output), (320, 240), options, time=time)
        image = Image.open(output).convert('RGBA')
        self.assertEqual(image.size, (320, 240))
        self.assertEqual(image.getpixel((0, 0))[3], 0)
        self.assertEqual(image.getchannel('A').getextrema(), (0, 255))
        return image

    def test_an_instant_and_the_camera_are_kept_without_a_frame_loop(self):
        first = published_build(Path(self.tempdir.name) / 'first')
        later = published_build(Path(self.tempdir.name) / 'later')
        view = ((80, -100, 90), (0, 0, 0))
        a = self.observe(first, mount_options(view=view, up=(0, 0, 1), fov=40))
        b = self.observe(later, mount_options(view=view, up=(0, 0, 1), fov=40),
                         time=2.5)
        self.assertNotEqual(a.tobytes(), b.tobytes())

    def test_a_document_with_instructions_is_drawn_on_demand_sending_nothing(self):
        staging = published_calculator(Path(self.tempdir.name) / 'instructions')
        document = json.loads((staging / 'viewer.json').read_text())
        self.assertEqual(sorted(document['instructions']), ['Set four', 'Stroke'])
        self.observe(staging, mount_options(), time=0.25)

    def test_a_document_carrying_no_machine_remains_a_loader_refusal(self):
        staging = published_calculator(Path(self.tempdir.name) / 'malformed')
        path = staging / 'viewer.json'
        document = json.loads(path.read_text())
        del document['machine']
        path.write_text(json.dumps(document))
        output = Path(self.tempdir.name) / 'invalid.png'
        with self.assertRaisesRegex(CaptureError, 'machine'):
            Capture(str(staging)).render(str(output), (320, 240), mount_options())
        self.assertFalse(output.exists())
