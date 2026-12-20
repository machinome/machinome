## 1. Establish the cycle

- [x] 1.1 (Reviewer) Review this change's proposal, design and deltas adversarially, together with the viewer's `draw-a-part-in-its-material`, and record the outcome in `proposal.md`. Run `openspec validate make-a-part-of-a-material --strict` from `packages/machinome` and `openspec validate draw-a-part-in-its-material --strict` from `packages/machinome-viewer`, then make the planning-only commit on `materials`.
- [x] 1.2 (Applier) Check the bench before starting:
  - `/home/asa/devel/machinome/machinome/WTs/materials` is clean and one planning commit above `0b017ce7`, and both changes validate.
  - The framework suite runs as `env -C <bench>/packages/machinome <bench>/.venv/bin/python -m pytest`.
  - Never run `npm ci`, `npm install` or `scripts/check-dist`. Never write under `/home/asa/devel/machinome/projects/`. Run one heavy job at a time. Commit nothing.

## 2. Record the base before any source change

- [x] 2.1 Export the `tests/color_project` and `tests/when_project` fixtures with `export_node(widget=False)` into `tests/_build_materials_evidence/base/`, and record each manifest's and model's SHA-256 in this change's `evidence/`.
- [x] 2.2 Write `evidence/catalogue_bodies.py`, adapted from cycle 2's `color_when_identity.py` (design, "Evidence"). Run it on the base over every declared model root of `engines-reconstruction`, `printing-presses-reconstruction` and `enigma-i`, one at a time, 15 minutes each, under `simplefilter('always')`. Record for each the body's SHA-256, its version, its seconds, and its warnings grouped by category, file and line with counts. Report any model past its deadline by name.
- [x] 2.3 (Changed by the reviewer on 20 December 2026.) The base of the framework's whole suite is cycle 2's closing gate on this bench (`archive/2026-12-20-choose-by-a-condition/evidence.md`, Part B: 2 failed, 5395 passed, 35 skipped), no source having changed since; it is not run again. The whole catalogue's load is run once, after the change (task 8.2), and every row that is not `ok` there is loaded again against the clean base worktree `/home/asa/devel/machinome/machinome/WTs/materials-base` (detached at `e9edff39`, made by the orchestrating agent) with `--bench <that>/packages/machinome --python <bench>/.venv/bin/python --only <that row's repository>`, so a row that fails on both is not this change's.

## 3. Tests first, red for their stated reasons

- [x] 3.1 Write `tests/test_material.py` (design, Decisions 1, 2 and 7) and run it. Keep each red line:
  - the three classes, Blender's defaults with their citation in a comment, every refusal with its message, lower-casing, equality and hashing;
  - `OldPathTest`;
  - `WhenTest`.
- [x] 3.2 Write `tests/materials_project/` (design, Decision 11) and `tests/test_material_declaration.py` (design, Decisions 4 and 6): the collection, replacement, removal and sharing; every refusal with its message; the STEP exception; the instance attribute refused at publication; identity unchanged; `ColourStringTest`. Run them and keep the red output.
- [x] 3.3 Write `tests/test_material_document.py` (design, Decisions 5 and 8): every row of the look table; the four forms; version 16 for each kind of root and beside a conditional; 14 for two `Color`s; the bindings pass over a look object; the fixtures of 2.1 against their recorded bytes. Run it and keep the red output.
- [x] 3.4 Write `tests/test_material_openscad.py` (design, Decision 9). Keep the red output, or the skip line if `openscad` is absent.

## 4. The classes and the old path

- [x] 4.1 `machinome/material.py`: the three classes, their validation and docstrings (Blender's names, ranges and defaults, cited), and the private look function and choosers of design Decisions 5 and 7, registered when the module is imported. Run 3.1 green.
- [x] 4.2 `machinome/production/material.py`: keep `positive`, and give it `__getattr__` with the once-per-line `FutureWarning`. Move `stock.py`, `process.py`, `profile.py` and the tests and test projects that read the old path onto the new one, except `OldPathTest`. Run `tests/test_production.py` and 3.1 green.

## 5. The declaration, the strings and the choice

- [x] 5.1 `machinome/node/declarative.py`: the collection by type beside `_collect_app`, imported lazily, and the class-level refusals and the class-body string warning and validation (design, Decisions 4 and 6). `machinome/node/base.py`: the `color` hook in `__setattr__`, and the node base's two records set to `None`. Run 3.2 green.
- [x] 5.2 `machinome/color.py`: the string warning in the colour chooser, at the `when` call's line, with `color_when` reaching the kind without it. `machinome/math.py`: the refusal text names materials. Run 3.1, `tests/test_when.py` and `tests/test_state_color.py`, correcting only the pins design Decision 12 lists.
- [x] 5.3 Measure the car's seconds as 2.2 records them, on this source. If it grew by more than 2 % against the base, stop and report.

## 6. The look, the document and OpenSCAD

- [x] 6.1 `machinome/core/serializer.py`: the four forms of `color`, `LOOK_DOCUMENT_VERSION = 16` above 15 and 14, and `_tree_expressions`, `_has_color_choice` and `_collect_slots` reading the forms apart (design, Decision 8). Run 3.3 green.
- [x] 6.2 `machinome/node/base.py` `_colorize`: the look's rgb and alpha, the conditional per channel, and `_ColorChoice.rgb()`'s text kept for two plain colours (design, Decision 9). Run 3.4 green.
- [x] 6.3 `tests/materials_project/export_fixtures.py`: export the scratch roots for the viewer's companion, into `packages/machinome-viewer/tests/fixtures/materials/` with a receipt and a README, as `tests/fixtures/state-color/` is made.

## 7. Records

- [ ] 7.1 Write the manual pages of design Decision 10 under `skills/write-the-manual/SKILL.md`: the how-to, the API reference, the tutorial and its counter modules with the README line in place, backends, upgrading, publishing, compatibility, `docs/conf.py`, status and changelog, and one bullet in `HISTORY.rst` under `Unreleased`. Run the docs structure, exports and release-record tests, then the strict manual build.
- [ ] 7.2 Update the studio's contract skill and `tests/test_state_color_contract.py`, red first with the new phrases and then green, and add one bullet in the studio's `CHANGELOG.md`. Run the studio's suite.

## 8. Gate and evidence

- [ ] 8.1 Run the framework's whole suite and the studio's, and compare them with 2.3. Report every failure and skip with its reason. A run that dies with "Too many open files" is rerun, and the rerun is said.
- [ ] 8.2 Run 2.2's script after the change into `tests/_build_materials_evidence/after/`. Tabulate per model the SHA-256 before and after, the version, the seconds, and the colour-string warnings, each place with its count. Run `scripts/load-projects` as in 2.3, into `load-after.json`, and tabulate every row whose outcome moved. Confirm with `git -C` that no project changed.
- [ ] 8.3 Make the copy of the car described in design, "Evidence", and publish its body. Check its model references against `_build/pobeda_car/viewer.json`. Record its looks, version and warnings for the viewer's companion to photograph.
- [ ] 8.4 (Applier) Write `evidence.md`: the red outputs of group 3, the identity tables, the warning table, the load comparison, the car's seconds, the copy's record, the OpenSCAD results or skip, the gate's results, and every departure from the design with its reason.
- [ ] 8.5 (Reviewer, not the applier) Judge the identity and warning tables, the load comparison and the pictures the viewer's companion took; record the outcome in `proposal.md`.

## 9. Record and archive

- [ ] 9.1 (Reviewer decides, applier writes) Write ADR-209 as design Decision 10 describes, with its line in `docs/adrs/README.md`, and the material and look paragraph in `docs/architecture.md`.
- [ ] 9.2 Sync the deltas into `openspec/specs/`. Archive the change with the OpenSpec command once the viewer's companion is ready to archive, validate it, and leave the work uncommitted for the orchestrating agent's closing commit. Integration into `main`, pushing and publication remain the pilot's.
