## Why

The framework's `pose-a-figure-by-its-bones` lets a machine be shown with people whose bodies bend. The consuming project is the Engenho de Sergipe (`projects/water-power-reconstruction`), whose app and pictures show its workers. A film of such a model would stop at its first frame: the renderer serves the stage only the files a manifest names under a node's `model` and its markings (`machinome/movie/js/src/export.mjs` 20-35), and a figure's part names its file under `skin`.

## What Changes

- `preview`, `render` and `live` treat the file a figure's part names, `skin.model`, as every other file the viewer reads: served once, and refused by name before a browser opens when it is lost or outside the export.
- The committed exports the movie's tests film are made again at document version 18, the only one the viewer then reads.

Nothing in a movie's script changes, and nothing is added to it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `educational-video-production`: "The renderer serves the export files the viewer reads, and only those" names the file of a figure's part.

## Impact

`machinome/movie/js/src/export.mjs`, its test, the movie's fixtures and `CHANGELOG.md`. No dependency changes. Reviewed, committed, merged and archived with the framework's change and the viewer's `draw-a-figure`.
