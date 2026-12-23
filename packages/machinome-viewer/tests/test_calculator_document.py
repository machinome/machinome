# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The acceptance: a machine with stops cranked in a real browser.

`tests/fixtures/calculator/viewer.json` is the framework's own
`tests/machine_project/calculator.py:Calculator`, exported verbatim -- a
**version 17** document whose `machine` carries six committing relations
and THREE BOUNDS.

What this proves is the mechanism AND the interlocks. A stroke of the
crank adds the operand across four digits with the carry inside the law;
the ring clears them; the ratchet stops a backwards crank on the last
seated tooth; and the off-rest FREEZE holds the selector knob still while
the crank is off rest -- admitting ZERO travel and REPORTING its stop,
which is the difference between an operable machine and a broken control.
Every expectation below is the corpus's own recorded number.

Nothing here poses anything: every value comes from a signal on the
document's own declared drivers and the run that lets it pass, through the
same `machine()` handle a host would call.
"""

import json
import shutil
import tempfile
from pathlib import Path
from unittest import TestCase

from tests.support import (
    CALCULATOR, needs_bundle, needs_playwright, serve_directory,
)
from machinome.viewer.web.bundle import bundle_path

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - guarded by needs_playwright
    sync_playwright = None

#: Where the two inspected screenshots are written, so the evidence is a
#: file on disk rather than a claim.
SHOTS = Path(__file__).parent / '_shots'

#: The four register digits, in the order the stroke carries through
#: them.
DIGITS = ('w0.digit', 'w1.digit', 'w2.digit', 'w3.digit')

#: The document's own identity, as the framework published it.
IDENTITY = '734241757059058f2c9d1d14988838f40f8ee390b8dcadba9f3b8609bfebaa77'


def model_paths(node):
    """Every model path a document's tree names, in tree order."""
    found = [node['model']] if node.get('model') else []
    for child in node.get('children') or []:
        found.extend(model_paths(child))
    return found


class CalculatorFixtureTest(TestCase):
    """(9.2) The committed `calculator` fixture is complete on disk.

    A missing mesh must fail as a missing mesh here rather than as a
    blank canvas a browser test later.
    """

    def setUp(self):
        self.document = json.loads((CALCULATOR / 'viewer.json').read_text())

    def test_every_model_path_resolves_beside_the_document(self):
        paths = model_paths(self.document['root'])
        self.assertEqual(len(set(paths)), 2)
        missing = [path for path in sorted(set(paths))
                   if not (CALCULATOR / path).is_file()]
        self.assertEqual(missing, [], 'the fixture names meshes it lacks')

    def test_the_document_is_the_framework_s_own_calculator(self):
        self.assertEqual((CALCULATOR / 'viewer.json').stat().st_size, 15170)
        self.assertEqual(self.document['version'], 17)
        self.assertEqual(sorted(self.document['drivers']),
                         ['crank', 'feed', 'operand', 'ring', 'setting'])
        self.assertEqual(sorted(self.document['states']),
                         ['halved', *DIGITS])
        machine = self.document['machine']
        self.assertEqual(machine['identity'], IDENTITY)
        self.assertEqual(machine['clock'], 'time')
        self.assertEqual(machine['own'], '_own')
        self.assertEqual(len(machine['commits']), 6)
        self.assertEqual(len(machine['bounds']), 3)
        self.assertEqual(
            sorted((one['coordinate'], one['side'])
                   for one in machine['bounds']),
            [('crank_dial.turn', 'low'), ('knob.travel', 'high'),
             ('knob.travel', 'low')])

    def test_it_declares_exactly_its_two_instructions(self):
        # `'Stroke'` is the Curta's own `'Turn crank'` on a fixture that
        # also carries three bounds, and `'Set four'` is its absolute twin
        # -- the `targets=` form the corpus requires this runtime to
        # reproduce.
        self.assertEqual(self.document['instructions'], {
            'Set four': {'targets': {'operand': 4}, 'duration': 0.5},
            'Stroke': {'by': {'crank': 360.0}, 'duration': 2.0},
        })

    def test_it_carries_no_program_no_controls_and_no_animation(self):
        self.assertNotIn('program', self.document)
        self.assertNotIn('controls', self.document)
        self.assertNotIn('animation', self.document)


HARNESS_PAGE = """<!doctype html>
<html>
  <head>
    <meta charset="utf-8">
    <title>calculator harness</title>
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

#: The Curta-shaped machine, cranked through the corpus's own script --
#: each step a signal sent through the same `machine()` handle a host uses
#: and a run of one second on the stopped machine, and each answer read
#: back off the run and the bank.
DRIVE = """async () => {
  const host = document.getElementById('host');
  const viewer = await MachinomeViewer.mount(host, 'viewer.json', {});
  const machine = viewer.machine();
  if (machine === null) {
    return { machine: null };
  }
  machine.stop();
  const sleep = (ms) => new Promise((done) => { setTimeout(done, ms); });
  const shot = () => {
    viewer.setView(viewer.view());
    return host.querySelector('canvas').toDataURL();
  };
  const ask = (input, words) => {
    try {
      machine.signal(input, words);
      const run = machine.run(1);
      const [signal] = run.signals;
      return { admitted: signal.admitted, status: signal.status,
               commits: run.commits.length,
               stops: run.stops.map((one) => ({ ...one })),
               bank: machine.state() };
    } catch (error) {
      return { refused: String(error.message), bank: machine.state() };
    }
  };
  const mounted = {
    identity: machine.identity(),
    clock: machine.clock(),
    order: machine.order(),
    bank: machine.state(),
  };
  const restShot = shot();
  const operand = ask('operand', { to: 4 });
  const stroke = ask('crank', { by: 1100 });
  const strokedShot = shot();
  const frozen = ask('setting', { by: 1 });
  const frozenShot = shot();
  const ratchet = ask('crank', { by: -30 });
  const forward = ask('crank', { by: 10 });
  const cleared = ask('ring', { by: 500 });
  const undeclared = ask('handle', { by: 1 });
  const afterRefusal = machine.state();

  // WHAT A SIGNAL COSTS, in the page: the signal and the run that carries
  // it, three runs each, numbers printed.
  const timed = {};
  const time = (name, input, words, restore) => {
    const runs = [];
    for (let at = 0; at < 3; at += 1) {
      machine.restore(restore);
      const started = performance.now();
      machine.signal(input, words);
      machine.run(1);
      runs.push(performance.now() - started);
    }
    timed[name] = runs;
  };
  machine.reset();
  machine.signal('operand', { to: 4 });
  machine.run(1);
  const atRest = machine.snapshot();
  time('stroke', 'crank', { by: 360 }, atRest);
  machine.restore(atRest);
  machine.signal('crank', { by: 1100 });
  machine.run(1);
  const cranked = machine.snapshot();
  time('clip', 'setting', { by: 1 }, cranked);
  time('sweep', 'ring', { by: 500 }, cranked);
  // The POSE alone: `restore` solves nothing and poses everything, the
  // render half of a run.
  const posed = [];
  for (let at = 0; at < 3; at += 1) {
    machine.restore(atRest);
    const started = performance.now();
    machine.restore(cranked);
    posed.push(performance.now() - started);
  }
  timed.posed = posed;

  // THE PANEL a maker operates: a handle per driver, a follow-only
  // readout per state, and the outcome of the last gesture reported where
  // that gesture was made.
  machine.restore(cranked);
  const panel = host.querySelector('.panel-controls');
  const rows = (selector) => Array.from(
    panel.querySelectorAll(selector)).map((one) => one.dataset.input
      ?? one.dataset.readout);
  const chrome = {
    present: panel !== null,
    inputs: rows('.panel-input'),
    readouts: rows('.panel-readout'),
    sliders: rows('.panel-slider'),
    // No transport, no play and no step: the machine's time runs.
    transport: panel.querySelectorAll(
      '.run-transport, .panel-transport, .panel-play, .panel-step').length,
  };
  // A GESTURE at the control, not through the handle: press `+` on the
  // selector while the crank is off rest, let the time run, and read
  // what the panel says once the signal has ended.
  machine.run();
  panel.querySelector('.panel-plus[data-input="setting"]').click();
  const outcome = () => host.querySelector(
    '.panel-controls .panel-outcome[data-input="setting"]').textContent;
  for (let at = 0; at < 100 && (outcome() === '' || outcome() === 'running…'); at += 1) {
    await sleep(20);
  }
  const held = outcome();
  const settingAfter = machine.state().setting;
  machine.stop();

  return {
    mounted, operand, stroke, frozen, ratchet, forward, cleared,
    undeclared, afterRefusal, timed, chrome, held, settingAfter,
    apiVersion: viewer.apiVersion,
    // The dials TURNED: the strokes reached the geometry.
    strokesMoved: restShot !== strokedShot,
    // And the knob did NOT: the freeze held it, on screen.
    knobStill: strokedShot === frozenShot,
  };
}"""


@needs_bundle
@needs_playwright
class CalculatorInABrowserTest(TestCase):
    """(9.3) The Curta-shaped machine, mounted, cranked, held by its own
    interlocks and photographed."""

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.out_dir = Path(self.tempdir.name) / 'calculator'
        shutil.copytree(CALCULATOR, self.out_dir)
        shutil.copy2(bundle_path(), self.out_dir / 'machinome-viewer.js')
        (self.out_dir / 'harness.html').write_text(HARNESS_PAGE)
        server = serve_directory(self.out_dir)
        base = server.__enter__()
        self.addCleanup(server.__exit__, None, None, None)
        self.harness_url = f'{base}/harness.html'
        self.document = json.loads((CALCULATOR / 'viewer.json').read_text())

    def test_the_machine_cranks_carries_clears_and_is_held_by_its_stops(self):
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
                # Pixels are evidence: the machine after its strokes, and
                # the knob held by the freeze.
                page.evaluate("""async () => {
                  const host = document.getElementById('host');
                  host.replaceChildren();
                  window.__shot = await MachinomeViewer.mount(
                    host, 'viewer.json', {});
                  const machine = window.__shot.machine();
                  machine.stop();
                  machine.signal('operand', { to: 4 });
                  machine.run(1);
                  machine.signal('crank', { by: 1100 });
                  machine.run(1);
                }""")
                page.wait_for_timeout(500)
                page.screenshot(
                    path=str(SHOTS / 'panel-calculator-stroked.png'))
                page.evaluate("""async () => {
                  window.__shot.machine().signal('setting', { by: 1 });
                  window.__shot.machine().run(1);
                }""")
                page.wait_for_timeout(500)
                page.screenshot(
                    path=str(SHOTS / 'panel-calculator-frozen.png'))
            finally:
                browser.close()

        self.assertEqual(errors, [], f'the page logged errors: {errors}')

        # 1. It MOUNTED, and the handle answers truthfully.
        mounted = result['mounted']
        self.assertIsNotNone(mounted, 'the handle reported no machine')
        self.assertEqual(mounted['identity'],
                         self.document['machine']['identity'])
        self.assertEqual(mounted['clock'], 'time')
        self.assertEqual(result['apiVersion'], 37)
        # The bank's id order is DERIVED: drivers, then states, then the
        # clock.
        self.assertEqual(mounted['order'],
                         ['crank', 'feed', 'operand', 'ring', 'setting',
                          'halved', *DIGITS, 'time'])
        # The page opens at the INITIAL BANK, every digit at zero.
        for digit in DIGITS:
            self.assertEqual(mounted['bank'][digit], 0)
        self.assertEqual(mounted['bank']['crank'], 0)
        self.assertEqual(mounted['bank']['operand'], 1)

        # 2. `operand` to 4 admits 3, on an INTEGER driver standing at 1.
        self.assertEqual(result['operand']['admitted'], 3)
        self.assertEqual(result['operand']['bank']['operand'], 4)

        # 3. A crank signal of 1100 degrees fires THREE strokes, and the
        # dials read 2, 1, 0, 0 with the carry visible.
        stroke = result['stroke']
        self.assertEqual(stroke['admitted'], 1100)
        self.assertEqual(stroke['status'], 'completed')
        self.assertEqual(stroke['commits'], 3)
        self.assertEqual([stroke['bank'][digit] for digit in DIGITS],
                         [2, 1, 0, 0])
        self.assertTrue(result['strokesMoved'],
                        'the dials did not turn on screen')

        # 4. `setting` by 1, with the crank OFF REST, admits ZERO: the
        # knob does not move on screen and the control reports the
        # freeze's stop by coordinate and side.
        frozen = result['frozen']
        self.assertEqual(frozen['admitted'], 0)
        self.assertEqual(frozen['status'], 'blocked')
        self.assertEqual(frozen['commits'], 0)
        self.assertEqual(len(frozen['stops']), 1)
        self.assertEqual(frozen['stops'][0]['coordinate'], 'knob.travel')
        self.assertEqual(frozen['stops'][0]['side'], 'high')
        self.assertEqual(frozen['stops'][0]['bound'], 0)
        self.assertEqual(frozen['bank']['setting'], 0)
        self.assertTrue(result['knobStill'],
                        'the knob moved while the freeze held it')

        # 5. A crank signal of -30 degrees admits -2, stopped on the
        # last seated tooth of the ratchet.
        ratchet = result['ratchet']
        self.assertEqual(ratchet['admitted'], -2)
        self.assertEqual(ratchet['status'], 'blocked')
        self.assertEqual(len(ratchet['stops']), 1)
        self.assertEqual(ratchet['stops'][0]['coordinate'],
                         'crank_dial.turn')
        self.assertEqual(ratchet['stops'][0]['side'], 'low')
        self.assertEqual(ratchet['stops'][0]['bound'], 1098)
        self.assertEqual(ratchet['bank']['crank'], 1098)
        self.assertEqual(result['forward']['admitted'], 10)
        self.assertEqual(result['forward']['bank']['crank'], 1108)

        # 6. `ring` by 500 degrees clears the four dials back to zero.
        cleared = result['cleared']
        self.assertEqual(cleared['admitted'], 500)
        self.assertEqual([cleared['bank'][digit] for digit in DIGITS],
                         [0, 0, 0, 0])

        # 7. A refused signal -- one naming an input this machine does
        # not declare -- leaves every dial where it was.
        self.assertIn('names nothing this machine declares',
                      result['undeclared']['refused'])
        self.assertEqual(result['afterRefusal'], cleared['bank'])

        # 8. WHAT A SIGNAL COSTS, in the page. Printed, and asserted
        # against ONE FRAME BUDGET: the main-thread decision (design
        # section 3) is falsifiable only here -- a signal and its run
        # costing more than 16 ms would stutter a drag.
        timed = result['timed']
        # `stroke`, `clip` and `sweep` are one gesture each, SOLVE AND
        # POSE: the page's own numbers. `posed` is the pose alone.
        for name in ('stroke', 'clip', 'sweep', 'posed'):
            runs = timed[name]
            print(f'  Calculator {name} in the page: '
                  + ' / '.join(f'{one:.2f}' for one in runs) + ' ms')
            self.assertLess(min(runs), 16.0,
                            f'{name} costs more than one frame budget')

        # 9. A MAKER OPERATES IT ON SCREEN: a handle per driver, a
        # follow-only readout per state, no transport, and a gesture an
        # interlock holds REPORTED at the control that made it.
        chrome = result['chrome']
        self.assertTrue(chrome['present'], 'no panel was rendered')
        self.assertEqual(chrome['inputs'],
                         ['crank', 'feed', 'operand', 'ring', 'setting'])
        self.assertEqual(chrome['readouts'], ['halved'])
        # Only `operand` declares a range, so only `operand` has a slider.
        self.assertEqual(chrome['sliders'], ['operand'])
        self.assertEqual(chrome['transport'], 0)
        # Blocked, with the travel admitted and the coordinate that stopped
        # it (the delta's words).
        self.assertEqual(result['held'],
                         'blocked after 0 digit, held by knob.travel (high 0)')
        self.assertEqual(result['settingAfter'], 0)

        self.assertTrue((SHOTS / 'panel-calculator-stroked.png').is_file())
        self.assertTrue((SHOTS / 'panel-calculator-frozen.png').is_file())

    def test_the_inspector_keeps_the_panel_in_a_side_rail(self):
        """The inspector's navigator replaces duplicate chrome navigation."""
        errors = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=[
                '--no-sandbox', '--disable-gpu', '--use-angle=swiftshader',
            ])
            try:
                page = browser.new_page(viewport={'width': 800,
                                                  'height': 600})
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('console', lambda message: errors.append(message.text)
                        if message.type == 'error' else None)
                page.goto(self.harness_url)
                page.wait_for_function(
                    'typeof MachinomeViewer !== "undefined"')
                result = page.evaluate("""async () => {
                  const host = document.getElementById('host');
                  host.style.height = '260px';
                  const mounted = await MachinomeViewer.mountInspector(
                    host, 'viewer.json', { sidebar: 'collapsed' });
                  const panel = host.querySelector('.panel-controls');
                  const pane = host.querySelector('.machinome-inspector-viewer');
                  const style = getComputedStyle(panel);
                  const shown = (selector) => getComputedStyle(
                    panel.querySelector(selector)).display !== 'none';
                  const descenders = Array.from(
                    panel.querySelectorAll('.panel-descend'));
                  const answer = {
                    panelWidth: panel.getBoundingClientRect().width,
                    paneWidth: pane.getBoundingClientRect().width,
                    panelHeight: panel.getBoundingClientRect().height,
                    paneHeight: pane.getBoundingClientRect().height,
                    overflow: style.overflow,
                    descenders: descenders.length,
                    visibleDescenders: descenders.filter(
                      (one) => getComputedStyle(one).display !== 'none').length,
                    visibleDescenderSeparators: Array.from(panel.querySelectorAll(
                      '.panel-descend-separator')).filter(
                        (one) => getComputedStyle(one).display !== 'none').length,
                    resetVisible: shown('.panel-reset'),
                    inputVisible: shown('.panel-input'),
                    instructionVisible: shown('.panel-instruction'),
                    canReset: typeof mounted.viewer.machine().reset === 'function',
                  };
                  panel.scrollTop = panel.scrollHeight - panel.clientHeight;
                  answer.scrollBeforeSlider = panel.scrollTop;
                  // A gesture: the panel follows the bank field by field
                  // and is not rebuilt, so where it is scrolled stands.
                  const slider = panel.querySelector(
                    '.panel-slider[data-input="operand"]');
                  slider.value = '4';
                  slider.dispatchEvent(new Event('input', { bubbles: true }));
                  slider.dispatchEvent(new Event('change', { bubbles: true }));
                  await new Promise((done) => { setTimeout(done, 400); });
                  answer.operand = mounted.viewer.machine().state().operand;
                  answer.scrollAfterSlider = host.querySelector(
                    '.panel-controls').scrollTop;
                  mounted.dispose();
                  const plain = await MachinomeViewer.mount(
                    host, 'viewer.json', {});
                  const plainPanel = host.querySelector('.panel-controls');
                  answer.plainDescenderVisible = getComputedStyle(
                    plainPanel.querySelector('.panel-descend')).display !== 'none';
                  answer.plainResetVisible = getComputedStyle(
                    plainPanel.querySelector('.panel-reset')).display !== 'none';
                  plain.dispose();
                  return answer;
                }""")
            finally:
                browser.close()

        self.assertEqual(errors, [])
        self.assertGreater(result['descenders'], 0)
        self.assertEqual(result['visibleDescenders'], 0)
        self.assertEqual(result['visibleDescenderSeparators'], 0)
        self.assertFalse(result['resetVisible'])
        self.assertTrue(result['inputVisible'])
        self.assertTrue(result['instructionVisible'])
        self.assertTrue(result['canReset'])
        self.assertTrue(result['plainDescenderVisible'])
        self.assertTrue(result['plainResetVisible'])
        self.assertGreater(result['scrollBeforeSlider'], 0)
        self.assertEqual(result['operand'], 4)
        self.assertEqual(result['scrollAfterSlider'],
                         result['scrollBeforeSlider'])
        self.assertLessEqual(result['panelWidth'], 420)
        self.assertLess(result['panelWidth'], result['paneWidth'] * 0.5)
        self.assertLessEqual(result['panelHeight'], result['paneHeight'])
        self.assertEqual(result['overflow'], 'auto')


#: The fixture's own `'Stroke'` PRESSED: one named signal, `crank` by 360
#: over the declared two seconds of the machine's time, which the frames
#: carry.
#:
#: Everything here is sampled PER ANIMATION FRAME, because what is claimed
#: is a property of frames: the crank's reading rises with the bank, the
#: model changes, and the commit is drawn at the frame that reaches it.
PLAY = """async () => {
  const host = document.getElementById('host');
  // WHAT A FRAME COSTS: the viewer's own animation-loop callback, timed
  // from the outside by wrapping `requestAnimationFrame` before the mount.
  const raw = window.requestAnimationFrame.bind(window);
  const frameCosts = [];
  let timing = false;
  window.requestAnimationFrame = (callback) => raw((stamp) => {
    const began = performance.now();
    callback(stamp);
    if (timing) frameCosts.push(performance.now() - began);
  });
  const viewer = await MachinomeViewer.mount(host, 'viewer.json', {});
  const machine = viewer.machine();
  const panel = () => host.querySelector('.panel-controls');
  const field = (id) => Number(panel().querySelector(
    `.panel-value[data-input="${id}"]`).textContent);
  const readout = (id) => panel().querySelector(
    `.panel-readout-value[data-readout="${id}"]`).textContent;
  const button = () => panel().querySelector(
    '.panel-instruction[data-instruction="Stroke"]');
  const outcome = () => panel().querySelector(
    '.panel-outcome[data-instruction="Stroke"]').textContent;
  const shot = () => {
    viewer.setView(viewer.view());
    return host.querySelector('canvas').toDataURL();
  };
  // The test's own waits go through the RAW callback, so waiting for a
  // frame is never counted as the cost of one.
  const frame = () => new Promise((resolve) => raw(() => resolve()));

  // The BUTTON is pressable: no `disabled`, no `aria-disabled`.
  const before = {
    disabled: button().disabled,
    ariaDisabled: button().getAttribute('aria-disabled'),
    ariaBusy: button().getAttribute('aria-busy'),
    outcome: outcome(),
    bank: machine.state(),
  };

  // ---- 1. ONE PRESS, sampled every frame --------------------------
  timing = true;
  const startedAt = performance.now();
  const pressedAt = machine.state().time;
  button().click();
  const busyAtOnce = button().getAttribute('aria-busy');
  // Nothing moves until a frame lets the time pass.
  const crankAtOnce = machine.state().crank;
  const samples = [];
  let midShot = null;
  for (let at = 0; at < 600; at += 1) {
    await frame();
    samples.push({
      crank: field('crank'),
      bank: machine.state().crank,
      busy: button().getAttribute('aria-busy'),
    });
    if (at === 30) midShot = shot();
    if (button().getAttribute('aria-busy') === null && at > 2) break;
  }
  const wall = (performance.now() - startedAt) / 1000;
  timing = false;
  const costs = frameCosts.slice();
  const landed = {
    crank: field('crank'),
    bank: machine.state(),
    outcome: outcome(),
    ariaBusy: button().getAttribute('aria-busy'),
    seconds: machine.state().time - pressedAt,
  };
  const endShot = shot();

  // ---- 2. The landing IS `signal('Stroke')` and a run of two seconds --
  machine.stop();
  machine.reset();
  machine.signal('Stroke');
  const byHand = machine.run(2);
  const handBank = machine.state();

  // ---- 3. A COMMIT is drawn at the frame the crank reaches it -------
  // `w0.digit` is a state of the `w0` layer, so the panel shows it when
  // that layer is focused; the instruction is sent from the handle, the
  // same door the button uses.
  machine.reset();
  machine.run();
  viewer.setRoot(['w0']);
  const digits = [];
  void machine.signal('Stroke');
  for (let at = 0; at < 600; at += 1) {
    // Sampled BEFORE the next frame, so the first entry is the pose the
    // signal was sent at and the last is the first frame that reached
    // the commit.
    digits.push({ digit: readout('w0.digit'), crank: machine.state().crank });
    if (digits[digits.length - 1].digit !== '0') break;
    await frame();
  }
  viewer.setRoot(null);

  // ---- 4. An unknown instruction is refused, listing the declared --
  machine.reset();
  let unknown = null;
  try {
    machine.signal('Turn crank');
  } catch (error) {
    unknown = String(error.message);
  }

  return {
    before, busyAtOnce, crankAtOnce, samples, costs, wall, landed,
    byHand: { origin: byHand.origin, end: byHand.end,
              commits: byHand.commits.length, signals: byHand.signals,
              bank: handBank },
    digits, unknown,
    moved: midShot !== null && midShot !== endShot,
    apiVersion: viewer.apiVersion,
  };
}"""


@needs_bundle
@needs_playwright
class InstructionPlayedInABrowserTest(TestCase):
    """(7.2) The fixture's own `'Stroke'` PRESSED and WATCHED: one named
    signal, carried by the frames over the declared two seconds of the
    machine's time."""

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.out_dir = Path(self.tempdir.name) / 'calculator'
        shutil.copytree(CALCULATOR, self.out_dir)
        shutil.copy2(bundle_path(), self.out_dir / 'machinome-viewer.js')
        (self.out_dir / 'harness.html').write_text(HARNESS_PAGE)
        server = serve_directory(self.out_dir)
        base = server.__enter__()
        self.addCleanup(server.__exit__, None, None, None)
        self.harness_url = f'{base}/harness.html'

    def test_a_pressed_instruction_is_one_signal_over_its_duration(self):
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
                result = page.evaluate(PLAY)
                # PIXELS ARE EVIDENCE: one shot mid-stroke and one at the
                # end of it, of a fresh mount.
                page.evaluate("""async () => {
                  const host = document.getElementById('host');
                  host.replaceChildren();
                  window.__play = await MachinomeViewer.mount(
                    host, 'viewer.json', {});
                  await window.__play.machine().signal(
                    'operand', { to: 4, duration: 0.2 });
                  host.querySelector(
                    '.panel-instruction[data-instruction="Stroke"]')
                    .click();
                }""")
                page.wait_for_timeout(900)
                page.screenshot(
                    path=str(SHOTS / 'panel-instruction-mid-stroke.png'))
                page.wait_for_timeout(1600)
                page.screenshot(
                    path=str(SHOTS / 'panel-instruction-landed.png'))
            finally:
                browser.close()

        self.assertEqual(errors, [], f'the page logged errors: {errors}')

        # 1. The button is PRESSABLE, and indicates the moment it is
        # pressed.
        before = result['before']
        self.assertFalse(before['disabled'])
        self.assertIsNone(before['ariaDisabled'])
        self.assertIsNone(before['ariaBusy'])
        self.assertEqual(before['outcome'], '')
        self.assertEqual(result['busyAtOnce'], 'true')
        # Nothing moves in the press's own task: the frames carry it.
        self.assertEqual(result['crankAtOnce'], 0)

        samples = result['samples']
        self.assertGreater(len(samples), 10,
                           'the signal was not carried over frames')

        # 2. The crank's reading RISES through the frames with the bank and
        # ends at 360, over the declared two seconds of machine time.
        readings = [one['crank'] for one in samples]
        self.assertEqual(readings, sorted(readings),
                         'the crank did not rise monotonically')
        self.assertGreater(len(set(readings)), 5,
                           'the signal produced one pose, not many')
        for shown, bank in zip(readings, [one['bank'] for one in samples]):
            self.assertAlmostEqual(shown, bank, places=3,
                                   msg='the panel does not read the bank')
        self.assertEqual(readings[-1], 360)
        self.assertEqual(result['landed']['crank'], 360)
        self.assertIsNone(result['landed']['ariaBusy'])
        self.assertGreaterEqual(result['landed']['seconds'], 2.0)
        self.assertLess(result['landed']['seconds'], 2.2)
        self.assertIn('moved 360', result['landed']['outcome'])

        # 3. The landing IS `signal('Stroke')` and `run(2)` from the same
        # start, value for value but the clock.
        by_hand = result['byHand']
        self.assertEqual((by_hand['origin'], by_hand['end']), (0, 2))
        self.assertEqual(by_hand['commits'], 1)
        self.assertEqual(by_hand['signals'],
                         [{'input': 'crank', 'admitted': 360, 'status': 'completed'}])
        landed = dict(result['landed']['bank'])
        hand = dict(by_hand['bank'])
        landed.pop('time'), hand.pop('time')
        self.assertEqual(landed, hand)
        self.assertEqual(hand['w0.digit'], 1)

        # 4. A COMMIT is drawn at the frame the crank reaches it, and at
        # its old value in every frame before: `'Stroke'` commits where the
        # crank completes its turn -- the corpus's own number -- so the
        # digit reads 0 for the whole stroke and 1 at the end.
        digits = result['digits']
        self.assertGreater(len(digits), 5)
        self.assertEqual({one['digit'] for one in digits[:-1]}, {'0'})
        self.assertEqual(digits[-1]['digit'], '1')
        self.assertEqual(digits[-1]['crank'], 360)

        # 5. An unknown name is refused, listing the declared ones.
        self.assertIn('Turn crank', result['unknown'])
        self.assertIn('Set four', result['unknown'])
        self.assertIn('Stroke', result['unknown'])

        # 6. WHAT A FRAME COSTS, in the page. Printed rather than asserted
        # into a budget: a measurement is not a contract.
        costs = sorted(result['costs'])
        median = costs[len(costs) // 2]
        fps = len(result['costs']) / result['wall']
        print(f'  calculator stroke: {len(result["costs"])} frames over '
              f'{result["wall"]:.2f} s ({fps:.1f} fps), per-frame run and pose '
              f'median {median:.2f} ms, worst {costs[-1]:.2f} ms')
        self.assertTrue(result['moved'], 'the model did not move on screen')
        self.assertEqual(result['apiVersion'], 37)

        self.assertTrue(
            (SHOTS / 'panel-instruction-mid-stroke.png').is_file())
        self.assertTrue((SHOTS / 'panel-instruction-landed.png').is_file())


#: The panel's GESTURES on a HANDLE: each one signal, at the PACE the
#: document declares for its input (the pilot's ruling of 21 December
#: 2026, item 4). This fixture declares `'Stroke': by crank 360 over 2 s`,
#: so a nudge of a whole turn on `crank` takes those two seconds of the
#: machine's time, a twelfth of it a twelfth of them and twice it twice,
#: while `feed` (named by no instruction) takes the viewer's own fifth of
#: a second. Every duration is read off the machine's clock, from the
#: gesture to the frame its outcome is reported in.
GESTURE = """async () => {
  const host = document.getElementById('host');
  const raw = window.requestAnimationFrame.bind(window);
  const viewer = await MachinomeViewer.mount(host, 'viewer.json', {});
  const machine = viewer.machine();
  const panel = () => host.querySelector('.panel-controls');
  const at = (selector) => panel().querySelector(selector);
  const frame = () => new Promise((resolve) => raw(() => resolve()));
  const outcome = (id) => at(`.panel-outcome[data-input="${id}"]`).textContent;
  const ended = (id) => outcome(id) !== '' && outcome(id) !== 'running…';
  const setAmount = (id, amount) => {
    const box = at(`.panel-nudge[data-input="${id}"]`);
    box.value = String(amount);
    box.dispatchEvent(new Event('change'));
  };
  // One gesture, then frames until its outcome is reported: the machine
  // seconds it took, the readings on the way, and what the panel says.
  const watched = async (id, act) => {
    machine.reset();
    await frame();
    const from = machine.state().time;
    act();
    const readings = [];
    for (let n = 0; n < 900 && !ended(id); n += 1) {
      await frame();
      readings.push(machine.state()[id]);
    }
    return { seconds: machine.state().time - from, readings,
             value: machine.state()[id], outcome: outcome(id) };
  };
  const nudge = (id, amount) => watched(id, () => {
    setAmount(id, amount);
    at(`.panel-plus[data-input="${id}"]`).click();
  });

  const whole = await nudge('crank', 360);
  const twelfth = await nudge('crank', 30);
  const twice = await nudge('crank', 720);
  const feed = await nudge('feed', 1);
  // A TYPED value is one signal `to` it, at the input's pace: 360 from
  // rest is the declared travel.
  const typed = await watched('crank', () => {
    at('.panel-value[data-input="crank"]').click();
    const editor = at('.panel-value-editor[data-input="crank"]');
    editor.value = '360';
    editor.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }));
  });
  // A SLIDER's thumb moved with no hand on it, as a key moves it: one
  // signal `to` where it is, at the input's pace -- `operand`, which no
  // `by=` instruction names, the viewer's fifth of a second.
  const slid = await watched('operand', () => {
    const slider = at('.panel-slider[data-input="operand"]');
    slider.value = '9';
    slider.dispatchEvent(new Event('input'));
    slider.dispatchEvent(new Event('change'));
  });

  // A field the maker is EDITING is not rewritten while a signal moves
  // its input.
  machine.reset();
  setAmount('crank', 360);
  at('.panel-plus[data-input="crank"]').click();
  at('.panel-value[data-input="feed"]').click();
  const editor = at('.panel-value-editor[data-input="feed"]');
  editor.value = '7';
  const editing = [];
  for (let n = 0; n < 20; n += 1) {
    await frame();
    editing.push(editor.value);
  }
  editor.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
  const crankMoved = machine.state().crank;

  return { whole, twelfth, twice, feed, typed, slid, editing, crankMoved };
}"""


@needs_bundle
@needs_playwright
class GestureSignalledInABrowserTest(TestCase):
    """(4) EVERY gesture the panel makes on a handle is ONE signal, at
    the PACE the document declares for its input."""

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.out_dir = Path(self.tempdir.name) / 'calculator'
        shutil.copytree(CALCULATOR, self.out_dir)
        shutil.copy2(bundle_path(), self.out_dir / 'machinome-viewer.js')
        (self.out_dir / 'harness.html').write_text(HARNESS_PAGE)
        server = serve_directory(self.out_dir)
        base = server.__enter__()
        self.addCleanup(server.__exit__, None, None, None)
        self.harness_url = f'{base}/harness.html'

    def test_a_gesture_on_a_handle_is_one_signal_at_its_pace(self):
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
                result = page.evaluate(GESTURE)
            finally:
                browser.close()

        self.assertEqual(errors, [], f'the page logged errors: {errors}')
        # One frame's advance at most past the pace, the frame the signal
        # ends in.
        late = 0.2
        for name, value, seconds in (('whole', 360, 2.0), ('twelfth', 30, 2.0 / 12),
                                     ('twice', 720, 4.0), ('feed', 1, 0.2),
                                     ('typed', 360, 2.0)):
            one = result[name]
            print(f'  {name}: {value} in {one["seconds"]:.3f} s of machine time '
                  f'over {len(one["readings"])} frames')
            with self.subTest(gesture=name):
                self.assertEqual(one['value'], value)
                self.assertIn(f'moved {value}', one['outcome'])
                self.assertGreaterEqual(one['seconds'], seconds - 1e-9)
                self.assertLess(one['seconds'], seconds + late)
                # Carried by the frames, rising: not landed at once.
                self.assertEqual(one['readings'], sorted(one['readings']))
        self.assertGreater(len(set(result['whole']['readings'])), 5)
        # The slider's thumb moved to 9 from where `operand` stands, 1: one
        # signal of the travel, 8, at the pace.
        slid = result['slid']
        print(f'  slid: 9 in {slid["seconds"]:.3f} s of machine time '
              f'over {len(slid["readings"])} frames')
        self.assertEqual(slid['value'], 9)
        self.assertEqual(slid['outcome'], 'moved 8')
        self.assertGreaterEqual(slid['seconds'], 0.2 - 1e-9)
        self.assertLess(slid['seconds'], 0.2 + late)
        self.assertEqual(slid['readings'], sorted(slid['readings']))
        self.assertEqual(set(result['editing']), {'7'})
        self.assertGreater(result['crankMoved'], 0)
