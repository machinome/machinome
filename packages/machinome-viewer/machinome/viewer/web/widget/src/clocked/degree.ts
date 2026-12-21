/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Levels of degree two along a piece (the framework's `executor.py`:
// `_degree`, `_coefficients`, `_quadratic_root`, `_monotone`,
// `_first_exceeding`, `_quadratic_crossings`; its design section 6).
//
// A level is solved in closed form when it is of degree two in the
// fraction of a piece: a product of two names moving together. It is
// located by one square root per monotone stretch, the piece split at the
// parabola's vertex, then landed by the far-side walk: the square root
// only says where to start the walk, and never decides a landing.

import { structureOf, valueOf } from '../expressions';
import type { NodeId } from '../expressions';
import { surfacesOf } from '../run/jumps';
import type { PathHost, ProgramJump } from '../run/program';
import { nest } from '../run/scope';
import { COUNTING, count } from './counters';

/** The node a name resolves to through the document's bindings, or
 * `undefined` for a bank id. */
function bindingOf(host: PathHost, name: string): NodeId | undefined {
  return host.bindings.roots()?.get(name);
}

/** `expression`'s structural polynomial degree in the names of `moving`,
 * every other name a constant, or `null` where it is not a polynomial in
 * them: a sum, a difference, a negation, a product and a division by a
 * constant combine degrees; anything else over a moving name is not a
 * polynomial. Every binding it reads is read through. */
export function degreeOf(host: PathHost, expression: string,
                         moving: ReadonlySet<string>): number | null {
  const memo = new Map<NodeId, number | null>();
  const visit = (id: NodeId): number | null => {
    const kept = memo.get(id);
    if (kept !== undefined) return kept;
    const node = structureOf(id);
    let found: number | null;
    if (node.kind === 'const') {
      found = typeof node.value === 'number' ? 0 : null;
    } else if (node.kind === 'name') {
      const binding = bindingOf(host, node.name as string);
      found = binding !== undefined ? visit(binding)
        : (moving.has(node.name as string) ? 1 : 0);
    } else {
      const children = node.children.map(visit);
      if (children.some((child) => child === null)) {
        found = null;
      } else if (children.every((child) => child === 0)) {
        found = 0;
      } else if (node.kind === 'unary' && node.op === '-') {
        found = children[0];
      } else if (node.kind === 'binary' && (node.op === '+' || node.op === '-')) {
        found = Math.max(children[0] as number, children[1] as number);
      } else if (node.kind === 'binary' && node.op === '*') {
        found = (children[0] as number) + (children[1] as number);
      } else if (node.kind === 'binary' && node.op === '/'
                 && children[1] === 0) {
        found = children[0];
      } else {
        found = null;
      }
    }
    memo.set(id, found);
    return found;
  };
  return visit(host.nodeOf(expression));
}

type Coefficients = [number, number, number];

/** `[c0, c1, c2]` of `expression` along a piece of fraction `s`, every
 * name at `standing[name] + steps[name] * s`. Called only on a level
 * `degreeOf` classified as two or less, so a node it does not expand
 * reads no moving name and is its one value. */
export function coefficientsOf(host: PathHost, expression: string,
                               standing: Record<string, number>,
                               steps: Record<string, number>): Coefficients {
  const memo = new Map<NodeId, Coefficients>();
  const scope = {
    time: 0, drivers: nest(standing), bindings: host.bindings.roots(),
    profiles: host.profiles,
  };
  const visit = (id: NodeId): Coefficients => {
    const kept = memo.get(id);
    if (kept !== undefined) return kept;
    const node = structureOf(id);
    let found: Coefficients;
    if (node.kind === 'const') {
      found = [Number(node.value), 0, 0];
    } else if (node.kind === 'name'
               && bindingOf(host, node.name as string) === undefined) {
      const name = node.name as string;
      found = [standing[name], steps[name] ?? 0, 0];
    } else if (node.kind === 'name') {
      found = visit(bindingOf(host, node.name as string) as NodeId);
    } else {
      const parts = node.children.map(visit);
      if (node.kind === 'unary' && node.op === '-') {
        const [a] = parts;
        found = [-a[0], -a[1], -a[2]];
      } else if (!(node.kind === 'binary'
                   && ['+', '-', '*', '/'].includes(node.op as string))) {
        found = [Number(valueOf(id, scope)), 0, 0];
      } else if (node.op === '+') {
        const [a, b] = parts;
        found = [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
      } else if (node.op === '-') {
        const [a, b] = parts;
        found = [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
      } else if (node.op === '*') {
        const [a, b] = parts;
        found = [a[0] * b[0], a[0] * b[1] + a[1] * b[0],
                 a[0] * b[2] + a[1] * b[1] + a[2] * b[0]];
      } else {
        const [a, b] = parts;
        found = [a[0] / b[0], a[1] / b[0], a[2] / b[0]];
      }
    }
    memo.set(id, found);
    return found;
  };
  return visit(host.nodeOf(expression));
}

/** `math.copysign(magnitude, sign)`. */
function withSignOf(magnitude: number, sign: number): number {
  return (sign < 0 || Object.is(sign, -0)) ? -magnitude : magnitude;
}

/** The root of `c2 s^2 + c1 s + c0` in `[low, high]`, a stretch on which
 * the polynomial is monotone: one square root, in the form of the two
 * roots that cancels nothing. Where rounding puts it an ulp or two
 * outside the stretch, the nearest candidate, clamped: the root only says
 * where to start the far-side walk, which lands the event. */
export function quadraticRoot(c2: number, c1: number, c0: number,
                              low: number, high: number): number {
  if (COUNTING.counts !== null) count('quadratic_solves');
  let found: number;
  if (c2 === 0) {
    found = -c0 / c1;
  } else {
    const disc = c1 * c1 - 4 * c2 * c0;
    const root = disc > 0 ? Math.sqrt(disc) : 0;
    const q = -0.5 * (c1 + withSignOf(root, c1));
    const candidates = q !== 0 ? [q / c2, c0 / q] : [-c1 / (2 * c2)];
    const inside = candidates.filter((s) => low <= s && s <= high);
    if (inside.length > 0) {
      found = inside[0];
    } else {
      const distance = (s: number): number =>
        Math.min(Math.abs(s - low), Math.abs(s - high));
      found = candidates[0];
      for (const s of candidates) {
        if (distance(s) < distance(found)) found = s;
      }
    }
  }
  return Math.min(Math.max(found, low), high);
}

/** `[low, high]` split at the parabola's vertex where it lies inside, so
 * each stretch is monotone. */
export function monotone(c2: number, c1: number, low: number,
                         high: number): number[] {
  if (c2 !== 0) {
    const vertex = -c1 / (2 * c2);
    if (low < vertex && vertex < high) return [low, vertex, high];
  }
  return [low, high];
}

/** The first fraction in `[low, high]` at which `c2 s^2 + c1 s + c0` is
 * positive, or `null`: the first monotone stretch whose right end is
 * positive holds it. */
export function firstExceeding(c2: number, c1: number, c0: number,
                               low: number, high: number): number | null {
  const edges = monotone(c2, c1, low, high);
  for (let at = 0; at < edges.length - 1; at += 1) {
    const a = edges[at];
    const b = edges[at + 1];
    if (c0 + b * (c1 + b * c2) > 0) {
      if (c0 + a * (c1 + a * c2) > 0) return a;
      return quadraticRoot(c2, c1, c0, a, b);
    }
  }
  return null;
}

/** The surfaces a level of degree two meets on the piece, as
 * `[fraction, level]` in path order, and whether every surface of the
 * piece is among them: the left end exclusive and the right end
 * inclusive, the piece split at the parabola's vertex so each stretch is
 * monotone and holds each surface at most once. `firstOf` gives the first
 * `many` surfaces a stretch meets (a run's); where it is `null` every
 * surface is taken, refused past the machine's `max_crossings`. */
export function quadraticCrossings(
  host: PathHost, jump: ProgramJump, level: string,
  standing: Record<string, number>, steps: Record<string, number>,
  refuse: (count: number | null) => never,
  firstOf: ((low: number, high: number, many: number) =>
    { levels: number[]; complete: boolean }) | null,
  first: number | null,
): { found: [number, number][]; complete: boolean } {
  const [c0, c1, c2] = coefficientsOf(host, level, standing, steps);
  const edges = monotone(c2, c1, 0, 1);
  const found: [number, number][] = [];
  let complete = true;
  for (let at = 0; at < edges.length - 1; at += 1) {
    const low = edges[at];
    const high = edges[at + 1];
    if (COUNTING.counts !== null) count('level_evaluations', 2);
    const below = c0 + low * (c1 + low * c2);
    const above = c0 + high * (c1 + high * c2);
    if (above === below || !complete) continue;
    let levels: number[];
    if (firstOf === null || first === null) {
      levels = surfacesOf(jump, below, above, true, host.limits, refuse);
    } else {
      ({ levels, complete } = firstOf(below, above, first + 1));
    }
    for (const surface of levels) {
      if (surface === below) continue;
      found.push([quadraticRoot(c2, c1, c0 - surface, low, high), surface]);
    }
  }
  return { found: [...found].sort((a, b) => a[0] - b[0]), complete };
}
