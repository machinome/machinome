## Why

The framework's `pose-a-figure-by-its-bones` (`packages/machinome/openspec/changes/`) publishes a figure: a person shown with a machine, whose body is one mesh that bends with a skeleton. The need is the Engenho de Sergipe's (`projects/water-power-reconstruction`, branch `unified-model`), whose workers turn with the machine and whose app asks this viewer where each person's hair or hat stands on screen, a few at a time, in every frame (`engenho/app/index.tsx` 205-232).

This viewer draws rigid parts, markings and flexible parts. It has nothing that bends a mesh by bones, and it reads document version 17 alone.

## What Changes

- **The viewer draws a figure**, bent by its bones in every pose of the machine, at the vertices the framework computes for the same state.
- **Everything a host or a maker does with a part works on a part of a figure:** pointing and picking, `partOnScreen`, framing, layers, hiding, highlighting, colours and looks, republishing and disposal.
- **Figures that share a file share its geometry.** Each has its own pose and colours.
- **A place on screen costs no bending** when nothing moved.
- **The viewer reads version 18, and it alone.** **BREAKING:** a document of version 17 is refused by name, saying to export the model again. Viewer API 38.
- **A figure it cannot read is refused by name** before anything is drawn.

No handle member, option, hook or public type is added.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `viewer-package`: new requirements for figures, their pose, their shared geometry, their place on screen and picking, their refusals, and version 18 with API 38. The requirements that name version 17 or API 37 are deltas of the active `unify-the-simulation-model`; they are restated when this change is archived after it.

## Impact

- **Widget:** a new module for figures; `types.ts`, `tree.ts`, `presentation.ts`, `screen.ts`, `viewer.ts`, `runtime/document.ts`; `package.json` (`machinomeViewerApi` 38, `machinomeDocumentVersions` `[18]`).
- **Python:** the capture stage, `machinome/viewer/web/stage.py`, copies a figure's files. The development server serves them as it is.
- **Fixtures:** `tests/fixtures/figure/` is new; every committed export is made again at version 18.
- **Records:** one `CHANGELOG.md` bullet, one viewer ADR.
- **Dependencies:** none new. three.js 0.156.1 has what is used.

## Authority and review

The companion of the framework's change, on the same bench, reviewed, committed, merged and archived with it.
