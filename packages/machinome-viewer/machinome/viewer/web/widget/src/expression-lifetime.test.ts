/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { bindingTable } from './bindings';
import {
  EXPRESSION_LIMITS, expressionGeneration, expressionMetrics, prepare,
  releaseExpressions, retainExpressions, valueOf, withDocumentLoad, withExpressions,
} from './expressions';
import { evaluateExpression } from './clocked/primitives';
import { evalExpr } from './evaluator';
import { clockedScope } from './clocked/pose';
import type { Manifest } from './types';
import { loadClocked } from './clocked/document';
import type { ClockedDocument } from './clocked/document';
import { clockedMachine } from './clocked/machine';
import type { ClockedSnapshot, SignalWords } from './clocked/machine';
import { WidgetTree } from './tree';

const limit = EXPRESSION_LIMITS.nodes;
const everyOperation = EXPRESSION_LIMITS.everyOperation;
beforeEach(() => { retainExpressions(); releaseExpressions(); });
afterEach(() => {
  EXPRESSION_LIMITS.nodes = limit;
  EXPRESSION_LIMITS.everyOperation = everyOperation;
  retainExpressions(); releaseExpressions();
});

/** Forced reclamation before every outermost operation (OpenSpec
 * `keep-a-live-model-parsed`, design Decision 5). */
function pressure(threshold: number): void {
  EXPRESSION_LIMITS.nodes = threshold;
  EXPRESSION_LIMITS.everyOperation = true;
}

/** A machine of the one form over `crank`, its bindings table a kinked
 * `_b1` and twelve entries of padding. */
function document(): Manifest {
  return {
    format: 'machinome-export', version: 17,
    drivers: { crank: { default: 0, range: null, unit: 'deg', dtype: null, scale: null } },
    states: {}, instructions: {},
    bindings: [
      { name: '_b0', expression: 'crank - 3' },
      { name: '_b1', expression: 'max(0, _b0)' },
      ...Array.from({ length: 12 }, (_, i) => ({ name: `_pad${i}`, expression: `${i + 10} + crank` })),
    ],
    machine: {
      identity: 'lifetime-fixture', clock: 'time', own: '_own', commits: [], bounds: [],
      limits: { crossing_tolerance: 1e-12, max_crossings: 1000 }, rates: [], plays: [],
    },
    root: { name: 'root', type: 'assembly', color: null, operations: [] },
  } as unknown as Manifest;
}

function loadMachine(manifest: Manifest, url: string) {
  return loadClocked(manifest as unknown as ClockedDocument, url, bindingTable(manifest, url));
}

describe('expression lifetime under cache pressure', () => {
  it('retains a current large graph across adjacent operations within finite capacity', () => {
    const before = expressionGeneration();
    withExpressions(() => {
      prepare('source + 1');
      let serial = 10;
      while (expressionMetrics().nodes < 102_700) {
        prepare(`${serial} + source`);
        serial += 1;
      }
    });
    expect(expressionMetrics().nodes).toBeGreaterThanOrEqual(102_700);
    expect(expressionMetrics().nodes).toBeLessThan(125_000);
    for (let tick = 0; tick < 3; tick += 1) {
      const result = withExpressions(() => valueOf(prepare('source + 1'), {
        time: 0, drivers: { source: 2 },
      }));
      expect(result).toBe(3);
      expect(expressionGeneration()).toBe(before);
    }
  }, 30_000);

  it('reconciles document-local binding changes and poses the new tree under pressure', async () => {
    pressure(5);
    const generation = expressionGeneration();
    const a = document() as Manifest;
    const b = document() as Manifest;
    b.bindings![0].expression = '$t - 2';
    const root: Manifest['root'] = { name: 'root', type: 'assembly', color: null,
      operations: [['t', ['_b1', '0', '0']]] };
    const tableA = bindingTable(a, '/a.json'), tableB = bindingTable(b, '/b.json');
    const tree = new WidgetTree(root, '/', null, tableA);
    await tree.loaded;
    tree.update(clockedScope({ crank: 7 }, 0, tableA));
    expect(tree.group.matrix.elements[12]).toBe(4);
    await tree.reconcile(root, '/', null, tableB);
    tree.update({ time: 5, get bindings() { return tableB.roots(); } },
      { time: true, drivers: new Set() });
    expect(tree.group.matrix.elements[12]).toBe(3);
    expect(expressionGeneration()).toBeGreaterThan(generation);
    tree.dispose();
  });

  it('defers reclamation in nested scopes and releases scopes after exceptions', () => {
    pressure(1);
    withExpressions(() => {
      const first = prepare('2 + 3');
      const generation = expressionGeneration();
      withExpressions(() => prepare('200 + 300'));
      expect(expressionGeneration()).toBe(generation);
      expect(valueOf(first, { time: 0 })).toBe(5);
    });
    const generation = expressionGeneration();
    expect(() => withExpressions(() => {
      prepare('20 + 30');
      throw Error('refused replacement');
    })).toThrow('refused replacement');
    expect(expressionGeneration()).toBe(generation + 1);
    withExpressions(() => prepare('40 + 50'));
    expect(expressionGeneration()).toBe(generation + 2);
    retainExpressions();
    withExpressions(() => {
      const root = prepare('60 + 70');
      releaseExpressions();
      expect(valueOf(root, { time: 0 })).toBe(130);
    });
    expect(expressionMetrics().nodes).toBe(0);

    // A refused LOAD under the shipping policy releases its scope and
    // reclaims at its own end; nested in an open scope, it reclaims only
    // at that scope's end (design Decision 1, point 2).
    EXPRESSION_LIMITS.everyOperation = false;
    const beforeRefusal = expressionGeneration();
    expect(() => withDocumentLoad(() => {
      prepare('21 + 31');
      throw Error('refused load');
    })).toThrow('refused load');
    expect(expressionGeneration()).toBe(beforeRefusal + 1);
    expect(expressionMetrics().nodes).toBe(0);
    withExpressions(() => prepare('41 + 51'));
    expect(expressionGeneration()).toBe(beforeRefusal + 1);
    withDocumentLoad(() => prepare('61 + 71'));
    expect(expressionGeneration()).toBe(beforeRefusal + 2);
    withExpressions(() => {
      const outer = expressionGeneration();
      expect(() => withDocumentLoad(() => {
        prepare('81 + 91');
        throw Error('refused nested load');
      })).toThrow('refused nested load');
      expect(expressionGeneration()).toBe(outer);
      expect(valueOf(prepare('61 + 71'), { time: 0 })).toBe(132);
    });
    expect(expressionGeneration()).toBe(beforeRefusal + 3);
    expect(expressionMetrics().nodes).toBe(0);
  });

  it('keeps live documents separate and bounds successful/failed replacement history', () => {
    pressure(5);
    const generation = expressionGeneration();
    const a = loadMachine(document(), '/a.json');
    const other = document();
    other.bindings![0].expression = 'crank - 2';
    const b = loadMachine(other, '/b.json');
    let high = 0;
    for (let version = 0; version < 60; version += 1) {
      const next = document();
      next.bindings![0].expression = `crank - ${version + 100}`;
      loadMachine(next, '/replacement.json');
      const bad = document();
      bad.bindings!.push({ name: '_bad', expression: '_bad + 1' });
      expect(() => loadMachine(bad, '/bad.json')).toThrow(/names itself/);
      expect(evaluateExpression(a, '_b1', { crank: 7 })).toBe(4);
      expect(evaluateExpression(b, '_b1', { crank: 7 })).toBe(5);
      high = Math.max(high, expressionMetrics().nodes);
    }
    expect(high).toBeLessThanOrEqual(50);
    expect(expressionGeneration()).toBeGreaterThan(generation);
    console.info(`60 replacements plus refusals: at most ${high} retained nodes (threshold 5)`);
    retainExpressions(); releaseExpressions();
    expect(expressionMetrics().nodes).toBe(0);
  });

  it('replays all corpus operations unchanged under pressure', () => {
    const corpus = JSON.parse(readFileSync(new URL('./clocked-corpus.json', import.meta.url), 'utf8'));
    const execute = (entry: typeof corpus.machines[number], threshold: number) => {
      EXPRESSION_LIMITS.nodes = threshold;
      EXPRESSION_LIMITS.everyOperation = threshold !== limit;
      const machine = clockedMachine(loadMachine(entry.document as Manifest, entry.name));
      const saved = new Map<string, ClockedSnapshot>();
      return entry.script.map((step: { signal?: { name: string } & SignalWords; run?: number;
        snapshot?: string; restore?: string; reset?: boolean }) => {
        prepare('98765 + unrelated');
        let outcome: unknown;
        try {
          if (step.signal) {
            const { name, ...words } = step.signal;
            machine.signal(name, words);
          }
          if (step.run !== undefined) outcome = machine.run(step.run);
          if (step.snapshot) saved.set(step.snapshot, machine.snapshot());
          if (step.restore) machine.restore(saved.get(step.restore)!);
          if (step.reset) machine.reset();
        } catch (error) {
          outcome = { message: (error as Error).message, kind: (error as { kind?: string }).kind };
        }
        return { outcome, bank: machine.snapshot() };
      });
    };
    for (const entry of corpus.machines) {
      const generation = expressionGeneration();
      const pressured = execute(entry, 5);
      expect(expressionGeneration(), entry.name).toBeGreaterThan(generation);
      expect(pressured, entry.name).toEqual(execute(entry, limit));
    }
  });

  it('reconstructs a pose scope acquired before reclamation', () => {
    const table = bindingTable(document() as Manifest, '/pose.json');
    const scope = clockedScope({ crank: 7 }, 0, table);
    pressure(1);
    const generation = expressionGeneration();
    prepare('400 + 500');
    expect(expressionGeneration()).toBeGreaterThan(generation);
    expect(evalExpr('_b1', scope)).toBe(4);
  });

  it('prepares a multi-entry binding map larger than the threshold coherently', () => {
    pressure(5);
    const generation = expressionGeneration();
    const table = bindingTable(document() as Manifest, '/pressure.json');
    const roots = table.roots()!;
    expect(expressionGeneration()).toBeGreaterThan(generation);
    const scope = { time: 0, drivers: { crank: 1 }, bindings: roots };
    expect(valueOf(roots.get('_pad0')!, scope)).toBe(11);
    expect(valueOf(roots.get('_pad11')!, scope)).toBe(22);
    expect(valueOf(roots.get('_b1')!, scope)).toBe(0);
    expect(expressionMetrics().nodes).toBeGreaterThan(EXPRESSION_LIMITS.nodes);
  });
});
