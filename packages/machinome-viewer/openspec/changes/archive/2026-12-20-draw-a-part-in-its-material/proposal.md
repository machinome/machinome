## Why

The framework's `make-a-part-of-a-material` (`packages/machinome/openspec/changes/make-a-part-of-a-material/`) gives a part a `Material` and a `SurfaceMaterial` from `machinome.material`. It publishes each part's look in the node's `color` key:

- a `#rrggbb` string, when the look is a plain colour;
- otherwise the look object `{base_color, metallic, roughness, transmission_weight}`;
- `{when, on, off}` when the look is chosen by state, with either side a string or a look object.

A document carrying a look object declares version 16. The need is the Pobeda car's (`pobeda-car-1955` in the catalogue's `engines-reconstruction` repository): its glazing is drawn opaque, so its interior cannot be seen from outside, and its glass, brightwork and paint differ only in hue.

This viewer refuses version 16 today, as it must. It advertises documents 1 to 15, its `assertColor` admits only a string, `null` or `{when, on, off}` over two hex strings (`src/color.ts` 10-22), and it draws every coloured part at metalness 0.1 and roughness 0.6 (`src/tree.ts` 103-112, `src/flexible.ts` 428-438).

The pilot ruled on 19 December 2026: "Keep this fully compatible with blender." "let's have plain see-through." "One lighting for all", which cycle 1 delivered. Asked about the pointer on a pane, he struck any new behaviour. His words are recorded in full in the framework's proposal.

## What Changes

- **The viewer reads version 16.** It advertises viewer API 34 and document versions 1 to 16. A look object, or a choice with a look-object side, is admitted from version 16 on. Below version 16 it is refused by name before anything is rendered, and so is a malformed look: other keys, a colour that is not six-digit hex, or a number outside 0 to 1. The execution kind stays the payload's from version 14 on.
- **Each part is drawn in its look.** The base colour, metalness and roughness come from the look, under the one lighting of cycle 1. A plain colour is drawn exactly as today, at 0.1 and 0.6, so every document without a material draws the picture it drew after cycle 1.
- **Glass is drawn as plain see-through.** A part that lets light through is drawn at an opacity of `1 − 0.9 × transmission_weight`: a tenth of its own colour where it lets everything through, scaling from there to opaque.
  - It does not write depth and is drawn after the opaque parts, farther parts first.
  - It shows one face, as every part does.
  - A hover, a highlight, dimming and ghosting act on it at its own opacity, and a ghost keeps the lesser of its opacity and the ghost's.
  - Picking is unchanged: a press or a hover names the nearest visible part under the pointer, a pane included, so a control behind glass is not pressed through it.
- **A look chosen by state is switched at each pose,** on the same body, between any two looks, see-through and opaque included.
- **The whole look is inherited** by a part that declares none, as a colour is.
- **The public assembly colour stays a string or `null`:** the base colour of the look a part shows.
- **Browser proof:**
  - on the framework's scratch model of glass over an interior, a chromed knob, painted steel, a filmed pane and a lamp;
  - on the Pobeda car's existing build, drawn unchanged;
  - on a copy of the car whose constants are materials, drawn on the existing build's meshes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `viewer-package`:
  - Colour inheritance becomes inheritance of the whole look.
  - New requirements:
    - "A part is drawn in its published look": the drawing, see-through parts, overlays and picking.
    - "A look chosen by state follows the standing pose".
    - "A document of version 16 is read": API 34, versions 1 to 16 and the refusals.

## Impact

- **Source:**
  - `src/color.ts`: admission, the initial look and the chosen look.
  - `src/types.ts`: `ManifestColor` gains the look object and its choice.
  - `src/tree.ts` and `src/flexible.ts`: a part's look instead of its colour, and the kind's material made from a look.
  - `src/presentation.ts`: an appearance keyed by its look, `setBaseColor` generalised to a look keeping the mesh's place, and the overlays' values from a see-through plain material.
  - `src/viewer.ts`: the version 16 admission where the document is walked.
  - `widget/package.json`: `machinomeViewerApi` 34 and `machinomeDocumentVersions` 1 to 16.
- **Fixtures:** `tests/fixtures/materials/`, standard exports of the framework's scratch model with a receipt.
- **Tests:**
  - new `src/look.test.ts` and `tests/test_material_drawing.py`;
  - changed pins in `src/version.test.ts`, `src/color.test.ts`, `src/shared-materials.test.ts`, `src/presentation.test.ts` and `tests/test_documentation.py`.
- **Records:**
  - one CHANGELOG bullet under `Unreleased`;
  - viewer ADR-092, written after the implementation's review;
  - the framework's `docs/reference/viewer/compatibility.rst` sentence on formats, which the framework change writes.

## Authority and review

This is the companion of the materials campaign's third cycle, on the bench `machinome/WTs/materials`, branch `materials`, above `0b017ce7`. The pilot ordered the campaign on 19 December 2026: "Ok, orchestrate the campaign with Opus subagents". An Opus agent wrote these planning artifacts. Their review before the planning commit, and the review of the implementation before the closing commit, are delegated to the orchestrating agent: agent review under the pilot's order, not a human review of the finished text. Integration into `main`, pushing and publication remain the pilot's.

**Review of this proposal, 20 December 2026 (the orchestrating agent).** Read with the framework's `make-a-part-of-a-material`, whose proposal records the review of both. Nothing here was changed. Accepted, and told to the pilot in pictures when they exist: a part that lets everything through is drawn at a tenth of its own colour and reflections; see-through parts are ordered among themselves by their centres, which two panes that interpenetrate can defeat; a highlight on clear glass is faint; a press on a control seen through a pane does not reach the control, as today, the pilot having struck any new behaviour of the pointer on a pane.

**Review of the implementation, 20 December 2026 (the orchestrating agent).** The source diff was read whole and the pictures were looked at. Decisions and findings, all an agent's:

- **Faults planted.** Beside the applier's 37, twenty more were planted in `color.ts`, `presentation.ts`, `tree.ts` and `flexible.ts`, one at a time, against the ten test files that read a look: all twenty were caught.
- **The car's existing build** is drawn pixel for pixel as the previous bundle draws it, in two views; accepted as the proof that a plain colour is drawn as it was.
- **The scratch model in the pictures:** the seat is seen through the front pane under a faint veil, the film is a dark tinted pane with the seat dimly behind, and the lens is a faint slab off and opaque yellow lit. The chromed knob reads as dark polished metal with a bright top: a mirror shows the viewer's surroundings, which are dark at the sides. That is the first cycle's lighting, is left as it is here, and is reported to the pilot.
- **The press through a pane** (design Decision 4) had no test, because the scratch model declared no control. The scenario stays in the spec; the model gains one control and the test is written with the records.
- **Where the see-through rule lives** (`color.ts`, not `tree.ts`), `setBaseColor` keeping its name while taking a look, and the holder still accepting a plain colour are accepted as built: no name a host writes changed.

**Numbers at the merge into `main`, 20 December 2026 (the orchestrating agent).** While this campaign ran on its bench, the export of one layer was merged into `main` and took viewer API 33, the framework's ADR-208 and the viewer's ADR-091. At the merge the campaign's numbers moved up by one: its decision record, written as viewer ADR-092, is viewer ADR-093; the lighting's, written as ADR-091, is ADR-092; the framework's, written as ADR-209, is ADR-210; and the viewer API that reads version 16, written as 34, is 35. The document versions did not move. The records of this change keep the numbers they were written with; the decision records, the manual, the changelogs, the specs and the tests carry the new ones.
