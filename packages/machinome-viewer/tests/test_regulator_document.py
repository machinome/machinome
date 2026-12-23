# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The acceptance: a machine whose time RUNS, in a real browser.

`tests/fixtures/regulator/viewer.json` is the framework's own
`tests/machine_project/pendulum.py:Regulator`, exported verbatim -- a
**version 17** document. A motor, `gravity`, on from the moment the
machine is loaded, turns the escape wheel one unit a second; the bob
swings by `12 * sin(360 * travel / 2)` of the wheel's travel, and a count
beside it is committed at every release, once a second.

What this proves is the machine's TIME: it runs from the moment the
machine is loaded, one run per animation frame, so the bob swings and the
count climbs; `stop()` holds the bank; `run(seconds)` on a stopped machine
advances by exactly what it says; reset returns the whole bank to its
published defaults with the clock at zero.

Nothing here poses anything: every value comes from the machine's own
time, through the same `machine()` handle a host would call and the same
panel a maker would press.
"""

import json
import shutil
import tempfile
from pathlib import Path
from unittest import TestCase

from tests.support import (
    REGULATOR, needs_bundle, needs_playwright, serve_directory,
)
from machinome.viewer.web.bundle import bundle_path

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - guarded by needs_playwright
    sync_playwright = None

#: Where the two inspected screenshots are written, so the evidence is a
#: file on disk rather than a claim.
SHOTS = Path(__file__).parent / '_shots'

#: The document's own identity, as the framework published it.
IDENTITY = 'b626dbd9024d3b470f7dee84a68cf344032d6741f3fb744190465eecd42d921c'


def model_paths(node):
    """Every model path a document's tree names, in tree order."""
    found = [node['model']] if node.get('model') else []
    for child in node.get('children') or []:
        found.extend(model_paths(child))
    return found


class RegulatorFixtureTest(TestCase):
    """(6.2) The committed `regulator` fixture is complete on disk.

    A missing mesh must fail as a missing mesh here rather than as a
    blank canvas a browser test later.
    """

    def setUp(self):
        self.document = json.loads((REGULATOR / 'viewer.json').read_text())

    def test_every_model_path_resolves_beside_the_document(self):
        paths = model_paths(self.document['root'])
        self.assertEqual(len(set(paths)), 2)
        missing = [path for path in sorted(set(paths))
                   if not (REGULATOR / path).is_file()]
        self.assertEqual(missing, [], 'the fixture names meshes it lacks')

    def test_the_document_is_the_framework_s_own_regulator(self):
        self.assertEqual((REGULATOR / 'viewer.json').stat().st_size, 4216)
        self.assertEqual(self.document['version'], 17)
        self.assertEqual(sorted(self.document['drivers']), ['engaged', 'gravity'])
        self.assertEqual(sorted(self.document['states']), ['count'])
        machine = self.document['machine']
        self.assertEqual(machine['identity'], IDENTITY)
        self.assertEqual(machine['clock'], 'time')
        self.assertEqual(machine['own'], '_own')
        self.assertEqual(len(machine['commits']), 1)
        self.assertEqual(machine['commits'][0]['at']['level'],
                         '((_b5 + 0.5) / 1.0)')
        # The motor that turns the wheel; nothing stops it.
        self.assertEqual([one['description'] for one in machine['rates']],
                         ['gravity drives wheel.turn'])
        self.assertEqual(machine['bounds'], [])

    def test_it_carries_no_program_no_controls_and_no_animation(self):
        self.assertNotIn('program', self.document)
        self.assertNotIn('controls', self.document)
        self.assertNotIn('animation', self.document)

    def test_its_pose_reads_the_clock_through_the_motor_alone(self):
        # A model reads no time: the clock reaches the bob only through the
        # wheel's travel, the binding the motor publishes over `time`.
        bob = self.document['root']['children'][1]
        self.assertEqual(bob['name'], 'bob')
        self.assertIn('_b5', json.dumps(bob['operations']))
        operations = []
        stack = [self.document['root']]
        while stack:
            node = stack.pop()
            operations.append(node['operations'])
            stack.extend(node.get('children') or [])
        self.assertNotIn('time', json.dumps(operations))
        self.assertIn('time', json.dumps(self.document['bindings']))
        self.assertNotIn('$t', json.dumps(self.document))


HARNESS_PAGE = """<!doctype html>
<html>
  <head>
    <meta charset="utf-8">
    <title>regulator harness</title>
    <style>
      html, body { margin: 0; height: 100%; background: #101418; }
      #host { width: 800px; height: 600px; }
    </style>
  </head>
  <body>
    <div id="host"></div>
    <script src="machinome-viewer.js"></script>
  </body>
</html>
"""

#: The pendulum, its time RUNNING: mounted, let run for a wall second,
#: stopped, run by a stated span, reset -- every gesture through the panel
#: a maker presses or the handle a host holds, and every answer read back
#: off the bank.
DRIVE = """async () => {
  const host = document.getElementById('host');
  const viewer = await MachinomeViewer.mount(host, 'viewer.json', {});
  const machine = viewer.machine();
  if (machine === null) {
    return { machine: null };
  }
  const sleep = (ms) => new Promise((done) => { setTimeout(done, ms); });
  // The renderer keeps no drawing buffer between frames, so a canvas read
  // from a timer returns a CLEARED canvas, and a continuous viewer draws a
  // frame only when its picture has changed. A picture is taken in the
  // task of a call that draws instead: `setView(view())` draws the
  // current state, read in the same task.
  const shot = () => {
    viewer.setView(viewer.view());
    return host.querySelector('canvas').toDataURL();
  };
  const panel = () => host.querySelector('.panel-controls');
  const at = (selector) => panel().querySelector(selector);

  // 1. THE MACHINE IS LOADED AT REST, the clock at zero; stopped at once,
  // no frame has moved it.
  const mounted = {
    identity: machine.identity(),
    clock: machine.clock(),
    order: machine.order(),
    bank: machine.state(),
  };
  machine.stop();
  const opened = {
    // NO transport, no play, no step and no readout of elapsed time: the
    // machine's time runs from its load.
    transport: panel().querySelectorAll(
      '.panel-transport, .panel-play, .panel-step, .panel-elapsed, .panel-clock').length,
    speed: panel().querySelectorAll('.panel-speed').length,
    // No handle for the clock.
    scrub: panel().querySelectorAll('[data-input="time"]').length,
    inputs: Array.from(panel().querySelectorAll('.panel-input'))
      .map((one) => one.dataset.input),
    readouts: Array.from(panel().querySelectorAll('.panel-readout'))
      .map((one) => one.dataset.readout),
    // ONE panel.
    panels: host.querySelectorAll('.panel-controls').length,
  };
  await sleep(300);
  const stoppedAtLoad = machine.state();
  const restShot = shot();

  // 2. TIME RUNS for one wall second at x1, sampling the canvas on the
  // way. The bob's angle returns to ZERO at every whole second -- so a
  // single picture taken at the end could legitimately match the one at
  // rest. Three samples taken WHILE it swings is the evidence it moved.
  machine.run();
  const swinging = [];
  for (let sample = 0; sample < 3; sample += 1) {
    await sleep(250);
    swinging.push(shot());
  }
  await sleep(250);
  const played = { bank: machine.state(),
                   count: at('.panel-readout-value[data-readout="count"]').textContent };

  // 3. STOP holds the bank: nothing further is committed.
  machine.stop();
  const pausedAt = machine.state();
  await sleep(300);
  const heldAt = machine.state();

  // 4. A RUN OF TWO SECONDS advances the clock by exactly two seconds,
  // answered at once, and leaves time stopped.
  const beforeStep = machine.state();
  const record = machine.run(2);
  const stepped = machine.state();
  await sleep(200);
  const stillStopped = machine.state();
  // And it is refused while time runs, naming machine().stop().
  machine.run();
  let whileRunning = null;
  try { machine.run(1); } catch (error) { whileRunning = String(error.message); }
  machine.stop();

  // 5. RESET from the panel returns the whole bank to its published
  // defaults, the clock at zero; a time the page stopped stays stopped.
  host.querySelector('.panel-reset').click();
  const afterReset = machine.state();
  await sleep(200);
  const afterResetLater = machine.state();
  const resetShot = shot();

  // 6. THE POSE FOLLOWS THE BANK: two instants, two pictures -- the bob
  // at `12 * sin(180 * 0.25)`, 8.49 degrees, and at the swing's own
  // extreme of 12.
  machine.run(0.25);
  const quarterShot = shot();
  machine.run(0.25);
  const halfShot = shot();

  // 6b. THE PANEL FOLLOWS THE BANK whoever moved it.
  machine.run(4.75);
  const hostMoved = { bank: machine.state(),
                      count: at('.panel-readout-value[data-readout="count"]').textContent };

  // 7. TIME NEVER REVERSES: a refusal, not a stop.
  let backwards = null;
  try {
    machine.run(-1);
  } catch (error) {
    backwards = String(error.message);
  }
  const afterRefusal = machine.state();

  // 8. WHAT A FRAME COSTS, in the page: a frame-sized run at x1, x60 and
  // x3600, solve and pose, three runs each, printed and asserted under ONE
  // frame budget.
  machine.reset();
  const rest = machine.snapshot();
  const timed = {};
  const time = (name, by) => {
    const runs = [];
    for (let at = 0; at < 3; at += 1) {
      machine.restore(rest);
      const started = performance.now();
      machine.run(by);
      runs.push(performance.now() - started);
    }
    timed[name] = runs;
  };
  time('frame x1', 1 / 60);
  time('frame x60', 60 / 60);
  time('frame x3600', 3600 / 60);
  // The POSE alone: `restore` solves nothing and poses everything.
  machine.run(10);
  const later = machine.snapshot();
  const posed = [];
  for (let at = 0; at < 3; at += 1) {
    machine.restore(rest);
    const started = performance.now();
    machine.restore(later);
    posed.push(performance.now() - started);
  }
  timed.posed = posed;

  // 9. THE HOST'S OWN PANEL: the chrome suppressed, the time running.
  const bare = document.createElement('div');
  bare.style.cssText = 'width:320px;height:240px;';
  document.body.append(bare);
  const headless = await MachinomeViewer.mount(bare, 'viewer.json', {
    driverControls: 'none',
  });
  const quiet = headless.machine();
  await sleep(300);
  const hosted = {
    panels: bare.querySelectorAll('.panel-controls').length,
    bank: quiet.state(),
  };
  quiet.stop();

  return {
    mounted, opened, stoppedAtLoad, played, pausedAt, heldAt,
    beforeStep, record, stepped, stillStopped, whileRunning,
    afterReset, afterResetLater, hostMoved, backwards, afterRefusal,
    timed, hosted,
    apiVersion: viewer.apiVersion,
    // The bob SWUNG while the time ran, and it stands somewhere else at
    // two different instants: the pose really follows the bank.
    played_moved: swinging.some((one) => one !== restShot),
    reset_to_rest: resetShot === restShot,
    two_instants_differ: quarterShot !== halfShot,
  };
}"""


@needs_bundle
@needs_playwright
class RegulatorInABrowserTest(TestCase):
    """(6.3) The machine, mounted, its time running, stopped, run by a
    span, reset and photographed."""

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.out_dir = Path(self.tempdir.name) / 'regulator'
        shutil.copytree(REGULATOR, self.out_dir)
        shutil.copy2(bundle_path(), self.out_dir / 'machinome-viewer.js')
        (self.out_dir / 'harness.html').write_text(HARNESS_PAGE)
        server = serve_directory(self.out_dir)
        base = server.__enter__()
        self.addCleanup(server.__exit__, None, None, None)
        self.harness_url = f'{base}/harness.html'
        self.document = json.loads((REGULATOR / 'viewer.json').read_text())

    def test_the_time_runs_stops_runs_by_a_span_and_resets(self):
        SHOTS.mkdir(exist_ok=True)
        errors = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=[
                '--no-sandbox', '--disable-gpu', '--use-angle=swiftshader',
            ])
            try:
                page = browser.new_page(viewport={'width': 800,
                                                  'height': 600})
                page.set_default_timeout(300_000)
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('console', lambda message: errors.append(message.text)
                        if message.type == 'error' else None)
                page.goto(self.harness_url)
                page.wait_for_function(
                    'typeof MachinomeViewer !== "undefined"')
                result = page.evaluate(DRIVE)
                # Pixels are evidence: the pendulum at rest, and the
                # pendulum somewhere else with its count standing.
                page.evaluate("""async () => {
                  const host = document.getElementById('host');
                  host.replaceChildren();
                  window.__shot = await MachinomeViewer.mount(
                    host, 'viewer.json', {});
                  window.__shot.machine().stop();
                }""")
                page.wait_for_timeout(500)
                page.screenshot(path=str(SHOTS / 'panel-regulator-rest.png'))
                page.evaluate("""() => { window.__shot.machine().run(5.25); }""")
                page.wait_for_timeout(500)
                page.screenshot(
                    path=str(SHOTS / 'panel-regulator-played.png'))
            finally:
                browser.close()

        self.assertEqual(errors, [], f'the page logged errors: {errors}')

        # 1. It MOUNTED at rest, and the handle answers truthfully.
        mounted = result['mounted']
        self.assertIsNotNone(mounted, 'the handle reported no machine')
        self.assertEqual(mounted['identity'],
                         self.document['machine']['identity'])
        self.assertEqual(mounted['clock'], 'time')
        self.assertEqual(result['apiVersion'], 37)
        # The bank's id order is DERIVED: drivers, then states, then the
        # clock.
        self.assertEqual(mounted['order'], ['engaged', 'gravity', 'count', 'time'])
        rest = {'engaged': 1, 'gravity': 1, 'count': 0, 'time': 0}
        self.assertEqual(mounted['bank'], rest)
        # Stopped as soon as the mount answered: at rest, no frame having
        # moved it.
        self.assertEqual(result['stoppedAtLoad'], rest)

        # 2. ONE PANEL, with the speed and no transport, no clock handle
        # and no readout of elapsed time.
        opened = result['opened']
        self.assertEqual(opened['panels'], 1)
        self.assertEqual(opened['transport'], 0)
        self.assertEqual(opened['speed'], 1)
        self.assertEqual(opened['scrub'], 0)
        self.assertEqual(opened['inputs'], ['engaged', 'gravity'])
        self.assertEqual(opened['readouts'], ['count'])

        # 3. TIME RUNS for one wall second at x1: the clock advances by
        # about a second and the count follows the machine's own law -- a
        # release at every t = k + 0.5 -- rather than a number this test
        # invented.
        played = result['played']
        seconds = played['bank']['time']
        self.assertGreater(seconds, 0.3, 'the clock did not run')
        self.assertLessEqual(seconds, 1.3, 'the clock outran the wall')
        self.assertEqual(played['bank']['count'], int(seconds + 0.5))
        self.assertGreaterEqual(played['bank']['count'], 1)
        self.assertEqual(played['count'], str(played['bank']['count']))
        self.assertTrue(result['played_moved'],
                        'the bob did not swing while the clock ran')

        # 4. STOP holds the bank: nothing moves for 300 ms more.
        self.assertEqual(result['heldAt'], result['pausedAt'])

        # 5. A RUN OF TWO SECONDS advances the clock by exactly two
        # seconds and the count by exactly two releases, answers its
        # record at once, and leaves time stopped.
        before, stepped = result['beforeStep'], result['stepped']
        self.assertAlmostEqual(stepped['time'] - before['time'], 2.0,
                               places=12)
        self.assertEqual(stepped['count'] - before['count'], 2)
        record = result['record']
        self.assertAlmostEqual(record['end'] - record['origin'], 2.0, places=12)
        self.assertEqual(len(record['commits']), 2)
        self.assertEqual(record['stops'], [])
        self.assertEqual(result['stillStopped'], stepped)
        self.assertIn('machine().stop()', result['whileRunning'])

        # 6. RESET returns the whole bank to its published defaults with
        # the clock at zero; the time the page stopped stays stopped.
        self.assertEqual(result['afterReset'], rest)
        self.assertEqual(result['afterResetLater'], rest)
        self.assertTrue(result['reset_to_rest'],
                        'the bob did not return to rest on screen')

        # 7. THE POSE FOLLOWS THE BANK: two instants, two pictures.
        self.assertTrue(result['two_instants_differ'],
                        'the bob stands in the same place at two instants')

        # 7b. And so does the panel, whoever moved the bank.
        moved = result['hostMoved']
        self.assertEqual(moved['bank']['time'], 5.25)
        self.assertEqual(moved['bank']['count'], 5)
        self.assertEqual(moved['count'], '5')

        # 8. TIME NEVER REVERSES: a refusal naming where it stands.
        backwards = result['backwards']
        self.assertIsNotNone(backwards, 'a backwards run was admitted')
        self.assertIn('5.25', backwards)
        self.assertEqual(result['afterRefusal']['time'], 5.25)

        # 9. WHAT A FRAME COSTS, in the page. Printed, and asserted against
        # ONE FRAME BUDGET: a frame costing more than 16 ms could not hold
        # 60 of them in a second.
        timed = result['timed']
        for name in ('frame x1', 'frame x60', 'frame x3600', 'posed'):
            runs = timed[name]
            print(f'  Regulator {name} in the page: '
                  + ' / '.join(f'{one:.3f}' for one in runs) + ' ms')
            self.assertLess(min(runs), 16.0,
                            f'{name} costs more than one frame budget')

        # 10. A HOST RUNS THE MACHINE FROM ITS OWN PANEL: the chrome
        # suppressed, and the time running from the load.
        hosted = result['hosted']
        self.assertEqual(hosted['panels'], 0)
        self.assertGreater(hosted['bank']['time'], 0.0,
                           'the clock did not advance with the chrome off')

        self.assertTrue((SHOTS / 'panel-regulator-rest.png').is_file())
        self.assertTrue((SHOTS / 'panel-regulator-played.png').is_file())
