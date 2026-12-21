/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// What a part's gesture reports beside the pointer (OpenSpec
// `drive-the-run-on-screen`, design D7), decided here in node.

import { describe, expect, it } from 'vitest';
import { formatOutcome } from './runControls';

describe('formatOutcome', () => {
  it('says nothing for a control nobody has pressed', () => {
    expect(formatOutcome(null)).toBe('');
  });

  it('says how far a blocked request actually got', () => {
    // The pilot's own sentence: the travel the machine actually made,
    // with nothing remembering the rest.
    expect(formatOutcome({ status: 'blocked', admitted: 12.5, unit: 'mm',
                           message: null })).toBe('blocked after 12.5 mm');
  });

  it('carries the run\'s own reason for a refusal', () => {
    expect(formatOutcome({
      status: 'refused', admitted: null, unit: 'digit',
      message: "'units_entry' is already owned by a move command",
    })).toBe("refused: 'units_entry' is already owned by a move command");
  });

  it('names the other three outcomes plainly', () => {
    const report = (status: 'completed' | 'cancelled' | 'active') => ({
      status, admitted: 1, unit: 'digit', message: null,
    });
    expect(formatOutcome(report('completed'))).toBe('completed');
    expect(formatOutcome(report('cancelled'))).toBe('cancelled');
    expect(formatOutcome(report('active'))).toBe('running…');
  });
});

// OpenSpec `export-one-layer` (viewer), design Decision 5 and K2: with
// `unscoped`, the running chrome lists every input and instruction by its
// whole id and offers no descent. The flag goes through `overrides`, so
// this file loads on a build that does not know it.