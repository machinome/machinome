/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The work the runtime does, counted.
//
// The counters are a private seam of the runtime, off unless a test turns
// them on and imported by no public module. They count work that does not
// depend on the machine the suite runs on -- relations examined, calls to
// the event locator, evaluations of an event level and of a bound level,
// solves, poses -- so the cost of the runtime is pinned by numbers a test
// states exactly, where milliseconds could only be recorded.
//
// `TODAY` is what a fixed script of requests cost the runtime when this
// file was written, taken from the runtime before signals and runs
// existed, and `RECORDS` what the script did. The script is the
// framework's own (`tests/test_machine_cost.py`, `SCRIPT`), over the
// corpus's documents of the same machines.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { COUNTERS, counting } from './counters';
import type { Counter, Counts } from './counters';
import { evaluateExpression } from './primitives';
import { readMachine } from './document';
import { runtimeOf } from './machine';
import type { MachineRuntime, SignalsAndRuns } from './machine';

const corpus = JSON.parse(readFileSync(
  new URL('../machine-corpus.json', import.meta.url), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function machineOf(name: string): MachineRuntime & SignalsAndRuns {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  const document = JSON.parse(JSON.stringify(found.document)) as Manifest;
  const url = `machine-corpus.json#${name}`;
  return runtimeOf(readMachine(document, url,
                                    bindingTable(document, url)));
}

type Step = [string, 'by' | 'to', number];

interface Fixture {
  machine: string;
  /** Bank values the machine starts from instead of its defaults. */
  state: Record<string, number> | null;
  steps: Step[];
}

/** The fixed script: per fixture, the machine, the bank it starts from
 * and the requests made, each an input, `by` or `to`, and a value in
 * design units. Events rising and falling, a kinked level, a surface that
 * reads the state it commits, a register written by two inputs, a
 * request clipped by a ratchet, one stopped at zero travel and one
 * stopped by a plain range. */
const SCRIPT: Record<string, Fixture> = {
  counter: { machine: 'Counter', state: null, steps: [
    ['crank', 'by', 540], ['crank', 'by', 1080], ['crank', 'to', 3],
    ['crank', 'by', 3], ['crank', 'by', 3], ['crank', 'by', 3],
    ['crank', 'by', 720],
  ] },
  kinked: { machine: 'KinkedCounter', state: null, steps: [
    ['crank', 'by', -100], ['crank', 'by', 800],
  ] },
  register: { machine: 'Register', state: null, steps: [
    ['operand', 'to', 7], ['crank', 'by', 360], ['crank', 'by', 720],
    ['ring', 'by', 350], ['ring', 'to', 0], ['crank', 'by', 360],
  ] },
  clearing: { machine: 'Clearer', state: { 'dial.digit': 7 }, steps: [
    ['ring', 'by', 60], ['ring', 'to', 0], ['ring', 'by', 60],
  ] },
  pawl: { machine: 'Pawl', state: null, steps: [
    ['crank', 'by', 720], ['crank', 'by', -10], ['crank', 'by', 3],
    ['crank', 'by', 3], ['crank', 'by', 365],
  ] },
  stroke: { machine: 'Stroke', state: null, steps: [
    ['lift', 'by', 12], ['crank', 'by', 360], ['lift', 'by', -5],
  ] },
};

/** The machine of a fixture, standing where the fixture starts it. */
function started(fixture: Fixture): MachineRuntime & SignalsAndRuns {
  const machine = machineOf(fixture.machine);
  if (fixture.state !== null) {
    machine.restore({
      identity: machine.identity(),
      bank: { ...machine.state(), ...fixture.state },
    });
  }
  return machine;
}

/** One request's record: each event's landing and the targets it wrote,
 * the stops met by coordinate and side, and the drivers and states after
 * it. */
type Recorded = [[number, Record<string, number>][], [string, string][],
                 Record<string, number>];

/** The bank without the clock, which today's requests never move. */
function inputsAndStates(machine: MachineRuntime): Record<string, number> {
  const bank = machine.state();
  delete bank.time;
  return bank;
}

/** What the script cost today, per fixture. */
const TODAY: Record<string, Counts> = {
  counter: {
    requests: 7, events: 6, commits: 6, relations_examined: 13,
    next_event_calls: 13, level_evaluations: 99, solves: 13,
    quadratic_solves: 0, kink_cut_calls: 0, bound_clips: 0,
    bound_evaluations: 0, poses: 7,
  },
  kinked: {
    requests: 2, events: 1, commits: 1, relations_examined: 3,
    next_event_calls: 3, level_evaluations: 22, solves: 4,
    quadratic_solves: 0, kink_cut_calls: 3, bound_clips: 0,
    bound_evaluations: 0, poses: 2,
  },
  register: {
    requests: 6, events: 7, commits: 7, relations_examined: 40,
    next_event_calls: 19, level_evaluations: 140, solves: 19,
    quadratic_solves: 0, kink_cut_calls: 0, bound_clips: 0,
    bound_evaluations: 0, poses: 6,
  },
  clearing: {
    requests: 3, events: 3, commits: 3, relations_examined: 6,
    next_event_calls: 6, level_evaluations: 39, solves: 6,
    quadratic_solves: 0, kink_cut_calls: 0, bound_clips: 0,
    bound_evaluations: 0, poses: 3,
  },
  pawl: {
    requests: 5, events: 3, commits: 3, relations_examined: 6,
    next_event_calls: 6, level_evaluations: 39, solves: 6,
    quadratic_solves: 0, kink_cut_calls: 0, bound_clips: 5,
    bound_evaluations: 10, poses: 5,
  },
  stroke: {
    requests: 3, events: 1, commits: 1, relations_examined: 3,
    next_event_calls: 1, level_evaluations: 9, solves: 1,
    quadratic_solves: 0, kink_cut_calls: 0, bound_clips: 6,
    bound_evaluations: 10, poses: 3,
  },
};

/** What the script did today, per fixture and request. */
const RECORDS: Record<string, Recorded[]> = {
  counter: [
    [[[360, { units: 1, tens: 0 }]],
     [],
     { crank: 540, tens: 0, units: 1 }],
    [[[720, { units: 2, tens: 0 }], [1080, { units: 3, tens: 0 }],
      [1440, { units: 4, tens: 0 }]],
     [],
     { crank: 1620, tens: 0, units: 4 }],
    [[],
     [],
     { crank: 3, tens: 0, units: 4 }],
    [[],
     [],
     { crank: 6, tens: 0, units: 4 }],
    [[],
     [],
     { crank: 9, tens: 0, units: 4 }],
    [[],
     [],
     { crank: 12, tens: 0, units: 4 }],
    [[[360, { units: 5, tens: 0 }], [720, { units: 6, tens: 0 }]],
     [],
     { crank: 732, tens: 0, units: 6 }],
  ],
  kinked: [
    [[],
     [],
     { crank: -100, tens: 0, units: 0 }],
    [[[360, { units: 1, tens: 0 }]],
     [],
     { crank: 700, tens: 0, units: 1 }],
  ],
  register: [
    [[],
     [],
     { crank: 0, operand: 7, ring: 0,
       'w0.digit': 0, 'w1.digit': 0, 'w2.digit': 0 }],
    [[[360, { 'w0.digit': 7, 'w1.digit': 0, 'w2.digit': 0 }]],
     [],
     { crank: 360, operand: 7, ring: 0,
       'w0.digit': 7, 'w1.digit': 0, 'w2.digit': 0 }],
    [[[720, { 'w0.digit': 4, 'w1.digit': 1, 'w2.digit': 0 }],
      [1080, { 'w0.digit': 1, 'w1.digit': 2, 'w2.digit': 0 }]],
     [],
     { crank: 1080, operand: 7, ring: 0,
       'w0.digit': 1, 'w1.digit': 2, 'w2.digit': 0 }],
    [[[14, { 'w0.digit': 0 }], [118, { 'w1.digit': 0 }],
      [210, { 'w2.digit': 0 }]],
     [],
     { crank: 1080, operand: 7, ring: 350,
       'w0.digit': 0, 'w1.digit': 0, 'w2.digit': 0 }],
    [[],
     [],
     { crank: 1080, operand: 7, ring: 0,
       'w0.digit': 0, 'w1.digit': 0, 'w2.digit': 0 }],
    [[[1440, { 'w0.digit': 7, 'w1.digit': 0, 'w2.digit': 0 }]],
     [],
     { crank: 1440, operand: 7, ring: 0,
       'w0.digit': 7, 'w1.digit': 0, 'w2.digit': 0 }],
  ],
  clearing: [
    [[[22, { 'dial.digit': 0 }], [50, { 'dial.digit': 0 }]],
     [],
     { ring: 60, 'dial.digit': 0 }],
    [[],
     [],
     { ring: 0, 'dial.digit': 0 }],
    [[[50, { 'dial.digit': 0 }]],
     [],
     { ring: 60, 'dial.digit': 0 }],
  ],
  pawl: [
    [[[360, { units: 1, tens: 0 }], [720, { units: 2, tens: 0 }]],
     [],
     { crank: 720, tens: 0, units: 2 }],
    [[],
     [['crank_dial.turn', 'low']],
     { crank: 720, tens: 0, units: 2 }],
    [[],
     [],
     { crank: 723, tens: 0, units: 2 }],
    [[],
     [],
     { crank: 726, tens: 0, units: 2 }],
    [[[1080, { units: 3, tens: 0 }]],
     [],
     { crank: 1091, tens: 0, units: 3 }],
  ],
  stroke: [
    [[],
     [['plate.lift', 'high']],
     { crank: 0, lift: 9, tens: 0, units: 0 }],
    [[[360, { units: 1, tens: 0 }]],
     [],
     { crank: 360, lift: 9, tens: 0, units: 1 }],
    [[],
     [],
     { crank: 360, lift: 4, tens: 0, units: 1 }],
  ],
};

describe('the counting seam', () => {
  it('counts every counter, each from zero, while a context is open', () => {
    const machine = machineOf('Counter');
    machine.signal('crank', { by: 540 });
    const counts = counting(() => machine.run(1));
    expect(Object.keys(counts).sort()).toEqual([...COUNTERS].sort());
    expect(counts.requests).toBe(1);
    expect(counts.events).toBe(1);
    expect(counts.poses).toBe(1);
    expect(counts.quadratic_solves).toBe(0);
    expect(counts.bound_evaluations).toBe(0);
    expect(counts.level_evaluations).toBeGreaterThan(0);
  });

  it('counts nothing outside a context', () => {
    const machine = machineOf('Counter');
    const counts = counting(() => undefined);
    machine.signal('crank', { by: 540 });
    machine.run(1);
    expect(new Set(Object.values(counts))).toEqual(new Set([0]));
  });
});

/** The same script as signals of the same travel, each followed by a run
 * of its duration, as `RECORDS` holds it: an event's landing is where the
 * signalled input stood at it. */
function signalled(machine: MachineRuntime & SignalsAndRuns,
                   steps: Step[]): Recorded[] {
  return steps.map(([input, how, value]) => {
    machine.signal(input, { [how]: value });
    const ran = machine.run(1);
    return [
      ran.commits.map((commit) => [commit.signals[input],
                                   { ...commit.targets }]),
      ran.stops.map((stop) => [stop.coordinate, stop.side]),
      inputsAndStates(machine),
    ];
  });
}

/** The counters a run with one signal on its way pins to today's: the
 * work of locating events. `bound_clips` and `bound_evaluations` are
 * bookkeeping a run may do less of, never more. */
const PINNED: Counter[] = [
  'events', 'commits', 'relations_examined', 'next_event_calls',
  'level_evaluations', 'solves', 'quadratic_solves', 'kink_cut_calls',
];

describe('signals and runs cost what today\'s requests cost', () => {
  for (const [name, fixture] of Object.entries(SCRIPT)) {
    it(`find what today's requests found on ${name}`, () => {
      const machine = started(fixture);
      expect(signalled(machine, fixture.steps)).toEqual(RECORDS[name]);
      expect(machine.state().time).toBe(fixture.steps.length);
    });

    it(`count what today's requests counted on ${name}`, () => {
      const machine = started(fixture);
      const counts = counting(() => signalled(machine, fixture.steps));
      const today = TODAY[name];
      expect(Object.fromEntries(PINNED.map((key) => [key, counts[key]])))
        .toEqual(Object.fromEntries(PINNED.map((key) => [key, today[key]])));
      // One pose a run, and one run a request.
      expect(counts.requests).toBe(today.requests);
      expect(counts.poses).toBe(today.poses);
      expect(counts.bound_clips).toBeLessThanOrEqual(today.bound_clips);
      expect(counts.bound_evaluations)
        .toBeLessThanOrEqual(today.bound_evaluations);
    });

    it(`does no work in a run with nothing on its way on ${name}`, () => {
      // Nothing on these machines reads the clock: a run with no signal
      // on its way moves the clock and poses once.
      const machine = started(fixture);
      const counts = counting(() => machine.run(10));
      const nothing = Object.fromEntries(COUNTERS.map((key) => [key, 0]));
      expect(counts).toEqual({ ...nothing, requests: 1, poses: 1 });
    });
  }
});

// ---------------------------------------------------------------------
// A bound with two kinks beside each other, on the corpus's own script of
// `Seated`. The kink cut first is solved on the whole path and the other
// on the shorter stretch the first leaves, a rounding away, so the order
// decides where the bound is read and how often: as often as the
// framework's engine reads it.
// ---------------------------------------------------------------------

describe('two kinks of one bound are cut in the framework\'s order', () => {
  it('and the bound of `Seated` is read as often', () => {
    const machine = machineOf('Seated');
    const counts = counting(() => {
      machine.signal('ring', { to: 5 });
      machine.run(1);
      machine.reset();
      machine.signal('ring', { to: -5 });
      machine.run(1);
    });
    expect(counts.bound_clips).toBe(2);
    expect(counts.bound_evaluations).toBe(14);
  });
});

// ---------------------------------------------------------------------
// A motor nothing reads costs a run nothing but its pose, however fast it
// turns and however the time is cut, and its part stands exactly where
// its rate has carried it (the framework's `test_machine_cost.MotorTest`).
// `rate-fixtures.json`'s `unread` holds `motor_class(6)` and
// `motor_class(6000)` as the framework publishes them, and where its
// engine stands the shaft and the clock after each cut of the time.
// ---------------------------------------------------------------------

const unread = (JSON.parse(readFileSync(
  new URL('./rate-fixtures.json', import.meta.url), 'utf8')) as {
    unread: Record<string, {
      document: Record<string, unknown>;
      cuts: { runs: number; seconds: number; time: number; shaft: number }[];
    }>;
  }).unread;

describe('a motor nothing reads costs a run nothing but its pose', () => {
  for (const [rate, { document, cuts }] of Object.entries(unread)) {
    for (const { runs, seconds, time, shaft } of cuts) {
      it(`at ${rate} degrees a second, ${runs} run(s) of ${seconds} s`, () => {
        const manifest = document as unknown as Manifest;
        const url = `rate-fixtures.json#unread-${rate}`;
        const loaded = readMachine(
          document as never, url, bindingTable(manifest, url));
        let posed: Record<string, number> = {};
        const machine = runtimeOf(loaded, {
          pose: (bank) => { posed = bank; },
        });
        machine.signal('current', { to: 1, duration: 0 });
        machine.run(0);
        const before = machine.snapshot().bank;
        const counts = counting(() => {
          for (let at = 0; at < runs; at += 1) machine.run(seconds);
        });
        // The runs add to the clock and change nothing else the bank holds,
        // the motor's memory included.
        const { time: _then, ...rest } = before;
        const { time: _now, ...after } = machine.snapshot().bank;
        expect(after).toEqual(rest);
        const nothing = Object.fromEntries(COUNTERS.map((key) => [key, 0]));
        expect(counts).toEqual({ ...nothing, requests: runs, poses: runs });
        // The part, by the placement the document publishes, over the bank
        // the last run posed: bit for bit where the engine stands it.
        const placement = (manifest.root.children ?? [])[0].operations[0];
        expect(machine.state().time).toBe(time);
        expect(evaluateExpression(loaded, placement[1] as string, posed))
          .toBe(shaft);
      });
    }
  }
});

// ---------------------------------------------------------------------
// A motor that stands still costs a run nothing but its pose, an event
// that reads its part included: nothing the clock reaches moves, so no
// such event is looked for (the framework's
// `test_machine_cost.StandingMotorTest`).
// ---------------------------------------------------------------------

describe('a motor that stands still costs a run nothing but its pose', () => {
  const nothing = Object.fromEntries(COUNTERS.map((key) => [key, 0]));
  const resting = (machine: MachineRuntime & SignalsAndRuns): Counts =>
    counting(() => { for (let at = 0; at < 10; at += 1) machine.run(1 / 60); });

  it.each(['Flywheel', 'TwoMotors', 'OneTurnClutch', 'FastMotor', 'MarbleCrank',
    'ReversibleEngine'])('%s, whose motors have not turned', (name) => {
    expect(resting(machineOf(name)))
      .toEqual({ ...nothing, requests: 10, poses: 10 });
  });

  it('one an input stops, whose turns an event counted', () => {
    const machine = machineOf('FastMotor');
    machine.signal('enabled', { to: 1, duration: 0.25 });
    machine.run(5);
    expect(resting(machine).level_evaluations).toBeGreaterThan(0);
    machine.signal('enabled', { to: 0, duration: 0.25 });
    machine.run(1);
    expect(resting(machine)).toEqual({ ...nothing, requests: 10, poses: 10 });
  });

  it('one an event of its own part stops', () => {
    const machine = machineOf('OneTurnClutch');
    machine.signal('pedal', { to: 1, duration: 0.25 });
    expect(machine.run(2).commits).toHaveLength(2);
    expect(resting(machine)).toEqual({ ...nothing, requests: 10, poses: 10 });
  });
});
