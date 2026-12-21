/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The commit, its atomicity and the session, through signals and runs
// (OpenSpec `execute-the-commit`, design §7, §12; `unify-the-simulation-
// model`). What a run finds on every machine of the corpus is the corpus
// replay's (`clocked-corpus.test.ts`).

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { halfToEven } from './commit';
import { loadClocked } from './document';
import type { ClockedDocument, LoadedMachine } from './document';
import { clockedMachine } from './machine';
import type { MachineOptions } from './machine';

const fixture = JSON.parse(readFileSync(
  new URL('../clocked-corpus.json', import.meta.url), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function loaded(document: Record<string, unknown>): LoadedMachine {
  const url = 'machine.json';
  return loadClocked(document as unknown as ClockedDocument, url,
                     bindingTable(document as unknown as Manifest, url));
}

function corpusDocument(name: string): Record<string, unknown> {
  const found = fixture.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  return JSON.parse(JSON.stringify(found.document)) as Record<string, unknown>;
}

function corpusMachine(name: string, options: MachineOptions = {}) {
  return clockedMachine(loaded(corpusDocument(name)), options);
}

const FREE = { default: 0, range: null, unit: null, dtype: null, scale: null };
const COUNT = {
  default: 0, range: null, unit: null, dtype: 'int', scale: null,
};

/** A free input `x` and a state `n` committed at every whole `x`. */
function handMade(law: string, options: MachineOptions = {}) {
  return clockedMachine(loaded({
    format: 'machinome-export',
    version: 17,
    drivers: { x: FREE },
    states: { n: COUNT },
    instructions: {},
    bindings: [],
    machine: {
      identity: 'hand-written',
      clock: 'time',
      own: '_own',
      commits: [{
        sources: ['x', 'n'],
        targets: ['n'],
        at: { primitive: 'floor', level: '(x / 1.0)' },
        law: [law],
        shapes: { x: 'affine' },
        description: '(x, n) commits n',
        stated_by: 'Hand',
      }],
      bounds: [],
      limits: { crossing_tolerance: 1e-12, max_crossings: 1000 },
      rates: [],
      plays: [],
    },
    root: { name: 'root', type: 'AssemblyNode', color: null, operations: [] },
  }), options);
}

describe('halfToEven, the rounding an integer state takes', () => {
  it('is Python\'s `round` and not `Math.round`', () => {
    // Hand-computed from the rule: a half goes to the EVEN neighbour.
    // `Math.round`'s own answers are quoted beside each, and four of the
    // six differ.
    expect(halfToEven(0.5)).toBe(0); // Math.round(0.5) === 1
    expect(halfToEven(1.5)).toBe(2); // Math.round(1.5) === 2
    expect(halfToEven(2.5)).toBe(2); // Math.round(2.5) === 3
    expect(halfToEven(-0.5)).toBe(0); // Math.round(-0.5) === -0
    expect(halfToEven(-1.5)).toBe(-2); // Math.round(-1.5) === -1
    expect(halfToEven(-2.5)).toBe(-2); // Math.round(-2.5) === -2
    expect(halfToEven(3.5)).toBe(4); // Math.round(3.5) === 4
    expect(halfToEven(4.5)).toBe(4); // Math.round(4.5) === 5
  });

  it('returns an INT, which has no negative zero', () => {
    // Python's `round` returns an int and `int` has no signed zero:
    // `round(-0.5)` is `0`. Normalising here is what keeps a banked
    // value comparable under `Object.is`.
    expect(Object.is(halfToEven(-0.5), -0)).toBe(false);
    expect(Object.is(halfToEven(-0.4), -0)).toBe(false);
    expect(Object.is(Math.round(-0.5), -0)).toBe(true);
  });

  it('leaves a value that is not a half alone', () => {
    expect(halfToEven(2.4)).toBe(2);
    expect(halfToEven(2.6)).toBe(3);
    expect(halfToEven(-2.4)).toBe(-2);
    expect(halfToEven(-2.6)).toBe(-3);
  });
});

describe('the commit', () => {
  it('evaluates the published law over the PRE-EVENT bank', () => {
    const machine = handMade('(n + 1)');
    machine.signal('x', { by: 3 });
    // Each event reads the bank as it stood BEFORE it, so the counter
    // walks one at a time rather than reading its own new value.
    expect(machine.run(1).commits.map((one) => one.targets.n))
      .toEqual([1, 2, 3]);
  });

  it('coerces a law whose top node is a COMPARISON to a number', () => {
    const machine = handMade('(n < 1)');
    machine.signal('x', { by: 3 });
    expect(machine.run(1).commits.map((one) => one.targets.n))
      .toEqual([1, 0, 1]);
  });

  it('REFUSES a non-finite commit, and commits nothing', () => {
    const machine = handMade('(1.0 / n)');
    machine.signal('x', { by: 3 });
    const before = machine.snapshot();
    let caught: { kind?: string; message?: string } = {};
    try {
      machine.run(1);
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught.kind).toBe('ClockedError');
    expect(caught.message).toContain('not a value a machine can stand at');
    expect(machine.snapshot()).toEqual(before);
  });
});

describe('a run is atomic', () => {
  it('never poses a refused run: the bank stands exactly as it did', () => {
    // ATOMICITY, proved from the outside: the bank before and after a
    // refusal, id for id -- the pose included, which the `pose` hook
    // observes. `Shut`'s run is refused (the corpus records it).
    const posed: Record<string, number>[] = [];
    const machine = corpusMachine('Shut', {
      pose: (bank) => { posed.push({ ...bank }); },
    });
    machine.signal('crank', { by: 1000 });
    const before = machine.snapshot();
    expect(() => machine.run(1)).toThrow();
    expect(machine.snapshot()).toEqual(before);
    expect(posed).toEqual([]);
  });

  it('poses the bank BEFORE assigning it, so a refused pose stands too', () => {
    const machine = handMade('(n + 1)', {
      pose: () => { throw new Error('the tree refused'); },
    });
    machine.signal('x', { by: 3 });
    const before = machine.snapshot();
    expect(() => machine.run(1)).toThrow('the tree refused');
    expect(machine.snapshot()).toEqual(before);
  });
});

describe('the session', () => {
  it('snapshots, restores and resets the bank', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 3700 });
    machine.run(1);
    const taken = machine.snapshot();
    machine.signal('crank', { by: -800 });
    machine.run(1);
    expect(machine.state().crank).toBe(2900);
    machine.restore(taken);
    expect(machine.state())
      .toEqual({ crank: 3700, units: 0, tens: 1, time: 1 });
    machine.reset();
    expect(machine.state()).toEqual({ crank: 0, units: 0, tens: 0, time: 0 });
  });

  it('refuses a snapshot taken against ANOTHER machine, by identity', () => {
    const counter = corpusMachine('Counter');
    const register = corpusMachine('Register');
    let caught: { kind?: string; message?: string } = {};
    try {
      counter.restore(register.snapshot());
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught.kind).toBe('ValueError');
    expect(caught.message).toContain('A snapshot restores into the machine');
    expect(counter.identity()).not.toBe(register.identity());
  });
});

describe('signals across a snapshot, a restore and a reset', () => {
  const outcomes = (ran: { signals: { input: string; status: string;
                                      admitted: number }[] }) =>
    ran.signals.map((one) => [one.input, one.status, one.admitted]);

  it('takes the bank into a snapshot, and not the signal on its way', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 4 });
    machine.run(1);
    const taken = machine.snapshot();
    expect(Object.keys(taken).sort()).toEqual(['bank', 'identity']);
    expect(taken.bank).toEqual({ crank: 90, units: 0, tens: 0, time: 1 });
  });

  it('ends the signal on its way at a restore, `cancelled` with the travel '
     + 'it had made, and it does not resume', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 4 });
    machine.run(1);
    const taken = machine.snapshot();
    machine.run(1);
    machine.restore(taken);
    expect(outcomes(machine.run(1))).toEqual([['crank', 'cancelled', 180]]);
    expect(machine.state()).toEqual({ crank: 90, units: 0, tens: 0, time: 2 });
    expect(machine.run(5).signals).toEqual([]);
  });

  it('ends it at a reset the same way', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 4 });
    machine.run(1);
    machine.reset();
    expect(outcomes(machine.run(1))).toEqual([['crank', 'cancelled', 90]]);
    expect(machine.state()).toEqual({ crank: 0, units: 0, tens: 0, time: 1 });
  });

  it('leaves the signal on its way where a restore is refused', () => {
    const machine = corpusMachine('Counter');
    machine.signal('crank', { by: 360, duration: 4 });
    machine.run(1);
    expect(() => machine.restore({ identity: 'another', bank: {} }))
      .toThrow(/another/);
    expect(outcomes(machine.run(1))).toEqual([['crank', 'active', 180]]);
  });
});
