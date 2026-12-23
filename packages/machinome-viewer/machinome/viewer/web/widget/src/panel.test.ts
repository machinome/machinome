/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The panel of one machine (OpenSpec `unify-the-simulation-model`, "A
// maker operates the machine on screen", ruled on 21 December 2026, page
// item 4): the REAL `mount()` in jsdom on the bench of
// `machine-change.test.ts`, over the corpus's documents. Every gesture
// sends a signal through the door `machine().signal` takes; a nudge `by`
// the amount shown over the pace the model's instruction states for that
// input or 0.2 s; a held jog toward the end of the range at that pace, on
// and on where there is none, ended where the input stands when released;
// instruction buttons, typed values, a slider's thumb, states as readouts,
// snapshot, restore and reset, the speed ladder; no play, pause, step,
// transport or elapsed time, and nothing on it stops time.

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

async function mounted(name: string, options: ViewerOptions = {}): Promise<ViewerHandle> {
  bench.documents.set(`${name}.json`, JSON.stringify(documentOf(name)));
  const viewer = await mount(container, `${name}.json`, options);
  opened.push(viewer);
  await frames(2);
  return viewer;
}

function one<T extends Element>(selector: string): T {
  const found = container.querySelector<T>(selector);
  if (found === null) throw new Error(`nothing matches ${selector}`);
  return found;
}

function row(id: string): HTMLElement {
  return one(`.panel-input[data-input="${id}"]`);
}

function press(element: Element, type: string): void {
  const event = new MouseEvent(type, { bubbles: true, cancelable: true, button: 0 });
  Object.defineProperty(event, 'pointerId', { value: 1 });
  element.dispatchEvent(event);
}

function setAmount(id: string, amount: number): void {
  const field = row(id).querySelector<HTMLInputElement>('.panel-nudge')!;
  field.value = String(amount);
  field.dispatchEvent(new Event('change', { bubbles: true }));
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
  document.body.append(container);
});

afterEach(() => {
  opened.splice(0).forEach((viewer) => viewer.dispose());
  document.body.replaceChildren();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('there is nothing to play', () => {
  it.each(['Calculator', 'Soroban'])('%s: handles with nudges and jogs, readouts, buttons, the speed, the session', async (name) => {
    const viewer = await mounted(name);
    const inputs = Object.keys(viewer.machine()!.drivers());
    for (const id of inputs) {
      const handle = row(id);
      expect(handle.querySelector('.panel-minus')).not.toBeNull();
      expect(handle.querySelector('.panel-plus')).not.toBeNull();
      expect(handle.querySelector('.panel-nudge')).not.toBeNull();
      expect(handle.querySelectorAll('.panel-jog')).toHaveLength(2);
      expect(handle.querySelector('.panel-value')).not.toBeNull();
    }
    expect(container.querySelectorAll('.panel-instruction'))
      .toHaveLength(Object.keys(viewer.instructions()).length);
    expect(container.querySelector('.panel-speed')).not.toBeNull();
    for (const session of ['.panel-snapshot', '.panel-restore', '.panel-reset']) {
      expect(container.querySelector(session)).not.toBeNull();
    }
    for (const gone of ['.panel-play', '.panel-step', '.panel-transport',
      '.panel-elapsed', '.panel-clock', '.animation-controls',
      '.driver-controls', 'input[type="range"]:not(.panel-slider)']) {
      expect(container.querySelector(gone)).toBeNull();
    }
    const words = [...container.querySelectorAll('button')]
      .map((button) => button.textContent);
    for (const word of ['Play', 'Pause', 'Step']) expect(words).not.toContain(word);
  });

  it('nothing on the panel stops time', async () => {
    const viewer = await mounted('Counter');
    for (const button of container.querySelectorAll<HTMLButtonElement>(
      '.panel-controls button')) {
      button.click();
      await settle();
    }
    const then = viewer.machine()!.state().time;
    await frames(5);
    expect(viewer.machine()!.state().time).toBeGreaterThan(then);
  });
});

describe('a nudge sends one signal `by` the amount shown', () => {
  it('over the pace the model\'s instruction states: Stroke, 360 over 2 s, a nudge of 90 over 0.5 s', async () => {
    const viewer = await mounted('Calculator');
    viewer.machine()!.stop();
    setAmount('crank', 90);
    row('crank').querySelector<HTMLButtonElement>('.panel-plus')!.click();
    expect(viewer.machine()!.run(0.25).signals).toEqual([
      { input: 'crank', status: 'active', admitted: 45 }]);
    expect(viewer.machine()!.run(0.25).signals).toEqual([
      { input: 'crank', status: 'completed', admitted: 90 }]);
    await settle();
    expect(row('crank').querySelector('.panel-outcome')!.textContent)
      .toBe('moved 90 deg');
  });

  it('over 0.2 s where no instruction states a pace', async () => {
    const viewer = await mounted('Counter');
    viewer.machine()!.stop();
    row('crank').querySelector<HTMLButtonElement>('.panel-minus')!.click();
    expect(viewer.machine()!.run(0.1).signals).toEqual([
      { input: 'crank', status: 'active', admitted: -0.5 }]);
    expect(viewer.machine()!.run(0.1).signals).toEqual([
      { input: 'crank', status: 'completed', admitted: -1 }]);
  });

  it('a nudge a declared stop blocks is reported with its travel and the coordinate that stopped it', async () => {
    const viewer = await mounted('Bench');
    viewer.machine()!.stop();
    viewer.machine()!.signal('lift', { to: 1 });
    viewer.machine()!.run(1);
    setAmount('slide', 30);
    row('slide').querySelector<HTMLButtonElement>('.panel-plus')!.click();
    viewer.machine()!.run(1);
    await settle();
    expect(row('slide').querySelector('.panel-outcome')!.textContent)
      .toBe('blocked after 20 mm, held by seat.travel (high 20)');
  });

  it('the amount is editable, and editing it moves nothing', async () => {
    const viewer = await mounted('Counter');
    viewer.machine()!.stop();
    setAmount('crank', 36);
    expect(viewer.machine()!.run(1).signals).toEqual([]);
    expect(viewer.machine()!.state().crank).toBe(0);
    expect(row('crank').querySelector<HTMLInputElement>('.panel-nudge')!.value).toBe('36');
  });
});

describe('a held jog', () => {
  function jog(id: string, direction: '-' | '+'): HTMLButtonElement {
    return row(id).querySelector<HTMLButtonElement>(
      `.panel-jog[data-direction="${direction}"]`)!;
  }

  it('runs toward the end of the range at the nudge\'s pace, and its release ends the signal where the input stands', async () => {
    // A machine with no State, its bead ranged 0 to 4.
    const viewer = await mounted('Soroban');
    viewer.machine()!.stop();
    press(jog('earth_1', '+'), 'pointerdown');
    // The nudge's pace: 1 over 0.2 s, 5 a second, toward 4.
    expect(viewer.machine()!.run(0.4).signals).toEqual([
      { input: 'earth_1', status: 'active', admitted: 2 }]);
    press(jog('earth_1', '+'), 'pointerup');
    await settle();
    expect(row('earth_1').querySelector('.panel-outcome')!.textContent)
      .toBe('cancelled after 2');
    expect(viewer.machine()!.run(1).signals).toEqual([
      { input: 'earth_1', status: 'cancelled', admitted: 2 }]);
    expect(viewer.machine()!.state().earth_1).toBe(2);
  });

  it('keeps an input with no range going for as long as it is held', async () => {
    const viewer = await mounted('Counter');
    press(jog('crank', '+'), 'pointerdown');
    await frames(200);
    const held = viewer.machine()!.state().crank;
    // Five a second for more than three seconds: beyond one signal's stretch.
    expect(held).toBeGreaterThan(10);
    press(jog('crank', '+'), 'pointerup');
    await frames(2);
    const released = viewer.machine()!.state().crank;
    await frames(30);
    expect(viewer.machine()!.state().crank).toBe(released);
  });

  it.each([
    ['a lost pointer capture', (button: HTMLButtonElement) => press(button, 'lostpointercapture')],
    ['a cancelled pointer', (button: HTMLButtonElement) => press(button, 'pointercancel')],
    ['the window losing focus', () => { window.dispatchEvent(new Event('blur')); }],
    ['the page no longer shown', () => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
      document.dispatchEvent(new Event('visibilitychange'));
    }],
  ] as Array<[string, (button: HTMLButtonElement) => void]>)('ends on %s', async (_side, end) => {
    const viewer = await mounted('Soroban');
    viewer.machine()!.stop();
    press(jog('earth_1', '+'), 'pointerdown');
    viewer.machine()!.run(0.2);
    end(jog('earth_1', '+'));
    Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
    viewer.machine()!.run(0.4);
    expect(viewer.machine()!.state().earth_1).toBe(1);
  });
});

describe('instructions, typed values, the slider, states and the session', () => {
  it('a pressed instruction sends its named signal and indicates while it is on its way', async () => {
    const viewer = await mounted('Calculator');
    viewer.machine()!.stop();
    const button = one<HTMLButtonElement>('.panel-instruction[data-instruction="Stroke"]');
    button.click();
    expect(button.getAttribute('aria-busy')).toBe('true');
    expect(viewer.machine()!.run(2).signals).toEqual([
      { input: 'crank', status: 'completed', admitted: 360 }]);
    await settle();
    expect(button.getAttribute('aria-busy')).toBeNull();
    expect(one('.panel-outcome[data-instruction="Stroke"]').textContent)
      .toBe('moved 360 deg');
  });

  it('an instruction a reset ends is reported cancelled at its button', async () => {
    const viewer = await mounted('Calculator');
    viewer.machine()!.stop();
    one<HTMLButtonElement>('.panel-instruction[data-instruction="Set four"]').click();
    one<HTMLButtonElement>('.panel-reset').click();
    await settle();
    expect(one('.panel-outcome[data-instruction="Set four"]').textContent)
      .toMatch(/^cancelled/);
  });

  it('a committed value sends one signal to it; Escape sends nothing', async () => {
    const viewer = await mounted('Calculator');
    viewer.machine()!.stop();
    const handle = row('operand');
    const figure = handle.querySelector<HTMLElement>('.panel-value')!;
    const editor = handle.querySelector<HTMLInputElement>('.panel-value-editor')!;
    figure.click();
    editor.value = '7';
    editor.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    expect(viewer.machine()!.run(1).signals).toEqual([]);
    figure.click();
    editor.value = '4';
    editor.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    expect(viewer.machine()!.run(1).signals).toEqual([
      { input: 'operand', status: 'completed', admitted: 3 }]);
    expect(viewer.machine()!.state().operand).toBe(4);
  });

  it('a slider\'s thumb moved sends one signal to where it is, which the machine carries', async () => {
    // The whole of the drag is `follow-the-slider.test.ts`'s; here, a thumb
    // moved with no hand on it: one signal at the input's pace, 0.2 s.
    const viewer = await mounted('Bench');
    viewer.machine()!.stop();
    const slider = row('lift').querySelector<HTMLInputElement>('.panel-slider')!;
    slider.value = '1';
    slider.dispatchEvent(new Event('input', { bubbles: true }));
    slider.dispatchEvent(new Event('change', { bubbles: true }));
    expect(viewer.machine()!.run(0.1).signals).toEqual([
      { input: 'lift', status: 'active', admitted: 0.5 }]);
    expect(viewer.machine()!.run(0.1).signals).toEqual([
      { input: 'lift', status: 'completed', admitted: 1 }]);
    expect(viewer.machine()!.state().lift).toBe(1);
    expect(Number(slider.value)).toBe(1);
    await settle();
    expect(row('lift').querySelector('.panel-outcome')!.textContent).toBe('moved 1');
  });

  it('a slider shows where the input stands as the machine moves it', async () => {
    const viewer = await mounted('Bench');
    void viewer.machine()!.signal('lift', { to: 1, duration: 0.1 });
    await frames(12);
    const slider = row('lift').querySelector<HTMLInputElement>('.panel-slider')!;
    expect(Number(slider.value)).toBe(1);
    expect(row('lift').querySelector('.panel-value')!.textContent).toBe('1.0000');
  });

  it('a state is a readout following the bank, with no handle', async () => {
    const viewer = await mounted('Counter');
    expect(container.querySelector('.panel-input[data-input="units"]')).toBeNull();
    void viewer.machine()!.signal('crank', { by: 360, duration: 0.1 });
    await frames(12);
    expect(one('.panel-readout-value[data-readout="units"]').textContent).toBe('1');
  });

  it('snapshot, restore and reset operate the bank', async () => {
    const viewer = await mounted('Counter');
    viewer.machine()!.stop();
    one<HTMLButtonElement>('.panel-snapshot').click();
    void viewer.machine()!.signal('crank', { by: 720, duration: 0.5 });
    viewer.machine()!.run(1);
    expect(viewer.machine()!.state().crank).toBe(720);
    one<HTMLButtonElement>('.panel-restore').click();
    expect(viewer.machine()!.state().crank).toBe(0);
    void viewer.machine()!.signal('crank', { by: 360, duration: 0.5 });
    viewer.machine()!.run(1);
    one<HTMLButtonElement>('.panel-reset').click();
    expect(viewer.machine()!.state().crank).toBe(0);
  });

  it('the speed ladder sets the speed', async () => {
    const viewer = await mounted('Counter');
    const speed = one<HTMLSelectElement>('.panel-speed');
    speed.value = '10';
    speed.dispatchEvent(new Event('change', { bubbles: true }));
    expect(viewer.speed()).toBe(10);
  });

  it('a run the machine refuses is reported across the panel, and its time stops', async () => {
    const viewer = await mounted('Conflict');
    void viewer.machine()!.signal('crank', { by: 200 });
    await frames(80);
    const refusal = one<HTMLElement>('.panel-refusal');
    expect(refusal.hidden).toBe(false);
    expect(refusal.textContent).toMatch(/count/);
    const then = viewer.machine()!.state().time;
    await frames(5);
    expect(viewer.machine()!.state().time).toBe(then);
  });
});
