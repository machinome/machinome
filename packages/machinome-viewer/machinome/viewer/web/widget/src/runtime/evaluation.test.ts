/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// What the runtime's evaluations cost while a machine moves, counted: how
// often a step copies the machine's readings, and how many nodes of its
// expressions it computes. A step reads its machine in a few states -- where
// the moving input starts, where it ends, points between -- and evaluates
// hundreds of expressions over them, each handed a record of its own holding
// the names it may read. So the readings are copied at most once for each
// state, and a node is computed again only where a name it reads was read
// as another value since it was last computed.
//
// And the rule that comes first: a number the runtime answers is the number
// the plain walk gives over the values handed to it, whatever was evaluated
// before and whatever the caller has since done to its record.
//
// `rack-fixture.json` holds a machine of thirty-four readings as the
// framework publishes it, and what the framework's engine answered to a
// script: a lever carried slowly, eight slides none of which may move while
// the lever is down or a slide before it is out, and twenty-four counts,
// each written where the lever passes a place of its own.

import { readFileSync } from 'node:fs';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { bindingTable } from '../bindings';
import { evalExpr } from '../evaluator';
import {
  expressionMetrics, freeNames, kinkLevels, prepare, releaseExpressions,
  retainExpressions, structureOf, valueOf,
} from '../expressions';
import type { KinkLevel, NodeId } from '../expressions';
import type { Manifest, ManifestNode } from '../types';
import { readMachine } from './document';
import type { LoadedMachine, MachineDocument } from './document';
import { runtimeOf } from './machine';
import type { MachineRuntime, Run, SignalsAndRuns } from './machine';
import { bankScope } from './pose';
import { evaluateExpression, kinkLevel } from './primitives';
import type { PathHost } from './primitives';
import { nest } from './scope';

type Values = Record<string, number>;

/** What the runtime copied and evaluated while a test watched, and the
 * nodes the pose computed, which are the tree's and not the runtime's. */
const watched = vi.hoisted(() => ({
  copies: 0, ids: 0, posed: 0,
  asked: [] as {
    ids(nodeOf: (expression: string) => number): number[];
    values: Record<string, number>;
  }[],
}));

vi.mock('./scope', async (original) => {
  const real = await original<typeof import('./scope')>();
  return {
    ...real,
    nest(flat: Record<string, number>) {
      watched.copies += 1;
      watched.ids += Object.keys(flat).length;
      return real.nest(flat);
    },
  };
});

vi.mock('./primitives', async (original) => {
  const real = await original<typeof import('./primitives')>();
  return {
    ...real,
    evaluateExpression(host: PathHost, expression: string, values: Values) {
      watched.asked.push({
        ids: (nodeOf) => [nodeOf(expression)], values: { ...values },
      });
      return real.evaluateExpression(host, expression, values);
    },
    kinkLevel(host: PathHost, kink: KinkLevel, values: Values) {
      watched.asked.push({
        ids: () => {
          const { a, b } = kink.current?.() ?? kink;
          return b === null ? [a] : [a, b];
        },
        values: { ...values },
      });
      return real.kinkLevel(host, kink, values);
    },
    evaluateNode(host: PathHost, id: NodeId, values: Values) {
      watched.asked.push({ ids: () => [id], values: { ...values } });
      return real.evaluateNode(host, id, values);
    },
  };
});

beforeEach(() => { retainExpressions(); });
afterEach(() => { releaseExpressions(); });

interface Step {
  signal?: { name: string; to?: number; by?: number; duration?: number };
  run?: number;
}

const rack = JSON.parse(readFileSync(
  new URL('./rack-fixture.json', import.meta.url), 'utf8')) as {
    document: Record<string, unknown>;
    script: Step[];
    steps: (Partial<Run> & { bank: Values })[];
  };

const corpus = JSON.parse(readFileSync(
  new URL('../machine-corpus.json', import.meta.url), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function loadedOf(document: Record<string, unknown>,
                  url: string): LoadedMachine {
  return readMachine(document as unknown as MachineDocument, url,
                     bindingTable(document as unknown as Manifest, url));
}

/** Every expression a part of `root`'s tree is placed by. */
function placementsOf(root: ManifestNode): string[] {
  const own = (root.operations ?? []).flat(3)
    .filter((one): one is string => typeof one === 'string'
      && one !== 't' && one !== 'r');
  return [...own, ...(root.children ?? []).flatMap(placementsOf)];
}

/** The machine of `document`, each pose of it read over the bank's scope
 * as a page's tree reads one. */
function posing(document: Record<string, unknown>,
                loaded: LoadedMachine): MachineRuntime & SignalsAndRuns {
  const placements = placementsOf(document.root as ManifestNode);
  return runtimeOf(loaded, {
    pose: (bank) => {
      const before = expressionMetrics().resolutions;
      const scope = bankScope(bank, 0, loaded.bindings);
      for (const one of placements) evalExpr(one, scope);
      watched.posed += expressionMetrics().resolutions - before;
    },
  });
}

/** Counts what evaluating one node after another needs computed: a node
 * where a name it reads, every binding read through, was read as another
 * value since the node was last computed. */
function neededOf(loaded: LoadedMachine): (id: NodeId, values: Values) => number {
  const reads = new Map<NodeId, Set<string>>();
  const binding = (id: NodeId): NodeId | undefined => {
    const { name } = structureOf(id);
    return name === null ? undefined : loaded.bindings.roots()?.get(name);
  };
  const readsOf = (id: NodeId): Set<string> => {
    let found = reads.get(id);
    if (found === undefined) {
      const bound = binding(id);
      const { name, children } = structureOf(id);
      found = new Set(bound !== undefined ? readsOf(bound)
        : (name === null ? [] : [name]));
      for (const child of children) for (const one of readsOf(child)) found.add(one);
      reads.set(id, found);
    }
    return found;
  };
  const last = new Map<string, number | undefined>();
  const changed = new Map<string, number>();
  const computed = new Map<NodeId, number>();
  let now = 0;
  const visit = (id: NodeId): number => {
    const at = computed.get(id);
    if (at !== undefined
        && [...readsOf(id)].every((name) => changed.get(name)! <= at)) return 0;
    computed.set(id, now);
    const bound = binding(id);
    return [...(bound === undefined ? [] : [bound]), ...structureOf(id).children]
      .reduce((sum, one) => sum + visit(one), 1);
  };
  return (id, values) => {
    for (const name of readsOf(id)) {
      if (last.has(name) && Object.is(last.get(name), values[name])) continue;
      now += 1;
      last.set(name, values[name]);
      changed.set(name, now);
    }
    return visit(id);
  };
}

/** How many states of the machine `asked` read it in: two records are one
 * state where they agree on every reading of the bank both hold. */
function statesOf(loaded: LoadedMachine, asked: typeof watched.asked): number {
  const states: Values[] = [];
  for (const { values } of asked) {
    const read = Object.keys(values)
      .filter((name) => loaded.declaredNames.has(name));
    const same = states.find((state) => read.every(
      (name) => !(name in state) || Object.is(state[name], values[name])));
    if (same === undefined) {
      states.push(Object.fromEntries(read.map((name) => [name, values[name]])));
    } else {
      for (const name of read) same[name] = values[name];
    }
  }
  return states.length;
}

describe('the guarded rack', () => {
  it('is a machine of thirty-four readings, and answers what the '
     + 'framework\'s engine answered', () => {
    const loaded = loadedOf(rack.document, 'rack');
    expect(loaded.order.length).toBe(34);
    const machine = runtimeOf(loaded);
    rack.script.forEach((step, index) => {
      const { bank, ...recorded } = rack.steps[index];
      const where = `step ${index} ${JSON.stringify(step)}`;
      if (step.signal !== undefined) {
        const { name, ...words } = step.signal;
        machine.signal(name, words);
      } else {
        expect(machine.run(step.run as number), where).toEqual(recorded);
      }
      expect(machine.snapshot().bank, where).toEqual(bank);
    });
  });
});

/** What `count` steps of a sixtieth of a second cost while `signal` moves
 * the machine, step by step, beside what each needed. The step before them
 * is not counted: it is the first to meet the machine's expressions. */
function costs(name: string, document: Record<string, unknown>,
               signal: NonNullable<Step['signal']>, count: number):
{ copies: number; ids: number; asked: number; nodes: number; states: number;
  needed: number }[] {
  const loaded = loadedOf(document, name);
  const machine = posing(document, loaded);
  const visit = neededOf(loaded);
  const { name: input, ...words } = signal;
  const step = () => {
    Object.assign(watched, { copies: 0, ids: 0, posed: 0, asked: [] });
    const before = expressionMetrics().resolutions;
    machine.run(1 / 60);
    const nodes = expressionMetrics().resolutions - before - watched.posed;
    const { copies, ids, asked } = watched;
    let needed = 0;
    for (const { ids: read, values } of asked) {
      for (const id of read(loaded.nodeOf)) needed += visit(id, values);
    }
    return { copies, ids, asked: asked.length, nodes, needed,
             states: statesOf(loaded, asked) };
  };
  machine.signal(input, words);
  step();
  return Array.from({ length: count }, step);
}

describe('a step of a moving machine', () => {
  const calculator = corpus.machines.find(
    (one) => one.name === 'Calculator')!.document;
  const moving: [string, Record<string, unknown>,
                 NonNullable<Step['signal']>][] = [
    ['the guarded rack', rack.document, { name: 'Pull' }],
    ['the corpus\'s calculator', calculator,
     { name: 'crank', by: 1100, duration: 2 }],
  ];
  for (const [name, document, signal] of moving) {
    it(`copies the readings of ${name} at most once for each state it reads `
       + 'the machine in', () => {
      costs(name, document, signal, 118).forEach((step, at) => {
        expect(step.asked, `step ${at}`).toBeGreaterThan(step.states);
        expect(step.copies, `step ${at}`).toBeLessThanOrEqual(step.states);
      });
    });

    it(`computes a node of ${name} again only where a name it reads was `
       + 'read as another value since', () => {
      costs(name, document, signal, 118).forEach((step, at) => {
        expect(step.nodes, `step ${at}`).toBeLessThanOrEqual(step.needed);
      });
    });
  }
});

/** A host of `bindings` and nothing else, as the primitives take one. */
function hostOf(bindings: { name: string; expression: string }[],
                drivers: string[]): PathHost {
  const table = bindingTable({
    bindings, drivers: Object.fromEntries(drivers.map((id) => [id, {}])),
  } as unknown as Manifest, 'test');
  return {
    limits: {} as PathHost['limits'], bindings: table, nodeOf: prepare,
  };
}

const NAMES = ['lever', 'count', 'dial.turn', '_own', '_j0'];
const TABLE = [
  { name: '_b0', expression: '(max((lever * 3), 7) + sin(dial.turn))' },
  { name: '_b1', expression: '(_b0 / (count - 2))' },
];

describe('two expressions evaluated against the same state', () => {
  it('compute what they share once, each handed the names it reads', () => {
    const host = hostOf(TABLE, NAMES);
    const state = { lever: 11, count: 5, 'dial.turn': 30 };
    evaluateExpression(host, '(_b0 + 1)', { lever: 11, 'dial.turn': 30 });
    let before = expressionMetrics().resolutions;
    // The sum, the binding's name and its quotient, `count`, the difference
    // and the two literals: `_b0` is not computed again.
    evaluateExpression(host, '(_b1 + 9)', state);
    expect(expressionMetrics().resolutions - before).toBeLessThanOrEqual(7);
    // A branch and a value of the coordinate's own, set beside the state,
    // change nothing it reads.
    before = expressionMetrics().resolutions;
    evaluateExpression(host, '((_b1 * _j0) + _own)',
                       { ...state, _j0: 1, _own: 4 });
    expect(expressionMetrics().resolutions - before).toBeLessThanOrEqual(4);
  });
});

/** The plain walk's value: a fresh scope, and the shared memo made to
 * start a pass of its own. */
function walked(host: PathHost, expression: string, values: Values): unknown {
  const scope = {
    time: 0, drivers: nest(values), bindings: host.bindings.roots(),
  };
  valueOf(prepare('0'), { time: NaN });
  return valueOf(prepare(expression), scope);
}

describe('a number is read from the values handed to it', () => {
  it('after the caller has changed its record', () => {
    const host = hostOf(TABLE, NAMES);
    const values: Values = { lever: 1, count: 3, 'dial.turn': 0 };
    expect(evaluateExpression(host, '_b1', values)).toBe(7);
    values.lever = 10;
    expect(evaluateExpression(host, '_b1', values)).toBe(30);
    values.count = 4;
    expect(evaluateExpression(host, '_b1', values)).toBe(15);
    values.lever = 1;
    expect(evaluateExpression(host, '_b1', values)).toBe(3.5);
  });

  it('where another expression was evaluated over other values between', () => {
    const host = hostOf(TABLE, NAMES);
    const here = { lever: 10, 'dial.turn': 0 };
    const there = { lever: 20, 'dial.turn': 0 };
    expect(evaluateExpression(host, '(_b0 + 1)', here)).toBe(31);
    expect(evaluateExpression(host, '(_b0 + 2)', there)).toBe(62);
    expect(evaluateExpression(host, '(_b0 + 1)', here)).toBe(31);
    expect(evaluateExpression(host, '(_b0 + 2)', here)).toBe(32);
  });

  it('with a zero and a negative zero apart, and a name it does not hold '
     + 'read as nothing', () => {
    const host = hostOf([], ['count']);
    expect(evaluateExpression(host, '(1 / count)', { count: 0 }))
      .toBe(Infinity);
    expect(evaluateExpression(host, '(1 / count)', { count: -0 }))
      .toBe(-Infinity);
    expect(evaluateExpression(host, '(count + 1)', {})).toBeNaN();
    expect(evaluateExpression(host, '(count + 1)', { count: 2 })).toBe(3);
    expect(evaluateExpression(host, '(count + 1)', {})).toBeNaN();
    expect(evaluateExpression(host, '(count + 1)', { count: NaN }))
      .toBeNaN();
  });

  it('through its own document\'s bindings, where another names the same', () => {
    const one = hostOf([{ name: '_b0', expression: '(count + 1)' }], ['count']);
    const two = hostOf([{ name: '_b0', expression: '(count * 5)' }], ['count']);
    for (const count of [3, 3, 4]) {
      expect(evaluateExpression(one, '(_b0 * 2)', { count }))
        .toBe((count + 1) * 2);
      expect(evaluateExpression(two, '(_b0 * 2)', { count }))
        .toBe(count * 10);
    }
  });

  it('after the expressions were let go and read again', () => {
    const host = hostOf(TABLE, NAMES);
    const values = { lever: 10, count: 3, 'dial.turn': 0 };
    expect(evaluateExpression(host, '_b1', values)).toBe(30);
    releaseExpressions();
    retainExpressions();
    // Other expressions take the places the first ones had.
    for (let at = 0; at < 40; at += 1) prepare(`(${at} * unrelated)`);
    expect(evaluateExpression(host, '_b1', values)).toBe(30);
    expect(evaluateExpression(host, '_b1', { ...values, lever: 20 }))
      .toBe(60);
  });

  it('and refuses what the plain walk refuses, each time it is asked', () => {
    const host = hostOf([], ['count']);
    for (let time = 0; time < 2; time += 1) {
      expect(() => evaluateExpression(host, 'nothing(count)', { count: 1 }))
        .toThrow(TypeError);
      expect(evaluateExpression(host, '(count || nothing(count))',
                                { count: 1 })).toBe(1);
      expect(() => evaluateExpression(host, '(count || nothing(count))',
                                      { count: 0 })).toThrow(TypeError);
    }
  });

  it('at a kink\'s level as at any other', () => {
    const host = hostOf(TABLE, NAMES);
    const [kink] = kinkLevels(prepare('_b0'), host.bindings.roots());
    const values: Values = { lever: 1, 'dial.turn': 0 };
    expect(kinkLevel(host, kink, values)).toBe(-4);
    values.lever = 5;
    expect(kinkLevel(host, kink, values)).toBe(8);
  });
});

/** Every expression a machine's block evaluates, and its bindings. */
function expressionsOf(loaded: LoadedMachine): string[] {
  return [...new Set([
    ...loaded.commits.flatMap((one) => [one.level, ...one.law]),
    ...loaded.captures.map((one) => one.level),
    ...loaded.bounds.flatMap((one) => [
      one.chain, one.bound, one.level,
      ...(one.plan === null ? [] : [
        one.plan.skeleton, ...one.plan.jumps.map((jump) => jump.level)])]),
    ...loaded.rates.flatMap((one) => [one.rate, one.travel]),
    ...loaded.plays.map((one) => one.value),
    ...(loaded.bindings.roots()?.keys() ?? []),
  ])];
}

/** Numbers that repeat from run to run (a linear congruence). */
function drawer(seed: number): (below: number) => number {
  let state = seed;
  return (below) => {
    state = (Math.imul(state, 1103515245) + 12345) & 0x7fffffff;
    return state % below;
  };
}

describe('every expression of every machine of the corpus', () => {
  it('is worth what the plain walk makes it, over values that change a few '
     + 'at a time', () => {
    const draw = drawer(20261223);
    const some = [0, -0, 1, -1, 0.5, 3, 7, 90, 359.99999999999994, 360, -12.25];
    for (const { name, document } of [
      ...corpus.machines, { name: 'rack', document: rack.document }]) {
      const loaded = loadedOf(document, name);
      const expressions = expressionsOf(loaded);
      const names = [...new Set([
        ...loaded.declaredNames, loaded.own, ...loaded.placeholders.keys()])];
      // One record, changed in place, as a caller may.
      const values: Values = Object.fromEntries(
        names.map((id) => [id, some[draw(some.length)]]));
      for (const expression of [...expressions, ...expressions.reverse()]) {
        for (let change = draw(3); change > 0; change -= 1) {
          values[names[draw(names.length)]] = some[draw(some.length)];
        }
        // Sometimes no more than the names it reads.
        const reads = loaded.bindings.closure(freeNames(prepare(expression)));
        const handed = draw(2) === 0 ? values : Object.fromEntries(
          [...reads].filter((id) => id in values)
            .map((id) => [id, values[id]]));
        expect(evaluateExpression(loaded, expression, handed),
               `${name} ${expression}`)
          .toBe(Number(walked(loaded, expression, handed)));
      }
    }
  });
});
