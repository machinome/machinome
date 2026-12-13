## Context

`<bench>` is `/home/asa/devel/machinome/machinome/WTs/keep-the-cut-file`,
branch `keep-the-cut-file`, cut from `a9a93551` ("plan: the bent-sheet plan
is implemented, and leaves ongoing/ for the archive"), itself one commit on
framework main `7f60aa35`, which holds the integrated bent-sheet work.
`<scratch>` is
`/tmp/claude-1000/-home-asa-devel-machinome/825e689c-ad1d-476e-9bdc-b7df95719fc5/scratchpad/keep-the-cut-file/`.
`<pinned>` is `<bench>/.venv/bin/python` (build123d 0.10.0, cadquery-ocp
7.8.1.1.post1, cadquery 2.7.0, ezdxf 1.4.4), the declared kernel; `<ocp8>`
is `/home/asa/devel/machinome/machinome/WTs/ocp8-local/.venv/bin/python`
(build123d 0.14.0, cadquery-ocp 8.0.1.1.0, cadquery 2.9.0.dev0, ezdxf
1.4.5), a local environment whose editable installs resolve to this bench.

### The finding

The last entry of `workflow/warts.md`, "Finding from the framework cycle
`bend-a-sheet`" (13 December 2026), measured on the bench
`machinome/WTs/bent-sheet` at `7a42c0d3` on the declared kernel: a one-part
project whose model is one `Build123dSheetNode`, built eight times with
`machinome build`, has no `.dxf` in its build directory after builds 1, 3, 6
and 8, each a build that published a new document, and has it after the
unchanged builds that follow them. It violates the baseline `sheet-parts`
requirement "A nominal DXF artifact is built beside the solid" ("Each sheet
leaf SHALL produce a DXF artifact of its profile during the build"). The
node was born of `metamaquina-rebuild` (ADR-053), a printer frame of
laser-cut panels.

### The bug, reproduced on this base

By hand, `<scratch>/hand_build.sh` on `<pinned>` at `a9a93551`: a fresh
project `<scratch>/flatproj/` (`pyproject.toml` with `model =
"panel:Panel"`; `panel.py`, `Panel(Build123dSheetNode)`, `thickness = 3`,
`profile()` returning `Rectangle(60, 40) - Circle(5)`), `machinome build`
six times, `SOLID_BUILD_DIR` unset; logs `<scratch>/logs/before-<n>.log`,
listing `<scratch>/hand-build-before.txt`. "ezdxf" counts ezdxf's log lines,
written when the DXF is written (13 per file).

| build | before it | ezdxf | "already current" | `.dxf` after |
|---|---|---|---|---|
| 1 | empty build directory | 13 | 0 | absent |
| 2 | nothing changed | 13 | 1 | present |
| 3 | `touch panel.py` | 0 | 1 | absent |
| 4 | nothing changed | 13 | 1 | present |
| 5 | the `.dxf` deleted | 13 | 1 | present |
| 6 | nothing changed | 0 | 1 | present |

Every build exited 0. After builds 1 and 3 the build directory holds
`panel-Panel-d0d91173008b.{brep,brep.sources,stl,stl.piece-facts.json,stl.sources}`
and `viewer.json`; after the others also `panel-Panel-d0d91173008b.dxf` and
its record `.dxf.sources`. Build 5 shows the second half of the finding: the
build reports the model "already current" although the cut file it is about
to write again was missing.

On the project catalogue: `grep -rl -e Build123dSheetNode -e SheetLeafNode`
over the `.py` files of `/home/asa/devel/machinome/projects/` (build
directories and virtual environments excluded) names four files in two
projects: `3D-Printers/Metamaquina2/simulation/part.py` and its copy in that
repository's `.git/licensing-worktrees/adequation/`, where the name appears
only in a docstring ("This is not the framework's `Build123dSheetNode`"),
and `strandbeest/strandbeest/parts.py` (`LinkPlate`, `TrianglePlate`) and
`strandbeest/strandbeest/skeleton.py` (`FramePlate`). So one project uses
the node, in two files. Its build is cheap (7 to 13 s), so a scratch copy,
`<scratch>/strandbeest-copy/` (the project's files without `.git`, its build
directories, `export/` and caches), was built by `<scratch>/project_build.sh`
on `<pinned>` at `a9a93551`, its build directory `_build_delivery` (the
project's `.env`); logs `<scratch>/logs/strandbeest-before-<n>.log`, table
`<scratch>/strandbeest-before.txt`:

| build | before it | ezdxf | "already current" | `.dxf` | `.stl` | files |
|---|---|---|---|---|---|---|
| 1 | empty build directory | 91 | 0 | 0 | 18 | 91 |
| 2 | nothing changed | 91 | 1 | 7 | 18 | 105 |
| 3 | `touch strandbeest/parts.py` | 0 | 1 | 0 | 18 | 91 |
| 4 | nothing changed | 91 | 1 | 7 | 18 | 105 |
| 5 | every `.dxf` deleted | 91 | 1 | 7 | 18 | 105 |
| 6 | nothing changed | 0 | 1 | 7 | 18 | 105 |

The seven cut files (four `LinkPlate` parameter sets, two `TrianglePlate`,
one `FramePlate`) and their seven records are removed by the first build and
by the build after a touch. Nothing was written inside the project.

### What writes, what checks, what removes (read at `a9a93551`)

- **Writes.** `SheetLeafNode.materialize` (`machinome/node/sheet_leaf.py`)
  extends the B-rep base's and publishes `dxf_file` (`<basepath>.dxf`)
  through `publish_artifact`, which writes only when the file is not current
  and records it (`.dxf.sources`).
- **Decides preparation.** `SheetLeafNode._prepare_can_be_skipped`, a
  private override, is the B-rep base's rule and `_up_to_date(dxf_file)`.
  The B-rep base's rule (`BrepLeafNode._prepare_can_be_skipped`, since
  `bend-a-sheet`) is the leaf's (`optimize`, `rigid`, `.stl` and `.brep`
  current) and every path of `kept_artifacts()` current; a sheet leaf keeps
  nothing (`AbstractBaseNode.kept_artifacts` returns `()`), so the override
  is what makes a lost DXF come back on the next preparation.
- **Decides "already current".** `Builder._artifacts_are_current`
  (`machinome/core/builder.py`) reads each rigid node's `.stl`, a B-rep
  node's `.brep` and its `kept_artifacts()`, and the markings. It does not
  read the DXF, which is kept by no one: so build 5 above reports current.
- **Removes.** `Builder._sweep_unreferenced_artifacts`, run after every
  publication whose document bytes changed (and after an app's
  republication), removes every file of the build directory that the
  document does not reference and no node of the published tree declares in
  `kept_artifacts()`, its record with it, sparing only `viewer.json`,
  `errors.json`, `.brep`, locks and temporaries by name. The document names
  each part's model and markings, never its DXF. A first build publishes a
  new document; a `touch` alone changes it (`root.mtime`, warts entry). So
  the DXF is removed after exactly those builds. When the bytes are equal
  only transient files are swept, and the DXF, written by that build's
  preparation, stays.

The `sheet-parts` tests call `assemble()` (`tests/test_sheet_leaf.py`),
which prepares the leaf and never publishes or sweeps; that is how the
scenarios held while a build broke the promise.

## Goals / Non-Goals

**Goals:**

- After every successful `machinome build` of a model that holds a sheet
  leaf, the leaf's `.dxf` and its record are in the build directory.
- A build that finds the `.dxf` missing or stale while the `.stl` and
  `.brep` are current writes it again, without rewriting them.
- Proved by a real `machinome build` in a subprocess, red first.

**Non-Goals:**

- `profile()`, the DXF's layer (`0`, not the bent sheet's `CUT`), its DXF
  version, kerf: the questions the pilot set aside (plan
  `workflow/archive/bent-sheet-2026-12-13/plan.md`, "Not in this plan").
- Any change to the sweep's rules, the document, the leaf contract's
  members, or the B-rep base's kept-artifact rule.
- Rebuilding or editing any catalogue project.

## Decisions

### 1. The sheet leaf declares its cut file as its kept artifact

`SheetLeafNode.kept_artifacts()` returns `(self.dxf_file,)`, in the core
base, beside `materialize`, which publishes it.

`kept_artifacts()` is a declared member of the leaf contract (ADR-178,
`leaf-contract`: "the paths of the artifacts beyond its STL, BREP and
markings that a build keeps for it"); the DXF is exactly such an artifact,
and the sheet base answered `()`, which was false. Declaring it is answering
the declared question truly. The sweep then keeps it by declaration
(`collect_kept`, the `leaf-contract` scenario "A kept artifact survives the
sweep by declaration"), and its record with it (`currency.describes` maps
`.dxf.sources` to the `.dxf`), while the part is in the published tree; a
renamed or removed part's DXF is swept as any unreferenced artifact.

It goes on `SheetLeafNode`, not on `Build123dSheetNode`, because the
publication is the base's (`materialize`): every sheet backend writes the
same file through the same hook (`write_dxf`), so every sheet backend keeps
it. No new name: `dxf_file` stays, as the attribute the manual, the API
reference, the shop skill, the production export and the tests read.

Considered:

- **A sweep rule sparing `.dxf` by suffix**, as it spares `.brep`. The
  sweep names no kind of a node's artifact by design (its docstring; the
  scenario above checks it "with no rule of the sweep naming its suffix"),
  and a suffix would keep a renamed part's stale cut file forever. Refused.
- **Naming the DXF in the viewer document.** The document is the viewer's
  contract and versioned; a cut file is not something a viewer reads.
  Refused.
- **On the build123d adapter.** Leaves a second sheet backend with the same
  bug. Refused.

### 2. The private override of the preparation check goes

With `kept_artifacts()` returning `(dxf_file,)`, the B-rep base's rule is
the leaf's rule and `_up_to_date(dxf_file)`, which is what the override
computed: the two are the same function of the same files, for
`optimize = False` too (both false). Keeping the override would state the
rule twice; it is removed. The sheet base then defines no private member of
its own beyond `_validate_profile` and `_validate_thickness`, and the
builder's "already current" check, which already reads a rigid B-rep node's
`kept_artifacts()`, covers the cut file with no edit.

So `machinome/node/brep_leaf.py` and `machinome/core/builder.py` are not
changed.

*Corrected at implementation (departure 1, evidence.md section 4):* this
paragraph first said that a build finding the DXF missing would no longer
log "Published artifacts are already current". It still does, before and
after the fix. `Builder.build` runs the currency check after the model's
assembly, and the assembly has already prepared the leaf and written the
DXF again, so the check, which now reads it, finds it current. What a user
sees change is only that the cut file stays: after a build that publishes a
new document it is kept, and a lost one comes back on the next build as it
did before (hand build 5, before and after).

**What `_materialized()` now means for a sheet leaf.** The B-rep base's
check runs after a leaf's `materialize` has returned and refuses a kept
artifact left not current, naming the node, its class and the path
(`bend-a-sheet`, ADR-204). For a sheet leaf it now checks the DXF. The
base's `materialize` publishes it through `publish_artifact`, which either
publishes it current or raises, so a sheet leaf that keeps the base's
`materialize` never meets the refusal. A sheet class whose own `materialize`
did not call the base's would now be refused where before it would have
been prepared on every build with no DXF; no such class exists in the
repository (the two sheet classes are `SheetLeafNode` and
`Build123dSheetNode`, neither overriding it past the base) or in the
catalogue (`strandbeest`'s three sheet classes define `profile()` only).

### 3. Nothing else reads or removes the cut file differently

Read at `a9a93551`:

- **Production export** (`machinome/model.py` `_ensure`, called by
  `machinome/production/profile.py` for a `Cut` line): reads
  `getattr(node, 'dxf_file')`, prepares a stale leaf by
  `_prepare_can_be_skipped()` then `render`, `validate`, `materialize`, and
  copies the file's bytes into its own staging directory. The predicate's
  value is unchanged (Decision 2) and it does not call `_materialized()`, so
  the production path is unchanged. It recognises sheet parts by
  `isinstance(node, SheetLeafNode)` (`nominal_dxf`), unchanged.
- **The viewer document**: names each part's `model` and `markings`, and
  the app's files; never a DXF. Unchanged, so no document version moves.
- **Markings**: built in `_prepare` after and outside the skip decision,
  each by its own currency, referenced by the document; unrelated to the
  DXF, and the DXF is not one.
- **The sweep's records**: the DXF's `.dxf.sources` goes and stays with it
  (Decision 1). Its record is not transient, so the transient-only sweep of
  an unchanged publication never touched it and still does not.
- **Other removers** (`grep` for `os.remove`, `.unlink(`, `shutil.rmtree`
  under `machinome/`): the verdict store's own files, `currency.drop` (a
  record), the builder's error file and build-directory link, the export
  and production staging directories, a lock file and a render's temporary
  files. None touches a published DXF.

### 4. The golden fixtures do not move

`tests/leaf_contract_golden.py` (7 fixtures, 77 values) builds its sheet
fixture, `tests/sheet_project/frame_panel.FramePanel`, by `assemble()`, and
`tests/brep_engine_golden.py` (7 fixtures) its `Panel(Build123dSheetNode)`
the same way. `assemble()` prepares through the same predicate (Decision
2) and the same `materialize`, writing the same files with the same stamps
and records; neither script publishes or sweeps. So both are expected to
report what they reported at `bend-a-sheet`'s close: `7 fixtures, 0
differences` and `7 fixtures, 77 values, 0 differences, 26 expected`. Any
other line is a finding to explain, never a golden file to rewrite.

### 5. Records, manual, skill, ADRs

- **Manual.** `docs/howto/sheet-parts.rst` says every sheet part "writes a
  DXF of its profile beside its `.stl` and `.brep` ... whenever a build
  produces them", which a build broke and now keeps; `docs/reference/api.rst`
  (`dxf_file`), `docs/concepts/publishing.rst` and `node-tree.rst` (a `.dxf`
  beside a sheet part) hold. No edit.
- **Shop skill** (`packages/machinome-studio/.../machinome-api/SKILL.md`):
  the sheet row, `dxf_file is its path`, the build directory's `.dxf` for a
  sheet part, and `flat_file, = node.kept_artifacts()` for a bent sheet all
  hold. Nothing a user writes changes. No edit.
- **`docs/architecture.md`**: the synthesis says a sheet leaf's DXF is
  "under the same freshness rules, which its skip guard also requires"
  (line 684); it becomes "declared in `kept_artifacts()`, so a build keeps
  it and, as every B-rep leaf's kept artifact, it is in the leaf's currency
  (ADR-204)". One clause.
- **ADRs.** No new ADR: the change applies ADR-204's accepted rule ("a
  B-rep leaf's kept artifacts join its currency") to a node that should
  have declared its artifact, and decides nothing architectural. Two notes:
  ADR-053's status line gains that the DXF's guard, which it put in the
  preparation check, is since `keep-the-cut-file` its declaration as the
  sheet leaf's kept artifact under ADR-204's rule, and that a build keeps it
  by that declaration; ADR-204's consequence "Neutral: the flat sheet node
  is unchanged; its DXF is removed by a build that publishes a new document"
  gains that `keep-the-cut-file` fixed it.
- **The leaf contract stays at version 3.** No declared member is added,
  removed, renamed or given another meaning: `kept_artifacts()` asks the
  same question, and the sheet base now answers it truly. A sheet backend
  outside the core is the only reader that could notice, and none exists
  (the build123d package's adapter is the only one, in this repository).
- **Warts.** `workflow/README.md` says `warts.md` "holds open findings
  only: a resolved entry leaves it for a dated archive that keeps the text
  and says what closed it". So the entry, with its heading, moves to
  `workflow/archive/keep-the-cut-file-<date>/resolved.md` (dated by this
  change's archive), its text as it stands and a paragraph saying what
  closed it, in the form of `archive/fix-warts-3-2026-10-06/resolved.md`.
  Several entries of October 2026 were instead marked "**Fixed (date)**" in
  place; the README is followed here, as the stated convention.
- **Changelogs.** One `Unreleased` bullet each in `HISTORY.rst` and
  `docs/project/changelog.rst`, for a user: the cut file stays after every
  build, and a lost one is written again.

### 6. The proof

Red first on `<pinned>`, for the right reason: a new test class in
`tests/test_sheet_leaf.py` runs a real `machinome build` (`python -c 'from
machinome.cli import manage; manage()' build`, the pattern of
`ProjectBuildTest` in `tests/test_bent_sheet.py`, `SOLID_BUILD_DIR` removed
from the subprocess's environment because `tests/base.py` and
`tests/test_snapshot.py` set it process-wide) of a one-part project it
writes into a temporary directory, the warts entry's project, through the
sequence: first build, unchanged build, the source's modification time
advanced, unchanged build, the `.dxf` deleted, build. After each it records
whether the one `.dxf` and its record are present, and asserts the whole
sequence at once, so the red names every build that lost it: at the base,
absent after builds 1 and 3. Around the last build it also asserts that the
`.stl` and `.brep` were not rewritten (inode, `st_mtime_ns`, size). Its
docstring says that the tests calling `assemble()` are what hid the bug.
The project is written by the test rather than kept as a fixture directory,
so it is the reproduction exactly; its five builds cost about 25 s.

Then: the new test green; `tests/test_sheet_leaf.py`,
`tests/test_kept_artifact_currency.py`, `tests/test_bent_sheet.py`,
`tests/test_leaf_contract_reach.py` green; both golden checks; the hand
build and the `strandbeest` copy repeated; the whole core suite on `<pinned>`
at the base and after, compared test by test with the junit files
(`<scratch>/../junit_compare.py`); on `<ocp8>` only the four named modules
and the new test; flake8 at `--max-line-length=89` over the changed files
and `tests`, compared with the base.

## Risks / Trade-offs

- [A sheet class that overrides `kept_artifacts()` without the base's
  answer loses its DXF from the sweep and from its currency] → It would have
  to do so on purpose; none does in the repository or the catalogue. The
  docstring says the base keeps the DXF.
- [A sheet class whose `materialize` skips the base's is now refused] →
  Decision 2: none exists, and the refusal names the node and the path.
- [The new test spends about 25 s of subprocess builds in the default
  suite] → It is the only test that runs the path the bug lived on; the
  bent sheet's equivalent runs only on OCP 8.

## Migration Plan

None. A project's next build keeps its cut files, and writes any a previous
build removed. Rollback is reverting the change; nothing on disk depends on
it.

## Open Questions

None.

## Review before the planning commit

The repository agent (the orchestrator) read the proposal, the spec delta
and the tasks, and checked the plan commit `a9a93551`. Its rulings, made
under the pilot's standing delegation and not by the pilot's own reading:

1. The design stands as verified: the declaration on the core sheet base,
   the private override removed, no edit to `brep_leaf.py` or `builder.py`.
2. Warts: the README's way, the resolved entry in
   `workflow/archive/keep-the-cut-file-<date>/resolved.md`.
3. The new test in `tests/test_sheet_leaf.py`, its project written inline.
4. The existing sentence "The build SHALL treat the sheet leaf's work as
   skippable only when the DXF is current ..." stays beside the new ones.
5. The ADR-204 path correction in the plan commit stays.
6. No new ADR; the two notes as proposed (Decision 5).

Two additions:

- **A sheet part that is not the root.** Beside the `strandbeest` copy,
  whose sheet parts lie under an assembly, the hand build gains a project
  whose model is a `FusionNode` of a `Build123dSheetNode` and one other
  B-rep part, through the same sequence, before and after the fix,
  recording whether the fused sheet part's `.dxf` is there after each
  build. If it is not there after the fix, the work stops and the evidence
  goes to the orchestrator rather than the fix widening.
- **Closing tasks** in tasks.md: the stop for review, the archive,
  `openspec validate --specs --strict`, the completed evidence, the one
  implementation commit, nothing pushed.

## Review at the implementation checkpoint

The repository agent (the orchestrator) read the whole diff, ran
`tests/test_sheet_leaf.py` on the pinned kernel (40 passed), and checked
that with `kept_artifacts()` returning nothing two of its tests fail (the
new build test and the missing-DXF one). Its rulings, under the pilot's
standing delegation and not by the pilot's own reading:

1. **One spec sentence reworded.** Departure 1 shows that a user cannot
   observe "A build SHALL NOT take its published model as current while a
   sheet leaf's DXF is missing or stale": the build still logs "already
   current", because its check runs after the assembly has written the
   file again. In the `sheet-parts` delta that sentence and the one after
   it become one observable sentence: a build that finds a sheet leaf's DXF
   missing or stale SHALL write it again, without rewriting a current STL or
   BREP. The two new scenarios stay as they are. `kept_artifacts()`'s
   docstring and the proposal's summary of the delta now say only what was
   measured: the leaf is prepared again while the cut file is missing or
   stale, which writes it again.
2. Accepted as they are: design.md and proposal.md as corrected for
   departure 1, going in with the implementation commit; the bent sheet's
   `HISTORY.rst` sentence (departure 2); the fused children's `.stl`
   behaviour, recorded only.
3. `tests/test_layers.py::PageTest::test_x1_the_exported_page_shows_one_layer_through_its_own_app`,
   red at the base and after, is out of scope and stays named in
   evidence.md as red at the base.
