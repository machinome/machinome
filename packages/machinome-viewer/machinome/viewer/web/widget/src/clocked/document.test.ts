/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Reading a version 8 document, and refusing one BY NAME (OpenSpec
// `execute-the-commit`, design §1, §2, §7, §8).
//
// The documents under test are the corpus's OWN -- the producer's, not
// hand-written -- so what is read here is what the framework publishes,
// and a doctored copy of one is what each refusal is proved on.

import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bindingTable } from '../bindings';
import type { Manifest } from '../types';
import { loadClocked } from './document';
import type { ClockedDocument } from './document';

interface CorpusMachine {
  name: string;
  document: Record<string, unknown>;
}

const fixture = JSON.parse(readFileSync(
  new URL('../clocked-corpus.json', import.meta.url), 'utf8')) as {
    machines: CorpusMachine[];
  };

function documentOf(name: string): Record<string, unknown> {
  const found = fixture.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  return JSON.parse(JSON.stringify(found.document));
}

function load(document: Record<string, unknown>, url = 'machine.json') {
  const manifest = document as unknown as Manifest;
  return loadClocked(document as unknown as ClockedDocument, url,
                     bindingTable(manifest, url));
}

function refusal(document: Record<string, unknown>): string {
  try {
    load(document);
  } catch (error) {
    return (error as Error).message;
  }
  throw new Error('the document was not refused');
}

describe('a version 8 document is read field by field', () => {
  it('reads the machine\'s identity, clock and reserved own-name', () => {
    const machine = load(documentOf('Calculator'));
    expect(machine.identity).toBe(
      (documentOf('Calculator').machine as { identity: string }).identity);
    expect(machine.clock).toBe(null);
    expect(machine.own).toBe('_own');
    expect(load(documentOf('Regulator')).clock).toBe('time');
  });

  it('DERIVES the bank\'s id order: drivers, then states, then the clock',
     () => {
       // ADR-128 §4 publishes no `coordinates` table, because every
       // number a clocked bank holds is already in the document. Every
       // bank holds the clock, a document declaring none included.
       expect(load(documentOf('Calculator')).order).toEqual([
         'crank', 'feed', 'operand', 'ring', 'setting',
         'halved', 'w0.digit', 'w1.digit', 'w2.digit', 'w3.digit', 'time',
       ]);
       expect(load(documentOf('Regulator')).order)
         .toEqual(['engaged', 'gravity', 'count', 'time']);
     });

  it('banks every declaration at its default, and the clock at zero', () => {
    const machine = load(documentOf('Calculator'));
    expect(machine.initial).toEqual({
      crank: 0, feed: 0, operand: 1, ring: 0, setting: 0,
      halved: 0, 'w0.digit': 0, 'w1.digit': 0, 'w2.digit': 0, 'w3.digit': 0,
      time: 0,
    });
    expect(load(documentOf('Regulator')).initial.time).toBe(0);
  });

  it('reads `states` as a SECOND driver table, five fields and all', () => {
    const machine = load(documentOf('Calculator'));
    expect(machine.states['w0.digit']).toEqual({
      default: 0, range: [0, 9], unit: null, dtype: 'int', scale: null,
    });
    expect(machine.drivers.operand).toEqual({
      default: 1, range: [0, 9], unit: null, dtype: 'int', scale: null,
    });
    // A STATE is never a handle: the split IS the handle rule.
    expect(Object.keys(machine.drivers))
      .not.toContain('w0.digit');
  });

  it('reads each commit: sources, targets, the event level and the law',
     () => {
       const machine = load(documentOf('Counter'));
       expect(machine.commits).toHaveLength(1);
       const [commit] = machine.commits;
       expect(commit.sources).toEqual(['crank', 'units', 'tens']);
       expect(commit.targets).toEqual(['units', 'tens']);
       expect(commit.primitive).toBe('floor');
       expect(commit.level).toBe('(crank / 360)');
       expect(commit.law).toHaveLength(2);
       expect(commit.description)
         .toBe('(crank, units, tens) commits (units, tens)');
       expect(commit.statedBy).toBe('Counter');
       // `shapes` names the ONE input that can move this level, and that
       // is what `moves_with` answers.
       expect([...commit.jumps.keys()]).toEqual(['crank']);
       expect(commit.jumps.get('crank')?.affine).toBe(true);
     });

  it('reads each bound, and forms the LEVEL itself by subtraction', () => {
    const machine = load(documentOf('Pawl'));
    expect(machine.bounds).toHaveLength(1);
    const [bound] = machine.bounds;
    expect(bound.coordinate).toBe('crank_dial.turn');
    expect(bound.side).toBe('low');
    expect(bound.unit).toBe('deg');
    expect(bound.chain).toBe('crank');
    expect(bound.bound).toBe('(6.0 * floor(_b6))');
    // The low side is `bound - value`; the published SKELETON is that
    // same level with the jump nodes replaced by placeholders.
    expect(bound.level).toBe('((6.0 * floor(_b6)) - crank)');
    expect(bound.plan?.skeleton).toBe('((6.0 * _j0) - crank)');
    expect(bound.node).toBe('Dial');
    expect(bound.joint).toBe('turn');
    // The level's own bank ids, closed over the bindings table.
    expect(bound.names).toEqual(['crank']);
    expect(bound.chainNames).toEqual(['crank']);
  });

  it('reads a bound stated as a plain NUMBER', () => {
    const machine = load(documentOf('Stroke'));
    const high = machine.bounds.find((one) => one.side === 'high');
    expect(high?.bound).toBe('9');
    expect(high?.level).toBe('(lift - 9)');
  });

  it('admits `constant` in a BOUND\'s shapes, where a commit\'s publishes '
     + 'only affine and kinked', () => {
       // `Calculator`'s freeze: the crank moves the level only THROUGH
       // its jumps, so the level itself is constant in it.
       const machine = load(documentOf('Calculator'));
       const freeze = machine.bounds.find(
         (one) => one.coordinate === 'knob.travel' && one.side === 'low');
       expect(freeze?.plans.get('crank')?.shape).toBe('constant');
       expect(freeze?.plans.get('setting')?.shape).toBe('affine');
       expect(freeze?.plans.get('crank')?.plan.jumps.map((one) => one.shape))
         .toEqual(['affine', 'affine']);
       expect(freeze?.plans.get('setting')?.plan.jumps.map(
         (one) => one.shape)).toEqual(['constant', 'constant']);
     });

  it('leaves a constraint no driver moves out of the clip entirely', () => {
    // `Decorative` and `Untouchable` publish a numeric `value` with
    // `shapes: {}`: constant along every path, examined only at the end
    // of a request.
    for (const name of ['Decorative', 'Untouchable']) {
      const machine = load(documentOf(name));
      for (const bound of machine.bounds) expect(bound.plans.size).toBe(0);
    }
  });

  it('loads every machine of the corpus', () => {
    for (const entry of fixture.machines) {
      expect(() => load(documentOf(entry.name)), entry.name).not.toThrow();
    }
  });

  it('never reaches a SAMPLED level: every published shape is constant, '
     + 'affine or kinked', () => {
       // The clocked limits carry no sampling resolution and no
       // bisection round count, because a clocked level is SOLVED. This
       // is the structural claim that makes that safe.
       for (const entry of fixture.machines) {
         const machine = load(documentOf(entry.name));
         expect(Number.isNaN(machine.limits.subdivisions), entry.name)
           .toBe(true);
         expect(Number.isNaN(machine.limits.bisectionRounds), entry.name)
           .toBe(true);
         for (const commit of machine.commits) {
           for (const jump of commit.jumps.values()) {
             expect(['affine', 'kinked'], entry.name).toContain(jump.shape);
           }
         }
         for (const bound of machine.bounds) {
           for (const plan of bound.plans.values()) {
             expect(['constant', 'affine', 'kinked'], entry.name)
               .toContain(plan.shape);
             for (const jump of plan.plan.jumps) {
               expect(['constant', 'affine', 'kinked'], entry.name)
                 .toContain(jump.shape);
             }
           }
         }
       }
     });

  it('reads the two limits the solve is defined by', () => {
    const machine = load(documentOf('Counter'));
    expect(machine.limits.crossingTolerance).toBe(1e-12);
    expect(machine.limits.maxCrossings).toBe(1000);
  });
});

describe('a clocked machine this viewer cannot execute is refused by name',
         () => {
           it('when the document carries no `machine` object', () => {
             const document = documentOf('Counter');
             delete document.machine;
             expect(refusal(document))
               .toContain('carries no `machine` object');
           });

           it('when it carries BOTH a program and a machine object', () => {
             const document = documentOf('Counter');
             document.program = {};
             expect(refusal(document)).toContain('which is two machines');
           });

           it('when the identity, clock or own-name is mistyped', () => {
             for (const [key, value, said] of [
               ['identity', 7, '`machine.identity`'],
               ['clock', 7, '`machine.clock`'],
               ['own', null, '`machine.own`'],
             ] as [string, unknown, string][]) {
               const document = documentOf('Counter');
               (document.machine as Record<string, unknown>)[key] = value;
               expect(refusal(document)).toContain(said);
             }
           });

           it('when an `at.primitive` is outside the kinds an event may be '
              + 'stated with', () => {
                const document = documentOf('Counter');
                const commits = (document.machine as { commits: unknown[] })
                  .commits;
                ((commits[0] as { at: Record<string, unknown> }).at)
                  .primitive = '%';
                const said = refusal(document);
                expect(said).toContain('at.primitive is "%"');
                expect(said).toContain('floor, ceil, sign');
              });

           it('when a commit `shapes` value is neither affine nor kinked',
              () => {
                const document = documentOf('Counter');
                const commits = (document.machine as { commits: unknown[] })
                  .commits;
                (commits[0] as { shapes: Record<string, unknown> })
                  .shapes.crank = 'constant';
                expect(refusal(document))
                  .toContain('shapes.crank is "constant"');
              });

           it('when `law` is not aligned with `targets`', () => {
             const document = documentOf('Counter');
             const commits = (document.machine as { commits: unknown[] })
               .commits;
             (commits[0] as { law: string[] }).law = ['(units + 1)'];
             expect(refusal(document))
               .toContain('1 expressions for 2 targets');
           });

           it('when a commit target is not a declared state', () => {
             const document = documentOf('Counter');
             const commits = (document.machine as { commits: unknown[] })
               .commits;
             (commits[0] as { targets: string[] }).targets = ['crank', 'tens'];
             expect(refusal(document))
               .toContain('which is not a declared state');
           });

           it('when a bound is missing a key, or its side is neither low '
              + 'nor high', () => {
                const document = documentOf('Pawl');
                const bounds = (document.machine as { bounds: unknown[] })
                  .bounds;
                const kept = JSON.parse(JSON.stringify(bounds[0]));
                delete (bounds[0] as Record<string, unknown>).coordinate;
                expect(refusal(document)).toContain('.coordinate is');
                bounds[0] = kept;
                (bounds[0] as Record<string, unknown>).side = 'middle';
                expect(refusal(document)).toContain('.side is "middle"');
              });

           it('when a bound\'s plan is malformed', () => {
             const document = documentOf('Pawl');
             const bounds = (document.machine as { bounds: unknown[] }).bounds;
             const plan = (bounds[0] as { plan: { jumps: unknown[] } }).plan;
             (plan.jumps[0] as Record<string, unknown>).primitive = 'wobble';
             expect(refusal(document))
               .toContain('plan.jumps[0].primitive is "wobble"');
           });

           it('when a bound\'s per-input shape is outside the three', () => {
             const document = documentOf('Pawl');
             const bounds = (document.machine as { bounds: unknown[] }).bounds;
             const shapes = (bounds[0] as { shapes: Record<string, unknown> })
               .shapes;
             (shapes.crank as Record<string, unknown>).level = 'curved';
             expect(refusal(document))
               .toContain('shapes.crank.level is "curved"');
           });

           it('when a bound\'s per-input jump shapes are not one per jump',
              () => {
                const document = documentOf('Pawl');
                const bounds = (document.machine as { bounds: unknown[] })
                  .bounds;
                const entry = bounds[0] as {
                  shapes: Record<string, unknown>;
                };
                const shapes = entry.shapes;
                (shapes.crank as Record<string, unknown>).jumps = [];
                expect(refusal(document))
                  .toContain('not one shape for each of the plan\'s 1 jumps');
              });

           it('when a `states` entry is not a declaration', () => {
             const document = documentOf('Counter');
             (document.states as Record<string, unknown>).tens = 3;
             expect(refusal(document)).toContain('`states.tens` is 3');
           });

           it('when a state declares a dtype this viewer does not read',
              () => {
                const document = documentOf('Counter');
                ((document.states as Record<string, Record<string, unknown>>)
                  .tens).dtype = 'decimal';
                expect(refusal(document))
                  .toContain('`states.tens.dtype` is "decimal"');
              });

           it('when an id is declared both as a driver and as a state', () => {
             const document = documentOf('Counter');
             (document.drivers as Record<string, unknown>).tens =
               (document.states as Record<string, unknown>).tens;
             expect(refusal(document))
               .toContain('is declared both as a driver and as a state');
           });

           it('when the clock collides with a declared id', () => {
             // Every machine banks its clock as `time`, so a driver of
             // that name collides whether or not a clock is declared.
             const document = documentOf('Counter');
             const drivers = document.drivers as Record<string, unknown>;
             drivers.time = drivers.crank;
             expect(refusal(document))
               .toContain('it declares a driver or a state "time"');
           });

           it('when the document declares a clock other than `time`', () => {
             const document = documentOf('Counter');
             (document.machine as Record<string, unknown>).clock = 'crank';
             expect(refusal(document))
               .toContain('a machine\'s clock is banked as "time"');
           });

           it('when an expression names an identifier nothing declares',
              () => {
                const document = documentOf('Counter');
                const commits = (document.machine as { commits: unknown[] })
                  .commits;
                ((commits[0] as { at: Record<string, unknown> }).at).level =
                  '(handle / 360)';
                expect(refusal(document))
                  .toContain('reads "handle", which this machine declares '
                             + 'nowhere');
              });

           it('when a constraint\'s VALUE follows the clock', () => {
             // The producer cannot write one: `compile_bounds` builds its
             // chains over the drivers and the states and NOT the clock,
             // and `_over_the_bank` refuses any free name that survives a
             // composed chain and is not a bank id
             // (`clocked.py:1368-1377, 1448-1487`). The consumer must not
             // be silently wider than the producer.
             const document = documentOf('Lift');
             const bounds = (document.machine as { bounds: unknown[] }).bounds;
             (bounds[0] as Record<string, unknown>).value = '(lift + time)';
             const said = refusal(document);
             expect(said).toContain('bounds[0]');
             expect(said).toContain('.value');
             expect(said).toContain('"time"');
             expect(said).toContain("this machine's CLOCK");
             expect(said).toContain('a stop is compiled over the bank');
           });

           it('when a constraint\'s BOUND follows the clock', () => {
             const document = documentOf('Lift');
             const bounds = (document.machine as { bounds: unknown[] }).bounds;
             (bounds[1] as Record<string, unknown>).bound = '(9.0 + time)';
             const said = refusal(document);
             expect(said).toContain('bounds[1]');
             expect(said).toContain('.bound');
             expect(said).toContain('"time"');
             expect(said).toContain("this machine's CLOCK");
           });

           it('when a constraint\'s SHAPES name the clock as an input that '
              + 'can move it', () => {
                const document = documentOf('Lift');
                const bounds = (document.machine as { bounds: unknown[] })
                  .bounds;
                const shapes = (bounds[0] as {
                  shapes: Record<string, unknown>;
                }).shapes;
                shapes.time = { level: 'affine', jumps: [] };
                const said = refusal(document);
                expect(said).toContain('bounds[0]');
                expect(said).toContain('shapes names "time"');
                expect(said).toContain("this machine's CLOCK");
              });

           it('and says so of the clock even where the level READS it '
              + 'through a binding', () => {
                // `declaredNames` is NOT narrowed: the clock stays a legal
                // name in a commit's level, in a commit's law and in the
                // tree's own pose expressions. The refusal belongs where
                // the fact is -- a CONSTRAINT's chain.
                const machine = load(documentOf('Regulator'));
                expect(machine.declaredNames.has('time')).toBe(true);
                expect(machine.commits[0].reads).toContain('time');
              });

           it('when a limit is missing or not finite', () => {
             const document = documentOf('Counter');
             (document.machine as { limits: Record<string, unknown> })
               .limits.max_crossings = null;
             expect(refusal(document))
               .toContain('`machine.limits.max_crossings` is null');
           });
         });

// ---------------------------------------------------------------------
// Task 3.3: the guard refuses NOTHING the producer writes.
// ---------------------------------------------------------------------

describe('the producer\'s own corpus passes the clock guard', () => {
  it('publishes no `bounds` entry naming the clock, anywhere, in any of '
     + 'the corpus\'s machines', () => {
    let bounded = 0;
    for (const entry of fixture.machines) {
      const clocked = entry.document.machine as {
        clock: string | null;
        bounds: Record<string, unknown>[];
      };
      const clock = clocked.clock;
      if (clock === null) continue;
      for (const bound of clocked.bounds) {
        bounded += 1;
        expect(JSON.stringify(bound.value), entry.name).not.toContain(clock);
        expect(JSON.stringify(bound.bound), entry.name).not.toContain(clock);
        expect(JSON.stringify(bound.plan), entry.name).not.toContain(clock);
        expect(Object.keys(bound.shapes as Record<string, unknown>),
               entry.name).not.toContain(clock);
      }
      // And the whole document still loads.
      expect(() => load(JSON.parse(JSON.stringify(entry.document))))
        .not.toThrow();
    }
    // Every machine banks the clock, so every bound of the corpus is
    // checked: thirty-seven of them.
    expect(bounded).toBe(37);
  });
});

// ---------------------------------------------------------------------
// An INSTRUCTION this viewer could not play, refused at LOAD (OpenSpec
// `play-the-instruction`, design §10).
//
// The producer's own compile refuses every one of these before a
// document exists, so a document carrying one is not a document with a
// quirk: it is one this viewer cannot trust to say what a press means.
// Refusing here keeps the invariant the producer bought -- every
// instruction a loaded version 8 document carries is one a maker may
// press -- so the chrome needs no arity logic.
// ---------------------------------------------------------------------

/** `Calculator`'s own document with ONE instruction, as given. */
function withInstruction(entry: Record<string, unknown>):
Record<string, unknown> {
  const document = documentOf('Calculator');
  document.instructions = { Play: entry };
  return document;
}

describe('an instruction this viewer could not play is refused at load',
         () => {
           it('accepts the two the producer publishes', () => {
             const machine = load(documentOf('Calculator'));
             expect(Object.keys(machine.instructions).sort())
               .toEqual(['Set four', 'Stroke']);
             expect(machine.instructions.Stroke)
               .toEqual({ by: { crank: 360 }, duration: 2 });
             expect(machine.instructions['Set four'])
               .toEqual({ targets: { operand: 4 }, duration: 0.5 });
           });

           it('refuses one stating NEITHER a travel nor a target', () => {
             const message = refusal(withInstruction({ duration: 1 }));
             expect(message).toContain('`instructions.Play`');
             expect(message).toContain('exactly one of `by` and `targets`');
           });

           it('refuses one stating BOTH', () => {
             const message = refusal(withInstruction({
               by: { crank: 360 }, targets: { crank: 360 }, duration: 1,
             }));
             expect(message).toContain('`instructions.Play`');
             expect(message).toContain('exactly one of `by` and `targets`');
           });

           it('refuses one naming NO driver', () => {
             const message = refusal(withInstruction({
               by: {}, duration: 1,
             }));
             expect(message).toContain('`instructions.Play`');
             expect(message).toContain('names 0 drivers');
           });

           it('accepts one naming TWO drivers, the signals it sends', () => {
             const machine = load(withInstruction({
               by: { crank: 360, ring: 500 }, duration: 1,
             }));
             expect(machine.instructions.Play)
               .toEqual({ by: { crank: 360, ring: 500 }, duration: 1 });
           });

           it('refuses one naming a STATE', () => {
             const message = refusal(withInstruction({
               targets: { 'w0.digit': 4 }, duration: 1,
             }));
             expect(message).toContain('`instructions.Play`');
             expect(message).toContain('"w0.digit"');
             expect(message).toContain('declared state');
           });

           it('refuses one naming the machine\'s CLOCK', () => {
             const document = documentOf('Regulator');
             document.instructions = { Play: { by: { time: 1 },
                                               duration: 1 } };
             const message = refusal(document);
             expect(message).toContain('`instructions.Play`');
             expect(message).toContain('"time"');
             expect(message).toContain('clock');
           });

           it('refuses one naming an id nothing declares', () => {
             const message = refusal(withInstruction({
               by: { handle: 1 }, duration: 1,
             }));
             expect(message).toContain('`instructions.Play`');
             expect(message).toContain('"handle"');
             expect(message).toContain('declares nowhere');
           });

           it('refuses a travel that is not a finite number', () => {
             for (const amount of [null, 'far', Number.NaN]) {
               const message = refusal(withInstruction({
                 by: { crank: amount }, duration: 1,
               }));
               expect(message).toContain('`instructions.Play`');
               expect(message).toContain('not a finite number');
             }
           });

           it('refuses a duration that is negative, infinite, NaN or not a '
              + 'number', () => {
                for (const duration of [-1, Number.POSITIVE_INFINITY,
                                        Number.NaN, '2', null, undefined]) {
                  const message = refusal(withInstruction({
                    by: { crank: 360 }, duration,
                  }));
                  expect(message).toContain('`instructions.Play.duration`');
                  expect(message).toContain('seconds');
                }
                // ZERO is a duration: it lands the transition at once.
                expect(() => load(withInstruction({
                  by: { crank: 360 }, duration: 0,
                }))).not.toThrow();
              });

           it('leaves every one of the corpus\'s thirty documents loading',
              () => {
                for (const entry of fixture.machines) {
                  expect(() => load(JSON.parse(JSON.stringify(
                    entry.document))), entry.name).not.toThrow();
                }
              });
         });

// ---------------------------------------------------------------------
// The one form: a version 17 document carries its `machine` block on
// every machine, with `rates` and `plays` (the framework's evidence,
// "What the document says, decided in task 4.1"). The documents are the
// framework's corpus as it publishes them, and a fixture of a machine
// with no `State`.
// ---------------------------------------------------------------------

interface OneFormMachine {
  name: string;
  document: Record<string, unknown>;
  script: Record<string, unknown>[];
  requests: { bank: Record<string, number> }[];
}

const oneForm = JSON.parse(readFileSync(
  new URL('../clocked-corpus.json', import.meta.url), 'utf8')) as {
    machines: OneFormMachine[];
  };

function oneFormOf(name: string): OneFormMachine {
  const found = oneForm.machines.find((one) => one.name === name);
  if (found === undefined) throw new Error(`no corpus machine ${name}`);
  return JSON.parse(JSON.stringify(found)) as OneFormMachine;
}

const STATELESS = JSON.parse(readFileSync(new URL(
  '../../../../../../tests/fixtures/state-color/posed/manifest.json',
  import.meta.url), 'utf8')) as Record<string, unknown>;

describe('a version 17 document is read from its `machine` block', () => {
  it('reads a machine with a State and a motor: the block, the rate and '
     + 'the memory it keeps', () => {
    const entry = oneFormOf('SwitchMotor');
    const machine = load(entry.document);
    const block = entry.document.machine as Record<string, unknown>;
    expect(machine.identity).toBe(block.identity);
    expect(machine.own).toBe('_own');
    expect(machine.order).toEqual(['current', 'presses', 'time']);
    expect(machine.memory)
      .toEqual(['_rate0_carried', '_rate0_rate', '_rate0_since']);
    expect(machine.rates.map((rate) => rate.coordinate))
      .toEqual(['shaft.turn']);
    expect(machine.rates[0].memory).toEqual({
      carried: '_rate0_carried', since: '_rate0_since', rate: '_rate0_rate',
      branches: [],
    });
    expect(machine.plays).toEqual([]);
    // The bank the machine rests at, the memory captured there: the
    // corpus's first recorded bank, a signal having moved nothing.
    expect(entry.script[0]).toHaveProperty('signal');
    expect(machine.initial).toEqual(entry.requests[0].bank);
  });

  it('reads a motor with a position and a switch, and a commit reading '
     + 'its part', () => {
    const entry = oneFormOf('MarbleCrank');
    const machine = load(entry.document);
    expect(machine.memory).toEqual(
      ['_rate0_b0', '_rate0_carried', '_rate0_rate', '_rate0_since']);
    expect(machine.rates[0].switches.map((one) => one.branch))
      .toEqual(['_rate0_b0']);
    expect(machine.commits[0].sources).toEqual(['crank.turn', 'turns']);
    expect(entry.script[0]).toHaveProperty('signal');
    expect(machine.initial).toEqual(entry.requests[0].bank);
  });

  it('reads a machine with no State: its block, its commits empty', () => {
    const machine = load(STATELESS);
    expect(STATELESS.version).toBe(17);
    expect(machine.commits).toEqual([]);
    expect(machine.bounds).toEqual([]);
    expect(machine.rates).toEqual([]);
    expect(machine.plays).toEqual([]);
    expect(machine.memory).toEqual([]);
    expect(machine.order).toEqual(
      [...Object.keys(STATELESS.drivers as object), 'time']);
  });

  it('loads every machine of the corpus', () => {
    for (const entry of oneForm.machines) {
      expect(() => load(entry.document), entry.name).not.toThrow();
    }
  });

  it('reads a chain of plays: each link, the input its chain starts from, '
     + 'and its held memory starting where the follower rests', () => {
    const entry = oneFormOf('BoundedTrain');
    const machine = load(entry.document);
    expect(machine.plays.map((play) => [play.source, play.follower,
                                        play.origin, play.held, play.rest]))
      .toEqual([['x', 'y.turn', 'x', '_play0_held', 0],
                ['y.turn', 'z.turn', 'x', '_play1_held', 0]]);
    expect(machine.memory).toEqual(['_play0_held', '_play1_held']);
    expect(machine.order).not.toContain('_play0_held');
    // The bank the machine rests at: the corpus's first recorded bank, a
    // signal having moved nothing.
    expect(entry.script[0]).toHaveProperty('signal');
    expect(machine.initial).toEqual(entry.requests[0].bank);
  });

  it('starts a play\'s held memory at the rest the document publishes, '
     + 'wherever that is', () => {
    const entry = oneFormOf('BoundedTrain');
    const plays = (entry.document.machine as Record<string, unknown>)
      .plays as Record<string, unknown>[];
    plays[0].rest = 5;
    plays[1].rest = -2.5;
    const machine = load(entry.document);
    expect(machine.initial._play0_held).toBe(5);
    expect(machine.initial._play1_held).toBe(-2.5);
  });

  it('names a rate relation, its switch and a play as the document '
     + 'publishes them: as written, and the class that stated each', () => {
    const marble = load(oneFormOf('MarbleCrank').document);
    expect(marble.rates[0].description)
      .toBe('(angle, running) drives crank.turn');
    expect(marble.rates[0].statedBy).toBe('MarbleCrank');
    expect(marble.rates[0].switches[0].written).toBe('(running > 0.5)');
    expect(marble.captures[0].description).toBe(
      '(angle, running) drives crank.turn, its rate switching at '
      + '(running > 0.5)');
    const train = load(oneFormOf('BoundedTrain').document);
    expect(train.plays.map((play) => [play.description, play.statedBy]))
      .toEqual([['(x, y.turn) drives y.turn', 'BoundedTrain'],
                ['(y.turn, z.turn) drives z.turn', 'BoundedTrain']]);
  });

  it('refuses a play whose follower stands outside what its source admits '
     + 'where the machine starts, naming the play as written', () => {
    const fixture = (JSON.parse(readFileSync(
      new URL('./play-fixtures.json', import.meta.url), 'utf8')) as {
        outside: { document: Record<string, unknown>;
                   drivers: Record<string, number>; refused: string };
      }).outside;
    const document = JSON.parse(JSON.stringify(fixture.document)) as
      Record<string, unknown>;
    const drivers = document.drivers as Record<string, { default: number }>;
    for (const [id, value] of Object.entries(fixture.drivers)) {
      drivers[id].default = value;
    }
    // The framework's own refusal of the same machine started there.
    const named = fixture.refused.split(' and its follower')[0];
    expect(named).toBe("(x, y.turn) drives y.turn: its source 'x' stands at "
                       + '100.0');
    const message = refusal(document);
    expect(message).toContain(named.replace(/\.0$/, ''));
    expect(message).toContain("its follower 'y.turn' at 0, outside the "
                              + 'interval [90, 110]');
  });

  it('refuses a play whose source neither an input nor a follower carries, '
     + 'naming the play as written', () => {
    const entry = oneFormOf('BoundedTrain');
    const plays = (entry.document.machine as Record<string, unknown>)
      .plays as Record<string, unknown>[];
    plays[1].source = 'w.turn';
    expect(refusal(entry.document)).toContain(
      "(y.turn, z.turn) drives z.turn: its source 'w.turn' is neither a "
      + 'declared input nor the follower of another play');
  });

  it('refuses a malformed `rates` or `plays` by name', () => {
    const rates = oneFormOf('SwitchMotor').document;
    (rates.machine as Record<string, unknown>).rates = {};
    expect(refusal(rates)).toMatch(/machine\.rates.*not a list/);
    const memory = oneFormOf('SwitchMotor').document;
    const rate = ((memory.machine as Record<string, unknown>).rates as
      Record<string, Record<string, unknown>>[])[0];
    rate.memory.since = 'current';
    expect(refusal(memory)).toMatch(/machine\.rates\[0\].*"current"/);
    const plays = oneFormOf('SwitchMotor').document;
    (plays.machine as Record<string, unknown>).plays = null;
    expect(refusal(plays)).toMatch(/machine\.plays.*not a list/);
    const rest = oneFormOf('BoundedTrain').document;
    delete ((rest.machine as Record<string, unknown>).plays as
      Record<string, unknown>[])[0].rest;
    expect(refusal(rest)).toMatch(/machine\.plays\[0\]`\.rest is undefined, not a finite/);
    const written = oneFormOf('MarbleCrank').document;
    delete (((written.machine as Record<string, unknown>).rates as
      Record<string, Record<string, unknown>[]>[])[0].switches[0]).written;
    expect(refusal(written))
      .toMatch(/machine\.rates\[0\]`\.switches\[0\]\.written is undefined/);
    const description = oneFormOf('SwitchMotor').document;
    delete ((description.machine as Record<string, unknown>).rates as
      Record<string, unknown>[])[0].description;
    expect(refusal(description))
      .toMatch(/machine\.rates\[0\]`\.description is undefined/);
  });
});
