/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The compiled machine, loaded from a document's `machine` block
// (OpenSpec `execute-the-commit`, design §1, §2, §7, §8; machinome
// ADR-125, ADR-126, ADR-128).
//
// Reproduces what machinome's `simulation/executor.py` PUBLISHES, read
// backwards: the `states` table beside `drivers`, the machine's
// identity, its clock name, the reserved own-name every bound reads its
// own coordinate under, one entry per committing relation, one entry per
// (coordinate, side) constraint, and the two limits the solve is defined
// by.
//
// The consumer RECOMPUTES none of what compile time decided. `shapes` is
// read, never re-derived (design §6): `_shape_of` is a hundred lines of
// structural rules and a consumer that classified a level differently
// would cut a kinked path differently and land on a different float.
// What IS derived here is exactly what ADR-128 §4 says is derived: the
// bank's id ORDER (the drivers table's key order, then the states
// table's, then the clock), because every number a bank holds is
// already in the document and publishing a table of them would publish
// something a consumer must be told to ignore.
//
// Every shape this engine cannot execute is refused HERE, when the
// document is loaded, naming the offending key and quoting the source --
// the surface `loadProgram` already refuses a program on.

import { BindingTable } from '../bindings';
import { freeVariables } from '../evaluator';
import { retainedKinkLevels, NodeId, prepare, withExpressions } from
  '../expressions';
import type { KinkLevel, PathShape } from '../expressions';
import { branchOf } from './primitives';
import { evaluateExpression, JUMP_PRIMITIVES } from './primitives';
import type {
  JumpPrimitive, PathHost, ProgramJump, ProgramLimits, ProgramPlan,
} from './primitives';
import type {
  Manifest, ManifestDriver, ManifestInstruction, ManifestNode,
} from '../types';

// ---------------------------------------------------------------------
// The refusals a request can make, and the KINDS the corpus
// pins them by (design §11). The four kinds are the framework's own
// exception class names, so a corpus entry recording `"kind":
// "JointRangeError"` is matched by a field of the error rather than by
// its prose.
// ---------------------------------------------------------------------

export type MachineRefusalKind =
  'TooManyEvents' | 'MachineError' | 'ValueError' | 'JointRangeError';

/** A machine, or a request over one, this viewer refuses. */
export class MachineError extends Error {
  readonly kind: MachineRefusalKind;

  constructor(message: string, kind: MachineRefusalKind = 'MachineError') {
    super(message);
    this.kind = kind;
  }
}

/** One request would cross more surfaces of one relation or one
 * constraint than the machine's own `limits.max_crossings` admits. The
 * request committed nothing. */
export class TooManyEvents extends MachineError {
  constructor(message: string) { super(message, 'TooManyEvents'); }
}

/** Two relations wrote one id at one landing, or a commit computed a
 * value that is not a value a machine can stand at. The request
 * committed nothing. */
export class MachineConflict extends MachineError {
  constructor(message: string) { super(message, 'MachineError'); }
}

/** A COMMIT inside a request carried a compiled coordinate outside its
 * declared bound, judged over the final bank (design §8). The request
 * committed nothing and never posed. */
export class MachineRangeError extends MachineError {
  constructor(message: string) { super(message, 'JointRangeError'); }
}

/** A request this machine has no meaning for: an input it does not
 * declare, a state named as an input, `by` and `to` together or
 * neither, or -- in this build -- a request on the clock. */
export class MachineRequestError extends MachineError {
  constructor(message: string) { super(message, 'ValueError'); }
}

// ---------------------------------------------------------------------
// What the document publishes, as this module holds it
// ---------------------------------------------------------------------

/** One committing relation, compiled against one document
 * (`simulation/executor.py`'s `Committing`). */
export interface LoadedCommit {
  sources: readonly string[];
  /** Every bank id the relation's sources and its event level read,
   * the sources first: what its level is evaluated over. */
  reads: readonly string[];
  targets: readonly string[];
  /** The event level's own jump: its primitive and its published level
   * expression. */
  primitive: JumpPrimitive;
  level: string;
  /** One published expression per target, aligned with `targets`. */
  law: readonly string[];
  /** Per INPUT that can move this level, the jump its events are
   * located on -- typed by the published `shapes` entry and never by a
   * classification made here. An input absent from this map cannot move
   * the level and is not examined for it (`Committing.moves_with`). */
  jumps: ReadonlyMap<string, ProgramJump>;
  description: string;
  statedBy: string;
  /** The inputs the level reads only through what a motor's rate has
   * carried, its `travel`: they move it only as the clock runs, so a
   * piece of no duration does not locate it along them
   * (`Committing.rated`). */
  rated: ReadonlySet<string>;
  /** Whether the level reads the clock itself, and not only through what a
   * motor's rate has carried. No level the framework publishes does. */
  readsClockItself: boolean;
  /** Whether a change of branch EITHER way is an event: true only for
   * the runtime's own relation on a switch of a motor's rate law. */
  either: boolean;
  /** The motor a switch belongs to, and `null` for a published commit.
   * Where such a relation fires, the motor is captured; it writes
   * nothing and is not reported. */
  motor: LoadedRate | null;
  /** The switch as written, where this is the runtime's own relation on
   * a switch, and `null` for a published commit. */
  written: string | null;
}

/** One switch of a motor's rate law, as the document publishes it: its
 * primitive, its level with the part read through where the motor
 * stands, the memory id of the branch it keeps, per input that can move
 * the level its shape, and the switch as written, which a refusal names
 * it by. */
export interface LoadedSwitch {
  primitive: JumpPrimitive;
  level: string;
  branch: string;
  shapes: Readonly<Record<string, PathShape>>;
  written: string;
}

/** One `rate=` relation, as the document's `machine.rates` publishes it
 * (the framework's `_Motor`, read backwards). The part stands at its
 * `position` plus its `travel`, an expression over the bank, the memory
 * and the clock, which the tree already reads: nothing here poses. */
export interface LoadedRate {
  /** The relation's sources in written order, the part among them where
   * the rate switches on it. */
  sources: readonly string[];
  /** The part's qualified id, which no published expression reads. */
  coordinate: string;
  position: string | null;
  /** The rate law, each switch standing as its branch's memory id. */
  rate: string;
  memory: {
    carried: string; since: string; rate: string;
    branches: readonly string[];
  };
  /** What the rate has carried by now: `carried + (time - since) *
   * (rate + <rate>) / 2`, a binding of the document. */
  travel: string;
  switches: readonly LoadedSwitch[];
  /** The rate's shape in each declared input it reads. */
  shapes: Readonly<Record<string, string>>;
  /** The bank ids the rate law reads, its branches excluded
   * (`_Motor.reads`). */
  reads: ReadonlySet<string>;
  /** The bank ids its switches read (`_Motor.switches`). */
  switchReads: ReadonlySet<string>;
  /** The relation as written and the class that stated it: what a
   * refusal names it by. */
  description: string;
  statedBy: string;
  /** The rate law as a refusal shows it, every binding it reads written
   * out. */
  shown: string;
}

/** One `Play(low, high)` relation, as the document's `machine.plays`
 * publishes it (the framework's `_Play`, read backwards). Between two
 * captures the follower stands at `max(source - high, min(held, source -
 * low))`, `held` being where it stood at the last capture; the tree
 * places it by that expression already, so nothing here poses. */
export interface LoadedPlay {
  /** A declared input, or the follower of the play before it in the
   * chain. */
  source: string;
  follower: string;
  low: number;
  high: number;
  /** The memory id `held` is kept under, and where it starts: where the
   * follower stands where the machine is built. */
  held: string;
  rest: number;
  /** The input the chain starts from: a signal on it starts, arrives or
   * is halted where `held` is captured. */
  origin: string;
  /** The follower over the bank: the play's formula, its source composed
   * down the chain to the input. */
  value: string;
  description: string;
  statedBy: string;
}

/** One compiled constraint's plan as ONE moving input sees it
 * (`Bounded.plans`, `Bounded.shapes`, `Bounded.kinks`). */
export interface BoundPlan {
  plan: ProgramPlan;
  /** The SKELETON's shape in this input, as published. */
  shape: PathShape;
  /** The skeleton's kinks, derived from the published skeleton -- `null`
   * unless `shape` is `'kinked'`. */
  kinks: readonly KinkLevel[] | null;
}

/** One side of one bounded coordinate's declared range, as the level a
 * request is clipped against (`simulation/executor.py`'s `Bounded`). */
export interface LoadedBound {
  coordinate: string;
  side: 'low' | 'high';
  unit: string | null;
  /** The published CHAIN: the bounded coordinate composed down to
   * declared drivers and states. */
  chain: string;
  /** The declared bound, with its own coordinate under the reserved
   * own-name and each read already substituted by its own chain. */
  bound: string;
  /** The LEVEL, which the CONSUMER forms: `value - bound` on the high
   * side, `bound - value` on the low (ADR-128 §7, "publishing it as
   * well would publish the bound twice"). */
  level: string;
  /** The published jump plan of that level, or `null` where it carries
   * no jump. */
  plan: ProgramPlan | null;
  /** Per input that can move the level, the plan re-shaped for it. An
   * input absent from this map leaves the level CONSTANT along the
   * path: it is not examined during the clip, and is judged only at the
   * end of the request (`Bounded.moves_with`). */
  plans: ReadonlyMap<string, BoundPlan>;
  /** The bank ids the LEVEL reads, the own-name excluded, sorted. */
  names: readonly string[];
  /** The bank ids the CHAIN reads, sorted. */
  chainNames: readonly string[];
  node: string;
  joint: string;
  description: string;
}

/** A version 8 document's compiled machine, loaded and validated.
 *
 * Satisfies `PathHost`, which is what lets the clip call the run's own
 * `planPartition` and `branchesAt` rather than a second partition. */
export interface LoadedMachine extends PathHost {
  identity: string;
  /** The clock the document declares an elapsed base under, `time`, or
   * `null` where it declares none. Every bank holds `CLOCK` either way;
   * this says only whether a request may move it and whether the panel
   * offers a transport for it. */
  clock: string | null;
  /** The free name every bound reads its own coordinate under, bound for
   * the length of one request. */
  own: string;
  /** The bank's id order, DERIVED (design §2): the drivers table's key
   * order, then the states table's, then the clock, which every bank
   * holds. */
  order: readonly string[];
  drivers: Readonly<Record<string, ManifestDriver>>;
  states: Readonly<Record<string, ManifestDriver>>;
  instructions: Readonly<Record<string, ManifestInstruction>>;
  /** Every id at its published default, and the clock at zero. */
  initial: Readonly<Record<string, number>>;
  commits: readonly LoadedCommit[];
  bounds: readonly LoadedBound[];
  /** Every motor: a part a `rate=` relation moves, and the memory the
   * machine keeps for it in the bank. */
  rates: readonly LoadedRate[];
  /** Every `Play` relation, in the order of its chain. */
  plays: readonly LoadedPlay[];
  /** The runtime's own relations, one per switch of a motor's rate law
   * that an input can move, located beside the commits (`_captures_of`). */
  captures: readonly LoadedCommit[];
  /** The ids of the memory the motors and the plays keep, sorted: in the
   * bank, so a snapshot carries them, and never in what a page reads as
   * the machine's state. */
  memory: readonly string[];
  /** Every id an expression of this document may name: the bank's ids.
   * A plan's branch placeholders are legal only inside that plan. */
  declaredNames: ReadonlySet<string>;
  /** Every branch placeholder, and the plan that binds it. */
  placeholders: ReadonlyMap<string, ProgramPlan>;
  /** Every name a part's position reads -- a pose expression of the
   * document's tree, a part's placement or a flexible part's shape,
   * directly or through a binding -- with the path of the first part, in
   * a depth-first walk, that reads it. A colour is not a position. Read
   * once, at load (the framework's `_position_reads`). */
  positions: ReadonlyMap<string, string>;
  /** Whether anything drawn -- a part's position or a colour's condition --
   * reads the clock itself, and not only through what a motor's rate has
   * carried. Nothing the framework publishes does. */
  showsClockItself: boolean;
}

/** A version 8 document, as far as the machine is concerned. */
export interface MachineDocument extends Omit<Partial<Manifest>, 'version'> {
  version: number;
  states?: unknown;
  machine?: unknown;
  program?: unknown;
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function quoted(value: unknown): string {
  const text = JSON.stringify(value);
  if (text === undefined) return String(value);
  return text.length > 80 ? `${text.slice(0, 80)}…` : text;
}

const PATH_SHAPES: readonly string[] = ['constant', 'affine', 'kinked'];

/** The id every machine banks its clock under, in seconds from 0.0, whether
 * or not its document declares an elapsed base (the framework's
 * `CLOCK_NAME`). */
export const CLOCK = 'time';

/** The jump primitives an EVENT may be stated with (`_EVENT_CALLS` and
 * `_EVENT_OPERATORS`). `%` is deliberately absent: `a % b` is not
 * integer valued, so it is not a level whose steps are events. */
const EVENT_PRIMITIVES: readonly string[] = [
  'floor', 'ceil', 'sign', '<', '<=', '>', '>=', '==', '!=',
];

/** Read `document`'s compiled machine, or refuse it by name.
 *
 * `bindings` is the document's own table, already built and validated:
 * every expression slot below is a STRING naming bank ids and
 * `bindings` entries, exactly as a published program's is, and reaches
 * the same interning the run already uses. */
export function readMachine(document: MachineDocument, sourceUrl: string,
                            bindings: BindingTable): LoadedMachine {
  return withExpressions(() => readMachineScoped(document, sourceUrl, bindings));
}

function readMachineScoped(document: MachineDocument, sourceUrl: string,
                            bindings: BindingTable): LoadedMachine {
  const refuse = (reason: string): never => {
    throw new MachineError(
      `${sourceUrl} carries a machine this viewer cannot ` +
      `execute: ${reason}. Refusing the document rather than running ` +
      'part of a machine it does not understand.');
  };

  // Every machine publishes its block as `machine`, with `rates` and
  // `plays`: the one form.
  const block = 'machine';
  if (document.program !== undefined) {
    refuse('it carries a `program` object as well as a `machine` one, ' +
           'which is two machines; no document of the one form carries a ' +
           '`program`');
  }
  const raw = document.machine;
  if (raw === undefined) {
    refuse(`it declares version ${document.version} and carries no \`machine\` ` +
           'object, which every machine of the one form carries');
  }
  if (!isObject(raw)) {
    refuse(`its \`${block}\` is ${quoted(raw)}, not an object`);
  }
  const published = raw as Record<string, unknown>;

  if (typeof published.identity !== 'string' || published.identity === '') {
    refuse(`its \`${block}.identity\` is ${quoted(published.identity)}, not a ` +
           'string');
  }
  if (published.clock !== null && typeof published.clock !== 'string') {
    refuse(`its \`${block}.clock\` is ${quoted(published.clock)}, which is ` +
           'neither a name nor null');
  }
  if (typeof published.own !== 'string' || published.own === '') {
    refuse(`its \`${block}.own\` is ${quoted(published.own)}, not the reserved ` +
           'name a bound reads its own coordinate under');
  }
  if (published.clock !== CLOCK) {
    refuse(`its \`${block}.clock\` is ${quoted(published.clock)}; a machine's ` +
           `clock is banked as "${CLOCK}"`);
  }
  const identity = published.identity as string;
  const own = published.own as string;

  // --- the two tables -----------------------------------------------
  const drivers = readDeclarations(document.drivers, 'drivers', refuse);
  const states = readDeclarations(
    (document as { states?: unknown }).states, 'states', refuse);
  for (const id of Object.keys(states)) {
    if (Object.prototype.hasOwnProperty.call(drivers, id)) {
      refuse(`the id "${id}" is declared both as a driver and as a state, ` +
             'and the bank holds one value per id');
    }
  }
  if (Object.prototype.hasOwnProperty.call(drivers, CLOCK)
      || Object.prototype.hasOwnProperty.call(states, CLOCK)) {
    refuse(`it declares a driver or a state "${CLOCK}", which is the id ` +
           'every machine banks its clock under');
  }

  // The bank's id order, DERIVED (design §2). Both tables are published
  // with SORTED keys, so this is deterministic for a given document and
  // stable across republication; it is the order a host reads on the
  // handle and the order a snapshot serializes in.
  const order: string[] = [
    ...Object.keys(drivers), ...Object.keys(states), CLOCK,
  ];
  const initial: Record<string, number> = {};
  for (const [id, declaration] of Object.entries(drivers)) {
    initial[id] = declaration.default;
  }
  for (const [id, declaration] of Object.entries(states)) {
    initial[id] = declaration.default;
  }
  // Every machine's clock stands at ZERO, which is the instant the rest
  // pose is defined at (ADR-127).
  initial[CLOCK] = 0;

  // --- the motors and the plays, and the memory they keep -------------
  const rawRates = published.rates;
  if (!Array.isArray(rawRates)) {
    refuse(`its \`${block}.rates\` is ${quoted(rawRates)}, not a list`);
  }
  const rawPlays = published.plays;
  if (!Array.isArray(rawPlays)) {
    refuse(`its \`${block}.plays\` is ${quoted(rawPlays)}, not a list`);
  }
  const taken = new Set([...order, own]);
  const minted = (id: unknown, where: string): string => {
    if (typeof id !== 'string' || id === '') {
      refuse(`${where} is ${quoted(id)}, not a memory id`);
    }
    if (taken.has(id as string)) {
      refuse(`${where} names "${id as string}", which the bank already ` +
             'holds; the memory a machine keeps is held under ids of its own');
    }
    taken.add(id as string);
    return id as string;
  };
  const memoryOf = (raw: unknown, at: number) => {
    const where = `its \`${block}.rates[${at}].memory\``;
    if (!isObject(raw)) refuse(`${where} is ${quoted(raw)}, not an object`);
    const memory = raw as Record<string, unknown>;
    if (!Array.isArray(memory.branches)) {
      refuse(`${where}.branches is ${quoted(memory.branches)}, not a list`);
    }
    return {
      carried: minted(memory.carried, `${where}.carried`),
      since: minted(memory.since, `${where}.since`),
      rate: minted(memory.rate, `${where}.rate`),
      branches: (memory.branches as unknown[]).map(
        (one, index) => minted(one, `${where}.branches[${index}]`)),
    };
  };
  const rateMemory = (rawRates as unknown[]).map(
    (entry, at) => memoryOf(isObject(entry) ? entry.memory : entry, at));
  const plays = readPlays(rawPlays as unknown[], block, drivers, minted,
                          refuse);
  const memory = [
    ...rateMemory.flatMap(
      (one) => [one.carried, one.since, one.rate, ...one.branches]),
    ...plays.map((play) => play.held)].sort();
  for (const id of memory) initial[id] = 0;
  // Each play holds its follower where the machine is built, and a
  // follower outside what its source admits there is refused, never
  // carried into the interval (`Machine.__init__`, `_admitted`).
  for (const play of plays) initial[play.held] = play.rest;

  const declaredNames = new Set([...order, ...memory]);

  // --- the expression store ------------------------------------------
  const nodeOf = (expression: string): NodeId =>
    withExpressions(() => prepare(expression));

  /** Every free name of `expression`, closed over the bindings table:
   * a binding name resolves away to what it transitively reads. */
  const namesOf = (expression: string): Set<string> =>
    new Set(bindings.closure(freeVariables(expression)));

  const assertNames = (expression: string, allowed: ReadonlySet<string>,
                       where: string): void => {
    for (const name of namesOf(expression)) {
      if (!allowed.has(name)) {
        refuse(`${where} reads "${name}", which this machine declares ` +
               `nowhere; its bank is: ${order.join(', ') || 'none'}`);
      }
    }
    // Interning also VALIDATES: an expression form this evaluator cannot
    // read is refused here rather than met mid-request.
    nodeOf(expression);
  };

  // --- the limits ----------------------------------------------------
  const rawLimits = published.limits;
  if (!isObject(rawLimits)) {
    refuse(`its \`${block}.limits\` is ${quoted(rawLimits)}, not an object`);
  }
  const limitsObject = rawLimits as Record<string, unknown>;
  const finite = (key: string): number => {
    const value = limitsObject[key];
    if (typeof value !== 'number' || !Number.isFinite(value)) {
      refuse(`its \`${block}.limits.${key}\` is ${quoted(value)}, not a ` +
             'finite number');
    }
    return value as number;
  };
  const limits: ProgramLimits = {
    crossingTolerance: finite('crossing_tolerance'),
    maxCrossings: finite('max_crossings'),
    // A level is SOLVED, never sampled or bisected: every
    // published shape is `constant`, `affine` or `kinked`, and anything
    // else is refused below, so the sampling constants a running
    // document publishes have no counterpart here and no path
    // reaches them. They are NaN rather than an invented number,
    // because a number invented here would be a sampling resolution
    // this document never stated (design §1).
    subdivisions: NaN,
    bisectionRounds: NaN,
    agreement: NaN,
  };

  const host: PathHost = { limits, bindings, nodeOf };
  const placeholders = new Map<string, ProgramPlan>();

  // --- the commits ---------------------------------------------------
  const rawCommits = published.commits;
  if (!Array.isArray(rawCommits)) {
    refuse(`its \`${block}.commits\` is ${quoted(rawCommits)}, not a list`);
  }
  const commits = (rawCommits as unknown[]).map((entry, index) =>
    readCommit(entry, index, {
      refuse, block, drivers, states, clock: CLOCK, order, declaredNames,
      namesOf, assertNames, nodeOf, bindings,
      parts: new Set((rawRates as unknown[]).map(
        (one) => (isObject(one) ? one.coordinate : undefined))
        .filter((one): one is string => typeof one === 'string')),
    }));

  // --- the bounds ----------------------------------------------------
  const rawBounds = published.bounds;
  if (!Array.isArray(rawBounds)) {
    refuse(`its \`${block}.bounds\` is ${quoted(rawBounds)}, not a list`);
  }
  const bounds = (rawBounds as unknown[]).map((entry, index) =>
    readBound(entry, index, {
      refuse, block, drivers, clock: CLOCK, own, declaredNames, namesOf,
      assertNames, nodeOf, bindings, placeholders, order, limits,
    }));

  // --- the rates ----------------------------------------------------
  const travels = new Set<string>();
  const rates = (rawRates as unknown[]).map((entry, index) => readRate(
    entry, index, rateMemory[index], {
      refuse, block, drivers, states, declaredNames, namesOf, assertNames,
      written: writtenOut(document.bindings ?? []),
    }));
  for (const rate of rates) travels.add(rate.travel);
  /** The drivers `expression` reads only through what a motor's rate has
   * carried (`_rated`): every driver it reads, less those it reads
   * without descending into a rate's `travel`. */
  const outside = namesOutside(document.bindings ?? [], travels);
  const ratedOf = (expression: string): Set<string> => {
    const direct = outside(expression);
    return new Set([...namesOf(expression)].filter(
      (name) => Object.prototype.hasOwnProperty.call(drivers, name)
        && !direct.has(name)));
  };
  for (const commit of commits) {
    commit.rated = ratedOf(commit.level);
    commit.readsClockItself = outside(commit.level).has(CLOCK);
  }
  const captures: LoadedCommit[] = [];
  rates.forEach((rate, index) => {
    rate.switches.forEach((one, at) => {
      const inputs = Object.keys(one.shapes);
      // A switch only an event's write moves is not located: the motor
      // is captured at that event anyway.
      if (inputs.length === 0) return;
      const jumps = new Map<string, ProgramJump>();
      for (const input of inputs) {
        const shape = one.shapes[input];
        jumps.set(input, {
          name: `rates[${index}].switches[${at}]`,
          primitive: one.primitive,
          level: one.level,
          affine: shape === 'affine',
          shape,
          kinks: shape === 'kinked'
            ? retainedKinkLevels(one.level, bindings.roots) : null,
        });
      }
      const reads = [...namesOf(one.level)]
        .filter((name) => declaredNames.has(name)).sort();
      captures.push({
        sources: [],
        reads,
        targets: [],
        primitive: one.primitive,
        level: one.level,
        law: [],
        jumps,
        description: `${rate.description}, its rate switching at ` +
          `${one.written}`,
        statedBy: '',
        rated: ratedOf(one.level),
        readsClockItself: outside(one.level).has(CLOCK),
        either: true,
        motor: rate,
        written: one.written,
      });
    });
  });

  admitted({ bindings, limits, nodeOf }, plays, initial, refuse);

  // Every motor captured where the machine rests: nothing carried yet,
  // the rate its inputs give it there (`Machine.__init__`).
  Object.assign(initial, capturedAt(
    { bindings, limits, nodeOf }, rates, initial, initial, initial[CLOCK]));

  // The clock wherever a motor reads it.
  const clock = rates.length > 0 ? CLOCK : null;
  const positions = positionReads(document.root, outside);

  return {
    identity,
    clock,
    own,
    rates,
    plays,
    captures,
    memory,
    positions,
    showsClockItself: positions.has(CLOCK)
      || conditionsOf(document.root).some((when) => outside(when).has(CLOCK)),
    order,
    drivers,
    states,
    instructions: readInstructions(document.instructions, refuse, drivers,
                                   states, CLOCK),
    initial,
    commits,
    bounds,
    declaredNames,
    placeholders,
    limits: host.limits,
    bindings,
    nodeOf,
  };
}

type Refuse = (reason: string) => never;

/** `expression`'s free names, every binding it reads resolved to what it
 * reads in turn, except the bindings of `stop`, whose names are not
 * followed at all: what a part's position reads, a rate's `travel` left
 * out (the framework's `_position_reads`, posed with `travel=False`). */
export function namesOutside(bindings: readonly { name: string;
                                                  expression: string }[],
                             stop: ReadonlySet<string>):
(expression: string) => Set<string> {
  const table = new Map(bindings.map((one) => [one.name, one.expression]));
  const resolved = new Map<string, Set<string>>();
  const of = (expression: string): Set<string> => {
    const found = new Set<string>();
    for (const name of freeVariables(expression)) {
      if (stop.has(name)) continue;
      const bound = table.get(name);
      if (bound === undefined) {
        found.add(name);
        continue;
      }
      let inner = resolved.get(name);
      if (inner === undefined) {
        inner = of(bound);
        resolved.set(name, inner);
      }
      for (const one of inner) found.add(one);
    }
    return found;
  };
  return of;
}

/** `expression` with every binding name it reads replaced, transitively,
 * by the expression the binding stands for: the text a refusal shows. */
function writtenOut(bindings: readonly { name: string; expression: string }[]):
(expression: string) => string {
  const table = new Map(bindings.map((one) => [one.name, one.expression]));
  const out = (expression: string): string => expression.replace(
    /[A-Za-z_][A-Za-z0-9_.]*/g,
    (name) => (table.has(name) ? out(table.get(name) as string) : name));
  return out;
}

/** The memory of `rates` captured at `instant` (the framework's
 * `_captured`): what each rate has carried, read from the bank `before`;
 * its branches and its rate, read from the bank `after` with the
 * carried travel and the instant written. */
export function capturedAt(host: PathHost, rates: readonly LoadedRate[],
                           before: Record<string, number>,
                           after: Record<string, number>,
                           instant: number): Record<string, number> {
  const written: Record<string, number> = {};
  for (const rate of rates) {
    written[rate.memory.carried] = evaluateExpression(host, rate.travel,
                                                      before);
    written[rate.memory.since] = instant;
  }
  const values = { ...after, ...written };
  for (const rate of rates) {
    rate.switches.forEach((one) => {
      const branch = branchOf(one.primitive,
                              evaluateExpression(host, one.level, values));
      values[one.branch] = branch;
      written[one.branch] = branch;
    });
  }
  for (const rate of rates) {
    written[rate.memory.rate] = evaluateExpression(host, rate.rate, values);
  }
  return written;
}

interface RateContext {
  refuse: Refuse;
  /** An expression with every binding it reads written out. */
  written(expression: string): string;
  block: string;
  drivers: Record<string, ManifestDriver>;
  states: Record<string, ManifestDriver>;
  declaredNames: ReadonlySet<string>;
  namesOf(expression: string): Set<string>;
  assertNames(expression: string, allowed: ReadonlySet<string>,
              where: string): void;
}

const RATE_SHAPES: readonly string[] = ['affine', 'kinked', 'curved'];

function readRate(entry: unknown, index: number,
                  memory: LoadedRate['memory'],
                  context: RateContext): LoadedRate {
  const { refuse } = context;
  const where = `its \`${context.block}.rates[${index}]\``;
  if (!isObject(entry)) refuse(`${where} is ${quoted(entry)}, not an object`);
  const rate = entry as Record<string, unknown>;
  const has = (table: Record<string, unknown>, id: string): boolean =>
    Object.prototype.hasOwnProperty.call(table, id);
  const coordinate = rate.coordinate;
  if (typeof coordinate !== 'string' || coordinate === '') {
    refuse(`${where}.coordinate is ${quoted(coordinate)}, not a part's ` +
           'qualified id');
  }
  const sources = rate.sources;
  if (!Array.isArray(sources)
      || !sources.every((one) => typeof one === 'string')) {
    refuse(`${where}.sources is ${quoted(sources)}, not a list of ids`);
  }
  for (const id of sources as string[]) {
    if (!has(context.drivers, id) && !has(context.states, id)
        && id !== coordinate) {
      refuse(`${where}.sources names "${id}", which is neither a declared ` +
             'input, a declared state nor the part the rate moves');
    }
  }
  const expression = (key: string, nullable = false): string | null => {
    const value = rate[key];
    if (nullable && value === null) return null;
    if (typeof value !== 'string') {
      refuse(`${where}.${key} is ${quoted(value)}, not an expression`);
    }
    context.assertNames(value as string, context.declaredNames,
                        `${where}.${key}`);
    return value as string;
  };
  const position = expression('position', true);
  const law = expression('rate') as string;
  const travel = expression('travel') as string;
  const rawSwitches = rate.switches;
  if (!Array.isArray(rawSwitches)
      || rawSwitches.length !== memory.branches.length) {
    refuse(`${where}.switches is ${quoted(rawSwitches)}, not one switch ` +
           `for each of the ${memory.branches.length} branches its memory ` +
           'keeps');
  }
  const switches = (rawSwitches as unknown[]).map((raw, at) => {
    const here = `${where}.switches[${at}]`;
    if (!isObject(raw)) refuse(`${here} is ${quoted(raw)}, not an object`);
    const one = raw as Record<string, unknown>;
    if (typeof one.primitive !== 'string'
        || !EVENT_PRIMITIVES.includes(one.primitive)) {
      refuse(`${here}.primitive is ${quoted(one.primitive)}; a rate ` +
             `switches at one of ${EVENT_PRIMITIVES.join(', ')}`);
    }
    if (typeof one.level !== 'string') {
      refuse(`${here}.level is ${quoted(one.level)}, not an expression`);
    }
    context.assertNames(one.level as string, context.declaredNames,
                        `${here}.level`);
    if (one.branch !== memory.branches[at]) {
      refuse(`${here}.branch is ${quoted(one.branch)}, where its memory ` +
             `keeps "${memory.branches[at]}"`);
    }
    if (!isObject(one.shapes)) {
      refuse(`${here}.shapes is ${quoted(one.shapes)}, not an object`);
    }
    if (typeof one.written !== 'string' || one.written === '') {
      refuse(`${here}.written is ${quoted(one.written)}, not the switch as ` +
             'written');
    }
    const shapes: Record<string, PathShape> = {};
    for (const [input, shape] of Object.entries(
      one.shapes as Record<string, unknown>)) {
      if (!has(context.drivers, input) && input !== CLOCK) {
        refuse(`${here}.shapes names "${input}", which is neither a ` +
               'declared driver nor the clock');
      }
      if (shape !== 'affine' && shape !== 'kinked') {
        refuse(`${here}.shapes.${input} is ${quoted(shape)}; a switch's ` +
               'level is published `affine` or `kinked`');
      }
      shapes[input] = shape as PathShape;
    }
    return {
      primitive: one.primitive as JumpPrimitive,
      level: one.level as string,
      branch: one.branch as string,
      shapes,
      written: one.written as string,
    };
  });
  if (!isObject(rate.shapes)) {
    refuse(`${where}.shapes is ${quoted(rate.shapes)}, not an object`);
  }
  const shapes: Record<string, string> = {};
  for (const [input, shape] of Object.entries(
    rate.shapes as Record<string, unknown>)) {
    if (!has(context.drivers, input)) {
      refuse(`${where}.shapes names "${input}", which is not a declared ` +
             'driver');
    }
    if (typeof shape !== 'string' || !RATE_SHAPES.includes(shape)) {
      refuse(`${where}.shapes.${input} is ${quoted(shape)}; a rate is ` +
             `published ${RATE_SHAPES.join(', ')} in an input`);
    }
    shapes[input] = shape as string;
  }
  const [description, statedBy] = named(rate, where, refuse);
  const banked = (name: string): boolean =>
    has(context.drivers, name) || has(context.states, name);
  const reads = new Set([...context.namesOf(law)].filter(
    (name) => !memory.branches.includes(name)));
  const switchReads = new Set(switches.flatMap(
    (one) => [...context.namesOf(one.level)].filter(banked)));
  return {
    sources: sources as string[],
    coordinate: coordinate as string,
    position,
    rate: law,
    memory,
    travel,
    switches,
    shapes,
    reads,
    switchReads,
    description,
    statedBy,
    shown: context.written(law),
  };
}

/** A rate's or a play's `description`, the relation as written, and its
 * `stated_by`, the class that stated it, as a commit carries them. */
function named(entry: Record<string, unknown>, where: string,
               refuse: Refuse): [string, string] {
  if (typeof entry.description !== 'string' || entry.description === '') {
    refuse(`${where}.description is ${quoted(entry.description)}, not the ` +
           'relation as written');
  }
  if (typeof entry.stated_by !== 'string' || entry.stated_by === '') {
    refuse(`${where}.stated_by is ${quoted(entry.stated_by)}, not the class ` +
           'that stated it');
  }
  return [entry.description as string, entry.stated_by as string];
}

/** A number as an expression of the document's language spells it, read
 * back as the same double. */
function literal(value: number): string {
  return Object.is(value, -0) ? '-0.0' : String(value);
}

/** Every `plays` entry, read whole and ordered along its chain as the
 * framework publishes it (`_compiled_plays`), with every refusal the
 * framework makes of a chain, each naming the play as written: a source
 * that is neither a declared input nor the follower of another play, a
 * chain reaching a follower from itself, one source of two plays. */
function readPlays(raw: readonly unknown[], block: string,
                   drivers: Record<string, ManifestDriver>,
                   minted: (id: unknown, where: string) => string,
                   refuse: Refuse): LoadedPlay[] {
  const read = raw.map((entry, at) => {
    const where = `its \`${block}.plays[${at}]\``;
    if (!isObject(entry)) refuse(`${where} is ${quoted(entry)}, not an object`);
    const play = entry as Record<string, unknown>;
    for (const key of ['source', 'follower']) {
      if (typeof play[key] !== 'string' || play[key] === '') {
        refuse(`${where}.${key} is ${quoted(play[key])}, not a qualified id`);
      }
    }
    for (const key of ['low', 'high', 'rest']) {
      if (typeof play[key] !== 'number' || !Number.isFinite(play[key])) {
        refuse(`${where}.${key} is ${quoted(play[key])}, not a finite number`);
      }
    }
    const [description, statedBy] = named(play, where, refuse);
    return {
      source: play.source as string,
      follower: play.follower as string,
      low: play.low as number,
      high: play.high as number,
      held: minted(play.held, `${where}.held`),
      rest: play.rest as number,
      origin: '',
      value: '',
      description,
      statedBy,
    };
  });
  const byFollower = new Map(read.map((play) => [play.follower, play]));
  const sources = new Map<string, LoadedPlay[]>();
  for (const play of read) {
    sources.set(play.source, [...(sources.get(play.source) ?? []), play]);
  }
  for (const [source, outgoing] of sources) {
    if (outgoing.length > 1) {
      refuse(`'${source}' is the source of two plays, ` +
             `${outgoing.map((play) => play.description).join(', ')}. A ` +
             'chain of plays is one line from an input: each coordinate is ' +
             'the source of at most one play, and a part that several ' +
             'wheels follow is followed through the chain');
    }
  }
  const has = (id: string): boolean =>
    Object.prototype.hasOwnProperty.call(drivers, id);
  for (const play of read) {
    const seen = [play];
    let current = play;
    while (!has(current.source)) {
      const before = byFollower.get(current.source);
      if (before === undefined) {
        refuse(`${current.description}: its source '${current.source}' is ` +
               'neither a declared input nor the follower of another play. ' +
               'A play holds its follower where its source last changed ' +
               'course, so its source moves one way while a signal carries ' +
               'it: an input, or the follower of a play an input carries');
      }
      if (seen.includes(before as LoadedPlay)) {
        refuse(`${play.description}: its chain of plays reaches ` +
               `'${(before as LoadedPlay).follower}' from itself, so no input ` +
               'carries it. A chain of plays starts at a declared input');
      }
      seen.push(before as LoadedPlay);
      current = before as LoadedPlay;
    }
    play.origin = current.source;
  }
  // The follower over the bank, in the order of the chain: the formula
  // over its source, the source composed down the chain to the input.
  const ordered: LoadedPlay[] = [];
  const place = (play: LoadedPlay): void => {
    if (ordered.includes(play)) return;
    const after = byFollower.get(play.source);
    if (after !== undefined) place(after);
    const source = after === undefined ? play.source : after.value;
    play.value = `max((${source} - ${literal(play.high)}), ` +
      `min(${play.held}, (${source} - ${literal(play.low)})))`;
    ordered.push(play);
  };
  for (const play of read) place(play);
  return ordered;
}

/** Refuse a bank in which a play's follower stands outside the interval
 * its source admits: a play never moves its follower to where it could
 * not have been carried (the framework's `_admitted`). */
function admitted(host: PathHost, plays: readonly LoadedPlay[],
                  bank: Record<string, number>, refuse: Refuse): void {
  const byFollower = new Map(plays.map((play) => [play.follower, play]));
  for (const play of plays) {
    const after = byFollower.get(play.source);
    const source = after === undefined ? bank[play.source]
      : evaluateExpression(host, after.value, bank);
    const held = bank[play.held];
    const lower = source - play.high;
    const upper = source - play.low;
    if (!(lower <= held && held <= upper)) {
      refuse(`${play.description}: its source '${play.source}' stands at ` +
             `${source} and its follower '${play.follower}' at ${held}, ` +
             `outside the interval [${lower}, ${upper}] the play admits ` +
             'there. A play never moves its follower to where it could not ' +
             'have been carried: start the follower inside it, or the source');
    }
  }
}

/** `{name: part}` for every name a published pose expression of `root`'s
 * tree reads, each with the path of the first part, in a depth-first
 * walk, whose position reads it: a part's operations, a flexible part's
 * shape parameters and the turns of a figure's bones, the figure being the
 * part; the colour not walked. */
function positionReads(root: ManifestNode | undefined,
                       namesOf: (expression: string) => Set<string>):
Map<string, string> {
  const found = new Map<string, string>();
  if (root === undefined || root === null || typeof root !== 'object') {
    return found;
  }
  const walk = (entry: ManifestNode, path: string[]): void => {
    const names = new Set<string>();
    const read = (value: unknown): void => {
      if (typeof value === 'string') {
        for (const name of namesOf(value)) names.add(name);
      } else if (Array.isArray(value)) {
        for (const item of value) read(item);
      }
    };
    for (const operation of entry.operations ?? []) {
      // `['r', angle, axis]` and `['t', [x, y, z]]`: the operation's kind
      // is its first item, and every expression follows it.
      read(operation.slice(1));
    }
    if (entry.flexible !== undefined) {
      read(Object.values(entry.flexible.params ?? {}));
    }
    for (const bone of entry.bones ?? []) {
      for (const turn of bone.turns ?? []) read(turn.slice(1));
    }
    for (const name of [...names].sort()) {
      if (!found.has(name)) {
        found.set(name, path.length > 0 ? path.join('.') : root.type);
      }
    }
    for (const child of entry.children ?? []) {
      walk(child, [...path, child.name]);
    }
  };
  walk(root, []);
  return found;
}

/** The condition of every colour of `root`'s tree that has one. A condition
 * that is not text is refused where the colour is read. */
function conditionsOf(root: ManifestNode | undefined): string[] {
  if (root === undefined || root === null || typeof root !== 'object') {
    return [];
  }
  const { color } = root;
  const own = color !== null && typeof color === 'object' && 'when' in color
    && typeof color.when === 'string' ? [color.when] : [];
  return [...own, ...(root.children ?? []).flatMap(conditionsOf)];
}

/** A driver or state table, read field by field. ADR-128 §3 publishes a
 * state in the SAME five fields as a driver, with the same meanings, so
 * this reads both. */
function readDeclarations(raw: unknown, key: string,
                          refuse: Refuse): Record<string, ManifestDriver> {
  if (raw === undefined) {
    refuse(`it carries no \`${key}\` table; a version 8 document publishes ` +
           'one for each, even when it is empty');
  }
  if (!isObject(raw)) {
    refuse(`its \`${key}\` is ${quoted(raw)}, not an object`);
  }
  const found: Record<string, ManifestDriver> = {};
  for (const [id, entry] of Object.entries(raw as Record<string, unknown>)) {
    if (!isObject(entry)) {
      refuse(`its \`${key}.${id}\` is ${quoted(entry)}, not a declaration`);
    }
    const declaration = entry as Record<string, unknown>;
    if (typeof declaration.default !== 'number'
        || !Number.isFinite(declaration.default)) {
      refuse(`its \`${key}.${id}.default\` is ` +
             `${quoted(declaration.default)}, not a finite number`);
    }
    if (declaration.range !== null
        && !(Array.isArray(declaration.range)
             && declaration.range.length === 2
             && declaration.range.every(
               (one) => one === null || typeof one === 'number'))) {
      refuse(`its \`${key}.${id}.range\` is ${quoted(declaration.range)}, ` +
             'which is neither null nor a pair');
    }
    if (declaration.unit !== null && typeof declaration.unit !== 'string') {
      refuse(`its \`${key}.${id}.unit\` is ${quoted(declaration.unit)}`);
    }
    if (declaration.dtype !== null && declaration.dtype !== 'int'
        && declaration.dtype !== 'float') {
      refuse(`its \`${key}.${id}.dtype\` is ${quoted(declaration.dtype)}, ` +
             'which is neither "int", "float" nor null');
    }
    if (declaration.scale !== null
        && (typeof declaration.scale !== 'number'
            || !Number.isFinite(declaration.scale))) {
      refuse(`its \`${key}.${id}.scale\` is ${quoted(declaration.scale)}, ` +
             'which is neither a finite number nor null');
    }
    found[id] = {
      default: declaration.default as number,
      range: declaration.range as number[] | null,
      unit: declaration.unit as string | null,
      dtype: declaration.dtype as string | null,
      scale: declaration.scale as number | null,
    };
  }
  return found;
}

/** The instruction table of a version 8 document, read and VALIDATED
 * against what this viewer can play (OpenSpec `play-the-instruction`,
 * design §10).
 *
 * `drivers`, `states` and `clock` are the machine's own tables, already
 * read: an instruction naming a state, the clock, or a name nothing
 * declares is refused HERE, by name, on the surface a malformed
 * `machine` object is already refused on. A producer's compile refuses
 * each of these before a document exists, so a document carrying one is
 * one this viewer cannot trust to say what a press MEANS -- and
 * refusing it keeps `published implies playable` reaching the chrome,
 * which therefore needs no arity logic of its own. */
function readInstructions(raw: unknown, refuse: Refuse,
                          drivers: Record<string, ManifestDriver>,
                          states: Record<string, ManifestDriver>,
                          clock: string | null):
Record<string, ManifestInstruction> {
  if (raw === undefined) return {};
  if (!isObject(raw)) {
    refuse(`its \`instructions\` is ${quoted(raw)}, not an object`);
  }
  const found: Record<string, ManifestInstruction> = {};
  for (const [name, entry] of Object.entries(raw as Record<string, unknown>)) {
    if (!isObject(entry)) {
      refuse(`its \`instructions.${name}\` is ${quoted(entry)}`);
    }
    const where = `its \`instructions.${name}\``;
    const at = (key: string): string => `its \`instructions.${name}.${key}\``;
    const instruction = entry as Record<string, unknown>;
    const relative = instruction.by !== undefined;
    if (relative === (instruction.targets !== undefined)) {
      refuse(`${where} states ${relative ? 'BOTH a travel AND a landing'
        : 'NEITHER a travel NOR a landing'}: an instruction states ` +
             'exactly one of `by` and `targets` -- how far its driver ' +
             'travels, or where it lands');
    }
    const stated = relative ? instruction.by : instruction.targets;
    if (!isObject(stated)) {
      refuse(`${at(relative ? 'by' : 'targets')} is ` +
             `${quoted(stated)}, not an object`);
    }
    // One signal on each driver it names, sent together over its duration
    // (the framework's `Machine._named`); one naming none would send
    // nothing.
    const named = Object.keys(stated as Record<string, unknown>);
    if (named.length === 0) {
      refuse(`${where} names 0 drivers; an instruction sends one signal on ` +
             'each driver it names, and one naming none would send nothing');
    }
    for (const inputId of named) {
      if (!Object.prototype.hasOwnProperty.call(drivers, inputId)) {
        if (Object.prototype.hasOwnProperty.call(states, inputId)) {
          refuse(`${where} names "${inputId}", which is a declared state ` +
                 'and not a driver: a state is written by the machine at an ' +
                 'event, and a signal moves a DRIVER');
        }
        if (clock !== null && inputId === clock) {
          refuse(`${where} names "${inputId}", which is this machine\'s ` +
                 'clock: elapsed seconds are advanced by a run and by ' +
                 'nothing else, and no instruction may name them');
        }
        refuse(`${where} names "${inputId}", which this machine declares ` +
               `nowhere; declared: ${Object.keys(drivers).sort().join(', ')
                 || 'none'}`);
      }
      const amount = (stated as Record<string, unknown>)[inputId];
      if (typeof amount !== 'number' || !Number.isFinite(amount)) {
        refuse(`${where} states ${quoted(amount)} for "${inputId}", which ` +
               'is not a finite number of design units');
      }
    }
    const duration = instruction.duration;
    if (typeof duration !== 'number' || !Number.isFinite(duration)
        || duration < 0) {
      refuse(`${at('duration')} is ${quoted(duration)}, not a finite ` +
             'number of seconds at or above zero; a duration is how long a ' +
             'consumer DRAWS the transition, and zero lands it at once');
    }
    found[name] = entry as unknown as ManifestInstruction;
  }
  return found;
}

interface CommitContext {
  refuse: Refuse;
  block: string;
  /** The parts a motor moves: a commit may read one among its sources,
   * every expression it publishes reading it through where the motor
   * stands. */
  parts: ReadonlySet<string>;
  drivers: Record<string, ManifestDriver>;
  states: Record<string, ManifestDriver>;
  clock: string | null;
  order: readonly string[];
  declaredNames: ReadonlySet<string>;
  namesOf(expression: string): Set<string>;
  assertNames(expression: string, allowed: ReadonlySet<string>,
              where: string): void;
  nodeOf(expression: string): NodeId;
  bindings: BindingTable;
}

function readCommit(entry: unknown, index: number,
                    context: CommitContext): LoadedCommit {
  const { refuse } = context;
  const where = `its \`${context.block}.commits[${index}]\``;
  if (!isObject(entry)) refuse(`${where} is ${quoted(entry)}, not an object`);
  const commit = entry as Record<string, unknown>;
  const idList = (key: string,
                  parts: ReadonlySet<string> = new Set()): string[] => {
    const value = commit[key];
    if (!Array.isArray(value)
        || !value.every((one) => typeof one === 'string')) {
      refuse(`${where}.${key} is ${quoted(value)}, not a list of ids`);
    }
    for (const id of value as string[]) {
      if (!context.declaredNames.has(id) && !parts.has(id)) {
        refuse(`${where}.${key} names "${id}", which this machine ` +
               'declares nowhere');
      }
    }
    return value as string[];
  };
  const sources = idList('sources', context.parts);
  const targets = idList('targets');
  for (const id of targets) {
    if (!Object.prototype.hasOwnProperty.call(context.states, id)) {
      refuse(`${where}.targets names "${id}", which is not a declared ` +
             'state; a relation commits STATES');
    }
  }
  const at = commit.at;
  if (!isObject(at)) refuse(`${where}.at is ${quoted(at)}, not an object`);
  const atObject = at as Record<string, unknown>;
  const primitive = atObject.primitive;
  if (typeof primitive !== 'string'
      || !EVENT_PRIMITIVES.includes(primitive)) {
    refuse(`${where}.at.primitive is ${quoted(primitive)}; an event is ` +
           `stated with one of ${EVENT_PRIMITIVES.join(', ')}`);
  }
  if (typeof atObject.level !== 'string') {
    refuse(`${where}.at.level is ${quoted(atObject.level)}, not an ` +
           'expression');
  }
  const level = atObject.level as string;
  context.assertNames(level, context.declaredNames, `${where}.at.level`);

  const law = commit.law;
  if (!Array.isArray(law) || !law.every((one) => typeof one === 'string')) {
    refuse(`${where}.law is ${quoted(law)}, not a list of expressions`);
  }
  if ((law as string[]).length !== targets.length) {
    refuse(`${where}.law carries ${(law as string[]).length} expressions ` +
           `for ${targets.length} targets; a published law is one ` +
           'expression per target, aligned with `targets`');
  }
  for (const expression of law as string[]) {
    context.assertNames(expression, context.declaredNames, `${where}.law`);
  }

  const shapes = commit.shapes;
  if (!isObject(shapes)) {
    refuse(`${where}.shapes is ${quoted(shapes)}, not an object`);
  }
  const jumps = new Map<string, ProgramJump>();
  for (const [input, shape] of Object.entries(
    shapes as Record<string, unknown>)) {
    if (!Object.prototype.hasOwnProperty.call(context.drivers, input)
        && input !== context.clock) {
      refuse(`${where}.shapes names "${input}", which is neither a ` +
             'declared driver nor this machine\'s clock');
    }
    // A COMMIT's `shapes` publishes only the two shapes a level whose
    // crossings are located may have; `constant` is a BOUND's reading
    // alone (`_published_commit` against `_published_bound`).
    if (shape !== 'affine' && shape !== 'kinked') {
      refuse(`${where}.shapes.${input} is ${quoted(shape)}; a commit's ` +
             'level is published `affine` or `kinked`');
    }
    jumps.set(input, {
      name: `${index}:at`,
      primitive: primitive as JumpPrimitive,
      level,
      // `_Jump.affine` is `shape in ('constant', 'affine')`.
      affine: shape === 'affine',
      shape: shape as PathShape,
      kinks: shape === 'kinked'
        ? retainedKinkLevels(level, context.bindings.roots) : null,
    });
  }

  if (typeof commit.description !== 'string') {
    refuse(`${where}.description is ${quoted(commit.description)}`);
  }
  if (typeof commit.stated_by !== 'string') {
    refuse(`${where}.stated_by is ${quoted(commit.stated_by)}`);
  }
  const reads = sources.filter((name) => context.declaredNames.has(name));
  for (const name of context.namesOf(level)) {
    if (context.declaredNames.has(name) && !reads.includes(name)) {
      reads.push(name);
    }
  }
  return {
    sources,
    reads,
    targets,
    primitive: primitive as JumpPrimitive,
    level,
    law: law as string[],
    jumps,
    description: commit.description as string,
    statedBy: commit.stated_by as string,
    // Derived by the loader once every motor is read.
    rated: new Set(),
    readsClockItself: false,
    either: false,
    motor: null,
    written: null,
  };
}

interface BoundContext {
  refuse: Refuse;
  block: string;
  drivers: Record<string, ManifestDriver>;
  /** The machine's clock name, or `null`. A compiled CONSTRAINT may not
   * name it anywhere (`run-the-clock`, design §4). */
  clock: string | null;
  own: string;
  declaredNames: ReadonlySet<string>;
  namesOf(expression: string): Set<string>;
  assertNames(expression: string, allowed: ReadonlySet<string>,
              where: string): void;
  nodeOf(expression: string): NodeId;
  bindings: BindingTable;
  placeholders: Map<string, ProgramPlan>;
  order: readonly string[];
  limits: ProgramLimits;
}

function readBound(entry: unknown, index: number,
                   context: BoundContext): LoadedBound {
  const { refuse, own } = context;
  const where = `its \`${context.block}.bounds[${index}]\``;
  if (!isObject(entry)) refuse(`${where} is ${quoted(entry)}, not an object`);
  const bound = entry as Record<string, unknown>;
  const text = (key: string): string => {
    const value = bound[key];
    if (typeof value !== 'string' || value === '') {
      refuse(`${where}.${key} is ${quoted(value)}, not a string`);
    }
    return value as string;
  };
  const coordinate = text('coordinate');
  const side = bound.side;
  if (side !== 'low' && side !== 'high') {
    refuse(`${where}.side is ${quoted(side)}, which is neither "low" nor ` +
           '"high"');
  }
  if (bound.unit !== null && typeof bound.unit !== 'string') {
    refuse(`${where}.unit is ${quoted(bound.unit)}`);
  }
  const chain = text('value');
  // A `bound` slot is a NUMBER where the declaration was a plain one,
  // and an EXPRESSION reading the own-name and the bank where it was
  // stated as one (design §8). A number is turned into its own literal
  // text so the LEVEL below is one expression, and the literal is
  // CHECKED to read back as the very same double -- a bound this
  // evaluator could not re-read exactly is refused rather than clipped
  // against a value the document did not state.
  let declared: string;
  if (typeof bound.bound === 'number') {
    if (!Number.isFinite(bound.bound)) {
      refuse(`${where}.bound is ${quoted(bound.bound)}, not a finite number`);
    }
    declared = String(bound.bound);
    const read = evaluateExpression(
      { limits: context.limits, bindings: context.bindings,
        nodeOf: context.nodeOf }, declared, {});
    if (read !== bound.bound) {
      refuse(`${where}.bound is ${quoted(bound.bound)}, which this ` +
             `evaluator reads back as ${read}`);
    }
  } else {
    declared = text('bound');
  }
  const node = text('node');
  const joint = text('joint');
  const description = text('description');

  // The LEVEL is the CONSUMER'S OWN SUBTRACTION (ADR-128 §7): `value -
  // bound` on the high side, `bound - value` on the low. Publishing it
  // as well would publish the bound twice.
  const level = side === 'high'
    ? `(${chain} - ${declared})` : `(${declared} - ${chain})`;

  const overTheBank = new Set([...context.declaredNames, own]);
  // NOTHING STOPS A CLOCK, guarded at the LOAD (`run-the-clock`,
  // design §4; machinome ADR-127). The producer cannot write a
  // constraint that follows the clock: `compile_bounds` builds its
  // chains over the drivers and the states and NOT the clock
  // (`executor.py:1368-1377`), and `_over_the_bank` refuses any free name
  // that survives a composed chain and is not a bank id
  // (`executor.py:1448-1487`). A hand-written or corrupted document
  // could, and would then be CLIPPED against a coordinate the clock
  // drives -- so the consumer refuses exactly what the producer does,
  // rather than being silently wider.
  //
  // `declaredNames` is NOT narrowed: the clock is a bank id and a legal
  // name in a commit's level, in a commit's law and in the tree's own
  // pose expressions. The refusal belongs where the fact is.
  const clock = context.clock;
  if (clock !== null) {
    const clockIn = (expression: string, key: string): void => {
      if (!context.namesOf(expression).has(clock)) return;
      context.refuse(
        `${where}.${key} reads "${clock}", which is this machine's CLOCK. ` +
        'A published constraint may not follow it: a stop is compiled over ' +
        'the bank -- the drivers and the states -- and a clock-driven ' +
        'coordinate is not something a stop can hold, because a declared ' +
        'range is a MECHANICAL stop and nothing is in the way of the next ' +
        'second');
    };
    clockIn(chain, 'value');
    clockIn(declared, 'bound');
    // The level is the consumer's own subtraction of the two above, so
    // this can only fire where one of them already did -- it is here
    // because the contract names all three.
    clockIn(level, 'level');
  }
  context.assertNames(chain, context.declaredNames, `${where}.value`);
  context.assertNames(declared, overTheBank, `${where}.bound`);
  context.assertNames(level, overTheBank, `${where}'s level`);

  const names = [...context.namesOf(level)]
    .filter((name) => name !== own).sort();
  const chainNames = [...context.namesOf(chain)].sort();

  // --- the published plan --------------------------------------------
  const rawPlan = bound.plan;
  let plan: ProgramPlan | null = null;
  let published: { name: string; primitive: JumpPrimitive;
                   level: string; affine: boolean; }[] = [];
  let skeleton = level;
  if (rawPlan !== null) {
    if (!isObject(rawPlan)) {
      refuse(`${where}.plan is ${quoted(rawPlan)}, which is neither a plan ` +
             'nor null');
    }
    const planObject = rawPlan as Record<string, unknown>;
    if (typeof planObject.skeleton !== 'string') {
      refuse(`${where}.plan.skeleton is ${quoted(planObject.skeleton)}`);
    }
    skeleton = planObject.skeleton as string;
    if (!Array.isArray(planObject.jumps)) {
      refuse(`${where}.plan.jumps is ${quoted(planObject.jumps)}, not a list`);
    }
    published = (planObject.jumps as unknown[]).map((one, at) => {
      if (!isObject(one)) {
        refuse(`${where}.plan.jumps[${at}] is ${quoted(one)}`);
      }
      const jump = one as Record<string, unknown>;
      if (typeof jump.name !== 'string' || jump.name === '') {
        refuse(`${where}.plan.jumps[${at}].name is ${quoted(jump.name)}`);
      }
      if (typeof jump.primitive !== 'string'
          || !(JUMP_PRIMITIVES as readonly string[]).includes(jump.primitive)) {
        refuse(`${where}.plan.jumps[${at}].primitive is ` +
               `${quoted(jump.primitive)}; this engine reads ` +
               `${JUMP_PRIMITIVES.join(', ')}`);
      }
      if (typeof jump.level !== 'string') {
        refuse(`${where}.plan.jumps[${at}].level is ${quoted(jump.level)}`);
      }
      if (typeof jump.affine !== 'boolean') {
        refuse(`${where}.plan.jumps[${at}].affine is ${quoted(jump.affine)}`);
      }
      return {
        name: jump.name as string,
        primitive: jump.primitive as JumpPrimitive,
        level: jump.level as string,
        affine: jump.affine as boolean,
      };
    });
    // A jump's own level may name the plan's EARLIER placeholders, as
    // the skeleton may name all of them: a node nested inside another's
    // argument is determined first, which is the postorder the plan is
    // published in.
    const inside = new Set(overTheBank);
    published.forEach((jump, at) => {
      context.assertNames(jump.level, inside,
                          `${where}.plan.jumps[${at}].level`);
      if (inside.has(jump.name)) {
        refuse(`${where}.plan declares the placeholder "${jump.name}" twice`);
      }
      inside.add(jump.name);
    });
    context.assertNames(skeleton, inside, `${where}.plan.skeleton`);
  }

  // --- the per-input readings -----------------------------------------
  const rawShapes = bound.shapes;
  if (!isObject(rawShapes)) {
    refuse(`${where}.shapes is ${quoted(rawShapes)}, not an object`);
  }
  const plans = new Map<string, BoundPlan>();
  for (const [input, reading] of Object.entries(
    rawShapes as Record<string, unknown>)) {
    if (!Object.prototype.hasOwnProperty.call(context.drivers, input)) {
      // The clock is the case a reader will actually meet, so it is said
      // rather than lumped in with "not a declared driver".
      if (input === context.clock) {
        refuse(`${where}.shapes names "${input}", which is this machine's ` +
               'CLOCK. A published constraint may not be moved by it: a ' +
               'stop is compiled over the bank -- the drivers and the ' +
               'states -- and nothing is in the way of the next second, so ' +
               'no declared stop ever clips a request that moves the clock');
      }
      refuse(`${where}.shapes names "${input}", which is not a declared ` +
             'driver');
    }
    if (!isObject(reading)) {
      refuse(`${where}.shapes.${input} is ${quoted(reading)}, not an object`);
    }
    const shapes = reading as Record<string, unknown>;
    // A BOUND's `shapes` admits `constant` as well as `affine` and
    // `kinked`, where a commit's publishes only the latter two: a
    // level a driver moves only THROUGH ITS JUMPS is `constant` in it,
    // which `Calculator`'s freeze publishes (design §8).
    if (typeof shapes.level !== 'string'
        || !PATH_SHAPES.includes(shapes.level)) {
      refuse(`${where}.shapes.${input}.level is ${quoted(shapes.level)}; ` +
             `a constraint level is published ${PATH_SHAPES.join(', ')}`);
    }
    if (!Array.isArray(shapes.jumps)
        || (shapes.jumps as unknown[]).length !== published.length) {
      refuse(`${where}.shapes.${input}.jumps is ${quoted(shapes.jumps)}, ` +
             `not one shape for each of the plan's ${published.length} jumps`);
    }
    const jumpShapes = (shapes.jumps as unknown[]).map((one, at) => {
      if (typeof one !== 'string' || !PATH_SHAPES.includes(one)) {
        refuse(`${where}.shapes.${input}.jumps[${at}] is ${quoted(one)}; ` +
               `a jump's level is published ${PATH_SHAPES.join(', ')}`);
      }
      return one as PathShape;
    });
    const jumps: ProgramJump[] = published.map((jump, at) => ({
      name: jump.name,
      primitive: jump.primitive,
      level: jump.level,
      // `_Jump.affine` is `shape in ('constant', 'affine')` -- the
      // shape THIS INPUT sees, not the plan's published two-valued
      // flag, because a request solves over the per-input plan.
      affine: jumpShapes[at] !== 'kinked',
      shape: jumpShapes[at],
      kinks: jumpShapes[at] === 'kinked'
        ? retainedKinkLevels(jump.level, context.bindings.roots)
        : null,
    }));
    const shape = shapes.level as PathShape;
    plans.set(input, {
      plan: {
        skeleton,
        jumps,
        shape,
        kinks: shape === 'kinked'
          ? retainedKinkLevels(skeleton, context.bindings.roots)
          : null,
      },
      shape,
      kinks: shape === 'kinked'
        ? retainedKinkLevels(skeleton, context.bindings.roots)
        : null,
    });
  }

  if (rawPlan !== null) {
    // The plan AS PUBLISHED, carrying the producer's own two-valued
    // `affine` flag: what a reader sees, and what the placeholders
    // register against. A request never solves over it -- it solves
    // over the per-input plan above, whose jumps carry the shape THAT
    // INPUT sees.
    plan = {
      skeleton,
      jumps: published.map((jump) => ({
        ...jump, shape: null as PathShape, kinks: null,
      })),
      shape: null,
      kinks: null,
    };
    for (const jump of published) {
      context.placeholders.set(jump.name, plan);
    }
  }

  return {
    coordinate,
    side: side as 'low' | 'high',
    unit: bound.unit as string | null,
    chain,
    bound: declared,
    level,
    plan,
    plans,
    names,
    chainNames,
    node,
    joint,
    description,
  };
}
