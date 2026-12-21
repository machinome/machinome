/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// ONE REQUEST on a clocked machine: the clip, the events, the commits
// and the pose (`simulation/clocked.py`'s `Clocked.move`, `_clipped`,
// `_judged`, `_next_event` and the session verbs; OpenSpec
// `execute-the-commit`, design §3, §6, §7, §8, §9, §12, and
// `run-the-clock`, design §1, §2, §3).
//
// The one input a request may move is a declared DRIVER or the
// machine's CLOCK, and the path is the same one: the clip, the same
// solver, the same landing rule, the same ordering. Nothing in the
// solve is clock-aware. What IS the clock's own is that no compiled
// constraint ever clips it -- a declared range is a MECHANICAL stop and
// nothing is in the way of the next second -- and that a request which
// would run it backwards is REFUSED rather than stopped.
//
// A pure SYNCHRONOUS library: no DOM, no three.js, no `postMessage`. A
// clocked request is not a cadence -- it is one gesture, one solve, one
// pose -- so putting it in a worker would add a structured-clone round
// trip and a task hop to EVERY gesture, for a computation the whole
// clocked discipline exists to make cheap (design §3). Being a pure
// library is also what lets the conformance corpus replay IN THREAD,
// where a divergence is a stack trace rather than a message that never
// came back.

import {
  clip, clipJoint, levelReading, boundAt, movesWith, tooManyStopsAtOnce,
  valueAt,
} from './bounds';
import type { ClockedStop, JointPlan, LevelReading } from './bounds';
import { degreeOf } from './degree';
import { committed, halfToEven } from './commit';
import {
  capturedAt, CLOCK, ClockedConflict, ClockedError, ClockedRangeError,
  ClockedRequestError, TooManyEvents,
} from './document';
import type {
  LoadedBound, LoadedCommit, LoadedMachine, LoadedRate,
} from './document';
import { COUNTING, count } from './counters';
import { nextEvent, nextEventJoint, shapeAlong } from './events';
import type { EventJump } from './events';
import {
  admittedOf, atInstant, derived, samePoint, signalAt, sooner,
} from './path';
import type { Located, Point, Signal, SignalStatus } from './path';
import { nextAfter } from '../run/jumps';
import type { ManifestDriver, ManifestInstruction } from '../types';
import { evaluateExpression } from '../run/program';
import { retainedKinkLevels, withExpressions } from '../expressions';

/** ONE EVENT: where on the path it happened, what the input stood at,
 * which committing relation (or relations) fired there, and what they
 * wrote.
 *
 * One entry per EVENT rather than per relation, because relations that
 * land on one float ARE one event -- they read the same pre-event bank
 * and their targets take their results together, and declaration order
 * is not observable between them. */
export interface ClockedCommit {
  relations: string[];
  fraction: number;
  value: number;
  targets: Record<string, number>;
}

/** What one `move` did: the input, its travel, BOTH ENDS of the path it
 * travelled, the events it fired in path order, how much of the travel
 * the machine ADMITTED (in DESIGN units, the units `by` speaks), and the
 * bounds it STOPPED at. `stops` is empty exactly when the whole travel
 * was made.
 *
 * Mirrors the producer's `Request` field for field (`clocked.py`'s
 * `Request`). */
export interface ClockedRequest {
  input: string;
  by: number | null;
  to: number | null;
  /** The value the moving input STOOD AT when the request began, taken
   * verbatim from the bank and therefore in that input's own NATIVE
   * units -- the units every `ClockedCommit.value` speaks, so that every
   * event's value lies on the segment the two ends span.
   *
   * A deliberate asymmetry with `admitted`, which speaks DESIGN units
   * because that is what `by=` asked in. Neither end is left for a
   * caller to recompute: `origin + admitted / scale` can land on a float
   * this machine never stood at, and a commit landing exactly ON the
   * endpoint would then read as unfired (OpenSpec
   * `play-the-instruction`, design §2). */
  origin: number;
  /** The value it ENDED at: the CLIPPED landing the bank holds
   * afterwards, native, equal to `origin` for a request admitted at zero
   * travel. */
  end: number;
  commits: ClockedCommit[];
  admitted: number;
  stops: ClockedStop[];
}

/** ONE EVENT of a run: which committing relation (or relations) fired,
 * what they wrote, the instant it happened, and where every input with a
 * signal on its way stood at it, in native units as the bank holds them
 * (the framework's `Commit`). */
export interface Commit {
  relations: string[];
  targets: Record<string, number>;
  time: number;
  signals: Record<string, number>;
}

/** ONE bound met on a run's path: what stopped, which side of its range,
 * what that bound evaluated to where it was met, what the coordinate is
 * worth there, the instant it was met, and every input it halted with
 * where it halted it (the framework's `Stop`). */
export interface Stop {
  coordinate: string;
  side: 'low' | 'high';
  bound: number;
  value: number;
  time: number;
  signals: Record<string, number>;
}

/** Where one signal got to by the end of a run: its input, its travel
 * since it was sent in design units, and its status. */
export interface Outcome {
  input: string;
  admitted: number;
  status: SignalStatus;
}

/** What one run did: the instant it started at and the one it ended at,
 * the events it found in the order they happened, the stops it met, and
 * where every signal on its way got to (the framework's `Run`). */
export interface Run {
  origin: number;
  end: number;
  commits: Commit[];
  stops: Stop[];
  signals: Outcome[];
}

/** What a signal states, in DESIGN units and seconds of machine time:
 * exactly one of `to` and `by`, and a duration, one second where none is
 * given. A signal naming an instruction states none of them. */
export interface SignalWords {
  to?: number;
  by?: number;
  duration?: number;
}

/** A bank taken against one machine. `identity` is the sha256 the
 * document publishes, so a bank taken against one machine is refused
 * against another and a changed RANGE changes the identity
 * (ADR-128 §13). */
export interface ClockedSnapshot {
  identity: string;
  bank: Record<string, number>;
}

export interface ClockedMachine {
  identity(): string;
  /** The id the clock is banked under: `time`, on every machine. */
  clock(): string;
  /** The bank's id order, as the document derives it (design §2). */
  order(): readonly string[];
  /** The committed bank, in NATIVE units, by qualified id. */
  state(): Record<string, number>;
  drivers(): Record<string, ManifestDriver>;
  states(): Record<string, ManifestDriver>;
  /** One request on ONE input -- a declared driver, or the machine's
   * CLOCK where it declares one -- BY a travel or TO a value, in DESIGN
   * units. */
  move(input: string, request: { by?: number; to?: number }): ClockedRequest;
  snapshot(): ClockedSnapshot;
  restore(state: ClockedSnapshot): void;
  reset(): void;
  /** PLAY a declared instruction: the ONE request it states, made
   * through the same executor every other request goes through, and
   * RETURNED. `by` is a `move(id, {by})`, `targets` a `move(id, {to})`,
   * both in design units. The declared `duration` is not read here -- a
   * request is a path and not an interval, and the duration says how
   * long a CONSUMER draws the transition (`src/clocked/drawing.ts`). */
  trigger(name: string): ClockedRequest;
  /** Refused by name: a clocked machine has no cadence to run, step or
   * speed (design §4). */
  step(): never;
  rate(input: string, rate: number): never;
}

/** A machine's signals and its runs, as the runtime answers them. A
 * page reaches them through its handle of one machine, which answers a
 * signal with a promise and refuses a run while time runs; they are not
 * members of today's page handle. */
export interface SignalsAndRuns {
  /** Send a signal: `input` carried straight from where it stands now
   * `to` a value or `by` a travel, over `duration` seconds of machine
   * time; or, naming an instruction, the signals it states. Nothing
   * moves until a run lets the time pass. Refused when sent, changing
   * nothing. */
  signal(name: string, words?: SignalWords): void;
  /** Let `seconds` of machine time pass, as ONE request over a path in
   * time, and answer what happened. */
  run(seconds: number): Run;
}

export interface MachineOptions {
  /** Called with the bank a request is about to commit, BEFORE it is
   * assigned, so a pose that refuses leaves the bank standing
   * (ADR-125's atomicity). */
  pose?: (bank: Record<string, number>) => void;
}

/** `target`, expressed in DESIGN units, as native machine state
 * (`Driver.native`). The rounding happens ONCE, here, at the moment a
 * design-unit target becomes machine state. */
function native(declaration: ManifestDriver, target: number): number {
  const value = declaration.scale === null
    ? target : target / declaration.scale;
  return declaration.dtype === 'int' ? halfToEven(value) : value;
}

function twoAnswers(identifier: string, first: LoadedCommit,
                    second: LoadedCommit, inputId: string,
                    landing: number): ClockedConflict {
  return new ClockedConflict(
    `the state '${identifier}' is written by two committing relations at ` +
    `ONE event -- ${first.description} and ${second.description} both fire ` +
    `at ${inputId} = ${landing}. A state may be written at several ` +
    'DIFFERENT events, and has one answer at each: fold these two laws ' +
    'into one, or move one event off the other\'s landing. The request ' +
    'committed nothing.');
}

/** A value as a refusal quotes it: text quoted, everything else as
 * written. */
function shown(value: unknown): string {
  return typeof value === 'string' ? JSON.stringify(value) : String(value);
}

/** One signal, checked and converted, before it is sent: its input, the
 * input's declaration, where it starts, its native target and its
 * duration in seconds. */
type Prepared = [string, ManifestDriver, number, number, number];

/** One piece of a run's path: the point it starts at, the point it ends
 * at, and the inputs whose signals are on their way along it. */
type Piece = [Point, Point, string[]];

/** A constraint met on a piece: its reading, the moving inputs its level
 * reads, and the values it read where it was met. */
type Met = [LevelReading, string[], Record<string, number>];

/** A relation's last event in a run: its instant, the name it landed in,
 * its landing there, and how many it has fired in a row with no time
 * passing between them. */
type Row = [number, string, number, number];

/** Whether no time passed between a relation's `last` event and one at
 * `instant`, landed in `name` at `landing`: the same instant, or the same
 * name at the same value or at the next representable one beyond it
 * (`_no_time_between`). */
function noTimeBetween(last: Row, instant: number, name: string,
                       landing: number): boolean {
  const [then, landedIn, there] = last;
  if (instant === then) return true;
  if (landedIn !== name) return false;
  const beyond = nextAfter(there, (landing - there < 0
    || Object.is(landing - there, -0)) ? -Infinity : Infinity);
  return landing === there || landing === beyond;
}

export function clockedMachine(machine: LoadedMachine,
                               options: MachineOptions = {}):
ClockedMachine & SignalsAndRuns {
  let bank: Record<string, number> = { ...machine.initial };

  const posed = (next: Record<string, number>): void => {
    // The pose is part of the request, so it happens BEFORE the bank is
    // assigned and its refusal leaves everything standing.
    if (COUNTING.counts !== null) count('poses');
    if (options.pose !== undefined) options.pose(next);
    bank = next;
  };

  /** The declaration of the ONE input a request may name: a declared
   * driver, or -- under the elapsed base -- the clock
   * (`Clocked._input`). */
  const declarationOf = (inputId: string): ManifestDriver => {
    if (machine.clock !== null && inputId === machine.clock) {
      // A clock has no scale and no dtype: elapsed seconds are what
      // they are, so `native()` is the identity and `by`, `to` and
      // `admitted` are all plain seconds. No conversion happens
      // anywhere, and that is a decision (`run-the-clock`, design §1).
      return { default: 0, range: null, unit: 's', dtype: null, scale: null };
    }
    const driver = machine.drivers[inputId];
    if (driver !== undefined) return driver;
    if (machine.states[inputId] !== undefined) {
      throw new ClockedRequestError(
        `move('${inputId}', ...) names a State. A state is written by the ` +
        'machine at an event, through the committing relation that names ' +
        'it as a target, and a request moves a DRIVER: name the input ' +
        'whose motion the event is located on.');
    }
    const known = Object.keys(machine.drivers).sort().join(', ') || 'none';
    throw new ClockedRequestError(
      `move('${inputId}', ...) names no declared driver of this machine. A ` +
      'request moves ONE declared driver by its qualified id -- a joint ' +
      'coordinate\'s value comes from the pose the drivers and the states ' +
      `produce, never from a request; declared: ${known}.`);
  };

  /** The next event on the remaining path: the landing that comes first
   * along it, and every relation that fires there
   * (`Clocked._next_event`).
   *
   * Two relations are ONE event exactly when their far-side landings are
   * the SAME float. No tolerance decides it: a tolerance stated as a
   * fraction of the request's travel would make one long request merge
   * events that several short requests keep apart. */
  const eventOn = (values: Record<string, number>, inputId: string,
                   current: number, delta: number):
  { landing: number; firing: LoadedCommit[] } | null => {
    let earliest: { where: number; landing: number } | null = null;
    const landings = new Map<LoadedCommit, number>();
    const direction = delta < 0 ? -1 : 1;
    for (const relation of machine.commits) {
      if (COUNTING.counts !== null) count('relations_examined');
      if (!relation.jumps.has(inputId)) continue;
      const found = nextEvent(machine, relation, values, inputId, current,
                              delta);
      if (found === null) continue;
      landings.set(relation, found.landing);
      // The event that comes first is the one whose LANDING comes first
      // along the path, never the one solved at the smaller fraction: two
      // relations' fractions are rounded apart, and their landings are
      // what the machine passes through.
      if (earliest === null
          || direction * (found.landing - earliest.landing) < 0) {
        earliest = found;
      }
    }
    if (earliest === null) return null;
    const { landing } = earliest;
    const firing = machine.commits.filter(
      (relation) => landings.get(relation) === landing);
    return { landing, firing };
  };

  /** `target` truncated to where the machine's declared stops allow, and
   * the stops met there (`Clocked._clipped`).
   *
   * A request stopped at ZERO travel is ADMITTED: it moves nothing,
   * fires nothing, poses nothing new and reports its stop. That is what
   * an interlock does, and it is what makes a clocked machine
   * operable. */
  const clipped = (levels: LevelReading[], inputId: string, origin: number,
                   target: number): { target: number; stops: ClockedStop[] } => {
    const requested = target - origin;
    if (levels.length === 0 || requested === 0) return { target, stops: [] };
    const found: { fraction: number; landing: number;
                   level: LevelReading; }[] = [];
    for (const level of levels) {
      const reached = clip(machine, level, inputId, origin, requested);
      if (reached !== null) {
        found.push({ ...reached, level });
      }
    }
    if (found.length === 0) return { target, stops: [] };
    // The EARLIEST fraction wins -- the first of them where two are
    // equal, as `min` takes it.
    let earliest = found[0];
    for (const entry of found) {
      if (entry.fraction < earliest.fraction) earliest = entry;
    }
    const landing = earliest.landing;
    const stops = found
      .filter((entry) => entry.landing === landing)
      .map((entry) => ({
        coordinate: entry.level.bound.coordinate,
        side: entry.level.bound.side,
        bound: boundAt(machine, entry.level, inputId, landing),
        value: valueAt(machine, entry.level, inputId, landing),
        input: landing,
        // The fraction's SIGN is part of the contract: the producer
        // computes it exactly here, and normalises nothing, so a stop at
        // zero travel on a NEGATIVE request carries `-0`.
        fraction: (landing - origin) / requested,
      }));
    return { target: landing, stops };
  };

  /** Every compiled constraint, over the bank the request ends at
   * (`Clocked._judged`).
   *
   * With the clip in front of the events the only thing that can still
   * carry a coordinate out of range is a COMMIT -- a state an event
   * wrote, which the clip read at its pre-request value. Made BEFORE the
   * tree is posed, so a refused request never poses at all. */
  const judged = (levels: LevelReading[], next: Record<string, number>,
                  inputId: string, by: number | null,
                  to: number | null): void => {
    for (const level of levels) {
      const { bound } = level;
      const values: Record<string, number> = {};
      for (const name of bound.names) values[name] = next[name];
      values[machine.own] = level.values[machine.own];
      if (evaluateExpression(machine, bound.level, values) > level.threshold) {
        const asked = to === null ? `by=${by}` : `to=${to}`;
        throw new ClockedRangeError(
          `${bound.node}: joint '${bound.joint}' -- the coordinate ` +
          `'${bound.coordinate}' -- declares a ${bound.side} bound of ` +
          `${evaluateExpression(machine, bound.bound, values)} ` +
          `${bound.unit ?? 'units'}, and the request ` +
          `move('${inputId}', ${asked}) ends with it at ` +
          `${evaluateExpression(machine, bound.chain, values)}, which is ` +
          'outside it. The clip read that bound over the bank the request ' +
          'STARTED from; an event inside the request committed a state ' +
          'that moved it. The request committed nothing: the bank, the ' +
          'tree and the record stand as they were. Split the request at ' +
          'that event.');
      }
    }
  };

  // -------------------------------------------------------------------
  // Signals, and runs that let time pass (the framework's
  // `Machine.signal`, `run_to`, `_path`, `_piece`, `_clip_piece`,
  // `_next_events`, `_locate`, `_still`).
  // -------------------------------------------------------------------

  /** Every signal on its way, by input, in the order sent; and, by
   * input, the one a run listed on its way and that was replaced, or
   * ended by a restore, since: the next run lists it `cancelled`. A
   * signal sent and replaced with no run between is listed by no run and
   * not kept, so however many signals a stopped machine is sent, it keeps
   * no more than two per input. */
  let signals = new Map<string, Signal>();
  const replaced = new Map<string, Signal>();

  /** End every signal on its way where its input stood in `standing`,
   * `cancelled`, keeping the ones a run listed for the next run to list.
   * What a restore and a reset do once the tree has taken their bank. */
  const endSignals = (standing: Record<string, number>): void => {
    for (const [inputId, signal] of signals) {
      signal.status = 'cancelled';
      signal.reached = standing[inputId];
      if (signal.listed) replaced.set(inputId, signal);
    }
    signals = new Map();
  };
  /** Every relation a run locates: the committing relations, then the
   * runtime's own on each switch of a motor's rate law (`_located`). */
  const located: readonly LoadedCommit[] = [
    ...machine.commits, ...machine.captures,
  ];
  /** Whether any relation's level reads the clock: a piece along which
   * only the clock moves examines no relation otherwise. */
  const readsClock = located.some((relation) => relation.jumps.has(CLOCK));
  /** The ids of the memory the motors and the plays keep: in the bank
   * and every snapshot, never in what `state()` answers. */
  const memory = new Set(machine.memory);
  /** Whether anything keeps memory a run captures. */
  const memorised = machine.rates.length > 0 || machine.plays.length > 0;

  /** Capture into `after`, at `instant`, every motor whose rate's course
   * changes there: whose rate reads an input of `inputs`, a signal on
   * which starts, arrives or is halted there; whose rate or switches read
   * a state of `written`, which an event wrote there; or which `switched`
   * there. What each carried is read from `before`, its branches and its
   * rate from `after`. Every play whose chain an input of `inputs` starts
   * is held there, where its follower stands in `before`
   * (`Machine._capture`). */
  const capture = (before: Record<string, number>,
                   after: Record<string, number>, instant: number,
                   inputs: ReadonlySet<string> = new Set(),
                   written: Record<string, number> = {},
                   switched: ReadonlySet<LoadedRate> = new Set()): void => {
    const writes = Object.keys(written);
    const hit = machine.rates.filter((rate) => switched.has(rate)
      || [...rate.reads].some((name) => inputs.has(name))
      || writes.some((name) => rate.reads.has(name)
                     || rate.switchReads.has(name)));
    if (hit.length > 0) {
      Object.assign(after, capturedAt(machine, hit, before, after, instant));
    }
    // A play is held where its follower stands, read from `before`, every
    // follower read before any is written: its source changes course only
    // where a signal on the chain's input starts, arrives or is halted.
    const held: Record<string, number> = {};
    for (const play of machine.plays) {
      if (inputs.has(play.origin)) {
        held[play.held] = evaluateExpression(machine, play.value, before);
      }
    }
    Object.assign(after, held);
  };

  /** Per committing relation and per SET of names moving together on a
   * piece, the jump its level is located on there, classified once and
   * kept (`Committing.joint`); `null` where the level curves in them
   * together, which the signal that would move them is refused for. */
  const joints = new Map<LoadedCommit, Map<string, EventJump | null>>();

  const jointOf = (relation: LoadedCommit,
                   names: readonly string[]): EventJump | null => {
    let kept = joints.get(relation);
    if (kept === undefined) {
      kept = new Map();
      joints.set(relation, kept);
    }
    const key = [...names].sort().join('\u0000');
    if (!kept.has(key)) {
      const moving = new Set(names);
      let shape: EventJump['shape'] = shapeAlong(machine, relation.level,
                                                 moving);
      if (shape === null && degreeOf(machine, relation.level, moving) === 2) {
        shape = 'quadratic';
      }
      kept.set(key, shape === null ? null : {
        name: `${key}:at`,
        primitive: relation.primitive,
        level: relation.level,
        affine: shape !== 'kinked',
        shape,
        kinks: shape === 'kinked'
          ? retainedKinkLevels(relation.level, machine.bindings.roots)
          : null,
      });
    }
    return kept.get(key) as EventJump | null;
  };

  /** Per constraint and per SET of drivers moving together on a piece,
   * the plan its level is clipped on there, classified once and kept
   * (`Bounded.together`): the skeleton straight in them or of degree two,
   * every jump's argument straight in them; `null` otherwise, which the
   * signal that would move them together is refused for. */
  const togethers = new Map<LoadedBound, Map<string, JointPlan | null>>();
  const together = (bound: LoadedBound,
                    names: readonly string[]): JointPlan | null => {
    let kept = togethers.get(bound);
    if (kept === undefined) {
      kept = new Map();
      togethers.set(bound, kept);
    }
    const sorted = [...names].sort();
    const key = sorted.join('\u0000');
    if (!kept.has(key)) {
      const moving = new Set(names);
      const base = bound.plans.get(sorted[0]);
      if (base === undefined) {
        throw new ClockedError(
          `${bound.description}: no plan for '${sorted[0]}'`);
      }
      const { skeleton } = base.plan;
      let shape: JointPlan['shape'] = shapeAlong(machine, skeleton, moving);
      if (shape === null && degreeOf(machine, skeleton, moving) === 2) {
        shape = 'quadratic';
      }
      let entry: JointPlan | null = null;
      if (shape !== null) {
        const jumps = [];
        for (const jump of base.plan.jumps) {
          const inner = shapeAlong(machine, jump.level, moving);
          if (inner === null) break;
          jumps.push({
            ...jump, shape: inner, affine: inner !== 'kinked',
            kinks: inner === 'kinked'
              ? retainedKinkLevels(jump.level, machine.bindings.roots) : null,
          });
        }
        if (jumps.length === base.plan.jumps.length) {
          const kinks = shape === 'kinked'
            ? retainedKinkLevels(skeleton, machine.bindings.roots) : null;
          entry = {
            plan: {
              skeleton, jumps,
              shape: shape === 'quadratic' ? null : shape, kinks,
            },
            kinks,
            shape,
          };
        }
      }
      kept.set(key, entry);
    }
    return kept.get(key) as JointPlan | null;
  };

  /** The declaration of the ONE input a signal may name: a declared
   * driver, refused by name otherwise (`Machine._signalled`). */
  const signalled = (inputId: string): ManifestDriver => {
    if (inputId === CLOCK) {
      throw new ClockedRequestError(
        `signal('${CLOCK}', ...) names this machine's clock, and the clock ` +
        'is not a signal: machine.run(seconds) lets machine time pass, and ' +
        'nothing else moves it.');
    }
    const driver = machine.drivers[inputId];
    if (driver !== undefined) return driver;
    if (machine.states[inputId] !== undefined) {
      throw new ClockedRequestError(
        `signal('${inputId}', ...) names a State. A state is written by ` +
        'the machine at an event, through the committing relation that ' +
        'names it as a target, and a signal carries an INPUT: name the ' +
        'input whose motion the event is located on.');
    }
    const inputs = Object.keys(machine.drivers).sort().join(', ') || 'none';
    const instructions = Object.keys(machine.instructions).sort()
      .join(', ') || 'none';
    throw new ClockedRequestError(
      `signal('${inputId}', ...) names nothing this machine declares: a ` +
      'signal names a declared input or a declared instruction by its ' +
      'qualified name -- a joint coordinate\'s value comes from the pose ' +
      'the inputs and the states produce, never from a signal. Declared ' +
      `inputs: ${inputs}; instructions: ${instructions}.`);
  };

  /** One signal, checked and converted (`Machine._prepared`). `asked` is
   * how a refusal names what was written, the signal's own words by
   * default. */
  const prepared = (inputId: string, to: unknown, by: unknown,
                    duration: unknown, asked?: string): Prepared => {
    const declaration = signalled(inputId);
    const said = asked ?? `signal('${inputId}', ...)`;
    if ((by === undefined) === (to === undefined)) {
      throw new ClockedRequestError(
        `${said} states exactly one of by= (how far to carry the input) ` +
        'and to= (where to carry it), both in design units; got ' +
        `by=${shown(by)} and to=${shown(to)}.`);
    }
    let seconds = 1;
    if (duration !== undefined) {
      if (typeof duration !== 'number' || !Number.isFinite(duration)
          || duration < 0) {
        throw new ClockedRequestError(
          `${said} gives duration=${shown(duration)}: a duration is a ` +
          'finite number of seconds of machine time, zero or more; one ' +
          'second where none is given.');
      }
      seconds = duration;
      if (seconds === 0) {
        const part = machine.positions.get(inputId);
        if (part !== undefined) {
          throw new ClockedRequestError(
            `${said} gives duration=0, and the position of '${part}' reads ` +
            `'${inputId}': nothing moves in zero time. Give the signal a ` +
            'duration; a signal of zero duration is for an input that only ' +
            'triggers events.');
        }
      }
    }
    const origin = bank[inputId];
    const target = to !== undefined
      ? native(declaration, to as number)
      : origin + native(declaration, by as number);
    return [inputId, declaration, origin, target, seconds];
  };

  /** The signals the instruction `name` states, each checked and
   * converted: a `targets` entry as a signal `to` that target, a `by`
   * entry as a signal `by` that travel, each over the instruction's
   * declared duration in machine seconds (`Machine._named`). */
  const named = (name: string, instruction: ManifestInstruction,
                 words: Record<string, unknown>): Prepared[] => {
    const given = (['to', 'by', 'duration'] as const)
      .filter((word) => words[word] !== undefined)
      .map((word) => `${word}=${shown(words[word])}`);
    if (given.length > 0) {
      throw new ClockedRequestError(
        `signal('${name}', ${given.join(', ')}) gives words of its own to ` +
        `the instruction '${name}', which states its own targets and its ` +
        `duration: write machine.signal('${name}').`);
    }
    const relative = instruction.by !== undefined;
    const stated = (relative ? instruction.by : instruction.targets) as
      Record<string, number>;
    return Object.entries(stated).map(([inputId, amount]) => {
      const asked = `signal('${name}'), the instruction's signal on ` +
        `'${inputId}',`;
      return relative
        ? prepared(inputId, undefined, amount, instruction.duration, asked)
        : prepared(inputId, amount, undefined, instruction.duration, asked);
    });
  };

  /** Refuse, before anything is sent, signals that would move together
   * names a level cannot be located along
   * (`Machine._refuse_moving_together`). Signals of zero duration move
   * together on a piece of their own, before the clock starts; the
   * others move with each other and with the clock. On a timed piece an
   * event level that reads several moving names is located along all of
   * them and landed in the clock, so it must be straight in them
   * together; on the piece of zero duration there is no clock to land
   * in, and a level reading two of its names is refused. */
  const refuseMovingTogether = (sent: Prepared[]): void => {
    const inputs = new Set(sent.map(([inputId]) => inputId));
    const timed = new Set<string>();
    const sudden = new Set<string>();
    for (const [name, signal] of signals) {
      if (inputs.has(name)) continue;
      (signal.ends > signal.began ? timed : sudden).add(name);
    }
    for (const [inputId, , , , seconds] of sent) {
      (seconds > 0 ? timed : sudden).add(inputId);
    }
    if (readsClock) timed.add(CLOCK);
    const asked = [...inputs].sort()
      .map((inputId) => `signal('${inputId}', ...)`).join(', ');
    // A motor's rate must glide straight: what a rate carries between two
    // captures is the trapezoid, right to the last bit only while the rate
    // is straight in time, and signals move their inputs on straight
    // lines, so the rate must be straight in every input of it that
    // glides (`Machine._refuse_gliding_rates`).
    for (const rate of machine.rates) {
      const names = [...rate.reads]
        .filter((name) => name !== CLOCK && timed.has(name)).sort();
      if (names.length === 0 || !names.some((name) => inputs.has(name))) {
        continue;
      }
      const gliding = new Set(names);
      const shape = shapeAlong(machine, rate.rate, gliding);
      if (shape === 'constant' || shape === 'affine') continue;
      const listed = names.join(', ');
      const why = names.length > 1
        && degreeOf(machine, rate.rate, gliding) === 2
        ? `multiplies ${listed}, which would glide together, so it curves ` +
          'in time'
        : `curves as ${listed} glide${names.length === 1 ? 's' : ''}`;
      throw new ClockedError(
        `${rate.description}: its rate ${rate.shown}, of the sources ` +
        `${rate.sources.join(', ')}, ${why}, and what a rate carries is ` +
        'the trapezoid, right only while the rate is straight in time. ' +
        `${asked} is refused and nothing changed: let the other signal ` +
        'arrive first, or switch the input in zero time.');
    }
    const sendsOne = (names: string[]): boolean =>
      names.some((name) => inputs.has(name));
    for (const [moving, timing] of [[timed, true], [sudden, false]] as const) {
      if (moving.size < 2 || !sendsOne([...moving])) continue;
      for (const relation of located) {
        const names = [...relation.jumps.keys()]
          .filter((name) => moving.has(name)
                  // A motor's rate carries nothing while the clock stands.
                  && (timing || !relation.rated.has(name))).sort();
        if (names.length < 2 || !sendsOne(names)) continue;
        const listed = names.join(', ');
        if (!timing) {
          throw new ClockedError(
            `${relation.description}: its event level reads ${listed}, ` +
            'which signals of zero duration would move together before the ' +
            'clock starts, where an event is located on one moving name. ' +
            `${asked} is refused and nothing changed: give one of them a ` +
            'duration.');
        }
        if (jointOf(relation, names) === null) {
          throw new ClockedError(
            `${relation.description}: its event level ${relation.level} ` +
            `reads ${listed}, and curves when they move together. An event ` +
            'is SOLVED and never searched, so a level read by names that ' +
            'move together must be straight in them together, or of degree ' +
            `two. ${asked} is refused and nothing changed: let the other ` +
            'signal arrive first.');
        }
      }
      for (const bound of machine.bounds) {
        const names = [...bound.plans.keys()]
          .filter((name) => moving.has(name)).sort();
        if (names.length < 2 || !sendsOne(names)) continue;
        const listed = names.join(', ');
        if (!timing) {
          throw new ClockedError(
            `${bound.description}: its level reads ${listed}, which signals ` +
            'of zero duration would move together before the clock starts, ' +
            `where a stop is located on one moving name. ${asked} is ` +
            'refused and nothing changed: give one of them a duration.');
        }
        if (together(bound, names) === null) {
          throw new ClockedError(
            `${bound.description}: its level ${bound.level} reads ${listed}, ` +
            'and curves when they move together, or carries a jump whose ' +
            `argument does. A stop is SOLVED and never searched. ${asked} is ` +
            'refused and nothing changed: let the other signal arrive first.');
        }
      }
    }
  };

  /** `seconds` as a run takes them, or refused naming the instant the
   * machine stands at. */
  const checkedSeconds = (seconds: unknown): number => {
    if (typeof seconds !== 'number' || !Number.isFinite(seconds)
        || seconds < 0) {
      throw new ClockedRequestError(
        `run(${shown(seconds)}): a run lets a finite number of seconds of ` +
        'machine time pass, zero or more, and this machine stands at ' +
        `${bank[CLOCK]} seconds. Time never runs backwards: restore a ` +
        'snapshot taken at an earlier instant to stand there again.');
    }
    return seconds;
  };

  /** Where `relation` next fires on the rest of one piece, as `[name,
   * landing, landed]`: located in the one moving name its level reads, or
   * along every moving name it reads and landed in the clock
   * (`Machine._locate`). */
  const locate = (relation: LoadedCommit, values: Record<string, number>,
                  first: Point, point: Point, end: Point,
                  moving: string[]): Located | null => {
    let names = moving.filter((name) => relation.jumps.has(name));
    if (relation.rated.size > 0 && !moving.includes(CLOCK)) {
      // Read only through a motor's rate: while the clock stands nothing
      // it carries changes.
      names = names.filter((name) => !relation.rated.has(name));
    }
    if (names.length === 0) return null;
    if (names.length > 1) {
      // Located along every moving name the level reads, and landed in
      // the clock.
      const jump = jointOf(relation, names);
      if (jump === null) {
        throw new ClockedError(
          `${relation.description}: its event level reads ` +
          `${names.join(', ')}, which move together on this piece and along ` +
          'which it curves.');
      }
      const found = nextEventJoint(machine, relation, jump, values, first,
                                   point, end, names);
      if (found === null) return null;
      return [CLOCK, found.landing, atInstant(first, end, found.landing)];
    }
    const [name] = names;
    const found = nextEvent(machine, relation, values, name, point[name],
                            end[name] - point[name], end[name], true);
    if (found === null) return null;
    return [name, found.landing, derived(first, end, name, found.landing)];
  };

  /** Whether `relation`, located at `landing` in `name` over the bank its
   * piece resumed with, is located there again over `values`, which
   * events at the same instant have since written (`Machine._still`). */
  const still = (relation: LoadedCommit, values: Record<string, number>,
                 first: Point, point: Point, end: Point, name: string,
                 landing: number): boolean => {
    const moving = Object.keys(end).filter((one) => end[one] !== point[one]);
    const found = locate(relation, values, first, point, end, moving);
    return found !== null && found[0] === name && found[1] === landing;
  };

  /** The events that come first on the rest of one straight piece of a
   * run, from `point` to `end`, as `[landed, name, landing, firing]`
   * (`Machine._next_events`). Two relations are one event exactly when
   * they landed in the same name on the same float; crossings at that
   * same instant landed in OTHER names are further events, in the sorted
   * order of their names. */
  const nextEvents = (values: Record<string, number>, first: Point,
                      point: Point, end: Point):
  [Point, string, number, LoadedCommit[]][] => {
    const moving = Object.keys(end).filter((name) => end[name] !== point[name]);
    if (moving.length === 1 && moving[0] === CLOCK && !readsClock) return [];
    let earliest: Located | null = null;
    const landings = new Map<LoadedCommit, Located>();
    for (const relation of located) {
      if (COUNTING.counts !== null) count('relations_examined');
      const found = locate(relation, values, first, point, end, moving);
      if (found === null) continue;
      landings.set(relation, found);
      if (earliest === null
          || sooner(found[0], found[1], found[2], earliest, point, end)) {
        earliest = found;
      }
    }
    if (earliest === null) return [];
    const [earliestName, earliestLanding, earliestLanded] = earliest;
    const instant = earliestLanded[CLOCK];
    const groups = new Map<string, [Point, string, number, LoadedCommit[]]>();
    for (const relation of located) {
      const found = landings.get(relation);
      if (found === undefined) continue;
      const [name, landing, landed] = found;
      if ((name === earliestName && landing === earliestLanding)
          || (name !== earliestName && landed[CLOCK] === instant)) {
        const key = `${name}\u0000${landing}`;
        let group = groups.get(key);
        if (group === undefined) {
          group = [landed, name, landing, []];
          groups.set(key, group);
        }
        group[3].push(relation);
      }
    }
    return [...groups.values()].sort(
      (a, b) => (a[1] < b[1] ? -1 : (a[1] > b[1] ? 1 : 0)));
  };

  /** The earliest stop on one straight piece: the point it halts the
   * piece at, each constraint met there with the moving names it reads
   * and the values it read at the landing, and the inputs halted
   * (`Machine._clip_piece`). */
  const clipPiece = (levels: LevelReading[], point: Point, target: Point):
  [Point, Met[], string[]] | null => {
    const moving = Object.keys(target).filter(
      (name) => name !== CLOCK && target[name] !== point[name]);
    const found: [number, Point, Met][] = [];
    for (const level of levels) {
      const { bound } = level;
      const names = moving.filter((name) => movesWith(bound, name));
      if (names.length === 0) continue;
      const values = { ...level.values };
      for (const read of bound.names) {
        if (Object.prototype.hasOwnProperty.call(point, read)) {
          values[read] = point[read];
        }
      }
      const reading = { bound, values, threshold: level.threshold };
      let fraction: number;
      let landed: Point;
      if (names.length === 1) {
        // Landed in the one moving input the level reads.
        const [name] = names;
        // Along a piece time passes on, every surface is honest work; one
        // of no duration crossing more than the maximum is a signal that
        // wants a duration.
        const delta = target[name] - point[name];
        const timed = target[CLOCK] !== point[CLOCK];
        const reached = clip(
          machine, reading, name, point[name], delta,
          timed ? null : machine.limits.maxCrossings,
          (found) => tooManyStopsAtOnce(bound, name, delta, found,
                                        machine.limits.maxCrossings));
        if (reached === null) continue;
        fraction = reached.fraction;
        landed = derived(point, target, name, reached.landing);
      } else {
        // Landed in the clock, along every moving input it reads.
        const joint = together(bound, names);
        if (joint === null) {
          throw new ClockedError(
            `${bound.description}: its level reads ${names.join(', ')}, ` +
            'which move together on this piece and along which it curves.');
        }
        const reached = clipJoint(machine, reading, joint, point, target,
                                  names);
        if (reached === null) continue;
        fraction = reached.fraction;
        landed = atInstant(point, target, reached.landing);
      }
      const held = { ...values };
      for (const one of names) held[one] = landed[one];
      found.push([fraction, landed, [level, names, held]]);
    }
    if (found.length === 0) return null;
    let earliest = found[0];
    for (const entry of found) {
      if (entry[0] < earliest[0]) earliest = entry;
    }
    const landed = earliest[1];
    const met = found.filter((entry) => samePoint(entry[1], landed))
      .map((entry) => entry[2]);
    const names = [...new Set(met.flatMap(([, read]) => read))].sort();
    return [landed, met, names];
  };

  /** One straight piece from `point` toward `target`, clipped at the
   * first stop on it (`Machine._piece`). */
  const piece = (levels: LevelReading[], point: Point, target: Point,
                 motions: Map<string, Signal>, pieces: Piece[],
                 stops: Stop[], halted: Map<string, number>): Point => {
    const moving = [...motions.keys()];
    const reached = levels.length > 0
      ? clipPiece(levels, point, target) : null;
    if (reached === null) {
      if (!samePoint(target, point)) pieces.push([point, target, moving]);
      return target;
    }
    const [landed, met, names] = reached;
    for (const [level, read, held] of met) {
      const { bound } = level;
      stops.push({
        coordinate: bound.coordinate,
        side: bound.side,
        bound: evaluateExpression(machine, bound.bound, held),
        value: evaluateExpression(machine, bound.chain, held),
        time: landed[CLOCK],
        signals: Object.fromEntries(read.map((one) => [one, landed[one]])),
      });
    }
    for (const inputId of names) {
      motions.delete(inputId);
      halted.set(inputId, landed[inputId]);
    }
    if (!samePoint(landed, point)) pieces.push([point, landed, moving]);
    return landed;
  };

  /** A run's path as straight pieces, broken where a signal of zero
   * duration has been carried, where a signal arrives and where a stop
   * halts one; the stops met and the inputs halted, each where it was
   * halted. Every stop is located here, ONCE, over the bank as the run
   * found it and before the first event (`Machine._path`). */
  const pathOf = (levels: LevelReading[], motions: Map<string, Signal>,
                  origin: number, end: number):
  { pieces: Piece[]; stops: Stop[]; halted: Map<string, number>;
    stopping: Set<string>[]; early: Set<string> } => {
    let point: Point = { [CLOCK]: origin };
    for (const inputId of motions.keys()) point[inputId] = bank[inputId];
    const pieces: Piece[] = [];
    const stops: Stop[] = [];
    const halted = new Map<string, number>();
    // Per piece, the inputs that stop moving where it ends; and those that
    // stop where the run starts, before any piece.
    const stopping: Set<string>[] = [];
    const early = new Set<string>();
    const stopped = (before: Set<string>, counted: number): void => {
      const gone = [...before].filter((inputId) => !motions.has(inputId));
      for (let at = counted; at < pieces.length; at += 1) {
        stopping.push(new Set());
      }
      if (gone.length === 0) return;
      const into = stopping.length > 0 ? stopping[stopping.length - 1] : early;
      for (const inputId of gone) into.add(inputId);
    };
    const sudden = [...motions.values()]
      .filter((signal) => signal.ends === signal.began);
    if (sudden.length > 0) {
      const target = { ...point };
      for (const signal of sudden) target[signal.input] = signal.target;
      const before = new Set(motions.keys());
      const counted = pieces.length;
      point = piece(levels, point, target, motions, pieces, stops, halted);
      for (const signal of sudden) motions.delete(signal.input);
      stopped(before, counted);
    }
    let instant = origin;
    while (instant < end) {
      let boundary = end;
      for (const signal of motions.values()) {
        if (instant < signal.ends && signal.ends < boundary) {
          boundary = signal.ends;
        }
      }
      const target: Point = { [CLOCK]: boundary };
      for (const inputId of Object.keys(point)) {
        if (inputId === CLOCK) continue;
        const signal = motions.get(inputId);
        target[inputId] = signal === undefined
          ? point[inputId] : signalAt(signal, boundary);
      }
      const before = new Set(motions.keys());
      const counted = pieces.length;
      point = piece(levels, point, target, motions, pieces, stops, halted);
      instant = point[CLOCK];
      for (const [inputId, signal] of [...motions]) {
        if (signal.ends <= instant) motions.delete(inputId);
      }
      stopped(before, counted);
    }
    return { pieces, stops, halted, stopping, early };
  };

  /** Every compiled constraint, over the bank a run ends at
   * (`Machine._judged`): made BEFORE the tree is posed, so a refused run
   * never poses at all. */
  const judgedRun = (levels: LevelReading[], next: Record<string, number>,
                     asked: string): void => {
    for (const level of levels) {
      const { bound } = level;
      const values: Record<string, number> = {};
      for (const name of bound.names) values[name] = next[name];
      values[machine.own] = level.values[machine.own];
      if (evaluateExpression(machine, bound.level, values) > level.threshold) {
        throw new ClockedRangeError(
          `${bound.node}: joint '${bound.joint}' -- the coordinate ` +
          `'${bound.coordinate}' -- declares a ${bound.side} bound of ` +
          `${evaluateExpression(machine, bound.bound, values)} ` +
          `${bound.unit ?? 'units'}, and ${asked} ends with it at ` +
          `${evaluateExpression(machine, bound.chain, values)}, which is ` +
          'outside it. The stop read that bound over the bank the run ' +
          'STARTED from; an event inside the run committed a state that ' +
          'moved it. The run committed nothing: the bank, the tree and the ' +
          'signals on their way stand as they were.');
      }
    }
  };

  /** Count one event of `relation`, at `instant`, landed in `name` at
   * `landing`, and refuse the run where the relation has fired more than
   * `max_crossings` times in a row with no time passing between
   * (`_settling`). However many events the time a run covers holds, none
   * is counted against it: any event of a relation not in a row with its
   * last starts the count again. */
  const settling = (fired: Map<LoadedCommit, Row>, relation: LoadedCommit,
                    instant: number, name: string, landing: number,
                    asked: string, timeless: boolean): void => {
    const last = fired.get(relation);
    const row = last !== undefined
      && noTimeBetween(last, instant, name, landing) ? last[3] + 1 : 1;
    fired.set(relation, [instant, name, landing, row]);
    const most = machine.limits.maxCrossings;
    if (row <= most) return;
    if (relation.motor !== null) {
      // A rate that switches again as soon as it has switched
      // (`_chattering`).
      throw new TooManyEvents(
        `${asked}: the rate of ${relation.motor.description} would switch ` +
        `at ${relation.written} more than ${most} ` +
        'times in a row with no time passing between them, so the machine ' +
        'never settles. A part driven against a stop that retreats more ' +
        'slowly than it advances switches so, meeting the stop again at ' +
        'every representable instant, and such a part is not carried: let ' +
        'the stop retreat at least as fast as the part advances, or switch ' +
        'the motor off first. The run committed nothing: the bank and the ' +
        'tree stand as they were.');
    }
    if (timeless) {
      throw new TooManyEvents(
        `${asked}: a signal of zero duration carries '${name}' across more ` +
        `than ${most} surfaces of the committing relation ` +
        `${relation.description} at one instant, and an event at each would ` +
        `be more than ${most} events of one relation in a row with nothing ` +
        'between them. Give the signal a duration ' +
        `(machine.signal('${name}', {..., duration})), and its events are ` +
        'spread over it. The run committed nothing: the bank and the tree ' +
        'stand as they were.');
    }
    throw new TooManyEvents(
      `${asked}: the committing relation ${relation.description} fires ` +
      `again as soon as it has fired, more than ${most} times in a row with ` +
      'no time passing between them -- each event leaves its level on the ' +
      'near side of a surface the next representable value of ' +
      `'${name}' crosses -- so the machine never settles. A relation fires ` +
      'where its level crosses a surface, and its law must not set that ' +
      'surface where it fired. The run committed nothing: the bank and the ' +
      'tree stand as they were.');
  };

  /** Run from the instant the machine stands at to the instant `end`, as
   * ONE request; `asked` is how a refusal names the run
   * (`Machine.run_to`). */
  const runTo = (end: number, asked: string): Run => {
    if (COUNTING.counts !== null) count('requests');
    const origin = bank[CLOCK];
    const moving = new Map(signals);
    const levels = machine.bounds.map(
      (bound) => levelReading(machine, bound, bank));
    const { pieces, stops, halted, stopping, early } = pathOf(
      levels, new Map(moving), origin, end);
    const working: Record<string, number> = { ...bank };
    const commits: Commit[] = [];
    // Each run starts every relation's row afresh.
    const fired = new Map<LoadedCommit, Row>();
    if (memorised) {
      // A motor whose rate reads an input a signal starts to carry here is
      // captured here, where the rate's course changes, and so is a play
      // whose chain that input starts.
      const starting = new Set(early);
      for (const [inputId, signal] of moving) {
        if (signal.began === origin) starting.add(inputId);
      }
      capture(working, working, origin, starting);
    }
    for (let at = 0; at < pieces.length; at += 1) {
      const [first, last, inputs] = pieces[at];
      const ending = stopping[at];
      // A piece of no duration: signals of zero duration carried at the
      // standing clock.
      const timeless = first[CLOCK] === last[CLOCK];
      let point: Point = { ...first };
      Object.assign(working, point);
      while (!samePoint(point, last)) {
        const events = nextEvents(working, first, point, last);
        if (events.length === 0) break;
        let resume: Point | null = null;
        for (let index = 0; index < events.length; index += 1) {
          const [found, name, landing, all] = events[index];
          let firing = all;
          if (index > 0) {
            // A crossing at the same instant, landed in a later name: it
            // reads what the earlier events committed, so it fires only
            // where its own level still rises there over the bank they
            // left.
            firing = firing.filter((relation) => still(
              relation, working, first, point, last, name, landing));
            if (firing.length === 0) continue;
          }
          let landed = found;
          if (resume !== null) {
            // Every name an earlier event at this instant landed in
            // stands at its own landing.
            landed = { ...found, ...resume, [name]: landing };
          }
          // SYNCHRONOUS reads, at the event's own instant: every input
          // moving on this piece is read where it stands there, and every
          // state as it stood before the event.
          const atEvent = { ...working, ...landed };
          const staged: Record<string, number> = {};
          const writers = new Map<string, LoadedCommit>();
          for (const relation of firing) {
            settling(fired, relation, landed[CLOCK], name, landing, asked,
                     timeless);
            // A switch of a motor's rate law writes nothing.
            const written = relation.motor !== null ? {}
              : committed(machine, relation, atEvent, name, landing);
            for (const identifier of Object.keys(written)) {
              const writer = writers.get(identifier);
              if (writer !== undefined) {
                throw twoAnswers(identifier, writer, relation, name, landing);
              }
              writers.set(identifier, relation);
              staged[identifier] = written[identifier];
            }
          }
          Object.assign(working, landed, staged);
          if (memorised) {
            // A motor whose rate switched here, or reads a state written
            // here: what it carried read before the event, its rate after.
            const switched = new Set(firing
              .map((relation) => relation.motor)
              .filter((rate): rate is LoadedRate => rate !== null));
            capture(atEvent, working, landed[CLOCK], new Set(), staged,
                    switched);
          }
          const reported = firing.filter((relation) => relation.motor === null);
          if (reported.length > 0) {
            if (COUNTING.counts !== null) count('events');
            commits.push({
              relations: reported.map((relation) => relation.description),
              targets: { ...staged },
              time: landed[CLOCK],
              signals: Object.fromEntries(
                inputs.map((inputId) => [inputId, landed[inputId]])),
            });
          }
          // The path resumes from every name's own landing, so no event
          // fired at this instant can fire again.
          resume = { ...landed };
        }
        point = resume as Point;
        Object.assign(working, point);
      }
      Object.assign(working, last);
      if (ending.size > 0 && memorised) {
        // A signal arrived or was halted where the piece ends: the motors
        // whose rates read its input are captured, and the plays whose
        // chain it starts.
        capture(working, working, last[CLOCK], ending);
      }
    }
    judgedRun(levels, working, asked);
    posed(working);
    // The run stands: what became of each signal is written now, and not
    // before, so a refused run leaves every signal on its way.
    const outcomes: Outcome[] = [...replaced.values()].map((signal) => ({
      input: signal.input, admitted: admittedOf(signal, working),
      status: signal.status,
    }));
    replaced.clear();
    for (const [inputId, signal] of moving) {
      signal.listed = true;
      const stood = halted.get(inputId);
      if (stood !== undefined) {
        signal.status = 'blocked';
        signal.reached = stood;
        signals.delete(inputId);
      } else if (signal.ends <= end) {
        signal.status = 'completed';
        signal.reached = signal.target;
        signals.delete(inputId);
      }
      outcomes.push({
        input: inputId, admitted: admittedOf(signal, working),
        status: signal.status,
      });
    }
    return { origin, end: working[CLOCK], commits, stops, signals: outcomes };
  };

  return {
    identity: () => machine.identity,
    clock: () => CLOCK,
    order: () => machine.order,
    // The bank a page reads: every declared driver and state and the
    // clock, the memory the motors keep left out (`Machine.state`).
    state: () => (memory.size === 0 ? { ...bank }
      : Object.fromEntries(Object.entries(bank)
        .filter(([id]) => !memory.has(id)))),
    drivers: () => ({ ...machine.drivers }),
    states: () => ({ ...machine.states }),

    move(inputId: string, request: { by?: number; to?: number }):
    ClockedRequest {
      return withExpressions(() => {
        if (COUNTING.counts !== null) count('requests');
        const by = request.by === undefined ? null : request.by;
        const to = request.to === undefined ? null : request.to;
        const declaration = declarationOf(inputId);
        if ((by === null) === (to === null)) {
          throw new ClockedRequestError(
            `move('${inputId}', ...) states exactly one of by= (how far to ` +
            'travel) and to= (where to land), both in design units; got ' +
            `by=${by} and to=${to}.`);
        }
        const origin = bank[inputId];
        const target = to !== null
          ? native(declaration, to) : origin + native(declaration, by as number);
        if (machine.clock !== null && inputId === machine.clock
            && target < origin) {
          // TIME NEVER REVERSES (`Clocked.move`, `clocked.py:2064-2082`),
          // checked exactly where the producer checks it: AFTER the by/to
          // exclusivity refusal and after `target` is computed, BEFORE the
          // clip. The order is observable -- a request stating both `by`
          // and `to` on a backwards clock gets the exclusivity message --
          // so it is mirrored rather than re-derived.
          //
          // A REFUSAL and not a stop: a stop reports a bound the machine
          // MET, and no bound was met. ZERO is admitted and falls straight
          // through: `target === origin` makes the clip return at once and
          // the event loop breaks on `delta === 0`.
          const asked = to === null ? `by=${by}` : `to=${to}`;
          throw new ClockedRequestError(
            `move('${inputId}', ${asked}) asks this machine's clock to run ` +
            `BACKWARDS: it stands at ${origin} seconds and the request ends ` +
            `at ${target}. Elapsed seconds never wrap and never reverse -- no ` +
            'bound was met and nothing stopped, the request has no meaning. ' +
            'Restore a snapshot taken at the earlier instant, or reset the ' +
            'machine, to stand before it again.');
        }

        // STEP 0: the request's travel is CLIPPED to the largest fraction
        // at which every compiled constraint is still satisfied, ONCE,
        // over the bank as it stands here, BEFORE the first event is
        // located.
        const levels = machine.bounds.map(
          (bound) => levelReading(machine, bound, bank));
        const { target: clippedTarget, stops } = clipped(levels, inputId, origin,
                                                         target);
        const working = { ...bank };
        const commits: ClockedCommit[] = [];
        let current = origin;
        const span = clippedTarget - origin;
        for (;;) {
          const delta = clippedTarget - current;
          if (delta === 0) break;
          const event = eventOn(working, inputId, current, delta);
          if (event === null) break;
          const { landing, firing } = event;
          // SYNCHRONOUS reads: every relation firing here reads the bank
          // as it stood BEFORE the event, including a state this same
          // event writes and a state another relation writes at it.
          // Declaration order is therefore not observable.
          const staged: Record<string, number> = {};
          const writers = new Map<string, LoadedCommit>();
          for (const relation of firing) {
            const written = committed(machine, relation, working, inputId,
                                      landing);
            for (const identifier of Object.keys(written)) {
              const first = writers.get(identifier);
              if (first !== undefined) {
                throw twoAnswers(identifier, first, relation, inputId, landing);
              }
              writers.set(identifier, relation);
              staged[identifier] = written[identifier];
            }
          }
          Object.assign(working, staged);
          working[inputId] = landing;
          commits.push({
            relations: firing.map((relation) => relation.description),
            fraction: span === 0 ? 1 : (landing - origin) / span,
            value: landing,
            targets: { ...staged },
          });
          if (COUNTING.counts !== null) count('events');
          current = landing;
        }
        working[inputId] = clippedTarget;
        judged(levels, working, inputId, by, to);
        // Nothing above touched the bank: a request refused anywhere
        // between here and its first event committed NOTHING.
        posed(working);
        const scale = declaration.scale;
        return {
          input: inputId,
          by,
          to,
          origin,
          end: clippedTarget,
          commits,
          admitted: (clippedTarget - origin) * (scale === null ? 1 : scale),
          stops,
        };
      });
    },

    snapshot: () => ({ identity: machine.identity, bank: { ...bank } }),

    restore(state: ClockedSnapshot): void {
      if (state === null || typeof state !== 'object'
          || typeof state.identity !== 'string') {
        throw new ClockedRequestError(
          'restore() takes a bank taken by machine.snapshot().');
      }
      if (state.identity !== machine.identity) {
        throw new ClockedRequestError(
          `that snapshot was taken over the machine ${state.identity} and ` +
          `this one is ${machine.identity}. A snapshot restores into the ` +
          'machine it was taken from: its drivers, its states and its ' +
          'relations are what its bank means.');
      }
      const standing = bank;
      const restored = { ...state.bank };
      // A snapshot carries no signal, so whatever glided when it was taken
      // stands from here on: a motor whose rate there is not the rate it
      // was captured with was gliding, and is captured where the glide
      // ends. Its part stands where it stood.
      const gliding = machine.rates.filter((rate) => evaluateExpression(
        machine, rate.rate, restored) !== restored[rate.memory.rate]);
      if (gliding.length > 0) {
        Object.assign(restored, capturedAt(machine, gliding, restored,
                                           restored, restored[CLOCK]));
      }
      posed(restored);
      // The pose took the snapshot: every signal on its way ends where
      // its input stood. A refused pose threw above and left them.
      endSignals(standing);
    },

    reset(): void {
      const standing = bank;
      posed({ ...machine.initial });
      endSignals(standing);
    },

    trigger(name: string): ClockedRequest {
      // The producer's own verb, mirrored where the producer put it
      // (`Sim.trigger` under a clocked root): resolve the instruction,
      // take its ONE entry, and delegate to `move`. Nothing converts,
      // rounds or clamps on the way -- `move` performs the one
      // `native()` conversion -- so the half-to-even agreement is
      // inherited rather than re-stated.
      const instruction = machine.instructions[name];
      if (instruction === undefined) {
        const declared = Object.keys(machine.instructions).sort()
          .map((one) => `'${one}'`).join(', ') || 'none';
        throw new ClockedRequestError(
          `trigger('${name}') names no declared instruction of this ` +
          `machine; declared: ${declared}.`);
      }
      // A request moves ONE input: an instruction naming several is sent
      // as the signals it states, together, and never as a request over
      // the first of them.
      const relative = instruction.by !== undefined;
      const stated = (relative ? instruction.by : instruction.targets) as
        Record<string, number>;
      const named = Object.keys(stated);
      if (named.length !== 1) {
        throw new ClockedRequestError(
          `trigger('${name}') makes the ONE request an instruction states, ` +
          `and '${name}' names ${named.length} drivers (${named.join(', ')}), ` +
          'which one request cannot move together: their signals are sent ' +
          'together by signalling the instruction.');
      }
      const [inputId, amount] = Object.entries(stated)[0];
      return this.move(inputId, relative ? { by: amount } : { to: amount });
    },

    signal(name: string, words: SignalWords = {}): void {
      withExpressions(() => {
        const given = (words ?? {}) as Record<string, unknown>;
        const instruction = machine.instructions[name];
        const sent = instruction !== undefined
          ? named(name, instruction, given)
          : [prepared(name, given.to, given.by, given.duration)];
        refuseMovingTogether(sent);
        const now = bank[CLOCK];
        for (const [inputId, declaration, origin, target, seconds] of sent) {
          const previous = signals.get(inputId);
          if (previous !== undefined) {
            signals.delete(inputId);
            previous.status = 'cancelled';
            previous.reached = origin;
            if (previous.listed) replaced.set(inputId, previous);
          }
          signals.set(inputId, {
            input: inputId, origin, began: now, target, ends: now + seconds,
            scale: declaration.scale, status: 'active', reached: null,
            listed: false,
          });
        }
      });
    },

    run(seconds: number): Run {
      return withExpressions(() => {
        checkedSeconds(seconds);
        return runTo(bank[CLOCK] + seconds, `the run machine.run(${seconds})`);
      });
    },

    step(): never {
      throw new ClockedRequestError(
        'step() asks this machine to integrate a tick. A clocked machine ' +
        'has no cadence: it has a few retained values, closed-form ' +
        'positions between events, and a commit at each event. Move a ' +
        'driver instead.');
    },

    rate(inputId: string): never {
      throw new ClockedRequestError(
        `rate('${inputId}', ...) asks this machine for a continuing ` +
        'velocity. A clocked machine has no cadence for one to run in: ' +
        'every gesture is ONE request on a straight path. Move a driver ' +
        'instead.');
    },
  };
}
