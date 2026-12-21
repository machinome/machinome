/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// OpenSpec `read-a-conditional`: the framework's `machinome.math.when`
// publishes the language's own conditional, `(C ? A : B)`, its condition
// always a comparison, in a document of version 15 (machinome
// `choose-by-a-condition`). The originating project is the Pobeda car,
// whose seat, gear selector and hand brake bound by state and whose lamps
// choose their colour by state.
//
// What a producer value cannot pin (design Decision 4): a side NOT chosen
// that divides by zero or takes the root of a negative, directly and
// through `bindings`, through the walk and through a pose the flat pass
// serves, and a conditional nested in a side and in a condition. The
// walk evaluates only the chosen side and the flat pass covers no
// conditional; this file holds both to it. Then the reader: a conditional
// is read in a document of the one form.

import * as THREE from 'three';
import { afterEach, describe, expect, it, vi } from 'vitest';

const { loadAsync } = vi.hoisted(() => ({
  loadAsync: vi.fn(() => Promise.resolve(new THREE.BoxGeometry())),
}));

vi.mock('three/examples/jsm/loaders/STLLoader.js', () => ({
  STLLoader: class { loadAsync = loadAsync; },
}));

import { evalExpr } from './evaluator';
import type { EvalScope } from './evaluator';
import { FLAT_PASS, flatPassMetrics, flatPassServes, prepare } from './expressions';
import { bindingTable } from './bindings';
import { WidgetTree } from './tree';
import { assertRenderable } from './viewer';
import type { Manifest, ManifestNode } from './types';

const DEFAULT_MINIMUM = 1_000;

afterEach(() => {
  FLAT_PASS.minimumBindings = DEFAULT_MINIMUM;
});

const table = (entries: { name: string; expression: string }[]) =>
  bindingTable({ bindings: entries, drivers: { x: {} } } as unknown as Manifest,
               '/conditional.json');

const scopeOf = (x: number, entries: { name: string; expression: string }[] = []):
  EvalScope => {
  const bound = table(entries);
  return { time: 0, drivers: { x }, get bindings() { return bound.roots(); } };
};

// The two published shapes of one choice: the side written in place, and
// the side published once in `bindings` and named, as the producer does
// for a subexpression it shares.
const DIVIDE = { inline: '((x != 0) ? (1 / x) : 7)',
                 shared: '((x != 0) ? _d : 7)', entries: [{ name: '_d', expression: '(1 / x)' }] };
const ROOT = { inline: '((x > 0) ? sqrt(x) : 0)',
               shared: '((x > 0) ? _r : 0)', entries: [{ name: '_r', expression: 'sqrt(x)' }] };
const ARCSINE = { inline: '((x <= 1) ? asin(x) : 90)',
                  shared: '((x <= 1) ? _a : 90)', entries: [{ name: '_a', expression: 'asin(x)' }] };

describe('a side not chosen, through the walk', () => {
  it.each([
    ['divides by zero', DIVIDE, 0, 7, 2, 0.5],
    ['takes the root of a negative', ROOT, -4, 0, 4, 2],
    ['takes the arcsine of two', ARCSINE, 2, 90, 0.5, 30],
  ])('%s: the chosen side, and only it, is the value', (_what, form, away, kept, chosen, value) => {
    // Not chosen: the other side's value, exactly, whatever the side not
    // chosen would have given (Infinity, NaN).
    expect(evalExpr(form.inline, scopeOf(away))).toBe(kept);
    expect(evalExpr(form.shared, scopeOf(away, form.entries))).toBe(kept);
    // Chosen: its own value, so the side is really read when it counts.
    expect(evalExpr(form.inline, scopeOf(chosen))).toBeCloseTo(value, 12);
    expect(evalExpr(form.shared, scopeOf(chosen, form.entries))).toBeCloseTo(value, 12);
  });

  it('a conditional nested in a side chooses at both levels', () => {
    const nested = '((x > 0) ? ((x > 5) ? (1 / (x - 10)) : sqrt(x)) : (1 / x))';
    expect(evalExpr(nested, scopeOf(4))).toBe(2);
    expect(evalExpr(nested, scopeOf(20))).toBeCloseTo(0.1, 12);
    // x = 10 would divide by zero in the inner chosen side: the value is
    // what that side gives, Infinity, and nothing hides it.
    expect(evalExpr(nested, scopeOf(10))).toBe(Infinity);
    // x = 0 chooses the outer otherwise, which divides by zero: the
    // inner sides are not read.
    expect(evalExpr(nested, scopeOf(0))).toBe(Infinity);
    expect(evalExpr(nested, scopeOf(-2))).toBe(-0.5);
  });

  it('a conditional nested in a condition is read as the comparison it chooses', () => {
    const inCondition = '((((x > 0) ? (x > 5) : (x < -5))) ? 10 : sqrt(-1 - x))';
    expect(evalExpr(inCondition, scopeOf(6))).toBe(10);
    expect(evalExpr(inCondition, scopeOf(-6))).toBe(10);
    // Neither inner comparison holds: the outer otherwise is chosen.
    expect(evalExpr(inCondition, scopeOf(-3))).toBe(Math.sqrt(2));
  });
});

const leaf = (operations: ManifestNode['operations']): ManifestNode => ({
  name: 'seat', type: 'part', color: '#cc4444', operations,
  model: 'seat.stl', mtime: 1,
});

const root = (children: ManifestNode[]): ManifestNode => ({
  name: 'root', type: 'assembly', color: null, operations: [], children,
});

describe('a side not chosen, through a pose the flat pass serves', () => {
  it.each([
    ['divides by zero', DIVIDE, 0, 7, 2, 0.5],
    ['takes the root of a negative', ROOT, -4, 0, 4, 2],
    ['takes the arcsine of two', ARCSINE, 2, 90, 0.5, 30],
  ])('%s: the tree is posed at the chosen side and nothing throws', async (_what, form, away, kept, chosen, value) => {
    FLAT_PASS.minimumBindings = 0;
    const bound = table(form.entries);
    const tree = new WidgetTree(root([leaf([['t', [form.shared, form.inline, '0']]])]),
                                '/build/', null, bound);
    await tree.loaded;
    const pose = (x: number): EvalScope =>
      ({ time: 0, drivers: { x }, get bindings() { return bound.roots(); } });
    const runs = flatPassMetrics().runs;
    tree.update(pose(chosen));
    const place = tree.children[0].group.matrix.elements;
    expect(place[12]).toBeCloseTo(value, 12);
    expect(place[13]).toBeCloseTo(value, 12);
    // The pose that leaves the side not chosen outside its domain.
    tree.update(pose(away), { time: false, drivers: new Set(['x']) });
    expect(place[12]).toBe(kept);
    expect(place[13]).toBe(kept);
    // The flat pass ran and served the side's entry (which holds Infinity
    // or NaN), and the conditional above it was walked.
    expect(flatPassMetrics().runs).toBeGreaterThan(runs);
    expect(flatPassServes(prepare(form.entries[0].name))).toBe(true);
    expect(flatPassServes(prepare(form.shared))).toBe(false);
    tree.dispose();
  });
});

// ---------------------------------------------------------------------
// The reader.
// ---------------------------------------------------------------------

const MACHINE = { identity: 'conditional', clock: 'time', own: '_own', commits: [], bounds: [],
                  limits: { crossing_tolerance: 1e-12, max_crossings: 1000 }, rates: [], plays: [] };
/** A document over one driver, `x`, with what the test gives it. */
const posed = (version: number, operation: string,
               bindings: { name: string; expression: string }[] = []): Manifest => ({
  format: 'machinome-export', version,
  drivers: { x: { default: 0, range: [-10, 10], unit: null, scale: null, dtype: null } },
  states: {}, instructions: {}, machine: MACHINE,
  ...(bindings.length > 0 ? { bindings } : {}),
  root: root([leaf([['t', [operation, '0', '0']]])]),
} as unknown as Manifest);

// Only the one form is read: a conditional stands in any of its
// expressions, and a document declaring an earlier version is refused for
// its version before any expression is read (`document.test.ts`).
describe('a conditional is read in a document of the one form', () => {
  it('in an operation, a bindings entry an operation names, and a colour condition', () => {
    expect(() => assertRenderable(posed(17, '((x > 0) ? 1 : 0)'), '/m.json')).not.toThrow();
    const shared = [{ name: '_c', expression: '((x > 0) ? 1 : 0)' }];
    expect(() => assertRenderable(posed(17, '(_c + 1)', shared), '/m.json')).not.toThrow();
    const lamp = posed(17, 'x');
    lamp.root.children![0].color = { when: '((x > 0) ? 1 : 0)', on: '#ffe684', off: '#b4b1a4' } as never;
    expect(() => assertRenderable(lamp, '/lamp.json')).not.toThrow();
  });

  it('a text holding ? that does not parse is refused by its own reading, not as a conditional', () => {
    // The decision is the parsed node kind, never the character: a `?`
    // that is not a conditional's is left to the reading that names what
    // is wrong with the text.
    const broken = '((x > 0) ? 1)';
    let refusal: unknown = null;
    try {
      assertRenderable(posed(17, broken), '/m.json');
    } catch (error) {
      refusal = error;
    }
    expect(refusal).toBeInstanceOf(Error);
    expect((refusal as Error).message).not.toMatch(/holds the conditional/);
    // The parser's own words: a conditional's `:` is missing.
    expect((refusal as Error).message).toMatch(/^Expected : at index 12/);
  });
});
