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
    file: 'app/app.test.tsx',
    task: '4.7',
    why: '`usePlay` played `machine().trigger`, and P6 and Q6 read '
      + '`viewer.run()`; neither member stands',
  },
  {
    file: 'src/app.test.ts',
    task: '4.9',
    why: 'its documents are of version 8 with a part read by `$t`, and what '
      + 'it checks is the app shown in place of the clocked panel and the '
      + 'animation bar, which the panel of one machine replaces',
  },
  {
    file: 'src/document-controls.test.ts',
    task: '4.8',
    why: 'the controls table read on a document carrying a program, moved '
      + 'here from `document.test.ts` unchanged; controls on every machine',
  },
  {
    file: 'src/layers.test.ts',
    task: '4.9',
    why: 'its documents are of versions 3 and 5, and its V16 and V17 check '
      + 'the posed and running panels of a one-layer document',
  },
  {
    file: 'src/look.test.ts',
    task: 'none of 4.7 to 4.16 names it',
    why: 'it reads `tests/fixtures/materials/` at version 16, `running` a '
      + 'program: the fixtures regenerated at version 17 by the '
      + "framework's `tests/materials_project/export_fixtures.py`",
  },
  {
    file: 'src/follow-the-slider.test.ts',
    task: '4.11',
    why: 'the drag of ADR-081 on documents of versions before 17; rewritten '
      + "to the pilot's answer of 4.10",
  },
  {
    file: 'src/clocked/drawing.test.ts',
    task: '4.9',
    why: 'the drawn transitions of requests, which the runtime no longer '
      + 'makes; deleted with `clocked/drawing.ts`',
  },
  {
    file: 'src/develop.test.ts',
    task: '4.14',
    why: 'it holds the development page to mounting with `animation` and '
      + '`autoplay`, which are refused at mount; the page now mounts with '
      + 'neither',
  },
  {
    file: 'src/draw-on-change.test.ts',
    task: '4.9',
    why: 'documents of versions before 17; its moving cases are the '
      + 'timeline, the ramps, the clock transport, the run, a drawn press and '
      + 'a press on a part; the frame at rest and the frame a motor moves are '
      + '`machine-handle.test.ts`\'s',
  },
  {
    file: 'src/machine-change.test.ts',
    task: '4.7',
    why: 'a version 8 document, and the notifications of requests, drawings, '
      + 'the clock transport and a dragged slider; what a frame tells a page '
      + 'is `machine-handle.test.ts`\'s',
  },
];
