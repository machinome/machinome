/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The viewer draws when the picture changed, and only then (OpenSpec
// `draw-only-when-the-picture-changes`; "A continuous viewer draws a frame
// only when its picture has changed"). The bench of that change's design
// Decision 8: the REAL `mount()` in jsdom, with three.js's `WebGLRenderer`
// replaced by a counting renderer whose `render` does to the scene graph
// what three.js 0.156.1's does before it draws, and whose animation loop
// is kept and driven here frame by frame, with timestamps the test
// chooses. Nothing else of the viewer is replaced: the trees, the holder,
// the machine, the orbit controls and the pointer surface are the ones a
// page gets. Every frame runs the machine by its wall seconds times the
// speed; a frame that leaves every part in sight as it was draws nothing.
//
// D, the detector, reads everything a draw reads -- the camera, the
// canvas's size, and for every object of the scene its identity, its
// parent, `visible`, its world matrix, its layers, `renderOrder`,
// `frustumCulled`, a mesh's material and geometry and their versions, a
// light's colour and intensity -- and `expectDrawn()` fails, naming the
// field, when the present reading differs from the one taken at the last
// draw. Of an object that is not `visible` a draw reads that and passes by
// it and all that is under it (`WebGLRenderer.projectObject`, three.js
// 0.156.1), and so does D. What D cannot see: a material property written
// in place without its version, a buffer written without its version,
// state outside three.js objects, pixels.
//
// The documents are of the one form: the framework's corpus, the fixtures
// its export regenerated at version 18, and a flexible part exported the
// same way (`VALVETRAIN`).

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import * as THREE from 'three';
import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import type { MockInstance } from 'vitest';
import { mount } from './viewer';
import type { Outcome, ViewerHandle, ViewerOptions } from './viewer';
import { WidgetTree } from './tree';
import type { Changed } from './tree';
import { clockAdvance } from './runtime/clock';
import { COUNTERS, counting } from './runtime/counters';

// ---------------------------------------------------------------------
// The bench's shared state, reachable from the mocked modules.

type Reading = Array<[string, unknown]>;

const bench = vi.hoisted(() => ({
  now: 0,
  renders: 0,
  sizes: 0,
  width: 800,
  height: 600,
  loop: undefined as ((timestamp: number) => void) | null | undefined,
  loopCalls: [] as unknown[],
  scene: undefined as unknown,
  camera: undefined as unknown,
  canvas: undefined as unknown,
  record: undefined as unknown,
  read: undefined as undefined
    | ((scene: unknown, camera: unknown, canvas: unknown) => unknown),
  observers: [] as Array<{
    callback: (entries: unknown[], observer: unknown) => void;
    self: unknown; connected: boolean;
  }>,
  load: undefined as undefined | ((url: string) => Promise<unknown>),
  documents: new Map<string, string>(),
  posed: [] as string[],
}));

// Each part whose placement is worked out, by path; the work is the
// viewer's own.
vi.mock('./operations', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./operations')>();
  return {
    ...actual,
    operationsMatrixScoped: (
      ...given: Parameters<typeof actual.operationsMatrixScoped>) => {
      bench.posed.push((given[2] ?? []).join('.'));
      return actual.operationsMatrixScoped(...given);
    },
  };
});

vi.mock('three', async (importOriginal) => {
  const actual = await importOriginal<typeof import('three')>();
  /** What a page's renderer is to the viewer, minus the GPU: `render`
   * brings the scene's and the camera's world matrices up to date as
   * three.js 0.156.1's does before drawing (`WebGLRenderer.js` 1044,
   * 1048), counts, and records D's reading of what it would draw. */
  class CountingRenderer {
    readonly domElement: HTMLCanvasElement;
    private ratio = 1;
    constructor() {
      const canvas = document.createElement('canvas');
      this.domElement = canvas;
      bench.canvas = canvas;
      canvas.getBoundingClientRect = () => ({
        left: 0, top: 0, x: 0, y: 0, width: bench.width, height: bench.height,
        right: bench.width, bottom: bench.height, toJSON() { return {}; },
      }) as DOMRect;
      Object.defineProperty(canvas, 'clientWidth', { get: () => bench.width });
      Object.defineProperty(canvas, 'clientHeight', { get: () => bench.height });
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
      bench.camera = camera;
      bench.record = bench.read?.(scene, camera, this.domElement);
    }
    setSize(width: number, height: number): void {
      bench.sizes += 1;
      this.domElement.width = Math.floor(width * this.ratio);
      this.domElement.height = Math.floor(height * this.ratio);
    }
    setAnimationLoop(callback: ((timestamp: number) => void) | null): void {
      bench.loopCalls.push(callback);
      bench.loop = callback;
    }
    setPixelRatio(ratio: number): void { this.ratio = ratio; }
    getPixelRatio(): number { return this.ratio; }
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

vi.mock('three/examples/jsm/loaders/STLLoader.js', async () => {
  const actual = await vi.importActual<typeof import('three')>('three');
  return {
    STLLoader: class {
      loadAsync(url: string): Promise<unknown> {
        return bench.load !== undefined ? bench.load(url)
          : Promise.resolve(new actual.BoxGeometry(2, 3, 4));
      }
    },
  };
});


// ---------------------------------------------------------------------
// Documents.

// jsdom gives `import.meta.url` no file scheme, so the fixtures are found
// from this file's directory.
const FIXTURES = resolve(__dirname, '../../../../../tests/fixtures');
const fixture = (path: string): string =>
  readFileSync(resolve(FIXTURES, path), 'utf8');

const corpus = JSON.parse(readFileSync(resolve(__dirname, 'machine-corpus.json'), 'utf8')) as {
  machines: { name: string; document: Record<string, unknown> }[];
};
const fromCorpus = (name: string): string => {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  return JSON.stringify(found.document);
};

/** The framework's `tests/flexible_project/spring.py:Valvetrain`, a spring
 * whose height its driver `lift` sets, as `machinome export
 * tests/flexible_project/spring.py:Valvetrain --no-widget` wrote it,
 * verbatim (its models are this bench's stand-in boxes). */
const VALVETRAIN = "{\n  \"format\": \"machinome-export\",\n  \"version\": 18,\n  \"drivers\": {\n    \"lift\": {\n      \"default\": 0.0,\n      \"range\": [\n        0.0,\n        12.0\n      ],\n      \"unit\": \"mm\",\n      \"dtype\": null,\n      \"scale\": null\n    }\n  },\n  \"states\": {},\n  \"instructions\": {},\n  \"bindings\": [\n    {\n      \"name\": \"_b0\",\n      \"expression\": \"(46.8 - lift)\"\n    }\n  ],\n  \"machine\": {\n    \"identity\": \"17ba3d43e60c63679772f6eb54e13b26f910949922b2339ebc8d9c60d2e0a35e\",\n    \"clock\": \"time\",\n    \"own\": \"_own\",\n    \"commits\": [],\n    \"bounds\": [],\n    \"limits\": {\n      \"crossing_tolerance\": 1e-12,\n      \"max_crossings\": 1000\n    },\n    \"rates\": [],\n    \"plays\": []\n  },\n  \"root\": {\n    \"name\": \"Valvetrain\",\n    \"type\": \"AssemblyNode\",\n    \"color\": null,\n    \"mtime\": 1798111703.989567,\n    \"operations\": [],\n    \"children\": [\n      {\n        \"name\": \"retainer\",\n        \"type\": \"LeafNode\",\n        \"color\": null,\n        \"mtime\": 1798111703.989567,\n        \"operations\": [\n          [\n            \"t\",\n            [\n              \"0\",\n              \"0\",\n              \"_b0\"\n            ]\n          ]\n        ],\n        \"model\": \"models/flexible_project/spring-Retainer-4d4beb05cb06.stl\",\n        \"piece\": \"a282f94dac9d\"\n      },\n      {\n        \"name\": \"spring\",\n        \"type\": \"LeafNode\",\n        \"color\": null,\n        \"mtime\": 1798111703.989567,\n        \"operations\": [],\n        \"flexible\": {\n          \"tech\": \"molejo\",\n          \"spec\": {\n            \"molejo\": \"0.1\",\n            \"profile\": {\n              \"type\": \"circle\",\n              \"radius\": 2.0\n            },\n            \"path\": [\n              {\n                \"type\": \"helix\",\n                \"radius\": 14.0,\n                \"turns\": 6.5,\n                \"height\": {\n                  \"param\": \"height\"\n                }\n              }\n            ],\n            \"loop\": false,\n            \"tessellation\": {\n              \"path\": 240,\n              \"profile\": 16\n            }\n          },\n          \"params\": {\n            \"height\": \"_b0\"\n          }\n        }\n      }\n    ]\n  },\n  \"pieces\": [\n    {\n      \"id\": \"a282f94dac9d\",\n      \"name\": \"Retainer\",\n      \"sources\": [\n        \"flexible_project/spring.py\"\n      ],\n      \"models\": [\n        \"models/flexible_project/spring-Retainer-4d4beb05cb06.stl\"\n      ],\n      \"count\": 1,\n      \"size\": [\n        32.0,\n        31.990053176879883,\n        3.0\n      ],\n      \"volume\": 1055.1376950581155,\n      \"watertight\": true\n    }\n  ]\n}";

/** The `columns` export with a colour on its root, which its parts
 * inherit: a part drawn in no colour is drawn by its normals, which a
 * hover's lift does not change, so the hover cases need a coloured part. */
const COLOURED_COLUMNS = (() => {
  const document = JSON.parse(fixture('direct-motion/columns/manifest.json'));
  document.root.color = '#8899aa';
  return JSON.stringify(document);
})();

/** A shaft a motor turns at 77.7 degrees a second, a wheel that follows it
 * times the factor the input `gear` sets, which is 0, and a frame nothing
 * moves (`fixtures/neutral/README.md`). */
const NEUTRAL = fixture('neutral/manifest.json');

/** The same machine with the shaft left out of its picture, as a one-layer
 * export leaves out a part of another layer: it turns all the same. */
const SHAFTLESS = (() => {
  const document = JSON.parse(NEUTRAL);
  document.root.children = document.root.children
    .filter((child: DocNode) => child.name !== 'shaft');
  return JSON.stringify(document);
})();

const DOCUMENTS: Record<string, string> = {
  'counter.json': fromCorpus('Counter'),
  'machine.json': fromCorpus('Calculator'),
  'regulator.json': fromCorpus('Regulator'),
  'soroban.json': fromCorpus('Soroban'),
  'columns.json': fixture('direct-motion/columns/manifest.json'),
  'coloured-columns.json': COLOURED_COLUMNS,
  'spinner.json': fixture('spinner/manifest.json'),
  'marked.json': fixture('marked/manifest.json'),
  'state-color.json': fixture('state-color/posed/manifest.json'),
  'calculator.json': fixture('calculator/viewer.json'),
  'valvetrain.json': VALVETRAIN,
  'flywheel.json': fromCorpus('Flywheel'),
  'two-motors.json': fromCorpus('TwoMotors'),
  'one-turn-clutch.json': fromCorpus('OneTurnClutch'),
  'neutral.json': NEUTRAL,
  'shaftless.json': SHAFTLESS,
};

/** The documents whose machine stands at rest once loaded. */
const KINDS: Array<[string, string, ViewerOptions]> = [
  ['Counter (corpus)', 'counter.json', {}],
  ['Calculator (corpus)', 'machine.json', {}],
  ['Soroban (corpus, no State)', 'soroban.json', {}],
  ['direct-motion/columns (controls)', 'columns.json', {}],
  ['state-color/posed (a colour choice)', 'state-color.json', {}],
  ['marked (markings)', 'marked.json', {}],
  ['calculator (instructions)', 'calculator.json', {}],
  ['Valvetrain (a flexible part)', 'valvetrain.json', {}],
];

/** The documents whose motor turns a part from the moment they are
 * loaded. */
const TURNING: Array<[string, string, ViewerOptions]> = [
  ['Regulator (corpus, a motor)', 'regulator.json', {}],
  ['spinner (a motor)', 'spinner.json', {}],
];

// ---------------------------------------------------------------------
// D, the detector.

function pictureState(scene: THREE.Scene, camera: THREE.Camera,
                      canvas: HTMLCanvasElement): Reading {
  scene.updateMatrixWorld(true);
  camera.updateMatrixWorld();
  const reading: Reading = [];
  const put = (name: string, value: unknown) => { reading.push([name, value]); };
  const matrix = (name: string, value: THREE.Matrix4) => {
    value.elements.forEach((element, index) => put(`${name}[${index}]`, element));
  };
  matrix('camera.matrixWorld', camera.matrixWorld);
  matrix('camera.projectionMatrix', camera.projectionMatrix);
  put('camera.layers', camera.layers.mask);
  put('canvas.width', canvas.width);
  put('canvas.height', canvas.height);
  put('scene.background', scene.background);
  put('scene.environment', scene.environment);
  put('scene.fog', scene.fog);
  put('scene.overrideMaterial', scene.overrideMaterial);
  let index = 0;
  const read = (object: THREE.Object3D): void => {
    const at = `object ${index} (${object.type})`;
    index += 1;
    put(`${at} identity`, object);
    put(`${at} parent`, object.parent);
    put(`${at} visible`, object.visible);
    if (!object.visible) return;
    matrix(`${at} matrixWorld`, object.matrixWorld);
    put(`${at} layers`, object.layers.mask);
    put(`${at} renderOrder`, object.renderOrder);
    put(`${at} frustumCulled`, object.frustumCulled);
    if (object instanceof THREE.Mesh) {
      const materials = Array.isArray(object.material) ? object.material : [object.material];
      materials.forEach((material, i) => {
        put(`${at} material ${i}`, material);
        put(`${at} material ${i} version`, material.version);
      });
      const geometry = object.geometry as THREE.BufferGeometry;
      put(`${at} geometry`, geometry);
      for (const name of Object.keys(geometry.attributes).sort()) {
        const attribute = geometry.attributes[name] as THREE.BufferAttribute;
        put(`${at} attribute ${name}`, attribute);
        put(`${at} attribute ${name} version`, attribute.version);
      }
      put(`${at} index`, geometry.index);
      put(`${at} index version`, geometry.index?.version);
      put(`${at} drawRange.start`, geometry.drawRange.start);
      put(`${at} drawRange.count`, geometry.drawRange.count);
      put(`${at} groups`, geometry.groups.length);
    }
    if (object instanceof THREE.Light) {
      put(`${at} color`, object.color.getHex());
      put(`${at} intensity`, object.intensity);
      if (object instanceof THREE.HemisphereLight) {
        put(`${at} groundColor`, object.groundColor.getHex());
      }
    }
    object.children.forEach(read);
  };
  read(scene);
  return reading;
}

bench.read = (scene, camera, canvas) => pictureState(
  scene as THREE.Scene, camera as THREE.Camera, canvas as HTMLCanvasElement);

/** The fields in which two readings differ, by name, under `Object.is`. */
function differences(drawn: Reading, now: Reading): string[] {
  const found: string[] = [];
  const length = Math.max(drawn.length, now.length);
  for (let i = 0; i < length && found.length < 8; i += 1) {
    const a = drawn[i];
    const b = now[i];
    if (a === undefined || b === undefined) {
      found.push(`reading length ${drawn.length} drawn, ${now.length} now`);
      break;
    }
    if (a[0] !== b[0]) {
      found.push(`${b[0]} (drawn: ${a[0]})`);
      break;
    }
    if (!Object.is(a[1], b[1])) found.push(b[0]);
  }
  return found;
}

function present(): Reading {
  return pictureState(bench.scene as THREE.Scene, bench.camera as THREE.Camera,
                      bench.canvas as HTMLCanvasElement);
}

/** The picture last drawn is the present state, field for field. */
function expectDrawn(): void {
  expect(bench.record, 'nothing has been drawn').toBeDefined();
  expect(differences(bench.record as Reading, present())).toEqual([]);
}

// ---------------------------------------------------------------------
// Driving the mount.

let updates: MockInstance;
let asked: MockInstance;
const opened: ViewerHandle[] = [];
let container: HTMLElement;

/** Whether a change set names anything (`all`, time, or a driver). */
function names(changed: Changed | undefined): boolean {
  if (changed === undefined || changed === 'all') return true;
  return changed.time || changed.drivers.size > 0;
}

function namedUpdates(): number {
  return updates.mock.calls.filter((call) => names(call[1] as Changed | undefined)).length;
}

async function settle(): Promise<void> {
  for (let i = 0; i < 40; i += 1) await Promise.resolve();
}

/** `count` animation frames, `ms` milliseconds apart, each followed by
 * the microtasks it queued (a run's in-thread replies). */
async function frames(count: number, ms = 16): Promise<void> {
  for (let i = 0; i < count; i += 1) {
    bench.now += ms;
    const loop = bench.loop;
    if (typeof loop !== 'function') throw new Error('no animation loop installed');
    loop(bench.now);
    await settle();
  }
}

/** The resize observer's callback, as a browser runs it. */
function observe(): void {
  for (const observer of bench.observers) {
    if (observer.connected) observer.callback([], observer.self);
  }
}

/** Draws and named and unnamed updates during `action`. */
async function counted(action: () => Promise<void> | void): Promise<{
  draws: number; updates: number; named: number;
}> {
  const renders = bench.renders;
  const calls = updates.mock.calls.length;
  const named = namedUpdates();
  await action();
  return { draws: bench.renders - renders, updates: updates.mock.calls.length - calls,
           named: namedUpdates() - named };
}

/** Per frame, for `count` frames: [draws, updates naming something]. */
async function perFrame(count: number, ms = 16,
                        until?: () => boolean): Promise<Array<[number, number]>> {
  const out: Array<[number, number]> = [];
  for (let i = 0; i < count; i += 1) {
    const one = await counted(() => frames(1, ms));
    out.push([one.draws, one.named]);
    if (until?.()) break;
  }
  return out;
}

async function open(name: string, options: ViewerOptions = {}): Promise<ViewerHandle> {
  const viewer = await mount(container, name, options);
  opened.push(viewer);
  return viewer;
}

/** A mounted page brought to rest: its first two frames and the resize
 * observer's first observation. */
async function rested(name: string, options: ViewerOptions = {}): Promise<ViewerHandle> {
  const viewer = await open(name, options);
  await frames(2);
  observe();
  return viewer;
}

/** `count` frames that must draw and update nothing. */
async function expectStill(count = 10): Promise<void> {
  const tail = await counted(() => frames(count));
  expect({ draws: tail.draws, updates: tail.updates }).toEqual({ draws: 0, updates: 0 });
}

function canvas(): HTMLCanvasElement {
  return bench.canvas as HTMLCanvasElement;
}

function pointer(type: string, x: number, y: number, init: PointerEventInit = {}): void {
  canvas().dispatchEvent(new PointerEvent(type, {
    bubbles: true, cancelable: true, composed: true, clientX: x, clientY: y,
    pointerId: 1, pointerType: 'mouse', button: 0, buttons: 1, isPrimary: true, ...init,
  }));
}

function wheel(deltaY = 120): void {
  canvas().dispatchEvent(new WheelEvent('wheel', {
    bubbles: true, cancelable: true, deltaY, clientX: 400, clientY: 300,
  }));
}

/** A point at which a press reaches the named control, as a host reads it. */
function controlPoint(viewer: ViewerHandle, name: string): { x: number; y: number } {
  const control = viewer.controls().find((one) => one.name === name);
  if (control === undefined || control.point === null) {
    throw new Error(`the control ${name} is not reachable on screen`);
  }
  return control.point;
}

/** The materials of the meshes under a path, in traversal order. */
function materialsUnder(path: string[]): THREE.Material[] {
  const scene = bench.scene as THREE.Scene;
  const root = scene.children.find((child) => child instanceof THREE.Group) as THREE.Group;
  let node: THREE.Object3D = root;
  const tree = opened[opened.length - 1].assembly();
  let level = tree;
  for (const name of path) {
    const index = level.children.findIndex((child) => child.name === name);
    level = level.children[index];
    node = node.children.filter((child) => child instanceof THREE.Group)[index];
  }
  const found: THREE.Material[] = [];
  node.traverse((object) => {
    if (object instanceof THREE.Mesh) found.push(object.material as THREE.Material);
  });
  return found;
}

beforeEach(() => {
  bench.now = 1000;
  bench.renders = 0;
  bench.sizes = 0;
  bench.width = 800;
  bench.height = 600;
  bench.loop = undefined;
  bench.loopCalls = [];
  bench.scene = undefined;
  bench.camera = undefined;
  bench.canvas = undefined;
  bench.record = undefined;
  bench.observers = [];
  bench.load = undefined;
  bench.documents = new Map(Object.entries(DOCUMENTS));
  vi.spyOn(performance, 'now').mockImplementation(() => bench.now);
  vi.stubGlobal('fetch', async (url: string) => {
    const text = bench.documents.get(String(url));
    if (text === undefined) return { ok: false, status: 404, json: async () => null };
    return { ok: true, status: 200, json: async () => JSON.parse(text) };
  });
  vi.stubGlobal('ResizeObserver', class {
    private readonly entry: { callback: (entries: unknown[], observer: unknown) => void;
                              self: unknown; connected: boolean };
    constructor(callback: (entries: unknown[], observer: unknown) => void) {
      this.entry = { callback, self: this, connected: false };
      bench.observers.push(this.entry);
    }
    observe(): void { this.entry.connected = true; }
    unobserve(): void { this.entry.connected = false; }
    disconnect(): void { this.entry.connected = false; }
  });
  updates = vi.spyOn(WidgetTree.prototype, 'update');
  asked = vi.spyOn(WidgetTree.prototype, 'reads');
  bench.posed = [];
  container = document.createElement('div');
  Object.defineProperty(container, 'clientWidth', { get: () => bench.width });
  Object.defineProperty(container, 'clientHeight', { get: () => bench.height });
  document.body.append(container);
});

afterEach(() => {
  opened.splice(0).forEach((viewer) => viewer.dispose());
  document.body.replaceChildren();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

// ---------------------------------------------------------------------
// D0. The detector sees each kind of write.

describe('D0: the detector sees every kind of write a draw reads', () => {
  it('fails naming each field written behind the viewer\'s back, and passes again once undone', async () => {
    await rested('calculator.json');
    await frames(1);
    if (bench.record === undefined) await frames(1);
    expectDrawn();
    const scene = bench.scene as THREE.Scene;
    const camera = bench.camera as THREE.PerspectiveCamera;
    const root = scene.children.find((child) => child instanceof THREE.Group) as THREE.Group;
    const group = root.children[0] as THREE.Group;
    let mesh: THREE.Mesh | undefined;
    root.traverse((object) => { if (mesh === undefined && object instanceof THREE.Mesh) mesh = object; });
    const drawn = bench.record as Reading;
    const writes: Array<[string, RegExp, () => () => void]> = [
      ['a group\'s matrix', /matrixWorld/, () => {
        const before = group.matrix.clone();
        group.matrix.elements[12] += 1;
        return () => { group.matrix.copy(before); };
      }],
      ['a mesh\'s visible', /visible/, () => {
        mesh!.visible = false;
        return () => { mesh!.visible = true; };
      }],
      ['a mesh pointed at another material', /material 0$/, () => {
        const before = mesh!.material;
        mesh!.material = new THREE.MeshBasicMaterial();
        return () => { mesh!.material = before; };
      }],
      ['an attribute\'s version', /attribute position version/, () => {
        const position = mesh!.geometry.getAttribute('position') as THREE.BufferAttribute;
        position.needsUpdate = true;
        return () => { position.version -= 1; };
      }],
      ['the camera', /camera\.matrixWorld/, () => {
        const before = camera.position.clone();
        camera.position.x += 1;
        return () => { camera.position.copy(before); };
      }],
      ['the camera\'s projection', /camera\.projectionMatrix/, () => {
        const before = camera.fov;
        camera.fov = before + 5;
        camera.updateProjectionMatrix();
        return () => { camera.fov = before; camera.updateProjectionMatrix(); };
      }],
      ['the canvas\'s size', /canvas\.width/, () => {
        const before = canvas().width;
        canvas().width = before + 1;
        return () => { canvas().width = before; };
      }],
    ];
    for (const [what, field, write] of writes) {
      const undo = write();
      const found = differences(drawn, present());
      expect(found.length, `${what} was not seen`).toBeGreaterThan(0);
      expect(found.some((name) => field.test(name)), `${what}: ${found.join(', ')}`).toBe(true);
      undo();
      expect(differences(drawn, present()), `${what} undone`).toEqual([]);
    }
  });
});

// ---------------------------------------------------------------------
// I1, I2, S0. A still page.

describe('I1: a page at rest draws and updates nothing, while its time runs', () => {
  it.each(KINDS)('%s: thirty frames at rest draw nothing and update nothing', async (_kind, name, options) => {
    const viewer = await rested(name, options);
    const started = viewer.machine()!.state().time;
    const still = await counted(() => frames(30));
    expect({ draws: still.draws, updates: still.updates }).toEqual({ draws: 0, updates: 0 });
    expect(viewer.machine()!.state().time).toBeGreaterThan(started);
  });
});

describe('I2: a zero-sized container is still too', () => {
  it('thirty frames of a container with no size draw nothing', async () => {
    bench.width = 0;
    bench.height = 0;
    await rested('calculator.json');
    const still = await counted(() => frames(30));
    expect(still.draws).toBe(0);
  });
});

describe('S0: the first frame after a mount is drawn', () => {
  it.each([...KINDS, ...TURNING])('%s: the first frame draws once, and D matches', async (_kind, name, options) => {
    await open(name, options);
    const first = await counted(() => frames(1));
    expect(first.draws).toBe(1);
    expectDrawn();
  });
});

// ---------------------------------------------------------------------
// S1 to S8. Each source drawn within one frame, and not after.

/** One frame after a change: drawn once, D matches, then ten frames draw
 * nothing. */
async function expectShownOnce(): Promise<void> {
  const next = await counted(() => frames(1));
  expect(next.draws, 'the frame after the change').toBe(1);
  expectDrawn();
  await expectStill(10);
}

function cameraNumbers(): number[] {
  const camera = bench.camera as THREE.Camera;
  camera.updateMatrixWorld();
  return [...camera.matrixWorld.elements, ...camera.projectionMatrix.elements];
}

describe('S1 to S8: each source of a changed picture is drawn within one frame, and not after', () => {
  it('S1: a wheel event on the canvas', async () => {
    await rested('calculator.json');
    const before = cameraNumbers();
    wheel(120);
    await expectShownOnce();
    expect(cameraNumbers()).not.toEqual(before);
  });

  it('S2: a pointer drag on the canvas turns the model', async () => {
    await rested('calculator.json');
    const before = cameraNumbers();
    pointer('pointerdown', 400, 300);
    pointer('pointermove', 460, 330);
    pointer('pointerup', 460, 330, { buttons: 0 });
    await expectShownOnce();
    expect(cameraNumbers()).not.toEqual(before);
  });

  it('S3: a resize is drawn inside the observer\'s callback, then nothing', async () => {
    await rested('calculator.json');
    await frames(1);
    bench.width = 640;
    bench.height = 480;
    const inside = await counted(() => { observe(); });
    expect(inside.draws, 'draws inside the observer\'s callback').toBe(1);
    expectDrawn();
    expect(canvas().width).toBe(640);
    await expectStill(10);
    // An observation at an unchanged size is drawn too: every `setSize`
    // is followed by a draw, because a browser may clear the canvas
    // whenever its size is set.
    const again = await counted(() => { observe(); });
    expect(again.draws, 'draws at an unchanged size').toBe(1);
    expectDrawn();
    await expectStill(10);
  });

  it('S4: a hover on a touchable part, and its end by moving away', async () => {
    const viewer = await rested('coloured-columns.json');
    await frames(1);
    const control = viewer.controls().find((one) => one.point !== null)!;
    const plain = materialsUnder(control.part);
    const at = controlPoint(viewer, control.name);
    pointer('pointermove', at.x, at.y, { buttons: 0 });
    await expectShownOnce();
    expect(materialsUnder(control.part)).not.toEqual(plain);
    expect(canvas().style.cursor).toBe('pointer');
    pointer('pointermove', 1, 1, { buttons: 0 });
    await expectShownOnce();
    expect(materialsUnder(control.part)).toEqual(plain);
  });

  it('S5: a hover ended by the window\'s blur', async () => {
    const viewer = await rested('coloured-columns.json');
    await frames(1);
    const control = viewer.controls().find((one) => one.point !== null)!;
    const plain = materialsUnder(control.part);
    const at = controlPoint(viewer, control.name);
    pointer('pointermove', at.x, at.y, { buttons: 0 });
    await frames(1);
    expect(materialsUnder(control.part)).not.toEqual(plain);
    await frames(1);
    window.dispatchEvent(new Event('blur'));
    await expectShownOnce();
    expect(materialsUnder(control.part)).toEqual(plain);
  });

  it('S6: reload() shows the new tree', async () => {
    const viewer = await rested('calculator.json');
    await frames(1);
    const shown = (bench.scene as THREE.Scene).children.find((child) => child instanceof THREE.Group);
    await viewer.reload();
    await expectShownOnce();
    const now = (bench.scene as THREE.Scene).children.find((child) => child instanceof THREE.Group);
    expect(now).not.toBe(shown);
  });

  it('S7: a restored graphics context draws the next frame', async () => {
    await rested('calculator.json');
    await frames(1);
    canvas().dispatchEvent(new Event('webglcontextrestored'));
    await expectShownOnce();
  });

  it('S8: a page shown again draws the next frame', async () => {
    await rested('calculator.json');
    await frames(1);
    expect(document.hidden).toBe(false);
    document.dispatchEvent(new Event('visibilitychange'));
    await expectShownOnce();
  });
});

// ---------------------------------------------------------------------
// S9. Every call that draws still draws before it returns.

type Call = [string, string, (viewer: ViewerHandle) => Promise<void> | void];

/** The machine stopped, `crank` signalled by 90 over a second and run half
 * of it: the signal on its way, standing. */
function halfway(viewer: ViewerHandle): void {
  const machine = viewer.machine()!;
  machine.stop();
  void machine.signal('crank', { by: 90, duration: 1 });
  machine.run(0.5);
}

const CALLS: Call[] = [
  ['setView', 'state-color.json', (viewer) => {
    viewer.setView({ camera: [120, -80, 90], target: [0, 0, 0] });
  }],
  ['setView with a new up', 'state-color.json', (viewer) => {
    viewer.setView({ camera: [120, -80, 90], target: [0, 0, 0], up: [0, 1, 0], fov: 30 });
  }],
  ['setVisible off', 'calculator.json', (viewer) => { viewer.setVisible(['w0'], false); }],
  ['setRoot', 'calculator.json', (viewer) => { viewer.setRoot(['w1']); }],
  ['highlight', 'calculator.json', (viewer) => {
    viewer.highlight([['crank_dial']], { others: 'dim' });
  }],
  ['artifactChanged', 'state-color.json', async (viewer) => {
    const document = JSON.parse(DOCUMENTS['state-color.json']);
    await viewer.artifactChanged(document.root.children[0].model);
  }],
  ['manifestChanged', 'state-color.json', async (viewer) => {
    const moved = JSON.parse(DOCUMENTS['state-color.json']);
    moved.root.children[0].operations = [...moved.root.children[0].operations,
      ['t', ['0', '0', '7']]];
    bench.documents.set('state-color.json', JSON.stringify(moved));
    await viewer.manifestChanged();
  }],
  ['machine().run(seconds) on a stopped machine', 'calculator.json', (viewer) => {
    halfway(viewer);
  }],
  ['machine().restore', 'calculator.json', (viewer) => {
    const rest = viewer.machine()!.snapshot();
    halfway(viewer);
    viewer.machine()!.restore(rest);
  }],
  ['machine().reset', 'calculator.json', (viewer) => {
    halfway(viewer);
    viewer.machine()!.reset();
  }],
];

describe('S9: every call that draws still draws before it returns, and nothing after', () => {
  it.each(CALLS)('%s', async (_name, document, call) => {
    const viewer = await rested(document);
    await frames(1);
    const inside = await counted(() => call(viewer));
    expect(inside.draws, 'draws inside the call').toBeGreaterThan(0);
    expectDrawn();
    await expectStill(10);
  });

  it('highlight\'s put-back', async () => {
    const viewer = await rested('calculator.json');
    const restore = viewer.highlight([['crank_dial']], { others: 'ghost' });
    await frames(1);
    const inside = await counted(() => { restore(); });
    expect(inside.draws, 'draws inside the put-back').toBeGreaterThan(0);
    expectDrawn();
    await expectStill(10);
  });

  it('setVisible on again, and setRoot back', async () => {
    const viewer = await rested('calculator.json');
    viewer.setVisible(['w0'], false);
    viewer.setRoot(['w1']);
    await frames(1);
    for (const call of [() => viewer.setVisible(['w0'], true), () => viewer.setRoot(null)]) {
      const inside = await counted(call);
      expect(inside.draws).toBeGreaterThan(0);
      expectDrawn();
    }
    await expectStill(10);
  });
});

// ---------------------------------------------------------------------
// S10. Two changes before one frame cost one draw.

describe('S10: two changes before one frame cost one draw', () => {
  it('a wheel event and a hover before one frame: one draw, showing both', async () => {
    const viewer = await rested('coloured-columns.json');
    await frames(1);
    const control = viewer.controls().find((one) => one.point !== null)!;
    const plain = materialsUnder(control.part);
    const before = cameraNumbers();
    const at = controlPoint(viewer, control.name);
    pointer('pointermove', at.x, at.y, { buttons: 0 });
    wheel(-40);
    const next = await counted(() => frames(1));
    expect(next.draws).toBe(1);
    expectDrawn();
    expect(cameraNumbers()).not.toEqual(before);
    await expectStill(10);
    void plain;
  });
});

/** The machine's time after `count` frames `ms` apart from `from`, summed
 * as the frame loop runs it. */
function advanced(count: number, ms: number, from: number): number {
  let time = from;
  for (let i = 0; i < count; i += 1) time += clockAdvance(ms / 1000, 1);
  return time;
}

// ---------------------------------------------------------------------
// W1. Frames at rest take no time from a signal and add none to it.

describe('W1: frames at rest take no time from a signal and add none to it', () => {
  it('a signal sent after sixty frames at rest moves in the next frame by that frame\'s seconds only', async () => {
    const viewer = await rested('calculator.json');
    await frames(60, 16);
    const machine = viewer.machine()!;
    const sent = machine.state().time;
    void machine.signal('crank', { by: 360, duration: 2 });
    await frames(1, 16);
    const first = machine.state();
    expect(first.time).toBe(advanced(1, 16, sent));
    expect(first.crank).toBeCloseTo(360 * (first.time - sent) / 2, 9);
    await frames(1, 20);
    expect(machine.state().crank).toBeCloseTo(360 * (machine.state().time - sent) / 2, 9);
  });

  it('a named signal sent after sixty frames at rest ends on the frame its duration is reached', async () => {
    const viewer = await rested('calculator.json');
    await frames(60, 16);
    const machine = viewer.machine()!;
    const sent = machine.state().time;
    let answered: Outcome[] | null = null;
    void machine.signal('Set four').then((entries) => { answered = entries; });
    let frame = 0;
    while (answered === null && frame < 100) {
      await frames(1, 16);
      frame += 1;
    }
    // `Set four` takes half a second: it ends in the first frame whose
    // clock reaches it.
    let expected = 1;
    while (advanced(expected, 16, sent) - sent < 0.5) expected += 1;
    expect(frame).toBe(expected);
    expect(answered).toEqual([{ input: 'operand', status: 'completed', admitted: 3, stops: [] }]);
    expect(machine.state().operand).toBe(4);
  });
});

// ---------------------------------------------------------------------
// M1 to M7. While something moves every frame draws once, and nothing
// after.

/** Per frame while `moving()`: [draws, updates naming something]. */
async function whileMoving(moving: () => boolean, limit = 400): Promise<Array<[number, number]>> {
  const counts: Array<[number, number]> = [];
  while (moving() && counts.length < limit) {
    counts.push(...await perFrame(1));
  }
  expect(moving(), 'the motion did not end').toBe(false);
  return counts;
}

/** Whether a promise has settled, read synchronously. */
function settled<T>(promise: Promise<T>): () => boolean {
  let done = false;
  void promise.then(() => { done = true; }, () => { done = true; });
  return () => done;
}

describe('M1 to M7: while something moves every frame draws and poses once, and nothing after', () => {
  it('M1: a signal on an input a part reads', async () => {
    const viewer = await rested('calculator.json');
    const done = settled(viewer.machine()!.signal('crank', { by: 360, duration: 0.5 }));
    const counts = await whileMoving(() => !done());
    expect(counts.length).toBeGreaterThan(25);
    expect(counts.every(([draws, named]) => draws === 1 && named === 1), JSON.stringify(counts)).toBe(true);
    await expectStill(10);
  });

  it('M2: the spinner\'s motor, until the page stops time', async () => {
    const viewer = await rested('spinner.json');
    const counts = await perFrame(20);
    expect(counts.every(([draws, named]) => draws === 1 && named >= 1), JSON.stringify(counts)).toBe(true);
    viewer.machine()!.stop();
    await expectStill(10);
  });

  it('M3: the regulator\'s motor, until the page stops time', async () => {
    const viewer = await rested('regulator.json');
    const counts = await perFrame(20);
    expect(counts.every(([draws, named]) => draws === 1 && named >= 1), JSON.stringify(counts)).toBe(true);
    viewer.machine()!.stop();
    await expectStill(10);
  });

  it('M4: an instruction\'s named signal', async () => {
    const viewer = await rested('calculator.json');
    const done = settled(viewer.machine()!.signal('Stroke'));
    const counts = await whileMoving(() => !done());
    expect(counts.length).toBeGreaterThan(100);
    expect(counts.every(([draws]) => draws === 1), JSON.stringify(counts)).toBe(true);
    await expectStill(10);
  });

  it('M6: a press on a touchable part sends its instruction, drawn until it ends', async () => {
    const viewer = await rested('columns.json');
    await frames(1);
    const control = viewer.controls().find((one) => one.kind === 'button' && one.point !== null)!;
    const at = controlPoint(viewer, control.name);
    const before = viewer.machine()!.state();
    pointer('pointerdown', at.x, at.y);
    pointer('pointerup', at.x, at.y, { buttons: 0 });
    const input = Object.keys(viewer.instructions()[control.instruction!].by!)[0];
    const counts = await whileMoving(() => viewer.machine()!.state()[input] !== before[input] + 1);
    expect(counts.length).toBeGreaterThan(50);
    expect(counts.every(([draws]) => draws === 1), JSON.stringify(counts)).toBe(true);
    await frames(1);
    await expectStill(10);
  });

  it('M7: a signal that moves nothing draws nothing, the frame it ends in included', async () => {
    const viewer = await rested('calculator.json');
    const machine = viewer.machine()!;
    let answered: Outcome[] | null = null;
    void machine.signal('crank', { to: machine.state().crank, duration: 0.5 })
      .then((entries) => { answered = entries; });
    const counts = await whileMoving(() => answered === null);
    expect(counts.length).toBeGreaterThan(25);
    expect(counts.every(([draws, named]) => draws === 0 && named === 0), JSON.stringify(counts)).toBe(true);
    expect(answered).toEqual([{ input: 'crank', status: 'completed', admitted: 0, stops: [] }]);
    await expectStill(10);
  });
});

// ---------------------------------------------------------------------
// N1. A motor that stands still.

/** What `action` made the viewer do: draw, update the tree, ask a part
 * whether it reads what moved, and place parts, named. */
async function worked(action: () => Promise<void> | void): Promise<{
  draws: number; updates: number; asked: number; posed: string[];
}> {
  const questions = asked.mock.calls.length;
  const placed = bench.posed.length;
  const one = await counted(action);
  return { draws: one.draws, updates: one.updates,
           asked: asked.mock.calls.length - questions,
           posed: bench.posed.slice(placed) };
}

const NOTHING = { draws: 0, updates: 0, asked: 0, posed: [] };

/** The local matrix of the part at `path`, element by element, a negative
 * zero read as zero. */
function matrixAt(path: string[]): number[] {
  const scene = bench.scene as THREE.Scene;
  let node = scene.children.find((child) => child instanceof THREE.Group) as THREE.Object3D;
  let level = opened[opened.length - 1].assembly();
  for (const name of path) {
    const index = level.children.findIndex((child) => child.name === name);
    level = level.children[index];
    node = node.children.filter((child) => child instanceof THREE.Group)[index];
  }
  return node.matrix.elements.map((element) => element + 0);
}

/** What turning by `degrees` about z places a part at. */
function turnedBy(degrees: number): number[] {
  return new THREE.Matrix4()
    .makeRotationAxis(new THREE.Vector3(0, 0, 1), THREE.MathUtils.degToRad(degrees)).elements
    .map((element) => element + 0);
}

describe('N1: a motor that stands still draws nothing', () => {
  it('a wheel at no speed: frames draw nothing and place nothing, while time runs', async () => {
    const viewer = await rested('flywheel.json');
    const started = viewer.machine()!.state().time;
    expect(await worked(() => frames(30))).toEqual(NOTHING);
    expect(viewer.machine()!.state().time).toBeGreaterThan(started);
  });

  it('given a speed it is drawn in every frame, and only the wheel is placed', async () => {
    const viewer = await rested('flywheel.json');
    const done = settled(viewer.machine()!.signal('speed', { to: 90, duration: 0.25 }));
    await whileMoving(() => !done());
    for (let at = 0; at < 20; at += 1) {
      const before = matrixAt(['wheel']);
      const one = await worked(() => frames(1));
      expect(one).toMatchObject({ draws: 1, updates: 1, posed: ['wheel'] });
      expect(matrixAt(['wheel'])).not.toEqual(before);
      expectDrawn();
    }
  });

  it('back at no speed it stands where it stopped, to the last digit, and frames draw nothing again', async () => {
    const viewer = await rested('flywheel.json');
    const machine = viewer.machine()!;
    const speed = async (to: number) => {
      const done = settled(machine.signal('speed', { to, duration: 0.25 }));
      const counts = await whileMoving(() => !done());
      expect(counts.every(([draws]) => draws === 1), JSON.stringify(counts)).toBe(true);
    };
    await speed(77.7);
    await frames(33);
    await speed(0);
    const stopped = matrixAt(['wheel']);
    const { bank } = machine.snapshot();
    expect(bank).toMatchObject({ _rate0_rate: 0 });
    expect(stopped).toEqual(turnedBy(bank._rate0_carried));
    expect(await worked(() => frames(200))).toEqual(NOTHING);
    expect(matrixAt(['wheel'])).toEqual(stopped);
    expect(machine.snapshot().bank).toEqual({ ...bank, time: machine.state().time });
    // And it is drawn from the first frame it is given a speed again.
    await speed(-12.9);
    expect(matrixAt(['wheel'])).not.toEqual(stopped);
  });

  it('started by an event and stopped by another, it is drawn from the frame of the one to the frame of the other', async () => {
    const viewer = await rested('one-turn-clutch.json');
    const machine = viewer.machine()!;
    expect(await worked(() => frames(20))).toMatchObject({ draws: 0, updates: 0, posed: [] });
    // The pedal places nothing: its press is an event, which throws the
    // clutch in half way.
    void machine.signal('pedal', { to: 1, duration: 0.25 });
    const turning: number[] = [];
    for (let at = 0; at < 120; at += 1) {
      const before = matrixAt(['shaft']);
      const one = await worked(() => frames(1));
      const placed = matrixAt(['shaft']);
      const moved = placed.some((element, index) => element !== before[index]);
      expect(one.draws, `frame ${at}`).toBe(moved ? 1 : 0);
      if (moved) turning.push(at);
      const { bank } = machine.snapshot();
      expect(placed, `frame ${at}`).toEqual(turnedBy(bank._rate0_carried
        + (bank.time - bank._rate0_since) * (bank._rate0_rate + 400 * bank.engaged) / 2));
    }
    // One stretch of frames, a whole turn at 400 degrees a second.
    expect(turning).toHaveLength(turning[turning.length - 1] - turning[0] + 1);
    expect(turning.length).toBeGreaterThanOrEqual(Math.floor(0.9 / 0.016));
    expect(turning.length).toBeLessThanOrEqual(Math.ceil(0.9 / 0.016) + 1);
    expect(machine.state()).toMatchObject({ engaged: 0, pedal: 1 });
    expect(await worked(() => frames(60))).toMatchObject({ draws: 0, updates: 0, posed: [] });
  });
});

describe('N1: a document that reads the clock itself', () => {
  // The framework publishes the clock only inside what a motor's rate has
  // carried; the loader admits it anywhere.
  const lit = (time: number) => time * 5 - Math.floor(time * 5) > 0.5;
  it.each<[string, (frame: DocNode) => void, (from: number, to: number) => boolean]>([
    ['a placement', (frame) => { frame.operations = [['r', '(10 * time)', [0, 0, 1]]]; },
     () => true],
    ['a colour\'s condition', (frame) => {
      frame.color = { when: '((time * 5 - floor(time * 5)) > 0.5)', on: '#ff0000', off: '#0000ff' };
    }, (from, to) => lit(from) !== lit(to)],
  ])('%s is followed in every frame, beside a motor that stands still, and drawn in those that change it', async (_name, read, changes) => {
    const document = JSON.parse(fromCorpus('Flywheel')) as { root: DocNode };
    read(document.root.children!.find((child) => child.name === 'frame')!);
    bench.documents.set('by-the-clock.json', JSON.stringify(document));
    const viewer = await rested('by-the-clock.json');
    const told = vi.fn();
    viewer.onMachineChange(told);
    let changed = 0;
    for (let at = 0; at < 30; at += 1) {
      const from = viewer.machine()!.state().time;
      const one = await worked(() => frames(1));
      const drawn = changes(from, viewer.machine()!.state().time) ? 1 : 0;
      expect(one, `frame ${at}`).toMatchObject({ draws: drawn, updates: 1 });
      changed += drawn;
      expectDrawn();
    }
    expect(changed).toBeGreaterThan(3);
    // Time passing is no change of the machine a page is told of.
    expect(told).not.toHaveBeenCalled();
  });
});

describe('N2: of two motors, only what the turning one carries is placed', () => {
  it('counted, part by part, as each is started and stopped', async () => {
    const viewer = await rested('two-motors.json');
    const machine = viewer.machine()!;
    const given = async (input: string, to: number) => {
      void machine.signal(input, { to, duration: 0.05 });
      // Past the end of the signal, which moves its input itself.
      await frames(6);
    };
    const perPart = async (): Promise<Record<string, number>> => {
      const one = await worked(() => frames(10));
      const count: Record<string, number> = { draws: one.draws };
      for (const path of one.posed) count[path] = (count[path] ?? 0) + 1;
      return count;
    };
    expect(await perPart()).toEqual({ draws: 0 });
    await given('winding', 1);
    // The drum, and the pinion that follows it by a law.
    expect(await perPart()).toEqual({ draws: 10, drum: 10, pinion: 10 });
    await given('cooling', 1);
    expect(await perPart()).toEqual({ draws: 10, drum: 10, pinion: 10, fan: 10 });
    await given('winding', 0);
    const drum = matrixAt(['drum']);
    const pinion = matrixAt(['pinion']);
    expect(await perPart()).toEqual({ draws: 10, fan: 10 });
    expect(matrixAt(['drum'])).toEqual(drum);
    expect(matrixAt(['pinion'])).toEqual(pinion);
    const { bank } = machine.snapshot();
    expect(drum).toEqual(turnedBy(bank._rate0_carried));
    expect(pinion).toEqual(turnedBy(-3 * bank._rate0_carried));
    expectDrawn();
    await given('cooling', 0);
    expect(await perPart()).toEqual({ draws: 0 });
  });
});

// ---------------------------------------------------------------------
// N3. A frame at rest asks nothing of any part, however many there are.

/** The document of a corpus machine with 4,000 parts more, in 400
 * assemblies: one in ten placed by `reads`, and every assembly. */
function crowded(name: string, reads: string): string {
  const document = JSON.parse(fromCorpus(name)) as { root: DocNode };
  document.root.children = [...document.root.children!,
    ...Array.from({ length: 400 }, (_, group) => ({
      name: `group${group}`, type: 'AssemblyNode', color: null,
      operations: [['r', `(${reads} + ${group})`, [0, 0, 1]]],
      children: Array.from({ length: 10 }, (_none, index) => leaf(
        `part${index}`, index === 0 ? [['t', [reads, '0', '0']]] : [['t', ['1', '2', '3']]],
        { model: 'models/part.stl' })),
    }) as unknown as DocNode)];
  return JSON.stringify(document);
}

/** Every call made of a part's own code during `action`, by its name. */
function callsOfParts(action: () => void): Record<string, number> {
  const prototype = WidgetTree.prototype as unknown as Record<string, unknown>;
  const spies = Object.getOwnPropertyNames(prototype)
    .filter((name) => name !== 'constructor' && typeof Object
      .getOwnPropertyDescriptor(prototype, name)!.value === 'function')
    .map((name) => [name, vi.spyOn(prototype as never, name as never)] as const);
  const before = spies.map(([, spy]) => (spy as unknown as MockInstance).mock.calls.length);
  action();
  return Object.fromEntries(spies
    .map(([name, spy], index) => [name,
      (spy as unknown as MockInstance).mock.calls.length - before[index]] as const)
    .filter(([, calls]) => calls > 0));
}

describe('N3: a frame at rest asks nothing of any part, however many there are', () => {
  it.each([
    ['with no motor', 'Counter', 'crank'],
    ['with a motor that stands still, whose part an event and 800 parts read', 'OneTurnClutch', '_b5'],
  ])('4,400 parts %s: no part is asked, nothing is evaluated, nothing drawn', async (_name, machine, reads) => {
    bench.documents.set('crowded.json', crowded(machine, reads));
    const viewer = await rested('crowded.json');
    const drawn = bench.renders;
    const placed = bench.posed.length;
    const started = viewer.machine()!.state().time;
    let work: Record<string, number> = {};
    const calls = callsOfParts(() => {
      work = counting(() => {
        for (let at = 0; at < 10; at += 1) bench.loop!(bench.now += 16);
      });
    });
    expect(calls).toEqual({});
    expect(bench.posed.length - placed).toBe(0);
    expect(bench.renders - drawn).toBe(0);
    // Each frame is one run, handed to the page once.
    expect(work).toEqual({ ...Object.fromEntries(COUNTERS.map((key) => [key, 0])),
                           requests: 10, poses: 10 });
    expect(viewer.machine()!.state().time).toBeCloseTo(started + 0.16, 9);
  });

  it('and they are placed as soon as the motor turns', async () => {
    bench.documents.set('crowded.json', crowded('OneTurnClutch', '_b5'));
    const viewer = await rested('crowded.json');
    void viewer.machine()!.signal('pedal', { to: 1, duration: 0 });
    await frames(1);
    const one = await worked(() => frames(1));
    // The shaft, and every assembly with its first part.
    expect(one.draws).toBe(1);
    expect(one.posed).toHaveLength(801);
  });
});

// ---------------------------------------------------------------------
// N4. A part placed again where it stood.

/** How a page's picture comes to hold nothing of the shaft. */
const UNSEEN: Array<[string, string, (viewer: ViewerHandle) => void]> = [
  ['is no part of the picture', 'shaftless.json', () => undefined],
  ['is hidden', 'neutral.json', (viewer) => { viewer.setVisible(['shaft'], false); }],
  ['is outside the part shown alone', 'neutral.json', (viewer) => { viewer.setRoot(['wheel']); }],
];

/** The angle of the shaft of `NEUTRAL`, as its document states it. */
function shaftAngle(viewer: ViewerHandle): number {
  const { bank } = viewer.machine()!.snapshot();
  return bank._rate0_carried
    + (bank.time - bank._rate0_since) * (bank._rate0_rate + 77.7 * bank.engine) / 2;
}

describe('N4: a part placed again where it stood is not drawn again', () => {
  const signalled = async (viewer: ViewerHandle, input: string, to: number) => {
    const done = settled(viewer.machine()!.signal(input, { to, duration: 0.25 }));
    return whileMoving(() => !done());
  };

  it.each(UNSEEN)('the shaft %s: while it turns, the wheel in neutral is placed in every frame and nothing is drawn', async (_name, document, unsee) => {
    const viewer = await rested(document);
    unsee(viewer);
    await frames(1);
    const turned = shaftAngle(viewer);
    const wheel = matrixAt(['wheel']);
    const one = await worked(() => frames(30));
    expect(one.posed.filter((path) => path === 'wheel')).toHaveLength(30);
    expect(one.draws).toBe(0);
    expect(matrixAt(['wheel'])).toEqual(wheel);
    expect(shaftAngle(viewer) - turned).toBeCloseTo(30 * 0.016 * 77.7, 6);
    expectDrawn();
  });

  it.each(UNSEEN)('the shaft %s: in gear every frame is drawn, and back in neutral none', async (_name, document, unsee) => {
    const viewer = await rested(document);
    unsee(viewer);
    await frames(1);
    const shifting = await signalled(viewer, 'gear', 0.5);
    // The gear leaves 0 inside the first frame.
    expect(shifting.every(([draws]) => draws === 1), JSON.stringify(shifting)).toBe(true);
    for (let at = 0; at < 20; at += 1) {
      const before = matrixAt(['wheel']);
      expect((await counted(() => frames(1))).draws).toBe(1);
      expect(matrixAt(['wheel'])).not.toEqual(before);
      expect(matrixAt(['wheel'])).toEqual(turnedBy(0.5 * shaftAngle(viewer)));
      expectDrawn();
    }
    const back = await signalled(viewer, 'gear', 0);
    expect(back.every(([draws]) => draws === 1), JSON.stringify(back)).toBe(true);
    const stopped = matrixAt(['wheel']);
    expect(stopped).toEqual(turnedBy(0));
    expect((await counted(() => frames(200))).draws).toBe(0);
    expect(matrixAt(['wheel'])).toEqual(stopped);
    expectDrawn();
  });

  it('a wheel that creeps by less than a millionth of a degree a frame is drawn in every frame', async () => {
    const viewer = await rested('shaftless.json');
    await signalled(viewer, 'gear', 1e-9);
    for (let at = 0; at < 20; at += 1) {
      const before = matrixAt(['wheel']);
      expect((await counted(() => frames(1))).draws).toBe(1);
      expect(matrixAt(['wheel'])).not.toEqual(before);
      expectDrawn();
    }
  });

  it('with the shaft in the picture every frame is drawn, and only its hiding ends it', async () => {
    const viewer = await rested('neutral.json');
    const shown = async (): Promise<number> => {
      const counts = await perFrame(20);
      return counts.filter(([draws]) => draws === 1).length;
    };
    expect(await shown()).toBe(20);
    expectDrawn();
    viewer.setVisible(['shaft'], false);
    expect(await shown()).toBe(0);
    // Shown again, it is drawn where it stands now, not where it was hidden.
    const inside = await counted(() => viewer.setVisible(['shaft'], true));
    expect(inside.draws).toBe(1);
    expectDrawn();
    expect(matrixAt(['shaft'])).toEqual(turnedBy(shaftAngle(viewer)));
    expect(await shown()).toBe(20);
  });
});

// ---------------------------------------------------------------------
// N5, N6. The other things an input decides of a part: how it looks, and
// the shape of a flexible one.

/** `SHAFTLESS` with `change` made to it, served under `name`. */
function neutralWith(name: string, change: (root: DocNode) => void): string {
  const document = JSON.parse(SHAFTLESS) as { root: DocNode };
  change(document.root);
  bench.documents.set(name, JSON.stringify(document));
  return name;
}

describe('N5: a part judged to look as it looks is not drawn again', () => {
  it('a colour that follows the turning shaft is drawn in the frames that change it, twice a turn', async () => {
    const viewer = await rested(neutralWith('blinking.json', (root) => {
      root.children!.find((child) => child.name === 'frame')!.color = {
        when: '(floor(_b5 / 180) % 2)', on: '#ff0000', off: '#0000ff',
      };
    }));
    const lit = () => Math.floor(shaftAngle(viewer) / 180) % 2;
    const colour = () => (materialsUnder(['frame'])[0] as THREE.MeshStandardMaterial).color.getHexString();
    let changes = 0;
    for (let at = 0; at < 400; at += 1) {
      const before = lit();
      const { draws } = await counted(() => frames(1));
      expect(draws, `frame ${at}`).toBe(lit() === before ? 0 : 1);
      expect(colour()).toBe(lit() === 1 ? 'ff0000' : '0000ff');
      changes += draws;
      expectDrawn();
    }
    expect(changes).toBe(2);
  });
});

/** The spring of `VALVETRAIN` alone in the picture, `(_b5 * gear)` longer. */
const sprung = (): string => neutralWith('sprung.json', (root) => {
  const spring = JSON.parse(VALVETRAIN).root.children
    .find((child: DocNode) => child.name === 'spring');
  spring.flexible.params.height = '(46.8 + (_b5 * gear))';
  root.children = [spring];
});

/** The spring's mesh, and how many times its buffers were written. */
function springMesh(): THREE.Mesh {
  let mesh: THREE.Mesh | undefined;
  (bench.scene as THREE.Scene).traverse((object) => {
    if (object instanceof THREE.Mesh) mesh = object;
  });
  return mesh!;
}
const written = (): number =>
  (springMesh().geometry.getAttribute('position') as THREE.BufferAttribute).version;

describe('N6: a flexible part whose parameters come out as they were is not drawn again', () => {
  it('a spring that follows the shaft in neutral is left as it is; in gear it is written and drawn in every frame', async () => {
    const viewer = await rested(sprung());
    const before = written();
    const still = await counted(() => frames(30));
    expect({ draws: still.draws, written: written() - before }).toEqual({ draws: 0, written: 0 });
    expect(still.updates).toBe(30);
    void viewer.machine()!.signal('gear', { to: 0.05, duration: 0.05 });
    await frames(6);
    for (let at = 0; at < 10; at += 1) {
      const held = written();
      expect((await counted(() => frames(1))).draws).toBe(1);
      expect(written() - held).toBe(1);
      expectDrawn();
    }
  });

  it('hidden, it draws nothing while it is stretched, and is shown as long as it is', async () => {
    const viewer = await rested(sprung());
    void viewer.machine()!.signal('gear', { to: 0.05, duration: 0.05 });
    await frames(6);
    viewer.setVisible(['spring'], false);
    const [hidden, held] = [written(), springMesh().geometry.boundingBox!.max.z];
    expect((await counted(() => frames(20))).draws).toBe(0);
    expect(written() - hidden).toBe(20);
    expect((await counted(() => viewer.setVisible(['spring'], true))).draws).toBe(1);
    expectDrawn();
    expect(springMesh().geometry.boundingBox!.max.z).toBeGreaterThan(held);
  });
});

// ---------------------------------------------------------------------
// N7. What a page reads while the picture stands.

describe('N7: the machine answers in every frame, drawn or not', () => {
  it('the shaft\'s angle, the bank, a projected point and the notification, frame by frame, nothing drawn', async () => {
    const viewer = await rested('shaftless.json');
    const machine = viewer.machine()!;
    const told = vi.fn();
    viewer.onMachineChange(told);
    const at = viewer.project([10, 0, 3]);
    let angle = shaftAngle(viewer);
    let time = machine.state().time;
    const drawn = bench.renders;
    // The motor alone: its angle advances by the frame's seconds. No value
    // a page is told of changed, as in a frame that is drawn.
    for (let frame = 0; frame < 20; frame += 1) {
      await frames(1);
      expect(machine.state().time).toBeCloseTo(time + 0.016, 12);
      expect(shaftAngle(viewer)).toBeCloseTo(angle + 0.016 * 77.7, 9);
      [angle, time] = [shaftAngle(viewer), machine.state().time];
      expect(viewer.project([10, 0, 3])).toEqual(at);
    }
    expect(told).not.toHaveBeenCalled();
    // A signal that slows the engine: the page is told once a frame and
    // reads the input where the signal has it.
    const done = settled(machine.signal('engine', { to: 0.25, duration: 0.5 }));
    for (let frame = 1; !done(); frame += 1) {
      const { engine } = machine.state();
      await frames(1);
      expect(told).toHaveBeenCalledTimes(frame);
      expect(machine.state().engine).toBeLessThan(engine);
      expect(machine.state().engine).toBeCloseTo(
        Math.max(0.25, 1 - 0.75 * (machine.state().time - time) / 0.5), 9);
      expect(shaftAngle(viewer)).toBeGreaterThan(angle);
      angle = shaftAngle(viewer);
    }
    expect(told.mock.calls.length).toBeGreaterThan(30);
    expect(bench.renders).toBe(drawn);
    expectDrawn();
  });

  it('a snapshot taken while the picture stands, restored later, places what it says', async () => {
    const viewer = await rested('neutral.json');
    viewer.setVisible(['shaft'], false);
    await frames(20);
    const machine = viewer.machine()!;
    const taken = machine.snapshot();
    const angle = shaftAngle(viewer);
    await frames(20);
    machine.restore(taken);
    expect(shaftAngle(viewer)).toBe(angle);
    viewer.setVisible(['shaft'], true);
    expect(matrixAt(['shaft'])).toEqual(turnedBy(angle));
    expectDrawn();
  });
});

// ---------------------------------------------------------------------
// O1. On demand, a call draws where it changes the picture.

describe('O1: an on-demand viewer draws exactly where its calls draw', () => {
  it('a colour choice and a machine: one draw per call that changes the picture, no loop, nothing on a resize or an event', async () => {
    const measured: Array<[string, number]> = [];
    const step = async (name: string, action: () => Promise<void> | void) => {
      measured.push([name, (await counted(action)).draws]);
    };
    const ON_DEMAND: ViewerOptions = { renderMode: 'on-demand', driverControls: 'none',
                                       partControls: 'none' };
    const coloured = await open('state-color.json', ON_DEMAND);
    await step('setView', () => coloured.setView({ camera: [80, -60, 50], target: [0, 0, 0] }));
    await step('signal', () => { void coloured.machine()!.signal('powered', { to: 1, duration: 0.25 }); });
    await step('run(0.25) (colour)', () => { coloured.machine()!.run(0.25); });
    await step('setVisible off', () => coloured.setVisible(['glass'], false));
    await step('setVisible on', () => coloured.setVisible(['glass'], true));
    let restore: () => void = () => undefined;
    await step('highlight', () => { restore = coloured.highlight([['glass']], { others: 'dim' }); });
    await step('put-back', () => restore());
    bench.width = 500;
    await step('observer', () => observe());
    await step('webglcontextrestored', () => { canvas().dispatchEvent(new Event('webglcontextrestored')); });
    await step('visibilitychange', () => { document.dispatchEvent(new Event('visibilitychange')); });
    coloured.dispose();
    const machined = await open('calculator.json', ON_DEMAND);
    const machine = machined.machine()!;
    await step('signal', () => { void machine.signal('crank', { by: 90, duration: 1 }); });
    await step('run(0.25)', () => { machine.run(0.25); });
    const snapshot = machine.snapshot();
    await step('run(0.5)', () => { machine.run(0.5); });
    await step('restore', () => { machine.restore(snapshot); });
    await step('reset', () => { machine.reset(); });
    bench.width = 420;
    await step('observer', () => observe());
    expect(bench.loopCalls.some((one) => typeof one === 'function'),
           'an on-demand viewer was given an animation loop').toBe(false);
    expect(measured).toEqual([
      ['setView', 1], ['signal', 0], ['run(0.25) (colour)', 1], ['setVisible off', 1],
      ['setVisible on', 1], ['highlight', 1], ['put-back', 1], ['observer', 0],
      ['webglcontextrestored', 0], ['visibilitychange', 0],
      ['signal', 0], ['run(0.25)', 1], ['run(0.5)', 1], ['restore', 1], ['reset', 1],
      ['observer', 0],
    ]);
  });
});

// ---------------------------------------------------------------------
// G1. Generated sequences of host and maker actions.

/** mulberry32: a small seeded generator, so a failing sequence is
 * reproduced from its seed. */
function generator(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

interface Generated {
  viewer: ViewerHandle;
  name: string;
  random: () => number;
  pick<T>(items: readonly T[]): T;
  restoreHighlight: (() => void) | null;
  grown: number;
  rest: unknown;
  /** Whether the page stopped the machine's time. */
  stopped: boolean;
}

type AssemblyEntry = { path: string[]; model: boolean };

function paths(viewer: ViewerHandle): AssemblyEntry[] {
  const found: AssemblyEntry[] = [];
  const visit = (node: { path: string[]; model: boolean; children: unknown[] }) => {
    if (node.path.length > 0) found.push({ path: node.path, model: node.model });
    (node.children as typeof node[]).forEach(visit);
  };
  visit(viewer.assembly() as unknown as { path: string[]; model: boolean; children: unknown[] });
  return found;
}

function served(g: Generated): Record<string, unknown> {
  return JSON.parse(bench.documents.get(g.name)!) as Record<string, unknown>;
}

const leaf = (name: string, operations: unknown[], extra: Record<string, unknown> = {}) => ({
  name, type: 'LeafNode', color: '#8899aa', mtime: 1, operations,
  model: `models/${name}.stl`, ...extra,
});

type DocNode = { name: string; color?: unknown; operations: unknown[]; model?: string;
                 children?: DocNode[]; markings?: Array<{ model: string }> };

function nodesOf(root: DocNode): DocNode[] {
  const all: DocNode[] = [];
  const visit = (node: DocNode) => { all.push(node); (node.children ?? []).forEach(visit); };
  visit(root);
  return all.slice(1);
}

function hex(random: () => number): string {
  return `#${Math.floor(random() * 0xffffff).toString(16).padStart(6, '0')}`;
}

/** Frames until no signal the sequence sent is on its way, each frame
 * checked by D; a machine whose time the page stopped stands, and is not
 * waited for. */
async function untilStill(g: Generated, limit = 400): Promise<void> {
  for (let i = 0; i < limit; i += 1) {
    if (pending === 0 || g.stopped) return;
    await frames(1, 16);
    expectDrawn();
  }
  throw new Error('a signal did not end');
}

/** The signals the sequence sent that have not ended. */
let pending = 0;

function sent(answer: Promise<Outcome[]>): void {
  pending += 1;
  void answer.then(() => { pending -= 1; });
}

const COMMON: Array<[string, (g: Generated) => Promise<void> | void]> = [
  ['setView', (g) => {
    const r = () => (g.random() - 0.5) * 400;
    const view: { camera: [number, number, number]; target: [number, number, number];
                  up?: [number, number, number] } = {
      camera: [r() + 60, r() + 60, r() + 60], target: [r() / 20, r() / 20, r() / 20],
    };
    if (g.random() < 0.3) view.up = g.pick([[0, 0, 1], [0, 1, 0], [1, 0, 0]] as Array<[number, number, number]>);
    g.viewer.setView(view);
  }],
  ['wheel', (g) => { wheel(g.random() < 0.5 ? -120 : 120); }],
  ['drag', (g) => {
    const x = 50 + g.random() * 700, y = 50 + g.random() * 500;
    pointer('pointerdown', x, y);
    pointer('pointermove', x + (g.random() - 0.5) * 80, y + (g.random() - 0.5) * 80);
    pointer('pointerup', x, y, { buttons: 0 });
  }],
  ['resize', (g) => {
    if (g.random() < 0.05) { bench.width = 0; bench.height = 0; } else {
      bench.width = 200 + Math.floor(g.random() * 800);
      bench.height = 150 + Math.floor(g.random() * 600);
    }
    observe();
  }],
  ['highlight', (g) => {
    if (g.restoreHighlight !== null) { g.restoreHighlight(); g.restoreHighlight = null; return; }
    const path = g.pick(paths(g.viewer)).path;
    g.restoreHighlight = g.viewer.highlight([path], {
      others: g.pick(['keep', 'dim', 'ghost'] as const), color: hex(g.random),
    });
  }],
  ['setVisible', (g) => {
    const path = g.pick(paths(g.viewer)).path;
    g.viewer.setVisible(path, g.random() < 0.5);
  }],
  ['setRoot', (g) => {
    g.viewer.setRoot(g.random() < 0.4 ? null : g.pick(paths(g.viewer)).path);
  }],
  ['blur', () => { window.dispatchEvent(new Event('blur')); }],
  ['reload', async (g) => {
    // A reload loads the machine again, at rest, its time running.
    await g.viewer.reload();
    g.stopped = false;
  }],
  ['manifestChanged', async (g) => {
    const document = served(g);
    const nodes = nodesOf(document.root as DocNode);
    const kind = g.pick(['recolour', 'move', 'grow', 'shrink']);
    if (kind === 'recolour') {
      const coloured = nodes.filter((node) => typeof node.color === 'string');
      if (coloured.length > 0) g.pick(coloured).color = hex(g.random);
    } else if (kind === 'move') {
      const node = g.pick(nodes);
      node.operations = [...node.operations,
        ['t', [String(Math.round((g.random() - 0.5) * 20)), '0', '0']]];
    } else if (kind === 'grow') {
      g.grown += 1;
      const root = document.root as DocNode;
      root.children = [...(root.children ?? []), leaf(`grown${g.grown}`,
        [['t', ['0', '0', String(g.grown * 5)]]], { color: hex(g.random) }) as DocNode];
    } else {
      const root = document.root as DocNode;
      const index = (root.children ?? []).findIndex((child) => child.name.startsWith('grown'));
      if (index >= 0) root.children!.splice(index, 1);
    }
    bench.documents.set(g.name, JSON.stringify(document));
    await g.viewer.manifestChanged();
  }],
  ['artifactChanged', async (g) => {
    const models = nodesOf(served(g).root as DocNode).flatMap((node) => [
      ...(node.model ? [node.model] : []), ...(node.markings ?? []).map((one) => one.model)]);
    await g.viewer.artifactChanged(g.pick(models));
  }],
  ['webglcontextrestored', () => { canvas().dispatchEvent(new Event('webglcontextrestored')); }],
  ['visibilitychange', () => { document.dispatchEvent(new Event('visibilitychange')); }],
];

/** What a page does with the machine of every document. */
const MACHINE_STEPS = (input: string, by: number): Array<[string, (g: Generated) => Promise<void> | void]> => [
  ['machine().signal', async (g) => {
    sent(g.viewer.machine()!.signal(input, { by: by * (0.5 + g.random()),
                                            duration: 0.1 + g.random() }));
    if (g.random() < 0.5) await untilStill(g);
  }],
  ['machine().restore', (g) => { g.viewer.machine()!.restore(g.rest as never); }],
  ['machine().reset', (g) => { g.viewer.machine()!.reset(); }],
  ['machine().stop', (g) => { g.viewer.machine()!.stop(); g.stopped = true; }],
  ['machine().run()', (g) => { g.viewer.machine()!.run(); g.stopped = false; }],
  ['machine().run(seconds)', (g) => {
    if (g.stopped) g.viewer.machine()!.run(g.random());
  }],
];

const DOCUMENT_STEPS: Record<string, Array<[string, (g: Generated) => Promise<void> | void]>> = {
  'state-color.json': [
    ...MACHINE_STEPS('independent', 5),
    ['colour', (g) => {
      sent(g.viewer.machine()!.signal('powered', { to: g.random() < 0.5 ? 0 : 1,
                                                  duration: 0.2 }));
    }],
  ],
  'regulator.json': MACHINE_STEPS('gravity', 0.5),
  'calculator.json': [
    ...MACHINE_STEPS('crank', 90),
    ['named signal', async (g) => {
      sent(g.viewer.machine()!.signal(g.pick(['Set four', 'Stroke'])));
      if (g.random() < 0.7) await untilStill(g);
    }],
  ],
  'coloured-columns.json': [
    ...MACHINE_STEPS('units_entry', 1),
    ['hover', (g) => {
      const reachable = g.viewer.controls().filter((one) => one.point !== null);
      if (reachable.length === 0) return;
      const at = g.pick(reachable).point!;
      pointer('pointermove', at.x, at.y, { buttons: 0 });
    }],
    ['hover end', () => { pointer('pointermove', 1, 1, { buttons: 0 }); }],
  ],
};

const GENERATED_DOCUMENTS = ['state-color.json', 'regulator.json', 'calculator.json',
  'coloured-columns.json'];

async function generatedSequence(seed: number): Promise<string[]> {
  const name = GENERATED_DOCUMENTS[seed % GENERATED_DOCUMENTS.length];
  bench.documents = new Map(Object.entries(DOCUMENTS));
  bench.width = 800;
  bench.height = 600;
  pending = 0;
  const random = generator(seed);
  const viewer = await rested(name);
  const g: Generated = {
    viewer, name, random, pick: (items) => items[Math.floor(random() * items.length)],
    restoreHighlight: null, grown: 0, rest: viewer.machine()!.snapshot(), stopped: false,
  };
  const vocabulary = [...COMMON, ...DOCUMENT_STEPS[name]];
  const log: string[] = [];
  for (let step = 0; step < 30; step += 1) {
    const [label, action] = g.pick(vocabulary);
    log.push(label);
    await action(g);
    const count = 1 + Math.floor(random() * 3);
    for (let i = 0; i < count; i += 1) {
      await frames(1, 1 + Math.floor(random() * 40));
      try { expectDrawn(); } catch (error) {
        throw new Error(`seed ${seed} (${name}) after ${log.join(', ')}: ${String(error)}`);
      }
    }
  }
  // Every motion stopped, as a page that stops the machine's time leaves
  // it: a motor turns and a signal goes on while time runs.
  viewer.machine()!.stop();
  g.stopped = true;
  await settle();
  await frames(1);
  expectDrawn();
  const tail = await counted(() => frames(20));
  expect({ draws: tail.draws, updates: tail.updates },
         `seed ${seed} (${name}), idle tail after ${log.join(', ')}`)
    .toEqual({ draws: 0, updates: 0 });
  opened.splice(0).forEach((one) => one.dispose());
  container.replaceChildren();
  return log;
}

describe('G1: generated sequences of host and maker actions', () => {
  it('200 seeded sequences of 30 steps: D matches after every frame, and twenty still frames after each draw and update nothing', async () => {
    const failures: string[] = [];
    for (let seed = 1; seed <= 200; seed += 1) {
      try {
        await generatedSequence(seed);
      } catch (error) {
        failures.push(String(error).slice(0, 600));
        opened.splice(0).forEach((one) => one.dispose());
        container.replaceChildren();
      }
    }
    const tails = failures.filter((one) => one.includes('idle tail')).length;
    console.log(`G1: ${failures.length} of 200 sequences failed, ${tails} of them at the idle tail`);
    expect(failures.length, failures.slice(0, 5).join('\n\n')).toBe(0);
  }, 600_000);
});
