/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// OpenSpec `light-every-part-from-its-surroundings`, design Decisions 1,
// 2 and 6: the surroundings the viewer makes in place of the fill light,
// without a graphics card. S1 to S3 read the radiance, the mesh it is
// drawn from and the generation; C1 to C3 integrate the radiance with the
// cosine weight and compare it with the fill light it replaces,
// `HemisphereLight(0xffffff, 0x556677, 1.2)`, built here so that the
// colours are converted as three.js converts that light's.

import * as THREE from 'three';
import { afterEach, describe, expect, it, vi } from 'vitest';

const bench = vi.hoisted(() => ({
  scenes: 0,
  generators: [] as Array<{
    renderer: unknown;
    calls: unknown[][];
    disposed: number;
    source: unknown;
  }>,
  throws: false,
  target: undefined as unknown,
}));

vi.mock('three', async (importOriginal) => {
  const actual = await importOriginal<typeof import('three')>();
  class RecordedScene extends actual.Scene {
    constructor() { super(); bench.scenes += 1; }
  }
  /** Records what the surroundings ask of the generator. */
  class RecordingGenerator {
    private readonly record: (typeof bench.generators)[number];
    constructor(renderer: unknown) {
      this.record = { renderer, calls: [], disposed: 0, source: undefined };
      bench.generators.push(this.record);
    }
    fromScene(...args: unknown[]): unknown {
      this.record.calls.push(args);
      this.record.source = args[0];
      if (bench.throws) throw new Error('the generation failed');
      bench.target = new actual.WebGLRenderTarget(1, 1);
      return bench.target;
    }
    dispose(): void { this.record.disposed += 1; }
  }
  return { ...actual, Scene: RecordedScene, PMREMGenerator: RecordingGenerator };
});

import {
  makeSurroundings, surroundingRadiance, surroundingsSource,
} from './surroundings';

/** The fill light the surroundings replace, as the viewer made it. */
const fill = new THREE.HemisphereLight(0xffffff, 0x556677, 1.2);
const SKY = fill.color.clone();
const GROUND = fill.groundColor.clone();
const SCALE = 1.2 / Math.PI;
const B = 0.8;

const rgb = (colour: THREE.Color): number[] => [colour.r, colour.g, colour.b];
const radiance = (x: number, y: number, z: number): number[] =>
  rgb(surroundingRadiance(new THREE.Vector3(x, y, z).normalize(), new THREE.Color()));
const scaled = (colour: THREE.Color, factor: number): number[] =>
  rgb(colour.clone().multiplyScalar(factor));
const mean = SKY.clone().add(GROUND).multiplyScalar(0.5);

function expectClose(actual: number[], expected: number[], digits = 6): void {
  actual.forEach((value, k) => expect(value).toBeCloseTo(expected[k], digits));
}

afterEach(() => {
  bench.scenes = 0;
  bench.generators = [];
  bench.throws = false;
  bench.target = undefined;
});

describe('S1: the surroundings\' radiance', () => {
  it('is the sky above, the ground below and their mean on the horizon, times 1.2/pi', () => {
    expectClose(radiance(0, 0, 1), scaled(SKY, SCALE));
    expectClose(radiance(0, 0, -1), scaled(GROUND, SCALE));
    expectClose(radiance(1, 0, 0), scaled(mean, SCALE));
    expectClose(radiance(-1, 0, 0), scaled(mean, SCALE));
  });

  it('is graded from front (-y) to back (+y) by 1 + 0.8 y', () => {
    expectClose(radiance(0, 1, 0), scaled(mean, SCALE * (1 + B)));
    expectClose(radiance(0, -1, 0), scaled(mean, SCALE * (1 - B)));
    expectClose(radiance(0, 0.6, 0.8), scaled(SKY, SCALE * (1 + B * 0.6)));
    expectClose(radiance(0, -0.6, 0.8), scaled(SKY, SCALE * (1 - B * 0.6)));
    expectClose(radiance(0, 0.6, -0.8), scaled(GROUND, SCALE * (1 + B * 0.6)));
    expectClose(radiance(0, -0.6, -0.8), scaled(GROUND, SCALE * (1 - B * 0.6)));
  });

  it('is never negative and is not a function of x', () => {
    for (let theta = 0; theta <= 180; theta += 5) {
      for (let phi = 0; phi < 360; phi += 5) {
        const t = THREE.MathUtils.degToRad(theta);
        const p = THREE.MathUtils.degToRad(phi);
        const x = Math.sin(t) * Math.cos(p);
        const y = Math.sin(t) * Math.sin(p);
        const z = Math.cos(t);
        const here = radiance(x, y, z);
        here.forEach((value) => expect(value).toBeGreaterThanOrEqual(0));
        expectClose(radiance(-x, y, z), here, 12);
      }
    }
  });
});

describe('S2: the mesh the surroundings are drawn from', () => {
  it('is one mesh, no scene, a unit sphere seen from inside in vertex colours', () => {
    const source = surroundingsSource();
    expect(bench.scenes, 'a scene was made').toBe(0);
    expect(source).toBeInstanceOf(THREE.Mesh);
    expect(source.parent).toBeNull();
    const material = source.material as THREE.MeshBasicMaterial;
    expect(material).toBeInstanceOf(THREE.MeshBasicMaterial);
    expect(material.side).toBe(THREE.BackSide);
    expect(material.vertexColors).toBe(true);
    const position = source.geometry.getAttribute('position');
    const colour = source.geometry.getAttribute('color');
    expect(colour.itemSize).toBe(3);
    expect(colour.count).toBe(position.count);
    const direction = new THREE.Vector3();
    for (let i = 0; i < position.count; i += 1) {
      direction.fromBufferAttribute(position, i);
      // Between the near plane (0.1) and the far plane (10) of the
      // generation.
      expect(direction.length()).toBeCloseTo(1, 6);
      direction.normalize();
      expectClose([colour.getX(i), colour.getY(i), colour.getZ(i)],
                  radiance(direction.x, direction.y, direction.z), 6);
    }
  });

  it('lays its rings at constant z, one of them the horizon', () => {
    const source = surroundingsSource();
    const position = source.geometry.getAttribute('position');
    // SphereGeometry(1, 64, 32): 33 rings of 65 vertices.
    expect(position.count).toBe(33 * 65);
    const heights: number[] = [];
    for (let ring = 0; ring <= 32; ring += 1) {
      const z = position.getZ(ring * 65);
      for (let i = 0; i <= 64; i += 1) expect(position.getZ(ring * 65 + i)).toBeCloseTo(z, 6);
      heights.push(z);
    }
    expect(heights[0]).toBeCloseTo(1, 6);
    expect(heights[16]).toBeCloseTo(0, 6);
    expect(heights[32]).toBeCloseTo(-1, 6);
  });
});

describe('S3: the generation', () => {
  it('generates once from the mesh, unblurred, between 0.1 and 10, and releases all but the target', () => {
    const renderer = {} as THREE.WebGLRenderer;
    const target = makeSurroundings(renderer);
    expect(bench.generators).toHaveLength(1);
    const [generator] = bench.generators;
    expect(generator.renderer).toBe(renderer);
    expect(generator.calls).toHaveLength(1);
    const [source, sigma, near, far] = generator.calls[0];
    expect(source).toBeInstanceOf(THREE.Mesh);
    expect([sigma, near, far]).toEqual([0, 0.1, 10]);
    expect(target).toBe(bench.target);
    expect(generator.disposed).toBe(1);
    expect(bench.scenes).toBe(0);
  });

  it('releases the generator, the geometry and the material when the generation throws', () => {
    bench.throws = true;
    const released: string[] = [];
    const geometryDispose = vi.spyOn(THREE.BufferGeometry.prototype, 'dispose');
    const materialDispose = vi.spyOn(THREE.Material.prototype, 'dispose');
    try {
      expect(() => makeSurroundings({} as THREE.WebGLRenderer)).toThrow('the generation failed');
      const [generator] = bench.generators;
      const source = generator.source as THREE.Mesh;
      expect(generator.disposed).toBe(1);
      if (geometryDispose.mock.contexts.includes(source.geometry)) released.push('geometry');
      if (materialDispose.mock.contexts.includes(source.material)) released.push('material');
      expect(released).toEqual(['geometry', 'material']);
    } finally {
      geometryDispose.mockRestore();
      materialDispose.mockRestore();
    }
  });

  it('releases the geometry and the material when the generation succeeds', () => {
    const geometryDispose = vi.spyOn(THREE.BufferGeometry.prototype, 'dispose');
    const materialDispose = vi.spyOn(THREE.Material.prototype, 'dispose');
    try {
      makeSurroundings({} as THREE.WebGLRenderer);
      const source = bench.generators[0].source as THREE.Mesh;
      expect(geometryDispose.mock.contexts).toContain(source.geometry);
      expect(materialDispose.mock.contexts).toContain(source.material);
    } finally {
      geometryDispose.mockRestore();
      materialDispose.mockRestore();
    }
  });
});

// ---------------------------------------------------------------------
// C1 to C3: what a matt surface receives, by arithmetic.

/** The irradiance a surface of normal `n` receives from the
 * surroundings, the integral of their radiance times the cosine over
 * the hemisphere it faces, for the six axis normals at once: a midpoint
 * grid of 720 by 1440 directions, whose rows never fall on the horizon. */
const AXES: Array<[string, THREE.Vector3]> = [
  ['+x', new THREE.Vector3(1, 0, 0)], ['-x', new THREE.Vector3(-1, 0, 0)],
  ['+y', new THREE.Vector3(0, 1, 0)], ['-y', new THREE.Vector3(0, -1, 0)],
  ['+z', new THREE.Vector3(0, 0, 1)], ['-z', new THREE.Vector3(0, 0, -1)],
];

function surroundingsIrradiance(): Map<string, number[]> {
  const rows = 720;
  const columns = 1440;
  const sums = AXES.map(() => [0, 0, 0]);
  const direction = new THREE.Vector3();
  const colour = new THREE.Color();
  const dTheta = Math.PI / rows;
  const dPhi = 2 * Math.PI / columns;
  for (let i = 0; i < rows; i += 1) {
    const theta = (i + 0.5) * dTheta;
    const weight = Math.sin(theta) * dTheta * dPhi;
    for (let j = 0; j < columns; j += 1) {
      const phi = (j + 0.5) * dPhi;
      direction.set(Math.sin(theta) * Math.cos(phi), Math.sin(theta) * Math.sin(phi),
                    Math.cos(theta));
      surroundingRadiance(direction, colour);
      AXES.forEach(([, normal], a) => {
        const cosine = direction.dot(normal);
        if (cosine <= 0) return;
        sums[a][0] += colour.r * cosine * weight;
        sums[a][1] += colour.g * cosine * weight;
        sums[a][2] += colour.b * cosine * weight;
      });
    }
  }
  return new Map(AXES.map(([name], a) => [name, sums[a]]));
}

/** What the fill light gave a surface of normal `n`: three.js 0.156.1's
 * `getHemisphereLightIrradiance`, `mix(ground, sky, 0.5 n.d + 0.5)`
 * times the intensity, `d` the light's direction (its position, (0, 1, 0)). */
function fillIrradiance(normal: THREE.Vector3): number[] {
  const up = fill.position.clone().normalize();
  const weight = 0.5 * normal.dot(up) + 0.5;
  return rgb(GROUND.clone().lerp(SKY, weight).multiplyScalar(fill.intensity));
}

let irradiance: Map<string, number[]> | undefined;
const at = (name: string): number[] => {
  irradiance ??= surroundingsIrradiance();
  return irradiance.get(name)!;
};
const fillAt = (x: number, y: number, z: number): number[] => fillIrradiance(new THREE.Vector3(x, y, z));

function expectWithin(actual: number[], expected: number[], share = 0.005): void {
  actual.forEach((value, k) => {
    expect(Math.abs(value - expected[k]), `channel ${'rgb'[k]}: ${value} against ${expected[k]}`)
      .toBeLessThanOrEqual(share * expected[k]);
  });
}

describe('C1 to C3: calibrated to the fill light it replaces', () => {
  it('C1: over the six axis normals, a matt surface receives on average what the fill light gave', () => {
    const mean6 = (values: number[][]): number[] =>
      [0, 1, 2].map((k) => values.reduce((sum, value) => sum + value[k], 0) / values.length);
    const now = mean6(AXES.map(([name]) => at(name)));
    const was = mean6(AXES.map(([, normal]) => fillIrradiance(normal)));
    expectWithin(now, was);
  });

  it('C2: facing up and down, it receives what the fill light gave facing its sky and its ground', () => {
    expectWithin(at('+z'), fillAt(0, 1, 0));
    expectWithin(at('-z'), fillAt(0, -1, 0));
  });

  it('C3: facing the front, it receives what a side gave, less the grading\'s share', () => {
    // b (sky + ground) 1.2 / 3 of irradiance: the integral of the
    // radiance's graded part, (1.2 / pi) b C(d) d_y, times the cosine
    // -d_y, over the half facing -y. Divided by pi, as a matt surface
    // returns it, it is the design's b 1.2 (sky + ground) / (3 pi).
    const share = SKY.clone().add(GROUND).multiplyScalar(B * 1.2 / 3);
    const side = fillAt(1, 0, 0);
    expectWithin(at('-y'), side.map((value, k) => value - rgb(share)[k]));
  });
});
