/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A machine at rest: nothing asked of it, nothing on its way, and no motor
// turning a part an event reads. A page runs it in every frame, and such a
// run moves its clock and evaluates nothing. A machine whose events read the
// part of a motor that turns, and one with a signal on its way, go on; and
// the first run after a signal is the run it would have been. On the
// framework's own machines, the corpus's documents.

import { readFileSync } from 'node:fs';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { readMachine } from './document';
import type { MachineDocument } from './document';
import { runtimeOf } from './machine';

const evaluated = vi.hoisted(() => ({ times: 0 }));

vi.mock('./primitives', async (importOriginal) => {
  const real = await importOriginal<typeof import('./primitives')>();
  return {
    ...real,
    evaluateExpression: (...given: Parameters<typeof real.evaluateExpression>) => {
      evaluated.times += 1;
      return real.evaluateExpression(...given);
    },
  };
});

const corpus = JSON.parse(readFileSync(
  new URL('../machine-corpus.json', import.meta.url), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function machineOf(name: string) {
  const { document } = corpus.machines.find((one) => one.name === name)!;
  const own = JSON.parse(JSON.stringify(document));
  return runtimeOf(readMachine(own as MachineDocument, name,
                               bindingTable(own as Manifest, name)));
}

const FRAME = 1 / 64;

/** `machine` run for `count` frames, and how often it evaluated anything. */
function frames(machine: ReturnType<typeof machineOf>, count: number): number {
  const before = evaluated.times;
  for (let at = 0; at < count; at += 1) machine.run(FRAME);
  return evaluated.times - before;
}

beforeEach(() => { evaluated.times = 0; });

/** The corpus's machines whose events read the part of a motor that turns
 * from the moment they are built. */
const ON_THE_TIME = [
  'Joint', 'Regulator', 'ClockAlone', 'Bilinear', 'Cubic', 'Lift',
];

describe('a machine at rest', () => {
  const resting = corpus.machines.map((one) => one.name)
    .filter((name) => !ON_THE_TIME.includes(name));

  it.each(resting)('%s: a frame moves the clock and evaluates nothing', (
    name) => {
    const machine = machineOf(name);
    const { bank } = machine.snapshot();
    expect(frames(machine, 64)).toBe(0);
    expect(machine.snapshot().bank).toEqual({ ...bank, time: bank.time + 1 });
    expect(machine.run(FRAME)).toEqual({
      origin: bank.time + 1, end: bank.time + 1 + FRAME, commits: [],
      stops: [], signals: [],
    });
  });

  it.each(ON_THE_TIME)('%s goes on: its events read a turning part', (
    name) => {
    expect(frames(machineOf(name), 4)).toBeGreaterThan(0);
  });

  it('is one whose motor stops: an event reading its part is looked for '
    + 'while it turns, and no longer', () => {
    const machine = machineOf('FastMotor');
    machine.signal('enabled', { to: 1, duration: 0.25 });
    machine.run(5);
    expect(machine.state().turns).toBe(1);
    expect(frames(machine, 4)).toBeGreaterThan(0);
    machine.signal('enabled', { to: 0, duration: 0.25 });
    machine.run(1);
    const { bank } = machine.snapshot();
    expect(frames(machine, 64)).toBe(0);
    expect(machine.snapshot().bank).toEqual({ ...bank, time: bank.time + 1 });
  });

  it('is one an event stops, and that starts again', () => {
    const machine = machineOf('OneTurnClutch');
    for (const turns of [1, 2]) {
      machine.signal('pedal', { to: 1, duration: 0.25 });
      expect(machine.run(2).commits).toHaveLength(2);
      expect(machine.snapshot().bank._rate0_carried)
        .toBeCloseTo(360 * turns, 9);
      machine.signal('pedal', { to: 0, duration: 0.25 });
      machine.run(1);
      expect(frames(machine, 64)).toBe(0);
    }
  });

  it('fires the events of the time with nothing asked', () => {
    // `floor(2 * time + lever / 40)`, the lever standing at 0.
    const machine = machineOf('Joint');
    const fired = [];
    for (let at = 0; at < 64; at += 1) {
      fired.push(...machine.run(FRAME).commits.map((one) => one.time));
    }
    expect(fired).toEqual([0.5, 1]);
    expect(machine.state().beats).toBe(2);
  });
});

describe('a signal to a machine at rest', () => {
  // A bound that halts it, on a machine that commits.
  const SIGNAL = { to: 500, duration: 0.5 };

  it('makes the first frame the frame it would have been', () => {
    const rested = machineOf('Gate');
    frames(rested, 64);
    const fresh = machineOf('Gate');
    fresh.run(1);
    for (const machine of [rested, fresh]) machine.signal('crank', SIGNAL);
    for (let at = 0; at < 40; at += 1) {
      const before = evaluated.times;
      const one = rested.run(FRAME);
      const between = evaluated.times;
      expect(fresh.run(FRAME)).toEqual(one);
      expect(evaluated.times - between, `frame ${at}`)
        .toBe(between - before);
      if (one.signals.length > 0) {
        expect(between - before, `frame ${at}`).toBeGreaterThan(0);
      }
    }
    expect(rested.snapshot()).toEqual(fresh.snapshot());
  });

  it('keeps the machine going until it ends, and no longer', () => {
    const machine = machineOf('Counter');
    machine.signal('crank', { by: 360, duration: 0.5 });
    const statuses = [];
    for (let at = 0; at < 33; at += 1) {
      statuses.push(machine.run(FRAME).signals.map((one) => one.status));
    }
    expect(statuses.slice(0, 31).every(([status]) => status === 'active'))
      .toBe(true);
    expect(statuses.slice(31)).toEqual([['completed'], []]);
    expect(machine.state()).toMatchObject({ crank: 360, units: 1 });
    expect(frames(machine, 64)).toBe(0);
  });

  it('is listed cancelled by the next run where it is ended', () => {
    const machine = machineOf('Counter');
    machine.signal('crank', { by: 360, duration: 0.5 });
    machine.run(0.25);
    machine.end(['crank']);
    expect(machine.run(FRAME).signals)
      .toEqual([{ input: 'crank', admitted: 180, status: 'cancelled' }]);
    expect(machine.run(FRAME).signals).toEqual([]);
  });
});
