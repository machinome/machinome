/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The declared drivers and instructions of the mounted document (ADR-056
// stage 3b, design D3), as the handle's `drivers()` and `instructions()`
// answer them. Their values are the machine's bank; nothing here holds or
// moves one.
//
// `range` is never a clamp. A machine can be driven past its declared
// travel -- that is what a crash is -- and the framework refuses to
// invent a limit the declaration did not state.

import { DriverScope } from './evaluator';
import { ManifestDriver, ManifestInstruction } from './types';
import { nest } from './runtime/scope';

export type DriverListener = (id: string, value: number) => void;

/** `target`, in design units, as native driver state.
 *
 * The same arithmetic `Driver.native` performs in Python, and performed
 * ONCE, here, when a design-unit target becomes machine state. Integer
 * dtypes round half to EVEN, as Python's `round` does,
 * so a target landing exactly between two native units converts to the
 * same one in both runtimes.
 */
export function toNative(target: number, driver: ManifestDriver): number {
  const value = driver.scale === null || driver.scale === undefined
    ? target : target / driver.scale;
  return driver.dtype === 'int' ? roundHalfToEven(value) : value;
}

function roundHalfToEven(value: number): number {
  const floor = Math.floor(value);
  const rest = value - floor;
  if (rest > 0.5) return floor + 1;
  if (rest < 0.5) return floor;
  return floor % 2 === 0 ? floor : floor + 1;
}

export class DriverStore {
  private table: Record<string, ManifestDriver> = {};
  private events: Record<string, ManifestInstruction> = {};

  constructor(
    table: Record<string, ManifestDriver> = {},
    instructions: Record<string, ManifestInstruction> = {},
  ) {
    this.reconcile(table, instructions);
  }

  /** Adopt a newly published document's tables. */
  reconcile(table: Record<string, ManifestDriver>,
            instructions: Record<string, ManifestInstruction>): void {
    this.table = table;
    this.events = instructions;
  }

  /** The declared drivers, verbatim -- a copy, so a host inspecting the
   * document cannot edit the document. */
  drivers(): Record<string, ManifestDriver> {
    return Object.fromEntries(
      Object.entries(this.table).map(([id, driver]) => [id, { ...driver }]),
    );
  }

  /** The declared instructions, verbatim, in design units: `by` a travel
   * or `targets` a landing, and a duration. */
  instructions(): Record<string, ManifestInstruction> {
    return Object.fromEntries(
      Object.entries(this.events).map(([name, entry]) => [name, {
        ...(entry.targets === undefined
          ? {} : { targets: { ...entry.targets } }),
        ...(entry.by === undefined ? {} : { by: { ...entry.by } }),
        duration: entry.duration,
      }]),
    );
  }

  /** The declared defaults as the expressions read them, nested by
   * qualified id at every segment: what poses a tree before a machine
   * stands. */
  scope(): DriverScope {
    return nest(Object.fromEntries(Object.entries(this.table)
      .map(([id, driver]) => [id, driver.default])));
  }
}
