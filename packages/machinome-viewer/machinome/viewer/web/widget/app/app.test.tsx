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
// `give-an-app-hooks-for-any-model`, design Decision 9, L and Q;
// `unify-the-simulation-model`, the model-app delta): real React and React
// DOM, rendered by the helper's own `start` into a FAKE host whose handle is
// written by hand -- one machine on every document, its `state()` and its
// `signal()` answering a promise the test settles, the layers and
// `navigation()` -- so what is proved is the helper's reading of the
// contract, not the viewer's.

import { useState } from 'react';
import { flushSync } from 'react-dom';
import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import * as helper from './index';
import { Viewport, useMachine, usePlace, useViewer } from './index';
import { start } from './start';

interface FakeLayer { readonly key: string; readonly label: string }

interface Entry { input: string; status: string; admitted: number }

/** One signal the fake machine was sent: its promise and what settles it,
 * as the viewer's handle answers a signal. */
interface FakeSignal {
  name: string;
  inputs: readonly string[];
  answer: Promise<Entry[]>;
  /** Settle the promise, every entry with `status`. */
  settle(status: string): void;
  ended: boolean;
}

interface FakeHost {
  host: {
    contract: 1;
    element: HTMLElement;
    viewport: HTMLElement;
    viewer: any;
    refuse: ReturnType<typeof vi.fn>;
    end: ReturnType<typeof vi.fn>;
    follow(listener: () => void): () => void;
  };
  /** Stand each part elsewhere, telling nobody. */
  stand(places: Record<string, number>): void;
  /** What the viewer tells the app it hosts after a frame in which a part
   * can have moved. */
  moved(): void;
  followers(): number;
  /** Replace the bank the fake machine answers, without notifying. */
  set(bank: Record<string, number>): void;
  /** Replace the declared layers, as a republish does: a shown layer the
   * list no longer declares is reset to the whole machine. No notice. */
  setLayers(layers: readonly FakeLayer[]): void;
  /** Name the layer the document holds (its top-level `layer`), or null
   * for a whole one. No notice. */
  setExported(key: string | null): void;
  notify(): void;
  notifyAssembly(): void;
  listeners(): number;
  assemblyListeners(): number;
  state: ReturnType<typeof vi.fn>;
  /** The machine's `signal`. */
  signal: ReturnType<typeof vi.fn>;
  signals: FakeSignal[];
  /** What the machine was sent and ended, in order: `signal:<name>`,
   * `end:<name>`. */
  log: string[];
  showRefusal: Error;
  shown: ReturnType<typeof vi.fn>;
}

/** The instructions the fake declares, by the inputs each moves. */
const INSTRUCTIONS: Record<string, readonly string[]> = {
  Reach: ['shoulder', 'elbow'],
  Stand: ['wrist'],
  Wave: ['shoulder', 'elbow'],
};

function fakeHost(): FakeHost {
  const listeners = new Set<() => void>();
  const assemblyListeners = new Set<() => void>();
  // A machine that declares no state: its bank is its drivers and the clock.
  let bank: Record<string, number> = {
    shoulder: 0, elbow: 0, wrist: 0, time: 0,
  };
  const state = vi.fn(() => ({ ...bank }));
  const signals: FakeSignal[] = [];
  const log: string[] = [];
  const signal = vi.fn((name: string, words?: object) => {
    const inputs = INSTRUCTIONS[name] ?? (name in bank ? [name] : undefined);
    if (inputs === undefined || (name in INSTRUCTIONS && words !== undefined)) {
      throw new Error(`there is no input or instruction '${name}'; the inputs `
                      + 'are elbow, shoulder, wrist and the instructions Reach, '
                      + 'Stand, Wave');
    }
    log.push(`signal:${name}`);
    // A signal on an input replaces the one on its way: a signal whose
    // every input this one carries is answered, `cancelled`, as the
    // handle answers it.
    for (const earlier of signals) {
      if (!earlier.ended && earlier.inputs.every((one) => inputs.includes(one))) {
        earlier.settle('cancelled');
      }
    }
    let resolve: (entries: Entry[]) => void = () => undefined;
    const answer = new Promise<Entry[]>((done) => { resolve = done; });
    const sent: FakeSignal = {
      name, inputs, answer, ended: false,
      settle(status: string) {
        if (sent.ended) return;
        sent.ended = true;
        resolve(inputs.map((input) => ({ input, status, admitted: 0 })));
      },
    };
    signals.push(sent);
    return answer;
  });
  let places: Record<string, number> = { 'arm.turn': 0, 'wheel.turn': 0 };
  const place = (name: string): number => {
    if (!(name in places)) {
      throw new Error(`machine().place('${name}'): this machine has no joint `
                      + `'${name}'; near it: 'arm.turn'.`);
    }
    return places[name];
  };
  const followers = new Set<() => void>();
  const machine = { state, signal, place };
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
  const viewer = {
    onMachineChange(listener: () => void) {
      listeners.add(listener);
      return () => { listeners.delete(listener); };
    },
    machine: () => machine,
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
    instructions: () => Object.fromEntries(Object.entries(INSTRUCTIONS).map(
      ([name, inputs]) => [name, { by: Object.fromEntries(
        inputs.map((input) => [input, 10])), duration: 1 }])),
  };
  // The viewer's end of a signal where it stands: what the signal's call
  // still carries is ended `cancelled`, its promise answered.
  const end = vi.fn((answer: Promise<Entry[]>) => {
    const sent = signals.find((one) => one.answer === answer);
    if (sent === undefined || sent.ended) return;
    log.push(`end:${sent.name}`);
    sent.settle('cancelled');
  });
  const element = document.createElement('div');
  document.body.append(element);
  const viewport = document.createElement('div');
  viewport.className = 'machinome-viewport';
  return {
    host: {
      contract: 1, element, viewport, viewer, refuse: vi.fn(), end,
      follow(listener) {
        followers.add(listener);
        return () => { followers.delete(listener); };
      },
    },
    stand(next) { places = { ...places, ...next }; },
    moved() { for (const listener of [...followers]) listener(); },
    followers: () => followers.size,
    set(next) { bank = next; },
    setLayers(next) {
      layers = next;
      if (!next.some((one) => one.key === shownKey)) shownKey = null;
    },
    setExported(key) { exportedKey = key; },
    notify() { for (const listener of [...listeners]) listener(); },
    notifyAssembly,
    listeners: () => listeners.size,
    assemblyListeners: () => assemblyListeners.size,
    state,
    signal,
    signals,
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
  it('H1: a notification gives a new frozen reading of the bank; a render for another reason gives the same one', async () => {
    const fake = fakeHost();
    const seen: Array<{ bank: Readonly<Record<string, number>> }> = [];
    let bump = (): void => undefined;
    function App() {
      const [count, setCount] = useState(0);
      bump = () => setCount((n) => n + 1);
      const machine = useMachine();
      seen.push(machine);
      return (
        <div>
          <Viewport />
          <span className="shoulder">{machine.bank.shoulder}</span>
          <span className="count">{count}</span>
        </div>
      );
    }
    const dispose = show(App, fake);
    await settle();
    expect(fake.listeners(), 'one subscription per host').toBe(1);
    const first = seen[seen.length - 1];
    expect(first.bank).toEqual({ shoulder: 0, elbow: 0, wrist: 0, time: 0 });
    expect(Object.isFrozen(first)).toBe(true);
    expect(Object.isFrozen(first.bank)).toBe(true);

    flushSync(() => bump());
    expect(fake.host.element.querySelector('.count')!.textContent).toBe('1');
    expect(seen[seen.length - 1], 'no notification, the same reading').toBe(first);

    // Time alone moves, and nothing is told of it: the same reading.
    fake.set({ shoulder: 0, elbow: 0, wrist: 0, time: 2.5 });
    flushSync(() => bump());
    expect(seen[seen.length - 1]).toBe(first);

    fake.set({ shoulder: 30, elbow: 0, wrist: 0, time: 3 });
    const renders = seen.length;
    fake.notify();
    await settle();
    expect(seen.length, 'one render for one notification').toBe(renders + 1);
    const second = seen[seen.length - 1];
    expect(second).not.toBe(first);
    expect(second).toEqual({ bank: { shoulder: 30, elbow: 0, wrist: 0, time: 3 } });
    expect(fake.host.element.querySelector('.shoulder')!.textContent).toBe('30');

    // A notification with nothing changed is still a new reading: it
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

describe('H8: usePlace reads where a part stands, and renders when it moves', () => {
  /** An app reading one part, counting its renders. */
  function reading(name: string): { App: () => JSX.Element; seen: number[] } {
    const seen: number[] = [];
    return {
      seen,
      App() {
        const at = usePlace(name);
        seen.push(at);
        return <div><Viewport /><output>{at}</output></div>;
      },
    };
  }

  it('H8: a frame that moves the part renders once, one that moves another does not', async () => {
    const fake = fakeHost();
    fake.stand({ 'arm.turn': 10 });
    const { App, seen } = reading('arm.turn');
    const dispose = show(App, fake);
    await settle();
    expect(seen).toEqual([10]);
    fake.stand({ 'arm.turn': 12.5 });
    fake.moved();
    await settle();
    expect(seen).toEqual([10, 12.5]);
    expect(fake.host.element.querySelector('output')!.textContent).toBe('12.5');
    fake.stand({ 'wheel.turn': 90 });
    fake.moved();
    fake.notify();
    await settle();
    expect(seen, 'the arm stood still').toEqual([10, 12.5]);
    dispose();
    disposers.splice(0);
    expect(fake.followers(), 'unmounting unsubscribes').toBe(0);
  });

  it('H8: a part moved between the first render and the subscription is not lost', async () => {
    const fake = fakeHost();
    const { App, seen } = reading('arm.turn');
    function Late() {
      const shown = App();
      if (seen.length === 1) fake.stand({ 'arm.turn': 3 });
      return shown;
    }
    show(Late, fake);
    await settle();
    expect(seen[seen.length - 1]).toBe(3);
  });

  it('H8: another name reads the other part', async () => {
    const fake = fakeHost();
    fake.stand({ 'arm.turn': 1, 'wheel.turn': 2 });
    let choose = (_name: string): void => undefined;
    function App() {
      const [name, setName] = useState('arm.turn');
      choose = setName;
      return <div><Viewport /><output>{usePlace(name)}</output></div>;
    }
    show(App, fake);
    flushSync(() => choose('wheel.turn'));
    expect(fake.host.element.querySelector('output')!.textContent).toBe('2');
  });

  it('H8: a name that is no joint refuses the app, naming the ones near it', () => {
    const fake = fakeHost();
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    show(reading('arm').App, fake);
    expect(fake.host.refuse).toHaveBeenCalledTimes(1);
    expect(fake.host.refuse.mock.calls[0][0]).toContain(
      "this machine has no joint 'arm'; near it: 'arm.turn'");
  });

  it('H8: with useMachine beside it, a frame that moves both renders once', async () => {
    const fake = fakeHost();
    let renders = 0;
    function App() {
      const at = usePlace('arm.turn');
      const { bank } = useMachine();
      renders += 1;
      return <div><Viewport /><output>{at + bank.shoulder}</output></div>;
    }
    show(App, fake);
    await settle();
    const before = renders;
    fake.stand({ 'arm.turn': 5 });
    fake.set({ shoulder: 1, elbow: 0, wrist: 0, time: 1 });
    fake.notify();
    fake.moved();
    await settle();
    expect(renders).toBe(before + 1);
    expect(fake.host.element.querySelector('output')!.textContent).toBe('6');
  });
});

describe('H2: a change between the first render and the subscription is not lost', () => {
  it('H2: the bank read at subscription replaces the one read at render', async () => {
    const fake = fakeHost();
    let reads = 0;
    fake.state.mockImplementation(() => {
      reads += 1;
      return reads === 1 ? { wrist: 0 } : { wrist: 7 };
    });
    function App() {
      const { bank } = useMachine();
      return <div><Viewport /><span className="wrist">{bank.wrist}</span></div>;
    }
    show(App, fake);
    await settle();
    expect(fake.host.element.querySelector('.wrist')!.textContent).toBe('7');
  });
});

describe('H3: usePose and usePlay are refused in the app\'s place, naming what to write', () => {
  it('H3: an app calling usePose() is refused naming useMachine()', () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const fake = fakeHost();
    function App() {
      (helper as any).usePose();
      return <Viewport />;
    }
    show(App, fake);
    expect(fake.host.refuse).toHaveBeenCalledTimes(1);
    const reason = String(fake.host.refuse.mock.calls[0][0]);
    expect(reason).toMatch(/usePose\(\)/);
    expect(reason).toMatch(/useMachine\(\)/);
  });

  it('H3: an app calling usePlay() is refused naming usePlayer()', () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const fake = fakeHost();
    function App() {
      (helper as any).usePlay();
      return <Viewport />;
    }
    show(App, fake);
    expect(fake.host.refuse).toHaveBeenCalledTimes(1);
    const reason = String(fake.host.refuse.mock.calls[0][0]);
    expect(reason).toMatch(/usePlay\(\)/);
    expect(reason).toMatch(/usePlayer\(\)/);
    expect(fake.signal).not.toHaveBeenCalled();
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

describe('H6: every hook on a machine that declares no state', () => {
  it('H6: useViewer, useLayers, useMachine and usePlayer refuse nothing', async () => {
    const fake = fakeHost();
    let viewer: unknown = null;
    let reading: { bank: Readonly<Record<string, number>> } | null = null;
    function App() {
      viewer = useViewer();
      (helper as any).useLayers();
      reading = useMachine();
      (helper as any).usePlayer();
      return <Viewport />;
    }
    show(App, fake);
    await settle();
    expect(viewer).toBe(fake.host.viewer);
    expect(reading!.bank).toEqual({ shoulder: 0, elbow: 0, wrist: 0, time: 0 });
    expect(fake.host.refuse).not.toHaveBeenCalled();
  });
});

describe('H7: useMachine answers the bank alone', () => {
  it('H7: on a document declaring two layers, the reading holds the bank and nothing else', async () => {
    const fake = fakeHost();
    expect(fake.host.viewer.layers()).toHaveLength(2);
    const seen: object[] = [];
    function App() {
      seen.push(useMachine());
      return <Viewport />;
    }
    show(App, fake);
    await settle();
    expect(Object.keys(seen[seen.length - 1])).toEqual(['bank']);
    fake.notify();
    await settle();
    expect(Object.keys(seen[seen.length - 1])).toEqual(['bank']);
  });
});

// The hooks read through the module's namespace, so this file loads where
// the helper does not export one of them.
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
    const fake = fakeHost();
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
    const fake = fakeHost();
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
    const fake = fakeHost();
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
    const fake = fakeHost();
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
    const fake = fakeHost();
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

  it('L6: on a machine that declares no state the hook answers, refusing nothing', async () => {
    const fake = fakeHost();
    const app = layersApp(fake);
    await settle();
    expect(fake.host.refuse).not.toHaveBeenCalled();
    expect(app.last().layers).toBe(fake.host.viewer.layers());
    expect(app.last().shown).toBeNull();
    // A change of the bank alone tells the hook nothing.
    const renders = app.seen.length;
    fake.notify();
    await settle();
    expect(app.seen.length).toBe(renders);
  });

  it('L7: unmounting unsubscribes', async () => {
    const fake = fakeHost();
    const app = layersApp(fake);
    await settle();
    expect(fake.assemblyListeners()).toBe(1);
    app.dispose();
    disposers.splice(0);
    expect(fake.assemblyListeners()).toBe(0);
  });

  // OpenSpec `export-one-layer` (viewer), design Decision 7, L8.
  it('L8: exported is the list\'s own object on a one-layer document and null on a whole one', async () => {
    const whole = fakeHost();
    const wholeApp = layersApp(whole);
    await settle();
    expect(wholeApp.last().exported).toBeNull();
    wholeApp.dispose();
    disposers.splice(0);

    const fake = fakeHost();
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

describe('Q: usePlayer plays the machine\'s instructions as named signals', () => {
  // The player's state is set outside any event (a play's end, a call from
  // the test): every wait here lets React's scheduler run.
  const settle = idle;
  it('Q1: play sends the named signal, playing names it until it ends, and the answer is ended', async () => {
    const fake = fakeHost();
    const app = playerApp(fake);
    await settle();
    expect(app.playing()).toBe('none');
    const reach = app.play('Reach');
    await settle();
    expect(fake.signal).toHaveBeenCalledTimes(1);
    expect(fake.signal.mock.calls[0]).toEqual(['Reach']);
    expect(app.playing()).toBe('Reach');
    expect(app.app.player.playing).toBe('Reach');
    expect(reach.value).toBe('pending');
    fake.signals[0].settle('completed');
    await settle();
    expect(app.playing()).toBe('none');
    expect(reach.value).toBe('ended');
    expect(fake.host.end).not.toHaveBeenCalled();
  });

  it('Q1: a play halted by a stop also answers ended', async () => {
    const fake = fakeHost();
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    fake.signals[0].settle('blocked');
    await settle();
    expect(reach.value).toBe('ended');
    expect(app.playing()).toBe('none');
  });

  it('Q2: stop ends the play\'s signals where they stand, playing is null, and the answer is stopped', async () => {
    const fake = fakeHost();
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    app.app.player.stop();
    await settle();
    expect(fake.host.end).toHaveBeenCalledTimes(1);
    expect(fake.host.end.mock.calls[0][0]).toBe(fake.signals[0].answer);
    expect(app.playing()).toBe('none');
    expect(reach.value).toBe('stopped');
  });

  it('Q3: a second play is sent before the first is ended, which answers stopped and leaves the second playing', async () => {
    const fake = fakeHost();
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    const stand = app.play('Stand');
    await settle();
    // Stand carries the wrist alone: Reach's signals are ended by the player.
    expect(fake.log).toEqual(['signal:Reach', 'signal:Stand', 'end:Reach']);
    expect(reach.value).toBe('stopped');
    expect(app.playing()).toBe('Stand');
    expect(stand.value).toBe('pending');
    fake.signals[1].settle('completed');
    await settle();
    expect(stand.value).toBe('ended');
    expect(app.playing()).toBe('none');
  });

  it('Q3: a second play replacing every signal of the first answers the first stopped', async () => {
    const fake = fakeHost();
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    const wave = app.play('Wave');
    await settle();
    expect(reach.value).toBe('stopped');
    expect(app.playing()).toBe('Wave');
    expect(wave.value).toBe('pending');
  });

  it('Q4: a refused instruction throws the handle\'s own error and changes nothing', async () => {
    const fake = fakeHost();
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    let caught: unknown = null;
    try { app.app.player.play('Nope'); } catch (error) { caught = error; }
    const thrown = fake.signal.mock.results[fake.signal.mock.results.length - 1];
    expect(thrown.type).toBe('throw');
    expect(caught).toBe(thrown.value);
    expect(String((caught as Error).message)).toContain("'Nope'");
    await settle();
    expect(fake.host.end).not.toHaveBeenCalled();
    expect(app.playing()).toBe('Reach');
    expect(reach.value).toBe('pending');
  });

  it('Q5: unmounting ends the play, which answers stopped, and sets no state after', async () => {
    const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const fake = fakeHost();
    const app = playerApp(fake);
    await settle();
    const reach = app.play('Reach');
    await settle();
    app.dispose();
    disposers.splice(0);
    await settle();
    expect(fake.host.end).toHaveBeenCalledTimes(1);
    expect(reach.value).toBe('stopped');
    expect(errors).not.toHaveBeenCalled();
  });

  it('Q8: a play asked after unmounting sends nothing and answers stopped', async () => {
    const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    const fake = fakeHost();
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
    expect(fake.signal).not.toHaveBeenCalled();
    expect(answer.value).toBe('stopped');
    expect(errors).not.toHaveBeenCalled();
  });

  it('Q7: a signal sent on the handle is not reported, and a play it takes over answers ended', async () => {
    const fake = fakeHost();
    const app = playerApp(fake);
    await settle();
    void fake.host.viewer.machine().signal('Wave');
    await settle();
    expect(app.playing()).toBe('none');

    const reach = app.play('Reach');
    await settle();
    expect(app.playing()).toBe('Reach');
    // Wave carries every input Reach carries: the handle answers Reach.
    void fake.host.viewer.machine().signal('Wave');
    await settle();
    expect(reach.value).toBe('ended');
    expect(app.playing()).toBe('none');
    expect(fake.host.end).not.toHaveBeenCalled();
  });
});
