# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""A document of version 15: the conditional `(C ? A : B)`.

The framework's `machinome.math.when` publishes the language's own
conditional and declares version 15 (machinome `choose-by-a-condition`),
for the Pobeda car's seat, gear selector and hand brake, whose bounds
choose by state, and its lamps, whose colours do. OpenSpec
`read-a-conditional`. The fixtures are the framework scratch model's
standard exports (`tests/fixtures/conditional/`), mounted in the shipped
bundle and compared with the producer's own values in their receipt.
"""
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import tempfile
from unittest import TestCase

from machinome.viewer.web.bundle import bundle_path
from machinome.viewer.web.capture import (Capture, animates_time, carries_clocked,
                                         carries_program, mount_options)
from .support import needs_bundle, needs_pil, needs_playwright, serve_directory
from .test_widget_e2e import HARNESS_PAGE

FIXTURE = Path(__file__).parent / 'fixtures' / 'conditional'
SHOTS = Path(__file__).parent / '_shots' / 'conditional'
RECEIPT = json.loads((FIXTURE / 'receipt.json').read_text())
DARK, LIT = RECEIPT['lamp']['off'], RECEIPT['lamp']['on']


class VersionFifteenKindTest(TestCase):
    """From version 14 on the payload, not the number, says the kind."""

    def test_a_posed_version_fifteen_document_is_neither_clocked_nor_running(self):
        document = {'version': 15}
        self.assertFalse(carries_clocked(document))
        self.assertFalse(carries_program(document))
        self.assertTrue(animates_time(document))

    def test_a_clocked_version_fifteen_document_is_clocked(self):
        document = {'version': 15, 'clocked': {}}
        self.assertTrue(carries_clocked(document))
        self.assertFalse(carries_program(document))

    def test_a_running_version_fifteen_document_carries_its_program(self):
        document = {'version': 15, 'program': {}}
        self.assertFalse(carries_clocked(document))
        self.assertTrue(carries_program(document))
        self.assertFalse(animates_time(document))

    def test_the_rules_below_fourteen_do_not_move(self):
        self.assertTrue(carries_clocked({'version': 8}))
        self.assertTrue(carries_program({'version': 5}))
        self.assertFalse(carries_program({'version': 4}))
        self.assertFalse(carries_clocked({'version': 14}))
        self.assertFalse(carries_program({'version': 14}))


class ConditionalFixtureTest(TestCase):
    def test_standard_exports_and_models_match_the_producer_receipt(self):
        self.assertEqual(RECEIPT['producer'], 'machinome.core.export.export_node(widget=False)')
        for name, expected in RECEIPT['documents'].items():
            with self.subTest(name=name):
                root = FIXTURE / name
                raw = (root / 'manifest.json').read_bytes()
                self.assertEqual(sha256(raw).hexdigest(), expected['sha256'])
                self.assertEqual(json.loads(raw)['version'], 15)
                for model, digest in expected['models'].items():
                    self.assertEqual(sha256((root / model).read_bytes()).hexdigest(), digest)

    def test_each_holds_a_conditional_and_is_executed_by_its_payload(self):
        bench = json.loads((FIXTURE / 'bench' / 'manifest.json').read_text())
        lamp = json.loads((FIXTURE / 'lamp' / 'manifest.json').read_text())
        self.assertIn(' ? ', json.dumps(bench['clocked']['bounds']))
        self.assertIn(' ? ', json.dumps(lamp['root']))
        self.assertTrue(carries_clocked(bench))
        self.assertFalse(carries_program(bench))
        self.assertFalse(carries_clocked(lamp))
        self.assertFalse(carries_program(lamp))

    def test_the_receipt_holds_the_seat_catch(self):
        # Held while the lever is down, stopped at either end once lifted.
        requests = RECEIPT['bench']['requests']
        self.assertEqual(len(requests), len(RECEIPT['bench']['script']))
        self.assertEqual(requests[0]['admitted'], 0.0)
        travel = RECEIPT['bench']['travel']
        bounds = {stop[2] for request in requests[3:5] for stop in request['stops']}
        self.assertEqual(bounds, {travel, -travel})


@needs_bundle
@needs_playwright
@needs_pil
class ConditionalBrowserTest(TestCase):
    def setUp(self):
        from playwright.sync_api import sync_playwright
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        shutil.copytree(FIXTURE, root / 'fixture')
        shutil.copy2(bundle_path(), root / 'machinome-viewer.js')
        (root / 'harness.html').write_text(HARNESS_PAGE)
        server = serve_directory(root)
        self.url = server.__enter__()
        self.addCleanup(server.__exit__, None, None, None)
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        self.browser = pw.chromium.launch(args=['--no-sandbox', '--use-angle=swiftshader'])
        self.addCleanup(self.browser.close)
        self.page = self.browser.new_page(viewport={'width': 800, 'height': 600})
        self.page.set_default_timeout(60_000)
        self.errors = []
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.page.goto(self.url + '/harness.html')
        SHOTS.mkdir(parents=True, exist_ok=True)

    def mount(self, name, controls=False):
        self.page.evaluate("""async ({name,controls}) => {
          window.viewer = await MachinomeViewer.mount('#host', `fixture/${name}/manifest.json`, {
            animation:'external', autoplay:false, partControls:'none',
            driverControls:controls ? 'inline' : 'none',
            ...(controls ? {} : {renderMode:'on-demand'}) });
          viewer.setView({camera:[30,-60,50],target:[0,0,0]});
        }""", {'name': name, 'controls': controls})

    def shot(self, name=None):
        return self.page.screenshot(
            path=str(SHOTS / f'{name}.png') if name else None,
            style='.driver-controls,.clocked-controls,.run-controls { visibility:hidden !important; }')

    def test_the_bench_stops_where_the_producer_stops(self):
        self.mount('bench')
        page = self.page
        self.assertIsNone(page.evaluate('viewer.run()'))
        held = self.shot('bench-held')
        found = page.evaluate("""script => {
          const machine = viewer.machine();
          // The seat's world-aligned box, 40 x 20 x 6 about its travel,
          // projected: where the producer's bank puts it on screen.
          const placed = (x) => {
            const points = [];
            for (const dx of [-20, 20]) for (const dy of [-10, 10]) for (const dz of [-3, 3]) {
              points.push(viewer.project([x + dx, dy, dz]));
            }
            const xs = points.map(p => p.x), ys = points.map(p => p.y);
            const left = Math.min(...xs), top = Math.min(...ys);
            return {x: left, y: top, width: Math.max(...xs) - left, height: Math.max(...ys) - top};
          };
          return script.map(({input, ...request}) => {
            const answer = machine.move(input, request);
            const bank = machine.state();
            return {bank, admitted: answer.admitted,
              commits: answer.commits.map(c => [c.relations, c.fraction, c.value, c.targets]),
              stops: answer.stops.map(s => [s.coordinate, s.side, s.bound, s.value, s.input, s.fraction]),
              seat: viewer.partOnScreen(['seat']).rect, placed: placed(bank.slide)};
          });
        }""", RECEIPT['bench']['script'])
        expected = RECEIPT['bench']['requests']
        self.assertEqual(len(found), len(expected))
        for index, (one, want) in enumerate(zip(found, expected)):
            with self.subTest(step=index, request=RECEIPT['bench']['script'][index]):
                self.assertEqual(one['bank'], want['bank'])
                self.assertEqual(one['admitted'], want['admitted'])
                self.assertEqual(one['commits'], want['commits'])
                self.assertEqual(one['stops'], want['stops'])
                for key in ('x', 'y', 'width', 'height'):
                    self.assertAlmostEqual(one['seat'][key], one['placed'][key], places=6)
        # Lifted and slid to the high stop, the seat is drawn elsewhere.
        page.evaluate("viewer.machine().move('lift',{to:1}); viewer.machine().move('slide',{to:30})")
        self.assertEqual(page.evaluate('viewer.machine().state().slide'), RECEIPT['bench']['travel'])
        self.assertNotEqual(self.shot('bench-at-the-high-stop'), held)
        self.assertEqual(self.errors, [])

    def glass_pixel(self, image):
        point = self.page.evaluate("viewer.partOnScreen(['glass']).point")
        self.assertIsNotNone(point)
        return image.getpixel((round(point['x']), round(point['y'])))[:3]

    def test_the_lamp_chooses_its_colour(self):
        from PIL import Image
        self.mount('lamp', controls=True)
        page = self.page
        self.assertIsNone(page.evaluate('viewer.run()'))
        self.assertIsNone(page.evaluate('viewer.machine()'))
        color = 'viewer.assembly().children[0].color'
        self.assertEqual(page.evaluate(color), DARK)
        dark = self.shot('lamp-dark')
        slider = page.get_by_role('slider', name='switch', exact=True)
        slider.fill('1'); slider.dispatch_event('input')
        self.assertEqual(page.evaluate(color), LIT)
        lit = self.shot('lamp-lit')
        slider.fill('0'); slider.dispatch_event('input')
        self.assertEqual(page.evaluate(color), DARK)
        self.assertEqual(self.shot('lamp-dark-again'), dark)
        self.assertNotEqual(lit, dark)

        def chroma(rgb):
            top = max(rgb) or 1
            return [channel / top for channel in rgb]

        def distance(a, b):
            return sum((x - y) ** 2 for x, y in zip(chroma(a), chroma(b)))

        lit_rgb = self.glass_pixel(Image.open(io.BytesIO(lit)).convert('RGB'))
        dark_rgb = self.glass_pixel(Image.open(io.BytesIO(dark)).convert('RGB'))
        on = tuple(int(LIT[i:i + 2], 16) for i in (1, 3, 5))
        off = tuple(int(DARK[i:i + 2], 16) for i in (1, 3, 5))
        # The glass is drawn in the chosen colour, as lighting shades it: its
        # hue is the chosen colour's and not the other's.
        self.assertLess(distance(lit_rgb, on), distance(lit_rgb, off), (lit_rgb, dark_rgb))
        self.assertLess(distance(dark_rgb, off), distance(dark_rgb, on), (lit_rgb, dark_rgb))
        self.assertEqual(self.errors, [])


@needs_bundle
@needs_playwright
@needs_pil
class ConditionalCaptureTest(TestCase):
    def test_both_exports_capture_as_their_kinds(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory:
            for name in ('bench', 'lamp'):
                with self.subTest(name=name):
                    root = Path(directory) / name
                    shutil.copytree(FIXTURE / name, root)
                    # Capture's standard staging name aliases identical producer bytes.
                    shutil.copy2(root / 'manifest.json', root / 'viewer.json')
                    output = Path(directory) / f'{name}.png'
                    Capture(str(root)).render(str(output), (320, 240), mount_options())
                    image = Image.open(io.BytesIO(output.read_bytes())).convert('RGBA')
                    self.assertIn(255, image.getchannel('A').getdata())
