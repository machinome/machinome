/*
 * machinome-viewer - the browser viewer for machinome models
 * Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
 * SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
 */

// The test files that wait for a later task of OpenSpec
// `unify-the-simulation-model`, each with the task it waits for and why.
// `vitest.config.ts` excludes these and nothing else: a test file not on
// this list must pass. Each task that takes a file up takes it off.

export interface Waiting {
  /** The test file, from the widget's folder. */
  file: string;
  /** The task of the viewer's `tasks.md` it waits for. */
  task: string;
  why: string;
}

export const WAITING: readonly Waiting[] = [
  {
    file: 'src/follow-the-slider.test.ts',
    task: '4.11',
    why: 'the drag of ADR-081 on documents of versions before 17; rewritten '
      + "to the pilot's answer of 4.10",
  },
  {
    file: 'src/draw-on-change.test.ts',
    task: '4.9, left by its builder',
    why: 'it imports the deleted `run/runtime` and mounts twelve documents '
      + 'of versions 2 to 14, four of them committed fixtures no generator '
      + 'here writes at 17 (`touched`, `spinner`, `marked`, `calculator`); '
      + 'its moving cases (M1 to M7, W1, G1) are ramps, the timeline, the '
      + 'clock transport, the run and drawn presses, each to be written '
      + 'again as signals and motors; the panel, the frame at rest and a '
      + 'frame a motor moves are `panel.test.ts`\'s and '
      + '`machine-handle.test.ts`\'s',
  },
  {
    file: 'src/develop.test.ts',
    task: '4.14',
    why: 'it holds the development page to mounting with `animation` and '
      + '`autoplay`, which are refused at mount; the page now mounts with '
      + 'neither',
  },
];
