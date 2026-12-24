/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A declared STOP, and where it clips a request
// (`simulation/executor.py`'s `Bounded`, `_Level`, `Stop`, `_exceeded` and
// `_drawn_back`; OpenSpec `execute-the-commit`, design §8; machinome
// ADR-126).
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
  branchOf, copySign, deduplicated, farSideOf, kinkBreaks, merged, nextAfter,
  noLevel,
} from './primitives';
import {
  evaluateExpression, kinkLevel, LandingInvariantError,
} from './primitives';
import type { ProgramJump } from './primitives';
import { COUNTING, count } from './counters';
import { coefficientsOf, firstExceeding } from './degree';
import { CLOCK, TooManyEvents } from './document';
import type { LoadedBound, LoadedMachine } from './document';
import { alongTo } from './events';
import { atInstant } from './path';
import type { Point } from './path';
import type { KinkLevel, PathShape } from '../expressions';
import type { ProgramPlan } from './primitives';

/** ONE bound met on a request path (`Stop`): what stopped, which side of
 * its range, what that bound evaluated to at the landing, what the
 * coordinate is worth there, where the input landed, and the fraction of
 * the REQUESTED travel that was. */
export interface MachineStop {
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

/** `reading` as the rest of the run meets it, once an event has left `bank`
 * with another value for a state it reads: every name read from there, its
 * OWN coordinate still at the value the run started from. The threshold is
 * the run's own; where the event itself left the coordinate beyond it, the
 * level it left, so the coordinate may come back and may not go further
 * (`_Level.after`). */
export function levelAfter(machine: LoadedMachine, reading: LevelReading,
                           bank: Record<string, number>): LevelReading {
  const { bound } = reading;
  const values: Record<string, number> = {};
  for (const name of bound.names) values[name] = bank[name];
  values[machine.own] = reading.values[machine.own];
  return {
    bound,
    values,
    threshold: Math.max(reading.threshold,
                        evaluateExpression(machine, bound.level, values)),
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
    'is a broken invariant of the solver. The request committed ' +
    'nothing.');
}

/** The skeleton with this piece's branches substituted
 * (`JumpPlan._substituted`). `point(t)` gives the values the plan reads
 * at `t`. */
function substituted(machine: LoadedMachine, skeleton: string,
                     point: (t: number) => Record<string, number>, t: number,
                     branches: Record<string, number>): number {
  const values = point(t);
  for (const name in branches) {
    if (Object.prototype.hasOwnProperty.call(branches, name)) {
      values[name] = branches[name];
    }
  }
  return evaluateExpression(machine, skeleton, values);
}

/** Where a level's skeleton is above its threshold, as fractions of the
 * whole path: where that begins, and where it ends, `null` standing for
 * the end of the piece it is on. */
type Above = [number, number | null];

/** Where a straight stretch that begins above `threshold` comes back to
 * it, as a fraction of the path: one division. `null` where it does not
 * before its end (`_back_inside`). */
function backInside(low: number, high: number, below: number, above: number,
                    threshold: number): number | null {
  if (above > threshold) return null;
  return low + (high - low) * (below - threshold) / (below - above);
}

/** The last value a path takes with a level inside its limit, going
 * `direction`, where the level was solved to be above it from `star` to
 * `last`: landed by the walk every landing uses. `null` where the level is
 * above its limit at no value the walk reads up to `last`, so that there is
 * nothing to stop at: what the solution says is above is then the rounding
 * of a cut (`_last_inside`). */
function lastInside(satisfied: (value: number) => number, star: number,
                    last: number, direction: number, unlanded: () => Error,
                    scale: number): number | null {
  const inside = (value: number): number =>
    (direction * (value - last) > 0 ? 0 : satisfied(value));
  const landing = farSideOf(inside, 0, star, -direction, unlanded, scale);
  const beyond = nextAfter(landing, direction * Infinity);
  return direction * (beyond - last) > 0 ? null : landing;
}

/** Where the skeleton is above `threshold` on ONE piece of the partition,
 * in path order (`Bounded._above`).
 *
 * A piece whose LEFT end already exceeds it is one the level STEPPED
 * across at the cut behind it: the stop is at the end of the last piece
 * on which the level was satisfied, which is the landing rule with no
 * special case. Where that stretch comes back inside, it is above only up
 * to where it does, one division as its crossing is.
 *
 * A stretch between two kinks is straight, so one that rises exceeds
 * `threshold` everywhere past its crossing. One still satisfied halfway
 * from there to its end does not rise along it: it stands at its limit,
 * and its end, a kink that was solved, is read a rounding beyond, where
 * the bound has begun to rise. The stop is at that end, and the walk of
 * `clip` lands it. */
function* aboveOn(machine: LoadedMachine, reading: LevelReading,
                  inputId: string,
                  point: (t: number) => Record<string, number>,
                  branches: Record<string, number>, left: number,
                  right: number, threshold: number): Generator<Above> {
  const plan = reading.bound.plans.get(inputId);
  if (plan === undefined) return;
  const { skeleton } = plan.plan;
  const kinked = plan.kinks !== null && plan.kinks.length > 0;
  let edges = [left, right];
  if (kinked) {
    const at = (t: number): Record<string, number> => {
      const values = point(t);
      for (const name in branches) {
        if (Object.prototype.hasOwnProperty.call(branches, name)) {
          values[name] = branches[name];
        }
      }
      return values;
    };
    edges = [left, ...kinkBreaks(
      plan.kinks as readonly KinkLevel[],
      (kink, t) => kinkLevel(machine, kink, at(t)), left, right,
      machine.limits.crossingTolerance), right];
  }
  for (let at = 0; at < edges.length - 1; at += 1) {
    const low = edges[at];
    const high = edges[at + 1];
    if (COUNTING.counts !== null) count('bound_evaluations', 2);
    const below = substituted(machine, skeleton, point, low, branches);
    const above = substituted(machine, skeleton, point, high, branches);
    if (below > threshold) {
      yield [low, backInside(low, high, below, above, threshold)];
      continue;
    }
    if (above <= threshold) continue;
    let where = low + (high - low) * (threshold - below) / (above - below);
    if (kinked) {
      if (COUNTING.counts !== null) count('bound_evaluations');
      const halfway = substituted(machine, skeleton, point,
                                  (where + high) / 2, branches);
      if (halfway <= threshold) where = high;
    }
    yield [where, null];
  }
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
 * The path ends at `endpoint` itself, which `start + delta` may round
 * away from. A landing short of it is a stop, however near: the two are
 * compared as they are, since the landing's fraction of the travel may
 * round to the whole of it.
 *
 * The path is partitioned at the level's OWN jump surfaces; on each
 * piece every jump node holds one branch, so the skeleton is affine or
 * kinked there and its crossing of `threshold` is ONE DIVISION. The
 * landing is then the nearest representable value of the input on the
 * SATISFIED side, walked in float ordinal space with membership decided
 * by EVALUATING the level and never by comparing a float to a bound.
 *
 * The skeleton only says WHERE the level may be above its threshold
 * (`aboveOn`), and the walk looks for it there and no further. A cut is a
 * solved fraction, so the end of a piece may lie a rounding on the other
 * side of its jump, where the skeleton is not the level: a limit that comes
 * to stand exactly where the part is reads past it there, and at no value
 * the input takes. Such a stretch stops nothing, and the path goes on. */
export function clip(machine: LoadedMachine, reading: LevelReading,
                     inputId: string, start: number, delta: number,
                     endpoint: number,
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
  const final = { [inputId]: endpoint };
  const point = (t: number): Record<string, number> =>
    alongTo(walk, steps, t, final);
  let cuts: number[];
  try {
    cuts = partitionOf(machine, plan.plan, point, true, most, bound);
  } catch (error) {
    if (error instanceof CrossedTooOften) throw refused(error.found);
    throw error;
  }
  const direction = copySign(delta);
  const satisfied = (value: number): number => {
    if (COUNTING.counts !== null) count('bound_evaluations');
    return Number(levelAt(machine, reading, inputId, value)
                  <= reading.threshold);
  };
  for (let at = 0; at < cuts.length - 1; at += 1) {
    const left = cuts[at];
    const right = cuts[at + 1];
    const branches = branchesOf(machine, plan.plan, point, (left + right) / 2,
                                plan.plan.jumps.length, bound);
    for (const [where, until] of aboveOn(machine, reading, inputId, point,
                                         branches, left, right,
                                         reading.threshold)) {
      if (where === 0 && until === null) {
        // A level already AT its limit and pushed FURTHER admits ZERO
        // travel: the request moves nothing, fires nothing and reports its
        // stop. Said HERE, off the crossing, rather than left to the walk:
        // where the input stands at a value whose ulp is finer than the
        // LEVEL's, the walk finds a landing half an ulp of the level beyond
        // the start -- a travel the level cannot express -- and the low
        // side of a bound would then admit what the high side of the same
        // bound refuses, only because the coordinate happens to stand near
        // zero (ADR-128's closure).
        return { fraction: 0, landing: start };
      }
      const landing = lastInside(
        satisfied, point(where)[inputId],
        point(until === null ? right : until)[inputId], direction,
        () => unstopped(bound, inputId),
        Math.max(Math.abs(start), Math.abs(endpoint)));
      if (landing === null) continue;
      const fraction = (landing - start) / delta;
      // Stepped across where it starts, or already at its limit and pushed
      // further: ZERO travel.
      if (where === 0 || fraction <= 0) return { fraction: 0, landing: start };
      return { fraction, landing };
    }
  }
  return null;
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

/** `aboveOn` on one piece of the partition of a joint path: one
 * division where the skeleton is straight, one square root per monotone
 * stretch where it is of degree two (`Bounded._above_joint`).
 *
 * A straight stretch still satisfied halfway from its crossing to its end
 * stands at its limit, and the stop is at that end, as in `aboveOn`. A
 * level of degree two holds no kink, so one flat along a stretch rises
 * only at a cut. */
function* aboveJoint(machine: LoadedMachine, joint: JointPlan,
                     walk: Record<string, number>,
                     steps: Record<string, number>,
                     final: Record<string, number>,
                     branches: Record<string, number>, left: number,
                     right: number, threshold: number): Generator<Above> {
  const { skeleton } = joint.plan;
  const at = (t: number): Record<string, number> => ({
    ...alongTo(walk, steps, t, final), ...branches,
  });
  const kinked = joint.kinks !== null && joint.kinks.length > 0;
  let edges = [left, right];
  if (kinked) {
    edges = [left, ...kinkBreaks(
      joint.kinks as readonly KinkLevel[],
      (kink, t) => kinkLevel(machine, kink, at(t)), left, right,
      machine.limits.crossingTolerance), right];
  }
  for (let index = 0; index < edges.length - 1; index += 1) {
    const low = edges[index];
    const high = edges[index + 1];
    if (COUNTING.counts !== null) count('bound_evaluations', 2);
    const below = evaluateExpression(machine, skeleton, at(low));
    const above = evaluateExpression(machine, skeleton, at(high));
    if (joint.shape === 'quadratic') {
      const [stood, c1, c2] = coefficientsOf(
        machine, skeleton, { ...walk, ...branches }, steps);
      const c0 = stood - threshold;
      let from = low;
      if (below > threshold) {
        let back = firstExceeding(-c2, -c1, -c0, low, high);
        if (back === null && above <= threshold) back = high;
        yield [low, back];
        if (back === null) continue;
        from = back;
      }
      const crossed = firstExceeding(c2, c1, c0, from, high);
      if (crossed !== null) yield [crossed, null];
      continue;
    }
    if (below > threshold) {
      yield [low, backInside(low, high, below, above, threshold)];
      continue;
    }
    if (above <= threshold) continue;
    let where = low + (high - low) * (threshold - below) / (above - below);
    if (kinked) {
      if (COUNTING.counts !== null) count('bound_evaluations');
      const halfway = evaluateExpression(machine, skeleton,
                                         at((where + high) / 2));
      if (halfway <= threshold) where = high;
    }
    yield [where, null];
  }
}

/** `clip` along a straight piece from `first` to `end` on which every
 * driver of `names` moves with the clock, landed in the CLOCK
 * (`Bounded.clip_joint`): `{fraction, landing}` with `landing` the last
 * representable instant at which the level is satisfied, or `null` when
 * the piece is clear. Every name is read at the fraction of the piece the
 * instant is. An instant short of the piece's end is a stop, however near:
 * the two are compared as they are, since the instant's fraction of the
 * piece may round to the whole of it. */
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
  const start = first[CLOCK];
  const stop = end[CLOCK];
  const satisfied = (instant: number): number => {
    if (COUNTING.counts !== null) count('bound_evaluations');
    const held = { ...walk };
    const at = atInstant(first, end, instant);
    for (const name of names) held[name] = at[name];
    return Number(evaluateExpression(machine, bound.level, held)
                  <= reading.threshold);
  };
  const instantAt = (fraction: number): number =>
    (fraction === 1 ? stop : start + (stop - start) * fraction);
  for (let at = 0; at < cuts.length - 1; at += 1) {
    const left = cuts[at];
    const right = cuts[at + 1];
    const branches = branchesOf(machine, joint.plan, point,
                                (left + right) / 2, joint.plan.jumps.length,
                                bound);
    for (const [where, until] of aboveJoint(machine, joint, walk, steps,
                                            final, branches, left, right,
                                            reading.threshold)) {
      if (where === 0 && until === null) {
        return { fraction: 0, landing: start };
      }
      const landing = lastInside(
        satisfied, instantAt(where), instantAt(until === null ? right : until),
        1, () => unstopped(bound, [...names].sort().join(', ')),
        Math.max(Math.abs(start), Math.abs(stop)));
      if (landing === null) continue;
      const fraction = (landing - start) / (stop - start);
      if (where === 0 || fraction <= 0) return { fraction: 0, landing: start };
      return { fraction, landing };
    }
  }
  return null;
}

/** A constraint met on a piece: its reading, the moving inputs its level
 * reads, and the values it read where it was met. */
export type Met = [LevelReading, string[], Record<string, number>];

/** A constraint whose level several inputs moving on a piece read: its
 * reading, those inputs, the values it reads where the piece starts, and
 * its plan along them. */
export interface Together {
  level: LevelReading;
  names: string[];
  values: Record<string, number>;
  joint: JointPlan;
}

/** The entries of `together` whose level is above its limit with its
 * `names` where the path point `at` puts them, each with the values it
 * reads there (`_exceeded`). */
export function exceeded(machine: LoadedMachine, together: readonly Together[],
                         at: Point): Met[] {
  const found: Met[] = [];
  for (const { level, names, values } of together) {
    if (COUNTING.counts !== null) count('bound_evaluations');
    const held = { ...values };
    for (const name of names) held[name] = at[name];
    if (evaluateExpression(machine, level.bound.level, held)
        > level.threshold) {
      found.push([level, names, held]);
    }
  }
  return found;
}

/** `landed`, where a piece from `point` is halted with a level of
 * `together` above its limit, drawn back to the last instant at which none
 * is; and the stops met there (`_drawn_back`).
 *
 * `met` are the stops met at `landed`. An input landed in itself is at its
 * own bound, and stands there while the others are drawn back, where every
 * level that reads it is straight in the inputs that move it
 * (`Bounded.straight`) and is inside its limit with it there: such a level
 * comes inside within the rounding that put it out. Otherwise every name is
 * drawn back along the piece, and what is met is the levels that the next
 * instant would exceed. */
export function drawnBack(machine: LoadedMachine,
                          together: readonly Together[], point: Point,
                          landed: Point, met: Met[]): [Point, Met[]] {
  const start = point[CLOCK];
  const end = landed[CLOCK];
  let stood: Point = {};
  for (const [, names] of met) {
    if (names.length === 1) stood[names[0]] = landed[names[0]];
  }
  const at = (instant: number): Point => {
    if (instant <= start) return { ...point, ...stood };
    if (instant >= end) return landed;
    return { ...atInstant(point, landed, instant), ...stood };
  };
  const stands = (name: string): boolean =>
    Object.prototype.hasOwnProperty.call(stood, name);
  if (together.some(({ names, joint }) => names.some(stands)
        && (joint.shape !== 'affine' || joint.plan.jumps.length > 0))
      || exceeded(machine, together, at(start)).length > 0) {
    stood = {};
  }
  // Where the piece starts nothing is admitted.
  const inside = (instant: number): number => Number(
    instant <= start || exceeded(machine, together, at(instant)).length === 0);
  const instant = farSideOf(inside, 0, end, -1,
                            () => unstopped(together[0].level.bound, CLOCK),
                            Math.max(Math.abs(start), Math.abs(end)));
  const drawn = at(instant);
  if (Object.keys(stood).length > 0) {
    return [drawn, met.filter(([, names]) =>
      names.length === 1 && stands(names[0]))];
  }
  return [drawn, exceeded(machine, together, at(nextAfter(instant, Infinity)))
    .map(([level, names, values]) => {
      const held = { ...values };
      for (const name of names) held[name] = drawn[name];
      return [level, names, held];
    })];
}
