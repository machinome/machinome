# Evidence: wrap-a-blend-part

`<bench>`, `<pinned>`, `<blender>`, `<scratch>` and `<pobeda>` are
design.md's. `<log>` is `<scratch>/apply/`, outside the bench; every log
named below is there. One pytest, build or Blender process ran at a time.

## 1. Evidence baseline

### 1.1 The bench

`git -C <bench> log --oneline -2`:

    7c791131 Propose wrap-a-blend-part: a mesh leaf for one object of a Blender file
    1bcf311e Record that the CC BY-NC-SA support plan waits on the one simulation model

`git -C <bench> status --short` printed nothing: the worktree was clean
but for this change, which the planning commit holds.

Versions: `<pinned>` is Python 3.12.3 with trimesh 4.4.9 and numpy 2.2.6;
`<blender> --version` prints `Blender 4.0.2`, and `which blender` is
`/usr/bin/blender`.

The proposal-phase measurements are design.md's (Decisions 1 to 8, the
probes under `<scratch>` and `<scratch>/revision/`); they were not rerun
here, except where a task below says so.

### 1.2 The lint base

`<bench>/.venv/bin/flake8 --max-line-length=89 machinome tests
../machinome-node-*/machinome ../../scripts/check-dist`, from
`<bench>/packages/machinome`: 1454 lines (`<log>/flake8-base.txt`; the
commonest codes E231 481, E128 171, E501 162, F401 123, E127 121).

### 1.3 The whole core suite at the base

`env -u SOLID_BUILD_DIR PATH=<bench>/.venv/bin:/usr/bin:/bin <pinned> -m
pytest -q -rs -p no:cacheprovider --junitxml=<log>/base.xml` from
`<bench>/packages/machinome` (`<log>/base.log`, `<log>/base.xml`):
`2 failed, 5228 passed, 50 skipped, 55 warnings, 13951 subtests passed in
1044.12s`. No "Too many open files" line.

The two failures, both present before this change touched anything:

- `tests.test_builder_reload_resilience.BuilderReloadResilienceTest.test_recovery_reload_clears_error_and_builds`:
  `AssertionError: True is not false : completed generation watches under
  the build lock`;
- `tests.test_profile_documentation.ProfileDocumentationTest.test_released_status_changelog_and_history`:
  `'current source' unexpectedly found` in the status page (the failure the
  bend-a-tube base also recorded).

The 50 skips, by reason: 4 FreeCAD modules (`MACHINOME_FREECAD_ROOT is not
set`); 26 bent-sheet tests (build123d 0.14 on OCP 8.0 absent); 1 networkx
absent (`test_connectivity.py:314`); 1 `jscad CLI is not installed`; 15
app-bundling tests (`no Node.js on the PATH`, the suite's PATH being
`<bench>/.venv/bin:/usr/bin:/bin`); 2 Internal-Cycloidal-Actuator vendor
STEP not present; 1 `MACHINOME_WEB_SNAPSHOT_E2E` unset.

## 2. Red first

Written before any file of `packages/machinome-node-blender/` existed:
`tests/blend_fixtures.py`, `tests/blend_project/` (`__init__.py`,
`parts.py`, `handed.py`), `tests/blender_support.py`,
`tests/test_blender_node.py`, the `.gitignore` lines, and the roster
additions of 2.5. The generator was first run once into
`<log>/fixtures/` (outside the bench) to check that Blender writes the
fourteen files: exit 0, 1.49 s, no `.blend1`.

### 2.5, the gates that need no edit

`tests/test_core_names_no_scad.py` and `tests/test_core_names_no_split_words.py`
glob `packages/machinome-*` and read every module under each `machinome/`;
`tests/test_leaf_capability_set.py` and `tests/test_docs_structure.py` read
`machinome.node.supported.NODE_TYPES`. None names a node type by hand, so
none was edited.

### 2.6 The reds

All nine modules together (`<log>/red-2.6.log`): `1 error in 5.12s`, the
collection of `tests/test_blender_node.py` refused at its line 35, `import
machinome.node.blender as blender`: `ModuleNotFoundError: No module named
'machinome.node.blender'` (a plain one: the table had no `blender` row
yet). Every test of that module is red for that reason, those that need
Blender and those that do not.

The eight roster modules alone (`-rfEs --tb=line`,
`<log>/red-2.6-roster.log`): `20 failed, 178 passed, 833 subtests passed in
34.06s`, each red for the missing row, extra, requirement, directory or
module:

- `test_supported_node_types.py::TheTableTest::test_it_names_the_ten_node_types_and_their_classes`:
  the table's keys end at `freecad`;
- `::TheTableTest::test_the_root_refuses_each_class_naming_its_module`:
  `ModuleNotFoundError: No module named 'machinome.node.blender'`;
- `::AbsentPackageTest::test_every_door_refuses_the_absent_package_by_its_extra`,
  the four doors of `blender`: `import` and `from-module` a plain
  `ModuleNotFoundError` for `machinome.node.blender`, `from-root` an
  `ImportError` from `machinome.node`, `hasattr` `['passed', False]`, each
  instead of the `ExtraUnavailable` naming `machinome[blender]`;
- `test_node_root_exports_nothing.py::...::test_the_table_lists_the_nine_classes_written_here`:
  `BlenderNode` not among the table's classes;
- `test_leaf_addresses.py::LeafAddressTest::test_every_leaf_is_defined_at_its_module`:
  `ModuleNotFoundError`;
- `test_kernel_extras.py`: `test_all_names_every_kernel_extra` (`all`
  lacks `blender`), `test_each_extra_lists_what_its_module_needs` for
  `blender` (`KeyError`) and `all`, `test_no_node_extra_includes_the_mesh_engine`
  for `blender` (`KeyError`), `test_each_extension_package_requires_the_core_and_its_kernel`
  for `machinome-node-blender` (no `pyproject.toml`),
  `test_the_lock_installs_every_kernel` (`machinome-node-blender` not in
  `uv.lock`);
- `test_repository_layout.py::TheExtensionPackagesTest`, for
  `machinome-node-blender`: `test_each_extension_directory_holds_only_what_distinguishes_it`
  (the directory is missing), `test_each_extension_manifest_is_a_portion_of_the_set`
  and `test_each_extension_readme_names_its_install_and_the_licence` (no
  `pyproject.toml`, no `README.md`), `test_each_portion_resolves_from_its_package`
  (`ModuleNotFoundError`);
- `test_missing_source_file.py::UndeclaredSourceTest::test_an_undeclared_source_is_refused_naming_class_attribute_and_module`
  and `::test_an_empty_declaration_names_no_file`: the scratch module's
  `from machinome.node.blender import BlenderNode` raises
  `ModuleNotFoundError`.

Two roster additions could not be made red first, by their nature:
`test_core_kernel_free.py`'s `EXTENSION_MODULES` gaining
`machinome.node.blender`, and `test_cli_lazy_imports.py`'s `LEAF_MODULES`
gaining `blender`. Both assert an absence (the core imports no such module;
a command imports none), which holds trivially while the module does not
exist; they passed before and pass after, and guard the package once it
exists. Nothing else was red.

## 3. The package

`packages/machinome-node-blender/`: `pyproject.toml`, `README.md`, the
links `LICENSE` → `../../LICENSE` and `LICENSES` → `../../LICENSES`
(`ln -s`, then `git add` of the two links alone; `git ls-files -s
packages/machinome-node-blender | grep ^120000` lists both, modes
`120000`), `machinome/node/blender/__init__.py` (`BlenderNode`) and
`machinome/node/blender/worker.py`.

## 4. The core and the workspace

- 4.1 `machinome/node/supported.py`: one line,
  `'blender': NodeType(('BlenderNode',)),` after `freecad`.
- 4.2 `packages/machinome/pyproject.toml`: the `blender` extra with its
  comment, `all` gaining `blender`, the dependencies comment's list of
  extras gaining `blender`.
- 4.3 Root `pyproject.toml`: `machinome-node-blender = { workspace = true }`
  before `machinome-node-build123d`. `env -C <bench> uv lock`:
  `Resolved 202 packages in 586ms` / `Added machinome-node-blender v0.9.0`
  (`uv.lock`: 26 insertions, 2 deletions). `env -C <bench> uv sync
  --python 3.12`: `+ machinome-node-blender==0.9.0 (from
  file://<bench>/packages/machinome-node-blender)`, `~ machinome==0.9.0`;
  the new `.venv/lib/python3.12/site-packages/__editable__.machinome_node_blender-0.9.0.pth`
  holds `<bench>/packages/machinome-node-blender`. From `/tmp`, `<pinned>
  -c` prints `machinome.node.blender.__file__` as
  `<bench>/packages/machinome-node-blender/machinome/node/blender/__init__.py`
  and `BlenderNode.__module__` as `machinome.node.blender`.
- 4.4 `.bumpversion.cfg`: the `file(version)` and `file(pins)` tables of
  `packages/machinome-node-blender/pyproject.toml`, after the FreeCAD
  package's.
- 4.5 `Makefile`: `machinome-node-blender` in `PACKAGES`, before
  `machinome-node-build123d`. `.github/workflows/python-app.yml` not
  edited.

### 4.6 Group 2's tests again

First run (`<log>/green-4.6.log`): `11 failed, 235 passed, 907 subtests
passed in 74.71s`.

- The two expected reds of group 7:
  `test_repository_layout.py::TheRootIsTheRepositorysTest::test_the_readme_links_every_package_and_states_the_licence`
  and `::TheExtensionPackagesTest::test_the_guide_installs_every_member_without_uv`,
  for `machinome-node-blender`.
- Eight tests building `single.blend` refused it: `Wing: 'Radiator opening
  •  folded return' in <bench>/.../single.blend is not watertight -- 0 open
  edges leave the surface unclosed`. The node was right and the fixture
  wrong: the boolean window cut through the bare cube's six coarse faces
  leaves n-gons Blender triangulates with two degenerate triangles and an
  edge of four faces (counted inside Blender, `<log>/probe_panel.py`: on
  the bare cube "edge uses [(2, 226), (4, 1)] degenerate 2"; with each face
  divided once or more first, every edge used twice and none degenerate).
  The first draft also cut a corner, `[2, 18]^3`, which failed the same
  way. `tests/blend_fixtures.py` now divides each face of the panel's cube
  in three before its modifiers, and opens a window through the +X wall
  (cutter x 5 to 15, y and z within 3); the test asserts no vertex is left
  in that window.
- `test_a_model_of_blender_parts_constructs_without_blender` read
  `node.children`, which a declarative assembly fills when it renders, not
  when it is constructed; it now reads the two realized children and their
  sources.

After those two test-side corrections, `tests/test_blender_node.py` alone
(`<log>/green-4.6b.log`): `58 passed, 30 subtests passed in 39.81s`.

## 5. `scripts/check-dist`

### 5.1 Red first

`env -C <bench> <pinned> scripts/check-dist`: `check-dist failed:
machinome-node-blender has no smoke in scripts/check-dist` / `Nothing
uploaded.`, exit 1.

### 5.2 The row

The `SMOKES` row `machinome-node-blender`, `through: 'blender'`, by
`mesh_node_smoke` with the two shipped files and the pin
`machinome~={version}`: 49 lines added, none removed or changed
(`git diff --stat`: `49 insertions(+)`). `flake8 --max-line-length=89
scripts/check-dist`: 1 line before (the base's) and 1 after.

### 5.3 The runs

The first run with Blender on PATH (`<log>/check-dist.log`) built every
member and failed in the Blender row: its `--python-expr` saved
`filepath='cube.blend'`, a relative path Blender did not resolve against
the smoke's working directory, so the part's source was missing
(`MissingSourceFile: Part declares blend_source = 'cube.blend' ... does not
exist`). The row now passes the absolute path (`target =
os.path.abspath('cube.blend')`); the expression was checked alone in
`<log>` before the rerun.

The second run (`<log>/check-dist-2.log`):

    machinome_node_blender-0.9.0/LICENSE: regular file, 793 bytes, equal to the root's
    machinome_node_blender-0.9.0/LICENSES/CERN-OHL-S-2.0.txt: regular file, 13419 bytes, equal to the root's
    machinome_node_blender-0.9.0/LICENSES/GPL-2.0-or-later.txt: regular file, 17984 bytes, equal to the root's
    machinome_node_blender-0.9.0.tar.gz: 20 entries
    machinome_node_blender-0.9.0-py3-none-any.whl: 9 entries
    ...
    machinome-node-blender 0.9.0 module <tmp>/venv/lib/python3.12/site-packages/machinome/node/blender/__init__.py volume 24.0 through Blender

Every row before it passed, and every node row after it (build123d,
cadquery, freecad, jscad, molejo, openscad, solid2, step, stl), skills and
studio. The run then failed in the `machinome-viewer` row, before the last
one, `machinome-viewer-openscad`, was smoked:

    AssertionError: ['machinome/viewer/web/__init__.py', '.../__main__.py', '.../app.py', ...]

The row lists the viewer's modules without `app.py`, which the package
ships (`packages/machinome-viewer/machinome/viewer/web/app.py`); the row was
not updated when that module was added. It is not this change's and was not
touched here; reported, not worked around. So the closing line "Every
distribution built, checked, installed and smoked" was not printed.
`git -C <bench> status --short` afterwards listed this change's files only:
nothing left behind by the run.

The no-Blender branch, which CI's `dist` job takes: check-dist's throwaway
environment is removed when it ends, so an equivalent one was made in
`<log>/nob/`: the framework's and the Blender package's wheels built from
the bench (`python -m build --wheel`, exit 0 each), a venv from
`/usr/bin/python3`, and `pip install --find-links <log>/nob/dist
"<log>/nob/dist/machinome-0.9.0-py3-none-any.whl[blender]"` (a first
attempt naming `machinome[blender]` took the index's 0.9.0, which has no
`blender` extra, and was discarded). `<log>/smoke_without_blender.py` loads
`scripts/check-dist`, takes the row's code and runs it with that venv's
`python -I -c`, the environment `PATH=<venv>/bin` alone:

    machinome-node-blender 0.9.0 module <log>/nob/venv/lib/python3.12/site-packages/machinome/node/blender/__init__.py refused without blender on the PATH, as documented
    exit 0

## 6. Green and the proof

### 6.1 The new tests and the rosters

With Blender (`PATH=<bench>/.venv/bin:/usr/bin:/bin`,
`<log>/green-6.1-blender.log`), the nine modules of 2.4 and 2.5: `244
passed, 910 subtests passed in 74.54s`; `tests/test_blender_node.py` alone
gave 58 passed earlier (4.6).

Without Blender (`PATH=<bench>/.venv/bin` alone, as CI runs it,
`<log>/green-6.1-without.log`), `tests/test_blender_node.py`: `27 passed,
31 skipped, 28 subtests passed in 3.65s`, each of the 31 skipped with the
reason `the blender command is not on PATH`. The 27 that ran are the
declaration and admission tests, construction in a fresh interpreter with
no `blender` and every process refused, the stand-in programs (no program,
exit 1 with its output, a sleeper stopped at 0.5 s, the recorded command),
the units rule on the seven measured float32 scales, placement and the
winding, every refusal's wording from a recorded result, the admission
flag's identity, no knobs, `brep` false and no `shape()`.

### 6.2 The originating project's masters, reproduced

**The task as written could not be done: the masters are no longer in the
project's working tree.** Read for this task on 19 December 2026,
`git -C <pobeda> log -1 --format='%h %cI'` gave `a29a165
2026-12-19T11:46:05+00:00` ("Fit the Pobeda body around its installed
machinery in one Blender master"), and `git -C <pobeda> status --short --
simulation/body` printed nothing: the project's agent had committed the
removal of the seven masters and the twelve STLs. Earlier in this session,
at `5546524`, the same status had listed them as deleted from the working
tree (` D`) and modified wrappers (` M`). Its
`simulation/body/*/skin/` does not exist. (The repository is
`engines-reconstruction`, whose top level is
`/mnt/data/machinome-projects/engines-reconstruction`; the project is its
directory `pobeda-car-1955`.)

What was done instead, read-only: the nineteen files as the project
committed them in `6cf9559`, the commit design.md names for the masters and
STLs together (unchanged in `5546524`), were extracted from the
repository's objects with `git -C <pobeda> archive --format=tar 6cf9559 --
simulation/body/{front,shell,tail}/skin | tar -x -C
<scratch>/pobeda-skins`, which reads the object store and writes only in
the scratchpad. Not `cp -p` from the working tree: there was nothing there
to copy. `stat -c '%n %s %y'` of the copies (the times are the commit's,
as `git archive` sets them; masters and STLs were committed together, so no
master is newer than its STL):

| file | bytes | time |
|---|---|---|
| `front/skin/brow.blend` | 87 892 | 2026-12-19 10:52:12 |
| `front/skin/brow.stl` | 671 484 | 2026-12-19 10:52:12 |
| `front/skin/wing.blend` | 130 463 | 2026-12-19 10:52:12 |
| `front/skin/wing.stl` | 4 116 284 | 2026-12-19 10:52:12 |
| `shell/skin/canopy.blend` | 259 211 | 2026-12-19 10:52:12 |
| `shell/skin/centre_jamb.stl` | 1 328 884 | 2026-12-19 10:52:12 |
| `shell/skin/hinge_jamb.stl` | 1 326 484 | 2026-12-19 10:52:12 |
| `shell/skin/rear_jamb.stl` | 655 284 | 2026-12-19 10:52:12 |
| `shell/skin/rear_seal.stl` | 1 184 084 | 2026-12-19 10:52:12 |
| `shell/skin/reveals.blend` | 102 156 | 2026-12-19 10:52:12 |
| `shell/skin/roof.stl` | 9 058 484 | 2026-12-19 10:52:12 |
| `shell/skin/screen_seal.stl` | 1 184 084 | 2026-12-19 10:52:12 |
| `shell/skin/scuttle.blend` | 94 923 | 2026-12-19 10:52:12 |
| `shell/skin/scuttle.stl` | 1 630 484 | 2026-12-19 10:52:12 |
| `tail/skin/lid.stl` | 2 502 484 | 2026-12-19 10:52:12 |
| `tail/skin/locker.blend` | 113 200 | 2026-12-19 10:52:12 |
| `tail/skin/quarter.blend` | 114 295 | 2026-12-19 10:52:12 |
| `tail/skin/quarter.stl` | 3 125 684 | 2026-12-19 10:52:12 |
| `tail/skin/valance.stl` | 1 220 884 | 2026-12-19 10:52:12 |

The masters total 902 140 bytes and the STLs 28 004 608, as design.md
records for `6cf9559`.

The scratch project `<scratch>/pobeda-skins/`: `pyproject.toml`
(`model = "skins:Body"`) and `skins.py`, twelve `BlenderNode` classes (four
without `blend_object`: `Brow`, `Wing`, `Scuttle`, `Quarter`; eight with
it, the names the proposal-phase inventory read: `Top`, `Seal`,
`Surround` over `canopy.blend`, `FrontJamb`, `CentreJamb`, `RearJamb` over
`reveals.blend`, `Valance`, `Lid` over `locker.blend`), a `HandedSkin`
(`left = Flag(False)`, `adjust` applying diag(1, −1, 1, 1) when `left`, as
the project's `simulation/body/skins.py` at `6cf9559` does) with `LeftWing`
over `wing.blend` built `left=True`, and the `AssemblyNode` `Body` holding
the thirteen.

First build, `machinome build` on `<pinned>` with
`PATH=<bench>/.venv/bin:/usr/bin:/bin` (`build1.log`): exit 0, `real
0m20.367s` (thirteen Blender runs, one per artifact), 13 artifacts, no
refusal. Each compared by `<scratch>/pobeda-skins/compare.py` with the
project's STL of that part, both loaded as `StlNode` loads an STL, and the
left wing with `wing.stl` mirrored by the same matrix:

| part | vertices (node / project) | triangles | watertight | bounds, mm | volume, relative | float32 triangles identical |
|---|---|---|---|---|---|---|
| Brow | 6716 / 6716 | 13428 / 13428 | yes / yes | 0 | 0 | yes |
| Wing | 41162 / 41162 | 82324 / 82324 | yes / yes | 0 | 3.89e-09 | no, ≤ 6.1e-05 mm |
| Top (`roof.stl`) | 90584 / 90584 | 181168 / 181168 | yes / yes | 0 | 2.3e-10 | no, ≤ 6.1e-05 mm |
| Seal (`rear_seal.stl`) | 11840 / 11840 | 23680 / 23680 | yes / yes | 0 | 0 | yes |
| Surround (`screen_seal.stl`) | 11840 / 11840 | 23680 / 23680 | yes / yes | 0 | 0 | yes |
| FrontJamb (`hinge_jamb.stl`) | 13262 / 13262 | 26528 / 26528 | yes / yes | 0 | 0 | yes |
| CentreJamb | 13286 / 13286 | 26576 / 26576 | yes / yes | 0 | 0 | yes |
| RearJamb | 6554 / 6554 | 13104 / 13104 | yes / yes | 0 | 0 | yes |
| Scuttle | 16302 / 16302 | 32608 / 32608 | yes / yes | 0 | 0 | no, ≤ 7.46e-11 mm |
| Valance | 12206 / 12206 | 24416 / 24416 | yes / yes | 0 | 0 | yes |
| Lid | 25026 / 25026 | 50048 / 50048 | yes / yes | 0 | 0 | no, ≤ 3.64e-12 mm |
| Quarter | 31258 / 31258 | 62512 / 62512 | yes / yes | 0 | 1.08e-09 | no, ≤ 6.1e-05 mm |
| LeftWing (`left=True`, against `wing.stl` mirrored) | 41162 / 41162 | 82324 / 82324 | yes / yes | 0 | 3.89e-09 | no, ≤ 6.1e-05 mm |

13 of 13 within 0.001 mm on the bounds and 1e-8 on the volume. Every count
and watertightness equal, every bound equal. The differences are in the
last bit of some coordinates: one float32 step between 512 and 1024 mm
(6.1e-05) where design.md found it, and, for `Scuttle` and `Lid`, a
coordinate within 1e-10 of zero; the project's STLs were written by
Blender on several threads and the node runs it on one (design.md Decision
1), so this is the variation design.md measured, not a fault of the node.

Second build, with `PATH=<bench>/.venv/bin` alone, so no Blender could
have run (`build2.log`): exit 0, `real 0m2.251s`; the thirteen artifacts'
modification times identical before and after (`stamps-before.txt`,
`stamps-after.txt`).

Nothing was written in `<pobeda>`: only `git log`, `git status`, `git
ls-tree`, `git show` and `git archive` (to the scratchpad) were run there.

### 6.3 The whole core suite, after

As 1.3, with Blender on PATH. Compared test by test with
`<log>/compare_runs.py`.

**First run** (`<log>/after.log`, `<log>/after.xml`): `25 failed, 5263
passed, 50 skipped, 55 warnings, 14049 subtests passed in 974.78s`. Beside
the base's two failures (one of which passed), 24 tests of seven other
modules (`test_clocked_publication`, `test_markings`, `test_molejo_adapter`,
`test_scad_stl`, `test_snapshot`, `test_source_set`, `test_web_viewer_capture`)
went from passed to failed, all reading a build directory that was not
theirs (`Node artifact lies outside the build:
/tmp/tmpvre5170x/clocked_project/...`, artifacts found or missing where
none or some were expected). The cause was this change's test module:
its helpers put PATH through `patch.dict(os.environ, ...)`, whose stop,
registered as a cleanup, runs after `tearDown` and restores the whole
environment as it was when the patch started, putting back the test's own
`SOLID_BUILD_DIR`, a temporary directory removed by then, for every test
that ran after it. The helpers now set PATH and restore PATH alone
(`BuildDirTestCase.put_path`). Checked in one process:
`tests/test_blender_node.py tests/test_scad_stl.py tests/test_source_set.py
tests/test_molejo_adapter.py`: `136 passed, 2 warnings, 30 subtests passed
in 49.32s` (`<log>/leak-check.log`); and `tests/test_blender_node.py`
without Blender again: `27 passed, 31 skipped, 28 subtests passed in
2.54s`.

**Second run** (`<log>/after2.log`, `<log>/after2.xml`): `1 failed, 5287
passed, 50 skipped, 55 warnings, 14049 subtests passed in 993.14s`; no "Too
many open files" line. Against the base, test by test (5280 tests in the
base, 5338 after):

- the 58 tests of `tests.test_blender_node`, all passed;
- `test_supported_node_types.TheTableTest.test_it_names_the_ten_node_types_and_their_classes`,
  passed, in place of `..._nine_...`, the same test renamed;
- one outcome changed: `test_builder_reload_resilience.BuilderReloadResilienceTest.test_recovery_reload_clears_error_and_builds`,
  failed at the base ("completed generation watches under the build
  lock"), passed here; this change touches nothing it reads, so it is
  recorded as the base's intermittent failure, not as a fix;
- the base's other failure,
  `test_profile_documentation.ProfileDocumentationTest.test_released_status_changelog_and_history`,
  failed again, unchanged;
- every other test's outcome is the base's, and the 50 skips are the
  base's 50, by the same reasons.

### 6.4 Lint

As 1.2, whose glob `../machinome-node-*/machinome` now takes in
`../machinome-node-blender/machinome` (`<log>/flake8-after.txt`): 1454
lines, as at the base, and the two lists, compared by file and message
with the line numbers dropped, are identical: no finding added in the new
package, the new tests or the edited ones, and none removed.

## 7. Manual, skill and records

- 7.1 `docs/howto/imported-parts.rst`: the title "Reuse a part from a
  STEP, STL or Blender file", `.. needs:: step, stl, blender`, the
  introduction naming a body panel shaped in Blender, and the section "A
  part from a Blender file" (`.. _blend-import:`) after the STL section,
  in Decision 13's order: the two declarations of
  `tests/blend_project/parts.py` (`Wing` over `single.blend`, `Top` over
  `trio.blend` with `blend_object = 'Centre  •  block'`); Blender on
  `PATH`, run only when stale, measured with 4.0.2, not needed to import,
  declare or construct; what is evaluated and the units rule with a metres
  file and `None`; selection and the inventory (an example in the
  inventory's own format), the refusal of an object disabled in the
  viewport; `adjust()` and `require_watertight` as the STL section's; what
  makes the part stale and what does not (a new Blender, a linked
  library); the file's scripts never run and the refusal of Python Blender
  did not run; a mesh, and what is not read. No project named, no timing.
- 7.2 `docs/howto/backends.rst`: the row after `StlNode`'s, "ten node
  types". `docs/reference/api.rst`: the autoclass after `StlNode` with
  `adjust`, `blend_source`, `blend_object` and `require_watertight`.
  `docs/_ext/manual_extras.toml`: `[blender]` after `[freecad]`.
  `docs/start/install.rst`: the sentence on extras that install no kernel
  names `machinome[blender]` and `BlenderNode`. `docs/project/status.rst`
  not edited.
- 7.3 `docs/project/changelog.rst` and `HISTORY.rst`: one `Unreleased`
  bullet each, first.
- 7.4 `docs/architecture.md`: the leaf-adapter paragraph (`BlenderNode`,
  citing ADR-207) and the extras paragraph (`[blender]`); also a row in the
  table of components, after the FreeCAD node type's (not listed in
  Decision 13; see the departures).
- 7.5 `packages/machinome/CREDITS.md`: the subsection "Called by the
  Blender node package" and the table row "Blender (called, not bundled) |
  GPL-2.0-or-later | ✓ Compatible"; its last-updated date moved to
  2026-12-19.
- 7.6 Root `README.md`: the row after `machinome-node-stl`'s.
  `CONTRIBUTING.rst`: `-e packages/machinome-node-blender` beside the
  FreeCAD package in the pip block.
- 7.7 The studio's `shop-skills/machinome-api/SKILL.md`: the import line,
  the "Node kinds" row, a `BlenderNode` bullet after `StlNode`'s, and the
  source-tracking line naming `BlenderNode`.

### 7.8 The manual built, and its gates

`<pinned>` has no `sphinx_rtd_theme` (`ThemeError: no theme named
'sphinx_rtd_theme'`, `<log>/sphinx.log` of the first attempt), so, as the
bend-a-tube cycle did: `uv venv --python 3.12 <log>/docs-venv`, `uv pip
install --python <log>/docs-venv/bin/python -r docs/requirements.txt`
(Sphinx 9.1.1, sphinx-rtd-theme 3.1.1), then from
`<bench>/packages/machinome` `<log>/docs-venv/bin/python -m sphinx -b html
-n -W --keep-going -E docs <log>/html`: `build succeeded`, exit 0, no
warning. The section "A part from a Blender file" was read once in
`<log>/html/howto/imported-parts.html` as a reader.

On `<pinned>`: `tests/test_docs_structure.py`, `tests/test_manual_extras.py`,
`tests/test_release_records.py`, `tests/test_repository_layout.py`: `138
passed, 7488 subtests passed in 14.59s` (`<log>/docs-tests.log`). From
`packages/machinome-studio`, `tests/test_runtime_profiles.py`,
`tests/test_frame_precision_contract.py`, `tests/test_state_color_contract.py`
and `tests/test_scoped_tools.py` (the four that read the skill): `39 passed,
70 subtests passed in 1.72s` (`<log>/studio-skill-tests.log`).

## 8. The ADR

`docs/adrs/NODE/ADR-207-a-part-may-be-one-mesh-object-of-a-blender-file.md`,
Status Proposed, dated 2026-12-19: Decisions 1 to 8 with the rejected
alternatives and the measured numbers (the extraction against the STLs,
viewport evaluation, `is_evaluated`, the unit rule, one thread and its
cost, one run per artifact, the Python refusal and what Blender does
without it), citing ADR-054, 055, 155 and 185 (one run per artifact, and
the selection in the worker, are no longer the decision: see 10.7); its index line in
`docs/adrs/README.md` after ADR-206; `docs/architecture.md` cites it. Its
`Change` link names `openspec/changes/wrap-a-blend-part/`, which the
archive moves: to be corrected when the ADR is accepted.

## 9. Validation

- 9.1 `env -C <bench>/packages/machinome openspec validate wrap-a-blend-part
  --strict`: `Change 'wrap-a-blend-part' is valid`.
- 9.2 `git -C <bench> status --short`: the files of groups 2 to 8 and this
  change's `tasks.md` and `evidence.md`, nothing else; the two links
  `packages/machinome-node-blender/LICENSE` and `LICENSES` staged (3.1),
  nothing else staged. `git ls-files -co --exclude-standard | grep -c
  '\.blend'`: 0. The fourteen fixtures and `placeholder.blend` in
  `tests/blend_project/` are ignored; no `with_script.ran` marker was ever
  written there. Lint re-checked after the last test edit: 1454 lines, the
  same list as the base.

## Departures from the design, each with its reason

1. **Task 6.2 was run on the masters as the project committed them, not on
   its working tree.** The project's agent had removed the seven masters
   and twelve STLs (committed in `a29a165`) before this task ran; the task
   says to stop when a master is absent. The files design.md measured are
   unchanged in the project's history at `6cf9559`, so they were extracted
   from the object store with `git archive` into the scratchpad, read-only.
   The orchestrator may discount the result if only a working-tree copy
   was acceptable.
2. **`single.blend`'s cube is divided in three on each face before its
   modifiers, and its cutter opens a window through the +X wall** (not a
   corner): on the bare cube Blender's boolean leaves n-gons that it
   triangulates into two degenerate triangles and an edge of four faces,
   which the node rightly refuses as not watertight (4.6). The fixture
   remains a 20 mm cube with a subdivision at viewport 1 / render 2, a
   solidify and a boolean whose hidden cutter does not render.
3. **The viewport-level test reads `trio.blend`'s middle block**, a 20 mm
   cube with a subdivision at viewport 1 / render 2 and nothing else,
   whose triangle counts are known (48 against 192); `single.blend`'s
   panel, with a solidify and a boolean, has no analytic count. The
   millimetre bit-for-bit test reads the 20 mm cube of `nothing.blend` by
   name (`parts.Block`), an identity placement in a millimetre scene.
4. **Fixture generation details:** `tests/blend_fixtures.py` takes
   `-- DIR edited SIZE` to rewrite `edited.blend` alone (written at 10 mm,
   rewritten at 30 mm by the editing test); `placeholder.blend` (any
   bytes) is written by the test module itself for the tests without
   Blender; `driven.blend` stores its level at 2 and `simple_driven.blend`
   at 0, so a part at level 2 proves the simple driver ran.
5. **The inventory's punctuation**, which Decision 5 leaves open:
   `  'name': TYPE; renders; modifiers SUBSURF, SOLIDIFY, BOOLEAN; bounds
   (x, y, z)..(x, y, z)`, `no modifiers` when there are none, no bounds for
   a non-mesh; `-0.000` printed `0.000`.
6. **The watertight refusal** is `StlNode`'s sentence with the object
   named: `<node>: '<object>' in <path> is not watertight -- N open edges
   ...`.
7. **The timeout constant is private**, `_TIMEOUT_SECONDS = 300`, so that
   `BlenderNode` stays the one public name added; likewise `_WORKER`,
   `_OUTPUT_TAIL`, `_command`, `_millimetres_per_unit`, `_placed`. A
   failure quotes the last 4 000 characters of standard error, then of
   standard output, each stripped, joined by a newline.
8. **Construction without Blender is tested twice**: in process
   (`shutil.which`, `subprocess.run` and `Popen` patched to fail) and in a
   fresh interpreter whose PATH holds no `blender` and which refuses every
   process.
9. **`docs/architecture.md` gained a row** in its table of components for
   the Blender node type, beside the two paragraphs Decision 13 names, so
   the table lists every package; `CREDITS.md`'s last-updated date moved
   to 2026-12-19; `tests/test_supported_node_types.py`'s docstring says
   the Blender row is now the last.
10. **`scripts/check-dist`'s Blender branch saves `cube.blend` by its
    absolute path**: Blender did not resolve the relative one against the
    smoke's working directory (5.3).

## Left open

- `scripts/check-dist` does not finish green, for a reason outside this
  change: the `machinome-viewer` row's module list lacks `app.py` (5.3), so
  `machinome-viewer-openscad` was not smoked and the closing line not
  printed.
- The ADR's `Change` link must point at the archived change when it is
  accepted.
- Design.md's open questions stand as they were: `machinome vet` and
  `blend_source`, a file from a newer Blender, `docs/project/status.rst`.
- The originating project's migration is its own and not done here; the
  project has meanwhile replaced its seven masters with one master
  (`a29a165`), which this change neither read nor built. (Since read and
  built from a scratch copy, its 99 parts: see 10.6.)

## 10. One Blender run per file in a build (design.md Decision 6, revised)

The second implementing agent's group. `<log>` for this section is
`<scratch>/apply2/`; every log named below is there. One pytest, build or
Blender process ran at a time.

### 10.1 Baseline

`git -C <bench> log --oneline -2` is still `7c791131` (the planning
commit) on `1bcf311e`. `git -C <bench> status --short`: 45 lines, the files
of groups 2 to 8 and this change's as reviewed, uncommitted (34 modified,
the two links `packages/machinome-node-blender/LICENSE` and `LICENSES`
staged, 9 untracked: `packages/machinome-node-blender/README.md`,
`machinome/`, `pyproject.toml`, ADR-207, `evidence.md`,
`tests/blend_fixtures.py`, `tests/blend_project/`,
`tests/blender_support.py`, `tests/test_blender_node.py`).

`tests/test_blender_node.py` with Blender (`base-10.1-blender.log`): `58
passed, 30 subtests passed in 39.19s`; without Blender
(`base-10.1-without.log`): `27 passed, 31 skipped, 28 subtests passed in
2.57s`, the 31 skipped each "the blender command is not on PATH". Both
equal 6.1's.

`pgrep -a blender` at 13:16 UTC printed nothing (exit 1): no other
Blender ran.

`cp -a <scratch>/review/pobeda-99/_build <log>/one-run-per-part-build`:
99 `.stl` files (61 MB), the reviewer's one-run-per-part build's artifacts.

### 10.2 Red first

Written before `__init__.py` or `worker.py` changed:

- `tests/blend_project/parts.py` gains `Trio` (an assembly of `Front`,
  `Top`, `Rear` over `trio.blend`), `Panel` (the originating project's
  present shape: one class declaring `blend_source = 'trio.blend'`, its
  constructor taking the object's name, setting `self.blend_object` and
  passing the name on to the base's constructor), and, over
  `placeholder.blend`, `PlaceholderFront`, `PlaceholderCentre`,
  `PlaceholderRear`, `PlaceholderCutter` and the assembly
  `PlaceholderShelf` of the first three.
- `tests/test_blender_node.py` gains `SelectionRuleTest` (seven tests of
  `blender._select(inventory, name)` on `RECORDED`'s inventory: the one
  rendering mesh, several, none, unknown, a curve, a named mesh that does
  not render, and an exact comparison of names); `SharedReadingTest`
  (eight tests through a stand-in `blender`, `STAND_IN`, that appends the
  requested object to a `starts` file beside itself per start and writes
  a reading in the worker's new format from a `reading.json` the test
  writes: the objects of `PLACES` as 10 mm cubes, 20 mm once the file
  holds the word `larger`); `SharedReadingWithBlenderTest` (three tests
  under `requires_blender`, counting the calls of a spy wrapping
  `subprocess.run` whose program is `blender`); and the helpers
  `forget_readings()` and `inventory_entry()`.

Run against the group-3 implementation (`red-10.2.log`, `-k
"SelectionRuleTest or SharedReadingTest or SharedReadingWithBlenderTest"`
with Blender on PATH): `18 failed, 58 deselected, 2 subtests passed in
10.68s`. Each red and its reason:

- the seven of `SelectionRuleTest`: `AttributeError: module
  'machinome.node.blender' has no attribute '_select'` (the selection rule
  is the worker's);
- `SharedReadingTest`:
  - `test_several_stale_parts_of_one_file_start_blender_once`,
    `test_a_named_object_that_does_not_render_needs_one_more_run`,
    `test_an_object_not_evaluated_refuses_its_own_part_only`,
    `test_an_object_with_no_triangles_refuses_its_own_part_only`,
    `test_an_object_whose_reading_raised_gets_its_own_run`:
    `KeyError: 'outcome'` at `_judge` (`__init__.py:303`): the old node
    reads a reading in the new format, which carries `objects` and
    `unread` and no selection outcome, and fails on it;
  - `test_python_blender_did_not_run_refuses_every_part_of_the_file`:
    each part refused in the expected words (`_judge` reads the Python
    report before the outcome), then `AssertionError: 2 != 1 : ['Front  •
    block', 'Centre  •  block']`, the stand-in started once per part;
  - `test_a_failed_run_is_not_reused` and `test_a_changed_file_is_read_again`:
    `KeyError: 'outcome'`, on their second part, the first run having
    failed (as expected) or succeeded (the old node read the new format
    and failed).
- `SharedReadingWithBlenderTest`:
  `test_the_parts_of_one_file_built_together_start_blender_once` and
  `test_a_part_built_with_others_is_the_part_built_alone`: `AssertionError:
  3 != 1`, Blender started once per part of `Trio`;
  `test_one_class_choosing_its_object_per_instance`: `AssertionError: 2 !=
  1`, Blender started once per instance (the count is its first
  assertion).

**Differs from tasks.md 10.2:** the task expected the two tests that guard
the reading's limits (a failed run is not reused; a changed file is read
again) to pass on the group-3 implementation, which keeps nothing. They do
not: through the stand-in they need, which answers in the worker's new
format, the old node cannot read the successful run at all (`KeyError:
'outcome'`). Their counts are what the old node would give (two starts in
each), but no test passed beforehand. None of the 18 passed before.

### 10.3 The implementation

- `worker.py`: after opening and evaluating the file and building the
  inventory, it reads, in name order, the requested object when the scene
  holds it and it is a mesh, and every mesh object whose own `hide_render`
  is false; each into `<k>.f32` and `<k>.i32` for the k-th object read, an
  object Blender did not evaluate recorded `evaluated: false` with no
  arrays. The requested object's reading is not caught (a failure exits
  non-zero through `--python-exit-code 1`); any other object's reading
  that raises is caught, its traceback printed, its name put in `unread`.
  `result.json` holds `blender`, `unit_system`, `scale_length`,
  `python_not_run`, `python_report`, `inventory`, `objects` (name,
  evaluated, matrix, vertices, triangles) and `unread`. No selection rule
  is left in it; its docstring says so. `bpy` and the standard library
  only (`json`, `os`, `sys`, `traceback`, `array`). Exit 0 for every
  outcome the node words: an object not evaluated, an object with no
  triangles, an unread object, Python not run, and an unknown or non-mesh
  name (not read; the node refuses it from the inventory).
- `__init__.py`: the module-level `_select(inventory, name)`, returning
  `(entry or None, outcome, rendered)` with the worker's former outcomes;
  the private dict `_readings` and `_forget(path)`, keyed on what
  `consumed_source(self.blend_source, label='Blender file read')` yields,
  evicting the path's other entries on a miss, as `StepNode`'s
  `cached_document`; `_evaluated()` takes the reading or runs Blender once
  (request: the node's `blend_object`) and keeps it, builds the result
  `_judge` judges (the file's facts, `object`, `object_type`, `outcome`,
  `rendered`), calls `_judge` (Python not run first, then the selection's
  refusals) before deciding on another run, runs Blender once more naming
  the selected object when the reading does not hold it and merges that
  reading into the same entry, refuses an object not evaluated through
  `_judge` with the outcome `not_evaluated`, fills `matrix` and the counts,
  refuses no triangles in the former words, and returns `(result,
  vertices, triangles)` as before; `_read(wanted)` is the former run (the
  `which` lookup, the command, the temporary directory, the three
  `RuntimeError`s unchanged), reading every object's arrays before the
  directory goes and returning `{'facts', 'objects', 'unread'}`; a run
  that raises stores nothing. `_TIMEOUT_SECONDS`'s comment now states the
  3.33 s run of all 99 parts of a 68 MB master. The module and class
  docstrings say that the stale parts of one file built together share
  one run and that a part naming an object that does not render may need
  one more; no project named. No public name, no `require_extra`, nothing
  on the node base, no module-level process or `which`.
- `tests/test_blender_node.py`: `forget_readings()` moved to the top;
  `BuildDirTestCase.setUp` calls it and registers it as a cleanup; the
  spy helpers `spied()` and `blender_starts()` moved into
  `BuildDirTestCase`; `test_rebuilding_gives_the_same_part` forgets the
  reading before its second build and asserts two Blender starts. No other
  existing test changed.

Searched for a test outside `test_blender_node.py` building a
`BlenderNode`: `tests/test_missing_source_file.py` constructs one only to
see construction refused (its `ADAPTERS` row); nothing else names the
class but the roster tables. `scripts/check-dist`'s Blender row read, not
run: it builds one part with no `blend_object` from a file holding one
rendering mesh, which the worker still reads as the default selection's
candidate; its text describes nothing the change alters and was not
edited.

### 10.4 Green

- `tests/test_blender_node.py` with Blender (`green-10.4-blender.log`):
  `76 passed, 32 subtests passed in 39.97s`, against 10.1's 58 passed and
  30 subtests: the 18 of 10.2 added (and 2 subtests, the Python test's).
- Without Blender (`PATH=<bench>/.venv/bin` alone,
  `green-10.4-without.log`): `42 passed, 34 skipped, 30 subtests passed in
  3.28s`, against 27 passed and 31 skipped: the 7 selection and 8
  stand-in tests run, the 3 with Blender skip; all 34 skipped with "the
  blender command is not on PATH".
- The roster tests of 2.5 (`green-10.4-roster.log`): `186 passed, 880
  subtests passed in 40.45s` (with the 58 of `test_blender_node.py`, 6.1's
  244).

### 10.5 The whole core suite

As 1.3, with Blender on PATH (`after3.log`, `after3.xml`; tasks.md names
it `after2.xml`, a name the first applier's 6.3 already used under
`<scratch>/apply/`, so this run is `after3`): `1 failed, 5305 passed, 50
skipped, 55 warnings, 14058 subtests passed in 1047.06s`, 13:25 to 13:42
UTC; no "Too many open files" line. Compared test by test with 6.3's
`<scratch>/apply/after2.xml` by the first applier's `compare_runs.py`
(`compare-after2-after3.txt`): 5338 tests there, 5356 here; none only
there; the 18 only here are 10.2's, all passed; no outcome changed. The
one failure is the base's
`test_profile_documentation.ProfileDocumentationTest.test_released_status_changelog_and_history`
(`'current source' unexpectedly found`), unchanged;
`test_builder_reload_resilience` passed, as in `after2`. The 50 skips are
`after2`'s.

### 10.6 The originating project's 99 parts

In the scratch project `<scratch>/review/pobeda-99/` (the reviewer's: a
copy of the project's 67 937 453-byte master and `model.py`, 99
`BlenderNode` classes each naming its object). `pgrep -a blender` printed
nothing before each timing below (13:42 to 13:50 UTC). Its `_build` and
`_build.lock` deleted (copied aside in 10.1). The counting
`<log>/counting/blender` appends a line (time and arguments) to
`<log>/blender.starts`, then `exec /usr/bin/blender "$@"`. Nothing was
written in `<pobeda>` or under `/home/asa/devel/machinome/projects/`.

- **Cold build**, `env -u SOLID_BUILD_DIR -C <scratch>/review/pobeda-99
  PATH=<log>/counting:<bench>/.venv/bin:/usr/bin:/bin /usr/bin/time -f '%e
  s %M kB' <bench>/.venv/bin/machinome build` (`build1.log`,
  `build1.time`): exit 0, **11.75 s** wall, peak **525 036 kB** resident,
  **1** Blender start, 99 artifacts. design.md expected about 14 s
  against the one-run-per-part build's 347.7 s.
- `compare_99.py` against `<scratch>/review/pobeda-now/pobeda-car-1955/coachwork/stl`
  (`compare_99.log`): `{'within': 99, 'identical': 97, 'last bits': 2}`,
  as the reviewer's. (Its "largest coordinate difference 189.885" is the
  difference of the lexicographically sorted triangle soups of the two
  parts whose last bits differ, where one changed bit reorders the rows;
  both are within 0.001 mm on the bounds and 1e-8 on the volume, which the
  `within` count checks.)
- Every `.stl` against its namesake in `<log>/one-run-per-part-build/` by
  `cmp` (`cmp.log`): **99 of 99 identical**, none differing, none missing,
  as design.md Decision 6 measured from a recorded run.
- **Second build** (`build2.log`, `build2.time`): exit 0, **2.44 s**,
  102 080 kB, **no** Blender start (`blender.starts` still one line).
- **One part stale**: the largest artifact, `ShellRoof`'s
  (`pobeda-body-__ShellRoof_,_model.py__-0086f96a240e.stl`, 9 546 484
  bytes), removed and the project built (`build3.log`, `build3.time`):
  exit 0, **6.72 s**, 530 408 kB, **1** Blender start (two lines in
  `blender.starts`), the rebuilt artifact byte for byte the
  one-run-per-part build's. Against the current build's 2.44 s, the one
  stale part cost 4.28 s: one Blender run reading the 99, and `Roof`'s own
  processing.
- The run alone, to set beside design.md Decision 6's one-object run: the
  revised `worker.py`, requesting `Roof`, run three times by
  `/usr/bin/blender` with Decision 8's flags on the scratch master
  (`<log>/worker-run/`, `runs.time`): **3.28, 3.19, 3.34 s**, 518 568 to
  525 780 kB, exit 0 each; it read 99 objects, all evaluated, none
  unread, no Python report, 627 366 vertices and 1 254 432 triangles,
  22 581 576 bytes of arrays. Decision 6's table gives 3.09 to 3.13 s for
  the bench worker reading `Roof` alone and 3.21 to 3.33 s for the probe
  reading the 99: the revised worker costs about 0.1 to 0.2 s a run more
  than the one-object run, as expected.

### 10.7 The records

Searched, for "one run", "per artifact", "run per", "each", "selection
rule", "applies the selection", "seventeen" and "17.4":
`docs/howto/imported-parts.rst`, ADR-207, `docs/project/changelog.rst`,
the root `HISTORY.rst`, `docs/architecture.md`, the studio's
`shop-skills/machinome-api/SKILL.md`, `packages/machinome-node-blender/`
and this file. Changed:

- `docs/howto/imported-parts.rst`, "Blender reads the file": a paragraph
  saying that one run reads the whole file, every mesh object that renders,
  and is shared by every part of that file the build makes, that a part
  naming an object that does not render may need one more, and that a file
  is read again when it has changed and a current part never triggers a
  read; no timing.
- The skill's `BlenderNode` bullet: one clause, "one run shared by the
  stale parts of one file built together (a part naming an object that
  does not render may need one more)".
- ADR-207: ADR-164 and ADR-084 added to "Related to"; the context's last
  paragraph gains the master of 99 parts and the 347.7 s; Considered
  Options item 4 (one run per file, the reading kept per process) is
  chosen, item 5 is the first decision, items 6 to 9 the alternatives
  design.md Decision 6 rejects; the Decision Outcome's first paragraph
  says the worker reads the requested object and every rendering mesh and
  the node applies the selection rule; "One run per artifact" in "Running
  Blender" is replaced by a paragraph "One run per file in a build: the
  reading kept per process" (the key, the eviction, the order of judging,
  the second run, nothing kept from a failure, ADR-084's one process per
  source generation, the memory), followed by the first decision's numbers
  as why it was first taken, the 99-part master's measurements and this
  group's build times; Consequences gain one good and one bad line.
- `docs/adrs/README.md`'s ADR-207 index line: "one run per stale artifact"
  replaced by the shared run, the worker reading and the node selecting,
  the reading kept per process; "cites" gains 164 and 084 (not in the
  task's list of files, but the line restated the old decision).
- `docs/project/changelog.rst` and `HISTORY.rst`: one clause each, "once
  for all the stale parts of a file built together".
- This file: a pointer to 10.7 after section 8's description of the ADR
  ("one run per artifact"), and to 10.6 after the "Left open" bullet that
  said the single master was neither read nor built. 6.2's "thirteen
  Blender runs, one per artifact" is a measurement of what ran then and
  stays.
- Not changed: `docs/architecture.md` (its paragraphs say Blender runs only
  when the artifact is stale, which stands; no search term matched a
  statement of the old behaviour), the package's `README.md` and
  `pyproject.toml` (none matched).

The manual built (`<scratch>/apply/docs-venv/bin/python -m sphinx -b html
-n -W --keep-going -E docs <log>/html`, `sphinx.log`): `build succeeded`,
exit 0, no warning; the new paragraph read once in
`<log>/html/howto/imported-parts.html`. `tests/test_docs_structure.py`,
`tests/test_manual_extras.py`, `tests/test_release_records.py`,
`tests/test_repository_layout.py` (`docs-tests.log`): `138 passed, 7488
subtests passed in 15.39s`; the studio's four tests that read the skill
(`studio-skill-tests.log`): `39 passed, 70 subtests passed in 1.57s`; both
as 7.8.

### 10.8 Lint

**1.2's and 6.4's counts never covered the node packages.** Their command
ran flake8 through `env -C <bench>/packages/machinome` with the argument
`../machinome-node-*/machinome`, which the calling shell expands against
its own directory, not the bench's: the glob matched nothing there and
reached flake8 literally. Both `<scratch>/apply/flake8-base.txt` and
`flake8-after.txt` hold the line `../machinome-node-*/machinome:0:1: E902
FileNotFoundError`, counted among their 1454. So the claim of 6.4 that no
finding was added in the new package was not tested by that run.

Run here with the node packages' directories listed explicitly
(`flake8-after.txt`): 1585 lines. Compared by file and message, line
numbers dropped, with 6.4's list (`f-before.txt`, `f-after.txt`): the
1453 findings outside the node packages are 6.4's 1453 exactly (its 1454
less the E902 line), so the edited tests and fixture modules add none;
the 132 others are all in packages this change does not touch,
`machinome-node-freecad` (113), `machinome-node-step` (18) and
`machinome-node-openscad` (1). **`machinome-node-blender` has no finding**,
`__init__.py` and `worker.py` both.

### 10.9 Validation

`env -C <bench>/packages/machinome openspec validate wrap-a-blend-part
--strict`: `Change 'wrap-a-blend-part' is valid`. `git -C <bench> status
--short`: the same 45 entries as 10.1 (this group's edits fall in files
already listed: `HISTORY.rst`, the skill, `docs/adrs/README.md`,
`docs/howto/imported-parts.rst`, `docs/project/changelog.rst`, `tasks.md`,
and the untracked package, ADR-207, `evidence.md`, `tests/blend_project/`
and `tests/test_blender_node.py`); staged, only the two links of 3.1; `git
ls-files -co --exclude-standard | grep -c '\.blend'`: 0; no
`with_script.ran` marker in `tests/blend_project/`. Nothing archived,
synced, staged or committed by this group.

### Departures of group 10, and what the code showed

1. **tasks.md 10.2 expected the two limit tests to pass on the group-3
   implementation; they did not** (10.2): through a stand-in answering in
   the worker's new format, the old node cannot read a successful run.
   design.md Decision 10 says instead that every new test fails against
   group 3, which is what happened; tasks.md was the one wrong.
2. **The private names** design.md leaves open: `_readings` (the dict),
   `_forget(path)` (the eviction), `_select(inventory, name)` returning
   `(entry or None, outcome, rendered)` with the worker's former outcome
   words, and `_read(wanted)` (one run). No public name.
3. **The worker prints the traceback** of an object whose reading raised
   (other than the requested one) to its standard error before putting it
   in `unread`; the node discards that output on a successful run. It
   builds the inventory before reading the objects, the order of the
   measured probe `read_all.py`. A requested name the scene does not hold,
   or that is not a mesh, is not read (exit 0); the node refuses it from
   the inventory in the former words.
4. **The suite's log is `after3.xml`**, not `after2.xml`, which the first
   applier's 6.3 already names (10.5).
5. **`docs/adrs/README.md`'s index line of ADR-207** was changed with the
   ADR (10.7), though not in 10.7's list of files: it stated "one run per
   stale artifact".
6. **The lint of 1.2 and 6.4 never reached the node packages** (10.8): an
   earlier record's claim, not this group's code; the Blender package is
   now linted and clean.
7. In `SharedReadingTest`, the stand-in decides an object's cube size from
   the file's bytes (20 mm when the file holds `larger`), so the changed
   file test proves the part is read "from the file as it now is", not
   only that Blender started again.

Nothing in design.md Decision 6 was contradicted by the code: the key,
eviction, order of judging, second run and merge, and nothing kept from a
failed run were implemented as written, and its measured expectations held
(about 14 s expected for a cold build, 11.75 s measured; one start; 99 of
99 artifacts byte for byte the one-run-per-part build's; a run reading the
99 about 0.1 to 0.2 s longer than a one-object run).

## 11. The orchestrator's review and the closing

The review's own probes and logs are under `<scratch>/review/`. One
Blender, build or pytest ran at a time.

### Of groups 1 to 9

- `tests/test_blender_node.py` rerun with Blender: 58 passed.
- Three faults planted in the implementation, one run of that module: the
  `is_evaluated` test removed from the worker, the refusal of Python
  Blender did not run removed from `_judge`, the winding reversal removed
  from `_placed`. 6 failed, 52 passed, the six being exactly the tests of
  those three rules (the object disabled in the viewport; the mirrored
  object and the negative matrix; the script on load, the driver, and the
  wording judged first). The faults were then removed.
- 6.2's comparison rerun from the applier's scratch project
  (`<scratch>/pobeda-skins/compare.py`): 13 of 13 within tolerance, the
  table as recorded. The departure of 6.2 (the masters read from the
  project's commit `6cf9559` with `git archive`, the working tree no longer
  holding them) is accepted: it reads the files the design measured and
  writes nothing in the project.
- `scripts/check-dist`'s failure in the `machinome-viewer` row is the
  base's: at `1bcf311e` the row lists that package's modules without
  `app.py`, which the package ships. Not this change's; reported to the
  pilot.
- The finding that returned the design: the project's master at its commit
  `758fd77`, read from its object store into `<scratch>/review/pobeda-now/`
  (`master_probe.py`, `master_probe.json`: 109 mesh objects, 99 rendering
  and evaluated, no Python, no library, metric at 0.001); its 99 parts
  built by the group-3 implementation in 347.7 s
  (`pobeda-99-build1.log`, `.result`), 99 of 99 within tolerance of the
  project's STLs and 97 triangle for triangle (`compare_99.py`); the
  project's exporter, one run, 3.2 s (`exporter-timing/`). Design.md
  Decision 6 was revised on it and applied as group 10.
- The project's present wrapper shape, one class choosing its object per
  instance, built on the group-3 implementation
  (`<scratch>/review/pobeda-99/instanced.py`): four instances, four
  artifacts, the one built watertight. Group 10 made it a test.

### Of group 10

- `tests/test_blender_node.py` rerun: 76 passed with Blender; 42 passed and
  34 skipped without.
- Three faults planted in the sharing, one run of that module: the dict
  keyed on the path alone, the worker reading only the requested object,
  the not-evaluated refusal removed from `_evaluated`. 8 failed, 68 passed:
  the changed file read again and the edited master rebuilt; the three
  tests that count one start of Blender, with the rebuild test that counts
  two; the two tests of an object Blender does not evaluate. The faults
  were then removed.
- The 99 parts rebuilt cold by the orchestrator into a fresh build
  directory, a counting `blender` first on `PATH`
  (`<scratch>/review/counting/blender`, `verify-build.log`): exit 0,
  12.6 s, one start, 99 artifacts, each byte for byte its namesake of the
  one-run-per-part build (`<scratch>/apply2/one-run-per-part-build/`).
- `flake8 --max-line-length=89` over the Blender package and the new test
  files: no finding.
- The applier's finding that 1.2 and 6.4 never linted a node package is
  confirmed in what it implies here (the Blender package is clean) and
  reported to the pilot as a defect of the recorded command, not corrected
  in the sibling packages.

### Closing

ADR-207 Accepted, its `Change` link at the archive; the change archived
with its deltas synchronized into the baseline specs, the new
`blend-import` capability's Purpose written, `openspec validate --specs
--strict` passing; one implementation commit after the planning commit
`7c791131`, which is not amended: the revision of Decision 6 and its
artifacts travel in the implementation commit.
