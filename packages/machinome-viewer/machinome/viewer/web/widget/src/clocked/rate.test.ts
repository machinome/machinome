/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// `rate=` in the runtime: a part a motor moves stands where the closed
// form the document publishes puts it, the memory the motor keeps being
// captured where its rate's course changes (the framework's
// `test_machine_rate.py`, its scenarios replayed).
//
// `rate-fixtures.json` holds, per scenario, the document the framework
// publishes for one of its `tests/machine_project/motors.py` machines, the
// script, and after each step what the framework's engine answered: the
// whole bank a snapshot carries, the run's record or the refusal, and the
// value of each named part. Every number is compared bit for bit.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import { evaluateExpression } from '../run/program';
import type { Manifest, ManifestNode } from '../types';
import { counting } from './counters';
import { loadClocked } from './document';
import type { ClockedDocument, LoadedMachine } from './document';
import { clockedMachine } from './machine';
import type { ClockedMachine, ClockedSnapshot, Run, SignalsAndRuns } from
  './machine';

interface Step {
  signal?: { name: string; to?: number; by?: number; duration?: number };
  run?: number;
  snapshot?: string;
  restore?: string;
}

interface Recorded {
  bank: Record<string, number>;
  parts: Record<string, number>;
  refused?: { kind: string; message: string };
  origin?: number;
  end?: number;
  commits?: Run['commits'];
  stops?: Run['stops'];
  signals?: Run['signals'];
}

interface Scenario {
  document: Record<string, unknown>;
  parts: string[];
  script: Step[];
  steps: Recorded[];
}

const fixtures = JSON.parse(readFileSync(
  new URL('./rate-fixtures.json', import.meta.url), 'utf8')) as {
    scenarios: Record<string, Scenario>;
  };

/** A scenario's machine, its loaded document, and where its named parts
 * stand over a bank: the published placement of each, evaluated. */
function opened(name: string) {
  const scenario = fixtures.scenarios[name];
  const document = scenario.document as unknown as Manifest;
  const url = `rate-fixtures.json#${name}`;
  const loaded: LoadedMachine = loadClocked(
    document as unknown as ClockedDocument, url, bindingTable(document, url));
  const machine = clockedMachine(loaded) as ClockedMachine & SignalsAndRuns;
  const placements = Object.fromEntries(scenario.parts.map((part) => {
    const node = (document.root.children ?? [])
      .find((child: ManifestNode) => child.name === part) as ManifestNode;
    const [operation] = node.operations;
    expect(operation[0], `${name} ${part}`).toBe('r');
    return [part, operation[1] as string];
  }));
  const parts = (bank: Record<string, number>): Record<string, number> =>
    Object.fromEntries(Object.entries(placements).map(([part, expression]) =>
      [part, evaluateExpression(loaded, expression, bank)]));
  return { scenario, loaded, machine, parts };
}

/** `kind` as this runtime names it: the framework's `MachineError` is
 * this runtime's `ClockedError` until the runtime's names are renamed. */
function kindOf(recorded: string): string {
  return recorded === 'MachineError' ? 'ClockedError' : recorded;
}

/** Replay a scenario step by step against what the engine answered. */
function replayed(name: string, until?: number): void {
  const { scenario, loaded, machine, parts } = opened(name);
  const snapshots = new Map<string, ClockedSnapshot>();
  const memory = new Set(loaded.memory);
  scenario.script.slice(0, until).forEach((step, index) => {
    const want = scenario.steps[index];
    const where = `${name} step ${index} ${JSON.stringify(step)}`;
    let caught: unknown = null;
    let ran: Run | null = null;
    try {
      if (step.signal !== undefined) {
        const { name: input, ...words } = step.signal;
        machine.signal(input, words);
      } else if (step.run !== undefined) {
        ran = machine.run(step.run);
      } else if (step.snapshot !== undefined) {
        snapshots.set(step.snapshot, machine.snapshot());
      } else if (step.restore !== undefined) {
        machine.restore(snapshots.get(step.restore) as ClockedSnapshot);
      }
    } catch (error) {
      caught = error;
    }
    if (want.refused !== undefined) {
      expect(caught, `${where} refused`).not.toBeNull();
      expect((caught as { kind?: string }).kind, `${where} kind`)
        .toBe(kindOf(want.refused.kind));
    } else {
      if (caught !== null) throw caught;
      if (ran !== null) {
        expect(ran.origin, `${where} origin`).toBe(want.origin);
        expect(ran.end, `${where} end`).toBe(want.end);
        expect(ran.commits, `${where} commits`).toEqual(want.commits);
        expect(ran.stops, `${where} stops`).toEqual(want.stops);
        expect(ran.signals, `${where} signals`).toEqual(want.signals);
      }
    }
    // The whole bank a snapshot carries, the memory included, bit for bit;
    // what a page reads, the memory left out; each part where the engine
    // put it, by the placement the document publishes.
    const bank = machine.snapshot().bank;
    expect(bank, `${where} bank`).toEqual(want.bank);
    expect(machine.state(), `${where} state`).toEqual(Object.fromEntries(
      Object.entries(want.bank).filter(([id]) => !memory.has(id))));
    expect(parts(bank), `${where} parts`).toEqual(want.parts);
  });
}

describe('a motor\'s part stands where the closed form puts it', () => {
  it('a motor switched on, off and on in zero time', () => {
    replayed('switched');
  });
  it('the engine, its key and throttle switched', () => {
    replayed('engine');
  });
  it('a glide in one run', () => {
    replayed('glide');
  });
  it('a glide split across runs', () => {
    replayed('split');
  });
  it('the key off during a glide', () => {
    replayed('keyoff');
  });
  it('the engine through zero rate', () => {
    replayed('zero');
  });
  it('a position and a rate on one relation, the rate switched while the '
     + 'position glides', () => {
    replayed('marble');
  });
  it('a rate reading its own part through a switch, held and resumed '
     + 'against the wound weight', () => {
    replayed('astrarium');
  });
});

describe('the parts placed from a motor\'s part follow it', () => {
  it('a gear by a ratio and a pendulum by a law of its angle', () => {
    replayed('train');
  });
});

describe('the memory a motor keeps', () => {
  it('is in every snapshot and never in what a page reads as an input',
     () => {
    const { loaded, machine } = opened('memory');
    expect(loaded.memory).toEqual(
      ['_rate0_carried', '_rate0_rate', '_rate0_since']);
    expect(Object.keys(machine.state()).sort())
      .toEqual(['key', 'sparks', 'throttle', 'time', 'turns']);
    expect(Object.keys(machine.snapshot().bank).sort()).toEqual([
      '_rate0_carried', '_rate0_rate', '_rate0_since', 'key', 'sparks',
      'throttle', 'time', 'turns']);
    expect(loaded.order).not.toContain('_rate0_rate');
  });

  it('a snapshot restored puts the part back, and a replay from it '
     + 'arrives where the first did', () => {
    replayed('memory');
  });
});

// ---------------------------------------------------------------------
// What a motor's part cannot carry, refused by name when the signal that
// would cause it is sent, nothing changed (the framework's
// `RefusalTest`). A refusal names the rate relation as written, as the
// document publishes it.
// ---------------------------------------------------------------------

/** The refusal of `name`'s step `index`: its message, the bank standing,
 * and a run of no time listing only the signals already on their way. */
function refusedAt(name: string, index: number): string {
  const { scenario, machine } = opened(name);
  scenario.script.slice(0, index).forEach((step) => {
    const { name: input, ...words } = step.signal as Step['signal'] & {
      name: string };
    machine.signal(input, words);
  });
  const before = machine.snapshot().bank;
  const { name: input, ...words } = scenario.script[index].signal as
    Step['signal'] & { name: string };
  let caught: { kind?: string; message?: string } | null = null;
  try {
    machine.signal(input, words);
  } catch (error) {
    caught = error as { kind?: string; message?: string };
  }
  expect(caught, `${name} refused`).not.toBeNull();
  expect(caught?.kind).toBe('ClockedError');
  expect(machine.snapshot().bank).toEqual(before);
  const listed = machine.run(0).signals.map((one) => one.input).sort();
  expect(listed).toEqual(scenario.script.slice(0, index)
    .map((step) => (step.signal as { name: string }).name).sort());
  return caught?.message ?? '';
}

describe('refused by name when the signal is sent, nothing changed', () => {
  it('a cam over a part whose rate glides; switched in zero time, admitted',
     () => {
    const message = refusedAt('cam', 0);
    expect(message).toContain('crankshaft.turn');
    expect(message).toContain('throttle');
    expect(message).toContain("signal('throttle', ...)");
    expect(message).toContain('curves when they move together');
    replayed('cam');
  });

  it('a rate multiplying two sources gliding together', () => {
    const message = refusedAt('product', 1);
    expect(message).toContain('crankshaft.turn');
    expect(message).toContain('key, throttle');
    expect(message).toContain('multiplies');
    expect(message).toContain("signal('throttle', ...)");
    // The framework's own refusal, word for word: the relation as written.
    expect(message).toBe(fixtures.scenarios.product.steps[1].refused?.message);
    expect(message.startsWith('(key, throttle) drives crankshaft.turn: '))
      .toBe(true);
    replayed('product');
  });

  it('a rate curved in a gliding source; switched in zero time, admitted '
     + 'and exact', () => {
    const message = refusedAt('sine', 0);
    expect(message).toContain('crankshaft.turn');
    expect(message).toContain('sin');
    expect(message).toContain('curves as throttle glides');
    expect(message).toContain("signal('throttle', ...)");
    replayed('sine');
  });

  it('a motor\'s part multiplied by a gliding input', () => {
    const message = refusedAt('cubic', 1);
    expect(message).toContain('crankshaft.turn');
    expect(message).toContain('gain');
    expect(message).toContain('throttle');
    expect(message).toContain("signal('gain', ...)");
    replayed('cubic');
  });
});

// A range on a part a `rate=` relation moves is judged by the engine where
// a run ends and at scheduled instants (ruling 18), and compiled into no
// constraint, so the document publishes none: the page loads such a
// machine, and a run halts nothing and refuses nothing for it.
describe('a range on a motor\'s part is not refused at load', () => {
  const ranged = (JSON.parse(readFileSync(
    new URL('./rate-fixtures.json', import.meta.url), 'utf8')) as {
      ranged: Record<string, { document: Record<string, unknown>;
                               bounds: number }>;
    }).ranged;

  for (const [name, { document, bounds }] of Object.entries(ranged)) {
    it(`loads ${name} and runs its motor past the range`, () => {
      expect(bounds).toBe(0);
      const manifest = document as unknown as Manifest;
      const loaded = loadClocked(document as unknown as ClockedDocument,
                                 name, bindingTable(manifest, name));
      expect(loaded.bounds).toEqual([]);
      const machine = clockedMachine(loaded) as ClockedMachine
        & SignalsAndRuns;
      const ran = machine.run(100);
      expect(ran.stops).toEqual([]);
      expect(ran.end).toBe(100);
    });
  }
});

// ---------------------------------------------------------------------
// Ruling 20: a run is never refused for being long. A rate's switches are
// as many as the time a run covers holds, each counted toward the row of
// its switch with no time passing between; a part against a stop that
// retreats more slowly than it advances, switching at every
// representable instant, still is refused (the framework's
// `LongRunTest` and `RefusalTest`).
// ---------------------------------------------------------------------

describe('a rate\'s switches are never refused for their number', () => {
  it('a rate switching at every turn of its own part, ten seconds in one '
     + 'run, is admitted where the engine stands it', () => {
    const { machine, loaded } = opened('alternating');
    expect(loaded.commits).toEqual([]);
    expect(loaded.captures).toHaveLength(2);
    // The machine's only located relations are its rate's two switches,
    // both examined at every instant one fires and once more where none
    // is left, and none is an event. An even turn takes 360 / 72000
    // seconds and an odd one twice that, so ten seconds hold 1333 switches
    // at a whole turn and 666 at a whole pair, each pair landing with a
    // turn: 1999 switches at 1333 instants.
    const counts = counting(() => { machine.run(10); });
    expect(counts.events).toBe(0);
    expect(counts.relations_examined).toBe(2 * (1333 + 1));
    replayed('alternating');
  });

  it('refuses a part against a stop that retreats more slowly, naming the '
     + 'rate relation and the level, nothing changed', () => {
    const { machine, loaded } = opened('chatter');
    machine.run(20);
    const before = machine.snapshot();
    const state = machine.state();
    machine.signal('wind', { to: 2, duration: 4 });
    let caught: { kind?: string; message?: string } | null = null;
    try {
      machine.run(4);
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught?.kind).toBe('TooManyEvents');
    const message = caught?.message ?? '';
    expect(message).toContain(loaded.rates[0].description);
    // The switch as written, as the framework names it: the framework's
    // own refusal, word for word, but for how the run was asked.
    expect(message).toContain('the rate of (enabled, wind, shaft.turn) '
      + 'drives shaft.turn would switch at ((shaft.turn - wind) < 10) more '
      + 'than');
    expect(message).toBe((fixtures.scenarios.chatter.steps[2].refused
      ?.message ?? '').replace('sim.run(4)', 'machine.run(4)'));
    expect(message).toContain('retreats more slowly');
    expect(message).toContain('no time passing');
    expect(message).not.toContain('shorter runs');
    expect(message).not.toMatch(/split/i);
    expect(machine.snapshot()).toEqual(before);
    expect(machine.state()).toEqual(state);
    replayed('chatter');
  });
});
