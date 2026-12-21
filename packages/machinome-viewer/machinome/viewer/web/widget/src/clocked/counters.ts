/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The work the runtime does, counted while a test holds a counting
// context open, and not at all otherwise (the framework's
// `executor._counting`). Every counter counts work that does not depend
// on the machine the code runs on, so the runtime's cost is pinned by
// exact numbers: requests and runs, events, commits, relations examined
// for an event, calls to a relation's locator, evaluations of an event
// level (two for each solve, which evaluates the level at both ends of a
// stretch), solves, the square roots of a level of degree two, kink cuts,
// bound clips, evaluations of a bound level, and poses.
//
// Private: a test seam, imported by the runtime's own modules to count
// and by no public module. Off, each counted site costs one property read.

export const COUNTERS = [
  'requests', 'events', 'commits', 'relations_examined', 'next_event_calls',
  'level_evaluations', 'solves', 'quadratic_solves', 'kink_cut_calls',
  'bound_clips', 'bound_evaluations', 'poses',
] as const;

export type Counter = typeof COUNTERS[number];

export type Counts = Record<Counter, number>;

/** The counts of the open context, or `null` when none is open. */
export const COUNTING: { counts: Counts | null } = { counts: null };

export function count(key: Counter, n = 1): void {
  (COUNTING.counts as Counts)[key] += n;
}

/** Run `action` with a counting context open and answer what it counted,
 * every counter present from zero. */
export function counting(action: () => unknown): Counts {
  const previous = COUNTING.counts;
  const counts = Object.fromEntries(
    COUNTERS.map((key) => [key, 0])) as Counts;
  COUNTING.counts = counts;
  try {
    action();
  } finally {
    COUNTING.counts = previous;
  }
  return counts;
}
