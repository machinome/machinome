/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Several names moving together (the framework's design sections 4 and
// 5): a level reading ONE moving name is located on it and its event
// lands in it; a level reading several is located along all of them and
// its event lands in the clock; two crossings at one instant landed in
// different names are two events, in the sorted order of the names.
//
// The corpus's `Joint` reads its beats off a motor's part, whose memory a
// version 8 document does not declare. Its motor is on from rest and never
// switched, so the part stands at `_rate0_carried + ((time -
// _rate0_since) * (_rate0_rate + 1 * on)) / 2` with the memory at 0, 0, 1
// and `on` at 1: `(t * 2) / 2`, which is `t` exactly in IEEE arithmetic.
// Read as the clock it equals, the document replays the framework's
// recorded runs bit for bit, and that is what this file holds it to.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import { withExpressions } from '../expressions';
import type { Manifest } from '../types';
import { loadClocked } from './document';
import type { ClockedDocument } from './document';
import { shapeAlong } from './events';
import { clockedMachine } from './machine';
import type { Run } from './machine';

interface Recorded {
  bank: Record<string, number>;
  origin?: number;
  end?: number;
  commits?: unknown[];
  stops?: unknown[];
  signals?: unknown[];
}

const corpus = JSON.parse(readFileSync(
  new URL('../clocked-corpus.json', import.meta.url), 'utf8')) as {
    machines: {
      name: string;
      document: Record<string, unknown>;
      script: Record<string, unknown>[];
      requests: Recorded[];
    }[];
  };

type Entry = typeof corpus.machines[number];

function entryOf(name: string): Entry {
  return corpus.machines.find((one) => one.name === name) as Entry;
}

const JOINT = entryOf('Joint');

/** A corpus document with its timer read as the clock: the motor's
 * `travel`, a binding the timer's placement and the commits read, put in
 * the clock's place, and the motor and the bindings of its memory gone. */
function byTheClock(entry: Entry): Record<string, unknown> {
  const original = entry.document as {
    bindings: { name: string; expression: string }[];
    machine: { rates: { travel: string; coordinate: string }[] };
  };
  expect(original.machine.rates).toHaveLength(1);
  const [{ travel, coordinate }] = original.machine.rates;
  const gone = new Set<string>();
  for (const binding of original.bindings) {
    if (binding.expression.includes('_rate0_')
        || [...gone].some((name) => new RegExp(`\\b${name}\\b`)
          .test(binding.expression))) {
      gone.add(binding.name);
    }
  }
  expect(gone.has(travel)).toBe(true);
  const text = JSON.stringify({
    ...original,
    bindings: original.bindings.filter((binding) => !gone.has(binding.name)),
  }).replace(new RegExp(`\\b${travel}\\b`, 'g'), 'time');
  const document = JSON.parse(text) as {
    machine: {
      rates: unknown[];
      commits: { sources: string[]; shapes: Record<string, string> }[];
    };
  };
  document.machine.rates = [];
  for (const commit of document.machine.commits) {
    commit.sources = commit.sources.map(
      (id) => (id === coordinate ? 'time' : id));
    delete commit.shapes.on;
  }
  return document as unknown as Record<string, unknown>;
}

function machineOf(document: Record<string, unknown>) {
  const url = 'joint.json';
  return clockedMachine(loadClocked(
    document as unknown as ClockedDocument, url,
    bindingTable(document as unknown as Manifest, url)));
}

/** A recorded bank without the motor's memory. */
function declared(bank: Record<string, number>): Record<string, number> {
  return Object.fromEntries(Object.entries(bank)
    .filter(([id]) => !id.startsWith('_rate0_')));
}

function same(found: unknown, want: unknown, where: string): void {
  // `toEqual` compares numbers with `Object.is`: bit for bit.
  expect(found, where).toEqual(want);
}

/** `entry`'s script replayed by the clock its timer equals, every run and
 * every bank against the recorded ones, a refused signal by its kind and
 * the names its message carries. */
function replayed(entry: Entry): void {
  const machine = machineOf(byTheClock(entry));
  entry.script.forEach((step, index) => {
    const want = entry.requests[index] as Recorded & {
      refused?: { kind: string; names: string[] };
    };
    const where = `${entry.name} step ${index} ${JSON.stringify(step)}`;
    if (step.signal !== undefined) {
      const { name, ...words } = step.signal as Record<string, number> & {
        name: string;
      };
      if (want.refused !== undefined) {
        let caught: { kind?: string; message?: string } | null = null;
        try {
          machine.signal(name, words);
        } catch (error) {
          caught = error as { kind?: string; message?: string };
        }
        expect(caught, `${where} refused`).not.toBeNull();
        expect(caught?.kind, `${where} kind`).toBe(
          want.refused.kind === 'MachineError'
            ? 'ClockedError' : want.refused.kind);
        for (const named of want.refused.names) {
          expect(caught?.message, `${where} names ${named}`).toContain(named);
        }
      } else {
        machine.signal(name, words);
      }
    } else {
      const ran: Run = machine.run(step.run as number);
      same(ran.origin, want.origin, `${where} origin`);
      same(ran.end, want.end, `${where} end`);
      same(ran.commits, want.commits, `${where} commits`);
      same(ran.stops, want.stops, `${where} stops`);
      same(ran.signals, want.signals, `${where} signals`);
    }
    same(machine.state(), declared(want.bank), `${where} bank`);
  });
}

describe('several names moving together', () => {
  it('reads the document\'s timer as the clock, nothing else changed', () => {
    const document = byTheClock(JOINT);
    const text = JSON.stringify(document);
    expect(text).toContain('"level":"((2 * time) + (lever / 40))"');
    expect(text).not.toContain('_rate0_');
  });

  it('replays the corpus\'s `Joint` bit for bit', () => {
    // Two signals together; a tooth landed in the crank, the one moving
    // name its level reads; every sum and beat landed in the clock; a
    // signal replaced on its way; a run of zero seconds.
    replayed(JOINT);
  });

  it('takes a tooth and a beat at one instant as two events, the crank '
     + 'before the clock, the beat reading what the tooth wrote', () => {
    // The crank alone, to 720 over two seconds: a tooth every 36 degrees
    // (landed in the crank), a sum every 100 (landed in the crank, the
    // lever standing), a beat every half second (landed in the clock).
    // At 0.5, 1.0, 1.5 and 2.0 s a tooth and a beat land at one instant.
    const machine = machineOf(byTheClock(JOINT));
    machine.signal('crank', { to: 720, duration: 2 });
    const ran = machine.run(2);
    expect(ran.commits).toHaveLength(31);
    const beats = ran.commits
      .map((commit, index) => [commit, index] as const)
      .filter(([commit]) => 'beats' in commit.targets);
    expect(beats.map(([commit]) => commit.time)).toEqual([0.5, 1, 1.5, 2]);
    for (const [beat, index] of beats) {
      const tooth = ran.commits[index - 1];
      expect(tooth.time).toBe(beat.time);
      expect(Object.keys(tooth.targets).sort()).toEqual(['read', 'teeth']);
      expect(beat.targets.seen).toBe(tooth.targets.teeth);
      expect(beat.signals).toEqual(tooth.signals);
    }
    expect(beats.map(([beat]) => beat.targets.seen)).toEqual([5, 10, 15, 20]);
  });
});

describe('the shape of a level along a set of moving names', () => {
  it('is derived from the published expressions, and reproduces every '
     + 'shape the corpus publishes per input', () => {
    // A document publishes a level's shape per input; the shape along a
    // SET of names is derived from its expressions, by the same rule. On
    // every document of the corpus this runtime loads, the derivation for
    // one input gives what was published for it.
    let compared = 0;
    for (const entry of corpus.machines) {
      let loaded;
      try {
        const url = `clocked-corpus.json#${entry.name}`;
        loaded = loadClocked(entry.document as unknown as ClockedDocument,
                             url, bindingTable(
                               entry.document as unknown as Manifest, url));
      } catch {
        continue;
      }
      const machine = loaded;
      withExpressions(() => {
        for (const commit of machine.commits) {
          for (const [input, jump] of commit.jumps) {
            expect(shapeAlong(machine, commit.level, new Set([input])),
                   `${entry.name} ${commit.description} in ${input}`)
              .toBe(jump.shape);
            compared += 1;
          }
        }
        for (const bound of machine.bounds) {
          for (const [input, plan] of bound.plans) {
            const moving = new Set([input]);
            expect(shapeAlong(machine, plan.plan.skeleton, moving),
                   `${entry.name} ${bound.description} in ${input}`)
              .toBe(plan.shape);
            plan.plan.jumps.forEach((jump, at) => {
              expect(shapeAlong(machine, jump.level, moving),
                     `${entry.name} ${bound.description} jump ${at}`)
                .toBe(jump.shape);
              compared += 1;
            });
            compared += 1;
          }
        }
      });
    }
    expect(compared).toBeGreaterThan(80);
  });
});

describe('levels of degree two', () => {
  it('locates `floor(a * time)` with `a` gliding: the corpus\'s `Bilinear`',
     () => {
    // `a` from 0 to 5 over one second: five events at sqrt(k / 5), each
    // landed on its far side by the walk.
    const entry = entryOf('Bilinear');
    expect(JSON.stringify(byTheClock(entry)))
      .toContain('"level":"(a * time)"');
    replayed(entry);
  });

  it('halts both signals at the last instant a bound of degree two holds: '
     + 'the corpus\'s `Product`', () => {
    // A slide at `a * b / 10`, ranged to 50, with `a` and `b` each
    // signalled from 0 to 30 over one second: both halted together at
    // the last instant `a * b / 10 <= 50` holds.
    const entry = entryOf('Product');
    const machine = machineOf(entry.document);
    machine.signal('a', { to: 30 });
    machine.signal('b', { to: 30 });
    const ran = machine.run(1);
    const want = entry.requests[2];
    same(ran.stops, want.stops, 'stops');
    same(ran.signals, want.signals, 'signals');
    same(machine.state(), want.bank, 'bank');
  });

  it('refuses a level of degree three when the signal that makes it so is '
     + 'sent, nothing changed: the corpus\'s `Cubic`', () => {
    const entry = entryOf('Cubic');
    expect(JSON.stringify(byTheClock(entry)))
      .toContain('"level":"((a * b) * time)"');
    replayed(entry);
  });
});
