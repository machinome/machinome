/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The conformance corpus of signals and runs. `src/clocked-corpus.json` is
// machinome's `tests/machine-corpus.json`, copied BYTE FOR BYTE: written by
// the framework's `tools/generate_machine_corpus.py` from its own engine,
// so every number in it is one that engine produced and none is
// recomputed a second way. A script is signals sent and runs that let
// time pass, with snapshots, restores and resets between them; a run is
// recorded as everything it returns and the bank after it.
//
// **Agreement is EXACT, bit for bit.** Every event is solved by division
// and two relations are one event exactly when their landings are the
// same float, so a runtime agreeing only within a tolerance would merge
// events the framework keeps apart. The file carries `"tolerance":
// {"float": 0.0}` and this suite reads it; every comparison is `toBe`.
//
// A DISAGREEMENT IS A BUG IN THIS RUNTIME. Not a tolerance to widen, not
// a scenario to skip, not a fixture to edit. The machines this runtime
// cannot replay yet are named in `WAITING`, each with what it waits for,
// and are skipped by that list and by nothing else; the census at the
// foot of this file is read off the replay itself, so nothing else can
// narrow it.

import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { loadClocked } from './document';
import { clockedMachine } from './machine';
import type { ClockedMachine, ClockedSnapshot, Run } from './machine';

interface CorpusSignal {
  name: string;
  to?: number;
  by?: number;
  duration?: number;
}

interface CorpusStep {
  signal?: CorpusSignal;
  run?: number;
  snapshot?: string;
  restore?: string;
  reset?: boolean;
}

interface CorpusCommit {
  relations: string[];
  time: number;
  signals: Record<string, number>;
  targets: Record<string, number>;
}

interface CorpusStop {
  coordinate: string;
  side: string;
  bound: number;
  value: number;
  time: number;
  signals: Record<string, number>;
}

interface CorpusOutcome {
  input: string;
  admitted: number;
  status: string;
}

interface CorpusRecord {
  bank: Record<string, number>;
  origin?: number;
  end?: number;
  commits?: CorpusCommit[];
  stops?: CorpusStop[];
  signals?: CorpusOutcome[];
  refused?: { kind: string; names: string[] };
}

interface CorpusMachine {
  name: string;
  document: Record<string, unknown>;
  script: CorpusStep[];
  requests: CorpusRecord[];
}

interface Corpus {
  generated_by: string;
  corpus: string;
  tolerance: { float: number };
  machines: CorpusMachine[];
}

// Read from the FILE and parsed here, never imported as a module: the
// bundler's JSON import round-trips the file through `JSON.stringify`,
// which would turn a recorded `-0.0` into `0`. A browser reading a real
// document goes through `Response.json()`, which preserves it.
const CORPUS_BYTES = readFileSync(
  new URL('../clocked-corpus.json', import.meta.url));

const fixture = JSON.parse(CORPUS_BYTES.toString('utf8')) as Corpus;

/** The corpus's OWN tolerance, read from the fixture: zero. */
const FLOAT = fixture.tolerance.float;

/** The machines this runtime does not replay yet, each from the step at
 * which it stops and with what it waits for. The next builders empty
 * this; nothing else in this file skips a step. */
const MOTOR = 'the memory a `rate=` relation keeps (`_rate0_...`), which ' +
  'its event levels read and a version 8 document does not declare: ' +
  '`rate=` in the runtime and the `rates` of the document';
const WAITING: Record<string, { from: number; waits: string }> = {
  Regulator: { from: 0, waits: MOTOR },
  Lift: { from: 0, waits: MOTOR },
  ClockAlone: { from: 0, waits: MOTOR },
  Joint: { from: 0, waits: MOTOR },
  Bilinear: { from: 0, waits: MOTOR },
  Cubic: { from: 0, waits: MOTOR },
  SwitchMotor: { from: 0, waits: MOTOR },
  FastMotor: { from: 0, waits: MOTOR },
  ReversibleEngine: { from: 0, waits: MOTOR },
  MarbleCrank: { from: 0, waits: MOTOR },
  BoundedTrain: {
    from: 0,
    waits: 'the held positions two `Play` relations keep (`_play0_held`, ' +
      '`_play1_held`), which a version 8 document does not declare: ' +
      '`Play` in the runtime and the `plays` of the document',
  },
  Teeth: {
    from: 4,
    waits: 'the inputs a part\'s position reads, derived from the pose ' +
      'expressions of the document\'s tree, which the corpus\'s documents ' +
      'do not carry (the generator\'s `DOCUMENT_KEYS` leave out `root`): ' +
      'its zero-duration signal on the crank `crank_dial` is placed from ' +
      'is refused by the framework and cannot be refused from the document',
  },
};

/** The framework names the refusal of a machine it cannot run
 * `MachineError`; this runtime's class is still `ClockedError` until the
 * runtime's names are renamed. The one place the two are read as one. */
function kindOf(recorded: string): string {
  return recorded === 'MachineError' ? 'ClockedError' : recorded;
}

/** Every number nested anywhere inside a recorded step. */
function numbersIn(value: unknown): number {
  if (typeof value === 'boolean') return 0;
  if (typeof value === 'number') return 1;
  if (Array.isArray(value)) {
    return value.reduce((total: number, one) => total + numbersIn(one), 0);
  }
  if (typeof value === 'object' && value !== null) {
    return Object.values(value)
      .reduce((total: number, one) => total + numbersIn(one), 0);
  }
  return 0;
}

/** The steps of a machine this runtime replays. */
function replayed(entry: CorpusMachine): number {
  const waiting = WAITING[entry.name];
  return waiting === undefined ? entry.script.length : waiting.from;
}

/** What the replay below ACTUALLY compared, accumulated by `replayStep`
 * itself, so the claim "every step not waiting is replayed" is derived
 * from the replay rather than asserted beside it. */
const compared = { machines: new Set<string>(), steps: 0, numbers: 0 };

function machineOf(entry: CorpusMachine): ClockedMachine {
  const url = `clocked-corpus.json#${entry.name}`;
  const document = entry.document as unknown as Manifest;
  return clockedMachine(
    loadClocked(document, url, bindingTable(document, url)));
}

function exactly(found: unknown, want: unknown, where: string): void {
  expect(found, where).toBe(want);
}

function sameNumbers(found: Record<string, number>,
                     want: Record<string, number>, where: string): void {
  expect(Object.keys(found).sort(), where).toEqual(Object.keys(want).sort());
  for (const [id, value] of Object.entries(want)) {
    exactly(found[id], value, `${where} ${id}`);
  }
}

function sameRun(found: Run, want: CorpusRecord, where: string): void {
  exactly(found.origin, want.origin, `${where} origin`);
  exactly(found.end, want.end, `${where} end`);
  const commits = want.commits as CorpusCommit[];
  expect(found.commits.length, `${where} commits`).toBe(commits.length);
  found.commits.forEach((commit, index) => {
    const one = commits[index];
    const at = `${where} commit ${index}`;
    expect(commit.relations, `${at} relations`).toEqual(one.relations);
    exactly(commit.time, one.time, `${at} time`);
    sameNumbers(commit.signals, one.signals, `${at} signals`);
    sameNumbers(commit.targets, one.targets, `${at} targets`);
  });
  const stops = want.stops as CorpusStop[];
  expect(found.stops.length, `${where} stops`).toBe(stops.length);
  found.stops.forEach((stop, index) => {
    const one = stops[index];
    const at = `${where} stop ${index}`;
    expect(stop.coordinate, `${at} coordinate`).toBe(one.coordinate);
    expect(stop.side, `${at} side`).toBe(one.side);
    exactly(stop.bound, one.bound, `${at} bound`);
    exactly(stop.value, one.value, `${at} value`);
    exactly(stop.time, one.time, `${at} time`);
    sameNumbers(stop.signals, one.signals, `${at} signals`);
  });
  const outcomes = want.signals as CorpusOutcome[];
  expect(found.signals.length, `${where} signals`).toBe(outcomes.length);
  found.signals.forEach((outcome, index) => {
    const one = outcomes[index];
    const at = `${where} signal ${index}`;
    expect(outcome.input, `${at} input`).toBe(one.input);
    exactly(outcome.admitted, one.admitted, `${at} admitted`);
    expect(outcome.status, `${at} status`).toBe(one.status);
  });
}

function replayStep(machine: ClockedMachine, step: CorpusStep,
                    expected: CorpusRecord,
                    snapshots: Map<string, ClockedSnapshot>,
                    where: string, census = false): void {
  if (census) {
    compared.steps += 1;
    compared.numbers += numbersIn(expected);
  }
  if (step.signal !== undefined || step.run !== undefined) {
    const asked = step.signal !== undefined
      ? (() => {
        const { name, ...words } = step.signal as CorpusSignal;
        machine.signal(name, words);
        return null;
      })
      : (() => machine.run(step.run as number));
    if (expected.refused !== undefined) {
      const before = machine.snapshot().bank;
      let caught: unknown = null;
      try {
        asked();
      } catch (error) {
        caught = error;
      }
      expect(caught, `${where}: expected a refusal`).not.toBeNull();
      const failure = caught as { kind?: string; message?: string };
      expect(failure.kind, `${where} kind`)
        .toBe(kindOf(expected.refused.kind));
      for (const name of expected.refused.names) {
        expect(failure.message, `${where} names ${name}`).toContain(name);
      }
      // A refused signal or run changes NOTHING.
      expect(machine.snapshot().bank, where).toEqual(before);
    } else {
      const answered = asked();
      if (step.run !== undefined) {
        sameRun(answered as Run, expected, where);
      }
    }
  } else if (step.snapshot !== undefined) {
    snapshots.set(step.snapshot, machine.snapshot());
  } else if (step.restore !== undefined) {
    machine.restore(snapshots.get(step.restore) as ClockedSnapshot);
  } else if (step.reset === true) {
    machine.reset();
  } else {
    throw new Error(`${where}: unknown script step`);
  }
  // The whole bank a snapshot carries, as the generator records it.
  sameNumbers(machine.snapshot().bank, expected.bank, `${where} bank`);
}

function replay(entry: CorpusMachine, census = false): void {
  const machine = machineOf(entry);
  const snapshots = new Map<string, ClockedSnapshot>();
  entry.script.slice(0, replayed(entry)).forEach((step, index) => {
    replayStep(machine, step, entry.requests[index], snapshots,
               `${entry.name} step ${index} ${JSON.stringify(step)}`, census);
  });
}

describe('the corpus', () => {
  it('states exactness as a field of its own', () => {
    expect(fixture.tolerance).toEqual({ float: 0 });
    expect(FLOAT).toBe(0);
    expect(fixture.generated_by).toBe('tools/generate_machine_corpus.py');
    expect(fixture.corpus).toBe('tests/machine_project/');
  });

  it('is the producer\'s file, byte for byte', () => {
    expect(CORPUS_BYTES.length).toBe(271374);
    expect(createHash('md5').update(CORPUS_BYTES).digest('hex'))
      .toBe('83683a8257b13dd8c824cc4b1f658297');
  });

  it('carries forty-three machines, version 8 but for one publishing a '
     + 'conditional, each recording every step', () => {
    expect(fixture.machines.length).toBe(43);
    const conditional = fixture.machines
      .filter((entry) => JSON.stringify(entry.document).includes(' ? '))
      .map((entry) => entry.name);
    expect(conditional).toEqual(['Bench']);
    for (const entry of fixture.machines) {
      expect(entry.document.version, entry.name)
        .toBe(conditional.includes(entry.name) ? 15 : 8);
      expect(entry.document.clocked, entry.name).toBeDefined();
      expect(entry.document.states, entry.name).toBeDefined();
      expect(entry.document.program, entry.name).toBeUndefined();
      expect(entry.requests.length, entry.name).toBe(entry.script.length);
    }
  });
});

// ---------------------------------------------------------------------
// The census, derived from the file, so a corpus regenerated wider or
// narrower is loud without anyone running the generator.
// ---------------------------------------------------------------------

describe('the census', () => {
  const steps = fixture.machines.reduce(
    (total, entry) => total + entry.script.length, 0);
  const numbers = fixture.machines.reduce(
    (total, entry) => total + entry.requests.reduce(
      (sum, one) => sum + numbersIn(one), 0), 0);

  it('is 233 steps and 2292 recorded numbers over 43 machines', () => {
    expect(steps).toBe(233);
    expect(numbers).toBe(2292);
  });

  it('names only machines the corpus carries as waiting, each with a '
     + 'step it holds and a reason', () => {
    for (const [name, waiting] of Object.entries(WAITING)) {
      const entry = fixture.machines.find((one) => one.name === name);
      expect(entry, name).toBeDefined();
      expect(waiting.from, name)
        .toBeLessThan((entry as CorpusMachine).script.length);
      expect(waiting.waits.length, name).toBeGreaterThan(0);
    }
  });

  it('keeps out of the list every machine whose documents need no memory',
     () => {
    // A machine whose banks hold an id its document declares nowhere is
    // one whose levels read a motor's or a play's memory; the list names
    // every such machine, and the rest are replayed.
    const remembering = fixture.machines.filter((entry) => {
      const declared = new Set([
        ...Object.keys(entry.document.drivers as object),
        ...Object.keys(entry.document.states as object), 'time']);
      return entry.requests.some((one) => Object.keys(one.bank)
        .some((id) => !declared.has(id)));
    }).map((entry) => entry.name).sort();
    expect(Object.entries(WAITING)
      .filter(([, waiting]) => waiting.from === 0)
      .map(([name]) => name).sort()).toEqual(remembering);
  });
});

// ---------------------------------------------------------------------
// The replay
// ---------------------------------------------------------------------

describe('the viewer reproduces the framework\'s own corpus', () => {
  for (const entry of fixture.machines) {
    if (replayed(entry) === 0) continue;
    it(`replays ${entry.name}`, () => {
      compared.machines.add(entry.name);
      replay(entry, true);
    });
  }
});

describe('the census, closed', () => {
  it('replayed every step and every recorded number not waiting', () => {
    let steps = 0;
    let numbers = 0;
    let machines = 0;
    for (const entry of fixture.machines) {
      const count = replayed(entry);
      if (count > 0) machines += 1;
      steps += count;
      for (const one of entry.requests.slice(0, count)) {
        numbers += numbersIn(one);
      }
    }
    expect(compared.machines.size).toBe(machines);
    expect(compared.steps).toBe(steps);
    expect(compared.numbers).toBe(numbers);
  });
});

describe('the exactness claim, proved rather than declared', () => {
  const doctored = (name: string): CorpusMachine => JSON.parse(JSON.stringify(
    fixture.machines.find((one) => one.name === name))) as CorpusMachine;

  it('rejects a recorded landing moved by ONE representable value', () => {
    const entry = doctored('UlpPair');
    const step = entry.requests.findIndex(
      (one) => (one.commits ?? []).length > 0);
    const commit = (entry.requests[step].commits as CorpusCommit[])[0];
    const value = commit.signals.crank;
    const drifted = value + Math.max(Math.abs(value), Number.MIN_VALUE)
      * Number.EPSILON;
    expect(drifted).not.toBe(value);
    expect(Math.abs(drifted - value)).toBeLessThan(1e-9 * Math.abs(drifted));
    commit.signals.crank = drifted;
    expect(() => replay(entry)).toThrow(/commit 0 signals crank/);
  });

  it('rejects a recorded instant moved by ONE representable value', () => {
    const entry = doctored('Pawl');
    const step = entry.requests.findIndex(
      (one) => (one.stops ?? []).length > 0);
    const stop = (entry.requests[step].stops as CorpusStop[])[0];
    stop.time *= 1 + Number.EPSILON;
    expect(() => replay(entry)).toThrow(/stop 0 time/);
  });
});

// ---------------------------------------------------------------------
// A NAMED signal and the same signal BY HAND: `Calculator` sends `Stroke`
// and runs it, restores the bank it was sent from, and sends the crank
// by 360 over two seconds by hand. An instruction is the signals it
// states and nothing else, so the two recorded runs are the same.
// ---------------------------------------------------------------------

describe('a named signal and the same signal by hand', () => {
  const entry = fixture.machines.find(
    (one) => one.name === 'Calculator') as CorpusMachine;

  it('is what the corpus records', () => {
    expect(entry.script[23]).toEqual({ snapshot: 'd' });
    expect(entry.script[24]).toEqual({ signal: { name: 'Stroke' } });
    expect(entry.script[25]).toEqual({ run: 2.0 });
    expect(entry.script[26]).toEqual({ restore: 'd' });
    expect(entry.script[27]).toEqual(
      { signal: { name: 'crank', by: 360, duration: 2 } });
    const { bank: named, ...pressed } = entry.requests[25];
    const { bank: byHand, ...made } = entry.requests[28];
    expect(pressed).toEqual(made);
    expect(named).toEqual(byHand);
  });

  it('is reproduced by this runtime, both ways', () => {
    const machine = machineOf(entry);
    const snapshots = new Map<string, ClockedSnapshot>();
    entry.script.slice(0, 24).forEach((step, index) => replayStep(
      machine, step, entry.requests[index], snapshots,
      `Calculator step ${index}`));
    machine.signal('Stroke');
    const pressed = machine.run(2);
    const bankPressed = machine.state();
    machine.restore(snapshots.get('d') as ClockedSnapshot);
    machine.signal('crank', { by: 360, duration: 2 });
    const byHand = machine.run(2);
    expect(pressed).toEqual(byHand);
    expect(bankPressed).toEqual(machine.state());
    sameRun(pressed, entry.requests[25], 'pressed');
  });
});
