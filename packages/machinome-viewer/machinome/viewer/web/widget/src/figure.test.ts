/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Figures (OpenSpec `draw-a-figure`): a body shown beside a machine that
// bends by its bones. The REAL `mount()` in jsdom, three.js's
// `WebGLRenderer` replaced by a counting one whose loop is driven here,
// three.js's own loaders reading every file over a stubbed `fetch` that
// counts the requests. The files are written here byte by byte from the
// framework's table (`pose-a-figure-by-its-bones`, design, Decision 9), and
// where a vertex must stand is worked out here a second time, by turning the
// point about each head in turn, never by the viewer's matrices.
//
// The worker: a trunk up the z axis and an arm along the x axis in one
// body, a hat one bone carries, and a coat over the trunk. It is turned by
// `heading`, its arm by `raise`, its chest by `bow` about two axes.

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import * as THREE from 'three';
import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';

const bench = vi.hoisted(() => ({
  now: 0,
  renders: 0,
  width: 800,
  height: 600,
  loop: undefined as ((timestamp: number) => void) | null | undefined,
  scene: undefined as unknown,
  documents: new Map<string, string>(),
  files: new Map<string, ArrayBuffer>(),
  requests: [] as string[],
}));

vi.mock('three', async (importOriginal) => {
  const actual = await importOriginal<typeof import('three')>();
  class CountingRenderer {
    readonly domElement: HTMLCanvasElement;
    constructor() {
      const canvas = document.createElement('canvas');
      this.domElement = canvas;
      canvas.getBoundingClientRect = () => ({
        left: 0, top: 0, x: 0, y: 0, width: bench.width, height: bench.height,
        right: bench.width, bottom: bench.height, toJSON() { return {}; },
      }) as DOMRect;
      const element = canvas as unknown as Record<string, unknown>;
      element.setPointerCapture = () => undefined;
      element.releasePointerCapture = () => undefined;
      element.hasPointerCapture = () => false;
    }
    render(scene: InstanceType<typeof actual.Scene>,
           camera: InstanceType<typeof actual.Camera>): void {
      if (scene.matrixWorldAutoUpdate === true) scene.updateMatrixWorld();
      if (camera.parent === null && camera.matrixWorldAutoUpdate === true) {
        camera.updateMatrixWorld();
      }
      bench.renders += 1;
      bench.scene = scene;
    }
    setSize(width: number, height: number): void {
      this.domElement.width = Math.floor(width);
      this.domElement.height = Math.floor(height);
    }
    setAnimationLoop(callback: ((timestamp: number) => void) | null): void { bench.loop = callback; }
    setPixelRatio(): void { /* one pixel a pixel */ }
    getPixelRatio(): number { return 1; }
    setOpaqueSort(): void { /* the order of drawing is not drawn here */ }
    dispose(): void { /* nothing held */ }
  }
  /** The surroundings' generator, minus the GPU: a target, nothing drawn. */
  class StandInGenerator {
    fromScene(): unknown { return new actual.WebGLRenderTarget(1, 1); }
    dispose(): void { /* nothing held */ }
  }
  return { ...actual, WebGLRenderer: CountingRenderer, PMREMGenerator: StandInGenerator };
});

// The real evaluator, watched: a turn no moved name reaches must not be
// evaluated, and only counting the evaluations shows it.
vi.mock('./evaluator', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./evaluator')>();
  return { ...actual, evalExpr: vi.fn(actual.evalExpr) };
});

import { evalExpr } from './evaluator';
import * as figures from './figure';
import { geometryCensus } from './geometry-admission';
import { worldBounds } from './screen';
import { assertRenderable, mount } from './viewer';
import type { ViewerHandle, ViewerOptions } from './viewer';
import workshop from '../../../../../tests/fixtures/figure/manifest.json';
import workshopPosed from '../../../../../tests/fixtures/figure/posed.json';

type Vec = readonly [number, number, number];
type Turn = ['r', string, Vec];

// ---------------------------------------------------------------------
// The files.

/** One object of a file, before it is written. */
interface Body {
  names: string[];
  vertices: Vec[];
  /** For each vertex, up to four `[bone, weight]`. */
  held: Array<Array<[number, number]>>;
  /** For each drawn corner, its vertex and its direction. */
  corners: number[];
  normals: Vec[];
  triangles: Vec[];
}

const NAMES = ['hip', 'chest', 'arm', 'head'];

/** The bytes of a `.skin` file. `header` replaces fields of its header. */
function skinBytes(body: Body, header: Record<string, unknown> = {}): ArrayBuffer {
  const text = JSON.stringify({
    object: 'Body', armature: 'Skeleton',
    bones: body.names.map((name) => ({ name, head: [0, 0, 0] })), open_edges: 0,
    vertices: body.vertices.length, corners: body.corners.length,
    triangles: body.triangles.length, ...header,
  });
  const encoded = new TextEncoder().encode(text);
  const length = Math.ceil(encoded.length / 4) * 4;
  const v = body.vertices.length;
  const c = body.corners.length;
  const t = body.triangles.length;
  const buffer = new ArrayBuffer(12 + length + 36 * v + 16 * c + 12 * t);
  const bytes = new Uint8Array(buffer);
  const view = new DataView(buffer);
  bytes.set(new TextEncoder().encode('MSKN'), 0);
  view.setUint32(4, 1, true);
  view.setUint32(8, length, true);
  bytes.fill(0x20, 12, 12 + length);
  bytes.set(encoded, 12);
  let at = 12 + length;
  const float = (value: number): void => { view.setFloat32(at, value, true); at += 4; };
  const whole = (value: number): void => { view.setUint32(at, value, true); at += 4; };
  body.vertices.forEach((vertex) => vertex.forEach(float));
  body.held.forEach((held) => {
    for (let k = 0; k < 4; k += 1) { view.setUint16(at, held[k]?.[0] ?? 0, true); at += 2; }
  });
  body.held.forEach((held) => {
    for (let k = 0; k < 4; k += 1) float(held[k]?.[1] ?? 0);
  });
  body.corners.forEach(whole);
  body.normals.forEach((normal) => normal.forEach(float));
  body.triangles.forEach((triangle) => triangle.forEach(whole));
  return buffer;
}

/** A closed square tube along `along`, a ring at each of `rings`, one
 * drawn corner a vertex. `held` says which bones hold a ring. */
function tube(along: 'x' | 'z', rings: number[], half: number, centre: Vec,
              held: (at: number) => Array<[number, number]>): Body {
  const vertices: Vec[] = [];
  const normals: Vec[] = [];
  const weights: Body['held'] = [];
  const triangles: Vec[] = [];
  const around: Array<[number, number]> = [[1, 1], [-1, 1], [-1, -1], [1, -1]];
  rings.forEach((at) => around.forEach(([u, v]) => {
    vertices.push(along === 'z' ? [centre[0] + u * half, centre[1] + v * half, at]
      : [at, centre[1] + u * half, centre[2] + v * half]);
    normals.push(along === 'z' ? [u * Math.SQRT1_2, v * Math.SQRT1_2, 0]
      : [0, u * Math.SQRT1_2, v * Math.SQRT1_2]);
    weights.push(held(at));
  }));
  const last = 4 * (rings.length - 1);
  for (let ring = 0; ring < rings.length - 1; ring += 1) {
    for (let j = 0; j < 4; j += 1) {
      const a = 4 * ring + j;
      const b = 4 * ring + ((j + 1) % 4);
      triangles.push([a, b, b + 4], [a, b + 4, a + 4]);
    }
  }
  triangles.push([0, 2, 1], [0, 3, 2], [last, last + 1, last + 2], [last, last + 2, last + 3]);
  return { names: NAMES, vertices, held: weights, corners: vertices.map((_, i) => i), normals, triangles };
}

function joined(one: Body, other: Body): Body {
  const v = one.vertices.length;
  const c = one.corners.length;
  return {
    names: one.names,
    vertices: [...one.vertices, ...other.vertices],
    held: [...one.held, ...other.held],
    corners: [...one.corners, ...other.corners.map((corner) => corner + v)],
    normals: [...one.normals, ...other.normals],
    triangles: [...one.triangles,
                ...other.triangles.map(([a, b, d]) => [a + c, b + c, d + c] as Vec)],
  };
}

/** The same body with a corner of its own for every triangle's corner, in
 * the triangle's own direction: what Blender shades flat. */
function flat(body: Body): Body {
  const corners: number[] = [];
  const normals: Vec[] = [];
  const triangles: Vec[] = body.triangles.map((triangle) => {
    const at = triangle.map((corner) => body.vertices[body.corners[corner]]);
    const normal = new THREE.Vector3().subVectors(vector(at[1]), vector(at[0]))
      .cross(new THREE.Vector3().subVectors(vector(at[2]), vector(at[0]))).normalize();
    return triangle.map((corner) => {
      corners.push(body.corners[corner]);
      normals.push([normal.x, normal.y, normal.z]);
      return corners.length - 1;
    }) as unknown as Vec;
  });
  return { ...body, corners, normals, triangles };
}

const vector = (at: Vec): THREE.Vector3 => new THREE.Vector3(at[0], at[1], at[2]);

const every = (from: number, to: number, step: number): number[] =>
  Array.from({ length: Math.round((to - from) / step) + 1 }, (_, i) => from + i * step);

const TRUNK = tube('z', every(0, 200, 20), 10, [0, 0, 0], (z) =>
  (z < 100 ? [[0, 1]] : z === 100 ? [[0, 0.5], [1, 0.5]] : [[1, 1]]));
const ARM = tube('x', every(10, 110, 10), 5, [0, 0, 180], (x) =>
  (x < 30 ? [[1, 1]] : x === 30 ? [[1, 0.25], [2, 0.75]] : [[2, 1]]));
const BODY = joined(TRUNK, ARM);
const HAT = tube('z', [225, 245], 12, [4, 0, 0], () => [[3, 1]]);
// One ring of the coat is moved by four bones, the most a vertex has.
const COAT = flat(tube('z', every(40, 160, 20), 14, [0, 0, 0], (z) =>
  (z < 100 ? [[0, 1]] : z === 100 ? [[0, 0.4], [1, 0.3], [2, 0.2], [3, 0.1]] : [[1, 1]])));

function stlBytes(size: number): ArrayBuffer {
  const facets = [[[0, 0, 0], [size, 0, 0], [0, 0, size]], [[0, 0, 0], [0, 0, size], [size, 0, 0]]];
  const buffer = new ArrayBuffer(84 + 50 * facets.length);
  const view = new DataView(buffer);
  view.setUint32(80, facets.length, true);
  facets.forEach((facet, f) => facet.forEach((vertex, v) => vertex.forEach((value, k) => {
    view.setFloat32(84 + 50 * f + 12 + 12 * v + 4 * k, value, true);
  })));
  return buffer;
}

// ---------------------------------------------------------------------
// The documents.

interface Bone { name: string; head: Vec; parent?: number; turns?: Turn[] }

const BONES: Bone[] = [
  { name: 'hip', head: [0, 0, 0] },
  { name: 'chest', head: [0, 0, 100], parent: 0,
    turns: [['r', '(bow / 2)', [1, 0, 0]], ['r', 'bow', [0, 0, 1]]] },
  { name: 'arm', head: [30, 0, 180], parent: 1, turns: [['r', '(0 - raise)', [0, 1, 0]]] },
  { name: 'head', head: [0, 0, 205], parent: 1, turns: [['r', 'nod', [0, 1, 0]]] },
];

type Node = Record<string, any>;

const part = (name: string, model: string, extra: Node = {}): Node => ({
  name, type: name, color: null, operations: [], skin: { model, mtime: 1 }, ...extra,
});

const worker = (extra: Node = {}): Node => ({
  name: 'worker', type: 'Worker', color: '#cc8844',
  operations: [['r', 'heading', [0, 0, 1]]], bones: BONES,
  children: [part('body', 'body.skin'), part('hat', 'hat.skin', { color: '#224488' }),
             part('coat', 'coat.skin', { color: '#884422' })],
  ...extra,
});

const wheel = (): Node => ({
  name: 'wheel', type: 'Wheel', color: '#777777', mtime: 1,
  operations: [['r', 'spin', [0, 1, 0]], ['t', ['0', '400', '0']]], model: 'wheel.stl',
});

const driver = (unit = 'deg'): Node => ({ default: 0, range: null, unit, dtype: null, scale: null });

function documentOf(children: Node[], extra: Node = {}): Node {
  return {
    format: 'machinome-export', version: 18,
    drivers: { bow: driver(), heading: driver(), nod: driver(), raise: driver(), spin: driver() },
    states: {}, instructions: {},
    machine: { identity: 'worker', clock: 'time', own: '_own', commits: [], bounds: [],
               limits: { crossing_tolerance: 1e-12, max_crossings: 1000 }, rates: [], plays: [] },
    root: { name: 'root', type: 'Works', color: null, operations: [], children },
    ...extra,
  };
}

/** The document of the worker beside its wheel, its body pressed. */
const WORKS = (): Node => documentOf([wheel(), worker()], {
  instructions: { Nod: { by: { nod: 10 }, duration: 1 } },
  controls: {
    press: {
      kind: 'button', part: ['worker', 'body'], instruction: 'Nod', joint: ['worker'],
      coordinate: 'worker.turn', axis: [0, 0, 1], origin: [0, 0, 0], unit: 'deg', domain: 'rotational',
    },
  },
});

/** The worker beside the wheel a motor turns, `spin` degrees a second: the
 * memory and the travel a `rate=` relation publishes. */
const MOTORED = (): Node => {
  const document = documentOf([wheel(), worker()], {
    bindings: [
      { name: '_b0', expression: '(time - _rate0_since)' },
      { name: '_b1', expression: '(_rate0_rate + spin)' },
      { name: '_b2', expression: '(_b0 * _b1)' },
      { name: '_b3', expression: '(_b2 / 2.0)' },
      { name: '_b4', expression: '(_rate0_carried + _b3)' },
    ],
  });
  document.machine.rates = [{
    sources: ['spin'], coordinate: 'wheel.turn', position: null, rate: 'spin',
    memory: { carried: '_rate0_carried', since: '_rate0_since', rate: '_rate0_rate', branches: [] },
    travel: '_b4', switches: [], shapes: { spin: 'affine' },
    description: 'spin drives wheel.turn', stated_by: 'Works',
  }];
  document.root.children[0].operations[0][1] = '_b4';
  return document;
};

// ---------------------------------------------------------------------
// Where a vertex must stand, worked out without the viewer.

/** `point` turned by `degrees` about `axis` through the origin
 * (Rodrigues). */
function turnedAbout(point: Vec, degrees: number, axis: Vec): Vec {
  const size = Math.hypot(...axis);
  const [x, y, z] = axis.map((value) => value / size);
  const angle = (degrees * Math.PI) / 180;
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  const along = (x * point[0] + y * point[1] + z * point[2]) * (1 - cos);
  return [
    point[0] * cos + (y * point[2] - z * point[1]) * sin + x * along,
    point[1] * cos + (z * point[0] - x * point[2]) * sin + y * along,
    point[2] * cos + (x * point[1] - y * point[0]) * sin + z * along,
  ];
}

type Bank = Partial<Record<'bow' | 'heading' | 'nod' | 'raise' | 'spin', number>>;

const ANGLES: Record<string, (bank: Bank) => number> = {
  '(bow / 2)': ({ bow = 0 }) => bow / 2,
  bow: ({ bow = 0 }) => bow,
  '(0 - raise)': ({ raise = 0 }) => -raise,
  nod: ({ nod = 0 }) => nod,
};

function carried(point: Vec, bone: number, bank: Bank, bones: Bone[] = BONES): Vec {
  let at = point;
  for (let index: number | undefined = bone; index !== undefined; index = bones[index].parent) {
    const { head, turns = [] } = bones[index];
    for (const [, angle, axis] of turns) {
      const moved = turnedAbout(
        [at[0] - head[0], at[1] - head[1], at[2] - head[2]], ANGLES[angle](bank), axis);
      at = [moved[0] + head[0], moved[1] + head[1], moved[2] + head[2]];
    }
  }
  return at;
}

/** Each vertex of `body`, in its figure's frame, at `bank`. */
function posed(body: Body, bank: Bank, bones: Bone[] = BONES): Vec[] {
  return body.vertices.map((vertex, index) => {
    const at = [0, 0, 0];
    for (const [bone, weight] of body.held[index]) {
      carried(vertex, bone, bank, bones).forEach((value, k) => { at[k] += weight * value; });
    }
    return at as unknown as Vec;
  });
}

const inWorld = (points: Vec[], bank: Bank): Vec[] =>
  points.map((point) => turnedAbout(point, bank.heading ?? 0, [0, 0, 1]));

function boxOf(points: Vec[]): THREE.Box3 {
  return new THREE.Box3().setFromPoints(points.map(vector));
}

// ---------------------------------------------------------------------
// Driving the mount.

const opened: ViewerHandle[] = [];
let container: HTMLElement;

async function settle(): Promise<void> {
  for (let i = 0; i < 80; i += 1) await Promise.resolve();
}

async function frames(count: number, ms = 16): Promise<void> {
  for (let i = 0; i < count; i += 1) {
    bench.now += ms;
    bench.loop?.(bench.now);
    await settle();
  }
}

const VIEW = { camera: [0, -900, 200], target: [0, 0, 200], up: [0, 0, 1], fov: 40 } as ViewerOptions['view'];

let documents = 0;
/** Mount `document` stopped, its first frame drawn. */
async function mounted(document: Node, options: ViewerOptions = {}): Promise<ViewerHandle> {
  documents += 1;
  const url = `http://view.test/${documents}/doc.json`;
  bench.documents.set(url, JSON.stringify(document));
  const viewer = await mount(container, url, { view: VIEW, driverControls: 'none', ...options });
  opened.push(viewer);
  viewer.machine()!.stop();
  await frames(1);
  return viewer;
}

const last = (): string => `http://view.test/${documents}/doc.json`;

async function republish(viewer: ViewerHandle, document: Node): Promise<void> {
  bench.documents.set(last(), JSON.stringify(document));
  await viewer.manifestChanged();
  await frames(1);
}

/** Carry the machine to `bank` in one second of its time. */
function pose(viewer: ViewerHandle, bank: Bank): void {
  const machine = viewer.machine()!;
  for (const [name, to] of Object.entries(bank)) void machine.signal(name, { to, duration: 1 });
  machine.run(1);
}

const scene = (): THREE.Scene => bench.scene as THREE.Scene;

function groupAt(viewer: ViewerHandle, path: string[]): THREE.Object3D {
  let node = scene().children.find((child) => child instanceof THREE.Group)!;
  let level = viewer.assembly();
  for (const name of path) {
    const index = level.children.findIndex((child) => child.name === name);
    level = level.children[index];
    node = node.children.filter((child) => child instanceof THREE.Group)[index];
  }
  return node;
}

function meshAt(viewer: ViewerHandle, ...path: string[]): THREE.SkinnedMesh {
  return groupAt(viewer, path).children
    .find((child) => child instanceof THREE.Mesh) as THREE.SkinnedMesh;
}

/** Where picking finds each drawn corner of a mesh, in the figure's frame. */
function picked(mesh: THREE.Mesh): Vec[] {
  const count = mesh.geometry.getAttribute('position').count;
  return Array.from({ length: count }, (_, index) => {
    const at = mesh.getVertexPosition(index, new THREE.Vector3());
    return [at.x, at.y, at.z];
  });
}

function farthest(found: Vec[], wanted: Vec[]): number {
  expect(found).toHaveLength(wanted.length);
  return Math.max(...found.map((at, index) => Math.hypot(
    at[0] - wanted[index][0], at[1] - wanted[index][1], at[2] - wanted[index][2])));
}

/** The shader's arithmetic on the numbers it is given: the bone texture's
 * matrices as `Skeleton.update()` writes them, the mesh's bind matrices
 * and the attributes, positions with 1 and directions with 0. */
function shaded(mesh: THREE.SkinnedMesh, name: 'position' | 'normal'): Vec[] {
  mesh.updateMatrixWorld();
  mesh.skeleton.update();
  const values = mesh.geometry.getAttribute(name);
  const index = mesh.geometry.getAttribute('skinIndex');
  const weight = mesh.geometry.getAttribute('skinWeight');
  const last = name === 'position' ? 1 : 0;
  return Array.from({ length: values.count }, (_, corner) => {
    const rest = new THREE.Vector4(values.getX(corner), values.getY(corner), values.getZ(corner), last)
      .applyMatrix4(mesh.bindMatrix);
    const sum = new THREE.Vector4(0, 0, 0, 0);
    for (let k = 0; k < 4; k += 1) {
      const motion = new THREE.Matrix4().fromArray(
        mesh.skeleton.boneMatrices, 16 * index.getComponent(corner, k));
      sum.addScaledVector(rest.clone().applyMatrix4(motion), weight.getComponent(corner, k));
    }
    sum.applyMatrix4(mesh.bindMatrixInverse);
    return [sum.x, sum.y, sum.z];
  });
}

const cornersOf = (body: Body, vertices: Vec[]): Vec[] => body.corners.map((corner) => vertices[corner]);

const evaluated = (...expressions: string[]): number =>
  (evalExpr as unknown as ReturnType<typeof vi.fn>).mock.calls
    .filter((call) => expressions.includes(call[0] as string)).length;

const TURNS = Object.keys(ANGLES);

/** How many times each part was bent, a whole part at a time. */
function bendings(): { count: number } {
  const spy = vi.spyOn(figures.FigureMesh.prototype as unknown as { bend(): void }, 'bend');
  return { get count() { return spy.mock.calls.length; } };
}

function pointer(type: string, x: number, y: number): void {
  const event = new MouseEvent(type, {
    bubbles: true, cancelable: true, clientX: x, clientY: y, button: 0,
  });
  Object.defineProperty(event, 'pointerId', { value: 1 });
  container.querySelector('canvas')!.dispatchEvent(event);
}

/** Whether a press where the world point lands sends the body's
 * instruction. */
function pressReaches(viewer: ViewerHandle, world: Vec): boolean {
  const at = viewer.project([...world])!;
  const before = viewer.machine()!.state().nod;
  pointer('pointerdown', at.x, at.y);
  pointer('pointerup', at.x, at.y);
  viewer.machine()!.run(1);
  return viewer.machine()!.state().nod !== before;
}

beforeEach(() => {
  bench.now = 1000;
  bench.renders = 0;
  bench.loop = undefined;
  bench.scene = undefined;
  bench.documents = new Map();
  bench.requests = [];
  bench.files = new Map([
    ['body.skin', skinBytes(BODY)], ['hat.skin', skinBytes(HAT)],
    ['coat.skin', skinBytes(COAT)], ['wheel.stl', stlBytes(50)],
  ]);
  vi.spyOn(performance, 'now').mockImplementation(() => bench.now);
  vi.stubGlobal('fetch', async (input: { url: string } | string) => {
    if (typeof input === 'string') {
      const text = bench.documents.get(input);
      if (text === undefined) return { ok: false, status: 404, json: async () => null };
      return { ok: true, status: 200, json: async () => JSON.parse(text) };
    }
    const name = input.url.slice(input.url.lastIndexOf('/') + 1);
    bench.requests.push(name);
    const bytes = bench.files.get(name);
    return {
      status: bytes === undefined ? 404 : 200, statusText: bytes === undefined ? 'Not Found' : 'OK',
      url: input.url, body: undefined, headers: new Headers(),
      arrayBuffer: async () => bytes!.slice(0),
    };
  });
  vi.stubGlobal('ResizeObserver', class {
    observe(): void { /* no size changes here */ }
    unobserve(): void { /* nothing observed */ }
    disconnect(): void { /* nothing observed */ }
  });
  (evalExpr as unknown as ReturnType<typeof vi.fn>).mockClear();
  container = document.createElement('div');
  Object.defineProperty(container, 'clientWidth', { get: () => bench.width });
  Object.defineProperty(container, 'clientHeight', { get: () => bench.height });
  container.getBoundingClientRect = () => ({
    left: 0, top: 0, x: 0, y: 0, width: bench.width, height: bench.height,
    right: bench.width, bottom: bench.height, toJSON() { return {}; },
  }) as DOMRect;
  document.body.append(container);
});

afterEach(() => {
  opened.splice(0).forEach((viewer) => viewer.dispose());
  document.body.replaceChildren();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const STATES: Bank[] = [
  {}, { raise: 80 }, { bow: 50, raise: -35, nod: 20, heading: 130 },
];

// ---------------------------------------------------------------------

describe('the framework\'s export stands where Python poses it', () => {
  /** The bytes of a file of `tests/fixtures/figure/`. */
  const fileOf = (model: string): ArrayBuffer =>
    new Uint8Array(readFileSync(resolve(__dirname, '../../../../../tests/fixtures/figure', model))).buffer;
  /** The vertex each drawn corner draws, read by the framework's table. */
  const cornersIn = (data: ArrayBuffer): number[] => {
    const start = 12 + new DataView(data).getUint32(8, true);
    const header = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 12, start - 12)));
    return [...new Uint32Array(data, start + 36 * header.vertices, header.corners)];
  };
  const figuresIn = workshop.root.children.filter((node) => 'bones' in node);

  it('puts every vertex of each part within 0.0001 mm at each state, and bounds that hold it', async () => {
    const models = new Map<string, ArrayBuffer>();
    for (const node of workshop.root.children) {
      for (const model of 'model' in node ? [node.model!] : node.children!.map((part) => part.skin.model)) {
        models.set(model, fileOf(model));
      }
    }
    models.forEach((data, model) => bench.files.set(model.slice(model.lastIndexOf('/') + 1), data));
    const viewer = await mounted(workshop as unknown as Node);
    expect(bench.requests).toHaveLength(3);
    let compared = 0;
    let moved = 0;
    for (const { inputs, world } of workshopPosed.states) {
      pose(viewer, inputs);
      scene().updateMatrixWorld(true);
      for (const figure of figuresIn) {
        for (const part of figure.children!) {
          const where = `${figure.name}/${part.name} at ${JSON.stringify(inputs)}`;
          const python = world[`${figure.name}/${part.name}` as keyof typeof world] as unknown as Vec[];
          const mesh = meshAt(viewer, figure.name, part.name);
          const wanted = cornersIn(models.get(part.skin.model)!).map((corner) => python[corner]);
          const placed = (points: Vec[]): Vec[] => points.map((at) => {
            const { x, y, z } = vector(at).applyMatrix4(mesh.matrixWorld);
            return [x, y, z];
          });
          expect(farthest(placed(picked(mesh)), wanted), where).toBeLessThan(1e-4);
          // The bones reach the card in single precision, of which one step
          // at two metres is 0.0001 mm.
          expect(farthest(placed(shaded(mesh, 'position')), wanted), `${where}, shaded`).toBeLessThan(2e-3);
          const box = worldBounds([mesh]);
          const sphere = mesh.boundingSphere!.clone().applyMatrix4(mesh.matrixWorld);
          expect(Math.max(...python.map((at) => box.distanceToPoint(vector(at)))), where).toBeLessThan(1e-3);
          expect(Math.max(...python.map((at) => sphere.distanceToPoint(vector(at)))), where).toBeLessThan(1e-3);
          compared += python.length;
          moved = Math.max(moved, farthest(python, workshopPosed.states[0].world[
            `${figure.name}/${part.name}` as keyof typeof world] as unknown as Vec[]));
        }
      }
    }
    expect(compared).toBe(3 * 2 * (1226 + 90));
    expect(moved).toBeGreaterThan(300);
  });
});

// ---------------------------------------------------------------------

describe('a figure is drawn bent by its bones', () => {
  it('stands every vertex where the formula puts it, for picking and for the shader', async () => {
    const viewer = await mounted(WORKS());
    for (const bank of STATES) {
      pose(viewer, bank);
      for (const [name, body] of [['body', BODY], ['hat', HAT], ['coat', COAT]] as const) {
        const mesh = meshAt(viewer, 'worker', name);
        const wanted = cornersOf(body, posed(body, { ...bank }));
        expect(farthest(picked(mesh), wanted), `${name} at ${JSON.stringify(bank)}`).toBeLessThan(1e-4);
        expect(farthest(shaded(mesh, 'position'), wanted), `${name} shaded`).toBeLessThan(1e-3);
      }
    }
  });

  it('stands a part where its own operations, its figure\'s and the ancestors\' put it', async () => {
    const document = WORKS();
    document.root.children[1].children[1].operations = [['t', ['1', '2', '3']]];
    document.root.operations = [['t', ['0', '0', '70']]];
    const viewer = await mounted(document);
    const bank = { nod: 25, heading: 90 };
    pose(viewer, bank);
    scene().updateMatrixWorld(true);
    const mesh = meshAt(viewer, 'worker', 'hat');
    const found = picked(mesh).map((at) => vector(at).applyMatrix4(mesh.matrixWorld).toArray() as Vec);
    const wanted = inWorld(posed(HAT, bank).map(([x, y, z]) => [x + 1, y + 2, z + 3] as Vec), bank)
      .map(([x, y, z]) => [x, y, z + 70] as Vec);
    expect(farthest(found, wanted)).toBeLessThan(1e-4);
  });

  it('turns the direction of each corner with its vertex, smooth where the file is and flat where it is', async () => {
    const viewer = await mounted(WORKS());
    const bank = { bow: 60, raise: 70 };
    pose(viewer, bank);
    for (const [name, body] of [['body', BODY], ['coat', COAT]] as const) {
      const wanted = body.normals.map((normal, corner) => {
        const sum = [0, 0, 0];
        for (const [bone, weight] of body.held[body.corners[corner]]) {
          const tip = carried(normal, bone, bank);
          const foot = carried([0, 0, 0], bone, bank);
          tip.forEach((value, k) => { sum[k] += weight * (value - foot[k]); });
        }
        return sum as unknown as Vec;
      });
      expect(farthest(shaded(meshAt(viewer, 'worker', name), 'normal'), wanted), name).toBeLessThan(1e-5);
      const material = meshAt(viewer, 'worker', name).material as THREE.MeshStandardMaterial;
      expect(material.flatShading, name).toBe(false);
    }
    // One direction where corners meet at a vertex of the body, several at
    // one of the coat.
    expect(new Set(BODY.corners).size).toBe(BODY.corners.length);
    expect(meshAt(viewer, 'worker', 'coat').geometry.getAttribute('position').count)
      .toBe(3 * COAT.triangles.length);
  });

  it('is a part with a model in the assembly tree', async () => {
    const viewer = await mounted(WORKS());
    const figure = viewer.assembly().children[1];
    expect(figure.model).toBe(false);
    expect(figure.children.map(({ name, model, color }) => ({ name, model, color }))).toEqual([
      { name: 'body', model: true, color: '#cc8844' }, { name: 'hat', model: true, color: '#224488' },
      { name: 'coat', model: true, color: '#884422' },
    ]);
  });

  it('is drawn in no colour by its normals, and never in a rigid part\'s material', async () => {
    const plain = worker({ color: null });
    const viewer = await mounted(documentOf([{ ...wheel(), color: '#224488' }, plain]));
    const body = meshAt(viewer, 'worker', 'body');
    expect(body.material).toBeInstanceOf(THREE.MeshNormalMaterial);
    expect((body.material as THREE.MeshNormalMaterial).flatShading).toBe(false);
    const hat = meshAt(viewer, 'worker', 'hat');
    const rim = meshAt(viewer, 'wheel');
    expect((hat.material as THREE.MeshStandardMaterial).color.getHex())
      .toBe((rim.material as THREE.MeshStandardMaterial).color.getHex());
    expect(hat.material).not.toBe(rim.material);
  });

  it('takes a colour chosen by state, on the same body', async () => {
    const document = WORKS();
    document.root.children[1].children[0].color = { when: '(raise > 45)', on: '#ff0000', off: '#00ff00' };
    const viewer = await mounted(document);
    const body = meshAt(viewer, 'worker', 'body');
    const colour = () => (body.material as THREE.MeshStandardMaterial).color.getHexString();
    expect(colour()).toBe('00ff00');
    pose(viewer, { raise: 80 });
    expect(colour()).toBe('ff0000');
    expect(meshAt(viewer, 'worker', 'body')).toBe(body);
    expect(viewer.assembly().children[1].children[0].color).toBe('#ff0000');
  });
});

describe('what a host does with a part, on a part of a figure', () => {
  const two = (): Node => documentOf([
    worker(), worker({ name: 'other', color: '#4488cc', operations: [['t', ['300', '0', '0']]],
                       bones: BONES.map(({ turns, ...bone }) =>
                         (bone.name === 'arm' ? { ...bone, turns: [['r', 'nod', [0, 1, 0]]] } : bone)) }),
  ]);

  it('hides, focuses, highlights, ghosts and puts back one figure and leaves the other as it was', async () => {
    const viewer = await mounted(two());
    const one = meshAt(viewer, 'worker', 'body');
    const other = meshAt(viewer, 'other', 'body');
    const plain = [one.material, other.material];
    expect((one.material as THREE.MeshStandardMaterial).color.getHexString()).toBe('cc8844');
    expect((other.material as THREE.MeshStandardMaterial).color.getHexString()).toBe('4488cc');

    viewer.setVisible(['worker'], false);
    expect(groupAt(viewer, ['worker']).visible).toBe(false);
    expect(groupAt(viewer, ['other']).visible && other.visible).toBe(true);
    viewer.setVisible(['worker'], true);
    viewer.setRoot(['other']);
    expect(groupAt(viewer, ['worker']).visible).toBe(false);
    viewer.setRoot(null);

    const undo = viewer.highlight([['other', 'body']], { others: 'ghost' });
    const ghost = one.material as THREE.MeshStandardMaterial;
    expect(ghost.transparent && ghost.opacity < 0.2 && !ghost.depthWrite).toBe(true);
    expect((other.material as THREE.MeshStandardMaterial).emissive.getHexString()).toBe('ffb000');
    undo();
    expect([one.material, other.material]).toEqual(plain);
    expect(one.material).toBe(plain[0]);
  });

  it('shows the coat alone on the layer that holds only it, bent as the figure stands', async () => {
    const document = WORKS();
    document.layers = [{ key: 'clothes', label: 'Clothes' }];
    document.root.children[1].children[2].layers = ['clothes'];
    const viewer = await mounted(document);
    viewer.show(viewer.layer('clothes'));
    pose(viewer, { bow: 40 });
    const drawn = (name: string) => {
      const mesh = meshAt(viewer, 'worker', name);
      return mesh.visible && mesh.parent!.visible && groupAt(viewer, ['worker']).visible;
    };
    expect(['body', 'hat', 'coat'].map(drawn)).toEqual([false, false, true]);
    expect(farthest(shaded(meshAt(viewer, 'worker', 'coat'), 'position'),
                    cornersOf(COAT, posed(COAT, { bow: 40 })))).toBeLessThan(1e-3);
  });
});

describe('a figure poses with the machine', () => {
  it('is drawn in the frame that moved it, with the part the same input moves', async () => {
    const document = WORKS();
    document.root.children[0].operations[0][1] = 'raise';
    const viewer = await mounted(document);
    const machine = viewer.machine()!;
    machine.run();
    void machine.signal('raise', { to: 60, duration: 1 });
    for (let frame = 0; frame < 10; frame += 1) {
      const before = bench.renders;
      await frames(1, 50);
      const { raise } = machine.state();
      expect(bench.renders).toBe(before + 1);
      const turned = new THREE.Vector3(1, 0, 0).transformDirection(groupAt(viewer, ['wheel']).matrixWorld);
      expect(Math.atan2(-turned.z, turned.x) * 180 / Math.PI).toBeCloseTo(raise, 6);
      expect(farthest(shaded(meshAt(viewer, 'worker', 'body'), 'position'),
                      posed(BODY, { raise }))).toBeLessThan(1e-3);
    }
    expect(machine.state().raise).toBeGreaterThan(20);
  });

  it('beside a motor that stands still, is drawn in the frames that bend it and in no other', async () => {
    const viewer = await mounted(MOTORED());
    const machine = viewer.machine()!;
    machine.run();
    await frames(2);
    let drawn = bench.renders;
    await frames(20);
    expect(bench.renders).toBe(drawn);
    void machine.signal('bow', { to: 40, duration: 1 });
    for (let frame = 0; frame < 10; frame += 1) {
      drawn = bench.renders;
      await frames(1, 50);
      expect(bench.renders).toBe(drawn + 1);
      expect(farthest(shaded(meshAt(viewer, 'worker', 'body'), 'position'),
                      posed(BODY, { bow: machine.state().bow }))).toBeLessThan(1e-3);
    }
    expect(machine.state().bow).toBeGreaterThan(15);
    await frames(20, 50);
    expect(machine.state().bow).toBe(40);
    drawn = bench.renders;
    await frames(20);
    expect(bench.renders).toBe(drawn);
  });

  it('is bent while the motor whose part its arm follows turns, and left while that motor stands', async () => {
    const document = MOTORED();
    document.root.children[1].bones = BONES.map((bone) => (bone.name === 'arm'
      ? { ...bone, turns: [['r', '(0 - _b4)', [0, 1, 0]]] } : bone));
    const viewer = await mounted(document);
    const machine = viewer.machine()!;
    machine.run();
    await frames(2);
    const turns = (): number => evaluated('(0 - _b4)');
    (evalExpr as unknown as ReturnType<typeof vi.fn>).mockClear();
    await frames(20);
    expect(turns()).toBe(0);
    void machine.signal('spin', { to: 90, duration: 0.1 });
    for (let frame = 0; frame < 10; frame += 1) {
      const [drawn, bent] = [bench.renders, turns()];
      await frames(1, 50);
      expect(bench.renders).toBe(drawn + 1);
      expect(turns()).toBe(bent + 1);
      const { bank } = machine.snapshot();
      const raise = bank._rate0_carried
        + (bank.time - bank._rate0_since) * (bank._rate0_rate + bank.spin) / 2;
      expect(farthest(shaded(meshAt(viewer, 'worker', 'body'), 'position'),
                      posed(BODY, { raise }))).toBeLessThan(1e-3);
    }
    void machine.signal('spin', { to: 0, duration: 0.1 });
    await frames(4, 50);
    const [drawn, bent] = [bench.renders, turns()];
    await frames(20);
    expect(bench.renders).toBe(drawn);
    expect(turns()).toBe(bent);
  });

  it('is worked out and not drawn while the turning motor leaves every bone where it stands', async () => {
    const document = MOTORED();
    document.root.children = [worker({ bones: BONES.map((bone) => (bone.name === 'arm'
      ? { ...bone, turns: [['r', '(_b4 * nod)', [0, 1, 0]]] } : bone)) })];
    const viewer = await mounted(document);
    const machine = viewer.machine()!;
    machine.run();
    void machine.signal('spin', { to: 90, duration: 0.1 });
    await frames(10);
    const [drawn, turned] = [bench.renders, evaluated('(_b4 * nod)')];
    const bent = bendings();
    await frames(20);
    expect(evaluated('(_b4 * nod)')).toBe(turned + 20);
    expect(bench.renders).toBe(drawn);
    expect(bent.count).toBe(0);
  });

  it('hidden, draws nothing while its arm moves, and is shown where the arm is', async () => {
    const document = MOTORED();
    document.root.children = [worker({ bones: BONES.map((bone) => (bone.name === 'arm'
      ? { ...bone, turns: [['r', '(0 - _b4)', [0, 1, 0]]] } : bone)) })];
    const viewer = await mounted(document);
    const machine = viewer.machine()!;
    machine.run();
    void machine.signal('spin', { to: 90, duration: 0.1 });
    await frames(10);
    viewer.setVisible(['worker'], false);
    let drawn = bench.renders;
    await frames(20);
    expect(bench.renders).toBe(drawn);
    viewer.setVisible(['worker'], true);
    expect(bench.renders).toBe(drawn + 1);
    const { bank } = machine.snapshot();
    const raise = bank._rate0_carried
      + (bank.time - bank._rate0_since) * (bank._rate0_rate + bank.spin) / 2;
    expect(raise).toBeGreaterThan(20);
    expect(farthest(shaded(meshAt(viewer, 'worker', 'body'), 'position'),
                    posed(BODY, { raise }))).toBeLessThan(1e-3);
    drawn = bench.renders;
    await frames(5);
    expect(bench.renders).toBe(drawn + 5);
  });

  it('evaluates no turn, bends nothing and draws nothing on its account while another input moves', async () => {
    const viewer = await mounted(WORKS());
    const machine = viewer.machine()!;
    machine.run();
    await frames(2);
    (evalExpr as unknown as ReturnType<typeof vi.fn>).mockClear();
    const bent = bendings();
    void machine.signal('spin', { to: 90, duration: 1 });
    await frames(70);
    expect(machine.state().spin).toBe(90);
    expect(evaluated('spin')).toBeGreaterThan(50);
    expect(evaluated(...TURNS)).toBe(0);
    expect(bent.count).toBe(0);
    const still = bench.renders;
    await frames(20);
    expect(bench.renders).toBe(still);
  });

  it('draws nothing and bends nothing for a pose that leaves every bone where it stands', async () => {
    const document = WORKS();
    const chest = BONES.map((bone) => (bone.name === 'chest'
      ? { ...bone, turns: [['r', '(spin * 0)', [1, 0, 0]]] } : bone));
    document.root.children = [worker({ bones: chest })];
    delete document.controls;
    const viewer = await mounted(document);
    const machine = viewer.machine()!;
    machine.run();
    await frames(2);
    viewer.partOnScreen(['worker', 'body']);
    const bent = bendings();
    const drawn = bench.renders;
    void machine.signal('spin', { to: 90, duration: 0.2 });
    await frames(20);
    expect(machine.state().spin).toBe(90);
    expect(bench.renders).toBe(drawn);
    viewer.partOnScreen(['worker', 'body']);
    expect(bent.count).toBe(0);
  });

  it('refuses a turn that is not finite, naming the figure and the bone, nothing moved', async () => {
    const document = WORKS();
    const arm = BONES.map((bone) => (bone.name === 'arm'
      ? { ...bone, turns: [['r', 'sqrt((10 - raise))', [0, 1, 0]]] } : bone));
    document.root.children[1].bones = arm;
    document.root.children[0].operations[0][1] = 'raise';
    const viewer = await mounted(document);
    pose(viewer, { raise: 5 });
    const mesh = meshAt(viewer, 'worker', 'body');
    const stood = picked(mesh);
    const matrix = groupAt(viewer, ['wheel']).matrix.clone();
    const machine = viewer.machine()!;
    void Promise.resolve(machine.signal('raise', { to: 20, duration: 1 })).catch(() => undefined);
    expect(() => machine.run(1)).toThrow(/worker bone "arm" turn 0 .*evaluated to NaN/);
    expect(machine.state().raise).toBe(5);
    expect(picked(mesh)).toEqual(stood);
    expect(groupAt(viewer, ['wheel']).matrix.equals(matrix)).toBe(true);
  });

  it('counts an input only its turns read as one that places something', async () => {
    const viewer = await mounted(WORKS());
    expect(() => viewer.machine()!.signal('raise', { to: 3, duration: 0 }))
      .toThrow(/the position of 'worker' reads 'raise'/);
    expect(assertRenderable(WORKS() as never, '/works.json').machine.positions.get('bow')).toBe('worker');
  });
});

describe('parts of figures that name one file share its geometry', () => {
  const crowd = (count: number): Node => documentOf(Array.from({ length: count }, (_, index) => worker({
    name: `worker_${index}`, operations: [['t', [`${40 * index}`, '0', '0']]],
  })));
  const drawnGeometries = (): Set<THREE.BufferGeometry> => {
    const found = new Set<THREE.BufferGeometry>();
    scene().traverse((object) => { if (object instanceof THREE.Mesh) found.add(object.geometry); });
    return found;
  };

  it('asks for one body for ten people, and frees it and every figure\'s own data', async () => {
    const viewer = await mounted(crowd(10));
    expect([...bench.requests].sort()).toEqual(['body.skin', 'coat.skin', 'hat.skin']);
    expect(drawnGeometries().size).toBe(3);
    const skeletons = new Set(Array.from({ length: 10 }, (_, index) =>
      meshAt(viewer, `worker_${index}`, 'body').skeleton));
    expect(skeletons.size).toBe(10);
    const held = geometryCensus().filter((row) => row.url.startsWith('http://view.test/'));
    expect(held.map((row) => row.holders)).toEqual([10, 10, 10]);

    const freed: string[] = [];
    drawnGeometries().forEach((geometry) =>
      geometry.addEventListener('dispose', () => freed.push('geometry')));
    skeletons.forEach((skeleton) => {
      skeleton.computeBoneTexture();
      skeleton.boneTexture!.addEventListener('dispose', () => freed.push('texture'));
    });
    opened.splice(opened.indexOf(viewer), 1);
    viewer.dispose();
    expect(freed.filter((one) => one === 'geometry')).toHaveLength(3);
    expect(freed.filter((one) => one === 'texture')).toHaveLength(10);
    expect(geometryCensus()).toEqual([]);
  });

  it('shares nothing of a pose: each figure is bent by its own', async () => {
    const document = crowd(2);
    document.root.children[1].bones = BONES.map(({ turns, ...bone }) => bone);
    const viewer = await mounted(document);
    pose(viewer, { raise: 70 });
    expect(farthest(picked(meshAt(viewer, 'worker_0', 'body')), posed(BODY, { raise: 70 }))).toBeLessThan(1e-4);
    expect(farthest(picked(meshAt(viewer, 'worker_1', 'body')), posed(BODY, {}))).toBeLessThan(1e-4);
  });

  const LONGER = joined(TRUNK, tube('x', every(10, 210, 10), 5, [0, 0, 180], (x) =>
    (x < 30 ? [[1, 1]] : [[2, 1]])));

  it.each(['the file\'s time', 'the file\'s path'])(
    'draws a republished figure whole from the new document: %s', async (which) => {
      const document = crowd(2);
      const viewer = await mounted(document);
      pose(viewer, { raise: 30 });
      const other = meshAt(viewer, 'worker_1', 'body');
      bench.requests = [];
      const moved = BONES.map((bone) => (bone.name === 'arm' ? { ...bone, head: [50, 0, 180] as Vec } : bone));
      document.root.children[0].bones = moved;
      if (which === 'the file\'s time') {
        bench.files.set('body.skin', skinBytes(LONGER));
        document.root.children[0].children[0].skin = { model: 'body.skin', mtime: 2 };
      } else {
        bench.files.set('long.skin', skinBytes(LONGER));
        document.root.children[0].children[0].skin = { model: 'long.skin', mtime: 1 };
      }
      await republish(viewer, document);
      expect(bench.requests).toEqual([which === 'the file\'s time' ? 'body.skin' : 'long.skin']);
      const bank = { raise: 30 };
      expect(farthest(picked(meshAt(viewer, 'worker_0', 'body')), posed(LONGER, bank, moved))).toBeLessThan(1e-4);
      expect(farthest(picked(meshAt(viewer, 'worker_0', 'hat')), posed(HAT, bank, moved))).toBeLessThan(1e-4);
      expect(meshAt(viewer, 'worker_1', 'body')).toBe(other);
      expect(farthest(picked(other), posed(BODY, bank))).toBeLessThan(1e-4);
    });

  it('takes new bones and new turns without a request, and frees the skeleton they replace', async () => {
    const document = crowd(2);
    const viewer = await mounted(document);
    pose(viewer, { raise: 30, nod: 15 });
    const body = meshAt(viewer, 'worker_0', 'body');
    const other = meshAt(viewer, 'worker_1', 'body').skeleton;
    const old = body.skeleton;
    old.computeBoneTexture();
    const freed = vi.fn();
    old.boneTexture!.addEventListener('dispose', freed);
    bench.requests = [];
    const turned = BONES.map((bone) => (bone.name === 'arm'
      ? { ...bone, head: [20, 0, 180] as Vec, turns: [['r', 'nod', [0, 0, 1]] as Turn] } : bone));
    document.root.children[0].bones = turned;
    await republish(viewer, document);
    expect(bench.requests).toEqual([]);
    expect(meshAt(viewer, 'worker_0', 'body')).toBe(body);
    expect(farthest(picked(body), posed(BODY, { raise: 30, nod: 15 }, turned))).toBeLessThan(1e-4);
    expect(farthest(shaded(body, 'position'), posed(BODY, { raise: 30, nod: 15 }, turned))).toBeLessThan(1e-3);
    expect(freed).toHaveBeenCalledTimes(1);
    expect(meshAt(viewer, 'worker_1', 'body').skeleton).toBe(other);
    pose(viewer, { nod: 40 });
    expect(farthest(picked(body), posed(BODY, { raise: 30, nod: 40 }, turned))).toBeLessThan(1e-4);
    (evalExpr as unknown as ReturnType<typeof vi.fn>).mockClear();
    pose(viewer, { raise: 10 });
    expect(farthest(picked(body), posed(BODY, { raise: 10, nod: 40 }, turned))).toBeLessThan(1e-4);
  });

  it('keeps the whole figure when a republish names a file of other bones', async () => {
    const document = crowd(1);
    const viewer = await mounted(document);
    pose(viewer, { raise: 30 });
    const body = meshAt(viewer, 'worker_0', 'body');
    document.root.children[0].bones = BONES.map((bone) =>
      (bone.name === 'arm' ? { ...bone, name: 'wing' } : bone));
    bench.documents.set(last(), JSON.stringify(document));
    await expect(viewer.manifestChanged()).rejects.toThrow(/body\.skin.*worker_0/s);
    expect(meshAt(viewer, 'worker_0', 'body')).toBe(body);
    expect(farthest(picked(body), posed(BODY, { raise: 30 }))).toBeLessThan(1e-4);
  });

  it('turns a part of a figure to a rigid part and back, freeing what it leaves', async () => {
    const document = WORKS();
    const viewer = await mounted(document);
    const rigid = structuredClone(document);
    rigid.root.children[1] = { ...worker(), bones: undefined, children: [
      { name: 'body', type: 'Body', color: null, operations: [], model: 'wheel.stl', mtime: 1 }] };
    await republish(viewer, rigid);
    expect(meshAt(viewer, 'worker', 'body')).not.toBeInstanceOf(THREE.SkinnedMesh);
    expect(geometryCensus().map((row) => row.url.split('/').pop())).toEqual(['wheel.stl', 'wheel.stl']);
    await republish(viewer, document);
    pose(viewer, { raise: 30 });
    expect(farthest(picked(meshAt(viewer, 'worker', 'body')), posed(BODY, { raise: 30 }))).toBeLessThan(1e-4);
  });

  it('does nothing for a changed artifact only skins name', async () => {
    const viewer = await mounted(crowd(1));
    const body = meshAt(viewer, 'worker_0', 'body');
    const { geometry } = body;
    bench.requests = [];
    await viewer.artifactChanged('body.skin');
    expect(bench.requests).toEqual([]);
    expect(meshAt(viewer, 'worker_0', 'body')).toBe(body);
    expect(body.geometry).toBe(geometry);
  });
});

describe('a part of a figure is found where it stands', () => {
  it('has bounds that enclose the posed part and are a rigid part\'s for one bone', async () => {
    const viewer = await mounted(WORKS());
    for (const bank of STATES) {
      pose(viewer, bank);
      const full = { ...viewer.machine()!.state() } as Bank;
      scene().updateMatrixWorld(true);
      for (const [name, body] of [['body', BODY], ['hat', HAT], ['coat', COAT]] as const) {
        const mesh = meshAt(viewer, 'worker', name);
        const own = posed(body, full);
        const slack = 1e-3;
        const { boundingBox, boundingSphere } = mesh;
        own.forEach((at) => {
          expect(boundingBox!.distanceToPoint(vector(at)), name).toBeLessThan(slack);
          expect(boundingSphere!.distanceToPoint(vector(at)), name).toBeLessThan(slack);
        });
        const box = worldBounds([mesh]);
        inWorld(own, full).forEach((at) => {
          expect(box.distanceToPoint(vector(at)), `${name} in the world`).toBeLessThan(slack);
        });
      }
      // A rigid part's: the eight corners of its box at rest, each where the
      // bone and the figure carry it.
      const { min, max } = boxOf(HAT.vertices);
      const corners = Array.from({ length: 8 }, (_, i) => [
        i & 1 ? max.x : min.x, i & 2 ? max.y : min.y, i & 4 ? max.z : min.z] as Vec);
      const rigid = boxOf(inWorld(corners.map((at) => carried(at, 3, full)), full));
      const found = worldBounds([meshAt(viewer, 'worker', 'hat')]);
      expect(found.min.distanceTo(rigid.min)).toBeLessThan(1e-4);
      expect(found.max.distanceTo(rigid.max)).toBeLessThan(1e-4);
      const middle = rigid.getCenter(new THREE.Vector3());
      const reach = Math.max(...HAT.vertices.map((at) =>
        vector(at).distanceTo(boxOf(HAT.vertices).getCenter(new THREE.Vector3()))));
      const sphere = meshAt(viewer, 'worker', 'hat').boundingSphere!.clone()
        .applyMatrix4(meshAt(viewer, 'worker', 'hat').matrixWorld);
      expect(sphere.center.distanceTo(middle)).toBeLessThan(1e-4);
      expect(sphere.radius).toBeCloseTo(reach, 4);
    }
  });

  it('answers the hat\'s place a hundred times without bending for the rectangle, and each part a probe reaches once', async () => {
    const viewer = await mounted(WORKS());
    pose(viewer, { raise: 40, heading: 30 });
    const bent = bendings();
    const boxes = vi.spyOn(THREE.SkinnedMesh.prototype, 'computeBoundingBox');
    const spheres = vi.spyOn(THREE.SkinnedMesh.prototype, 'computeBoundingSphere');
    const byThree = vi.spyOn(THREE.SkinnedMesh.prototype, 'applyBoneTransform');
    const seen = new Set<string>();
    for (let frame = 0; frame < 100; frame += 1) {
      const angle = frame / 100;
      viewer.setView({ camera: [900 * Math.sin(angle), -900 * Math.cos(angle), 260],
                       target: [0, 0, 200], up: [0, 0, 1], fov: 40 });
      const place = viewer.partOnScreen(['worker', 'hat'])!;
      expect(place.point).not.toBeNull();
      seen.add(`${place.rect.x.toFixed(3)} ${place.rect.width.toFixed(3)}`);
    }
    expect(seen.size).toBe(100);
    expect(bent.count).toBeLessThanOrEqual(3);
    expect(bent.count).toBeGreaterThan(0);
    expect(boxes).not.toHaveBeenCalled();
    expect(spheres).not.toHaveBeenCalled();
    expect(byThree).not.toHaveBeenCalled();
  });

  it('bends a part once for every probe of a pose, again after the next, and never one the rays miss', async () => {
    const document = WORKS();
    // The worker is ghosted, so the search sees through it and asks every
    // probe of the grid; a second one stands where no ray of them passes.
    document.root.children.push(worker({ name: 'far', operations: [['t', ['0', '0', '-5000']]] }));
    const viewer = await mounted(document);
    const ray = vi.spyOn(THREE.Raycaster.prototype, 'intersectObject');
    const bent = bendings();
    const covered = viewer.highlight([['wheel']], { others: 'ghost' });
    expect(viewer.partOnScreen(['worker', 'body'])!.point).toBeNull();
    expect(ray.mock.calls.length).toBe(50);
    const once = bent.count;
    expect(once).toBeGreaterThan(0);
    expect(once).toBeLessThanOrEqual(3);
    viewer.partOnScreen(['worker', 'body']);
    expect(bent.count).toBe(once);
    pose(viewer, { raise: 20 });
    expect(bent.count).toBe(once);
    viewer.partOnScreen(['worker', 'body']);
    expect(bent.count).toBe(2 * once);
    covered();
  });

  it('reaches the raised hand where it is drawn, and nothing where it was at rest', async () => {
    const viewer = await mounted(WORKS());
    const hand: Vec = [105, 0, 180];
    expect(pressReaches(viewer, hand)).toBe(true);
    pose(viewer, { raise: 80 });
    expect(pressReaches(viewer, carried(hand, 2, { raise: 80 }))).toBe(true);
    expect(pressReaches(viewer, hand)).toBe(false);
  });

  it('is drawn when only the raised arm is in view, and frames where it stands', async () => {
    const viewer = await mounted(WORKS());
    pose(viewer, { raise: 80 });
    const hand = carried([105, 0, 180], 2, { raise: 80 });
    viewer.setView({ camera: [hand[0], -60, hand[2]], target: [...hand], up: [0, 0, 1], fov: 20 });
    scene().updateMatrixWorld(true);
    const body = meshAt(viewer, 'worker', 'body');
    const { camera: at, target, fov } = viewer.view();
    const camera = new THREE.PerspectiveCamera(fov, bench.width / bench.height, 1, 1000);
    camera.up.set(0, 0, 1);
    camera.position.copy(at as unknown as THREE.Vector3);
    camera.lookAt(target as unknown as THREE.Vector3);
    camera.updateMatrixWorld();
    const frustum = new THREE.Frustum().setFromProjectionMatrix(
      new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    expect(frustum.intersectsObject(body)).toBe(true);
    viewer.setRoot(['worker', 'hat']);
    const framed = viewer.view().target as unknown as THREE.Vector3;
    const middle = boxOf(posed(HAT, { raise: 80 })).getCenter(new THREE.Vector3());
    expect(framed.distanceTo(middle)).toBeLessThan(1e-3);
  });
});

describe('a document whose figure the viewer cannot read is refused by name', () => {
  const refused = (change: (figure: Node, document: Node) => void): (() => void) => {
    const document = WORKS();
    change(document.root.children[1], document);
    return () => { assertRenderable(document as never, '/works.json'); };
  };
  const bones = (change: (bones: Node[]) => void) => (figure: Node): void => {
    figure.bones = structuredClone(BONES);
    change(figure.bones);
  };

  it.each<[string, (figure: Node, document: Node) => void, RegExp]>([
    ['bones that are not a list', (figure) => { figure.bones = { hip: [0, 0, 0] }; },
     /"worker".*"bones" is not a list/s],
    ['a bone that is not an object', bones((list) => { list[1] = 3 as never; }),
     /"worker".*bone at index 1 is not an object/s],
    ['a bone without a name', bones((list) => { delete list[2].name; }),
     /"worker".*bone at index 2 declares no name/s],
    ['two bones of one name', bones((list) => { list[2].name = 'chest'; }),
     /"worker".*"chest" twice/s],
    ['a head of two numbers', bones((list) => { list[2].head = [1, 2]; }),
     /"worker".*bone "arm".*head/s],
    ['a head that is not finite', bones((list) => { list[2].head = [1, 2, null]; }),
     /"worker".*bone "arm".*head/s],
    ['a parent that comes after', bones((list) => { list[1].parent = 2; }),
     /"worker".*bone "chest".*parent.*2/s],
    ['a bone attached to itself', bones((list) => { list[1].parent = 1; }),
     /"worker".*bone "chest".*parent.*1/s],
    ['a parent that is not a place in the list', bones((list) => { list[1].parent = 'hip'; }),
     /"worker".*bone "chest".*parent.*"hip"/s],
    ['turns that are not a list', bones((list) => { list[2].turns = 'raise'; }),
     /"worker".*bone "arm".*turn/s],
    ['a turn that is a slide', bones((list) => { list[2].turns = [['t', ['1', '2', '3']]]; }),
     /"worker".*bone "arm".*turn 0.*not a rotation/s],
    ['a turn about two numbers', bones((list) => { list[2].turns = [['r', 'raise', [0, 1]]]; }),
     /"worker".*bone "arm".*turn 0.*not a rotation/s],
    ['a turn by a name nobody declares', bones((list) => { list[2].turns = [['r', 'ghost', [0, 1, 0]]]; }),
     /"worker".*bone "arm".*ghost/s],
    ['a skin outside a figure', (_figure, document) => {
      document.root.children[0] = part('wheel', 'body.skin');
    }, /"wheel".*skin.*not directly under a figure/s],
    ['a skin below a part of a figure', (figure) => {
      figure.children[0] = { name: 'inner', type: 'Inner', color: null, operations: [],
                             children: [part('body', 'body.skin')] };
    }, /"body".*skin.*not directly under a figure/s],
    ['a skin beside a model', (figure) => { figure.children[0].model = 'wheel.stl'; },
     /"body".*skin.*beside a "model"/s],
    ['a skin beside a flexible spec', (figure) => { figure.children[0].flexible = {}; },
     /"body".*skin.*beside a "flexible"/s],
    ['a skin beside markings', (figure) => { figure.children[0].markings = []; },
     /"body".*skin.*beside a "markings"/s],
    ['a skin beside children', (figure) => { figure.children[0].children = []; },
     /"body".*skin.*beside a "children"/s],
    ['a skin that names no file', (figure) => { figure.children[0].skin = { mtime: 1 }; },
     /"body".*skin.*names no file/s],
    ['a skin that is only a path', (figure) => { figure.children[0].skin = 'body.skin'; },
     /"body".*skin.*names no file/s],
  ])('%s', (_name, change, message) => {
    expect(() => assertRenderable(WORKS() as never, '/works.json').settlement.abandoned()).not.toThrow();
    expect(refused(change)).toThrow(message);
    expect(refused(change)).toThrow(/^\/works\.json/);
  });

  it('draws nothing of a document it refuses', async () => {
    const document = WORKS();
    document.root.children[1].bones[1].parent = undefined;
    document.root.children[1].bones = structuredClone(BONES);
    document.root.children[1].bones[1].parent = 3;
    bench.documents.set('http://view.test/refused/doc.json', JSON.stringify(document));
    await expect(mount(container, 'http://view.test/refused/doc.json', {}))
      .rejects.toThrow(/"worker".*bone "chest"/s);
    expect(bench.requests).toEqual([]);
    expect(bench.renders).toBe(0);
  });
});

describe('a file that is not a figure\'s geometry fails as a model file does', () => {
  const written = (bytes: ArrayBuffer, change: (view: DataView) => void): ArrayBuffer => {
    const copy = bytes.slice(0);
    change(new DataView(copy));
    return copy;
  };
  const start = (bytes: ArrayBuffer): number => 12 + new DataView(bytes).getUint32(8, true);
  const v = BODY.vertices.length;
  const c = BODY.corners.length;

  it.each<[string, () => ArrayBuffer | undefined, RegExp]>([
    ['one that is not there', () => undefined, /body\.skin.*404/s],
    ['one without the mark', () => stlBytes(10), /body\.skin.*MSKN/s],
    ['one of three bytes', () => new ArrayBuffer(3), /body\.skin.*MSKN/s],
    ['one of another format', () => written(skinBytes(BODY), (view) => view.setUint32(4, 2, true)),
     /body\.skin.*format.*2/s],
    ['one cut inside its header', () => skinBytes(BODY).slice(0, 40), /body\.skin.*cut short/s],
    ['one whose header is not JSON', () => written(skinBytes(BODY), (view) => view.setUint8(12, 0x21)),
     /body\.skin.*header/s],
    ['one whose header counts nothing', () => skinBytes(BODY, { vertices: 'many' }),
     /body\.skin.*header/s],
    ['one whose header lists no bones', () => skinBytes(BODY, { bones: 4 }), /body\.skin.*header/s],
    ['one cut short', () => skinBytes(BODY).slice(0, -4), /body\.skin.*cut short/s],
    ['one with bytes to spare', () => {
      const bytes = new Uint8Array(skinBytes(BODY).byteLength + 4);
      bytes.set(new Uint8Array(skinBytes(BODY)));
      return bytes.buffer;
    }, /body\.skin.*bytes/s],
    ['one naming a bone it does not have', () => {
      const bytes = skinBytes(BODY);
      return written(bytes, (view) => view.setUint16(start(bytes) + 12 * v, 4, true));
    }, /body\.skin.*bone 4/s],
    ['one drawing a vertex it does not have', () => {
      const bytes = skinBytes(BODY);
      return written(bytes, (view) => view.setUint32(start(bytes) + 36 * v, v, true));
    }, new RegExp(`body\\.skin.*vertex ${v}`, 's')],
    ['one whose triangle names a corner it does not have', () => {
      const bytes = skinBytes(BODY);
      return written(bytes, (view) => view.setUint32(start(bytes) + 36 * v + 16 * c, c, true));
    }, new RegExp(`body\\.skin.*corner ${c}`, 's')],
    ['one of another skeleton', () => skinBytes({ ...BODY, names: ['hip', 'arm', 'chest', 'head'] }),
     /body\.skin.*"worker"/s],
    ['one of a skeleton with a bone more', () => skinBytes({ ...BODY, names: [...NAMES, 'tail'] }),
     /body\.skin.*"worker"/s],
  ])('%s', async (_name, bytes, message) => {
    const made = bytes();
    if (made === undefined) bench.files.delete('body.skin');
    else bench.files.set('body.skin', made);
    await expect(mounted(WORKS())).rejects.toThrow(message);
    expect(bench.renders).toBe(0);
    expect(geometryCensus()).toEqual([]);
  });
});
