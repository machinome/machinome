/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The arithmetic of a run's path (the framework's `executor.py`:
// `_Signal`, `_derived`, `_at_instant`, `_halted`, `_sooner`).
//
// A run's path is piecewise straight in the clock and every input with a
// signal on its way. A point of it is a record of numbers by bank id,
// the clock among them under `CLOCK`; every point on one straight piece
// is derived from the piece's FIRST point, so where an event or a stop
// lands does not depend on how many came before it.

import { CLOCK } from './document';

/** What became of a signal: still on its way, arrived, halted by a stop,
 * or replaced and ended by a restore, a reset or a newer signal. */
export type SignalStatus = 'active' | 'completed' | 'blocked' | 'cancelled';

/** One signal: an input carried straight from where it stood when the
 * signal was sent to its target, over a duration of machine time.
 *
 * Its position at an instant is read from the line it was given and
 * never from the bank, so a signal spanning many runs does not drift by
 * the rounding of each run's ends; from its end instant on it stands
 * exactly at its target. Both instants and both values are the bank's,
 * in seconds and in the input's native units. */
export interface Signal {
  input: string;
  origin: number;
  began: number;
  target: number;
  ends: number;
  /** The input's declared scale, which `admitted` reads travel through. */
  scale: number | null;
  status: SignalStatus;
  /** Where the input stood when the signal stopped being on its way, and
   * `null` while it is. */
  reached: number | null;
  /** Whether a run has listed it on its way: only such a signal,
   * replaced or ended by a restore, is listed `cancelled` by the next
   * run. */
  listed: boolean;
}

export function signalAt(signal: Signal, instant: number): number {
  if (instant >= signal.ends) return signal.target;
  if (instant <= signal.began) return signal.origin;
  return signal.origin + (signal.target - signal.origin) * (
    (instant - signal.began) / (signal.ends - signal.began));
}

/** The travel since the signal was sent, in DESIGN units. */
export function admittedOf(signal: Signal,
                           bank: Record<string, number>): number {
  const stood = signal.reached !== null ? signal.reached : bank[signal.input];
  const travel = stood - signal.origin;
  return signal.scale === null ? travel : travel * signal.scale;
}

export type Point = Record<string, number>;

/** Whether two points of one path are the same point: every name at the
 * same value, as the framework compares two of its dictionaries. */
export function samePoint(a: Point, b: Point): boolean {
  const names = Object.keys(a);
  if (names.length !== Object.keys(b).length) return false;
  for (const name of names) {
    if (!Object.prototype.hasOwnProperty.call(b, name)) return false;
    if (a[name] !== b[name]) return false;
  }
  return true;
}

/** The whole path point at which the moving `name` stands at `landing`,
 * on the straight piece from `point` to `end`: the landed name exactly,
 * every other name -- the clock included -- at the same fraction of the
 * piece, and the piece's end itself where the landing is its end. */
export function derived(point: Point, end: Point, name: string,
                        landing: number): Point {
  if (landing === end[name]) return { ...end };
  const fraction = (landing - point[name]) / (end[name] - point[name]);
  // Short of the end by less than the fraction can say: no other name is
  // carried past its own end, the clock least of all.
  if (fraction === 1) return { ...end, [name]: landing };
  const found: Point = {};
  for (const other of Object.keys(end)) {
    found[other] = other === name ? landing
      : point[other] + (end[other] - point[other]) * fraction;
  }
  return found;
}

/** The whole path point at clock `instant` on the straight piece from
 * `first` to `end`: every name at the fraction of the piece the instant
 * is, and the piece's end itself at its end instant. */
export function atInstant(first: Point, end: Point, instant: number): Point {
  if (instant === end[CLOCK]) return { ...end };
  const start = first[CLOCK];
  const fraction = (instant - start) / (end[CLOCK] - start);
  const found: Point = {};
  for (const name of Object.keys(end)) {
    found[name] = name === CLOCK ? instant
      : first[name] + (end[name] - first[name]) * fraction;
  }
  return found;
}

/** `found`, a path point put at a fraction of its whole piece, with no
 * name outside the way the run still has on it, from `point` to `end`
 * (`_onward`). The fraction rounds: a name an event landed exactly would
 * otherwise stand behind that landing at the next event, and cross the
 * same surface again. */
export function onward(found: Point, point: Point, end: Point): Point {
  const kept: Point = {};
  for (const name of Object.keys(found)) {
    kept[name] = Math.min(
      Math.max(found[name], Math.min(point[name], end[name])),
      Math.max(point[name], end[name]));
  }
  return kept;
}

/** A stop found on a piece, as `halted` reads it: the name it landed in
 * and the whole path point its landing is. */
export interface Landed {
  name: string;
  landed: Point;
}

/** Where every name stands on a piece to `end` halted at `landed`, the
 * point of the earliest of the stops `found` on it, landed in `first`
 * (`_halted`).
 *
 * The fraction of the piece that stop is puts every other name where it is
 * by a rounding, and the piece is halted at one instant. Where the clock
 * stands at the piece's end no time is left for another name to go on, so
 * each stands at its own end, or where the earliest stop landed in the
 * clock puts it; and no input stands past the landing of a stop found for
 * it. */
export function halted(landed: Point, first: string,
                       found: readonly Landed[], end: Point): Point {
  let at = { ...landed };
  if (first !== CLOCK && at[CLOCK] === end[CLOCK]) {
    let others: Point | null = null;
    for (const one of found) {
      if (one.name === CLOCK
          && (others === null || one.landed[CLOCK] < others[CLOCK])) {
        others = one.landed;
      }
    }
    at = { ...(others ?? end), [first]: at[first] };
  }
  for (const { name, landed: own } of found) {
    if (name === CLOCK) continue;
    // The nearer of the two, the one it stands at where they are equal: a
    // zero keeps its sign, as the framework's `min` and `max` keep it.
    const nearer = end[name] > own[name]
      ? own[name] < at[name] : own[name] > at[name];
    if (nearer) at[name] = own[name];
  }
  return at;
}

/** Where a relation next fires on a piece: the name it landed in, its
 * landing there, and the whole path point that is. */
export type Located = [string, number, Point];

/** Whether an event landed in `name` at `landing` comes before the
 * `earliest` found so far on the piece from `point` to `end`: compared in
 * the name where both landed in one, so no rounding of the instant can
 * reorder them, and by instant otherwise. */
export function sooner(name: string, landing: number, landed: Point,
                       earliest: Located, point: Point, end: Point): boolean {
  const [other, otherLanding, otherLanded] = earliest;
  if (name === other) {
    const direction = end[name] - point[name] < 0 ? -1 : 1;
    return direction * (landing - otherLanding) < 0;
  }
  return landed[CLOCK] < otherLanded[CLOCK];
}
