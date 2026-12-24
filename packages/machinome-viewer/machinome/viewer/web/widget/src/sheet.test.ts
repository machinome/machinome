/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A sheet of cloth is a flexible part like any other: molejo reads its
// document and this package does not. What is held here is that nothing on
// the way asks for a sweep. A sheet came with molejo 0.3.

import * as THREE from 'three';
import * as molejo from 'molejo';
import { describe, expect, it } from 'vitest';

import { WidgetTree } from './tree';
import { ManifestNode } from './types';

const P = (param: string) => ({ param });

// `tests/flexible_project/sail.py` as the producer serializes it.
const SAIL = {
  molejo: '0.3',
  sheet: {
    points: [
      [[0, -20, 0], [0, 0, 0], [0, 20, 0]],
      [[3, -20, -10], [5, 0, -10], [3, 20, -10]],
      [[P('foot_x'), -20, P('foot_z')], [P('foot_x'), 0, P('foot_z')],
       [P('foot_x'), 20, P('foot_z')]],
    ],
    thickness: 0.5,
  },
  tessellation: { span: 4 },
};

const rig = (): ManifestNode => ({
  name: 'rig', type: 'AssemblyNode', color: null, operations: [],
  children: [{
    name: 'sail', type: 'LeafNode', color: null, operations: [],
    flexible: {
      tech: 'molejo', spec: SAIL,
      params: { foot_x: '(rig.haul / 2)', foot_z: '(rig.haul - 30)' },
    },
  }],
});

const at = (haul: number) => ({ time: 0, drivers: { rig: { haul } } });

describe.skipIf(Number(molejo.SPEC_VERSION) < 0.3)('a sheet of cloth', () => {
  it('is drawn, and follows its corner in the buffers it has', async () => {
    const tree = new WidgetTree(rig(), '/build/');
    await tree.loaded;
    tree.update(at(0));
    const mesh = tree.children[0].group.children.find(
      (child): child is THREE.Mesh => child instanceof THREE.Mesh)!;
    const position = mesh.geometry.getAttribute('position');
    const array = position.array;

    // two faces of nine by nine
    expect(position.count).toBe(162);
    expect(mesh.geometry.boundingBox!.min.z).toBeCloseTo(-30, 0);

    tree.update(at(20));

    expect(mesh.geometry.getAttribute('position').array).toBe(array);
    expect(mesh.geometry.boundingBox!.max.x).toBeGreaterThan(9.5);
    expect(mesh.geometry.boundingBox!.min.z).toBeGreaterThan(-13);
    expect(Array.from(array)).toEqual(Array.from(
      molejo.evaluate(SAIL, { foot_x: 10, foot_z: -10 }).positions));
  });
});
