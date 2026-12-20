## 1. Establish the cycle

- [x] 1.1 (Reviewer) Review proposal, design and delta adversarially, record the outcome and anything put to the pilot in `proposal.md`, run `openspec validate light-every-part-from-its-surroundings --strict` from `packages/machinome-viewer`, and make the planning-only commit on `materials`.
- [x] 1.2 (Applier) Verify the bench `/home/asa/devel/machinome/machinome/WTs/materials` is clean, one planning commit above the campaign record, and that the change validates strictly. The widget is `packages/machinome-viewer/machinome/viewer/web/widget` (tests `env -C <widget> npx vitest run src/<file>.test.ts`, one file at a time; types `env -C <widget> npx tsc --noEmit`; bundle `env -C <widget> npm run build`); the Python suite runs from `packages/machinome-viewer` on `<bench>/.venv/bin/python -m pytest`. Never run `npm ci`, `npm install` or `scripts/check-dist`; never write into `/home/asa/devel/machinome/projects/`; one heavy run at a time; commit nothing.

## 2. Record the base and the pictures before

- [x] 2.1 Build the bundle from the base source and record its SHA-256.
- [x] 2.2 Write `tests/test_one_lighting.py` as design Decisions 6, 7 and 9 state (L1 to L5 and class P), reusing `tests/test_rigid_part_normals.py`'s cube, projection and face-sampling helpers and `tests/test_share_one_geometry.py`'s counting pattern. Run it with the base bundle: record L1's per-face linear means into the test (never again after a source change); L2 must fail for its stated reason (the −X and −Z faces within a few steps of each other); L3 and L4 must pass. Keep the output.
- [x] 2.3 With the base bundle, run class P with `MACHINOME_LIGHTING_BUILDS` naming `/home/asa/devel/machinome/projects/engines-reconstruction/_build/pobeda_car` and `/home/asa/devel/machinome/projects/engines-reconstruction/_build/otto`, and confirm the pictures are under `tests/_shots/one-lighting/<base hash>/` and that `git status` shows nothing written outside the bench's ignored paths and no file under the project changed.

## 3. Prove the widget work red on the base

- [x] 3.1 Write `src/surroundings.test.ts` (S1 to S3, C1 to C3) and `src/surroundings-viewer.test.ts` (V1 to V7) as design Decision 7 states. Run each on the base: each must fail for its stated reason (the module absent, a `HemisphereLight` in the scene, no environment, no generation), not at a fixture or setup error. Keep the output.

## 4. The surroundings

- [x] 4.1 Create `src/surroundings.ts` as design Decisions 1 and 2 state, with comments naming the old light the constants are calibrated to. Run `src/surroundings.test.ts` green and `tsc --noEmit`.
- [x] 4.2 In `src/viewer.ts`, as design Decisions 3 to 5 state: no `HemisphereLight`; the surroundings made after `setOpaqueSort` and set as `scene.environment`; released in the refused-mount path and in `dispose()` before `renderer.dispose()`. Do not yet make them again on a restored context. Run `src/surroundings-viewer.test.ts`: every test but V5 green, V5 red for its stated reason.
- [x] 4.3 Build the bundle and run L3 of `tests/test_one_lighting.py` alone: it must fail (the picture after the restore differs). Keep the failing line. Then add the restore listener of design Decision 5 (both modes, before the initial load, replacing today's continuous-only listener, removed in both disposal paths); run V5 green, rebuild, and run L3 green.
- [x] 4.4 Give the `three` mocks of `src/app.test.ts`, `src/draw-on-change.test.ts`, `src/follow-the-slider.test.ts`, `src/machine-change.test.ts`, `src/layers.test.ts` and `src/share-one-geometry-viewer.test.ts` the `PMREMGenerator` stand-in of design Decision 7, and nothing else in those files. Before the change to each, run it and keep the red output (a mount failing in `PMREMGenerator`); after, run it green.

## 5. Existing browser tests and the mutations

- [x] 5.1 With the change's bundle (record its SHA-256), change R1 of `tests/test_rigid_part_normals.py` and B1 of `tests/test_share_one_geometry.py` as design Decision 7 states, after keeping each one's red output; run both files alone green. R3's recorded figures are not touched: if R3 fails, stop and report the faces' figures.
- [x] 5.2 Run `tests/test_one_lighting.py` L1 to L5 green. If L1 misses by more than 5 %, stop and report the figures; do not tune the constants.
- [x] 5.3 Apply each mutation MU1 to MU8 of design Decision 7 one at a time, run the tests it names (rebuilding the bundle for the browser ones), keep the output, and restore the source byte-equal to a saved copy kept in the bench's ignored paths; each must turn its named tests red. Rebuild afterwards and confirm the SHA-256 of 5.1.

## 6. Gate

- [x] 6.1 Run, one at a time, the whole widget suite (`npx vitest run`), the typecheck and the build. Report every failure and skip with its reason.
- [x] 6.2 With the bundle of 5.1, run the viewer's whole Python suite (`pytest tests -rs`). Report every failure and every skip with its stated reason; a browser test skipped for a missing browser is reported as skipped. A run that dies with "Too many open files" is rerun and the rerun said.

## 7. Evidence

- [x] 7.1 With the change's bundle, run class P with the same two builds. For every pair of pictures count the pixels that differ and the largest difference; the colourless fixtures must be identical and `marked` may differ only on its markings. Record L5's timings as software rendering.
- [x] 7.2 (Applier) Write `evidence.md` in the change: both bundles' SHA-256, the red outputs of 2.2, 3.1, 4.2, 4.3, 4.4 and 5.1, L1's recorded base figures and the change's, R3's measured figures, the mutations' outputs, the gate's results with skips and reasons, the picture comparison table and the pictures' paths, and every place the implementation departs from the design, with its reason.
- [x] 7.3 (Reviewer, not the applier) Judge the before and after pictures of the Pobeda car, the Otto and the fixtures, and bring the pilot design "For the pilot" with them. (Judged 19 December 2026, `proposal.md`, "Review of the implementation"; shown to the pilot with the cycle's closing report.)

## 8. Record and archive

- [x] 8.1 Add the CHANGELOG bullet of design "Records" under "Unreleased" in `packages/machinome-viewer/CHANGELOG.md`, adjusted only where a measured figure differs.
- [x] 8.2 (Reviewer decides, applier writes) After 7.3, add ADR-091 as design "Records" describes, in the register of the ADRs beside it, citing this change's design and evidence, with its line in `workflow/adrs/README.md`. Otherwise record why not in `evidence.md`.
- [x] 8.3 Sync the delta to `openspec/specs/viewer-package/spec.md`, archive the change with the OpenSpec command, validate, and leave the work uncommitted for the orchestrating agent's closing commit. Integration into `main`, pushing and publication remain the pilot's.
