/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Where a part stands, read by the name the model gives it (OpenSpec
// `unify-the-simulation-model`, "A page reads where a part stands"): the
// REAL `mount()` in jsdom over the framework's corpus, three.js's renderer
// replaced and its loop driven here frame by frame. `machine().place(name)`
// answers the place in the bank that stands; the app the viewer hosts is
// told, through its host's `follow`, of every frame or operation in which a
// part can have moved, a motor's alone included, and of none in which the
// machine stood still. The corpus replay beside this one holds every place
// to the number the framework's own simulation gives.

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import { bindingTable } from './bindings';
import { readPlaces } from './places';
import type { Manifest } from './types';
import { mount } from './viewer';
import type { ViewerHandle } from './viewer';

const bench = vi.hoisted(() => ({
  now: 0,
  loop: undefined as ((timestamp: number) => void) | null | undefined,
  documents: new Map<string, string>(),
  hosts: [] as Array<{ follow: (listener: () => void) => () => void }>,
}));

vi.mock('three', async (importOriginal) => {
  const actual = await importOriginal<typeof import('three')>();
  class StillRenderer {
    readonly domElement = document.createElement('canvas');
    render(): void { /* nothing is drawn here */ }
    setSize(): void { /* no size */ }
    setAnimationLoop(callback: ((timestamp: number) => void) | null): void {
      bench.loop = callback;
    }
    setPixelRatio(): void { /* one pixel a pixel */ }
    getPixelRatio(): number { return 1; }
    setOpaqueSort(): void { /* no order */ }
    dispose(): void { /* nothing held */ }
  }
  class StillGenerator {
    fromScene(): { texture: object; dispose(): void } {
      return { texture: new actual.Texture(), dispose() { /* nothing */ } };
    }
    dispose(): void { /* nothing held */ }
  }
  return {
    ...actual, WebGLRenderer: StillRenderer, PMREMGenerator: StillGenerator,
  };
});
vi.mock('./app', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./app')>();
  return {
    ...actual,
    mountApp: (request: { follow: (listener: () => void) => () => void;
                          record: object }) => {
      bench.hosts.push(request);
      return {
        record: request.record, ready: Promise.resolve(),
        refusal: () => null, dispose() { /* nothing shown */ },
      };
    },
  };
});

const corpus = JSON.parse(readFileSync(
  resolve(__dirname, 'machine-corpus.json'), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function documentOf(name: string): Record<string, any> {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  return JSON.parse(JSON.stringify(found.document)) as Record<string, any>;
}

const opened: ViewerHandle[] = [];
let container: HTMLElement;

async function frames(count: number, ms = 16): Promise<void> {
  for (let i = 0; i < count; i += 1) {
    bench.now += ms;
    bench.loop!(bench.now);
    for (let turn = 0; turn < 40; turn += 1) await Promise.resolve();
  }
}

async function shown(document: Record<string, unknown>): Promise<ViewerHandle> {
  bench.documents.set('manifest.json', JSON.stringify(document));
  const viewer = await mount(container, 'manifest.json', {});
  opened.push(viewer);
  await frames(2);
  return viewer;
}

beforeEach(() => {
  bench.now = 1000;
  bench.loop = undefined;
  bench.documents = new Map();
  bench.hosts = [];
  vi.spyOn(performance, 'now').mockImplementation(() => bench.now);
  vi.stubGlobal('fetch', async (url: string) => ({
    ok: true, status: 200,
    json: async () => JSON.parse(bench.documents.get(String(url))!),
  }));
  vi.stubGlobal('ResizeObserver', class {
    observe(): void { /* no size changes here */ }
    unobserve(): void { /* nothing observed */ }
    disconnect(): void { /* nothing observed */ }
  });
  container = document.createElement('div');
  document.body.append(container);
});

afterEach(() => {
  opened.splice(0).forEach((viewer) => viewer.dispose());
  document.body.replaceChildren();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('PL1: machine().place(name) answers where a part stands', () => {
  it('PL1: a motor\'s part and the gear after it, while the motor turns', async () => {
    const viewer = await shown(documentOf('GearTrain'));
    const machine = viewer.machine()!;
    expect(machine.place('shaft.turn')).toBe(0);
    expect(machine.place('gear.turn')).toBe(30);
    machine.stop();
    void machine.signal('current', { to: 1, duration: 0 });
    machine.run(1);
    const from = machine.place('shaft.turn');
    machine.run(2);
    expect(machine.place('shaft.turn') - from).toBeCloseTo(180, 9);
    expect(machine.place('gear.turn'))
      .toBeCloseTo(30 - machine.place('shaft.turn') / 2, 9);
  });

  it('PL1: a part a signal moves, and a machine put back', async () => {
    const viewer = await shown(documentOf('Carriage'));
    const machine = viewer.machine()!;
    machine.stop();
    const before = machine.snapshot();
    void machine.signal('screw', { to: 8, duration: 1 });
    void machine.signal('hand', { to: 4, duration: 1 });
    machine.run(0.5);
    expect(machine.place('carriage.travel')).toBe(12 * 4 - 2);
    machine.restore(before);
    expect(machine.place('carriage.travel')).toBe(0);
  });
});

describe('PL2: a name that is no part\'s place is refused, saying what to write', () => {
  it('PL2: a part named without its joint, an input, and a name of nothing', async () => {
    const machine = (await shown(documentOf('GearTrain'))).machine()!;
    expect(() => machine.place('gear')).toThrow(
      "machine().place('gear'): this machine has no joint 'gear'; near it: "
      + "'gear.turn'");
    expect(() => machine.place('current')).toThrow(
      "'current' is one of its inputs: read machine().state()['current']");
    expect(() => machine.place('turns')).toThrow(
      "'turns' is one of its states: read machine().state()['turns']");
    expect(() => machine.place('wheel.turn')).toThrow(
      "near it: 'gear.turn', 'shaft.turn'");
    expect(() => machine.place('toString')).toThrow('no joint');
  });

  it('PL2: a page exported before places were published says to export again', async () => {
    const old = documentOf('GearTrain');
    delete old.places;
    const machine = (await shown(old)).machine()!;
    expect(() => machine.place('gear.turn')).toThrow(
      'this document publishes no places: export the model again');
  });
});

describe('PL3: a document whose places cannot be read is refused at load', () => {
  const read = (places: unknown) => () => {
    const document = { ...documentOf('GearTrain'), places } as unknown as Manifest;
    return readPlaces(document, 'manifest.json',
                      bindingTable(document, 'manifest.json'));
  };

  it('PL3: a table that is no object, and an entry that is no place', () => {
    expect(read([1])).toThrow('declares a "places" value that is not an object');
    expect(read({ 'gear.turn': null })).toThrow('places "gear.turn"');
  });

  it('PL3: an entry naming what the document does not declare, or unreadable', async () => {
    const document = documentOf('GearTrain');
    document.places['gear.turn'] = '(1 +';
    await expect(shown(document)).rejects.toThrow();
    document.places['gear.turn'] = '(nobody * 2)';
    await expect(shown(document)).rejects.toThrow(
      'expressions naming undeclared drivers (nobody)');
  });
});

describe('PL4: the app is told when a part can have moved', () => {
  async function followed(name: string) {
    const viewer = await shown(
      { ...documentOf(name), app: { script: 'app.js' } });
    const heard = { places: 0, bank: 0 };
    const stop = bench.hosts[0].follow(() => { heard.places += 1; });
    viewer.onMachineChange(() => { heard.bank += 1; });
    return { viewer, heard, stop, machine: viewer.machine()! };
  }

  it('PL4: once a frame while only a motor turns, and onMachineChange stays silent', async () => {
    const { machine, heard, stop } = await followed('GearTrain');
    await frames(20);
    expect(heard, 'a machine standing still').toEqual({ places: 0, bank: 0 });
    void machine.signal('current', { to: 1, duration: 0 });
    await frames(2);
    heard.places = 0;
    heard.bank = 0;
    let before = machine.place('gear.turn');
    for (let i = 0; i < 10; i += 1) {
      await frames(1);
      expect(heard).toEqual({ places: i + 1, bank: 0 });
      expect(machine.place('gear.turn')).toBeLessThan(before);
      before = machine.place('gear.turn');
    }
    stop();
    await frames(3);
    expect(heard.places, 'cancelled').toBe(10);
  });

  it('PL4: once in each frame a signal moves its part, and not after', async () => {
    const { machine, heard } = await followed('Carriage');
    void machine.signal('screw', { to: 5, duration: 0.08 });
    await frames(5);
    expect(heard).toEqual({ places: 5, bank: 5 });
    await frames(10);
    expect(heard).toEqual({ places: 5, bank: 5 });
  });

  it('PL4: a republish tells it, and the places are the new document\'s', async () => {
    const { viewer, heard, machine } = await followed('GearTrain');
    const next = { ...documentOf('GearTrain'), app: { script: 'app.js' } };
    next.places['gear.turn'] = 7;
    bench.documents.set('manifest.json', JSON.stringify(next));
    await viewer.manifestChanged();
    expect(heard.places).toBe(1);
    expect(viewer.machine()!.place('gear.turn')).toBe(7);
    expect(machine.place('gear.turn'), 'a handle kept from before').toBe(7);
  });
});
