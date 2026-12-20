## 1. Establish the cycle

- [x] 1.1 (Reviewer) Reviewed with the framework's `choose-by-a-condition`, validated with `openspec validate read-a-conditional --strict` from `packages/machinome-viewer`, and committed in the same planning-only commit.
- [x] 1.2 (Applier) The widget is `packages/machinome-viewer/machinome/viewer/web/widget` (tests `env -C <widget> npx vitest run src/<file>.test.ts`, one file at a time; types `env -C <widget> npx tsc --noEmit`; bundle `env -C <widget> npm run build`); the Python suite runs from `packages/machinome-viewer` on `<bench>/.venv/bin/python -m pytest`. Never run `npm ci`, `npm install` or `scripts/check-dist`; one heavy run at a time; commit nothing. This change's source work starts after the framework's groups 5 and 6 are green, since its fixtures come from them.

## 2. Red first

- [x] 2.1 Build the bundle from the base and record its SHA-256.
- [x] 2.2 Write `src/conditional.test.ts` (design, Decision 4) and the version 15 cases of design Decisions 1 and 2 (a posed, a running and a clocked version 15 document classified by payload in the widget and in `capture.py`; a conditional in a version 14 document refused). Run each; keep the red output with its failing line.

## 3. The reader

- [x] 3.1 Design Decision 1 in `src/viewer.ts` and `machinome/viewer/web/capture.py`.
- [x] 3.2 Design Decision 2 where the document's expressions are walked before rendering.
- [x] 3.3 Design Decision 3 in `widget/package.json`; update `src/version.test.ts` and `tests/test_documentation.py` after keeping their red output.
- [x] 3.4 Run 2.2 green and `npx tsc --noEmit`.

## 4. Fixtures from the producer

- [x] 4.1 With the framework's group 7 done, take the regenerated `src/parity-fixture.json`, `src/running-corpus.json` and `src/clocked-corpus.json`; update `parity-fixture.test.ts`'s pinned count after keeping its red output; run the three replays.
- [x] 4.2 Write the export script beside the framework's `tests/when_project/` and produce `tests/fixtures/conditional/` with its receipt and README, as `tests/fixtures/state-color/` is made; never patch a delivered document.
- [x] 4.3 Write `tests/test_conditional_document.py` (design, Decision 5); build the bundle (record its SHA-256); run it.

## 5. Gate

- [x] 5.1 Run, one at a time, the whole widget suite, the typecheck and the build; then the viewer's whole Python suite with the bundle of 4.3 (`pytest tests -rs`). Report every failure and skip with its reason; a browser test skipped for a missing browser is reported as skipped; a run that dies with "Too many open files" is rerun and the rerun said.
- [x] 5.2 (Applier) Write `evidence.md`: both bundles' SHA-256, the red outputs, the fixture counts, the browser results, the gate, and every departure from the design with its reason.

## 6. Record and archive

- [x] 6.1 One bullet in `CHANGELOG.md` under `Unreleased`: the viewer reads a conditional; viewer API 33; document versions 1 through 15.
- [x] 6.2 Sync the delta into `openspec/specs/viewer-package/spec.md`, archive with the OpenSpec command together with the framework change, validate, and leave the work uncommitted for the orchestrating agent's closing commit.
