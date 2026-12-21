/**
 * @vitest-environment jsdom
 */
/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The auto-mount's layout decision (design D8), which needs no DOM; and
// the export page itself, `widget.ts` imported into jsdom over a page
// carrying a `data-machinome-widget` container, on the bench of
// `machine-handle.test.ts` (the real `mount()`, three.js's renderer
// replaced by a counting one whose animation loop is driven here frame by
// frame), over the framework's corpus documents of the one form.

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  afterEach, beforeEach, describe, expect, it, vi,
} from 'vitest';
import type { MockInstance } from 'vitest';
import { layoutChoice } from './layout';
import { mount } from './viewer';
import type { ViewerHandle } from './viewer';
import { WidgetTree } from './tree';
import type { EvalScope } from './evaluator';

const bench = vi.hoisted(() => ({
  now: 0,
  renders: 0,
  loop: undefined as ((timestamp: number) => void) | null | undefined,
  documents: new Map<string, string>(),
  fetched: [] as string[],
  onRender: null as (() => void) | null,
}));

vi.mock('three', async (importOriginal) => {
  const actual = await importOriginal<typeof import('three')>();
  class CountingRenderer {
    readonly domElement: HTMLCanvasElement;
    constructor() { this.domElement = document.createElement('canvas'); }
    render(): void {
      bench.renders += 1;
      bench.onRender?.();
    }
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

describe('layoutChoice (design D8)', () => {
  it('mounts the plain viewer when nothing asks for a layout', () => {
    expect(layoutChoice({}, new URLSearchParams())).toEqual({ layout: 'viewer' });
  });

  it('reads data-machinome-layout="inspector" from the container', () => {
    expect(layoutChoice({ machinomeLayout: 'inspector' }, new URLSearchParams()))
      .toEqual({ layout: 'inspector' });
  });

  it('the query string overrides the attribute toward inspector', () => {
    expect(layoutChoice({ machinomeLayout: 'viewer' }, new URLSearchParams('layout=inspector')))
      .toEqual({ layout: 'inspector' });
  });

  it('the query string overrides the attribute toward viewer', () => {
    expect(layoutChoice({ machinomeLayout: 'inspector' }, new URLSearchParams('layout=viewer')))
      .toEqual({ layout: 'viewer' });
  });

  it('reads the initial sidebar state from data-machinome-sidebar', () => {
    expect(layoutChoice(
      { machinomeLayout: 'inspector', machinomeSidebar: 'open' }, new URLSearchParams(),
    )).toEqual({ layout: 'inspector', sidebar: 'open' });
  });

  it('?sidebar= overrides data-machinome-sidebar', () => {
    expect(layoutChoice(
      { machinomeLayout: 'inspector', machinomeSidebar: 'open' },
      new URLSearchParams('sidebar=collapsed'),
    )).toEqual({ layout: 'inspector', sidebar: 'collapsed' });
  });

  it('?sidebar= applies with no attribute at all', () => {
    expect(layoutChoice({}, new URLSearchParams('sidebar=open')))
      .toEqual({ layout: 'viewer', sidebar: 'open' });
  });

  it('reports an unrecognised attribute layout value by name', () => {
    expect(layoutChoice({ machinomeLayout: 'sidebar' }, new URLSearchParams()))
      .toEqual({ layout: { unknown: 'sidebar' } });
  });

  it('reports an unrecognised query-string layout value by name too', () => {
    expect(layoutChoice({ machinomeLayout: 'inspector' }, new URLSearchParams('layout=bogus')))
      .toEqual({ layout: { unknown: 'bogus' } });
  });
});

// ---------------------------------------------------------------------
// The export page's instant (OpenSpec `unify-the-simulation-model`, task
// 4.12; ruling 10).

const corpus = JSON.parse(readFileSync(
  resolve(__dirname, 'machine-corpus.json'), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function documentOf(name: string): string {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  return JSON.stringify(found.document);
}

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

describe('the export page states an instant in elapsed seconds', () => {
  let updates: MockInstance;
  const opened: ViewerHandle[] = [];

  /** The bank the tree was last posed from. */
  const posedBank = (): Record<string, unknown> => {
    const calls = updates.mock.calls;
    if (calls.length === 0) throw new Error('the tree was never posed');
    return (calls[calls.length - 1][0] as EvalScope).drivers as Record<string, unknown>;
  };

  /** The export page at `search`, its container showing `name`. */
  async function exportPage(name: string, search: string,
                            layout?: string): Promise<HTMLElement> {
    bench.documents.set(`${name}.json`, documentOf(name));
    window.history.replaceState(null, '', `/${search}`);
    const element = document.createElement('div');
    element.dataset.machinomeWidget = `${name}.json`;
    if (layout !== undefined) element.dataset.machinomeLayout = layout;
    document.body.append(element);
    // A fresh import runs the page's auto-mount; the tree it poses is that
    // import's own.
    vi.resetModules();
    const fresh = await import('./tree');
    updates = vi.spyOn(fresh.WidgetTree.prototype, 'update');
    await import('./widget');
    await settle();
    return element;
  }

  beforeEach(() => {
    bench.now = 1000;
    bench.renders = 0;
    bench.loop = undefined;
    bench.documents = new Map();
    bench.fetched = [];
    bench.onRender = null;
    vi.spyOn(performance, 'now').mockImplementation(() => bench.now);
    vi.stubGlobal('fetch', async (url: string) => {
      bench.fetched.push(String(url));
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
  });

  afterEach(() => {
    opened.splice(0).forEach((viewer) => viewer.dispose());
    document.body.replaceChildren();
    window.history.replaceState(null, '', '/');
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  /** Where `name` stands after `seconds` from rest, run on a stopped
   * machine: what the page's first picture must show. */
  async function ranFromRest(name: string, seconds: number): Promise<Record<string, number>> {
    bench.documents.set(`${name}.json`, documentOf(name));
    const host = document.createElement('div');
    document.body.append(host);
    const viewer = await mount(host, `${name}.json`);
    opened.push(viewer);
    viewer.machine()!.stop();
    viewer.machine()!.run(seconds);
    return viewer.machine()!.state();
  }

  it.each([undefined, 'inspector'])(
    '?t=2.5 runs the machine from rest to 2.5 s before the first drawing (layout %s)',
    async (layout) => {
      const expected = await ranFromRest('Regulator', 2.5);
      expect(expected.time).toBe(2.5);
      bench.renders = 0;
      let first: Record<string, unknown> | null = null;
      bench.onRender = () => { if (first === null) first = { ...posedBank() }; };
      await exportPage('Regulator', '?t=2.5', layout);
      expect(bench.renders).toBe(0);
      await frames(1);
      // The first picture drawn shows the machine at the instant, every
      // event on the way committed, nothing sent.
      expect(first).not.toBeNull();
      expect(first!.time).toBe(2.5);
      expect(first!.count).toBe(expected.count);
      expect(first!.gravity).toBe(1);
      // Then time runs on from there.
      await frames(30);
      expect(posedBank().time as number).toBeGreaterThan(2.9);
    });

  it('stands at zero for its first picture with no ?t=', async () => {
    let first: Record<string, unknown> | null = null;
    bench.onRender = () => { if (first === null) first = { ...posedBank() }; };
    await exportPage('Regulator', '');
    await frames(1);
    expect(first).not.toBeNull();
    expect(first!.time).toBe(0);
    expect(first!.count).toBe(0);
  });

  it('refuses ?autoplay=, naming that the machine runs and ?t=, loading nothing', async () => {
    const element = await exportPage('Regulator', '?autoplay=0');
    expect(element.textContent).toContain('?autoplay=');
    expect(element.textContent).toContain('runs from the moment it is loaded');
    expect(element.textContent).toContain('?t=');
    expect(bench.fetched).toEqual([]);
  });

  it('refuses a negative ?t=, naming it, loading nothing', async () => {
    const element = await exportPage('Regulator', '?t=-1');
    expect(element.textContent).toContain('?t=-1');
    expect(bench.fetched).toEqual([]);
  });
});
