/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The page's machine (OpenSpec `unify-the-simulation-model`, "The machine's
// time advances every animation frame" and "A host operates the machine of
// every document"): the REAL `mount()` in jsdom on the bench of
// `machine-change.test.ts` -- three.js's `WebGLRenderer` replaced by a
// counting renderer, its animation loop kept and driven here frame by frame
// with the timestamps the test chooses, `ResizeObserver` and `fetch`
// stubbed -- over the documents of the framework's corpus, which is
// version 18 and carries each machine's tree.

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import type { MockInstance } from 'vitest';
import { mount } from './viewer';
import type { ViewerHandle, ViewerOptions } from './viewer';
import { WidgetTree } from './tree';
import { clockAdvance, clockCap } from './runtime/clock';
import { counting } from './runtime/counters';

const bench = vi.hoisted(() => ({
  now: 0,
  renders: 0,
  width: 800,
  height: 600,
  loop: undefined as ((timestamp: number) => void) | null | undefined,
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
let updates: MockInstance;

async function settle(): Promise<void> {
  for (let i = 0; i < 40; i += 1) await Promise.resolve();
}

/** One animation frame, `ms` milliseconds after the last. */
function frame(ms = 16): void {
  bench.now += ms;
  const loop = bench.loop;
  if (typeof loop !== 'function') throw new Error('no animation loop installed');
  loop(bench.now);
}

/** `count` animation frames, `ms` milliseconds apart. */
async function frames(count: number, ms = 16): Promise<void> {
  for (let i = 0; i < count; i += 1) {
    frame(ms);
    await settle();
  }
}

/** The corpus machine `name`, mounted, and the frames it takes to draw its
 * first picture. */
async function mounted(name: string, options: ViewerOptions = {}): Promise<ViewerHandle> {
  bench.documents.set(`${name}.json`, JSON.stringify(documentOf(name)));
  const viewer = await mount(container, `${name}.json`, options);
  opened.push(viewer);
  return viewer;
}

/** What `action` drew and updated. */
function work(action: () => void): { draws: number; updates: number } {
  const renders = bench.renders;
  const calls = updates.mock.calls.length;
  action();
  return { draws: bench.renders - renders, updates: updates.mock.calls.length - calls };
}

/** The wall seconds of each of `count` frames `ms` apart, as the frame loop
 * reads them, run through `clockAdvance` and summed as the machine sums
 * them. */
function advanced(count: number, ms: number, speed: number, from = 0): number {
  let time = from;
  let last = bench.now;
  for (let i = 0; i < count; i += 1) {
    const next = last + ms;
    time += clockAdvance((next - last) / 1000, speed);
    last = next;
  }
  return time;
}

beforeEach(() => {
  bench.now = 1000;
  bench.renders = 0;
  bench.width = 800;
  bench.height = 600;
  bench.loop = undefined;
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
  updates = vi.spyOn(WidgetTree.prototype, 'update');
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
// The frame (task 4.4).

describe('every frame runs the machine by its wall seconds times the speed', () => {
  it('advances the clock of a machine at rest, frame by frame', async () => {
    const viewer = await mounted('Counter');
    // The first frame carries no wall time: it is where the clock starts.
    await frames(1);
    expect(viewer.machine()!.state().time).toBe(0);
    const expected = advanced(30, 16, 1);
    await frames(30);
    expect(viewer.machine()!.state().time).toBe(expected);
    expect(expected).toBeGreaterThan(0.47);
  });

  it('multiplies the wall seconds by the speed', async () => {
    const viewer = await mounted('Counter', { speed: 60 });
    await frames(1);
    const expected = advanced(10, 16, 60);
    await frames(10);
    expect(viewer.machine()!.state().time).toBe(expected);
    viewer.setSpeed(3600);
    const then = viewer.machine()!.state().time;
    await frames(1);
    expect(viewer.machine()!.state().time).toBe(then + clockAdvance(0.016, 3600));
  });

  it('caps a stall of ten seconds at half a second at speed 1, the rest lost', async () => {
    const viewer = await mounted('Counter');
    await frames(1);
    await frames(1, 10_000);
    expect(viewer.machine()!.state().time).toBe(0.5);
    expect(viewer.machine()!.state().time).toBe(clockCap(1));
  });

  it('caps a stall of ten seconds at five seconds at speed 10, the rest lost', async () => {
    const viewer = await mounted('Counter', { speed: 10 });
    await frames(1);
    await frames(1, 10_000);
    expect(viewer.machine()!.state().time).toBe(5);
  });
});

describe('a slow host keeps the wall\'s pace', () => {
  it('ends a signal of six seconds six seconds of wall time after it was sent, at four frames a second', async () => {
    const viewer = await mounted('Counter');
    await frames(1);
    const machine = viewer.machine()!;
    const sentAt = bench.now;
    const from = machine.state().time;
    const answered = answer(machine.signal('crank', { by: 360, duration: 6 }));
    await settle();
    const clocks: number[] = [];
    for (let i = 0; i < 23; i += 1) {
      await frames(1, 250);
      clocks.push(machine.state().time - from);
    }
    // Each frame runs the machine by the quarter second since the last.
    expect(clocks).toEqual(clocks.map((_, i) => (i + 1) * 0.25));
    expect(answered()).toBe('pending');
    await frames(1, 250);
    expect(answered()).toEqual([{ input: 'crank', status: 'completed', admitted: 360, stops: [] }]);
    expect(bench.now - sentAt).toBe(6000);
    expect(machine.state().time - from).toBe(6);
  });

  it('fires the events of half a second in one frame as in thirty-two', async () => {
    const one = await mounted('Counter');
    await frames(1);
    const oneAnswer = answer(one.machine()!.signal('crank', { by: 3700, duration: 0.5 }));
    await frames(1, 500);
    const heardOne = one.machine()!.state();
    one.dispose();
    opened.splice(opened.indexOf(one), 1);

    const many = await mounted('Counter');
    await frames(1);
    const manyAnswer = answer(many.machine()!.signal('crank', { by: 3700, duration: 0.5 }));
    await frames(32, 15.625);
    expect(many.machine()!.state()).toEqual(heardOne);
    expect(heardOne).toEqual({ crank: 3700, tens: 1, units: 0, time: 0.5 });
    expect(manyAnswer()).toEqual(oneAnswer());
  });
});

describe('a frame at rest adds to the clock and does nothing else', () => {
  it('examines no relation, evaluates no level, poses nothing and draws nothing', async () => {
    const viewer = await mounted('Counter');
    await frames(3);
    const before = viewer.machine()!.state();
    let done = { draws: -1, updates: -1 };
    const counts = counting(() => {
      done = work(() => { for (let i = 0; i < 30; i += 1) frame(); });
    });
    expect(done).toEqual({ draws: 0, updates: 0 });
    expect(counts.relations_examined).toBe(0);
    expect(counts.next_event_calls).toBe(0);
    expect(counts.level_evaluations).toBe(0);
    expect(counts.bound_evaluations).toBe(0);
    expect(counts.solves).toBe(0);
    expect(counts.events).toBe(0);
    const after = viewer.machine()!.state();
    expect(after.time).toBeGreaterThan(before.time);
    expect({ ...after, time: 0 }).toEqual({ ...before, time: 0 });
  });
});

describe('a frame a motor moved poses and draws once', () => {
  it('poses and draws once a frame while the motor turns its part', async () => {
    // `Regulator`'s motor is on from rest; its wheel reads its travel.
    const viewer = await mounted('Regulator');
    await frames(3);
    for (let i = 0; i < 10; i += 1) {
      expect(work(() => frame())).toEqual({ draws: 1, updates: 1 });
    }
  });
});

describe('the page is told of a frame that moved the bank, never of one that moved only time', () => {
  it('is not told of frames that move only time', async () => {
    const viewer = await mounted('Counter');
    await frames(2);
    const heard: number[] = [];
    viewer.onMachineChange(() => heard.push(viewer.machine()!.state().time));
    await frames(30);
    expect(heard).toEqual([]);
  });

  it('is told once in each frame an event changes the bank', async () => {
    // `Regulator` counts a release once a second while its motor turns.
    const viewer = await mounted('Regulator');
    await frames(2);
    const heard: number[] = [];
    viewer.onMachineChange(() => heard.push(viewer.machine()!.state().count));
    // Two and a half seconds of frames.
    await frames(160);
    const count = viewer.machine()!.state().count;
    expect(count).toBeGreaterThanOrEqual(2);
    // One notification for each frame the count moved in, and none other.
    expect(heard).toEqual(Array.from({ length: count }, (_, i) => i + 1));
  });
});

// ---------------------------------------------------------------------
// The handle (tasks 4.5 and 4.5a).

type Entry = { input: string; status: string; admitted: number; stops: unknown[] };

/** A promise's answer, or `'pending'` while it has none. */
function answer<T>(promise: Promise<T>): () => T | 'pending' {
  let found: T | 'pending' = 'pending';
  promise.then((value) => { found = value; });
  return () => found;
}

function recorded(name: string, index: number): Record<string, unknown> {
  const found = corpus.machines.find((one) => one.name === name) as unknown as {
    requests: Record<string, unknown>[];
  };
  const { origin, end, commits, stops, signals } = found.requests[index];
  return { origin, end, commits, stops, signals };
}

describe('viewer.machine() answers on every document', () => {
  it('on a machine whose model declares no State, with the clock in its bank', async () => {
    const viewer = await mounted('Soroban');
    const machine = viewer.machine()!;
    expect(typeof machine.identity()).toBe('string');
    expect(machine.clock()).toBe('time');
    expect(machine.state().time).toBe(0);
    expect(Object.keys(machine.states())).toEqual([]);
  });
});

describe('a signal answers a promise of a list, one entry per input it moved', () => {
  it('resolves when the signal has ended, `completed` with its travel', async () => {
    const viewer = await mounted('Counter');
    await frames(1);
    const answered = answer(viewer.machine()!.signal('crank', { by: 360, duration: 0.5 }));
    await settle();
    expect(answered()).toBe('pending');
    await frames(20);
    expect(answered()).toBe('pending');
    await frames(20);
    expect(answered()).toEqual([{ input: 'crank', status: 'completed', admitted: 360, stops: [] }]);
    expect(viewer.machine()!.state().crank).toBe(360);
  });

  it('answers a named signal of two drivers with two entries', async () => {
    const document = documentOf('Product');
    document.instructions = { Both: { targets: { a: 30, b: 30 }, duration: 1 } };
    bench.documents.set('both.json', JSON.stringify(document));
    const viewer = await mount(container, 'both.json');
    opened.push(viewer);
    viewer.machine()!.stop();
    const answered = answer(viewer.machine()!.signal('Both'));
    viewer.machine()!.run(1);
    await settle();
    const entries = answered() as Entry[];
    expect(entries.map((one) => one.input)).toEqual(['a', 'b']);
    expect(entries.map((one) => one.status)).toEqual(['blocked', 'blocked']);
  });

  it('throws a refused signal when it is sent, changing nothing', async () => {
    const viewer = await mounted('Counter');
    const machine = viewer.machine()!;
    const before = machine.snapshot();
    expect(() => machine.signal('crank', { to: 90, by: 10 })).toThrow(/exactly one of/);
    expect(() => machine.signal('time', { by: 5 })).toThrow(/time/);
    expect(() => machine.signal('nowhere', { by: 5 })).toThrow(/nowhere/);
    expect(machine.snapshot()).toEqual(before);
  });
});

describe('a blocked signal says what stopped it', () => {
  it('answers a signal a declared stop blocks with that stop, as run(seconds) reports it', async () => {
    const viewer = await mounted('Bench');
    const machine = viewer.machine()!;
    machine.stop();
    machine.signal('lift', { to: 1 });
    machine.run(1);
    const answered = answer(machine.signal('slide', { by: 30 }));
    const ran = machine.run(1);
    await settle();
    // The corpus's own record of the same run: `seat.travel` at its high
    // bound, 20, halting the slide there.
    expect(JSON.parse(JSON.stringify(ran))).toEqual(recorded('Bench', 3));
    expect(answered()).toEqual([
      { input: 'slide', status: 'blocked', admitted: 20, stops: ran.stops }]);
    expect((answered() as Entry[])[0].stops).toHaveLength(1);
  });

  it('answers the stop on a machine whose frames run it', async () => {
    const viewer = await mounted('Bench');
    await frames(1);
    const machine = viewer.machine()!;
    void machine.signal('lift', { to: 1, duration: 0.25 });
    await frames(20);
    const answered = answer(machine.signal('slide', { by: 30, duration: 0.5 }));
    await frames(40);
    const [entry] = answered() as Entry[];
    expect(entry).toMatchObject({ input: 'slide', status: 'blocked', admitted: 20 });
    expect(entry.stops).toMatchObject([{
      coordinate: 'seat.travel', side: 'high', bound: 20, value: 20,
      signals: { slide: 20 },
    }]);
  });

  it('lists each input\'s own stops for a signal of several inputs', async () => {
    const document = documentOf('Soroban');
    document.instructions = {
      Pair: { targets: { earth_2: 2.5, earth_9: 4 }, duration: 1 },
    };
    bench.documents.set('pair.json', JSON.stringify(document));
    const viewer = await mount(container, 'pair.json');
    opened.push(viewer);
    const machine = viewer.machine()!;
    machine.stop();
    const answered = answer(machine.signal('Pair'));
    const ran = machine.run(1);
    await settle();
    expect(JSON.parse(JSON.stringify(ran.stops)))
      .toEqual(recorded('Soroban', 2).stops);
    expect(answered()).toEqual([
      { input: 'earth_2', status: 'completed', admitted: 2.5, stops: [] },
      { input: 'earth_9', status: 'blocked', admitted: ran.signals[1].admitted,
        stops: ran.stops },
    ]);
  });

  it('lists a stop that halted two inputs in each one\'s entry', async () => {
    const document = documentOf('Product');
    document.instructions = { Both: { targets: { a: 30, b: 30 }, duration: 1 } };
    bench.documents.set('both.json', JSON.stringify(document));
    const viewer = await mount(container, 'both.json');
    opened.push(viewer);
    viewer.machine()!.stop();
    const answered = answer(viewer.machine()!.signal('Both'));
    const ran = viewer.machine()!.run(1);
    await settle();
    expect(ran.stops).toHaveLength(1);
    expect((answered() as Entry[]).map((one) => one.stops))
      .toEqual([ran.stops, ran.stops]);
  });

  it('gives each promise its own copy of the stops', async () => {
    const viewer = await mounted('Bench');
    const machine = viewer.machine()!;
    machine.stop();
    machine.signal('lift', { to: 1 });
    machine.run(1);
    const answered = answer(machine.signal('slide', { by: 30 }));
    const ran = machine.run(1);
    await settle();
    const [entry] = answered() as Entry[];
    expect(entry.stops[0]).not.toBe(ran.stops[0]);
  });
});

describe('stop(), run() and run(seconds)', () => {
  it('stops time and the signals stand; run() lets them go on', async () => {
    const viewer = await mounted('Counter');
    await frames(1);
    const machine = viewer.machine()!;
    machine.signal('crank', { by: 360, duration: 1 });
    await frames(10);
    machine.stop();
    const stood = machine.state();
    await frames(30);
    expect(machine.state()).toEqual(stood);
    machine.run();
    await frames(2);
    expect(machine.state().crank).toBeGreaterThan(stood.crank);
    expect(machine.state().time).toBeGreaterThan(stood.time);
  });

  it('runs a stopped machine by a stated span, drawing once, answering the run as plain data', async () => {
    const viewer = await mounted('Counter');
    const machine = viewer.machine()!;
    machine.stop();
    machine.signal('crank', { by: 3700 });
    let ran: unknown = null;
    expect(work(() => { ran = machine.run(1); }).draws).toBe(1);
    expect(ran).not.toBeInstanceOf(Promise);
    // The corpus's own record of the same run, field for field.
    expect(JSON.parse(JSON.stringify(ran))).toEqual(recorded('Counter', 1));
    expect(machine.state()).toEqual({ crank: 3700, tens: 1, units: 0, time: 1 });
    // Time stays stopped.
    await frames(10);
    expect(machine.state().time).toBe(1);
  });

  it('refuses run(seconds) on a machine whose time is running, naming machine().stop(), nothing changed', async () => {
    const viewer = await mounted('Counter');
    await frames(2);
    const machine = viewer.machine()!;
    machine.signal('crank', { by: 360 });
    const before = machine.snapshot();
    expect(() => machine.run(1)).toThrow(/machine\(\)\.stop\(\)/);
    expect(machine.snapshot()).toEqual(before);
  });

  it('gives a page that stops the machine as soon as it is mounted the machine at rest at time zero', async () => {
    const viewer = await mounted('Regulator');
    viewer.machine()!.stop();
    await frames(30);
    const machine = viewer.machine()!;
    expect(machine.state().time).toBe(0);
    expect(machine.snapshot().bank).toEqual(machine.snapshot().bank);
    expect(machine.state()).toEqual(
      Object.fromEntries(machine.order().map((id) => [id, id === 'time' ? 0
        : (machine.drivers()[id] ?? machine.states()[id]).default])));
  });
});

describe('a signal no run will list is answered when it is replaced', () => {
  it('on a stopped machine, answers the replaced signal `cancelled` at once', async () => {
    const viewer = await mounted('Counter');
    const machine = viewer.machine()!;
    machine.stop();
    const first = answer(machine.signal('crank', { by: 360 }));
    machine.signal('crank', { by: 720 });
    await settle();
    expect(first()).toEqual([{ input: 'crank', status: 'cancelled', admitted: 0, stops: [] }]);
  });

  it('on a running machine, answers the first of two signals sent between two frames at once', async () => {
    const viewer = await mounted('Counter');
    await frames(2);
    const machine = viewer.machine()!;
    const first = answer(machine.signal('crank', { by: 360 }));
    const second = answer(machine.signal('crank', { by: 720, duration: 0.25 }));
    await settle();
    expect(first()).toEqual([{ input: 'crank', status: 'cancelled', admitted: 0, stops: [] }]);
    await frames(20);
    expect(second()).toEqual([{ input: 'crank', status: 'completed', admitted: 720, stops: [] }]);
  });

  it('answers a signal a frame\'s run listed, when replaced, and the next run lists it once', async () => {
    const viewer = await mounted('Counter');
    await frames(1);
    const machine = viewer.machine()!;
    const first = answer(machine.signal('crank', { by: 360, duration: 4 }));
    await frames(10);
    machine.stop();
    const stood = machine.state().crank;
    expect(stood).toBeGreaterThan(0);
    machine.signal('crank', { by: 10 });
    await settle();
    expect(first()).toEqual([{ input: 'crank', status: 'cancelled', admitted: stood, stops: [] }]);
    const listed = machine.run(0).signals.map((one: Entry) => [one.input, one.status]);
    expect(listed).toEqual([['crank', 'cancelled'], ['crank', 'active']]);
    expect(machine.run(0).signals.map((one: Entry) => one.status)).toEqual(['active']);
  });
});

// ---------------------------------------------------------------------
// The refusals on the mounted handle (task 4.6).

describe('the removed members stand on the handle as refusals', () => {
  it('throws for each removed member of the viewer and of the machine, changing nothing', async () => {
    const viewer = await mounted('Counter');
    const machine = viewer.machine()!;
    const before = machine.snapshot();
    const handle = viewer as unknown as Record<string, (...args: unknown[]) => unknown>;
    const verbs = machine as unknown as Record<string, (...args: unknown[]) => unknown>;
    expect(() => handle.run()).toThrow(/viewer\.machine\(\)/);
    expect(() => handle.setDriver('crank', 90)).toThrow(/machine\(\)\.signal/);
    expect(() => handle.driver('crank')).toThrow(/machine\(\)\.state\(\)/);
    expect(() => handle.onDriverChange(() => undefined)).toThrow(/onMachineChange/);
    expect(() => handle.setTime(0.5)).toThrow(/machine\(\)\.run\(seconds\)/);
    expect(() => handle.trigger('Add')).toThrow(/machine\(\)\.signal\('Add'\)/);
    expect(() => verbs.move('crank', { by: 360 })).toThrow(/machine\(\)\.signal\('crank'/);
    expect(() => verbs.trigger('Add')).toThrow(/machine\(\)\.signal\('Add'\)/);
    expect(() => verbs.step()).toThrow(/machine\(\)\.run\(seconds\)/);
    expect(() => verbs.rate('crank', 6)).toThrow(/rate=/);
    expect(() => verbs.clockPlaying()).toThrow(/nothing replaces it/);
    expect(() => verbs.setClockPlaying(true)).toThrow(/machine\(\)\.stop\(\)/);
    expect(() => verbs.drawing()).toThrow(/the bank at each frame/);
    expect(machine.snapshot()).toEqual(before);
  });

  it('refuses setSpeed(0) naming machine().stop(), keeping the speed and time running', async () => {
    const viewer = await mounted('Counter', { speed: 60 });
    await frames(1);
    expect(() => viewer.setSpeed(0)).toThrow(/machine\(\)\.stop\(\)/);
    expect(viewer.speed()).toBe(60);
    const then = viewer.machine()!.state().time;
    await frames(1);
    expect(viewer.machine()!.state().time).toBeGreaterThan(then);
  });

  it('refuses a mount option of the timeline at mount, loading nothing', async () => {
    bench.documents.set('Counter.json', JSON.stringify(documentOf('Counter')));
    const fetched = vi.fn(globalThis.fetch);
    vi.stubGlobal('fetch', fetched);
    await expect(mount(container, 'Counter.json', { autoplay: false } as ViewerOptions))
      .rejects.toThrow(/autoplay/);
    expect(fetched).not.toHaveBeenCalled();
  });

  it('mounts on demand with no animation and no autoplay, its time stopped', async () => {
    const viewer = await mounted('Counter', {
      renderMode: 'on-demand', driverControls: 'none', partControls: 'none',
    });
    expect(bench.loop).toBeUndefined();
    const machine = viewer.machine()!;
    machine.signal('crank', { by: 360 });
    expect(machine.run(1).end).toBe(1);
    expect(machine.state().crank).toBe(360);
  });
});
