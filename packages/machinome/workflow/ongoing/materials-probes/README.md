# Probes behind `../materials.md`

Three pages and the script that photographs them, kept as the source of the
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

To run one, serve this directory over HTTP with a link named `three` to the
installed three.js (`node_modules/three` at the repository root, 0.156.1
when these were written), then
`python shot.py http://127.0.0.1:<port>/<page> <picture.png>` with the
Python of an environment that has Playwright and its Chromium. The script
prints the page's timings and saves the picture. `surroundings.html` and
`one-light.html` map their plain surroundings with Y up while the scene is
Z up, so those are lit from the side; `glass.html` builds them Z up.
