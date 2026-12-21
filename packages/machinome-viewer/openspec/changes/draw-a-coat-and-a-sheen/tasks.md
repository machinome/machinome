This change is worked by the appliers of the framework's `read-a-blend-parts-surface`, whose `tasks.md` says who does what. **Applier B1** does groups 1 to 4 here, after Applier A has exported `tests/fixtures/coat/`. **Applier B2** does group 5, with the framework's groups 7 to 9.

Each red (the test, the command, the failing line) and each measured number goes into this change's `evidence.md` as each task finishes. Each rule has a test that fails when that rule alone is removed; where that is not certain, the fault is planted, run and restored, and listed with the test that caught it. Nothing is installed (no `npm install`, `npm ci`, `uv sync`, `pip install` or `scripts/check-dist`), and nothing is committed.

## 1. Establish the cycle

- [x] 1.1 (Reviewer) Review this change with the framework's `read-a-blend-parts-surface`, validate it with `openspec validate draw-a-coat-and-a-sheen --strict` from `packages/machinome-viewer`, and commit both in the same planning-only commit.
- [x] 1.2 (Applier B1) Know the commands before starting:
  - The widget is `packages/machinome-viewer/machinome/viewer/web/widget`. Run one test file with `env -C <widget> npx vitest run src/<file>.test.ts`, the types with `env -C <widget> npx tsc --noEmit`, and the bundle with `env -C <widget> npm run build`, and nothing else.
  - The Python suite runs from `packages/machinome-viewer` on `<bench>/.venv/bin/python -m pytest`, with `TMPDIR` left at its default.
  - One heavy job at a time.

## 2. Red first

- [x] 2.1 Build the bundle from the base, before any source change, and record its SHA-256. Keep a copy of it under the viewer's ignored `tests/_build_materials_evidence/c5/bundles/` for the pictures of design Decision 6.
- [x] 2.2 Write `src/coat.test.ts` (design, Decisions 1 to 5). Run it and keep the red output with its failing lines.

## 3. The reader and the drawing

- [x] 3.1 Design Decisions 1 and 2 in `src/color.ts`, `src/types.ts`, `src/tree.ts` and `src/flexible.ts`: the look's five fields, the one function choosing the physical or the standard material, the rigid and flexible kinds.
- [x] 3.2 Design Decision 1 in `src/presentation.ts`: `materialLook` and `lookKey` over all nine. Run `src/presentation.test.ts` and `src/shared-materials.test.ts`, keeping any red before correcting a pin.
- [x] 3.3 Design Decision 3 in `src/color.ts`: the admission of version 17. Run `src/look.test.ts` and `src/color.test.ts`.
- [x] 3.4 Design Decision 6's numbers in `widget/package.json`. Update `src/version.test.ts` and `tests/test_documentation.py` after keeping their red output.
- [x] 3.5 Run 2.2 green and `npx tsc --noEmit`. Plant each rule's removal in turn and list the faults and the tests that caught them.

## 4. Browser proof

- [x] 4.1 Take `tests/fixtures/coat/` as Applier A exported it, with its receipt and README. Never patch a delivered document.
- [x] 4.2 Build the bundle and record its SHA-256. Write `tests/test_coat_drawing.py` (design, Decisions 2, 4, 5 and 6), against the receipt's producer values:
  - each kind of version 17 runs as its own;
  - a lacquered panel differs from its twin;
  - the lamp's shade and cushion change on the switch and nothing else does;
  - a highlighted and a ghosted coated part;
  - `assembly().color` is the base colour.

  Run it.
- [ ] 4.3 (Applier B1: (a) and (b) taken and compared; (c) owed until the framework's task 8.3 writes the copy, the way to take it in `evidence.md`.) Take pictures (a), (b) and (c) of design Decision 6 into `tests/_build_materials_evidence/c5/pictures/`, (c) from the body the framework's task 8.3 writes. Compare (b) pixel by pixel. Record the coat's differences in (a) beside the plan's, which were measured on other forms, so no equality is expected and none is tested; and the frame times labelled as software rendering. Look at each picture and describe it in `evidence.md`, and list each by path for the reviewer to show the pilot.
- [x] 4.4 Run, one at a time, the whole widget suite, the typecheck and the build; then the viewer's whole Python suite with the bundle of 4.2 (`pytest tests -rs`). On `main` they give 2399 passed and 2 skipped, and 3 failed, 353 passed and 7 skipped, the three being the recorded warts of `tests/test_widget_e2e.py`. Report every failure and skip with its reason. A browser test skipped for a missing browser is reported as skipped. A run that dies with "Too many open files" is run again, and the rerun is said.
- [x] 4.5 (Applier B1) Write `evidence.md`: both bundles' SHA-256, the red outputs, the faults planted, the fixture receipt, the browser results, the pixel comparisons, the pictures' paths and descriptions, the frame times as software rendering, the gate, and every departure from the design with its reason.

## 5. Record and archive (Applier B2)

- [ ] 5.1 Add one bullet to `CHANGELOG.md` under `Unreleased`: the viewer draws a part's coat and sheen on three.js's physical material; viewer API 36; document versions 1 through 17.
- [ ] 5.2 (Reviewer decides, applier writes) Write viewer ADR-094 (EXPORT), "A coat or a sheen is drawn on three.js's physical material, and every other look on the standard one", with its line in `workflow/adrs/README.md`. It cites ADR-076, ADR-092 and ADR-093, and the framework's ADR-211.
- [ ] 5.3 Sync the delta into `openspec/specs/viewer-package/spec.md`. Archive with the OpenSpec command together with the framework change, validate, and leave the work uncommitted for the orchestrating agent's closing commit.
