/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// One long run and the same time in pieces, where an event on the way
// moves a part, or the limit it runs to: the framework's
// `tests/test_machine_long_run.py`, on the documents its two machines
// publish (`tests/machine_project/winder.py`), with the same figures. A
// page that opens at an instant makes one run to it.

import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { counting } from './counters';
import { readMachine } from './document';
import type { MachineDocument } from './document';
import { runtimeOf } from './machine';
import type { Run, SignalWords } from './machine';

const driver = (unit: string | null) => ({
  default: 0, range: null, unit, dtype: null, scale: null,
});
const count = { ...driver(null), dtype: 'int' };
const LIMITS = { crossing_tolerance: 1e-12, max_crossings: 1000 };

/** A weight wound 10 mm up a thread of 42.5 mm in each turn of a crank,
 * the turns made a state. */
const side = (name: string, bound: number) => ({
  coordinate: 'weight.travel', side: name, unit: 'mm', value: '_b1', bound,
  plan: null, shapes: { crank: { level: 'kinked', jumps: [] } },
  node: 'Slide', joint: 'travel',
  description: `the ${name} bound of 'weight.travel'`,
});
const WINDER = {
  format: 'machinome-export',
  version: 17,
  drivers: { crank: driver('deg') },
  states: { turns: count },
  instructions: {},
  bindings: [
    { name: '_b0', expression: '(crank / 360)' },
    {
      name: '_b1',
      expression: '((10.0 * turns) + (10.0 * min(max((_b0 - turns), 0), 1)))',
    },
  ],
  machine: {
    identity: 'winder', clock: 'time', own: '_own', limits: LIMITS,
    commits: [{
      sources: ['crank', 'turns'], targets: ['turns'],
      at: { primitive: 'floor', level: '_b0' }, law: ['(turns + 1)'],
      shapes: { crank: 'affine' },
      description: '(crank, turns) commits turns', stated_by: 'Winder',
    }],
    bounds: [side('low', 0), side('high', 42.5)],
    rates: [],
    plays: [],
  },
};

/** A crank that closes and opens a slide's limit at every ninety degrees,
 * 3 mm for 10, and a fan that turns at the slide's own feed. */
const SHUTTER = {
  format: 'machinome-export',
  version: 17,
  drivers: { crank: driver('deg'), feed: driver('mm') },
  states: { shut: count },
  instructions: {},
  bindings: [{
    name: '_b0',
    expression: '(_rate0_carried + (((time - _rate0_since) '
      + '* (_rate0_rate + feed)) / 2.0))',
  }],
  machine: {
    identity: 'shutter', clock: 'time', own: '_own', limits: LIMITS,
    commits: [{
      sources: ['crank', 'shut'], targets: ['shut'],
      at: { primitive: 'floor', level: '(crank / 90)' }, law: ['(1 - shut)'],
      shapes: { crank: 'affine' },
      description: '(crank, shut) commits shut', stated_by: 'Shutter',
    }],
    bounds: [{
      coordinate: 'slide.travel', side: 'high', unit: 'mm', value: 'feed',
      bound: '(10.0 - (7.0 * shut))', plan: null,
      shapes: { feed: { level: 'affine', jumps: [] } },
      node: 'Slide', joint: 'travel',
      description: "the high bound of 'slide.travel'",
    }],
    rates: [{
      sources: ['feed'], coordinate: 'fan.turn', position: null, rate: 'feed',
      memory: {
        carried: '_rate0_carried', since: '_rate0_since', rate: '_rate0_rate',
        branches: [],
      },
      travel: '_b0', switches: [], shapes: { feed: 'affine' },
      description: 'feed drives fan.turn', stated_by: 'Shutter',
    }],
    plays: [],
  },
};

function machineOf(document: unknown) {
  const own = JSON.parse(JSON.stringify(document));
  return runtimeOf(readMachine(own as MachineDocument, 'long-run',
                               bindingTable(own as Manifest, 'long-run')));
}

/** What `seconds` in `parts` equal runs did, as one run of them says it:
 * the events, the stops, the last status of each signal and where the
 * machine stands. */
function went(document: unknown, seconds: number, parts: number,
              signals: Record<string, SignalWords>) {
  const machine = machineOf(document);
  for (const [name, words] of Object.entries(signals)) {
    machine.signal(name, words);
  }
  const runs: Run[] = [];
  for (let at = 0; at < parts; at += 1) runs.push(machine.run(seconds / parts));
  return {
    state: machine.state(),
    commits: runs.flatMap((run) => run.commits),
    stops: runs.flatMap((run) => run.stops),
    signals: Object.fromEntries(runs.flatMap((run) => run.signals.map(
      ({ input, status, admitted }) => [input, [status, admitted]]))),
  };
}

const TURNS = { crank: { by: 2880, duration: 8 } };
const CLOSING = { crank: { by: 90, duration: 0.25 }, feed: { to: 8 } };

describe('one long run and the same time in pieces', () => {
  it('halts a signal at a stop an event on the way brings the part to', () => {
    const whole = went(WINDER, 8, 1, TURNS);
    expect(whole.state).toEqual({ crank: 1530, turns: 4, time: 8 });
    expect(whole.signals).toEqual({ crank: ['blocked', 1530] });
    expect(whole.commits.map(({ time, targets }) => [time, targets.turns]))
      .toEqual([[1, 1], [2, 2], [3, 3], [4, 4]]);
    expect(whole.stops).toEqual([{
      coordinate: 'weight.travel', side: 'high', bound: 42.5, value: 42.5,
      time: 4.25, signals: { crank: 1530 },
    }]);
    for (const parts of [2, 4, 8, 16, 32]) {
      expect(went(WINDER, 8, parts, TURNS), `${parts} runs`).toEqual(whole);
    }
  });

  it('halts a signal at a limit an event on the way closes', () => {
    const whole = went(SHUTTER, 1, 1, CLOSING);
    expect(whole.signals).toEqual({
      crank: ['completed', 90], feed: ['blocked', 3],
    });
    expect(whole.stops).toEqual([{
      coordinate: 'slide.travel', side: 'high', bound: 3, value: 3,
      time: 0.375, signals: { feed: 3 },
    }]);
    for (const parts of [2, 4, 8, 16]) {
      expect(went(SHUTTER, 1, parts, CLOSING), `${parts} runs`)
        .toEqual(whole);
    }
  });

  it('does not carry a part through a limit that opens again', () => {
    const signals = { crank: { by: 360 }, feed: { to: 8 } };
    const whole = went(SHUTTER, 1, 1, signals);
    expect(whole.signals).toEqual({
      crank: ['completed', 360], feed: ['blocked', 3],
    });
    expect(whole.stops.map((stop) => stop.time)).toEqual([0.375]);
    for (const parts of [2, 4, 8, 16]) {
      expect(went(SHUTTER, 1, parts, signals), `${parts} runs`)
        .toEqual(whole);
    }
  });

  it('lets a part by a limit that opened again before it came', () => {
    // Closed from a quarter of a second to half of one, and the slide comes
    // to 3 mm at three quarters.
    const signals = {
      crank: { by: 180, duration: 0.5 }, feed: { to: 4 },
    };
    const whole = went(SHUTTER, 1, 1, signals);
    expect(whole.signals).toEqual({
      crank: ['completed', 180], feed: ['completed', 4],
    });
    expect(whole.stops).toEqual([]);
    for (const parts of [2, 4, 8, 16]) {
      expect(went(SHUTTER, 1, parts, signals), `${parts} runs`)
        .toEqual(whole);
    }
  });

  it('turns a part a halted signal drives as in pieces', () => {
    // A degree a second for each millimetre of the feed: 0.5625 while the
    // feed rises to 3 mm, 1.875 after.
    for (const parts of [1, 2, 4, 8]) {
      const machine = machineOf(SHUTTER);
      machine.signal('crank', CLOSING.crank);
      machine.signal('feed', CLOSING.feed);
      for (let at = 0; at < parts; at += 1) machine.run(1 / parts);
      const { bank } = machine.snapshot();
      expect(bank._rate0_carried
        + (bank.time - bank._rate0_since) * bank._rate0_rate, `${parts} runs`)
        .toBeCloseTo(2.4375, 12);
    }
  });

  it('reads again only the stops that read what an event changed', () => {
    // Two sides of one range, clipped where the run starts and at each of
    // the four turns that end in it; the last finds the stop.
    const machine = machineOf(WINDER);
    machine.signal('crank', TURNS.crank);
    const counts = counting(() => { machine.run(8); });
    expect([counts.events, counts.bound_clips]).toEqual([4, 10]);
  });
});
