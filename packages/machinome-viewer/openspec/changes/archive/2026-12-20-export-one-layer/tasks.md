## 1. Establish the cycle

- [x] 1.1 (Reviewer) The planning commit is the companion's task 1.1: this change and `packages/machinome/openspec/changes/export-one-layer/` reviewed together, the open questions of both designs settled or carried to the pilot, both validated strictly (`openspec validate export-one-layer --strict` from `packages/machinome-viewer` and from `packages/machinome`), one planning-only commit on `export-one-layer` above `9b116991`.
- [x] 1.2 (Applier) Verify the worktree `/home/asa/devel/machinome/machinome/WTs/export-one-layer` is clean and one commit above the base. Run widget tests singly from `packages/machinome-viewer/machinome/viewer/web/widget/` with the bench's `node_modules/.bin/vitest run <file>`, and Python tests on the bench's venv, `/home/asa/devel/machinome/machinome/WTs/export-one-layer/.venv/bin/python -m pytest <file> -rs`, one file at a time, from `packages/machinome-viewer`. Never run `npm ci`, `npm install` or `scripts/check-dist` (no dependency changes); confirm the widget's `node_modules` is a directory before any build; write nothing under `projects/`; use no port 9010.
- [x] 1.3 Dependency: none on the companion for tasks 2 to 6 (the widget is tested on hand-written documents). The companion's X1, X2 and tasks 4.4 need tasks 3 to 5 of this change and the rebuilt bundle of task 5.3.

## 2. Prove the work red on the base

- [x] 2.1 Add V12-V16 of design Decision 7 to `src/layers.test.ts`, reading `exported` through the handle's namespace so the file loads on the base; T1 to `src/tree.test.ts`; L8 to `app/app.test.tsx`; K1 to `src/controls.test.ts`, K2 to `src/runControls.test.ts`, K3 to `src/clockedControls.test.ts`; the API 33 case to `src/version.test.ts`; and the pins of `tests/test_documentation.py` (the widget's `machinomeViewerApi` and the framework manual's `source_viewer_api` both 33, the changelog's "Unreleased" naming viewer API 33). Run each file alone on the base: V12-V16, L8, K1-K3, the API case and the documentation pins red for the reasons the design gives; T1 green. Record the outputs in `evidence.md`.

## 3. The document and the handle

- [x] 3.1 In `src/types.ts`, `Manifest.layer?: string`, commented as additive and gated on no version. In `src/viewer.ts`, `assertLayers` reads `layer` after the list, with the two refusals of design Decision 1 in its existing sentence form. Run V13: green.
- [x] 3.2 In `src/viewer.ts`: `exported(): Layer | null` declared on `ViewerHandle` beside `layers()` with its comment; `documentExported` set after `installLayers` at the first load and on a republish, before the update's notification (design Decision 2); the handle member answering it. Run V12, V14 and V15: green.

## 4. The panels

- [x] 4.1 In `src/controls.ts`, `src/runControls.ts` and `src/clockedControls.ts`: an `unscoped` input to `controlLayer`, `runControlLayer` and `clockedControlLayer` which, when set, presents every id unfiltered, labelled by its whole id, with no children (design Decision 5); absent, every output is unchanged. In `src/viewer.ts`, the three builders receive it from the installed document's `layer`. Run K1-K3 and V16: green. Run alone, each, the whole of `src/controls.test.ts`, `src/runControls.test.ts`, `src/clockedControls.test.ts`, `src/navigator.test.ts` and `src/widget.test.ts`; report every failure.

## 5. The helper and the number

- [x] 5.1 In `app/index.tsx`: `LayersReading.exported`, read by `LayersStore.read()` from `viewer.exported()`, the previous reading kept only when the list, the shown layer and the exported layer are each the same object (design Decision 3); the header comment's `useLayers()` line names it. Run L8 and the whole of `app/app.test.tsx`: green.
- [x] 5.2 `widget/package.json`: `machinomeViewerApi` 33; `packages/machinome/docs/conf.py`: `source_viewer_api = '33'`. Run the API case, `tests/test_documentation.py` and `tests/test_version.py`: green (the changelog pin turns green with task 7.2).
- [x] 5.3 Rebuild the untracked `dist/machinome-viewer.js` with the widget's own build (`node build.mjs` from the widget, never `npm install`) so the Chromium tests and the companion read the new code. Run alone `tests/test_model_app.py`, `tests/test_widget_e2e.py` and `tests/test_draw_on_change.py`; report every failure or skip with its reason.

## 6. Prove the tests bite

- [x] 6.1 Apply, one at a time, restoring a byte-equal copy after each, and run the named tests: `exported()` answering a fresh `{key, label}` instead of the list's object (V12 and L8 red); `layer` left unvalidated (V13 red); `documentExported` not reset on a republish to a whole document (V14 red); `LayersStore` ignoring `exported` in its comparison (L8 red); the `unscoped` flag ignored by one builder at a time (K1, K2 or K3 red, and V16 for the posed one); a joined entry's operations applied outer first in T1's hand-written cut document (T1 red, proving T1 can fail). A mutation that turns nothing red is reported, not worked around.

## 7. The manual and the record

- [x] 7.1 Read `/home/asa/devel/machinome/skills/write-the-manual/SKILL.md`. Change `packages/machinome/docs/reference/viewer/viewer-handle.rst`, `app.rst`, `compatibility.rst` and `troubleshooting.rst` only by the facts design Decision 9 names, and write the app's half of the section on exporting one layer in `packages/machinome/docs/howto/show-a-layer.rst` (the companion's task 6.1 writes the export's half; whichever cycle reaches the page first creates the section). Run alone the framework's `tests/test_docs_structure.py` and `tests/test_viewer_documentation_links.py` and this package's `tests/test_documentation.py`, build the framework manual strictly, and report.
- [x] 7.2 Add one bullet under "Unreleased" in `packages/machinome-viewer/CHANGELOG.md`: the viewer reads a document's top-level `layer`, the key of the one layer whose parts the document holds, refusing one its `layers` list does not hold; the handle's `exported()` and `useLayers().exported` answer that layer as the list's own object, or `null` for a whole export; the panels of a one-layer document list every input of the machine by its qualified id and offer no descent; viewer API 33, document versions 1 through 14 (`export-one-layer`).
- [x] 7.3 (Applier) Write `evidence.md`: the base outputs of 2.1, the outputs of 3-6, every skip with its reason, the documentation tests, and every departure from the design with its reason.
- [x] 7.4 (Reviewer decides, applier writes; the reviewer wrote ADR-091 with its line in the index) If the implementation confirms the design, add the ADR of design "Decision record" in `workflow/adrs/EXPORT/` with its line in the ADR index; otherwise record why not in `evidence.md`.
- [x] 7.5 Sync the deltas into `openspec/specs/` (`layers`, `model-app`, `viewer-package`, `viewer-assembly-navigation`, `user-documentation`), archive the change with the supported OpenSpec command, validate, and make the implementation commit with the widget's source, tests, manual pages, CHANGELOG, evidence, ADR and the archived record, ordered with the companion's as the reviewer decides. Integration into `main`, pushing and publication remain the pilot's.
