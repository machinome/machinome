/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Stops a rounding would lose (the framework's
// `tests/test_machine_bounds.py`, `ShortOfTheTargetTest`,
// `RisingFromAKinkTest` and `AtOneInstantTest`), on the corpus's documents
// of the same machines.
// The corpus replay holds the runtime to what the framework recorded for
// them; what is here is what that record cannot tell apart, every expected
// value worked out by hand.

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

type Bounded = {
  drivers: Record<string, { default: number }>;
  bindings: { name: string; expression: string }[];
  machine: { bounds: { coordinate: string; value: string;
                       bound: string | number;
                       shapes: Record<string, { level: string }> }[] };
};

/** A corpus machine, its document changed by `edit` before it is read. */
function machineOf(name: string,
                   edit: (document: Bounded) => void = () => undefined) {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  const document = JSON.parse(JSON.stringify(found.document));
  edit(document as Bounded);
  const url = `machine-corpus.json#${name}`;
  return runtimeOf(readMachine(document as MachineDocument, url,
                               bindingTable(document as Manifest, url)));
}

/** Where a lever is sent and the last two numbers short of it, where
 * `PairedLevers` has its bounds. */
const TARGET = 3.9075;
const SHORT = nextAfter(TARGET, 0);
const SHORTER = nextAfter(SHORT, 0);

describe('two bounds on one input, one unit in the last place apart', () => {
  // Both landings are the whole travel as a rounded fraction, and the
  // nearer is the stop whichever is read first.
  for (const [back, front, nearer] of [
    [SHORTER, SHORT, 'back.travel'], [SHORT, SHORTER, 'front.travel'],
  ] as const) {
    it(`stop the signal at the nearer, the bound of ${nearer}`, () => {
      const machine = machineOf('PairedLevers', (document) => {
        const { bounds } = document.machine;
        expect(bounds.map((one) => one.coordinate))
          .toEqual(['back.travel', 'front.travel']);
        bounds[0].bound = back;
        bounds[1].bound = front;
      });
      const rest = machine.state().height;
      for (const landing of [SHORT, SHORTER]) {
        expect((landing - rest) / (TARGET - rest)).toBe(1);
      }
      machine.signal('height', { to: TARGET });
      const ran = machine.run(1);
      expect(ran.stops.map((stop) => [stop.coordinate, stop.bound]))
        .toEqual([[nearer, SHORTER]]);
      expect(ran.signals.map((signal) => signal.status)).toEqual(['blocked']);
      expect(machine.state().height).toBe(SHORTER);
    });
  }
});

/** How far the ring of `Seated` turns either way before its carriage's
 * bound rises, in degrees, and where that bound stands until then, in
 * millimetres. */
const PLAY = 1.95;
const SEAT = 2;

describe('a bound flat at its limit up to a kink', () => {
  for (const target of [nextAfter(PLAY, Infinity), 2.5, 3, 5, 10]) {
    for (const way of [1, -1]) {
      it(`stops a ring sent to ${way * target} where it rises`, () => {
        const machine = machineOf('Seated');
        machine.signal('ring', { to: way * target });
        const ran = machine.run(1);
        expect(ran.signals).toEqual([
          { input: 'ring', admitted: way * PLAY, status: 'blocked' }]);
        expect(ran.stops.map(({ time: _time, ...stop }) => stop)).toEqual([{
          coordinate: 'carriage.travel', side: 'low', bound: SEAT,
          value: SEAT, signals: { ring: way * PLAY },
        }]);
        expect(machine.state().ring).toBe(way * PLAY);
      });
    }
  }

  for (const target of [1, PLAY]) {
    for (const way of [1, -1]) {
      it(`admits the play whole to ${way * target}`, () => {
        const machine = machineOf('Seated');
        machine.signal('ring', { to: way * target });
        const ran = machine.run(1);
        expect(ran.stops).toEqual([]);
        expect(ran.signals.map((signal) => signal.status))
          .toEqual(['completed']);
        expect(machine.state().ring).toBe(way * target);
      });
    }
  }

  it('admits nothing from the end of the play on', () => {
    for (const target of [nextAfter(PLAY, Infinity), 2, 5]) {
      const machine = machineOf('Seated');
      machine.signal('ring', { to: PLAY });
      machine.run(1);
      machine.signal('ring', { to: target });
      const ran = machine.run(1);
      expect(ran.signals).toEqual([
        { input: 'ring', admitted: 0, status: 'blocked' }]);
      expect(ran.stops.map((stop) => stop.time)).toEqual([1]);
      expect(machine.state().ring).toBe(PLAY);
    }
  });
});

describe('a level flat in an input past a kink', () => {
  // `SummedLevers`, its second slide at the ring's travel less what the
  // sleeve still lacks of `kink`: past it the sleeve moves nothing. That
  // slide's bound is a number or two short of the ring's own, and both are
  // met half way. With the ring held at its own bound the second slide is
  // inside its limit only once the sleeve is back at the kink, so the ring
  // comes back a rounding instead and the sleeve stands half way.
  for (const { rests, limits, targets, kink } of [
    { rests: [-2.6, -7.5], targets: [3.5, 6], kink: -4.1,
      limits: [0.44999999999999996, 0.44999999999999984] },
    { rests: [-6.7, -8.8], targets: [3.9, 1.7], kink: -6.2,
      limits: [-1.4000000000000001, -1.4000000000000004] },
  ]) {
    it(`does not carry the sleeve back to ${kink}`, () => {
      const machine = machineOf('SummedLevers', (document) => {
        document.drivers.ring.default = rests[0];
        document.drivers.sleeve.default = rests[1];
        const { bounds } = document.machine;
        expect(document.bindings.map((one) => one.name)).toEqual(['_b0']);
        expect(bounds.map((one) => one.value)).toEqual(['ring', '_b0']);
        document.bindings[0].expression =
          `(ring + min(0.0, (sleeve - ${kink})))`;
        bounds[0].bound = limits[0];
        bounds[1].bound = limits[1];
        bounds[1].shapes.sleeve.level = 'kinked';
      });
      machine.signal('ring', { to: targets[0] });
      machine.signal('sleeve', { to: targets[1] });
      const ran = machine.run(1);
      expect(ran.signals.map((signal) => signal.status))
        .toEqual(['blocked', 'blocked']);
      expect(ran.stops.map((stop) => [stop.coordinate, stop.bound]))
        .toEqual([['two.travel', limits[1]]]);
      const { ring, sleeve } = machine.state();
      expect(ring).toBeLessThanOrEqual(limits[1]);
      expect(limits[1] - ring).toBeLessThan(1e-14);
      expect(Math.abs(sleeve - (rests[1] + targets[1]) / 2))
        .toBeLessThan(1e-14);
    });
  }
});
