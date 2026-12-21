## Why

The framework's `read-a-blend-parts-surface` (`packages/machinome/openspec/changes/read-a-blend-parts-surface/`) gives `SurfaceMaterial` five parameters, by Blender's names: a coat (`coat_weight`, `coat_roughness`), the clear lacquer over a paint, and a sheen (`sheen_weight`, `sheen_roughness`, `sheen_tint`), the soft rim of light on cloth. A look with a coat or a sheen is published in a node's `color` as a look object carrying their keys, and its document declares version 17. The need is the Pobeda car's (`pobeda-car-1955` in the catalogue's `engines-reconstruction` repository): its Blender master lacquers its two paints at a coat weight of 0.5 and its ivory plastic at 0.18. A part of it showing its file's material should show that lacquer.

This viewer refuses version 17 today, as it must. It advertises API 35 and documents 1 to 16 (`widget/package.json`), its `assertLookObject` admits a look object of exactly four keys (`src/color.ts` 100-124), and it draws every look on three.js's standard material (`src/tree.ts` 110-115, `src/flexible.ts` 433-438), which has no coat and no sheen.

The pilot accepted the scope on 21 December 2026, by his own criteria: "only what has counterpart in three makes sense. only what is simple to implement beyond the empirical evidence makes sense." The drawing he accepted says a look with a coat or a sheen is "drawn on three.js's physical material; every other document and drawing as it is". His words are recorded in full in the framework's proposal.

## What Changes

- **The viewer reads version 17.** It advertises viewer API 36 and document versions 1 to 17.
  - From version 17 on, a look object may carry, beside its four keys, the two keys of a coat, the three of a sheen, or both, each number from 0 to 1 and the tint a six-digit hex colour.
  - Below version 17 a look carrying them is refused by name before anything is rendered, and so is a malformed one: a coat or a sheen with a key missing, another key, a number outside 0 to 1, a tint that is not hex.
- **A part with a coat or a sheen is drawn on three.js's physical material,** with `clearcoat`, `clearcoatRoughness`, `sheen`, `sheenRoughness` and `sheenColor` from the look. The tint is always set from the look, whose default is Blender's white, never three.js's black.
- **A part with neither is drawn exactly as today,** on the standard material, so every document published before this change draws the picture it drew.
- **The overlays act on a coated or sheened part as on any part.** Hover, highlight, dimming and ghosting act on its colour, emissive and opacity; its coat and its sheen stay as the look gives them.
- **A look chosen by state** may switch between a look with a coat or a sheen and one without, on the same body.
- **Flexible parts** follow the same rule; a marking keeps its own plain colour.
- **No new word for a host:** no handle, option or public type changes, and `assembly().color` stays the look's base colour.
- **Browser proof:**
  - on the framework's scratch model of lacquered, enamelled, ivory, cloth and coated-glass parts and a lamp switching a coat and a sheen;
  - on the Pobeda car's existing build and the previous cycle's materials fixture, drawn unchanged;
  - on a copy of the car whose panels show their file's surfaces, drawn on the existing build's meshes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `viewer-package`:
  - "A document of version 16 is read" is restated for version 17, API 36 and the keys of a coat and a sheen.
  - New requirement: "A part with a coat or a sheen is drawn on three.js's physical material", with the overlays, the choice by state and flexible parts.

## Impact

- **Source:**
  - `src/color.ts`: admission, the look's coat and sheen, and the parameters of the physical material;
  - `src/types.ts`: `ManifestLook` gains the five optional keys;
  - `src/tree.ts` and `src/flexible.ts`: the physical material for a look with a coat or a sheen;
  - `src/presentation.ts`: an appearance keyed by the whole look, the five included;
  - `widget/package.json`: `machinomeViewerApi` 36 and `machinomeDocumentVersions` 1 to 17.
- **Fixtures:** `tests/fixtures/coat/`, standard exports of the framework's `tests/coat_project/` with a receipt.
- **Tests:**
  - new `src/coat.test.ts` and `tests/test_coat_drawing.py`;
  - changed pins in `src/version.test.ts` (API 35, versions to 16), `tests/test_documentation.py` (API 35), and wherever `src/look.test.ts`, `src/presentation.test.ts` or `src/shared-materials.test.ts` pin the words refusing a look's keys or the form of an appearance's key.
- **Records:**
  - one CHANGELOG bullet under `Unreleased`;
  - viewer ADR-094, written after the implementation's review;
  - the framework's compatibility page, which the framework change writes.

## Authority and review

This is the companion of the materials campaign's Blender cycle, on the bench `machinome/WTs/materials`, branch `materials`, at `2f426ae3`. An Opus agent wrote these planning artifacts. Their review before the planning commit, and the review of the implementation before the closing commit, are delegated to the orchestrating agent: agent review under the pilot's order of the campaign, not a human review of the finished text. Integration into `main`, pushing and publication remain the pilot's.

**Review of the proposal, 21 December 2026 (the orchestrating agent; task 1.1).** Read whole with the framework's change. Checked against the installed three.js 0.156.1: `MeshPhysicalMaterial` carries `clearcoat`, `clearcoatRoughness`, `sheen`, `sheenRoughness` and `sheenColor`, and the viewer makes its part materials at two places, `src/tree.ts` and `src/flexible.ts`, both from `lookParameters`. One sentence was changed at the review: picture (a)'s figures are recorded beside the probe's and not held to them, since the forms differ. That a dimmed part keeps its coat's reflection and its sheen is an agent's decision, to be told to the pilot. The record of the whole review is in the framework change's proposal.

