# Framework warts

Open findings only. On 4 October 2026 every entry was checked against
`main` at `feb23f2`, and what is fixed there, closed by decision, or judged
not a framework fix left this file. The file as it stood before, with every
resolved entry and its "What shipped" record, is
[`archive/warts-hygiene-2026-10-04/warts-before-hygiene.md`](archive/warts-hygiene-2026-10-04/warts-before-hygiene.md);
the [resolution index](archive/warts-hygiene-2026-10-04/README.md) beside
it says what closed each entry. Entries below are verbatim from that
snapshot, so their line and commit references describe the tree they were
written against, unless they carry a **Remaining (2026-10-04)** note or were
condensed to their remainder, which says so. A fix that exists only on an
unmerged branch does not close an entry.

# kossel (2026-09-06)

- **No clearance contract for a screw in a hole.** `assertClose` is
  unusable for a screw in a hole, so kossel's tests carry their own gap and
  hole helpers. The 2026-09-06 triage deferred it as evidence for a new
  contract rather than a fix ("Deferred item 6"); `assertClose` and
  `assertFar` still check mesh vertices only. The perturbation-frame half of
  kossel's finding is fixed (ADR-075). Condensed 2026-10-04.

# fender-bender

- The upstream geometry has no rigid interference-free bracket release, and its guide-wall click bumps overlap the frame at rest. The contracts carry stated, measured allowances for those two things (release path and snap) and say so in
  the specs and README. If you would rather have them red, say so.

  Held for the pilot since the 2026-09-06 triage: keep the measured
  allowances, or make the contracts red. No decision is recorded.

# Expression math and mechanisms (2026-09-06)

Findings from lifting the project `kinematics.py` helpers into the framework
(`expression-math`, ADR-022 revised; `mechanisms`, ADR-076; both on main).

## Framework

7. **`%` on a symbolic value disagrees across runtimes.** solid2's
   `OpenSCADConstant.__mod__` emits `(a % b)`, which OpenSCAD and the viewer
   evaluate C-style (sign of the dividend), while a numeric render uses
   Python's `%` (sign of the divisor). A project writing `angle % 360` on a
   driver gets two answers for a negative operand, and neither the parity
   corpus nor anything else catches it. Candidate fix: export a remainder
   from `machinome.math` whose numeric face is `math.fmod` and whose
   symbolic face is the `%` operator, add it to `SYMBOLIC_BUILTINS` and the
   parity corpus, and document that bare `%` is not expression-safe.
   Evidence: found while refusing `mod` in `expression-math` (design D4).
8. **No way to spell a dimensioned literal in the algebra.** `180` and
   `360` are dimensionless, `Angle` is its own axis, so every law carrying a
   degree literal has no declared face: `meshed_angle(theta, ...)`,
   `screw_travel`, `wrap(angle)` with its default period, and the
   trigonometric `bump` all raise at class definition. The escape hatches
   are `.value` (unchecked) and an inline anonymous declaration
   (`wrap(angle, Angle(360.0))`), which works but is a parameter, not a
   constant. Candidate fix: an Angle-typed (and Length-typed) literal in
   `machinome.parameters`. Evidence: `expression-math` (bump, wrap, turn),
   `mechanisms` (design D3, ADR-076 open question).
- **The `viewer` extra carries no version floor.** Item 12's fix left it
  unpinned "because the viewer is unreleased"; machinome-viewer has been on
  PyPI since 0.7.0, and `pyproject.toml` still declares
  `viewer = ["machinome-viewer"]`. Added 2026-10-04 from item 12's own
  remainder.

  **Remaining (2026-10-07):** all of it. `release-metadata-and-vestiges`
  measured it (PyPI holds 0.7.0, 0.7.1 and 0.8.0; `web-snapshot` is
  unranged too) and found the 0.8.0 records disagreeing about which viewer
  the extra should install, so it changed nothing: the decision is
  deferred to the pilot in `ongoing/fix-warts-3.md`, "Deferred to the
  pilot", with its three choices.

## Deferred

11. **The openflexure four-bar decomposition** (`leg_lean`, `lever_rise`)
    as a mechanism law. One project asks; propose when a second flexure
    stage does (ADR-076 open question).

## Not framework fixes, still open

- Viewer: `npx vitest` at the `machinome-viewer` root runs a stale copy
  under `build/lib/` that fails on a missing `jokenizer`; the widget's own
  runner is the entry point. Clean or ignore `build/`.

- Workspace: `cq_gears` is absent from the workspace venv, so
  `sandbox/gearbox`'s own tests cannot run. (Sphinx, recorded with it, is
  now installed.)

# Internal-Cycloidal-Actuator (2026-09-06, project refactor pass)

Framework candidates from the project refactor pass:

13. **The faceted kernel fails on noise at its default epsilon.** With
    `machinome test --faceted` and no `--volume-epsilon`, interference
    assertions fail on volumes of -2e-14, -4.7e-17, 1e-7 and similar in
    abacus (3 tests), openflexure (4 of 6), fender-bender (4 of 18),
    pascaline (3) and every 3DPrintedClocks design (2-3 each), all
    identical before and after the migration and all green on the exact
    kernel or at the clocks' documented epsilon of 1e-3 mm³. A negative
    volume is not an interference. Candidate fix: treat |volume| below a
    tessellation-scaled floor as zero by default, or make the default
    epsilon nonzero and say so in the summary line.

    **Remaining (2026-10-04):** the whole-assembly check passes a finite
    negative faceted volume since `voron-faceted-contact` (2026-09-13);
    strict pairwise assertions still fail on one, and the default
    `volume_epsilon` is still 0. Held for the pilot (see "Standing triage").

- Shop: the session scratchpad is shared across parallel agents, and four of
  ten clobbered each other's `before.png` during the refactor pass (each
  caught it and redid the comparison under a distinctive name). No fix is
  recorded.

- Phase 4 of the actuator (make-the-actuator-turn) found two more, not
  filed as cycles: (a) an exact Boolean between Output_Shaft and the
  50x65x7 bearing fails in a ~0.18 deg window at exactly 270 deg of input
  (RuntimeError, or a wrong or zero volume) while every other sampled
  angle answers the same constant press-fit volume — a kernel-robustness
  gap at a coincident configuration, recorded in the project as an
  expected failure; (b) no exact minimum-distance assertion exists, so a
  0.05 mm roller clearance had to be measured on a fine private
  tessellation (0.01 mm / 0.1 rad) rather than through the framework's
  spatial contracts, and there is no way to measure an overlap volume
  without asserting on it.

  **Remaining (2026-10-04):** (a) and (b)'s minimum-distance assertion are
  open. Measuring an overlap volume without asserting on it is possible
  through `machinome.exact.intersect_shapes`, which ADR-142 made usable for
  project diagnostics.

# AlbertPro (2026-09-07, simulate the Albert quadruped)

Found while building `projects/Robots/AlbertPro/simulation/` directly
from this conversation: an eighteen-body print plate assembled into the
quadruped `RL/dog.xml` describes, driven by the five trained
trajectories the ESP32 replays.

## Framework

- **A driver's `range` is presentation metadata and nothing enforces
  it.** `height` has a hard geometric range — outside it the machine has
  no pose — and there is no per-driver validator or clamp hook. The
  project guards inside its own `stance_angles()`, which can only act
  when handed a plain number, so the guard fires in tests, snapshots and
  exports but not in the viewer, where a driver is symbolic. Workaround
  in `simulation/layout.py`.

- **There is no `solid import-stl`.** `machinome import-step` scaffolds a
  whole document into declarative source; the equivalent for a
  multi-body mesh pack does not exist, and a pack's inventory is
  reachable only by provoking a build failure. For an eighteen-body
  plate that is enough friction to be worth a committed probe
  (`simulation/tools/probe.py`). Not a blocker — `StlNode`'s `body`
  index and its per-body inventory did the actual job cleanly, and this
  is the smallest of the five.

# YouCanBuildDog

Simulating James Bruton's `dog02_9g` (51 solids, Fusion/AP214 export)
and then fitting the M3 hardware its bores ask for hit three framework
things worth fixing. None is filed.

- **No per-solid selection from a STEP document.** `part_index` (ADR-115)
  closed selection between same-named products; the related shape filed
  with it stays open:

  Worth noting the related shape: an upstream *product* is routinely not
  a printed piece. In this export 20 products hold 51 solids, and two
  toe blocks are filed under a *chassis* product rather than the leg
  they sit on. Per-solid selection — a `machinome` index beside `part`, or a
  `machinome import-step --per-solid` — would be the general answer, and
  would make the framework's own printed-solid unit reachable from a
  STEP document without a project-local splitter.

- **An exact intersection returns empty for two solids that plainly
  overlap, and `assertAssemblySupported` silently loses a support edge
  for it.** Fitting the fasteners, the battery holder hangs under the
  lower plate on two countersunk screws driven up into it. Dropped one
  millimetre along gravity the holder demonstrably encloses the screw's
  head, and the framework's support graph should therefore hold the
  holder up. It does not, because `_placed_intersection` takes the exact
  branch for the pair and `intersect_shapes` comes back with zero
  solids. On the same two placed shapes, at the same drop:

      BRepCheck_Analyzer(holder).IsValid()          True
      BRepCheck_Analyzer(screw).IsValid()           True
      BRepExtrema_DistShapeShape(holder, screw)     0.00000
      BRepClass3d_SolidClassifier(holder), a point
        inside the screw head                       TopAbs_IN
      BRepAlgoAPI_Common(holder, screw)             0.00000 mm3
      BRepAlgoAPI_Common(holder, primitive cone
        in the screw's place)                       4.65116 mm3
      BRepAlgoAPI_Common(holder, box there)        16.01830 mm3
      trimesh.boolean.intersection of the two
        placed meshes                               7.41455 mm3

  Every other reading says they overlap; only the boolean of those two
  particular solids says otherwise, and it says so at drops of 0.5, 1,
  1.5, 2 and 3 mm alike. The screw is a `CadQueryNode` built by a loft
  and two unions, the holder a `StepNode` from the export; the same
  screw class intersects three other STEP solids in this machine
  correctly, so it is the pair rather than either shape.

  It matters because the exact branch is *chosen* for exact/exact pairs
  and a missing verdict there is indistinguishable from "no contact":
  the assertion reports a solid unsupported and gives no hint that a
  boolean failed. A cross-check against the mesh branch when the exact
  one reports empty but the two placed bounds overlap would have caught
  it. The project works around it by declaring the battery's hold
  through `supports=`, which is honest but hides a kernel failure behind
  a modelling exemption.

  Reproduction is in
  `projects/Robots/YouCanBuildDog`; the scripts that produced the table
  above are throwaway, but the pair is
  `moving.battery.holder` and `moving.battery_fore` at rest with the
  drivers zeroed.

  **Remaining (2026-10-04):** `refuse-false-empty-exact-common` (ADR-142)
  and `require-resolved-exact-witness` now refuse an exact empty common
  that a witness contradicts. This pair was not re-run against them, the
  witness is not universal, and no mesh cross-check exists. Held for the
  pilot with the indeterminate verdict (see "Standing triage").

## Project follow-ups

- The design findings (a stale back-left leg, no fasteners, no running
  clearance, two non-manifold panels) are in the project's README and
  its archived change. Telling James Bruton is your call; I have not
  contacted anyone.

# Robots/Thor (2026-09-07, full simulation with fasteners)

507 printed and bought solids, six joints and a gripper, every part exact.
Four framework findings, each met while building it and worked around in
the project rather than fixed there.

- **The faceted kernel raises instead of answering, and one bad mesh takes
  the whole run with it.** Seven of Thor's parts tessellate non-manifold
  (`Art1Body`, `Art1Top`, `Art1GearMotor`, `Art2BodyB`, `Art2MotorGear`,
  `Art3Body`, `Art4BodyBot`); their exact geometry is sound. Every faceted
  comparison touching one of them raises

      ValueError: ... the mesh engine refuses this mesh (NotManifold)

  so `machinome test --faceted` cannot run this machine at all — not "reports
  a worse verdict", cannot run. Six of twenty-eight contracts died on it,
  including both integrity contracts, before any of them compared
  anything. The faceted kernel is the loop kernel the craft skill asks for,
  and a machine assembled from vendor STEP is exactly where it is most
  wanted.

  A verdict of "cannot decide this pair" that the assertion could report
  and skip, or a per-pair fallback to the exact branch, would leave the
  other 493 solids testable. The project runs exact for both the loop and
  the certification, which is affordable here (194 s) only because of the
  next item.

- **There is no public way to ask which pairs of an assembly interfere,
  and by how much.** `assertNoSolidInterference` raises on the first pair
  it finds. A machine whose own design overlaps — this one, and every
  simulated upstream so far — needs the whole set, because the honest
  contract is an inventory of the overlaps the design has, not "none".

  Writing that walk by hand is a trap: `projects/Robots/Thor`'s first
  version composed placements and culled bounds itself and took **over an
  hour** for one pose, where the framework's own path takes **116 seconds**
  for the same 507 solids. `simulation/seats.py` therefore imports
  `_placed_assembly_solids`, `_bounds_candidates` and
  `_candidate_intersection` — three private names — and says so in its
  docstring. A public `solid_interference(node)` returning the pairs and
  volumes, with `assertNoSolidInterference` built on it, would make the
  inventory pattern first-class instead of a raid on the internals. It
  would also let it follow the run's kernel, which the hand-rolled version
  could not.

# science-jubilee (2026-09-08)

- Exact OCCT intersection reports a `BRepAlgoAPI` not-done operation for at
  least one valid threaded-ball/fastener pair imported from
  `sonicator_tool_assembly.STEP`. Both leaves are valid exact shapes and
  publish as single watertight bodies, but the exact operation cannot produce
  the source assembly's required seat inventory. The project therefore
  measures the exact pair set on machinome's published meshes with the
  manifold boolean engine in `simulation/seats.py`; `machinome test --exact`
  still covers exact source evaluation and placement. Candidate wart, not
  filed: expose an explicit indeterminate pair verdict or a supported
  exact-to-faceted fallback for interference inventory contracts.

# Findings from investigation 4 of fix-warts-3: Thor's seat inventory (7 October 2026)

The two failures themselves are the project's (diagnosis in
`archive/fix-warts-3-2026-10-06/resolved.md`: the inventory was written
red in `919333b` and never green, and it names the yaw pinion by a path
it never had). Diagnosing them produced three framework findings.

- **An inside-out operand makes ADR-142's witness meaningless.** Thor
  keeps `Art4BodyBot` inside out on purpose (signed volume −113,674.9);
  OCCT's classifier reads that solid as everything outside the part (IN
  at (1e4, 1e4, 1e4) and 5 mm outside its box), so "a point strictly
  inside both" proves nothing and 13 of Thor's 22 refused pairs are
  refusals of nothing. Smallest fix: test each operand once (signed
  volume ≤ 0, or classifier IN outside its bounding box) and raise
  `BrepCommonVerificationError` naming the inside-out operand instead of
  claiming a shared point; red test, a reversed box beside a normal box
  with an empty common, refused as inconsistent today. Held for the
  pilot as "guard only or everywhere" until 8 October 2026, when the
  pilot folded it into the distance-tier entry at the end of this file:
  the classifier is the instrument that lies, the containment guard
  consults it as the witness does, and an inside-out operand is refused
  by name wherever the classifier is consulted, never in the Boolean.
  **Folded into "The overlap question is asked of a Boolean that is only
  needed at zero distance"; fixed (9 October 2026) by
  `an-inside-out-operand-is-refused-by-name`, integrated into `main`:**
  the guard refuses an inside-out operand naming it and its signed volume,
  the containment guard declines it without a classifier, the Boolean is
  untouched; validated read-only on Thor's published `Art4BodyBot.step`.
- **The empty-common refusal names solids by their bare name.**
  `machinome/test.py` (~1114) passes `first[0].name` into
  `BrepCommonInconsistency`, so Thor's `screws-7` and `gear` are
  ambiguous; `name-solids-by-path` moved the assertions' messages to
  paths but not this refusal. A one-site change to `path_name`.
  **Recorded.**
- **The interference walk costs seventeen times what it did.** Thor's
  full pair walk took 116 s on 7 September 2026 and 1,999.7 s on
  7 October, for 1,387 candidate pairs, all of the time in pairs whose
  common is empty (up to 202 s for one pair); the likely cause is the
  ADR-142 witness search every empty common now runs. Not profiled;
  belongs with the "exact-kernel corrections cost time" entry above.
  **Recorded.**

# Motion catalogue refactor (2026-09-09, every project onto `machinome.motion`)

Every other finding of this campaign is fixed (ADR-093 to ADR-100); these
remain. OpenVMP's data-built child is carried under `declaration-site-joint`
below.

- **A relation cannot fan out over LIST-HELD children when each copy needs
  a structurally different expression.** The Pascaline root's eight-way
  carry binding: no single per-copy law states it, and `repeat-fan-out`
  (ADR-096) reaches only `.repeat()` copies under one law. Recorded inside
  the Pascaline pawl entry, whose multi-source half ADR-100 fixed; never
  filed on its own. Condensed 2026-10-04.

- **A bare number cannot be added to a dimensioned token.** The
  Pascaline's slide span, `CHANNEL_Y[1] - CHANNEL_Y[0] - SLIDE_WIDTH - 2 * clearance`
  with `clearance` a declared `Length`, is refused at class definition
  (`DimensionError: 27.0 is dimensionless and <L> is L`): the parameter
  algebra lets a number MULTIPLY a token but not add to or subtract from
  one, so a layout constant in millimetres must be wrapped as
  `Length(...)` before it meets a token. Met writing a `ratio=` and a
  joint `range=`; not a motion-layer gap but the first time the algebra
  was asked this in a class body rather than in `render()`.

# 3DPrintedClocks wall clock 02 (2026-09-09, exact sweep cost)

Measured on `machinome test wall_clock_02` under the exact kernel, at the
primary's 1822221: 1175 s for 16 tests, of which the two sweeps
(`@testing_steps(48)` over the swing, `@testing_steps(32)` over the great
wheel's turn, each calling `assertNoUnintendedSolidInterference`) are
~18.5 min. A sweep instant costs ~19 s, essentially all of it in
`BRepAlgoAPI_Common`: 53 topmost rigid solids, ~118 candidate pairs from
the world-AABB broad phase, ~110 booleans re-run per instant, every one
of them empty. Placement, BREP copies and keyframe binding are under
0.3 s per instant. Findings, in order of leverage:

- **An exact solid's index bounds are inscribed, not conservative.**
  `_solid_geometry` takes every topmost solid's local bounds from the
  STL mesh even for an exact solid; a tessellation's vertices lie ON the
  exact surface, so those bounds fall up to the declared linear
  deflection (0.1 mm default) short of the exact extents on a curved
  face, and a sub-deflection overlap at a box boundary could in
  principle be culled by the whole-assembly index. The fix: an exact
  solid's local bounds become the union of the exact face boxes
  `face-box-broad-phase`'s `cached_face_boxes` already computes; faceted
  solids keep mesh bounds. Left for a separate cycle for three reasons
  (design.md section 8 of `face-box-broad-phase`): it reverses two
  ratified sentences of `Accelerated intersection evaluation` ("The
  bounding boxes the broad phase transforms SHALL come from the cached
  base mesh for every solid, exact or faceted" and "The candidate pairs
  a given assembly emits SHALL NOT depend on whether its solids carry
  exact geometry"); it must not fire under the faceted kernel, where a
  run may not read any solid's `shape()` at all; and it moves WHEN an
  exact solid's faces are measured, from "when a candidate pair reaches
  the face-box tier" to "at selection", including solids no candidate
  pair ever compares. **Filed:** cycle `exact-solid-index-bounds`.
- **A mesh-distance exact-negative tier** (distance above twice the
  declared linear deflection proves the exact solids disjoint) and
  **parallel pair booleans** (the run used 225 % of 1600 % CPU; OCCT's
  `SetRunParallel` thread pool deadlocks under `fork`, so workers must
  spawn) are the two remaining framework levers. The three cycles this
  bullet once deferred them behind — `quantise-verdict-memo`,
  `broad-phase-indexing-frame`, `face-box-broad-phase` — have all landed
  and are measured above.

# Inmoov-sim stage B (2026-09-10, first project on ADR-093)

Found resuming the InMoov hand and forearm on the composition-order
contract. Stage B went through unchanged: eighteen `Revolute`s on twelve
classes, twenty relations, poses max deviation 0 on both models, both
suites green with no test edited. Two findings, neither blocking.

- **A subclass cannot put its own joint INSIDE an inherited one.** ADR-093
  orders a class's joints base-first and a redeclaration keeps the base's
  slot, so a `ThumbFingertip(Fingertip)` inheriting `dip, pip, mcp` in
  slots 0-2 gets its own `tj` in slot 3 — outside `mcp`, which is the
  wrong side of the knuckle — and redeclaring cannot move it. The project
  restructured: both tips now subclass a jointless `GluedTip` and declare
  their own stacks. Same node names, children and paths, so the cost was
  one class, not a hack; but a body whose subclass adds an INNER freedom
  has no way to say so short of re-parenting. Candidate fix, if a project
  ever needs it: an explicit slot keyword, rejected by ADR-093 for lack of
  a sighting — this is the first, and it was absorbed.

- **Indexing a repeat in a class body.** The residual of InMoov's wrist and
  finger finding: its conditional-frame half is answered by ADR-098's
  callables of the realized parent, and its ten `connect()` calls by ADR-100
  as a SELECTOR that hands all five motor values to every copy. The
  sentence InMoov wants is a per-copy SOURCE,
  `index.drives(fingers[1].drive)`, which `repeat-fan-out` named a
  non-goal. Held for the pilot as needing its own sighting. The selector
  form is not yet applied in the project's own repository. Condensed
  2026-10-04.

# joint-frame-follows-declarer (2026-09-10)

ADR-097 closed the own-placed-origin finding. One thing it raised remains.

- **3DPrintedClocks disagrees with itself, and the rule settles it in
  clock 48's favour.** Clocks 19, 21, 22, 41, 49 and 51 (six, each with
  its OWN local `TurningArbor(Arbor)` class -- `Arbor` there is the
  plain-geometry `parts.Arbor`, not the motion-composing
  `shared.TrainArbor`) write `at=lambda node: arbor_bearing(node)` on a
  leaf `place_train_arbor` has already translated by that same bearing
  (as one of `FixedRodArbor.render()`'s CHILDREN, unlike the shared
  module's own `TrainArbor.turn`, whose placement of ITSELF is the
  identity and needs no change); wall clock 48's `TurningArbor`/
  `TurningPalletPin` write NO `at` at all, with a source comment
  (`wall_clock_48/clock.py:135-140`) explaining that the plate-frame
  bearing "applies that offset twice." Under the OLD rule exactly one
  of the two families was wrong wherever the bearing is not the
  origin; wall clock 48 already reads as the new rule wants, unedited
  -- its source was written for a rule the framework did not have yet.
  The six unmigrated clocks were fixed the same way wall clock 48's own
  source already reads (delete the `at=`); a first pass at this fix
  left them unpatched and the pose overlay caught it immediately (166.2
  mm on wall clock 49, 177.2 mm on 51, present even at `defaults`, on
  `movement.train.*`). Wall clock 48 itself is the one place in the
  whole survey that does NOT compare at zero: `AnchorArbor`'s wheel
  (index 5) and its two pallet pins move, by construction, towards what
  the clock's own comment already asks for -- measured peak 3.985 mm at
  `time@0.5`, flat 2.841 mm at every pose that does not vary `time`.
  Carried to the pilot as a question in the change's evidence, not
  accepted here as a difference: this file's job is to record that it
  is exactly the disagreement predicted, not to
  judge whether the corrected pose is right.

  **Remaining (2026-10-04):** the rule is settled by ADR-097; wall clock
  48's pose change is still the pilot's question, and no answer is
  recorded.

# declaration-site-joint (2026-09-10, ADR-098)

- **NEW: a parent's hand-written motion and its own site joint read two
  different frames on one child.** A parent's `self.child.rotate(...)`
  in its own `simulate()` is inserted inside the child's rest placement
  and is therefore read in the CHILD's frame; a site joint the SAME
  parent declares on the SAME child is read in the PARENT's. After
  ADR-098 a project can write both on one child and get two frames from
  one author, with nothing in the framework to catch the mismatch. No
  sighting in the catalogue is harmed by it today. Filed, not fixed;
  triage: needs its own sighting before a direction is chosen (state
  hand-written motion in the parent's frame too, at the cost of
  carrying it always; or refuse the combination by name; or leave it,
  documented, as the one seam where "declares" and "writes by hand" do
  not agree).
- **NEW: a relation cannot name a child a loop builds from data.**
  openvmp's own written-down sentence
  (`archive/2026-09-09-move-onto-motion/proposal.md:225-231`):
  `front.yaw.drives(base['motion-front-wormgear/worm'].spin, ratio=...)`.
  A relation is class metadata whose every segment is checked at CLASS
  DEFINITION against the class the previous segment names; a child
  built from a `.assy` file at construction time has no class-level
  name to check against. `declaration-site-joint` measured the OTHER
  half of this sighting — giving such a child a real, bindable
  coordinate — and found it already answered by ADR-097 and ADR-088
  alone (a project-side `TurningPart(StepPart)` subclass with a
  declared parameter and a class-body callable, built by the project's
  existing loop): no cycle in this campaign closes the relation-naming
  half, and openvmp does not get the sentence it asked for. Triage:
  needs its own cycle if a project ever needs it for real; openvmp's
  eight sites stay hand-bound in its own `simulate()` until then.
- **NEW: `type(x) is C` no longer holds for a child whose declaration
  site gave it a joint.** The specialization (ADR-098) copies the
  written class's `__name__`, `__qualname__`, `__module__` and source
  file, deliberately (a joint is not identity), so `isinstance` holds
  but an identity check against the exact class does not.
  `machinome/node/internal.py:166` is the one place in the framework
  that makes this check — a guard against a render returning its own
  type, `type(child) is type(self)` — and a site-jointed child of a
  parent's own class would slip past it. Pinned for the ordinary case
  (`SpecializationOwnTypeGuardTest`), not fixed; no sighting in the
  catalogue reaches this guard with a site-jointed child of its own
  parent's class today.

# 3DPrintedClocks (2026-09-11, stage B on ADR-099)

- **A descendant's hand-written `simulate()` that needs a coordinate an
  ANCESTOR's deferred relation binds gets it too late.** Wall clock 01's
  two-arbor chain, moved back inside `Train` as ADR-099 now allows
  (`centre.drives(third, law=going_train)`, `third.drives(escape, ...)`),
  declares fine and then refuses on the FIRST enumeration:
  `movement.string.drop was read by StringAssembly's own simulate()
  (motion.py:327) before the relation power.turn drives string.drop bound
  it`. Once the chain is stated one level down, everything `Movement`
  states from `power.turn` — the weight's string drop, the cannon-pinion
  setting — defers to the tree-wide fixpoint, which runs only after every
  node's own phase, but `StringAssembly.simulate()` computes its geometry
  from `drop` DURING its phase. Identical before and after
  `deferred-read-is-current` (a different defect: this one is first-pass).
  The chain stays hoisted in `Movement`; the sentence wanted is exactly
  those two lines. Not a bug in the fixpoint — it delivers exactly when
  ADR-099 says — but the ADR's "a chain may be stated one level down"
  is only true when nothing below the chain reads its results by hand.
  Candidate directions, each needing its own sighting before a choice:
  a descendant's hand-written read could itself defer (the phase re-run
  once its inputs bind), or the rule could refuse at CLASS DEFINITION
  when a class both reads a coordinate in `simulate()` and has an
  ancestor relation feeding it, naming the read. Filed; triage open.

# Locks (2026-09-13, Combination safe lock)

Recorded at the pilot's explicit request. Project: `projects/Locks`, change
`simulate-the-combination-safe-lock`, Roffe's Printables model 921305.
These are empirical findings, not ratified requirements or permission to
implement a framework change. No framework source was read or modified for
the simulation; the public API skill and viewer's public host interface were
used. Reproductions and full validation remain with the originating project
in `docs/framework-findings.md` and `docs/validation.md`.

- **History-dependent pickup requires a project-owned host controller.**
  A combination lock reaches different wheel positions at the same absolute
  dial angle after different reversals and complete turns. The public
  snapshot/driver/instruction surface does not describe a serialized state
  transition for history-dependent contacts. The lock therefore retains
  history in `simulation/mechanism.py`, mirrors the numeric law in
  `web/mechanism.mjs`, and poses the standard viewer with public `setDriver`
  calls. Tests cover all 900 supported combinations and compare Python and
  browser state at 120 poses. The full interaction works in the project's
  exported demonstration; the ordinary shop viewer exposes pose channels
  but does not acquire the history controller by loading its manifest.
  Candidate requirement: a supported, portable way to retain and replay
  mechanism history across the machine's control surface. Whether that
  belongs in the framework, viewer or host is undecided. Filed here;
  triage open.

  **Remaining (2026-10-04):** the framework has since shipped retained
  running history (ADR-121 self-read laws, ADR-131 `Play`, ADR-133), and
  the Vault lock states its measured pickup with no project controller.
  `Play` covers linear driver-rooted chains only, and this lock's own move
  off its Python/JS controller is not recorded. Whether what remains
  belongs to the framework, the viewer or the host is still undecided.

- **Faceted strict tangency can fail on a negative intersection volume.**
  `machinome test --faceted simulation/lock.py` reports dial/cam interference
  at −4.440892098500626e−16 mm³ and wheel 3/peg 3 at
  −4.440892098500626e−15 mm³. A reconfigured fitted peg also reports a
  positive 5.538349691151255e−7 mm³ intersection in the faceted representation;
  that is distinct from the negative-volume failure and is not asserted to
  have the same cause. Final faceted result: 8 passed, 6 failed, volume
  epsilon zero. The same 14 contracts pass with `--exact`, including sampled
  opening/relocking and 145 quarter-degree final-cam positions. No solids
  are skipped and no volume allowance hides the failures. The source's
  original exact pairwise overlap inventory is empty; documented 0.05 mm
  dial/lid axial seating stand-offs do not eliminate fitted-face tangency.
  Candidate framework investigation: distinguish negative-volume artifacts
  from true overlap and characterize faceted fitted-face disagreement.
  Filed here; triage open.

  **Remaining (2026-10-04):** the whole-assembly check now passes a finite
  negative faceted volume (`voron-faceted-contact`); strict pairwise
  faceted assertions still fail on one (held for the pilot), and the
  positive 5.5e-7 mm³ fitted-peg disagreement is uninvestigated.

- **Finer STEP tessellation can open engraved-text seams.** The source dial
  is one exact solid. At `angular_deflection = 0.15`, its generated STL is
  not watertight according to trimesh and the faceted engine refuses it.
  At the import scaffold's 0.5 setting the mesh is watertight; the project
  retains that setting for the dial and 0.15 for the other parts. The root's
  `test_display_meshes_are_watertight` checks every delivered leaf. To
  reproduce, change only `Dial.angular_deflection` in
  `simulation/source/parts.py`, rebuild and run that contract; restore 0.5
  afterwards. Source: ignored `upstream/safe-lock.step`, SHA-256
  `70d467a15ce8b4dcf7ab081d23466474a9b07974d17be5638d78c61a6883291a`,
  fetched by `tools/fetch-source.py`. No STEP repair was made. Whether the
  defect belongs to tessellation, export or source tolerance needs isolation;
  no root cause is claimed. Filed here; triage open.

# Pin tumbler lock (2026-09-14, running-command cancellation)

- **The studio's API skill still warns against `cancel()`.** The framework
  defect is fixed (`cancel-stops-the-command`): `cancel()` retires the
  command and frees its input at once. The shop skill text the original
  entry said a fix would delete is still there
  (`machinome-studio/shop-skills/machinome-api/SKILL.md`, near line 1878:
  "Do not rely on it to stop or replace a move"). A studio change, made in
  that repository. Condensed 2026-10-04.

# Pin tumbler lock (2026-09-14, migration to `Time.running()` under `bounds-read-other-coordinates`)

Recorded from the originating project's migration, run against the cycle's
worktree (`openspec/changes/bounds-read-other-coordinates/evidence.md`, "The
originating project"). Each entry is a finding outside the cycle's ratified
scope; **status: filed here; triage open** unless marked otherwise. No
framework code changed for any of them in that cycle.

- **A `.repeat()` child that owns a JOINT cannot run under a running
  root.** Filed with the `.repeat()` port finding, whose half
  `publish-only-what-runs` fixed; this half as filed:

  **The other half — a `.repeat()` child that owns a JOINT — is a
  DIFFERENT, still-open refusal, measured and left alone
  (`evidence/probe_repeat_joint.py`).** It is not reached through
  publication at all: `qualified_coordinates` (`program.py:227`) calls
  `driver_id` while enumerating the BANK, and the id grammar
  (`_LEGAL_SEGMENT`) raises `DriverIdError` on the list-held name
  (`pins-0`) before any program exists — inside `Sim.__init__` via
  `release_tree`, so the machine cannot be SIMULATED, let alone
  published. No pruning of the program's node table can reach it; only a
  change to what a qualified id segment may contain (the grammar's own
  documented bijective-sanitization extension) could, and that is a
  published-document contract the viewer reads, deliberately out of this
  cycle's scope (design.md decision 6).

- **The sampled search of a constraint costs about a whole program pass per
  sample.** On the lock (five `piecewise` lift laws of 8–26 knots feeding a
  two-sided plug bound) an active tick measured 193–195 ms against 3 ms
  idle, `_SUBDIVISIONS` samples each evaluating the five laws twice
  (`f(start)` recomputed per sample), paid even when only the plug turned.
  The cycle's review added the static-reads shortcut — a stretch in which no
  read moves takes the exact self-only path — which brought the turning tick
  to 4.7 ms and the insertion tick to 45 ms. What remains for a later
  performance cycle: evaluate `f(start)` once per stretch per edge instead
  of per sample, sample the sub-program once for the two sides of one
  coordinate that read the same coordinates, and consider fewer samples with
  a bracketed refinement when the constraint's reads are affine over the
  stretch. Numbers in the cycle's evidence.

  **Remaining (2026-10-04):** the static-reads shortcut and later
  performance cycles (ADR-123, ADR-124) took part of this. The search is
  still a fixed `_SUBDIVISIONS` sweep plus bisection, so the
  bracketed-refinement item stands.

# a-read-is-not-a-binding (2026-09-14, the producer's restore)

Findings outside that cycle's ratified scope, measured in
`openspec/changes/a-read-is-not-a-binding/evidence.md` §6; **status: filed
here; triage open**. No framework code changed for either.

- **The enumeration's fixpoint leaves `_bound_by = None`, and a value it
  bound therefore reads as trustworthy in a LATER enumeration where the
  same value bound in a phase would defer.** `run_deferred` (ADR-099) runs
  with no phase current, so `phase.note_bound` stamps nothing, and
  `ResolvedEnd.bound()` reads that as "bound outside any enumeration;
  nothing left will reclaim it". It is harmless while `clear_solved` drops
  such a value at the owning assembly's next phase — the record the
  producer was the one known thing to destroy — but whether the fixpoint
  should bind under the stating assembly's phase at all is a couplings
  question, and a bigger one than that defect.

- **`_ran_in_enumeration` is the other assembly-level mark the
  publication's phases overwrite, and the cycle restored only
  `_solver_bound`.** Nothing measured depends on it: the re-render opens a
  new enumeration, against which a stale mark compares unequal either way.
  Left alone deliberately rather than fixed blind.

# Standing triage (from the 2026-09-14 execution plan)

The 2026-09-14 plan ranked every entry then open under the pilot's standing
delegation. Its items 1 to 9 are integrated on main. What remains of it:

## Planned, never done

- **`%` on a symbolic value disagrees across runtimes** (item 7 above; see
  also "The framework's two meanings of `%`" below). Cycle
  `expression-remainder`, never started.

## Held for the pilot (a product, architecture or policy choice)

- Negative faceted volumes in STRICT pairwise assertions (items 13, Locks,
  Voron-2): `voron-faceted-contact` deliberately kept pairwise strictness;
  relaxing it reverses that decision.
- A driver's `range` enforcement policy (AlbertPro): clamp, refuse or leave.
- Dimensioned literals and number-plus-token in the parameter algebra
  (item 8, Pascaline): language design.
- An exact boolean that returns empty for an overlapping pair
  (YouCanBuildDog; ADR-142 now refuses a witnessed false empty), an
  indeterminate pair verdict (science-jubilee) and a per-pair exact fallback
  when the faceted engine refuses a mesh (Thor): kernel semantics and sweep
  cost.
- A public interference inventory `solid_interference(node)` (Thor): a new
  public contract; proposed only after item 10 lands, if the pilot wants it.
- `exact-solid-index-bounds`: reverses two ratified spec sentences; filed,
  left for the pilot to open.
- Mechanism history across the control surface (Locks): framework, viewer
  or host is undecided.
- The seams recorded as "needs its own sighting": hand-written motion
  versus a site joint on one child; naming a data-built child in a
  relation; a descendant's hand-written read of a deferred relation; a
  subclass's inner joint slot; indexing a repeat in a class body.
- `solid import-stl` (AlbertPro): a new command.

# Calculators (2026-09-15, markings applied after the part is made)

Recorded at the pilot's explicit request, from
`projects/Calculators/Curta-Type-I-3x` and
`projects/Calculators/Pascaline-module`. Cycle 1,
`carry-markings-on-a-part` (ADR-120), and the viewer's drawing of markings
(viewer ADR-056) are on their mains: a rigid node carries a declared
zero-volume `Marking` that the viewer draws, and the Curta uses it. The
original findings are in the snapshot. Still open (condensed 2026-10-04):

- **DXF artwork.** Its chains only close at 0.01 mm and read as the
  stencil.
- **`process`, the nominal cut file and the multi-material 3MF** in which
  the upstream ships its markings (0.8).
- **Whether a co-printed marking is geometry**: one part, several colour
  bodies, one manufacturing unit, as the Curta's `Mods/Printed Lettering/`
  files state it. A product decision held for the pilot (cycle 3 of the
  markings plan).
- **The Pascaline still shows no answer.** Its `DigitDrum` carries no
  `Marking`; a project follow-up.

# read-the-driven-coordinate (2026-09-15, found while fixing)

Findings outside that cycle's ratified scope, from
`openspec/changes/read-the-driven-coordinate/proposal.md` ("Non-goals"),
`design.md` ("Open Questions", §1, §4, §11 and the dated "Implementation
notes") and `tasks.md` 9.1; **status: filed here; triage open**. The cycle
itself is ADR-121, which gives a relation whose source group names its own
driven end a meaning and integrates it piece by piece; nothing below was
implemented by it.

The pilot's retained-angle clearing requirement,
`workflow/archive/curta-retained-angle-clearing-2026-09-15/curta-retained-angle-clearing.md`,
was taken up as this change. Its item 8 (replay through the independent
viewer) is done on the viewer's main (viewer ADR-057); item 9 (the Curta's
own migration) is not recorded as done here. Condensed 2026-10-04.

- **A gate with no WIDTH is not refused, and the framework cannot tell one
  from a band.** A self-read gate whose disengaged state is a single value of
  the coordinate — `wheel % 360 > 0` — is not a gap, and the distinction
  between it and a band is numeric, not syntactic: refusing every gate whose
  disengaged interval is narrow would need a number nobody can justify. It is
  documented in `docs/scenarios.rst`, pinned by `KnifeEdgeTest` asserting only
  what the framework promises, and left as ADR-121's open question 1.
  Implementation found that such a gate HELD in every case probed — ratios
  `1`, `7/3`, `0.7` and `π`, digits `108`, `107.3` and `12.345`, both
  directions, two step sizes — because `_land` walks the crossed nodes in
  postorder with the others at their near-side branches, so coincident `floor`
  and comparison surfaces land the coordinate exactly ON the surface where the
  comparison reads disengaged. That is the landing's arithmetic and not a
  promise: a single float is still not a gap, and nothing guarantees another
  model's numbers land on the surface rather than past it.
- **ADR-113's pushing test is net over the stretch, not local at `t*`.**
  Recorded by ADR-113 itself and untouched here, but a self-read gate makes
  the limit easier to reach: an input that pushes a coordinate over the first
  half of a stretch and is DISENGAGED over the second is counted as pushing.
- **A driven GROUP with a self-read is refused, and lifting it needs a joint
  walk.** `Edge.increments` walks ONE plan per driven end, so a member reading
  a sibling would need that sibling's path while the sibling's own walk is
  cutting it at its own crossings — a joint walk over several plans that
  nothing defines yet. The rest rule is undefined for such a group too: one
  mixing a self-read end with a plain driven end would leave the plain end
  unbound at rest. Refused at class definition by name (design.md §1); no
  mechanism in the campaign has asked for the shape.

- **A repeated child's JOINT coordinate cannot be banked under a running root,
  so a `.repeat()` self-read cannot be a running machine.** Pre-existing and
  already recorded under the fix-warts campaign; recorded again here because
  it is what stops the broadcast self-read from having a corpus scenario.
  Measured on the base tree `cd3e6ca`, with no self-read in sight:
  `DriverIdError: cannot qualify driver 'turn' through node segment
  'wheels-0': a qualified driver id must be a legal identifier …`. The
  couplings-level resolution rule ADR-121 ratifies IS implemented and tested
  directly (`SelfReadTest::test_each_copy_of_a_broadcast_reads_itself`: four
  records, each copy reading its own slot), and the export spec's generator
  list never named `.repeat()`, so the ratified contract is met; only the
  change's design.md §10 prose asked for something unattainable.
- **`docs/scenarios.rst` was stale on ADR-113 (fixed in this cycle).** Its
  "refused by name, each a later cycle's to lift" list still said a range
  bound naming a SECOND coordinate was not sayable, which
  `bounds-read-other-coordinates` (ADR-113, 2026-09-14) had already
  implemented as `Bound(expression, reads=(...))`. Task 8.1 replaced that
  bullet with the continuous-read refusal this cycle adds. Filed as a finding
  because the miss is a class: a cycle that adds a capability has to sweep the
  narrative documentation's refusal lists, and nothing checks that it did.

  **Remaining (2026-10-04):** the stale list itself was fixed in the cycle;
  that nothing checks a capability cycle sweeps the narrative refusal lists
  is the open part.

# select-the-source (2026-09-15, found while fixing)

## Originating Curta follow-up: seconds per Python tick (2026-09-15)

The tick cost was taken up by `evaluate-only-what-moves` (ADR-124) and
`memoise-declared-ports` (2026-09-22). One mechanism stays open:

- **A per-PIECE classification** (`cut-at-the-kink` design.md §8's
  question, now measured): substituting every kink whose level keeps one
  sign over the piece would make 192 of the Curta's 200 searched
  skeletons solvable (160 constant, 32 kinked, 8 still curved). Not
  taken: it MOVES a crossing located by search to the solved answer —
  every recorded crossing would move — and it makes the classification
  depend on which piece you are in, which ADR-123 deliberately kept
  static. After `evaluate-only-what-moves`, its remaining prize is small
  (21 % of the post-change tick against the port enumeration's 56 %).
  **Open.**

A finding for machinome-viewer, not proposed there: its TypeScript run
has the same whole-graph-walk shape and would take the same win, with no
document or flag change owed to it.

## Findings from the framework cycle

Findings outside that cycle's ratified scope (ADR-122), from
`openspec/changes/select-the-source/` (tasks 10.1, design and evidence);
**status: filed here; triage open.**

- **`Program.sources` treats a block as ONE node.** Every input reaching any member
  is a candidate for a stop on any other (`['crank', 'shift', 'spin']` for
  `carry.travel` in `RangedBlock`); `_pushes` filters it per tick, so the answer is
  right and the cost is one extra propagation per spurious candidate on a blocking
  tick only. Deferred.
- **A block member driving a GROUP is refused by name.** The fold that decides an
  active dependency is per driven end off that end's own skeleton, and a group's
  ends are claimed and bound together. No mechanism has asked for the shape.
- **A `sign`-gated dependency is never switched.** `_branch_of` gives `sign` its zero
  only where the level is EXACTLY zero, a point and not an interval, so the fold
  cannot fold it and a cycle gated only by `sign` is refused at construction —
  intended, and documented in `docs/driving.rst`, but a shape an author could
  reasonably expect to work. A comparison says the same thing and is switched.

- **ADR-113's one-input pushing probe cannot see a push that needs TWO inputs
  moving together.** A clutch `(shaft & sleeve).drives(wheel.turn, law=s * (v > 0.5))`
  whose sleeve engages mid-tick while the shaft turns, the wheel declaring a range it
  reaches only after engagement, refuses the tick with `StopInvariantError: … locating
  the stop stopped no input that was moving`, because `_pushes` displaces one input
  with every other still. Pre-existing on main, identical with no block in sight;
  met again on `RangedBlock` when a detent passes and the crank then pushes the lever
  through the other wheel. Transactional, not a wrong answer. A follow-up would
  displace the selecting inputs alongside the candidate — a change to the pushing
  test, not to the block.

# evaluate-only-what-moves (2026-09-16, found while applying)

**Findings outside this cycle's ratified scope** (tasks.md 10.1):

- **`_along` builds a fresh source dict per point.** `_Walk`'s `own_at`,
  `_level` and `_skeleton`, and `JumpPlan`'s `_level_at`, each call
  `_along(start, delta, t)` — a fresh `{name: start[name] + delta[name]
  * t for name in start}` dict comprehension — every single point,
  including a point a bound path value then walks in a fraction of a
  microsecond. Measured on the end-to-end prototype
  (`spikes/endtoend_curta.py`): together with the walk's own bookkeeping
  this is 17.2 % of the POST-CHANGE tick — the single largest residue
  after this cycle and the port enumeration (design.md section 5, section
  8). Building it incrementally (only the moving names, added to a
  standing base) would need the SAME moving-set concept this cycle
  introduces, applied one level up; recorded here rather than folded in,
  because it changes a different call shape (`_along`'s callers, not a
  graph's own evaluation) and was not in the ratified scope. **Open.**
- **A compiled-closure path evaluation measures 58× against the current
  walk, 3× faster again than the path value this cycle takes** (design.md
  section 6 C, `spikes/proto_eval.py`): `exec` of generated Python source
  over the moving cone, still bit-identical over the same 2 600 captured
  evaluations. Rejected for this cycle because it puts run-time code
  generation into the engine for a term (`_PathValue.at`) this change
  already leaves at 17.8 % of the patched tick, and its own build cost
  (3.3 evaluations against this cycle's 1.4) would need a cross-tick
  cache the "no cache outlives the tick" decision (section 3.3) measured
  away. Recorded so a later cycle, if the residue above and the port
  enumeration are both taken and evaluation is STILL the bottleneck, has
  the number. **Open.**

# declare-the-state (2026-09-17, the clocked discipline)

Named in the ratified change's Non-goals, each with the reason it was left
out and with the shape a later cycle would take. Nothing here is a defect:
each is a narrowing chosen deliberately, and each is cheap to lift because
the machinery it needs is already in place.

- **A port, joint coordinate or derived coordinate as a SOURCE of a
  committing relation.** A clocked simulation holds a bank of drivers and
  states and NOTHING else; a port is a calculation the untimed enumeration
  recomputes from that bank on every pose, so reading one inside `at`
  would cost a pose per sample or a compiled program over the whole tree
  — which is exactly the generality the clocked discipline exists not to
  pay for (design section 4). Neither of the project spike's two
  committing relations reads anything but drivers and states. A mechanism
  that genuinely needs one is a mechanism whose event surface is a
  function of the POSE, and that is a question worth its own evidence.
  **Open.**
- **A broadcast `commits` over a `.repeat()` child.** A repeated child's
  banked value has no legal qualified id — `drivers-0` is not a legal id
  segment — so the copies could not be addressed apart. It is THAT
  problem, the one `machinome.node.qualified` records against a repeated
  `Driver`, and not this one; the Curta's seventeen clearing relations
  are seventeen written lines until it is fixed. **Open.**
- **A multi-input request.** The exactness classification is stated
  against ONE moving input, and the underlying machinery integrates a
  path in a joint source space perfectly well, so widening later is a
  change to the CHECK and not to the solver. Nothing in the corpus needs
  two. **Open.**
- **A `direction=` keyword on `commits`.** Rising-only is fully
  expressive — a mechanism that commits on the other edge negates its own
  level, `floor(-crank / 360)` — so the keyword would ship with no test
  in the corpus that discriminates it. If one appears, the keyword is a
  branch in `Committing.next_event` and nothing else. **Open.**

- **A fold-commit — a `commits` with no `at`.** The project spike
  measured that per-digit comparison events cover partial clearing in
  BOTH directions with no held value, and that the one gap a fold would
  close is a rest the manufacturer's booklet forbids. `at` is therefore
  required, and a `commits` without one is refused by name. The fold's
  shape is recorded in the spike's own record
  (`simulation/docs/clocked-spike-2026-09-16.md`) for the project that
  does need it. **Open.**
- **Two writers at one event are found by RUNNING, not by reading.**
  Closure 1 (2026-09-17) made several committing relations per state
  legal and refuses only two of them firing at ONE landing. That
  judgement needs a landing, so it belongs to the request: a model whose
  two writers always coincide is admitted at construction and refused the
  first time somebody moves the input they share. A structural
  pre-check — two relations on ONE input whose levels are the same graph
  — would catch the commonest case at construction, and is worth its own
  evidence before it is written. **Open.**

- **A `State` under `Time.running()` is refused, with its meaning
  defined.** Under a run a value committed at an event is an ADR-121
  self-read law whose value changes only through a switch — exactly how
  the operating Curta's wheels already work — so a `State` under a
  running root compiles to that law and becomes one retained coordinate
  among all the others. It buys no speed. The one reason to fix the
  meaning now is PORTABILITY: a project writes "this register is a state
  committed at the stroke end" once and has it mean the same under both
  roots. **Open, deliberately.**

## Findings from the framework cycle `a-bound-stops-the-request` (2026-09-17)

What the implementation found that its own ratified design did not state,
and the questions that survive it. The full write-up is
`openspec/changes/archive/2026-09-17-a-bound-stops-the-request/evidence.md`,
and the decision is ADR-126; the originating project is
`projects/Calculators/Curta-Type-I-3x`.

- **The direction test and "a request back to exactly where it started".**
  The design's decision (section 7) is `h = max(0, g(0))`, read at the
  start of EACH request; its planned proof (section 17) asks for a
  request "back to exactly where it started" to be admitted. Those
  contradict: once a request has carried a coordinate back INSIDE its
  bound, the next request reads `h = 0` and is clipped at the bound, so
  it cannot return to an illegal starting point — measured at 4 of 15
  admitted on the `outside` fixture. The decision was implemented and the
  proof text is what moved. If the intended behaviour is a threshold that
  is REMEMBERED across requests rather than read per request, that is a
  different design and needs its own evidence. **Open, recorded.**
- **Two rows of the construction refusal table are unreachable.** A chain
  that reads the coordinate it drives, and a chain that is CYCLIC, are
  both refused by the RELATION layer under every non-running root
  (`CouplingError` for the self-read, `UnreachedCoordinate` for the
  cycle) long before the clocked compile is reached. The guards remain as
  backstops, untested and untestable from a fixture. A structural blind
  spot, reported rather than hidden. **Open.**
- **A relation binding into a SCALED sink.** `ports.bind` multiplies by
  the sink's declared `scale` for every binder alike, while the running
  compile applies a scale factor only for a WIRING edge. The clocked
  chain applies it uniformly, because it is asserted against the pose. No
  existing model can tell the two readings apart — a joint's own
  coordinate never carries a scale — but if one ever does, the running
  compile is the side that looks wrong. **Open, not acted on.**
- **The clip is not re-computed between events**, deliberately (design
  section 8). A bound that reads a STATE a commit inside the same request
  writes is read at its pre-request value, so one long request and two
  short ones split at that event admit different travels, and a commit
  that carries a compiled coordinate out of range refuses the request
  whole. The spike's corpus contains no mechanism that needs the finer
  reading; a project that does splits the request, which is exact.
  **Open, deliberately.**
- **A request does not report the constraints it EXAMINED.** A maker
  asking "why did the knob not move" is answered by `stops`; one asking
  "which interlocks are live right now" is not. Deferred to the cycle
  that gives a clocked model a panel. **Open.**
- **An author's REST-DEFAULT GUARD on a ranged joint is refused.** The
  framework cannot tell a guard's constant (`if self.wheel.turn is None:
  self.wheel.turn = 0`) from a `simulate()` that computes a coordinate
  from three other things, so a ranged joint held by a guard falls on the
  refused side of "the author binds it by hand". The message names the
  joint and the one-line fix. A common shape; recorded rather than
  solved. **Open.**
- **The clocked authority MARK is process-wide.** `ports._clocked_marked`
  is a module-level `frozenset` holding the `(id(node), joint name)`
  identities one request's pose is judged under — the shape `run_owned`
  already has, empty everywhere else, opened and closed by
  `Clocked._posed`. A per-simulation mark would be cleaner: two clocked
  simulations posing on two threads would share this one, and the
  identity is a `id(node)` rather than the simulation that compiled it.
  Nothing in the corpus does that today, so it is recorded rather than
  fixed. **Open, a follow-up.**

## Findings from the framework cycle `time-without-running` (2026-09-17)

The cycle's own Non-goals, each with its reason and the shape a later
cycle takes, plus what the implementation found. The full write-up is
`openspec/changes/archive/2026-09-17-time-without-running/evidence.md`,
the decision is ADR-127, and the originating project is
`projects/Calculators/Curta-Type-I-3x` — which **does not owe this cycle
and paid nothing for it**: the Curta has no clock, it is operated, and
its events are located on the crank and the clearing ring. What owed the
cycle is ADR-125's own two-axis table, whose `elapsed × memory` square
was unsayable. Nothing below was closed by this cycle.

- **A clip in TIME, and a compiled chain that FOLLOWS the clock, are one
  piece of work.** A time request is never clipped by a bound (a declared
  range is a mechanical stop, and no interlock holds the next second), and
  a coordinate whose chain carries the clock is refused at simulation
  construction by name. Admitting the clock as a chain free name and
  clipping a time request like a driver request is coherent and is where
  a later cycle goes; it was refused HERE because it is two changes. The
  easy half is renaming the animation symbol to a bank id where a chain
  is composed; the hard half is that a level moving with the clock must
  be classified, solved and given a DIRECTION TEST, and a level periodic
  in time is exactly the case ADR-126's contested `h = max(0, g(0))`
  reading (above, still open) was never asked about — that contradiction
  is the first thing the cycle must settle. Half of it would ship a clip
  that stops a clock sometimes. **Open, deliberately, as ONE item.**
- **A looping root with MEMORY is still refused by name.** A loop replays
  from zero, so it replays every commit and the state climbs across
  loops. The demo that would make it sayable — a snapshot restored at each
  wrap — has not appeared, and until it does the refusal is honest.
  **Open.**
- **`Time.elapsed()` under a RUNNING root** is a category error with no
  spelling, and **a `State` under `Time.running()`** stays refused with
  its meaning DEFINED and not implemented (ADR-125, unchanged): a
  self-read switch of ADR-121's kind, buying no speed because every other
  coordinate is still integrated at the cadence. **Open, unchanged.**
- **No `Instruction`, no control and no `move(duration=)` over the
  clock.** A declared advance of a named number of seconds is a coherent
  idea and is what a browser panel will want; its shape depends on what
  the viewer cycle needs from it, so it is deliberately not invented
  here. **Open, waiting on cycle 6.**
- **No MULTI-INPUT request** moving a driver and the clock together.
  ADR-125's narrowing, unchanged: the exactness classification is stated
  against ONE moving input, and widening it is a change to the
  classification rather than to the clock. **Open, deliberately.**

- **`time` is not the source of a `drives` relation.** A part whose pose
  is a formula of time is written in `simulate()`, which is what the
  pendulum fixture does; admitting the clock into the relation graph
  would reach the running compile's own source space. Refused at class
  definition, by name. **Open, deliberately.**

  **Remaining (2026-10-04):** `running-time-drive` (ADR-133) admits
  `Time.running()` as a `drives` source; an elapsed (clocked) clock is
  still refused as one.

- **Should a time request report the instants it PASSED without firing?**
  A maker asking "what happened between 0 and 10 seconds" is answered by
  the commits; one asking "which releases were disengaged" is not. The
  same question ADR-126 records for constraints examined but not met
  (above). **Open.**
- **Does an elapsed clocked root want `set_keyframe` refused?** Today
  `set_state(time=)` is a general delivery and the clocked simulation
  does not own the clock the way a run owns its coordinates, so both go on
  working over a clocked root. Left alone: this cycle refuses nothing that
  already works. **Open, a question.**

## Findings from the framework cycle `publish-the-clocked-machine` (2026-09-17)

What the implementation and its adversarial review found beyond the
ratified design, and what this cycle deliberately did not fix. The full
write-up is
`openspec/changes/archive/2026-09-17-publish-the-clocked-machine/evidence.md`,
the decision is ADR-128, and the originating project is
`projects/Calculators/Curta-Type-I-3x` (branch `direct-operation`, HEAD
`9fb725f`; spike worktree `WTs/clocked-spike`), whose clocked model
reproduces the operating model's registers at every stroke end and is
worth nothing to its pilot until a browser can crank it.

### The framework's two meanings of `%`

Not Python-versus-JavaScript. The DOCUMENT's `%` is TRUNCATED in all
three runtimes that read one (`math.fmod` in the framework's two
evaluators, JavaScript's native `%` in the viewer's). What differs is
CALLABLE versus GRAPH, and the framework is on both sides:

- **Cross-mode, and newly visible.** A commit LAW is CALLED with the
  bank's numbers, so its `%` is Python's FLOORED remainder; a RUNNING law
  edge of the same text is evaluated as a GRAPH, so its `%` is `fmod`.
  The same law text therefore means two different things under a clocked
  root and under a running one. This cycle publishes the truth of the
  place it publishes from — a published commit law is DESUGARED to the
  floored remainder, verified against CPython's `float_rem` over 500 000
  random double pairs with zero value mismatches — and does not
  reconcile the two modes, because doing so would change what a running
  law edge MEANS and move version 5. **Open.**
- **Pose versus graph, framework-wide and PRE-EXISTING — for the
  pilot.** A `drives(law=)` whose law takes `%` of a negative POSES
  through the Python callable and PUBLISHES the graph applied to
  symbols, so the rendered pose and the published expression already
  disagree, in **every document version from 2 upward**. Nothing in this
  cycle caused it and nothing in this cycle could fix it: the fix moves
  what a published pose expression means, which moves versions 2 through
  7. It needs the pilot's decision about which side is right before any
  cycle touches it. **Open, held for the pilot.**

### Two things the document had to invent, and what they cost

- **The exactness claim is stated, not assumed.** The clocked corpus
  agrees BIT FOR BIT and carries `"tolerance": {"float": 0.0}` as a
  field of the file. It rests on IEEE `+ - * /` and `sqrt` (correctly
  rounded by the standard), the truncated remainder (exact) and the
  floored one composed from it (one further rounding), the selecting
  operations (`floor`, `ceil`, `abs`, `sign`, `min`, `max`, the six
  comparisons), and the landing walk, a bisection in the ORDINAL space
  of a double's own bits. It does NOT cover a TRANSCENDENTAL or a POWER,
  neither correctly rounded, and the generator REFUSES a machine
  carrying one in a published commit law, event level, constraint level
  or chain — so the limitation is enforced rather than remembered. A
  project that ever needs a transcendental commit law needs a
  per-machine tolerance field beside the file's own, one machine opting
  out by name, and not a window the whole file relaxes into. **Open as a
  shape, not as a defect.**

### Non-goals of this cycle, with the shape a later one takes

- **A structural pre-check for two writers at one event** (ADR-125's own
  follow-up, above) stays open: publishing it would mean publishing a
  claim the framework does not make.

- **A `Committing.jumps` entry may classify `constant`.** `_compiled`
  classifies EVERY driver among a relation's sources, so a driver the
  level does not read answers True to `moves_with`. The published
  `shapes` omits those entries, because the export requirement admits
  `affine` and `kinked` and a consumer needs the inputs that can MOVE
  the level; `moves_with` and the request path are untouched. Tightening
  `moves_with` itself would save a wasted solve per unrelated driver and
  is worth its own measurement. **Open, small.**

### Closure 1: two landings the shared locator had no answer for

- **The RUNNING walk still scales by the ulp of the value it starts
  from.** `_Walk._far_side` passes no segment, deliberately, so that
  `tests/running-corpus.json` and every running landing stay
  byte-identical — which they are, by construction and not merely by
  measurement. The same latent defect therefore remains on the running
  path, unmeasured and unreachable by any current fixture. Fixing it
  means regenerating the running corpus, which is another cycle's
  ratified artifact. **Open.**

## Findings from the framework cycle `play-the-instruction` (2026-09-17)

What this cycle deliberately narrowed, what it left asymmetric, and what
its implementation found beyond the ratified design. The full write-up is
`openspec/changes/archive/2026-09-17-play-the-instruction/evidence.md`,
the decision is ADR-129, and the originating project is
`projects/Calculators/Curta-Type-I-3x` (branch `direct-operation`, HEAD
`9fb725f`), whose `ClockedCurta` declares `'Turn crank':
Instruction(by={'crank_rotation': 360}, duration=2)` and could not be
watched turning it. Nothing here is a defect.

- **An instruction under a clocked root names EXACTLY ONE driver, and
  that is a deliberate, liftable narrowing.** One naming two would be a
  SEQUENCE and one naming none would move nothing; both are now refused
  where the machine is compiled, which is before any document exists, so
  every instruction a version 8 document carries is one a consumer can
  play. A multi-input instruction on a clocked root was legal before this
  cycle — published as a disabled button — and is now a construction
  refusal. No model in this repository, in the Curta or in any fixture
  declares one; checked. **What lifting it costs, stated so a later cycle
  does not have to rediscover it:** requests are atomic INDIVIDUALLY
  (ADR-125) and a sequence of them is not, so it needs a
  snapshot/restore envelope, a rule for a STOP in the middle of the
  sequence, and two more corpus features; it would be a THIRD meaning for
  one declaration, since a running root moves the named inputs
  CONCURRENTLY over one duration; and it changes `trigger`'s return
  shape, which is a `Request` today precisely because one input means one
  request. Lift it when a project writes the machine, not before.
  **Open as a shape, not as a defect.**
- **`trigger` under an UNTIMED root still returns `None`.** It ramps, as
  it always did, and reports nothing; a RUNNING root returns its tuple of
  command handles, and a CLOCKED one now returns its single `Request`.
  Three bases, three return shapes. The asymmetry is recorded rather than
  fixed because no project needs an untimed ramp's handle, and it is now
  pinned by a test (`test_an_untimed_trigger_still_returns_nothing`) so
  it cannot drift unnoticed. **Open, a question, small.**

- **`docs/api-reference.rst` documented NO clocked API at all** until
  this cycle. `Request`, `Commit`, `Clocked` and `ClockedError` were
  never added by ADR-125..128, and `Request` is still not exported from
  `machinome.simulation`. A short **Clocked simulation** section was
  added here because this is the first cycle to hand a `Request` to a
  consumer and the two new fields needed somewhere to live; it is more
  surface than the ratified task named, reported rather than assumed, and
  accepted at review. **Whether `Request` should be exported from the
  package is open, and unasked by any project.** **Open, small.**

  **Remaining (2026-10-04):** the clocked API section is in the manual;
  only the export question stays.

# Review of the cycles landed after the 0.7.0 fold (2026-09-23)

**Status: review findings, recorded for the pilot; nothing here is triaged.**
Between the fold commit `a659cc7` (22 September, 22:24) and `26cbd63`
(23 September, 08:07) main took seventeen commits: eight complete OpenSpec
cycles and one merge, every record citing the pilot's standing autonomous
framework-fix mandate. Four cycles speed the Curta (ADR-139, ADR-140, the
Follow prefix reuse, the tick-local fold cache), one adds the `Follow` law
(ADR-141, document version 12), three correct the exact kernel (ADR-142 and
its amendment, ADR-143). All eight new test files pass together (60 tests,
22 subtests); no correctness defect was found in the diffs. The findings
below are what the review left open.

- **`Follow` is deliberately narrow, and the narrowing is recorded only in
  the archived change.** The retained coordinate must be terminal among
  program edges (a downstream reader would need the swept path, not the
  endpoint delta); the two sources must be run inputs, held bank
  coordinates, or unbranched affine ordinary-law chains carried as exact
  `Motion.line` values, so wiring and formula ancestry are refused rather
  than approximated by an endpoint chord; the matching lower and upper
  Bounds are recognised by graph text (`str(graph)`) and the same read set,
  so an equivalent expression written differently is refused. The Curta's
  bell-turn and lift sources sit inside every one of these boundaries.
  **Open as a shape, not a defect:** lift each limit when a project writes
  the machine that needs it, and record here which one.
- **The exact-kernel corrections cost time that was measured only on the
  Curta.** ADR-143 deep-copies both operands of every native Common, Fuse
  and witness Section; ADR-142 adds a section plus up to 1,872
  zero-tolerance classifications after every empty near-contact common,
  and `_false_empty_witness` computes six bounding boxes per call, which
  one profile showed to be most of the guard's cost. The full framework
  suite went from about 393–405 s in the earlier cycles to 460 s in the
  last one, with host load uncontrolled. No other project's exact tests
  were timed. **Deferred:** time the exact suites of two or three
  catalogue projects on the fold commit and on main before the next
  release, and record the numbers here.

  **Note (2026-10-04):** 0.7.0 and 0.7.1 were released without these
  numbers; the timing is still unmeasured.

  **Measured (2026-10-07):** the cold exact suites, on the fold commit
  `a659cc7` (`--exact`) against the fix-warts-3 bench `e07df5ed`
  (`--brep`), each project at its last 0.7-era commit for the first and
  its current checkout for the second, one run at a time, a fresh
  `SOLID_BUILD_DIR` for cold: wall clock 02, 334.0 s → 1194.3 s (3.6×,
  22 tests, the same six project failures with the same volumes); the
  combination safe lock, 33.6 s → 159.3 s (4.7×, 14 passed); the
  Pascaline module, 164.6 s → 163.2 s (its parts are all STL meshes, so
  no B-rep common runs). Warm, the verdict store serves every comparison
  (34.1 s and 6.0 s); warm with `--no-verdict-store` the ratios are 3.7×
  and 4.9×. The same commons are asked on both trees (643 and 730, all
  but 6 and 5 empty) and the Boolean itself is 4–9 % slower; ADR-142's
  witness search on the empty ones is 73.5 % of the clock's run and
  78.9 % of the lock's. Bounding boxes are 0.2 % and 2.4 %, so the review's
  "six bounding boxes per call" is not the cost: the witness's
  `BRepAlgoAPI_Section` is 65 % of the lock's run and the stencil's
  classifier probes about 44 % of the clock's. Thor's interference walk
  (116 s on 7 September, 1,999.7 s on 7 October, all in empty commons) is
  the same shape. Evidence: wall-clock counters around the engine
  functions, since cProfile under Python 3.12 recorded 17 s of a 160 s
  run. Still open: whether the witness should run on every empty common.

# Piece identity split by OpenSCAD facet order (2026-09-23, CI)

The facet-order defect is fixed (ADR-145). One item was left as is:

- **Committed documentation exports carry the old ids.** The
  `docs/_exports/counter-*/manifest.json` piece ids were digested from
  raw bytes; nothing reads them for identity, and they change the next
  time those exports are regenerated. **Left as is** in this cycle.

# Interface gaps: constrained sketches and closed loops (2026-09-23, pilot)

Not a project finding: two gaps in how a maker states a design, recorded at
the pilot's request so they are not lost. The assessment behind them is
`workflow/ongoing/mates-and-sketches.md` (§2, ideas 1 and 3; §5.3 and §5.4).
Its idea 2, mates between named frames, is the part with project evidence
already on record and is tracked there, not here.

- **No constrained sketches.** Mainstream CAD builds a part from a rough 2D
  profile the author relates — horizontal, equal, tangent, coincident, a
  distance from an edge — and a solver computes the coordinates; features
  are built from the solved sketch. machinome states design intent only as
  one-way parameter formulas, and a part's profile is whatever its backend
  draws (CadQuery's experimental constrained `Sketch` is the one backend
  that has a solver). **Deferred:** no project has asked. Comes back when a
  project's parts genuinely suffer from hand-computed profile coordinates;
  the note's lean is to leave it to the backends, since machinome's job is
  the machine, not the part.
- **No closed-loop solving (skeleton sketches).** A mechanism drawn as a
  stick figure — links, pivots, lengths — keeps its loops closed as it is
  dragged, so a four-bar, a slider-crank, a delta or a Peaucellier never
  has its law derived by hand. machinome closes every loop with a
  hand-derived law: the kinematics helpers (ADR-076), the `Follow` law,
  the hexapod's hand-inverted `R_roll · R_pitch · R_yaw · T_height`, and
  the deferred openflexure four-bar decomposition (Deferred item 11 above).
  **Deferred.** Pilot direction (2026-09-23): the solve happens at
  compile time, never in the viewer; the build publishes a closed form
  where one exists, or a sampled law the viewer interpolates, and judges
  the branch, dead points and closing range once. The viewer receives the
  mates to represent them, and solves nothing (note §5.3, §5.5). Open
  solvers exist (SolveSpace, FreeCAD's planegcs and Assembly solver) for
  the build-time side. Comes back
  with a linkage machine that wants its loop closed rather than derived —
  a second flexure stage, or a Foundry machine built around a linkage — and
  is a natural neighbour of 0.9 dynamics on `workflow/ongoing/roadmap.md`.

## Findings from the Thor project's fastener holders (2026-09-26)

Recorded from project-lane work in Thor, change
`hold-the-fasteners-by-their-bodies` (Thor main `8e575f3`): turning the
tool left bolts and nuts floating behind the gripper, because every
derived fastener of a design group was held by the link's node and stood
in its frame, while some fasten a body that moves inside the link (the
crown plate and gripper the tool turns, a jaw on its parallelogram, a
pinion on its shaft). Thor now holds each fastener in the body it
fastens and guards it with a test that, at seven poses, reads every
fastener's and every part's world placement and holds the two together.
Two findings for the framework; neither is requested, both await the
pilot's triage.

- **No documented read of a node's world placement.** Thor's
  `FastenerRideTest` needs each part's and each fastener's placement in
  world coordinates at a pose, and the public contract gives none; the
  test reads `machinome.node.base._compose_world_matrix`, as the
  workspace's pose-capture tool (`docs/motion-general-refactor/capture_poses.py`)
  does. A project test that holds two nodes together across poses is a
  recurring shape (every "rides with" contract), so the read is a
  candidate for the public contract when a second project needs it.
  **Recorded.**

# OpenSCAD parameter values are echoed by hand (2026-09-26, the vet survey)

- **Three printers run OpenSCAD themselves to read a parameter's value.**
  The catalogue survey behind `vet-the-project` (2026-09-26) found that
  every `subprocess` in the survey but one is the same workaround:
  the project needs a number an OpenSCAD source computes (a rod length,
  a bearing offset, a layout placement), and nothing in the framework
  hands it over, so the project writes a probe `.scad` that `echo`s the
  names, runs `openscad -o <file>.echo` in a temporary directory, and
  parses the `ECHO:` lines back into Python. Evidence:
  `3D-Printers/Metamaquina2/simulation/params.py` (lines 22-23, 54-67: a
  `PARAM`/`PRECISE` echo pair per name, the second splitting a scalar
  into integer and fraction because OpenSCAD prints six significant
  digits), `3D-Printers/snappy-reprap/simulation/params.py` (lines 26-27,
  72-89: the same probe, written independently), and
  `3D-Printers/hangprinter/simulation/csg.py` (lines 16-17, 75-81 and
  234-248: `openscad -o layout.csg` for the layout tree, and an `echo()`
  helper for expressions). Each is `outside-universe` (`subprocess`,
  `tempfile`) and `file-write` under `machinome vet`, so none of the
  three can be pure while the only way to a parameter value is running
  OpenSCAD by hand. The fourth `subprocess` in the survey,
  3DPrintedClocks' `check_models.py`, is a quality audit, not a model
  need. **Gap:** the SCAD import could close it by reading a source's
  top-level assignments, or evaluating named expressions, through the
  OpenSCAD run the framework already makes, with the precision the
  projects had to recover themselves. Not triaged.

## Findings from the SO-ARM100 project's migration onto mates (2026-09-26)

The first migration of a URDF design onto frames and mates, in
SO-ARM100 (project branch `frames-and-mates`, commits `92fb5d0` emitter
and red test, `9762d9b` migration, `ce8b3b1` records; validates framework
`main` at `61f2335`): six revolute joints read verbatim from
`Simulation/SO100/so100.urdf` -- the joint's `<origin>` as a frame of the
parent link, the child's own frame as a bare `Frame()`, the `<axis>` as
the freedom's line where it is not the moving `z` -- with
`capture_poses.py compare` at maximum deviation 0 over 25 poses and 110
leaves (2.1e-13 mm unrounded, the difference of composition order), the
project's tests unchanged but for the two that compared the deleted hand
transcription, and `Rest`/`Grip` snapshots pixel-identical to `main`. The
design states its joint lines, so the emitter needs no hand table of
lines (Thor's `ROOT_CHAIN`). Nothing the URDF states was refused. The
project's guard reads only documented surfaces (`resolved_frames`,
`declared_mates`, the mate's ends and freedom). Two findings; both
recorded, not fixed, until the pilot triages them.

- **Two direction snaps still work one component at a time.** Since
  `snap-keeps-the-triad-unit` (6 October 2026) a joint's axis and a
  frame's directions on its snapped path snap to a principal axis only as
  a whole (`machinome.motion.joints._snapped_direction`), so they stay
  unit. Two other directions still pass each component through a
  per-component snap: the axes a SITE-declared joint carries into the
  child's own rest frame (`Joint`'s carry in `machinome/motion/joints.py`:
  the inverse rest placement, normalized, then `_snapped` on each
  component), and the axis of a mate's rest rotation (`mates._axis_angle`,
  each component through `mates._snapped`, nearest integer within
  `1e-9`). Either can leave a direction a few millionths off a principal
  axis `1 + 2e-11` long, as the frame and the joint did. No project is
  known to reach either: the SO-100 declares no site joint, and its rest
  rotations publish exact axes (`[1, 0, 0]`, `[0, 1, 0]`, `[-1, 0, 0]`).
  Each would be a one-call change to `_snapped_direction`, with its own
  red test. **Recorded.**

## Findings from the OpenArm project's migration onto mates (2026-09-26)

The validation of `state-the-freedom-per-instance` (ADR-150) in its
originating project: OpenArm's seven arm joints and two finger joints
stated once as mates whose fixed frame's `at` and whose freedom's `axis`
and `range` are functions of the parent's `left`, realized per side
(OpenArm branch `frames-and-mates`, commits `8a62ad7`, `53c63f3`,
`7127d19`; framework `b7cc651`), with `capture_poses.py compare` at
maximum deviation 0 (unrounded 0.0) on every model, the four documented
suites at their `main` counts, and the three documented snapshots
identical to `main`'s. Nothing was refused. Four findings; all recorded,
not fixed, until the pilot triages them.

- **No documented read of a mate's resolved line and range for one
  instance.** The ratified scope of ADR-150 deferred it ("no resolved
  read"); OpenArm is the project that needed it: its guard has to hold
  each side's realized line and range to the URDF, and the class reads
  return the function. It checks through behaviour instead -- a bound
  mate turns the child's `mesh` about the side's URDF axis through the
  URDF point within 1e-6 mm, and a binding 0.01° past each side's limit
  raises `JointRangeError` naming the mate -- which is a correct guard
  and a long way round. Thor's guard before `read-frames-and-mates` was
  the first project to reach for the same numbers. What is wanted: a
  read, on a realized assembly or its mated child, of each mate's
  resolved axis, anchor and range for that instance, beside
  `resolved_frames`. **Recorded.**

## Findings from the AlbertPro project's migration onto mates (2026-09-27)

Recorded on 27 September 2026 on the framework branch `hold-by-mate`
(`f81fef31`), which was never integrated; brought to `main` as written on
13 December 2026, and not triaged again against what the framework has
become since.

The validation of `hold-by-mate` (ADR-152) in its originating project:
Albert's printed chain by eight revolute mates read from `RL/dog.xml`
and its twenty rigid mates -- four leg seats and sixteen bought parts
(hip servos in the trunk's bays, horns in the thighs' holes, knee servos
on the shins' bolt patterns) -- in the class of the printed part that
holds each (AlbertPro branch `frames-and-mates`, commits `23707e1`,
`c712ed5`, `2c194f7`; framework `49a8fc5`), with every printed and bought
leaf at deviation 0 over 36 poses (the ten left knee-servo leaves at
1.4e-14 mm unrounded: the mate composes one half turn about
`(1, 0, 1)/√2` where the deleted wrapper wrote two rotations), the
documented suites at their `main` counts, the three snapshots
byte-identical, F14's shaft-against-horn measurement unchanged, and the
printed-only view (D12) kept through the documented `Flag` and
`omit()`. Nothing the project needs was refused. Six findings for the
pilot's triage; all recorded, none fixed.

- **A seat cannot read a child's number.** A frame declared on an
  assembly resolves before the assembly's children exist, so
  `BoltedServo.ears` cannot state its `at` from the servo's own
  `ear_inset`, and a screw's seat on the servo would need the servo's
  `ear_span` and the screw's `length`. The project reads one constant
  (`hardware.EAR_INSET`) from both the part and the frame, guarded by a
  test, and keeps the screws and nuts placed by `render()`. A frame that
  could read a directly declared child's realized numbers would let a
  holder state a seat in the held part's own terms; whether that is
  wanted, or whether a part should publish its connectors for its holder
  to read, is a design question. **Recorded.**
- **A nut cannot be held on its screw's tip.** The screw is placed by a
  mate in the same assembly and a fixed end on a mated sibling is
  refused (a sibling does not carry a sibling), so the nut stays placed
  by hand. The third project to meet this edge (Thor's fasteners,
  AlbertPro's screws and nuts); a rigid mate onto a rigidly held sibling
  needs only an ordering of mates, not a moving fixed end. **Recorded.**
- **Per-corner mates are written per corner.** A mate on a child a base
  class declares is refused, so Albert's four corners carry twenty
  near-identical statements (`UpperLegFL.knee`, `UpperLegFR.knee`, ...)
  where a base class could state one over a per-corner frame function
  (base-class frames and a base-class `Flag` already read from subclass
  bodies). ADR-150's per-instance functions were the same need seen
  from the freedom's side. **Recorded.**
- **A joint range has no tolerance at its limit.** Stating `dog.xml`'s
  knee range on the mate refused Albert's `Stand` pose by one unit in
  the last place (`-5.844169510334396` outside `-5.844169510334397`):
  the project's sqrt-based clamp lands on the limit with float noise
  and the range check is exact. The old joints stated no range, so the
  mates state none; the clamp and the bench's slider limits hold the
  range. Whether a range should admit the joint's own `1e-9` is a
  question the next project that clamps onto a limit should answer.
  **Recorded.**
- **One design body may take two mates** (a project shape, not a
  defect): Albert keeps a `Leg` container above the thigh so `LegBench`
  builds a leg at its own origin, so each hip is a rigid seat on the
  trunk plus a revolute in the leg. **Recorded.**
- **The printed-only view costs plumbing.** Keeping D12 needs a
  `hardware = Flag(True)` on seven classes, handed down, and three
  `render()` methods that `omit()` the held parts when it is off; the
  flag enters the assemblies' identities. It works with rigid mates
  because an omitted held part is simply not placed. A cheaper spelling
  for "leave these children out of this build" is a candidate when a
  second project wants a view by kind of part. **Recorded.**

## Curta Type I — no 3MF leaf (27 September 2026)

Recorded on 27 September 2026 on the framework branch `wrap-a-3mf-part`
(`b79e7c17`), which is not integrated: `ThreeMfNode` and the change the
entry names are on that branch and not on `main`. Brought to `main` as
written on 13 December 2026.

- **The originating design has no STEP or STL, only one slicer project.**
  `Curta-Type-I-3x` wants the parts of MakerWorld design 3349077, "Curta
  Type I Calculator - 2x Scale" by csbrady (CC BY-NC-SA 4.0), published
  only as `curta-2x-files/2x_CURTA_Calculator.3mf` (25,626,061 bytes,
  measured 27 September 2026). The file is an OPC package whose root
  model requires the 3MF Production extension: its 244 root objects hold
  no mesh directly, each a `<components>` list pointing through `p:path`
  into 244 external `3D/Objects/object_NNNN.model` files holding 226
  distinct watertight meshes and 1,981,464 triangles. The build's 244
  items lay the parts out on 19 print plates, turn many to print
  orientation (38 upside down) and size them non-uniformly for the "2x"
  edition (174 items scale by 0.667 uniformly, 38 anisotropically, 30 by
  1.0, 2 by 1.2) -- the per-part fit adjustment exists only in these
  build transforms. No object carries the core `name` attribute; names
  live only in Bambu Studio's `Metadata/model_settings.config`, keyed by
  object id and repeating (17 objects named `Digit Axle x17【H2】`).
  Eight objects nest a Bambu "modifier" component of core type `other`
  (a print-settings volume, not printed geometry) beside a real shaft;
  one, `Gear Clip x9 [C5]`, is nine disjoint clips as nine components.
  Python's `trimesh` 4.4 3MF loader needs `lxml`, which the framework does
  not depend on, and does not follow Production-extension paths, so it
  reads no geometry from this file. The framework had no leaf for this
  shape at all: `StlNode` reads one mesh file and `StepNode` a STEP
  document, neither a sliced package's build.
  **Taken up by this cycle** (`wrap-a-3mf-part`): a new faceted leaf,
  `ThreeMfNode`, reads one object of a 3MF build as a part, under
  `StlNode`'s three rules, following Production-extension components,
  placing the selected object by its build item's transform whole (the
  core specification's own row-vector convention, checked against this
  file: the row-vector reading lands every one of 242 plated objects
  inside its own slicer-reported plate box, the transposed reading does
  not), and refusing what it does not understand by name. The Curta
  repository adopts the leaf later, in its own repository and on its own
  schedule; this cycle writes nothing there. See
  `openspec/changes/wrap-a-3mf-part/` for the full design and evidence.

## Findings from the framework cycle `name-what-is-refused` (2026-10-06)

- **Two comparisons and two messages that cycle left as they were.**
  Neither is reached by a known project. (1) The several-ends self-read
  check does not expand an inferred node: `(rack &
  wheel).drives(wheel.turn, law=...)`, the node standing for its one
  joint as a source beside the driven `wheel.turn`, is not recognized as
  a READ of the driven end unless a reused-joint mate's handle is among
  the ends, because `couplings._alias_comparison_key` expands inferred
  nodes only then. `name-what-is-refused` expands them for the
  one-to-one comparison alone, where a match is only ever refused;
  expanding them in the several-ends comparison would turn an
  unrecognized shape into a read, which is semantics rather than a
  message. (2) The constraint-intersection refusals name a bank id or a
  class: `simulation/program.py`'s `'{identifier}: constraint
  intersection (lo, hi) is empty'` and `motion/constraints.py`'s
  `'{Class}.{joint}: constraint intersection ...'` would name the joint a
  mate installed on the moving child (its bank id is
  `...left_finger.left_travel`) or the child's class, not the mate, for a
  mate's coordinate an ancestor constrains. The bank id is what the run
  and the published document carry, so renaming it is not a message
  change. Evidence:
  `openspec/changes/archive/2026-10-06-name-what-is-refused/design.md`,
  "Open Questions". **Recorded.**

## Findings from the framework cycle `children-refuse-early-reads` (2026-10-06)

- **Eight clock models refuse to load until their colour loops are
  rewritten.** 3DPrintedClocks wall clocks 12, 25, 28, 32, 36, 37, 39 and
  40 colour parts in `render()` by looping over `self.children` (clock
  12 over `self.numerals.children`), eighteen reads in all. The list is
  always empty there, so in seven of the clocks sixty dial islands and
  forty other parts were published uncoloured; clock 40's three loops
  were dead code beside class-level colours. Since this change each of
  the eight is refused at load, naming the assembly and the attributes
  to address. The rewrite is project work on the project branch
  `children-reads` (worktree
  `projects/3DPrintedClocks/WTs/children-reads`, not merged): clocks 12,
  25 and 28 are rewritten there (`58ff90e`) and load with their colours
  against this framework; 32, 36, 37, 39 and 40 are not yet rewritten. Clock 36
  also holds a nineteenth read in a `WindingKey` class its tree never
  instantiates. Evidence:
  `openspec/changes/archive/2026-10-06-children-refuse-early-reads/evidence.md`,
  §4. **Recorded.**
- **A read outside any phase before linking still answers an empty
  list.** A helper walking `node.children` on a root nobody has
  assembled reads an empty tree and passes vacuously. No measured case:
  AlbertPro's and the clocks' test walkers run after assembly. Left as
  it was; design.md, Open Question 2, of the same change. **Recorded.**

## Findings from the framework cycle `tooling-paths-and-flags` (2026-10-06)

- **`--render` is accepted and never forwarded, and its help calls it the
  default.** `machinome snapshot --render` is parsed, made mutually
  exclusive with `--preview` and refused under `--renderer web`, but
  `OpenScadRenderer.build_command` never reads `args.render`, so it changes
  nothing. Its help says "Full render (the default, slower but accurate)",
  and `docs/reference/cli.rst` says it "does a full render (OpenSCAD's
  default: slower, accurate)". OpenSCAD 2021.01's PNG default is its
  OpenCSG preview: on a cube with a sphere subtracted, the default image is
  byte-identical to the one `--preview=opencsg` writes. Its full render
  needs `--render=<value>` (a bare `--render` takes the next token as its
  value, as `--preview` did), is slower, and draws the CGAL result without
  the model's colours: `color("red") cube(10); translate([15,0,0])
  color("blue") sphere(5);` comes out all one yellow. Forwarding it as
  `--render=cgal` and correcting the wording, or correcting the wording
  alone (or removing the flag), are the two remedies. Held for the pilot:
  forwarding changes what an existing flag draws. Evidence:
  `openspec/changes/archive/2026-10-06-tooling-paths-and-flags/design.md`,
  Context §2 and Open Question 1. **Recorded.**
- **A failed OpenSCAD render reports only its standard error.**
  `OpenScadRenderer.render` writes `OpenSCAD rendering failed:` followed
  by the subprocess's standard error. OpenSCAD 2021.01 prints its usage
  dump on standard output, so a refused command line, such as the bare
  `--preview` this cycle fixed, reached the user as that line and nothing
  after it. Candidate fix: print standard output when standard error is
  empty. Evidence: the same change's design.md, Context §2 and Open
  Question 2. **Recorded.**

## Findings from the framework cycle `name-solids-by-path` (2026-10-06)

- **An engine's own error still names a part by its bare name.** Every
  assertion message of `machinome.test` now names a part by its path below
  the node under test, but the labels the engines carry into their own
  errors are still `node.name`: the mesh engine's refusal of a flexible
  part's mesh (`f"{node.name} at this binding"`, handed to `_admitted`),
  the B-rep engine's `intersect_shapes` labels for an assembly candidate
  pair, `_brep_verdict`'s labels in `_intersection_stats`, and
  `fuse_shapes`'s labels in `assertJoined`. They are passed from
  module-level helpers that hold no node under test, so a reader can see
  `wheel` in an engine error beside `centre.wheel` in an assertion. No
  project has asked about them; qualifying them means threading a root
  through those helpers on the per-pair path. Evidence:
  `openspec/changes/archive/2026-10-06-name-solids-by-path/design.md`,
  Decision 4, second table. **Recorded.**

## Findings from the framework cycle `keep-the-corpus-cursor-honest` (2026-10-06)

- **The crossing and stop rings are bounded in entries, not ticks.**
  `_ring(record)` in `machinome/simulation/run.py` is
  `deque(maxlen=record)` for all three of a running `Sim`'s rings: the
  trajectory, the crossings and the stops. Its refusal message calls
  `record=N` "a ring of the most recent N ticks", and `Sim.crossings`
  documents "the bounded ring `record=` asked for", but a run that records
  more than `record` crossings, or stops, drops the oldest ones however
  few ticks they came from. A corpus counter (`crossings_seen`,
  `stops_seen` in `tools/generate_running_corpus.py` and its replay) that
  has reached a full ring's length can no longer advance, so a corpus
  generated from such a run would silently record nothing more. The
  generator sizes `record` as `steps + 1`; the fullest committed scenario,
  `RangedBlock`, holds 3 crossings in a ring of 9, so nothing is lost
  today. Evidence:
  `openspec/changes/archive/2026-10-06-keep-the-corpus-cursor-honest/design.md`,
  Open Question 2. Not reached by any corpus; a generator guard or a
  change to the ring's unit is a decision of its own. **Recorded.**

## Findings from the framework cycle `clocked-snapshot-identity` (2026-10-07)

- **A declared driver or state range is neither enforced on a clocked bank
  nor part of the clocked identity.** The clocked identity lists compiled
  joint bounds only: the export spec's `clocked.identity` and ADR-128 name
  "every compiled constraint's coordinate, side and level", and a joint
  range on the register counter's units dial, 324 against 360 degrees,
  changes it. The `range=` declared on a `Driver` or a `State` does not.
  On the bench, the register counter of `tests/clocked_project/counter.py`
  rebuilt with its `units` state's range `(0, 9)` widened to `(0, 19)`
  keeps identity `07f7121997107d68…`, and so does the counter whose
  `crank` driver declares `range=(0, 7200)` where it declared none; a
  snapshot of the original therefore still restores into both after
  `clocked-snapshot-identity`. The clocked executor reads neither range:
  a request is clipped only by compiled joint bounds, and
  `Sim(Counter(), state={'units': 15})` is accepted, its bank holding
  `units: 15`. Adding the declared ranges to the identity would change
  every published `clocked.identity` and the definition in the export spec
  and ADR-128. Evidence:
  `openspec/changes/archive/2026-10-07-clocked-snapshot-identity/design.md`,
  Open Question 1, and its `evidence.md`. **Untriaged.**

## Findings from the framework cycle `production-reads-once` (2026-10-07)

- **A missing source on a child that only `render()` creates still reads
  as a changed input.** `production-reads-once` refuses a missing source
  when `ModelSnapshot(model)` or `Production(model)` is constructed, but
  only for the nodes that exist then. A child that an assembly's `render()`
  constructs is first met by the lazy structural walk, where
  `observe_input` turns the failed first observation into
  `ModelInputChangedError`. On the bench after the change, an assembly
  whose `render()` returns a fresh leaf naming
  `/nonexistent/render-made.txt` gives, from `ModelSnapshot.occurrences`,
  `ModelInputChangedError: input observation failed:
  /nonexistent/render-made.txt: [Errno 2] No such file or directory`, and
  from a production's `bom`, `ProductionInputChangedError` with the same
  message. Refusing it as missing needs a choice of how the walk's
  `ValueError` wrapping and production's reads carry it, and changing
  `observe_input` would also change what a consumer gets for a missing
  evidence path. Evidence:
  `openspec/changes/archive/2026-10-07-production-reads-once/design.md`,
  Open Question 2, and its `evidence.md`. **Untriaged.**
- **A source changed between a verified load and binding escapes
  `Production(model)` as `ModelInputChangedError`.** `ModelSnapshot(model)`
  refuses a model whose verified source generation changed after the load
  (`tests/test_model_consumption.py::VerifiedModelGenerationTest::test_changed_executed_source_cannot_be_bound_as_verified`),
  and `Production.__init__` maps only `OSError`, so the facade's error
  reaches the production's caller unmapped, where a production read of
  the same change raises `ProductionInputChangedError`. On the bench after
  the change, a production over the scratch project of that test, bound
  after `dimensions.py` was rewritten, raises
  `machinome.model.ModelInputChangedError: input validation failed:
  Project source changed at production model read: …/dimensions.py`.
  Mapping it changes the type a caller of `Production(model)` catches.
  Evidence: the same `design.md`, Open Question 3, and `evidence.md`.
  **Untriaged.**

## Findings from the framework cycle `report-the-instant` (2026-10-07)

- **An exception from `tearDown` or `tearDownClass` still aborts the run
  without a verdict.** `report-the-instant` made an exception from `setUp`
  or `setUpClass` an ERROR the run reports and goes past, but `run_test`'s
  `finally` still calls `tearDown` unguarded, `run_class_tests` calls
  `tearDownClass` unguarded, and `handle` catches only `StopTestRun`. On
  the bench after the change, a scratch case whose `tearDown` raises
  `RuntimeError('tearDown blew up')`, followed by a passing case, prints
  `Running ATearDownRaisesTest.test_a.` and a bare traceback through
  `handle`, `run_selection`, `run_class_tests` and `run_test`, then exits
  1 with no summary line; the following case never runs. No project has
  hit it. The same `_record_error` would cover it with the phase
  `tearDown` or `tearDownClass`; what a method that passed and then failed
  to tear down is counted as is the choice to make. Evidence:
  `openspec/changes/archive/2026-10-07-report-the-instant/design.md`, Open
  Question 2, and its `evidence.md`. **Untriaged.**

## Findings from the framework cycle `a-witness-is-interior-in-its-neighbourhood` (2026-10-07)

- **The empty-common witness stencil misses a shallow sphere dent.** A
  sphere of radius 3.75 mm sunk 0.2, 0.05 or 0.01 mm into a face of a
  10 mm block, with the Boolean patched to return an empty common, is not
  refused by `intersect_shapes`, before that change or after it, in any of
  five orientations tried: no point of the stencil is classified inside
  both. Its 26 directions at three steps from the section edges miss the
  thin wedge between a plane and a sphere that meets it at under 19°. That
  is a blind spot of the guard's finite budget, which ADR-142 does not
  claim is complete. The Curta's ±0.2 mm positioning-ball pairs, ADR-142's
  originating false empties, are still refused: there the stencil finds a
  point inside both. The change left the stencil as it was. Evidence:
  `openspec/changes/archive/2026-10-07-a-witness-is-interior-in-its-neighbourhood/design.md`,
  Open Question 2 (the scratch measurement `probe_sphere.py`). **Untriaged.**
  *Deeper than recorded (9 October 2026):* the same full 3.75 mm ball sunk
  0.5 and 1.0 mm into a block, a native common of 10.7 mm³ at 1.0 mm,
  is not refused either, before or after `witness-on-a-touching-pair`,
  which left the stencil as it was (that change's design.md, Context, M4,
  and `measurements/m4_spheres_and_cost.py`).

# Three findings from filming the clocked Curta (1 October 2026, found by Videomaker's curta-video campaign)

Findings 1 to 3 are fixed on main (`sim-through-a-symlink`, `sim-identity`,
`export-records-its-revision`, ADR-158); finding 4 is fixed by
`clocked-snapshot-identity`, and findings 5 and 6 by `strict-manual-build`
(both in `archive/fix-warts-3-2026-10-06/resolved.md`); finding 7 was not a
defect. The findings met by the bench's cycles that remain (recorded,
triage open):

8. **An export written inside the project and not ignored makes every later
   export there dirty.** The Curta's `export/` is untracked, so its record
   says `dirty: true` for untracked files that are no model source. Whether
   projects ignore their export directories, or the marker excludes the
   output directory, is the pilot's; the ruling as written was kept. Found
   by `export-records-its-revision`.
9. **Whether `viewer.json` and the browser snapshot should carry `source`**
   is open; no consumer has asked. The committed tutorial exports under
   `docs/_exports/` will carry the framework's own revision when next
   regenerated. Found by `export-records-its-revision`.
10. **`exclude_build_from_git` does nothing in a Git worktree**, so a project
    checked out as a worktree whose `.gitignore` lacks `_build*` sees its
    exports marked dirty after the first. Existing behaviour, recorded.
    Found by `export-records-its-revision`.

# A machine's identity depends on the module its model is imported from (1 October 2026, found by Videomaker's take-identity change)

**Status (as filed): recorded; triage open.**

The clocked machine's identity, published as the export's `clocked.identity`
and now as `Sim.identity`, includes the model class's module name: the same
`counter.py` gives the export's identity when imported as `models.counter`
and another identity under another module name. A consumer that records a
take through `Sim` over a model imported through a different `PYTHONPATH`
spelling is therefore refused as another machine, which is correct for what
the identity promises and surprising for the author, who changed nothing in
the model. Videomaker names the model as `module:Class` in its refusal and
lists the import module among the causes (its archived change
`take-identity`, 2026-10-01, finding 1). Ask: say in the identity's
definition (export spec, ADR-128) that the import module is part of it, or
anchor the identity on the project-relative module as the manifest's
`[tool.machinome.models]` names it, so the spelling of `PYTHONPATH` cannot
change a machine.

## A first build's sweep removes fused children's STLs (3 October 2026, framework)

Observed in the `exact-engine` cycle's fixture
`tests/meta_project/exact_fusion_current.py`: the first build of an exact
fusion leaves the fused children's `.stl` artifacts removed by the sweep,
and a second build restores them, so a test that needs every artifact
current must build twice. Pre-existing behaviour, observed and left
unchanged by the cycle. Not triaged: whether a fused child's STL is an
artifact the sweep should keep is a build-pipeline question.

## Findings from the framework cycle `backend-switch` (3 October 2026)

- **A self-materializing leaf that publishes nothing falls through to the
  OpenSCAD path.** `AbstractBaseNode.generate_stl` launches OpenSCAD for
  any rigid, unlocked node whose STL is not current after preparation; its
  gate is staleness, not "this node is presented as SCAD". A `LeafNode`
  subclass whose `materialize` returns without publishing its STL reaches
  `require_openscad`, and with OpenSCAD present would launch it on a
  `.scad` preparation never wrote (inferred from the code; not run with the
  binary). Probed on the bench with OpenSCAD absent: `node SilentProducer
  (SilentProducer) requires the OpenSCAD binary because its STL is rendered
  from SCAD by OpenSCAD; ...`. `JScadNode.materialize` is the core's one
  instance: its branch `if not os.path.exists(temporary): return`
  (`node/adapters/jscad.py`) means a `jscad` run that exits 0 and writes
  nothing ends in OpenSCAD, which `openscad-dependency` says a `JScadNode`
  never launches. No project uses `JScadNode` (lean-core plan's count: 0)
  and no self-materializing leaf outside the core exists, so the cycle
  recorded it and changed nothing (design.md, "Findings"). The remedy
  shape, should a project meet it: a refusal naming the node that produced
  no STL, made where `materialize` returns. Evidence:
  `openspec/changes/archive/2026-10-03-backend-switch/evidence.md`, §1.3.
  **Untriaged.**

## Findings from the framework cycle `lean-install` (3 October 2026)

- **A `machinome build` in a fresh project worktree hung for three hours.**
  During the cycle's deep validation, a `machinome build` of
  Actuators/Internal-Cycloidal-Actuator in a fresh git worktree
  (`WTs/lean-core-validation` under the project, on its virtiofs path
  `/mnt/data/machinome-projects/...`, with the ignored 35 MB vendor STEP
  copied in) hung: the `machinome build` process alive with 4 s of CPU, an
  empty `_build/actuator.lock`, no artifact written and no child process;
  killed by the orchestrator after three hours, at 18:29. The same build in
  the project's primary checkout, where artifacts exist, completed in under
  a minute. Not reproduced; the worktree was removed. Evidence:
  `openspec/changes/archive/2026-10-03-lean-install/evidence.md`, §5.1.
  **Untriaged.**

  **Remaining (2026-10-06):** the restart loop the `mesh-engine` cycle
  added here (a build whose sources were written moments earlier starting
  a new generation every second) is closed by
  `build-settles-on-a-grown-source-set`: a mesh or other part source newer
  than its module no longer stands a build down (see
  `archive/fix-warts-3-2026-10-06/resolved.md`). The three-hour hang
  itself is not claimed. Its vendor STEP was copied into the worktree after
  the checkout, the newest file there, so the same mechanism is plausible;
  but its recorded observations, no child process and no artifact after
  three hours, are not the loop's, which spawns a child each generation and
  writes assembly-time artifacts. Not repeated (the change's design.md,
  Open Question 1).

## Findings from the framework cycle `expression-type` (3 October 2026)

- **OpenSCAD's STL output is not reproducible run to run.** Two renders of
  byte-identical SCAD under the same OpenSCAD binary gave different STL
  bytes for several parts of Pin_tumbler_lock (Body, Core, DriverPin,
  Key, ...), and a piece's mesh volume therefore differed by one unit in the
  last place between two exports (`pieces[1].volume`
  `21065.08699624388` against `21065.086996243885`); exporting twice from
  the same build directory gives the same volume. Any byte-pinned
  validation across builds must hash the SCAD, never the STL or a
  mesh-derived number; the export manifest's `volume` carries that noise.
  Evidence: `openspec/changes/archive/2026-10-03-expression-type/evidence.md`,
  §6.1. **Untriaged.**
- **For the record, outside this repository.** machinome-mechanics' tests
  name solid2's `OpenSCADConstant` as the test of symbolic-ness
  (`tests/test_motion.py:46`, `tests/test_mechanisms.py:349`), now
  corrected by a mechanics cycle asserting
  `machinome.expression_graph.symbolic` (the pilot, 3 October 2026); and
  machinome-viewer carries a stray root-level `openscad.py`, outside its
  package and imported by nothing, importing
  `machinome.openscad.require_openscad`, which this cycle moved to
  `machinome.openscad.binary`. Evidence: the same file, §6.3, §6.5.

## Findings from the adversarial review of the framework cycle `production-layer` (4 October 2026)

Reviewed after the cycle was merged into `v0.8-split` (69c7019) at the
pilot's direction, so every item below is on the campaign line. The cycle's
focused suite (94 tests), its package fingerprint `cba98e72…`, its stated
base and its Curta and studio commits were all reproduced; the items are
what the review found beyond the record. Probes ran on the `v0.8-production`
bench against a faceted `FusionNode` of two self-materializing boxes with
one child translated in `render()`.

- **The draft bundle is not portable.** Every key of the manifest's
  `input_hashes` and `files`, every `source_paths` entry and every
  `instruction_path` is an absolute local path; the snapshot observes the
  framework's own source files through each node's MRO
  (`ModelSnapshot._sources`), so on the bench all seven input-hash keys of
  a sourced-only bundle were framework files under the worktree, and an
  installed framework will write its `site-packages` path into every
  maker's bundle. Root-relative keys, with the framework identified by its
  version, is the remedy shape. **Untriaged.**
- **`Finding.check_status` is always `"checked"`.** No code path produces
  another value, and the export manifest's `checks` block is a constant.
  The design's "an unrequested geometry-dependent check is not advertised
  as passed" has no runtime shape beyond omitting the finding. Either give
  the field a value or drop it before the contract is released.
  **Untriaged.**
- **The facade re-implements the preparation lifecycle by hand.**
  `ModelSnapshot._ensure.prepare` (`model.py:469-492`) copies `_prepare`
  and `InternalNode.materialize` minus markings, scope aggregation,
  `track_sources` and the `_prepared` flag. Fidelity held on the bench: the
  facade's fused STL and the lifecycle's had the same canonical content id.
  But the mesh-engine cycle is about to move these seams, and a copy this
  size drifts silently. Design debt, not a defect today. **Untriaged.**
- **Consumed STL bytes are held in memory for the life of a binding.**
  `ModelSnapshot.geometry` keeps `(observation, facts, data)` per artifact
  so a later copy pairs the same bytes with the same facts. Right for a
  partial Curta; a whole-machine export holds every printed part's STL at
  once. Scalability note. **Untriaged.**
- **Checked and found sound, for the record.** Vet reports the
  attribute-chain route (`import machinome.model as facade;
  facade.ModelSnapshot(...)`) as framework-internal, so the new deny
  entries are not bypassed that way. A mated assembly
  (`tests/mate_project/arm.py`) reads structure-only in both orders
  although mates bind ports at rest. The Curta consumer uses public members
  only and changed no simulation source.

## Voron-2 — native contact measurements and snapshot arguments (5 October 2026)

**Status: recorded; triage open, printer goal paused by the pilot during the
release.** Originating project: `projects/3D-Printers/Voron-2`, integration
`c08fa72`, evidence checkpoint `1fc9e9f`. These measurements used framework
`8d811411b13174e9f78eb636fcecc4943a740f5b` through an explicit `PYTHONPATH`,
CadQuery 2.7.0, molejo 0.2.1, SciPy 1.18.1 and Shapely 2.1.2 on Linux.
Installed 0.7.0 metadata did not identify that checkout. These original
measurements precede the release; the scoped main-branch recheck is below.
Recording them proposes no API,
source repair, collision epsilon or change to a release.

### Six screw/T-nut commons are false-empty; independent sections do not settle the volume

- **Symptom.** The printer cannot complete its native contact inventory for
  source pairs `(1290,1425)`, `(1305,1431)`, `(1306,1434)`, `(1319,918)`,
  `(1421,1083)` and `(1422,1084)`. Raw OCCT commons report valid empty
  shapes, but independently checked positive balls lie inside both originals.
  The framework correctly refuses clearance with `BrepCommonInconsistency`.
- **Evidence.** The project's `docs/evidence/thread-seat-actual-contacts.json`
  retains twelve ordered refusals and R0.01 mm balls independently cut and
  intersected against each actual operand. Those balls prove positive
  subvolume, not the complete overlap. For 1290/1425, axial section estimates
  are near 20.41077 mm3 while the transverse estimate is
  20.415075336799003 mm3; refinement has not established agreement or a
  rigorous error bound. See `thread-seat-section-diagnostics.json` and the
  retained area-accuracy/population records in the same evidence directory.
- **Smaller boundary reproduction.** Original nut 1290, section normal to Z
  at -43.06996213697989 mm: a section reported valid has curve endpoints up
  to 0.0013420880185748274 mm from their nearest topological vertices. Fine
  independent polygon sampling at 1e-6 mm rejects a self-intersection; an
  X section also fails. Direct trim endpoints and arclength endpoints agree
  exactly in this reproduction. Coarse sampling hiding the crossing is not
  an accepted answer. The project retains
  `simulation/tools/section_boundary_probe.py`, `polygon_section_probe.py`
  and `docs/evidence/resumed-integrated-validation.json`.
- **Ownership and workaround.** ADR-142's refusal is working as specified;
  no Machinome conformance defect is established. Sections use CadQuery/OCCT
  directly. Source validity alone does not certify a usable section or
  successful Boolean, and the evidence does not establish source corruption.
  There is no accepted workaround: bespoke witnesses/section diagnostics
  retain the contradiction rather than convert a false zero to clearance.
  Full native scan command: `machinome test --brep
  simulation/nominal_integrity.py:NominalIntegrity`, from the project with
  the recorded framework checkout on `PYTHONPATH`. It was deliberately
  stopped at the pilot's pause with twelve ordered failures still present.
- **Triage.** CAD-dependency investigation needed; complete overlap volumes
  remain unmeasured. No framework fix or replacement measurement is ratified.

### Copying before local relief defeats the material-containment proof for source 580

- **Symptom.** The strict subtractive-relief check for source 580 reports
  almost the whole fitted body as outside its original. This assertion calls
  a B-rep helper even when the enclosing fixture is invoked with `--mesh`;
  it is not evidence of a tessellation discrepancy.
- **Evidence.** `simulation/fits.py` uses `shape.copy().cut(cutter)`;
  `simulation/test_fits.py` requires `construction.cut(placed).Volume() ==
  0.0`. The retained `resume-components-mesh-022.log` reports
  93.68519567017215 mm3. A framework-free CadQuery reproduction on the
  unchanged extracted solids distinguishes topology copies:

  ```python
  import cadquery as cq

  source = cq.importers.importStep("simulation/.cache/part-0580.step").val()
  rail = cq.importers.importStep("simulation/.cache/part-1368.step").val()
  face = cq.Workplane("XY", obj=rail).section(0).faces().vals()[0]
  wire = face.outerWire().offset2D(.001)[0]
  tool = cq.Solid.extrudeLinear(wire, [], (0, 0, 600))
  tool = tool.translate((0, 0, -300))
  tool = tool.translate((6.963318810448982e-11, -.001, 0))
  for copied in (False, True):
      original = source.copy()
      operand = original.copy() if copied else original
      construction = operand.cut(tool.copy())
      outside = construction.cut(original)
      print(copied, construction.Volume(), outside.Volume(), outside.isValid())
  ```

  Both construction bodies are valid with volume 93.68519566365575 mm3.
  Without the extra copy, outside volume is 0 and valid; with it, outside
  volume is 93.68519567017212 mm3 and **invalid**. That invalid result is not
  proof that the relief added material. Direct topology passing does not
  independently certify the copied production artifact.
- **Workaround that failed.** The project test's comment says to keep shared
  topology for containment because reimported coincident faces can produce
  a catastrophically wrong whole-body difference. The actual construction
  copies before cutting, so that rationale no longer proves its artifact.
  The strict gate remains red; the construction was not changed to force it
  green.
- **Triage.** CAD-dependency investigation; no framework intersection policy
  participates in the minimal reproduction. The responsible copying,
  tolerance/topology, cleanup or source characteristic remains unresolved.

The project's original `CAD/Voron_2.4r2_Assembly_STEP.zip` remains unchanged,
SHA256 `36c6c58e096aa89aa05a0ef22f3b49cbceedc950424332772461ab0c779cc1c6`.
All project evidence paths above are relative to that independent repository;
the framework owns these findings, not the project's geometry or tests.

### Main-branch recheck, 5 October 2026

At the pilot's direction, scoped checks used framework main `d22d0a1`,
viewer main `ccc05a6` and project `df9ad29`, with no campaign `PYTHONPATH`
override. Both source packages report 0.8.0; installed metadata still says
0.7.0. Source 580 remains 1/2: the strict outside-volume assertion reports
`93.68519567017215 != 0.0` mm3. All twelve ordered thread-seat measurements
still raise `BrepCommonInconsistency`; all six independent positive witnesses
pass. The 3/3 diagnostic fixture result does not establish complete overlap
volumes. Root travel/connectivity tests pass 10/10, not the full inventory.

The project retains commands, terminal statuses, hashes and full witness
records in `docs/evidence/resumed-main-validation.json`. All 84 frozen
production hashes and the upstream archive hash match. The multi-hour final
gates and snapshot-argument reproductions were not rerun. No geometry,
collision tolerance, framework implementation or triage decision changed.

### A re-run owed under `a-witness-is-interior-in-its-neighbourhood` (7 October 2026)

That framework change (ADR-142, amendment of 2026-10-07) counts a point as
a witness against an empty common only when its six axis neighbours, at
half its smaller distance to the two solids' faces, are classified inside
both solids too; a candidate they contradict is skipped. The twelve ordered
thread-seat refusals above should stand, since each pair's independent
0.01 mm ball at 0.2 mm from both surfaces lies inside both operands, but the
stencil's own witness points and their neighbours' readings were never
measured, and the pairs were not re-run under the change while the project
is paused. Owed when the pilot resumes the project: the thread-seat
measurement (or the scoped recheck of `resumed-main-validation.json`)
against a framework carrying the change, expecting all twelve still to
raise `BrepCommonInconsistency`; a pair that no longer does is a finding
against the change. **Done (9 October 2026):** the six nut and screw
pairs of `simulation/test_thread_seat_contacts.py`, placed as that test
places them and compared through `intersect_shapes` in both orders, from
a read-only script against the project at `a88fac4` with a scratch build
directory (`openspec/changes/archive/2026-10-09-witness-on-a-touching-pair/measurements/voron_thread_seats.py`,
evidence sections 1.4, 5.2 and 3c), raise `BrepCommonInconsistency` in
all twelve orders at the same points under framework `main` before and
after `witness-on-a-touching-pair`; the full project suite was not run.
The pilot explicitly authorized rebasing and locally merging these wart
records into main without pushing; this is evidence filing, not a fix.

# The overlap question is asked of a Boolean that is only needed at zero distance (8 October 2026, pilot, assessing the fix-warts-3 handoff)

Assessed while putting the campaign's deferred "Item 18" decision (whether
ADR-142's false-empty witness runs on every empty common) to the pilot,
who asked whether the common's volume is needed at all, since what a
contract wants is a yes or no on interference.

- **What the catalogue asks.** Counted on 8 October over every project
  repository's Python, worktrees excluded: `assertNotIntersecting` in 193
  files (583 lines), `assertNoSolidInterference` in 145 (349),
  `assertIntersecting` in 51 (74), `assertIntersectVolumeBelow` in 60
  (150), `assertIntersectVolumeAbove` in 39 (73); `assertJoined`'s
  `min_weld_volume` nowhere. About four assertions in five want the
  true/false; the volume is read by the two volume assertions only, and
  the B-rep engine refuses a volume epsilon on purpose. The 150 "volume
  below" lines were not read; how many are genuine press-fit or weld
  questions and how many tolerate a small overlap by hand is open.
- **Where the cost is.** Not the volume, which the common yields for
  free, and not the Boolean, which is 4–9 % slower than at the fold
  commit: the witness search after every empty common, 73.5 % and 78.9 %
  of the clock's and the lock's cold runs (the "exact-kernel corrections
  cost time" entry above). Every pair of the 643 and 730 commons pays a
  Boolean and then a witness, and all but 6 and 5 of them are empty.
- **What the true/false question is.** It splits in two. If the shortest
  distance between the two boundaries is positive, the pair is clear
  provided neither solid encloses the other; the engine already has both
  instruments, `_distance` on `BRepExtrema_DistShapeShape` and the
  containment guard `mutually_outside` (ADR-092, step 3), neither a
  Boolean and neither sharing the Boolean's false-empty failure. That is
  most pairs of any machine. If the distance is zero, the parts touch or
  overlap, and telling those apart is finding a point strictly inside
  both: the witness question itself, for which the Boolean is the
  cheapest answer OCCT has. The difficulty is contact versus overlap, not
  the volume.
- **The inconsistency underneath.** Under the B-rep engine a touching pair
  is judged by whatever the Boolean returns: ADR-029's flush fixtures
  come back non-empty with exactly 0.0 mm³ and foul at the strict
  default, while OpenAstroMount's two concentric 31 mm spheres (the
  2026-10-07 amendment of ADR-142) came back empty and passed. Whether
  contact fouls is today decided by the kernel's mood, case by case.

**Proposal (the pilot's, 8 October 2026): a distance tier in front of the
Boolean.** For a B-rep pair that the face-box tier did not settle, measure
the boundary distance first. A positive distance, with `mutually_outside`
true, is the verdict: empty, volume 0, no Boolean and no witness. Only a
pair at zero distance runs the common, and the witness after an empty
common as ADR-142 says; the volume stays on the record for the two
assertions that read it. This is the campaign note's "cheaper distance
test" choice placed before the Boolean, not only before the witness; it
amends ADR-142's "after an exact common reports no solids" to "after an
exact common at zero distance reports no solids" and leaves ADR-142's
guard, budget and refusals unchanged where it still runs.

What it rests on: OCCT's point classifier, which the containment guard
and the witness both consult, and which reads an inside-out solid as
everything outside it ("An inside-out operand makes ADR-142's witness
meaningless", above: Thor's two reversed parts, kept reversed because
that is the orientation whose Booleans are right). Only the Boolean and
the boundary distance are orientation-independent. An inside-out operand
therefore defeats the tier's containment probe exactly as it defeats the
witness, so the tier's precondition is that finding's smallest fix,
widened from the guard to every classifier verdict: test each operand
once, by signed volume or a classifier probe outside its own box, and
refuse it by name wherever the classifier would be consulted, leaving the
Boolean alone. The campaign's "guard only or everywhere" choice was that
finding asked at the wrong level; it is not a separate decision and
belongs to this cycle (pilot, 8 October 2026). **Done (9 October 2026)**
as its own cycle, `an-inside-out-operand-is-refused-by-name`, since the
precondition stands whether or not the tier is cut.

What it forces: a statement of whether contact fouls under the B-rep
engine. With distance measured, every touching pair becomes visible at
zero distance, and the Boolean's answer for it (non-empty zero-volume, or
empty) stops being the thing that decides. The pilot decides that
semantics; the proposal does not.

What to measure before cutting it, read-only on wall clock 02 and the
combination safe lock against `main`: how many of the empty commons are
at positive boundary distance; what `BRepExtrema_DistShapeShape` costs on
those pairs, since extrema on many-faced STEP solids is not free; and the
cold suite times with the tier in place against the 7 October numbers.
A pair at zero distance whose common is empty and that a project's test
expects clear is the contact-semantics case, and gets counted, not
decided.

**Measured (9 October 2026),** read-only on framework `main` `6cc56a24`,
the combination safe lock at `8f185f6` and wall clock 02 at `ec2a05d` (a
detached worktree of the project, since the project's checkout was
being committed to during the runs), cold with a scratch build directory,
one run at a time, the engine's module functions wrapped from a script
that runs `machinome test --brep` in-process; the script, the per-common
records and the summaries are in
`ongoing/distance-tier-measurement-2026-10-09/`. The host carried another
agent's CAD runs at about two cores throughout, so the absolute times run
above the 7 October ones; the ratios within one run are the evidence.

- *The premise holds.* After the face-box tier (48 of 778 pairs on the
  lock, 495 of 1,138 on the clock), the engine computed 730 and 643
  commons, 725 and 637 of them empty. Of the empties, 702 (97 %) and 522
  (82 %) are at positive boundary distance, nearly all between 0.1 and
  10 mm; 23 and 115 are at exactly zero and a further 78 and 9 under a
  micrometre. No empty common had disjoint whole-solid bounds, so a
  bounds gate after the face-box tier settles nothing. The far empties
  carry 137 s (lock) and 609 s (clock) of Boolean plus witness; the
  touching ones 18 s and 617 s.
- *The engine's distance helper runs single-threaded by accident:*
  `_distance` sets `SetMultiThread(True)` on a `BRepExtrema_DistShapeShape`
  whose two-shape constructor has already performed. Loaded, flagged and
  then performed, the same exact distance on the lock's 730 pairs drops
  from 186 s to 33 s (the tree algorithm changes nothing: 186 s), with no
  disagreement against the single-threaded value on any pair and no pair
  at zero distance reported apart. A defect of its own, one site.
  **Fixed (9 October 2026)** by `distance-asks-the-kernel-threaded`,
  integrated into `main`: the helper loads, flags and then performs, with
  a seam test pinning the order.
- *Exact extrema is a viable certificate on the lock and a loss on the
  clock.* Threaded, the lock pays 33 s of distance to skip 137 s; the
  worst pair, the dial against the cam, 0.53 s against 6.2 s. The clock
  pays 1,590 s to skip 609 s: its wheels and plates have 500 to 700
  faces each, and extrema on two of them costs about 10 s against 5 s
  for the Boolean and the witness (plates against the great wheel, 54
  askings, 613 s of distance to skip 295 s; wheel against wheel, 117
  askings, 805 s to skip 173 s). The cost scales with the face pairs
  whose boxes overlap, which on a gear train is most of them. A distance
  tier built on exact extrema is therefore not the general answer; it
  would need a certificate cheaper than extrema on many-faced solids, or
  a per-pair choice of instrument, neither of which this measurement
  supplies.
- *A touching pair can exhaust the witness.* On the clock the witness
  spends 583 s of its 948 s on the 115 zero-distance empties: the weight
  shell against its screw, 298 s at one asking; the arbor against the
  hour holder, 119 s over 51 askings. Since cycle 18 a candidate that
  reads inside both solids but whose six neighbours contradict it is
  skipped and the search goes on, so a touching pair whose every
  candidate is contradicted walks the whole stencil, 1,872 points at up
  to fourteen classifications each. No distance tier touches this; it
  is ADR-142's own budget, and on the clock it is the larger half.
  **Measured on the pair itself (9 October 2026,** the placed shell and
  screw captured as BREP from the clock worktree at `ec2a05d`; script
  `ongoing/distance-tier-measurement-2026-10-09/stencil*.py`): the
  witness costs 324 s and never reaches a candidate; all of it is 2,547
  zero-tolerance classifications in the stencil's `inside()` loops,
  1,872 of them on the shell. The shell is a valid 32-face solid
  (13 cylinders, 19 planes, tolerance 1e-4) whose classifier answers in
  0.6 ms at its centre and 190–300 ms at every stencil point, uniformly
  across the three step sizes, so the cost is OCCT's ray classifier
  retrying near the contact, not the stencil's fine steps; the screw's
  classifier answers in under 0.1 ms. The point's margin
  (`_resolved_interior`, 32 face distances) costs 10.5 ms, eighteen times
  less than classifying it. Asking the cheaper solid first would cut the
  shell's classifications to 730 (1.5×); any larger saving changes the
  stencil, which ADR-142 chose and the Curta and Voron-2 witnesses
  validate, so it is the pilot's decision and was not made.**
  **Fixed (9 October 2026)** by `witness-on-a-touching-pair` (ADR-142's
  second amendment of that date), leaving the stencil as it was: the
  operand with fewer faces is classified first, and a point inside it is
  put to the other operand's classifiers only when its nearest boundary
  point, found face by face in ascending lower bound (the face's box, and
  the plane or cylinder it lies in), does not show it outside, or on the
  boundary of, the other's solids. On the captured shell and screw the
  witness asks the screw's classifier at the 1,872 stencil points and the
  shell's at none, 0.5 s in either order (289 s and 98 s on the
  unmodified bench the same afternoon). Cold, against the records above,
  every class of empty costs less witness time: on the clock zero
  distance 582.9 s → 421.9 s, under a micrometre 47.2 s → 2.4 s,
  positive 317.8 s → 301.8 s, all commons 948.0 s → 726.1 s; on the lock
  16.9 s → 13.7 s, 23.7 s → 20.3 s, 89.6 s → 89.1 s, no group grown by
  half a second. The three slow groups settle: `shell`/`screw` 297.8 s →
  0.48 s, `beat_screw`/`collet` 43.7 s → 1.38 s, `nut`/`shell` 41.2 s →
  0.22 s. Voron-2's twelve thread-seat refusals and the synthetic
  shared-material ones are made at the same points.
  *Known cost:* `arbor`/`hour_holder` 119.0 s → 266.8 s and
  `cannon_pinion`/`hour_holder` 57.2 s → 134.5 s, about 2.3× each in
  process. Each contact is a gear's flat side, a plane bounded by about
  two hundred edges and the nearest face at most stencil points, so no
  bound can pass over it, and one extrema to it costs 4.1–4.4 ms against
  0.9 ms for the hour holder's healthy classifier; accepted by the
  reviewer as the instrument's cost and recorded in the ADR. Likewise
  OpenAstroMount's bearing seat, whose slower classifier is the insert's,
  the operand with fewer faces, which is now asked at every point: 34.6 s
  → 54.1 s with the housing given first, unchanged with the insert first,
  the empty common returned as before.
  *Three searches were measured on the way.* One extrema against all of a
  solid's shells settled the three slow groups but cost 8.4 ms a reading
  on the 218-face hour holder, nine of its classifications, and grew the
  clock's zero-distance empties to 810.3 s, so the faces' boxes were put
  in front of it; the boxes alone thinned the lock's groups but not the
  hour holder's, which sits on a 45° axis where its two gear sides' boxes
  are slabs holding every stencil point, so each face's plane or cylinder
  was added as a second lower bound, the search kept.
  The Curta Type I's ±0.2 mm positioning-ball/frame refusals were not run
  in that cycle and are owed a re-run under it when the pilot allows the
  project to be run.
- *The population the contact decision is about:* 101 of 725 empties on
  the lock and 124 of 637 on the clock sit at or within a micrometre of
  zero distance with an empty common, and the six non-empty commons of
  the clock all sit at zero distance.

**Filed 8 October 2026 with the proposal, at the pilot's request. Not a
ratified change:** cutting it is a standalone framework cycle amending
ADR-142 under `skills/framework-change/SKILL.md`, after the measurement,
and it replaces the "Item 18" choice in
`ongoing/fix-warts-3.md` rather than adding to it. The "stencil misses a
shallow sphere dent" finding above waits on the same decision.

# A fresh worktree's first full suite trips on a fixture another test writes (9 October 2026, found by the `witness-on-a-touching-pair` full-suite run)

- **`test_missing_source_file.py` expects `tests/stl_project/bracket.stl`
  to exist, and it is gitignored.** `tests/.gitignore` excludes
  `tests/stl_project/*.stl`; those meshes are written by another test
  module during the run, so in a fresh worktree
  `test_a_declaration_given_alone_is_resolved_beside_its_module` fails
  with the file missing when it runs before the module that writes it,
  and passes when rerun alone or on a checkout that already carries the
  files. Seen once, in the bench's first full suite (2 failed, 4766
  passed, the other failure the identity test's, fixed since); the
  primary checkout, which carries the files, does not show it. Smallest
  fix: the module that needs the file writes it in its own `setUpModule`,
  or the fixture generation moves to a place every module reaches first.
  **Fixed (10 October 2026)** by `release-0-8-1`, reproduced first on a
  fresh clone of `31c8507` (1 failed, 4751 passed): the test writes and
  removes its own `declared_alone.stl` beside the module.


# 3DPrintedClocks wall clock 02 (2026-10-10, string edits invalidate unrelated rigid geometry)

**Filed at the pilot's request. Open, untriaged; evidence and assessment,
not a ratified cache design or authorization to implement it.**

**Triage (10 October 2026).** The pilot took up route one: a framework
cycle generalising ADR-071 (`digest-only-what-the-node-names`, ADR-186)
plus the project's own change, moving the cord's geometry off the shared
`Movement` object. The viewer's mesh refetch on a restamped artifact and
the per-process cost of movement construction (the floor itself) are
left open, as already recorded above under "Other work on the same
reload path" and "Assessment". The pilot's first cord edit after the
change lands still rebuilds all 54 rigid parts once, judged under
0.8.1's own rule on the build directory 0.8.1 wrote; only the edits
after it are spared.

**Fixed (10 October 2026).** Measured on `projects/3DPrintedClocks/WTs/
string-cache`, project change at `b980d59`, bench on `PYTHONPATH`,
`measure/build_once.sh`, same load throughout, after this change's own
fix round (I1-I5 below): a cord-tuning edit that re-derived all 54 rigid
parts in 52.4 s under the unmodified framework now re-derives none in
17.4 s, the parts restamped, against a 15.2 s build with nothing to do.
The first edit after switching to the bench is still judged by the
previous rule and rebuilds all 54 (61.1 s); a timestamp-only touch on
the records framework `main` wrote re-recorded 54 as version 4, 24
regenerated and 30 restamped -- the migration carries every `parts.py`
node (30 of 54) and refuses the 24 `clock.py` nodes, which retain the
siblings `Hands` and `Standoffs` through string constants in the
project's own `clocks` library (`clocks/hands.py:1111`,
`clocks/assembly.py:23`), the catch-all working as designed, not a gap
this change closes (see ADR-186's Consequences and this cycle's
`evidence.md`, I9). `PLATE_THICK` edits and the mesh test suite are
unaffected (54 regenerated; 15 passed, 7 failed, the same seven
pendulum-hardware tests as the clean control). The fixpoint itself, on
this project's 42-file closure, cost 70-90 ms per node before this
cycle's own conformance and cost fix round (I1-I5), 1162 ms once and
2 ms per node after. Left open, unchanged by this fix:
the viewer's mesh refetch on a restamped artifact, and the floor itself
(movement construction in a fresh builder process).

- **Finding.** Editing only `STRING_ROUTE.radius_clearance` or
  `STRING_ROUTE.front_clearance` in the project's
  `simulation/wall_clock_02/spec.py` invalidates the source digests of all
  54 existing rigid STL cache entries for this clock. The string settings
  affect its winding, route and placement; the rigid gears, plates,
  bearings and weight have unchanged geometry inputs. The pilot is tuning
  the string manually and needs those rigid artifacts reused between saves.
- **Observed development cost.** The pilot reported a very long rebuild
  and no visible building indication in Studio at
  `http://localhost:9000/projects/3DPrintedClocks/wall_clock_02`, initially
  interpreting the delay as an ignored save. The pilot subsequently
  confirmed that building was happening on the host, outside this agent's
  VM; the project sources and build artifacts were visible here. No missed
  filesystem event, stale completed build, or host process failure was
  established. Studio's progress indication is a separate product concern,
  recorded as context; the requested assessment and this finding concern
  cache precision. No end-to-end reload duration or time breakdown was
  measured.
- **Measured evidence.** Read-only inspection against framework
  `31c8507fd853268ef8aea5af09bd764b77a148e0`, project HEAD
  `2f846a89c06adc3317365b4beeb08346c0328ce1` with the pilot's uncommitted
  string edits, and viewer source
  `ff9ac523971ce2e8eaa7835950a98ac336bfb75c`. In the confirming probe the
  project's `spec.py` SHA-256 was
  `4be797c98ffd3feb4b9bb3e4a1f875f481ba29234ecdd6e66e152962daac0e34`:
  `radius_clearance=1.5`, `front_clearance=-4.0`, `diameter=1.0` and
  `pitch=1.1`. The real import closures of `parts.py` and `clock.py`
  contained 42 and 45 project files respectively, both including
  `spec.py`.

  | Hypothetical change, in mm | Rigid STL entries checked | Changed source digests | Unaffected |
  | --- | ---: | ---: | ---: |
  | `radius_clearance`: 1.5 to 1.6 | 54 | 54 (30 from `parts.py`, 24 from `clock.py`) | 0 |
  | `front_clearance`: -4.0 to -3.9 | 54 | 54 (30 from `parts.py`, 24 from `clock.py`) | 0 |

  **Probe method:** import `simulation.wall_clock_02.clock` and `parts`
  before resolving their sources, enumerate the `.stl` files under
  `_build/wall_clock_02/simulation/wall_clock_02/`, and recover each
  artifact's module and class from its basename. For each class, compare
  `currency.source_digest(source_closure(module_file), project_root,
  source_scope(module_file, klass))` with the same call while
  `unittest.mock.patch` substitutes only `currency._file_digest`'s answer
  for `spec.py`: the SHA-256 of its bytes with the named numeric literal
  increased by 0.1. Delegate every other file to the original digest
  function. Both returned digests must be non-null; check that the source
  bytes did not move during the probe. This tests the actual source-digest
  algorithm without editing project files, constructing nodes, rendering
  geometry, or publishing a build. It proves over-invalidation, not a
  count or duration of CAD calls observed in the host build.
- **Cause.** `_build_uniq_id` in
  [`machinome/node/base.py`](../machinome/node/base.py) hashes the class
  name and resolved parameters, so the rigid parts retain their artifact
  identities. The separate `_up_to_date` / `_content_verified` check
  rejects reuse when the source digest differs. In
  [`currency.source_digest`](../machinome/currency.py), imported files
  without a node scope contribute their whole contents. The scope from
  [`node/sources.py`](../machinome/node/sources.py) excludes unrelated
  node-class bodies in a node's own file, but not imported constants,
  helpers or non-node classes. The string values are read indirectly
  through `self.built.string_route`, not declared as string-node geometry
  parameters; even the string's parameter-based identity does not capture
  these edits. Ignoring source validity and trusting parameter IDs alone
  would therefore be incorrect.
- **Other work on the same reload path.** A source edit starts a fresh
  builder process, losing the project's `movement()` LRU cache and
  repeating movement construction, including gear-ratio searches. Viewer
  source `machinome_viewer/widget/src/tree.ts:378` compares mesh path and
  published `mtime`, so a new source stamp can also cause an unchanged
  rigid mesh to be fetched again. These are code-path findings, not
  separately timed costs. Avoiding CAD regeneration alone would not
  establish that the browser reuses its meshes or that all setup is cheap.
- **Assessment.** Finer tracking is viable and this clock supplies the
  originating requirement. For line 144's `front_clearance`, the actual
  value path is `string_route.front_clearance` to `string_spool_z` to
  the string's start point, placement and path bindings. It need not
  invalidate rigid geometry. A candidate design separates the code and
  resolved inputs that produce a part's geometry from placement and motion
  inputs, retaining rigid artifacts when their actual producers and inputs
  are unchanged. However, every clock part shares a `Movement` whose
  constructor sets both the string configuration and the gear machinery.
  Hashing reachable functions alone would still include that constructor.
  Precision on this project needs value/attribute-aware dependencies or a
  framework-supported boundary exposing complete geometry inputs; the
  unchanged project's automatic treatment remains to be demonstrated by a
  prototype. Arbitrary Python and opaque native state require conservative
  fallback wherever independence cannot be established.
- **Contract and proposed proof.** This behavior follows the current
  conservative [build-pipeline contract](../openspec/specs/build-pipeline/spec.md);
  it is a precision limitation, not evidence that its current source
  validity rule was bypassed. A fix must amend that contract and
  [ADR-071](../docs/adrs/NODE/ADR-071-node-scoped-content-currency.md).
  ADR-071 also explicitly rejects making project file layout serve the
  cache, so moving constants to another file is not the required remedy
  and would not help while the same broad import closure still reaches it.
  The proposed acceptance case is the pilot's exact edit: update the string
  and affected assembly expressions, regenerate none of these 54 rigid
  STL/BREP artifact sets, and retain unchanged rigid meshes in the viewer.
  Companion checks must show that real gear-input or geometry-helper edits
  still rebuild their dependants, a warm unchanged build reuses artifacts,
  and repeated saves cannot publish stale results. Measure host reload
  phases before claiming a speedup. Neither a new public API nor an
  implementation approach is ratified by filing this entry.

# Scratch-project currency test harness (2026-10-10, fewer renders in a combined run than in isolation)

**Open, untriaged. Evidence only; not a defect in the rule under test.**

- **Finding.** While verifying `digest-only-what-the-node-names` red on
  the unmodified tree, running the whole new file
  `tests/test_reach_scoped_currency.py` together in one process showed
  two tests (`SiblingNamedFromAnotherFileTest.test_a_sibling_named_from_another_file_is_followed`
  and `test_a_previous_rule_record_is_not_carried_past_a_sibling_it_left_out`)
  with an EMPTIER `renders()` result than the same tests run in
  isolation, or in a small group with only their own test class. The
  symptom is always "fewer renders than expected," never more: in the
  combined run both tests' `self.renders()` returned `[]` where
  isolation gives `['B']` and `['A']` respectively (the correct, red,
  reasons recorded in this change's `evidence.md`, section 2).
- **Commands.** The failing combination:
  `env -C <bench> PYTHONPATH=<bench> PYTHONDONTWRITEBYTECODE=1 python -m
  pytest -q -p no:cacheprovider tests/test_reach_scoped_currency.py
  tests/test_node_scoped_currency.py::NodeScopedCurrencyTest::test_editing_code_one_node_names_re_derives_that_node_alone
  tests/test_node_scoped_currency.py::NodeScopedCurrencyTest::test_editing_code_every_node_names_re_derives_every_node`,
  reproduced twice (two separate invocations, same host). The isolating
  commands that gave the correct, expected result:
  `pytest tests/test_reach_scoped_currency.py::SiblingNamedFromAnotherFileTest::test_a_sibling_named_from_another_file_is_followed`
  alone, and the same two tests together with
  `tests/test_reach_scoped_currency.py::PreviousRuleMigrationTest` (no
  `GuardsTest`, no other test classes of the file).
- **Ruled out.** Not the rule's own correctness: the SAME assertions,
  run in isolation, report the exact reason design.md's Proof plan
  predicts. Not a `tests/utils.py::edit_source`-style stale-mtime issue:
  each test's fixture uses its own fresh `tempfile.mkdtemp` directory and
  a unique dotted package name (`ScratchProjectTest`'s `PROJECT_NAMES`
  counter), so no two tests' files can share a path, an inode, or a
  `sys.modules` entry. Not exercised further: whether it is `GuardsTest`
  specifically (one of its tests, `test_g14`, calls
  `tests.test_stl_node`'s and `tests.test_step_node`'s `setUpModule()`,
  which write real fixture files under the committed `tests/stl_project/`
  and `tests/step_project/` directories as a side effect -- a GLOBAL
  filesystem write outside any test's own temp directory, and a
  plausible, unconfirmed suspect) or simply many scratch projects
  churning rapidly in one process (`tempfile.mkdtemp`/`shutil.rmtree`
  inode or mtime-resolution coincidence) was not isolated further.
- **Why it matters anyway.** The direction of the anomaly (fewer renders,
  never more) means it never hid a real failure in this change's own
  verification -- a red test stayed red, or went quieter, never falsely
  green -- but a test harness that can silently drop a render in SOME
  combined runs is a correctness risk for any FUTURE change whose red/
  green evidence is gathered the same way. Isolation is the authoritative
  result until this is understood.
- **Not a ratified design or triage of the cause**: filing this entry
  records the observation for whoever investigates the scratch-project
  harness next.

# Findings from the framework cycle `join-freecad` (11 October 2026)

- **`machinome vet` admits the FreeCAD node package whole and does not read
  `freecad_source`.** The vet universe's contract member `machinome` is
  allowed whole, so since the join a project importing
  `machinome.node.freecad` passes the import check, where it failed on
  `outside-universe machinome_freecad` before (Dum-E's DUME-006). The
  universe's `[sources]` names `freecad_source` neither among the checked
  attributes nor among the refused ones, where `jscad_source`, the other
  source an external program reads, is refused; so an escaping or absolute
  FCStd path is not reported, and the FreeCAD runtime, which runs the Python
  a document carries, is not modelled. Measured on a scratch copy of Dum-E
  moved onto the package: `machinome vet` exit 0, `simulation.dume:DumE
  pure`. Not fixed by `join-freecad`, which moves the package and nothing
  else; whether `freecad_source` is checked like `stl_source` or refused like
  `jscad_source` is the pilot's.
- **The leaf-contract reach gate does not read the FreeCAD adapter.**
  `tests/test_leaf_contract_reach.py` reads the four B-rep node modules and
  the stand-ins; `machinome/node/freecad/adapter.py`, whose occurrence leaf is
  a `BrepLeafNode` outside the core, is not in its list. The gate's own
  functions on the adapter (11 October 2026): two reaches, `machinome.currency`
  imported in the leaf's `materialize` for the sidecar paths it backs up, and
  `self._link_children` called on the assembly; and ten imports from modules
  the leaf contract does not declare (`machinome.node.assembly`,
  `machinome.motion.couplings` three names, `machinome.motion.joints`,
  `machinome.motion.ports` two, `machinome.node.operations` two,
  `machinome.currency`). The adapter builds nodes, joints and couplings,
  which no declared contract covers; a contract for a node package that
  compiles an assembly, or the gate's reason for each import, is a later
  cycle's.

# Findings from the framework cycle `manual-extras` (12 October 2026)

- **Chapter 10 photographs through OpenSCAD's viewer in a tutorial that
  says it needs no OpenSCAD.** `docs/tutorial/10-share.rst`, "Photograph",
  shows `machinome snapshot -o counter.png --viewall --autocenter` and
  `machinome snapshot --drive crank=3580 -o carry.png --viewall
  --autocenter`, which take the default viewer, OpenSCAD's; chapter 1
  (`docs/tutorial/01-part.rst`) says "The tutorial stays with CadQuery so
  that nothing here needs OpenSCAD", and the installation page's
  requirements say "The tutorial's machine is one of those, so you can
  follow it without OpenSCAD". With the extras chapters 1 to 9 declare
  installed and the other node packages and the OpenSCAD viewer refused,
  the first line exits 1: "Error: machinome snapshot --viewer openscad needs
  the viewer-openscad extra: the openscad viewer needs
  machinome.viewer.openscad, which is not installed; install it with 'pip
  install "machinome[viewer-openscad]"'; or use --viewer web"
  (`openspec/changes/manual-extras/evidence.md`, task 6.5). The change
  declares chapter 10 as written, `viewer, cadquery, build123d,
  viewer-openscad, web-snapshot`, so its line asks for the OpenSCAD
  executable, and leaves the three sentences as they are. Making the
  chapter photograph through the web viewer alone would settle all three
  and drop `viewer-openscad` and the OpenSCAD executable from its line.
  **Fixed (13 October 2026)** on `main`, a direct correction: chapter 10
  photographs through the web viewer alone, its two commands `--viewer
  web` and its line `viewer, cadquery, build123d, web-snapshot`, the
  OpenSCAD viewer named as the alternative for a reader who has OpenSCAD;
  the tutorial teaches the same photographs and keeps chapter 1's promise.

# Findings from the framework cycle `viewer-command` (12 October 2026)

- **`machinome develop` outlives one SIGINT sent to its process alone.**
  Found by the cycle's evidence (`openspec/changes/archive/2026-10-12-viewer-command/evidence.md`,
  section 12.3) and pre-existing: with the seam's session restored from
  `HEAD` the same happens. One SIGINT delivered to the develop process
  alone leaves it alive after 30 s, because its builder's `multiprocessing`
  child is not signalled and the `atexit` join waits on it; a second SIGINT
  ends it with exit 0. A terminal's Ctrl+C, delivered to the process
  group, ends it in 0.67 s with the serving line printed, so a maker at a
  terminal never sees it; a supervisor that signals the one process does.
  Recorded on 13 October 2026 at the orchestrator's close; the pilot's
  ruling of that day: pre-existing, found on the way, a fix is not part
  of 0.9.0. **Recorded.**

# Finding from the push of `main` (28 October 2026)

- **The workflow could not resolve `astral-sh/setup-uv@v10`.** The run on
  the push of 14 October 2026 (`main` at 38e34ebd) failed at setup in
  every job, in five seconds: the action publishes v10.0.0 to v10.3.2 but
  keeps no floating major tag past v7, so a bare `@v10` names nothing.
  The tag's `build` job needs `test`, so a release tag would have created
  no GitHub release, and the monorepo's workflow had never completed a run
  on GitHub. **Fixed (28 October 2026)** on `main`, a direct correction
  (`pin-setup-uv`): every job names `astral-sh/setup-uv@v10.3.2`, the
  same release in every job, held by `TheContinuousIntegrationTest`. The
  push of this correction is the workflow's first whole run; the
  `ubuntu-latest` image moved to Ubuntu 26 on 19 October 2026, so that run
  is the proof of the rest.

# Finding from the workflow's first whole run (30 October 2026)

- **The `browser-snapshot` job named a test module that no longer exists.**
  The first whole run of the monorepo's workflow, on the push of
  `pin-setup-uv` (`main` at b3b3bf91), failed its `browser-snapshot` job:
  pytest collected nothing at
  `tests/test_browser_renderer.py::BrowserSnapshotEndToEndTest` and exited
  4. The `viewer-seam` cycle (12 October 2026) renamed the module to
  `tests/test_web_viewer_capture.py`, and the step kept the old name; the
  layout test exempted the step from the rule against a spelled pytest
  without holding its target. The tag's `build` job needs `test` alone,
  so a release would still have been made. **Fixed (30 October 2026)** on
  `main`, a direct correction (`browser-snapshot-path`): the step names
  the module the class is in, and `TheContinuousIntegrationTest` holds
  that the step's module is a file of the package and defines the class.
  The test passed here through the real viewer in 4.4 s.

- **The studio's project creation needs a git identity the environment
  may not have.** The same run failed its `test` job at the studio's
  suite, one test of 490: `SessionOpeningTest.test_creation_is_visible_as_a_provisional_project_until_its_directory_exists`,
  `wait_until_settled` returning `None`. Reproduced here with an empty
  `HOME` and no git configuration: `prepare_project` commits the new
  project's scaffold (`preparation.py`, stage `git-commit`) with the
  environment's identity, and git refuses, "Author identity unknown"; the
  registry records the preparation failure and the test, unlike the floor
  and project-open fixtures, gave no identity. **Fixed (30 October 2026)**
  on `main`, a direct correction (`creation-test-identity`): the fixture
  sets `GIT_AUTHOR_*` and `GIT_COMMITTER_*` as its siblings do; the module
  passes with and without an identity in the environment. **For the
  pilot:** a maker whose machine has no git identity cannot create a
  project in the studio; the hub shows git's own message. Whether the
  studio should commit the scaffold under an identity of its own, or
  teach the prerequisite, is a product decision, not taken here.
  Seen on the way, once in five runs of the module here and never on CI:
  `ClaudeBackendAcceptanceTest.test_first_delivery_reports_last_pending_status_on_readiness_timeout`
  failed one whole-module run and passed every run alone; a timing flake,
  **recorded**, not fixed.

# Finding from the workflow's second whole run (31 October 2026)

- **CI installs the OpenSpec CLI from the live npm registry on every run,
  so a publish race elsewhere breaks the `test` job.** The run on the push
  of `creation-test-identity` (`main` at da1ac5de, 30 October 2026) got
  `lint`, `docs` and `browser-snapshot` green and failed `test` before any
  suite ran, at `npm install -g @fission-ai/openspec@1.6.0`: "No matching
  version found for @posthog/core@^1.62.0". The registry's own times:
  `posthog-node` 5.61.0, which the CLI's `posthog-node ^5.20.0` resolves
  to, was published at 10:45:53 UTC requiring `@posthog/core ^1.62.0`;
  `@posthog/core` 1.62.0 at 10:47:30; the step ran at 10:46:41, inside the
  gap. The same install resolved on the morning run and resolves again on
  31 October (a dry run adds 80 packages). The step installs the CLI "as a
  maker installs it" (`join-studio`), so its dependency tree is resolved
  afresh on every run and is held by no lock of the repository. A rerun of
  the failed job is the remedy for this occurrence. **Recorded, for the
  pilot:** whether CI should install the CLI through the root npm
  workspace's lock, or keep the maker's install and accept such races, is
  a `release-tooling` decision, not taken here.

# Findings from the Enigma I first-keypress film (13 November 2026)

Project `enigma-i`, model `simulation.teaching_machine:TeachingMachine`:
2,863 leaves, 2,646 mesh instances, 15.3 million instanced triangles. Met
while verifying its Studio controls and filming it at 1280×720 on a 16-core
machine with no usable GPU. The project's receipts are
`sources/movie-render-cost-v1.json`, `sources/movie-studio-operation-v1.json`
and `sources/movie-first-keypress-recording-v1.json`.

- **`setVisible` draws the scene at every call** (viewer). A cutaway that
  keeps a few groups of a model hides the other hundred by name, and each
  call costs a whole render: minutes, under a software renderer, before the
  first frame of a view and again when it is left. The project orders its
  hide lists heaviest first, and when scouting points the camera away from
  the model before toggling. **Recorded, for the pilot:** whether the handle
  should take several paths in one call, or leave the draw to the next
  `setView` on demand, is a viewer interface decision, not taken here.
- **Under a software WebGL a Studio click on this model takes minutes, and
  none of it is the model.** A CPU profile of one `Press` spent at most 2% of
  629 s in viewer and model code. A whole-scene frame costs 33 s under ANGLE
  on SwiftShader and 11 s under ANGLE on Mesa llvmpipe, and one click is
  followed by several: the request's own draw, the panel rebuild's resize,
  and the frames of the drawn transition. An automated check of the page
  therefore times out long before the bank it wants to read is reachable,
  which earlier sessions read as a failed instruction. The project's checker
  pauses the page clock and advances it one animation frame at a time.
  **Recorded:** nothing was measured on a hardware GPU, and no change is
  proposed.
- **The web capture launches the same software renderer.** `capture.py`
  passes `--use-angle=swiftshader`, as Videomaker did by default; on this
  model llvmpipe (`--use-gl=angle --use-angle=gl-egl`) is three times faster
  and is what the film was drawn with, through an opt-in variable added to
  Videomaker. **Recorded, for the pilot:** whether `machinome snapshot` and
  the hub's previews should prefer llvmpipe where Mesa provides it.

## The development page is told of a build before it is published (22 November 2026, framework)

Found while proposing `declare-a-models-app` for the Enigma I's own app
(`projects/enigma-i`), and observed on the bench `machinome/WTs/model-apps`
at `50bdffdf`: `openspec/changes/archive/2026-11-22-declare-a-models-app/evidence/develop-reload-observation.md`
and its probe `develop-reload-probe.py` (to be read under
`openspec/changes/archive/` once the change is archived).

- **The open page showed every edit one edit late.** The page learns of a
  build only through `reload` on its socket (`reloader.ts` `onmessage` →
  `checkBuild`: `/_build_error`, then `manifestChanged()`). The session
  sends it when a socket opens and when `session.reload()` is called, which
  `manager/develop.py` did only at the top of its loop, after a builder
  process exited and before the next one started (lines 158-170 at the
  base); a watching builder exits when a source changes
  (`core/builder.py` 514-518, 636-641). So `reload` reached the page about
  0.1 s after an edit, the page read the document still on disk, and the
  new one was published about a second later with nothing telling the
  page: radius 3 appeared at the second edit, height 20 never.
- **What `declare-a-models-app` fixed** (design Decision 5b): when it serves
  through a session, `develop` watches the build directory
  (`watch_publication`) and calls `session.reload()` once each time
  `viewer.json` is replaced there, after the files the document names are
  in place; the respawn `reload` is kept. A published document, a Python
  edit's and an app's alike, now reaches the open page when it is
  published (the change's X2: about 1.1 s from a Python edit, 0.4-0.5 s from
  an app edit, on the bench).
- **What remains.** A build error is still announced before it is written:
  `errors.json` is not watched, so the page that receives the respawn
  `reload` reads `/_build_error` before the failing builder writes it, and
  shows the error only at a following `reload` (by reading the code; not
  observed). Untriaged.

## Findings from the SO-ARM101 project's own app (27 November 2026)

Found giving `projects/Robotic-Arms/SO-ARM100` a second model, the SO-101
leader and follower pair (`simulation/so101/`, project change
`simulate-so-arm101`), which is a posed model with an app. Both were worked
round in the project; neither is triaged.

- **A posed model's app has no hook of its own.** `useMachine()` and
  `usePlay()` read a clocked machine and refuse a posed model by name, as
  the manual says, and `useViewer()` is the stated way to drive one. An app
  for a posed model therefore writes the subscription itself: this one
  listens on `onDriverChange`, which reports one driver at a time; so that
  a pose moving six inputs costs one render and not six, it gathers the
  notifications into one read per animation frame, reads the six values
  back with `driver(id)`, and plays poses with `trigger(name)`. How many
  notifications a played pose sends was not counted. **Consequence, worked round:** about sixty
  lines in `simulation/so101/app/inputs.ts` that the Enigma's and the
  Curta's apps get from the helper. **Recorded, not proposed:** one posed
  project has needed it so far.
- **The published instruction table is keyed in name order.** The model
  declares `Rest`, `Ready`, `Reach`, `Pick`, `Lift`, `Show`, the order the
  poses demonstrate the pair in; `viewer.json` and `instructions()` give
  `Lift`, `Pick`, `Reach`, `Ready`, `Rest`, `Show`, and so does the
  `drivers` table for the six inputs. **Consequence, worked round:** the
  app states the order a second time (`simulation/so101/app/Poses.tsx`),
  and its "Play all" depends on that copy. Whether the order a model
  declares its instructions in is something a document should carry is
  untriaged.

## Findings from the Faze4 project (27 and 28 November 2026)

Found giving `projects/Robotic-Arms/Faze4-Robotic-arm` its simulation layer
(project change `simulate-the-faze4`): 1 055 leaves, of which 197 printed
parts imported from STL, 41 flexible conductors, six drivers, seven layers
and an app. Every one was worked round in the project; none is triaged. The
project's own account, with the record each came from, is the section
"About the framework and molejo" of that change's `design.md`. The findings
about the browser viewer are in the viewer's own log
(`packages/machinome-viewer/workflow/warts.md`). The first three were
reproduced on framework main (`a0a26b96`) in a scratch project of one box;
the others are as the project's builders recorded them.

- **A numpy float given to `translate()` builds, and breaks `node.mesh`.**
  `self.a.translate([np.float64(1.0), 0.0, 0.0])` in an assembly's
  `render()` builds and snapshots; a test that reads `self.node.a.mesh`
  raises `TypeError: np.float64(1.0) is not a number` from
  `node/base.py` `as_number`. **Consequence, worked round:** every number
  that reaches a placement in the project is wrapped in `float()`; the
  project's seats come from numpy measurements, so that is most of them.
- **`machinome test` finds no test, says "Ran 0 tests" and exits 0.** Two
  ways, both met: the test case's `node` class is defined in the test file
  rather than in the node file named on the command line; and the test file
  is not named `test_<node file>.py`. Reproduced: a failing assertion in
  either is never run, the summary line reads `Ran 0 tests in 0.00 seconds:
  0 passed, 0 failed`, and the exit code is 0. **Consequence, worked round:** the
  project defines every bench assembly in a node file and names every test
  file after it; the rule was written into every builder's brief after the
  first one met it. Whether zero tests found for
  a node file that has a `test_` file beside it should be an error is
  untriaged.
- **An assembly with a port and no child cannot be built, and the error
  does not say why.** A class holding only `turn = Revolute(...)` fails
  with `The model ... could not be assembled: <class ...>.render() should
  return a list, not <class 'NoneType'>`. A `render()` returning `[]`
  builds. The same sentence is what a class made with `type()` gets, whose
  children, constructed outside a class body, are not declarations. The
  project met both while its drives were stubs.
- **An STL holding several shells cannot be imported whole.** Two of the
  arm's prints (`Joint 2 top case`, `Wrist case`) are several shells in one
  file, one of them not closed. The leaf wants one body selected; the
  project returns the file itself from `adjust()` in a class of its own
  (`parts.WholeFilePrint`). A shell that is not closed then makes every
  shared-volume question about that part refused (`Not all meshes are
  volumes`, `NotManifold`), which the log already holds from another
  project; here it meant the wrist's gearbox fit was proved on the measured
  pocket and not on the part.
- **A posed `StlNode`'s `.mesh` does not keep the file's vertex order.** As
  a builder reported it when measuring seats: the vertices of `node.mesh`
  are not in the order of `trimesh.load(stl_source)`, so a measurement taken
  by vertex index on the file cannot be carried to the posed part by index.
  Not reproduced here, and not in the project's records beyond that report.
- **The mesh engine reports about 1.7e-11 mm3 between faces that are
  flush.** Two boxes sharing a face are not zero. The project's contracts
  seat every part 0.05 mm off its neighbour so that touching and passing
  through are told apart by the model and not by a volume threshold.
- **A `Length` parameter and a plain number, again.** `cover_base - 5.8` in
  a declaration raises `DimensionError: ... 5.8 is dimensionless`; the
  Pascaline's entry above is the same refusal. The child takes the parameter
  and computes in `render()`.
- **A package's `__init__.py` is not followed by the build's source
  tracking.** As the skeleton's builder recorded it, in those words and no
  more. Not reproduced here.
- **`machinome vet` calls the model impure because its archives are unpacked
  at import.** The upstream ships its prints in a zip; the project unpacks
  it into an ignored directory the first time a part is imported. Recorded
  as the project's own choice meeting the rule, not as a fault of the rule.
- **There is no public way to read where a flexible part runs, or where a
  node stands, without building its mesh.** The wiring's contracts check
  every conductor's centre line against bores and stations at several
  poses; they call molejo's private `_sample_path` and the framework's
  private `_compose_world_matrix`.
- **`machinome snapshot` cannot picture one layer.** The model declares
  seven layers; a builder who wanted a picture of the drive train alone
  wrote a scratch bench holding those parts. The viewer shows a layer; the
  command line does not.
- **`machinome export -o <dir>` into a directory that holds an earlier
  export leaves the earlier `app-*.js` and `app-*.css` beside the new
  ones.** `machinome build` removes them.
- **No public call answers how much volume two parts share.** The test
  assertions compare it with a bound (`assertIntersectVolumeAbove`,
  `assertIntersectVolumeBelow`) and `assertNotIntersecting` prints it in its
  message. The arm's contract is an inventory of 1 167 overlapping pairs, each
  with its measured volume; the tool that measured them reads
  `machinome.test._intersection_stats`, a private name.
- **The two engines disagree on round parts drawn line on line.** Twelve
  pairs (a nut's bore on its screw's shank, a motor's tapped hole on its
  screw) share 2.6e-3 to 8.7e-2 mm3 on the mesh engine and nothing on the
  B-rep engine, so an inventory measured on one fails on the other; the
  project names the twelve and holds them to flush on the B-rep engine,
  reading `comparison_policy().engine`. The `--brep` summary line does not
  name its engine, where the `--mesh` one does.
- **A pair with a multi-shell part cannot be asked on the mesh engine.** The
  refusal above is a `ValueError` at the comparison, so 53 pairs with the
  wrist case are recorded as unmeasured rather than as clear or overlapping.
- **A root's second test file is run with pytest.** `machinome test
  simulation/faze4.py` reads `test_faze4.py` only; the 18-minute scenario
  lives in `test_scenario.py` so that the short contracts stay short, and
  is run as `SOLID_TEST_ENGINE=mesh python -m pytest simulation/test_scenario.py`.
  Nothing says a file was passed over.
- **The Studio's `machinome-api` skill is behind the framework**, as the
  SO-ARM101 entry's project also found: names are imported from
  `machinome.node.assembly`, `machinome.motion.joints` and so on, not from
  the roots the skill shows; the flags are `--mesh` and `--brep`; `App` and
  `Layer` are absent. Every builder was told so in its brief.

About molejo, which is its own library and whose log this is not, recorded
here so that they are not lost: a spec has no arithmetic and no frame for
one piece of a path, so a twist about a chosen axis inside a longer path is
a spline through sampled points; `path_samples` is spent on every element,
so a straight run costs as much as a spline span; and `Wrap` circulates a
belt's teeth clockwise about the belt's `+z` for positive `travel`, which
the project had assumed the other way (one belt ran against its pulleys
until a contract compared the teeth with the pulley's turn).

## Findings from the reBot Arm B601-RS project (9 December 2026)

Found giving `projects/Robotic-Arms/reBot-DevArm` its simulation layer
(project change `simulate-the-rebot-b601-rs`): 370 leaves, every one a solid
of one 38 MB assembly STEP read through `StepNode`, seven drivers, eight
layers and an app. Framework main `a0a26b96`. Every one was worked round in
the project; none is triaged. The project's own account is the section
"Findings for the framework" of that change's `design.md`.

- **The B-rep engine refuses, or takes minutes over, a pair that holds a
  bought solid of several shells.** The assembly's RobStride actuators are
  valid solids of 21, 5 and 11 shells (`9-M-RS06` housing and rotor,
  `9-M-RS00`). Six pairs whose boxes meet are refused with
  `BrepCommonInconsistency: B-rep common of hm4x16-10 and rotor was empty
  despite a point strictly inside both native solids`: three plug bodies
  each against an RS00, one M4 screw against an RS06 rotor, and two M3
  screws against a machined plate (`2-SPACE-UP-2`), a pair in which neither
  part has more than one shell. Where the engine does answer for an RS00 it
  took 23, 38, 41 and 167 s for single pairs, the last answering 0.0 for a
  plate lying flush on the actuator's face. **Consequence, worked round:**
  the project lists the six as unmeasured and holds the contract to exactly
  that list; and in motion, where every sample would ask those pairs again
  at a new placement, it asks pairs that hold an actuator whether their
  meshes cross by more than twice the tessellation's deflection
  (`simulation/b601_rs/tools/crossing.py`), which is not an instrument for
  fits.
- **The meshes the STEP leaf writes for those solids are not closed**, at
  the default linear deflection and `angular_deflection = 0.5`: the published
  pieces say `watertight: false`, and on the mesh engine
  `assertNoDisconnectedSolids` fails with `base.motor_1.housing should be
  one connected body, but its STL contains 57 connected bodies`, where the
  B-rep engine counts one solid. With the refusals the log already holds for
  a part that is not one closed shell, the mesh engine decided 29 of the 32
  contracts the arm had when it was run, in 22 s, and none of its three fit
  contracts: there is no fast loop for them.
- **No public call returns where a part stands.** A contract that asks
  whether a link turned about its motor's axis needs the part's placement in
  the world; the project fits the rigid motion between a part's artifact and
  `node.mesh`, vertex for vertex (`tools/measure.py`, `world_matrix`). For
  an assembly, which has no mesh, it reads one of its leaves.
- **No public call returns the volume two parts share**, as the Faze4 entry
  also says: the inventory is measured through
  `machinome.test._intersection_stats`.
- **The document lists a model's layers in the order the tree first meets
  them**, here `printed, covers_off, machined, motors, bearings, connectors,
  fasteners, gripper_drive`. The model has no way to state the order a maker
  should read them in; the project keeps the order in its own tuple and its
  app sorts by it.
- **`machinome test` runs every contract of a file and cannot run one.**
  With the fit contracts on the B-rep engine a run of this file is two and a
  half minutes with every verdict already stored, so each planted fault of a
  mutation check costs a whole run, and more when the fault moves parts.
- **A file an app imports that is derived from the model has no place in the
  build.** The app's kinematic chain and parts list come from the model's
  tables. Nothing derived is kept in Git, so the file must exist before
  `machinome build` bundles the app; the project writes it as a side effect
  of importing the root module (`tools/app_model.py`, `ensure`).
- **`python -m machinome` does not run** (`No module named
  machinome.__main__`); a project tool that needs `machinome export` looks
  for the command beside the interpreter.

## Findings from the composter project (13 and 14 December 2026)

Found building `projects/composter` directly from its specification: a
rotating drum of folded and flat sheet (136 parts, 26 of them
`Build123dBentSheetNode`) on a stand of bent and straight round tube (53
parts, 11 of them `Build123dBentTubeNode`), 51 tests. It is the
project the bent tube node was made for. The drum was built on framework
main as of `47977b74`; the stand on the bench `bend-a-tube`, whose change
was not integrated when this was written. Both run on a local environment
of build123d 0.14 on OCP 8.0, which the bent sheet needs and Machinome
does not declare. Every finding was worked round in the project; none is
triaged. The project's own account, with the code written and the
messages verbatim, is its `docs/framework-findings.md`, entries 1 to 16.

### Sheet parts

- **A declarative sheet part cannot take `thickness=` at its
  declaration.** `Skin(thickness=shell_gauge, **forward)` in an assembly's
  class body is refused at class definition (`TypeError: Skin2 has no
  parameter 'thickness'; it declares: s`), and a declared parameter named
  `thickness` is refused as shadowing the sheet's. The constructor form the
  contract offers is so open only to a class that declares nothing. The
  project writes `thickness = property(lambda self: self.shell_gauge)` on
  every sheet part whose stock is a parameter, which the node accepts and
  no page says is supported.
- **Where a bent sheet's flat lies is not stated.** The flat's outline
  starts at x = 0 whatever the folded part's own origin, so the holes of a
  rail authored about X = 0 read 60.0 to 1065.718 in its flat where the
  skin it bolts to reads −502.859 to 502.859 in its cut file. The pages
  say "flat seen from above" and no more; a test of mating hole patterns
  across a folded and a flat part reads each file from its own end.
- **The how-to does not say that a folded part's base sketch ends at the
  inside sharp**, whatever `length_from` says of the flanges: a first part
  dimensioned to its outside comes out one gauge too large. Measured on a
  90 degree flange of 2 mm sheet; once known, the flats match the blank
  formula `2(w − r tan(φ/2)) + φ(r + K f)` to 1e-4 mm.
- **In use the bent sheet node did what its page says**: gauge, radius and
  K-factor from declared parameters inside `render()`, holes on a second
  leg cut by a sketch on a plane through the inside sharp and arriving in
  the flat as circles, the folded solids in exact-kernel contracts with
  everything else. The one refusal met was build123d's own and told what
  to write.

### Tube parts (the bench `bend-a-tube`)

- **The node built everything the stand asked at the first attempt**: the
  hoop from declared parameters with its feet cut and legs bored in
  `adjust()`, and five kinds of straight tube, at three sizes of machine.
  Its bend files are the ones the project's formulas give.
- **The bend file carries nothing `adjust()` makes.** The hoop's two end
  cuts, 22.5 degrees off square, and its two cross bores are in the solid
  only: no file says the angle of a cut or where a bore is along the tube.
  A flat part's cut file carries its holes; a fabricator of the hoop
  measures them off the STL.
- **The cut length includes the stock drawn past a cut, and the file does
  not say how much.** The hoop's file says 2452.8 where the drawing's blank
  is 2441.20, the difference being `2 r_t tan β`, drawn so that the saw
  leaves a flat foot. The manual says so; the file does not.
- **A tube offers no point of its centreline.** The sleeves, foot plates,
  web and brace tabs welded to the hoop stand where its centreline is (its
  ends, its tangent points, a station at a distance along it); the project
  computes each again from the formulas that drew the centreline, so a
  weld position and the bend file agree by construction and never by
  query. Frames on the centreline would say it once.
- **Solid bar has no node.** The two tie rods are round bar cut to length,
  the same need as a straight tube; a `RoundTube` whose wall is its radius
  is rightly refused, and the rods are plain parts with no manufacturing
  file.
- **A plate fused onto the tube in `adjust()` builds, and has no cut
  file.** Nothing says so. The project keeps each welded part its own node
  and each end frame an assembly; there is no weldment that is one part to
  the machine and several to the fabricator.
- **A tube whose runs cross is not refused**: build123d sweeps it into one
  valid solid on both kernels (measured in the change's review). The
  project's own clearance contracts are what would catch it.

### Models and tests

- **A posed model cannot hold "the drum turns only with the doors
  closed".** A `Bound` on the spin that reads the door hinges is judged
  against the requested rotation, so `set_state(rotation=30,
  right_lid=110)` is accepted: there is no "held where it is while". The
  same bound reading the parking pin does hold the drum at its station,
  with a clear `JointRangeError`. The door rule is tested as a clearance.
- **Subtracting a plain number from a declared length raises at class
  definition** (`DimensionError: cannot compute <L> - 60.0`), further
  evidence for item 8 of "Expression math and mechanisms" above; the
  project wrote a Python property.
- **The test runner's attribute named after the test class can collide
  with the test's own.** A `DrumTest` with a `drum` property stops the run
  with `AttributeError: property 'drum' of 'DrumTest' object has no
  setter`, which names neither the rule nor the remedy.
- **Nothing draws a section of a model.** The specification asks for a
  cross-section through a corner; `machinome snapshot` cannot cut, and the
  project slices each part's world mesh with manifold3d in its own tool.

## Findings from the Pobeda car's glazing (19 December 2026)

Found from the workspace conversation of that day, in which the pilot asked
to see the interior of `pobeda-car-1955` (catalogue repository
`engines-reconstruction`) through its glass. The first is taken up by the
pilot as the plan `ongoing/materials.md`; the second is not triaged.

- **A part cannot be seen through, and every part is drawn as the same
  plastic.** The car's panes are solids in one colour and its own record
  says "Glazing uses opaque, tinted solids"; the interior is seen only by
  hiding the Glazing layer. A node's `color` is six digits, the document
  carries no opacity and no finish, and the browser viewer draws every
  part at metallic 0.1 and roughness 0.6 with nothing to reflect, so the
  car's paint, brightwork, rubber and glass differ only in hue. The same
  gap is behind the Enigma I's fading wires
  (`workflow/ongoing/enigma-route-highlighting.md` in the workspace
  repository). Direction and measurements: `ongoing/materials.md`.
- **A colour that is not six digits is accepted and drawn wrong, with no
  message.** A leaf declaring `color = '#5c7b8940'` exports: the document
  carries the string as written, and the browser viewer, whose check
  admits any plain string, draws the part opaque and grey. Only the
  OpenSCAD route refuses it (`Invalid self.color at <Pane>. It should be
  in the format #RRGGBB`, raised in `node/base.py` when the part is
  coloured for that route), and `color_when` refuses it by its own check.
  Any mistyped colour gets the same treatment. Seen on a scratch model of
  one pane before a block, not on a project. The materials plan deprecates
  the string form; the acceptance stands until then.

## Findings from the clock-with-inputs spike (19 December 2026)

Found by a spike the pilot ordered for the one-simulation-model plan
(workspace repository, `workflow/ongoing/unified-simulation-model.md`; the
spike's report, scripts and raw outputs are beside it in
`unified-simulation-model-probes/clock_with_inputs/`; its code is on the
bench branch `clock-with-inputs-spike`, not merged). Both are in the
event-driven kind as it stands. Neither is triaged.

- **An event-driven request loses an event whose crossing lies a few ulps
  past the request's start.** On main `14c414e1`, a machine with a
  relation `at = floor(crank / 36)`: `move('crank',
  to=251.99999999999997)` then `move('crank', to=254.99999999999997)`
  leaves the counted teeth at 6 and reports no event in the second
  request, where 251 then 255 gives 7 and so does one request from 0
  (`lost_event.py` in the spike's folder). As read: a relation's
  `next_event` in `simulation/clocked.py` reads the branch the path came
  from at the midpoint between the start and the crossing, and that
  midpoint rounds onto the far side. The browser viewer's runtime reads
  the same midpoint (`widget/src/clocked/events.ts`) and loses the same
  event on the same two requests, run in node on the machine's published
  document. A page that moves an input one small request a frame, as the
  Curta's does with its crank, can stand on such a value. Reading the
  branch at the path's own start instead finds the event in both runtimes
  (the spike's opt-in switch, off by default); the three project machines
  the spike ran (the Curta, the Pobeda car, the Enigma's `Operation`) gave
  the same events with it on and off.
- **The next event of a request is chosen by solved fraction and not by
  landing.** `Sim._next_event` takes the relation with the smallest
  fraction and fires every relation whose landing equals that one's; the
  viewer's `machine.ts` does the same. Where two relations' landings come
  out in the opposite order to their fractions, the later one fires first
  and the other's surface is left behind. Seen only on the spike's own
  request, in which the clock and inputs move together: a test machine
  lost 3 of 30 firings with this and the finding above uncorrected, one of
  them (a relation on time, at t = 2/3) by this, and none with the order
  taken from the landing and the branch read at the start. Not reproduced
  on a request that moves one input.

## Found building the one simulation model (21 December 2026)

Met on the bench `unified-model` while the first correction of the
clock-with-inputs spike was built (change `unify-the-simulation-model`,
`evidence.md`, 1.4). In the engine as it stood before the change, and
left as it is. Not triaged.

- **A level standing exactly on a surface loses that step when the far
  side lies beyond the next representable value.** The corpus's `Ceiling`
  (`tests/clocked_project/calculator.py`, `at = ceil(crank / 360)`) stands
  at `crank = 0`, on a surface. `ceil` steps from 0 to 1 at the first
  float whose quotient by 360 is above zero, `8.94e-322`, hundreds of
  representable values past the start, the division underflowing before
  it. `Committing.next_event` in `simulation/clocked.py` asks for the far
  side of a surface the path starts on at the next representable value
  only, reads the same branch there, and takes the surface as not this
  request's; the step from 0 to 1 is never an event, on one long request
  or on two short ones, and the committed corpus records it so. Asking
  the far-side walk instead would find it, change the corpus's bytes and
  the viewer's replay with them, and is a change of behaviour nobody has
  asked for. The correction built with the one model (the branch before
  the first crossing read at the path's start) was kept away from this
  case for that reason: applied behind a surface the path starts on, it
  made `move('crank', by=500)` report two events where `by=1` then
  `by=499` reported one.

## Findings from the corpora, met by the `when` cycle (20 December 2026)

Found while the materials campaign's second cycle (`choose-by-a-condition`,
bench `WTs/materials`) added its cases to the three committed corpora; the
measurements are in that change's `evidence.md` and `evidence/`. All three
predate the cycle. None is triaged.

- **The parity fixture was not the generator's output.** The viewer's
  `widget/src/parity-fixture.json` as committed at `14c414e1` held 4
  `bindings` entries; `tools/generate_parity_fixture.py` on the same
  source writes 145 and names them in the text of 249 of the 451 cases
  (its `build` compiles every corpus's roots into one fixture-wide table).
  No expected value differs. Nothing compares the committed fixture with a
  fresh generation, so a fixture can stay behind its generator unseen. The
  cycle takes the generator's own output, drift included; four viewer
  tests that pick cases by a `^` or a `-` in their text then find none,
  and the cycle's viewer companion is to make them read through
  `bindings`. Not done when this was written.
- **The mechanistic corpus cannot be regenerated whole.** Its 28 scenarios
  keep the documents they were published with, versions 5 to 10, which
  `tests/source_timing_compatibility.py` reads as historical controls;
  `tools/generate_running_corpus.py` now writes every one as version 11
  with a new program identity, and the ticks of `ShiftedCarry` and
  `RangedBlock` differ from the committed ones in the last bits. A new
  scenario is therefore appended to the committed file by hand from the
  generator's output (the cycle's `evidence/append_new_scenarios.py`); the
  generator has no way to say so itself.
- **The viewer's copy of the event-driven corpus lacks `EndpointRelease`.**
  `tests/clocked-corpus.json` has carried that machine since `c8e5e124`;
  the viewer's copy, `widget/src/clocked-corpus.json`, has 30 machines to
  the framework's 31, and its test pins the 30 and the file's bytes. The
  viewer therefore does not replay that machine.
- **The printing presses' root manifest loads its models but not their
  tests.** `scripts/load-projects` (the workspace's) on
  `printing-presses-reconstruction`: each of the six models loads from the
  repository's root manifest, and importing its companion test modules
  then fails with `TypeError: expected str, bytes or os.PathLike object,
  not NoneType` in `core/loader.py` `_within`, reached from
  `import_module_from_path`. The same six load with their tests from each
  press's own manifest. Seen on the bench after the cycle and, run again
  for this note, identically against main `ecfa9c59`; `loader.py` was last
  changed on 10 October 2026.

## A browser test of the layers fixture fails on main, met by the one-layer export cycle (20 December 2026)

Found while the change `export-one-layer` (bench `WTs/export-one-layer`) ran
the neighbouring suites; it predates the change and is not triaged.

- **`tests/test_layers.py` X1 fails on main.**
  `PageTest.test_x1_the_exported_page_shows_one_layer_through_its_own_app`
  times out waiting for `.layers-app .layers-app-button`: 1 failed, 30
  passed on the primary checkout at `9b116991` with the workspace venv. The
  fixture's app, `tests/layers_project/app/index.tsx`, reads `layers` from
  `useMachine()`, which answers only the bank and the drawing flag since the
  app's layer hook became `useLayers()` (the viewer's change
  `give-an-app-hooks-for-any-model`, 13 December 2026). The fixture was not
  ported with the five project apps, so the framework's one end-to-end proof
  that an exported page shows a layer through its app has been red since.

## Found planning the Enigma's move to the one model (22 December 2026)

From the project change `move-the-enigma-to-the-one-model` (the Enigma's
worktree `unified-model`, design section 10); the first is measured on
this branch at `7b4161af`, not triaged.

- **A step sent over a step still on its way leaves a whole-number input
  at a fraction.** On an input declared `dtype=int`,
  `sim.signal('n', by=1, duration=.4)`, a run of 0.2 s, then the same
  signal again and a run of a second: the first is answered `cancelled`
  with 0.5 admitted, the second `completed` with 1.0, and the input stands
  at 1.5. With `by=-1` for the second it stands at -0.5; with `to=2` at 2.
  Ruling 19 says "where the signal ends the input stands at a whole
  number". A `by=` counts from where the input stands when it is sent,
  which for a whole-number input replaced in mid-travel is a fraction.
  The Enigma's thumbwheels (`by=1` over 0.4 s) meet it when clicked twice;
  its plan has the app send `to=` the next whole number. What a `by=`
  means over a signal on its way, for a whole-number input, is the
  pilot's to say.


## Found moving the Curta's views to the one Curta (22 December 2026)

From the project change `make-the-three-curtas-one` (the Curta's worktree
`unified-model`, its evidence under "Group 8"); both reproduced on this
branch at `592bf1b5`, not triaged. The second does not come from the one
model: `motion/mates.py` is unchanged on this branch. The first was not
tried on main.

- **A child whose joint is limited by another's cannot be left out with
  `omit()`.** The Curta's two inspection views hid the shell with
  `self.enclosure.omit()` in `render()`. On the one Curta `Sim(view)` is
  refused: `JointRangeError: decimal_marker_2 (MountedMarker2): joint
  'turn' is declared at the site that holds this node, so the coordinates
  its bound reads are resolved against the DECLARING PARENT -- and this
  node is not linked under one yet` (`motion/joints.py`, `declarer_of`).
  The shell holds the decimal markers, each turned by an input and limited
  by its neighbour; the machine still walks the joints of a child that is
  no longer linked. Leaving out the carriage's body meets the same from
  the other side: the carriage's lift is limited by the clearing pin the
  body holds, and the bound's read is no longer in the bank
  (`simulation/solving.py`, the bound's qualified reads). The views now
  leave out each part around the markers and the pin by name, twenty
  lines for one, and the five lower markers and the pin stay in the
  picture. The posed root never met it: nothing there was limited.
- **A subclass that declares a mounted child anew is told to restate the
  mate, and restating it is refused with the same words.**
  `class Carriage2(CurtaCarriage): registers = Registers2()` is refused:
  "the mate carriage_mount inherited from CurtaCarriage names 'registers',
  and Carriage2 declares 'registers' anew ... restate the mate in
  Carriage2". With `carriage_mount = registers.spindle.on(
  CurtaCarriage.carriage_seat, registers.turn)` added under the same name
  the refusal is word for word the same. `motion/mates.py` gathers every
  base's own mates into the inherited ones without leaving out a name the
  subclass states again, and checks each of them against the subclass's
  children. The Curta's view is written beside `CurtaCarriage`, not from
  it, restating its four lines.

## Found porting the mechanistic Curta's tests to the one Curta (22 December 2026)

From the project change `make-the-three-curtas-one` (the Curta's worktree
`unified-model`, its evidence under "Group 9, tasks 9.1 and 9.2", with the
builder's probes in `_build-scratch/group9/`); the symptoms of both were
seen again by the reviewing session on this branch at `5dedfe1e`. Both are
in `Bounded.clip` of `simulation/executor.py`; neither is triaged.

- **A landing one unit in the last place short of the target is taken for
  no stop, and the run is then refused.** The Curta's reversing lever has a
  high bound that a law computes as 3.9074999999999998 where the model
  means 3.9075. `sim.signal('reverser_height', to=3.9075)` from -4.9425
  and `sim.run(1)` raise `JointRangeError`: "declares a high bound of
  3.9074999999999998 mm, and the run sim.run(1) ends with it at 3.9075".
  The clip finds the landing at the bound, `(landing - start) / delta`
  rounds to 1.0, `fraction >= 1.0` answers "stops nothing", and the input
  goes on to the target the pose's judgement then refuses. A path the
  clip itself measured ends as an error and not as a stop. The Curta's
  law is being restated so that its bound is exact; the clip still
  compares a rounded fraction where the landing and the target are both in
  hand.
- **A bound that is flat at its limit and then rises stops the path at the
  start of the flat stretch.** The Curta's clearing ring, seated in its
  notch, has 0.00158 degrees of play backward before the clearing pin
  meets the frame; the carriage's low bound is at its limit all along
  that play and rises from there. A signal of -0.0015 degrees completes;
  one of -0.0016 or more is answered `blocked` with nothing admitted,
  where the mechanistic engine admitted 0.001582. At the end of the flat
  piece the level reads 1.3e-15 above its limit, `_crossed` divides
  `(threshold - below)` by that residue and puts the crossing at the
  piece's start, and `clip` answers a crossing at the start of the path
  with no travel, without the walk that lands every other crossing.
  Forward from the same rest the flat stretch is 1.4372 degrees long and
  is found. The Curta's test of it
  (`test_interlocks...test_each_ring_rest_blocks_both_directions_without_auto_lift`,
  three backward cases) stays red.

## Found moving the Enigma to the one model (23 December 2026)

From the project change `move-the-enigma-to-the-one-model` (the Enigma's
worktree `unified-model`, its evidence under "Task 1.1" and "Review of
groups 1 and 2"), with this branch at `a7babffd`. Taken to task 3.20 of
`unify-the-simulation-model`.

- **The first signal of no duration costs the Enigma two minutes.**
  Before it takes or refuses a signal with `duration=0` the simulation
  asks, once, which inputs every part's position reads
  (`_position_reads` in `simulation/executor.py`, kept by `_placed`): a
  signal of no duration on such an input is refused, since nothing moves
  in zero time. It calls `free_names` once for every expression the
  tree publishes, and each call walks that expression's whole graph
  again from its root. The Enigma's 3,269 parts publish 38,332
  expressions over one shared graph: 209,696,624 nodes visited, 139 s
  for the one request, where the same request takes half a second on
  the framework's main and the next of its kind a third of a second.
  Naming a key is such a signal, so every session, and every test that
  builds the machine and names a key, pays it once: four of the
  Enigma's five ported test files take three to twenty-nine times what
  they took (7 s to 201 s, 51 to 264, 79 to 255, 78 to 874). No counter
  of `_counting` sees it. The page's engine makes the same refusal, from
  its own reading of the document, and its first such signal takes
  under a millisecond.

## Found building task 3.19 (23 December 2026)

By the builder of task 3.19 of `unify-the-simulation-model` (its
evidence, "A finding, not part of this task and not changed"), on this
branch. Taken to task 3.21.

- **Two inputs stopped at one instant by bounds of their own end the run
  with an error.** Two inputs, each carrying a slide to a high bound of
  its own, signalled at once so that both bounds are met at the same
  instant: the run is refused with `JointRangeError` in 621 of 3,000
  random pairs, as many on the engine before 3.17 as now. One of them:
  `ring` from -1.0 to 6.7 with its bound at 2.85 and `sleeve` from -1.8
  to 8.2 with its bound at 3.1999999999999997, over one second; both
  bounds are met halfway, and the run ends with the second slide at 3.2.
  `Machine._clip_piece` finds both stops, halts the piece at the first
  by its fraction, and puts every other name where that fraction of the
  piece puts it (`_derived`): the second input lands a rounding past its
  own bound, the next piece halts it there with nothing admitted, and
  the end of the run finds it outside. The same at the end of a path,
  where two stops round to one fraction of 1.0, and between a stop
  landed in an input and one landed in the clock (6 of 3,000). Two stops
  whose instants differ by more than a rounding are not affected. Two
  like controls sent together against like limits meet it.

- **Two bounds that share an input, met within a rounding, list one
  stop.** Left by task 3.21 (its evidence). Where a level two inputs
  move is met a rounding before one input's own bound, it halts both,
  and that input stands a rounding short of its bound: both signals are
  `blocked` and inside both bounds, and the run's `stops` names the
  shared level alone (328 of 1,000 pairs for a sum, up to 922 for a
  difference; the engine before 3.21 did the same). Naming the second
  stop would need a tolerance. Not triaged.
- **No test notices two branches of the piece halted at one instant.**
  Left by the viewer's task 4.22 (its evidence), whose builder changed
  the runtime's copy in eleven ways to see which tests fail: a level
  that jumps drawn back as if it were straight (`Bounded.straight`'s
  test of the plan's jumps, in `_drawn_back`) fails none, in
  `AtOneInstantTest` or in the corpus; nor does asking the levels
  already met what they exceed (`settled`, in `_clip_piece`). Not
  triaged.

