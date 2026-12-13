# Evidence: `keep-the-cut-file`

Bench `/home/asa/devel/machinome/machinome/WTs/keep-the-cut-file`
(`<bench>`), branch `keep-the-cut-file`. `<scratch>`, `<pinned>` and
`<ocp8>` are design.md's; every log, junit file and script named below is
in `<scratch>`, never in the bench. Every suite ran from
`<bench>/packages/machinome` as `env -u SOLID_BUILD_DIR <interpreter> -m
pytest -q -rs -p no:cacheprovider`, its interpreter's `bin/` first on
`PATH`, one pytest process or build at a time. Applied on 13 December 2026.

## 1. Baseline

### 1.1 The base and the environments

```
$ git -C <bench> log --oneline -3
c109231b Propose keep-the-cut-file: a build keeps a flat sheet part's cut file
a9a93551 plan: the bent-sheet plan is implemented, and leaves ongoing/ for the archive
7f60aa35 Integrate bent-sheet: the B-rep engine and the STEP node on OCP 8 as well, and a part folded from sheet stock
$ git -C <bench> rev-list --count a9a93551..c109231b
1
```

The planning commit holds the change directory's five files
(`.openspec.yaml`, `proposal.md`, `design.md`, `tasks.md`,
`specs/sheet-parts/spec.md`) and nothing else; it was made after the
orchestrator's review (design.md, "Review before the planning commit").
Versions (`importlib.metadata`):

```
pinned: build123d 0.10.0, cadquery-ocp 7.8.1.1.post1, cadquery 2.7.0, ezdxf 1.4.4
ocp8:   build123d 0.14.0, cadquery-ocp 8.0.1.1.0,     cadquery 2.9.0.dev0, ezdxf 1.4.5
```

Both import `machinome.node.sheet_leaf` from
`<bench>/packages/machinome/machinome/node/sheet_leaf.py`.

The proposal-phase reproductions are design.md's ("The bug, reproduced on
this base"), run at `a9a93551`, whose source is the planning commit's, and
not rerun: the hand build (`hand-build-before.txt`, `logs/before-<n>.log`)
and the `strandbeest` copy (`strandbeest-before.txt`,
`logs/strandbeest-before-<n>.log`).

### 1.2 The golden scripts, pinned, at the base

`<pinned> tests/<script> --check`:

```
brep_engine_golden.py    golden comparison: 7 fixtures, 0 differences                     exit 0
leaf_contract_golden.py  golden comparison: 7 fixtures, 77 values, 0 differences, 26 expected (...)  exit 0
```

(`1.2-brep_engine_golden-base.txt`, `1.2-leaf_contract_golden-base.txt`.)

### 1.3 The lint base

`<bench>/.venv/bin/flake8 --max-line-length=89 machinome/node/sheet_leaf.py
tests`: 1321 lines (`1.3-lint-base.txt`).

### 1.4 The whole core suite, pinned, at the base

Run at `c109231b` before any test or source edit (`base-pinned.txt`,
`base-pinned.xml`): `2 failed, 5169 passed, 35 skipped, 55 warnings, 13730
subtests passed in 843.92s (0:14:03)`; junit 5206 cases (failure 2, passed
5169, skipped 35). The two failures:

- `tests/test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`:
  `'current source' unexpectedly found` in `docs/project/status.rst`, the
  released-status test red on main, out of scope.
- `tests/test_layers.py::PageTest::test_x1_the_exported_page_shows_one_layer_through_its_own_app`:
  `playwright ... TimeoutError: Page.wait_for_selector: Timeout 90000ms
  exceeded` waiting for `.layers-app .layers-app-button`. A browser test of
  a model's app, unrelated to sheet parts; red at this base and after
  (4.3), not investigated by this change.

### 1.5 The fused sheet part, pinned, at the base

`fusion_build.sh` on `<pinned>` at `c109231b`, a fresh `<scratch>/fusionproj/`
whose model is `PanelWithBoss(FusionNode)` of `Panel(Build123dSheetNode)`
(the hand build's panel) and `Boss(Build123dNode)` (an 8 mm box at
`Pos(20, 10, 5)`), the hand build's sequence; logs
`logs/fusion-before-<n>.log`, listing `fusion-before.txt`:

| build | before it | ezdxf | "already current" | sheet part's `.dxf` | files |
|---|---|---|---|---|---|
| 1 | empty build directory | 13 | 0 | absent | 10 |
| 2 | nothing changed | 13 | 1 | present | 16 |
| 3 | `touch fused.py` | 0 | 1 | absent | 10 |
| 4 | nothing changed | 13 | 1 | present | 16 |
| 5 | the `.dxf` deleted | 13 | 1 | present | 16 |
| 6 | nothing changed | 0 | 1 | present | 16 |

The fused part loses its cut file as the root part does. The six files
that differ between 10 and 16 are the sheet part's `.dxf`, the two
children's `.stl` and the three records; a fused child's `.stl` is named by
no document and kept by no node, so a publishing build sweeps it and the
next preparation writes it again. That is the fusion's existing behaviour,
not this change's subject, and is recorded only.

## 2. Red first (`2.1-red-pinned.txt`)

`tests/test_sheet_leaf.py::SheetCutFileBuildTest::test_the_cut_file_is_there_after_every_build`,
with no source edit, on `<pinned>`: `1 failed, 39 deselected, 4 warnings in
29.58s`:

```
AssertionError: Lists differ: [('first build', False), ('unchanged', True), ('source tou[58 chars]rue)] != [('first build', True), ...
- [('first build', False),
   ('unchanged', True),
-  ('source touched', False),
   ('unchanged', True),
   ('cut file deleted', True)]
```

The cut file and its record absent after the first build and after the
build that follows the source's modification time, as the finding says;
present after the others. The test writes the warts entry's project into a
temporary directory and runs `python -c 'from machinome.cli import manage;
manage()' build` with `SOLID_BUILD_DIR` removed from the subprocess's
environment; the source is "touched" by `os.utime` one second later, so the
step does not depend on the file system's timestamp resolution.

## 3. The fix

`machinome/node/sheet_leaf.py`: `kept_artifacts()` returning
`(self.dxf_file,)`, with its docstring; the private `_prepare_can_be_skipped`
override removed; the class docstring and the constructor's comment say the
cut file is the leaf's kept artifact. No other source file. No public name
added; `dxf_file` kept.

- The new test: `1 passed, 39 deselected, 4 warnings in 29.50s`
  (`3.2-green-new.txt`).
- `tests/test_sheet_leaf.py tests/test_kept_artifact_currency.py
  tests/test_bent_sheet.py tests/test_leaf_contract_reach.py`: `60 passed,
  26 skipped, 4 warnings, 54 subtests passed in 37.79s`
  (`3.2-four-pinned.txt`); the 26 skipped are the folding tests of
  `test_bent_sheet.py`, skipped on the declared kernel with their reason.

## 4. The proof

### 4.1 The golden scripts, pinned, after (`4.1-brep_engine_golden.txt`, `4.1-leaf_contract_golden.txt`)

Both exit 0 with 1.2's lines, `7 fixtures, 0 differences` and `7 fixtures,
77 values, 0 differences, 26 expected`. No difference, as design.md
Decision 4 predicted: both build their sheet fixture through `assemble()`,
whose preparation predicate has the same value.

### 4.2 The builds by hand, pinned, after

The hand build (`hand-build-after.txt`, `logs/after-<n>.log`):

| build | before it | ezdxf | "already current" | `.dxf` after |
|---|---|---|---|---|
| 1 | empty build directory | 13 | 0 | present |
| 2 | nothing changed | 0 | 1 | present |
| 3 | `touch panel.py` | 0 | 1 | present |
| 4 | nothing changed | 0 | 1 | present |
| 5 | the `.dxf` deleted | 13 | 1 | present |
| 6 | nothing changed | 0 | 1 | present |

After every build the listing is the same eight entries:

```
panel-Panel-d0d91173008b.brep
panel-Panel-d0d91173008b.brep.sources
panel-Panel-d0d91173008b.dxf
panel-Panel-d0d91173008b.dxf.sources
panel-Panel-d0d91173008b.stl
panel-Panel-d0d91173008b.stl.piece-facts.json
panel-Panel-d0d91173008b.stl.sources
viewer.json
```

The cut file is written once by the first build and once after it was
deleted, and never again (ezdxf 13 lines in builds 1 and 5 only); before
the fix it was written in builds 1, 2, 4 and 5.

The fused sheet part (`fusion-after.txt`, `logs/fusion-after-<n>.log`): its
`.dxf` present after all six builds; files 12, 16, 12, 16, 16, 16, the
difference being the two fused children's `.stl` and records (1.5). After
build 3 (`touch fused.py`) the listing holds `fused-Panel-d0d91173008b.dxf`
and `.dxf.sources` beside the three `.brep`s and the fusion's `.stl`.

The `strandbeest` copy (`strandbeest-after.txt`,
`logs/strandbeest-after-<n>.log`), its build directory removed first:

| build | before it | s | ezdxf | "already current" | `.dxf` | `.stl` | files |
|---|---|---|---|---|---|---|---|
| 1 | empty build directory | 13 | 91 | 0 | 7 | 18 | 105 |
| 2 | nothing changed | 7 | 0 | 1 | 7 | 18 | 105 |
| 3 | `touch strandbeest/parts.py` | 8 | 0 | 1 | 7 | 18 | 105 |
| 4 | nothing changed | 6 | 0 | 1 | 7 | 18 | 105 |
| 5 | every `.dxf` deleted | 8 | 91 | 1 | 7 | 18 | 105 |
| 6 | nothing changed | 7 | 0 | 1 | 7 | 18 | 105 |

**Departure 1.** Build 5 still logs "Published artifacts are already
current", in every project, as at the base. design.md Decision 2 had
predicted it would not. `Builder.build` runs the currency check after the
model's assembly, which has already prepared the leaf and written the cut
file again, so the check (which reads it since the fix) finds it current.
The observable outcome the spec states, the cut file present after the
build with the `.stl` and `.brep` not rewritten, holds; design.md and
proposal.md are corrected in place and say so.

### 4.3 The whole core suite, pinned, after (`after-pinned.txt`, `after-pinned.xml`)

`2 failed, 5170 passed, 35 skipped, 55 warnings, 13730 subtests passed in
867.36s (0:14:27)`. Against 1.4 test by test (`<scratch>/../junit_compare.py
base-pinned.xml after-pinned.xml --detail`, `compare-pinned.txt`): base
`{failure 2, passed 5169, skipped 35}` total 5206; after `{failure 2,
passed 5170, skipped 35}` total 5207; `differ: 0`; only in the base: 0;
only after: 1, the new test, passing. The two failures are 1.4's two.

### 4.4 OCP 8 (`4.4-ocp8.txt`, `after-ocp8.xml`)

`<ocp8>`: `tests/test_sheet_leaf.py tests/test_bent_sheet.py
tests/test_kept_artifact_currency.py tests/test_kernel_spellings.py`: `84
passed, 2 skipped, 123 subtests passed in 70.99s`; the new test is among
the passed; the two skipped are the bent sheet's refusal tests, skipped
where the sheet-metal operations exist.

### 4.5 Lint (`4.5-lint.txt`)

1321 lines, the same as 1.3 line for line once line and column numbers are
stripped: the change adds no flake8 line.

## 5. Records

- `docs/architecture.md`: the sheet leaf's DXF is "declared in
  `kept_artifacts()`, so a build keeps it and, as every B-rep leaf's kept
  artifact, it is in the leaf's currency (ADR-204)", in place of "which its
  skip guard also requires".
- ADR-053: a dated note in its status line; ADR-204: its "Neutral"
  consequence on the flat sheet's DXF says this change fixed it. No new
  ADR.
- `HISTORY.rst`: a bullet "A build keeps a sheet part's cut file."; and, in
  the bent sheet's unreleased bullet, "no other B-rep leaf keeps one", which
  this change makes false, now reads "the flat sheet node's cut file is the
  one other kept artifact of a B-rep leaf" (departure 2).
  `docs/project/changelog.rst`: one bullet.
- `workflow/warts.md`: the entry "Finding from the framework cycle
  `bend-a-sheet`" (56 lines) removed; it is verbatim in
  `workflow/archive/keep-the-cut-file-2026-12-13/resolved.md` with "What
  shipped", which also corrects the entry's reading of why the build said
  "already current" (departure 1).
- The manual and the shop skill: read again after the fix,
  `docs/howto/sheet-parts.rst` ("whenever a build produces them"),
  `docs/reference/api.rst` (`dxf_file`), `docs/concepts/publishing.rst`,
  `docs/concepts/node-tree.rst`, and the skill's sheet row, its
  `dxf_file is its path`, its build-directory paragraph and the bent
  sheet's `flat_file, = node.kept_artifacts()`: no sentence is false; none
  edited. `docs/project/status.rst` untouched.

## 6. Close

### 6.1 The implementation checkpoint

Reported to the orchestrator before the archive and the implementation
commit; its rulings are in design.md, "Review at the implementation
checkpoint". After the one rewording it asked for (the `sheet-parts`
delta's sentence on the build's verdict, `kept_artifacts()`'s docstring and
the proposal's summary of the delta):

```
$ openspec validate keep-the-cut-file --strict
Change 'keep-the-cut-file' is valid
$ <pinned> -m pytest tests/test_sheet_leaf.py
40 passed, 4 warnings in 32.03s
```

(`review-sheet-leaf.txt`.) No other proof was repeated, by the ruling: the
edit is a docstring and a spec sentence.

### 6.2 The archive (`6.2-archive.txt`, `6.2-validate-specs.txt`)

```
$ openspec archive keep-the-cut-file -y
Proposal warnings in proposal.md (non-blocking):
  ⚠ Why section should not exceed 1000 characters
Task status: 18/21 tasks
Warning: 3 incomplete task(s) found. Continuing due to --yes flag.
Specs to update:
  sheet-parts: update
Applying changes to openspec/specs/sheet-parts/spec.md:
  ~ 1 modified
Totals: + 0, ~ 1, - 0, → 0
Specs updated successfully.
Change 'keep-the-cut-file' archived as '2026-12-13-keep-the-cut-file'.
$ openspec validate --specs --strict
Totals: 55 passed, 0 failed (55 items)
```

The three incomplete tasks were 6.1 to 6.3, this section's, checked in the
archived `tasks.md` once done. The archive also removed the blank lines
around `## Requirements` in `openspec/specs/sheet-parts/spec.md`, a form
several baseline specs already have; kept as OpenSpec wrote it. The tests
that read the baseline specs and the docs layout, after the archive:
`tests/test_leaf_contract_members.py tests/test_repository_layout.py
tests/test_docs_structure.py`, `103 passed, 4 warnings, 7226 subtests passed
in 5.13s` (`6.2-after-archive-spec-tests.txt`).

### 6.3 The implementation commit

One commit on the bench after `git -C <bench> rev-parse --show-toplevel`
named the bench, holding everything since the planning commit `c109231b`,
which is not amended; two commits ahead of `a9a93551`. Nothing pushed,
tagged or opened as a PR.
