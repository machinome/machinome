/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Signals, and runs that let time pass (the framework's design sections 2
// and 3, its `tests/test_machine_signals.py`).
//
// A signal carries one input straight over a duration of machine time,
// one second unless told, from where the input stands when it is sent.
// Sending it moves nothing; `run(seconds)` lets the time pass, the clock
// and every input with a signal on its way moving together, every event
// on the way found. What a run returns says where each signal got to.
// Every expected value here is computed by hand or is the framework's.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import { nextAfter } from '../run/jumps';
import type { Manifest } from '../types';
import { loadClocked } from './document';
import type { ClockedDocument } from './document';
import { clockedMachine } from './machine';
import type { ClockedMachine, Run } from './machine';

const corpus = JSON.parse(readFileSync(
  new URL('../clocked-corpus.json', import.meta.url), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function documentOf(name: string): Record<string, unknown> {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  return JSON.parse(JSON.stringify(found.document)) as Record<string, unknown>;
}

function machineOf(document: Record<string, unknown>,
                   url = 'signals.json'): ClockedMachine {
  return clockedMachine(loadClocked(
    document as unknown as ClockedDocument, url,
    bindingTable(document as unknown as Manifest, url)));
}

function corpusMachine(name: string): ClockedMachine {
  return machineOf(documentOf(name), `clocked-corpus.json#${name}`);
}

/** The one entry of `run.signals` naming `input`. */
function entry(run: Run, input: string) {
  const found = run.signals.filter((one) => one.input === input);
  expect(found, input).toHaveLength(1);
  return found[0];
}

function outcomes(run: Run): [string, string, number][] {
  return run.signals.map((one) => [one.input, one.status, one.admitted]);
}

/** What a refusal threw, or a failure where nothing was thrown. */
function refusal(action: () => unknown): { kind?: string; message: string } {
  try {
    action();
  } catch (error) {
    return error as { kind?: string; message: string };
  }
  throw new Error('nothing was refused');
}

describe('a signal is sent; nothing happens until time passes', () => {
  it('returns nothing and moves nothing', () => {
    const machine = corpusMachine('Counter');
    const before = machine.state();
    expect(machine.signal('crank', { by: 360 })).toBeUndefined();
    expect(machine.state()).toEqual(before);
  });

  it('takes one second when no duration is given', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360 });
    const half = machine.run(0.5);
    expect(machine.state().crank).toBe(180);
    expect(entry(half, 'crank').status).toBe('active');
    const whole = machine.run(0.5);
    expect(machine.state().crank).toBe(360);
    expect(machine.state().time).toBe(1);
    expect(entry(whole, 'crank').status).toBe('completed');
    expect(entry(whole, 'crank').admitted).toBe(360);
    expect(machine.state().units).toBe(1);
  });

  it('lands exactly on its target after a run of its duration', () => {
    // The signal's end instant and the run's end are one addition: the
    // input stands exactly at its target, whatever the instant the
    // signal was sent at.
    let target = 251.99999999999997;
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 0.7, duration: 0.7 });
    machine.run(0.7);
    for (const duration of [0.1, 1 / 3, 0.07]) {
      machine.signal('crank', { to: target, duration });
      machine.run(duration);
      expect(machine.state().crank, `over ${duration}`).toBe(target);
      target = nextAfter(target, -Infinity);
    }
  });

  it('starts every signal sent before a run at the run\'s start', () => {
    const machine = corpusMachine('Register');
    machine.signal('crank', { by: 360 });
    machine.signal('ring', { by: 350 });
    const half = machine.run(0.5);
    expect(machine.state().crank).toBe(180);
    expect(machine.state().ring).toBe(175);
    expect([half.origin, half.end]).toEqual([0, 0.5]);
    const whole = machine.run(0.5);
    expect(machine.state().crank).toBe(360);
    expect(machine.state().ring).toBe(350);
    expect(entry(whole, 'crank').status).toBe('completed');
    expect(entry(whole, 'ring').status).toBe('completed');
  });

  it('finds the events in the order they happen, each at its instant and '
     + 'with where every signalled input stood', () => {
    // The ring reaches the wheels at 22, 110 and 210 degrees, the crank
    // its stroke at 360; both arrive at their ends.
    const machine = corpusMachine('Register');
    machine.signal('operand', { to: 3, duration: 0.5 });
    machine.run(0.5);
    machine.signal('crank', { by: 360 });
    machine.run(1);
    expect(machine.state()['w0.digit']).toBe(3);
    machine.signal('crank', { by: 360, duration: 2 });
    machine.signal('ring', { by: 350 });
    const ran = machine.run(2);
    expect(ran.commits.map((one) => one.time)).toEqual(
      [1.5 + 22 / 350, 1.5 + 110 / 350, 1.5 + 210 / 350, 3.5]);
    expect(ran.commits[0].targets).toEqual({ 'w0.digit': 0 });
    expect(ran.commits[0].signals)
      .toEqual({ crank: 360 + 180 * (22 / 350), ring: 22 });
    expect(ran.commits[3].signals).toEqual({ crank: 720 });
    expect(ran.commits[3].targets)
      .toEqual({ 'w0.digit': 3, 'w1.digit': 0, 'w2.digit': 0 });
    expect(machine.state().time).toBe(3.5);
  });

  it('reports `admitted` across two runs, in design units', () => {
    // `ScaledStroke`'s lift has scale 0.5: by 4 is 8 native.
    const machine = corpusMachine('ScaledStroke');
    machine.signal('lift', { by: 4, duration: 2 });
    const first = machine.run(1);
    expect(entry(first, 'lift')).toEqual(
      { input: 'lift', admitted: 2, status: 'active' });
    expect(machine.state().lift).toBe(4);
    const second = machine.run(1);
    expect(entry(second, 'lift')).toEqual(
      { input: 'lift', admitted: 4, status: 'completed' });
    expect(machine.state().lift).toBe(8);
  });
});

describe('a new signal on an input replaces the one on its way', () => {
  it('starts where the input stands, and the replaced one is cancelled',
     () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 2 });
    const first = machine.run(1);
    expect(machine.state().crank).toBe(180);
    expect(outcomes(first)).toEqual([['crank', 'active', 180]]);
    machine.signal('crank', { to: 0, duration: 1 });
    const second = machine.run(1);
    expect(machine.state().crank).toBe(0);
    expect(outcomes(second)).toEqual(
      [['crank', 'cancelled', 180], ['crank', 'completed', -180]]);
  });

  it('measures `by` from where the input stands', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 2 });
    machine.run(1);
    machine.signal('crank', { by: 90 });
    machine.run(1);
    expect(machine.state().crank).toBe(270);
  });

  it('moves nothing more by the one it replaced', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 2 });
    machine.run(1);
    machine.signal('crank', { by: 0 });
    machine.run(5);
    expect(machine.state().crank).toBe(180);
  });
});

describe('a run', () => {
  it('of zero seconds moves the clock nothing and lists what is on its way',
     () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 2 });
    const ran = machine.run(0);
    expect([ran.origin, ran.end]).toEqual([0, 0]);
    expect(outcomes(ran)).toEqual([['crank', 'active', 0]]);
    expect(machine.state()).toEqual(
      { crank: 0, tens: 0, units: 0, time: 0 });
  });

  it('with nothing on its way lets the time pass and nothing else', () => {
    const machine = corpusMachine('Counter');
    const ran = machine.run(10);
    expect(ran).toEqual(
      { origin: 0, end: 10, commits: [], stops: [], signals: [] });
    expect(machine.state()).toEqual(
      { crank: 0, tens: 0, units: 0, time: 10 });
  });

  it('is refused, naming the instant, for seconds that are negative or not '
     + 'finite, and changes nothing', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360 });
    machine.run(1.5);
    for (const seconds of [-1, NaN, Infinity, '1', true]) {
      const failure = refusal(() => machine.run(seconds as number));
      expect(failure.kind, String(seconds)).toBe('ValueError');
      expect(failure.message, String(seconds)).toContain('1.5');
      expect(machine.state().time).toBe(1.5);
    }
  });

  it('halts the signal a stop blocks and not the clock', () => {
    // `Stroke`'s lift stops at 9 mm: by 12 is halted three quarters of
    // the way, and the clock runs its second.
    const machine = corpusMachine('Stroke');
    machine.signal('lift', { by: 12 });
    const ran = machine.run(1);
    expect(entry(ran, 'lift')).toEqual(
      { input: 'lift', admitted: 9, status: 'blocked' });
    expect(ran.stops).toEqual([{
      coordinate: 'plate.lift', side: 'high', bound: 9, value: 9,
      time: 0.75, signals: { lift: 9 },
    }]);
    expect(machine.state().time).toBe(1);
  });

  it('sends a named signal as the signals its instruction states', () => {
    // `Calculator`'s `Set four`: `targets={'operand': 4}` over half a
    // second.
    const machine = corpusMachine('Calculator');
    machine.signal('Set four');
    const ran = machine.run(0.5);
    expect(outcomes(ran)).toEqual([['operand', 'completed', 3]]);
    expect(machine.state().operand).toBe(4);
  });
});

describe('a signal is refused when it is sent, by name, changing nothing',
         () => {
  const cases: [string, string, Record<string, unknown>, string][] = [
    ['both to and by', 'crank', { to: 1, by: 1 }, 'exactly one of by='],
    ['neither to nor by', 'crank', {}, 'exactly one of by='],
    ['a negative duration', 'crank', { by: 1, duration: -1 }, 'duration=-1'],
    ['an infinite duration', 'crank', { by: 1, duration: Infinity },
     'duration=Infinity'],
    ['a duration that is not a number', 'crank', { by: 1, duration: NaN },
     'duration=NaN'],
    ['a duration given as text', 'crank', { by: 1, duration: '1' },
     'duration="1"'],
    ['a duration given as a boolean', 'crank', { by: 1, duration: true },
     'duration=true'],
    ['a state', 'units', { to: 3 }, 'names a State'],
    ['the clock', 'time', { by: 1 }, 'the clock is not a signal'],
    ['a name nothing declares', 'handle', { by: 1 },
     'Declared inputs: crank; instructions: none'],
  ];
  for (const [what, name, words, said] of cases) {
    it(what, () => {
      const machine = corpusMachine('Counter');
      machine.signal('crank', { by: 90 });
      const failure = refusal(() => machine.signal(name, words));
      expect(failure.kind).toBe('ValueError');
      expect(failure.message).toContain(said);
      expect(failure.message).toContain(name);
      // The signal on its way before the refusal is the one a run moves.
      expect(outcomes(machine.run(1))).toEqual([['crank', 'completed', 90]]);
    });
  }

  it('words of its own on a named signal', () => {
    const machine = corpusMachine('Calculator');
    for (const words of [{ to: 4 }, { by: 1 }, { duration: 1 }]) {
      const failure = refusal(() => machine.signal('Set four', words));
      expect(failure.message).toContain('gives words of its own');
      expect(failure.message).toContain('machine.signal(\'Set four\')');
    }
    expect(machine.run(1).signals).toEqual([]);
  });

  it('lists the instructions beside the inputs', () => {
    const machine = corpusMachine('Calculator');
    expect(refusal(() => machine.signal('Stroke two', { by: 1 })).message)
      .toContain('instructions: Set four, Stroke');
  });
});

describe('a whole-number input glides through fractions (ruling 19)', () => {
  /** `Counter` with its crank declared a whole number, `scale` given. */
  function wholeCrank(scale: number | null, poses: Record<string, number>[]) {
    const document = documentOf('Counter');
    (document.drivers as Record<string, unknown>).crank = {
      default: 0, range: null, unit: null, dtype: 'int', scale,
    };
    const url = 'whole.json';
    return clockedMachine(loadClocked(
      document as unknown as ClockedDocument, url,
      bindingTable(document as unknown as Manifest, url)),
    { pose: (bank) => { poses.push({ ...bank }); } });
  }

  it('stands at 2.5 a quarter of the way from 0 to 10, and posed there',
     () => {
    const poses: Record<string, number>[] = [];
    const machine = wholeCrank(null, poses);
    machine.signal('crank', { to: 10 });
    machine.run(0.25);
    expect(machine.state().crank).toBe(2.5);
    expect(poses[poses.length - 1].crank).toBe(2.5);
    machine.run(0.75);
    expect(machine.state().crank).toBe(10);
  });

  it('is read at 2.5 by a committing relation, which rounds its own state',
     () => {
    // `Calculator`'s operand (`dtype: "int"`, 1 by default) from 1 to 4
    // over two seconds, the crank stroking at one: the stroke reads the
    // operand at 2.5, and the whole-number digit takes 2, half to even.
    const machine = corpusMachine('Calculator');
    machine.signal('operand', { to: 4, duration: 2 });
    machine.signal('crank', { by: 360 });
    const ran = machine.run(1);
    expect(machine.state().operand).toBe(2.5);
    expect(ran.commits.map((one) => [one.time, one.targets['w0.digit']]))
      .toEqual([[1, 2]]);
    const rest = machine.run(1);
    expect(machine.state().operand).toBe(4);
    expect(outcomes(rest)).toEqual([['operand', 'completed', 3]]);
  });

  it('ends a scaled whole-number input on its rounded native target', () => {
    // To 1 in design units at scale 0.3 is 3.33 native, rounded once to 3.
    const machine = wholeCrank(0.3, []);
    machine.signal('crank', { to: 1 });
    machine.run(0.5);
    expect(machine.state().crank).toBe(1.5);
    machine.run(0.5);
    expect(machine.state().crank).toBe(3);
  });
});

describe('what a run lists of replaced signals is bounded', () => {
  // A machine whose time is not running, sent signal after signal on one
  // input -- a page whose machine is stopped, its slider dragged -- keeps
  // the signal on its way and no more than one replaced signal per input:
  // the one a run has listed. A signal sent and replaced with no run
  // between is listed by no run (the framework's task 3.16).
  const storm = (machine: ClockedMachine): void => {
    for (let index = 0; index < 1000; index += 1) {
      machine.signal('crank', { to: index, duration: 2 });
    }
  };

  it('lists a listed signal replaced a thousand times as two entries', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 2 });
    machine.run(1);
    storm(machine);
    // The first, which the run before saw on its way, from 0 to 180; the
    // last, from 180 to 999 over two seconds, half way.
    expect(outcomes(machine.run(1))).toEqual(
      [['crank', 'cancelled', 180], ['crank', 'active', 409.5]]);
  });

  it('lists only the last of a storm no run saw', () => {
    const machine = corpusMachine('Counter');
    storm(machine);
    expect(outcomes(machine.run(1))).toEqual([['crank', 'active', 499.5]]);
  });

  it('lists by no run a signal a restore ended before any run', () => {
    const machine = corpusMachine('Counter');
    const saved = machine.snapshot();
    machine.signal('crank', { by: 360, duration: 2 });
    machine.restore(saved);
    expect(outcomes(machine.run(1))).toEqual([]);
  });

  it('lists `active` at 0 a signal a run of zero seconds listed, and the '
     + 'next run lists it `cancelled`', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 2 });
    expect(outcomes(machine.run(0))).toEqual([['crank', 'active', 0]]);
    machine.signal('crank', { by: 90 });
    expect(outcomes(machine.run(1))).toEqual(
      [['crank', 'cancelled', 0], ['crank', 'completed', 90]]);
  });

  it('keeps through a refused run the replaced signal it would list', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 2 });
    machine.run(1);
    // Listed, then replaced by a signal whose run is refused: 400000
    // degrees in zero time is more events at one instant than one
    // relation fires in a row.
    machine.signal('crank', { by: 400000, duration: 0 });
    expect(() => machine.run(1)).toThrow();
    // Replaced in its turn before any run listed it.
    machine.signal('crank', { by: 90 });
    expect(outcomes(machine.run(1))).toEqual(
      [['crank', 'cancelled', 180], ['crank', 'completed', 90]]);
  });
});

describe('a signal of zero duration', () => {
  // A part's position reads an input when a pose expression of the
  // document's tree names it, directly or through a binding: a part's
  // placement or a flexible part's shape. A colour is not a position.
  // The corpus's documents carry no tree, so these give `Teeth` and
  // `Counter` one: the crank's dial turned by the crank, the units' dial
  // by the units digit.
  const dial = (name: string, angle: string) => ({
    name, type: 'Dial', color: null, model: `${name}.stl`,
    operations: [['r', angle, [0, 0, 1]]],
  });
  function withTree(name: string, children: unknown[],
                    instructions?: Record<string, unknown>) {
    const document = documentOf(name);
    document.root = {
      name, type: name, color: null, operations: [], children,
    };
    if (instructions !== undefined) document.instructions = instructions;
    return machineOf(document, `tree.json#${name}`);
  }

  it('is refused on an input a part\'s placement reads, naming the input '
     + 'and the part, nothing changed', () => {
    const machine = withTree('Teeth', [dial('crank_dial', '(crank * 1)')]);
    machine.signal('crank', { by: 36 });
    const failure = refusal(() => machine.signal(
      'crank', { by: 90, duration: 0 }));
    expect(failure.kind).toBe('ValueError');
    for (const named of ['crank', 'crank_dial', 'time']) {
      expect(failure.message).toContain(named);
    }
    expect(outcomes(machine.run(1))).toEqual([['crank', 'completed', 36]]);
  });

  it('is refused the same way when an instruction of zero duration states '
     + 'it, the document loading', () => {
    const machine = withTree('Teeth', [dial('crank_dial', 'crank')],
                             { Set: { by: { crank: 90 }, duration: 0 } });
    const failure = refusal(() => machine.signal('Set'));
    expect(failure.message).toContain('crank_dial');
    expect(failure.message).toContain('\'crank\'');
  });

  it('is admitted on an input only a committing relation reads, moves first '
     + 'in the next run at the standing clock, and fires its events', () => {
    // `Counter`'s crank places nothing: its strokes commit the units,
    // which turn the units dial.
    const machine = withTree('Counter', [dial('units_dial', '(units * 36)')]);
    machine.run(0.5);
    machine.signal('crank', { by: 1080, duration: 0 });
    const ran = machine.run(1);
    expect(ran.commits.map((one) => [one.time, one.signals.crank]))
      .toEqual([[0.5, 360], [0.5, 720], [0.5, 1080]]);
    expect(outcomes(ran)).toEqual([['crank', 'completed', 1080]]);
    expect(machine.state()).toEqual(
      { crank: 1080, tens: 0, units: 3, time: 1.5 });
  });

  it('is admitted on an input a colour reads and no position does', () => {
    const shade = {
      name: 'lamp', type: 'Lamp', model: 'lamp.stl', operations: [],
      color: { when: '(crank > 0)', on: '#ff0000', off: '#000000' },
    };
    const machine = withTree('Counter', [shade]);
    machine.signal('crank', { by: 360, duration: 0 });
    expect(machine.run(0).commits).toHaveLength(1);
  });
});

// ---------------------------------------------------------------------
// An instruction naming several drivers sends one signal on each,
// together, over its duration (the framework's task 3.5): the corpus's
// `Product` and `Soroban`, given an instruction stating the two signals
// their scripts send by hand, run exactly as the corpus records.
// ---------------------------------------------------------------------

describe('an instruction naming several drivers', () => {
  const recorded = (name: string) => corpus.machines.find(
    (one) => one.name === name) as unknown as {
      requests: (Run & { bank: Record<string, number> })[];
    };

  it('sends a signal TO each target together, and the run lists both', () => {
    const document = documentOf('Product');
    document.instructions = {
      Both: { targets: { a: 30, b: 30 }, duration: 1 },
    };
    const machine = machineOf(document);
    machine.signal('Both');
    const { bank, ...want } = recorded('Product').requests[2];
    const ran = machine.run(1);
    expect(ran).toEqual(want);
    expect(ran.signals.map((one) => one.input)).toEqual(['a', 'b']);
    expect(machine.snapshot().bank).toEqual(bank);
  });

  it('sends a signal BY each travel together', () => {
    const document = documentOf('Soroban');
    document.instructions = {
      Push: { by: { earth_2: 2.5, earth_9: 4 }, duration: 1 },
    };
    const machine = machineOf(document);
    machine.signal('Push');
    const { bank, ...want } = recorded('Soroban').requests[2];
    expect(machine.run(1)).toEqual(want);
    expect(machine.snapshot().bank).toEqual(bank);
  });

  it('still refuses, at load, an instruction targeting a state', () => {
    const document = documentOf('Product');
    document.instructions = {
      Both: { targets: { a: 30, count: 1 }, duration: 1 },
    };
    expect(() => machineOf(document)).toThrow(/"count".*declared state/);
  });

  it('is refused by the request path, which moves one input', () => {
    const document = documentOf('Product');
    document.instructions = {
      Both: { targets: { a: 30, b: 30 }, duration: 1 },
    };
    const machine = machineOf(document);
    const before = machine.snapshot().bank;
    const { kind, message } = refusal(() => machine.trigger('Both'));
    expect(kind).toBe('ValueError');
    expect(message).toContain("trigger('Both')");
    expect(message).toContain('a, b');
    expect(machine.snapshot().bank).toEqual(before);
  });
});
