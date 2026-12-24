/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The parts a document's controls name, on every machine (OpenSpec
// `unify-the-simulation-model`, "A maker presses and turns the part
// itself"): the REAL `mount()` in jsdom on the bench of
// `machine-change.test.ts`, over the framework's own control exports of the
// one form (`tests/fixtures/direct-motion/`), each as its twin with no
// `State` publishes it. A press sends the part's instruction as its named
// signal; a turn and a slide send signals on their input, a quantum of the
// input's nudge amount at a time measured through the published
// `per_unit`; the part stands where the bank puts it and the pointer moves
// nothing.

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import * as THREE from 'three';
import { mount } from './viewer';
import type { PartControlView, ViewerHandle } from './viewer';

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



/** The framework's export `name`, as its twin with no `State` publishes
 * it: an empty `states` table and no relation. */
function stateless(name: string): Record<string, any> {
  const document = JSON.parse(readFileSync(resolve(
    __dirname, `../../../../../tests/fixtures/direct-motion/${name}/manifest.json`),
  'utf8'));
  document.states = {};
  document.machine = { ...document.machine, commits: [] };
  return document;
}

const opened: ViewerHandle[] = [];
let container: HTMLElement;

async function settle(): Promise<void> {
  for (let i = 0; i < 40; i += 1) await Promise.resolve();
}

async function frames(count: number, ms = 16): Promise<void> {
  for (let i = 0; i < count; i += 1) {
    bench.now += ms;
    const loop = bench.loop;
    if (typeof loop !== 'function') throw new Error('no animation loop installed');
    loop(bench.now);
    await settle();
  }
}

async function mounted(name: string): Promise<ViewerHandle> {
  bench.documents.set(`${name}.json`, JSON.stringify(stateless(name)));
  const viewer = await mount(container, `${name}.json`, {});
  opened.push(viewer);
  await frames(2);
  return viewer;
}

function pointer(type: string, x: number, y: number): PointerEvent {
  const event = new MouseEvent(type, {
    bubbles: true, cancelable: true, clientX: x, clientY: y, button: 0,
  });
  Object.defineProperty(event, 'pointerId', { value: 1 });
  return event as unknown as PointerEvent;
}

function canvas(): HTMLCanvasElement {
  const found = container.querySelector('canvas');
  if (found === null) throw new Error('no canvas');
  return found;
}

function control(viewer: ViewerHandle, name: string): PartControlView {
  const found = viewer.controls().find((one) => one.name === name);
  if (found === undefined || found.point === null) {
    throw new Error(`the control ${name} is not reachable`);
  }
  return found;
}

/** Let the machine's stopped time pass in short runs, so each quantum a
 * gesture sent arrives and the next is sent. */
async function carry(viewer: ViewerHandle, runs = 40): Promise<void> {
  for (let i = 0; i < runs; i += 1) {
    viewer.machine()!.run(0.25);
    await settle();
  }
}

beforeEach(() => {
  bench.now = 1000;
  bench.renders = 0;
  bench.width = 800;
  bench.height = 600;
  bench.loop = undefined;
  bench.observers = [];
  bench.documents = new Map();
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

describe('a press on a part sends its instruction as a named signal', () => {
  it('on a machine with no State, the press is the instruction\'s signal', async () => {
    const viewer = await mounted('columns');
    expect(viewer.machine()!.states()).toEqual({});
    viewer.machine()!.stop();
    const { point } = control(viewer, 'units dial');
    canvas().dispatchEvent(pointer('pointerdown', point!.x, point!.y));
    canvas().dispatchEvent(pointer('pointerup', point!.x, point!.y));
    // Sent, and nothing moved: the machine's time is stopped.
    expect(viewer.machine()!.state().units_entry).toBe(0);
    expect(viewer.machine()!.run(1).signals).toEqual([
      { input: 'units_entry', status: 'completed', admitted: 1 }]);
    expect(viewer.machine()!.state().units_entry).toBe(1);
    await settle();
    expect(container.textContent).toContain('completed');
  });
});

describe('a turn and a slide send signals on their input', () => {
  it('a turn sends quanta of its input through the published per_unit; the pointer moves nothing', async () => {
    const viewer = await mounted('columns');
    viewer.machine()!.stop();
    const turn = control(viewer, 'turn units');
    const pivot = viewer.project([0, 0, 0])!;
    const start = turn.point!;
    const radius = Math.max(Math.hypot(start.x - pivot.x, start.y - pivot.y), 60);
    const from = Math.atan2(start.y - pivot.y, start.x - pivot.x);
    canvas().dispatchEvent(pointer('pointerdown', start.x, start.y));
    for (let step = 1; step <= 72; step += 1) {
      const angle = from + (step / 72) * 2 * Math.PI;
      canvas().dispatchEvent(pointer('pointermove',
        pivot.x + radius * Math.cos(angle), pivot.y + radius * Math.sin(angle)));
    }
    // The pointer has gone round; the bank has not moved, time being stopped.
    expect(viewer.machine()!.state().units_entry).toBe(0);
    await carry(viewer);
    const moved = viewer.machine()!.state().units_entry;
    expect(Math.abs(moved)).toBeGreaterThan(0);
    expect(Number.isInteger(moved)).toBe(true);
    canvas().dispatchEvent(pointer('pointerup', start.x, start.y));
    expect(viewer.machine()!.state().tens_entry).toBe(0);
  });

  it('a slide sends quanta of its input along its rail', async () => {
    const viewer = await mounted('selector');
    viewer.machine()!.stop();
    const slide = control(viewer, 'slide selector');
    const start = slide.point!;
    // The rail is the selector's y axis: drag along its image on screen.
    const a = viewer.project([0, 0, 0])!;
    const b = viewer.project([0, 1, 0])!;
    const length = Math.hypot(b.x - a.x, b.y - a.y);
    const unit = { x: (b.x - a.x) / length, y: (b.y - a.y) / length };
    canvas().dispatchEvent(pointer('pointerdown', start.x, start.y));
    for (let step = 1; step <= 40; step += 1) {
      canvas().dispatchEvent(pointer('pointermove',
        start.x + unit.x * 10 * step, start.y + unit.y * 10 * step));
    }
    expect(viewer.machine()!.state().setting).toBe(0);
    await carry(viewer);
    const moved = viewer.machine()!.state().setting;
    expect(moved).toBeGreaterThan(0);
    expect(Number.isInteger(moved)).toBe(true);
    canvas().dispatchEvent(pointer('pointerup', start.x, start.y));
  });
});

describe('a host projects points of the world', () => {
  it('asks the camera alone, however many labels a panel has', async () => {
    const viewer = await mounted('columns');
    const before = viewer.project([0, 0, 0]);
    const updated = vi.spyOn(THREE.Object3D.prototype, 'updateMatrixWorld');
    for (let label = 0; label < 24; label += 1) viewer.project([label, 0, 0]);
    expect(updated.mock.contexts.filter(
      (one) => !(one instanceof THREE.Camera))).toEqual([]);
    updated.mockRestore();
    // A view taken and not drawn yet is the one the point lands by.
    viewer.setView({ camera: [0, -300, 0], target: [40, 0, 0] });
    expect(viewer.project([40, 0, 0])!.x).toBeCloseTo(400, 6);
    expect(viewer.project([0, 0, 0])).not.toEqual(before);
  });
});
