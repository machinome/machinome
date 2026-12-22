# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A part's coat and sheen are drawn, in a real browser.

OpenSpec `draw-a-coat-and-a-sheen`, design Decisions 2, 4, 5 and 6. The
documents are the framework's scratch model of the Pobeda car's surfaces,
exported as `tests/fixtures/coat/`: the Baltic blue lacquer, the enamel and
the ivory plastic each beside its uncoated twin, the woven cloth with a
sheen beside its twin, a surface with both, a coated glass, a plain colour,
an assembly lacquered over a part that declares nothing, and a lamp whose
switch lacquers its shade and gives its cushion a sheen. They are read
through the shipped bundle in Chromium with SwiftShader and never patched.

Every part is the same rounded panel, so a panel and its twin are compared
pixel for pixel from `MEASURE`, a view from so far away that the two are
drawn as translates of one another: each panel's own pixels are found by
hiding it, shrunk by two pixels from their edge, and laid over its twin's
at the offset between their projected centres. The lamp's shade, off, has
the matt twin's very look, and its cushion, off, the felt's: those two
pairs differ by where they stand alone, and are the measure the coated
pairs are held against.

Class `PicturesTest` takes the pictures of design Decision 6 for a person
to look at, under `tests/_build_materials_evidence/c5/pictures/<first 12
hex of the bundle's SHA-256>/`. It runs only when ``MACHINOME_COAT_PICTURES``
is set. It keeps a copy of the bundle under
`tests/_build_materials_evidence/c5/bundles/`. It draws the previous
cycle's materials fixture, which publishes no coat and no sheen, with the
bundle built from the one simulation model alone (SHA-256 `BASE_BUNDLE`,
from that copy) and with this checkout's, from the same two views, and
requires the pictures equal pixel for pixel. With ``MACHINOME_COAT_CAR``
naming the Pobeda car's build, it compares that build the same way; with
``MACHINOME_COAT_CAR_COPY`` naming the published body of the car's copy
whose panels show their file's surfaces, it draws that body on the build's
meshes. Each of the two needs a build of the car in the one form: neither
bundle opens a document of an older form. Nothing is written into a
build: each is served from a temporary directory of links to its
entries. Timings are this machine's headless browser under software
rendering, never a graphics card's.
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
from tests.support import FIXTURES, needs_bundle, needs_pil, needs_playwright, serve_directory
from tests.test_one_lighting import capture_options, launch, serve

try:
    from PIL import Image, ImageChops, ImageFilter
except ImportError:  # pragma: no cover - guarded by needs_pil
    Image = ImageChops = ImageFilter = None


FIXTURE = FIXTURES / 'coat'
RECEIPT = json.loads((FIXTURE / 'receipt.json').read_text())
ROOTS = {'posed': 'Showroom', 'counting': 'CountingShowroom'}

WIDTH, HEIGHT = 800, 600
PAGE = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
html,body{{margin:0}}#host{{width:{WIDTH}px;height:{HEIGHT}px}}canvas{{display:block}}
.machinome-fullscreen{{display:none!important}}
</style></head><body><div id="host"></div><script src="machinome-viewer.js"></script></body></html>
"""

#: The showroom from far above and before it, every panel's rounded top
#: toward the camera, at a field of view so narrow that every panel is
#: drawn from nearly the same direction.
MEASURE = {'camera': [0, 30 - 4472.1, 8944.3], 'target': [0, 30, 0], 'up': [0, 0, 1], 'fov': 0.8}
#: The front row from before it and a little above, near enough to see
#: each panel's highlight.
FRONT = {'camera': [0, -330, 120], 'target': [0, 0, 0], 'up': [0, 0, 1], 'fov': 30}

#: Each coated or sheened panel and its twin without the layer; the two
#: pairs of one look at two places.
PAIRS = {
    'lacquer': ('lacquered', 'matt'),
    'enamel': ('enamel', 'bare_enamel'),
    'ivory': ('ivory', 'bare_ivory'),
    'cloth': ('velvet', 'felt'),
}
CONTROLS = {'matt at two places': ('lamp/shade', 'matt'), 'felt at two places': ('lamp/cushion', 'felt')}
#: The plan's figures for the probe's three coated materials, on a ball and
#: a wing-like form: mean and largest difference in levels of 255. Recorded
#: beside, never held to.
PLAN = {'lacquer': (4.3, 33), 'enamel': (7.7, 36), 'ivory': (1.1, 61)}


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


def centres(document):
    """Each node's world position, by path below the root: the sum of its
    and its ancestors' translations, the only operations the showroom
    declares."""
    out = {}

    def walk(node, path, at):
        for operation in node.get('operations', []):
            assert operation[0] == 't', operation
            at = [a + float(b) for a, b in zip(at, operation[1])]
        out['/'.join(path)] = at
        for child in node.get('children', []):
            walk(child, path + [child['name']], at)
    walk(document['root'], [], [0.0, 0.0, 0.0])
    return out


class CoatFixtureTest(unittest.TestCase):
    def test_the_exports_are_the_producers(self):
        for name, expected in RECEIPT['documents'].items():
            with self.subTest(name=name):
                root = FIXTURE / name
                raw = (root / 'manifest.json').read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), expected['sha256'])
                document = json.loads(raw)
                self.assertEqual(document['version'], 17)
                self.assertEqual(expected['version'], 17)
                self.assertTrue(expected['machine'])
                self.assertIn('machine', document)
                for model, digest in expected['models'].items():
                    self.assertEqual(hashlib.sha256((root / model).read_bytes()).hexdigest(), digest)
                published = {}

                def walk(node, path):
                    published['/'.join(path)] = node['color']
                    for child in node.get('children', []):
                        walk(child, path + [child['name']])
                walk(document['root'], [])
                self.assertEqual(published, looks(name))


def mask(one, other, shrink=2):
    """The pixels that differ between two pictures, shrunk by ``shrink``
    pixels from their edge."""
    difference = ImageChops.difference(one, other).convert('L').point(lambda v: 255 if v else 0)
    if shrink:
        difference = difference.filter(ImageFilter.MinFilter(2 * shrink + 1))
    return difference


def count(pixels):
    """How many pixels of a one-channel picture are not 0."""
    return sum(pixels.histogram()[1:])


def widest(difference):
    """How many pixels of a difference are not 0 in some channel, and the
    largest difference in any channel."""
    channels = difference.split()
    most = channels[0]
    for channel in channels[1:]:
        most = ImageChops.lighter(most, channel)
    histogram = most.histogram()
    return sum(histogram[1:]), max(level for level, many in enumerate(histogram) if many)


@needs_bundle
@needs_playwright
@needs_pil
class CoatDrawingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='viewer-coat-')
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
        self.document = json.loads((FIXTURE / 'posed' / 'manifest.json').read_text())

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def mount(self, name='posed', view=MEASURE):
        self.page.evaluate("""async ([name, view]) => {
          if (window.viewer) viewer.dispose();
          window.viewer = await MachinomeViewer.mount('#host', `fixture/${name}/manifest.json`, {
            renderMode: 'on-demand', partControls: 'none', driverControls: 'none',
            view: {camera: view.camera, target: view.target}});
          viewer.setView(view);
          const flat = (node, path, out) => {
            out[path.join('/')] = node.color;
            node.children.forEach((child) => flat(child, [...path, child.name], out));
            return out;
          };
          window.colours = () => flat(viewer.assembly(), [], {});
        }""", [name, view])

    def shot(self):
        raw = self.page.locator('#host canvas').screenshot()
        return Image.open(io.BytesIO(raw)).convert('RGB')

    def hide(self, *names, visible=False):
        for name in names:
            self.page.evaluate('([path, visible]) => viewer.setVisible(path, visible)',
                               [name.split('/'), visible])

    def show(self, *names):
        self.hide(*names, visible=True)

    def switch(self, value):
        self.page.evaluate("""(value) => {
          viewer.machine().signal('switch', {to: value}); viewer.machine().run(1);
        }""", value)

    def highlight(self, paths, options):
        """Highlight ``paths`` inside a function: Playwright calls a string
        expression whose value is a function, which would put it back."""
        self.page.evaluate('([paths, options]) => { window.putBack = viewer.highlight(paths, options); }',
                           [paths, options])

    def put_back(self):
        self.page.evaluate('() => { putBack(); }')

    def own(self, name, shrink=2):
        """The pixels the part at ``name`` draws, found by hiding it."""
        whole = self.shot()
        self.hide(name)
        without = self.shot()
        self.show(name)
        return mask(whole, without, shrink), whole

    def at(self, path):
        point = centres(self.document)[path]
        spot = self.page.evaluate("""(point) => {
          const at = viewer.project(point);
          const box = document.querySelector('#host canvas').getBoundingClientRect();
          return [at.x - box.left, at.y - box.top];
        }""", point)
        return spot

    def compare(self, one, other):
        """The mean and the largest difference, in levels of 255 and the
        widest channel, between the part at ``one`` and the part at
        ``other`` laid over it at the offset of their projected centres,
        over the pixels both draw; and how many pixels that is."""
        mask_one, picture = self.own(one)
        mask_other, _ = self.own(other)
        (x1, y1), (x2, y2) = self.at(one), self.at(other)
        dx, dy = round(x2 - x1), round(y2 - y1)
        values = []
        width, height = picture.size
        pixels, a, b = picture.load(), mask_one.load(), mask_other.load()
        for y in range(height):
            for x in range(width):
                u, v = x + dx, y + dy
                if a[x, y] and 0 <= u < width and 0 <= v < height and b[u, v]:
                    values.append(max(abs(p - q) for p, q in zip(pixels[x, y], pixels[u, v])))
        self.assertGreater(len(values), 500, f'{one} and {other} share too few pixels')
        return statistics.fmean(values), max(values), len(values)

    # -- the documents -------------------------------------------------

    def test_each_export_mounts_with_its_machine(self):
        for name in ROOTS:
            with self.subTest(name=name):
                self.mount(name)
                self.assertEqual(self.page.evaluate('viewer.machine() !== null'), True)
                self.assertEqual(self.page.evaluate("viewer.machine().state().switch"), 0)

    def test_the_assembly_colour_is_the_base_colour_of_each_look(self):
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
        self.assertEqual(expected['bonnet/panel'], '#5288a4')
        self.assertEqual(expected['satin'], '#7c4f35')
        self.switch(1)
        self.assertEqual(self.page.evaluate('colours()'), expected)

    # -- Decision 2: a coat and a sheen beside their twins -------------

    def test_a_lacquered_panel_differs_from_its_twin(self):
        """Each coated or sheened panel against its twin, beside two pairs
        of one look at two places. The lacquer is held to differ from its
        twin, on average, by more than a look differs from itself at two
        places; every figure is printed for the evidence. The largest
        differences are not held: one look at two places differs at its
        highlight by as much as a coat does, where the two highlights do
        not fall on the same pixel."""
        self.mount()
        controls = {name: self.compare(*pair) for name, pair in CONTROLS.items()}
        pairs = {name: self.compare(*pair) for name, pair in PAIRS.items()}
        for name, (mean, widest, count) in {**controls, **pairs}.items():
            print(f'{name}: mean {mean:.2f}, largest {widest}, over {count} pixels'
                  + (f' (plan: {PLAN[name][0]}, {PLAN[name][1]})' if name in PLAN else ''), flush=True)
        noise = max(mean for mean, _, _ in controls.values())
        self.assertGreater(pairs['lacquer'][0], noise, 'the lacquer is drawn as its twin')

    # -- Decision 5: the lamp ------------------------------------------

    def test_the_lamps_switch_changes_its_shade_and_cushion_and_nothing_else(self):
        self.mount()
        sequence = RECEIPT['lamp']['sequence']
        seen = []
        for step in [*sequence, sequence[1]]:
            self.switch(step['switch'])
            colours = self.page.evaluate('colours()')
            self.assertEqual(colours['lamp/shade'], step['shade']['base_color'])
            self.assertEqual(colours['lamp/cushion'], step['cushion']['base_color'])
            seen.append(self.shot())
        shade, _ = self.own('lamp/shade', shrink=0)
        cushion, _ = self.own('lamp/cushion', shrink=0)
        bodies = ImageChops.lighter(shade, cushion)
        changed = mask(seen[0], seen[1], shrink=0)
        outside = ImageChops.subtract(changed, bodies)
        on_shade = ImageChops.multiply(changed, shade)
        on_cushion = ImageChops.multiply(changed, cushion)
        counts = {'changed': count(changed), 'outside': count(outside),
                  'shade': count(on_shade), 'cushion': count(on_cushion),
                  'shade body': count(shade), 'cushion body': count(cushion)}
        print('the lamp off to on, pixels', counts, flush=True)
        for name, body in (('shade', shade), ('cushion', cushion)):
            inside = body.filter(ImageFilter.MinFilter(5)).load()
            off, on = seen[0].load(), seen[1].load()
            values = [max(abs(p - q) for p, q in zip(off[x, y], on[x, y]))
                      for y in range(HEIGHT) for x in range(WIDTH) if inside[x, y]]
            print(f'the {name} on against off, one body: mean {statistics.fmean(values):.2f}, '
                  f'largest {max(values)}, over {len(values)} pixels', flush=True)
        self.assertEqual(counts['outside'], 0, 'the switch changes a pixel of no lamp part')
        self.assertGreater(counts['shade'], 0, "the shade's coat is not drawn")
        self.assertGreater(counts['cushion'], 0, "the cushion's sheen is not drawn")
        self.assertIsNone(ImageChops.difference(seen[0], seen[2]).getbbox(), 'off again is not off')
        self.assertIsNone(ImageChops.difference(seen[1], seen[3]).getbbox(), 'on again is not on')

    # -- Decision 4: the overlays on a coated part ---------------------

    def test_a_highlighted_lacquered_panel_and_ghosted_coated_parts(self):
        self.mount()
        lacquered, plain = self.own('lacquered')
        enamel, _ = self.own('enamel')
        self.hide('enamel')
        bare = self.shot()
        self.show('enamel')

        def mean(picture, mask, channel=None):
            pixels, inside = picture.load(), mask.load()
            values = [pixels[x, y] for y in range(picture.size[1]) for x in range(picture.size[0])
                      if inside[x, y]]
            if channel is not None:
                return statistics.fmean(value[channel] for value in values)
            return tuple(round(statistics.fmean(value[i] for value in values), 1) for i in range(3))

        self.highlight([['lacquered']], {'color': '#00ff00', 'others': 'ghost'})
        lit = self.shot()
        self.put_back()
        restored = self.shot()
        figures = {
            'lacquered plain': mean(plain, lacquered), 'lacquered lit': mean(lit, lacquered),
            'enamel plain': mean(plain, enamel), 'enamel ghosted': mean(lit, enamel),
            'enamel hidden': mean(bare, enamel),
        }
        print('highlighted lacquer, ghosted enamel (mean sRGB)', figures, flush=True)
        self.assertGreater(mean(lit, lacquered, 1) - mean(plain, lacquered, 1), 20,
                           'the lacquered panel is not lit green')
        distance = lambda one, other: max(abs(p - q) for p, q in zip(one, other))
        self.assertLess(distance(figures['enamel ghosted'], figures['enamel hidden']),
                        distance(figures['enamel plain'], figures['enamel hidden']) * 0.3,
                        'the coated enamel is not drawn at the ghost\'s opacity')
        self.assertIsNone(ImageChops.difference(plain, restored).getbbox(), 'the put-back leaves a mark')


# ---------------------------------------------------------------------
# The pictures of design Decision 6.

EVIDENCE = Path(__file__).parent / '_build_materials_evidence' / 'c5'
PICTURES = EVIDENCE / 'pictures'
BUNDLES = EVIDENCE / 'bundles'
#: The bundle built from `6d5e467a`, the one simulation model before a
#: coat or a sheen was merged onto it.
BASE_BUNDLE = '3581283f82232f3607243d06ed9219c7ceabb2f6f523550a1b709ca5423c1e13'
#: The previous cycle's posed fixture, which publishes no coat and no
#: sheen.
MATERIALS = FIXTURES / 'materials' / 'posed'

CAR = Path(os.environ['MACHINOME_COAT_CAR']) if os.environ.get('MACHINOME_COAT_CAR') else None
CAR_COPY = (Path(os.environ['MACHINOME_COAT_CAR_COPY'])
            if os.environ.get('MACHINOME_COAT_CAR_COPY') else None)

#: The car seen from before and above its bonnet, through the left pane of
#: its divided windscreen, toward the front bench (the previous cycle's).
THROUGH_THE_WINDSCREEN = {'camera': [-600, -250, 1500], 'target': [1300, 0, 650],
                          'up': [0, 0, 1], 'fov': 35}
#: The previous cycle's cabin from before its front pane.
CABIN_FRONT = {'camera': [0, -260, 40], 'target': [0, 0, 20], 'up': [0, 0, 1], 'fov': 35}

P_WIDTH, P_HEIGHT = 960, 540
P_PAGE = '__coat.html'
P_COPY = '__coat-copy.json'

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

#: The showroom's front row: the three coated panels and their twins.
P_FRONT_ROW = {'camera': [0, -200, 70], 'target': [0, 0, 0], 'up': [0, 0, 1], 'fov': 35}
#: Each coated or sheened panel beside its twin, the panel on the left,
#: near; the back row over the front one.
P_LACQUER = {'camera': [-60, -75, 40], 'target': [-60, 0, 0], 'up': [0, 0, 1], 'fov': 35}
P_ENAMEL = {'camera': [0, -75, 40], 'target': [0, 0, 0], 'up': [0, 0, 1], 'fov': 35}
P_IVORY = {'camera': [60, -75, 40], 'target': [60, 0, 0], 'up': [0, 0, 1], 'fov': 35}
P_CLOTH = {'camera': [-60, -30, 100], 'target': [-60, 30, 0], 'up': [0, 0, 1], 'fov': 35}
#: The satin and the coated glass from behind, the bare enamel seen
#: through the glass.
P_GLASS = {'camera': [10, 100, 35], 'target': [10, 15, 0], 'up': [0, 0, 1], 'fov': 35}
#: The lamp's shade and cushion, over the two rows before them.
P_LAMP = {'camera': [0, 0, 55], 'target': [0, 60, 0], 'up': [0, 0, 1], 'fov': 35}
#: The shade from behind and to its side, near, where its coat changed the
#: most pixels by the most of 48 views tried around it (`c5/glint.py`):
#: up to 20 levels of 255.
P_SHADE = {'camera': [4.5, 93.8, 22.5], 'target': [-15, 60, 0], 'up': [0, 0, 1], 'fov': 35}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@needs_bundle
@needs_playwright
@needs_pil
@unittest.skipUnless(os.environ.get('MACHINOME_COAT_PICTURES'), 'MACHINOME_COAT_PICTURES is not set')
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
        temp = tempfile.TemporaryDirectory(prefix='viewer-coat-p-')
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

    def compare(self, shots, name, views):
        for view in views:
            one = Image.open(shots['base'] / f'{name}-{view}.png').convert('RGBA')
            other = Image.open(shots['current'] / f'{name}-{view}.png').convert('RGBA')
            counted, largest = widest(ImageChops.difference(one, other))
            print('(b)', name, view, 'pixels that differ', counted, 'of', one.size[0] * one.size[1],
                  'largest difference', largest, flush=True)
            with self.subTest(name=name, view=view):
                self.assertEqual(one.size, other.size)
                self.assertEqual((counted, largest), (0, 0), f'{name} is not drawn unchanged')

    def test_a_the_scratch_model(self):
        shots = PICTURES / self.current[:12]
        shots.mkdir(parents=True, exist_ok=True)
        browser = launch(self)
        url = self.stage(FIXTURE / 'posed', {'machinome-viewer.js': bundle_path()})
        document = json.loads((FIXTURE / 'posed' / 'manifest.json').read_text())
        views = {'default': None, 'front-row': P_FRONT_ROW, 'lacquer': P_LACQUER, 'enamel': P_ENAMEL,
                 'ivory': P_IVORY, 'cloth': P_CLOTH, 'glass': P_GLASS, 'lamp': P_LAMP, 'measure': MEASURE}
        self.photograph(browser, url, 'machinome-viewer.js', 'manifest.json', document, views,
                        'showroom', shots)
        lit = "() => { viewer.machine().signal('switch', {to: 1}); viewer.machine().run(1); }"
        lamp = {'default': None, 'lamp': P_LAMP, 'shade': P_SHADE}
        self.photograph(browser, url, 'machinome-viewer.js', 'manifest.json', document,
                        {'shade': P_SHADE}, 'showroom', shots)
        self.photograph(browser, url, 'machinome-viewer.js', 'manifest.json', document,
                        lamp, 'showroom-lamp-on', shots, before=lit)
        # The lamp off against on, eight times the difference, for the eye.
        for view in lamp:
            off = Image.open(shots / f'showroom-{view}.png').convert('RGB')
            on = Image.open(shots / f'showroom-lamp-on-{view}.png').convert('RGB')
            difference = ImageChops.difference(off, on)
            changed, largest = widest(difference)
            print('(a) the lamp off against on,', view, 'pixels that differ', changed,
                  'largest difference', largest, flush=True)
            difference.point(lambda level: min(255, 8 * level)).save(
                shots / f'showroom-lamp-difference-x8-{view}.png')
        # The first switch to the physical material compiles its program:
        # each switch's frame timed, software rendering.
        page = browser.new_page(viewport={'width': P_WIDTH, 'height': P_HEIGHT})
        try:
            page.goto(url + P_PAGE)
            page.evaluate(P_MOUNT, ['machinome-viewer.js', 'manifest.json', capture_options(document)])
            page.evaluate('(view) => viewer.setView(view)', P_LAMP)
            switched = page.evaluate("""async () => {
              const times = [];
              for (const value of [1, 0, 1, 0, 1]) {
                const started = performance.now();
                viewer.machine().signal('switch', {to: value}); viewer.machine().run(1);
                for (let i = 0; i < 2; i += 1) await new Promise((resolve) => requestAnimationFrame(resolve));
                times.push(Math.round((performance.now() - started) * 10) / 10);
              }
              return times;
            }""")
        finally:
            page.close()
        print('(a) the lamp switched on, off, on, off, on: frame (ms, software rendering)', switched,
              flush=True)
        for mode in ('keep', 'dim', 'ghost'):
            highlight = f"() => {{ viewer.highlight([['lacquered']], {{others: '{mode}'}}); }}"
            self.photograph(browser, url, 'machinome-viewer.js', 'manifest.json', document,
                            {'lacquer': P_LACQUER}, f'showroom-lacquer-highlighted-{mode}', shots,
                            before=highlight)

    def unchanged(self, cases):
        """Draw each case with the base bundle and with this checkout's, and
        require the pictures equal pixel for pixel."""
        base = BUNDLES / f'{BASE_BUNDLE}.js'
        self.assertTrue(base.is_file(), f'the base bundle is not kept at {base}')
        self.assertEqual(digest(base), BASE_BUNDLE)
        browser = launch(self)
        shots = {}
        for label, sha in (('base', BASE_BUNDLE), ('current', self.current)):
            shots[label] = PICTURES / sha[:12]
            shots[label].mkdir(parents=True, exist_ok=True)
        bundles = {'__base.js': base, '__current.js': bundle_path()}
        for name, directory, source, views in cases:
            url = self.stage(directory, bundles)
            document = json.loads((directory / source).read_text())
            for label, bundle in (('base', '__base.js'), ('current', '__current.js')):
                self.photograph(browser, url, bundle, source, document, views, name, shots[label])
            self.compare(shots, name, views)

    def test_b_documents_without_a_coat_drawn_unchanged(self):
        self.unchanged((
            ('cabin', MATERIALS, 'manifest.json', {'default': None, 'front': CABIN_FRONT}),
        ))

    @unittest.skipUnless(CAR, 'MACHINOME_COAT_CAR names no build')
    def test_b_the_car_drawn_unchanged(self):
        self.unchanged((
            ('car', CAR, 'viewer.json', {'default': None, 'windscreen': THROUGH_THE_WINDSCREEN}),
        ))

    @unittest.skipUnless(CAR and CAR_COPY, 'MACHINOME_COAT_CAR_COPY names no published body')
    def test_c_the_car_in_its_files_surfaces(self):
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
