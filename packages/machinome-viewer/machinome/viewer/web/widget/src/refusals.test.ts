/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Every member the one machine removes throws, naming what was called and
// what to write instead (OpenSpec `unify-the-simulation-model`, the
// proposal's table "What is removed", design Decision 4). The refusals are
// one module's; `machine-handle.test.ts` checks the mounted handle carries
// them.

import { describe, expect, it } from 'vitest';
import { MACHINE_REFUSALS, refuseMountOptions, VIEWER_REFUSALS } from './refusals';
import { assertSpeed } from './playback';

/** The message `action` throws. */
function refusal(action: () => unknown): string {
  try {
    action();
  } catch (error) {
    return (error as Error).message;
  }
  throw new Error('nothing was refused');
}

describe('a removed member of the viewer throws, naming what to write', () => {
  it.each([
    ['run', () => VIEWER_REFUSALS.run(), 'viewer.run()', 'viewer.machine()'],
    ['setDriver', () => VIEWER_REFUSALS.setDriver('crank', 90),
     "viewer.setDriver('crank', 90)", "machine().signal('crank', {to: 90})"],
    ['driver', () => VIEWER_REFUSALS.driver('crank'),
     "viewer.driver('crank')", "machine().state()['crank']"],
    ['onDriverChange', () => VIEWER_REFUSALS.onDriverChange(() => undefined),
     'viewer.onDriverChange(listener)', 'viewer.onMachineChange(listener)'],
    ['setTime', () => VIEWER_REFUSALS.setTime(0.5),
     'viewer.setTime(0.5)', 'machine().run(seconds)'],
    ['trigger', () => VIEWER_REFUSALS.trigger('Add'),
     "viewer.trigger('Add')", "machine().signal('Add')"],
  ] as [string, () => unknown, string, string][])('%s', (_name, call, called, write) => {
    const message = refusal(call);
    expect(message).toContain(called);
    expect(message).toContain(write);
  });

  it('setTime names the export page\'s ?t= for an instant from rest', () => {
    expect(refusal(() => VIEWER_REFUSALS.setTime(0.5))).toContain('?t=');
  });
});

describe('a removed verb of the machine throws, naming what to write', () => {
  it.each([
    ['move', () => MACHINE_REFUSALS.move('crank', { by: 360 }),
     "machine().move('crank', ...)", "machine().signal('crank', {to or by, duration})"],
    ['trigger', () => MACHINE_REFUSALS.trigger('Add'),
     "machine().trigger('Add')", "machine().signal('Add')"],
    ['step', () => MACHINE_REFUSALS.step(), 'machine().step()', 'machine().run(seconds)'],
    ['rate', () => MACHINE_REFUSALS.rate('crank', 6),
     "machine().rate('crank', 6)", 'rate='],
    ['setClockPlaying', () => MACHINE_REFUSALS.setClockPlaying(true),
     'machine().setClockPlaying(true)', 'machine().run()'],
  ] as [string, () => unknown, string, string][])('%s', (_name, call, called, write) => {
    const message = refusal(call);
    expect(message).toContain(called);
    expect(message).toContain(write);
  });

  it('setClockPlaying names stop() beside run()', () => {
    expect(refusal(() => MACHINE_REFUSALS.setClockPlaying(false)))
      .toContain('machine().stop()');
  });

  it('rate names a signal on the input that switches the motor', () => {
    expect(refusal(() => MACHINE_REFUSALS.rate('crank', 6))).toContain('signal');
  });

  it('clockPlaying says nothing replaces it: time runs from the load until stop()', () => {
    const message = refusal(() => MACHINE_REFUSALS.clockPlaying());
    expect(message).toContain('machine().clockPlaying()');
    expect(message).toContain('nothing replaces it');
    expect(message).toContain('machine().stop()');
  });

  it('drawing says the bank at each frame is the motion, and names state()', () => {
    const message = refusal(() => MACHINE_REFUSALS.drawing());
    expect(message).toContain('machine().drawing()');
    expect(message).toContain('the bank at each frame');
    expect(message).toContain('machine().state()');
  });
});

describe('the speed', () => {
  it('refuses zero, naming machine().stop()', () => {
    expect(refusal(() => assertSpeed(0))).toContain('machine().stop()');
  });

  it('accepts a positive speed and refuses a negative or non-finite one by its value', () => {
    expect(assertSpeed(60)).toBe(60);
    expect(refusal(() => assertSpeed(-5))).toContain('-5');
    expect(refusal(() => assertSpeed(Number.NaN))).toContain('NaN');
  });
});

describe('a mount option of the timeline or the stepped run is refused at mount', () => {
  it.each([
    [{ animation: 'external' }, 'animation', 'a machine runs from the moment it is loaded'],
    [{ autoplay: false }, 'autoplay', 'machine().stop()'],
    [{ time: 0.5 }, 'time', 'machine().run(seconds)'],
    [{ run: { dt: 0.01 } }, 'run: {dt}', 'there is no step'],
    [{ run: { record: 600 } }, 'run: {record}', 'machine().run(seconds)'],
    [{ run: { autostart: true } }, 'run: {autostart}', 'a machine runs from the moment it is loaded'],
    [{ run: { nudge: { amount: 5 } } }, 'run: {nudge}', 'nothing replaces it'],
    [{ run: { jog: { rate: 2 } } }, 'run: {jog}', 'nothing replaces it'],
  ] as [Record<string, unknown>, string, string][])('%j', (options, named, write) => {
    const message = refusal(() => refuseMountOptions(options));
    expect(message).toContain(named);
    expect(message).toContain(write);
  });

  it('names ?t= beside machine().run(seconds) for `time`', () => {
    expect(refusal(() => refuseMountOptions({ time: 0.5 }))).toContain('?t=');
  });

  it('keeps speed and every other option', () => {
    expect(() => refuseMountOptions({
      speed: 60, renderMode: 'on-demand', driverControls: 'none',
      partControls: 'none', fov: 40,
    })).not.toThrow();
  });
});
