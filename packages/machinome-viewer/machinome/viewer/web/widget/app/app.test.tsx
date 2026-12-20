/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The helper a model's app imports, `@machinome/viewer/app` (OpenSpec
// `show-a-models-own-app`, design Decision 7 and Decision 15, H1 to H6;
// `give-an-app-hooks-for-any-model`, design Decision 9, L, P and Q): real
// React and React DOM, rendered by the helper's own `start` into a FAKE
// host whose handle is written by hand -- the clocked `machine()`, the
// running `run()`, the layers and `navigation()`, the drivers and the
// posed `trigger()` -- so what is proved is the helper's reading of the
// contract, not the viewer's.

import { useState } from 'react';
import { flushSync } from 'react-dom';
import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import * as helper from './index';
import { Viewport, useMachine, usePlay, useViewer } from './index';
import { start } from './start';

type Kind = 'posed' | 'clocked' | 'running';

interface FakeLayer { readonly key: string; readonly label: string }

/** One posed play the fake handle started: its `cancel` records itself
 * and resolves `done`, as the handle's does. */
interface FakePlay {
  name: string;
  drivers: readonly string[];
  done: Promise<void>;
  cancel: ReturnType<typeof vi.fn>;
  /** Resolve `done`, as the play landing does. */
  land(): void;
  ended: boolean;
}

interface FakeHost {
  host: {
    contract: 1;
    element: HTMLElement;
    viewport: HTMLElement;
    viewer: any;
    refuse: ReturnType<typeof vi.fn>;
  };
  /** Replace the bank the fake machine answers, without notifying. */
  set(bank: Record<string, number>): void;
  setDrawing(drawing: boolean): void;
  /** Replace the declared layers, as a republish does: a shown layer the
   * list no longer declares is reset to the whole machine. No notice. */
  setLayers(layers: readonly FakeLayer[]): void;
  /** Name the layer the document holds (its top-level `layer`), or null
   * for a whole one. No notice. */
  setExported(key: string | null): void;
  /** Turn the model into another kind, as a republish does. No notice. */
  setKind(kind: Kind): void;
  notify(): void;
  notifyAssembly(): void;
  listeners(): number;
  assemblyListeners(): number;
  driverListeners(): number;
  /** Set several drivers and only then announce each, as a played frame. */
  frame(values: Record<string, number>): void;
  /** Reconcile the declared drivers as a republish does: values kept,
   * a new driver given its default, nothing announced. */
  declare(drivers: Record<string, { default: number; range: [number, number] | null }>): void;
  trigger: ReturnType<typeof vi.fn>;
  state: ReturnType<typeof vi.fn>;
  refusal: Error;
  /** The handle's own `trigger`, on a posed model. */
  handleTrigger: ReturnType<typeof vi.fn>;
  plays: FakePlay[];
  /** What the handle was asked, in order: `trigger:<name>`, `cancel:<name>`. */
  log: string[];
  showRefusal: Error;
  shown: ReturnType<typeof vi.fn>;
}

/** The posed instructions the fake declares, by the drivers each moves. */
const INSTRUCTIONS: Record<string, readonly string[]> = {
  Reach: ['shoulder', 'elbow'],
  Stand: ['wrist'],
  Wave: ['shoulder', 'elbow'],
};

function fakeHost(options: { kind?: Kind } = {}): FakeHost {
  let kind: Kind = options.kind ?? 'clocked';
  const listeners = new Set<() => void>();
  const assemblyListeners = new Set<() => void>();
  const driverListeners = new Set<(id: string, value: number) => void>();
  let bank: Record<string, number> = { 'w0.digit': 0, crank: 0 };
  let drawing = false;
  const refusal = new Error("the machine refuses the instruction 'Nope'");
  const state = vi.fn(() => ({ ...bank }));
  const trigger = vi.fn((name: string) => {
    if (name === 'Nope') throw refusal;
    bank = { ...bank, crank: bank.crank + 360 };
    return { input: 'crank', admitted: 360 };
  });
  const machine = { state, drawing: () => drawing, trigger };
  let layers: readonly FakeLayer[] = Object.freeze([
    Object.freeze({ key: 'electrical', label: 'Electrical path' }),
    Object.freeze({ key: 'mechanical', label: 'Rotor stepping' }),
  ]);
  let shownKey: string | null = null;
  let exportedKey: string | null = null;
  const showRefusal = new Error(
    "show() takes a layer from layers() or layer(key), or null; it was "
    + "given the string 'electrical'");
  const notifyAssembly = () => {
    for (const listener of [...assemblyListeners]) listener();
  };
  const shown = vi.fn((layer: FakeLayer | null) => {
    if (layer !== null && typeof layer !== 'object') throw showRefusal;
    shownKey = layer === null ? null : layer.key;
    notifyAssembly();
  });
  let declared: Record<string, { default: number; range: [number, number] | null }> = {
    shoulder: { default: 0, range: [-90, 90] },
    elbow: { default: 0, range: [-90, 90] },
    wrist: { default: 0, range: [-90, 90] },
  };
  const values: Record<string, number> = { shoulder: 0, elbow: 0, wrist: 0 };
  const announce = (id: string) => {
    for (const listener of [...driverListeners]) listener(id, values[id]);
  };
  const plays: FakePlay[] = [];
  const log: string[] = [];
  const handleTrigger = vi.fn((name: string) => {
    const moves = INSTRUCTIONS[name];
    if (moves === undefined) {
      throw new Error(`no instruction '${name}' in this document; declared: `
                      + Object.keys(INSTRUCTIONS).sort().join(', '));
    }
    log.push(`trigger:${name}`);
    // A play whose every driver this one moves is taken over: its `done`
    // resolves, as a landing does.
    for (const earlier of plays) {
      if (!earlier.ended && earlier.drivers.every((id) => moves.includes(id))) {
        earlier.land();
      }
    }
    let resolve = (): void => undefined;
    const done = new Promise<void>((settle) => { resolve = settle; });
    const play: FakePlay = {
      name,
      drivers: moves,
      done,
      ended: false,
      land() { play.ended = true; resolve(); },
      cancel: vi.fn(() => { log.push(`cancel:${name}`); play.land(); }),
    };
    plays.push(play);
    return { done: play.done, cancel: play.cancel };
  });
  const viewer = {
    onMachineChange(listener: () => void) {
      listeners.add(listener);
      return () => { listeners.delete(listener); };
    },
    machine: () => (kind === 'clocked' ? machine : null),
    run: () => (kind === 'running' ? {} : null),
    layers: () => layers,
    exported: () => layers.find((one) => one.key === exportedKey) ?? null,
    navigation: () => {
      const layer = layers.find((one) => one.key === shownKey);
      return { root: null, hidden: [],
               layer: layer === undefined ? null : { key: layer.key, label: layer.label } };
    },
    show: shown,
    onAssemblyChange(listener: () => void) {
      assemblyListeners.add(listener);
      return () => { assemblyListeners.delete(listener); };
    },
    drivers: () => Object.fromEntries(Object.entries(declared).map(
      ([id, one]) => [id, { ...one, unit: 'deg' }])),
    driver: (id: string) => values[id],
    setDriver(id: string, value: number) {
      if (Object.is(values[id], value)) return;
      values[id] = value;
      announce(id);
    },
    onDriverChange(listener: (id: string, value: number) => void) {
      driverListeners.add(listener);
      return () => { driverListeners.delete(listener); };
    },
    trigger: handleTrigger,
  };
  const element = document.createElement('div');
  document.body.append(element);
  const viewport = document.createElement('div');
  viewport.className = 'machinome-viewport';
  return {
    host: { contract: 1, element, viewport, viewer, refuse: vi.fn() },
    set(next) { bank = next; },
    setDrawing(next) { drawing = next; },
    setLayers(next) {
      layers = next;
      if (!next.some((one) => one.key === shownKey)) shownKey = null;
    },
    setExported(key) { exportedKey = key; },
    setKind(next) { kind = next; },
    notify() { for (const listener of [...listeners]) listener(); },
    notifyAssembly,
    listeners: () => listeners.size,
    assemblyListeners: () => assemblyListeners.size,
    driverListeners: () => driverListeners.size,
    frame(next) {
      Object.assign(values, next);
      for (const id of Object.keys(next)) announce(id);
    },
    declare(next) {
      declared = next;
      for (const id of Object.keys(values)) {
        if (!(id in next)) delete values[id];
      }
      for (const [id, one] of Object.entries(next)) {
        if (!(id in values)) values[id] = one.default;
      }
    },
    trigger,
    state,
    refusal,
    handleTrigger,
    plays,
    log,
    showRefusal,
    shown,
  };
}

async function settle(): Promise<void> {
  for (let i = 0; i < 40; i += 1) await Promise.resolve();
}

/** Settle, and let React's scheduler run: a state set outside an event is
 * rendered in a later task, not in a microtask. */
async function idle(): Promise<void> {
  await settle();
  for (let i = 0; i < 2; i += 1) {
    await new Promise((resolve) => { setTimeout(resolve, 0); });
  }
  await settle();
}

const disposers: Array<() => void> = [];
function show(App: () => JSX.Element | null, fake: FakeHost): () => void {
  const dispose = start(App, fake.host as never) as () => void;
  disposers.push(dispose);
  return dispose;
}

beforeEach(() => {
  document.body.replaceChildren();
});

afterEach(() => {
  disposers.splice(0).forEach((dispose) => dispose());
  document.body.replaceChildren();
  vi.restoreAllMocks();
});

describe('H1: useMachine re-renders on a notification, and only then changes', () => {
  it('H1: a notification gives a new frozen snapshot; a render for another reason gives the same one', async () => {
    const fake = fakeHost();
    const seen: Array<{ bank: Readonly<Record<string, number>>; drawing: boolean }> = [];
    let bump = (): void => undefined;
    function App() {
      const [count, setCount] = useState(0);
      bump = () => setCount((n) => n + 1);
      const machine = useMachine();
      seen.push(machine);
      return (
        <div>
          <Viewport />
          <span className="digit">{machine.bank['w0.digit']}</span>
          <span className="count">{count}</span>
          <span className="drawing">{String(machine.drawing)}</span>
        </div>
      );
    }
    const dispose = show(App, fake);
    await settle();
    expect(fake.listeners(), 'one subscription per host').toBe(1);
    const first = seen[seen.length - 1];
    expect(first.bank).toEqual({ 'w0.digit': 0, crank: 0 });
    expect(Object.isFrozen(first)).toBe(true);
    expect(Object.isFrozen(first.bank)).toBe(true);

    flushSync(() => bump());
    expect(fake.host.element.querySelector('.count')!.textContent).toBe('1');
    expect(seen[seen.length - 1], 'no notification, the same snapshot').toBe(first);

    fake.set({ 'w0.digit': 3, crank: 0 });
    fake.setDrawing(true);
    fake.notify();
    await settle();
    const second = seen[seen.length - 1];
    expect(second).not.toBe(first);
    expect(second).toEqual({ bank: { 'w0.digit': 3, crank: 0 }, drawing: true });
    expect(fake.host.element.querySelector('.digit')!.textContent).toBe('3');
    expect(fake.host.element.querySelector('.drawing')!.textContent).toBe('true');

    // A notification with nothing changed is still a new snapshot: it
    // says what was read may be stale, and the hook reads again.
    fake.notify();
    await settle();
    expect(seen[seen.length - 1]).not.toBe(second);
    expect(seen[seen.length - 1]).toEqual(second);

    dispose();
    disposers.splice(0);
    expect(fake.listeners(), 'unmounting unsubscribes').toBe(0);
    expect(fake.host.element.children).toHaveLength(0);
  });
});

describe('H2: a change between the first render and the subscription is not lost', () => {
  it('H2: the bank read at subscription replaces the one read at render', async () => {
    const fake = fakeHost();
    let reads = 0;
    fake.state.mockImplementation(() => {
      reads += 1;
      return reads === 1 ? { 'w0.digit': 0 } : { 'w0.digit': 7 };
    });
    function App() {
      const { bank } = useMachine();
      return <div><Viewport /><span className="digit">{bank['w0.digit']}</span></div>;
    }
    show(App, fake);
    await settle();
    expect(fake.host.element.querySelector('.digit')!.textContent).toBe('7');
  });
});

describe('H3: usePlay plays an instruction and rethrows its refusal', () => {
  it('H3: play(name) calls trigger(name), answering its request; a refusal is the machine\'s own error', async () => {
    const fake = fakeHost();
    let answered: unknown = null;
    let caught: unknown = null;
    function App() {
      const play = usePlay();
      return (
        <div>
          <Viewport />
          <button className="stroke" onClick={() => { answered = play('Stroke'); }}>Stroke</button>
          <button className="nope" onClick={() => {
            try { play('Nope'); } catch (error) { caught = error; }
          }}>Nope</button>
        </div>
      );
    }
    show(App, fake);
    fake.host.element.querySelector<HTMLButtonElement>('.stroke')!.click();
    expect(fake.trigger).toHaveBeenCalledWith('Stroke');
    expect(answered).toEqual({ input: 'crank', admitted: 360 });
    fake.host.element.querySelector<HTMLButtonElement>('.nope')!.click();
    expect(caught).toBe(fake.refusal);
    expect(fake.host.refuse).not.toHaveBeenCalled();
  });
});

describe('H4: <Viewport/> places the picture, and an app with none is refused', () => {
  it('H4: the viewport is adopted by the component\'s own element', () => {
    const fake = fakeHost();
    function App() {
      return <main><Viewport className="picture" style={{ height: '70%' }} /><nav>keys</nav></main>;
    }
    show(App, fake);
    const place = fake.host.viewport.parentElement;
    expect(place).not.toBeNull();
    expect(place!.className).toBe('picture');
    expect(place!.style.height).toBe('70%');
    expect(fake.host.element.contains(fake.host.viewport)).toBe(true);
    expect(fake.host.refuse).not.toHaveBeenCalled();
  });

  it('H4: an app that places no <Viewport/> refuses', () => {
    const fake = fakeHost();
    function App() {
      return <nav>keys</nav>;
    }
    show(App, fake);
    expect(fake.host.refuse).toHaveBeenCalledTimes(1);
    expect(fake.host.refuse).toHaveBeenCalledWith(
      'it places no <Viewport/>, so the model would not be seen');
  });
});

describe('H5: an app that fails as it renders is refused with its message', () => {
  it('H5: a render error refuses once, naming it', () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const fake = fakeHost();
    function App(): JSX.Element {
      throw new Error('no rotor in slot 3');
    }
    show(App, fake);
    expect(fake.host.refuse).toHaveBeenCalledTimes(1);
    expect(fake.host.refuse).toHaveBeenCalledWith(
      'it failed as it rendered: no rotor in slot 3');
  });
});

describe('H6: the machine hooks refuse a model that is not a clocked machine', () => {
  it('H6: useMachine on a handle with no machine refuses by name', () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const fake = fakeHost({ kind: 'posed' });
    function App() {
      useMachine();
      return <Viewport />;
    }
    show(App, fake);
    expect(fake.host.refuse).toHaveBeenCalledTimes(1);
    expect(fake.host.refuse).toHaveBeenCalledWith(
      "this model is not a clocked machine; useMachine() reads a clocked machine's bank");
  });

  it('H6: usePlay on a handle with no machine refuses by name', () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const fake = fakeHost({ kind: 'posed' });
    function App() {
      usePlay();
      return <Viewport />;
    }
    show(App, fake);
    expect(fake.host.refuse).toHaveBeenCalledTimes(1);
    expect(fake.host.refuse).toHaveBeenCalledWith(
      "this model is not a clocked machine; usePlay() plays a clocked machine's instructions");
  });

  it('H6: useViewer answers the handle on any model', () => {
    const fake = fakeHost({ kind: 'posed' });
    let viewer: unknown = null;
    function App() {
      viewer = useViewer();
      return <Viewport />;
    }
    show(App, fake);
    expect(viewer).toBe(fake.host.viewer);
    expect(fake.host.refuse).not.toHaveBeenCalled();
  });
});

describe('H7: useMachine answers no layers', () => {
  it('H7: on a document declaring two layers, the reading has no layers key', async () => {
    const fake = fakeHost();
    expect(fake.host.viewer.layers()).toHaveLength(2);
    const seen: object[] = [];
    function App() {
      seen.push(useMachine());
      return <Viewport />;
    }
    show(App, fake);
    await settle();
    expect('layers' in seen[seen.length - 1]).toBe(false);
    fake.notify();
    await settle();
    expect(Object.keys(seen[seen.length - 1]).sort()).toEqual(['bank', 'drawing']);
  });
});

// The new hooks are read through the module's namespace, so this file
// loads where the helper does not export them.
const hooks = helper as any;

const ELECTRICAL = 'Electrical path';

function layersApp(fake: FakeHost) {
  const seen: any[] = [];
  function App() {
    const reading = hooks.useLayers();
    seen.push(reading);
    return (
      <div>
        <Viewport />
        <span className="shown">{reading.shown === null ? 'whole' : reading.shown.label}</span>
        <span className="labels">{reading.layers.map((one: any) => one.label).join('|')}</span>
      </div>
    );
  }
  const dispose = show(App, fake);
  const text = (name: string) => fake.host.element.querySelector(`.${name}`)!.textContent;
  return { seen, last: () => seen[seen.length - 1], text, dispose };
}

describe('L: useLayers answers the layers and the shown one, on any model', () => {
  it('L1: the handle\'s list, and the shown layer as the list\'s own object', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = layersApp(fake);
    await settle();
    const viewer = fake.host.viewer;
    const first = app.last();
    expect(first.layers).toBe(viewer.layers());
    expect(first.shown).toBeNull();
    expect(Object.isFrozen(first)).toBe(true);
    expect(fake.host.refuse).not.toHaveBeenCalled();

    // The handle is handed a copy, as an app keeping `navigation().layer`
    // would hand it; the hook answers the list's own object.
    viewer.show({ key: 'electrical', label: ELECTRICAL });
    await settle();
    expect(app.text('shown')).toBe(ELECTRICAL);
    expect(app.last().shown).toBe(viewer.layers()[0]);
    expect(app.last().layers).toBe(first.layers);

    app.last().show(null);
    await settle();
    expect(app.text('shown')).toBe('whole');
    expect(app.last().shown).toBeNull();
  });

  it('L2: a notification that moves neither the list nor the shown layer gives the same reading and no render', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = layersApp(fake);
    await settle();
    fake.host.viewer.show(fake.host.viewer.layers()[1]);
    await settle();
    const before = app.last();
    expect(before.shown).toBe(fake.host.viewer.layers()[1]);
    const renders = app.seen.length;
    // A path hidden in the navigator: the handle notifies, nothing here moves.
    fake.notifyAssembly();
    await settle();
    expect(app.last()).toBe(before);
    expect(app.seen.length).toBe(renders);
  });

  it('L3: a republish relabelling the shown layer answers the new object; one dropping it answers null', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = layersApp(fake);
    await settle();
    fake.host.viewer.show(fake.host.viewer.layers()[0]);
    await settle();
    const relabelled = Object.freeze([
      Object.freeze({ key: 'electrical', label: 'Wiring' }),
      Object.freeze({ key: 'mechanical', label: 'Rotor stepping' }),
    ]);
    fake.setLayers(relabelled);
    fake.notifyAssembly();
    await settle();
    expect(app.last().layers).toBe(relabelled);
    expect(app.last().shown).toBe(relabelled[0]);
    expect(app.text('shown')).toBe('Wiring');

    const dropped = Object.freeze([relabelled[1]]);
    fake.setLayers(dropped);
    fake.notifyAssembly();
    await settle();
    expect(app.last().layers).toBe(dropped);
    expect(app.last().shown).toBeNull();
    expect(app.text('labels')).toBe('Rotor stepping');
  });

  it('L4: the hook\'s show is the handle\'s, refusals included, its identity stable', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = layersApp(fake);
    await settle();
    const first = app.last();
    const layer = first.layers[1];
    first.show(layer);
    expect(fake.shown).toHaveBeenCalledTimes(1);
    expect(fake.shown.mock.calls[0][0]).toBe(layer);
    await settle();
    expect(app.last()).not.toBe(first);
    expect(app.last().show).toBe(first.show);
    let caught: unknown = null;
    try { app.last().show('electrical'); } catch (error) { caught = error; }
    expect(caught).toBe(fake.showRefusal);
  });

  it('L5: a change between the first render and the subscription is not lost', async () => {
    const fake = fakeHost({ kind: 'posed' });
    let reads = 0;
    fake.host.viewer.navigation = () => {
      reads += 1;
      return { root: null, hidden: [],
               layer: reads === 1 ? null : { key: 'electrical', label: ELECTRICAL } };
    };
    const app = layersApp(fake);
    await settle();
    expect(app.text('shown')).toBe(ELECTRICAL);
    expect(app.last().shown).toBe(fake.host.viewer.layers()[0]);
  });

  it('L6: on a clocked and on a running model the hook answers, refusing nothing', async () => {
    for (const kind of ['clocked', 'running'] as const) {
      const fake = fakeHost({ kind });
      const app = layersApp(fake);
      await settle();
      expect(fake.host.refuse).not.toHaveBeenCalled();
      expect(app.last().layers).toBe(fake.host.viewer.layers());
      expect(app.last().shown).toBeNull();
    }
  });

  it('L7: unmounting unsubscribes', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = layersApp(fake);
    await settle();
    expect(fake.assemblyListeners()).toBe(1);
    app.dispose();
    disposers.splice(0);
    expect(fake.assemblyListeners()).toBe(0);
  });

  // OpenSpec `export-one-layer` (viewer), design Decision 7, L8.
  it('L8: exported is the list\'s own object on a one-layer document and null on a whole one', async () => {
    const whole = fakeHost({ kind: 'posed' });
    const wholeApp = layersApp(whole);
    await settle();
    expect(wholeApp.last().exported).toBeNull();
    wholeApp.dispose();
    disposers.splice(0);

    const fake = fakeHost({ kind: 'posed' });
    fake.setExported('mechanical');
    const app = layersApp(fake);
    await settle();
    const first = app.last();
    expect(first.exported).toBe(fake.host.viewer.layers()[1]);
    expect(first.exported).toBe(fake.host.viewer.exported());
    expect(Object.isFrozen(first)).toBe(true);
    expect(fake.host.refuse).not.toHaveBeenCalled();

    // A focus or a hidden path notifies, and moves nothing here.
    const renders = app.seen.length;
    fake.notifyAssembly();
    await settle();
    expect(app.last()).toBe(first);
    expect(app.seen.length).toBe(renders);

    // The shown layer moves; the exported one stays the same object.
    fake.host.viewer.show(fake.host.viewer.layers()[0]);
    await settle();
    expect(app.last()).not.toBe(first);
    expect(app.last().exported).toBe(first.exported);

    // A republish changing only the exported layer gives a new reading.
    const before = app.last();
    fake.setExported('electrical');
    fake.notifyAssembly();
    await settle();
    expect(app.last()).not.toBe(before);
    expect(app.last().exported).toBe(fake.host.viewer.layers()[0]);
    expect(app.text('shown')).toBe(ELECTRICAL);

    // A republish to a whole document answers null.
    fake.setExported(null);
    fake.notifyAssembly();
    await settle();
    expect(app.last().exported).toBeNull();

    // A republish relabelling the exported layer answers the new object.
    fake.setExported('mechanical');
    fake.notifyAssembly();
    await settle();
    const relabelled = Object.freeze([
      Object.freeze({ key: 'electrical', label: ELECTRICAL }),
      Object.freeze({ key: 'mechanical', label: 'Rotors' }),
    ]);
    fake.setLayers(relabelled);
    fake.notifyAssembly();
    await settle();
    expect(app.last().exported).toBe(relabelled[1]);
  });
});

function poseApp(fake: FakeHost) {
  const seen: any[] = [];
  function App() {
    const pose = hooks.usePose();
    const viewer = useViewer();
    seen.push(pose);
    return (
      <div>
        <Viewport />
        <button className="raise" onClick={() => viewer.setDriver('shoulder', 120)}>Raise</button>
        <span className="shoulder">{pose.shoulder}</span>
      </div>
    );
  }
  const dispose = show(App, fake);
  return {
    seen, dispose,
    last: () => seen[seen.length - 1],
    shoulder: () => fake.host.element.querySelector('.shoulder')!.textContent,
  };
}

describe('P: usePose answers a posed model\'s driver values', () => {
  it('P1: every declared driver\'s value, frozen; a driver change re-renders; an assembly notice changing nothing keeps the reading', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = poseApp(fake);
    await settle();
    const first = app.last();
    expect(first).toEqual({ shoulder: 0, elbow: 0, wrist: 0 });
    expect(Object.isFrozen(first)).toBe(true);
    expect(fake.host.refuse).not.toHaveBeenCalled();

    fake.host.viewer.setDriver('shoulder', 30);
    await settle();
    expect(app.shoulder()).toBe('30');
    const second = app.last();
    expect(second).toEqual({ shoulder: 30, elbow: 0, wrist: 0 });

    const renders = app.seen.length;
    fake.notifyAssembly();
    await settle();
    expect(app.last()).toBe(second);
    expect(app.seen.length).toBe(renders);

    app.dispose();
    disposers.splice(0);
    expect(fake.driverListeners()).toBe(0);
    expect(fake.assemblyListeners()).toBe(0);
  });

  it('P2: a played frame moving three drivers, from outside a React event, gives one render', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = poseApp(fake);
    await settle();
    const renders = app.seen.length;
    fake.frame({ shoulder: 10, elbow: 20, wrist: 30 });
    await settle();
    expect(app.seen.length).toBe(renders + 1);
    expect(app.last()).toEqual({ shoulder: 10, elbow: 20, wrist: 30 });
  });

  it('P3: the app\'s own setDriver in a click is in the next render, unclamped, with no read by the app', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = poseApp(fake);
    await settle();
    // 120 lies outside the declared range [-90, 90]: the hook limits nothing.
    fake.host.element.querySelector<HTMLButtonElement>('.raise')!.click();
    await settle();
    expect(app.shoulder()).toBe('120');
    expect(app.last().shoulder).toBe(120);
  });

  it('P4: a republish adding a driver, followed by an assembly notice only, answers its default', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = poseApp(fake);
    await settle();
    fake.declare({
      shoulder: { default: 0, range: [-90, 90] },
      elbow: { default: 0, range: [-90, 90] },
      wrist: { default: 0, range: [-90, 90] },
      gripper: { default: 5, range: null },
    });
    fake.notifyAssembly();
    await settle();
    expect(app.last()).toEqual({ shoulder: 0, elbow: 0, wrist: 0, gripper: 5 });
  });

  it('P7: a republish removing a driver, followed by an assembly notice only, answers without it', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = poseApp(fake);
    await settle();
    fake.host.viewer.setDriver('shoulder', 30);
    await settle();
    fake.declare({
      shoulder: { default: 0, range: [-90, 90] },
      elbow: { default: 0, range: [-90, 90] },
    });
    fake.notifyAssembly();
    await settle();
    expect(app.last()).toEqual({ shoulder: 30, elbow: 0 });
    expect('wrist' in app.last()).toBe(false);
  });

  it('P5: a change between the first render and the subscription is not lost', async () => {
    const fake = fakeHost({ kind: 'posed' });
    let reads = 0;
    fake.host.viewer.driver = (id: string) => {
      if (id !== 'shoulder') return 0;
      reads += 1;
      return reads === 1 ? 0 : 7;
    };
    const app = poseApp(fake);
    await settle();
    expect(app.shoulder()).toBe('7');
  });

  it('P6: on a clocked and on a running model the app is refused by name', () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    for (const kind of ['clocked', 'running'] as const) {
      const fake = fakeHost({ kind });
      poseApp(fake);
      expect(fake.host.refuse).toHaveBeenCalledTimes(1);
      expect(fake.host.refuse).toHaveBeenCalledWith(
        "this model is not posed; usePose() reads a posed model's drivers");
    }
  });
});

function playerApp(fake: FakeHost) {
  const app = { player: null as any };
  function App() {
    app.player = hooks.usePlayer();
    return (
      <div>
        <Viewport />
        <span className="playing">{app.player.playing ?? 'none'}</span>
      </div>
    );
  }
  const dispose = show(App, fake);
  return {
    app, dispose,
    playing: () => fake.host.element.querySelector('.playing')!.textContent,
    /** Play through the hook, keeping what the play's promise answers. */
    play(name: string) {
      const answer = { value: 'pending' as string };
      app.player.play(name).then((value: string) => { answer.value = value; });
      return answer;
    },
  };
}

describe('Q: usePlayer plays a posed model\'s instructions', () => {
  // The player's state is set outside any event (a play's end, a call from
  // the test): every wait here lets React's scheduler run.
  const settle = idle;
  it('Q1: play calls trigger, playing names it until it ends, and the answer is ended', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = playerApp(fake);
    await settle();
    expect(app.playing()).toBe('none');
    const reach = app.play('Reach');
    await settle();
    expect(fake.handleTrigger).toHaveBeenCalledWith('Reach');
    expect(app.playing()).toBe('Reach');
    expect(app.app.player.playing).toBe('Reach');
    expect(reach.value).toBe('pending');
    fake.plays[0].land();
    await settle();
    expect(app.playing()).toBe('none');
    expect(reach.value).toBe('ended');
    expect(fake.plays[0].cancel).not.toHaveBeenCalled();
  });

  it('Q2: stop cancels the play, playing is null, and the answer is stopped', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    app.app.player.stop();
    await settle();
    expect(fake.plays[0].cancel).toHaveBeenCalledTimes(1);
    expect(app.playing()).toBe('none');
    expect(reach.value).toBe('stopped');
  });

  it('Q3: a second play starts before the first is cancelled, which answers stopped and leaves the second playing', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    const stand = app.play('Stand');
    await settle();
    expect(fake.log).toEqual(['trigger:Reach', 'trigger:Stand', 'cancel:Reach']);
    // Reach's `done` resolved through its cancel; Stand plays on.
    expect(reach.value).toBe('stopped');
    expect(app.playing()).toBe('Stand');
    expect(stand.value).toBe('pending');
    fake.plays[1].land();
    await settle();
    expect(stand.value).toBe('ended');
    expect(app.playing()).toBe('none');
  });

  it('Q4: a refused instruction throws the handle\'s own error and changes nothing', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    let caught: unknown = null;
    try { app.app.player.play('Nope'); } catch (error) { caught = error; }
    const thrown = fake.handleTrigger.mock.results[fake.handleTrigger.mock.results.length - 1];
    expect(thrown.type).toBe('throw');
    expect(caught).toBe(thrown.value);
    expect(String((caught as Error).message)).toContain("no instruction 'Nope'");
    await settle();
    expect(fake.plays[0].cancel).not.toHaveBeenCalled();
    expect(app.playing()).toBe('Reach');
    expect(reach.value).toBe('pending');
  });

  it('Q5: unmounting cancels the play, which answers stopped, and sets no state after', async () => {
    const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const fake = fakeHost({ kind: 'posed' });
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    app.dispose();
    disposers.splice(0);
    await settle();
    expect(fake.plays[0].cancel).toHaveBeenCalledTimes(1);
    expect(reach.value).toBe('stopped');
    expect(errors).not.toHaveBeenCalled();
  });

  it('Q8: a play asked after unmounting starts nothing and answers stopped', async () => {
    const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const fake = fakeHost({ kind: 'posed' });
    const app = playerApp(fake);
    await settle();
    const player = app.app.player;
    app.dispose();
    disposers.splice(0);
    await settle();
    const answer = { value: 'pending' as string };
    player.play('Reach').then((value: string) => { answer.value = value; });
    player.stop();
    await settle();
    expect(fake.handleTrigger).not.toHaveBeenCalled();
    expect(answer.value).toBe('stopped');
    expect(errors).not.toHaveBeenCalled();
  });

  it('Q6: on a clocked and on a running model the app is refused by name; a model turned clocked refuses the play', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const sentence = "this model is not posed; usePlayer() plays a posed model's instructions";
    for (const kind of ['clocked', 'running'] as const) {
      const fake = fakeHost({ kind });
      playerApp(fake);
      expect(fake.host.refuse).toHaveBeenCalledTimes(1);
      expect(fake.host.refuse).toHaveBeenCalledWith(sentence);
    }
    const fake = fakeHost({ kind: 'posed' });
    const app = playerApp(fake);
    await settle();
    expect(fake.host.refuse).not.toHaveBeenCalled();
    fake.setKind('clocked');
    expect(() => app.app.player.play('Reach')).toThrow(sentence);
    expect(fake.handleTrigger).not.toHaveBeenCalled();
  });

  it('Q7: a play started on the handle is not reported, and a play it takes over answers ended', async () => {
    const fake = fakeHost({ kind: 'posed' });
    const app = playerApp(fake);
    await settle();
    fake.host.viewer.trigger('Wave');
    await settle();
    expect(app.playing()).toBe('none');

    const reach = app.play('Reach');
    await settle();
    expect(app.playing()).toBe('Reach');
    // Wave moves every driver Reach moves: the handle resolves Reach's done.
    fake.host.viewer.trigger('Wave');
    await settle();
    expect(reach.value).toBe('ended');
    expect(app.playing()).toBe('none');
    expect(fake.plays[1].cancel).not.toHaveBeenCalled();
  });
});
