/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A RUN SPLIT INTO SEVERAL is the same run (the framework's design
// section 3): a frame is one run, so however the frames cut the machine's
// time, the events fire at the same instants and landings and the bank
// ends the same. Claimed here where no constraint, motor or play is
// declared, on the corpus's own scripts; what a stop does piece by piece
// is below.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { readMachine } from './document';
import type { MachineDocument } from './document';
import { runtimeOf } from './machine';
import type { SignalWords } from './machine';

interface Step {
  signal?: { name: string } & SignalWords;
  run?: number;
  snapshot?: string;
  restore?: string;
  reset?: boolean;
}

interface Machine {
  name: string;
  document: Record<string, unknown>;
  script: Step[];
}

const signalled = JSON.parse(readFileSync(
  new URL('../machine-corpus.json', import.meta.url), 'utf8')) as {
    machines: Machine[];
  };

function machineOf(entry: Machine) {
  const document = JSON.parse(JSON.stringify(entry.document));
  const url = `machine-corpus.json#${entry.name}`;
  return runtimeOf(readMachine(
    document as MachineDocument, url,
    bindingTable(document as Manifest, url)));
}

/** Replay one script, each run of one second made as `parts` runs of
 * `1 / parts` seconds (a power of two, so the parts sum to the second
 * exactly), and answer what every run found -- its events, each by the
 * relations that fired, what they wrote and where every signalled input
 * stood, or the kind of its refusal -- and, where nothing was refused, the
 * bank it ends at.
 *
 * An event's INSTANT is left out: it is derived from where its landing
 * lies on the piece the run began, and a run begun half way along may
 * derive it one representable value apart -- the framework's engine does
 * exactly the same (Clearer's event at 0.8333333333333334 in one run,
 * 0.8333333333333333 in two). */
function replay(entry: Machine, parts: number): unknown[] {
  const machine = machineOf(entry);
  const snapshots = new Map<string, ReturnType<typeof machine.snapshot>>();
  const done: unknown[] = [];
  let refused = false;
  for (const step of entry.script) {
    try {
      if (step.signal !== undefined) {
        const { name, ...words } = step.signal;
        machine.signal(name, words);
      } else if (step.run !== undefined) {
        const found: unknown[] = [];
        const pieces = step.run === 1 ? parts : 1;
        for (let at = 0; at < pieces; at += 1) {
          for (const { relations, targets, signals } of
            machine.run(step.run / pieces).commits) {
            found.push({ relations, targets, signals });
          }
        }
        done.push(found);
      } else if (step.snapshot !== undefined) {
        snapshots.set(step.snapshot, machine.snapshot());
      } else if (step.restore !== undefined) {
        machine.restore(snapshots.get(step.restore)!);
      } else if (step.reset === true) {
        machine.reset();
      }
    } catch (error) {
      refused = true;
      done.push((error as { kind?: string }).kind ?? 'refused');
    }
  }
  if (!refused) done.push(machine.snapshot());
  return done;
}

/** The machines that declare no constraint, no motor and no play. */
const unbounded = signalled.machines.filter((entry) => {
  const block = entry.document.machine as {
    bounds: unknown[]; rates: unknown[]; plays: unknown[];
  };
  return block.bounds.length === 0 && block.rates.length === 0
    && block.plays.length === 0;
});

describe('a run split into several where NO constraint binds', () => {
  it('covers the corpus machines that declare no bound, motor or play', () => {
    expect(unbounded.map((one) => one.name)).toEqual([
      'EndpointRelease', 'Counter', 'KinkedCounter', 'Register', 'Clearer',
      'SamePair', 'SwappedPair', 'UlpPair', 'Strict', 'NonStrict', 'Scaled',
      'Rounded', 'JumpsOnly', 'Ceiling', 'Signed', 'Conflict', 'Teeth',
      'LandingOrder', 'Carriage', 'Geared',
    ]);
  });

  for (const entry of unbounded) {
    it(`fires the same events and leaves the same bank on ${entry.name}`, () => {
      const whole = replay(entry, 1);
      for (const parts of [2, 4, 8]) {
        expect(replay(entry, parts), `${entry.name} in ${parts}`)
          .toEqual(whole);
      }
    });
  }
});

// ---------------------------------------------------------------------
// HALTS, piece by piece (the framework's design section 11): a stop
// halts the signals its level reads, never the clock; the run goes on,
// and a later stop may halt another signal in the same run. On the
// corpus's documents of signals and runs.
// ---------------------------------------------------------------------

function signalledMachine(name: string,
                          edit: (document: Record<string, unknown>) => void
                            = () => undefined) {
  const entry = signalled.machines.find((one) => one.name === name) as Machine;
  const document = JSON.parse(JSON.stringify(entry.document)) as
    Record<string, unknown>;
  edit(document);
  const url = `machine-corpus.json#${name}`;
  return runtimeOf(readMachine(
    document as unknown as MachineDocument, url,
    bindingTable(document as unknown as Manifest, url)));
}

/** `Stroke` with a feed whose slide stops at 5 mm. */
function twoInputs() {
  return signalledMachine('Stroke', (document) => {
    (document.drivers as Record<string, unknown>).feed = {
      default: 0, range: null, unit: 'mm', dtype: null, scale: null,
    };
    ((document.machine as { bounds: unknown[] }).bounds).push({
      coordinate: 'slide.travel', side: 'high', unit: 'mm', value: 'feed',
      bound: 5, plan: null, shapes: { feed: { level: 'affine', jumps: [] } },
      node: 'Slide', joint: 'travel',
      description: 'the high bound of \'slide.travel\'',
    });
  });
}

function listed(run: { signals: { input: string; status: string;
                                  admitted: number }[] }) {
  return run.signals.map((one) => [one.input, one.status, one.admitted]);
}

describe('a halt stops only the signals its level reads', () => {
  it('halts the lift and lets the crank complete, the clock going on', () => {
    const machine = twoInputs();
    machine.signal('lift', { by: 20 });
    machine.signal('crank', { by: 360 });
    const ran = machine.run(1);
    expect(ran.stops.map((stop) => [stop.coordinate, stop.time,
                                     stop.signals]))
      .toEqual([['plate.lift', 0.45, { lift: 9 }]]);
    expect(listed(ran)).toEqual(
      [['lift', 'blocked', 9], ['crank', 'completed', 360]]);
    expect(ran.commits.map((one) => one.time)).toEqual([1]);
    expect(ran.end).toBe(1);
  });

  it('halts a second signal at a later bound in the same run', () => {
    const machine = twoInputs();
    machine.signal('lift', { by: 20 });
    machine.signal('feed', { by: 10 });
    const ran = machine.run(1);
    expect(ran.stops.map((stop) => [stop.coordinate, stop.time]))
      .toEqual([['plate.lift', 0.45], ['slide.travel', 0.5]]);
    expect(listed(ran)).toEqual(
      [['lift', 'blocked', 9], ['feed', 'blocked', 5]]);
    expect(machine.state().time).toBe(1);
  });

  it('never resumes a halted signal; one sent into the same stop ends at '
     + 'once at zero travel, and one back out completes', () => {
    const machine = twoInputs();
    machine.signal('lift', { by: 20 });
    machine.run(1);
    const later = machine.run(10);
    expect(later.signals).toEqual([]);
    expect(machine.state().lift).toBe(9);
    machine.signal('lift', { by: 1 });
    const into = machine.run(1);
    expect(listed(into)).toEqual([['lift', 'blocked', 0]]);
    expect(into.stops.map((stop) => stop.time)).toEqual([11]);
    machine.signal('lift', { by: -4 });
    expect(listed(machine.run(1))).toEqual([['lift', 'completed', -4]]);
    expect(machine.state().lift).toBe(5);
  });
});

describe('a surface reached exactly where a signal arrives or a run ends',
         () => {
  it('fires nothing on a STRICT surface at a signal\'s target, and fires '
     + 'once when a later signal carries past it', () => {
    const machine = signalledMachine('Strict');
    machine.signal('crank', { to: 100, duration: 0.5 });
    expect(machine.run(1).commits).toEqual([]);
    machine.signal('crank', { by: 1 });
    const past = machine.run(1);
    expect(past.commits.map((one) => one.signals.crank))
      .toEqual([100.00000000000001]);
    expect(machine.run(1).commits).toEqual([]);
  });

  it('fires a NON-STRICT surface at a signal\'s target, at its end instant',
     () => {
    const machine = signalledMachine('NonStrict');
    machine.signal('crank', { to: 100, duration: 0.5 });
    const ran = machine.run(1);
    expect(ran.commits.map((one) => [one.time, one.signals.crank]))
      .toEqual([[0.5, 100]]);
  });

  it('leaves a STRICT surface a run ends on to the next run, and a '
     + 'NON-STRICT one fires there and never again', () => {
    const strict = signalledMachine('Strict');
    strict.signal('crank', { to: 200, duration: 2 });
    expect(strict.run(1).commits).toEqual([]);
    expect(strict.state().crank).toBe(100);
    const next = strict.run(1);
    expect(next.commits).toHaveLength(1);
    expect(next.commits[0].time).toBeGreaterThan(1);
    const nonStrict = signalledMachine('NonStrict');
    nonStrict.signal('crank', { to: 200, duration: 2 });
    expect(nonStrict.run(1).commits.map((one) => one.time)).toEqual([1]);
    expect(nonStrict.run(1).commits).toEqual([]);
  });
});

// ---------------------------------------------------------------------
// A path past more surfaces of a bound's level than the maximum (ruling
// 20). `Chattering` is the framework's own fixture
// (`tests/machine_project/bounds_unsupported.py`), published by its corpus
// generator's `document_of`: a slide ranged to `54 * (turn - 6 *
// floor(turn / 6) < 1)`, which a crank turned by 100000 degrees crosses
// some 33000 times.
// ---------------------------------------------------------------------

const CHATTERING = {
 "format": "machinome-export",
 "version": 18,
 "drivers": {
  "crank": {
   "default": 0.0,
   "range": null,
   "unit": "deg",
   "dtype": null,
   "scale": null
  },
  "feed": {
   "default": 0.0,
   "range": null,
   "unit": "mm",
   "dtype": null,
   "scale": null
  }
 },
 "states": {
  "count": {
   "default": 0,
   "range": null,
   "unit": null,
   "dtype": "int",
   "scale": null
  }
 },
 "instructions": {},
 "bindings": [
  {
   "name": "_b0",
   "expression": "(crank / 6)"
  }
 ],
 "machine": {
  "identity": "078326342781b038a0cae65f24c8f2c82e48a2215b81539c4af5f98202831629",
  "clock": "time",
  "own": "_own",
  "commits": [
   {
    "sources": [
     "crank",
     "count"
    ],
    "targets": [
     "count"
    ],
    "at": {
     "primitive": "floor",
     "level": "(crank / 360)"
    },
    "law": [
     "(count + 1)"
    ],
    "shapes": {
     "crank": "affine"
    },
    "description": "(crank, count) commits count",
    "stated_by": "Chattering"
   }
  ],
  "bounds": [
   {
    "coordinate": "slide.travel",
    "side": "high",
    "unit": "mm",
    "value": "feed",
    "bound": "(54 * ((crank - (6 * floor(_b0))) < 1))",
    "plan": {
     "skeleton": "(feed - (54 * _j1))",
     "jumps": [
      {
       "name": "_j0",
       "primitive": "floor",
       "level": "_b0",
       "affine": true
      },
      {
       "name": "_j1",
       "primitive": "<",
       "level": "((crank - (6 * _j0)) - 1)",
       "affine": true
      }
     ]
    },
    "shapes": {
     "crank": {
      "level": "constant",
      "jumps": [
       "affine",
       "affine"
      ]
     },
     "feed": {
      "level": "affine",
      "jumps": [
       "constant",
       "constant"
      ]
     }
    },
    "node": "Slide",
    "joint": "travel",
    "description": "the high bound of 'slide.travel'"
   }
  ],
  "limits": {
   "crossing_tolerance": 1e-12,
   "max_crossings": 1000
  },
  "rates": [],
  "plays": []
 },
 "root": {
  "name": "Chattering",
  "type": "AssemblyNode",
  "color": null,
  "operations": [],
  "children": [
   {
    "name": "dial",
    "type": "LeafNode",
    "color": null,
    "operations": [
     [
      "r",
      "crank",
      [
       0,
       0,
       1
      ]
     ]
    ]
   },
   {
    "name": "slide",
    "type": "LeafNode",
    "color": null,
    "operations": [
     [
      "t",
      [
       "feed",
       "0",
       "0"
      ]
     ]
    ]
   }
  ]
 }
};

describe('a bound\'s level crossed more often than the maximum', () => {
  it('halts the signal at the bound over a second, never refuses it', () => {
    const copy = JSON.parse(JSON.stringify(CHATTERING)) as Manifest;
    const machine = runtimeOf(readMachine(
      copy as unknown as MachineDocument, 'chattering.json',
      bindingTable(copy, 'chattering.json')));
    machine.restore({ identity: machine.identity(),
                      bank: { ...machine.state(), feed: 20 } });
    machine.signal('crank', { by: 100000 });
    const ran = machine.run(1);
    expect(ran.stops.map((stop) => [stop.coordinate, stop.side, stop.bound]))
      .toEqual([['slide.travel', 'high', 54]]);
    expect(listed(ran).map(([input, status]) => [input, status]))
      .toEqual([['crank', 'blocked']]);
    expect(machine.state().crank).toBe(1 - Number.EPSILON / 2);
  });
});
