/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The EVENT SOLVE (OpenSpec `execute-the-commit`, design §6, mirroring
// `simulation/clocked.py`'s `Committing.next_event` and `_located`).
//
// The corpus pins the whole of it against the producer's own numbers;
// what is pinned HERE is each rule of the solve on its own, so a
// disagreement names the rule rather than a machine.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import { nextAfter } from './primitives';
import type { Manifest } from '../types';
import { loadClocked } from './document';
import type { ClockedDocument, LoadedMachine } from './document';
import { nextEvent } from './events';
import { clockedMachine } from './machine';

function machineOf(clocked: Record<string, unknown>,
                   drivers: Record<string, unknown>,
                   states: Record<string, unknown>): LoadedMachine {
  const document = {
    format: 'machinome-export',
    version: 17,
    drivers,
    states,
    instructions: {},
    bindings: [],
    machine: {
      identity: 'hand-written',
      clock: 'time',
      own: '_own',
      bounds: [],
      limits: { crossing_tolerance: 1e-12, max_crossings: 1000 },
      rates: [],
      plays: [],
      ...clocked,
    },
  };
  const url = 'hand.json';
  return loadClocked(document as unknown as ClockedDocument, url,
                     bindingTable(document as unknown as Manifest, url));
}

const FREE = { default: 0, range: null, unit: null, dtype: null, scale: null };
const COUNT = {
  default: 0, range: null, unit: null, dtype: 'int', scale: null,
};

function stepper(primitive: string, level: string,
                 shape = 'affine'): LoadedMachine {
  return machineOf({
    commits: [{
      sources: ['x', 'n'],
      targets: ['n'],
      at: { primitive, level },
      law: ['(n + 1)'],
      shapes: { x: shape },
      description: '(x, n) commits n',
      stated_by: 'Hand',
    }],
  }, { x: FREE }, { n: COUNT });
}

describe('where a committing relation fires on one path', () => {
  it('takes BOTH ends of the path: a request ENDING exactly on a surface '
     + 'has reached it', () => {
    const machine = stepper('floor', '(x / 360.0)');
    // `move('x', by=360)` with `at = floor(x / 360)` IS one stroke.
    const found = nextEvent(machine, machine.commits[0], { x: 0, n: 0 }, 'x',
                            0, 360, 0 + 360);
    expect(found).not.toBeNull();
    expect((found as { landing: number }).landing).toBe(360);
    expect((found as { where: number }).where).toBe(1);
  });

  it('lands on the FAR side, which for a STRICT surface is the next '
     + 'representable value', () => {
    const machine = stepper('>', '(x - 1.0)');
    const found = nextEvent(machine, machine.commits[0], { x: 0, n: 0 }, 'x',
                            0, 2, 0 + 2);
    // `x > 1` is false AT 1 and true one representable value beyond it.
    expect((found as { landing: number }).landing)
      .toBe(nextAfter(1, Infinity));
  });

  it('leaves a strict surface reached EXACTLY AT THE ENDPOINT to the next '
     + 'request (closure 1)', () => {
    const machine = stepper('>', '(x - 1.0)');
    // The landing lies BEYOND this request's endpoint, so the crossing
    // belongs to the request whose PATH CONTAINS its landing.
    expect(nextEvent(machine, machine.commits[0], { x: 0, n: 0 }, 'x', 0, 1, 0 + 1))
      .toBeNull();
    // ... and the request that BEGINS on it takes it at fraction zero.
    const next = nextEvent(machine, machine.commits[0], { x: 1, n: 0 }, 'x',
                           1, 1, 1 + 1);
    expect((next as { where: number }).where).toBe(0);
    expect((next as { landing: number }).landing)
      .toBe(nextAfter(1, Infinity));
  });

  it('fires NOTHING for a request resuming from its own landing', () => {
    const machine = stepper('floor', '(x / 360.0)');
    // The path begins ON the surface and the next representable value
    // reads the SAME branch: the machine already stands on the far side.
    expect(nextEvent(machine, machine.commits[0], { x: 360, n: 1 }, 'x', 360,
                     360, 360 + 360)).not.toBeNull();
    const resumed = nextEvent(machine, machine.commits[0], { x: 360, n: 1 },
                              'x', 360, 10, 360 + 10);
    expect(resumed).toBeNull();
  });

  it('fires only RISING steps, read AT THE LANDING', () => {
    const machine = stepper('floor', '(x / 360.0)');
    // Dragging backwards crosses the same surfaces the other way, and
    // `floor` FALLS there: nothing fires.
    expect(nextEvent(machine, machine.commits[0], { x: 720, n: 2 }, 'x', 720,
                     -400, 720 + -400)).toBeNull();
    // A mechanism that commits on the other edge negates its own level.
    const other = stepper('floor', '((0.0 - x) / 360.0)');
    expect(nextEvent(other, other.commits[0], { x: 720, n: 2 }, 'x', 720,
                     -400, 720 + -400)).not.toBeNull();
  });

  it('adds the path\'s OWN opening surface when the level starts on one',
     () => {
    const machine = stepper('>=', '(x - 0.0)');
    // `x >= 0` is already 1 at x = 0, so the level starts ON its one
    // surface and the request resuming from it takes nothing...
    expect(nextEvent(machine, machine.commits[0], { x: 0, n: 0 }, 'x', 0, 5, 0 + 5))
      .toBeNull();
    // ... while a request arriving from below fires at the surface
    // itself, a NON-STRICT comparison landing on the threshold.
    const arriving = nextEvent(machine, machine.commits[0], { x: -5, n: 0 },
                               'x', -5, 5, -5 + 5);
    expect((arriving as { landing: number }).landing).toBe(0);
  });

  it('finds EVERY surface of an affine level, and reports the first', () => {
    const machine = stepper('floor', '(x / 360.0)');
    // Three tooth windows in one request: the first is reported and the
    // caller resumes from its landing, which is what makes a crank
    // passing three windows commit three strokes rather than one.
    const found = nextEvent(machine, machine.commits[0], { x: 0, n: 0 }, 'x',
                            0, 1100, 0 + 1100);
    expect((found as { landing: number }).landing).toBe(360);
  });

  it('cuts a KINKED level at its own breakpoints', () => {
    // The SHAPE is READ, never re-derived: the document publishes
    // `kinked` and the solve cuts at the breakpoint because of it.
    const machine = stepper('floor', 'abs((x - 5.0))', 'kinked');
    expect(machine.commits[0].jumps.get('x')?.shape).toBe('kinked');
    // `floor(|x - 5|)` falls to zero at x = 5 and rises again: the
    // breakpoint is inside the path, and the piece after it carries its
    // own surfaces.
    const found = nextEvent(machine, machine.commits[0], { x: 0, n: 0 }, 'x',
                            0, 12, 0 + 12);
    expect(found).not.toBeNull();
    // Rising on the way DOWN to the kink is impossible -- |x-5| falls --
    // so the first rising step is on the far side of it, at x = 6.
    expect((found as { landing: number }).landing).toBe(6);
  });

  it('is not examined at all for an input its `shapes` does not name', () => {
    const machine = stepper('floor', '(x / 360.0)');
    expect(machine.commits[0].jumps.has('y')).toBe(false);
    expect(nextEvent(machine, machine.commits[0], { x: 0, n: 0 }, 'y', 0,
                     1000, 0 + 1000)).toBeNull();
  });

  it('locates nothing on a zero-length path', () => {
    const machine = stepper('floor', '(x / 360.0)');
    expect(nextEvent(machine, machine.commits[0], { x: 0, n: 0 }, 'x', 0, 0, 0 + 0))
      .toBeNull();
  });
});

// ---------------------------------------------------------------------
// The two corrections of 19 December 2026, on today's request (the
// framework's design section 7). Each machine is the corpus's own.
// ---------------------------------------------------------------------

const corpus = JSON.parse(readFileSync(
  new URL('../clocked-corpus.json', import.meta.url), 'utf8')) as {
    machines: { name: string; document: Record<string, unknown> }[];
  };

function corpusMachine(name: string) {
  const found = corpus.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  const document = JSON.parse(JSON.stringify(found.document)) as Manifest;
  const url = `clocked-corpus.json#${name}`;
  return clockedMachine(loadClocked(document as unknown as ClockedDocument,
                                    url, bindingTable(document, url)));
}

describe('the branch before a crossing is read where the path resumed', () => {
  it('fires a crossing a few representable values past the start', () => {
    // `Teeth`: `floor(crank / 36)`. 251.99999999999997 stands just short
    // of the seventh tooth's surface, which the next request crosses a few
    // ulps past its start: read at the midpoint between the start and the
    // crossing, the branch before was already the far one and the tooth
    // was lost (6 teeth where 251 then 255 gives 7).
    const machine = corpusMachine('Teeth');
    machine.signal('crank', { to: 251.99999999999997 });
    machine.run(1);
    expect(machine.state().teeth).toBe(6);
    machine.signal('crank', { to: 254.99999999999997 });
    const ran = machine.run(1);
    expect(ran.commits.map((one) => one.signals.crank)).toEqual([252]);
    expect(machine.state().teeth).toBe(7);
  });
});

describe('the next event is the one whose landing comes first', () => {
  it('fires two landings in the opposite order to their solved fractions, '
     + 'in landing order', () => {
    // `LandingOrder`: `floor(crank * (1/13))`, declared first, lands at
    // 13.0; `crank >= 12.999999999999998`, declared second, lands one
    // representable value before it but is solved at a larger fraction.
    // Chosen by fraction the floor fires first, the comparison's surface
    // is left behind and lost.
    const machine = corpusMachine('LandingOrder');
    machine.signal('crank', { to: 14 });
    const ran = machine.run(1);
    expect(ran.commits.map((one) => one.signals.crank))
      .toEqual([12.999999999999998, 13]);
    expect(machine.state().a).toBe(1);
    expect(machine.state().b).toBe(11);
  });
});

// ---------------------------------------------------------------------
// A run is never refused for being long (ruling 20, the framework's task
// 3.15). The documents are the framework's own fixtures (`Endless` of
// `tests/test_machine_solver.py`, `Refiring` of
// `tests/machine_project/refiring.py`), published by its corpus
// generator's `document_of`.
// ---------------------------------------------------------------------

const ENDLESS = {
 "format": "machinome-export",
 "version": 17,
 "drivers": {
  "crank": {
   "default": 0.0,
   "range": null,
   "unit": "deg",
   "dtype": null,
   "scale": null
  }
 },
 "states": {
  "value": {
   "default": 0,
   "range": null,
   "unit": null,
   "dtype": "int",
   "scale": null
  }
 },
 "instructions": {},
 "machine": {
  "identity": "d94ca240acee6e4fbc280aadccb310fe0d14f13800f68ff0850eb3ab24cd4157",
  "clock": "time",
  "own": "_own",
  "commits": [
   {
    "sources": [
     "crank",
     "value"
    ],
    "targets": [
     "value"
    ],
    "at": {
     "primitive": "floor",
     "level": "(crank / 360)"
    },
    "law": [
     "(value + 1)"
    ],
    "shapes": {
     "crank": "affine"
    },
    "description": "(crank, value) commits value",
    "stated_by": "Endless"
   }
  ],
  "bounds": [],
  "limits": {
   "crossing_tolerance": 1e-12,
   "max_crossings": 1000
  },
  "rates": [],
  "plays": []
 },
 "root": {
  "name": "Endless",
  "type": "AssemblyNode",
  "color": null,
  "operations": [],
  "children": [
   {
    "name": "face",
    "type": "LeafNode",
    "color": null,
    "operations": [
     [
      "r",
      "value",
      [
       0,
       0,
       1
      ]
     ]
    ]
   }
  ]
 }
};

const REFIRING = {
 "format": "machinome-export",
 "version": 17,
 "drivers": {
  "crank": {
   "default": 0.0,
   "range": null,
   "unit": "deg",
   "dtype": null,
   "scale": null
  }
 },
 "states": {
  "mark": {
   "default": 0.0,
   "range": null,
   "unit": null,
   "dtype": null,
   "scale": null
  }
 },
 "instructions": {},
 "machine": {
  "identity": "33484b97d51815875f84fef3d3f1fd17746331262f30ff7858b6fa448943da0f",
  "clock": "time",
  "own": "_own",
  "commits": [
   {
    "sources": [
     "crank",
     "mark"
    ],
    "targets": [
     "mark"
    ],
    "at": {
     "primitive": ">",
     "level": "(crank - mark)"
    },
    "law": [
     "crank"
    ],
    "shapes": {
     "crank": "affine"
    },
    "description": "(crank, mark) commits mark",
    "stated_by": "Refiring"
   }
  ],
  "bounds": [],
  "limits": {
   "crossing_tolerance": 1e-12,
   "max_crossings": 1000
  },
  "rates": [],
  "plays": []
 },
 "root": {
  "name": "Refiring",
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
      "mark",
      [
       0,
       0,
       1
      ]
     ]
    ]
   }
  ]
 }
};

function published(document: Record<string, unknown>, url: string) {
  const copy = JSON.parse(JSON.stringify(document)) as Manifest;
  return clockedMachine(loadClocked(copy as unknown as ClockedDocument, url,
                                    bindingTable(copy, url)));
}

describe('a run is never refused for being long', () => {
  it('commits 1001 events of a crank signalled 1001 turns over one second',
     () => {
    const machine = published(ENDLESS, 'endless.json');
    machine.signal('crank', { by: 360 * 1001 });
    const ran = machine.run(1);
    expect(ran.commits).toHaveLength(1001);
    expect(machine.state().value).toBe(1001);
    expect(machine.state().crank).toBe(360 * 1001);
  });

  it('refuses a relation that fires again as soon as it has fired, naming '
     + 'it and the maximum and saying what the machine does, nothing '
     + 'committed', () => {
    // `crank > mark`, writing `mark = crank`: each event sets its own
    // surface where it fired, and the next representable crank fires it
    // again. From 1 by a millionth of a millionth: some 4500 events, one
    // an ulp, with no time between them that a surface could fill.
    const machine = published(REFIRING, 'refiring.json');
    machine.restore({ identity: machine.identity(),
                      bank: { crank: 1, mark: 1, time: 0 } });
    const before = machine.snapshot();
    machine.signal('crank', { by: 1e-12 });
    let caught: { kind?: string; message?: string } | null = null;
    try {
      machine.run(1);
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught?.kind).toBe('TooManyEvents');
    expect(caught?.message).toContain('(crank, mark) commits mark');
    expect(caught?.message).toContain('1000');
    expect(caught?.message).toContain('never settles');
    expect(caught?.message).not.toMatch(/split|shorter/i);
    expect(machine.snapshot()).toEqual(before);
  });

  it('refuses a signal of zero duration across more surfaces of one '
     + 'relation than the maximum, naming the input and saying to give it a '
     + 'duration', () => {
    const machine = published(ENDLESS, 'endless.json');
    machine.signal('crank', { by: 360 * 1001, duration: 0 });
    let caught: { kind?: string; message?: string } | null = null;
    try {
      machine.run(1);
    } catch (error) {
      caught = error as { kind?: string; message?: string };
    }
    expect(caught?.kind).toBe('TooManyEvents');
    expect(caught?.message).toContain('\'crank\'');
    expect(caught?.message).toContain('Give the signal a duration');
    expect(caught?.message).not.toMatch(/split|shorter/i);
    expect(machine.state()).toEqual({ crank: 0, value: 0, time: 0 });
  });
});
