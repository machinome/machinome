## Why

The GAZ M-20 Pobeda reconstruction (`projects/engines-reconstruction`, the model `pobeda_car`, an event-driven root with its own app) is to become a collection of exhibits in the pilot's museum, each the same model exported with only the parts of one layer, so the car's behaviour stays written once (framework companion `export-one-layer`, its proposal "Why"; the plan note `packages/machinome/workflow/ongoing/export-one-layer.md`). The car keeps one app for every exhibit, and that app must know which exhibit it is showing, to show the exhibit's panel: the framework's companion writes the key into the document as a top-level `layer`, and today nothing in the viewer reads it. The handle answers the layers a document declares and the one shown (`src/viewer.ts` 314-328, 2920-2921) and `useLayers()` answers `{layers, shown, show}` (`app/index.tsx` 232-278), but neither says which layer the document holds. And a one-layer document's tree no longer has the shape the whole model's qualified ids were written against, which the viewer's panels rely on to let a maker descend to an input (`src/controls.ts` 98-146, `src/viewer.ts` 4264-4276).

## What Changes

- The viewer reads a document's top-level `layer`: a non-empty string naming a key of the document's `layers`. Any other value, or a key the list does not hold, refuses the document by name before anything is drawn, as a node naming an unlisted key does. A document without `layer` is mounted exactly as before.
- The mount handle gains `exported()`: the layer the document holds, as the very object `layers()` holds, or `null` for a document that holds the whole model. It follows a republish.
- The helper's `useLayers()` answers one more member, `exported`: the same object, or `null`. The app re-renders when it changes, and only then or when the list or the shown layer changes.
- In a document that holds one layer, the panels (posed, running and clocked) present every declared input, instruction and readout of the machine whatever the focus, each labelled by its qualified id, and offer no descent into a subassembly, because the document's tree paths are not the paths the ids were qualified along. A model with an app shows no panel, as today.
- Viewer API rises from 32 to **33**; the document versions read stay 1 to 14.
- The manual's viewer pages and the `CHANGELOG.md` bullet under "Unreleased", written in this cycle.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layers`: requirements are added for reading a document's `layer`, for the handle's `exported()`, for the panels of a one-layer document and for the API 33 gate; "The layers capability has an explicit reader capability" is restated to hold at API 32 or later.
- `model-app`: "An app reads and shows the layers on any model" is restated with `exported`.
- `viewer-package`: "Controls follow the focused layer" is restated to except a document that holds one layer.
- `viewer-assembly-navigation`: "A maker moves focus from within the widget" is restated to except the same.
- `user-documentation`: a requirement is added for the manual's account of `exported` and of a one-layer document.

## Impact

- Source (widget): `src/types.ts` (`Manifest.layer`); `src/viewer.ts` (the validation in `assertLayers`, the handle's `exported()` beside `layers()`, the one-layer flag handed to the three panels); `src/controls.ts`, `src/runControls.ts`, `src/clockedControls.ts` (the unscoped listing); `app/index.tsx` (`LayersReading.exported`, `LayersStore`); `package.json` (`machinomeViewerApi` 33).
- Source (Python): none. The capture staging publishes whole documents only.
- Tests: additions to `src/layers.test.ts`, `app/app.test.tsx`, `src/version.test.ts`, `src/tree.test.ts`, `src/controls.test.ts`, `src/runControls.test.ts`, `src/clockedControls.test.ts` and `tests/test_documentation.py`. The end-to-end proof is the framework companion's X1 and X2.
- Records: `CHANGELOG.md` "Unreleased"; the manual pages in `packages/machinome/docs/` (design Decision 9), and the framework's `docs/conf.py` `source_viewer_api`; an ADR after the implementation (design "Decision record").
- Dependencies: none.
- Companion: `packages/machinome/openspec/changes/export-one-layer/` (`machinome export --layer`, the cut tree, the top-level `layer`). Neither serves the car's exhibits without the other.
- What the originating project does with the result: the car's app reads `useLayers().exported` and shows the exhibit's panel. That project work is done later and is not part of this change.

## Ratification and review

The pilot ratified, on 20 December 2026, in a conversation with the workspace agent, three interface items, of which this change carries the third: "A model's app reads it: `useLayers()` answers one more member, `exported`: the layer this export holds, or `null` for the whole model. The viewer's handle answers the same as `exported()`." His words: "ratified, proceed". The behaviour of the panels in a one-layer document was not put to him.

These artifacts were written afterwards by a delegated agent, for review by the workspace agent. The pilot has not read them. The workspace agent reviewed this change with its companion on 20 December 2026, under the pilot's standing delegation of that review, and accepted the panels' behaviour (design Decision 5) as the smallest under which no panel offers a path the document lacks; the pilot is told of it in the cycle's report.

Standalone viewer cycle in the framework worktree `machinome/WTs/export-one-layer`, branch `export-one-layer`, based on framework `main` at `9b116991`. This proposal does not authorise integration into `main`, a push, publication or contact.
