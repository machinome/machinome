/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// An event on the edge a run ended on is found by the run that leaves it,
// and an edge touched and not crossed fires nothing: the framework's
// `tests/test_machine_edges.py`, on the documents its machines publish
// (`tests/machine_project/edges.py`). Every level stands on its surface
// where the wheel stands at 0.5 and is rounded, so the value of the wheel
// next to 0.5 still gives the level it gives there. On a page it is a click
// on a thumbwheel, and a click back once it has arrived.

import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { readMachine } from './document';
import type { MachineDocument } from './document';
import { runtimeOf } from './machine';
import { nextAfter } from './primitives';

const FREE = { default: 0, range: null, unit: null, dtype: null, scale: null };

function machineOf(inputs: string[], block: Record<string, unknown>,
                   bindings: { name: string; expression: string }[] = []) {
  const document = {
    format: 'machinome-export',
    version: 17,
    drivers: Object.fromEntries(inputs.map((name) => [name, FREE])),
    states: 'commits' in block ? { left: { ...FREE, dtype: 'int' } } : {},
    instructions: {},
    bindings,
    machine: {
      identity: 'edges', clock: 'time', own: '_own', bounds: [], commits: [],
      limits: { crossing_tolerance: 1e-12, max_crossings: 1000 },
      rates: [], plays: [], ...block,
    },
  };
  return runtimeOf(readMachine(
    document as unknown as MachineDocument, 'edges',
    bindingTable(document as unknown as Manifest, 'edges')));
}

/** A count of each time `ceil` of `level` rises. */
const counting = (inputs: string[], level: string) => () => machineOf(inputs, {
  commits: [{
    sources: [...inputs, 'left'], targets: ['left'],
    at: { primitive: 'ceil', level }, law: ['(left + 1)'],
    shapes: Object.fromEntries(inputs.map((name) => [name, 'affine'])),
    description: `(${inputs.join(', ')}, left) commits left`,
    stated_by: 'Edges',
  }],
});

const departing = counting(['wheel'], '((-wheel) - 0.5)');
const touching = counting(['wheel'], '(wheel - 0.5)');
const sharing = counting(['wheel', 'lever'], '((-(wheel + lever)) - 0.5)');

/** A fan that turns ten degrees a second while the wheel is below 0.5. */
const blowing = () => machineOf(['wheel'], {
  rates: [{
    sources: ['wheel'], coordinate: 'fan.turn', position: null, rate: '_b0',
    memory: {
      carried: '_rate0_carried', since: '_rate0_since', rate: '_rate0_rate',
      branches: ['_rate0_b0'],
    },
    travel: '_b1',
    switches: [{
      primitive: '<', level: '((wheel + 0.5) - 1)', branch: '_rate0_b0',
      shapes: { wheel: 'affine' }, written: '((wheel + 0.5) < 1)',
    }],
    shapes: {}, description: 'wheel drives fan.turn', stated_by: 'Edges',
  }],
}, [
  { name: '_b0', expression: '(10 * _rate0_b0)' },
  {
    name: '_b1',
    expression: '(_rate0_carried + (((time - _rate0_since) '
      + '* (_rate0_rate + _b0)) / 2.0))',
  },
]);

/** How long the machine waits first, and how long the way home takes. */
const CASES = [0, 1, 100].flatMap(
  (waited) => [0.4, 1, 10].map((seconds) => [waited, seconds]));

type Machine = ReturnType<typeof machineOf>;

/** The machine at `waited`, each input of `halves` carried to its own value
 * in a run of 0.2 s that ends there. */
function onTheEdge(built: () => Machine, waited: number,
                   halves: Record<string, number> = { wheel: 0.5 }): Machine {
  const machine = built();
  machine.run(waited);
  for (const [name, to] of Object.entries(halves)) {
    machine.signal(name, { to, duration: 0.2 });
  }
  machine.run(0.2);
  return machine;
}

function home(machine: Machine, seconds: number, ...names: string[]) {
  for (const name of names) machine.signal(name, { to: 0, duration: seconds });
  return machine.run(seconds);
}

describe('an edge a run ended on, left by the next run', () => {
  it.each(CASES)('fires its event, after %d s, home in %d s', (
    waited, seconds) => {
    const machine = onTheEdge(departing, waited);
    expect([machine.state().wheel, machine.state().left]).toEqual([0.5, 0]);
    const { commits } = home(machine, seconds, 'wheel');
    expect(machine.state().left).toBe(1);
    // The first value the level reads past the surface.
    expect(commits.map((commit) => commit.signals)).toEqual(
      [{ wheel: nextAfter(nextAfter(0.5, 0), 0) }]);
    expect(home(machine, seconds, 'wheel').commits).toEqual([]);
  });

  it.each(CASES)('fires it where two inputs leave together, after %d s, '
    + 'home in %d s', (waited, seconds) => {
    const machine = onTheEdge(sharing, waited, { wheel: 0.25, lever: 0.25 });
    expect(machine.state().left).toBe(0);
    expect(home(machine, seconds, 'wheel', 'lever').commits).toHaveLength(1);
    expect(machine.state().left).toBe(1);
  });

  it.each(CASES)('switches a motor there, after %d s, home in %d s', (
    waited, seconds) => {
    const turned = (machine: Machine) => {
      const { bank } = machine.snapshot();
      return bank._rate0_carried
        + (bank.time - bank._rate0_since) * bank._rate0_rate;
    };
    const machine = onTheEdge(blowing, waited);
    const stood = turned(machine);
    home(machine, seconds, 'wheel');
    expect(turned(machine) - stood).toBeCloseTo(10 * seconds, 9);
  });

  it('leaves it to the run that leaves the rounding of the edge', () => {
    const machine = onTheEdge(departing, 0);
    machine.signal('wheel', { to: 0 });
    expect(machine.run(1.2e-16).commits).toEqual([]);
    expect(machine.state().wheel).toBe(nextAfter(0.5, 0));
    expect(machine.run(0.5).commits).toHaveLength(1);
    expect(machine.run(0.5).commits).toEqual([]);
  });
});

describe('an edge touched and not crossed', () => {
  it.each(CASES)('fires nothing, after %d s, home in %d s', (
    waited, seconds) => {
    const machine = onTheEdge(touching, waited);
    expect(home(machine, seconds, 'wheel').commits).toEqual([]);
    expect(machine.state().left).toBe(0);
  });

  it('fires once where the next run crosses it', () => {
    const machine = onTheEdge(touching, 0);
    machine.signal('wheel', { to: 1 });
    expect(machine.run(1).commits).toHaveLength(1);
  });
});
