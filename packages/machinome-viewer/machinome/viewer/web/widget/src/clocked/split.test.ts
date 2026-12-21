/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// A DRAG is a SERIES of requests, and that is correct (OpenSpec
// `execute-the-commit`, design §13, task 7.4).
//
// Because the executor is synchronous a pointer move cannot interleave
// with another: request N+1 starts from the bank request N left. ADR-128
// closure 1 is what makes this safe -- a request resuming from its own
// landing fires nothing, and a surface reached exactly at an endpoint
// belongs to the request that BEGINS on it -- so no event is skipped and
// none fires twice.
//
// THE EQUIVALENCE IS CLAIMED ONLY WHERE NO CONSTRAINT BINDS, and
// ADR-126 says why: the clip is read ONCE per request. `Gate` is the
// fixture for the difference, and it is asserted here rather than left
// as prose.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { loadClocked } from './document';
import type { ClockedDocument } from './document';
import { clockedMachine } from './machine';
import type { ClockedMachine } from './machine';

interface Step {
  move?: { input: string; by?: number; to?: number };
  snapshot?: string;
  restore?: string;
  reset?: boolean;
}

interface Machine {
  name: string;
  document: Record<string, unknown>;
  script: Step[];
}

const fixture = JSON.parse(readFileSync(
  new URL('./request-corpus.json', import.meta.url), 'utf8')) as {
    machines: Machine[];
  };

function machineOf(entry: Machine): ClockedMachine {
  const document = JSON.parse(JSON.stringify(entry.document));
  const url = `request-corpus.json#${entry.name}`;
  return clockedMachine(loadClocked(
    document as ClockedDocument, url,
    bindingTable(document as Manifest, url)));
}

/** Replay one script, splitting each `move` into `parts` consecutive
 * sub-requests over the SAME PATH. `parts === 1` is the script as
 * recorded.
 *
 * Every sub-request is stated as a `to`, and the LAST one is stated as
 * the whole request's own target, so the split covers exactly the path
 * the whole request covers: a sum of `by=travel/parts` would land a
 * float or two short of it, and on an INTEGER driver would re-round at
 * every part -- neither of which is a statement about the solver.
 *
 * A step the whole request REFUSES is skipped in both runs, so the two
 * are compared over the same prefix. */
function replay(entry: Machine, parts: number): Record<string, number> {
  const machine = machineOf(entry);
  const snapshots = new Map<string, ReturnType<ClockedMachine['snapshot']>>();
  for (const step of entry.script) {
    if (step.move !== undefined) {
      const { input } = step.move;
      const declaration = machine.drivers()[input];
      const scale = declaration.scale ?? 1;
      const from = machine.state()[input] * scale;
      const target = step.move.to !== undefined
        ? step.move.to : from + (step.move.by as number);
      // A refusal is not a travel to split: both runs skip it, and the
      // rehearsal is made on a machine of its own so nothing is banked.
      const rehearsal = machineOf(entry);
      rehearsal.restore({
        identity: machine.identity(), bank: machine.state(),
      });
      try {
        rehearsal.move(input, { to: target });
      } catch {
        continue;
      }
      for (let at = 1; at <= parts; at += 1) {
        machine.move(input, {
          to: at === parts ? target : from + (target - from) * (at / parts),
        });
      }
    } else if (step.snapshot !== undefined) {
      snapshots.set(step.snapshot, machine.snapshot());
    } else if (step.restore !== undefined) {
      machine.restore(snapshots.get(
        step.restore) as ReturnType<ClockedMachine['snapshot']>);
    } else if (step.reset === true) {
      machine.reset();
    }
  }
  return machine.state();
}

/** The machines that declare NO constraint and NO clock: the ones the
 * equivalence is claimed over. Derived from the file. */
const unbounded = fixture.machines.filter((entry) => {
  const clocked = entry.document.clocked as {
    bounds: unknown[]; clock: string | null;
  };
  return clocked.bounds.length === 0 && clocked.clock === null;
});

describe('splitting a request where NO constraint binds', () => {
  it('covers the unbounded machines, named -- the 17 that declare no '
     + 'bound, less the two whose only requests move a clock', () => {
    expect(fixture.machines.filter((one) => ((one.document.clocked as {
      bounds: unknown[];
    }).bounds).length === 0)).toHaveLength(17);
    expect(unbounded.map((one) => one.name)).toEqual([
      'Counter', 'KinkedCounter', 'Register', 'Clearer', 'SamePair',
      'SwappedPair', 'UlpPair', 'Strict', 'NonStrict', 'Scaled', 'Rounded',
      'JumpsOnly', 'Ceiling', 'Signed', 'Conflict',
    ]);
  });

  for (const entry of unbounded) {
    it(`leaves the same bank on ${entry.name}`, () => {
      const whole = replay(entry, 1);
      for (const parts of [2, 3, 5]) {
        expect(replay(entry, parts), `${entry.name} in ${parts}`)
          .toEqual(whole);
      }
    });
  }

  it('holds for the machines whose laws read what an earlier event wrote',
     () => {
    // `Counter`, `Register` and `Clearer` are the cases that could go
    // wrong: the events fire at the same landings in the same order, so
    // the bank is the same however the path is cut.
    for (const name of ['Counter', 'Register', 'Clearer']) {
      const entry = fixture.machines.find(
        (one) => one.name === name) as Machine;
      expect(replay(entry, 4), name).toEqual(replay(entry, 1));
    }
  });
});

describe('splitting a request where a constraint DOES bind', () => {
  it('is NOT equivalent, and `Gate` is the recorded difference', () => {
    const entry = fixture.machines.find(
      (one) => one.name === 'Gate') as Machine;
    // ONE request, clipped against the CLOSED gate: 300 admitted.
    const once = machineOf(entry);
    expect(once.move('crank', { by: 1000 }).admitted).toBe(300);
    // TWO requests over the same path: the first commits the opening,
    // and the second is clipped against the bank that opening left.
    const twice = machineOf(entry);
    expect(twice.move('crank', { by: 200 }).admitted).toBe(200);
    expect(twice.move('crank', { by: 800 }).admitted).toBe(800);
    expect(twice.state().crank).toBe(1000);
    expect(once.state().crank).toBe(300);
    // The clip is read ONCE per request: that is the clocked quantum
    // (ADR-126's own rejected alternative), and it is behaviour rather
    // than a rounding difference.
    expect(once.state()).not.toEqual(twice.state());
  });
});

// ---------------------------------------------------------------------
// HALTS, piece by piece (the framework's design section 11): a stop
// halts the signals its level reads, never the clock; the run goes on,
// and a later stop may halt another signal in the same run. On the
// corpus's documents of signals and runs.
// ---------------------------------------------------------------------

const signalled = JSON.parse(readFileSync(
  new URL('../clocked-corpus.json', import.meta.url), 'utf8')) as {
    machines: Machine[];
  };

function signalledMachine(name: string,
                          edit: (document: Record<string, unknown>) => void
                            = () => undefined) {
  const entry = signalled.machines.find((one) => one.name === name) as Machine;
  const document = JSON.parse(JSON.stringify(entry.document)) as
    Record<string, unknown>;
  edit(document);
  const url = `clocked-corpus.json#${name}`;
  return clockedMachine(loadClocked(
    document as unknown as ClockedDocument, url,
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
  "version": 8,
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
  "clocked": {
    "identity": "a165bed2f876120ce5ed6a1d4e5c979827fd416ba5e60e536b4c24e2e19fc87b",
    "clock": null,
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
    }
  }
};

describe('a bound\'s level crossed more often than the maximum', () => {
  it('halts the signal at the bound over a second, never refuses it', () => {
    const copy = JSON.parse(JSON.stringify(CHATTERING)) as Manifest;
    const machine = clockedMachine(loadClocked(
      copy as unknown as ClockedDocument, 'chattering.json',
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
