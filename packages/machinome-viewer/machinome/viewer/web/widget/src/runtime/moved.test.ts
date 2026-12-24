/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// What a pose is told moved: the ids whose change can have moved a part
// since the last one. A page draws and asks its parts by them, so an id
// left out is a part left where it was. Over every machine of the
// framework's corpus, its script run as recorded and again in frames:
// wherever a placement, a shape or a colour's condition reads otherwise
// than at the last pose, one of the ids it reads is named. And a motor is
// named while it turns and not while it stands still, whatever made it
// start or stop, and wherever in a run it did.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { BindingTable } from '../bindings';
import { freeVariables } from '../evaluator';
import type { Manifest, ManifestNode } from '../types';
import { readMachine } from './document';
import type { LoadedMachine, MachineDocument } from './document';
import { runtimeOf } from './machine';
import type { MachineRuntime, MachineSnapshot, SignalsAndRuns } from './machine';
import { evaluateExpression } from './primitives';

interface Step {
  signal?: { name: string; to?: number; by?: number; duration?: number };
  run?: number;
  snapshot?: string;
  restore?: string;
  reset?: boolean;
}

const corpus = JSON.parse(readFileSync(
  new URL('../machine-corpus.json', import.meta.url), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown>;
                script: Step[] }[];
  };

const FRAME = 1 / 64;

/** Every expression the picture of `root` reads: placements, a flexible
 * part's shape, a figure's turns and a colour's condition. */
function pictured(root: ManifestNode): string[] {
  const found = new Set<string>();
  const read = (value: unknown): void => {
    if (typeof value === 'string') found.add(value);
    else if (Array.isArray(value)) value.forEach(read);
  };
  const walk = (node: ManifestNode): void => {
    for (const operation of node.operations ?? []) read(operation.slice(1));
    read(Object.values(node.flexible?.params ?? {}));
    for (const bone of node.bones ?? []) {
      for (const turn of bone.turns ?? []) read(turn.slice(1));
    }
    const { color } = node as { color?: unknown };
    if (color !== null && typeof color === 'object' && 'when' in color!) {
      read((color as { when: unknown }).when);
    }
    (node.children ?? []).forEach(walk);
  };
  walk(root);
  return [...found];
}

interface Told {
  bank: Record<string, number>;
  moved: readonly string[];
}

/** A corpus machine that keeps every pose it makes and what it was told
 * moved, and fails where a picture's expression moved untold. */
function watched(name: string) {
  const { document, script } = corpus.machines.find((one) => one.name === name)!;
  const own = JSON.parse(JSON.stringify(document)) as Manifest;
  const bindings: BindingTable = bindingTable(own, name);
  const loaded: LoadedMachine = readMachine(
    own as unknown as MachineDocument, name, bindings);
  const expressions = pictured(own.root).map((text) => ({
    text, reads: new Set(bindings.closure(freeVariables(text))),
  }));
  const poses: Told[] = [];
  let changes = 0;
  const machine = runtimeOf(loaded, {
    pose: (next, moved) => {
      const standing = machine.snapshot().bank;
      for (const { text, reads } of expressions) {
        const before = evaluateExpression(loaded, text, standing);
        const after = evaluateExpression(loaded, text, next);
        if (Object.is(before, after) || before === after) continue;
        changes += 1;
        expect(moved.some((id) => reads.has(id)),
               `${name}: ${text} went from ${before} to ${after}, and only ` +
               `${JSON.stringify(moved)} moved`).toBe(true);
      }
      poses.push({ bank: { ...next }, moved });
    },
  }) as MachineRuntime & SignalsAndRuns;
  return { machine, loaded, script, poses, changed: () => changes };
}

type Watched = ReturnType<typeof watched>;

/** The script of a machine, each run made in pieces of `most` seconds; a
 * step the machine refuses is left. */
function played({ machine, script }: Watched, most: number): void {
  const snapshots = new Map<string, MachineSnapshot>();
  for (const step of script) {
    try {
      if (step.signal !== undefined) {
        const { name, ...words } = step.signal;
        machine.signal(name, words);
      } else if (step.run !== undefined) {
        let left = step.run;
        while (left > most) {
          machine.run(most);
          left -= most;
        }
        machine.run(left);
      } else if (step.snapshot !== undefined) {
        snapshots.set(step.snapshot, machine.snapshot());
      } else if (step.restore !== undefined) {
        machine.restore(snapshots.get(step.restore)!);
      } else if (step.reset !== undefined) {
        machine.reset();
      }
    } catch (error) {
      // An assertion of this file is not a refusal of the machine's.
      if ((error as { kind?: unknown }).kind === undefined) throw error;
    }
  }
}

describe('a pose is told of every id whose change moved a part', () => {
  const names = corpus.machines.map((one) => one.name);

  it('over the whole corpus, its runs whole and in frames', () => {
    let changes = 0;
    for (const name of names) {
      for (const most of [Infinity, FRAME]) {
        const one = watched(name);
        played(one, most);
        changes += one.changed();
      }
    }
    // The corpus moves its parts: the sweep above compared something.
    expect(changes).toBeGreaterThan(5_000);
  });
});

describe('what the framework publishes reads the clock through its motors', () => {
  it('and nowhere itself, in any placement, colour or event of the corpus', () => {
    // Where a document read it itself, every frame would be a frame in
    // which something moved.
    for (const { name } of corpus.machines) {
      const { loaded } = watched(name);
      expect(loaded.showsClockItself, name).toBe(false);
      expect([...loaded.commits, ...loaded.captures]
        .filter((relation) => relation.readsClockItself), name).toEqual([]);
    }
  });
});

/** The ids the poses of `action` were told moved, pose by pose. */
function told(one: Watched, action: () => void): string[][] {
  const before = one.poses.length;
  action();
  return one.poses.slice(before).map(({ moved }) => [...moved].sort());
}

describe('a motor is told of while it turns', () => {
  it('and of nothing while it stands still, however long', () => {
    const one = watched('Flywheel');
    expect(told(one, () => { one.machine.run(FRAME); one.machine.run(1e6); }))
      .toEqual([[], []]);
    one.machine.signal('speed', { to: 90, duration: 0 });
    one.machine.run(0);
    expect(told(one, () => { one.machine.run(FRAME); }))
      .toEqual([['_rate0_since']]);
    // A run of no time carries nothing.
    expect(told(one, () => { one.machine.run(0); })).toEqual([[]]);
    one.machine.signal('speed', { to: 0, duration: 0 });
    one.machine.run(0);
    expect(told(one, () => { one.machine.run(FRAME); })).toEqual([[]]);
  });

  it('from the first frame of a signal on its rate, and one that goes '
    + 'nowhere is not one', () => {
    const one = watched('Flywheel');
    one.machine.signal('speed', { to: 90, duration: 1 });
    expect(told(one, () => { one.machine.run(FRAME); }))
      .toEqual([['_rate0_since', 'speed']]);
    one.machine.reset();
    one.machine.signal('speed', { to: 0, duration: 1 });
    expect(told(one, () => { one.machine.run(FRAME); })).toEqual([[]]);
  });

  it('where an input stops it in the middle of a run', () => {
    const one = watched('Flywheel');
    one.machine.signal('speed', { to: 90, duration: 0 });
    one.machine.run(1);
    one.machine.signal('speed', { to: 0, duration: 0.5 });
    const [stopping, after] = told(one, () => {
      one.machine.run(1);
      one.machine.run(1);
    });
    expect(stopping).toContain('_rate0_carried');
    expect(after).toEqual([]);
  });

  it('where an event starts it and another stops it inside one run', () => {
    const one = watched('OneTurnClutch');
    one.machine.signal('pedal', { to: 1, duration: 0.3 });
    // The clutch is in and out again, a whole turn made, and stands as it
    // stood at both ends of the run.
    const [turned, standing] = told(one, () => {
      one.machine.run(3);
      one.machine.run(3);
    });
    const [stopped, stood] = one.poses.map(({ bank }) => bank);
    expect(stopped).toMatchObject({ engaged: 0, _rate0_rate: 0 });
    expect(stopped._rate0_carried).toBeCloseTo(360, 9);
    expect(turned).toEqual(['_rate0_carried', 'pedal']);
    expect(standing).toEqual([]);
    expect(stood).toEqual({ ...stopped, time: 6 });
  });

  it('each motor by itself', () => {
    const one = watched('TwoMotors');
    one.machine.signal('winding', { to: 1, duration: 0 });
    one.machine.run(0);
    expect(told(one, () => { one.machine.run(FRAME); }))
      .toEqual([['_rate0_since']]);
    one.machine.signal('cooling', { to: 1, duration: 0 });
    one.machine.run(0);
    expect(told(one, () => { one.machine.run(FRAME); }))
      .toEqual([['_rate0_since', '_rate1_since']]);
    one.machine.signal('winding', { to: 0, duration: 0 });
    one.machine.run(0);
    expect(told(one, () => { one.machine.run(FRAME); }))
      .toEqual([['_rate1_since']]);
  });
});
