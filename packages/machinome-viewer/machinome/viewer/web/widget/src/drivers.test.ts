/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The declared tables of the mounted document (ADR-056 stage 3b), as the
// handle's `drivers()` and `instructions()` answer them, and the one
// conversion of a design-unit target into native units. The values are the
// machine's bank: no store here holds, sets or ramps one.

import { describe, expect, it } from 'vitest';
import { DriverStore, toNative } from './drivers';
import { ManifestDriver, ManifestInstruction } from './types';

const TABLE: Record<string, ManifestDriver> = {
  'x_axis.motor': {
    default: 8000, range: [0, 8000], unit: 'ustep', dtype: 'int',
    scale: 0.0125,
  },
  'y_axis.motor': {
    default: 2000, range: [0, 8000], unit: 'ustep', dtype: 'int',
    scale: 0.0125,
  },
  spin: { default: 0, range: null, unit: 'deg', dtype: null, scale: null },
};

const INSTRUCTIONS: Record<string, ManifestInstruction> = {
  'x_axis.Home': { targets: { 'x_axis.motor': 0.0 }, duration: 2.0 },
  Turn: { by: { spin: 90 }, duration: 1.0 },
};

const store = () => new DriverStore(TABLE, INSTRUCTIONS);

describe('DriverStore tables', () => {
  it('publishes the declared drivers and instructions verbatim, as copies', () => {
    const drivers = store();
    expect(drivers.drivers()).toEqual(TABLE);
    expect(drivers.instructions()).toEqual(INSTRUCTIONS);
    drivers.drivers()['x_axis.motor'].default = 1;
    expect(drivers.drivers()['x_axis.motor'].default).toBe(8000);
  });

  it('adopts a republished document\'s tables', () => {
    const drivers = store();
    drivers.reconcile({ spin: TABLE.spin }, {});
    expect(Object.keys(drivers.drivers())).toEqual(['spin']);
    expect(drivers.instructions()).toEqual({});
  });

  it('poses with the declared defaults, nested by qualified id', () => {
    expect(store().scope()).toEqual({
      x_axis: { motor: 8000 }, y_axis: { motor: 2000 }, spin: 0,
    });
  });
});

describe('toNative', () => {
  const int = TABLE['x_axis.motor'];

  it('divides a design-unit target by the declared scale', () => {
    expect(toNative(100.0, int)).toBe(8000);
    expect(toNative(0.0, int)).toBe(0);
  });

  it('rounds an integer driver to the nearest native unit', () => {
    expect(toNative(0.01, int)).toBe(1);       // 0.8 usteps
    expect(toNative(-0.01, int)).toBe(-1);
  });

  it('rounds a half native unit to even, as Python does', () => {
    // Python: round(0.00625/0.0125) == 0, and round(0.01875/0.0125) == 1
    // because that quotient is 1.4999999999999998 rather than 1.5 --
    // matching the producer means matching its arithmetic, not an
    // idealized decimal.
    expect(toNative(0.00625, int)).toBe(0);
    expect(toNative(0.01875, int)).toBe(1);

    const whole = { ...int, scale: null };
    expect(toNative(1.5, whole)).toBe(2);
    expect(toNative(2.5, whole)).toBe(2);
    expect(toNative(-1.5, whole)).toBe(-2);
    expect(toNative(-0.5, whole)).toBe(0);
  });

  it('leaves a scaleless float driver alone', () => {
    expect(toNative(90, TABLE.spin)).toBe(90);
    expect(toNative(12.5, TABLE.spin)).toBe(12.5);
  });
});

