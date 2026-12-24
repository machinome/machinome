# Evidence

Paths are relative to `packages/machinome-movie/`.

## The red

`npx --no-install vitest run test/export.test.mjs` in `machinome/movie/js`, before `viewerFiles` changed: 3 failed, 5 passed. The two files under `skin` were missing from the served list (`root.children[1].children[0].skin.model` and `…[1].skin.model` not in it), and the lost file and the file outside the export each failed with `AssertionError: was not refused`. After it: 8 passed.

## The exports at version 18

`node scripts/pin-fixture-project.mjs` made `tests/fixtures/project/export/{counter,seesaw,two_cranks}` again from the fixture project's own commit, `7baddaed7fa7`, which the project's files still make. The three manifests differ from the ones before in `version` and in the nodes' `mtime` alone, and the documents the script evaluates came out unchanged. `machinome/movie/js/fixtures/exports/with-a-program/manifest.json`, written by hand from the counter's manifest, was changed in its `version` alone, and its line in `machinome/movie/js/fixtures/README.md` with it. `before-the-one-form/` is a record of version 8 and stays. The version written in `machinome/movie/js/test/movie-project.mjs` and `tests/test_repository.py` is 18; `machinome/movie/js/stage/stage.test.tsx` writes none.

`tests/test_repository.py` and `tests/test_fixtures.py`: 101 passed, 1 skipped, the test `waiting.json` lists. `test/export.test.mjs` and `test/take.test.mjs`: 35 passed.

## A film of the figure export

The viewer's `tests/fixtures/figure/` was filmed in a scratch project: a take that raises `raised` to 80 and then `bow` to 35, and two shots of 1 s, `rest` over the first move and `up` over the second.

As the package stands, `machinome movie preview` stops before the figure is reached: `the viewer did not mount: the mount option animation is no longer read`. That is the open task 3.5 of `unify-the-simulation-model`, the stage's move to the viewer's one runtime, and it stops the film of any model. So the preview was made in a scratch copy of this package, with that task's part of the stage put in by hand: no `animation`, `autoplay` or `time` at the mount, the machine stopped before its first pose, the replay on the viewer skipped, and the coordinates of the bank whose names begin with an underscore, the grindstone's motor's, not compared. `src/export.mjs` was this change's.

The storyboard, six frames, looked at: in the first both people stand upright with the arm level; the arm rises through the shot, and in the second shot both bend at the chest with the arm raised. The shirts stretch round the shoulder in one piece, the arm and the body are smooth, the two people keep their own colours, and the grindstone stands still. With the one line of `skin` taken out of that copy's `viewerFiles`, the same preview stops: `fetch for ".../model/models/blend_project/figure-faaa4f6b4000.skin" responded with 404`.

## The suites

Run once on 24 December 2026. Node: 48 files, 427 passed, 18 skipped. Python: 336 passed, 1 skipped, the test `waiting.json` lists. None failed.
