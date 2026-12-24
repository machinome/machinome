/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Where a committing relation FIRES on one request path
// (`simulation/executor.py`'s `Committing.next_event` and `_located`,
// mirrored step for step; OpenSpec `execute-the-commit`, design §6).
//
// This module is a CONSUMER of the running executor's locator and adds
// no second one: `surfacesOf` solves an affine level by one division,
// `kinkBreaks` cuts a kinked one at its own breakpoints, `branchOf`
// reads a branch, `onSurface` says whether the path BEGINS on a
// surface, `deduplicated` folds a crossing located twice, and
// `farSideOf` walks the landing in float ordinal space. Nothing here
// bisects, samples or compares a value to a surface, and NO TOLERANCE
// IS INTRODUCED AT ALL: under a root every crossing is SOLVED,
// so two relations fire at one event exactly when their far-side
// landings are the same float.

import {
  along, branchOf, copySign, deduplicated, farSideOf, kinkBreaks, nextAfter,
  noLevel, onSurface, surfacesOf,
} from './primitives';
import {
  evaluateExpression, kinkLevel, LandingInvariantError,
} from './primitives';
import type { PathHost, ProgramJump } from './primitives';
import { COUNTING, count } from './counters';
import { CLOCK, TooManyEvents } from './document';
import type { LoadedCommit, LoadedMachine } from './document';
import { atInstant, onward } from './path';
import type { Point } from './path';
import { shapeOf } from '../expressions';
import type { PathShape } from '../expressions';
import { quadraticCrossings } from './degree';

/** A jump an event is located on: the published one of an input, or the
 * one classified for a set of names moving together, which may be of
 * degree two (`quadratic`). */
export type EventJump = Omit<ProgramJump, 'shape'> & {
  shape: PathShape | 'quadratic';
};

/** `along`, with the path's END read verbatim for the names `final`
 * holds (the framework's `_RequestSteps` and `_JointSteps`): a path's
 * end is the value the caller admitted, never one reconstructed by
 * adding a travel to a start. */
export function alongTo(standing: Record<string, number>,
                        steps: Record<string, number>, t: number,
                        final: Record<string, number>): Record<string, number> {
  const values = along(standing, steps, t);
  if (t === 1) Object.assign(values, final);
  return values;
}

/** One crossing of one relation's level: where on the path it sits, and
 * the value of the level's own quantity there. */
type Crossing = [number, number];

/** The earliest RISING crossing of one relation's level, as the caller
 * reads it. `where` is the fraction of THIS path -- the caller rescales
 * it to the whole request -- and `landing` is the nearest representable
 * value of the input on the FAR side of the surface, which the event
 * both READS and RESUMES from, so no event can fire twice. */
export interface LocatedEvent {
  where: number;
  landing: number;
}

/** `JumpPlan._level`'s refusal rules, over a level
 * (`_leveled`): a level quantity that is not a finite number refuses
 * the request for an INTEGER-branch primitive, and is an ordinary
 * reading for a comparison or a `sign`, whose one surface is zero. */
function leveled(host: PathHost, jump: EventJump,
                 values: Record<string, number>, described: string,
                 coordinate: string): number {
  const level = evaluateExpression(host, jump.level, values);
  if ((jump.primitive === 'floor' || jump.primitive === 'ceil'
       || jump.primitive === '%') && !Number.isFinite(level)) {
    throw noLevel(jump.primitive, described, coordinate,
                  Number.isNaN(level)
                    ? 'a level quantity that is not a number' : undefined);
  }
  return level;
}

export function tooManyEvents(commit: LoadedCommit, inputId: string,
                              delta: number, count: number | null,
                              maxCrossings: number): TooManyEvents {
  return new TooManyEvents(
    `the request move('${inputId}', by=${delta}) would cross ` +
    `${count === null ? 'more than' : count} surfaces of the committing ` +
    `relation ${commit.description}, and ${maxCrossings} is the most one ` +
    'relation is admitted on one request. The request committed nothing: ' +
    'the bank and the tree stand as they were. Split it into shorter ' +
    'requests.');
}

function unlandedEvent(commit: LoadedCommit,
                       jump: EventJump): LandingInvariantError {
  return new LandingInvariantError(
    `${commit.description}: ${commit.targets.join(', ')} was cut at a ` +
    `surface of ${jump.primitive} and no value within reach of the ` +
    'segment\'s own arithmetic reads the other branch, so the cut placed ' +
    'the input nowhere. That is a broken invariant of the ' +
    'solver. The request committed nothing.');
}

/** How many crossings of a level the next event is first looked for
 * among, the first the path meets; where none of them is the event and
 * more lie beyond, eight times as many (`_FIRST`). The answer is the same
 * whatever the number: it only keeps locating the next event from costing
 * more the longer the path. */
const FIRST = 8;

/** `int`'s zero, never a negative zero: the framework's `float(whole)`
 * of a Python int. */
function whole(value: number): number {
  return value === 0 ? 0 : value;
}

/** The `count` surfaces of `jump` a path from `low` toward `high` meets
 * first, and whether every surface between them is among them
 * (`solving._first_surfaces`): the same surfaces `surfacesOf` finds,
 * nearest `low` first, so locating the next event costs the same however
 * many lie beyond it. */
function firstSurfaces(jump: EventJump, low: number, high: number,
                       inclusive: boolean, many: number,
                       noLevelHere: () => never):
{ levels: number[]; complete: boolean } {
  const first = low <= high ? low : high;
  const last = low <= high ? high : low;
  if (jump.primitive === 'sign' || !['floor', 'ceil', '%']
    .includes(jump.primitive)) {
    const levels = (first < 0 && 0 < last)
      || (inclusive && first <= 0 && 0 <= last) ? [0] : [];
    return { levels, complete: true };
  }
  if (!Number.isFinite(first) || !Number.isFinite(last)) noLevelHere();
  const from = inclusive ? Math.ceil(first) : Math.floor(first) + 1;
  const to = inclusive ? Math.floor(last) + 1 : Math.ceil(last);
  const total = Math.max(0, to - from);
  // One more than asked for, so a surface `%` drops cannot leave the
  // count short.
  const taken = Math.min(many + 1, total);
  const wholes: number[] = [];
  for (let at = 0; at < taken; at += 1) {
    wholes.push(whole(low > high ? to - 1 - at : from + at));
  }
  const levels = jump.primitive === '%'
    ? wholes.filter((level) => level !== 0) : wholes;
  return { levels, complete: taken === total };
}

/** An AFFINE stretch of the level quantity, SOLVED
 * (`JumpPlan._solved`): determined everywhere on it by its two endpoint
 * values, so every surface between them is found by one division.
 *
 * `closed` takes the stretch's RIGHT end inclusively. The LEFT end is
 * exclusive either way: at the path's own left end that surface is not
 * one the piece crosses -- it is added by `located` below, off
 * `onSurface` -- and at an interior breakpoint it was reached by the
 * sub-piece before.
 *
 * `first` keeps only the surfaces the stretch meets first, at least that
 * many where there are, and says whether any lies beyond them; `null`
 * takes all of them, refused past the machine's `max_crossings`, which is
 * what today's `move` does. */
function solved(host: PathHost, machine: LoadedMachine, commit: LoadedCommit,
                jump: EventJump, standing: Record<string, number>,
                steps: Record<string, number>, left: number, right: number,
                closed: boolean, inputId: string, delta: number,
                final: Record<string, number>, first: number | null):
{ found: Crossing[]; complete: boolean } {
  const described = commit.description;
  const coordinate = commit.targets.join(', ');
  const refuse = (many: number | null): never => {
    if (many === null) throw noLevel(jump.primitive, described, coordinate);
    throw tooManyEvents(commit, inputId, delta, many,
                        machine.limits.maxCrossings);
  };
  if (COUNTING.counts !== null) {
    // Both ends of the stretch are evaluated.
    count('solves');
    count('level_evaluations', 2);
  }
  const low = leveled(host, jump, alongTo(standing, steps, left, final),
                      described, coordinate);
  const high = leveled(host, jump, alongTo(standing, steps, right, final),
                       described, coordinate);
  if (high === low) return { found: [], complete: true };
  const { levels, complete } = first === null
    ? { levels: surfacesOf(jump as ProgramJump, low, high, closed,
                           machine.limits, refuse), complete: true }
    : firstSurfaces(jump, low, high, closed, first + 1, () => refuse(null));
  const found: Crossing[] = [];
  for (const level of levels) {
    if (closed && level === low) continue;
    found.push([left + (right - left) * (level - low) / (high - low), level]);
  }
  return { found, complete };
}

/** The crossings of this relation's level on the path, in path order,
 * and whether every crossing of the path is among them
 * (`Committing._located`): the first ones, at least `first` of them where
 * there are.
 *
 * BOTH ends are taken: a request that ends exactly ON a surface has
 * reached it -- `floor(crank / 360)` carried by 360 IS one stroke -- and
 * a request that BEGINS on one has reached it too when its far side lies
 * ahead. Which of the two a surface belongs to is decided by the LANDING
 * and not here (ADR-128 closure 1). */
function located(host: PathHost, machine: LoadedMachine,
                 commit: LoadedCommit, jump: EventJump,
                 standing: Record<string, number>,
                 steps: Record<string, number>, inputId: string,
                 delta: number, final: Record<string, number>,
                 first: number):
{ found: Crossing[]; complete: boolean } {
  const described = commit.description;
  const coordinate = commit.targets.join(', ');
  let found: Crossing[];
  let complete = true;
  if (jump.shape === 'kinked' && jump.kinks !== null
      && jump.kinks.length > 0) {
    const breaks = kinkBreaks(
      jump.kinks,
      (kink, t) => kinkLevel(host, kink, alongTo(standing, steps, t, final)),
      0, 1, machine.limits.crossingTolerance);
    if (COUNTING.counts !== null) count('kink_cut_calls');
    const edges = [0, ...breaks, 1];
    found = [];
    for (let at = 0; at < edges.length - 1; at += 1) {
      // EVERY sub-piece is closed on the right, the last one included:
      // both ends of the whole path are taken.
      const some = solved(host, machine, commit, jump, standing, steps,
                          edges[at], edges[at + 1], true, inputId, delta,
                          final, first);
      if (complete) {
        // What lies past a stretch whose surfaces were not all taken is
        // not among the first.
        found = found.concat(some.found);
        complete = some.complete;
      }
    }
    found = deduplicated(found, machine.limits.crossingTolerance);
  } else if (jump.shape === 'quadratic') {
    // Of degree two along the piece: one square root per monotone
    // stretch, the piece split at the parabola's vertex.
    if (COUNTING.counts !== null) count('solves');
    const refuse = (many: number | null): never => {
      if (many === null) {
        throw noLevel(jump.primitive, described, coordinate);
      }
      throw tooManyEvents(commit, inputId, delta, many,
                          machine.limits.maxCrossings);
    };
    ({ found, complete } = quadraticCrossings(
      host, jump as ProgramJump, jump.level, standing, steps, refuse,
      (low, high, many) => firstSurfaces(jump, low, high, true, many,
                                         () => refuse(null)),
      first));
  } else {
    ({ found, complete } = solved(host, machine, commit, jump, standing,
                                  steps, 0, 1, true, inputId, delta, final,
                                  first));
  }
  found = [...found].sort((a, b) => a[0] - b[0]);
  // `solved` excludes a piece's left end, which is right for an interior
  // breakpoint -- the sub-piece before it reached that surface -- so the
  // path's OWN opening surface is added here, read off the level the
  // path starts at.
  if (COUNTING.counts !== null) count('level_evaluations');
  const opening = leveled(host, jump, alongTo(standing, steps, 0, final),
                          described, coordinate);
  if (onSurface(jump as ProgramJump, opening)
      && !(found.length > 0 && found[0][0] === 0)) {
    found.unshift([0, opening]);
  }
  return { found, complete };
}

/** Whether an event can fire where a path leaves the surface at `level`,
 * on which it reads `branch`: whether a value of the level beside it reads a
 * higher branch, or any other where a change either way fires
 * (`Committing._may_leave`). The level is not evaluated: a `floor` or a `>=`
 * already reads its highest branch on the surface, and leaving it raises
 * nothing. */
function mayLeave(jump: EventJump, level: number, branch: number,
                  either: boolean): boolean {
  return [-Infinity, Infinity].some((far) => {
    const beside = branchOf(jump.primitive, nextAfter(level, far));
    return beside > branch || (either && beside !== branch);
  });
}

/** The earliest RISING crossing of `commit`'s level on the straight path
 * from `start` to the admitted `endpoint`, or `null`
 * (`Committing.next_event`).
 *
 * The event is looked for among the first crossings the path meets and,
 * only where none of them is the event and more lie beyond, among eight
 * times as many, with no count of them. */
export function nextEvent(machine: LoadedMachine, commit: LoadedCommit,
                          bank: Record<string, number>, inputId: string,
                          start: number, delta: number,
                          endpoint: number): LocatedEvent | null {
  if (COUNTING.counts !== null) count('next_event_calls');
  const jump = commit.jumps.get(inputId);
  if (jump === undefined || delta === 0) return null;
  const host: PathHost = machine;
  const standing: Record<string, number> = {};
  const steps: Record<string, number> = {};
  for (const id of commit.reads) {
    standing[id] = bank[id];
    steps[id] = 0;
  }
  standing[inputId] = start;
  steps[inputId] = delta;
  const final = { [inputId]: endpoint };

  const levelAt = (value: number): number => {
    if (COUNTING.counts !== null) count('level_evaluations');
    const values = { ...standing };
    values[inputId] = value;
    return evaluateExpression(host, commit.level, values);
  };
  const branchAt = (value: number): number =>
    branchOf(jump.primitive, levelAt(value));
  /** The branch at the fraction `t` of the path. */
  const branchOn = (t: number): number => {
    if (COUNTING.counts !== null) count('level_evaluations');
    return branchOf(jump.primitive, evaluateExpression(
      host, commit.level, alongTo(standing, steps, t, final)));
  };

  const direction = copySign(delta);
  const scale = Math.max(Math.abs(start), Math.abs(endpoint));
  const firstRising = (found: Crossing[]): LocatedEvent | null => {
    const edges = [0, ...found.map(([where]) => where), 1];
    for (let index = 0; index < found.length; index += 1) {
      const where = found[index][0];
      let before: number;
      if (where === 0) {
        // The path BEGINS on this surface, so there is no piece behind it
        // to read a branch from: the branch the request stands in is read
        // AT THE START, and the far side is asked for at the NEXT
        // REPRESENTABLE VALUE the path reaches. Where it differs, the
        // landing is that value and the surface is this request's first
        // event (ADR-128 closure 1). Where it reads the same branch,
        // either the machine already stands on the far side -- a request
        // resuming from its own landing -- and the surface is not this
        // request's, or the level's own arithmetic rounds that value back
        // onto the surface, and the far side lies further along: which of
        // the two is read where the path comes to its next crossing, or to
        // its end.
        before = branchAt(start);
        if (branchAt(nextAfter(start, direction > 0 ? Infinity : -Infinity))
            === before) {
          if (!mayLeave(jump, found[index][1], before, commit.either)) {
            continue;
          }
          const further = index + 1 === found.length ? branchAt(endpoint)
            : branchOn(edges[index + 2] / 2);
          if (further === before) continue;
        }
      } else if (index === 0) {
        // The piece before the first crossing opens where the path
        // RESUMED, so its branch is read there and nowhere between: a
        // crossing a few ulps past the start puts every point between
        // them on the far side, the step would read as not rising, and
        // the event would be lost.
        before = branchAt(start);
      } else {
        before = branchOn((edges[index] + where) / 2);
      }
      const star = where === 1 ? endpoint : start + delta * where;
      const landing = farSideOf(branchAt, before, star,
                                direction, () => unlandedEvent(commit, jump),
                                scale);
      if (direction * (landing - endpoint) > 0) {
        // The landing lies BEYOND this request's endpoint, which a STRICT
        // comparison reached exactly does: the crossing belongs to the
        // request whose PATH CONTAINS its landing, and that is the next
        // one, which begins on this surface and takes it at fraction zero.
        continue;
      }
      // RISING is read from the branch the path came from and the branch
      // AT THE LANDING -- which is the nearest point of the piece the path
      // is going into, and the only reading available where the crossing
      // is the request's own endpoint (design §6).
      // A switch of a motor's rate law fires on a change of branch either
      // way.
      const after = branchAt(landing);
      if (after > before || (commit.either && after !== before)) {
        return { where, landing };
      }
    }
    return null;
  };
  for (let many = FIRST; ; many *= FIRST) {
    const { found, complete } = located(host, machine, commit, jump,
                                        standing, steps, inputId, delta,
                                        final, many);
    const event = firstRising(found);
    if (event !== null || complete) return event;
  }
}

/** The shape of `expression` with the names of `moving` moving together
 * and every other name the document may read held, as the framework's
 * `_shape_of` reads it over `_standing_except_all`: derived from the
 * expressions the document publishes, so the shape a level takes when
 * several names move together needs nothing published for it. */
export function shapeAlong(machine: LoadedMachine, expression: string,
                           moving: ReadonlySet<string>): PathShape {
  const held = new Set<string>();
  for (const name of machine.declaredNames) {
    if (!moving.has(name)) held.add(name);
  }
  if (!moving.has(machine.own)) held.add(machine.own);
  for (const name of machine.placeholders.keys()) {
    if (!moving.has(name)) held.add(name);
  }
  return shapeOf(machine.nodeOf(expression), held, machine.bindings.roots());
}

/** The earliest RISING crossing of `commit`'s level on the rest of one
 * straight piece of a run, from `point` to `end`, along which every name
 * of `names` moves -- two or more, the clock among them when the piece
 * has duration (`Committing.next_event_joint`). `jump` is the level's
 * jump classified for that set of names.
 *
 * Landed in the CLOCK, the one parameter every moving name is a function
 * of: `landing` is the nearest representable instant on the far side,
 * every name read at that instant at its fraction of the piece from the
 * piece's own `first` point, and never behind `point` (`onward`). */
export function nextEventJoint(machine: LoadedMachine, commit: LoadedCommit,
                               jump: EventJump,
                               bank: Record<string, number>, first: Point,
                               point: Point, end: Point,
                               names: readonly string[]): LocatedEvent | null {
  if (COUNTING.counts !== null) count('next_event_calls');
  const host: PathHost = machine;
  const standing: Record<string, number> = {};
  const steps: Record<string, number> = {};
  const final: Record<string, number> = {};
  for (const id of commit.reads) {
    standing[id] = bank[id];
    steps[id] = 0;
  }
  for (const name of names) {
    standing[name] = point[name];
    steps[name] = end[name] - point[name];
    final[name] = end[name];
  }
  const start = point[CLOCK];
  const stop = end[CLOCK];

  const evaluated = (values: Record<string, number>): number => {
    if (COUNTING.counts !== null) count('level_evaluations');
    return branchOf(jump.primitive,
                    evaluateExpression(host, commit.level, values));
  };
  const branchAt = (instant: number): number => {
    const values = { ...standing };
    // Beyond the end the walk reads the line on, to find what lies there;
    // no landing is taken there.
    const line = atInstant(first, end, instant);
    const at = instant <= stop ? onward(line, point, end) : line;
    for (const name of names) values[name] = at[name];
    return evaluated(values);
  };
  /** The branch at the fraction `t` of the piece. */
  const branchOn = (t: number): number => {
    if (COUNTING.counts !== null) count('level_evaluations');
    return branchOf(jump.primitive, evaluateExpression(
      host, commit.level, alongTo(standing, steps, t, final)));
  };

  const firstRising = (found: Crossing[]): LocatedEvent | null => {
    const edges = [0, ...found.map(([where]) => where), 1];
    for (let index = 0; index < found.length; index += 1) {
      const where = found[index][0];
      let before: number;
      if (where === 0) {
        // The piece resumes ON this surface: the branch it stands in is
        // read where it resumed, and the far side asked for at the next
        // representable instant, or further along where that one still
        // rounds onto the surface, as in `nextEvent`.
        before = evaluated(standing);
        if (branchAt(nextAfter(start, Infinity)) === before) {
          if (!mayLeave(jump, found[index][1], before, commit.either)) {
            continue;
          }
          const further = index + 1 === found.length ? branchAt(stop)
            : branchOn(edges[index + 2] / 2);
          if (further === before) continue;
        }
      } else if (index === 0) {
        // The branch before the first crossing is read where the piece
        // resumed, and nowhere between there and it.
        before = evaluated(standing);
      } else {
        before = branchOn((edges[index] + where) / 2);
      }
      const star = where === 1 ? stop : start + (stop - start) * where;
      const landing = farSideOf(branchAt, before, star, 1,
                                () => unlandedEvent(commit, jump),
                                Math.max(Math.abs(start), Math.abs(stop)));
      // A strict surface reached exactly at the piece's end belongs to the
      // motion that carries past it.
      if (landing > stop) continue;
      const after = branchAt(landing);
      if (after > before || (commit.either && after !== before)) {
        return { where, landing };
      }
    }
    return null;
  };
  for (let many = FIRST; ; many *= FIRST) {
    const { found, complete } = located(
      host, machine, commit, jump, standing, steps, names.join(', '),
      end[CLOCK] - point[CLOCK], final, many);
    const event = firstRising(found);
    if (event !== null || complete) return event;
  }
}
