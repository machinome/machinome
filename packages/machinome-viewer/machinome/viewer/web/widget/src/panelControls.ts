/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// What the panel of one machine shows, decided as pure data (OpenSpec
// `execute-the-commit`, design §13; `unify-the-simulation-model`, design
// Decision 6). Nothing here touches the DOM, three.js or the machine: it
// reads the loaded machine's tables, the focused assembly path and the
// bank, and returns the controls a layer has, and what each gesture sends.
// `viewer.ts` renders exactly this and sends the signals through the door
// a page's `machine().signal` takes.
//
// Every key of `drivers` is an input a person may move: a HANDLE, with a
// nudge and a jog in each direction. No key of `states` ever is: a state is
// a READOUT, following the bank. The machine's clock is neither: it runs
// from the moment the machine is loaded, and the panel shows no elapsed
// time and offers no transport -- only the speed ladder, by which a frame's
// wall seconds become the machine's.

import {
  BreadcrumbSegment, ControlPath, breadcrumb, displayValue, formatDisplay,
  formatReadout, navigableChildren, scopedIds, SliderPlan,
} from './controls';
import { ladderFor } from './playback';
import { heldBy } from './runControls';
import type { OutcomeReport, OutcomeStatus } from './runControls';
import type { Stop } from './runtime/machine';
import { ManifestDriver, ManifestInstruction } from './types';

export type { OutcomeStatus };

/** What became of the last request a control issued (design §13), on
 * `runControls.ts`'s own shape, widened by the STOPS that blocked the
 * signal, each as the run reported it.
 *
 * A gesture an interlock holds is REPORTED, not swallowed: `admitted: 0`
 * with a stop naming the coordinate, the side and the bound is what a
 * maker must see when the knob will not move, and it is the difference
 * between an operable machine and a broken control. */
export interface PanelOutcome extends OutcomeReport {
  stops: readonly Stop[];
  /** Every input the signal moved, where it got to, in its own unit, and
   * the stops that halted it. */
  entries?: readonly { input: string; status: OutcomeStatus;
                       admitted: number; unit: string | null;
                       stops?: readonly Stop[] }[];
}

/** One driver's control: a HANDLE. */
export interface PanelInputControl {
  /** The qualified id: what `move` is called with. */
  id: string;
  label: string;
  unit: string | null;
  /** The banked position in NATIVE units. */
  value: number;
  /** The same position in DESIGN units -- what a request speaks. */
  display: number;
  readout: string;
  /** The slider, where the driver declares a `range`. `range` remains
   * PRESENTATION and never a clamp: a request past it is admitted
   * exactly as the framework admits one. */
  slider: SliderPlan | null;
  /** True when there is no range and the value needs a number field. */
  numeric: boolean;
  /** True when the banked value lies outside the declared travel: the
   * thumb is pinned at an end while the readout stays truthful. */
  pinned: boolean;
  /** How far a ± press asks for, in DESIGN units. */
  nudge: number;
  outcome: PanelOutcome | null;
  driver: ManifestDriver;
}

/** One state's readout: follow-only, and NEVER the source of a signal. */
export interface PanelReadout {
  id: string;
  label: string;
  unit: string | null;
  value: number;
  display: number;
  readout: string;
  kind: 'state';
}

/** One declared instruction, LISTED and PRESSABLE (OpenSpec
 * `play-the-instruction`, design §9). A press is ONE request the machine
 * makes at once and the viewer DRAWS over the declared duration, so the
 * control carries the outcome of the last press exactly as
 * `RunInstructionControl` does -- the travel admitted, the stops that
 * truncated it, or the refusal's own message -- and nothing else. */
export interface PanelInstructionControl {
  name: string;
  label: string;
  outcome: PanelOutcome | null;
}

/** As much of a loaded machine as the chrome reads. `LoadedMachine`
 * satisfies it; a test hand-writes one. */
export interface PanelMachineView {
  drivers: Readonly<Record<string, ManifestDriver>>;
  states: Readonly<Record<string, ManifestDriver>>;
  instructions: Readonly<Record<string, ManifestInstruction>>;
  clock: string | null;
}

/** The speed ladder the panel offers on every machine: the speed, a
 * multiple of real time, and the rungs offered. */
export interface SpeedPlan {
  speed: number;
  ladder: number[];
}

export interface PanelControlsInput {
  /** The machine the document carries, or null for a document that
   * carries none -- which is every document below version 8. */
  machine: PanelMachineView | null;
  /** The committed bank, in NATIVE units, by qualified id. */
  values: Record<string, number>;
  focus: ControlPath | null;
  rootLabel?: string;
  /** Present every input, state, clock and instruction whatever the focus,
   * each labelled by its whole id, and offer no descent (OpenSpec
   * `export-one-layer`, design Decision 5). */
  unscoped?: boolean;
  /** Per-input nudge amounts a maker has edited, in DESIGN units. */
  nudge?: Readonly<Record<string, number>>;
  /** The last outcome of each control, by input id or by instruction
   * name. */
  outcomes?: Readonly<Record<string, PanelOutcome | null>>;
  /** The speed, a multiple of real time. */
  speed?: number;
  /** The message of the run the machine refused, which stopped its time,
   * or null. */
  refusal?: string | null;
}

export interface PanelControlLayer {
  /** Whether this document has panel at all. */
  present: boolean;
  breadcrumb: BreadcrumbSegment[];
  /** The next path segments that lead to a declaring layer. */
  children: string[];
  inputs: PanelInputControl[];
  readouts: PanelReadout[];
  instructions: PanelInstructionControl[];
  /** The speed ladder, on every machine. */
  speed: SpeedPlan;
  /** A run the machine refused, reported across the panel, or null. */
  refusal: string | null;
}

/** One design unit a press: what a nudge asks for until a maker edits
 * it. */
export const DEFAULT_NUDGE = 1;

/** The pace of a gesture on a handle NO DECLARED TRAVEL NAMES, in seconds
 * of the machine's time: a nudge of any amount takes a fifth of a second
 * (OpenSpec `unify-the-simulation-model`, page item 4). A nudge that
 * teleports is a nudge nobody can watch; a fifth of a second is long
 * enough to see the carry throw and short enough to feel like a button. */
export const GESTURE_SECONDS = 0.2;

/** How long, in seconds of the machine's time, a gesture on `inputId`
 * travelling `admitted` design units takes: the pace the model's own
 * instruction states for that input, `duration x |admitted| / |by|`, or
 * `GESTURE_SECONDS` where none does (OpenSpec `draw-at-the-declared-tempo`,
 * design D1-D3, read in machine seconds by `unify-the-simulation-model`).
 * The Curta's `'Turn crank': by crank_rotation 360 over 2 s` is the case:
 * a nudge of 90 takes half a second.
 *
 * Only a `by=` instruction states a pace: a `targets=` instruction states
 * where its input lands, a different travel from every bank; a declared
 * travel of zero states none. Where several state one, the FIRST the
 * document declares wins. A declared duration of zero is honoured, and a
 * travel no arithmetic turns into a finite duration takes the fallback. */
export function gestureSeconds(
  inputId: string,
  admitted: number,
  instructions: Readonly<Record<string, ManifestInstruction>>,
): number {
  for (const name of Object.keys(instructions)) {
    const declared = instructions[name].by?.[inputId];
    if (declared === undefined || !Number.isFinite(declared)
        || declared === 0) {
      continue;
    }
    const seconds = instructions[name].duration
      * Math.abs(admitted) / Math.abs(declared);
    return Number.isFinite(seconds) ? seconds : GESTURE_SECONDS;
  }
  return GESTURE_SECONDS;
}

/** What a nudge sends: one signal on `inputId` `by` the amount shown,
 * signed by the direction pressed, over the pace the model's own
 * instruction states for that input or `GESTURE_SECONDS` where it states
 * none, in the machine's seconds. */
export function nudgeSignal(
  inputId: string, by: number,
  instructions: Readonly<Record<string, ManifestInstruction>>,
): { by: number; duration: number } {
  return { by, duration: gestureSeconds(inputId, by, instructions) };
}

/** What a value committed in a handle's editor sends: one signal `to` it,
 * over the time the input's pace takes for the travel from where it
 * stands, as the panel drew a typed value before signals. */
export function valueSignal(
  inputId: string, to: number, stands: number,
  instructions: Readonly<Record<string, ManifestInstruction>>,
): { to: number; duration: number } {
  return { to, duration: gestureSeconds(inputId, to - stands, instructions) };
}

/** The shortest a move of the hand on a slider's thumb is taken to last,
 * in wall seconds: a sixtieth, one frame of most screens. Two moves the
 * browser reports in one frame would otherwise ask for a signal of next to
 * no time, a jump. */
export const SHORTEST_MOVE_SECONDS = 1 / 60;

/** What a move of a slider's thumb sends: one signal `to` where the thumb
 * is (design units, as the editor speaks), lasting the wall seconds the
 * hand `took` since its last move times the `speed` -- in the machine's
 * seconds, so the input follows the hand at the hand's own speed on the
 * wall -- never under `SHORTEST_MOVE_SECONDS` of the wall. A thumb moved
 * with no time of a hand to measure (`took` null: the first move after the
 * hand takes hold, a click on the track, a key) goes over the input's own
 * pace, as a typed value does. */
export function slideSignal(
  inputId: string, to: number, stands: number, took: number | null,
  speed: number,
  instructions: Readonly<Record<string, ManifestInstruction>>,
): { to: number; duration: number } {
  if (took === null) return valueSignal(inputId, to, stands, instructions);
  return { to, duration: Math.max(took, SHORTEST_MOVE_SECONDS) * speed };
}

/** What a drag says at its row when one of its signals ends: that signal's
 * report, its travel made the drag's own -- from where the input stood
 * when the hand took the thumb (`from`) to where the signal, sent with the
 * input at `sentFrom`, left it, in design units. Each signal of a drag
 * replaces the one before it, so the last one's report, made so, is the
 * drag's whole travel. A report on its way or refused is left as it is. */
export function dragOutcome(report: PanelOutcome, from: number,
                            sentFrom: number): PanelOutcome {
  if (report.admitted === null) return report;
  const before = sentFrom - from;
  return {
    ...report,
    admitted: before + report.admitted,
    entries: report.entries?.map((entry) => ({
      ...entry, admitted: before + entry.admitted,
    })),
  };
}

/** How many seconds of the machine's time one signal of a jog on an input
 * with no range carries; the panel sends the next before it ends, for as
 * long as the jog is held. */
export const JOG_SECONDS = 1;

/** What a held jog sends, from where the input `stands` (design units):
 * toward the end of its range in `direction`, at the speed a nudge of
 * `amount` moves (its amount over its duration); on an input with no range,
 * `JOG_SECONDS` of that speed. Null where there is nothing to send: the
 * input at or past that end, or a pace of no speed. */
export function jogSignal(
  inputId: string, driver: ManifestDriver, stands: number, direction: number,
  amount: number,
  instructions: Readonly<Record<string, ManifestInstruction>>,
): { to: number; duration: number } | { by: number; duration: number } | null {
  const seconds = gestureSeconds(inputId, amount, instructions);
  const speed = Math.abs(amount) / seconds;
  if (!(speed > 0) || !Number.isFinite(speed)) return null;
  const sign = direction < 0 ? -1 : 1;
  const range = driver.range;
  if (range === null || range.length !== 2
      || range.some((one) => one === null || !Number.isFinite(one))) {
    return { by: sign * speed * JOG_SECONDS, duration: JOG_SECONDS };
  }
  const end = sign > 0 ? Math.max(...(range as number[]))
    : Math.min(...(range as number[]));
  const travel = (end - stands) * sign;
  if (!(travel > 0)) return null;
  return { to: end, duration: travel / speed };
}

function segments(id: string): string[] {
  return id.split('.');
}

function sliderPlan(display: number,
                    driver: ManifestDriver): SliderPlan | null {
  const range = driver.range;
  if (range === null || range.length !== 2
      || range.some((one) => one === null || !Number.isFinite(one))) {
    return null;
  }
  const [min, max] = range as number[];
  return {
    min,
    max,
    step: driver.dtype === 'int' ? 1 : null,
    position: Math.min(Math.max(display, min), max),
  };
}

/** One input's control, at one committed native value. Exported because
 * an accepted request re-derives exactly this and nothing else. */
export function panelInputControl(
  id: string, driver: ManifestDriver, value: number,
  nudge: number = DEFAULT_NUDGE,
  outcome: PanelOutcome | null = null,
): PanelInputControl {
  const display = displayValue(value, driver);
  const slider = sliderPlan(display, driver);
  return {
    id,
    label: segments(id).slice(-1)[0],
    unit: driver.unit,
    value,
    display,
    readout: formatReadout(display),
    slider,
    numeric: slider === null,
    // The range bounds the THUMB, never the value: a machine driven past
    // its travel says so instead of pretending it stopped.
    pinned: slider !== null && slider.position !== display,
    nudge,
    outcome,
    driver,
  };
}

/** A READOUT's text. An INTEGER coordinate reads as the whole number
 * it is.
 *
 * `formatReadout`'s four fixed decimals are a CONTINUOUS quantity's
 * policy: a readout that changes sixty times a second under a drag
 * wants one constant shape rather than the shortest one. A state the
 * machine commits as an integer has no fraction to report, and `5.0000`
 * claims a precision the coordinate has not got. A SCALED int still
 * reads as a float, because its DESIGN value is not whole. */
function readoutText(display: number, declaration: ManifestDriver): string {
  return declaration.dtype === 'int' && Number.isInteger(display)
    ? String(display) : formatReadout(display);
}

function readoutOf(id: string, declaration: ManifestDriver,
                   value: number): PanelReadout {
  const display = displayValue(value, declaration);
  return {
    id,
    label: segments(id).slice(-1)[0],
    unit: declaration.unit,
    value,
    display,
    readout: readoutText(display, declaration),
    kind: 'state',
  };
}

/** Everything the panel shows for one focused layer. */
export function panelControlLayer(
  input: PanelControlsInput): PanelControlLayer {
  const machine = input.machine;
  if (machine === null) {
    return {
      present: false,
      breadcrumb: breadcrumb(input.focus, input.rootLabel),
      children: [],
      inputs: [],
      readouts: [],
      instructions: [],
      speed: { speed: input.speed ?? 1, ladder: ladderFor(input.speed ?? 1) },
      refusal: input.refusal ?? null,
    };
  }
  const driverIds = Object.keys(machine.drivers);
  const stateIds = Object.keys(machine.states);
  const instructionNames = Object.keys(machine.instructions);
  const nudge = input.nudge ?? {};
  const outcomes = input.outcomes ?? {};
  const unscoped = input.unscoped === true;
  const within = (ids: string[]): string[] =>
    unscoped ? ids : scopedIds(ids, input.focus);
  const named = <T extends { label: string }>(control: T, id: string): T =>
    unscoped ? { ...control, label: id } : control;
  // A state is a readout; the clock is not shown at all.
  const readouts: PanelReadout[] = within(stateIds).map((id) => named(
    readoutOf(id, machine.states[id],
              input.values[id] ?? machine.states[id].default), id));
  const speed = input.speed ?? 1;
  return {
    present: true,
    breadcrumb: breadcrumb(input.focus, input.rootLabel),
    speed: { speed, ladder: ladderFor(speed) },
    refusal: input.refusal ?? null,
    inputs: within(driverIds).map((id) => named(panelInputControl(
      id, machine.drivers[id],
      input.values[id] ?? machine.drivers[id].default,
      nudge[id] ?? DEFAULT_NUDGE,
      outcomes[id] ?? null,
    ), id)),
    readouts,
    // An instruction's outcome is keyed by its NAME, in the same table a
    // driver's is keyed by its id: one press, one report, where it was
    // made.
    instructions: within(instructionNames).map((name) => ({
      name,
      label: unscoped ? name : segments(name).slice(-1)[0],
      outcome: outcomes[name] ?? null,
    })),
    children: unscoped ? [] : navigableChildren(
      [...driverIds, ...stateIds, ...instructionNames],
      input.focus),
  };
}

/** One handle the panel must rewrite while a drawing runs, and one
 * readout. A narrow pair, not a control: the panel is NOT rebuilt per
 * frame (design §9), so what a frame changes is a field's text and a
 * thumb's position and nothing else. */
export interface FollowedInput {
  id: string;
  /** The position in DESIGN units, as the field shows it. */
  display: number;
  readout: string;
  /** The thumb, where the driver declares a range. The range bounds the
   * THUMB and never the value, exactly as it does in a rebuilt panel. */
  slider: SliderPlan | null;
}

export interface FollowedReadout {
  id: string;
  display: number;
  readout: string;
}

export interface Following {
  inputs: FollowedInput[];
  readouts: FollowedReadout[];
}

/** What a drawn frame rewrites in the panel: the moved ids, split into
 * the handles and the readouts that carry them, each saying what the
 * rebuilt panel would have said (OpenSpec `play-the-instruction`, design
 * §9).
 *
 * `moved` comes from the drawing's own frame, so no comparison is made
 * twice, and an id the focused machine declares nowhere is passed over
 * rather than invented. */
export function panelFollowing(machine: PanelMachineView,
                                 bank: Record<string, number>,
                                 moved: readonly string[]): Following {
  const inputs: FollowedInput[] = [];
  const readouts: FollowedReadout[] = [];
  for (const id of moved) {
    const value = bank[id];
    if (value === undefined) continue;
    const driver = machine.drivers[id];
    if (driver !== undefined) {
      const display = displayValue(value, driver);
      inputs.push({
        id,
        display,
        readout: formatReadout(display),
        slider: sliderPlan(display, driver),
      });
      continue;
    }
    const declaration = machine.states[id];
    if (declaration === undefined) continue;
    const display = displayValue(value, declaration);
    readouts.push({
      id, display, readout: readoutText(display, declaration),
    });
  }
  return { inputs, readouts };
}

/** What a control says about its last signal (design §13): on its way,
 * how far it got and why it ended, every input a signal moved, or the
 * machine's refusal. */
export function formatPanelOutcome(report: PanelOutcome | null): string {
  if (report === null) return '';
  if (report.status === 'refused') {
    return report.message === null ? 'refused' : `refused: ${report.message}`;
  }
  if (report.status === 'active') return 'running…';
  if (report.entries !== undefined && report.entries.length > 1) {
    return report.entries.map((entry) => `${entry.input} ${ended(
      entry.status, entry.admitted, entry.unit, entry.stops ?? [])}`).join('; ');
  }
  return ended(report.status, report.admitted, report.unit, report.stops);
}

function ended(status: OutcomeStatus, admitted: number | null,
               unit: string | null, stops: readonly Stop[]): string {
  const travelled = admitted === null
    ? '' : `${formatDisplay(admitted)}${unit === null ? '' : ` ${unit}`}`;
  if (status === 'cancelled') {
    return admitted === null ? 'cancelled' : `cancelled after ${travelled}`;
  }
  if (status === 'blocked') {
    // The travel admitted, and the coordinate that stopped it.
    const blocked = admitted === null ? 'blocked' : `blocked after ${travelled}`;
    return stops.length === 0 ? blocked : `${blocked}, held by ${heldBy(stops)}`;
  }
  return admitted === null ? 'completed' : `moved ${travelled}`;
}
