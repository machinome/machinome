/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// What a page is told of the machine (OpenSpec `show-a-models-own-app`,
// design Decision 6; `unify-the-simulation-model`, "A page is told when
// the machine's bank changes"): the REAL `mount()` in jsdom, three.js's
// `WebGLRenderer` replaced by a counting renderer, its animation loop kept
// and driven here frame by frame, `ResizeObserver` and `fetch` stubbed,
// over the documents of the framework's corpus. `onMachineChange(listener)`
// is called once in each frame or operation that moved a bank value other
// than the clock, whoever made it, and never for a refused signal or run,
// nor for a frame in which only the clock moved.

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import { mount } from './viewer';
import type { ViewerHandle, ViewerOptions } from './viewer';

const bench = vi.hoisted(() => ({
  now: 0,
  renders: 0,
  width: 800,
  height: 600,
  loop: undefined as ((timestamp: number) => void) | null | undefined,
  observers: [] as unknown[],
  documents: new Map<string, string>(),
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
    }
    setSize(width: number, height: number): void {
      this.domElement.width = Math.floor(width);
      this.domElement.height = Math.floor(height);
    }
    setAnimationLoop(callback: ((timestamp: number) => void) | null): void {
      bench.loop = callback;
    }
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


// The model's app is not loaded here: what the viewer hands an app's host
// is caught, so the viewer's end of a signal where it stands is reached as
// the helper reaches it.
const hosted = vi.hoisted(() => ({
  requests: [] as Array<Record<string, unknown>>,
}));
vi.mock('./app', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./app')>();
  return {
    ...actual,
    mountApp: (request: Record<string, unknown>) => {
      hosted.requests.push(request);
      return {
        record: request.record, ready: Promise.resolve(),
        refusal: () => null, dispose() { /* nothing shown */ },
      };
    },
  };
});

// ---------------------------------------------------------------------
// The corpus's documents, as the framework publishes them.

const corpus = JSON.parse(readFileSync(
  resolve(__dirname, 'machine-corpus.json'), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function documentOf(name: string): Record<string, unknown> {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  return JSON.parse(JSON.stringify(found.document)) as Record<string, unknown>;
}

// ---------------------------------------------------------------------
// Driving the mount.

const opened: ViewerHandle[] = [];
let container: HTMLElement;

async function settle(): Promise<void> {
  for (let i = 0; i < 40; i += 1) await Promise.resolve();
}

/** `count` animation frames, `ms` milliseconds apart. */
async function frames(count: number, ms = 16): Promise<void> {
  for (let i = 0; i < count; i += 1) {
    bench.now += ms;
    const loop = bench.loop;
    if (typeof loop !== 'function') throw new Error('no animation loop installed');
    loop(bench.now);
    await settle();
  }
}

/** The corpus machine `name` published at `url`, mounted, two frames on. */
async function rested(name: string, options: ViewerOptions = {},
                      url = `${name}.json`): Promise<ViewerHandle> {
  bench.documents.set(url, JSON.stringify(documentOf(name)));
  const viewer = await mount(container, url, options);
  opened.push(viewer);
  await frames(2);
  return viewer;
}

/** What a listener read at each notification: the bank and the machine. */
interface Heard { bank: Record<string, number>; identity: string }

function listen(viewer: ViewerHandle): Heard[] {
  const heard: Heard[] = [];
  viewer.onMachineChange(() => {
    const machine = viewer.machine()!;
    heard.push({ bank: machine.state(), identity: machine.identity() });
  });
  return heard;
}

/** Frames, one at a time, each with whether `id` moved in it and how many
 * notifications it gave. */
async function watched(viewer: ViewerHandle, heard: Heard[], id: string,
                       count: number): Promise<Array<[boolean, number]>> {
  const seen: Array<[boolean, number]> = [];
  for (let i = 0; i < count; i += 1) {
    const before = viewer.machine()!.state()[id];
    const told = heard.length;
    await frames(1);
    seen.push([viewer.machine()!.state()[id] !== before, heard.length - told]);
  }
  return seen;
}

beforeEach(() => {
  bench.now = 1000;
  bench.renders = 0;
  bench.width = 800;
  bench.height = 600;
  bench.loop = undefined;
  bench.observers = [];
  bench.documents = new Map();
  hosted.requests = [];
  vi.spyOn(performance, 'now').mockImplementation(() => bench.now);
  vi.stubGlobal('fetch', async (url: string) => {
    const text = bench.documents.get(String(url));
    if (text === undefined) return { ok: false, status: 404, json: async () => null };
    return { ok: true, status: 200, json: async () => JSON.parse(text) };
  });
  vi.stubGlobal('ResizeObserver', class {
    observe(): void { /* no size changes here */ }
    unobserve(): void { /* nothing observed */ }
    disconnect(): void { /* nothing observed */ }
  });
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
// M1 to M9.

describe('M1: a signal notifies once in each frame it moves its input', () => {
  it('M1: a host signal, the frame it arrives in included, and no frame after', async () => {
    const viewer = await rested('Counter');
    const heard = listen(viewer);
    void viewer.machine()!.signal('crank', { by: 36, duration: 0.1 });
    // Sending moves nothing: no frame has run it yet.
    expect(heard).toHaveLength(0);
    const seen = await watched(viewer, heard, 'crank', 12);
    const moving = seen.filter(([moved]) => moved).length;
    expect(moving).toBeGreaterThan(3);
    for (const [moved, told] of seen) expect(told).toBe(moved ? 1 : 0);
    expect(viewer.machine()!.state().crank).toBe(36);
  });

  it('M1: a named signal of an instruction notifies while it moves its input', async () => {
    const viewer = await rested('Calculator');
    const heard = listen(viewer);
    const answer = viewer.machine()!.signal('Set four');
    const seen = await watched(viewer, heard, 'operand', 40);
    expect(seen.filter(([, told]) => told > 0).length)
      .toBe(seen.filter(([moved]) => moved).length);
    expect(await answer).toEqual([
      { input: 'operand', status: 'completed', admitted: 3, stops: [] }]);
    expect(heard[heard.length - 1].bank.operand).toBe(4);
  });
});

describe('M3: a refused signal and a refused run notify nobody', () => {
  it('M3: a refused signal notifies nothing and leaves the bank', async () => {
    const viewer = await rested('Counter');
    const heard = listen(viewer);
    const before = viewer.machine()!.state();
    expect(() => viewer.machine()!.signal('units', { to: 3 })).toThrow(/units/);
    expect(() => viewer.machine()!.signal('Nope')).toThrow(/Nope/);
    expect(heard).toHaveLength(0);
    expect({ ...viewer.machine()!.state(), time: 0 }).toEqual({ ...before, time: 0 });
  });

  it('M3: a run the machine refuses notifies nothing and leaves the bank', async () => {
    const viewer = await rested('Conflict');
    viewer.machine()!.stop();
    const heard = listen(viewer);
    void viewer.machine()!.signal('crank', { by: 200 });
    expect(() => viewer.machine()!.run(1)).toThrow(/count/);
    expect(heard).toHaveLength(0);
    expect(viewer.machine()!.state().crank).toBe(0);
  });
});

describe('M4: time passing alone notifies nobody', () => {
  it('M4: a machine at rest is left for many frames', async () => {
    const viewer = await rested('Counter');
    const heard = listen(viewer);
    const then = viewer.machine()!.state().time;
    await frames(60);
    expect(viewer.machine()!.state().time).toBeGreaterThan(then);
    expect(heard).toHaveLength(0);
  });
});

describe('M5: the subscription belongs to the mount and survives a republish', () => {
  it('M5: a republish of another machine notifies, and the listener hears the new machine', async () => {
    const viewer = await rested('Counter', {}, 'model.json');
    const heard = listen(viewer);
    const first = viewer.machine()!.identity();
    bench.documents.set('model.json', JSON.stringify(documentOf('KinkedCounter')));
    await viewer.manifestChanged();
    expect(heard).toHaveLength(1);
    expect(heard[0].identity).not.toBe(first);
    expect(heard[0].identity).toBe(viewer.machine()!.identity());
    void viewer.machine()!.signal('crank', { by: 10, duration: 0.05 });
    await frames(10);
    expect(heard.length).toBeGreaterThan(1);
    expect(heard[heard.length - 1].bank.crank).toBe(10);
  });

  it('M5: a republish that keeps the machine notifies too, and so does a reload', async () => {
    const viewer = await rested('Counter');
    const heard = listen(viewer);
    await viewer.manifestChanged();
    expect(heard).toHaveLength(1);
    await viewer.reload();
    expect(heard).toHaveLength(2);
  });
});

describe('M6: a throwing listener does not stop the others', () => {
  it('M6: the next listener is still notified, and a cancelled one is not', async () => {
    const viewer = await rested('Counter');
    const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    viewer.onMachineChange(() => { throw new Error('a listener failed'); });
    let second = 0;
    let third = 0;
    viewer.onMachineChange(() => { second += 1; });
    const cancel = viewer.onMachineChange(() => { third += 1; });
    void viewer.machine()!.signal('crank', { by: 36, duration: 0.05 });
    await frames(10);
    expect(second).toBeGreaterThan(0);
    expect(third).toBe(second);
    expect(errors).toHaveBeenCalled();
    cancel();
    const before = second;
    void viewer.machine()!.signal('crank', { by: 36, duration: 0.05 });
    await frames(10);
    expect(second).toBeGreaterThan(before);
    expect(third).toBe(before);
  });
});

describe('M7: disposing the viewer notifies nobody', () => {
  it('M7: dispose() drops every listener and notifies none of them', async () => {
    const viewer = await rested('Calculator');
    void viewer.machine()!.signal('Stroke');
    await frames(3);
    let heard = 0;
    viewer.onMachineChange(() => { heard += 1; });
    viewer.dispose();
    expect(heard).toBe(0);
  });
});

describe('M8: a machine that declares no state notifies as any other does', () => {
  it('M8: a signal on a machine with no State notifies while it moves', async () => {
    const viewer = await rested('Soroban');
    expect(viewer.machine()!.states()).toEqual({});
    const heard = listen(viewer);
    void viewer.machine()!.signal('earth_2', { to: 2.5, duration: 0.1 });
    await frames(12);
    expect(heard.length).toBeGreaterThan(0);
    expect(heard[heard.length - 1].bank.earth_2).toBe(2.5);
  });
});

describe('M9: the viewer ends a signal where it stands for the app it hosts', () => {
  async function hostedApp(): Promise<{ viewer: ViewerHandle;
    end: (answer: Promise<unknown>) => void }> {
    const document = { ...documentOf('Calculator'), app: { script: 'app/index.js' } };
    bench.documents.set('Calculator.json', JSON.stringify(document));
    const viewer = await mount(container, 'Calculator.json', {});
    opened.push(viewer);
    await frames(2);
    expect(hosted.requests).toHaveLength(1);
    const end = hosted.requests[0].end;
    if (typeof end !== 'function') throw new Error('the app host carries no end');
    return { viewer, end: end as (answer: Promise<unknown>) => void };
  }

  it('M9: the signal ends cancelled where its input stands, and stays there', async () => {
    const { viewer, end } = await hostedApp();
    const answer = viewer.machine()!.signal('Stroke');
    let entries: unknown = null;
    void answer.then((list) => { entries = list; });
    await frames(20);
    const stood = viewer.machine()!.state().crank;
    expect(stood).toBeGreaterThan(0);
    expect(stood).toBeLessThan(360);
    end(answer);
    await settle();
    expect(entries).toEqual([{ input: 'crank', status: 'cancelled', admitted: stood, stops: [] }]);
    await frames(20);
    expect(viewer.machine()!.state().crank).toBe(stood);
  });

  it('M9: the next run lists a signal a run had listed, cancelled, once', async () => {
    const { viewer, end } = await hostedApp();
    const answer = viewer.machine()!.signal('Stroke');
    await frames(5);
    viewer.machine()!.stop();
    end(answer);
    const stood = viewer.machine()!.state().crank;
    expect(viewer.machine()!.run(0).signals).toEqual([
      { input: 'crank', status: 'cancelled', admitted: stood }]);
    expect(viewer.machine()!.run(0).signals).toEqual([]);
  });

  it('M9: an answered signal, and one an outside signal took over, are left alone', async () => {
    const { viewer, end } = await hostedApp();
    const first = viewer.machine()!.signal('crank', { by: 360, duration: 2 });
    await frames(5);
    // Another signal takes the crank over: the first is answered already.
    const second = viewer.machine()!.signal('crank', { by: 720, duration: 2 });
    await frames(5);
    end(first);
    await frames(5);
    let answered: unknown = null;
    void second.then((list) => { answered = list; });
    await settle();
    expect(answered).toBeNull();
    const moving = viewer.machine()!.state().crank;
    await frames(5);
    expect(viewer.machine()!.state().crank).toBeGreaterThan(moving);
  });
});
