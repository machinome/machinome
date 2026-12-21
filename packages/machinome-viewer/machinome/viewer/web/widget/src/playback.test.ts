/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// How fast the machine's time runs (OpenSpec change `real-time-playback`;
// `unify-the-simulation-model`, ruling 1): the speed ladder and the
// positive speed, pure and tested here in node.

import { describe, expect, it } from 'vitest';
import { SPEED_LADDER, assertSpeed, ladderFor } from './playback';

describe('ladderFor', () => {
  it('offers the fixed ladder from slow motion to thousands of times', () => {
    expect(SPEED_LADDER).toEqual([0.1, 0.25, 0.5, 1, 2, 5, 10, 60, 360, 3600]);
    expect(ladderFor(1)).toEqual(SPEED_LADDER);
  });

  it('inserts a host-set speed the ladder lacks, in order', () => {
    expect(ladderFor(720)).toEqual(
      [0.1, 0.25, 0.5, 1, 2, 5, 10, 60, 360, 720, 3600]);
    expect(ladderFor(0.05)[0]).toBe(0.05);
  });
});

describe('assertSpeed', () => {
  it('accepts a positive finite multiplier', () => {
    expect(assertSpeed(1)).toBe(1);
    expect(assertSpeed(0.1)).toBe(0.1);
    expect(assertSpeed(3600)).toBe(3600);
  });

  it('refuses anything else, naming the value', () => {
    for (const bad of [0, -5, NaN, Infinity, -Infinity]) {
      expect(() => assertSpeed(bad)).toThrow(String(bad));
    }
  });
});
