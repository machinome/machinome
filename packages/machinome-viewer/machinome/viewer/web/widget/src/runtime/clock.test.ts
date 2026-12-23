/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The PER-FRAME ADVANCE, decided in node (OpenSpec `run-the-clock`,
// design §5, task 4). Pure arithmetic and one cap; everything that
// touches a frame, a machine or the DOM is `viewer.ts`'s.

import { describe, expect, it } from 'vitest';
import { clockAdvance, clockCap } from './clock';

describe('the seconds one frame advances the clock by', () => {
  it('is the wall seconds times the speed, at real time', () => {
    expect(clockAdvance(1 / 60, 1)).toBe(1 / 60);
    expect(clockAdvance(0.008, 1)).toBe(0.008);
    // A fractional remainder is NOT carried (design §5): `by` may be any
    // float, so the frame's own elapsed seconds are requested as they
    // are, and ten frames equal one frame of ten times the travel.
    let total = 0;
    for (let at = 0; at < 10; at += 1) total += clockAdvance(0.001, 1);
    expect(total).toBeCloseTo(clockAdvance(0.01, 1), 12);
  });

  it('is the wall seconds times the speed at x3600 too', () => {
    // The ladder's top rung exists for exactly this: a 16 ms frame
    // carrying a minute of machine time.
    expect(clockAdvance(1 / 60, 3600)).toBe(60);
    expect(clockAdvance(0.001, 60)).toBe(0.06);
  });

  it('asks for NOTHING on a zero-length frame', () => {
    expect(clockAdvance(0, 1)).toBe(0);
    expect(clockAdvance(0, 3600)).toBe(0);
    // ... and never for a negative advance, whatever a clock that went
    // backwards between two timestamps reports.
    expect(clockAdvance(-0.5, 1)).toBe(0);
  });

  it('runs each frame of a host drawing four frames a second in full', () => {
    // A slow host is not a stall: a quarter second of wall time is a
    // quarter second of the machine's, so six seconds of signal take six
    // seconds of wall time in twenty-four frames.
    expect(clockAdvance(0.25, 1)).toBe(0.25);
    let total = 0;
    for (let at = 0; at < 24; at += 1) total += clockAdvance(0.25, 1);
    expect(total).toBe(6);
    // Two frames a second still keep the wall's pace.
    expect(clockAdvance(0.5, 1)).toBe(0.5);
  });

  it('CAPS a stall at half a second of wall time at the current speed', () => {
    // In seconds: wall time beyond it is LOST. Losing it is honest where
    // firing a burst is not.
    expect(clockCap(1)).toBe(0.5);
    expect(clockCap(10)).toBe(5);
    expect(clockAdvance(10, 1)).toBe(0.5);
    expect(clockAdvance(10, 10)).toBe(5);
    expect(clockAdvance(10, 3600)).toBe(clockCap(3600));
    expect(clockCap(3600)).toBe(1800);
    // A frame INSIDE the cap is untouched.
    expect(clockAdvance(1 / 60, 3600)).toBe(60);
  });
});
