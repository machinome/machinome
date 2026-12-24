/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A limit that comes to stand exactly where the part is stops nothing: the
// framework's `tests/test_machine_on_the_spot.py`, on the corpus's documents
// of the same machines (`tests/machine_project/on_the_spot.py`). Where the
// choice passes 1 the limit of a wheel at rest comes to stand on the wheel
// and goes on past it. The wheel is at its limit and never beyond it, so
// every signal goes where it is sent; on a page, a control that sets such a
// limit is answered, and the machine's time goes on.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { readMachine } from './document';
import type { MachineDocument } from './document';
import { runtimeOf } from './machine';
import { nextAfter } from './primitives';

const corpus = JSON.parse(readFileSync(
  new URL('../machine-corpus.json', import.meta.url), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

/** A corpus machine, its inputs resting at `rests` and otherwise where the
 * document says. */
function machineOf(name: string, rests: Record<string, number> = {}) {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  const document = JSON.parse(JSON.stringify(found.document));
  for (const [input, rest] of Object.entries(rests)) {
    document.drivers[input].default = rest;
  }
  const url = `machine-corpus.json#${name}`;
  return runtimeOf(readMachine(document as MachineDocument, url,
                               bindingTable(document as Manifest, url)));
}

type Machine = ReturnType<typeof machineOf>;

/** The last number at which there is no limit yet, and the last at which
 * the gate of `Gated` is open. */
const SHORT_OF_ONE = nextAfter(1, 0);
const SHORT_OF_THE_GATE = nextAfter(2.2, 0);

const FRAME = 1 / 60;

/** Numbers from `low` to `high`, the same every time. */
function* drawn(seed: number, low: number, high: number): Generator<number> {
  let state = seed;
  for (;;) {
    state = (state * 48271) % 2147483647;
    yield low + (high - low) * (state / 2147483647);
  }
}

function several(count: number, seed: number, low: number,
                 high: number): number[] {
  const numbers = drawn(seed, low, high);
  return Array.from({ length: count }, () => numbers.next().value as number);
}

function* every(seconds: number): Generator<number> {
  for (;;) yield seconds;
}

/** The machine sent `targets`, each over a second, and run in `frames`
 * until they are over: how each signal ended, and the stops met. */
function sent(machine: Machine, targets: Record<string, number>,
              frames: Generator<number>) {
  machine.reset();
  for (const [input, to] of Object.entries(targets)) {
    machine.signal(input, { to });
  }
  const statuses: Record<string, string> = {};
  let stops = 0;
  for (let time = 0; time < 1;) {
    const frame = frames.next().value as number;
    const ran = machine.run(frame);
    for (const one of ran.signals) statuses[one.input] = one.status;
    stops += ran.stops.length;
    time += frame;
  }
  return { statuses, stops };
}

function expectPassed(machine: Machine, targets: Record<string, number>,
                      frames: Generator<number>): void {
  const { statuses, stops } = sent(machine, targets, frames);
  const where = JSON.stringify(targets);
  for (const [input, to] of Object.entries(targets)) {
    expect(statuses[input], where).toBe('completed');
    expect(machine.state()[input], where).toBe(to);
  }
  expect(stops, where).toBe(0);
}

describe('a limit that comes to stand where the part is', () => {
  it('stops no signal past it', () => {
    const machine = machineOf('OnTheSpot');
    for (const choice of several(300, 7, 1.0001, 3)) {
      expectPassed(machine, { choice }, every(1));
    }
  });

  it('stops no signal back over it', () => {
    for (const rest of [2.7, 1.9, 2.9]) {
      const machine = machineOf('OnTheSpot', { choice: rest });
      for (const choice of several(100, 11, 0, 0.9999)) {
        expectPassed(machine, { choice }, every(1));
      }
    }
  });

  it('stops no signal that starts a rounding short of it', () => {
    let short = 1;
    for (let units = 1; units < 6; units += 1) {
      short = nextAfter(short, 0);
      const machine = machineOf('OnTheSpot', { choice: short });
      for (const choice of several(10, 13, 1.0001, 3)) {
        expectPassed(machine, { choice }, every(1));
      }
    }
  });

  it('stops neither of two signals that move it together', () => {
    const seconds = several(300, 17, 0.1, 2);
    const products = several(300, 19, 1, 40);
    const together = machineOf('LimitedByTwo');
    const product = machineOf('LimitedByProduct');
    several(300, 7, 1.0001, 3).forEach((choice, index) => {
      expectPassed(together, { choice, second: seconds[index] }, every(1));
      expectPassed(product, { choice, second: products[index] }, every(1));
    });
  });

  it('ends in frames as in one run', () => {
    const one = machineOf('OnTheSpot');
    const two = machineOf('LimitedByTwo');
    const seconds = several(60, 17, 0.1, 2);
    several(60, 7, 1.0001, 3).forEach((choice, index) => {
      for (const frames of [() => every(FRAME),
                            () => drawn(index + 1, 0.004, 0.25)]) {
        expectPassed(one, { choice }, frames());
        expectPassed(two, { choice, second: seconds[index] }, frames());
      }
    });
  });

  it('is gone on from by a frame that begins a rounding short of it', () => {
    const machine = machineOf('OnTheSpot');
    machine.signal('choice', { to: 2, duration: 2 });
    machine.run(SHORT_OF_ONE);
    expect(machine.state().choice).toBe(SHORT_OF_ONE);
    let status = 'active';
    while (status === 'active') {
      const ran = machine.run(FRAME);
      expect(ran.stops).toEqual([]);
      status = ran.signals[0].status;
    }
    expect(status).toBe('completed');
    expect(machine.state().choice).toBe(2);
  });

  it('does not hide a stop further on', () => {
    const machine = machineOf('Gated');
    for (const choice of several(300, 23, 2.21, 9)) {
      const { statuses, stops } = sent(machine, { choice }, every(1));
      expect(statuses.choice, String(choice)).toBe('blocked');
      expect(stops).toBe(1);
      expect(machine.state().choice).toBe(SHORT_OF_THE_GATE);
    }
  });
});

describe('a limit that comes to stand near the part', () => {
  const lengths = (index: number) => [
    every(1), every(FRAME), drawn(index + 1, 0.004, 0.25)];

  it('stops the signal short of it where the part is past it', () => {
    for (const past of [0.5, 1e-3, 1e-6]) {
      const machine = machineOf('OnTheSpot', { crank: past });
      several(20, 7, 1.0001, 3).forEach((choice, index) => {
        for (const frames of lengths(index)) {
          const { statuses, stops } = sent(machine, { choice }, frames);
          expect(statuses.choice, String(choice)).toBe('blocked');
          expect(stops).toBe(1);
          expect(machine.state().choice).toBe(SHORT_OF_ONE);
        }
      });
    }
  });

  it('lets the signal through where the part is short of it', () => {
    for (const short of [0.5, 1e-3, 1e-6, 1e-12]) {
      const machine = machineOf('OnTheSpot', { crank: -short });
      several(20, 7, 1.0001, 3).forEach((choice, index) => {
        for (const frames of lengths(index)) {
          expectPassed(machine, { choice }, frames);
        }
      });
    }
  });
});
