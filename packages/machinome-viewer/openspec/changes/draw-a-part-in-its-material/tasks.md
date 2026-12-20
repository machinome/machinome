## 1. Establish the cycle

- [x] 1.1 (Reviewer) Review this change together with the framework's `make-a-part-of-a-material`, validate it with `openspec validate draw-a-part-in-its-material --strict` from `packages/machinome-viewer`, and commit both in the same planning-only commit.
- [ ] 1.2 (Applier) Know the commands before starting:
  - The widget is `packages/machinome-viewer/machinome/viewer/web/widget`. Run its tests one file at a time with `env -C <widget> npx vitest run src/<file>.test.ts`, its types with `env -C <widget> npx tsc --noEmit`, and the bundle with `env -C <widget> npm run build`.
  - The Python suite runs from `packages/machinome-viewer` on `<bench>/.venv/bin/python -m pytest`, with `TMPDIR` left at its default.
  - Never run `npm ci`, `npm install` or `scripts/check-dist`. Run one heavy job at a time. Commit nothing.
  - This change's source work starts once the framework's groups 4 to 6 are green, since its fixtures come from them.

## 2. Red first

- [ ] 2.1 Build the bundle from the base, record its SHA-256 (cycle 2's is `d200b999…`), and keep a copy of it under the bench's ignored `tests/_build_materials_evidence/` for picture (b).
- [ ] 2.2 Write `src/look.test.ts` (design, Decisions 1, 2 and 5) and the version 16 cases. Run each and keep the red output with its failing line.

## 3. The reader and the drawing

- [ ] 3.1 Design Decisions 1 and 2: the look, `materialForLook`, `CLEAR_OPACITY`, and the rigid and flexible kinds.
- [ ] 3.2 Design Decision 3 in `src/presentation.ts`: appearances keyed by look, `setBaseColor` generalised, and the overlays. Update `src/presentation.test.ts` and `src/shared-materials.test.ts` after keeping their red output.
- [ ] 3.3 Design Decision 5 in `src/color.ts`, `src/types.ts`, `src/tree.ts`, `src/flexible.ts` and `src/viewer.ts`.
- [ ] 3.4 Design Decision 6's numbers in `widget/package.json`. Update `src/version.test.ts` and `tests/test_documentation.py` after keeping their red output.
- [ ] 3.5 Run 2.2 green and `npx tsc --noEmit`.

## 4. Browser proof

- [ ] 4.1 Take `tests/fixtures/materials/` from the framework's task 6.3, with its receipt and README. Never patch a delivered document.
- [ ] 4.2 Build the bundle and record its SHA-256. Write `tests/test_material_drawing.py` (design, Decisions 2, 4 and 5): the scratch model's looks, overlays, lamp and picking, against the receipt's producer values. Run it.
- [ ] 4.3 Take pictures (a), (b) and (c) of design Decision 6 into `tests/_build_materials_evidence/pictures/`. (c) is taken from the copy's body that the framework's task 8.3 writes. Compare (b) pixel by pixel, record the frame times labelled as software rendering, and list each picture by path for the reviewer to show the pilot.

## 5. Gate

- [ ] 5.1 Run, one at a time, the whole widget suite, the typecheck and the build; then the viewer's whole Python suite with the bundle of 4.2 (`pytest tests -rs`). Report every failure and skip with its reason. A browser test skipped for a missing browser is reported as skipped. A run that dies with "Too many open files" is rerun, and the rerun is said. The three red tests of `tests/test_widget_e2e.py` that `workflow/warts.md` records are reported as found, not adjusted.
- [ ] 5.2 (Applier) Write `evidence.md`: both bundles' SHA-256, the red outputs, the fixture receipt, the browser results, the pixel comparison of (b), the pictures' paths, the frame times as software rendering, the gate, and every departure from the design with its reason.

## 6. Record and archive

- [ ] 6.1 Add one bullet to `CHANGELOG.md` under `Unreleased`: the viewer draws each part's material and shows glass as plain see-through; viewer API 34; document versions 1 through 16.
- [ ] 6.2 (Reviewer decides, applier writes) Write viewer ADR-092 (EXPORT), "A see-through part is drawn at a tenth of its colour per unit of transmission, after the opaque parts, without writing depth", with its line in `workflow/adrs/README.md`. It cites ADR-076 and ADR-091.
- [ ] 6.3 Sync the delta into `openspec/specs/viewer-package/spec.md`. Archive with the OpenSpec command together with the framework change, validate, and leave the work uncommitted for the orchestrating agent's closing commit.
