# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A part is drawn in its material, in a real browser.

OpenSpec `draw-a-part-in-its-material`, design Decisions 2, 4, 5 and 6.
The documents are the framework's scratch model of glass over an interior,
exported as `tests/fixtures/materials/` (a floor and a seat of painted
steel, a chromed knob, a front and a rear pane of clear glass, a pane under
window film, a painted assembly, a colourless part, a legacy colour string
and a lamp whose glass lens is lit by a switch; the running cabin's knob is
also a press that switches the lamp on), read through the shipped
bundle in Chromium with SwiftShader and never patched.

A clear pane is drawn at an opacity of 0.1 over what is behind it, blended
on the canvas's 8-bit values, so no pixel it covers moves by more than a
tenth of 255 when it is shown or hidden: `CLEAR_STEP`. A pane under film is
drawn at 0.73, mostly its own colour.

Class `PicturesTest` takes the pictures of design Decision 6 for a person
to look at, under `tests/_build_materials_evidence/pictures/<first 12 hex
of the bundle's SHA-256>/`. It runs only when
``MACHINOME_MATERIALS_PICTURES`` is set. It keeps a copy of the bundle
under `tests/_build_materials_evidence/bundles/`, and with
``MACHINOME_MATERIALS_CAR`` naming the Pobeda car's build it draws that
build with the bundle of the materials campaign's second cycle (SHA-256
`BASE_BUNDLE`, from that copy) and with this checkout's, from the same two
views, and requires the pictures equal pixel for pixel. With
``MACHINOME_MATERIALS_CAR_COPY`` naming the published body of the car's
copy whose constants are materials, it draws that body on the build's
meshes. Nothing is written into a build: each is served from a temporary
directory of links to its entries. Timings are this machine's headless
browser under software rendering, never a graphics card's.
"""

import hashlib
import io
import json
import os
import shutil
import statistics
import tempfile
import unittest
from pathlib import Path

from machinome.viewer.web.bundle import bundle_path
from machinome.viewer.web.capture import carries_clocked, carries_program
from tests.support import FIXTURES, needs_bundle, needs_pil, needs_playwright, serve_directory
from tests.test_one_lighting import capture_options, launch, serve

try:
    from PIL import Image, ImageChops
except ImportError:  # pragma: no cover - guarded by needs_pil
    Image = ImageChops = None


FIXTURE = FIXTURES / 'materials'
RECEIPT = json.loads((FIXTURE / 'receipt.json').read_text())
ROOTS = {'posed': 'Cabin', 'running': 'RunningCabin', 'clocked': 'ClockedCabin'}

#: The most a pixel may move, in steps of 255, when a clear pane before it
#: is shown or hidden: its opacity of 0.1 times the widest step, 255.
CLEAR_STEP = 26

WIDTH, HEIGHT = 800, 600
PAGE = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
html,body{{margin:0}}#host{{width:{WIDTH}px;height:{HEIGHT}px}}canvas{{display:block}}
.machinome-fullscreen{{display:none!important}}
</style></head><body><div id="host"></div><script src="machinome-viewer.js"></script></body></html>
"""

#: The cabin seen from before its front pane, the seat and the rear pane
#: behind it.
FRONT = {'camera': [0, -260, 40], 'target': [0, 0, 20], 'up': [0, 0, 1], 'fov': 35}
#: The cabin seen from its left, through the pane under film.
LEFT = {'camera': [-300, 0, 40], 'target': [0, 0, 20], 'up': [0, 0, 1], 'fov': 35}
#: The lamp's lens seen from above, the seat below it.
ABOVE = {'camera': [0, -1, 300], 'target': [0, 0, 0], 'up': [0, 1, 0], 'fov': 35}

#: World points: the seat's front face, the rear pane above the seat
#: (behind the front pane), the seat's left face (behind the film), and
#: the lens's top face (above the seat).
SEAT_FRONT = [0, -15, 12]
REAR_ABOVE_SEAT = [30, 50, 40]
SEAT_LEFT = [-25, 0, 12]
LENS_TOP = [0, 0, 64]
#: The centre of the running cabin's knob, which the front pane covers
#: seen from `FRONT`.
KNOB = [32, -22, 4]


def looks(name):
    """Every node's published `color` in the producer's receipt, by path
    below the root."""
    prefix = ROOTS[name] + '/'
    return {qualified[len(prefix):] if qualified.startswith(prefix) else '': look
            for qualified, look in RECEIPT['documents'][name]['looks'].items()}


def base_colour(look):
    """What the assembly reports for a published look: its base colour."""
    if look is None or isinstance(look, str):
        return look
    if 'when' in look:
        return base_colour(look['off'])
    return look['base_color']


class MaterialFixtureTest(unittest.TestCase):
    def test_the_exports_are_the_producers(self):
        for name, expected in RECEIPT['documents'].items():
            with self.subTest(name=name):
                root = FIXTURE / name
                raw = (root / 'manifest.json').read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), expected['sha256'])
                document = json.loads(raw)
                self.assertEqual(document['version'], 16)
                self.assertEqual(carries_program(document), expected['program'])
                self.assertEqual(carries_clocked(document), expected['clocked'])
                for model, digest in expected['models'].items():
                    self.assertEqual(hashlib.sha256((root / model).read_bytes()).hexdigest(), digest)
                published = {}

                def walk(node, path):
                    published['/'.join(path)] = node['color']
                    for child in node.get('children', []):
                        walk(child, path + [child['name']])
                walk(document['root'], [])
                self.assertEqual(published, looks(name))


@needs_bundle
@needs_playwright
@needs_pil
class MaterialDrawingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='viewer-materials-')
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        shutil.copytree(FIXTURE, root / 'fixture')
        shutil.copy2(bundle_path(), root / 'machinome-viewer.js')
        (root / 'harness.html').write_text(PAGE)
        server = serve_directory(root)
        self.url = server.__enter__()
        self.addCleanup(server.__exit__, None, None, None)
        self.browser = launch(self)
        self.page = self.browser.new_page(viewport={'width': WIDTH, 'height': HEIGHT})
        self.errors = []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        self.page.goto(self.url + '/harness.html')

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def mount(self, name='posed', view=FRONT):
        self.page.evaluate("""async ([name, view]) => {
          if (window.viewer) viewer.dispose();
          window.viewer = await MachinomeViewer.mount('#host', `fixture/${name}/manifest.json`, {
            animation: 'external', autoplay: false, partControls: 'none', driverControls: 'none',
            ...(name === 'running' ? {run: {autostart: false, dt: 0.1}} : {renderMode: 'on-demand'}),
            view: {camera: view.camera, target: view.target}});
          viewer.setView(view);
          const flat = (node, path, out) => {
            out[path.join('/')] = node.color;
            node.children.forEach((child) => flat(child, [...path, child.name], out));
            return out;
          };
          window.colours = () => flat(viewer.assembly(), [], {});
        }""", [name, view])

    def look(self, view):
        self.page.evaluate('(view) => viewer.setView(view)', view)

    def shot(self):
        raw = self.page.locator('#host canvas').screenshot()
        return Image.open(io.BytesIO(raw)).convert('RGB')

    def at(self, point):
        """The canvas pixel a world point lands on."""
        spot = self.page.evaluate("""(point) => {
          const at = viewer.project(point);
          const box = document.querySelector('#host canvas').getBoundingClientRect();
          return [Math.round(at.x - box.left), Math.round(at.y - box.top)];
        }""", point)
        self.assertTrue(0 <= spot[0] < WIDTH and 0 <= spot[1] < HEIGHT, spot)
        return tuple(spot)

    def pixel(self, point):
        return self.shot().getpixel(self.at(point))

    def hide(self, *names, visible=False):
        for name in names:
            self.page.evaluate('([path, visible]) => viewer.setVisible(path, visible)',
                               [name.split('/'), visible])

    def show(self, *names):
        self.hide(*names, visible=True)

    def highlight(self, paths, options):
        """Highlight ``paths`` and keep the function that puts it back.
        Wrapped in a function: Playwright calls a string expression whose
        value is a function, which would put the highlight back at once."""
        self.page.evaluate('([paths, options]) => { window.putBack = viewer.highlight(paths, options); }',
                           [paths, options])

    def put_back(self):
        self.page.evaluate('() => { putBack(); }')

    @staticmethod
    def step(one, other):
        return max(abs(a - b) for a, b in zip(one, other))

    # -- the documents -------------------------------------------------

    def test_each_kind_of_version_16_runs_as_its_own(self):
        for name in ('posed', 'running', 'clocked'):
            with self.subTest(name=name):
                self.mount(name)
                self.assertEqual(self.page.evaluate('viewer.run() !== null'), name == 'running')
                self.assertEqual(self.page.evaluate('viewer.machine() !== null'), name == 'clocked')
                self.assertEqual(self.page.evaluate("viewer.driver('switch')"), 0)

    def test_the_assembly_colour_is_the_base_colour_of_each_look(self):
        """A string or null: the base colour of the look the part shows,
        its own or its nearest ancestor's."""
        self.mount()
        published = looks('posed')
        expected = {}
        for path, look in published.items():
            parts = path.split('/') if path else []
            while look is None and parts:
                parts = parts[:-1]
                look = published['/'.join(parts)]
            expected[path] = base_colour(look)
        self.assertEqual(self.page.evaluate('colours()'), expected)
        self.assertEqual(expected['trim/panel'], '#5288a4')

    # -- Decision 2: see-through ---------------------------------------

    def test_a_seat_is_seen_through_the_front_pane_under_a_faint_veil(self):
        self.mount()
        behind = self.pixel(SEAT_FRONT)
        self.hide('front')
        bare = self.pixel(SEAT_FRONT)
        step = self.step(behind, bare)
        print('seat through the front pane', behind, 'without it', bare, 'step', step, flush=True)
        self.assertGreater(step, 1, 'the pane is not drawn')
        self.assertLessEqual(step, CLEAR_STEP, 'the pane hides more than a tenth of the seat')

    def test_the_rear_pane_is_drawn_through_the_front_pane(self):
        self.mount()
        both = self.pixel(REAR_ABOVE_SEAT)
        self.hide('rear')
        front_only = self.pixel(REAR_ABOVE_SEAT)
        self.show('rear')
        self.hide('front')
        rear_only = self.pixel(REAR_ABOVE_SEAT)
        self.hide('rear')
        neither = self.pixel(REAR_ABOVE_SEAT)
        print('rear above the seat: both', both, 'front only', front_only,
              'rear only', rear_only, 'neither', neither, flush=True)
        self.assertNotEqual(both, front_only, 'the rear pane is not seen through the front')
        self.assertNotEqual(rear_only, neither, 'the rear pane is not drawn')
        self.assertLessEqual(self.step(front_only, neither), CLEAR_STEP)

    def test_a_pane_under_film_is_mostly_its_own_colour_and_faintly_shows_the_seat(self):
        self.mount(view=LEFT)
        filmed = self.pixel(SEAT_LEFT)
        self.hide('filmed')
        bare = self.pixel(SEAT_LEFT)
        self.show('filmed')
        # The painted trim stands behind the seat on this line of sight, in
        # the seat's own paint: both go, and the film is over nothing.
        self.hide('seat', 'trim')
        filmed_empty = self.pixel(SEAT_LEFT)
        print('seat through the film', filmed, 'without the film', bare,
              'the film with no seat behind', filmed_empty, flush=True)
        self.assertGreater(self.step(filmed, bare), CLEAR_STEP, 'the film is drawn as faint as clear glass')
        self.assertNotEqual(filmed, filmed_empty, 'nothing is seen through the film')

    # -- Decision 3: the overlays on a pane ----------------------------

    def test_a_highlighted_pane_stays_see_through(self):
        self.mount()
        plain = self.pixel(SEAT_FRONT)
        self.highlight([['front']], {'color': '#00ff00'})
        lit = self.pixel(SEAT_FRONT)
        self.put_back()
        print('seat through the front pane, plain', plain, 'pane highlighted', lit, flush=True)
        self.assertNotEqual(lit, plain, 'the highlight is not drawn')
        self.assertLessEqual(self.step(lit, plain), CLEAR_STEP, 'the highlighted pane hides the seat')
        self.assertEqual(self.pixel(SEAT_FRONT), plain)

    def test_a_ghosted_clear_pane_keeps_its_opacity_and_shows_the_highlighted_part(self):
        self.mount()
        self.highlight([['seat']], {'others': 'keep'})
        kept = self.pixel(SEAT_FRONT)
        self.put_back()
        self.highlight([['seat']], {'others': 'ghost'})
        ghosted = self.pixel(SEAT_FRONT)
        self.hide('front')
        bare = self.pixel(SEAT_FRONT)
        print('the lit seat through the pane kept', kept, 'ghosted', ghosted, 'no pane', bare, flush=True)
        self.assertEqual(ghosted, kept, 'a ghosted clear pane is drawn at another opacity than 0.1')
        self.assertLessEqual(self.step(ghosted, bare), CLEAR_STEP)

    # -- Decision 5: the lamp ------------------------------------------

    def test_the_lens_is_see_through_lit_and_see_through_on_one_body(self):
        self.mount(view=ABOVE)
        sequence = RECEIPT['lens']['sequence']
        seen = []
        for step in sequence:
            self.page.evaluate("(value) => viewer.setDriver('switch', value)", step['switch'])
            self.assertEqual(self.page.evaluate('colours()')['lamp/lens'], base_colour(step['color']))
            seen.append(self.pixel(LENS_TOP))
        self.hide('lamp/lens')
        bare = self.pixel(LENS_TOP)
        print('the lens off, on, off', seen, 'without it', bare, flush=True)
        self.assertLessEqual(self.step(seen[0], bare), CLEAR_STEP, 'the dark lens is not see-through')
        self.assertGreater(self.step(seen[1], bare), CLEAR_STEP, 'the lit lens is see-through')
        self.assertEqual(seen[2], seen[0])

    # -- Decision 4: picking stays as it is ----------------------------

    def test_a_part_behind_a_pane_is_not_found_at_a_point_the_pane_covers(self):
        """`partOnScreen` sees through ghosted parts only: through a pane it
        finds the seat behind it nowhere, and finds it once the pane is
        hidden or ghosted. What a press or a hover reaches is the nearest
        visible part, a pane included."""
        self.mount()
        covered = self.page.evaluate("viewer.partOnScreen(['seat'])")
        self.assertIsNotNone(covered['rect'])
        self.assertIsNone(covered['point'], 'the seat is found through the pane')
        self.highlight([['seat']], {'others': 'ghost'})
        self.assertIsNotNone(self.page.evaluate("viewer.partOnScreen(['seat']).point"))
        self.put_back()
        self.hide('front')
        self.assertIsNotNone(self.page.evaluate("viewer.partOnScreen(['seat']).point"))

    def test_a_press_on_a_control_seen_through_a_pane_names_no_control(self):
        """The running cabin's one control, a press on its knob that
        switches the lamp on, seen from before the cabin through the front
        pane. The press lands on the pane and names no control, as it does
        on any part in front; with the pane hidden the same press names the
        knob and the run switches the lamp on."""
        self.page.evaluate("""async (view) => {
          window.viewer = await MachinomeViewer.mount('#host', 'fixture/running/manifest.json', {
            animation: 'external', autoplay: false, driverControls: 'none',
            run: {dt: 0.1}, view: {camera: view.camera, target: view.target}});
          viewer.setView(view);
          window.outcomes = [];
          viewer.run().onOutcome((outcome) => outcomes.push(outcome));
          window.knob = () => viewer.controls().find((control) => control.name === 'press knob');
        }""", FRONT)
        self.assertEqual(self.page.evaluate('viewer.controls().map((c) => c.name)'), ['press knob'])
        covered = self.page.evaluate('knob()')
        self.assertIsNotNone(covered['rect'], 'the knob is not on screen')
        self.assertIsNone(covered['point'], 'a press reaches the knob through the pane')
        at = self.page.evaluate('viewer.project(%s)' % json.dumps(KNOB))
        self.page.mouse.click(at['x'], at['y'])
        self.page.wait_for_timeout(1500)
        self.assertEqual(self.page.evaluate('outcomes'), [], 'the press through the pane was taken')
        self.assertEqual(self.page.evaluate("viewer.run().state().switch"), 0)
        self.hide('front')
        self.assertIsNotNone(self.page.evaluate('knob().point'), 'the bare knob is not reached')
        self.page.mouse.click(at['x'], at['y'])
        self.page.wait_for_function("viewer.run().state().switch === 1", timeout=10_000)
        print('press at', at, 'through the pane: no outcome; without it:',
              self.page.evaluate('outcomes'), flush=True)


# ---------------------------------------------------------------------
# The pictures of design Decision 6.

EVIDENCE = Path(__file__).parent / '_build_materials_evidence'
PICTURES = EVIDENCE / 'pictures'
BUNDLES = EVIDENCE / 'bundles'
#: The bundle of the materials campaign's second cycle, the base of this
#: change, built from `e9edff39` before any source change.
BASE_BUNDLE = 'd200b9999812759a30f2d86300dd71172dd3d19193f3716cef9e595a83bbb875'

CAR = Path(os.environ['MACHINOME_MATERIALS_CAR']) if os.environ.get('MACHINOME_MATERIALS_CAR') else None
CAR_COPY = (Path(os.environ['MACHINOME_MATERIALS_CAR_COPY'])
            if os.environ.get('MACHINOME_MATERIALS_CAR_COPY') else None)

#: The car seen from before and above its bonnet, through the left pane of
#: its divided windscreen, toward the front bench.
THROUGH_THE_WINDSCREEN = {'camera': [-600, -250, 1500], 'target': [1300, 0, 650],
                          'up': [0, 0, 1], 'fov': 35}

P_WIDTH, P_HEIGHT = 960, 540
P_PAGE = '__materials.html'
P_COPY = '__materials-copy.json'

P_MOUNT = """async ([bundle, source, options]) => {
  await new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = bundle; script.onload = resolve; script.onerror = reject;
    document.head.appendChild(script);
  });
  const started = performance.now();
  window.viewer = await MachinomeViewer.mount('#host', source, options);
  const took = performance.now() - started;
  for (let i = 0; i < 2; i += 1) await new Promise((resolve) => requestAnimationFrame(resolve));
  const view = viewer.view();
  const plain = (v) => [v.x, v.y, v.z];
  return {took, view: {camera: plain(view.camera), target: plain(view.target),
                       up: plain(view.up), fov: view.fov}};
}"""

#: Sets a view and answers how long the frame took to be drawn.
P_LOOK = """async ([view, continuous]) => {
  const started = performance.now();
  viewer.setView(view);
  const count = continuous ? 3 : 2;
  for (let i = 0; i < count; i += 1) await new Promise((resolve) => requestAnimationFrame(resolve));
  return performance.now() - started;
}"""

P_HARNESS = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:transparent}}
#host{{width:{P_WIDTH}px;height:{P_HEIGHT}px}}
canvas{{display:block;background:transparent}}
.machinome-fullscreen{{display:none!important}}
</style></head><body><div id="host"></div></body></html>
"""


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@needs_bundle
@needs_playwright
@needs_pil
@unittest.skipUnless(os.environ.get('MACHINOME_MATERIALS_PICTURES'),
                     'MACHINOME_MATERIALS_PICTURES is not set')
class PicturesTest(unittest.TestCase):
    """The pictures the reviewer shows the pilot. (a) and (c) are only
    taken; (b) must be equal pixel for pixel."""

    @classmethod
    def setUpClass(cls):
        cls.current = digest(bundle_path())
        BUNDLES.mkdir(parents=True, exist_ok=True)
        kept = BUNDLES / f'{cls.current}.js'
        if not kept.exists():
            shutil.copy2(bundle_path(), kept)
        print('pictures: bundle', cls.current, 'kept as', kept, flush=True)

    def stage(self, directory, bundles, extra=None):
        """A temporary directory of links to ``directory``'s entries, the
        named bundles and the harness page."""
        temp = tempfile.TemporaryDirectory(prefix='viewer-materials-p-')
        self.addCleanup(temp.cleanup)
        out = Path(temp.name)
        for entry in directory.iterdir():
            (out / entry.name).symlink_to(entry)
        for name, source in bundles.items():
            shutil.copy2(source, out / name)
        if extra is not None:
            (out / P_COPY).symlink_to(extra)
        (out / P_PAGE).write_text(P_HARNESS)
        return serve(self, out)

    def photograph(self, browser, url, bundle, source, document, views, name, shots,
                   before=None):
        """Mount ``source`` with ``bundle``, take one picture per view and
        answer the frame times. ``before`` runs in the page after the mount."""
        options = capture_options(document)
        continuous = options.get('renderMode', 'continuous') == 'continuous'
        page = browser.new_page(viewport={'width': P_WIDTH, 'height': P_HEIGHT})
        page.set_default_timeout(3_600_000)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        times = {}
        try:
            page.goto(url + P_PAGE)
            mounted = page.evaluate(P_MOUNT, [bundle, source, options])
            if before is not None:
                page.evaluate(before)
            for view_name, view in views.items():
                view = mounted['view'] if view is None else view
                frames = [page.evaluate(P_LOOK, [view, continuous]) for _ in range(5)]
                times[view_name] = round(statistics.median(frames), 1)
                box = page.locator('#host canvas').bounding_box()
                page.screenshot(path=str(shots / f'{name}-{view_name}.png'), omit_background=True,
                                clip=box, timeout=3_600_000)
            print('picture', name, 'mounted in (ms, software rendering)', round(mounted['took'], 1),
                  'median frame (ms, software rendering)', times, 'default view', mounted['view'],
                  flush=True)
        finally:
            page.close()
        self.assertEqual(errors, [], f'{name}: the page raised')
        return times

    def test_a_the_scratch_model(self):
        shots = PICTURES / self.current[:12]
        shots.mkdir(parents=True, exist_ok=True)
        browser = launch(self)
        url = self.stage(FIXTURE / 'posed', {'machinome-viewer.js': bundle_path()})
        document = json.loads((FIXTURE / 'posed' / 'manifest.json').read_text())
        views = {'default': None, 'front': FRONT, 'left': LEFT, 'above': ABOVE}
        self.photograph(browser, url, 'machinome-viewer.js', 'manifest.json', document, views,
                        'cabin', shots)
        lit = "viewer.setDriver('switch', 1)"
        self.photograph(browser, url, 'machinome-viewer.js', 'manifest.json', document,
                        {'default': None, 'above': ABOVE}, 'cabin-lamp-on', shots, before=lit)
        # Each highlight inside a function: Playwright calls a string
        # expression whose value is a function, which would put it back.
        for mode in ('keep', 'dim', 'ghost'):
            highlight = f"() => {{ viewer.highlight([['front']], {{others: '{mode}'}}); }}"
            self.photograph(browser, url, 'machinome-viewer.js', 'manifest.json', document,
                            {'front': FRONT}, f'cabin-front-pane-highlighted-{mode}', shots,
                            before=highlight)
        for mode in ('dim', 'ghost'):
            self.photograph(browser, url, 'machinome-viewer.js', 'manifest.json', document,
                            {'front': FRONT}, f'cabin-seat-highlighted-others-{mode}', shots,
                            before=f"() => {{ viewer.highlight([['seat']], {{others: '{mode}'}}); }}")

    @unittest.skipUnless(CAR, 'MACHINOME_MATERIALS_CAR names no build')
    def test_b_the_car_drawn_unchanged(self):
        base = BUNDLES / f'{BASE_BUNDLE}.js'
        self.assertTrue(base.is_file(), f'the base bundle is not kept at {base}')
        self.assertEqual(digest(base), BASE_BUNDLE)
        browser = launch(self)
        url = self.stage(CAR, {'__base.js': base, '__current.js': bundle_path()})
        document = json.loads((CAR / 'viewer.json').read_text())
        views = {'default': None, 'windscreen': THROUGH_THE_WINDSCREEN}
        shots = {}
        for label, bundle, sha in (('base', '__base.js', BASE_BUNDLE),
                                   ('current', '__current.js', self.current)):
            shots[label] = PICTURES / sha[:12]
            shots[label].mkdir(parents=True, exist_ok=True)
            self.photograph(browser, url, bundle, 'viewer.json', document, views, 'car', shots[label])
        for view in views:
            one = Image.open(shots['base'] / f'car-{view}.png').convert('RGBA')
            other = Image.open(shots['current'] / f'car-{view}.png').convert('RGBA')
            difference = ImageChops.difference(one, other)
            counted = sum(1 for pixel in difference.getdata() if max(pixel) > 0)
            widest = max(max(pixel) for pixel in difference.getdata())
            print('(b)', view, 'pixels that differ', counted, 'of', one.size[0] * one.size[1],
                  'largest difference', widest, flush=True)
            with self.subTest(view=view):
                self.assertEqual(one.size, other.size)
                self.assertEqual((counted, widest), (0, 0), 'the car is not drawn unchanged')

    @unittest.skipUnless(CAR and CAR_COPY, 'MACHINOME_MATERIALS_CAR_COPY names no published body')
    def test_c_the_car_in_its_materials(self):
        shots = PICTURES / self.current[:12]
        shots.mkdir(parents=True, exist_ok=True)
        browser = launch(self)
        url = self.stage(CAR, {'__current.js': bundle_path()}, extra=CAR_COPY)
        document = json.loads(CAR_COPY.read_text())
        views = {'default': None, 'windscreen': THROUGH_THE_WINDSCREEN}
        self.photograph(browser, url, '__current.js', P_COPY, document, views, 'car-copy', shots)
        self.photograph(browser, url, '__current.js', 'viewer.json',
                        json.loads((CAR / 'viewer.json').read_text()), views, 'car', shots)


if __name__ == '__main__':
    unittest.main()
