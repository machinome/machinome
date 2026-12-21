/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// OpenSpec `light-every-part-from-its-surroundings`, design Decisions 3
// to 5 and 7: the REAL `mount()` in jsdom, on `draw-on-change.test.ts`'s
// bench -- three.js's `WebGLRenderer` replaced by a counting renderer whose
// `render` records what it was asked to draw, its animation loop driven
// here -- with three.js's `PMREMGenerator` replaced by a stand-in that
// records every generation and returns a render target whose disposals
// are counted. V1 to V7: what lights the first picture of each mode,
// when the surroundings are made, that they are released with the mount
// or its refusal, made again on a restored context, held one per viewer,
// and that no material carries a map of its own.

import * as THREE from 'three';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ViewerHandle, ViewerOptions } from './viewer';

interface Generation {
  target: THREE.WebGLRenderTarget;
  disposed: number;
  renderer: unknown;
}

const bench = vi.hoisted(() => ({
  now: 0,
  width: 800,
  height: 600,
  /** In order: 'generate', 'fetch <url>' and 'render'. */
  log: [] as string[],
  generations: [] as Array<{ target: unknown; disposed: number; renderer: unknown }>,
  renderers: [] as Array<{
    loop: ((timestamp: number) => void) | null;
    domElement: HTMLCanvasElement;
    first: undefined | {
      environment: unknown; background: unknown; lights: unknown[];
    };
    last: undefined | { environment: unknown };
  }>,
  observers: [] as Array<{
    callback: (entries: unknown[], observer: unknown) => void;
    self: unknown; connected: boolean;
  }>,
  documents: new Map<string, string>(),
}));

vi.mock('three', async (importOriginal) => {
  const actual = await importOriginal<typeof import('three')>();
  /** What a page's renderer is to the viewer, minus the GPU, as the
   * draw-on-change bench's, recording what the first and the last draw
   * were lit by. */
  class CountingRenderer {
    readonly domElement: HTMLCanvasElement;
    loop: ((timestamp: number) => void) | null = null;
    first: (typeof bench.renderers)[number]['first'] = undefined;
    last: (typeof bench.renderers)[number]['last'] = undefined;
    private ratio = 1;
    constructor() {
      const canvas = document.createElement('canvas');
      this.domElement = canvas;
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
      bench.renderers.push(this);
    }
    render(scene: InstanceType<typeof actual.Scene>,
           camera: InstanceType<typeof actual.Camera>): void {
      if (scene.matrixWorldAutoUpdate === true) scene.updateMatrixWorld();
      if (camera.parent === null && camera.matrixWorldAutoUpdate === true) {
        camera.updateMatrixWorld();
      }
      bench.log.push('render');
      if (this.first === undefined) {
        const lights: unknown[] = [];
        scene.traverse((object) => { if (object instanceof actual.Light) lights.push(object); });
        this.first = { environment: scene.environment, background: scene.background, lights };
      }
      this.last = { environment: scene.environment };
    }
    setSize(width: number, height: number): void {
      this.domElement.width = Math.floor(width * this.ratio);
      this.domElement.height = Math.floor(height * this.ratio);
    }
    setAnimationLoop(callback: ((timestamp: number) => void) | null): void { this.loop = callback; }
    setPixelRatio(ratio: number): void { this.ratio = ratio; }
    getPixelRatio(): number { return this.ratio; }
    setOpaqueSort(): void { /* the order of drawing is not drawn here */ }
    dispose(): void { /* nothing held */ }
  }
  /** three.js's generator minus the GPU: each generation is recorded and
   * answered with a render target of its own, whose disposals count. */
  class RecordingGenerator {
    constructor(private readonly renderer: unknown) {}
    fromScene(): unknown {
      const target = new actual.WebGLRenderTarget(1, 1);
      const generation = { target, disposed: 0, renderer: this.renderer };
      target.addEventListener('dispose', () => { generation.disposed += 1; });
      bench.generations.push(generation);
      bench.log.push('generate');
      return target;
    }
    dispose(): void { /* nothing held */ }
  }
  return { ...actual, WebGLRenderer: CountingRenderer, PMREMGenerator: RecordingGenerator };
});

vi.mock('three/examples/jsm/loaders/STLLoader.js', async () => {
  const actual = await vi.importActual<typeof import('three')>('three');
  return {
    STLLoader: class {
      loadAsync(): Promise<unknown> {
        return Promise.resolve(new actual.BoxGeometry(2, 3, 4));
      }
    },
  };
});

import { mount } from './viewer';

// ---------------------------------------------------------------------
// Documents.

const leaf = (name: string, color: string | null, extra: Record<string, unknown> = {}) => ({
  name, type: 'LeafNode', color, mtime: 1, operations: [], model: `models/${name}.stl`, ...extra,
});

/** Every kind of part: coloured and colourless rigid parts, a flexible
 * part and markings. */
const KINDS = {
  format: 'machinome-export', version: 17,
  drivers: {}, states: {}, instructions: {},
  machine: { identity: 'kinds', clock: 'time', own: '_own', commits: [], bounds: [],
             limits: { crossing_tolerance: 1e-12, max_crossings: 1000 }, rates: [], plays: [] },
  root: {
    name: 'root', type: 'AssemblyNode', color: null, mtime: 1, operations: [],
    children: [
      leaf('block', '#c08040', { markings: [
        { name: 'digits', model: 'models/digits.stl', color: '#FFFFFF', mtime: 1 }] }),
      leaf('plain', null),
      {
        name: 'spring', type: 'LeafNode', color: '#a0a0a0', mtime: 1, operations: [],
        flexible: {
          tech: 'molejo',
          spec: {
            molejo: '0.1',
            profile: { type: 'circle', radius: 2.0 },
            path: [{ type: 'helix', radius: 14.0, turns: 6.5, height: { param: 'height' } }],
            loop: false,
            tessellation: { path: 48, profile: 8 },
          },
          params: { height: '40' },
        },
      },
    ],
  },
};

const DOCUMENTS: Record<string, unknown> = {
  'kinds.json': KINDS,
  'refused.json': { ...KINDS, version: 999 },
};

const MODES: Array<[string, ViewerOptions]> = [
  ['continuous', {}],
  ['on demand', { renderMode: 'on-demand',
                  driverControls: 'none', partControls: 'none' }],
];

// ---------------------------------------------------------------------
// Driving the mount.

const opened: ViewerHandle[] = [];

async function settle(): Promise<void> {
  for (let i = 0; i < 40; i += 1) await Promise.resolve();
}

function host(): HTMLElement {
  const container = document.createElement('div');
  Object.defineProperty(container, 'clientWidth', { get: () => bench.width });
  Object.defineProperty(container, 'clientHeight', { get: () => bench.height });
  document.body.append(container);
  return container;
}

async function open(name: string, options: ViewerOptions = {}): Promise<{
  viewer: ViewerHandle; renderer: (typeof bench.renderers)[number];
}> {
  const renderers = bench.renderers.length;
  const viewer = await mount(host(), name, options);
  opened.push(viewer);
  return { viewer, renderer: bench.renderers[renderers] };
}

/** The first picture each mode draws: a loop frame, or the host's call. */
async function draw(viewer: ViewerHandle, renderer: (typeof bench.renderers)[number],
                    continuous: boolean): Promise<void> {
  if (continuous) {
    bench.now += 16;
    renderer.loop?.(bench.now);
    await settle();
  } else {
    viewer.setView(viewer.view());
  }
}

function restore(renderer: (typeof bench.renderers)[number]): void {
  renderer.domElement.dispatchEvent(new Event('webglcontextrestored'));
}

/** The generation whose target lights the renderer's scene now. */
function generationOf(environment: unknown): Generation | undefined {
  return bench.generations.find((one) => one.target.texture === environment) as Generation | undefined;
}

beforeEach(() => {
  bench.now = 1000;
  bench.log = [];
  bench.generations = [];
  bench.renderers = [];
  bench.observers = [];
  bench.documents = new Map(Object.entries(DOCUMENTS).map(([k, v]) => [k, JSON.stringify(v)]));
  vi.spyOn(performance, 'now').mockImplementation(() => bench.now);
  vi.stubGlobal('fetch', async (url: string) => {
    bench.log.push(`fetch ${String(url)}`);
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
});

afterEach(() => {
  opened.splice(0).forEach((viewer) => viewer.dispose());
  document.body.replaceChildren();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

// ---------------------------------------------------------------------

describe.each(MODES)('V1, V2 and V5 (%s)', (mode, options) => {
  const continuous = mode === 'continuous';

  it('V1: the first picture is lit by the surroundings and the sun, and nothing else', async () => {
    const { viewer, renderer } = await open('kinds.json', options);
    await draw(viewer, renderer, continuous);
    const first = renderer.first;
    expect(first, 'nothing was drawn').toBeDefined();
    expect(bench.generations).toHaveLength(1);
    expect(first!.environment).toBe(bench.generations[0].target.texture);
    expect(first!.background).toBeNull();
    expect(first!.lights.filter((one) => one instanceof THREE.HemisphereLight)).toEqual([]);
    expect(first!.lights).toHaveLength(1);
    const sun = first!.lights[0] as THREE.DirectionalLight;
    expect(sun).toBeInstanceOf(THREE.DirectionalLight);
    expect(sun.intensity).toBe(1.5);
    expect(sun.color.getHex()).toBe(0xffffff);
    expect(sun.position.toArray()).toEqual([1, -1, 2]);
  });

  it('V2: the surroundings are made before the document is asked for and before any draw', async () => {
    const { viewer, renderer } = await open('kinds.json', options);
    await draw(viewer, renderer, continuous);
    const generated = bench.log.indexOf('generate');
    expect(generated, 'no generation').toBeGreaterThanOrEqual(0);
    expect(generated).toBeLessThan(bench.log.findIndex((one) => one.startsWith('fetch ')));
    expect(generated).toBeLessThan(bench.log.indexOf('render'));
  });

  it('V5: a restored context releases the old surroundings and makes new ones, which light the next picture', async () => {
    const { viewer, renderer } = await open('kinds.json', options);
    await draw(viewer, renderer, continuous);
    expect(bench.generations).toHaveLength(1);
    const [old] = bench.generations;
    restore(renderer);
    expect(bench.generations).toHaveLength(2);
    expect(old.disposed).toBe(1);
    const [, made] = bench.generations;
    expect(made.disposed).toBe(0);
    if (continuous) {
      bench.now += 16;
      renderer.loop?.(bench.now);
      await settle();
      expect(renderer.last!.environment, 'the next frame was not lit by the new surroundings')
        .toBe(made.target.texture);
    } else {
      viewer.setView(viewer.view());
      expect(renderer.last!.environment).toBe(made.target.texture);
    }
  });
});

describe('V3 and V4: the surroundings are released with the mount', () => {
  it.each(MODES)('V3 (%s): dispose() releases them once, unsets them, and a later restore makes nothing', async (mode, options) => {
    const { viewer, renderer } = await open('kinds.json', options);
    await draw(viewer, renderer, mode === 'continuous');
    const environment = renderer.last!.environment;
    const generation = generationOf(environment);
    expect(generation, 'the picture was not lit by a generation').toBeDefined();
    viewer.dispose();
    opened.splice(opened.indexOf(viewer), 1);
    expect(bench.generations).toHaveLength(1);
    expect(generation!.disposed).toBe(1);
    restore(renderer);
    expect(bench.generations).toHaveLength(1);
    expect(generation!.disposed).toBe(1);
  });

  it('V3: the disposed viewer\'s scene no longer holds the surroundings', async () => {
    let drawnScene: THREE.Scene | undefined;
    const { viewer, renderer } = await open('kinds.json', MODES[1][1]);
    const original = (renderer as unknown as { render: (s: THREE.Scene, c: THREE.Camera) => void }).render
      .bind(renderer);
    (renderer as unknown as { render: (s: THREE.Scene, c: THREE.Camera) => void }).render = (s, c) => {
      drawnScene = s; original(s, c);
    };
    viewer.setView(viewer.view());
    expect(drawnScene!.environment).toBe(bench.generations[0].target.texture);
    viewer.dispose();
    opened.splice(opened.indexOf(viewer), 1);
    expect(drawnScene!.environment).toBeNull();
  });

  it('V4: a refused document releases the surroundings its mount made', async () => {
    await expect(mount(host(), 'refused.json', {})).rejects.toThrow();
    expect(bench.generations).toHaveLength(1);
    expect(bench.generations[0].disposed).toBe(1);
  });
});

describe('V6: each viewer of a page holds its own surroundings', () => {
  it('two mounts generate twice; disposing one leaves the other lit by its own', async () => {
    const one = await open('kinds.json', MODES[1][1]);
    const other = await open('kinds.json', MODES[1][1]);
    expect(bench.generations).toHaveLength(2);
    expect(bench.generations[0].renderer).not.toBe(bench.generations[1].renderer);
    one.viewer.setView(one.viewer.view());
    other.viewer.setView(other.viewer.view());
    const mine = generationOf(one.renderer.last!.environment);
    const theirs = generationOf(other.renderer.last!.environment);
    expect(mine).toBeDefined();
    expect(theirs).toBeDefined();
    expect(mine).not.toBe(theirs);
    one.viewer.dispose();
    opened.splice(opened.indexOf(one.viewer), 1);
    expect(mine!.disposed).toBe(1);
    expect(theirs!.disposed).toBe(0);
    other.viewer.setView(other.viewer.view());
    expect(other.renderer.last!.environment).toBe(theirs!.target.texture);
  });
});

describe('V7: no material carries a map of its own', () => {
  it('in every look, every mesh\'s material has no envMap', async () => {
    let drawnScene: THREE.Scene | undefined;
    const { viewer, renderer } = await open('kinds.json', MODES[1][1]);
    const original = (renderer as unknown as { render: (s: THREE.Scene, c: THREE.Camera) => void }).render
      .bind(renderer);
    (renderer as unknown as { render: (s: THREE.Scene, c: THREE.Camera) => void }).render = (s, c) => {
      drawnScene = s; original(s, c);
    };
    const looks: Array<[string, () => (() => void) | void]> = [
      ['plain', () => undefined],
      ['highlighted, the others kept', () => viewer.highlight([['block']], { others: 'keep' })],
      ['highlighted, the others dimmed', () => viewer.highlight([['block']], { others: 'dim' })],
      ['highlighted, the others ghosted', () => viewer.highlight([['block']], { others: 'ghost' })],
      ['hidden and shown', () => { viewer.setVisible(['block'], false); viewer.setVisible(['block'], true); }],
    ];
    for (const [name, make] of looks) {
      const putBack = make();
      viewer.setView(viewer.view());
      const found: string[] = [];
      let standard = 0;
      drawnScene!.traverse((object) => {
        if (!(object instanceof THREE.Mesh)) return;
        const materials = Array.isArray(object.material) ? object.material : [object.material];
        for (const material of materials) {
          if (material instanceof THREE.MeshStandardMaterial) standard += 1;
          if ((material as { envMap?: unknown }).envMap) found.push(`${name}: ${object.name}`);
        }
      });
      expect(standard, `${name}: no lit part was drawn`).toBeGreaterThan(0);
      expect(found).toEqual([]);
      if (typeof putBack === 'function') putBack();
    }
  });
});
