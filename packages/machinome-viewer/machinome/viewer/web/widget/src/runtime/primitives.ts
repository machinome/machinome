/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The primitives a level is located, solved and landed by, and the one
// place a published expression is evaluated: a jump's branch on a piece,
// its surfaces between two values of its level, the cuts a kinked level
// makes, the float primitives the far-side landing is defined in, and the
// walk that lands a value on the far side of a surface
// (`simulation/program.py`'s `_branch_of`, `_surfaces`, `_deduplicated`,
// `_merged`, `_KinkCuts`, `_on_surface` and `far_side_of`, reproduced
// function for function).

import type { BindingTable } from '../bindings';
import { KeptValues, withExpressions } from '../expressions';
import type { KinkLevel, NodeId, PathShape } from '../expressions';

/** A law cannot be compiled into the running program, or cannot be
 * integrated over a tick: its level quantity meets a division by zero
 * somewhere on the tick's path, or a jump carries nowhere to keep its
 * history. The tick committed nothing. */
export class UnsupportedLaw extends Error {
  readonly kind = 'law';
}

export class TooManyCrossings extends Error {
  readonly kind = 'crossings';
}

/** A self-read cut placed the driven coordinate NOWHERE
 * (`simulation/program.py`'s `LandingInvariantError`).
 *
 * The landing is bracketed by stepping out from the segment's own
 * arithmetic with the stride doubling from one ulp, and 200 doublings
 * cover every distance a double can express. A cut exists because the
 * level crossed the surface, so the branch differs somewhere on either
 * side of it and a bracket is found by construction. This is therefore a
 * broken invariant of the run rather than a dt that is too coarse -- the
 * `StopInvariantError` it is modelled on says the same of a stop -- and
 * it is raised rather than committing a value the design says is never
 * committed. The tick committed nothing. */
export class LandingInvariantError extends Error {
  readonly kind = 'landing';
}

/** The ten jump primitives a published plan may name (design §4 item 8).
 * This list is the engine's forward-compatibility seam: a framework
 * that grows an eleventh inside version 5 is refused rather than
 * integrated with a branch rule this engine invented. */
export const JUMP_PRIMITIVES = [
  'floor', 'ceil', 'sign', '%', '<', '<=', '>', '>=', '==', '!=',
] as const;

export type JumpPrimitive = typeof JUMP_PRIMITIVES[number];

export interface ProgramJump {
  name: string;
  primitive: JumpPrimitive;
  level: string;
  affine: boolean;
  /** This LEVEL quantity's shape along the path, DERIVED at load from
   * the published expression (openspec `solve-at-the-kink`, design D1).
   * The published `affine` flag above is two-valued and says nothing
   * about a quantity that is not affine; this says whether it is
   * PIECEWISE affine, and so solvable at its own kinks. */
  shape: PathShape;
  /** The kinks of that level, in the expression's own postorder --
   * `null` unless `shape` is `'kinked'`. */
  kinks: readonly KinkLevel[] | null;
}

export interface ProgramPlan {
  skeleton: string;
  jumps: ProgramJump[];
  /** The SKELETON's shape along the path, derived at load under this
   * plan's own jump names as the constants (design D1). */
  shape: PathShape;
  /** The skeleton's kinks -- `null` unless `shape` is `'kinked'`. */
  kinks: readonly KinkLevel[] | null;
}

export interface ProgramLimits {
  crossingTolerance: number;
  subdivisions: number;
  bisectionRounds: number;
  maxCrossings: number;
  agreement: number;
}

/** As much of a loaded document as the PATH primitives need: the level
 * limits, the bindings table an expression resolves through, and the
 * interned root of one published expression. */
export interface PathHost {
  limits: ProgramLimits;
  bindings: BindingTable;
  /** One interned root per published expression, re-prepared when the
   * shared store's generation moves (design D12). */
  nodeOf(expression: string): NodeId;
}

/** What each machine's expressions keep between two evaluations
 * (`KeptValues`), as long as the machine is held. */
const KEPT = new WeakMap<PathHost, KeptValues>();

/** One node of the document's graph over one set of values: the one place
 * the runtime reads a value of an expression.
 *
 * An expression is never answered from values other than the ones handed
 * here. A scope kept and changed between two evaluations would let the
 * shared pass answer the PREVIOUS evaluation's numbers, silently and
 * everywhere, so no scope is kept: `KeptValues` reads each name of the
 * expression from `values` at every call, and keeps a node only while the
 * names it reads are read as the same values. */
export function evaluateNode(program: PathHost, id: NodeId,
                             values: Record<string, number>): number {
  let kept = KEPT.get(program);
  if (kept === undefined) {
    kept = new KeptValues();
    KEPT.set(program, kept);
  }
  return Number(kept.valueOf(id, values, program.bindings.roots()));
}

/** One published expression, evaluated over one set of values.
 *
 * `values` carries the names this expression may read: an edge's sources
 * and, inside a jump plan, that plan's branch placeholders. A binding
 * name resolves through the document's own table, lazily, where it is
 * read -- which is why a table carrying a placeholder-bearing entry (a
 * shape the ratified bindings requirement does not describe; design §15
 * finding 2) costs this viewer nothing. */
export function evaluateExpression(
  program: PathHost,
  expression: string,
  values: Record<string, number>,
): number {
  return withExpressions(
    () => evaluateNode(program, program.nodeOf(expression), values));
}

/** A KINK's LEVEL QUANTITY at one point of the path: `x` for `abs(x)`
 * and `a - b` for `min(a, b)` and `max(a, b)`, the subtraction taken of
 * two evaluations of the SAME DAG rather than of a minted node
 * (openspec `solve-at-the-kink`, design D2; `_kink_level`).
 *
 * Here beside `evaluateExpression`, on the PLAIN evaluator, as the
 * producer left `_KinkCuts` on `GraphValue.evaluate` (design D5). */
export function kinkLevel(program: PathHost, kink: KinkLevel,
                          values: Record<string, number>): number {
  return withExpressions(() => {
    kink = kink.current?.() ?? kink;
    const a = evaluateNode(program, kink.a, values);
    if (kink.b === null) return a;
    return a - evaluateNode(program, kink.b, values);
  });
}

/** A whole number, never a NEGATIVE zero: the producer's `math.floor`,
 * `math.ceil` and `math.trunc` return Python ints, which have no signed
 * zero, and `float(0)` is +0.0. */
function whole(value: number): number {
  return value === 0 ? 0 : value;
}

const COMPARISONS: Record<string, (level: number) => boolean> = {
  '<': (level) => level < 0,
  '<=': (level) => level <= 0,
  '>': (level) => level > 0,
  '>=': (level) => level >= 0,
  '==': (level) => level === 0,
  '!=': (level) => level !== 0,
};

/** What a jump reads on a piece whose level quantity sits at `level`. */
export function branchOf(primitive: JumpPrimitive, level: number): number {
  if (primitive === 'floor') return whole(Math.floor(level));
  if (primitive === 'ceil') return whole(Math.ceil(level));
  // The producer's `(x > 0) - (x < 0)`, which is 0 at negative zero
  // where a runtime's own sign function answers -0.
  if (primitive === 'sign') {
    return (level > 0 ? 1 : 0) - (level < 0 ? 1 : 0);
  }
  // Not a constant but the integer QUOTIENT: with `q` fixed the node
  // reads `a - q * b`, which is continuous in `t`.
  if (primitive === '%') return whole(Math.trunc(level));
  return COMPARISONS[primitive](level) ? 1 : 0;
}

// ---------------------------------------------------------------------
// The float primitives the far-side landing is defined in terms of
// (design D3). `math.ulp`, `math.nextafter` and `math.copysign` have no
// JavaScript equivalents, so `_ordinal`/`_from_ordinal` are reproduced
// over a `Float64Array`/`BigInt64Array` view of the same eight bytes and
// the other three are built on them. `BigInt` rather than `number`
// because the ordinal range is the whole of int64 and `2**63` is not
// exactly representable as a double.
// ---------------------------------------------------------------------

const BYTES = new ArrayBuffer(8);
const AS_FLOAT = new Float64Array(BYTES);
const AS_BITS = new BigInt64Array(BYTES);
const TWO_63 = 2n ** 63n;

/** A float as the integer its bits order by, so two floats can be
 * bisected in FLOAT space: adjacent floats differ by one here, at any
 * magnitude, with no tolerance anywhere, and `-0` maps to the same
 * ordinal `0` as `+0`. */
export function ordinalOf(value: number): bigint {
  AS_FLOAT[0] = value;
  const bits = AS_BITS[0];
  return bits >= 0n ? bits : -TWO_63 - bits;
}

export function fromOrdinal(whole: bigint): number {
  AS_BITS[0] = whole < 0n ? -TWO_63 - whole : whole;
  return AS_FLOAT[0];
}

/** The distance from `value` to the next representable float away from
 * zero -- `math.ulp`. */
export function ulpOf(value: number): number {
  const magnitude = Math.abs(value);
  return fromOrdinal(ordinalOf(magnitude) + 1n) - magnitude;
}

/** The next representable float after `x` in the direction of `y` --
 * `math.nextafter`. */
export function nextAfter(x: number, y: number): number {
  if (x === y) return y;
  return fromOrdinal(ordinalOf(x) + (y > x ? 1n : -1n));
}

/** `math.copysign(1.0, value)`: -1 for a negative, NEGATIVE ZERO
 * included. */
export function copySign(value: number): number {
  return (value < 0 || Object.is(value, -0)) ? -1 : 1;
}

export function noLevel(primitive: string, described: string,
                        coordinate: string, reason?: string): UnsupportedLaw {
  const what = reason ?? (primitive === '%'
    ? 'a divisor of zero' : 'a division by zero in its level quantity');
  return new UnsupportedLaw(
    `${described}: its ${primitive} meets ${what} somewhere on this tick's ` +
    'path, so there is no level quantity to locate a crossing on. The tick ' +
    `committed nothing and ${coordinate} stands where it stood: state the ` +
    'relation so the divisor never reaches zero.');
}

/** The sources at `t` along a straight path. At `t === 1` this is
 * exactly `start + delta`, the same float the caller computed, because it
 * is the same arithmetic. */
export function along(start: Record<string, number>,
                      delta: Record<string, number>,
                      t: number): Record<string, number> {
  const values: Record<string, number> = {};
  for (const name of Object.keys(start)) {
    values[name] = start[name] + (delta[name] ?? 0) * t;
  }
  return values;
}

/** A jump's surfaces between two values of its level quantity. */
export function surfacesOf(
  jump: ProgramJump, low: number, high: number, inclusive: boolean,
  limits: ProgramLimits, refuse: (count: number | null) => never,
): number[] {
  if (jump.primitive === 'sign' || jump.primitive in COMPARISONS) {
    const first = low <= high ? low : high;
    const last = low <= high ? high : low;
    if ((first < 0 && 0 < last) || (inclusive && first <= 0 && 0 <= last)) {
      return [0];
    }
    return [];
  }
  const first = low <= high ? low : high;
  const last = low <= high ? high : low;
  if (!Number.isFinite(first) || !Number.isFinite(last)) {
    refuse(null);
  }
  const span = Math.ceil(last) - Math.floor(first) - 1;
  if (span > limits.maxCrossings) {
    refuse(span);
  }
  const levels: number[] = [];
  if (inclusive) {
    for (let whole = Math.floor(first); whole <= Math.ceil(last); whole += 1) {
      if (first <= whole && whole <= last) levels.push(whole);
    }
  } else {
    for (let whole = Math.floor(first) + 1; whole < Math.ceil(last);
         whole += 1) {
      if (first < whole && whole < last) levels.push(whole);
    }
  }
  if (jump.primitive === '%') {
    // `fmod` is `a - b * trunc(a / b)`, and `trunc` is zero on the whole
    // of (-1, 1): the operator is CONTINUOUS where `a / b` crosses zero
    // and jumps only at a nonzero integer of it.
    return levels.filter((level) => level !== 0);
  }
  return levels;
}

/** One entry per surface actually reached: a crossing that falls on a
 * sub-interval boundary is located twice, from either side. */
export function deduplicated(found: [number, number][],
                             tolerance: number): [number, number][] {
  const ordered = [...found].sort(
    (a, b) => (a[0] - b[0]) || (a[1] - b[1]));
  const kept: [number, number][] = [];
  for (const entry of ordered) {
    const last = kept[kept.length - 1];
    if (last !== undefined && last[1] === entry[1]
        && entry[0] - last[0] <= tolerance) {
      continue;
    }
    kept.push(entry);
  }
  return kept;
}

/** The partition with `found` folded in: two cuts closer than the
 * tolerance are ONE, and the partition always ends at exactly `end` --
 * 1 for a tick's own partition, and the stretch's own right end for the
 * kink breakpoints located INSIDE one piece of it (openspec
 * `solve-at-the-kink`, design D2). */
export function merged(cuts: number[], found: number[],
                       tolerance: number, end = 1): number[] {
  const ordered = [...cuts, ...found].sort((a, b) => a - b);
  const kept = [ordered[0]];
  for (const where of ordered.slice(1)) {
    if (where - kept[kept.length - 1] > tolerance) kept.push(where);
  }
  kept[kept.length - 1] = end;
  return kept;
}

/** The breakpoints STRICTLY INSIDE `[left, right]`, sorted and merged,
 * where `level(kink, t)` gives that kink's level quantity at `t`. */
export function kinkBreaks(kinks: readonly KinkLevel[],
                           level: (kink: KinkLevel, t: number) => number,
                           left: number, right: number,
                           tolerance: number): number[] {
  let cuts = [left, right];
  for (const one of kinks) {
    const found: number[] = [];
    for (let at = 0; at < cuts.length - 1; at += 1) {
      const lowT = cuts[at];
      const highT = cuts[at + 1];
      const low = level(one, lowT);
      const high = level(one, highT);
      if (high === low || !Number.isFinite(low) || !Number.isFinite(high)) {
        // A level that does not MOVE over a sub-interval reaches nothing
        // inside it -- the same statement `Walk.searched` makes of a
        // jump level.
        continue;
      }
      if (!(Math.min(low, high) < 0 && 0 < Math.max(low, high))) continue;
      const where = lowT + (highT - lowT) * (0 - low) / (high - low);
      if (lowT < where && where < highT) found.push(where);
    }
    if (found.length > 0) cuts = merged(cuts, found, tolerance, right);
  }
  return cuts.slice(1, -1);
}

/** How far the bracket for a far-side landing is grown, in doublings of
 * one ulp. `_WALK_STRIDES`: 200 doublings cover every distance a double
 * can express. */
const WALK_STRIDES = 200;

/** Whether a jump node's level sits EXACTLY on one of its surfaces
 * (`_on_surface`).
 *
 * Asked only at a piece's LEFT END under a self-read, where the value is
 * the coordinate's own retained one and the question is which branch the
 * piece begins under -- never of a midpoint, which is a point genuinely
 * inside its piece. */
export function onSurface(jump: ProgramJump, level: number): boolean {
  if (jump.primitive === 'sign' || jump.primitive in COMPARISONS) {
    return level === 0;
  }
  if (!Number.isFinite(level)) return false;
  // `%` is continuous where `a / b` crosses zero, so zero is not one of
  // its surfaces.
  if (jump.primitive === '%' && level === 0) return false;
  return level === Math.floor(level);
}

/** Python's `//` on two integers: FLOOR, where BigInt `/` truncates
 * toward zero. The two differ for a negative odd sum, which is every
 * other bisection round on a negative coordinate. */
function halved(sum: bigint): bigint {
  const quotient = sum / 2n;
  return (sum < 0n && quotient * 2n !== sum) ? quotient - 1n : quotient;
}

/** The nearest representable value on the FAR side of a surface
 * (`simulation/program.py`'s `far_side_of`).
 *
 * `branchAt(value)` reads the jump node's branch at one value of the
 * quantity being landed; `near` is the branch on the side the value came
 * from; `direction` is the sign of its travel; `unlanded` builds the
 * invariant error for a bracket that cannot be found.
 *
 * Membership of a value in the far side is decided by EVALUATING the
 * branch there, never by comparing the value to the surface: a solved
 * value at which the branch has already changed IS the landing, a strict
 * comparison against a representable threshold lands on the next value
 * beyond it, and a non-strict one lands on the threshold itself. The
 * bisection runs in FLOAT ORDINAL space, so adjacent floats differ by
 * one at any magnitude and no tolerance is involved.
 *
 * `scale` is the SEGMENT the landing sits on -- the largest magnitude
 * among the ends of the path being walked -- and it sizes the first step
 * of the bracket search, together with the landed value's own. The step
 * must be a distance THIS segment can express: the ulp of a value that
 * happens to be `0.0` is a denormal, and two hundred doublings of it
 * reach about 1e-263, which is no distance at all on a segment a
 * millimetre long. Scaling by the segment rather than by the landed
 * value alone is what lets a bank standing at exactly zero report its
 * stop instead of raising a broken invariant (machinome ADR-128,
 * closure 2). A caller that passes no `scale` keeps the value's own ulp.
 *
 * The event solver and the clip land by this one walk (the framework's
 * `far_side_of`). */
export function farSideOf(branchAt: (value: number) => number, near: number,
                          ownStar: number, direction: number,
                          unlandedError: () => Error, scale = 0): number {
  const step = ulpOf(Math.max(Math.abs(ownStar), Math.abs(scale)));
  let inside: number | null;
  let far: number | null;
  if (branchAt(ownStar) !== near) {
    // The segment's arithmetic already landed PAST the surface, which
    // it does about as often as it lands short, so the bracket is
    // sought in both directions.
    far = ownStar;
    inside = null;
    for (let power = 0; power < WALK_STRIDES; power += 1) {
      const candidate = ownStar - direction * step * (2 ** power);
      if (branchAt(candidate) === near) {
        inside = candidate;
        break;
      }
    }
    if (inside === null) {
      // Unreachable by construction, and loud rather than silent
      // because of it: the cut exists because the level crossed this
      // surface, so the branch differs somewhere on either side of it,
      // and 200 doublings of a ulp cover every distance a double
      // expresses. NO TEST CAN REACH THIS; committing `ownStar`
      // instead would commit a value the design says is never
      // committed.
      throw unlandedError();
    }
  } else {
    inside = ownStar;
    far = null;
    for (let power = 0; power < WALK_STRIDES; power += 1) {
      const candidate = ownStar + direction * step * (2 ** power);
      if (branchAt(candidate) !== near) {
        far = candidate;
        break;
      }
    }
    if (far === null) {
      throw unlandedError();
    }
  }
  let low = ordinalOf(inside);
  let high = ordinalOf(far);
  for (;;) {
    const span = high - low;
    if ((span < 0n ? -span : span) <= 1n) break;
    const middle = halved(low + high);
    if (branchAt(fromOrdinal(middle)) === near) low = middle;
    else high = middle;
  }
  return fromOrdinal(high);
}
