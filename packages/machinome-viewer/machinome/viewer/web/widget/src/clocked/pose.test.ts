/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A committed bank poses the geometry (ADR-046): the widget evaluates a
// part's placement from the scope one bank makes, its ids nested at every
// segment, the clock `time` among them.

import { describe, expect, it } from 'vitest';
import { clockedScope, posed } from './pose';
import { EMPTY_BINDINGS } from '../bindings';
import { evalExpr } from '../evaluator';
import { WidgetTree } from '../tree';
import type { ManifestNode } from '../types';

const bank = {
  units_entry: 1,
  'units.drum.turn': 36,
  'tens.drum.turn': 0,
};

describe('the scope a committed bank makes', () => {
  it('binds the bank nested at every segment, the clock among it', () => {
    const scope = clockedScope({ ...bank, time: 2.5 }, 0, EMPTY_BINDINGS);
    expect(scope.drivers).toEqual({
      units_entry: 1,
      units: { drum: { turn: 36 } },
      tens: { drum: { turn: 0 } },
      time: 2.5,
    });
    expect(scope.bindings).toBeUndefined();
  });

  it('resolves a three-segment coordinate id to its committed value', () => {
    const scope = clockedScope({ ...bank, time: 0 }, 0, EMPTY_BINDINGS);
    expect(evalExpr('(-1 * units.drum.turn)', scope)).toBe(-36);
    expect(evalExpr('time', scope)).toBe(0);
  });
});

describe('what a frame says moved', () => {
  const node = (name: string, expression: string): ManifestNode => ({
    name, type: 'AssemblyNode', color: null,
    operations: [['r', expression, [0, 0, 1]]],
  });

  const root: ManifestNode = {
    name: 'root', type: 'AssemblyNode', color: null, operations: [],
    children: [node('units', 'units.drum.turn'), node('tens', 'tens.drum.turn')],
  };

  it('re-evaluates only the parts that read a coordinate that moved', () => {
    const tree = new WidgetTree(root, '/', null, EMPTY_BINDINGS);
    tree.update(clockedScope({ ...bank, time: 0 }, 0, EMPTY_BINDINGS));
    const idle = tree.group.children[1].matrix.clone();
    const moving = tree.group.children[0].matrix.clone();

    const next = { ...bank, 'units.drum.turn': 72 };
    tree.update(clockedScope({ ...next, time: 0.1 }, 0, EMPTY_BINDINGS),
                posed(['units.drum.turn']));

    expect(tree.group.children[0].matrix.equals(moving)).toBe(false);
    expect(tree.group.children[1].matrix.equals(idle)).toBe(true);
    tree.dispose();
  });

  it('is a driver change set that never claims time moved', () => {
    expect(posed(['units.drum.turn']))
      .toEqual({ time: false, drivers: new Set(['units.drum.turn']) });
    expect(posed([])).toEqual({ time: false, drivers: new Set() });
  });
});
