/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// `Play(low, high)` in the runtime: a follower held where its source last
// changed course stands where the formula the document publishes puts it,
// `max(source - high, min(held, source - low))`, the held memory starting
// where the follower rests and captured wherever a signal on the chain's
// input starts, arrives or is halted (the framework's
// `test_machine_play.py`).
//
// `play-fixtures.json` holds, per scenario, the document the framework
// publishes for one of its `tests/machine_project/plays.py` machines, the
// script, and after each step what the framework's engine answered: the
// whole bank a snapshot carries, the run's record or the refusal, and the
// value of each named part. Every number is compared bit for bit.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import { evaluateExpression } from '../run/program';
import type { Manifest, ManifestNode } from '../types';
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
  reset?: boolean;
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
  new URL('./play-fixtures.json', import.meta.url), 'utf8')) as {
    scenarios: Record<string, Scenario>;
  };

/** A scenario's machine, its loaded document, and where its named parts
 * stand over a bank: the published placement of each, evaluated. */
function opened(name: string) {
  const scenario = fixtures.scenarios[name];
  const document = scenario.document as unknown as Manifest;
  const url = `play-fixtures.json#${name}`;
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
function replayed(name: string): void {
  const { scenario, loaded, machine, parts } = opened(name);
  const snapshots = new Map<string, ClockedSnapshot>();
  const memory = new Set(loaded.memory);
  // Where the machine is built: each follower where it rests.
  expect(machine.snapshot().bank, `${name} at rest`)
    .toEqual(Object.fromEntries(Object.entries(loaded.initial)));
  scenario.script.forEach((step, index) => {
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
      } else if (step.reset === true) {
        machine.reset();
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
    // The whole bank a snapshot carries, the held memory included, bit for
    // bit; what a page reads, the memory left out; each part where the
    // engine put it, by the placement the document publishes.
    const bank = machine.snapshot().bank;
    expect(bank, `${where} bank`).toEqual(want.bank);
    expect(machine.state(), `${where} state`).toEqual(Object.fromEntries(
      Object.entries(want.bank).filter(([id]) => !memory.has(id))));
    expect(parts(bank), `${where} parts`).toEqual(want.parts);
  });
}

describe('a play holds its follower where the engine does', () => {
  it('starts each held memory where its follower rests, not at zero',
     () => {
    const { loaded, machine } = opened('rest');
    expect(loaded.plays.map((play) => play.rest)).toEqual([5, 5, 5]);
    expect(loaded.plays.map((play) => play.origin))
      .toEqual(['dial', 'dial', 'dial']);
    const bank = machine.snapshot().bank;
    for (const play of loaded.plays) expect(bank[play.held]).toBe(5);
    expect(fixtures.scenarios.rest.steps[0].bank).toEqual(bank);
  });

  it('a chain of three plays carried both ways, a snapshot taken in a '
     + 'glide and restored, a reset, and a signal of zero duration on an '
     + 'input a part is placed from refused', () => {
    replayed('rest');
  });

  it('two plays and a counted button, a signal replaced on its way',
     () => {
    replayed('train');
  });

  it('a chain of three plays stands after one run where it stands after '
     + 'the same seconds passed in several', () => {
    const whole = opened('rest').machine;
    const split = opened('rest').machine;
    for (const machine of [whole, split]) {
      machine.signal('dial', { to: 100, duration: 1 });
      machine.run(1);
      machine.signal('dial', { to: -300, duration: 2 });
    }
    whole.run(3);
    for (const seconds of [0.5, 0.25, 1.75, 0.5]) split.run(seconds);
    expect(split.snapshot()).toEqual(whole.snapshot());
  });
});

describe('a stop through a chain of plays halts the signal on its input', () => {
  it('the last wheel stopped either way, the dial halted where it '
     + 'carries the wheel to its stop', () => {
    const { scenario } = opened('stopped');
    expect(scenario.steps[1].stops?.[0]?.coordinate).toBe('wheel1.turn');
    expect(scenario.steps[1].signals?.[0]).toMatchObject(
      { input: 'dial', status: 'blocked' });
    replayed('stopped');
  });

  it('a part turned from the last follower, stopped', () => {
    const { scenario } = opened('pointer');
    expect(scenario.steps[1].stops?.[0]?.coordinate).toBe('pointer.turn');
    replayed('pointer');
  });
});
