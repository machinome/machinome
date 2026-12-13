# Evidence: `bend-a-sheet`

The second of the two changes of `workflow/ongoing/bent-sheet.md`. Bench
`machinome/WTs/bent-sheet`, branch `bent-sheet`, cut from 7a42c0d3 ("plan:
what the first bent-sheet change found"). Planning commit ef955e8b, made
after the review of the repository agent (the orchestrator) under the
pilot's standing delegation, not the pilot's own reading; its rulings and
corrections are in design.md, "Review before the planning commit". Applied
on 13 December 2026.

`<bench>` is `/home/asa/devel/machinome/machinome/WTs/bent-sheet`;
`<scratch>` is
`/tmp/claude-1000/-home-asa-devel-machinome/825e689c-ad1d-476e-9bdc-b7df95719fc5/scratchpad/bend-a-sheet/`,
where every log, junit file and script named below is kept, never in the
bench; `<scratch>/..` holds `run-on-ocp-8`'s. `<pinned>` is
`<bench>/.venv/bin/python`; `<ocp8>` is
`/home/asa/devel/machinome/machinome/WTs/ocp8-local/.venv/bin/python`.
Every suite ran from `<bench>/packages/machinome` with its interpreter's
`bin/` first on `PATH`, `-q -rs -p no:cacheprovider`, one pytest process at
a time.

## 1. Baseline

### 1.1 The base and the environments

```
$ git -C <bench> log --oneline -3
ef955e8b Propose bend-a-sheet: a part folded from sheet stock, its solid and its flat derived from the folded part
7a42c0d3 plan: what the first bent-sheet change found
2f5266e2 Implement run-on-ocp-8: ...
$ git -C <bench> rev-list --count 7a42c0d3..ef955e8b
1
```

The planning commit holds the change directory's nine files and nothing
else. Versions (`importlib.metadata`):

```
pinned: build123d 0.10.0, cadquery-ocp 7.8.1.1.post1, cadquery 2.7.0, ezdxf 1.4.4
ocp8:   build123d 0.14.0, cadquery-ocp 8.0.1.1.0,     cadquery 2.9.0.dev0, ezdxf 1.4.5
```

The proposal-phase probes are design.md's and were not rerun: the reds
(`red-today-ocp8.txt`, `red-today-pinned.txt`), the measurements
(`probe-sheet-ocp8.txt`, `probe-surface-ocp8.txt`, `proto-flat-ocp8.txt`,
`probe-edges-ocp8.txt`), the two-placement builder
(`probe-two-sheets-ocp8.txt`), the parameters mismatch
(`probe-mismatch-ocp8.txt`) and the flat sheet's eight builds
(`flat-<n>.log`, `flatproj/`).

### 1.2 The golden scripts, pinned, at the base

```
tests/brep_engine_golden.py --check   golden comparison: 7 fixtures, 0 differences          exit 0 (4.4 s)
tests/leaf_contract_golden.py --check golden comparison: 7 fixtures, 77 values, 0 differences, 26 expected (...)  exit 0 (4.4 s)
```

(`1.2-golden-brep-base.txt`, `1.2-golden-leaf-base.txt`.)

### 1.3 The lint base

`flake8 --max-line-length=89 ../machinome-node-build123d/machinome
machinome/node/brep_leaf.py machinome/core/builder.py
machinome/node/supported.py tests`: 1323 lines (`1.3-lint-base.txt`).

### 1.4 The whole-suite bases

`run-on-ocp-8`'s after-runs, `<scratch>/../after-pinned.xml` (`1 failed,
5140 passed, 24 skipped`) and `<scratch>/../after-ocp8.xml` (`17 failed,
5126 passed, 24 skipped`, junit: 5124 passed, 17 failures, 24 skipped), at
2f5266e2. `git diff --stat 2f5266e2 7a42c0d3` names
`packages/machinome/workflow/ongoing/bent-sheet.md` only (27 insertions),
so their source is this base's.

## 2. Red first

### 2.1 Kept artifacts in a B-rep leaf's currency (`2.1-red-bent-sheet.txt`, `2.1-red-ocp8-local.txt`)

`tests/test_kept_artifact_currency.py` before any source edit:

```
pinned: 3 failed, 3 passed
ocp8:   3 failed, 3 passed
```

The same three on both kernels, each for the reason the rule exists:
`test_a_lost_kept_artifact_makes_a_brep_leaf_unskippable` (`True is not
false`: the stand-in reported skippable with its kept file missing),
`test_a_build_is_not_current_while_a_kept_artifact_is_lost` (`True is not
false`: the builder reported current), and
`test_a_lost_kept_artifact_alone_is_written_again` (`FileNotFoundError` on
the kept file after `assemble()`). The three that hold before and after
passed: a current kept artifact leaves the leaf skippable and the build
current, a B-rep leaf keeping nothing is skippable, and a `Solid2Node`
whose kept `.scad` is missing with a current STL is skippable.

### 2.2 The bent sheet (`2.2-red-bent-sheet.txt`, `2.2-red-ocp8-local.txt`)

`tests/test_bent_sheet.py`, the manual's project `docs/howto/bent_sheet/`
and the fixture `tests/bent_sheet_project/`, before any source edit:

```
pinned: 6 failed, 1 passed, 25 skipped
ocp8:   30 failed, 2 skipped
```

Every failure is the class or the number function absent:
`ImportError: cannot import name 'Build123dBentSheetNode' from
'machinome.node.build123d'`, `... '_note_number' ...`, the subprocess
import failing, and the node root's refusal not naming
`machinome.node.build123d`. On the pinned kernel the 25 folding tests are
skipped with the reason "needs build123d's
sheet-metal operations, first released in build123d 0.14.0 on OCP 8.0,
which this environment's build123d 0.10.0 on OCP 7.8.1.1 lacks; Machinome
declares neither"; the one that passed is
`RefusalTest::test_the_other_classes_of_the_module_still_build`, which
holds before and after. On OCP 8 the two refusal tests are skipped with
"this environment has build123d's sheet-metal operations; the refusal is
tested where they are absent".

### 2.3 The roster tests (`2.3-red-pinned.txt`)

What changed in each, and why it is the roster moving:

- `tests/test_supported_node_types.py`: `NODE_TYPES['build123d']` gains
  `'Build123dBentSheetNode'`, and its comment says the class joined the row
  with this change. The dictionary spells the table of supported node
  types, which the `node-model` delta changes; nothing else in the test is
  edited.
- `tests/test_leaf_addresses.py`: `LEAF_MODULES['machinome.node.build123d']`
  gains `'Build123dBentSheetNode'`; the dictionary spells the `node-model`
  table "each leaf module and the names it defines".
- `tests/test_node_root_exports_nothing.py` (departure 2): the list of the
  table's classes that were never names of the node root,
  `['FreeCADAssemblyNode', 'FreeCADJoint']`, gains
  `'Build123dBentSheetNode'`, with its comment. The bent sheet is a new class
  of the table and was never resolved by the root; the twenty-one former
  names and the count of nine former classes it checks are unchanged.

Run against the unchanged table: `3 failed, 22 passed` for the first two
(the tuples differ by the new name; `module 'machinome.node.build123d' has
no attribute 'Build123dBentSheetNode'`); the third failed against the new
table before its edit (`['Build123dBentSheetNode', 'FreeCADAssemblyNode',
'FreeCADJoint'] != ['FreeCADAssemblyNode', 'FreeCADJoint']`, in
`4.5-*.txt`'s first run). No docs test pins the class count of
`backends.rst`.

## 3. The core rule

`machinome/node/brep_leaf.py`: `BrepLeafNode._prepare_can_be_skipped`, the
base's rule and every path of `kept_artifacts()` current; the class
docstring says so. `machinome/core/builder.py` `_artifacts_are_current`:
for a rigid node whose `brep` is true, every path of its `kept_artifacts()`
current. After: 2.1 `6 passed` on both kernels; `test_sheet_leaf`,
`test_leaf_capability_set`, `test_builder_lifecycle`,
`test_build_publication` and the six `test_leaf_contract_*` modules on
pinned, `129 passed, 262 subtests passed` (`3.3-pinned.txt`).

## 4. The node

- `machinome/node/supported.py`: the class in the `build123d` row.
- `packages/machinome-node-build123d/machinome/node/build123d.py`: the
  module docstring; `Build123dBentSheetNode` and its private helpers
  (`_require_sheet_operations`, `_declared_sheet_parameters`, `_declared`,
  `_develop`, `_note_number`, `_reading`, `_write_flat`, the constants
  `_SHEET_OPERATIONS`, `_FLAT_LAYERS`, `_NOTE_HEIGHT`, `_ANGLE_PLACES`,
  `_LENGTH_PLACES`, `_Development`). Public names added: the class only.
  Its members are the declared `render`, `validate`, `shape_from_rendered`,
  `materialize`, `kept_artifacts`, plus `__init_subclass__` and the private
  `_developed` and `_bent_sheet_declaration`.
- 4.5, after (`4.5-ocp8-local.txt`, `4.5-bent-sheet.txt`), the two new
  modules with the roster, reach, node-root, sheet-leaf, kernel-extras and
  build123d-adapter tests, with build123d's `DeprecationWarning`s from the
  module turned into errors: ocp8 `203 passed, 2 skipped, 519 subtests
  passed in 62.22s`; pinned `180 passed, 25 skipped, 462 subtests passed in
  30.05s`. `tests/test_bent_sheet.py` alone on ocp8: `30 passed, 2 skipped
  in 39.04s`, the slowest the project build (32.2 s).
- 4.6 lint: 1323 lines, equal line for line to 1.3's once line numbers are
  stripped; `docs/howto/bent_sheet` lints clean.

## 5. The proof on the pinned kernel

### 5.1 The golden scripts (`5.1-golden-brep.txt`, `5.1-golden-leaf.txt`)

Both exit 0 with the base's lines: `7 fixtures, 0 differences` and `7
fixtures, 77 values, 0 differences, 26 expected`. No artifact byte or
record moved.

### 5.2 The whole suite

First run (`after-pinned.txt`, `.xml`): `2 failed, 5167 passed, 34
skipped, 55 warnings, 13724 subtests passed in 758.21s (0:12:38)`. Against
the base test by test: 1 test passing at the base failed,
`test_core_kernel_free.py::KernelsOnlyInTheirModulesTest::test_the_extension_packages_import_only_their_kernels`:
the refusal imported `OCP` to read its version, and the build123d package
may import only build123d (departure 3). Fixed by reading
`sys.modules.get('OCP')`, which build123d has loaded; that test,
`test_bent_sheet.py` and `test_leaf_contract_reach.py` then `23 passed, 25
skipped` (`5.2-fix-pinned.txt`). 15 tests skipped at the base passed here
(`test_model_app` 14, `test_layers` 1): the base skipped them for "bundling
a model's app needs Node.js, and none is on the PATH", and this run's
`PATH` held `~/.nvm/versions/node/v24.11.1/bin`; the environment's, not
this change's.

Final run, on the final code: see section 8.

## 6. The proof on OCP 8

### 6.1 The whole suite

First run (`after-ocp8.txt`, `.xml`): `18 failed, 5172 passed, 15 skipped,
51 warnings, 13788 subtests passed in 670.71s (0:11:10)`. Against the base
test by test: the base's 17 failures (molejo 0.2.0's sixteen, the docs
test), 11 base skips passing for Node.js on the `PATH` as in 5.2, and one
new test failing,
`test_bent_sheet.py::ProjectBuildTest::test_the_flat_is_kept_and_a_lost_one_written_again`
(`0 != 2 : []`): it passed alone, and in the suite `tests/base.py` and
`tests/test_snapshot.py` set `SOLID_BUILD_DIR` for the whole process at
their import, which the build subprocess inherited, so the project was
built elsewhere. Fixed in the test by removing `SOLID_BUILD_DIR` from the
subprocess's environment (departure 4); with `tests/test_snapshot.py`
collected first, `-k ProjectBuild`: `1 passed`
(`6.1-projectbuild-after-fix.txt`).

Final run, on the final code: see section 8.

### 6.2 `machinome build` by hand (`hand_build.py`, `6.2-hand-build-ocp8.txt`)

A scratch copy of `docs/howto/bent_sheet/`, `machinome build --all` on
`<ocp8>`, its `SOLID_BUILD_DIR` unset; after each build the two models'
`.brep`, `.dxf` and `.stl`:

```
first build                        exit 0   builder/ and algebra/: .brep .dxf .stl
second build, nothing changed      exit 0   "already current"   the same six files
after `touch hood_builder.py`      exit 0   "already current"   the same six files
every .dxf removed, then a build   exit 0   "already current"   the same six files
```

The flat stays through a build that publishes a new document (the
touch), where the flat sheet's DXF goes (design.md, the finding), and a
removed flat is written again. ("already current" is logged after the
preparation has written the missing flat, as for the flat sheet's build 2.)
The hood's flat read back with ezdxf, identical for both modes:

```
version AC1027 $INSUNITS 4
layers ('0', 7, 'Continuous'), ('BEND_DOWN', 1, 'CONTINUOUS'), ('BEND_UP', 5, 'CONTINUOUS'),
       ('CUT', 7, 'CONTINUOUS'), ('Defpoints', 7, 'Continuous'), ('NOTES', 8, 'CONTINUOUS')
entities ('BEND_DOWN', 'LINE') 4, ('CUT', 'LINE') 24, ('NOTES', 'TEXT') 5
CUT extent 274.712 x 222.712
bend BEND_DOWN (-125.678, 97.5) (-125.678, -97.5)
bend BEND_DOWN (123.5, 99.678) (-123.5, 99.678)
bend BEND_DOWN (125.678, -97.5) (125.678, 97.5)
bend BEND_DOWN (-123.5, -99.678) (123.5, -99.678)
text '90° R1' MIDDLE_CENTER (-128.178, 0.000) rot 90 h 2.5
text '90° R1' MIDDLE_CENTER (0.000, 102.178) rot 0 h 2.5
text '90° R1' MIDDLE_CENTER (123.178, 0.000) rot 90 h 2.5
text '90° R1' MIDDLE_CENTER (0.000, -97.178) rot 0 h 2.5
text 'Thickness 1 mm, K-factor 0.5' TOP_LEFT (-137.356, -113.856) rot 0 h 2.5
```

Observed, not changed: the rule "one text height to the left of the line
as read" puts two of the hood's bend notes outside the blank (x = −128.178,
y = 102.178) and two inside it (x = 123.178, y = −97.178), since the
reading direction, not the blank, decides the side.

## 7. Manual, skill and records

- `docs/howto/sheet-parts.rst`: the section "Fold a part from sheet", in
  the order status, "On the declared kernel", "Write the folded part", "The
  solid and the flat file"; the two modes by `.. literalinclude::` of
  `docs/howto/bent_sheet/hood_builder.py` and `hood_algebra.py`, the files
  `HoodTest` and `ProjectBuildTest` build. `docs/howto/backends.rst`: the
  row, "three classes". `docs/reference/api.rst`: the autoclass with
  `render` and `kept_artifacts`. `docs/project/status.rst`: not edited.
- `docs/project/changelog.rst`, `HISTORY.rst`: one `Unreleased` bullet each.
- The public-contract skill: the import line, the node-kinds row, the
  bullet, the instance-surface and build-directory lines.
- 7.4: the docs build `python -m sphinx -b html -n -W --keep-going -E docs
  <scratch>/html`: `build succeeded`, exit 0 (`7.4-sphinx.txt`), in a
  throwaway environment `<scratch>/docs-venv` made from
  `docs/requirements.txt` alone (Sphinx 9.1.1, sphinx_rtd_theme 3.1.0),
  because the bench venv has no `sphinx_rtd_theme` (departure 5). The
  section and the API entry were read in the built HTML. Docs tests on
  pinned (`test_docs_structure`, `test_release_records`,
  `test_profile_documentation`, `test_manual_extras`,
  `test_tutorial_counter`): `1 failed, 80 passed, 6840 subtests passed`, the
  failure the base's
  `test_profile_documentation.py::...::test_released_status_changelog_and_history`
  (`7.4-docs-tests.txt`). The studio's skill tests
  (`test_scoped_tools`, `test_runtime_profiles`,
  `test_state_color_contract`, `test_frame_precision_contract`): `39
  passed, 70 subtests passed` (`7.4-studio-tests.txt`).
- 7.5: `workflow/ongoing/bent-sheet.md`: the reference-surface sentence
  corrected and item 2 marked, nothing else. `workflow/warts.md`: the
  finding "`machinome build` removes a `Build123dSheetNode`'s DXF after a
  build that publishes a new document", with the eight builds, what writes
  and what removes, and the reproduction.
- 7.6: ADR-204 (`docs/adrs/NODE/`), indexed; `docs/architecture.md` gains
  one paragraph after the sheet paragraph.

## 8. The final runs, on the final code

After departures 3 and 4, the whole suite again on each kernel, one after
the other (`final-pinned.txt`, `.xml`; `final-ocp8.txt`, `.xml`):

```
pinned: 1 failed, 5168 passed, 34 skipped, 55 warnings, 13724 subtests passed in 811.00s (0:13:31)
ocp8:   17 failed, 5173 passed, 15 skipped, 51 warnings, 13788 subtests passed in 759.86s (0:12:39)
```

Test by test against the bases of 1.4 (`junit_compare.py`):

- **pinned**: 0 tests passing at the base fail or skip; the one failure is
  the base's docs test; 15 base skips pass for Node.js on the `PATH` (5.2);
  38 tests only here, the new modules': `test_bent_sheet` 7 passed (the
  five on every kernel, the two refusal tests) and 25 skipped (every
  folding test, with the reason naming the versions),
  `test_kept_artifact_currency` 6 passed.
- **ocp8**: 0 tests passing at the base fail or skip; the 17 failures are
  the base's (molejo 0.2.0's sixteen, `AttributeError: module
  'OCP.OCP.TopoDS.TopoDS' has no attribute 'Shell_s'`, and the docs test);
  11 base skips pass for Node.js on the `PATH`; 38 tests only here:
  `test_bent_sheet` 30 passed (every folding test) and 2 skipped (the
  refusal tests, with "this environment has build123d's sheet-metal
  operations"), `test_kept_artifact_currency` 6 passed.

So no existing node was prepared, skipped or judged differently: the
golden checks (5.1) hold every artifact's bytes and records, the two "as
before" currency tests hold on both kernels, and no existing test changed
outcome on either kernel but the 15 and 11 Node.js skips.

`openspec validate bend-a-sheet --strict`: `Change 'bend-a-sheet' is
valid`.

## 9. The review at the implementation checkpoint

Reviewed by the repository agent (the orchestrator) under the pilot's
standing delegation; its own checks are its record. Five fixes
(design.md, "Review at the implementation checkpoint").

### 9.1 A kept artifact materialize leaves stale

`tests/kept_artifact_project/` (`ForgetfulPart`, a `Build123dNode`
declaring `<basepath>.txt` in `kept_artifacts()` and never publishing it)
and two tests in `tests/test_kept_artifact_currency.py`:
`test_a_kept_artifact_materialize_leaves_stale_is_refused` (in process)
and `test_the_build_of_such_a_leaf_ends_refused` (`machinome build` of a
copy of the project in a subprocess, timeout 60 s, expecting a failed exit
carrying the sentence).

Red, before any source edit (`fix1-red-bent-sheet.txt`,
`fix1-red-ocp8-local.txt`):

```
pinned: 2 failed, 6 passed in 63.13s
ocp8:   2 failed, 6 passed in 62.89s
  AssertionError: RuntimeError not raised
  AssertionError: the build of a leaf whose kept artifact its materialize leaves stale did not end within 60 s
```

`pgrep` after each run: no build process left. Green, after the hook
(`fix1-green-*.txt`):

```
pinned: 8 passed, 5 subtests passed in 8.91s   (the build test 5.88 s)
ocp8:   8 passed, 5 subtests passed in 8.34s   (the build test 5.53 s)
```

The core: `AbstractBaseNode._prepare` calls `self._materialized()` right
after `self.materialize(rendered)`; the node base's does nothing;
`BrepLeafNode._materialized` raises the `RuntimeError` of design.md for the
first kept path not current. Not covered: a fault in the core itself, the
planted fault of the review (the kept clause removed from
`_prepare_can_be_skipped`, the builder's kept), which skips the
preparation and so the hook; `test_a_lost_kept_artifact_makes_a_brep_leaf_unskippable`
catches that fault.

### 9.2 to 9.5

- 9.2 `HISTORY.rst`: "no other B-rep leaf keeps one", and the refusal named.
- 9.3 `FlatTest::test_each_fold_keeps_its_radius_and_its_direction`
  asserts the `BEND_UP` line on the plate's −X side and the `BEND_DOWN` line
  on its +X side, `90° R1` one text height from the first and `60° R4` from
  the second. Planted fault, the layers exchanged in `_write_flat`:
  `FlatTest` `1 failed, 4 passed`, that test (`fix3-planted-swap.txt`);
  reverted.
- 9.4 `HoodTest::test_the_flat_is_seen_from_above_not_mirrored`: in both
  modes the four `CUT` lines inside the opening's box, centred on
  (−31, 23), 83 × 76.5. Planted fault, the cut face mirrored about XZ in
  `_write_flat`: `HoodTest` `2 failed` subtests, this test in both modes and
  no other (`fix4-planted-mirror.txt`); reverted.
- 9.5 The module docstring and the class docstring of
  `machinome.node.build123d` say that defining a bent sheet subclass
  imports build123d at the class statement.

The touched modules after the fixes (`fixes-*.txt`; the bent-sheet,
kept-artifact, reach, members, kernel-free and sheet-leaf tests): ocp8
`100 passed, 2 skipped`; pinned `76 passed, 26 skipped`. Lint: 1323 lines,
as at the base; `machinome/node/base.py` 3 lines before and after.

### 9.6 The proofs on the final code

- Golden checks, pinned (`r-golden-*.txt`): `7 fixtures, 0 differences`
  and `7 fixtures, 77 values, 0 differences, 26 expected`, exit 0 each.
- The whole suite (`review-pinned.txt`, `review-ocp8.txt`, `.xml`):

  ```
  pinned: 1 failed, 5170 passed, 35 skipped, 55 warnings, 13730 subtests passed in 776.51s (0:12:56)
  ocp8:   17 failed, 5176 passed, 15 skipped, 51 warnings, 13796 subtests passed in 749.29s (0:12:29)
  ```

  Test by test against section 8's runs: 0 outcomes differ on either
  kernel; 3 tests only here, the ones this review added
  (`test_the_flat_is_seen_from_above_not_mirrored`, skipped on pinned with
  the reason naming the versions and passing on OCP 8, and the two
  kept-artifact refusal tests, passing on both).
- Lint: 1323 lines, as at the base.
- The strict docs build in `<scratch>/docs-venv`: `build succeeded`, no
  warning (`review-sphinx.txt`).

### 9.7 The archive

```
$ openspec validate bend-a-sheet --strict
Change 'bend-a-sheet' is valid
$ openspec archive bend-a-sheet -y
node-model MODIFIED failed for header "### Requirement: Each leaf type is one module under the node package" - current spec contains scenario(s) not present in the modified block: "Two types in one module stay distinct". ...
Aborted. No files were changed.
```

The delta had renamed that scenario "The types in one module stay
distinct" for its third type; its name was restored and its body kept
(departure 7). Then:

```
$ openspec archive bend-a-sheet -y
Totals: + 7, ~ 3, - 0, → 0
Specs updated successfully.
Change 'bend-a-sheet' archived as '2026-12-13-bend-a-sheet'.
$ openspec validate --specs --strict
Totals: 55 passed, 0 failed (55 items)
```

The new capability `bent-sheet-parts` makes 55 specs. ADR-204's change
link points at the archive. The implementation commit holds everything
since the planning commit ef955e8b, which is not amended; nothing is
pushed.

## Departures from the design

1. **The layers' colours are set by ezdxf**, not given to
   `ExportDXF.add_layer` as `ColorIndex` values: build123d 0.14 deprecates
   those (`DeprecationWarning: ExportDXF ColorIndex values are deprecated;
   use ColorLike values ...`, 96 warnings in the first OCP 8 run), and a
   true colour is not what the design asked for. The layers keep the
   indexes 7, 5, 1, 8, which the read-back test now checks. design.md
   Decision 6 revised in the implementation.
2. **A third roster test** (`test_node_root_exports_nothing.py`) gains the
   class; see 2.3. design.md Decision 7 notes it.
3. **The refusal reads OCP's version from `sys.modules`** instead of
   importing `OCP`, which `test_core_kernel_free` refuses in the build123d
   package (5.2).
4. **`ProjectBuildTest` removes `SOLID_BUILD_DIR`** from its subprocess's
   environment (6.1).
5. **The docs build ran in a throwaway environment** made from
   `docs/requirements.txt` alone, outside the bench (7.4); neither recorded
   environment was changed.
6. **Lint and the golden checks** were run as planned; the class-count
   docs test the design anticipated does not exist.
7. **The `node-model` delta keeps the scenario name** "Two types in one
   module stay distinct", its body naming the three types, so the archive
   drops no scenario (9.7).
