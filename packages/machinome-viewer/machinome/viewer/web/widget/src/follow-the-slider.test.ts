/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A slider dragged on the panel (OpenSpec `unify-the-simulation-model`,
// design Decision 6, "The slider"; "A maker operates the machine on
// screen"): each move of the hand on the thumb sends one signal on that
// input TO where the thumb is, lasting the wall seconds the hand took since
// its last move times the speed, never under a sixtieth of a wall second; a
// thumb moved with no time of a hand to measure (the first move after the
// hand takes hold, a click on the track, a key) sends one signal over the
// input's own pace; the thumb is the hand's while it is held and shows
// where the input stands once released; a drag's signal replaces the one
// before it, and what a drag reports is its whole travel.
//
// The REAL `mount()` in jsdom on the bench of `panel.test.ts`, over the
// corpus's documents, its animation loop driven here frame by frame and
// its wall clock (`performance.now`) the test's own. The machine the
// viewer builds is passed through with its `signal` logged, so each test
// reads exactly what a gesture sent. A drag is dispatched on the real
// slider the panel built: a `pointerdown`, the value set as the browser
// sets it and `input`, and the release's `pointerup` and `change`. jsdom
// has no drag of its own; `tests/test_follow_the_slider.py` drags the
// slider with the browser's own pointer.

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import * as THREE from 'three';
import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import { mount } from './viewer';
import type { ViewerHandle, ViewerOptions } from './viewer';
import { formatReadout } from './controls';

const bench = vi.hoisted(() => ({
  now: 0,
  renders: 0,
  width: 800,
  height: 600,
  loop: undefined as ((timestamp: number) => void) | null | undefined,
  scene: undefined as unknown,
  documents: new Map<string, string>(),
  /** Every signal sent to a machine the viewer built, in order, with the
   * machine's time it was sent at. */
  sent: [] as Array<{ name: string; words: Record<string, number>; time: number }>,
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

// Every machine the viewer builds, passed through, its `signal` logged
// once the machine has taken it (a refused one throws and is not logged).
vi.mock('./runtime/machine', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./runtime/machine')>();
  return {
    ...actual,
    runtimeOf: (...args: Parameters<typeof actual.runtimeOf>) => {
      const made = actual.runtimeOf(...args);
      const signal = made.signal.bind(made);
      made.signal = (name, words) => {
        const time = made.state().time;
        signal(name, words);
        bench.sent.push({ name, words: { ...(words ?? {}) } as Record<string, number>, time });
      };
      return made;
    },
  };
});

// ---------------------------------------------------------------------
// The corpus's documents, as the framework publishes them. `Bench`: `lift`
// on 0..1, whose rise to 1 commits `lifts`; `slide` on -20..20 mm, which
// stops where it stands unless `lift` stands at 1. `Calculator`: `operand`,
// a whole number on 0..9. No instruction of either states a pace for these
// inputs, so the input's own pace is the panel's fifth of a second.

const corpus = JSON.parse(readFileSync(
  resolve(__dirname, 'machine-corpus.json'), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function documentOf(name: string): Record<string, unknown> {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  return JSON.parse(JSON.stringify(found.document)) as Record<string, unknown>;
}

const PACE = 0.2;

const opened: ViewerHandle[] = [];
let container: HTMLElement;

async function settle(): Promise<void> {
  for (let i = 0; i < 40; i += 1) await Promise.resolve();
}

/** `count` animation frames, `ms` wall milliseconds apart. */
async function frames(count: number, ms = 16): Promise<void> {
  for (let i = 0; i < count; i += 1) {
    bench.now += ms;
    const loop = bench.loop;
    if (typeof loop !== 'function') throw new Error('no animation loop installed');
    loop(bench.now);
    await settle();
  }
}

async function mounted(name: string, document: Record<string, unknown> = documentOf(name),
                       options: ViewerOptions = {}): Promise<ViewerHandle> {
  bench.documents.set(`${name}.json`, JSON.stringify(document));
  const viewer = await mount(container, `${name}.json`, options);
  opened.push(viewer);
  await frames(2);
  return viewer;
}

/** `Bench` with `lift` at 1, so that `slide` is free on its range; its
 * time running, the signals sent so far forgotten. */
async function lifted(): Promise<ViewerHandle> {
  const viewer = await mounted('Bench');
  const machine = viewer.machine()!;
  machine.stop();
  void machine.signal('lift', { to: 1, duration: 0.1 });
  machine.run(0.2);
  machine.run();
  await frames(1);
  bench.sent = [];
  return viewer;
}

function one<T extends Element>(selector: string): T {
  const found = container.querySelector<T>(selector);
  if (found === null) throw new Error(`nothing matches ${selector}`);
  return found;
}

function slider(id: string): HTMLInputElement {
  return one<HTMLInputElement>(`.panel-slider[data-input="${id}"]`);
}
function figure(id: string): HTMLElement {
  return one<HTMLElement>(`.panel-value[data-input="${id}"]`);
}
function outcome(id: string): string {
  return one<HTMLElement>(`.panel-outcome[data-input="${id}"]`).textContent ?? '';
}
function panel(): HTMLElement {
  return one<HTMLElement>('.panel-controls');
}

/** A pointer event of `pointerId` (1, the mouse, unless said). */
function pointer(target: EventTarget, type: string, pointerId = 1): void {
  target.dispatchEvent(new PointerEvent(type, {
    bubbles: true, cancelable: true, composed: true, pointerId,
    pointerType: pointerId === 1 ? 'mouse' : 'touch', button: 0,
    buttons: type === 'pointerdown' ? 1 : 0, isPrimary: pointerId === 1,
  }));
}

/** The hand takes the thumb, focusing it as the browsers do. */
function take(target: HTMLInputElement, pointerId = 1): void {
  pointer(target, 'pointerdown', pointerId);
  target.focus();
}

/** The browser moving the thumb, `ms` wall milliseconds after whatever the
 * test did last: its value set, and `input`. */
function moveTo(target: HTMLInputElement, value: number, ms = 0): void {
  bench.now += ms;
  target.value = String(value);
  target.dispatchEvent(new Event('input', { bubbles: true }));
}

/** The release, in one task: `pointerup`, then the release's `change`. */
function letGo(target: HTMLInputElement, pointerId = 1): void {
  pointer(target, 'pointerup', pointerId);
  target.dispatchEvent(new Event('change', { bubbles: true }));
}

/** The words of every signal sent on `name`, in order. */
function sent(name: string): Array<Record<string, number>> {
  return bench.sent.filter((entry) => entry.name === name).map((entry) => entry.words);
}

/** Each sent signal's `to`, and its duration to twelve places. */
function rounded(words: ReadonlyArray<Record<string, number>>): Array<[number, number]> {
  return words.map((one) => [one.to, Number(one.duration.toFixed(12))]);
}

/** The part groups of the shown tree, in document order. */
function parts(): THREE.Object3D[] {
  const scene = bench.scene as THREE.Scene;
  const root = scene.children.find((child) => child instanceof THREE.Group) as THREE.Group;
  return root.children.filter((child) => child instanceof THREE.Group);
}

/** Where `Bench` poses an input: `slide` is the seat's offset along x,
 * `lift` the lever's turn about y over its 22 degrees. */
function modelOf(id: 'lift' | 'slide'): number {
  if (id === 'slide') return parts()[1].matrix.elements[12];
  const e = parts()[0].matrix.elements;
  return (Math.atan2(e[8], e[0]) * 180 / Math.PI) / 22;
}

/** Frames until the machine stands still for five of them, every one
 * checked: the model where the machine stands. */
async function untilRest(limit = 200): Promise<void> {
  let quiet = 0;
  let last = '';
  for (let i = 0; i < limit; i += 1) {
    await frames(1);
    expectModelIsBank();
    const { time: _time, ...bank } = viewerOf().machine()!.state();
    const now = JSON.stringify(bank);
    quiet = now === last ? quiet + 1 : 0;
    last = now;
    if (quiet >= 5) return;
  }
  throw new Error('the machine did not come to rest');
}

let current: ViewerHandle | undefined;
function viewerOf(): ViewerHandle {
  if (current === undefined) throw new Error('nothing mounted');
  return current;
}

/** On a `Bench`: the model stands where the machine stands. */
function expectModelIsBank(): void {
  if (bench.documents.has('Bench.json') && current !== undefined) {
    const bank = current.machine()!.state();
    expect(modelOf('slide')).toBeCloseTo(bank.slide, 9);
    expect(modelOf('lift')).toBeCloseTo(bank.lift, 9);
  }
}

beforeEach(() => {
  bench.now = 1000;
  bench.renders = 0;
  bench.width = 800;
  bench.height = 600;
  bench.loop = undefined;
  bench.scene = undefined;
  bench.documents = new Map();
  bench.sent = [];
  current = undefined;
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

describe('each move of the hand is one signal to where the thumb is, over the time the hand took', () => {
  it('at ×1: the first move after the hand takes hold over the input\'s own pace, each after it over the wall seconds since the one before', async () => {
    const viewer = await mounted('Bench');
    viewer.machine()!.stop();
    const s = slider('slide');
    take(s);
    moveTo(s, 2);
    moveTo(s, 5, 50);
    moveTo(s, 6, 30);
    expect(rounded(sent('slide'))).toEqual([[2, PACE], [5, 0.05], [6, 0.03]]);
  });

  it('at another speed: the hand\'s wall seconds times the speed, the input\'s pace still in the machine\'s seconds', async () => {
    const viewer = await mounted('Bench');
    viewer.machine()!.stop();
    viewer.setSpeed(10);
    const s = slider('slide');
    take(s);
    moveTo(s, 2);
    moveTo(s, 5, 50);
    moveTo(s, 6, 30);
    expect(rounded(sent('slide'))).toEqual([[2, PACE], [5, 0.5], [6, 0.3]]);
  });

  it('the speed the ladder sets in the middle of a drag takes the next move, and ends no hold', async () => {
    const viewer = await mounted('Bench');
    viewer.machine()!.stop();
    const s = slider('slide');
    const held = panel();
    take(s);
    moveTo(s, 2);
    moveTo(s, 4, 40);
    const ladder = one<HTMLSelectElement>('.panel-speed');
    ladder.value = '10';
    ladder.dispatchEvent(new Event('change', { bubbles: true }));
    expect(viewer.speed()).toBe(10);
    moveTo(s, 5, 40);
    expect(rounded(sent('slide'))).toEqual([[2, PACE], [4, 0.04], [5, 0.4]]);
    expect(panel()).toBe(held);
    expect(slider('slide')).toBe(s);
  });

  it('a move is never taken to last less than a sixtieth of a wall second, times the speed', async () => {
    const viewer = await mounted('Bench');
    viewer.machine()!.stop();
    const s = slider('slide');
    take(s);
    moveTo(s, 2);
    moveTo(s, 3, 4);
    moveTo(s, 4, 0);
    viewer.setSpeed(10);
    moveTo(s, 5, 2);
    expect(rounded(sent('slide'))).toEqual([
      [2, PACE], [3, Number((1 / 60).toFixed(12))], [4, Number((1 / 60).toFixed(12))],
      [5, Number((10 / 60).toFixed(12))]]);
  });

  it('one signal for each move and none for the release; nothing drawn, rebuilt or replaced by the hand, and nothing held on the window', async () => {
    const added = vi.spyOn(window, 'addEventListener');
    const viewer = await mounted('Bench');
    const before = added.mock.calls.length;
    viewer.machine()!.stop();
    const s = slider('lift');
    const held = panel();
    const renders = bench.renders;
    take(s);
    for (const [index, value] of [0.2, 0.4, 0.6, 0.8].entries()) {
      moveTo(s, value, 30);
      expect(sent('lift')).toHaveLength(index + 1);
    }
    letGo(s);
    expect(sent('lift')).toHaveLength(4);
    expect(bench.renders, 'drawn in the hand\'s task').toBe(renders);
    expect(panel(), 'the panel was rebuilt').toBe(held);
    expect(slider('lift'), 'the slider was replaced').toBe(s);
    expect(document.activeElement, 'the slider lost the focus').toBe(s);
    expect(added.mock.calls.slice(before).map((call) => String(call[0])), 'a listener on the window')
      .toEqual([]);
  });
});

describe('the model stands where the machine stands at every frame', () => {
  it('a steady drag at ×1: the input close behind the thumb, the model at the bank every frame, and at the thumb once the last signal has ended', async () => {
    const viewer = current = await lifted();
    const s = slider('slide');
    take(s);
    const STEP = 0.25;
    for (let i = 1; i <= 60; i += 1) {
      const before = viewer.machine()!.state().slide;
      const model = modelOf('slide');
      moveTo(s, i * STEP);
      // Nothing poses the model but the runs: the move only sent a signal.
      expect(viewer.machine()!.state().slide).toBe(before);
      expect(modelOf('slide')).toBe(model);
      await frames(1);
      const bank = viewer.machine()!.state().slide;
      expect(bank).toBeLessThanOrEqual(i * STEP + 1e-9);
      expect(bank).toBeGreaterThanOrEqual((i - 1) * STEP - 1e-9);
      expectModelIsBank();
      expect(figure('slide').textContent).toBe(formatReadout(bank));
      expect(s.valueAsNumber, 'a frame wrote the held thumb').toBe(i * STEP);
    }
    expect(sent('slide')).toHaveLength(60);
    letGo(s);
    await untilRest();
    expect(viewer.machine()!.state().slide).toBe(15);
    expect(s.valueAsNumber).toBe(15);
    expect(outcome('slide')).toBe('moved 15 mm');
  });

  it('a drag while the page has stopped the machine\'s time sends its signals, which wait', async () => {
    const viewer = current = await lifted();
    viewer.machine()!.stop();
    const s = slider('slide');
    take(s);
    moveTo(s, 4);
    moveTo(s, 8, 100);
    letGo(s);
    await frames(10);
    expect(viewer.machine()!.state().slide).toBe(0);
    expect(modelOf('slide')).toBe(0);
    expect(rounded(sent('slide'))).toEqual([[4, PACE], [8, 0.1]]);
    viewer.machine()!.run();
    await untilRest();
    expect(viewer.machine()!.state().slide).toBe(8);
    expect(outcome('slide')).toBe('moved 8 mm');
  });
});

describe('the thumb is the hand\'s while it is held', () => {
  it('held still while the input is on its way: the thumb stays, the readout follows, and released the thumb shows where the input stands', async () => {
    const viewer = current = await lifted();
    const s = slider('slide');
    take(s);
    moveTo(s, 10);
    const readings: number[] = [];
    for (let i = 0; i < 4; i += 1) {
      await frames(1);
      readings.push(viewer.machine()!.state().slide);
      expect(s.valueAsNumber).toBe(10);
      expect(figure('slide').textContent).toBe(formatReadout(readings[i]));
    }
    expect(readings).toEqual([...readings].sort((a, b) => a - b));
    expect(readings[3]).toBeGreaterThan(0);
    expect(readings[3]).toBeLessThan(10);
    letGo(s);
    await frames(1);
    const standing = viewer.machine()!.state().slide;
    expect(standing).toBeLessThan(10);
    expect(s.valueAsNumber, 'the released thumb').toBeCloseTo(standing, 9);
    await untilRest();
    expect(s.valueAsNumber).toBe(10);
  });

  it('taken while another signal carries the input: the frames write the readout and not the thumb, and the first move replaces that signal', async () => {
    const viewer = current = await lifted();
    const host = viewer.machine()!.signal('slide', { to: 15, duration: 1 });
    await frames(3);
    const s = slider('slide');
    take(s);
    const at = s.valueAsNumber;
    for (let i = 0; i < 3; i += 1) {
      await frames(1);
      expect(s.valueAsNumber).toBe(at);
    }
    expect(viewer.machine()!.state().slide).toBeGreaterThan(at);
    moveTo(s, 3);
    const [answer] = await host;
    expect(answer.status).toBe('cancelled');
    await untilRest();
    expect(viewer.machine()!.state().slide).toBe(3);
  });

  it.each([
    ['pointerup', (s: HTMLInputElement) => { pointer(s, 'pointerup'); }],
    ['pointercancel', (s: HTMLInputElement) => { pointer(s, 'pointercancel'); }],
    ['the release\'s change', (s: HTMLInputElement) => {
      s.dispatchEvent(new Event('change', { bubbles: true }));
    }],
    ['the thumb\'s blur', (s: HTMLInputElement) => { s.blur(); }],
  ] as Array<[string, (s: HTMLInputElement) => void]>)('%s lets go: the frames write the thumb again, and the next move has no time of a hand', async (_name, end) => {
    const viewer = current = await lifted();
    const s = slider('slide');
    take(s);
    moveTo(s, 10);
    await frames(2);
    end(s);
    await frames(1);
    expect(s.valueAsNumber).toBeCloseTo(viewer.machine()!.state().slide, 9);
    moveTo(s, 12, 80);
    expect(rounded(sent('slide'))).toEqual([[10, PACE], [12, PACE]]);
  });
});

describe('a thumb moved with no time of a hand to measure', () => {
  it('a click on the track: one signal over the input\'s own pace, the model moving through every frame of it', async () => {
    const viewer = current = await lifted();
    const s = slider('slide');
    take(s);
    moveTo(s, 12);
    letGo(s);
    expect(rounded(sent('slide'))).toEqual([[12, PACE]]);
    const path: number[] = [];
    for (let i = 0; i < 16; i += 1) {
      await frames(1);
      expectModelIsBank();
      path.push(viewer.machine()!.state().slide);
    }
    expect(path).toEqual([...path].sort((a, b) => a - b));
    expect(new Set(path).size).toBeGreaterThan(5);
    expect(path[0]).toBeGreaterThan(0);
    expect(path[path.length - 1]).toBe(12);
    expect(outcome('slide')).toBe('moved 12 mm');
  });

  it('a key, and a value set with no hand on the thumb: one signal each over the input\'s own pace, as a typed value', async () => {
    const viewer = await mounted('Calculator');
    viewer.machine()!.stop();
    const s = slider('operand');
    s.focus();
    s.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
    moveTo(s, 2);
    s.dispatchEvent(new Event('change', { bubbles: true }));
    moveTo(s, 5, 300);
    // A value typed in the editor, for comparison: the same pace.
    figure('operand').click();
    const editor = one<HTMLInputElement>('.panel-value-editor[data-input="operand"]');
    editor.value = '7';
    editor.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    expect(rounded(sent('operand'))).toEqual([[2, PACE], [5, PACE], [7, PACE]]);
  });

  it('a key\'s move the machine cannot make: its change puts the thumb back where the input stands', async () => {
    // `lift` down: `slide` stops where it stands.
    const viewer = current = await mounted('Bench');
    const s = slider('slide');
    s.focus();
    moveTo(s, 5);
    s.dispatchEvent(new Event('change', { bubbles: true }));
    expect(s.valueAsNumber).toBe(0);
    await untilRest();
    expect(viewer.machine()!.state().slide).toBe(0);
    expect(s.valueAsNumber).toBe(0);
    expect(outcome('slide')).toBe('blocked after 0 mm, held by seat.travel (high 0)');
  });

  it('the first move of a hold after a release is measured from nothing', async () => {
    const viewer = await mounted('Bench');
    viewer.machine()!.stop();
    const s = slider('lift');
    take(s);
    moveTo(s, 0.3);
    moveTo(s, 0.4, 40);
    letGo(s);
    take(s);
    moveTo(s, 0.6, 100);
    moveTo(s, 0.7, 20);
    expect(rounded(sent('lift'))).toEqual([[0.3, PACE], [0.4, 0.04], [0.6, PACE], [0.7, 0.02]]);
  });

  it('a thumb pinned at an end with the readout truthful; its first move one signal over the input\'s pace', async () => {
    const viewer = current = await mounted('Bench');
    void viewer.machine()!.signal('lift', { to: 1.4, duration: 0.1 });
    await untilRest();
    const s = slider('lift');
    const box = one<HTMLElement>('.panel-input[data-input="lift"] .panel-readout-box');
    expect(s.valueAsNumber, 'the thumb is pinned at the end').toBe(1);
    expect(figure('lift').textContent).toBe('1.4000');
    expect(box.title).toBe('outside the declared range');
    bench.sent = [];
    take(s);
    moveTo(s, 0.5);
    letGo(s);
    expect(rounded(sent('lift'))).toEqual([[0.5, PACE]]);
    await untilRest();
    expect(viewer.machine()!.state().lift).toBe(0.5);
    expect(s.valueAsNumber).toBe(0.5);
    expect(box.title).toBe('');
  });
});

describe('a drag\'s signals replace one another, and the drag reports its whole travel', () => {
  it('each signal replaces the one before it on that input, and the replaced one is not reported at the row', async () => {
    const viewer = current = await lifted();
    const machine = viewer.machine()!;
    machine.stop();
    const s = slider('slide');
    take(s);
    moveTo(s, 5);
    const first = machine.run(0.1).signals;
    expect(first.map((one) => [one.input, one.status])).toEqual([['slide', 'active']]);
    expect(first[0].admitted).toBeCloseTo(2.5, 9);
    moveTo(s, 8, 50);
    const signals = machine.run(0.01).signals;
    expect(signals.map((one) => [one.input, one.status]))
      .toEqual([['slide', 'cancelled'], ['slide', 'active']]);
    expect(signals[0].admitted).toBeCloseTo(2.5, 9);
    await settle();
    expect(outcome('slide')).toBe('running…');
  });

  it('the outcome reported when the drag ends is its whole travel, from where the input stood when the hand took the thumb', async () => {
    const viewer = current = await lifted();
    const s = slider('slide');
    take(s);
    moveTo(s, 2);
    moveTo(s, 5, 50);
    moveTo(s, 8, 50);
    letGo(s);
    await untilRest();
    expect(viewer.machine()!.state().slide).toBe(8);
    expect(outcome('slide')).toBe('moved 8 mm');
    // A drag begun while another signal carries the input: its travel
    // from where the input stood when the hand took the thumb.
    void viewer.machine()!.signal('slide', { to: 18, duration: 1 });
    await frames(10);
    take(s);
    const from = viewer.machine()!.state().slide;
    expect(from).toBeGreaterThan(8);
    expect(from).toBeLessThan(18);
    moveTo(s, 4, 30);
    letGo(s);
    await untilRest();
    expect(outcome('slide')).toBe(`moved ${Number((4 - from).toFixed(6))} mm`);
  });

  it('a drag past a stop: the model and the readout at the stop, the thumb under the hand, the drag reported blocked after its travel', async () => {
    const viewer = current = await lifted();
    const s = slider('slide');
    take(s);
    moveTo(s, 6);
    await untilRest();
    // The lift let down: `slide` now stops where it stands.
    void viewer.machine()!.signal('lift', { to: 0, duration: 0.05 });
    await untilRest();
    moveTo(s, 8, 16);
    await frames(2);
    moveTo(s, 10, 32);
    await frames(2);
    expect(viewer.machine()!.state().slide).toBe(6);
    expectModelIsBank();
    expect(figure('slide').textContent).toBe('6.0000');
    expect(s.valueAsNumber).toBe(10);
    letGo(s);
    await untilRest();
    expect(outcome('slide')).toBe('blocked after 6 mm, held by seat.travel (high 6)');
    // Released, the thumb shows where the input stands, though no frame
    // moves the input again.
    expect(s.valueAsNumber).toBe(6);
  });

  it('a host\'s signal on the dragged input replaces the drag\'s, which is reported cancelled at the row', async () => {
    const viewer = current = await lifted();
    const s = slider('slide');
    take(s);
    moveTo(s, 10);
    await frames(3);
    const travelled = viewer.machine()!.state().slide;
    void viewer.machine()!.signal('slide', { to: -5, duration: 0.5 });
    await settle();
    expect(outcome('slide')).toBe(`cancelled after ${Number(travelled.toFixed(6))} mm`);
    await frames(3);
    expect(s.valueAsNumber, 'a frame wrote the held thumb').toBe(10);
    letGo(s);
    await untilRest();
    expect(viewer.machine()!.state().slide).toBe(-5);
    expect(s.valueAsNumber).toBe(-5);
  });

  it('the panel\'s Reset during a drag ends its signal, cancelled, and the machine stands reset', async () => {
    const viewer = current = await lifted();
    const s = slider('slide');
    take(s);
    moveTo(s, 10);
    await frames(3);
    one<HTMLButtonElement>('.panel-reset').click();
    await settle();
    expect(outcome('slide')).toMatch(/^cancelled after /);
    await frames(5);
    expect(viewer.machine()!.state().slide).toBe(0);
    expect(viewer.machine()!.state().lift).toBe(0);
    expect(slider('slide').valueAsNumber).toBe(0);
  });
});

describe('whole numbers, scales and commits', () => {
  it('a whole-number input: the thumb in whole steps and each signal to a whole number; the input glides through the fractions between and stands whole where it ends', async () => {
    const viewer = await mounted('Calculator');
    const s = slider('operand');
    take(s);
    moveTo(s, 2);
    await frames(3);
    const gliding = viewer.machine()!.state().operand;
    expect(gliding).toBeGreaterThan(1);
    expect(gliding).toBeLessThan(2);
    expect(s.valueAsNumber).toBe(2);
    moveTo(s, 3, 30);
    moveTo(s, 4, 30);
    letGo(s);
    for (let i = 0; i < 30; i += 1) await frames(1);
    expect(viewer.machine()!.state().operand).toBe(4);
    expect(s.valueAsNumber).toBe(4);
    for (const words of sent('operand')) expect(Number.isInteger(words.to)).toBe(true);
    expect(outcome('operand')).toBe('moved 3');
  });

  it('a scaled input: the thumb and its signals speak design units, the bank holds the native value', async () => {
    const document = documentOf('Soroban');
    const drivers = document.drivers as Record<string, Record<string, unknown>>;
    drivers.earth_1 = { ...drivers.earth_1, scale: 2 };
    const viewer = await mounted('Soroban', document);
    const s = slider('earth_1');
    take(s);
    moveTo(s, 4);
    letGo(s);
    expect(sent('earth_1')).toEqual([{ to: 4, duration: PACE }]);
    for (let i = 0; i < 20; i += 1) await frames(1);
    expect(viewer.machine()!.state().earth_1).toBe(2);
    expect(figure('earth_1').textContent).toBe('4.0000');
    expect(s.valueAsNumber).toBe(4);
    expect(outcome('earth_1')).toBe('moved 4');
  });

  it('back and forth across a commit fires it at each crossing', async () => {
    const viewer = current = await mounted('Bench');
    const s = slider('lift');
    take(s);
    for (const value of [0.5, 1, 0.5, 1]) {
      moveTo(s, value, 16);
      await untilRest();
    }
    letGo(s);
    expect(viewer.machine()!.state().lifts).toBe(2);
  });
});

describe('two hands, a narrow host, a field being edited', () => {
  it('a drag on two inputs: each thumb measured by its own hand, and the thumb the hand left no longer held', async () => {
    const viewer = await mounted('Bench');
    viewer.machine()!.stop();
    const a = slider('slide');
    const b = slider('lift');
    take(a);
    moveTo(a, 2);
    moveTo(a, 4, 40);
    // The hand goes to the other slider, which takes the focus.
    take(b);
    moveTo(b, 0.5, 10);
    moveTo(b, 0.6, 20);
    // A value set on the first with no hand on it.
    moveTo(a, 6, 10);
    moveTo(b, 0.7, 20);
    letGo(b);
    expect(rounded(sent('slide'))).toEqual([[2, PACE], [4, 0.04], [6, PACE]]);
    expect(rounded(sent('lift'))).toEqual([[0.5, PACE], [0.6, 0.02], [0.7, 0.03]]);
  });

  it('a drag on a narrow host', async () => {
    bench.width = 200;
    bench.height = 150;
    const viewer = current = await mounted('Bench');
    const s = slider('lift');
    take(s);
    for (let i = 1; i <= 10; i += 1) {
      moveTo(s, i / 10);
      await frames(1);
    }
    letGo(s);
    await untilRest();
    expect(sent('lift')).toHaveLength(10);
    expect(viewer.machine()!.state().lift).toBe(1);
    expect(outcome('lift')).toBe('moved 1');
  });

  it('a field being edited keeps what the maker typed while the drag\'s signal moves its input', async () => {
    const viewer = current = await lifted();
    const s = slider('slide');
    take(s);
    moveTo(s, 10);
    letGo(s);
    figure('slide').click();
    const editor = one<HTMLInputElement>('.panel-value-editor[data-input="slide"]');
    editor.value = '7';
    for (let i = 0; i < 20; i += 1) {
      await frames(1);
      expect(editor.value).toBe('7');
    }
    expect(viewer.machine()!.state().slide).toBe(10);
    const count = bench.sent.length;
    editor.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    expect(bench.sent).toHaveLength(count);
  });
});

// ---------------------------------------------------------------------
// Generated sequences.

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

const RANGES: Record<'lift' | 'slide', [number, number]> = {
  lift: [0, 1], slide: [-20, 20],
};

/** What the sequences exercised, so that a sequence which never moves a
 * held thumb cannot pass for one that does. */
const exercised = { held: 0, free: 0, frames: 0, hosts: 0 };

async function generatedSequence(seed: number): Promise<void> {
  const random = generator(seed);
  const pick = <T>(items: readonly T[]): T => items[Math.floor(random() * items.length)];
  const viewer = current = await lifted();
  const machine = viewer.machine()!;
  const speed = pick([0.25, 1, 4]);
  viewer.setSpeed(speed);
  /** The hand on each thumb: when it last moved it, and where it put it. */
  const hands = new Map<'lift' | 'slide', { last: number | null; at: number }>();
  for (let step = 0; step < 30; step += 1) {
    const where = `seed ${seed}, step ${step}`;
    const roll = random();
    const id = pick(['lift', 'slide'] as const);
    const s = slider(id);
    const hand = hands.get(id);
    if (roll < 0.2 && hands.size === 0) {
      // One hand: it takes one thumb at a time.
      take(s);
      hands.set(id, { last: null, at: s.valueAsNumber });
    } else if (roll < 0.55) {
      // A move, by the hand if one holds the thumb and by a key if not.
      const [min, max] = RANGES[id];
      const value = Number((min + (max - min) * random()).toFixed(3));
      const gap = Math.floor(random() * 60);
      const count = sent(id).length;
      const now = bench.now + gap;
      moveTo(s, value, gap);
      // A key's move ends with its `change`; a hand's goes on.
      if (hand === undefined) s.dispatchEvent(new Event('change', { bubbles: true }));
      const words = sent(id);
      expect(words.length, `${where}: one signal for the move`).toBe(count + 1);
      const took = hand === undefined || hand.last === null ? null : (now - hand.last) / 1000;
      const duration = took === null ? PACE : Math.max(took, 1 / 60) * speed;
      expect(words[count].to, `${where}: to the thumb`).toBe(value);
      expect(words[count].duration, `${where}: over the hand's time`).toBeCloseTo(duration, 12);
      if (hand !== undefined) { hand.last = now; hand.at = value; }
      exercised[hand === undefined ? 'free' : 'held'] += 1;
    } else if (roll < 0.7 && hand !== undefined) {
      letGo(s);
      hands.delete(id);
    } else if (roll < 0.75) {
      const [min, max] = RANGES[id];
      void machine.signal(id, { to: Number((min + (max - min) * random()).toFixed(3)),
                                duration: random() });
      exercised.hosts += 1;
    } else {
      const count = 1 + Math.floor(random() * 4);
      for (let i = 0; i < count; i += 1) {
        await frames(1);
        exercised.frames += 1;
        expectModelIsBank();
        for (const [held, { at }] of hands) {
          expect(slider(held).valueAsNumber, `${where}: a frame wrote the held thumb of ${held}`).toBe(at);
        }
      }
    }
  }
  for (const id of [...hands.keys()]) letGo(slider(id));
  await untilRest(400);
  const bank = machine.state();
  for (const id of ['lift', 'slide'] as const) {
    const [min, max] = RANGES[id];
    expect(slider(id).valueAsNumber, `seed ${seed}: the thumb of ${id} at rest`)
      .toBeCloseTo(Math.min(Math.max(bank[id], min), max), 9);
    expect(figure(id).textContent).toBe(formatReadout(bank[id]));
  }
  viewer.dispose();
  opened.splice(opened.indexOf(viewer), 1);
  container.replaceChildren();
}

describe('generated drags', () => {
  it('40 seeded sequences of 30 steps: every move one signal to the thumb over its hand\'s time, the model the bank at every frame, the panel the bank at rest', async () => {
    for (let seed = 1; seed <= 40; seed += 1) await generatedSequence(seed);
    console.log(`generated drags: ${JSON.stringify(exercised)}`);
    expect(exercised.held).toBeGreaterThan(100);
    expect(exercised.free).toBeGreaterThan(100);
    expect(exercised.hosts).toBeGreaterThan(20);
  }, 120_000);
});
