/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// How fast the machine's time runs (OpenSpec change `real-time-playback`;
// `unify-the-simulation-model`, ruling 1): a positive multiple of real
// time, by which every frame's wall seconds become the machine's. Pure on
// purpose: decided and tested in node, rendered by `viewer.ts`.

import { refuseSpeedZero } from './refusals';

/** The multipliers the speed control offers: slow motion for a fast
 * mechanism, thousands of times real time for a clock. */
export const SPEED_LADDER: readonly number[] =
  [0.1, 0.25, 0.5, 1, 2, 5, 10, 60, 360, 3600];

/** The ladder with `speed` in it: a host-set value the ladder lacks is
 * still offered, in order, so the control always shows the truth. */
export function ladderFor(speed: number): number[] {
  if (SPEED_LADDER.includes(speed)) {
    return [...SPEED_LADDER];
  }
  return [...SPEED_LADDER, speed].sort((a, b) => a - b);
}

/** A positive finite multiplier, or a loud refusal naming the value. */
export function assertSpeed(speed: number): number {
  refuseSpeedZero(speed);
  if (typeof speed !== 'number' || !Number.isFinite(speed) || speed <= 0) {
    throw new Error(
      `Playback speed must be a positive finite multiplier, not ${speed}`);
  }
  return speed;
}
