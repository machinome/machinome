# Evidence: `run-on-ocp-8`

The first of the two changes of `workflow/ongoing/bent-sheet.md`. Bench
`machinome/WTs/bent-sheet`, branch `bent-sheet`, cut from 403b6854 ("plan: a
part folded from sheet stock, and its flat"). Planning commit 12db0e54,
reviewed before it by the repository agent (the orchestrator) under the
pilot's standing delegation, not by the pilot's reading of the text; the
four corrections of that review are in the planning commit (design.md,
"Review before the planning commit"). Applied on 13 December 2026.

`<bench>` is `/home/asa/devel/machinome/machinome/WTs/bent-sheet`; `<scratch>`
is `/tmp/claude-1000/-home-asa-devel-machinome/825e689c-ad1d-476e-9bdc-b7df95719fc5/scratchpad/`,
where every log, junit file and script named below is kept, never in the
bench. `<pinned>` is `<bench>/.venv/bin/python`; `<ocp8>` is
`/home/asa/devel/machinome/machinome/WTs/ocp8-local/.venv/bin/python`. Every
suite ran from `<bench>/packages/machinome` with its interpreter's `bin/`
first on `PATH`, `-q -rs -p no:cacheprovider --junitxml=...`, one pytest
process at a time.

## 1. Baseline

### 1.1 The base

```
$ git -C <bench> log --oneline -2
12db0e54 Propose run-on-ocp-8: the B-rep engine and the STEP node run on OCP 8.0 as well, the declared kernel unchanged
403b6854 plan: a part folded from sheet stock, and its flat
$ git -C <bench> rev-list --count 403b6854..HEAD
1
```

The planning commit holds the six files of the change directory and
nothing else. The environments' versions are design.md's ("The two
environments"): pinned OCP 7.8.1.1 / cadquery 2.7.0 / build123d 0.10.0;
OCP 8 rebuilt (`READY` 10:45:34 UTC) OCP 8.0.1.1 / cadquery 2.9.0.dev0 /
build123d 0.14.0 / `ocpsvg` 0.7.0 / `ocp-gordon` 0.3.1 / molejo 0.2.0 from
PyPI. In both, every one of the 18 `machinome*` distributions is editable
from `<bench>/packages/`.

### 1.2 The proposal-phase runs (not rerun)

design.md, probes 1 to 4 and "The baseline and the reds": pinned base `1
failed, 5135 passed, 24 skipped, 13645 subtests passed in 763.89s`
(`base-pinned.xml`); OCP 8 base, first environment, `4 skipped, 23 errors`
at collection (`base-ocp8.txt`) and, past collection, `250 failed, 4321
passed, 22 skipped, 85 errors, 13272 subtests passed in 552.09s`
(`base-ocp8-cont.xml`, `base-ocp8-classes.txt`).

### 1.3 The golden script at the base, pinned

```
$ env -C <bench>/packages/machinome <pinned> tests/brep_engine_golden.py --check
golden comparison: 7 fixtures, 0 differences
exit 0   (4.7 s)
```

### 1.4 The lint base

`flake8 --max-line-length=89 ../machinome-engine-brep/machinome
../machinome-node-step/machinome tests` from `<bench>/packages/machinome`:
1339 lines, 28 of them in `brep.py` or `step.py` (`1.4-lint.txt`).

## 2. Red first

### 2.1 The gate, pinned (`2.1-gate-red.txt`)

`tests/test_kernel_spellings.py` written before any module edit:

```
14 failed, 4 passed in 1.98s     (the 14 are subtests)
```

- `test_each_module_has_one_block`, both modules: "has no single block
  between ...".
- `test_no_moved_spelling_is_named_outside_its_block`: the engine names
  `TopTools_*` and `TopoDS.*_s` on its import line and at every call site;
  the STEP module `TDF_LabelSequence` at lines 72, 192, 212, 888.
- `test_no_function_reads_a_box_it_builds_with_get`: engine
  `['_boundary:373', 'bounds:725', 'face_bounds:751']`, STEP
  `['_bounding_box:121']`.
- `test_each_bound_name_is_the_running_kernels_spelling`, eight subtests:
  `AttributeError: module 'machinome.engine.brep' has no attribute
  '_ShapeList'` and the rest, and `'machinome.node.step' has no attribute
  '_LabelSequence'`.

The fifth test, `test_the_box_reader_gives_each_limit_open_or_closed`, and
the `_box_limits` rows were added after the departure of 4.2 (below); at the
base they fail alike (`_box_limits` absent).

### 2.2 The real red, OCP 8 rebuilt (`2.2-ocp8-red.txt`)

`tests/test_brep_engine.py tests/test_step_node.py
tests/test_step_assembly.py tests/test_kernel_spellings.py`,
`--continue-on-collection-errors`: `7 failed, 4 passed, 10 errors`; nine
`ImportError: cannot import name 'TopTools_IndexedDataMapOfShapeListOfShape'
from 'OCP.TopTools'` and two `cannot import name 'TDF_LabelSequence' from
'OCP.TDF'`.

## 3. The blocks

- 3.1 `brep.py`: the block of design.md Decision 1, verbatim, in place of
  the `OCP.TopTools` import; eleven call sites renamed (`_ShapeMap` 2,
  `_ShapeList` 2, `_EdgeFaceMap` 1, `_to_face` 4, `_to_edge` 2,
  `_to_solid` 1, `_to_vertex` 1).
- 3.2 the box readers: see the departure of 4.2; the final code reads each
  box through `_box_limits`, bound in the block.
- 3.3 `step.py`: `_LabelSequence` in its block, three call sites; its
  `_box_limits` likewise; `_bounding_box` reads through it.
- 3.4 `git diff --stat`: the two modules only (`brep.py` 64 lines changed,
  `step.py` 29). The lint of 1.4 again: 1339 lines, equal line for line to
  1.4's once line numbers are stripped.
- 3.5 the gate: `<pinned>` `5 passed, 30 subtests passed in 1.85s`;
  `<ocp8>` `5 passed, 30 subtests passed in 1.26s`.

## 4. The proof on the pinned kernel

### 4.1 The golden script

```
$ env -C <bench>/packages/machinome <pinned> tests/brep_engine_golden.py --check
golden comparison: 7 fixtures, 0 differences
exit 0
```

(`4.1-golden-final.txt`, on the final code; it also gave 0 differences on
the corner reading of 3.2 before the departure, `4.1-golden-after.txt`.)

### 4.2 `Get()` against the corners, bit for bit (`box_bits.py`, `4.2-box-bits-corners.txt`)

Sixteen shapes (the six built golden fixtures, the molejo spring, a box, a
cylinder, a sphere, a torus and a cone, each also rotated and translated),
every face, `float.hex` of the six numbers:

```
    16  AddOptimal_s
    16  AddOptimal_s + gap
    68  Add_s False
    68  Add_s False + gap
    68  Add_s False + open
    68  Add_s False + whole
    68  Add_s True (meshed)
    68  Add_s True (meshed) + gap
boxes compared: 440 differing: 68
```

The 68 that differ are every open box. `probe_open.py` isolates it, on a box
of two points enlarged by 0.5, opened on one side at a time:

```
OCP 7.8.1.1
open Ymin  Get (0.5, -inf, 2.5, 4.5, 5.5, 6.5)  Corner (0.5, -inf, 2.5, 4.5, inf, 6.5)
open Zmin  Get (0.5, 1.5, -inf, 4.5, 5.5, 6.5)  Corner (0.5, 1.5, -inf, 4.5, 5.5, inf)
open Ymax  Get (0.5, 1.5, 2.5, 4.5, inf, 6.5)   Corner (0.5, 1.5, 2.5, 4.5, 5.5, 6.5)
open Zmax  Get (0.5, 1.5, 2.5, 4.5, 5.5, inf)   Corner (0.5, 1.5, 2.5, 4.5, 5.5, 6.5)
OCP 8.0.1.1
every side: Corner and GetXMin..GetZMax agree, each open side infinite
```

OCP 7.8's `CornerMax()` reads the lower open flags for y and z; OCP 8 has
it right. Every closed box (372) agrees bit for bit, and a void box raises
`Standard_ConstructionError: Bnd_Box is void` through `Get()`, `CornerMin()`,
`CornerMax()` and `engine.bounds` of an empty compound.

### 4.3 The box readers' cost (`time_boxes.py`, `4.3-timing.txt`)

The base engine read from `git show 403b6854:...` and executed as a module
of its own, against the installed final one; a plate with 400 holes, one
solid of 406 faces; 31 samples of 20 calls each, base and final
alternating; both give the same numbers (checked by bytes in the script):

```
face_bounds(solid) | base median 2.3760 ms IQR 2.3594-2.6123 | now median 2.3882 ms IQR 2.3298-2.6046 | now/base 1.0051
bounds(solid)      | base median 0.8296 ms IQR 0.8275-0.8364 | now median 0.8282 ms IQR 0.8269-0.8331 | now/base 0.9983
_boundary(solid)   | base median 12.9915 ms IQR 12.6924-13.5136 | now median 12.9277 ms IQR 12.7539-13.5032 | now/base 0.9951
```

No measurable difference: the medians are within 0.5 % and every IQR
overlaps. That is the final code, whose pinned path calls `Get()` itself;
the corner reading was not timed, being refused by 4.2.

### 4.4 The whole suite, pinned (`after-pinned.txt`, `.xml`)

```
1 failed, 5140 passed, 24 skipped, 55 warnings, 13675 subtests passed in 711.85s (0:11:51)
```

Test by test against the base (`junit_compare.py base-pinned.xml
after-pinned.xml`): 0 outcomes differ; 0 tests only in the base; 5 only
after, the gate's five tests (30 subtests: 13645 + 30 = 13675). The one
failure is the base's
`test_profile_documentation.py::...::test_released_status_changelog_and_history`
(`'current source'` in `docs/project/status.rst`); the 24 skips are the
base's.

## 5. The proof on OCP 8 (rebuilt environment)

### 5.1 The whole suite (`after-ocp8.txt`, `.xml`)

```
17 failed, 5126 passed, 24 skipped, 51 warnings, 13673 subtests passed in 614.34s (0:10:14)
```

Against 4.4 test by test: 16 tests pass on the pinned kernel and fail here;
none passes here and fails there; the 17th failure is the docs test,
failing on both. The 16, grouped (`junit_classify.py`):

- **(a) molejo's: 16.** Every one `AttributeError: module
  'OCP.OCP.TopoDS.TopoDS' has no attribute 'Shell_s'. Did you mean:
  'Shell'?`, last frame `site-packages/molejo/_occt.py`:
  `test_molejo_adapter` 9 (`MolejoExactTest` 7, `MolejoExactAssertionTest`
  2), `test_flexible_verdict_identity` 6, `test_brep_currency`
  `CurrencyTest::test_a_molejo_node_at_a_binding` 1. molejo 0.2.0 from
  PyPI, as the orchestrator chose; molejo's branch `run-on-ocp-8` is its
  fix, outside this change.
- **(b) another version's: 0** in the suite (see 5.2 for the golden
  digests).
- **(c) this change's: 0.**
- **(d) the environment's: 0.** The 17 markings failures of the first
  environment (design.md, probe 4) pass in the rebuilt one.

The 13 base failures design.md inferred to be the engine's import
(`test_content_verified_currency` 5, `test_named_models` 5,
`test_tessellation_precision` 2, `test_retained_builder_generation` 1) all
pass here, which confirms the inference. The 24 skips are the pinned
kernel's (the four FreeCAD ones included: the FreeCAD node runs on neither).
The spec scenarios on OCP 8 are run by `test_brep_engine.py`,
`test_brep_geometry.py` and the culling and witness modules (the engine's
operations) and by `test_step_node.py` and `test_step_assembly.py` (a STEP
document read), all passing here but the two vendor-STEP skips.

### 5.2 The golden fixtures on OCP 8 (`5.2-golden-ocp8.txt`, `golden_but_molejo.py`, `5.2-golden-but-molejo.txt`)

`tests/brep_engine_golden.py --check` on `<ocp8>`: exit 1 at the molejo
spring, the same `Shell_s` (a). The six other fixtures through the script's
own functions:

```
== pinned
6 fixtures (molejo spring left out): 42 fields equal, 0 differ
== ocp8
DIFFERS build123d_bored_block.brep_sha256
DIFFERS build123d_sheet_panel.brep_sha256
DIFFERS mixed_backend_fusion.brep_sha256
6 fixtures (molejo spring left out): 39 fields equal, 3 differ
```

Class (b): the BREP bytes of the three fixtures build123d makes (the mixed
fusion holds a build123d part) differ under build123d 0.14 on OCCT 8; their
STL digests, volumes, solid counts, optimal boxes and face-box digests are
equal, and the three CadQuery-made and STEP fixtures are equal in every
field. Not a failure of this change; the golden file is the declared
kernel's and is not touched.

## 6. Records

- 6.1 `HISTORY.rst` (the root's; `packages/machinome/HISTORY.rst` links
  to it): the bullet of design.md Decision 6, its first sentence's "and read
  boxes by their corners" replaced (departure 2; final wording in 8.3).
- 6.2 `docs/project/changelog.rst`: Decision 6's bullet, verbatim.
  `test_release_records.py`, `test_docs_structure.py`,
  `test_profile_documentation.py` and the gate: `1 failed, 66 passed, 6829
  subtests passed`, the failure the base's docs test.
- 6.3 `workflow/ongoing/bent-sheet.md`: item 1 of "The changes" gains
  "Implemented on the bench, not integrated (change `run-on-ocp-8`)".

## 7. Validation

- 7.1 `openspec validate run-on-ocp-8 --strict`: `Change 'run-on-ocp-8' is
  valid`.
- 7.2 `git -C <bench> status --short`: ` M HISTORY.rst`, ` M
  packages/machinome-engine-brep/machinome/engine/brep.py`, ` M
  packages/machinome-node-step/machinome/node/step.py`, ` M
  packages/machinome/docs/project/changelog.rst`, ` M
  packages/machinome/workflow/ongoing/bent-sheet.md`, `??
  packages/machinome/tests/test_kernel_spellings.py`, and this file and
  `tasks.md`. No manifest, no lock, nothing describing an OCP 8 install.

## Departures from the design

1. **Boxes are read by a per-kernel reader, not by the corners** (Decision
   2). The bit comparison the review asked for (4.2) found that OCP 7.8's
   `CornerMax()` gives another upper y or z than `Get()` on a box open at
   ymin or zmin (or ymax, zmax), so the corner reading could change a result
   on the declared kernel for any shape with an infinite face. Each block
   therefore binds `_box_limits`: `Bnd_Box.Get` itself where the running OCP
   has no `GetXMin` (OCP 7.8, so the pinned kernel calls `Get()` exactly as
   at the base), else a function returning OCP 8's six getters (not its
   corners, though on OCP 8 they agree), which Decision 2 had named as the
   alternative with "the corners" on OCP 8. The gate gained the six getters
   and the corners among the moved spellings of both modules, `_box_limits`
   in its identity check (`is Bnd_Box.Get` on OCP 7.8; on OCP 8 a callable,
   checked by value), and a fifth test reading a closed box and each
   one-side-open box through each module's reader. design.md, the proposal
   and tasks.md were revised to the reader as built in the implementation
   commit, at the orchestrator's review (section 8); the planning commit
   holds the text as ratified.
2. **The changelog wording** of `HISTORY.rst` says "collection types,
   downcasts and box limits OCP 8 renamed" in place of "and read boxes by
   their corners", which departure 1 made untrue.
3. **The engine's `from machinome.engine import ...` moved above the
   block**, so the block follows every import and the module gains no
   E402 (the engine has no per-file ignore). Nothing else moved.
4. **4.3 (timing) ran before 4.4** and the tasks were renumbered at the
   planning commit accordingly; the timing measured the final code only.
5. **The golden comparison on OCP 8 (5.2)** used a scratch wrapper over the
   script's own functions, since the script stops at the molejo fixture.
6. **The changelogs were edited while 4.4 ran**; the records tests were
   rerun after it (6.2).

## 8. The review of the implementation, and the records closing

Reviewed on 13 December 2026 by the repository agent (the orchestrator)
under the pilot's standing delegation, not by the pilot's reading of the
text. Departure 1 accepted as the better design (the pinned kernel keeps
calling `Bnd_Box.Get` itself; the corner reading refused on evidence), and
departures 2 to 6 accepted. The orchestrator's own verification:

- the gate on the pinned kernel and on OCP 8: `5 passed, 30 subtests
  passed` on each;
- `tests/brep_engine_golden.py --check` on the pinned kernel: `7 fixtures,
  0 differences`;
- a fault planted in the engine's OCP 8 reader (the y and z lower limits
  swapped) was caught on OCP 8 by the gate (7 subtest failures in
  `test_the_box_reader_gives_each_limit_open_or_closed`) and, without the
  gate, by
  `test_face_box_culling.py::ConservativeUnderTriangulationTest::test_face_boxes_reach_the_exact_radius_under_a_triangulation`;
  the fault removed, both green again;
- with molejo's unreleased branch `run-on-ocp-8` first on `PYTHONPATH`
  (its working tree at planning commit a21761c plus its uncommitted
  implementation), `tests/test_molejo_adapter.py
  tests/test_flexible_verdict_identity.py tests/test_brep_currency.py` on
  OCP 8: `66 passed`. Class (a) is molejo's alone, and its fix clears all
  16. The environment itself still holds PyPI molejo 0.2.0.

Corrections made before the implementation commit, at that review:

1. design.md (Decision 1's block, Decision 2 retitled and rewritten as the
   per-kernel reader with the corner reading under "Considered" and the
   measurement that refused it, Decision 3, the proof table, Decision 4's
   list of checks, Decision 6's bullet, the risks, a section "Revised on
   implementation evidence"), proposal.md ("What Changes" and the
   capabilities note) and tasks.md (3.2, 3.3, 4.2) now describe what was
   built. The planning commit 12db0e54 is not amended; it holds the text
   as ratified.
2. The gate's module docstring says what the modules do: each box read
   through `_box_limits`, never the corners; and what the gate checks,
   (a) to (d). (While correcting it, the docstring and design.md were found
   to claim that the gate's fifth test reads a whole box; it reads a closed
   box and each one-side-open box. The text was corrected, not the test;
   the whole box was checked by `probe_open.py` on both kernels.)
3. `HISTORY.rst` and `docs/project/changelog.rst` read against the final
   design: neither names the corners. The history bullet's "collection
   types, downcasts and box limits OCP 8 renamed" (departure 2) was
   tightened to "the collection types and downcasts OCP 8 renamed, and a
   box's limits through OCP 8's own getters where its binding cannot return
   ``Bnd_Box.Get()``", since OCP 8 did not rename `Get()`; design.md
   Decision 6 carries the same text.

After the corrections, on the pinned kernel: the gate, the records and the
docs tests, `1 failed, 66 passed, 6829 subtests passed`, the failure the
base's docs test; the gate on OCP 8, `5 passed, 30 subtests passed`; lint
1339 lines, as at the base; `openspec validate run-on-ocp-8 --strict`
valid. Then, from `packages/machinome`:

```
$ openspec archive run-on-ocp-8 -y
brep-engine: + 1 added;  step-import: + 1 added
Change 'run-on-ocp-8' archived as '2026-12-13-run-on-ocp-8'.
$ openspec validate --specs --strict
Totals: 54 passed, 0 failed (54 items)
```

The archive reported 23/25 tasks, 8.1 and 8.2 being the archive and this
record; both were ticked in the archived `tasks.md` after it. The
implementation commit is the orchestrator's instruction, made by the
applier on the bench; the planning commit is not amended and nothing is
pushed.
   `workflow/ongoing/bent-sheet.md` changed in the one line of 6.3.
