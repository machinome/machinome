## Why

The Enigma I reconstruction (`enigma-i`) has parts that are bent sheet steel
in the real machine, and the plan `workflow/ongoing/bent-sheet.md` (commit
403b6854, settled with the pilot on 13 December 2026) gives them a node whose
folding and unfolding are build123d's sheet-metal operations, first released
in build123d 0.14.0, which needs OCP 8. The framework declares OCP 7.8, and on
an OCP 8 environment the B-rep engine and the STEP node do not import: they
name collection types OCP 8 moved, `TopoDS` downcasts OCP 8 renamed, and a
`Bnd_Box` reading OCP 8 no longer converts (design.md, Context). The pilot's
rule is that the dependencies do not change and a user may move their own
environment to OCP 8; this change is the precondition of the plan's second
change, `bend-a-sheet`, and nothing more.

## What Changes

- **The B-rep engine reads either spelling of the moved names, in one place.**
  `machinome.engine.brep` names the three collection types it builds and the
  four `TopoDS` downcasts it calls in one block after its OCP imports, which
  takes the OCP 7.8 spelling where the installed OCP has it and the OCP 8
  spelling otherwise; every call site uses that block's names (design.md,
  Decision 1).
- **The STEP node does the same for the label sequence**, in one block of
  `machinome.node.step` (Decision 1).
- **Every axis-aligned box is read through a reader bound in the block**,
  `_box_limits`: `Bnd_Box.Get` itself on OCP 7.8, so the pinned kernel calls
  `Get()` exactly as before, and OCP 8's six getters `GetXMin()` ...
  `GetZMax()` where `Get()`'s result cannot be returned: the engine's
  `bounds`, `face_bounds` and its boundary reading, and the STEP node's
  inventory box. The corners, `CornerMin()` and `CornerMax()`, which both
  kernels have, were refused on measurement: OCP 7.8's `CornerMax()` gives
  other limits than `Get()` on an open box (Decision 2).
- **A gate on the pinned kernel** fails if a moved spelling is named outside
  its block, or a box is read with `Get()`, in either module, since no CI job
  runs OCP 8 (Decision 4). It serves the OCP 8 requirement without being one
  of its scenarios.
- **Records**: the `Unreleased` entries of `HISTORY.rst` and the manual's
  changelog say the engine and the STEP node run on OCP 8.0.1.1 as measured
  in a recorded environment, and that the declared dependencies are
  unchanged.

Not in this change: any `pyproject.toml` or `uv.lock` edit (the declared
binding stays `cadquery-ocp>=7.8.1,<7.9`, CadQuery `==2.7.*`, build123d
`==0.10.*`); a recipe, a document or a CI job for an OCP 8 environment;
molejo's own OCP 8 import failure, which is molejo's, fixed in its own
repository; any edit to a test to make it pass; the bent-sheet node.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `brep-engine`: ADDED requirement "The engine runs on OCP 8.0 as well as
  on its declared binding": it keeps the declared binding, also imports and
  runs its operations on OCP 8.0, which the framework does not declare, and
  on the declared binding its results, errors and artifact bytes are those
  it gave before.
- `step-import`: ADDED requirement "The STEP module runs on OCP 8.0 as well
  as on its declared binding", the same for `machinome.node.step`, covering
  `StepNode` and `StepAssembly`, which share the module.

How the modules absorb the renames (one block each, boxes read by a reader
bound per kernel)
is design.md's and the gate test's, not the specs', so a later binding may
take the blocks away without a spec change.

`kernel-extras` is unchanged: no extra, range or manifest moves.
`brep-engine-dependency`, `brep-geometry`, `leaf-contract` and
`step-assembly` name no OCP spelling and are unchanged.

## Impact

- **Code.** `packages/machinome-engine-brep/machinome/engine/brep.py` and
  `packages/machinome-node-step/machinome/node/step.py`, each one block and
  its call sites. No other package needs an edit: the FreeCAD node's adapter,
  the molejo node, the CadQuery and build123d nodes and the core use no moved
  name (design.md, Context, the census).
- **Tests.** One new gate module, `tests/test_kernel_spellings.py`. No
  existing test is edited.
- **Dependencies.** None changed.
- **Records.** `HISTORY.rst`; `docs/project/changelog.rst`; the plan note's
  status line. No ADR unless review finds a decision beyond design.md's
  (Decision 5).

Originating evidence: the plan (`workflow/ongoing/bent-sheet.md`, "The
kernel" and "Measured on 2026-12-13"), and the reds recorded in design.md and
`evidence.md`.
