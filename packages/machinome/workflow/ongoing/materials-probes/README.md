# Probes behind `../materials.md`

Four pages and the script that photographs them, kept as the source of the
measurements in `../materials.md` (19 December 2026). They are probes, not
tests: nothing runs them, and they draw spheres and boxes, not a model.

- `surroundings.html`: five looks (today's, Blender's defaults, glossier
  paint, chrome, bare steel) with no surroundings, with three.js's stock
  room, and with plain bright surroundings, all under the viewer's fill
  light and sun.
- `one-light.html`: the same five looks with the surroundings in place of
  the fill light.
- `glass.html`: a pane before a seat, a chrome knob and a second pane,
  drawn as plain see-through at 25 % and at 10 % and with three.js's
  transmission, each timed.
- `orient.html`, added while the first cycle was reviewed: one scene from
  the viewer's default view four ways: today's lighting; plain
  surroundings Z up at the fill light's brightness; the same graded from
  front to back; and plain surroundings with the sun moved off the view's
  azimuth.
- `coat.html`, added on 21 December 2026 when the pilot asked what the
  coat is: the three materials of the Pobeda's Blender master that use it
  (Baltic blue and Enamel at 0.5, Ivory plastic at 0.18, coat roughness
  0.03), a ball and a wing-like form each, under the built viewer's
  lighting. Top row: the four inputs a look carries, on three.js's
  standard material. Bottom row: the same with the coat, on its physical
  material.

To run one, serve this directory over HTTP with a link named `three` to the
installed three.js (`node_modules/three` at the repository root, 0.156.1
when these were written), then
`python shot.py http://127.0.0.1:<port>/<page> <picture.png>` with the
Python of an environment that has Playwright and its Chromium. The script
prints the page's timings and saves the picture. `surroundings.html` and
`one-light.html` map their plain surroundings with Y up while the scene is
Z up, so those are lit from the side; `glass.html` builds them Z up. That
is why `one-light.html` looked close to today: today's fill light is on
its side too. It did not show what upright surroundings do.
