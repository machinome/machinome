/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The clock in every bank (the framework's design section 8): every
// machine banks `time`, in seconds from 0.0, whether or not its document
// declares a clock, and a snapshot, a restore and a reset carry it as they
// carry every other bank value.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { loadClocked } from './document';
import type { ClockedDocument } from './document';
import { clockedMachine } from './machine';

const corpus = JSON.parse(readFileSync(
  new URL('../clocked-corpus.json', import.meta.url), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function counter() {
  const found = corpus.machines.find((one) => one.name === 'Counter');
  const document = JSON.parse(JSON.stringify(
    (found as { document: unknown }).document)) as Manifest;
  // `Counter` declares no clock: its document's `clocked.clock` is null.
  expect((document as unknown as ClockedDocument & {
    clocked: { clock: unknown };
  }).clocked.clock).toBeNull();
  const url = 'clocked-corpus.json#Counter';
  return clockedMachine(loadClocked(document as unknown as ClockedDocument,
                                    url, bindingTable(document, url)));
}

describe('the clock in every bank', () => {
  it('banks `time` at 0.0 on a machine whose document declares no clock',
     () => {
    const machine = counter();
    expect(machine.state()).toEqual(
      { crank: 0, tens: 0, units: 0, time: 0 });
    expect(Object.is(machine.state().time, 0)).toBe(true);
    expect(machine.clock()).toBe('time');
    expect(machine.order()).toEqual(['crank', 'tens', 'units', 'time']);
  });

  it('is carried by a snapshot, a restore and a reset', () => {
    const machine = counter();
    const snapshot = machine.snapshot();
    expect(snapshot.bank.time).toBe(0);
    machine.restore({ identity: machine.identity(),
                      bank: { ...snapshot.bank, time: 2.5 } });
    expect(machine.state().time).toBe(2.5);
    expect(machine.snapshot().bank.time).toBe(2.5);
    machine.reset();
    expect(machine.state().time).toBe(0);
  });

  it('is not moved by a request on a driver', () => {
    const machine = counter();
    machine.move('crank', { by: 400 });
    expect(machine.state()).toEqual(
      { crank: 400, tens: 0, units: 1, time: 0 });
  });
});
