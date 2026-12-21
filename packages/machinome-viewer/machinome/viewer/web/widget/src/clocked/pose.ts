/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// Posing from a committed bank (ADR-046): a joint's placement is an
// expression over bank ids and a flexible leaf's `params` likewise, so
// the tree evaluates them from the scope one bank makes.

import type { BindingTable } from '../bindings';
import type { EvalScope } from '../evaluator';
import type { ChangeSet } from '../tree';
import { nest } from './scope';

/** The evaluation scope one CLOCKED bank makes (OpenSpec
 * `execute-the-commit`, design §10).
 *
 * The clock is a BANK ID like any other and needs no injection: it is in
 * `bank` already. `time` is the evaluator's `$t`, which no document of
 * the one form reads.
 */
export function clockedScope(bank: Record<string, number>, time: number,
                             bindings: BindingTable): EvalScope {
  return {
    time,
    drivers: nest(bank),
    get bindings() { return bindings.roots(); },
  };
}

/** What a frame's `moved` ids mean to the tree's bounded re-evaluation.
 *
 * `ChangeSet.drivers` already means "the qualified ids whose values
 * moved this frame", and a coordinate id is a qualified id -- so a
 * machine whose carry is idle re-evaluates only the nodes the moving
 * drum reaches. `time` is never claimed: nothing reads `$t`. */
export function posed(moved: readonly string[]): ChangeSet {
  return { time: false, drivers: new Set(moved) };
}
