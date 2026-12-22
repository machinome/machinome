/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// What a gesture on a part asks for and what became of it (OpenSpec
// `drive-the-run-on-screen`, design D3, D7): a quantum of travel over a
// duration, and the report written beside the pointer.

import { formatDisplay } from './controls';

/** What a nudge ASKS FOR: a relative travel over a duration. Never a
 * coordinate, and never written anywhere by the editor that sets it. */
export interface NudgePlan {
  /** Design units of travel, signed by the button pressed. */
  amount: number;
  /** Simulated seconds the travel is spread over. */
  seconds: number;
}

export type OutcomeStatus =
  'active' | 'completed' | 'blocked' | 'refused' | 'cancelled';

/** A stop as a report names it: the coordinate it stopped, the side of
 * its range, and what the bound was worth there. */
export interface ReportedStop {
  coordinate: string;
  side: 'low' | 'high';
  bound: number;
}

/** What became of the last request a control issued (design D7). */
export interface OutcomeReport {
  status: OutcomeStatus;
  /** The travel the machine actually ADMITTED, in design units; null
   * for a request the run declined before it could move at all. */
  admitted: number | null;
  unit: string | null;
  /** The run's own message, for a refusal. */
  message: string | null;
  /** The stops that halted a blocked signal's input. */
  stops?: readonly ReportedStop[];
}

/** The coordinates that held a blocked signal, each with the side of its
 * range and its bound: `knob.travel (high 9)`. */
export function heldBy(stops: readonly ReportedStop[]): string {
  return stops
    .map((stop) => `${stop.coordinate} (${stop.side} ${formatDisplay(stop.bound)})`)
    .join(', ');
}

export function formatOutcome(report: OutcomeReport | null): string {
  if (report === null) {
    return '';
  }
  const unit = report.unit === null ? '' : ` ${report.unit}`;
  switch (report.status) {
    case 'active':
      return 'running…';
    case 'blocked': {
      const blocked = report.admitted === null
        ? 'blocked'
        : `blocked after ${formatDisplay(report.admitted)}${unit}`;
      const stops = report.stops ?? [];
      return stops.length === 0 ? blocked : `${blocked}, held by ${heldBy(stops)}`;
    }
    case 'refused':
      return report.message === null
        ? 'refused' : `refused: ${report.message}`;
    case 'cancelled':
      return 'cancelled';
    default:
      return 'completed';
  }
}
