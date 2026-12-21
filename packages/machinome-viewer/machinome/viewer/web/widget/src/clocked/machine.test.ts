/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// ONE REQUEST: the commit, the request loop, the session and the
// refusals (OpenSpec `execute-the-commit`, design §7, §9, §11, §12).

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { clip, levelReading, movesWith } from './bounds';
import { halfToEven } from './commit';
import { loadClocked } from './document';
import type { ClockedDocument, LoadedMachine } from './document';
import { clockedMachine } from './machine';
import type { ClockedMachine } from './machine';

const fixture = JSON.parse(readFileSync(
  new URL('./request-corpus.json', import.meta.url), 'utf8')) as {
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

function corpusLoaded(name: string): LoadedMachine {
  return loaded(corpusDocument(name));
}

function corpusMachine(name: string): ClockedMachine {
  return clockedMachine(corpusLoaded(name));
}

const FREE = { default: 0, range: null, unit: null, dtype: null, scale: null };
const COUNT = {
  default: 0, range: null, unit: null, dtype: 'int', scale: null,
};

function handMade(law: string, states: Record<string, unknown> = { n: COUNT },
                  targets: string[] = ['n']): ClockedMachine {
  return clockedMachine(loaded({
    format: 'machinome-export',
    version: 8,
    drivers: { x: FREE },
    states,
    instructions: {},
    bindings: [],
    clocked: {
      identity: 'hand-written',
      clock: null,
      own: '_own',
      commits: [{
        sources: ['x', ...Object.keys(states)],
        targets,
        at: { primitive: 'floor', level: '(x / 1.0)' },
        law: targets.map(() => law),
        shapes: { x: 'affine' },
        description: '(x, n) commits n',
        stated_by: 'Hand',
      }],
      bounds: [],
      limits: { crossing_tolerance: 1e-12, max_crossings: 1000 },
    },
  }));
}

// ---------------------------------------------------------------------
// The COMMIT (design §7)
// ---------------------------------------------------------------------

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
    const request = machine.move('x', { by: 3 });
    // Each event reads the bank as it stood BEFORE it, so the counter
    // walks one at a time rather than reading its own new value.
    expect(request.commits.map((one) => one.targets.n)).toEqual([1, 2, 3]);
  });

  it('rounds an `int` target half to EVEN, once, and scales nothing', () => {
    // `Scaled` declares a state of `scale: 10.0` and a law whose value
    // is the literal 4.0: a commit law READS native values and RETURNS
    // native ones, so nothing is divided by the scale.
    const scaled = corpusMachine('Scaled');
    scaled.move('crank', { by: 400 });
    expect(scaled.state().value).toBe(4);
    // `Calculator`'s `halved` is the corpus's one law that lands an
    // integer state exactly halfway: `((floor(feed/100) * 2) + 1) / 2`
    // is 0.5, 1.5, 2.5 … and half to EVEN walks it 0, 2, 2, 4 where
    // `Math.round` would walk it 1, 2, 3, 4. The corpus's own
    // `move('feed', by=350)` records three commits, 2, 2, 4.
    const calculator = corpusMachine('Calculator');
    const request = calculator.move('feed', { by: 350 });
    expect(request.commits.map((one) => one.targets.halved))
      .toEqual([2, 2, 4]);
  });

  it('coerces a law whose top node is a COMPARISON to a number', () => {
    // `n` starts at 0, so the law reads 1, 1, 1 at the first three
    // events and then 0 once `n` has reached 1 and `x` has passed it --
    // the point being that a BOOLEAN is banked as a number at all.
    const machine = handMade('(n < 1)');
    const request = machine.move('x', { by: 3 });
    expect(request.commits.map((one) => one.targets.n)).toEqual([1, 0, 1]);
  });

  it('REFUSES a non-finite commit, and commits nothing', () => {
    // A document cannot express a raise (ADR-128 §16, and the
    // framework's own follow-up of 2026-09-17): a consumer that computes
    // a non-finite commit value refuses the request rather than banking
    // it.
    const machine = handMade('(1.0 / n)');
    const before = machine.state();
    let caught: { kind?: string; message?: string } = {};
    expect(() => {
      try {
        machine.move('x', { by: 3 });
      } catch (error) {
        caught = error as { kind?: string; message?: string };
        throw error;
      }
    }).toThrow();
    expect(caught.kind).toBe('ClockedError');
    expect(caught.message).toContain('not a value a machine can stand at');
    expect(machine.state()).toEqual(before);
  });
});

// ---------------------------------------------------------------------
// The REQUEST (design §6, §7)
// ---------------------------------------------------------------------

describe('one request', () => {
  it('converts `by` and `to` through the driver\'s scale and dtype, and '
     + 'reports the admitted travel back in DESIGN units', () => {
    // `ScaledStroke`'s `move('lift', by=30)` on a `scale: 0.5` driver
    // travels 60 native units, is clipped at native 9, and reports
    // `admitted: 4.5`.
    const scaled = corpusMachine('ScaledStroke');
    const request = scaled.move('lift', { by: 30 });
    expect(request.admitted).toBe(4.5);
    expect(scaled.state().lift).toBe(9);
    // `Calculator`'s `move('operand', to=4)` on an `int` driver standing
    // at 1 reports `admitted: 3`.
    const calculator = corpusMachine('Calculator');
    expect(calculator.move('operand', { to: 4 }).admitted).toBe(3);
  });

  it('resumes the solve from each landing, so a surface that reads a '
     + 'committed state moves with it', () => {
    // `Counter`'s tens digit is written by a law reading the units digit
    // the SAME event wrote: ten events on one path, and the carry lands
    // where the bank says it does.
    const counter = corpusMachine('Counter');
    const request = counter.move('crank', { by: 3700 });
    expect(request.commits).toHaveLength(10);
    expect(counter.state())
      .toEqual({ crank: 3700, units: 0, tens: 1, time: 0 });
  });

  it('is ONE event where two relations land on the SAME float', () => {
    const same = corpusMachine('SamePair');
    const request = same.move('crank', { by: 400 });
    expect(request.commits).toHaveLength(1);
    expect(request.commits[0].relations).toHaveLength(2);
    // ... and TWO where their landings are one representable value
    // apart, which is what `UlpPair` is built on.
    const ulp = corpusMachine('UlpPair');
    expect(ulp.move('crank', { by: 400 }).commits).toHaveLength(2);
  });

  it('REFUSES two relations writing one state at one landing', () => {
    const machine = corpusMachine('Conflict');
    const before = machine.state();
    let caught: { kind?: string; message?: string } = {};
    try {
      machine.move('crank', { by: 200 });
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught.kind).toBe('ClockedError');
    expect(caught.message).toContain('written by two committing relations');
    expect(machine.state()).toEqual(before);
  });

  it('REFUSES a path crossing more surfaces than the machine admits', () => {
    const machine = corpusMachine('Counter');
    const before = machine.state();
    let caught: { kind?: string } = {};
    try {
      machine.move('crank', { by: 400000 });
    } catch (error) {
      caught = error as { kind?: string };
    }
    expect(caught.kind).toBe('TooManyEvents');
    expect(machine.state()).toEqual(before);
  });

  it('never poses a refused request: the bank stands exactly as it did',
     () => {
    // ATOMICITY, proved from the outside: the bank before and after a
    // refusal, id for id -- the pose included, which the `pose` hook
    // observes.
    const posed: Record<string, number>[] = [];
    const found = fixture.machines.find((one) => one.name === 'Shut');
    const machine = clockedMachine(
      loaded(JSON.parse(JSON.stringify(
        (found as { document: unknown }).document)) as Record<string, unknown>),
      { pose: (bank) => { posed.push({ ...bank }); } });
    const before = machine.state();
    expect(() => machine.move('crank', { by: 1000 })).toThrow();
    expect(machine.state()).toEqual(before);
    expect(posed).toEqual([]);
  });

  it('poses the bank BEFORE assigning it, so a refused pose stands too',
     () => {
    const machine = clockedMachine(loaded({
      format: 'machinome-export',
      version: 8,
      drivers: { x: FREE },
      states: { n: COUNT },
      instructions: {},
      bindings: [],
      clocked: {
        identity: 'hand-written',
        clock: null,
        own: '_own',
        commits: [{
          sources: ['x', 'n'],
          targets: ['n'],
          at: { primitive: 'floor', level: '(x / 1.0)' },
          law: ['(n + 1)'],
          shapes: { x: 'affine' },
          description: '(x, n) commits n',
          stated_by: 'Hand',
        }],
        bounds: [],
        limits: { crossing_tolerance: 1e-12, max_crossings: 1000 },
      },
    }), { pose: () => { throw new Error('the tree refused'); } });
    const before = machine.state();
    expect(() => machine.move('x', { by: 3 })).toThrow('the tree refused');
    expect(machine.state()).toEqual(before);
  });
});

// ---------------------------------------------------------------------
// The SESSION (design §12)
// ---------------------------------------------------------------------

describe('the session', () => {
  it('snapshots, restores and resets the bank', () => {
    const machine = corpusMachine('Counter');
    machine.move('crank', { by: 3700 });
    const taken = machine.snapshot();
    machine.move('crank', { by: -800 });
    expect(machine.state().crank).toBe(2900);
    machine.restore(taken);
    expect(machine.state())
      .toEqual({ crank: 3700, units: 0, tens: 1, time: 0 });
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

// ---------------------------------------------------------------------
// The REFUSALS, and the KINDS the corpus pins them by (design §11)
// ---------------------------------------------------------------------

describe('a request this machine has no meaning for', () => {
  it('refuses an input it does not declare', () => {
    const machine = corpusMachine('Counter');
    let caught: { kind?: string; message?: string } = {};
    try {
      machine.move('handle', { by: 1 });
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught.kind).toBe('ValueError');
    expect(caught.message).toContain('names no declared driver');
  });

  it('refuses a STATE named as an input', () => {
    const machine = corpusMachine('Counter');
    expect(() => machine.move('tens', { by: 1 })).toThrow(/names a State/);
  });

  it('refuses `by` and `to` together, or neither', () => {
    const machine = corpusMachine('Counter');
    expect(() => machine.move('crank', { by: 1, to: 2 }))
      .toThrow(/exactly one of by=/);
    expect(() => machine.move('crank', {})).toThrow(/exactly one of by=/);
  });

  it('refuses a request naming a CLOCK on a machine that declares none '
     + '(ADR-062 F7, deliberately kept)', () => {
    // A machine with `clocked.clock: null` banks its clock as every
    // machine does, and a REQUEST on it meets the ORDINARY
    // undeclared-input refusal -- naming what the machine DOES declare,
    // rather than a clock-specific one.
    const machine = corpusMachine('Counter');
    expect(machine.clock()).toBe('time');
    let caught: { kind?: string; message?: string } = {};
    try {
      machine.move('time', { by: 5 });
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught.kind).toBe('ValueError');
    expect(caught.message).toContain('names no declared driver');
    expect(caught.message).toContain('declared: crank');
    expect(machine.state()).toEqual({ crank: 0, units: 0, tens: 0, time: 0 });
  });

  it('refuses the cadence verbs by name (design §4), and `trigger` is no '
     + 'longer one of them', () => {
       const machine = corpusMachine('Counter');
       expect(() => machine.step()).toThrow(/has no cadence/);
       expect(() => machine.rate('crank', 1)).toThrow(/no cadence for one/);
       // `trigger` left the list (OpenSpec `play-the-instruction`): it
       // now refuses the NAME, listing what this machine declares, and
       // says nothing about a runtime meaning an instruction has not
       // got.
       expect(() => machine.trigger('go')).toThrow(/no declared instruction/);
       expect(() => machine.trigger('go')).not.toThrow(/NO runtime meaning/);
     });

  it('carries the four KINDS the corpus records', () => {
    // The corpus records a refused step as `{kind, names}` and nothing
    // else, so the kind is a FIELD of the error rather than its prose.
    const kinds = new Set<string>();
    for (const [name, act] of [
      ['Counter', (one: ClockedMachine) => one.move('crank', { by: 400000 })],
      ['Conflict', (one: ClockedMachine) => one.move('crank', { by: 200 })],
      ['Shut', (one: ClockedMachine) => one.move('crank', { by: 1000 })],
      ['Regulator', (one: ClockedMachine) => one.move('time', { by: -1 })],
    ] as [string, (one: ClockedMachine) => unknown][]) {
      try {
        act(corpusMachine(name));
      } catch (error) {
        kinds.add((error as { kind: string }).kind);
      }
    }
    expect([...kinds].sort()).toEqual(
      ['ClockedError', 'JointRangeError', 'TooManyEvents', 'ValueError']);
  });
});

// ---------------------------------------------------------------------
// The CLOCK (OpenSpec `run-the-clock`, design §1, §2, §3; machinome
// ADR-127). The clock is the moving input, and everything below is the
// SAME request path a declared driver takes.
// ---------------------------------------------------------------------

/** A `Regulator`-shaped machine whose counted dial carries a declared
 * RANGE the committed count drives past: `count` turns `face.turn` at 36
 * degrees a release, and the dial is bounded at a quarter turn. The
 * framework's own `tests/clocked_project/pendulum.py:Ranged`, hand-written
 * here because the corpus does not carry it (design §3). */
function rangedClock(): ClockedMachine {
  return clockedMachine(loaded({
    format: 'machinome-export',
    version: 8,
    drivers: { engaged: { ...COUNT, default: 1 } },
    states: { count: COUNT },
    instructions: {},
    bindings: [],
    clocked: {
      identity: 'hand-written-ranged',
      clock: 'time',
      own: '_own',
      commits: [{
        sources: ['time', 'engaged', 'count'],
        targets: ['count'],
        at: { primitive: 'floor', level: '((time + 0.5) / 1.0)' },
        law: ['(count + engaged)'],
        shapes: { time: 'affine' },
        description: '(time, engaged, count) commits count',
        stated_by: 'Ranged',
      }],
      bounds: [{
        coordinate: 'face.turn',
        side: 'high',
        unit: 'deg',
        value: '(count * 36.0)',
        bound: 90.0,
        plan: null,
        // The level is CONSTANT in the one declared driver, and the
        // producer compiles a plan for declared drivers ALONE -- which
        // is why no plan here names the clock.
        shapes: { engaged: { level: 'constant', jumps: [] } },
        node: 'Quarter',
        joint: 'turn',
        description: "the high bound of 'face.turn'",
      }],
      limits: { crossing_tolerance: 1e-12, max_crossings: 1000 },
    },
  }));
}

describe('a request that moves the CLOCK', () => {
  it('REFUSES a travel that would run time backwards, by name', () => {
    const machine = corpusMachine('Regulator');
    expect(machine.clock()).toBe('time');
    machine.move('time', { by: 5 });
    const before = machine.state();
    let caught: { kind?: string; message?: string } = {};
    try {
      machine.move('time', { by: -1 });
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught.kind).toBe('ValueError');
    expect(caught.message).toContain('time');
    expect(caught.message).toContain('BACKWARDS');
    // BOTH instants, named: where it stands and where the request ends.
    expect(caught.message).toContain('5');
    expect(caught.message).toContain('4');
    expect(machine.state()).toEqual(before);
  });

  it('REFUSES a `to` behind the banked instant too', () => {
    const machine = corpusMachine('Regulator');
    machine.move('time', { by: 5 });
    expect(() => machine.move('time', { to: 4.5 }))
      .toThrow(/run BACKWARDS/);
    expect(machine.state().time).toBe(5);
  });

  it('takes the EXCLUSIVITY refusal first, because the order is '
     + 'observable', () => {
    // A request stating both `by` and `to` on a BACKWARDS clock must get
    // the exclusivity message, not the reversal one: the producer checks
    // exclusivity before it computes the target, and this mirrors its
    // position rather than re-deriving it.
    const machine = corpusMachine('Regulator');
    machine.move('time', { by: 5 });
    expect(() => machine.move('time', { by: -1, to: 4 }))
      .toThrow(/exactly one of by=/);
  });

  it('ADMITS zero: `by: 0`, `to:` the banked instant, and twice is once',
     () => {
    const machine = corpusMachine('Regulator');
    machine.move('time', { by: 5 });
    const banked = machine.state();
    const zero = machine.move('time', { by: 0 });
    expect(zero.admitted).toBe(0);
    expect(zero.commits).toEqual([]);
    expect(zero.stops).toEqual([]);
    expect(machine.state()).toEqual(banked);
    const landed = machine.move('time', { to: 5 });
    expect(landed.admitted).toBe(0);
    expect(landed.commits).toEqual([]);
    expect(machine.state()).toEqual(banked);
    machine.move('time', { to: 5 });
    expect(machine.state()).toEqual(banked);
  });

  it('replays Regulator: five events on `by: 5`, the first landing one '
     + 'representable value below the ideal instant', () => {
    const machine = corpusMachine('Regulator');
    const request = machine.move('time', { by: 5 });
    expect(request.admitted).toBe(5);
    expect(request.stops).toEqual([]);
    expect(request.commits.map((one) => one.value)).toEqual(
      [0.49999999999999994, 1.5, 2.5, 3.5, 4.5]);
    expect(request.commits.map((one) => one.fraction)).toEqual(
      [0.09999999999999999, 0.3, 0.5, 0.7, 0.9]);
    expect(request.commits.map((one) => one.targets.count))
      .toEqual([1, 2, 3, 4, 5]);
    expect(machine.state()).toEqual({ engaged: 1, count: 5, time: 5 });
    // The session verbs carry the instant like any other value.
    const taken = machine.snapshot();
    expect(taken.bank.time).toBe(5);
    machine.move('time', { by: 0 });
    machine.restore(taken);
    expect(machine.state().time).toBe(5);
    machine.reset();
    expect(machine.state()).toEqual({ engaged: 1, count: 0, time: 0 });
  });

  it('replays ClockAlone: a relation NO DRIVER can move, three events',
     () => {
    const machine = corpusMachine('ClockAlone');
    expect(machine.drivers()).toEqual({});
    const request = machine.move('time', { by: 3 });
    expect(request.admitted).toBe(3);
    expect(request.commits.map((one) => one.value)).toEqual(
      [0.49999999999999994, 1.5, 2.5]);
    expect(machine.state()).toEqual({ count: 3, time: 3 });
  });

  it('NOTHING STOPS A CLOCK: Lift admits its whole travel where its own '
     + 'driver is clipped', () => {
    const document = corpusDocument('Lift');
    const machine = clockedMachine(loaded(document));
    const request = machine.move('time', { by: 4 });
    expect(request.admitted).toBe(4);
    expect(request.stops).toEqual([]);
    expect(request.commits).toHaveLength(4);
    expect(machine.state())
      .toEqual({ count: 4, engaged: 1, lift: 0, time: 4 });
    // The very next step of the same script, on the same machine: an
    // ORDINARY driver request, clipped at the high bound.
    const clipped = machine.move('lift', { by: 12 });
    expect(clipped.admitted).toBe(9);
    expect(clipped.stops).toHaveLength(1);
    expect(clipped.stops[0].coordinate).toBe('plate.lift');
    expect(clipped.stops[0].side).toBe('high');
    expect(clipped.stops[0].fraction).toBe(0.75);
  });

  it('is not a coincidence: no compiled constraint of Lift is even '
     + 'examined for the clock', () => {
    // The PROMISE of design §3, rather than an accident of the fixture:
    // the producer compiles a constraint plan per DECLARED DRIVER, so a
    // clock names no plan, `movesWith` is false for it, and the clip
    // answers `null` without walking a single piece of the path -- while
    // the same two constraints DO move with `lift`.
    const machine = corpusLoaded('Lift');
    const clock = machine.clock as string;
    expect(machine.bounds).toHaveLength(2);
    for (const bound of machine.bounds) {
      expect(bound.plans.has(clock)).toBe(false);
      expect(movesWith(bound, clock)).toBe(false);
      expect(movesWith(bound, 'lift')).toBe(true);
      const reading = levelReading(machine, bound, machine.initial);
      expect(clip(machine, reading, clock, 0, 4)).toBe(null);
    }
  });

  it('still JUDGES the end of a time request: a commit that carries a '
     + 'bounded coordinate out of range refuses the whole request', () => {
    const machine = rangedClock();
    const before = machine.state();
    let caught: { kind?: string; message?: string } = {};
    try {
      machine.move('time', { by: 5 });
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught.kind).toBe('JointRangeError');
    expect(caught.message).toContain('face.turn');
    expect(caught.message).toContain('high bound');
    // Nothing committed, and nothing posed.
    expect(machine.state()).toEqual(before);
    // The same machine, asked for a travel its commits stay inside,
    // makes it: two releases carry the dial to 72 degrees.
    const shorter = machine.move('time', { by: 2 });
    expect(shorter.admitted).toBe(2);
    expect(machine.state().count).toBe(2);
  });
});

// ---------------------------------------------------------------------
// BOTH ENDS of the path (OpenSpec `play-the-instruction`, design §2)
// ---------------------------------------------------------------------

describe('a request reports both ends of the path it travelled', () => {
  it('takes them VERBATIM from the bank, before and after', () => {
    const machine = handMade('(n + 1)');
    const first = machine.move('x', { by: 3 });
    expect(first.origin).toBe(0);
    expect(first.end).toBe(3);
    // And from a NON-ZERO start: the second request begins where the
    // first left the bank.
    const before = machine.state().x;
    const second = machine.move('x', { by: 2 });
    expect(second.origin).toBe(before);
    expect(second.origin).toBe(3);
    expect(second.end).toBe(5);
    expect(second.end).toBe(machine.state().x);
  });

  it('puts every event\'s value on the segment the two ends span', () => {
    const machine = corpusMachine('Pawl');
    const request = machine.move('crank', { by: 1100 });
    expect(request.origin).toBe(0);
    expect(request.end).toBe(1100);
    for (const commit of request.commits) {
      expect(commit.value).toBeGreaterThanOrEqual(request.origin);
      expect(commit.value).toBeLessThanOrEqual(request.end);
    }
  });

  it('reports the STOP\'s landing as its second end, not the value '
     + 'asked for', () => {
       const machine = corpusMachine('Pawl');
       machine.move('crank', { by: 1100 });
       const clipped = machine.move('crank', { by: -30 });
       expect(clipped.origin).toBe(1100);
       // Asked for 1070; the ratchet gave it 1098.
       expect(clipped.end).toBe(1098);
       expect(clipped.end).toBe(machine.state().crank);
       expect(clipped.admitted).toBe(-2);
     });

  it('reports the two ends EQUAL for a request admitted at zero travel',
     () => {
       const machine = corpusMachine('Standing');
       const held = machine.move('feed', { by: -1 });
       expect(held.admitted).toBe(0);
       expect(held.origin).toBe(0);
       expect(held.end).toBe(0);
     });

  it('reports NATIVE units, which a scaled driver tells from `admitted`',
     () => {
       // `ScaledStroke`'s lift is published at scale 0.5: a request of 30
       // design units is 60 native, clipped at the plate's high bound of
       // 9 native. `admitted` is 4.5 DESIGN and `end` is 9 NATIVE -- the
       // producer's own asymmetry, and the reason a caller cannot
       // reconstruct an end from `origin + admitted`.
       const machine = corpusMachine('ScaledStroke');
       const request = machine.move('lift', { by: 30 });
       expect(request.admitted).toBe(4.5);
       expect(request.origin).toBe(0);
       expect(request.end).toBe(9);
       expect(request.end).toBe(machine.state().lift);
     });

  it('reports a `to` request over an INTEGER driver at its converted '
     + 'native value', () => {
       const machine = corpusMachine('Register');
       const request = machine.move('operand', { to: -1 });
       expect(request.to).toBe(-1);
       expect(request.origin).toBe(1);
       expect(request.end).toBe(-1);
       expect(Number.isInteger(request.end)).toBe(true);
     });
});

// ---------------------------------------------------------------------
// `trigger` EXECUTES (OpenSpec `play-the-instruction`, design §1)
// ---------------------------------------------------------------------

describe('a declared instruction is ONE request and nothing else', () => {
  it('makes the request its `by` states, field for field', () => {
    // `Calculator` declares `'Stroke': by crank 360 over 2 s`.
    const pressed = corpusMachine('Calculator');
    const byHand = corpusMachine('Calculator');
    const triggered = pressed.trigger('Stroke');
    const moved = byHand.move('crank', { by: 360 });
    expect(triggered.input).toBe('crank');
    expect(triggered.by).toBe(360);
    expect(triggered.to).toBe(null);
    expect(triggered).toEqual(moved);
    expect(pressed.state()).toEqual(byHand.state());
  });

  it('makes the request its `targets` states, field for field', () => {
    // `'Set four': targets operand 4 over 0.5 s`.
    const pressed = corpusMachine('Calculator');
    const byHand = corpusMachine('Calculator');
    const triggered = pressed.trigger('Set four');
    const moved = byHand.move('operand', { to: 4 });
    expect(triggered.input).toBe('operand');
    expect(triggered.to).toBe(4);
    expect(triggered.by).toBe(null);
    expect(triggered.origin).toBe(1);
    expect(triggered.end).toBe(4);
    expect(triggered).toEqual(moved);
    expect(pressed.state()).toEqual(byHand.state());
  });

  it('does not read the declared DURATION: a request is a path', () => {
    // `'Stroke'` declares 2 seconds and `'Set four'` declares 0.5; what
    // each MAKES is the same request a hand-written `move` makes, and
    // the duration reaches the request nowhere.
    const machine = corpusMachine('Calculator');
    const request = machine.trigger('Stroke');
    expect(Object.keys(request).sort()).toEqual(
      ['admitted', 'by', 'commits', 'end', 'input', 'origin', 'stops', 'to']);
  });

  it('poses its transition ONCE, through the same hook a `move` poses on',
     () => {
       const banks: Record<string, number>[] = [];
       const machine = clockedMachine(corpusLoaded('Calculator'),
                                      { pose: (next) => banks.push(next) });
       machine.trigger('Stroke');
       expect(banks).toHaveLength(1);
       expect(banks[0].crank).toBe(360);
     });

  it('refuses a name the document does not declare, listing the ones it '
     + 'does, and the bank stands', () => {
       const machine = corpusMachine('Calculator');
       const before = machine.state();
       let caught: { kind?: string; message?: string } = {};
       try {
         machine.trigger('Turn crank');
       } catch (error) {
         caught = error as { kind?: string; message?: string };
       }
       expect(caught.kind).toBe('ValueError');
       expect(caught.message).toContain('Turn crank');
       expect(caught.message).toContain('Set four');
       expect(caught.message).toContain('Stroke');
       expect(machine.state()).toEqual(before);
     });

  it('refuses by name on a machine that declares NO instruction', () => {
    const machine = corpusMachine('Counter');
    let caught: { message?: string } = {};
    try {
      machine.trigger('Stroke');
    } catch (error) {
      caught = error as { message?: string };
    }
    expect(caught.message).toContain('Stroke');
    expect(caught.message).toContain('none');
  });

  it('leaves the CADENCE refusals exactly where they were', () => {
    const machine = corpusMachine('Calculator');
    expect(() => machine.step()).toThrow(/no cadence/);
    expect(() => machine.rate('crank', 1)).toThrow(/continuing/);
  });
});

// ---------------------------------------------------------------------
// A snapshot carries the bank and not the signals; restore and reset end
// every signal on its way `cancelled` (the framework's design section 8).
// ---------------------------------------------------------------------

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
