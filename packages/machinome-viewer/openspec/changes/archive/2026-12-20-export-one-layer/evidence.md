# Evidence: export-one-layer (viewer)

Applier's record. Bench `/home/asa/devel/machinome/machinome/WTs/export-one-layer`, base `378eda83`. Widget tests were run singly from `packages/machinome-viewer/machinome/viewer/web/widget` with the bench's hoisted binary, `/home/asa/devel/machinome/machinome/WTs/export-one-layer/node_modules/.bin/vitest run <file>` (the widget's own `node_modules` holds no `.bin`; the workspace hoists the tools to the bench root). Python tests ran on `.venv/bin/python -m pytest <file> -rs -q` from `packages/machinome-viewer`.

## 2.1 Red on the base (before any source change)

Command for each: `vitest run <file>` in the widget directory.

| Test | File | Result on the base |
| --- | --- | --- |
| V12 (`answers the very object ...`, `answers null ...`) | `src/layers.test.ts` | red: `TypeError: exported_(...).exported is not a function`. Its third case (the document mounts and its root is posed by its own operations) is green on the base, by design: the viewer already draws the cut document |
| V13 (four refusals) | `src/layers.test.ts` | red: `AssertionError: promise resolved "{ apiVersion: 32, ... }" instead of rejecting` |
| V14 (three cases) | `src/layers.test.ts` | red: `TypeError: ... exported is not a function` |
| V15 | `src/layers.test.ts` | red: `TypeError: ... exported is not a function` |
| V16 (one-layer panel) | `src/layers.test.ts` | red: `AssertionError: expected <button ...></button> to have a length of +0 but got 1` (the `chassis` descent is offered). The whole-document case is green on the base |
| T1 | `src/tree.test.ts` | green on the base: `Tests 74 passed (74)`, and green after |
| L8 | `app/app.test.tsx` | red: `AssertionError: expected undefined to be null` |
| K1 | `src/controls.test.ts` | red: `AssertionError: expected [] to deeply equal [ 'x_axis.motor', 'x_axis.lift', ...(2) ]` |
| K2 | `src/runControls.test.ts` | red: `AssertionError: expected [ 'units_entry' ] to deeply equal [ 'units_entry', 'x_axis.motor', ...(2) ]` |
| K3 | `src/clockedControls.test.ts` | red: `AssertionError: expected [ 'crank' ] to deeply equal [ 'crank', 'a.b.setting' ]` |
| API case | `src/version.test.ts` | red: `AssertionError: expected 32 to be 33` |
| documentation pins | `tests/test_documentation.py` | red, 3 failed: `assert 32 == 33` (the model-color test and the new exported-layer test) and `assert '32' == '33'` (manual's `source_viewer_api`) |

## 3 to 5 Green

- `src/layers.test.ts` 53 passed; `src/controls.test.ts` 45; `src/runControls.test.ts` 22; `src/clockedControls.test.ts` 25; `src/navigator.test.ts` 29; `src/widget.test.ts` 9; `src/tree.test.ts` 74; `src/version.test.ts` 8; `app/app.test.tsx` 33; `src/inspector.test.ts` 22; `src/document.test.ts` 65; `src/machine-change.test.ts` 11; `src/follow-the-slider.test.ts` 55.
- `tsc --noEmit` and `tsc --noEmit -p tsconfig.app.json`: no output, status 0.
- Bundle rebuilt with `node build.mjs` from the widget (`dist/machinome-viewer.js`, 929.8kb); the manual build later rebuilt it again with the package's own `npm run build` currency hook.
- `tests/test_version.py` 3 passed; `tests/test_model_app.py` 8 passed; `tests/test_draw_on_change.py` 5 passed; `tests/test_documentation.py` 17 passed.
- `tests/test_widget_e2e.py`: 63 passed, 3 failed, none mine:
  - `test_a_targeted_update_notifies_once_with_reconciled_state` and `test_navigation_reads_focus_and_hidden_and_notifies_once_per_source` compare `navigation()` with `{'root': None, 'hidden': []}` and read `{'root': None, 'hidden': [], 'layer': None}`: stale since `show-only-a-layer` added `layer`.
  - `test_the_bundle_and_mount_handle_report_one_api_version` pins `result['bundle'] == 31` and reads 33 (32 before this change): stale since API 32.

## 6.1 Mutations

Each applied with Edit, run, and restored with Edit; `git diff --stat` afterwards showed only the intended work.

| Mutation | Red |
| --- | --- |
| `exported()` answers `{ ...documentExported }` | V12 (object case), V14 (two cases) in `layers.test.ts`. L8 stays green: it reads a fake handle (see departures); the same defect in the helper (`exported = { ...found }` in `LayersStore.read`) turns L8 red |
| `layer` left unvalidated (check disabled) | all four V13 cases |
| `documentExported` not reset on a republish to a whole document | V14 `answers null after a republish to a whole document` |
| `LayersStore` ignoring `exported` in its comparison | L8 |
| `unscoped` ignored by `controlLayer` | K1 (three cases) and V16 |
| `unscoped` ignored by `runControlLayer` | K2 (three cases) |
| `unscoped` ignored by `clockedControlLayer` | K3 (three cases) |
| the posed panel's call site passes `unscoped: false` | V16 |
| the running panel's call site passes `unscoped: false` | **nothing red** (`layers.test.ts`, `document.test.ts`, `machine-change.test.ts`) |
| the clocked panel's call site passes `unscoped: false` | **nothing red** (`layers.test.ts`, `document.test.ts`, `machine-change.test.ts`, `follow-the-slider.test.ts`) |
| joined entry's operations outer first in T1's cut document | T1 `keeps every part's world matrix` (`AssertionError: expected 1.75 to be less than 1e-12`) |

The two call-site mutations of the running and clocked panels are not covered by any test: the design lists V16 for the posed panel only, and a mounted running or clocked one-layer document needs a bench the planned tests do not build. Reported, not worked around.

## 7.1 Documentation

`tests/test_docs_structure.py` 43 passed (6745 subtests); `tests/test_viewer_documentation_links.py` 15 passed; viewer `tests/test_documentation.py` 17 passed. The framework manual builds with `-b html -n -W --keep-going` and no warning, using `-D html_theme=alabaster` because the bench's venv lacks `sphinx_rtd_theme`; the theme does not change what is checked (references, directives, substitutions). The built pages were not read in a browser.

## Departures

- The widget's `node_modules/.bin` does not exist; the bench-root binary was used. A `src/node_modules/.vite` cache that one run left under `src/` was removed.
- `assertLayers` writes the non-key refusal with `JSON.stringify(value)` for the `<value>`: `("")` for an empty string, `(3)` for a number.
- `test_documentation.py`: the existing API pin in `test_layers_are_an_unreleased_source_capability` became `>= 32`, and the model-color pin and the `source_viewer_api` pin became 33; a new `test_the_exported_layer_is_an_unreleased_source_capability` holds the 33 facts and the page contents.
- `app.test.tsx`'s fake handle gained `exported()` and `setExported(key)`, as the helper now reads `viewer.exported()`.
- `tests/test_widget_e2e.py` was not edited (its three stale failures predate this change).

## The reviewer's pass (workspace agent, 20 December 2026)

Read the diffs of `src/viewer.ts`, `src/types.ts`, `app/index.tsx` and `package.json`.

The applier's mutations left two that turned nothing red: the running panel's and the clocked panel's call sites in `src/viewer.ts` passing `unscoped: false`. Nothing mounted a running or a clocked one-layer document and looked at its panel. A second delegated agent added:

- V17 in `src/layers.test.ts`: a hand-written running one-layer document whose one input is `chassis.feed`, with no `chassis` node. The running panel lists `chassis.feed` by its whole id and offers no descent; the same document without `layer` offers `chassis ▸` and no control at the root.
- V18 in `src/app.test.ts`: the same for a clocked one-layer document and the clocked panel.

With the running call site passing `unscoped: false`, V17 fails (`expected <button> to have a length of +0 but got 1`, on `.run-descend`); with the clocked one, V18 fails the same way on `.clocked-descend`. Both restored; `git diff` of `src/viewer.ts` holds no `unscoped: false`. `src/layers.test.ts` 55 passed, `src/app.test.ts` 29 passed, `tsc --noEmit` clean.

`tests/test_widget_e2e.py`'s three failures were confirmed on the primary checkout at `9b116991` (3 failed, 63 passed) and are already in `workflow/warts.md` ("Three browser tests of the mount still pin the handle as it was before layers").

The end-to-end proof on the originating project is in the framework change's `evidence.md`: the Pobeda car's brake layer opened in Chromium, `exported()` answering the list's own `braking` object at API 33.
