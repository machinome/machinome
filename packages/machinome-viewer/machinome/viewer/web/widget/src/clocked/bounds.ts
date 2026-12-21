/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A declared STOP, and where it clips a request
// (`simulation/clocked.py`'s `Bounded`, `_Level` and `Stop`; OpenSpec
// `execute-the-commit`, design §8; machinome ADR-126).
//
//     high side:   g(t) = value(t) - bound(t)
//     low  side:   g(t) = bound(t) - value(t)
//
// `value` is the published CHAIN; `bound` is the declared bound with its
// OWN coordinate taken at the value the request STARTED from and each
// read taken ALONG THE PATH through its own chain. A request admits the
// largest fraction at which `g` does not exceed `max(0, g(0))`.
//
// An event lands BEYOND its surface because the path has reached it; a
// stop lands SHORT of it because that is where the machine still is --
// ONE walk, two directions.

import {
  along, branchOf, copySign, deduplicated, farSideOf, kinkBreaks, merged,
  noLevel,
} from '../run/jumps';
import {
  evaluateExpression, kinkLevel, LandingInvariantError,
} from '../run/program';
import type { ProgramJump } from '../run/program';
import { COUNTING, count } from './counters';
import { coefficientsOf, firstExceeding } from './degree';
import { CLOCK, TooManyEvents } from './document';
import type { LoadedBound, LoadedMachine } from './document';
import { alongTo } from './events';
import { atInstant } from './path';
import type { Point } from './path';
import type { KinkLevel, PathShape } from '../expressions';
import type { ProgramPlan } from '../run/program';

/** ONE bound met on a request path (`Stop`): what stopped, which side of
 * its range, what that bound evaluated to at the landing, what the
 * coordinate is worth there, where the input landed, and the fraction of
 * the REQUESTED travel that was. */
export interface ClockedStop {
  coordinate: string;
  side: 'low' | 'high';
  bound: number;
  value: number;
  input: number;
  fraction: number;
}

/** One compiled constraint as ONE request reads it (`_Level`): the
 * values its level stands at when the request begins, and the threshold
 * those values give it. BOTH are read ONCE, at the request's start. */
export interface LevelReading {
  bound: LoadedBound;
  values: Record<string, number>;
  threshold: number;
}

/** The values this level reads, with the OWN coordinate taken at the
 * value the request STARTS from (`Bounded.standing`), and the threshold
 * `h = max(0, g(0))` (`Bounded.threshold`).
 *
 * The ordinary bound where the machine stands legally, and where it
 * stands where it does NOT: a machine outside a bound may move as long
 * as it does not go FURTHER out, and it may return -- nothing is ever
 * clamped and nothing is silently repaired. */
export function levelReading(machine: LoadedMachine,
                             bound: LoadedBound,
                             bank: Record<string, number>): LevelReading {
  const values: Record<string, number> = {};
  for (const name of bound.names) values[name] = bank[name];
  const chainValues: Record<string, number> = {};
  for (const name of bound.chainNames) chainValues[name] = bank[name];
  values[machine.own] = evaluateExpression(machine, bound.chain, chainValues);
  return {
    bound,
    values,
    threshold: Math.max(0, evaluateExpression(machine, bound.level, values)),
  };
}

function held(reading: LevelReading, inputId: string,
              value: number): Record<string, number> {
  const values = { ...reading.values };
  values[inputId] = value;
  return values;
}

/** The LEVEL with the input at one value (`Bounded.at`). */
export function levelAt(machine: LoadedMachine, reading: LevelReading,
                        inputId: string, value: number): number {
  return evaluateExpression(machine, reading.bound.level,
                            held(reading, inputId, value));
}

/** The declared BOUND with the input at one value (`Bounded.bound_at`). */
export function boundAt(machine: LoadedMachine, reading: LevelReading,
                        inputId: string, value: number): number {
  return evaluateExpression(machine, reading.bound.bound,
                            held(reading, inputId, value));
}

/** The bounded COORDINATE with the input at one value
 * (`Bounded.value_at`). */
export function valueAt(machine: LoadedMachine, reading: LevelReading,
                        inputId: string, value: number): number {
  return evaluateExpression(machine, reading.bound.chain,
                            held(reading, inputId, value));
}

/** Whether this constraint's level can move when `inputId` does
 * (`Bounded.moves_with`). A level no driver moves is not examined for
 * it, and costs nothing. */
export function movesWith(bound: LoadedBound, inputId: string): boolean {
  return bound.plans.has(inputId);
}

function tooManyStops(bound: LoadedBound, inputId: string, delta: number,
                      count: number | null,
                      maxCrossings: number): TooManyEvents {
  return new TooManyEvents(
    `the request move('${inputId}', by=${delta}) would cross ` +
    `${count === null ? 'more than' : count} surfaces of ` +
    `${bound.description}, and ${maxCrossings} is the most one constraint ` +
    'is admitted on one request. The request committed nothing: the bank ' +
    'and the tree stand as they were. Split it into shorter requests.');
}

/** A signal of zero duration carrying an input across more surfaces of
 * a constraint's level than one level is admitted to cross at one
 * instant (`_too_many_stops`). */
export function tooManyStopsAtOnce(bound: LoadedBound, inputId: string,
                                   delta: number, found: number | null,
                                   maxCrossings: number): TooManyEvents {
  return new TooManyEvents(
    `a signal of zero duration moving '${inputId}' by ${delta} would cross ` +
    `${found === null ? 'more than' : found} surfaces of ` +
    `${bound.description} at one instant, and ${maxCrossings} is the most ` +
    'one level is admitted to cross at one instant. Give the signal a ' +
    'duration. The run committed nothing: the bank and the tree stand as ' +
    'they were.');
}

function unstopped(bound: LoadedBound,
                   inputId: string): LandingInvariantError {
  return new LandingInvariantError(
    `${bound.description}: the level was crossed on this request and no ` +
    `value of '${inputId}' within reach of the crossing's own arithmetic ` +
    'reads the satisfied side, so the stop placed the input nowhere. That ' +
    'is a broken invariant of the clocked solver. The request committed ' +
    'nothing.');
}

/** The skeleton with this piece's branches substituted
 * (`JumpPlan._substituted`). */
function substituted(machine: LoadedMachine, skeleton: string,
                     walk: Record<string, number>,
                     steps: Record<string, number>, t: number,
                     branches: Record<string, number>): number {
  const values = along(walk, steps, t);
  for (const name in branches) {
    if (Object.prototype.hasOwnProperty.call(branches, name)) {
      values[name] = branches[name];
    }
  }
  return evaluateExpression(machine, skeleton, values);
}

/** Where the level first exceeds `threshold` on ONE piece of the
 * partition, as a fraction of the whole path, or `null`
 * (`Bounded._crossed`).
 *
 * A piece whose LEFT end already exceeds it is one the level STEPPED
 * across at the cut behind it: the stop is at the end of the last piece
 * on which the level was satisfied, which is the landing rule with no
 * special case. */
function crossedOn(machine: LoadedMachine, reading: LevelReading,
                   inputId: string, walk: Record<string, number>,
                   steps: Record<string, number>,
                   branches: Record<string, number>, left: number,
                   right: number, threshold: number): number | null {
  const plan = reading.bound.plans.get(inputId);
  if (plan === undefined) return null;
  const { skeleton } = plan.plan;
  let edges = [left, right];
  if (plan.kinks !== null && plan.kinks.length > 0) {
    const at = (t: number): Record<string, number> => {
      const values = along(walk, steps, t);
      for (const name in branches) {
        if (Object.prototype.hasOwnProperty.call(branches, name)) {
          values[name] = branches[name];
        }
      }
      return values;
    };
    edges = [left, ...kinkBreaks(
      plan.kinks, (kink, t) => kinkLevel(machine, kink, at(t)), left, right,
      machine.limits.crossingTolerance), right];
  }
  for (let at = 0; at < edges.length - 1; at += 1) {
    const low = edges[at];
    const high = edges[at + 1];
    if (COUNTING.counts !== null) count('bound_evaluations', 2);
    const below = substituted(machine, skeleton, walk, steps, low, branches);
    const above = substituted(machine, skeleton, walk, steps, high, branches);
    if (below > threshold) return low;
    if (above <= threshold) continue;
    if (above === below) return high;
    return low + (high - low) * (threshold - below) / (above - below);
  }
  return null;
}

/** A partition of a constraint's path that crosses more surfaces of one
 * jump than it is admitted to: how many, where it is known. */
class CrossedTooOften extends Error {
  constructor(readonly found: number) { super('crossed too often'); }
}

/** One jump's level at one point (`JumpPlan._level`): a level that is not
 * a finite number gives no surface to locate, and refuses. */
function jumpLevel(machine: LoadedMachine, jump: ProgramJump,
                   values: Record<string, number>,
                   bound: LoadedBound): number {
  const level = evaluateExpression(machine, jump.level, values);
  if (!Number.isFinite(level)) {
    throw noLevel(jump.primitive, bound.description, bound.coordinate,
                  Number.isNaN(level)
                    ? 'a level quantity that is not a number' : undefined);
  }
  return level;
}

/** Every jump's branch at one point of the path, in postorder, so a node
 * nested inside another's argument is determined first
 * (`JumpPlan._branches`). `at(t)` gives the values the plan reads at
 * `t`. */
function branchesOf(machine: LoadedMachine, plan: ProgramPlan,
                    at: (t: number) => Record<string, number>, t: number,
                    count: number,
                    bound: LoadedBound): Record<string, number> {
  const values = at(t);
  const found: Record<string, number> = {};
  for (const jump of plan.jumps.slice(0, count)) {
    const branch = branchOf(jump.primitive,
                            jumpLevel(machine, jump, values, bound));
    found[jump.name] = branch;
    values[jump.name] = branch;
  }
  return found;
}

/** A jump's surfaces between two values of its level
 * (`solving._surfaces`): `most`, where given, refuses more than that many
 * of one stretch; `null` admits every one. */
function surfacesBetween(jump: ProgramJump, low: number, high: number,
                         inclusive: boolean, most: number | null,
                         bound: LoadedBound): number[] {
  const first = low <= high ? low : high;
  const last = low <= high ? high : low;
  if (!['floor', 'ceil', '%'].includes(jump.primitive)) {
    return (first < 0 && 0 < last) || (inclusive && first <= 0 && 0 <= last)
      ? [0] : [];
  }
  if (!Number.isFinite(first) || !Number.isFinite(last)) {
    throw noLevel(jump.primitive, bound.description, bound.coordinate);
  }
  const span = Math.ceil(last) - Math.floor(first) - 1;
  if (most !== null && span > most) throw new CrossedTooOften(span);
  const from = inclusive ? Math.ceil(first) : Math.floor(first) + 1;
  const to = inclusive ? Math.floor(last) + 1 : Math.ceil(last);
  const levels: number[] = [];
  for (let level = from; level < to; level += 1) {
    if (jump.primitive === '%' && level === 0) continue;
    levels.push(level === 0 ? 0 : level);
  }
  return levels;
}

/** Where `jump` reaches one of its surfaces between two cuts
 * (`JumpPlan._crossings_of` and `_solved`): an affine level solved from
 * its two ends, a kinked one cut at its own breakpoints and each
 * sub-piece solved. */
function crossingsBetween(machine: LoadedMachine, jump: ProgramJump,
                          at: (t: number) => Record<string, number>,
                          left: number, right: number, closed: boolean,
                          most: number | null,
                          bound: LoadedBound): [number, number][] {
  const solved = (lowT: number, highT: number,
                  shut: boolean): [number, number][] => {
    const low = jumpLevel(machine, jump, at(lowT), bound);
    const high = jumpLevel(machine, jump, at(highT), bound);
    if (high === low) return [];
    const found: [number, number][] = [];
    for (const level of surfacesBetween(jump, low, high, shut, most,
                                        bound)) {
      if (shut && level === low) continue;
      found.push([lowT + (highT - lowT) * (level - low) / (high - low),
                  level]);
    }
    return found;
  };
  if (jump.shape !== 'kinked' || jump.kinks === null) {
    return solved(left, right, closed);
  }
  const breaks = kinkBreaks(jump.kinks,
                            (kink, t) => kinkLevel(machine, kink, at(t)),
                            left, right, machine.limits.crossingTolerance);
  if (breaks.length === 0) return solved(left, right, closed);
  const edges = [left, ...breaks, right];
  let found: [number, number][] = [];
  for (let index = 0; index < edges.length - 1; index += 1) {
    // The right end is INCLUSIVE for every sub-piece but the last, so a
    // surface lying exactly on an interior breakpoint is not lost between
    // the two sub-pieces that meet there.
    found = found.concat(solved(edges[index], edges[index + 1],
                                closed || index < edges.length - 2));
  }
  return deduplicated(found, machine.limits.crossingTolerance);
}

/** The breakpoints a constraint's own jumps put on a path
 * (`JumpPlan.cuts`): between two consecutive cuts every jump holds one
 * branch, so the skeleton is affine or kinked there and a stop on it is
 * SOLVED piece by piece. `at(t)` gives the values the plan reads at `t`.
 * `most`, where given, refuses a path that crosses more surfaces of one
 * jump than that; `null` admits every one, for a path along which time
 * passes. */
function partitionOf(machine: LoadedMachine, plan: ProgramPlan,
                     at: (t: number) => Record<string, number>,
                     moving: boolean, most: number | null,
                     bound: LoadedBound): number[] {
  if (!moving) return [0, 1];
  const tolerance = machine.limits.crossingTolerance;
  let cuts = [0, 1];
  plan.jumps.forEach((jump, index) => {
    let found: [number, number][] = [];
    for (let piece = 0; piece < cuts.length - 1; piece += 1) {
      const left = cuts[piece];
      const right = cuts[piece + 1];
      const inner = branchesOf(machine, plan, at, (left + right) / 2, index,
                               bound);
      const held = (t: number): Record<string, number> => ({
        ...at(t), ...inner,
      });
      found = found.concat(crossingsBetween(machine, jump, held, left, right,
                                            false, most, bound));
      if (most !== null && found.length > most) {
        throw new CrossedTooOften(found.length);
      }
    }
    if (found.length === 0) return;
    found = deduplicated(found, tolerance);
    cuts = merged(cuts, found.map(([where]) => where), tolerance);
    if (most !== null && cuts.length - 2 > most) {
      throw new CrossedTooOften(cuts.length - 2);
    }
  });
  return cuts;
}

/** The landing this constraint stops the path at, as
 * `{fraction, landing}`, or `null` when it stops nothing
 * (`Bounded.clip`).
 *
 * The path is partitioned at the level's OWN jump surfaces; on each
 * piece every jump node holds one branch, so the skeleton is affine or
 * kinked there and its crossing of `threshold` is ONE DIVISION. The
 * landing is then the nearest representable value of the input on the
 * SATISFIED side, walked in float ordinal space with membership decided
 * by EVALUATING the level and never by comparing a float to a bound. */
export function clip(machine: LoadedMachine, reading: LevelReading,
                     inputId: string, start: number, delta: number,
                     most: number | null = machine.limits.maxCrossings,
                     refused: (found: number | null) => Error
                       = (found) => tooManyStops(
                         reading.bound, inputId, delta, found,
                         machine.limits.maxCrossings)):
{ fraction: number; landing: number } | null {
  if (COUNTING.counts !== null) count('bound_clips');
  const { bound } = reading;
  const plan = bound.plans.get(inputId);
  if (plan === undefined || delta === 0) return null;
  const walk: Record<string, number> = {};
  for (const name of bound.names) walk[name] = reading.values[name];
  walk[machine.own] = reading.values[machine.own];
  walk[inputId] = start;
  const steps: Record<string, number> = {};
  for (const name in walk) {
    if (Object.prototype.hasOwnProperty.call(walk, name)) steps[name] = 0;
  }
  steps[inputId] = delta;
  const point = (t: number): Record<string, number> => along(walk, steps, t);
  let cuts: number[];
  try {
    cuts = partitionOf(machine, plan.plan, point, true, most, bound);
  } catch (error) {
    if (error instanceof CrossedTooOften) throw refused(error.found);
    throw error;
  }
  let crossed: number | null = null;
  for (let at = 0; at < cuts.length - 1; at += 1) {
    const left = cuts[at];
    const right = cuts[at + 1];
    const branches = branchesOf(machine, plan.plan, point, (left + right) / 2,
                                plan.plan.jumps.length, bound);
    crossed = crossedOn(machine, reading, inputId, walk, steps, branches,
                        left, right, reading.threshold);
    if (crossed !== null) break;
  }
  if (crossed === null) return null;
  if (crossed === 0) {
    // A level already AT its limit and pushed FURTHER admits ZERO
    // travel: the request moves nothing, fires nothing and reports its
    // stop. Said HERE, off the crossing, rather than left to the walk:
    // where the input stands at a value whose ulp is finer than the
    // LEVEL's, the walk finds a landing half an ulp of the level beyond
    // the start -- a travel the level cannot express -- and the low side
    // of a bound would then admit what the high side of the same bound
    // refuses, only because the coordinate happens to stand near zero
    // (ADR-128's closure).
    return { fraction: 0, landing: start };
  }
  const star = start + delta * crossed;
  const direction = copySign(delta);
  const satisfied = (value: number): number => {
    if (COUNTING.counts !== null) count('bound_evaluations');
    return Number(levelAt(machine, reading, inputId, value)
                  <= reading.threshold);
  };
  const landing = farSideOf(satisfied, 0, star, -direction,
                            () => unstopped(bound, inputId),
                            Math.max(Math.abs(start), Math.abs(start + delta)));
  const fraction = (landing - start) / delta;
  if (fraction <= 0) return { fraction: 0, landing: start };
  if (fraction >= 1) return null;
  return { fraction, landing };
}

/** One constraint's plan along a piece on which several drivers move
 * together (`Bounded.together`): its skeleton straight in them, kinked,
 * or of degree two (`quadratic`), every jump's argument straight in them.
 */
export interface JointPlan {
  plan: ProgramPlan;
  kinks: readonly KinkLevel[] | null;
  shape: PathShape | 'quadratic';
}

/** `crossedOn` on one piece of the partition of a joint path: one
 * division where the skeleton is straight, one square root per monotone
 * stretch where it is of degree two (`Bounded._crossed_joint`). */
function crossedJoint(machine: LoadedMachine, joint: JointPlan,
                      walk: Record<string, number>,
                      steps: Record<string, number>,
                      final: Record<string, number>,
                      branches: Record<string, number>, left: number,
                      right: number, threshold: number): number | null {
  const { skeleton } = joint.plan;
  const at = (t: number): Record<string, number> => ({
    ...alongTo(walk, steps, t, final), ...branches,
  });
  let edges = [left, right];
  if (joint.kinks !== null && joint.kinks.length > 0) {
    edges = [left, ...kinkBreaks(
      joint.kinks, (kink, t) => kinkLevel(machine, kink, at(t)), left, right,
      machine.limits.crossingTolerance), right];
  }
  for (let index = 0; index < edges.length - 1; index += 1) {
    const low = edges[index];
    const high = edges[index + 1];
    if (COUNTING.counts !== null) count('bound_evaluations', 2);
    const below = evaluateExpression(machine, skeleton, at(low));
    const above = evaluateExpression(machine, skeleton, at(high));
    if (below > threshold) return low;
    if (joint.shape === 'quadratic') {
      const [c0, c1, c2] = coefficientsOf(
        machine, skeleton, { ...walk, ...branches }, steps);
      const crossed = firstExceeding(c2, c1, c0 - threshold, low, high);
      if (crossed !== null) return crossed;
      continue;
    }
    if (above <= threshold) continue;
    if (above === below) return high;
    return low + (high - low) * (threshold - below) / (above - below);
  }
  return null;
}

/** `clip` along a straight piece from `first` to `end` on which every
 * driver of `names` moves with the clock, landed in the CLOCK
 * (`Bounded.clip_joint`): `{fraction, landing}` with `landing` the last
 * representable instant at which the level is satisfied, or `null` when
 * the piece is clear. Every name is read at the fraction of the piece the
 * instant is. */
export function clipJoint(machine: LoadedMachine, reading: LevelReading,
                          joint: JointPlan, first: Point, end: Point,
                          names: readonly string[]):
{ fraction: number; landing: number } | null {
  if (COUNTING.counts !== null) count('bound_clips');
  const { bound } = reading;
  const walk: Record<string, number> = {};
  for (const name of bound.names) walk[name] = reading.values[name];
  walk[machine.own] = reading.values[machine.own];
  const steps: Record<string, number> = {};
  for (const name of Object.keys(walk)) steps[name] = 0;
  const final: Record<string, number> = {};
  for (const name of names) {
    walk[name] = first[name];
    steps[name] = end[name] - first[name];
    final[name] = end[name];
  }
  // The clock moves along a joint piece, so time passes on it and its
  // partition is never capped.
  const point = (t: number): Record<string, number> =>
    alongTo(walk, steps, t, final);
  const cuts = partitionOf(machine, joint.plan, point, true, null, bound);
  let crossed: number | null = null;
  for (let at = 0; at < cuts.length - 1; at += 1) {
    const left = cuts[at];
    const right = cuts[at + 1];
    const branches = branchesOf(machine, joint.plan, point,
                                (left + right) / 2, joint.plan.jumps.length,
                                bound);
    crossed = crossedJoint(machine, joint, walk, steps, final, branches, left,
                           right, reading.threshold);
    if (crossed !== null) break;
  }
  if (crossed === null) return null;
  const start = first[CLOCK];
  const stop = end[CLOCK];
  if (crossed === 0) return { fraction: 0, landing: start };
  const satisfied = (instant: number): number => {
    if (COUNTING.counts !== null) count('bound_evaluations');
    const held = { ...walk };
    const at = atInstant(first, end, instant);
    for (const name of names) held[name] = at[name];
    return Number(evaluateExpression(machine, bound.level, held)
                  <= reading.threshold);
  };
  const landing = farSideOf(satisfied, 0, start + (stop - start) * crossed,
                            -1, () => unstopped(bound, [...names].sort()
                              .join(', ')),
                            Math.max(Math.abs(start), Math.abs(stop)));
  const fraction = (landing - start) / (stop - start);
  if (fraction <= 0) return { fraction: 0, landing: start };
  if (fraction >= 1) return null;
  return { fraction, landing };
}
