# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Every lit part is lit by one lighting, in a real browser.

OpenSpec `light-every-part-from-its-surroundings`, design Decisions 6, 7
and 9. L1 measures a cube's six faces in three colours against figures
recorded once from the bundle built from the base: the light a part
returns in its own colour is what it was, since the differences between
two colours are the base's, and on top of it every coloured part
reflects its surroundings by one small amount, the same whatever its
colour. L2 proves the surroundings upright; L3
keeps the picture through a lost and restored graphics context; L4
counts the textures and framebuffers each viewer's context creates and
deletes; L5 prints how long a mount takes to be ready. The cube files
and their documents are written here as `test_rigid_part_normals.py`
writes them, served by `QuietHandler`, in Chromium with SwiftShader, in
a host of 321 by 241 pixels. Timings are this machine's headless browser
under software rendering, never a graphics card's.

Class P photographs the suite's committed fixtures and every export
directory named in ``MACHINOME_LIGHTING_BUILDS`` from the default framing
and from its mirror, for a person to compare before and after. It is
skipped when the variable is unset. Nothing is copied out of a build or
written into one: each is served from a temporary directory of links to
its entries, beside this checkout's bundle and a harness page.
"""

import hashlib
import io
import json
import os
import shutil
import tempfile
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

from machinome.viewer.web.bundle import bundle_path
from machinome.viewer.web.capture import carries_clocked, carries_program, mount_options
from tests.support import (
    CALCULATOR, CARRIAGE, CLEARING, FIXTURES, LOCK, MARKED, PASCALINE, QuietHandler,
    REGULATOR, TOUCHED, needs_bundle, needs_pil, needs_playwright, strip_markings,
)
from tests.test_rigid_part_normals import (
    CUBE_VIEW, FAR_FACES, HEIGHT, NEAR_FACES, OPTIONS, WIDTH, binary, cube, document,
    face_samples, faces, leaf, project,
)

try:
    from PIL import Image
except ImportError:  # pragma: no cover - guarded by needs_pil
    Image = None

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - guarded by needs_playwright
    sync_playwright = None


#: The cube of `CUBE_VIEW` seen from the left, behind and below: its -x,
#: +y and -z faces, `FAR_FACES`.
MIRROR_VIEW = {'camera': [-95, 70, -60], 'target': [0, 0, 0], 'up': [0, 0, 1], 'fov': 35}

#: L1's colours: a warm colour, a mid grey and a dark grey.
COLOURS = ['#c08040', '#808080', '#202020']
#: L1: a channel in which two colours' six-face means differ by more than
#: this on the base, in linear light, carries light that follows the
#: colour; its difference may move from the base's by `TOLERANCE` of it.
DIFFERING = 0.02
TOLERANCE = 0.05
#: L1: the reflection, after less base, in linear light, for every colour
#: and channel. Measured once from this change's bundle (SHA256
#: 1f9d8aac85534dbcb0db5023ee3e9250020b1a0eda48268bab134f8a442cef26,
#: 19 December 2026) at 0.0116 to 0.0142; the band is that range with a
#: fifth of allowance each side. Recorded, not derived.
REFLECTION = (0.009, 0.017)

#: L2: by how much, in sums of sRGB channel means, the cube's -x face
#: must be brighter than its -z face seen from `MIRROR_VIEW`.
UPRIGHT = 50

#: L3: how far a pixel may differ, in steps of 255, after a restore.
RESTORED = 1

DOCUMENTS = {f'{colour[1:]}.json': document([leaf('cube', 'cube.stl', colour)])
             for colour in COLOURS}

#: Per context, on its canvas, the textures, framebuffers and
#: renderbuffers created and deleted, as `test_share_one_geometry.py`'s
#: `COUNT_BUFFERS` counts buffers.
COUNT_RESOURCES = """
(() => {
  const counts = (context) => {
    const canvas = context.canvas;
    if (!canvas.__resources) {
      canvas.__resources = {textures: {created: 0, deleted: 0},
                            framebuffers: {created: 0, deleted: 0},
                            renderbuffers: {created: 0, deleted: 0}};
    }
    return canvas.__resources;
  };
  const wrap = (proto, make, drop, kind) => {
    const create = proto[make], remove = proto[drop];
    proto[make] = function () { counts(this)[kind].created++; return create.call(this); };
    proto[drop] = function (object) {
      if (object) counts(this)[kind].deleted++;
      return remove.call(this, object);
    };
  };
  for (const proto of [WebGL2RenderingContext.prototype, WebGLRenderingContext.prototype]) {
    wrap(proto, 'createTexture', 'deleteTexture', 'textures');
    wrap(proto, 'createFramebuffer', 'deleteFramebuffer', 'framebuffers');
    wrap(proto, 'createRenderbuffer', 'deleteRenderbuffer', 'renderbuffers');
  }
  // A host's canvas is found while it is mounted and kept after.
  window.resourceCanvases = {};
  window.resources = (host) => {
    if (!window.resourceCanvases[host]) {
      window.resourceCanvases[host] = document.querySelector(`#${host} canvas`);
    }
    return JSON.parse(JSON.stringify(window.resourceCanvases[host].__resources || {}));
  };
})();
"""

#: Loses the viewer's graphics context and restores it, resolving once
#: the restore has been handled by every listener registered before.
LOSE_AND_RESTORE = """async () => {
  const canvas = document.querySelector('#a canvas');
  const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
  const extension = gl.getExtension('WEBGL_lose_context');
  // An event the browser never sends fails the test by name rather than
  // holding it forever.
  const event = (name) => new Promise((resolve, reject) => {
    const late = setTimeout(() => reject(new Error(`no ${name} within 30 s`)), 30000);
    canvas.addEventListener(name, () => { clearTimeout(late); resolve(); }, {once: true});
  });
  const lost = event('webglcontextlost');
  extension.loseContext();
  await lost;
  // Three frames, as `test_draw_on_change.py` waits: the browser allows a
  // restore once the loss has been dispatched, not within its dispatch.
  for (let i = 0; i < 3; i += 1) await new Promise((resolve) => requestAnimationFrame(resolve));
  const restored = event('webglcontextrestored');
  extension.restoreContext();
  await restored;
}"""

FRAMES = """async (count) => {
  for (let i = 0; i < count; i += 1) await new Promise((resolve) => requestAnimationFrame(resolve));
}"""


def to_linear(channel):
    """An sRGB channel of 0 to 255 as linear light, 0 to 1."""
    c = channel / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_faces(image, view, normals):
    """Each face's sampled pixels decoded to linear light and averaged,
    per channel."""
    measured = []
    for normal in normals:
        pixels = [image.getpixel(project(view, point)) for point in face_samples(normal)]
        measured.append([sum(to_linear(pixel[k]) for pixel in pixels) / len(pixels)
                         for k in range(3)])
    return measured


def six_face_mean(measured):
    return [sum(face[k] for face in measured) / len(measured) for k in range(3)]


def bundle_digest():
    return hashlib.sha256(bundle_path().read_bytes()).hexdigest()


# ---------------------------------------------------------------------
# Recorded once, on the bundle built from the base
# (13d53534, SHA256
# 35726f428504531aabbe55637f1026cf3868267f80b24ceccd0648c0f617f403),
# before any source change, and never recorded again.

#: L1: per colour, the linear means of the cube's six faces: `NEAR_FACES`
#: from `CUBE_VIEW`, then `FAR_FACES` from `MIRROR_VIEW`.
BASE = {
    '#c08040': [[0.19461783044157582, 0.08228270712981481, 0.021219010376003555],
                [0.11193242783690562, 0.04970656598412723, 0.013702083047289686],
                [0.29177064981753587, 0.12213877222960187, 0.03189603307301153],
                [0.09989872824711389, 0.04231141062080967, 0.010329823029626936],
                [0.18116424424986022, 0.07421356838014963, 0.017641954488384078],
                [0.09989872824711389, 0.04231141062080967, 0.010329823029626936]],
    '#808080': [[0.08021982031446832, 0.08228270712981481, 0.08437621154414882],
                [0.04666508633688009, 0.04970656598412723, 0.054480276442442375],
                [0.12203475845995163, 0.12213877222960187, 0.1247718175609505],
                [0.040915196906853184, 0.04231141062080967, 0.043735029256973465],
                [0.07421356838014963, 0.07421356838014963, 0.07421356838014963],
                [0.040915196906853184, 0.04231141062080967, 0.043735029256973465]],
    '#202020': [[0.006512090792594475, 0.006512090792594475, 0.006995410187265388],
                [0.004483964783798318, 0.004776953480693729, 0.005084421529143668],
                [0.010960094006488246, 0.010960094006488246, 0.010960094006488246],
                [0.002731742851939537, 0.002731742851939537, 0.003035269835488375],
                [0.004776953480693729, 0.004776953480693729, 0.004776953480693729],
                [0.002731742851939537, 0.002731742851939537, 0.003035269835488375]],
}

#: L4: what a viewer's context still holds once the viewer is disposed:
#: the four placeholder textures three.js 0.156.1 makes with every context
#: (`WebGLState.js` 393-399) and never deletes, and no framebuffer.
LEFT_AT_DISPOSAL = {'textures': 4, 'framebuffers': 0}


def serve(test, stage):
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(stage)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    test.addCleanup(thread.join, 2)
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return f'http://127.0.0.1:{server.server_port}/'


def launch(test):
    playwright = sync_playwright().start()
    test.addCleanup(playwright.stop)
    browser = playwright.chromium.launch(args=[
        '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    test.addCleanup(browser.close)
    return browser


@needs_bundle
@needs_playwright
@needs_pil
class OneLightingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='viewer-one-lighting-')
        self.addCleanup(temp.cleanup)
        stage = Path(temp.name)
        shutil.copy2(bundle_path(), stage / 'viewer.js')
        (stage / 'cube.stl').write_bytes(binary(cube()))
        for name, content in DOCUMENTS.items():
            (stage / name).write_text(json.dumps(content))
        (stage / 'index.html').write_text(
            '<html><style>html,body{margin:0}'
            f'#a{{width:{WIDTH}px;height:{HEIGHT}px}}canvas{{display:block}}'
            '.machinome-fullscreen{display:none}</style>'
            '<body><div id="a"></div><script src="viewer.js"></script></body></html>')
        self.url = serve(self, stage)
        self.browser = launch(self)

    # -- the page -----------------------------------------------------

    def page(self):
        page = self.browser.new_page(viewport={'width': 400, 'height': 300})
        self.addCleanup(page.close)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        self.addCleanup(lambda: self.assertEqual(errors, []))
        page.add_init_script(COUNT_RESOURCES)
        page.goto(self.url)
        return page

    def mount(self, page, source, view, mode='on-demand'):
        """Mounts ``source`` seen from ``view`` and answers how long the
        mount took to resolve, in milliseconds."""
        return page.evaluate("""async ([source, options, view]) => {
          if (window.viewer) { window.viewer.dispose(); window.viewer = undefined; }
          const started = performance.now();
          window.viewer = await MachinomeViewer.mount('#a', source, options);
          const took = performance.now() - started;
          viewer.setView(view);
          return took;
        }""", [source, {**OPTIONS, 'renderMode': mode,
                        'view': {'camera': view['camera'], 'target': view['target']}}, view])

    def look(self, page, view):
        page.evaluate('(view) => viewer.setView(view)', view)

    def shot(self, page):
        image = Image.open(io.BytesIO(page.locator('#a').screenshot())).convert('RGB')
        self.assertEqual(image.size, (WIDTH, HEIGHT))
        return image

    # -- what is measured ---------------------------------------------

    def measure_cube(self, page, colour):
        """The six faces of the cube in ``colour``, linear: three from
        `CUBE_VIEW` and three from `MIRROR_VIEW`."""
        self.mount(page, f'/{colour[1:]}.json', CUBE_VIEW)
        near = linear_faces(self.shot(page), CUBE_VIEW, NEAR_FACES)
        self.look(page, MIRROR_VIEW)
        far = linear_faces(self.shot(page), MIRROR_VIEW, FAR_FACES)
        return near + far

    # -- L1 to L5 -----------------------------------------------------

    def test_l1_a_parts_own_light_is_the_bases_and_it_reflects_one_small_amount(self):
        """The light that follows a part's colour is what it was: between
        any two colours, in every channel where they differ, the
        difference is the base's. On top of it every coloured part, the
        dark grey included, reflects its surroundings by one small amount
        that does not depend on its colour."""
        page = self.page()
        measured = {colour: self.measure_cube(page, colour) for colour in COLOURS}
        print('L1 faces', json.dumps(measured), flush=True)
        self.assertIsNotNone(BASE, 'the base figures are not recorded')
        now = {colour: six_face_mean(measured[colour]) for colour in COLOURS}
        was = {colour: six_face_mean(BASE[colour]) for colour in COLOURS}
        for colour in COLOURS:
            print('L1', colour, 'six-face mean', now[colour], 'base', was[colour],
                  'ratio', [n / w for n, w in zip(now[colour], was[colour])],
                  'after - base', [n - w for n, w in zip(now[colour], was[colour])], flush=True)
        for index, one in enumerate(COLOURS):
            for other in COLOURS[index + 1:]:
                for channel in range(3):
                    before = was[one][channel] - was[other][channel]
                    if abs(before) <= DIFFERING:
                        continue
                    after = now[one][channel] - now[other][channel]
                    print('L1', one, '-', other, 'rgb'[channel], 'difference', after,
                          'base', before, 'ratio', after / before, flush=True)
                    with self.subTest(pair=(one, other), channel='rgb'[channel]):
                        self.assertLessEqual(abs(after - before), TOLERANCE * abs(before),
                                             'the light that follows a colour moved')
        low, high = REFLECTION
        for colour in COLOURS:
            for channel in range(3):
                with self.subTest(colour=colour, channel='rgb'[channel]):
                    reflected = now[colour][channel] - was[colour][channel]
                    self.assertGreaterEqual(reflected, low, 'the reflection is too faint')
                    self.assertLessEqual(reflected, high, 'the reflection is too strong')

    def test_l2_the_surroundings_are_upright(self):
        page = self.page()
        self.mount(page, '/c08040.json', MIRROR_VIEW)
        left, _, below = faces(self.shot(page), MIRROR_VIEW, FAR_FACES)
        print('L2 -x', left['brightness'], '-z', below['brightness'], flush=True)
        self.assertGreaterEqual(left['brightness'] - below['brightness'], UPRIGHT,
                                'the face looking down is not darker than the one looking sideways')

    def assert_restored(self, page, mode):
        before = self.shot(page)
        page.evaluate(LOSE_AND_RESTORE)
        if mode == 'on-demand':
            self.look(page, CUBE_VIEW)
        else:
            page.evaluate(FRAMES, 3)
        after = self.shot(page)
        widest = max(abs(a - b) for one, other in zip(before.getdata(), after.getdata())
                     for a, b in zip(one, other))
        print('L3', mode, 'widest difference after the restore', widest, flush=True)
        self.assertLessEqual(widest, RESTORED, 'the picture changed through a restore')

    def test_l3_a_restored_context_keeps_the_picture_on_demand(self):
        page = self.page()
        self.mount(page, '/c08040.json', CUBE_VIEW)
        self.assert_restored(page, 'on-demand')

    def test_l3_a_restored_context_keeps_the_picture_continuously(self):
        page = self.page()
        self.mount(page, '/c08040.json', CUBE_VIEW, mode='continuous')
        page.evaluate(FRAMES, 3)
        self.assert_restored(page, 'continuous')

    def test_l4_a_disposed_viewer_deletes_every_texture_and_framebuffer_it_made(self):
        page = self.page()
        self.mount(page, '/c08040.json', CUBE_VIEW)
        mounted = page.evaluate("resources('a')")
        page.evaluate('viewer.dispose(); window.viewer = undefined')
        disposed = page.evaluate("resources('a')")
        print('L4 mount', mounted, 'dispose', disposed, flush=True)
        for kind in ('textures', 'framebuffers'):
            counted = disposed.get(kind, {'created': 0, 'deleted': 0})
            with self.subTest(kind=kind):
                self.assertEqual(counted['created'] - counted['deleted'], LEFT_AT_DISPOSAL[kind],
                                 f'{kind} left behind at disposal')

    def test_l5_how_long_a_mount_takes_to_be_ready(self):
        """Printed, never asserted: software rendering in this machine's
        headless browser."""
        page = self.page()
        took = sorted(self.mount(page, '/c08040.json', CUBE_VIEW) for _ in range(5))
        print('L5 bundle', bundle_digest()[:12], 'mount to ready (ms, software rendering)',
              [round(one, 1) for one in took], 'median', round(took[2], 1), flush=True)


# ---------------------------------------------------------------------
# Class P: the pictures for the reviewer.

#: `MACHINOME_LIGHTING_BUILDS`: export directories to photograph beside
#: the fixtures, separated as a search path is.
BUILDS = [Path(entry) for entry in os.environ.get('MACHINOME_LIGHTING_BUILDS', '').split(os.pathsep)
          if entry]

#: The committed fixtures: coloured parts, colourless controls whose
#: pictures must not change, and the marked bench (colourless parts,
#: coloured markings).
P_FIXTURES = {
    'pascaline': PASCALINE, 'lock': LOCK, 'touched': TOUCHED,
    'astrarium': FIXTURES / 'astrarium', 'calculator': CALCULATOR, 'carriage': CARRIAGE,
    'clearing': CLEARING, 'regulator': REGULATOR, 'marked': MARKED,
}

P_WIDTH, P_HEIGHT = 960, 540
P_BUNDLE = '__one-lighting-viewer.js'
P_PAGE = '__one-lighting.html'
P_TWIN = '__unmarked.json'
SHOTS = Path(__file__).parent / '_shots' / 'one-lighting'

P_HARNESS = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:transparent}}
#host{{width:{P_WIDTH}px;height:{P_HEIGHT}px}}
canvas{{display:block;background:transparent}}
.machinome-fullscreen{{display:none!important}}
</style></head><body><div id="host"></div>
<script src="{P_BUNDLE}"></script></body></html>
"""

#: Mounts the document and reads the view it framed, as the capture page
#: does: two frames for layout, then `view()`.
P_MOUNT = """async ([source, options]) => {
  const started = performance.now();
  window.viewer = await MachinomeViewer.mount('#host', source, options);
  const took = performance.now() - started;
  for (let i = 0; i < 2; i += 1) await new Promise((resolve) => requestAnimationFrame(resolve));
  const view = viewer.view();
  const plain = (v) => [v.x, v.y, v.z];
  return {took, view: {camera: plain(view.camera), target: plain(view.target),
                       up: plain(view.up), fov: view.fov}};
}"""

#: Sets a view and lets a continuous viewer draw it.
P_LOOK = """async ([view, continuous]) => {
  viewer.setView(view);
  const count = continuous ? 3 : 1;
  for (let i = 0; i < count; i += 1) await new Promise((resolve) => requestAnimationFrame(resolve));
}"""


def document_name(directory):
    return 'viewer.json' if (directory / 'viewer.json').is_file() else 'manifest.json'


def capture_options(document):
    """The options `Capture.render` selects for ``document`` over
    `mount_options()` (`capture.py` 173-180)."""
    selected = dict(mount_options())
    if (isinstance(document, dict) and 'program' not in document
            and not carries_program(document)
            and (carries_clocked(document) or not document.get('instructions'))):
        selected.update(renderMode='on-demand', autoplay=False, animation='external',
                        driverControls='none', partControls='none')
    return selected


def mirrored(view):
    """The view reflected about its target in x and y: behind and to the
    left of the default framing, at its height."""
    (cx, cy, cz), (tx, ty, _) = view['camera'], view['target']
    return {**view, 'camera': [2 * tx - cx, 2 * ty - cy, cz]}


@needs_bundle
@needs_playwright
@unittest.skipUnless(BUILDS, 'MACHINOME_LIGHTING_BUILDS names no export directory')
class PicturesTest(unittest.TestCase):
    """The pictures the reviewer compares, before and after, under
    `tests/_shots/one-lighting/<first 12 hex of the bundle's SHA-256>/`.
    Nothing is asserted about them but that they were taken."""

    def stage(self, directory, twin=False):
        """A temporary directory of links to ``directory``'s entries, beside
        this checkout's bundle and the harness page."""
        temp = tempfile.TemporaryDirectory(prefix='viewer-one-lighting-p-')
        self.addCleanup(temp.cleanup)
        out = Path(temp.name)
        for entry in directory.iterdir():
            if entry.name in (P_BUNDLE, P_PAGE, P_TWIN):
                self.fail(f'{directory} already has an entry named {entry.name}')
            (out / entry.name).symlink_to(entry)
        shutil.copy2(bundle_path(), out / P_BUNDLE)
        (out / P_PAGE).write_text(P_HARNESS)
        if twin:
            strip_markings(directory / document_name(directory), out / P_TWIN)
        return serve(self, out)

    def photograph(self, browser, url, source, document, name, shots):
        options = capture_options(document)
        continuous = options.get('renderMode', 'continuous') == 'continuous'
        page = browser.new_page(viewport={'width': P_WIDTH, 'height': P_HEIGHT})
        page.set_default_timeout(3_600_000)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        try:
            page.goto(url + P_PAGE)
            mounted = page.evaluate(P_MOUNT, [source, options])
            views = {'default': mounted['view'], 'mirror': mirrored(mounted['view'])}
            for view_name, view in views.items():
                page.evaluate(P_LOOK, [view, continuous])
                box = page.locator('#host canvas').bounding_box()
                path = shots / f'{name}-{view_name}.png'
                page.screenshot(path=str(path), omit_background=True, clip=box,
                                timeout=3_600_000)
                self.assertTrue(path.is_file())
            print('P', name, 'mounted in (ms, software rendering)', round(mounted['took'], 1),
                  'continuous' if continuous else 'on demand', 'default view', mounted['view'],
                  flush=True)
        finally:
            page.close()
        self.assertEqual(errors, [], f'{name}: the page raised')

    def test_p_photographs_the_fixtures_and_the_builds(self):
        shots = SHOTS / bundle_digest()[:12]
        shots.mkdir(parents=True, exist_ok=True)
        print('P bundle', bundle_digest(), 'pictures under', shots, flush=True)
        browser = launch(self)
        subjects = [(name, directory) for name, directory in P_FIXTURES.items()]
        subjects += [(directory.name, directory) for directory in BUILDS]
        for name, directory in subjects:
            source = document_name(directory)
            document = json.loads((directory / source).read_text())
            url = self.stage(directory, twin=(name == 'marked'))
            with self.subTest(subject=name):
                self.photograph(browser, url, source, document, name, shots)
            if name == 'marked':
                # The unmarked twin: where the two differ is where the
                # markings are, the only place `marked` may change.
                with self.subTest(subject='marked-unmarked'):
                    self.photograph(browser, url, P_TWIN, document, 'marked-unmarked', shots)


if __name__ == '__main__':
    unittest.main()
