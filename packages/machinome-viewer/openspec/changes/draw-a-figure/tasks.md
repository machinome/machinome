The companion of the framework's `pose-a-figure-by-its-bones`, whose tasks say how the cycle is run. The work here starts when the framework's task 7.3 has written `tests/fixtures/figure/`; tests on hand-made documents may start before.

The widget is `packages/machinome-viewer/machinome/viewer/web/widget`. One test file: `env -C <widget> npx vitest run src/<file>.test.ts`; the types: `npx tsc --noEmit`; the bundle: `npm run build`. The Python suite runs from `packages/machinome-viewer` with `<bench>/.venv/bin/python -m pytest`. Nothing is installed (no `npm install`, no `npm ci`, no `scripts/check-dist`). One heavy job at a time. Reds, faults and numbers go into this change's `evidence.md` as each task ends.

## 1. Establish the cycle

- [x] 1.1 (Reviewer) Review with the framework's change, `openspec validate draw-a-figure --strict`, and commit in the same planning commit.
- [x] 1.2 Build the bundle on the unchanged source and record its SHA-256; keep it for the comparison of 5.2.

## 2. Red first

- [x] 2.1 `src/figure.test.ts`: the committed export at its three states against `posed.json`, within 0.0001 mm; the bounds enclosing every posed vertex at each state, and equal to a rigid part's for a part one bone carries; vertices bent, counted, over a hundred `partOnScreen` calls with nothing moved, and over fifty probes after one pose; a press on the raised hand and on its place at rest; `reads`, `free`, `animated` and the raising of the picture; a turn that is not finite, nothing moved; colours by state; hide, layers, highlight, ghost and put back; two figures over one file, one request and one geometry; a republish of file, bones and turns; `artifactChanged` on a skin; disposal, counted; each refusal of a document and of a file.
- [x] 2.2 Extend `src/version.test.ts` and `tests/test_documentation.py` for API 38 and version 18; `tests/` for the capture stage's copy of a figure's files. Keep every red.

## 3. The reader

- [x] 3.1 `src/types.ts`; `assertFigures` and the walk of names in `src/viewer.ts`; `positionReads` (design, Decisions 2 and 7).
- [x] 3.2 `SKIN_READING` in `src/figure.ts` (Decision 3).
- [x] 3.3 `package.json`'s two numbers. Correct the pins of 17 and 37 in the widget's sources and tests after keeping their red.

## 4. The drawing

- [x] 4.1 `src/figure.ts`: the skeleton, the motions, the bounds, the bent vertices (Decisions 1, 4 and 5).
- [x] 4.2 `src/presentation.ts`: the kind `figure` and a `SkinnedMesh` made for it.
- [x] 4.3 `src/tree.ts`: building, updating, admitting, republishing and disposing a figure (Decisions 2 and 6).
- [x] 4.4 `src/screen.ts` and `visibleBounds`: a mesh's own box (Decision 4).
- [x] 4.5 `machinome/viewer/web/stage.py` (Decision 8).
- [x] 4.6 Run group 2 green and `npx tsc --noEmit`. Plant and catch: a parent's motion left out; `'attached'` in place of `'detached'`; bounds left from the pose before; the box at rest; the vertices not bent again after a pose; the skeleton's texture not freed; the normals left at rest; a turn missing from the names read.

## 5. Browser proof

- [x] 5.1 Make every committed export under `tests/fixtures/` again at version 18 by what made it, with its receipt; no delivered document is changed by hand.
- [x] 5.2 `tests/test_figure_drawing.py`, on the built bundle: the figure at rest and at two states, whole across each joint, the smooth body without facets and the flat shirt with them, lit from the side the lamp is on when the arm is turned over; its two colours; the highlighted and the ghosted figure; the coat's layer; a press on a raised hand. Compare the pictures of the present fixtures, without a figure, with the bundle of 1.2: the same pixels. Look at each picture and describe it in `evidence.md`.
- [x] 5.3 Measure, labelled as software drawing where it is: ten figures of a body of some 13,000 vertices, each moving: the pose, the frame, and `partOnScreen` on each hat, moving and still.
- [x] 5.4 The whole widget suite, the types, the build and the Python suite, once each, one at a time, beside the base's own failures and skips.

## 6. Records

- [x] 6.1 One bullet in `CHANGELOG.md` under `Unreleased`, in the commit that lands the work: figures, version 18 alone, viewer API 38.
- [x] 6.2 The viewer ADR at the next free number (095 when this was written): "A figure's skeleton holds the framework's motions, and its bounds come from its bones' boxes", with its line in `workflow/adrs/README.md`.
- [ ] 6.3 (Reviewer) With the framework's tasks 9.3 and 9.4: restate the requirements that name version 17 or API 37, sync and archive.
