The companion of the framework's `pose-a-figure-by-its-bones`, whose tasks say how the cycle is run. Paths are relative to `packages/machinome-movie/`.

## 1. Establish the cycle

- [x] 1.1 (Reviewer) Review with the framework's change, `openspec validate serve-a-figures-parts --strict`, and commit in the same planning commit.

## 2. Red first

- [x] 2.1 `machinome/movie/js/test/export.test.mjs`: a manifest with two figures naming one `skin` file and a marking: the served paths, once each, in the manifest's order; the lost file and the file outside the export, refused naming `….skin.model`. Keep the red.

## 3. Implementation

- [x] 3.1 `viewerFiles` in `machinome/movie/js/src/export.mjs`, and the comment above it. Run 2.1 green.
- [x] 3.2 Make the committed exports again at version 18 by what made them, and correct the versions written in the tests, after the framework's and the viewer's numbers have moved: `machinome/movie/js/fixtures/`, `machinome/movie/js/stage/stage.test.tsx`, `machinome/movie/js/test/movie-project.mjs`, `tests/fixtures/project/`.
- [x] 3.3 Preview two frames of the viewer's `tests/fixtures/figure/` export in a scratch film, the figure posed differently in each, and look at them.

## 4. Records

- [x] 4.1 An `Unreleased` section in `CHANGELOG.md` above 0.9.0, if there is none, with one bullet, in the commit that lands the work.
- [x] 4.2 Run the movie's Node and Python suites once, with the framework's task 9.1. Write `evidence.md`: the red, the frames looked at, the suites.
- [ ] 4.3 (Reviewer) Archive with the framework's change.
