`<bench>`, `<pkg>` and `<scratch>` are design.md's; `<py>` is
`<bench>/.venv/bin/python`. Every suite runs from the package's own
directory as `env -u SOLID_BUILD_DIR <py> -m pytest -q -rs -p
no:cacheprovider`, with `--junitxml=<scratch>/<name>.xml` for a whole suite,
one pytest process at a time, logs under `<scratch>`, never in the bench.
New tests for the core go in `<pkg>/tests/test_unit_labels.py` unless a task
names another module.

## 1. Evidence baseline

- [ ] 1.1 Start `evidence.md` in the change directory: `git -C <bench> log --oneline -3` (the planning commit one ahead of `7735d592`), `git -C <bench> status --short` clean, the Python and package versions of `<py>`.
- [ ] 1.2 The whole core suite at the base, before any edit (`<scratch>/base.xml`); record counts and every failure by name (expected: `test_profile_documentation.py`'s released-status test, red on main).
- [ ] 1.3 The scratch preservation script (design.md Decision 13, item 7), kept in `<scratch>`: it serializes the three string-written roots (posed, running, clocked) and prints each document's SHA-256. Run it at the base; record the digests.
- [ ] 1.4 The lint base: `<bench>/.venv/bin/flake8 --max-line-length=89` over the source files this change edits and `tests`; record the count.
- [ ] 1.5 Repeat the catalogue check of design.md ("The catalogue check") and the re-count of design.md ("The counts"); record both commands and results, and any difference from design.md.
- [ ] 1.6 Record in `evidence.md` the base catalogue load the orchestrator has already taken: `/tmp/claude-1000/-home-asa-devel-machinome/303b5e8d-3cdc-4ea8-ba82-649ef0cf6d4e/scratchpad/load-baseline.json`, made by `/home/asa/devel/machinome/scripts/load-projects --bench <pkg> --python <py>` (`--bench` is the package directory, not the worktree root). Do not run it and do not wait for anything.
- [ ] 1.7 The cost base: the wall time of importing `tests/running_project/machine.py` in a fresh interpreter, the median of several runs, and the tests of the `cli-startup-cost` and `source-closure-cost` capabilities (identified from those two baseline specs) at the base; record the command, the times and the outcomes.

## 2. Red first

- [ ] 2.1 Tests for the package and the label (design.md Decision 13, items 1 and 2): `from machinome.units.label import Label`; `units.label` loaded by `import machinome.units`; `AttributeError` for `machinome.units.Label`; a fresh-interpreter probe that `machinome.units.label` imports no other machinome module; equality and hash with labels and strings, the string on either side (`'deg' == Label('deg')`, `Label('deg') == 'deg'`, both `!=`), and a `set` and a `dict` holding both spellings as one entry; `str`, `repr`, frozen, `copy`, `deepcopy`, `pickle`; `TypeError` for `''`, `None`, `3`. Run with no source edit; expected red on the import. Record.
- [ ] 2.2 Tests that each declaration kind takes a label and reads it back, that its coordinates carry it, that the defaults read back as strings with no warning (`Free()` included), that `Free(angle_unit=None, length_unit=None)` reads back `'deg'` and `'mm'` and its six coordinates carry them (red at the base, where it reads back `None`), and that a unit of another type is refused naming the kind, the keyword and the value (item 3). Expected red: the import, and no `TypeError` at the base. Record.
- [ ] 2.3 Tests of the warning (item 4), one per declaration kind with a string written on a known line of the test module: exactly one `FutureWarning` per string, its `filename` and `lineno` the declaration's, its exact text the approved form; none from the coordinates and joints the framework builds; a project helper function in the test module that builds a `Revolute` from a string argument, warned at the helper's line; a subclass of `Revolute` defined in the test module with its own `__init__`, warned at the line that constructs it; a line run twice under `warnings.simplefilter('default')` shows one; both empty-string wordings; `Free`'s two keywords each warned once. Expected red: no warning at the base. Record.
- [ ] 2.4 Tests of the three comparisons with a label on either side (item 5), asserting the exact refusal text the string case gives today, and acceptance of `'deg'` beside `Label('deg')`. Record (red on the import).
- [ ] 2.5 Tests of publication and readouts (item 6): a label's text in the `drivers` and `states` tables, `program.coordinates` and `clocked.bounds`; a range refusal and a stop report printing the same text for a label and for a string; a running program's identity equal for both. Record.
- [ ] 2.6 The preservation test (item 7): the three roots written once with strings and once with `Label`s of the same texts, each pair of documents byte-identical. Record (red on the import).

## 3. The label and the check

- [ ] 3.1 `machinome/units/__init__.py` and `machinome/units/label.py` (design.md Decisions 1 and 2): `Label`, and the private `_declared` and `_published` with their docstrings; `label.py` imports only the standard library. 2.1 green.
- [ ] 3.2 `_declared`'s frame rule and messages (Decisions 3, 4, 8, 9 and 10), the walk reading each frame's `f_code.co_varnames` before it touches `f_locals`, called from `Port.__init__`, `Joint.__init__` (before the default is applied), `Free.__init__` for each keyword, and the `__post_init__` of `Driver` and `State`; `Free`'s signature `angle_unit=None, length_unit=None` storing `'deg'` and `'mm'` for `None`; the dataclass annotations of `unit` no longer `str`. 2.2 and 2.3 green.
- [ ] 3.3 `_published` at the three publication sites (Decision 7): `serializer.drivers_table`, `program._declared_coordinates`, the clocked bound's `'unit'`. No edit to `couplings.py`, `constraints.py` or `mechanical.py` (Decision 6). 2.4, 2.5 and 2.6 green.
- [ ] 3.4 Docstrings in `motion/ports.py`, `motion/joints.py`, `simulation/driver.py`, `simulation/state.py` and `node/flexible.py` say the unit is a label, and their examples write `Label`s or drop a joint's default; the mate-freedom refusal's example drops `unit=` (Decision 11).

## 4. The framework stops writing the string

- [ ] 4.1 The core tests: every unit string moves to a `Label` or, on a joint restating its default, is dropped; `from machinome.units.label import Label` in the modules that bind `units` in a class body; tests that exercise the string on purpose keep it and assert the warning. Re-count afterwards: unit string literals left in `tests/`, each one inside a test that asserts its warning.
- [ ] 4.2 The node packages: `machinome-node-freecad/.../adapter.py` (`RotationalPort(unit=Label('deg'))`, the `Revolute`'s `unit='deg'` dropped) and the molejo node's docstring.
- [ ] 4.3 The sibling packages' tests and fixtures: `machinome-mechanics/tests/test_motion.py`, `machinome-movie/tests/fixtures/project/models/counter.py`, `machinome-viewer/tests/fixtures/pose-admission/model.py`.
- [ ] 4.4 The studio's shop skills (Decision 11): `machinome-api/SKILL.md` documents the label on every signature, `units.label.Label` and its two imports, the deprecated string with its warning, the empty string, the refusal of another type and `Free`'s `None` defaults; every example in it and in `machinome/SKILL.md` writes a `Label` or drops a joint's default.

## 5. The manual

- [ ] 5.1 Red first for the manual: a test in `tests/test_docs_structure.py` that finds no unit string literal in the manual's pages outside `docs/adrs/`, `docs/releases/` and the changelog's released sections, in the example and tutorial modules under `docs/`, outside the one passage that shows the deprecated spelling; and that `reference/api.rst` documents `machinome.units.label.Label`. Run before editing the manual; expected red on the 43 lines. Record.
- [ ] 5.2 The pages and modules of design.md Decision 11, following `skills/write-the-manual`: the tutorial (chapter 2 teaches the label, printed and never converted, and its import; chapter 9's module imports `Label` from its module), `start/first-machine.rst`, `concepts/values.rst`, `concepts/joints.rst`, `concepts/relations.rst`, `concepts/clocked.rst`, `concepts/rest-and-motion.rst`, `concepts/running.rst`, the how-tos and their example modules, and `reference/api.rst`'s section on `Label`. Regenerate a committed tutorial export under `docs/_exports/` only if a chapter's published document changes, which design.md Decision 7 says it does not; record whether any did.
- [ ] 5.3 `tests/test_docs_structure.py`, `tests/test_tutorial_counter.py`, `tests/test_docs_exports.py` and `tests/test_manual_extras.py` green; the strict build `<py> -m sphinx -b html -n -W --keep-going docs <scratch>/html` (with `-D html_theme=alabaster` if the theme is not installed, as recorded by earlier changes); the pages changed read once in the built HTML.

## 6. The proof

- [ ] 6.1 The whole core suite after (`<scratch>/after.xml`), compared test by test with 1.2: the base's outcomes plus the new tests passing; every other difference investigated and reported.
- [ ] 6.2 The core suite once more with `-W "error:unit=:FutureWarning" -W "error:angle_unit=:FutureWarning" -W "error:length_unit=:FutureWarning"`: the same outcomes as 6.1, so no unit-string warning is left outside a test that asserts it.
- [ ] 6.3 The scratch preservation script of 1.3 after the change: every digest equal to the base's. Record.
- [ ] 6.4 The suites of the sibling packages this change edits, each from its own directory: `machinome-mechanics`, `machinome-movie`, `machinome-viewer` (its Python tests), `machinome-node-freecad` (skipped where FreeCAD is absent; record), `machinome-node-molejo`, `machinome-studio` (its tests that read the shop skills). Record counts, compared with a base run of each.
- [ ] 6.5 Lint as 1.4 after; equal to the base once line numbers are stripped, or each new line explained.
- [ ] 6.6 The cost after, as 1.7: the import time of `tests/running_project/machine.py` compared with the base, and the `cli-startup-cost` and `source-closure-cost` tests green. Record both.

## 7. Records

- [ ] 7.1 `HISTORY.rst` and `docs/project/changelog.rst`: one `Unreleased` bullet each, for a user: `machinome.units.label.Label`; a string is the deprecated spelling and warns; a unit of another type is refused; `Free`'s signature.
- [ ] 7.2 After the implementation is confirmed: one ADR in `docs/adrs/NODE/` at the next free number (204 is the highest on the base), its index entry, and the `docs/architecture.md` paragraphs of design.md Decision 14; a dated note on ADR-056's "Unit-story unification".
- [ ] 7.3 `workflow/ongoing/units.md`: turn 1 marked implemented by `write-a-unit-as-a-label` with its date; the `SignalPort(unit='')` line recorded under "The words that are not units". The plan stays in `ongoing/` for turn 2.
- [ ] 7.4 Complete `evidence.md` with every run, exact counts and file names, and every departure from design.md.

## 8. Close

- [ ] 8.1 Stop for the orchestrator's review: end the turn with a report of the red and green counts, the suite comparisons, the digests, the cost comparison, every file changed and every departure, and do not archive or commit until the orchestrator answers. At this checkpoint the orchestrator runs `load-projects` after the change, compares every row with the base of 1.6, and photographs the viewer's driver panel of a string-written model and of a label-written one; it hands the results back with its rulings. Record the comparison and the photographs' paths in `evidence.md` and apply the rulings before 8.2.
- [ ] 8.2 `openspec archive write-a-unit-as-a-label -y`, then `openspec validate --specs --strict`; record both in `evidence.md`.
- [ ] 8.3 One implementation commit on the bench (`git -C <bench> rev-parse --show-toplevel` confirmed), two commits ahead of `7735d592`, the worktree clean; nothing pushed, tagged or opened as a PR.
