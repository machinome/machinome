/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The panel of one machine, decided as pure data (OpenSpec
// `execute-the-commit`, design §13; `unify-the-simulation-model`, "A maker
// operates the machine on screen"): handles with their nudges and jogs,
// states as readouts, instruction buttons, the speed ladder, and no clock,
// transport or elapsed readout. Every gesture is a signal; what each sends
// is decided here.

import { describe, expect, it } from 'vitest';
import * as panel from './clockedControls';
import {
  clockedControlLayer, clockedFollowing, clockedInputControl,
  DEFAULT_NUDGE, formatClockedOutcome, GESTURE_SECONDS, gestureSeconds,
} from './clockedControls';
import type { ClockedMachineView, ClockedOutcome } from './clockedControls';
import type { ManifestInstruction } from './types';

const FREE = { default: 0, range: null, unit: null, dtype: null, scale: null };

const MACHINE: ClockedMachineView = {
  drivers: {
    crank: { ...FREE, unit: 'deg' },
    setting: { ...FREE, unit: 'digit' },
    operand: { ...FREE, default: 1, range: [0, 9], dtype: 'int' },
  },
  states: {
    'w0.digit': { ...FREE, range: [0, 9], dtype: 'int' },
    'w1.digit': { ...FREE, range: [0, 9], dtype: 'int' },
  },
  instructions: { 'Turn crank': { targets: { crank: 360 }, duration: 1 } },
  clock: null,
};

describe('the clocked chrome', () => {
  it('is absent for a document carrying no machine', () => {
    const layer = clockedControlLayer({ machine: null, values: {},
                                        focus: null });
    expect(layer.present).toBe(false);
    expect(layer.inputs).toEqual([]);
    expect(layer.readouts).toEqual([]);
  });

  it('makes a DRIVER a handle: a readout, a nudge and a slider where a '
     + 'range is declared', () => {
    const layer = clockedControlLayer({
      machine: MACHINE, values: { crank: 720, operand: 4 }, focus: null,
    });
    expect(layer.present).toBe(true);
    expect(layer.inputs.map((one) => one.id))
      .toEqual(['crank', 'setting', 'operand']);
    const crank = layer.inputs[0];
    expect(crank.display).toBe(720);
    expect(crank.readout).toBe('720.0000');
    expect(crank.unit).toBe('deg');
    expect(crank.nudge).toBe(DEFAULT_NUDGE);
    // No declared range: a number field, no slider.
    expect(crank.slider).toBe(null);
    expect(crank.numeric).toBe(true);
    const operand = layer.inputs[2];
    expect(operand.slider).toEqual({ min: 0, max: 9, step: 1, position: 4 });
  });

  it('makes a STATE a follow-only readout, and never a handle', () => {
    const layer = clockedControlLayer({
      machine: MACHINE, values: { 'w0.digit': 3 }, focus: ['w0'],
    });
    // Under the focused layer the state is a readout; no input of the
    // layer is a state, at any focus.
    expect(layer.readouts.map((one) => one.id)).toEqual(['w0.digit']);
    expect(layer.readouts[0].kind).toBe('state');
    expect(layer.readouts[0].display).toBe(3);
    for (const focus of [null, ['w0'], ['w1']] as (string[] | null)[]) {
      const found = clockedControlLayer({
        machine: MACHINE, values: {}, focus,
      });
      expect(found.inputs.map((one) => one.id))
        .not.toContain('w0.digit');
    }
  });

  it('reads an INTEGER state as the whole number it is', () => {
    // A state the machine commits as an integer has no fraction to
    // report: `5.0000` claims a precision the coordinate has not got.
    // The CLOCK, which declares no dtype, keeps the fixed decimals a
    // continuous quantity wants.
    // The `Regulator`'s own shape: an int state beside a clock.
    const layer = clockedControlLayer({
      machine: { ...MACHINE, states: { count: { ...FREE, dtype: 'int' } },
                 clock: 'time' },
      values: { count: 5, time: 5.25 }, focus: null,
    });
    const count = layer.readouts.find((one) => one.id === 'count');
    expect(count?.readout).toBe('5');
  });

  it('shows no clock: neither a handle nor a readout of elapsed time', () => {
    const layer = clockedControlLayer({
      machine: { ...MACHINE, clock: 'time' }, values: { time: 12.5 },
      focus: null,
    });
    expect(layer.readouts.map((one) => one.id)).not.toContain('time');
    expect(layer.inputs.map((one) => one.id)).not.toContain('time');
  });

  it('LISTS declared instructions PRESSABLE, carrying the outcome of the '
     + 'last press and nothing else', () => {
       // OpenSpec `play-the-instruction`, design §9: the disabled flag
       // and its reason are GONE -- an instruction under a clocked root
       // is one request the viewer draws -- and the control carries an
       // `outcome` exactly as `RunInstructionControl` does.
       const layer = clockedControlLayer({
         machine: MACHINE, values: {}, focus: null,
       });
       expect(layer.instructions).toHaveLength(1);
       const pressed = layer.instructions[0];
       expect(pressed.name).toBe('Turn crank');
       expect(pressed.label).toBe('Turn crank');
       expect(pressed.outcome).toBe(null);
       expect(Object.keys(pressed).sort())
         .toEqual(['label', 'name', 'outcome']);
     });

  it('reports a press WHERE IT WAS MADE, by the instruction\'s name', () => {
    const held: ClockedOutcome = {
      status: 'completed', admitted: 12, unit: 'deg', message: null,
      stops: [{ coordinate: 'knob.travel', side: 'high', bound: 0, value: 0,
                input: 12, fraction: 1 }],
    };
    const layer = clockedControlLayer({
      machine: MACHINE, values: {}, focus: null,
      outcomes: { 'Turn crank': held },
    });
    expect(layer.instructions[0].outcome).toBe(held);
    expect(formatClockedOutcome(layer.instructions[0].outcome))
      .toBe('moved 12 deg, held by knob.travel (high 0)');
    // And an instruction's outcome does NOT leak onto a driver of the
    // same layer: the two are keyed in one table, by different names.
    for (const input of layer.inputs) expect(input.outcome).toBe(null);
  });

  it('offers the speed ladder on every machine, and no transport', () => {
    const layer = clockedControlLayer({
      machine: MACHINE, values: {}, focus: null, speed: 60,
    } as Parameters<typeof clockedControlLayer>[0]);
    expect(Object.keys(layer).sort()).toEqual(
      ['breadcrumb', 'children', 'inputs', 'instructions', 'present',
       'readouts', 'refusal', 'speed']);
    const speed = (layer as unknown as { speed: { speed: number; ladder: number[] } }).speed;
    expect(speed.speed).toBe(60);
    expect(speed.ladder).toContain(3600);
    expect((layer as unknown as { refusal: string | null }).refusal).toBe(null);
  });

  it('carries a refused run across the panel, not at a control', () => {
    const layer = clockedControlLayer({
      machine: MACHINE, values: {}, focus: null,
      refusal: 'two relations write count at one event',
    } as Parameters<typeof clockedControlLayer>[0]);
    expect((layer as unknown as { refusal: string | null }).refusal)
      .toBe('two relations write count at one event');
  });

  it("states how long a drawn GESTURE takes: the TEMPO its input's "
     + 'declared instruction states, and the viewer\'s own short '
     + 'duration where the document states none', () => {
    // A handle declares no duration -- only an instruction does -- so
    // the viewer takes one from the document where the document states
    // one, and states one itself where it does not. The fallback is the
    // running chrome's own fifth of a second (`runControls.ts`'s
    // `DEFAULT_NUDGE.seconds`), for the reason recorded there.
    expect(GESTURE_SECONDS).toBe(0.2);
    expect(typeof DEFAULT_NUDGE).toBe('number');

    // THE TEMPO. `'Turn crank': by crank 360 over 2 s` states a rate:
    // 360 design units in two seconds. A gesture is drawn over the
    // declared duration in the proportion its ADMITTED travel bears to
    // the declared travel.
    const tempo: Record<string, ManifestInstruction> = {
      'Turn crank': { by: { crank: 360 }, duration: 2 },
    };
    expect(gestureSeconds('crank', 360, tempo)).toBe(2);
    expect(gestureSeconds('crank', 30, tempo)).toBeCloseTo(2 / 12, 12);
    // No cap: twice the declared travel is twice the declared stroke.
    expect(gestureSeconds('crank', 720, tempo)).toBe(4);
    // A direction is not a rate: a backwards whole turn takes as long.
    expect(gestureSeconds('crank', -360, tempo)).toBe(2);
    // Zero travel is zero seconds, which the drawing already lands at
    // once -- the old zero-travel rule reached by arithmetic.
    expect(gestureSeconds('crank', 0, tempo)).toBe(0);
    // And an input the instruction does not name keeps the fallback,
    // on the same document.
    expect(gestureSeconds('setting', 30, tempo)).toBe(GESTURE_SECONDS);

    // A `targets` instruction states a LANDING, not a travel: the
    // travel it makes depends on where the input stands, so it states a
    // different rate at every bank and none at its own landing. Not a
    // tempo source, whatever the gesture asks for.
    const landing: Record<string, ManifestInstruction> = {
      'Set four': { targets: { operand: 4 }, duration: 0.5 },
    };
    expect(gestureSeconds('operand', 4, landing)).toBe(GESTURE_SECONDS);
    expect(gestureSeconds('operand', 1, landing)).toBe(GESTURE_SECONDS);

    // A declared travel of ZERO states no rate -- a travel of nothing
    // over some duration -- and is skipped.
    expect(gestureSeconds('crank', 30, {
      Nothing: { by: { crank: 0 }, duration: 2 },
    })).toBe(GESTURE_SECONDS);

    // Nothing declared at all, and nothing naming this input.
    expect(gestureSeconds('crank', 360, {})).toBe(GESTURE_SECONDS);
    expect(gestureSeconds('feed', 360, tempo)).toBe(GESTURE_SECONDS);

    // SEVERAL `by` instructions naming one input: the FIRST the
    // document declares, which is the button nearest the top of the
    // panel. The key order is the producer's declaration order and it
    // survives end to end.
    const two: Record<string, ManifestInstruction> = {
      'Set four': { targets: { operand: 4 }, duration: 0.5 },
      Stroke: { by: { crank: 360 }, duration: 2 },
      Nudge: { by: { crank: 36 }, duration: 10 },
    };
    expect(gestureSeconds('crank', 360, two)).toBe(2);

    // A declared duration of ZERO states a real one -- this travel is
    // drawn in no time -- and is honoured, as its own press is.
    const instant: Record<string, ManifestInstruction> = {
      Snap: { by: { crank: 360 }, duration: 0 },
    };
    expect(gestureSeconds('crank', 360, instant)).toBe(0);
    expect(gestureSeconds('crank', 7, instant)).toBe(0);

    // A non-finite or absurd travel is never answered with a non-finite
    // duration: a drawing of `Infinity` seconds is one nothing lands.
    for (const absurd of [Number.NaN, Infinity, -Infinity, 1e308 * 10]) {
      const answered = gestureSeconds('crank', absurd, tempo);
      expect(Number.isFinite(answered)).toBe(true);
      expect(answered).toBeGreaterThanOrEqual(0);
    }
  });

  it('sends a nudge as one signal `by` the amount over the pace the model states', () => {
    const tempo: Record<string, ManifestInstruction> = {
      'Turn crank': { by: { crank: 360 }, duration: 2 },
    };
    // The Curta's `Turn crank`, `by` 360 over 2 s: a nudge of 90 is half a
    // second of the machine's time.
    expect(panel.nudgeSignal('crank', 90, tempo)).toEqual({ by: 90, duration: 0.5 });
    expect(panel.nudgeSignal('crank', -90, tempo)).toEqual({ by: -90, duration: 0.5 });
    // Where no instruction states a pace: a fifth of a second.
    expect(panel.nudgeSignal('setting', 1, tempo)).toEqual({ by: 1, duration: 0.2 });
    expect(panel.nudgeSignal('setting', 1, {})).toEqual({ by: 1, duration: 0.2 });
  });

  it('sends a typed value as one signal `to` it, at the input\'s pace', () => {
    const tempo: Record<string, ManifestInstruction> = {
      'Turn crank': { by: { crank: 360 }, duration: 2 },
    };
    expect(panel.valueSignal('crank', 720, 0, tempo)).toEqual({ to: 720, duration: 4 });
    expect(panel.valueSignal('setting', 3, 1, {})).toEqual({ to: 3, duration: 0.2 });
  });

  it('jogs toward the end of the range at the nudge\'s pace, and on and on where there is none', () => {
    const ranged = { ...FREE, range: [0, 100] as [number, number] };
    // At 20 of 0..100, the nudge 1 over 0.2 s: 5 a second, 16 s to 100.
    expect(panel.jogSignal('lever', ranged, 20, 1, 1, {}))
      .toEqual({ to: 100, duration: 16 });
    expect(panel.jogSignal('lever', ranged, 20, -1, 1, {}))
      .toEqual({ to: 0, duration: 4 });
    // At or past the end in that direction: nothing to send.
    expect(panel.jogSignal('lever', ranged, 100, 1, 1, {})).toBe(null);
    expect(panel.jogSignal('lever', ranged, 120, 1, 1, {})).toBe(null);
    // No range: a stretch of the pace, which the panel sends on while held.
    const tempo: Record<string, ManifestInstruction> = {
      'Turn crank': { by: { crank: 360 }, duration: 2 },
    };
    expect(panel.jogSignal('crank', FREE, 0, 1, 90, tempo))
      .toEqual({ by: 180 * panel.JOG_SECONDS, duration: panel.JOG_SECONDS });
    expect(panel.jogSignal('crank', FREE, 0, -1, 90, tempo))
      .toEqual({ by: -180 * panel.JOG_SECONDS, duration: panel.JOG_SECONDS });
    // A nudge of nothing has no pace to jog at.
    expect(panel.jogSignal('crank', FREE, 0, 1, 0, tempo)).toBe(null);
  });

  it('says what became of a signal: on its way, cancelled, blocked, and every input', () => {
    const base = { admitted: 2, unit: 'deg', message: null, stops: [] };
    expect(formatClockedOutcome({ ...base, status: 'active' })).toBe('running…');
    expect(formatClockedOutcome({ ...base, status: 'cancelled' }))
      .toBe('cancelled after 2 deg');
    expect(formatClockedOutcome({ ...base, status: 'blocked' }))
      .toBe('blocked after 2 deg');
    expect(formatClockedOutcome({ ...base, status: 'completed', entries: [
      { input: 'a', status: 'completed', admitted: 2, unit: 'deg' },
      { input: 'b', status: 'blocked', admitted: 1, unit: null },
    ] })).toBe('a moved 2 deg; b blocked after 1');
  });

  it('keeps `range` presentation and never a clamp', () => {
    const control = clockedInputControl(
      'operand', MACHINE.drivers.operand, 12);
    expect(control.display).toBe(12);
    expect(control.readout).toBe('12.0000');
    expect(control.pinned).toBe(true);
    expect(control.slider?.position).toBe(9);
  });

  it('reports the STOPS that truncated a request, at the control that '
     + 'made it', () => {
    const held: ClockedOutcome = {
      status: 'completed',
      admitted: 0,
      unit: 'digit',
      message: null,
      stops: [{
        coordinate: 'knob.travel', side: 'low', bound: 0, value: 0,
        input: 0, fraction: 0,
      }],
    };
    expect(formatClockedOutcome(held))
      .toBe('held by knob.travel (low 0)');
    const partial: ClockedOutcome = { ...held, admitted: -2 };
    expect(formatClockedOutcome(partial))
      .toBe('moved -2 digit, held by knob.travel (low 0)');
    const whole: ClockedOutcome = {
      status: 'completed', admitted: 3, unit: 'digit', message: null,
      stops: [],
    };
    expect(formatClockedOutcome(whole)).toBe('moved 3 digit');
    const refused: ClockedOutcome = {
      status: 'refused', admitted: null, unit: null,
      message: 'the clock cannot advance', stops: [],
    };
    expect(formatClockedOutcome(refused))
      .toBe('refused: the clock cannot advance');
    expect(formatClockedOutcome(null)).toBe('');
  });

  it('scopes its controls to the focused layer, by SEGMENT and never by '
     + 'string prefix', () => {
    const machine: ClockedMachineView = {
      drivers: { 'x_axis.motor': FREE, 'x_axis_two.motor': FREE },
      states: {}, instructions: {}, clock: null,
    };
    const layer = clockedControlLayer({
      machine, values: {}, focus: ['x_axis'],
    });
    expect(layer.inputs.map((one) => one.id)).toEqual(['x_axis.motor']);
  });
});

// ---------------------------------------------------------------------
// The panel FOLLOWS a drawing (OpenSpec `play-the-instruction`, design
// §9). While a drawing runs the panel is not rebuilt -- the Curta's is
// 23 inputs and 18 readouts, and this cycle claims a frame costs a pose
// -- so one narrow writer rewrites the fields the frame changed. What
// is decided here is WHICH fields, and what each says; `viewer.ts` puts
// the strings in the DOM.
// ---------------------------------------------------------------------

describe('what a drawn frame rewrites in the panel', () => {
  it('names only the ids the frame moved, split into handles and '
     + 'readouts', () => {
       const following = clockedFollowing(
         MACHINE, { crank: 360, operand: 4, 'w0.digit': 7 },
         ['crank', 'w0.digit']);
       expect(following.inputs.map((one) => one.id)).toEqual(['crank']);
       expect(following.readouts.map((one) => one.id)).toEqual(['w0.digit']);
     });

  it('says what each says, in the SAME words the rebuilt panel uses', () => {
    const following = clockedFollowing(
      MACHINE, { crank: 360, 'w0.digit': 7 }, ['crank', 'w0.digit']);
    const crank = following.inputs[0];
    expect(crank.display).toBe(360);
    expect(crank.readout).toBe('360.0000');
    expect(crank.slider).toBe(null);
    // An integer state reads as the whole number it is, as the rebuilt
    // panel's own readout does.
    expect(following.readouts[0].readout).toBe('7');
  });

  it('carries the slider position where the driver declares a range, '
     + 'PINNED at the end rather than clamping the value', () => {
       const following = clockedFollowing(MACHINE, { operand: 12 },
                                          ['operand']);
       expect(following.inputs[0].display).toBe(12);
       expect(following.inputs[0].slider?.position).toBe(9);
     });

  it('ignores an id the focused machine declares nowhere', () => {
    const following = clockedFollowing(MACHINE, { crank: 1 },
                                       ['crank', 'nothing.at.all']);
    expect(following.inputs.map((one) => one.id)).toEqual(['crank']);
    expect(following.readouts).toEqual([]);
  });

  it('does not follow the clock: no elapsed time is shown', () => {
    const clocked: ClockedMachineView = {
      ...MACHINE, clock: 'time',
    };
    const following = clockedFollowing(clocked, { time: 2.5 }, ['time']);
    expect(following.inputs).toEqual([]);
    expect(following.readouts).toEqual([]);
  });
});

// OpenSpec `export-one-layer` (viewer), design Decision 5 and K3: with
// `unscoped`, the panel lists every input, state readout and instruction
// by its whole id and offers no descent. The flag goes
// through a cast, so this file loads on a build that does not know it.
describe('K3: an unscoped clocked control layer', () => {
  const NESTED: ClockedMachineView = {
    drivers: { crank: { ...FREE }, 'a.b.setting': { ...FREE } },
    states: { 'w0.digit': { ...FREE, dtype: 'int' } },
    instructions: { 'a.Turn': { targets: { crank: 360 }, duration: 1 } },
    clock: 'time',
  };
  const unscopedLayer = (focus: string[] | null, unscoped?: boolean) =>
    clockedControlLayer({
      machine: NESTED, values: {}, focus, unscoped,
    } as Parameters<typeof clockedControlLayer>[0]);

  it.each([[null], [['a']], [['w0']]] as Array<[string[] | null]>)(
    'lists every id by its whole id at focus %j', (focus) => {
      const layer = unscopedLayer(focus, true);
      expect(layer.inputs.map((one) => one.id))
        .toEqual(['crank', 'a.b.setting']);
      expect(layer.inputs.map((one) => one.label))
        .toEqual(['crank', 'a.b.setting']);
      expect(layer.readouts.map((one) => one.id)).toEqual(['w0.digit']);
      expect(layer.readouts.map((one) => one.label)).toEqual(['w0.digit']);
      expect(layer.instructions.map((one) => one.label)).toEqual(['a.Turn']);
      expect(layer.children).toEqual([]);
      expect(layer.present).toBe(true);
    });

  it('leaves the scoped output as it was without the flag', () => {
    expect(unscopedLayer(null).inputs.map((one) => one.id)).toEqual(['crank']);
    expect(unscopedLayer(null).children).toEqual(['a', 'w0']);
    expect(unscopedLayer(['a']).instructions.map((one) => one.label))
      .toEqual(['Turn']);
    expect(unscopedLayer(null, false).inputs).toHaveLength(1);
  });
});
