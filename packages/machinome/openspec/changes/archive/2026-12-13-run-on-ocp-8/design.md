## Context

The first of the two changes of `workflow/ongoing/bent-sheet.md`, cut from
commit 403b6854 ("plan: a part folded from sheet stock, and its flat") on the
bench `machinome/WTs/bent-sheet`, branch `bent-sheet`. The pilot's rule for
the kernel, from that note: everything keeps working as it is and the
dependencies do not change; a user may move their own environment to OCP 8,
and there a bent sheet works; the recipe of that environment stays local.

Paths below are the repository's when they start with `packages/`, the
framework directory's (`packages/machinome/`) otherwise. `<scratch>` is
`/tmp/claude-1000/-home-asa-devel-machinome/825e689c-ad1d-476e-9bdc-b7df95719fc5/scratchpad/`.
Facts were measured on 13 December 2026 at 403b6854 unless marked
*inferred*.

### The two environments

- **Pinned**: the bench venv, synced from the lock. `cadquery-ocp`
  7.8.1.1.post1 (OCP 7.8.1.1), `cadquery` 2.7.0, `build123d` 0.10.0,
  `ocp-gordon` 0.2.2, `ocpsvg` 0.5.0, `manifold3d` 3.5.4, `molejo` 0.2.0,
  `numpy` 2.2.6, `trimesh` 4.4.9, `scipy` 1.18.1.
- **OCP 8**: `/home/asa/devel/machinome/machinome/WTs/ocp8-local/.venv`, built
  by the orchestrator outside the repository with dependency overrides,
  every bench package installed editable from the bench (each `machinome*`
  distribution's location is `<bench>/packages/<name>`). `cadquery-ocp`
  8.0.1.1.0 (OCP 8.0.1.1), `cadquery` 2.9.0.dev0 from CadQuery's master
  branch, `build123d` 0.14.0, `ocp-gordon` 0.3.1, `ocpsvg` 0.8.0; `manifold3d`
  3.5.4, `molejo` 0.2.0, `numpy` 2.2.6, `trimesh` 4.4.9, `scipy` 1.18.1, as
  pinned. Its recipe is not in the repository and this change adds none.
  Probes 1 to 4 and the OCP 8 base runs below were measured in this first
  build, whose `ocpsvg` 0.8.0 (requiring `nanocct` 8.0.2.1) came from an
  override that replaced build123d's own bound (probe 4).
- **OCP 8, rebuilt** (`READY` written 2026-12-13 10:45:34 UTC), without that
  override, so build123d 0.14.0's `ocpsvg>=0.7,<0.8` applies: `cadquery-ocp`
  8.0.1.1.0, `cadquery` 2.9.0.dev0, `build123d` 0.14.0, `ocp-gordon` 0.3.1,
  `ocpsvg` 0.7.0 (no `nanocct` installed), `manifold3d` 3.5.4, `molejo`
  0.2.0 from PyPI (deliberately: class (a) is measured as molejo is today),
  `numpy` 2.2.6, `trimesh` 4.4.9, `scipy` 1.18.1; 18 `machinome*`
  distributions, each editable from the bench. `ocpsvg.import_svg_document`
  on `badge.svg` there yields `OCP.OCP.TopoDS.TopoDS_Face`. The OCP 8 proof
  of this change runs only in this build.

### The census: what in the repository uses OCP

`grep -rln` for `OCP` imports over every `*.py` under `packages/`, then each
hit read:

- `packages/machinome-engine-brep/machinome/engine/brep.py`: 24 `from OCP`
  imports, among them `OCP.TopTools`'s three collections (lines 61-62, used
  at 144, 203, 205, 362, 396), the `TopoDS` downcasts `Solid_s`, `Face_s`,
  `Vertex_s`, `Edge_s` (151, 155, 159, 164, 367, 485, 490, 495) and
  `Bnd_Box.Get()` (373, 725, 751).
- `packages/machinome-node-step/machinome/node/step.py`: 13 `from OCP`
  imports, among them `TDF_LabelSequence` (72; used at 192, 212, 888) and
  `Bnd_Box.Get()` (121).
- `packages/machinome-node-freecad/machinome/node/freecad/adapter.py`:
  `BRep_Builder`, `BRepCheck_Analyzer`, `BRepTools.Read_s`, `TopoDS_Shape`;
  none moved (probe 1). Its `__init__` names `OCP` only in `require_extra`.
- `packages/machinome-node-molejo/machinome/node/molejo.py`: `OCP` only in
  `require_extra`; it imports `molejo.brep`, which imports OCP itself.
- `packages/machinome/machinome/_verdict_store.py`: reads the installed
  version of the distribution `cadquery-ocp` as a key; no import.
- The CadQuery and build123d node modules, the mesh engine, the OpenSCAD,
  solid2, JSCAD and STL nodes, the viewer packages, the movie, the studio,
  the mechanics and the skills: no OCP import.
- Tests: 21 test modules and three fixture modules import OCP; none names a
  moved spelling (`grep` for `TopTools_`, `TDF_LabelSequence`,
  `TopoDS\.\w+_s`, `.Get()`: no hit). Scripts and measurements under
  `workflow/` and `openspec/changes/archive/` import OCP too; they are
  records, not code anything runs, and are not touched.

### Probe 1: the OCP names on each kernel

`<scratch>/probe_api.py` parses the engine, the STEP node, the FreeCAD
adapter, the molejo node and every test and fixture module, and checks that
each name imported `from OCP...`, and each capitalised attribute read off such
a name (a static method), exists on the running OCP. Pinned: 0 missing. OCP 8:
8 missing:

```
IMPORT OCP.TDF.TDF_LabelSequence
IMPORT OCP.TopTools.TopTools_IndexedDataMapOfShapeListOfShape
IMPORT OCP.TopTools.TopTools_IndexedMapOfShape
IMPORT OCP.TopTools.TopTools_ListOfShape
ATTR OCP.TopoDS.TopoDS.Edge_s
ATTR OCP.TopoDS.TopoDS.Face_s
ATTR OCP.TopoDS.TopoDS.Solid_s
ATTR OCP.TopoDS.TopoDS.Vertex_s
```

On OCP 8, `OCP.collections` has `List_TopoDS_Shape`,
`IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher`,
`IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher` and
`Sequence_TDF_Label`, and `TopoDS` has `Solid`, `Face`, `Edge`, `Vertex`. On
OCP 7.8 there is no `OCP.collections` and `TopoDS` has no `Face`. Every other
static method the sources call (`BRepTools.Read_s`, `BRepBndLib.Add_s`,
`TopExp.MapShapes_s`, `BRep_Tool.*_s`, `XCAFDoc_DocumentTool.ShapeTool_s`,
...) keeps its `_s` on OCP 8. The probe reads names, not methods called on
instances; those are covered by running the suite (probe 3).

### Probe 2: reading a box

`<scratch>/probe_box.py` and `<scratch>/probe_void.py`, on both kernels:

- `Bnd_Box.Get()` on OCP 7.8 returns the six numbers; on OCP 8 it raises
  `TypeError: Unable to convert function return value to a Python type!
  The signature was (self: OCP.OCP.Bnd.Bnd_Box) -> Bnd_Box::Limits`.
- `GetXMin()` ... `GetZMax()` exist on OCP 8 and **not** on OCP 7.8
  (`AttributeError`), which corrects the plan's note that they exist on both.
- `CornerMin()` and `CornerMax()` exist on both. On a box of two points
  enlarged by 0.5 they give the numbers `Get()` gives on OCP 7.8, the gap
  included, on both kernels.
- A void box (an empty compound's, through `AddOptimal_s`): on OCP 7.8
  `Get()`, `CornerMin()` and `CornerMax()` each raise
  `OCP.OCP.Standard.Standard_ConstructionError: Bnd_Box is void`; on OCP 8
  `CornerMin()` and `CornerMax()` raise the same, and `Get()` the
  `TypeError` above.

### The baseline and the reds (probe 3)

The whole core suite, one process each, from the framework's directory with
the interpreter's `bin/` first on `PATH`, `-q -rs -p no:cacheprovider
--junitxml`:

- **Pinned, 403b6854** (`<scratch>/base-pinned.txt`, `.xml`): `1 failed,
  5135 passed, 24 skipped, 55 warnings, 13645 subtests passed in 763.89s
  (0:12:43)`. The failure is
  `tests/test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`:
  `'current source' unexpectedly found` in `docs/project/status.rst`, which
  holds a section "Current source after this release". It reads three
  documents and no kernel, and it is red at the base; this change does not
  touch it and does not fix it. The 24 skips: four FreeCAD
  (`MACHINOME_FREECAD_ROOT` not set), networkx, the `jscad` command, fifteen
  app bundles (the viewer's JavaScript dependencies are not installed on the
  bench), two vendor STEP, the web snapshot end-to-end.
- **OCP 8, 403b6854** (`<scratch>/base-ocp8.txt`, `.xml`): `4 skipped, 23
  errors in 9.12s`; pytest stops at collection. Nineteen modules raise
  `ImportError: cannot import name 'TopTools_IndexedDataMapOfShapeListOfShape'
  from 'OCP.TopTools'` and four `cannot import name 'TDF_LabelSequence' from
  'OCP.TDF'`: `test_assembly_supported`, `test_brep_common_guard`,
  `test_brep_currency`, `test_brep_geometry`, `test_brep_input_copies`,
  `test_brep_placement_cache`, `test_build123d_adapter`,
  `test_face_box_culling`, `test_flexible_verdict_identity`,
  `test_import_step`, `test_intersection_memo`, `test_missing_source_file`,
  `test_molejo_adapter`, `test_no_class_name_recognition`,
  `test_resolved_brep_witness`, `test_shape_cache_observation`,
  `test_sheet_leaf`, `test_sparse_statics`, `test_step_assembly`,
  `test_step_node`, `test_verdict_store`, `test_witness_neighbourhood`,
  `test_witness_touching_pair`.
- **OCP 8, 403b6854, past collection** (`--continue-on-collection-errors`,
  `<scratch>/base-ocp8-cont.txt`, `.xml`): `250 failed, 4321 passed, 22
  skipped, 50 warnings, 85 errors, 13272 subtests passed in 552.09s
  (0:09:12)`. Of the tests passing on the pinned base, 298 do not pass here
  (`<scratch>/junit_classify.py`, `<scratch>/base-ocp8-classes.txt`):
  - 250 whose failure text (traceback, captured output) names
    `TopTools_IndexedDataMapOfShapeListOfShape`, raised from `brep.py`, in
    the test's process or a build subprocess (`core.builder` exit 1, the
    production export, `snapshot`, the verdict-store CLI, the tutorial);
  - 18 naming `TDF_LabelSequence`, raised from `step.py`;
  - 13 whose text names neither: 2 are `mock.patch` targets under
    `machinome.engine.brep` that cannot be resolved (`AttributeError: module
    'machinome.engine' has no attribute 'brep'`,
    `test_retained_builder_generation`, `test_tessellation_precision`), and
    11 are in-process builds reporting `BuildOutcome.FAILED` or a failed
    model whose cause the junit text does not carry
    (`test_content_verified_currency` 5, `test_named_models` 5,
    `test_tessellation_precision` 1); *inferred* the engine's import, and
    settled by tasks 5.1, after which the engine imports;
  - 17 in the markings' SVG reducer: `ValueError: unexpected shape type:
    TopoDS_Face` or `TopoDS_Wire`, and two assertions on that error, raised
    by `build123d/importers.py` line 490. Probe 4 shows why: in this
    environment `ocpsvg` is 0.8.0, which returns `nanocct.TopoDS.TopoDS_Face`
    (it requires `nanocct` 8.0.2.1, a second OCCT binding), not OCP's class,
    while build123d 0.14.0 declares `ocpsvg>=0.7,<0.8`; the environment's
    override `ocpsvg>=0.7` replaced that bound. This is the environment's,
    class (d) of Decision 3, and is reported to the orchestrator; nothing in
    the repository can or should answer it.
  - molejo's import failure is not yet visible: every molejo path imports the
    engine first, which fails earlier.

### Probe 4: build123d's SVG importer in each environment

`<scratch>/probe_svg.py` imports `tests/markings_project/decals/badge.svg`
with `ocpsvg.import_svg_document`, outside machinome: pinned, it yields
`OCP.OCP.TopoDS.TopoDS_Face`; OCP 8 environment,
`nanocct.TopoDS.TopoDS_Face`. `uv pip show ocpsvg` there: 0.8.0, requires
`nanocct`; build123d 0.14.0's metadata: `Requires-Dist: ocpsvg<0.8,>=0.7`.

## Goals / Non-Goals

**Goals:**

- The B-rep engine and the STEP module import and run on OCP 8.0.1.1 in the
  recorded environment, every one of their tests that passes on the pinned
  kernel passing there unless classified, with evidence, as another
  package's or another kernel version's difference (Decision 3).
- On the pinned kernel, every artifact and every test outcome as at the
  base.
- A gate on the pinned kernel, the only one CI runs, that keeps the moved
  spellings in their blocks.

**Non-Goals:**

- Any change to a manifest, the lock, an extra, a declared range or a
  comment stating one (`machinome-node-build123d`'s comment on `ocp-gordon`
  0.3 included).
- Declaring, documenting or testing in CI an OCP 8 environment; its recipe.
- molejo's OCP 8 import, and any test that fails on OCP 8 only for it.
- A test edited to pass on either kernel.
- The FreeCAD node on OCP 8: its tests need a FreeCAD runtime absent from
  both environments, so they skip on both; probe 1 found no moved name in
  its adapter, which is all this change can say.
- The bent-sheet node (`bend-a-sheet`).

## Decisions

### 1. One block per module names both spellings

Each of the two modules gets one block, right after its OCP imports, marked
by a comment that opens and closes it, which binds a private name to each
moved spelling:

```python
# The kernel's moved spellings. OCP 8 moved the collection types to
# OCP.collections under their template names and dropped the `_s` of
# TopoDS's downcasts; OCP 7.8, the binding this package declares, has the
# older spellings. Each is named here, the declared spelling first, and
# nowhere else in this module.
try:
    from OCP.TopTools import (
        TopTools_IndexedDataMapOfShapeListOfShape as _EdgeFaceMap,
        TopTools_IndexedMapOfShape as _ShapeMap,
        TopTools_ListOfShape as _ShapeList)
except ImportError:
    from OCP.collections import (
        IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher
        as _EdgeFaceMap,
        IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher as _ShapeMap,
        List_TopoDS_Shape as _ShapeList)
_to_solid, _to_face, _to_edge, _to_vertex = (
    getattr(TopoDS, f'{kind}_s', None) or getattr(TopoDS, kind)
    for kind in ('Solid', 'Face', 'Edge', 'Vertex'))
# A box's six limits: OCP 7.8's Bnd_Box.Get(), which OCP 8 cannot return to
# Python, else OCP 8's six getters, which OCP 7.8 lacks. Not the corners:
# OCP 7.8's CornerMax() reads the lower open flags for y and z.
if not hasattr(Bnd_Box, 'GetXMin'):
    _box_limits = Bnd_Box.Get
else:
    def _box_limits(box):
        return (box.GetXMin(), box.GetYMin(), box.GetZMin(),
                box.GetXMax(), box.GetYMax(), box.GetZMax())
# End of the kernel's moved spellings.
```

and every call site uses `_ShapeList()`, `_ShapeMap()`, `_EdgeFaceMap()`,
`_to_face(...)`, `_box_limits(box)` and so on. The STEP module's block binds
`_LabelSequence` from `OCP.TDF.TDF_LabelSequence`, else
`OCP.collections.Sequence_TDF_Label`, and the same `_box_limits`. The block
follows every import of the module, so it adds no E402.
The names are private: neither module exports them, and the engine's
contract names no collection type.

The declared spelling is tried first, so on OCP 7.8 the block binds the very
objects the base imported (the gate's check (c), Decision 4), and the module
runs the same calls on the same classes. The `except ImportError` is the
import of a name `OCP.TopTools` does not have, the one failure the block
answers; any other error propagates.

Considered:

- **A shared helper module** would hold the spellings once for both
  modules. In the core it would put OCP in the core, which `kernel-extras`
  forbids ("No module of the core SHALL import ... `OCP`"). In
  `machinome-engine-brep` it would add a second module to the engine's
  distribution, which the layout gate holds to its one module
  (`test_each_extension_directory_holds_only_what_distinguishes_it`), and
  the STEP module would name the engine's provider directly, which
  `kernel-extras` allows only at the seams. Refused: the duplication is one
  name in the STEP module.
- **A version test** (`OCP.__version__ >= '8'`) names a number where the
  question is whether a name exists; a 7.9 binding, which CadQuery 2.8
  required, may have either spelling. Refused.
- **Aliases written into OCP's modules** (`OCP.TopTools.TopTools_ListOfShape
  = ...` on OCP 8) would change the kernel's namespace for every other
  importer in the process, cadquery and build123d included. Refused.
- **`try`/`except` at each call site**: eleven places instead of two.
  Refused, as the orchestrator's brief asked.

### 2. A box is read by a reader bound per kernel

`bounds`, `face_bounds` and `_boundary` in the engine, and `_bounding_box`
in the STEP module, read a box's six limits through `_box_limits(box)`,
bound in each module's block (Decision 1): where the running OCP has no
`Bnd_Box.GetXMin` (OCP 7.8), `_box_limits` is `Bnd_Box.Get` itself, so the
pinned kernel calls `Get()` exactly as at the base, the same C function on
the same box; otherwise (OCP 8, whose binding cannot return `Get()`'s
result, probe 2) it is a function returning `GetXMin()` ... `GetZMax()`.
The capability asked is the getters' presence, as Decision 1 asks for the
collections'. A void box raises `Standard_ConstructionError` "Bnd_Box is
void" through `Get()` on OCP 7.8 as before, which `face_bounds` lets
propagate (`_boundary` checks `IsVoid()` first, unchanged).

On OCP 8 the six getters give each limit with the gap, and the infinity of
an open side, on a closed box, a whole box and a box open on any one side
(`probe_open.py`; the gate's fifth test covers the closed and one-side-open
boxes). There the corners agree with them.

Considered:

- **`CornerMin()` and `CornerMax()` on both kernels**, one spelling and no
  branch, proposed first and refused on measurement. Task 4.2 compared
  `Get()` with the corners bit for bit (`float.hex`) on 440 boxes of sixteen
  shapes on OCP 7.8: every closed box agreed (372: `Add_s` with and without
  triangulation as the engine and a meshed caller build them, `AddOptimal_s`,
  each with and without a gap, and whole boxes), and every open box differed
  (68). `probe_open.py` isolates it: OCP 7.8's `CornerMax()` reads the lower
  open flags for y and z, so a box open at ymin reads ymax infinite and one
  open at ymax or zmax loses its infinity, where `Get()` is right. An open
  box comes from an infinite face, which the engine does not build but an
  input could carry (*inferred*); the corners would then change a result on
  the declared kernel, which the requirement forbids.
- **`GetXMin()` ... on both kernels**: absent on OCP 7.8 (probe 2).

**Cost.** The pilot's rule that nothing changes on the pinned kernel
includes cost, and `face_bounds` is on a hot path (the per-face boxes
behind face-box culling). Task 4.3 timed `face_bounds`, `bounds` and
`_boundary` on one solid of 406 faces, the base engine against the final
one, 31 alternating samples of 20 calls: median ratios 1.0051, 0.9983 and
0.9951, every interquartile range overlapping, which is no measurable
difference, as expected of the same `Get()` called through a module
global.

### 3. Why the pinned artifacts cannot move, and the proof on each kernel

On OCP 7.8 the change binds the same classes and the same downcast
functions as the base, and `Bnd_Box.Get` itself as the box reader
(identity, checked by the gate; Decision 2). No writer, tolerance,
deflection, order or argument changes; `write_brep` and `write_stl` are not
touched. The pinned kernel therefore makes the same kernel calls on the
same objects as at the base; the proof confirms it on the artifacts and the
suite, and measures the cost.

The proof, each run one process at a time:

| Run | Kernel | Expected | Time |
|---|---|---|---|
| `tests/brep_engine_golden.py --check` before and after | pinned | exit 0 both: every `.brep`/`.stl` SHA-256, volume, solid count, optimal box and face-box digest of the seven fixtures as recorded | about a minute (*inferred*) |
| `Get` against the corners, every face of the fixtures and of rotated primitives, every kind of box of Decision 2, `float.hex` | pinned | the evidence that decided Decision 2: closed boxes equal, open boxes not | seconds |
| the box readers timed, base against after, medians and spread | pinned | no measurable slowdown | a few minutes |
| the whole core suite after, compared test by test with the base's junit | pinned | the base's outcomes (`1 failed`, the docs test, unchanged), plus the gate's tests passing | about 13 minutes (763.89 s at the base) |
| the gate | OCP 8 | green | seconds |
| the whole core suite after, compared test by test with the pinned after-run | OCP 8 | every test passing on pinned passes, but those classified below | about 10 to 13 minutes (552 s at the base, most geometry failing fast) |
| `tests/brep_engine_golden.py --check` | OCP 8 | recorded, not a gate: digests from another OCCT may differ | about a minute |

The whole core suite is run on each kernel, not a module list: it is about
13 minutes a run, and a list chosen in advance is how the spike's import
probe missed breakage. The package suites beside the core (movie, studio,
viewer, mechanics, skills) are not run: none imports OCP, the engine or the
STEP module (the census), and the movie's fixtures reach geometry only
through the core paths the core suite runs (*inferred*).

A test that passes on the pinned kernel and not on OCP 8 is classified by
the last frames of its traceback in the junit file:

- **(a) molejo's.** The traceback passes through `molejo/brep` (or the
  molejo node's `require_extra` admits OCP and molejo's import then fails
  on a moved OCP name). molejo's own repository fixes it; nothing here.
- **(b) another version's.** The kernel or a front end of the newer version
  gives another result: a digest or byte count from OCCT 8, a triangle
  count from its mesher, an API cadquery 2.9 or build123d 0.14 changed under
  a test or a node module other than the two this change edits. Each is
  listed with its evidence; none is fixed here, since fixing it would be
  a change for a kernel the framework does not declare. A finding that
  `bend-a-sheet` needs is raised to the orchestrator.
- **(c) this change's.** The failure is in `brep.py` or `step.py` on a name
  OCP 8 moved, renamed or no longer converts. This class must be empty
  after the change; a member found is fixed in the block and the proof
  rerun.
- **(d) the environment's.** The local environment does not hold the
  requirements its own packages declare, as probe 4 found for `ocpsvg`.
  Reported to the orchestrator, whose environment it is; the proof is rerun
  if the environment is rebuilt, and otherwise the class is listed with its
  evidence.

At the base (probe 3) every failure is the two imports, the 13 inferred
to be them, or (d); classes (a) and
(b) can only be seen once the engine imports, so they are measured at
tasks 5.1. The plan's spike reported identical results on both kernels
for seventeen geometry modules (452 passed, 3 failed, 2 skipped each way,
the three `manifold3d` 4.0.0's); that is a scratch measurement this change
does not rely on.

### 4. The gate on the pinned kernel

CI runs the pinned kernel only, so nothing there would notice a moved
spelling written again outside its block. `tests/test_kernel_spellings.py`
reads each module's file (located with `importlib.util.find_spec(...)
.origin`, as the leaf-contract reach test does) and checks:

- (a) the moved spellings of its table (the engine: the three `TopTools_`
  names, their three `OCP.collections` names, `TopoDS.<kind>_s` and
  `TopoDS.<kind>` for the four kinds; the STEP module: `TDF_LabelSequence`,
  `Sequence_TDF_Label`; both: the six getters `Get[XYZ]M(in|ax)` and the
  corners `CornerMin`/`CornerMax`, Decision 2's refused reading) occur only
  between the block's two marker comments;
- (b) no function calls `.Get()` on a name it binds to `Bnd_Box()`, so a
  box is read only through `_box_limits`;
- (c) on the running kernel, each private name the block binds is the very
  object the running OCP's spelling names (`is`), so on OCP 7.8 the block
  is shown to bind the base's classes and functions and `Bnd_Box.Get`
  itself; on OCP 8, where `_box_limits` is the block's own function, it is
  checked to be callable;
- (d) each module's `_box_limits` gives each limit of a closed box and of a
  box open on each side in turn, the open side infinite.

It runs on both kernels; (c) asks the running OCP which spelling it has.

The gate is a test, not a scenario of the specs: the requirements state the
behaviour (the modules run on OCP 8.0, and nothing changes on the declared
binding), and the blocks are this change's way of meeting it, which a later
binding may take away. The gate serves the OCP 8 requirement on the only
kernel CI runs, by keeping the known spellings where the blocks answer them;
it cannot see a name OCP 8 lacks that nobody has yet met.

### 5. No ADR

The change decides where two modules absorb a binding's renames, locally
and privately; no interface, contract, dependency or layout moves, and the
next binding may take the blocks away. The engine's own ADR-160 is
unaffected. If review judges the "declared binding plus a measured one"
stance itself a decision, it belongs with the pilot (Open Questions 1), and
an ADR would record that, not this mechanism.

### 6. The records

`HISTORY.rst`, under `Unreleased`:

```
* **The B-rep engine and the STEP node run on OCP 8.0 as well.** The
  engine and ``machinome.node.step`` read the collection types and
  downcasts OCP 8 renamed, and a box's limits through OCP 8's own getters
  where its binding cannot return ``Bnd_Box.Get()``, so they import and run
  on OCP 8.0.1.1 as measured in a recorded local environment (cadquery
  2.9.0.dev0, build123d 0.14.0). The declared dependencies are unchanged,
  OCP 7.8 among them, and so is every artifact on it; OCP 8 is not a
  supported or declared dependency. Change ``run-on-ocp-8``.
```

`docs/project/changelog.rst`, under `Unreleased`:

```
* The B-rep engine and the STEP node also import and run on OCP 8.0.1.1, as
  measured in one local environment; the declared dependencies, OCP 7.8
  among them, are unchanged, and OCP 8 is not a declared dependency.
```

No manual page, README or install page changes: none states a kernel
version this change moves.

## Risks / Trade-offs

- [OCP 8 is not exercised by CI, so a later edit can break it silently] →
  The gate keeps the known spellings in their blocks on the pinned kernel;
  a new name OCP 8 lacks would still pass CI. Recorded; the next OCP 8 run
  (`bend-a-sheet`'s) is the check.
- [The records say "runs on OCP 8" while the package declares
  `cadquery-ocp<7.9`] → The wording says "as measured in a recorded local
  environment" and "not a supported or declared dependency"; pip refuses to
  install the engine beside OCP 8 without overrides, which the user doing so
  supplies.
- [OCP 8's reader differs from `Get()`'s meaning on some box] → On OCP 7.8
  the reader is `Get()` itself, so the declared kernel is not exposed. On
  OCP 8 the six getters were checked on closed and one-side-open boxes
  (the gate's (d)) and on a whole box (`probe_open.py`); a fault planted in that reader was caught by the
  gate and, without it, by the face-box culling suite (evidence.md, the
  review of the implementation).
- [A later edit reads a box by its corners again] → The gate's (a) refuses
  the corners outside the block, with OCP 7.8's fault as the reason.
- [molejo's exact evaluation does not import on OCP 8] → Classified (a);
  molejo's change, in parallel.

## Migration Plan

Tasks in order: the baseline, the reds, the blocks and the box readings,
the proof on each kernel, the records. Rollback is a revert of the
implementation commit; nothing is installed or locked.

## Review before the planning commit

Reviewed on 13 December 2026 by the repository agent (the orchestrator)
under the pilot's standing delegation; this is not the pilot's own reading
of the text. Accepted with four corrections, made before the planning
commit: the spec deltas state the behaviour (run on OCP 8.0; nothing
changes on the declared binding) instead of the blocks and the corner
reading; the gate stays a test serving that requirement (Decision 4); the
box readers' cost on the pinned kernel is measured and decides between the
corners and a per-kernel reader (Decision 2), and the bit comparison covers
the boxes the engine builds; the OCP 8 proof runs only in the rebuilt
environment (below).

## Revised on implementation evidence

Decision 2 was ratified as the corner reading, with a per-kernel reader as
the fallback should the corners cost more. Implementation found a stronger
reason than cost: OCP 7.8's `CornerMax()` gives other limits than `Get()`
on an open box (task 4.2). The per-kernel reader was built instead, with
OCP 8's six getters, and this design, the proposal and the gate were
brought in line with it in the implementation commit; the planning commit
holds the text as ratified. The orchestrator's review of the implementation
accepted the change (evidence.md).

## Open Questions

1. **A requirement the default suite does not exercise.** Settled at review:
   the OCP 8 sentence stays in the specs. The pilot's own requirement was
   that a user may move their environment to OCP 8 and things work there,
   so it is a behaviour the framework is asked for, not only a measurement.
   After the archive it is held by this change's recorded run and by the
   gate on the pinned kernel, not by a CI job.
2. **The docs test red at the base**
   (`test_released_status_changelog_and_history`) is outside this change and
   stays red; it is reported, not fixed.
