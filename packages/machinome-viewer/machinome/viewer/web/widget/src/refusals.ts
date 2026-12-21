/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// What a page wrote before every machine was one machine, refused where it
// is called or given, naming what was called and what to write instead
// (OpenSpec `unify-the-simulation-model`, design Decision 4). The one
// module of the viewer that spells the removed words: each stays on the
// handle only as a function that throws, changing nothing.

/** Refuse `called`, saying what to write instead. */
function refused(called: string, write: string): never {
  throw new Error(`${called} is no longer a member of the viewer: ${write}.`);
}

const shown = (value: unknown): string =>
  typeof value === 'string' ? `'${value}'` : String(value);

/** The removed members of the viewer's handle. */
export const VIEWER_REFUSALS = {
  run: (): never => refused('viewer.run()',
    'write viewer.machine(), which every machine has'),
  setDriver: (id: string, value: number): never => refused(
    `viewer.setDriver(${shown(id)}, ${shown(value)})`,
    `send machine().signal(${shown(id)}, {to: ${shown(value)}})`),
  driver: (id: string): never => refused(`viewer.driver(${shown(id)})`,
    `read machine().state()[${shown(id)}]`),
  onDriverChange: (_listener: unknown): never => refused(
    'viewer.onDriverChange(listener)',
    'subscribe with viewer.onMachineChange(listener)'),
  setTime: (time: number): never => refused(`viewer.setTime(${shown(time)})`,
    'let time pass with machine().run(seconds) on a stopped machine, or '
    + "open the export page at an instant from rest with ?t=seconds"),
  trigger: (name: string): never => refused(`viewer.trigger(${shown(name)})`,
    `send machine().signal(${shown(name)})`),
};

/** The removed verbs of the machine. */
export const MACHINE_REFUSALS = {
  move: (input: string, _request?: unknown): never => refused(
    `machine().move(${shown(input)}, ...)`,
    `send machine().signal(${shown(input)}, {to or by, duration})`),
  trigger: (name: string): never => refused(`machine().trigger(${shown(name)})`,
    `send machine().signal(${shown(name)})`),
  step: (): never => refused('machine().step()',
    'let time pass with machine().run(seconds) on a stopped machine'),
  rate: (input: string, rate: number): never => refused(
    `machine().rate(${shown(input)}, ${shown(rate)})`,
    'a motor is written in the model with rate= on its drives, and a signal '
    + 'on the input that switches it turns it on and off'),
  clockPlaying: (): never => refused('machine().clockPlaying()',
    "nothing replaces it: a machine's time runs from the moment it is loaded "
    + 'until the page calls machine().stop()'),
  setClockPlaying: (playing: boolean): never => refused(
    `machine().setClockPlaying(${shown(playing)})`,
    'let time run with machine().run() and stop it with machine().stop()'),
  drawing: (): never => refused('machine().drawing()',
    'nothing replaces it: the bank at each frame is the motion, and there is '
    + 'no drawn transition to wait for; read machine().state()'),
};

/** What a mount option of the timeline or of the stepped run says to
 * write, by its name. */
const OPTIONS: Record<string, string> = {
  animation: 'there is no timeline: a machine runs from the moment it is '
    + 'loaded',
  autoplay: 'a machine runs from the moment it is loaded; a page stops it '
    + 'with machine().stop()',
  time: 'let time pass with machine().run(seconds) on a stopped machine, or '
    + 'open the export page at an instant from rest with ?t=seconds',
};

const RUN_OPTIONS: Record<string, string> = {
  dt: 'there is no step',
  record: 'machine().run(seconds) answers the record of the run it makes',
  autostart: 'a machine runs from the moment it is loaded',
  nudge: "nothing replaces it: the panel's nudge takes the pace the model's "
    + 'own instruction states',
  jog: "nothing replaces it: the panel's jog takes the pace the model's own "
    + 'instruction states',
};

/** Refuse, at mount and before anything is loaded, a mount option that
 * paced the timeline or the stepped run. */
export function refuseMountOptions(options: Record<string, unknown>): void {
  for (const [key, write] of Object.entries(OPTIONS)) {
    if (options[key] !== undefined) {
      throw new Error(
        `the mount option \`${key}\` is no longer read: ${write}.`);
    }
  }
  const run = options.run;
  if (run === undefined) return;
  const given = run !== null && typeof run === 'object'
    ? Object.keys(run as object) : [];
  const key = given.find((one) => one in RUN_OPTIONS);
  throw new Error(key === undefined
    ? 'the mount option `run` is no longer read: a machine runs from the '
      + 'moment it is loaded.'
    : `the mount option \`run: {${key}}\` is no longer read: `
      + `${RUN_OPTIONS[key]}.`);
}

/** The blocks a document of an earlier form carried, refused by name in a
 * document of the one form. */
export const REMOVED_BLOCKS = ['program', 'clocked', 'animation'] as const;

/** Refuse the export page's `?autoplay=`: a machine runs from the moment
 * it is loaded, and `?t=` states an instant. */
export function refuseAutoplayQuery(value: string): never {
  throw new Error(
    `?autoplay=${value} is no longer read by the export page: a machine runs `
    + 'from the moment it is loaded; open the page at an instant from rest '
    + 'with ?t=seconds.');
}

/** Refuse a speed of zero: time is stopped by `machine().stop()`. */
export function refuseSpeedZero(speed: unknown): void {
  if (speed === 0) {
    throw new Error(
      'setSpeed(0) would stop time, which a speed does not do: the speed is '
      + "a positive multiple of real time; stop the machine's time with "
      + 'machine().stop().');
  }
}
