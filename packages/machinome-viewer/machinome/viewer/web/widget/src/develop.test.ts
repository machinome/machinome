/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// `mountDevelopment` against a STUBBED `mountInspector` (design D15's
// seam) and a stubbed `fetch`/`WebSocket`, exactly what `develop.html`
// calls after its own availability check and script injection (design
// D10); and, at the end, against the REAL inspector and viewer on the bench
// of `machine-handle.test.ts` (three.js's renderer replaced by a counting
// one whose animation loop is driven here frame by frame) over the
// framework's corpus documents of the one form.

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import { mountDevelopment, mountDevelopmentWith } from './develop';
import type { DevelopmentHandle } from './develop';
import type { InspectorHandle } from './inspector';
import type { mountInspector } from './inspector';
import type { Outcome, ViewerHandle } from './viewer';

const bench = vi.hoisted(() => ({
  now: 0,
  loop: undefined as ((timestamp: number) => void) | null | undefined,
}));

vi.mock('three', async (importOriginal) => {
  const actual = await importOriginal<typeof import('three')>();
  class CountingRenderer {
    readonly domElement: HTMLCanvasElement;
    constructor() { this.domElement = document.createElement('canvas'); }
    render(): void { /* nothing drawn here */ }
    setSize(): void { /* no size here */ }
    setAnimationLoop(callback: ((timestamp: number) => void) | null): void {
      bench.loop = callback;
    }
    setPixelRatio(): void { /* one pixel a pixel */ }
    getPixelRatio(): number { return 1; }
    setOpaqueSort(): void { /* the order of drawing is not drawn here */ }
    dispose(): void { /* nothing held */ }
  }
  class StandInGenerator {
    fromScene(): unknown { return new actual.WebGLRenderTarget(1, 1); }
    dispose(): void { /* nothing held */ }
  }
  return { ...actual, WebGLRenderer: CountingRenderer, PMREMGenerator: StandInGenerator };
});

class FakeWebSocket {
  static instances: FakeWebSocket[] = [];

  url: string;

  onopen: (() => void) | null = null;

  onclose: (() => void) | null = null;

  onmessage: ((event: { data: string }) => void) | null = null;

  onerror: (() => void) | null = null;

  constructor(url: string) {
    this.url = url;
    FakeWebSocket.instances.push(this);
  }

  close(): void { /* nothing to close */ }
}

function latestSocket(): FakeWebSocket {
  return FakeWebSocket.instances[FakeWebSocket.instances.length - 1];
}

function stubInspector() {
  const manifestChanged = vi.fn(() => Promise.resolve());
  const disposeViewer = vi.fn();
  const viewerHandle = {
    manifestChanged, dispose: disposeViewer,
  } as unknown as ViewerHandle;
  const disposeInspector = vi.fn();
  const handle: InspectorHandle = {
    viewer: viewerHandle,
    navigator: { dispose: vi.fn() } as never,
    sidebarOpen: () => true,
    setSidebar: vi.fn(),
    dispose: disposeInspector,
  };
  const mountInspectorFn = vi.fn(
    async () => handle,
  ) as unknown as typeof mountInspector;
  return {
    handle, mountInspectorFn, manifestChanged, disposeInspector,
  };
}

function stubFetch(
  name: string | null = 'SpinnerProject',
  buildError: { error: string; tstamp: number } = { error: '', tstamp: 0 },
) {
  return vi.fn((url: string) => {
    if (url === '/_build_error') {
      return Promise.resolve({ json: () => Promise.resolve(buildError) });
    }
    return Promise.resolve({ json: () => Promise.resolve({ root: { name } }) });
  });
}

let container: HTMLElement;

beforeEach(() => {
  container = document.createElement('div');
  document.body.append(container);
  document.title = '';
  FakeWebSocket.instances = [];
  (globalThis as unknown as { WebSocket: unknown }).WebSocket = FakeWebSocket;
});

afterEach(() => {
  document.body.replaceChildren();
  document.getElementById('machinome-develop-style')?.remove();
  document.getElementById('machinome-reloader-style')?.remove();
  vi.restoreAllMocks();
});

describe('mounting', () => {
  it('mounts the inspector on /build/viewer.json, sidebar open, no option of a timeline', async () => {
    const { mountInspectorFn } = stubInspector();
    globalThis.fetch = stubFetch() as unknown as typeof fetch;

    await mountDevelopmentWith(mountInspectorFn, container);

    expect(mountInspectorFn).toHaveBeenCalledWith(container, '/build/viewer.json', {
      sidebar: 'open',
    });
  });

  it('an explicit sidebar option wins over the open default', async () => {
    const { mountInspectorFn } = stubInspector();
    globalThis.fetch = stubFetch() as unknown as typeof fetch;

    await mountDevelopmentWith(mountInspectorFn, container, { sidebar: 'collapsed' });

    expect(mountInspectorFn).toHaveBeenCalledWith(container, '/build/viewer.json', {
      sidebar: 'collapsed',
    });
  });

  it('a sourceUrl option overrides the default document, and is not forwarded to mountInspector', async () => {
    const { mountInspectorFn } = stubInspector();
    globalThis.fetch = stubFetch() as unknown as typeof fetch;

    await mountDevelopmentWith(mountInspectorFn, container, { sourceUrl: '/build/other.json' });

    expect(mountInspectorFn).toHaveBeenCalledWith(container, '/build/other.json', {
      sidebar: 'open',
    });
  });

  it("titles the document from the model's root name, split on capitals", async () => {
    const { mountInspectorFn } = stubInspector();
    globalThis.fetch = stubFetch('SpinnerProject') as unknown as typeof fetch;

    await mountDevelopmentWith(mountInspectorFn, container);

    expect(document.title).toBe('Spinner Project');
  });

  it('exposes the mounted inspector handle', async () => {
    const { mountInspectorFn, handle } = stubInspector();
    globalThis.fetch = stubFetch() as unknown as typeof fetch;

    const development = await mountDevelopmentWith(mountInspectorFn, container);

    expect(development.inspector).toBe(handle);
  });
});

describe('the reloader', () => {
  it("a reload calls the inspector's viewer.manifestChanged(), never reload()", async () => {
    const { mountInspectorFn, manifestChanged } = stubInspector();
    globalThis.fetch = stubFetch() as unknown as typeof fetch;

    await mountDevelopmentWith(mountInspectorFn, container);
    latestSocket().onmessage?.({ data: 'reload' });
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();

    expect(manifestChanged).toHaveBeenCalledTimes(1);
  });
});

describe('a build error', () => {
  it('shows the error pane with the message, leaving the inspector mounted', async () => {
    const { mountInspectorFn, handle, disposeInspector } = stubInspector();
    let buildError = { error: 'boom: relation refused', tstamp: 1 };
    globalThis.fetch = vi.fn((url: string) => {
      if (url === '/_build_error') {
        return Promise.resolve({ json: () => Promise.resolve(buildError) });
      }
      return Promise.resolve({ json: () => Promise.resolve({ root: { name: 'X' } }) });
    }) as unknown as typeof fetch;

    await mountDevelopmentWith(mountInspectorFn, container);
    latestSocket().onmessage?.({ data: 'reload' });
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();

    const pane = document.querySelector('.machinome-inspector-error');
    expect(pane).not.toBeNull();
    expect(pane?.textContent).toBe('boom: relation refused');
    expect(disposeInspector).not.toHaveBeenCalled();
    expect(handle.viewer.manifestChanged).not.toHaveBeenCalled();

    buildError = { error: '', tstamp: 1 };
    latestSocket().onmessage?.({ data: 'reload' });
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();

    expect(document.querySelector('.machinome-inspector-error')).toBeNull();
  });
});

// ---------------------------------------------------------------------
// The machine of the development page (OpenSpec
// `unify-the-simulation-model`, task 4.14; development-server, "The
// development page renders through the viewer package").

describe('the development page keeps or resets the machine by its identity', () => {
  const corpus = JSON.parse(readFileSync(
    resolve(__dirname, 'machine-corpus.json'), 'utf8')) as {
      machines: { name: string; document: Record<string, unknown> }[];
    };
  const documentOf = (name: string): Record<string, unknown> => {
    const found = corpus.machines.find((one) => one.name === name);
    if (found === undefined) throw new Error(`no corpus machine ${name}`);
    return JSON.parse(JSON.stringify(found.document)) as Record<string, unknown>;
  };

  let served: Record<string, unknown>;
  let development: DevelopmentHandle | undefined;

  async function settle(): Promise<void> {
    for (let i = 0; i < 60; i += 1) await Promise.resolve();
    await new Promise((done) => { setTimeout(done, 0); });
    for (let i = 0; i < 60; i += 1) await Promise.resolve();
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

  /** The rebuild republishes `next` and the reload channel says so. */
  async function republish(next: Record<string, unknown>): Promise<void> {
    served = next;
    latestSocket().onmessage?.({ data: 'reload' });
    await settle();
  }

  const notice = (): string | null =>
    document.querySelector('.machinome-develop-notice')?.textContent ?? null;

  beforeEach(async () => {
    bench.now = 1000;
    bench.loop = undefined;
    vi.spyOn(performance, 'now').mockImplementation(() => bench.now);
    vi.stubGlobal('ResizeObserver', class {
      observe(): void { /* no size changes here */ }
      unobserve(): void { /* nothing observed */ }
      disconnect(): void { /* nothing observed */ }
    });
    served = documentOf('Calculator');
    globalThis.fetch = vi.fn(async (url: string) => {
      if (url === '/_build_error') {
        return { ok: true, status: 200, json: async () => ({ error: '', tstamp: 0 }) };
      }
      if (url === '/build/viewer.json') {
        const text = JSON.stringify(served);
        return { ok: true, status: 200, json: async () => JSON.parse(text) };
      }
      return { ok: false, status: 404, json: async () => null };
    }) as unknown as typeof fetch;
    development = await mountDevelopment(container);
    await settle();
  });

  afterEach(() => {
    development?.dispose();
    development = undefined;
    vi.unstubAllGlobals();
  });

  it('mounts with no animation controls and its machine running', async () => {
    const viewer = development!.inspector.viewer;
    for (const chrome of ['.animation-controls', '.panel-play', '.panel-step',
      '.panel-transport', '.panel-elapsed', '.run-transport']) {
      expect(container.querySelector(chrome), chrome).toBeNull();
    }
    await frames(1);
    const started = viewer.machine()!.state().time;
    await frames(30);
    expect(viewer.machine()!.state().time).toBeGreaterThan(started + 0.4);
  });

  it('keeps the bank, the clock and a signal on its way when the identity is the same', async () => {
    const viewer = development!.inspector.viewer;
    await frames(1);
    let answered: Outcome[] | null = null;
    void viewer.machine()!.signal('crank', { by: 360, duration: 2 })
      .then((entries) => { answered = entries; });
    await frames(30);
    const before = viewer.machine()!.state();
    expect(before.crank).toBeGreaterThan(0);
    expect(before.crank).toBeLessThan(360);

    // A cosmetic edit: the same machine, its tree's colour changed.
    const cosmetic = documentOf('Calculator');
    (cosmetic.root as Record<string, unknown>).color = '#336699';
    await republish(cosmetic);

    expect(viewer.machine()!.state()).toEqual(before);
    expect(answered).toBeNull();
    expect(notice()).toMatch(/same machine/);
    // The signal goes on from where it stood, and arrives.
    await frames(150);
    expect(viewer.machine()!.state().crank).toBe(360);
    expect(answered).toEqual([{ input: 'crank', status: 'completed', admitted: 360, stops: [] }]);
  });

  it('loads a machine of another identity at rest and says it was reset', async () => {
    const viewer = development!.inspector.viewer;
    await frames(1);
    let answered: Outcome[] | null = null;
    void viewer.machine()!.signal('crank', { by: 360, duration: 2 })
      .then((entries) => { answered = entries; });
    await frames(30);
    expect(viewer.machine()!.state().time).toBeGreaterThan(0.4);

    await republish(documentOf('Counter'));

    const counter = documentOf('Counter');
    const rest: Record<string, number> = { time: 0 };
    for (const table of ['drivers', 'states']) {
      for (const [name, declared] of Object.entries(
        counter[table] as Record<string, { default: number }>)) {
        rest[name] = declared.default;
      }
    }
    expect(viewer.machine()!.state()).toEqual(rest);
    expect(viewer.machine()!.identity()).toBe(
      (counter.machine as { identity: string }).identity);
    expect(notice()).toMatch(/reset/);
    // The signal of the machine replaced is over.
    expect(answered).not.toBeNull();
    expect(answered![0].status).toBe('cancelled');
  });
});
