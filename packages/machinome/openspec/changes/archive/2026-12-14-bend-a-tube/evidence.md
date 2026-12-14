# Evidence: `bend-a-tube`

A standalone framework change. Bench `machinome/WTs/bend-a-tube`, branch
`bend-a-tube`, cut from 8baedf91 ("workflow: model-app-api — what the
Fender-Bender's app showed"). Planning commit d55327d9. Applied on
14 December 2026, tasks 1 to 6, up to the implementation checkpoint
(task 6.3), then reviewed by the orchestrator, validated in the composter
and closed the same day (sections 4.2, 6b to 9); everything since the
planning commit is uncommitted and unstaged until the orchestrator's
implementation commit.

`<bench>` is `/home/asa/devel/machinome/machinome/WTs/bend-a-tube`;
`<log>` is
`/tmp/claude-1000/-home-asa-devel-machinome/7ed30ec8-6e5b-44ea-a68b-212008e63da1/scratchpad/bend-a-tube-logs/`,
where every log, junit file, the hand build and the docs build named below
are kept, never in the bench. `<pinned>` is `<bench>/.venv/bin/python`;
`<ocp8>` is
`/home/asa/devel/machinome/machinome/WTs/ocp8-bend-a-tube/.venv/bin/python`,
a local environment with this bench's packages editable, used and never
modified. Every pytest run was from `<bench>/packages/machinome` (the
studio's from `<bench>/packages/machinome-studio`) with its interpreter's
`bin/` first on `PATH`, `-q -rs -p no:cacheprovider
--junitxml=<log>/<name>.xml`, one pytest process at a time.

## 1. Baseline

Task 1 was done before this agent started (1.1 to 1.3 by an earlier
agent, 1.4 by the orchestrator) and was not rerun; this section is written
from its records in `<log>`.

### 1.1 The base and the environments

```
$ git -C <bench> log --oneline -2
d55327d9 Propose bend-a-tube: a part bent from round tube, its solid swept from its centreline and its bend file read from it
8baedf91 workflow: model-app-api — what the Fender-Bender's app showed
```

The worktree was clean. Versions (`importlib.metadata`):

```
pinned: build123d 0.10.0, cadquery-ocp 7.8.1.1.post1, cadquery 2.7.0,   ezdxf 1.4.4
ocp8:   build123d 0.14.0, cadquery-ocp 8.0.1.1.0,     cadquery 2.9.0.dev0, ezdxf 1.4.5
```

(`<ocp8>`'s were read again at 4.3, the same.) The proposal-phase
measurements are design.md's and were not rerun: "The need, reproduced",
"The composter's hoop, measured on `<pinned>`", "Further measurements on
`<pinned>`" and "The name `adjust` in the catalogue" (1073 definitions
`def adjust(` in 638 files, none of them in a file naming `Build123d`).

### 1.2 The golden scripts, pinned, at the base

```
tests/brep_engine_golden.py --check    golden comparison: 7 fixtures, 0 differences                     exit 0
tests/leaf_contract_golden.py --check  golden comparison: 7 fixtures, 77 values, 0 differences, 26 expected   exit 0
```

(`1.2-golden-brep-base.txt`, `1.2-golden-leaf-base.txt`.)

### 1.3 The lint base

`<bench>/.venv/bin/flake8 --max-line-length=89
../machinome-node-build123d/machinome machinome/node/supported.py tests`:
1321 lines (`1.3-lint-base.txt`).

### 1.4 The whole core suite at the base

Run by the orchestrator (`base.txt`, `base.xml`): `2 failed, 5170 passed,
35 skipped, 13730 subtests passed in 918 s`. The two failures:

- `tests.test_layers.PageTest.test_x1_the_exported_page_shows_one_layer_through_its_own_app`:
  a Playwright timeout of 90 s waiting for the page;
- `tests.test_profile_documentation.ProfileDocumentationTest.test_released_status_changelog_and_history`:
  "current source" found in the status page.

A first attempt, kept as `base-emfile.txt`/`.xml`, is not a baseline: the
machine ran out of file descriptors while other sessions ran CAD (671
"Too many open files" lines).

## 2. Red first

### 2.1 and 2.2 The two projects

- `docs/howto/bent_tube/`: `pyproject.toml` (models `hoop` and
  `spreader`), `hoop.py` (`Hoop`, the stand hoop: legs 22.5° from vertical,
  bend radius 80 centred at z = 1020, feet at z = 10, 28 × 2 stock, its
  centreline drawn past the feet by `14 tan 22.5°` along each leg, its
  `adjust()` removing everything below z = 10 and boring each leg with a
  10 mm hole parallel to X at z = 60) and `spreader.py` (`Spreader`, a
  straight 1278 mm `Line` of 28 × 2 stock). Every name is imported from its
  module and every value is a module constant; machines are named by kind.
  `flake8` on the directory: clean.
- `tests/bent_tube_project/`: `pyproject.toml`, `__init__.py` and
  `tubes.py`: `OutOfPlaneUp` (a `FilletPolyline` `Wire`, +X then +Y then
  +Z, radius 20), `OutOfPlaneDown` (the same to −Z, given as the `Curve` of
  a `BuildLine`), `PlanarS` (+X, +Y, +X in one plane, given as the
  `BuildLine` builder), `UTurnThenUp` (a `JernArc` of 180° then a 90° arc
  out of its plane), `FineValues` (stock 21.3 × 2.6, runs 33.33333, radius
  12.3456, angle 37.123°), the refused results `ReturnsPart`,
  `ReturnsNone`, `ZeroDiameter`, `WallAsThickAsTheRadius`, `NotACurve` (a
  `Rectangle`), `TwoPaths`, `ClosedPath`, `SplinePath`, `Kinked`,
  `AtOutsideRadius` (radius 14 on a 28 tube), `UnderOutsideRadius` (10),
  `AdjustInThree` (a slab through both legs of a U), `AdjustToCurve`,
  `AdjustToNone`, and the fusion `TubeAndBlock` (`OutOfPlaneUp` with a
  CadQuery box crossing its first run).

### 2.3 `tests/test_bent_tube.py`, before any source edit (`2.3-red.txt`, `.xml`)

```
pinned: 40 failed, 4 passed, 4 warnings in 6.78s
```

The junit file lists the module's 36 test cases, every one failed. The
counts are pytest's with subtests: four tests hold two subtests each
(the node root's refusal, the out-of-plane signs, the two tight radii, the
two `adjust()` results that are not solids), whose eight subtests failed
and whose four parent entries are the "4 passed". The reasons, all the
names absent:

- 31 tests: `ImportError: cannot import name 'Build123dBentTubeNode' from
  'machinome.node.build123d'` (30 at the import of `tubes.py` or of the
  manual's `hoop.py`/`spreader.py`, and the subprocess test), and one
  `ImportError: cannot import name 'RoundTube'`;
- `test_both_names_are_in_the_build123d_row`: `'Build123dBentTubeNode' not
  found in ('Build123dNode', 'Build123dSheetNode',
  'Build123dBentSheetNode')`;
- `test_the_node_root_refuses_both_naming_their_module`: the root's
  refusal "cannot import name 'Build123dBentTubeNode' from
  'machinome.node'" does not name `machinome.node.build123d` (and the same
  for `RoundTube`);
- `ProjectBuildTest`: `machinome build` exits 1, its traceback ending in
  the same `ImportError` at `hoop.py` line 5.

### 2.4 The roster and extra tests (`2.4-red.txt`, `.xml`)

What changed in each, and why it is the roster moving:

- `tests/test_supported_node_types.py`: `NODE_TYPES['build123d']` gains
  `'Build123dBentTubeNode'` and `'RoundTube'`, and its comment says they
  joined the row with this change. The dictionary spells the table of
  supported node types, which the `node-model` delta changes.
- `tests/test_leaf_addresses.py`: `LEAF_MODULES['machinome.node.build123d']`
  gains the two names; the dictionary spells the `node-model` table "each
  leaf module and the names it defines".
- `tests/test_node_root_exports_nothing.py`: the list of the table's
  classes that were never names of the node root gains the two, with its
  comment; the former names and the count of nine former classes are
  unchanged.
- `tests/test_kernel_extras.py`: the `build123d` module's `require_extra`
  description gains `Build123dBentTubeNode` (design.md Decision 1).

Run against the unchanged table and description:

```
pinned: 7 failed, 62 passed, 274 subtests passed in 17.49s
```

- `TheTableTest::test_it_names_the_nine_node_types_and_their_classes`:
  the tuples differ by the two names;
- `TheTableTest::test_the_root_refuses_each_class_naming_its_module`, two
  subtests: `module 'machinome.node.build123d' has no attribute
  'Build123dBentTubeNode'` and `... 'RoundTube'`;
- `LeafAddressTest::test_every_leaf_is_defined_at_its_module`, two
  subtests: the same two `AttributeError`s;
- `TheRootResolvesNothingTest::test_the_table_lists_the_nine_classes_written_here`:
  the lists differ by the two names;
- `KernelRefusalTest::test_each_kernel_module_refuses_each_absent_kernel`:
  the refusal's description lacks `Build123dBentTubeNode`.

## 3. The node

- 3.1 `machinome/node/supported.py`: both names in the `build123d` row.
- 3.2 to 3.4 `packages/machinome-node-build123d/machinome/node/build123d.py`:
  the module docstring names the fourth node type and `RoundTube`; the
  `require_extra` description names `Build123dBentTubeNode`; a section "The
  bent tube" with `RoundTube`, `Build123dBentTubeNode` and private helpers
  (`_TANGENT_TOLERANCE`, `_TubeDevelopment`, `_qualified`, `_is_length`,
  `_size`, `_point`, `_tube_path`, `_bend_table`, `_bend_lines`,
  `_develop_tube`, `_write_bend_file`). build123d is imported inside
  `_develop_tube` only; the helpers it calls receive the module. The number
  rule is the bent sheet flat's `_note_number` with `_ANGLE_PLACES` and
  `_LENGTH_PLACES`, unchanged.
- Public names added: `Build123dBentTubeNode` and `RoundTube`, nothing
  else. `Build123dBentTubeNode`'s members: `render`, `validate`,
  `shape_from_rendered`, `materialize`, `kept_artifacts`, and the private
  `_developed`, which keeps `(rendered, development)` in the instance's
  `_bent_tube_development`. No `namespace`. `RoundTube`: `__slots__`, the
  keyword-only constructor and three read-only properties `centreline`,
  `outside_diameter`, `wall`.

### 3.5 Green (`3.5-first.txt`, `3.5-pinned.txt`, `3.5-related.txt`)

```
tests/test_bent_tube.py alone, pinned:  36 passed, 4 warnings, 35 subtests passed in 46.71s
```

The module with `test_bent_sheet`, `test_leaf_contract_reach`,
`test_node_root`, `test_node_root_exports_nothing`, `test_sheet_leaf`,
`test_kernel_extras`, `test_build123d_adapter`, `test_supported_node_types`
and `test_leaf_addresses`, pinned:

```
211 passed, 26 skipped, 4 warnings, 503 subtests passed in 107.74s
```

The 26 skips are `test_bent_sheet`'s folding tests, with the reason naming
the versions, as at the base. The slowest test is
`ProjectBuildTest::test_the_bend_file_is_kept_and_a_lost_one_written_again`,
40.8 s (four `machinome build --all` subprocesses). The four warnings are
build123d 0.10's own `DeprecationWarning`s at its import.

Also run, beyond the task: `test_core_kernel_free` and the leaf-contract
modules (`test_leaf_capability_set`, `test_leaf_contract_brep`,
`_members`, `_mesh`, `_reach`, `_recipe`, `_version`): `53 passed, 275
subtests passed`.

### 3.6 Lint (`3.6-lint.txt`)

The same command as 1.3: 1321 lines, equal line for line to 1.3's once
line numbers are stripped. `docs/howto/bent_tube` lints clean.

## 4. The proof

### 4.1 The golden scripts, pinned (`4.1-golden-brep.txt`, `4.1-golden-leaf.txt`)

Both exit 0 with the base's lines: `7 fixtures, 0 differences` and `7
fixtures, 77 values, 0 differences, 26 expected`.

### 4.2 The whole core suite

Run by the orchestrator on 14 December 2026, after the checkpoint and
before the closing, from `<bench>/packages/machinome` with `<bench>/.venv/bin`
first on `PATH`, `-q -rs -p no:cacheprovider --junitxml=<log>/after.xml`,
one pytest process, the machine otherwise quiet (`after.txt`, `after.xml`):

```
base (1.4): 2 failed, 5170 passed, 35 skipped, 13730 subtests passed in 918 s
after:      2 failed, 5206 passed, 35 skipped, 13827 subtests passed in 995 s
```

The two failures are the base's two, by name
(`tests.test_layers.PageTest.test_x1_the_exported_page_shows_one_layer_through_its_own_app`
and
`tests.test_profile_documentation.ProfileDocumentationTest.test_released_status_changelog_and_history`).
Compared test by test from the two junit files: the 36 tests of
`tests/test_bent_tube.py` are new and pass, no other test changed its
outcome and none disappeared. No "Too many open files". The run predates
the review's corrections; the suites that cover them were rerun after them
(section 6b).

### 4.3 On OCP 8 (`4.3-ocp8.txt`, `.xml`)

`<ocp8>`: build123d 0.14.0, cadquery-ocp 8.0.1.1.0, cadquery 2.9.0.dev0,
ezdxf 1.4.5; `machinome.node.build123d` resolves to this bench's
`packages/machinome-node-build123d/machinome/node/build123d.py`.

```
tests/test_bent_tube.py tests/test_bent_sheet.py:
67 passed, 2 skipped, 123 subtests passed in 79.93s
```

All 36 bent-tube tests pass, so the hoop's bend file is the same bytes as
on the declared kernel (`HoopTest::test_the_hoop_s_bend_file` and
`test_adjust_does_not_change_the_bend_file` compare it with the constant
`HOOP_BEND_FILE` on both kernels), as are every other file the tests
compare. `test_bent_sheet`: 31 passed (every folding test) and the 2
refusal tests skipped with "this environment has build123d's sheet-metal
operations; the refusal is tested where they are absent". No warning was
reported.

### 4.4 `machinome build` by hand (`4.4-<n>.log`, `hand-build/bent_tube/`)

A copy of `docs/howto/bent_tube/` at `<log>/hand-build/bent_tube`,
`<pinned>`'s `machinome build --all` there with `SOLID_BUILD_DIR` unset.
After each build, the `.brep`, `.stl` and `.bend.txt` under `_build/`
(size, and the mtime, which is the node's stamp, not the time of writing):

```
first build                          exit 0
  hoop/hoop-Hoop-d81d66462bf9.bend.txt                  104  01:37:55.668
  hoop/hoop-Hoop-d81d66462bf9.brep                   172124  01:37:55.668
  hoop/hoop-Hoop-d81d66462bf9.stl                   1443484  01:37:55.668
  spreader/spreader-Spreader-dd1c7f6857da.bend.txt       51  01:37:55.697
  spreader/spreader-Spreader-dd1c7f6857da.brep         2574  01:37:55.697
  spreader/spreader-Spreader-dd1c7f6857da.stl         50484  01:37:55.697
second build, nothing changed        exit 0   "Published artifacts are already current"
  the same six files, the same sizes and stamps
after `touch hoop.py`, a build        exit 0   "Published artifacts are already current"
  the same six files; the hoop's three stamped 01:48:54.624, the spreader's unchanged
both .bend.txt removed, a build       exit 0   the hoop and the spreader rendered again
  the same six files, the same sizes and stamps as before the removal
```

The bend files stay through a build after a source edit and come back
after their removal. The listing cannot show that the `.brep` and `.stl`
were not rewritten, since a file's mtime is its node's stamp;
`CurrencyTest::test_a_lost_bend_file_alone_comes_back` shows it by inode,
mtime and size. The two
bend files as written (`od -c`: ASCII, each line ending in `\n`, no `\r`):

```
Round tube 28 x 2 mm, cut length 2452.8 mm
feed 1132.152, rotation 0, bend 135, radius 80
feed 1132.152
```

```
Round tube 28 x 2 mm, cut length 1278 mm
feed 1278
```

## 5. Manual, skill and records

- 5.1 `docs/howto/tube-parts.rst`, "Bend a part from tube", `.. needs::
  build123d`, in design.md Decision 10's order: what a bent tube is and its
  status; "Write the centreline and the stock" (`hoop.py` by
  `.. literalinclude::`); "Trim and drill it in `adjust()`"; "A straight
  tube" (`spreader.py`); "The bend file" (its lines, the rotation's sign,
  the number rule, `bend_file, = hoop.kept_artifacts()`); "What is
  refused, and what is not checked", ending with what is deliberately not
  covered. `docs/index.rst` lists it after `howto/sheet-parts`.
  `docs/howto/backends.rst`: the row and "defines four classes".
  `docs/reference/api.rst`: the autoclass of `Build123dBentTubeNode` with
  `render` and `kept_artifacts`, and of `RoundTube`, after the bent sheet.
  `docs/_ext/manual_extras.toml`: the `build123d` line names
  `Build123dBentTubeNode`. `docs/project/status.rst`: not edited.
- 5.2 `docs/project/changelog.rst` and `HISTORY.rst`: one `Unreleased`
  bullet each, after `keep-the-cut-file`'s; the history bullet names the
  change. No test refused either.
- 5.3 The public-contract skill
  (`packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md`):
  the import line gains `Build123dBentTubeNode, RoundTube`; the node-kinds
  table a row; a bullet with `RoundTube`, `adjust()`, the refusals and the
  bend file; the instance-surface line `bend_file, =
  node.kept_artifacts()`; the build-directory line `.bend.txt`.
- 5.4 The docs build in a throwaway environment, because `<pinned>` lacks
  `sphinx_rtd_theme`: `uv venv <log>/docs-venv`, then `uv pip install
  --python <log>/docs-venv/bin/python -r docs/requirements.txt` (Sphinx
  9.0.4, sphinx_rtd_theme 3.1.0); then, from `<bench>/packages/machinome`,
  `<log>/docs-venv/bin/python -m sphinx -b html -n -W --keep-going -E docs
  <log>/html`: `build succeeded`, exit 0, no warning (`5.4-sphinx.txt`).
  `docs/conf.py` puts the bench's packages on the path itself; nothing was
  installed into `<pinned>` or `<ocp8>`. The new page was read once in the
  built HTML as a reader.
- Docs tests on pinned (`5.4-docs-tests.txt`; `test_docs_structure`,
  `test_release_records`, `test_manual_extras`, `test_profile_documentation`,
  `test_tutorial_counter`): `1 failed, 80 passed, 6869 subtests passed in
  64.51s`, the failure the base's
  `test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`.
- The studio's tests of the skill (`5.4-studio-tests.txt`;
  `test_runtime_profiles`, `test_scoped_tools`, `test_state_color_contract`,
  `test_frame_precision_contract`): `39 passed, 70 subtests passed`.

## 6. Validation and the checkpoint

- 6.1 `openspec validate bend-a-tube --strict`: `Change 'bend-a-tube' is
  valid`.
- 6.2 `git -C <bench> status --short`:

  ```
   M HISTORY.rst
   M packages/machinome-node-build123d/machinome/node/build123d.py
   M packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md
   M packages/machinome/docs/_ext/manual_extras.toml
   M packages/machinome/docs/howto/backends.rst
   M packages/machinome/docs/index.rst
   M packages/machinome/docs/project/changelog.rst
   M packages/machinome/docs/reference/api.rst
   M packages/machinome/machinome/node/supported.py
   M packages/machinome/openspec/changes/bend-a-tube/tasks.md
   M packages/machinome/tests/test_kernel_extras.py
   M packages/machinome/tests/test_leaf_addresses.py
   M packages/machinome/tests/test_node_root_exports_nothing.py
   M packages/machinome/tests/test_supported_node_types.py
  ?? packages/machinome/docs/howto/bent_tube/
  ?? packages/machinome/docs/howto/tube-parts.rst
  ?? packages/machinome/openspec/changes/bend-a-tube/evidence.md
  ?? packages/machinome/tests/bent_tube_project/
  ?? packages/machinome/tests/test_bent_tube.py
  ```

  No `pyproject.toml` of a package, no `uv.lock`. (`HISTORY.rst` at the
  repository root is the file `packages/machinome/HISTORY.rst` links to.)
  Every changed and new file, this change's directory included, grepped
  case-insensitively for the proprietary design's names and model numbers:
  no match.
- 6.3 Stopped here. Not done: the whole core suite (4.2, the
  orchestrator's), the validation in the originating project (7), the ADR
  (8), the archive and the implementation commit (9).

## 6b. The orchestrator's review at the checkpoint

Run by the orchestrator on 14 December 2026, after the checkpoint and
before the closing; its scripts and outputs are in `<log>`.

### Planted faults (`review-plant-faults.py`, `review-plant-faults.txt`)

Fifteen faults and one control, a comment only, were planted one at a time
in `packages/machinome-node-build123d/machinome/node/build123d.py`, the
source restored after each (the script ends `restored True`), and
`tests/test_bent_tube.py` run on `<pinned>` with `-x`, so a fault's counts
stop at its first failure.

- The control: `36 passed, 4 warnings, 35 subtests passed`, as it must.
- Caught, 13: the rotation's sign flipped; the cut length without the
  arcs; a bend radius equal to the outside radius admitted; the feed not
  reset after a bend; any kink admitted; a wall equal to the radius
  admitted; angles written to three decimals; `adjust()` allowed several
  solids; the shape being the stock and not what `adjust()` returned; the
  bend angle taken from the chord; the bend file not declared as kept; a
  closed path admitted; two paths admitted.
- Survived, 2: the bend plane taken from the arc's end tangent instead of
  the direction to its centre (in theory undefined at 180°), and a
  rotation of −180 not folded to 180.

Both survivors were then tried (`probe_mirror.py`) on mirrored U bends and
S bends, on `<pinned>` and on `<ocp8>`: on every shape tried the faulty
code and the code as written give the same table. They are equivalent on
every shape found, and the two lines are defensive; no test was added and
the code was left as written.

### The table reader on awkward centrelines (`probe_orient.py`)

On both kernels: a line drawn backwards, edges given out of order, a bend
out of the first bend's plane, an ellipse, a helix, an arc alone. Each gave
the right table or one of the design's refusals.

### A tube that crosses itself is not refused (`probe_cross.py`)

A planar centreline of 28 × 2 stock: 300 mm along +X to the origin, a loop
of 270° at radius 40 about (0, 40), then 300 mm along −Y, which crosses the
first run at (−40, 0). On build123d 0.10.0 (OCP 7.8) and on 0.14.0 (OCP 8.0)
alike `sweep` returns 1 solid, `is_valid` true, volume 123301.795 mm³ where
the section's area times the centreline's length is 128810.857 mm³. So the
sweep's refusal ("not one valid solid") is not reached by a tube that
crosses itself, and no input was found that reaches either of its two
branches after the earlier checks (departure 8). The suffix ": the
centreline brings the tube through itself." named a cause the measurement
contradicts, and design.md had marked it *inferred*.

### What followed

Within the design's own intent (its Risks already left clearance to the
project), on the orchestrator's instruction:

- The two messages lost the causal suffix and say only what was found:
  `f'{label}: its swept tube is {solids} solids, not one.'` and
  `f'{label}: its swept tube is not a valid solid.'`; the name
  `through_itself` is gone. Nothing else in the source changed. The class
  docstring never said that a tube through itself is refused ("a sweep
  build123d cannot make, or that is not one valid solid") and was left as
  it is. No test pinned the suffix, and none was added: no input reaches
  the two branches.
- design.md: Decision 3's bullet on the sweep and the Risks entry "A tube
  passing through itself away from a bend" state the measurement and the
  messages as they now are.
- The spec delta `bent-tube-parts`, "A tube no bender can make is
  refused": its closing paragraph gains that a tube whose runs cross each
  other away from a bend is not refused, build123d sweeping it into one
  valid solid, and that crossing and clearance are the project's to test.
- `docs/howto/tube-parts.rst`, in place, from the review and from what the
  composter found (section 7): a tube whose runs cross is not caught;
  the bend file carries nothing `adjust()` makes; a part added in
  `adjust()` gets no cut file of its own; solid bar is not tube. The
  public-contract skill states neither that a crossing tube is refused nor
  anything about the bend file these facts contradict, and was not edited.

### The proof after the corrections

Run at the closing, on the corrected source and page, one process at a
time, in `<log>`:

```
tests/test_bent_tube.py tests/test_bent_sheet.py
  pinned (close-pinned.txt, .xml):  43 passed, 26 skipped, 4 warnings, 64 subtests passed in 46.28s
  ocp8   (close-ocp8.txt, .xml):    67 passed, 2 skipped, 123 subtests passed in 73.45s
```

The 26 skips on `<pinned>` are `test_bent_sheet`'s folding tests and the
2 on `<ocp8>` its refusal tests, each with the reason naming the
environment, as at 3.5 and 4.3; all 36 bent-tube tests pass on both. No
"Too many open files".

- Lint, the command of 1.3 (`close-lint.txt`): 1321 lines, equal line for
  line to 1.3's once line numbers are stripped; `docs/howto/bent_tube`
  clean.
- The docs build as 5.4 ran it, in `<log>/docs-venv`
  (`close-sphinx.txt`): `build succeeded`, exit 0, no warning.
- `tests/test_docs_structure.py`, `tests/test_release_records.py`,
  `tests/test_manual_extras.py` on `<pinned>` (`close-docs-tests.txt`):
  `76 passed, 6869 subtests passed in 9.18s`.
- The studio's tests of the skill were not rerun: the skill was not
  changed.
- The whole core suite was not rerun by this agent; the orchestrator runs
  it after the closing.

## 7. Validation in the originating project

The composter (`/home/asa/devel/machinome/projects/composter/`, its own
repository, commits `da1a933` and `a4b56f9` on `15d17b8`..`5e5c9af`) was
built against this bench by a separate agent the orchestrator launched,
through `<ocp8>` (build123d 0.14.0 on OCP 8.0.1.1, this bench's packages
editable), the environment its bent sheets need. Its record of the node in
use is `docs/framework-findings.md`, entries 7 to 16, in that repository.

### The tube parts

All `Build123dBentTubeNode`: the two stand hoops (one class, one artifact:
28 × 2 stock, one bend of 135° at centreline radius 80, the feet cut
horizontal and each leg bored across for its crush sleeve in `adjust()`),
the fixed axle, the rear spreader, the four crush sleeves, the two
stationary thrust spacers and the parking pin's guide. All built at the
first attempt, and again at 125 and 400 litres and with the axle raised.
The rotor centre tube task 7.1 names is not among them: it is the drum's
part, written as a `Build123dNode` in the project's first stage, before
this node existed (the orchestrator read `composter/rotor.py`,
`CentreTube`), and the second stage was told not to change the drum. It has
no bend file.

The bend files as `machinome build` wrote them (after the build's sweep the
build directory holds these six `.bend.txt` and 30 `.dxf`). The hoop's,
verbatim, byte for byte the one in this change's spec and tests:

```
Round tube 28 x 2 mm, cut length 2452.8 mm
feed 1132.152, rotation 0, bend 135, radius 80
feed 1132.152
```

The straight tubes', each two lines:

| Part | Bend file |
|---|---|
| Fixed axle | `Round tube 35 x 4 mm, cut length 1300 mm` / `feed 1300` |
| Rear spreader | `Round tube 28 x 2 mm, cut length 1268 mm` / `feed 1268` |
| Crush sleeve | `Round tube 18 x 2 mm, cut length 28 mm` / `feed 28` |
| Thrust spacer | `Round tube 50 x 6 mm, cut length 29.141 mm` / `feed 29.141` |
| Pin guide | `Round tube 28 x 6.5 mm, cut length 68.141 mm` / `feed 68.141` |

### Against the composter's regression table

- Foot centre spacing 1009.89: the model 1009.894, measured on the built
  hoop 1009.893.
- Each leg to tangent 1126.35: the model 1126.353; the file's feed is that
  plus the 5.799 drawn past the foot.
- Ideal tube blank 2441.20: the file's cut length 2452.8 less twice 5.799.
- Tie hole pitch 968.47.
- Rear tube effective span 1278: the spreader tube 1268 between two 5 mm
  plug flanges.
- Each stationary spacer 30.14: the tube 29.141 and a 1.0 shim pack.
- Measured on the built hoop: the feet at z = 10.000, each foot's cut end
  an ellipse 28 × 30.31, the crown's top at 1114, the legs 22.5000° from
  vertical.

### The project's suite

Rerun by the orchestrator: `env -C <project> <ocp8>/machinome test
composter/composter.py --no-verdict-store`: `51 passed, 0 failed` in 372 s
(`composter-suite.txt`), 28 of them the drum's, unchanged from before the
stand. The tests read the bend files from the build through
`kept_artifacts()` and check each line against the model's parameters and
the project's formulas, and they cover the swept clearance of the drum
against every stationary part.

### What the node could not say (the project's findings 8 to 13)

- The bend file's cut length includes the stock drawn past a cut, and the
  file does not say how much: it differs from a drawing's blank by
  `2 r_t tan β`. The manual says so; the file does not.
- The bend file carries nothing `adjust()` makes: not the angle of the end
  cuts (22.5° off square), not where the cross bores are along the tube.
  By design; a fabricator measures them off the solid.
- A solid bar cannot be written: a `wall` equal to the radius is refused
  (`... returned a RoundTube whose wall, 6, is not thinner than its outside
  radius, 6: a tube's wall is less than half its outside diameter.`); the
  message is exact and does not say what to write for bar.
- A plate fused onto the tube in `adjust()` builds, keeps the bend file and
  has no cut file, and nothing says so. The project keeps each welded part
  its own node in an assembly.
- The node offers no point or frame of its centreline (the ends, the
  tangent points, a station along the tube): parts welded to the tube are
  placed from the same formulas that drew it.
- The kink refusal's message holds a degree sign, which is not ASCII (the
  bend file itself is ASCII).

### The orchestrator's disposition

None of these needs a change to this design. The first four became
sentences of the manual page (section 6b, "What followed"): what the file
does not carry, that solid bar is not tube, that a part added in
`adjust()` has no cut file of its own; the first was already there.
Reading a centreline's points, the end cuts and bores in the file, and bar
stock are findings for `workflow/warts.md`, recorded on main by the
orchestrator, not part of this change.

## 8. The ADR and the architecture

- The highest number under `docs/adrs/` was 204, and no record named
  ADR-205. `docs/adrs/NODE/ADR-205-a-bent-tube-is-authored-as-its-centreline-and-stock.md`,
  in ADR-204's form: the composter's hoop and straight tubes as context and
  why the bent sheet node does not serve; the decision as implemented
  (design.md Decision 10's list); the rejected recogniser of finished
  solids; the consequences, the crossing tube and what the composter found
  the node cannot say included; the link to the archived change. Indexed
  in `docs/adrs/README.md` after ADR-204's line.
- `docs/architecture.md`: the paragraph on parts from stock that names the
  bent sheet and ADR-204 gains the bent tube and ADR-205; the sentence on
  a sheet leaf's DXF as a kept artifact names the bent sheet's flat and the
  bent tube's bend file beside it.
- The only test reading the ADR directory,
  `tests/test_node_root_exports_nothing.py` (it excludes `docs/adrs` from
  its scan), on `<pinned>` (`close-adr-tests.txt`): `22 passed, 111
  subtests passed in 13.26s`. No test pins the index or the architecture
  text.

## 9. Records closing

Tasks 9.1 and 9.2 were ticked before the archive, which refuses
unfinished tasks, as `bend-a-sheet` ticked its closing tasks.

```
$ openspec validate bend-a-tube --strict
Change 'bend-a-tube' is valid
$ openspec archive bend-a-tube -y
...
Totals: + 6, ~ 2, - 0, → 0
Specs updated successfully.
Change 'bend-a-tube' archived as '2026-12-14-bend-a-tube'.
$ openspec validate --specs --strict
Totals: 56 passed, 0 failed (56 items)
```

The new capability `bent-tube-parts` makes 56 specs; its synced spec's
`Purpose: TBD` was replaced with what the capability is for before the
last validation. ADR-205's change link resolves to
`openspec/changes/archive/2026-12-14-bend-a-tube/`, and this file travelled
with it. The implementation commit is the orchestrator's, holding
everything since the planning commit d55327d9, which is not amended;
nothing is committed, staged or pushed by this agent.

### The whole core suite on the closed state

Run by the orchestrator after the closing, on `<pinned>`, with the
command of 1.4 (`final.txt`, `final.xml`): `2 failed, 5206 passed, 35
skipped, 55 warnings, 13827 subtests passed in 928.40s`. Compared test by
test from the junit files: against the base, 36 new tests, all of
`tests/test_bent_tube.py` and all passing, none gone, none with another
outcome; against the run of 4.2, no difference at all. The two failures
are the base's two. No "Too many open files".

### At integration

While this change was closed, main gained `write-a-unit-as-a-label`
(`a9426801`), which took ADR-205. On the pilot's direction of 14 December
2026 the branch was integrated by a merge commit onto main, in which this
change's record became ADR-206
(`docs/adrs/NODE/ADR-206-a-bent-tube-is-authored-as-its-centreline-and-stock.md`,
its index line and the two mentions in `docs/architecture.md`), and the two
textual conflicts (`docs/adrs/README.md`, the synced
`openspec/specs/user-documentation/spec.md`) kept both sides. Where the
sections above say ADR-205 they record the number as it was written on the
branch.

On the merged tree, before the merge was committed, on `<pinned>`:
`openspec validate --specs --strict`, `57 passed, 0 failed`; the whole core
suite (`merged.txt`, `merged.xml`), `2 failed, 5243 passed, 35 skipped,
13962 subtests passed in 940.19s`, the two failures the base's two, and
against the branch's last run no test gone, none with another outcome, and
37 new tests, main's own, all passing. Main gained one more commit during
that run, a note in the studio's `workflow/warts.md` (`4fdaee5e`); the
merge was made onto it with the same resolution, its tree the tested one
plus that note, and the suite was not run again.

## Departures from and additions to the design

1. **Edges, joints and bends are counted from 1** in the refusals ("edge 1
   from its start", "between edges 1 and 2", "bend 1"); the design did not
   say.
2. **The centreline is checked in one pass from its start**: for each edge
   in turn its kind, then its joint with the edge before it, then, for an
   arc, its radius; so the first fault met from the start is the one
   reported. The path's count of wires and closure are checked first.
3. **A joint's turn is `atan2(|a × b|, a · b)`** of the two unit tangents,
   well conditioned at the 1 × 10⁻⁶ rad tolerance, where `acos` of the dot
   product is not.
4. **A rotation that rounds to −180 is written 180**, keeping it in
   (−180, 180] whichever side of the plane the kernel's noise puts the
   cross product of two opposite normals (the planar S).
5. **The kink's point is written `(x, y, z)`**, each coordinate by the
   length rule; a size in a size or wall refusal is written by the length
   rule when it is a number and as its `repr` otherwise.
6. **`adjust()`'s result is admitted** when it is a build123d `Part` or
   `Solid`, a `Compound` of exactly that type, or a `BuildPart` whose part
   is one of those. build123d's `Curve` and `Sketch` are `Compound`
   subclasses, so "a `Compound`" is the class itself, so that a returned
   curve is refused by type ("returned build123d.objects_curve.Line")
   rather than as "0 solids". A part with no shape (`wrapped` None) counts
   0 solids.
7. **`adjust()`'s result is not checked for validity**, only for one solid,
   as Decision 4 states; the stock is checked for both, as Decision 3
   states.
8. **The refusal of a sweep that is not one valid solid has no test.** No
   shape was found that reaches it once the bend radius is checked: a path
   whose runs cross (`FilletPolyline` through (0,0,0), (100,0,0),
   (100,60,0), (50,60,0), (50,−50,0), radius 20, 28 × 2 stock) sweeps into
   one solid build123d 0.10 calls valid. The branch is reached by no test.
   The orchestrator's review measured the same on both kernels, and the
   design's *inferred* cause was removed from the messages (section 6b).
9. **Tests beyond Decision 9's list**: `RoundTube` read-only and its sizes
   keyword-only; `render()`'s `NotImplementedError` naming `RoundTube`;
   the hoop's `shape()` volume equal to its `adjust()` result's (the
   `brep-geometry` scenario); the whole bend file of `OutOfPlaneUp`; the
   180° bend's plane shown through the rotation of a bend after it
   (`UTurnThenUp`: rotation 90); every number of the bend files matching
   `-?\d+(\.\d*[1-9])?`; `adjust()` returning `None` (the spec's scenario
   names it). The ideal hoop (feet at z = 10) and the hoop without
   `adjust()` are two classes the test module defines from the manual's
   constants and `Hoop.render`, so the manual's file stays one class.
10. **The centreline of `OutOfPlaneDown` is a `Curve` and `PlanarS`'s the
    `BuildLine` builder**, so the four accepted forms (`Wire`, `Edge`,
    `Curve`, builder) are each built by a test.
11. **The docs build ran in a throwaway environment** made from
    `docs/requirements.txt` alone (5.4), as the bent sheet's did.
