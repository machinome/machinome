## Context

`viewerFiles` (`machinome/movie/js/src/export.mjs` 20-35) walks the manifest's `root` and takes `model` and `markings[].model`, each with the field that first names it and its node. `exportFiles` (42-53) refuses a file that is outside the export or missing. A part of a figure carries `skin: {model, mtime}` in place of `model` (the framework's `pose-a-figure-by-its-bones`, design, Decision 9), and figures over one file name the same path.

## Goals / Non-Goals

**Goals:** a film of a model with a figure. **Non-Goals:** anything new in a script; figures as the subject of an annotation beyond what `partOnScreen` gives any part.

## Decisions

**`viewerFiles` takes `skin.model`,** as the field `….skin.model` of the part's node. The present map keeps one entry for each path, so a file two figures share is served once, and the order stays the manifest's.

*Refused:* serving every string that ends in `.skin`. The requirement forbids serving by extension, for provenance strings look like files.

**The rest needs nothing.** The viewer in the stage draws the figure, poses it with the bank of a frame and answers `partOnScreen`, and the renderer's keys are taken from the bytes of the files served, so a changed body films again.

## Risks / Trade-offs

- A committed export at version 17 would be refused by the new viewer → the fixtures are made again in the same change.
