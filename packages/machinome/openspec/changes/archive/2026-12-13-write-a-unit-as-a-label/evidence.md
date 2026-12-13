# Evidence: write-a-unit-as-a-label

`<bench>` is `/home/asa/devel/machinome/machinome/WTs/write-a-unit-as-a-label`,
`<pkg>` its `packages/machinome`, `<py>` `<bench>/.venv/bin/python`, and
`<scratch>` the applier's session scratchpad
(`/tmp/claude-1000/-home-asa-devel-machinome/303b5e8d-3cdc-4ea8-ba82-649ef0cf6d4e/scratchpad/apply/`),
where every log, junit file and scratch script named here lives. Every
suite ran from the package's own directory as `env -u SOLID_BUILD_DIR <py>
-m pytest -q -rs -p no:cacheprovider`, one pytest process at a time.

## 1. Baseline

### 1.1 The bench

    $ git -C <bench> log --oneline -3
    df87c59e Plan write-a-unit-as-a-label: units.label.Label, the string its deprecated spelling
    7735d592 workflow: units — the label and its warning approved, real units go ahead, the turns
    9cc332b5 workflow: units — units.label.Label, the label that preserves what a unit string is today
    $ git -C <bench> status --short
    (clean)

`<py>` is Python 3.12.3; `machinome` 0.9.0 (editable, from
`<pkg>/machinome/__init__.py`).

### 1.2 The core suite at the base

`<scratch>/base.xml`, `<scratch>/base.log`: **5,207 tests: 5,170 passed,
35 skipped, 2 failed**, 13,730 subtests passed, 885 s. The two failures:

- `tests.test_profile_documentation.ProfileDocumentationTest::test_released_status_changelog_and_history`,
  red on main as expected;
- `tests.test_layers.PageTest::test_x1_the_exported_page_shows_one_layer_through_its_own_app`,
  a Playwright `wait_for_selector` timeout (90 s) in the browser on this
  VM, not in the expected list; environmental, and it fails the same way
  after the change.

### 1.3 The preservation digests at the base

`<scratch>/preserve.py` serializes the three string-written roots of
`tests/unit_label_roots.py` (`roots(str)`; the module is new in this
change and imports nothing of it, so it runs at the base) with
`json.dumps(..., indent=2)` and prints each document's SHA-256 and length:

    Posed   8727917abdd4338a73a89933fd7ab91df61f2b343394b4f31990ebb693fd1570 2593
    Running 3d08286034180cb0604c4d5bad9ea9616c2d8b54a486d5c06ab14ce1f20fae5c 10590
    Clocked 038996a0ebf77f1db1eb2c1c1598c840dfbe533529029f9d59fa9b2975451953 3728

### 1.4 The lint base

`<bench>/.venv/bin/flake8 --max-line-length=89` over `machinome/motion/ports.py
joints.py mates.py`, `machinome/simulation/driver.py state.py program.py
clocked.py`, `machinome/core/serializer.py`, `machinome/node/flexible.py`
and `tests`: **1,341 lines** (`<scratch>/flake8-base.txt` holds 1,347, six
of them from `tests/unit_label_roots.py`, written before the run and
corrected before any source edit).

### 1.6 The base catalogue load

Taken by the orchestrator, not by the applier:
`/tmp/claude-1000/-home-asa-devel-machinome/303b5e8d-3cdc-4ea8-ba82-649ef0cf6d4e/scratchpad/load-baseline.json`,
made by `/home/asa/devel/machinome/scripts/load-projects --bench <pkg>
--python <py>`. No source file was edited before it existed.

### 1.7 The cost base

`<scratch>/cost.py`: eleven fresh interpreters, each importing
`machinome.motion.joints`, `machinome.simulation`,
`machinome.node.assembly` and `solid2` first and then timing `import
tests.running_project.machine` alone (warnings ignored):

    runs 11 median 0.0413 min 0.0386 max 0.0435

The `cli-startup-cost` capability's tests (`test_cli_lazy_imports.py`,
`test_motion_package.py`, `test_lazy_test_framework.py`,
`test_mesh_import_deferred.py`, `test_node_root.py`,
`test_manifest_module.py`) and the `source-closure-cost` capability's
(`test_source_closure_index.py`, `test_source_set.py`), identified by
their subject since neither spec names its tests, all passed in 1.2.

## 2. Red first

`<scratch>/red.xml`, `<scratch>/red.log`, `<scratch>/red-reasons.txt`:
`tests/test_unit_labels.py`, 32 tests, **all 32 red before any source
edit** (pytest counts 42 failed, 1 passed: the one "passed" is
`test_a_unit_of_another_type_is_refused`, whose eleven subtests all
failed). Each red for its own reason:

- 2.1 (package, label): `ModuleNotFoundError: No module named
  'machinome.units'`, `ImportError: cannot import name 'units'`, the
  fresh-interpreter probe exiting 1;
- 2.2: `TypeError not raised` (eleven kinds and keywords), `None != 'deg'`
  for `Free(angle_unit=None, ...)` and `(None, None) != ('deg', 'mm')` for
  the defaults test, the import for the label tests;
- 2.3: no warning at the base (`[] != [(file, line, text)]` for the
  driver, the helper, the subclass, the empty strings, every kind; `0 !=
  1` for the line run twice);
- 2.4, 2.5: the import;
- 2.6: `AssertionError: [] is not true` (no warning from the string
  roots).

One test was wrong at first and corrected before any source edit: the
per-kind test named a mate `hinge` beside a part whose frame was also
`hinge`, and the framework refused it; the frame was renamed `eye`.

## 3. The label and the check

After 3.1 and 3.2, `tests/test_unit_labels.py`: 31 passed, 4 failed, all
four `TypeError: Object of type Label is not JSON serializable` (the
publication test and the three preservation subtests), as designed.
After 3.3: **32 passed, 14 subtests passed**, and the preservation
digests equal the base's. The three comparison sites were not edited and
their tests passed at the first run after 3.2 (Decision 6).

## 4. The framework stops writing the string

`<scratch>/migrate.py` rewrote the core tests (90 files listed by the
design's search, `test_unit_labels.py` excluded): through `tokenize`, each
`unit=`/`angle_unit=`/`length_unit=` keyword given a plain string literal
in code (never a docstring or comment) on a `Revolute`/`Orbit` with
`'deg'`, a `Prismatic` with `'mm'` or `Free` with its defaults is dropped,
any other becomes `Label('<text>')` with `from machinome.units.label
import Label` added after the module's last top-level machinome import.
**652 labelled, 409 dropped, 1,061 keywords** (1,045 lines). A first run
failed on `Free(angle_unit='deg', length_unit='mm')` (two overlapping
drops) before writing that file; the script merged overlapping drops and
was re-run. By hand afterwards: the label import of `test_couplings.py`
moved to the top (the script placed it after a late module-level import);
four unit strings inside source snippets run in a subprocess or written
as a fixture project (`test_motion_package.py`, `test_joints.py`,
`test_project_through_a_symlink.py`, `test_flexible_verdict_identity.py`)
and three in comments or a docstring; `test_ports.py`'s
`SignalPort(unit='')`, which is not that test's subject, written
`SignalPort()`; one comment shortened to stay within 89 columns.

Left in `tests/`: **25 lines, 26 strings, all in
`tests/test_unit_labels.py`**, each inside a test of `WarningTest` that
asserts its warning (two of the 25 lines are the expected warning texts
themselves). The comparison, publication and preservation tests pass
strings through variables inside `recorded()`, which asserts nothing
about the warning; those strings are their subject.

4.2: `machinome-node-freecad/.../adapter.py` writes
`RotationalPort(unit=Label('deg'))` and drops the `Revolute`'s
`unit='deg'`; `machinome-node-molejo/.../molejo.py`'s docstring writes
`units.label.Label('mm')`. 4.3: the same script over the mechanics test (1
labelled, 1 dropped); over the movie and the viewer fixtures too, both
later restored to the base (6.4, departure 1). 4.4: both shop skills by
hand.

## 5. The manual

5.1 red, `<scratch>/docs-red.log`, before any page was edited: `UnitLabelTest`
54 failed (sub)tests, 2 passed: every one of the 43 lines, the four
teaching pages, both imports, the API reference.

5.3: `tests/test_docs_structure.py`, `tests/test_tutorial_counter.py`,
`tests/test_docs_exports.py`, `tests/test_manual_extras.py`: **84 passed,
6,769 subtests**. The strict build `<py> -m sphinx -b html -n -W
--keep-going -D html_theme=alabaster docs <scratch>/html` (the RTD theme
is not installed on the bench): **build succeeded**, no warning. Read in
the built HTML: `reference/api.html` ("Unit labels"),
`concepts/values.html` ("Units are labels"), `tutorial/02-input.html`,
`tutorial/09-clocked.html`.

No tutorial export was regenerated. `<scratch>/exports.py` compares each
committed export under `docs/_exports/` with the document the edited
chapter module publishes now, under `-W error` for `FutureWarning`: the
`drivers` and `states` tables, `program.coordinates` (counter-08) and
`clocked.bounds` (counter-09) are equal for every chapter. (counter-08's
committed document is version 5 where the source now publishes 11; that
is older than this change and not touched by it.)

### 1.5 The counts and the catalogue check, repeated

The counts, with `rg -c "\b(angle_|length_)?unit\s*=\s*['\"]"` over each
place (`-g "!node_modules" -g "!*.js"` for the siblings):

| Where | Files | Lines | design.md |
| --- | --- | --- | --- |
| core source `machinome/machinome` | 4 | 13 (`joints.py` 8, `mates.py` 2, `node/flexible.py` 2, `clocked.py` 1) | same |
| core tests `tests/` | 90 | 1,045 | same |
| `docs/` | 25 | 58 (13 in six ADR files, 1 in `releases/release-0.6.md`, 1 in a released changelog section) | same |
| shop skills | 2 | 27 (`machinome-api` 22, `machinome` 5) | same |
| mechanics, movie, viewer | 3 | 9 (2, 4, 3) | same |
| node packages | 2 | 3 (`freecad/adapter.py` 2, `molejo.py` 1) | same |
| `machinome/manager/templates` | 0 | 0 | same |

One difference of wording only: the manual proper (outside ADRs, release
notes and the released changelog line) is 43 lines in 17 files, not 18;
design.md's 18 counts `project/changelog.rst`, whose one line is in a
released section.

The catalogue check, over `/home/asa/devel/machinome/projects` (`--type
py`, `.venv`, `venv`, `node_modules`, `build`, `_build` excluded):

- `(Driver|State|Port|Revolute|Prismatic|Orbit|Free)\(.*\b(angle_|length_)?unit\s*=\s*[^'"\s=N]`:
  no match. A second search for a keyword `unit=` on a continuation line
  given anything but a string or `None` found only assignments to local
  variables named `unit` and a parameter `unit = Length(...)` on a node of
  `Vibecoded-demos/Locks` (a node's own parameter, not a unit keyword).
  No project passes a unit of another type. (design.md's one false
  positive, Voron-2's `node.unit==10`, is excluded by the `=` in the
  class.)
- `unit\s*=\s*(''|"")`: two lines, both in
  `Robots/hexapod_spiderbot_model/simulation/spiderbot.py`, as design.md
  says.
- `class \w+\((Driver|State|Port|RotationalPort|TranslationalPort|SignalPort|Revolute|Prismatic|Orbit|Free)\)`:
  no match; no project subclasses a declaration kind.
- `\bFree\(`: ten lines. Besides design.md's seven call sites, three are in
  `3DPrintedClocks/WTs/production/` (a worktree checkout, `Free()` each)
  and one is an OCC method. None passes `None` to either unit.
- `filterwarnings`, `simplefilter('error'`, `-W error`, `PYTHONWARNINGS`
  over `*.py`, `*.toml`, `*.ini`, `*.cfg`: no match.

## 6. The proof

### 6.1 The core suite after

`<scratch>/after.xml`, `<scratch>/after.log`: **5,243 tests: 5,205
passed, 35 skipped, 3 failed**, 13,860 subtests, 881 s. Compared test by
test with 1.2 (`<scratch>/junit.py base.xml after.xml`): the 36 new tests
(32 in `test_unit_labels.py`, 4 in `test_docs_structure.UnitLabelTest`)
pass, and one test changed outcome:
`tests.test_mates.ManualTest::test_the_joints_page_states_a_sliding_freedom`
failed, because it pins the fragments `a length` and `` ``'mm'`` `` of the
joints page, which the first rewrite of that sentence had dropped. The
sentence was rewritten to keep both ("the coordinate on the palm is a
length, labelled ``'mm'`` unless the freedom states another label") and
the test passes (`<scratch>/rerun.xml`, with the other test modules
edited while the suite ran: 279 passed). The other two failures are the
base's two.

### 6.2 The core suite with the unit warnings as errors

`<scratch>/strict.xml`, `<scratch>/strict.log`, with `-W
"error:unit=:FutureWarning" -W "error:angle_unit=:FutureWarning" -W
"error:length_unit=:FutureWarning"`: 3 failed, 10 errors. Eleven tests
differed from 6.1, all from strings outside the design's count:
`tools/generate_parity_fixture.py` (three `Driver`s) and
`spike/expressions/machine_model.py` (a `Driver` and a
`TranslationalPort`), which the parity-fixture tool imports and
`tests/test_generate_parity_fixture.py` and
`tests/test_clocked_corpus.py` load. Both now write `Label`s; the eleven
tests re-run under the same filters pass (`<scratch>/strict-rerun.xml`:
79 passed, with `test_unit_labels.py`). The remaining failures are the
base's two (`test_layers`'s browser timeout recurred here and passed in
6.1: it is intermittent).

A unit-string warning the strict run could not see was found by reading
the warnings summary: `ComparisonTest.derived` declared its two leaves
outside `recorded()`; they now are inside it.

### 6.3 The preservation digests after

    Posed   8727917abdd4338a73a89933fd7ab91df61f2b343394b4f31990ebb693fd1570 2593
    Running 3d08286034180cb0604c4d5bad9ea9616c2d8b54a486d5c06ab14ce1f20fae5c 10590
    Clocked 038996a0ebf77f1db1eb2c1c1598c840dfbe533529029f9d59fa9b2975451953 3728

Every digest equal to 1.3's.

### 6.4 The sibling suites

No base run of the sibling suites was taken before the edits (task 6.4
asks for one; the omission is the applier's). Each after, from its own
directory:

- `machinome-mechanics`: 204 passed.
- `machinome-movie`: with the fixture project migrated, 5 failed and 30
  errors, all from the fixture project being pinned: the movie's
  `Counting.carry` cue emphasises a token by the model's line numbers
  (`../models/counter.py, lines 150 to 153`), which the added import
  shifted, and `test_the_fixture_revision_is_a_reproducible_commit_of_the_project`
  holds each committed export to the git revision of the fixture's files.
  Migrating the fixture means re-pinning the project and its exports
  (`scripts/pin-fixture-project.mjs`), which design.md did not foresee;
  the fixture was restored to the base, byte for byte, and the suite
  passes: **322 passed**, its four warnings the fixture's own unit-string
  lines, named at their lines (`counter.py:61` and the like).
- `machinome-viewer` (Python tests): with the pose-admission fixture
  migrated, `test_retained_publication_matches_its_source_and_native_receipt`
  failed, because `receipt.json` pins the SHA-256 of `model.py`; the
  fixture was restored to the base and that module passes (8 passed, 1
  skipped). The whole run: 4 failed, 324 passed, 3 skipped; the three
  other failures (`test_the_bundle_and_mount_handle_report_one_api_version`,
  32 != 31; two `ViewerMountApiTest` navigation tests expecting no
  `layer` key) compare the committed browser bundle with the source and
  touch nothing this change edits.
- `machinome-node-freecad`, `machinome-node-molejo`: neither has a suite
  of its own; their tests are the core's. `test_molejo_adapter.py` and the
  four `test_flexible_*` modules pass in 1.2 and 6.2 alike (117 tests);
  the `test_freecad_*` modules skip at import without FreeCAD (none
  collected, before or after). The adapter compiles and imports under
  `-W error::FutureWarning`.
- `machinome-studio`, its ten test modules that read the shop skills:
  **189 passed**.

### 6.5 Lint after

1,340 lines against the base's 1,341. Normalised for line numbers, the
differences: `clocked.py`'s F811 moved one line (the added import);
`test_freecad_public.py` gains one E402, its label import following the
module's FreeCAD skip as every import there does; an E127 in
`tests/joint_project/arm.py` and an E128 in `tests/test_joints.py` are
gone with the unit argument that made the continuation. `machinome/units/`
lints clean.

### 6.6 The cost after

`<scratch>/cost.py`, as 1.7, two batches of eleven: medians **0.0425 s
and 0.0426 s** against the base's 0.0413 s (+1.2 ms, +3%). The module
measured after writes labels where the base's wrote strings, so this is
the cost of the label path. The string path, measured by
`<scratch>/cost_strings.py` (the base text of `running_project/parts.py`
and `machine.py`, read with `git show 7735d592:...`, compiled before the
clock starts, `parts` loaded first, then `machine` executed and timed):
median 0.030 s; it has no base twin, since the base framework is no
longer on the bench. The `cli-startup-cost` and `source-closure-cost`
tests named in 1.7 pass in 6.1 and 6.2.

## 7. Records

- 7.1: one `Unreleased` bullet each in `HISTORY.rst` (the bench root's,
  which `packages/machinome/HISTORY.rst` links to) and
  `docs/project/changelog.rst`.
- 7.2: `docs/adrs/NODE/ADR-205-a-unit-is-a-label.md`, its index entry in
  `docs/adrs/README.md`, the ports, driver and drivers-table paragraphs of
  `docs/architecture.md`, and a dated note under ADR-056's "Unit-story
  unification".
- 7.3: `workflow/ongoing/units.md`: turn 1 marked implemented, and the
  `SignalPort(unit='')` line under "The words that are not units".

## Departures from design.md

1. **The movie and viewer fixtures keep their strings** (Decision 11
   lists them as moved). Both are pinned projects, one to a git revision
   and a line-numbered cue, the other to a SHA-256 receipt; moving them
   means re-pinning each with its own tool, which is a change to those
   packages' committed exports and receipts. Restored to the base; the
   choice is the orchestrator's.
2. **Two files outside the design's count write labels now**:
   `tools/generate_parity_fixture.py` and
   `spike/expressions/machine_model.py`, which the suite loads, found by
   6.2. `spike/axis/axis_model.py` (two strings) and
   `workflow/archive/.../solid.py` (one) are not loaded by any test and
   are history; they are left.
3. **`README.rst` changes one line**, the example's `crank` driver, to
   `unit=Label('deg')`: the README's example is pinned to
   `docs/tutorial/counter/readme.py`, whose class body binds `units`, so
   it imports the class from its module. design.md lists the tutorial's
   `readme.py` but not the README.
4. **`Free` gains two class attributes**, `default_angle_unit = 'deg'`
   and `default_length_unit = 'mm'`, beside `Joint.default_unit`, as the
   defaults the `None`s stand for and the empty-string warning names.
   `Free` is a joint, not a node class, so no reserved node name is added.
5. **The core tests import `Label` from its module everywhere**
   (`from machinome.units.label import Label`), not only in the ten
   modules that bind `units`: one spelling for the mechanical rewrite.
   The manual teaches `units.label.Label` and names the other import
   where `units` is bound.
6. **The "stop report" of Decision 13, item 6** is the clocked request's
   bound refusal (`JointRangeError`, `clocked.py`), tested with a `Shut`
   fixture of the test's own; the running `Sim.stops` entries carry no
   unit text.

Departures 1 to 6 were accepted at the checkpoint (8.1); departure 1's
debt is recorded in `workflow/ongoing/units.md`, turn 1.

## 8.1 The checkpoint review

Made by the orchestrator on the bench's own venv, with the working tree as
the applier left it at the stop; its files are session scratch and are not
committed.

- **Catalogue load after the change**: `scripts/load-projects --bench
  <pkg> --python <py> --json load-after.json`. 69 repositories, 137 rows:
  127 ok, 0 expected, 4 unexpected, 1 timeout, 5 no-model, 4 skipped, the
  same counts as `load-baseline.json`. Row by row on (checkout, project,
  model): the same 137 keys, and no difference in `outcome`, `stage`,
  `explanation`, `test_cases` or `tests_module` on any row. The five rows
  that do not load are the base's five, with the base's explanations:
  `3D-Printers/fender-bender` (`fb_library` not importable),
  `KZG-Marble-machine` (`pymeshfix` absent), `Robotic-Arms/Dum-E`
  (FreeCAD runtime), `3DPrintedClocks` `wall_clock_41` (`ParameterError`,
  `Movement.wound_weight_seat`) and `mantel_clock_46_moon_mini` (timeout
  at 120 s). Total load time 1,479 s at the base, 1,295 s after.
- **The driver panel, photographed**: a throwaway project
  (`Driver(unit='digit')`, `Driver(unit='deg')`, `Driver()` and a ranged
  `Revolute` the second driver drives), written once with strings and once
  with `units.label.Label` and the joint's default left out, each built
  with `machinome build` and served with `machinome viewer serve`. The two
  `viewer.json` differ only in `/root/mtime` and `/root/children/0/mtime`.
  The two photographs (1280x800) are byte-identical, SHA-256
  `472eb54c7630497e…`, and identical to the photograph taken at the base
  before the change: the readouts read `30.0000 deg`, `0.5000`, `3.0000
  digit`, and the aria-labels `angle (deg)`, `digit (digit)`.
- **The warning, probed outside the suite** (a module outside the
  `machinome` namespace): a driver, a state, a `Revolute`, a `Prismatic`,
  a `Free` (two warnings on its one line), a port, a `SignalPort(unit='')`,
  a subclass of `Revolute` with its own `__init__`, a helper function
  called three times (one warning, at the helper's line), a `for` loop
  (one), a method of a project object (at its own line), a comprehension
  (one) and a class body each warned at the author's own line in the
  approved wording; `Revolute()`, `Free()` and labels were silent;
  `dataclasses.replace` was named at `dataclasses.py`, the accepted
  limit; `.unit` read back what was written.
- **Observation outside this change**: `machinome build` prints each unit
  warning twice, once before `core.builder - START` and once after,
  because a build loads the model twice. Recorded for the pilot.
- **Planted faults**: nineteen single faults planted in `units/label.py`,
  `motion/joints.py`, `motion/ports.py`, `simulation/driver.py`,
  `core/serializer.py`, `simulation/program.py` and
  `simulation/clocked.py` (the framework test silenced, the string
  equality removed, the hash changed, another type accepted, the stack
  level off by one, no warning, `DeprecationWarning`, an empty label
  accepted, the empty wording lost, the joint's default checked as if
  written, a joint storing a label for a string, `Free`'s `None` meaning no
  unit, `Free`'s length unchecked, each of the three publication sites
  publishing the object, publication as `repr`, the driver unchecked, the
  port unchecked). `tests/test_unit_labels.py` went red on all nineteen;
  every file was restored and its digest checked.
- **The mechanical migration, checked by AST** over the 113 changed
  Python files against `HEAD`: 668 string units became labels of the same
  text on the same callee, 417 were dropped, none left as a string; every
  dropped one was a `Revolute`/`Orbit` `'deg'`, a `Prismatic` `'mm'` or a
  `Free` default, except one `SignalPort(unit='')` in `tests/test_ports.py`,
  the approved "leave it out".
- **The three viewer failures** of 6.4
  (`test_the_bundle_and_mount_handle_report_one_api_version` and the two
  `ViewerMountApiTest` navigation tests) fail the same way on framework
  main `7735d592`, run there on the workspace venv: 3 failed, 34 passed.
  They are not this change's.

### A finding of the review: a label under a format specification

`f"{Label('deg'):>5}"` raised `TypeError: unsupported format string
passed to Label.__format__` where the string gives `'  deg'`. Red first:
`LabelTest.test_a_label_prints_its_text_under_a_format_specification`
(`f"{label('deg'):>5}" == '  deg'`, `format(label('deg'), '') == 'deg'`)
failed with exactly that `TypeError` (1 failed). `Label.__format__`
returning `format(self.text, spec)` was added, and the `units` delta's
requirement "A label is text printed beside a number" now states a
format specification. Nothing else in `Label` changed: it is still not a
`str`.

### The rulings applied

1. `Label.__format__`, above.
2. The movie and viewer fixtures keep their strings; the debt is recorded
   in `workflow/ongoing/units.md`, turn 1, with the two history files.
3. `workflow/ongoing/units.md`, "The words that are not units": the
   sentence that predated the label ruling now says each word is a label,
   warns as a string in the second form, and migrates to
   `units.label.Label('digit')`, the two `unit=''` lines leaving the
   argument out.
4. The archive directory's name, below.

### After the rulings

`tests/test_unit_labels.py`: **33 passed**, 14 subtests.
`openspec validate write-a-unit-as-a-label --strict`: valid. flake8 on
`machinome/units/label.py` and `tests/test_unit_labels.py`: clean.

## 8.2 Archive

`openspec archive write-a-unit-as-a-label -y`: `units` added (7
requirements), `joints` 1 modified, `user-documentation` 1 added;
archived as `2026-12-13-write-a-unit-as-a-label`. `openspec validate
--specs --strict`: 56 passed, 0 failed. Ruling 4: ADR-205's "Change:"
link already names `archive/2026-12-13-write-a-unit-as-a-label/`; the
ADR index, ADR-056's note, the changelog and `units.md` name the change
and not the directory, so none needed an edit.
