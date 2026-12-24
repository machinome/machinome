# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A figure is drawn bent by its bones, in a real browser.

OpenSpec `draw-a-figure`, design Decisions 1, 4 and 5. The document is the
framework's export `tests/fixtures/figure/`: a machine with two figures over
the same two files, a body shaded smooth and a shirt shaded flat, in two
colours, and beside it `posed.json`, where Python puts every vertex at three
states. It is read through the shipped bundle in Chromium with SwiftShader.

What must be seen is worked out from the numbers, never from another picture:
the outline a part must fill is painted from Python's vertices, projected by
the viewer, triangle by triangle; the direction each corner must be lit from
is worked out here, from the file's bytes and the bones, by turning points
about heads, and compared with the picture of a part in no colour, whose
pixels are its normals. `studio()` is the fixture's own document with one
figure alone, its bones turned by numbers the test writes.

With ``MACHINOME_FIGURE_PICTURES`` naming a directory, every picture is also
written there for a person to look at.
"""

import copy
import io
import json
import math
import os
import shutil
import statistics
import struct
import tempfile
import unittest
from pathlib import Path

from machinome.viewer.web.bundle import bundle_path
from tests.support import FIXTURES, needs_bundle, needs_pil, needs_playwright, serve_directory
from tests.test_coat_drawing import count, mask
from tests.test_one_lighting import launch

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:  # pragma: no cover - guarded by needs_pil
    Image = ImageChops = ImageDraw = ImageFilter = None


FIXTURE = FIXTURES / 'figure'
PICTURES = os.environ.get('MACHINOME_FIGURE_PICTURES')

WIDTH, HEIGHT = 800, 600
PAGE = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
html,body{{margin:0}}#host{{width:{WIDTH}px;height:{HEIGHT}px}}canvas{{display:block}}
.machinome-fullscreen{{display:none!important}}
</style></head><body><div id="host"></div><script src="machinome-viewer.js"></script></body></html>
"""


# ---------------------------------------------------------------------
# The file and the formula, read from the framework's tables.

class Skin:
    """The bytes of a `.skin` file, as the framework's design lays them
    out (`pose-a-figure-by-its-bones`, Decision 9)."""

    def __init__(self, path):
        raw = Path(path).read_bytes()
        mark, version, length = struct.unpack_from('<4sII', raw)
        assert (mark, version) == (b'MSKN', 1), (mark, version)
        self.header = json.loads(raw[12:12 + length])
        at = 12 + length

        def rows(kind, count, width):
            nonlocal at
            form = f'<{count * width}{kind}'
            values = struct.unpack_from(form, raw, at)
            at += struct.calcsize(form)
            return [values[k * width:(k + 1) * width] for k in range(count)]
        self.vertices = rows('f', self.header['vertices'], 3)
        self.bones = rows('H', self.header['vertices'], 4)
        self.weights = rows('f', self.header['vertices'], 4)
        self.corners = [one for one, in rows('I', self.header['corners'], 1)]
        self.normals = rows('f', self.header['corners'], 3)
        self.triangles = rows('I', self.header['triangles'], 3)
        assert at == len(raw), (at, len(raw))


def turned(point, degrees, axis):
    """`point` turned about `axis` through the origin (Rodrigues)."""
    size = math.sqrt(sum(value * value for value in axis))
    x, y, z = (value / size for value in axis)
    cos, sin = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    px, py, pz = point
    along = (x * px + y * py + z * pz) * (1 - cos)
    return (px * cos + (y * pz - z * py) * sin + x * along,
            py * cos + (z * px - x * pz) * sin + y * along,
            pz * cos + (x * py - y * px) * sin + z * along)


def carried(point, bone, bones, direction=False):
    """Where bone `bone` of `bones`, whose turns are written as numbers,
    carries `point`; a direction is turned and not moved."""
    while bone is not None:
        head = (0, 0, 0) if direction else bones[bone]['head']
        for _, angle, axis in bones[bone].get('turns', []):
            moved = turned([p - h for p, h in zip(point, head)], float(angle), axis)
            point = tuple(m + h for m, h in zip(moved, head))
        bone = bones[bone].get('parent')
    return point


def bent(skin, vertex, value, bones, direction=False):
    """The weighted mean of what the bones of `vertex` make of `value`."""
    parts = [(weight, carried(value, bone, bones, direction))
             for bone, weight in zip(skin.bones[vertex], skin.weights[vertex]) if weight]
    return tuple(sum(weight * part[k] for weight, part in parts) for k in range(3))


def unit(vector):
    size = math.sqrt(sum(value * value for value in vector))
    return tuple(value / size for value in vector)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def minus(a, b):
    return tuple(p - q for p, q in zip(a, b))


def dot(a, b):
    return sum(p * q for p, q in zip(a, b))


def angle_between(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, dot(unit(a), unit(b))))))


def view_of(points, direction=(0.35, -1.0, 0.3), fov=30):
    """A view of all of `points` from `direction`."""
    low = [min(point[k] for point in points) for k in range(3)]
    high = [max(point[k] for point in points) for k in range(3)]
    target = [(a + b) / 2 for a, b in zip(low, high)]
    reach = math.dist(low, high) / 2 / math.sin(math.radians(fov / 2))
    return {'camera': [t + reach * d for t, d in zip(target, unit(direction))],
            'target': target, 'up': [0, 0, 1], 'fov': fov}


def seen(direction, view):
    """A world direction in the camera's own axes: right, up, toward it."""
    back = unit(minus(view['camera'], view['target']))
    right = unit(cross(view['up'], back))
    return (dot(direction, right), dot(direction, cross(back, right)), dot(direction, back))


# ---------------------------------------------------------------------
# The fixture.

def walk(node, path=()):
    yield path, node
    for child in node.get('children', []):
        yield from walk(child, path + (child['name'],))


@unittest.skipUnless(FIXTURE.exists(), 'the figure export is not here')
class FigureFixtureTest(unittest.TestCase):
    """What the export holds, read with nothing of the viewer."""

    def test_it_is_two_figures_over_one_file_and_a_machine(self):
        document = json.loads((FIXTURE / 'manifest.json').read_text())
        self.assertEqual(document['version'], 18)
        self.assertIn('machine', document)
        figures = [node for _, node in walk(document['root']) if 'bones' in node]
        self.assertEqual(len(figures), 2)
        files = [[part['skin']['model'] for part in figure['children']] for figure in figures]
        self.assertEqual(files[0], files[1])
        self.assertNotEqual(figures[0]['color'], figures[1]['color'])
        for figure in figures:
            for part in figure['children']:
                header = Skin(FIXTURE / part['skin']['model']).header
                self.assertEqual([bone['name'] for bone in header['bones']],
                                 [bone['name'] for bone in figure['bones']])


@needs_bundle
@needs_playwright
@needs_pil
@unittest.skipUnless(FIXTURE.exists(), 'the figure export is not here')
class FigureDrawingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='viewer-figure-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(FIXTURE, self.root / 'fixture')
        shutil.copy2(bundle_path(), self.root / 'machinome-viewer.js')
        (self.root / 'harness.html').write_text(PAGE)
        server = serve_directory(self.root)
        self.url = server.__enter__()
        self.addCleanup(server.__exit__, None, None, None)
        self.browser = launch(self)
        self.page = self.browser.new_page(viewport={'width': WIDTH, 'height': HEIGHT})
        self.errors = []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        self.page.goto(self.url + '/harness.html')
        self.document = json.loads((FIXTURE / 'manifest.json').read_text())
        self.posed = json.loads((FIXTURE / 'posed.json').read_text())
        self.figures = [(path, node) for path, node in walk(self.document['root']) if 'bones' in node]
        parts = {Skin(FIXTURE / part['skin']['model']).header['object']: part
                 for part in self.figures[0][1]['children']}
        self.body, self.shirt = parts['Body'], parts['Shirt']
        self.skins = {part['name']: Skin(FIXTURE / part['skin']['model'])
                      for part in (self.body, self.shirt)}

    def tearDown(self):
        self.assertEqual(self.errors, [])

    # -- driving the page ----------------------------------------------

    def mount(self, document=None, view=None, controls='none'):
        """Mount `document`, the fixture's own by default, drawn on demand;
        or, with `controls`, by a loop whose machine's time is stopped."""
        name = 'manifest.json'
        if document is not None:
            name = 'studio.json'
            (self.root / 'fixture' / name).write_text(json.dumps(document))
        self.page.evaluate("""async ([name, controls]) => {
          if (window.viewer) viewer.dispose();
          window.viewer = await MachinomeViewer.mount('#host', `fixture/${name}`, {
            renderMode: controls === 'none' ? 'on-demand' : 'continuous',
            partControls: controls, driverControls: 'none'});
          if (controls !== 'none') viewer.machine().stop();
        }""", [name, controls])
        if view is not None:
            self.look(view)

    def look(self, view):
        self.page.evaluate('(view) => viewer.setView(view)', view)

    def pose(self, bank):
        self.page.evaluate("""(bank) => {
          const machine = viewer.machine();
          for (const [name, to] of Object.entries(bank)) machine.signal(name, {to});
          machine.run(1);
          viewer.setView(viewer.view());
        }""", bank)

    def shot(self, name=None):
        raw = self.page.locator('#host canvas').screenshot()
        if PICTURES and name:
            Path(PICTURES).mkdir(parents=True, exist_ok=True)
            (Path(PICTURES) / f'{name}.png').write_bytes(raw)
        return Image.open(io.BytesIO(raw)).convert('RGB')

    def visible(self, path, visible):
        self.page.evaluate('([path, visible]) => viewer.setVisible(path, visible)', [list(path), visible])

    def alone(self, path, name=None):
        """The picture of the part at `path` with nothing else drawn, and
        the pixels it fills."""
        others = [other for other, node in walk(self.document['root'])
                  if other != tuple(path) and ('model' in node or 'skin' in node)]
        for other in others:
            self.visible(other, False)
        picture = self.shot(name)
        self.visible(path, False)
        empty = self.shot()
        self.visible(path, True)
        for other in others:
            self.visible(other, True)
        return picture, mask(picture, empty, shrink=0)

    def project(self, points):
        """Where each world point lands on the picture."""
        return self.page.evaluate("""(points) => {
          const box = document.querySelector('#host canvas').getBoundingClientRect();
          return points.map((point) => {
            const at = viewer.project(point);
            return [at.x - box.left, at.y - box.top];
          });
        }""", [list(point) for point in points])

    # -- what must be seen ---------------------------------------------

    def outline(self, skin, vertices):
        """The pixels the triangles of `skin` cover with its vertices at
        `vertices`, in the world."""
        spots = self.project(vertices)
        drawn = Image.new('L', (WIDTH, HEIGHT))
        pen = ImageDraw.Draw(drawn)
        for triangle in skin.triangles:
            pen.polygon([tuple(spots[skin.corners[corner]]) for corner in triangle], fill=255)
        return drawn

    def assert_fills(self, filled, outline, what):
        """The drawn pixels are the outline's, but for its very edge."""
        beyond = count(ImageChops.subtract(filled, outline.filter(ImageFilter.MaxFilter(3))))
        missing = count(ImageChops.subtract(outline.filter(ImageFilter.MinFilter(3)), filled))
        self.assertGreater(count(outline), 1500, f'{what}: too small to judge')
        self.assertEqual((beyond, missing), (0, 0),
                         f'{what}: pixels drawn beyond the outline Python gives, and missing inside it')

    def studio(self, turns, **colours):
        """The fixture's document with its first figure alone, unplaced,
        its bones turned by the numbers of `turns`, a list of `(angle,
        axis)` for each bone's name, and its parts in `colours`."""
        document = copy.deepcopy(self.document)
        figure = copy.deepcopy(self.figures[0][1])
        figure.update(operations=[], color=None)
        for bone in figure['bones']:
            bone.pop('turns', None)
            if bone['name'] in turns:
                bone['turns'] = [['r', str(angle), list(axis)] for angle, axis in turns[bone['name']]]
        for part in figure['children']:
            part['operations'] = []
            part['color'] = colours.get(part['name'], '#888888')
        document['root'].update(operations=[], color=None, children=[figure])
        document.pop('controls', None)
        return document, figure

    def world(self, part, figure):
        skin = self.skins[part['name']]
        return [bent(skin, k, vertex, figure['bones']) for k, vertex in enumerate(skin.vertices)]

    def arm(self):
        """The arm of the skeleton, its turned bone farthest from the
        root: its place in the list and the direction it runs in."""
        skin, bones = self.skins[self.body['name']], self.figures[0][1]['bones']
        place = max(range(len(bones)), key=lambda k: ('parent' in bones[k], k))
        held = [vertex for k, vertex in enumerate(skin.vertices)
                if dict(zip(skin.bones[k], skin.weights[k])).get(place, 0) > 0.999]
        middle = [statistics.fmean(vertex[k] for vertex in held) for k in range(3)]
        return bones[place]['name'], place, unit(minus(middle, bones[place]['head']))

    # -- the shape -----------------------------------------------------

    def test_a_figure_fills_the_outline_python_gives_at_each_state(self):
        """The body and the shirt of each figure, whole across each joint,
        at the three states: no pixel outside the outline Python's vertices
        draw, none missing inside it."""
        everything = [vertex for state in self.posed['states']
                      for vertices in state['world'].values() for vertex in vertices]
        self.mount(view=view_of(everything))
        for number, state in enumerate(self.posed['states']):
            self.pose(state['inputs'])
            self.shot(f'state-{number}')
            for path, vertices in state['world'].items():
                path = tuple(path.split('/'))
                with self.subTest(state=state['inputs'], part=path):
                    _, filled = self.alone(path)
                    self.assert_fills(filled, self.outline(self.skins[path[-1]], vertices), '/'.join(path))

    # -- the light -----------------------------------------------------

    def normals(self, part, name):
        """For each sizeable facet of `part` seen in a studio picture that
        draws it by its normals: what its middle shows, what the file's
        directions, turned with the bones, give there, and the facet's own
        direction; all in the camera's axes."""
        arm, _, along = self.arm()
        across = unit(cross(along, (0, 0, 1)))
        turns = {arm: [(70, along), (-50, across)]}
        document, figure = self.studio(turns, **{self.body['name']: None, self.shirt['name']: None})
        vertices = self.world(part, figure)
        view = view_of(vertices)
        self.mount(document, view)
        for other in figure['children']:
            self.visible((figure['name'], other['name']), other['name'] == part['name'])
        picture = self.shot(name)
        skin = self.skins[part['name']]
        spots = self.project(vertices)
        eye = view['camera']
        depth = [math.dist(eye, vertex) for vertex in vertices]
        facets = [[skin.corners[corner] for corner in triangle] for triangle in skin.triangles]
        middles = [[statistics.fmean(spots[v][k] for v in facet) for k in (0, 1)] for facet in facets]

        def covered(which):
            """Whether another facet stands before this one's middle."""
            x, y = middles[which]
            own = statistics.fmean(depth[v] for v in facets[which])
            for other, facet in enumerate(facets):
                (ax, ay), (bx, by), (cx, cy) = (spots[v] for v in facet)
                if other == which or not (min(ax, bx, cx) <= x <= max(ax, bx, cx)
                                          and min(ay, by, cy) <= y <= max(ay, by, cy)):
                    continue
                whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
                if whole == 0:
                    continue
                v = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / whole
                w = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / whole
                if v < 0 or w < 0 or v + w > 1:
                    continue
                if sum(s * depth[k] for s, k in zip((1 - v - w, v, w), facet)) < own - 1:
                    return True
            return False

        found = []
        for which, (triangle, facet) in enumerate(zip(skin.triangles, facets)):
            a, b, c = (vertices[v] for v in facet)
            own = cross(minus(b, a), minus(c, a))
            towards = angle_between(own, minus(eye, a))
            (ax, ay), (bx, by), (cx, cy) = (spots[v] for v in facet)
            size = abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay)) / 2
            if towards > 70 or size < 12 or covered(which):
                continue
            wanted = [0.0, 0.0, 0.0]
            for corner, vertex in zip(triangle, facet):
                normal = unit(bent(skin, vertex, skin.normals[corner], figure['bones'], direction=True))
                wanted = [w + n for w, n in zip(wanted, normal)]
            x, y = middles[which]
            shown = [2 * level / 255 - 1 for level in picture.getpixel((int(x), int(y)))]
            found.append((shown, seen(wanted, view), seen(own, view)))
        self.assertGreater(len(found), 20, 'too few facets are seen to judge')
        return found

    def test_the_directions_turn_with_the_bones(self):
        """Each facet's middle shows the mean of the directions the file
        gives its corners, turned with them, across the joints too: so the
        body, one direction a vertex, does not show its facets, and the
        shirt, one a facet, does. The middle is found to a pixel, and a
        small facet at a bend turns by some degrees over one."""
        for part, name in ((self.body, 'body'), (self.shirt, 'shirt')):
            with self.subTest(part=name):
                found = self.normals(part, f'normals-{name}')
                off = [angle_between(shown, wanted) for shown, wanted, _ in found]
                facet = [angle_between(shown, own) for shown, _, own in found]
                print(f'{name}: {len(found)} facets, off the file\'s directions by '
                      f'{statistics.fmean(off):.2f} degrees, {max(off):.2f} at most; off the '
                      f'facet\'s own by {statistics.fmean(facet):.2f}, {max(facet):.2f} at most', flush=True)
                self.assertLess(statistics.fmean(off), 1.5)
                self.assertLess(max(off), 8)
        self.assertEqual(len(self.skins[self.body['name']].corners),
                         len(self.skins[self.body['name']].vertices))
        self.assertGreater(len(self.skins[self.shirt['name']].corners),
                           2 * len(self.skins[self.shirt['name']].vertices))

    def test_an_arm_turned_over_is_lit_from_the_same_side(self):
        """The arm turned half round about its own line looks as it did:
        the side now up is lit as the side that was up."""
        arm, place, along = self.arm()
        skin = self.skins[self.body['name']]
        pictures, spots = [], None
        for angle in (0, 180):
            document, figure = self.studio({arm: [(angle, along)]}, **{self.body['name']: '#c58c6a'})
            vertices = self.world(self.body, figure)
            held = [vertices[k] for k in range(len(vertices))
                    if dict(zip(skin.bones[k], skin.weights[k])).get(place, 0) > 0.999]
            if spots is None:
                view = view_of(held, direction=unit((*cross(along, (0, 0, 1))[:2], 0.05)))
            self.mount(document, view)
            self.visible((figure['name'], self.shirt['name']), False)
            pictures.append(self.shot(f'arm-turned-{angle}').convert('L'))
            if spots is None:
                spots = self.project(held)
        left, right = min(x for x, _ in spots) + 10, max(x for x, _ in spots) - 10
        top, bottom = min(y for _, y in spots), max(y for _, y in spots)
        self.assertGreater(bottom - top, 30)
        box = (int(left), int(top + (bottom - top) * 0.1), int(right), int(bottom - (bottom - top) * 0.1))
        middle = (box[1] + box[3]) // 2
        level = [[statistics.fmean(picture.crop((box[0], a, box[2], b)).tobytes())
                  for a, b in ((box[1], middle), (middle, box[3]))] for picture in pictures]
        print('the arm, its upper and lower half: at rest', [round(v, 1) for v in level[0]],
              'turned over', [round(v, 1) for v in level[1]], flush=True)
        self.assertGreater(level[0][0] - level[0][1], 15, 'the arm at rest is not lit from above')
        for rest, over in zip(*level):
            self.assertLess(abs(rest - over), 4, 'the arm turned over is lit from another side')

    # -- the look ------------------------------------------------------

    def average(self, picture, inside):
        pixels, held = picture.load(), inside.load()
        values = [pixels[x, y] for y in range(HEIGHT) for x in range(WIDTH) if held[x, y]]
        return tuple(round(statistics.fmean(value[k] for value in values), 1) for k in range(3))

    def test_two_colours_a_highlight_and_a_ghost(self):
        state = self.posed['states'][1]
        self.mount(view=view_of([vertex for vertices in state['world'].values() for vertex in vertices]))
        self.pose(state['inputs'])
        plain = self.shot()
        one, other = (path + (self.body['name'],) for path, _ in self.figures)
        inside, colour = {}, {}
        for path in (one, other):
            whole = self.shot()
            self.visible(path, False)
            inside[path] = mask(whole, self.shot(), shrink=2)
            self.visible(path, True)
            colour[path] = self.average(plain, inside[path])
            self.assertGreater(count(inside[path]), 500)
        self.visible(other, False)
        hidden = self.average(self.shot(), inside[other])
        self.visible(other, True)
        self.page.evaluate("""([path]) => {
          window.putBack = viewer.highlight([path], {color: '#00ff00', others: 'ghost'});
        }""", [list(one)])
        lit = self.shot('highlighted-and-ghosted')
        self.page.evaluate('() => { putBack(); }')
        after = {'lit': self.average(lit, inside[one]), 'ghosted': self.average(lit, inside[other])}
        print('two bodies (mean sRGB)', colour[one], colour[other], after, 'nothing there', hidden, flush=True)
        self.assertGreater(max(abs(a - b) for a, b in zip(colour[one], colour[other])), 25,
                           'the two figures are drawn in one colour')
        self.assertGreater(after['lit'][1] - colour[one][1], 20, 'the first body is not lit green')
        far = max(abs(a - b) for a, b in zip(colour[other], hidden))
        self.assertLess(max(abs(a - b) for a, b in zip(after['ghosted'], hidden)), 0.35 * far,
                        'the other body is not drawn as a ghost')
        self.assertIsNone(ImageChops.difference(plain, self.shot()).getbbox(), 'the put-back leaves a mark')

    def test_a_layer_shows_the_shirt_alone_bent_as_its_figure_stands(self):
        layered = [(path, node) for path, node in walk(self.document['root'])
                   if 'skin' in node and node.get('layers')]
        self.assertEqual(len(layered), 1)
        path, node = layered[0]
        state = self.posed['states'][2]
        vertices = state['world']['/'.join(path)]
        self.mount(view=view_of(vertices))
        self.pose(state['inputs'])
        self.page.evaluate('(key) => viewer.show(viewer.layer(key))', node['layers'][0])
        shown = self.shot('the-shirts-layer')
        self.visible(path, False)
        filled = mask(shown, self.shot(), shrink=0)
        self.assert_fills(filled, self.outline(self.skins[path[-1]], vertices), 'the layer')
        everything = ImageChops.difference(shown, Image.new('RGB', shown.size, (255, 255, 255)))
        self.assertEqual(everything.convert('L').getbbox(), filled.getbbox())

    # -- the hand ------------------------------------------------------

    def test_a_press_reaches_the_raised_hand_and_not_its_place_at_rest(self):
        """The body is pressed where Python puts the end of its arm."""
        path, figure = self.figures[0]
        body = path + (self.body['name'],)
        document = copy.deepcopy(self.document)
        inputs = [name for name in document['drivers']]
        rest, raised = self.posed['states'][0], self.posed['states'][1]
        name = next(name for name in inputs
                    if rest['inputs'].get(name) != raised['inputs'].get(name))
        document['drivers']['pressed'] = {'default': 0, 'range': None, 'unit': 'mm',
                                          'dtype': None, 'scale': None}
        # A button names a joint: the figure's, which the press leaves still.
        node = next(node for where, node in walk(document['root']) if where == path)
        node['operations'] = [['r', '(pressed * 0)', [0, 0, 1]], *node['operations']]
        document['instructions'] = {'Press': {'by': {'pressed': 1}, 'duration': 0.1}}
        document['controls'] = {'press': {
            'kind': 'button', 'part': list(body), 'instruction': 'Press', 'joint': list(path),
            'coordinate': '.'.join(path) + '.press', 'axis': [0, 0, 1], 'origin': [0, 0, 0],
            'unit': 'deg', 'domain': 'rotational'}}
        skin, place = self.skins[self.body['name']], self.arm()[1]
        held = [k for k in range(len(skin.vertices))
                if dict(zip(skin.bones[k], skin.weights[k])).get(place, 0) > 0.999]
        head = figure['bones'][place]['head']
        far = sorted(held, key=lambda k: -math.dist(skin.vertices[k], head))[:len(held) // 4]

        def hand(state):
            vertices = state['world']['/'.join(body)]
            return [statistics.fmean(vertices[k][axis] for k in far) for axis in range(3)]
        points = [vertex for state in (rest, raised) for vertex in state['world']['/'.join(body)]]
        self.mount(document, view_of(points), controls='inline')

        def pressed_at(point):
            (x, y), = self.project([point])
            before = self.page.evaluate('viewer.machine().state().pressed')
            self.page.mouse.move(x, y)
            self.page.mouse.click(x, y)
            return self.page.evaluate('() => { viewer.machine().run(1); return viewer.machine().state().pressed; }') > before
        self.pose(rest['inputs'])
        self.assertTrue(pressed_at(hand(rest)), 'the hand at rest is not reached')
        self.pose(raised['inputs'])
        self.shot('the-raised-hand')
        self.assertTrue(pressed_at(hand(raised)), f'the hand raised by {name} is not reached')
        self.assertFalse(pressed_at(hand(rest)), 'the press reaches where the hand was at rest')


if __name__ == '__main__':
    unittest.main()
