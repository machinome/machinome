# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""How fast the machine's time runs, driven through a real page with
playwright: every machine is offered the panel's speed ladder, and the
handle's ``speed()``/``setSpeed()`` and the control are one door
(OpenSpec ``real-time-playback``, as the one machine keeps it).

The ladder itself is decided by the pure ``playback.ts`` and tested in the
widget suite.
"""

import tempfile
from pathlib import Path
from unittest import TestCase

from .support import (
    HAS_PLAYWRIGHT, export_with_widget, needs_bundle, needs_playwright,
    serve_directory,
)
from .test_widget_e2e import HARNESS_PAGE

if HAS_PLAYWRIGHT:
    from playwright.sync_api import sync_playwright


@needs_bundle
@needs_playwright
class RealTimePlaybackTest(TestCase):

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.out_dir = export_with_widget(Path(self.tempdir.name) / 'export')
        (self.out_dir / 'harness.html').write_text(HARNESS_PAGE)
        server = serve_directory(self.out_dir)
        base = server.__enter__()
        self.addCleanup(server.__exit__, None, None, None)
        self.harness_url = f'{base}/harness.html'

    def in_page(self, script):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=[
                '--no-sandbox', '--disable-gpu', '--use-angle=swiftshader',
            ])
            try:
                page = browser.new_page(viewport={'width': 800, 'height': 600})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(self.harness_url)
                page.wait_for_function('typeof MachinomeViewer !== "undefined"')
                result = page.evaluate(script)
                self.assertEqual(errors, [], f'uncaught page errors: {errors}')
                return result
            finally:
                browser.close()

    def test_every_machine_is_offered_the_speed_ladder(self):
        result = self.in_page("""async () => {
          const host = document.getElementById('host');
          const viewer = await MachinomeViewer.mount(host, 'manifest.json', {});
          const select = host.querySelector('select.panel-speed');
          return { speed: viewer.speed(), selected: select.value,
                   label: select.getAttribute('aria-label'),
                   options: [...select.options].map((o) => o.value),
                   labels: [...select.options].map((o) => o.textContent),
                   readout: host.querySelectorAll('.machine-time, .panel-elapsed').length };
        }""")
        self.assertEqual(result['speed'], 1)
        self.assertEqual(result['selected'], '1')
        self.assertEqual(result['label'], 'Speed')
        self.assertEqual(result['options'],
                         ['0.1', '0.25', '0.5', '1', '2', '5', '10', '60',
                          '360', '3600'])
        self.assertEqual(result['labels'][3], '×1')
        # No readout of elapsed time.
        self.assertEqual(result['readout'], 0)

    def test_the_control_and_the_handle_are_one_door(self):
        result = self.in_page("""async () => {
          const host = document.getElementById('host');
          const viewer = await MachinomeViewer.mount(host, 'manifest.json',
                                                     { speed: 720 });
          const select = host.querySelector('select.panel-speed');
          const hostSet = { speed: viewer.speed(), selected: select.value,
                            options: [...select.options].map((o) => o.value) };
          select.value = '60';
          select.dispatchEvent(new Event('change'));
          const fromControl = viewer.speed();
          viewer.setSpeed(3600);
          const fromHandle = select.value;
          let refused = null;
          try { viewer.setSpeed(0); } catch (error) { refused = String(error); }
          return { hostSet, fromControl, fromHandle, refused,
                   kept: viewer.speed() };
        }""")
        self.assertEqual(result['hostSet']['speed'], 720)
        self.assertEqual(result['hostSet']['selected'], '720')
        # A host-set speed the ladder lacks is offered, in order.
        self.assertIn('720', result['hostSet']['options'])
        options = [float(v) for v in result['hostSet']['options']]
        self.assertEqual(options, sorted(options))
        self.assertEqual(result['fromControl'], 60)
        self.assertEqual(result['fromHandle'], '3600')
        self.assertIn('machine().stop()', result['refused'])
        self.assertEqual(result['kept'], 3600)

    def test_the_speed_multiplies_the_machine_s_time(self):
        """The spinner's motor turns its blades a turn a second; at x10 a
        wall second carries the machine's clock about ten seconds."""
        result = self.in_page("""async () => {
          const host = document.getElementById('host');
          const viewer = await MachinomeViewer.mount(host, 'manifest.json', {});
          const machine = viewer.machine();
          const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
          viewer.setSpeed(10);
          const from = machine.state().time;
          const wall = performance.now();
          await sleep(1000);
          return { machine: machine.state().time - from,
                   wall: (performance.now() - wall) / 1000 };
        }""")
        self.assertGreater(result['machine'], 10 * result['wall'] * 0.5)
        self.assertLessEqual(result['machine'], 10 * result['wall'] + 1e-6)
