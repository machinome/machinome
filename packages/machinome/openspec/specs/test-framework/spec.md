# Test Framework Specification

## Purpose

Test-driven CAD: how node tests are declared and run, the trimesh-based mesh
assertions, the connectivity assertions, the perturbation-based kinematic fit
assertions, and the animation-instant decorators. Encodes ADR-009 (trimesh mesh assertions),
ADR-010 (TestCaseMixin embedded tests), ADR-011 (animation testing
decorators), ADR-025 (perturbation-based kinematic fit assertions), and
ADR-029 (Manifold cache and AABB broad-phase for intersection assertions),
ADR-039 (topmost-rigid solid integrity), ADR-040 (topmost-rigid assembly
integrity certificate), ADR-073 (the comparison engine, which it called the
kernel, as a property of the test run), and ADR-180 (the run's engine,
`brep` or `mesh`).

Code: `machinome/test.py`, `machinome/manager/test.py`. The framework's own
regression net is `tests/test_meta.py` over fixtures in `tests/meta_project/`
(paired green/red contracts run through `machinome test` end-to-end).
## Requirements
### Requirement: Test declaration and binding

The system SHALL support two test styles run by the same command: companion
`TestCase` classes in a test file (package node `pkg/__init__.py` →
`pkg/test.py`; module node `gear.py` → `test_gear.py`), and tests embedded on
the node via `TestCaseMixin`.

The system SHALL load **every** `TestCase` defined in a companion file, never
only the first. A `TestCase` MAY declare the node it exercises with a
class-level `node = <NodeClass>` attribute. An undeclared `TestCase` SHALL bind
to the node module's single node class; when that module defines several node
classes, an undeclared `TestCase` SHALL fail the run with an error naming it and
listing the candidate node classes, and SHALL NOT be silently skipped.

A companion `TestCase` receives its bound node as `self.node` and as a
snake_case alias derived from the test class name with the `Test` suffix
stripped (e.g. `SimpleClockTest` → `self.simple_clock`).

#### Scenario: Companion test binding

- **WHEN** `machinome test` runs a `GearTest(TestCase)` next to `gear.py`
- **THEN** test methods can reference the node as both `self.node` and
  `self.gear`

#### Scenario: Several test cases in one companion file

- **WHEN** a companion file defines `WindmillTest` and `SailTest`, each
  declaring its node
- **THEN** both run, each bound to the node it declares

#### Scenario: An undeclared test case cannot be bound

- **WHEN** a companion file defines a `TestCase` with no `node` declaration and
  its node module defines two node classes
- **THEN** the run fails with an error naming the test case and the candidate
  node classes

### Requirement: Test runner lifecycle

The system SHALL build each node under test before testing it (load,
`set_keyframe(0)`, render, assemble, `build_stls`), then run all
`test_`-prefixed methods found on the node and on every companion test case
bound to it. The build SHALL hold the project build lock and SHALL release it
before the first test method runs, so a test sweep never blocks another build of
the same project.

When the reference names a single node, the run covers that node and the test
cases bound to it. When the reference names a file, the run covers the node
classes defined in that file that its companion test cases declare, each once
and in the file's definition order, and every test case in the companion; a
node class no test case declares SHALL NOT be built. When the companion
declares no node — there is no companion, or the file defines one node class
and its cases leave `node` implicit — the run covers every node class defined
in the file. A test case beside a file defining several node classes that
does not declare its node SHALL fail the run, naming the case and the
candidate classes, before any node is built. No test case in a companion
file SHALL be excluded from a run that covers its node.

Each method runs once per declared testing instant (default `[0]`), with the
keyframe set per instant, a colored pass/fail dot printed per instant, and each
child's operations checkpoint restored between instants and between tests. A
restored child SHALL be left standing at the coordinates it holds: after the
child's operation list is restored, every joint that child declares is placed
again from that child's own coordinate values, and a joint whose coordinates
are not all bound is cleared. So a test never measures a child whose placement
and whose coordinates disagree — including a child a previous test posed
through a running simulation, which owns the coordinates the runner's snapshot
does not. This applies to the CHILDREN of the node under test and to them
alone: the node under test is not checkpointed and a joint it declares itself
is neither restored nor re-placed. A child that declares no joint is restored
exactly as before, and an operation a test leaked — appended or inserted
anywhere in the list — is reverted as before. A re-placement the restore makes
SHALL NOT outlive the coordinate value that states it: if the next instant's
enumeration leaves that coordinate unbound, the child stands at rest.
The run SHALL print `Ran N tests in X seconds: P passed, F
failed`, continued by `, E errors` (`, 1 error` for one), `, S skipped`,
`, X expected failures` and `, U unexpected successes`, in that order, for
each of those counts that is not zero, and SHALL exit 1 when any test
failed, any test errored, or any test succeeded unexpectedly, and 0
otherwise; `--failfast` stops at the first test that fails the run, an
error included. A run in which nothing errored, was skipped, expected to
fail, or unexpectedly successful SHALL print that line with none of those
continuations. In a run on the
mesh engine that summary line SHALL continue with
` (mesh engine, volume epsilon E mm³)`, and the run SHALL announce the
engine and epsilon on a line of its own before the first node is built; on
the B-rep engine the run's output is unchanged.

#### Scenario: Failing contract fails the run

- **WHEN** any assertion raises across any instant
- **THEN** the summary counts the failure and the process exits 1

#### Scenario: A run whose only unusual results are skips exits 0

- **WHEN** a run's tests all pass except one that skipped itself
- **THEN** the summary reads one skipped test, counts it as neither passed
  nor failed, and the process exits 0

#### Scenario: An error is counted beside the failures

- **WHEN** a run has two passing tests, one failing test, one test whose
  set-up raised and one skipped test
- **THEN** the summary line reads `Ran 5 tests in X seconds: 2 passed, 1
  failed, 1 error, 1 skipped` and the process exits 1

#### Scenario: A test sweep does not block a rebuild

- **WHEN** a test run has finished building the node and is running test methods
- **THEN** another process can acquire the project build lock and rebuild the
  same project

#### Scenario: A file reference runs every node in the file

- **WHEN** a user runs `machinome test windmill/model.py` on a file defining two
  node classes, each with a companion test case declaring it
- **THEN** both nodes are built and the test methods of both test cases are
  counted in the summary

#### Scenario: A sub-assembly no test declares is not built

- **WHEN** a user runs `machinome test boat/robot.py` on a file defining a machine
  and a sub-assembly that cannot be built on its own, and the companion's
  test cases declare only the machine
- **THEN** the machine is built and tested, the sub-assembly is never built,
  and the run passes

#### Scenario: A file with no companion builds every node

- **WHEN** a user runs `machinome test boat/hull.py` on a file defining two node
  classes and no companion test file
- **THEN** both nodes are built and the run reports zero tests

#### Scenario: A mesh run is labelled as one

- **WHEN** `machinome test --mesh --volume-epsilon 0.5` runs a project
- **THEN** a line before the first build names the mesh engine and the
  epsilon, and the summary line ends with `(mesh engine, volume epsilon
  0.5 mm³)`

#### Scenario: A B-rep run reads as it always did

- **WHEN** `machinome test` runs without an engine selection and without
  `SOLID_TEST_ENGINE` in the environment
- **THEN** no engine line is printed and, when no test errored, was
  skipped, expected to fail, or unexpectedly successful, the summary line
  is exactly `Ran N tests in X seconds: P passed, F failed`

#### Scenario: A test after a scenario measures the machine the scenario left

- **WHEN** a scenario test steps a running simulation over the node the runner
  built, and a later test of the same run reads a root-level leaf that owns a
  joint
- **THEN** that leaf carries exactly one placement from its joint, stating the
  coordinate the leaf holds

#### Scenario: A checkpoint taken while a run's placement stands

- **WHEN** the node is posed by a running simulation before a test's
  checkpoint is taken, and a later test poses it again
- **THEN** the leaf carries one placement, not two, and does not stand at
  twice its coordinate's travel

#### Scenario: A leaked operation is still reverted

- **WHEN** a test inserts an operation anywhere in a child's operation list
- **THEN** the next instant and the next test see that operation gone, exactly
  as they did before the restore re-placed anything

#### Scenario: An untimed project's tests are unchanged

- **WHEN** a project whose root declares no time base is run, its joints bound
  by relations as the enumeration solves them
- **THEN** every test sees the placement it saw before this change, and the
  run's output is unchanged

#### Scenario: A guarded binding leaves the body at rest on the instant it skips

- **WHEN** an untimed project's root binds a root-level leaf's joint only
  under a guard, and a test method runs over two instants, the first of which
  binds it and the second of which does not
- **THEN** the second instant measures the leaf at rest, carrying no operation
  from that joint, exactly as it did before the restore re-placed anything

#### Scenario: A joint on the node under test is left alone

- **WHEN** the node under test declares a joint of its own and a test poses it
- **THEN** the restore neither reverts nor re-places that joint's operations,
  because the node under test is not among the children the runner
  checkpoints

### Requirement: Mesh assertions

The system SHALL provide assertions operating on world-space geometry, each
raising `AssertionError` naming the offending nodes by their path under the
`A failing assertion names a node by its path` requirement (with
quantitative measurements where one is computed, e.g. intersection volume):
`assertNotIntersecting`, `assertIntersecting`, `assertInside`,
`assertClose(max_distance)`, `assertFar(min_distance)`,
`assertIntersectVolumeAbove(min_volume)`, and
`assertIntersectVolumeBelow(max_volume)`. Standard `unittest` assertions
remain available.

Every assertion whose question is the VOLUME of an intersection SHALL obtain
that volume from the one shared evaluation helper, so no two assertions can
disagree about the same pair. This includes
`assertIntersectVolumeAbove` and `assertIntersectVolumeBelow`, which SHALL NOT
compute a separate trimesh intersection of their own.

`assertInside`, `assertClose` and `assertFar` are distance and containment
questions rather than volume questions. They SHALL continue to sample one
node's mesh vertices against the other's mesh surface, unchanged, whether or
not the nodes have B-rep geometry.

#### Scenario: Intersection detected

- **WHEN** `assertNotIntersecting(a, b)` is called and the parts overlap
- **THEN** an `AssertionError` reports each node's path and the
  intersection volume

#### Scenario: Volume assertions agree with emptiness assertions

- **WHEN** `assertNotIntersecting` and `assertIntersectVolumeBelow` are called
  on the same pair in the same test
- **THEN** both read the same measured volume from the shared helper and
  cannot reach contradictory verdicts

#### Scenario: Distance assertions are unaffected by `brep`

- **WHEN** `assertClose` or `assertFar` is called on two B-rep nodes
- **THEN** it measures mesh vertices against a mesh surface exactly as it does
  for mesh nodes

### Requirement: A failing assertion names a node by its path

Every assertion of this capability whose failure message names a node
SHALL name it by its PATH: the dotted sequence of linked child names from
the node under test down to that node, the node under test's own name
excluded. Two instances of one class under one tree SHALL therefore be
distinguishable in every failure message.

The node under test is the node the runner bound to the test case. The
path SHALL NOT depend on which node a particular assertion was called
with, so one node is named by one string throughout a test run.

The segments SHALL be the linked child names the framework already
derives, the same names in the same order that the serialized document
publishes for its tree and that a qualified driver id is built from,
joined by `.`. The system SHALL NOT introduce a second spelling of a
node's place in a tree. A segment derived for a list-held or repeated
child SHALL be printed as derived.

A node with NO path SHALL be named by its bare name, and building a
failure message SHALL NEVER itself raise. A node has no path when it is
the node under test, when it is not linked into any tree, or when it is
not a node at all. A node linked into a tree that does not hang below the
node under test, including when no node under test is bound, SHALL be
named by its path below the topmost node of its own tree.

A failure message whose named nodes are all direct children of the node
under test SHALL be unchanged.

#### Scenario: Two instances of one class are distinguished

- **WHEN** an assembly holds two instances of one class, each with a
  child held under the same attribute, and those two children interfere
- **THEN** the failure names each by its path below the node under test,
  `centre.wheel should not interfere with third.wheel`, rather than the
  same leaf name twice

#### Scenario: A direct child keeps its bare name

- **WHEN** a failing assertion names a node that is a direct child of the
  node under test
- **THEN** the message is exactly what it was before this requirement,
  the path having one segment

#### Scenario: The same node is named the same way by every assertion

- **WHEN** one test calls a whole-assembly assertion on a sub-assembly of
  the node under test and another calls a pairwise assertion on a node
  inside it
- **THEN** both messages name that node by the same path below the node
  under test

#### Scenario: A node with no path is still named

- **WHEN** a failing assertion names the node under test itself, a node
  that is not linked into any tree, or the unmodelled floor of the
  support assertion
- **THEN** the message carries that node's bare name and no exception is
  raised while building it

#### Scenario: A repeated child is named as the tree names it

- **WHEN** a failing assertion names a node below a child held in a list
  or produced by a repeated declaration
- **THEN** that child's segment is the `<attribute>-<index>` name the tree
  already gives it, printed as derived

#### Scenario: The path is the document's path

- **WHEN** a node is named in a failure message, published in the
  serialized document and on the path of a qualified driver id
- **THEN** the assertion's path, the document's tree path below the root
  and the instance path a driver id is built from are the same string

### Requirement: Perturbation-based fit assertions

The system SHALL provide `assertBlockedBeyond(node, magnitude, against, ...)`
and `assertFreeWithin(...)` (same signature), which temporarily inject one
perturbation operation into `node.operations` before every pre-existing
operation of the node — at index 0, whatever the node's first operation is —
measure fouling against `against` through the shared intersection helper in
world coordinates, and ALWAYS remove the injected operation in a `finally` —
`node.operations` is left exactly as found. Because the perturbation is the
first operation applied, `axis` and `along` are read in the node's own
untransformed frame and every one of the node's own operations — rotations,
translations, simulated motion — carries them, as do its ancestors'. Two
mutually exclusive modes: rotational via `axis` (default `(0,0,1)` when
neither is given) and translational via `along` (a direction in the node's
own frame, normalized to unit, magnitude in mm). Passing both `axis` and
`along`, a zero `along` vector, or a `directions` value other than
`'both'`/`'forward'` SHALL raise `ValueError`. `directions='both'` (default)
checks both signs; `'forward'` only the positive.

`assertFreeWithin` accepts a list of magnitudes to sweep. `volume_epsilon`
(mm³, default 0.0 = exact emptiness) counts an intersection as fouling only
when `abs(volume) > volume_epsilon`, filtering flush-contact boolean noise.

`volume_epsilon` applies only where flush-contact noise can arise, which is
the mesh path. When a comparison routes to the B-rep engine, the assertion SHALL ignore
`volume_epsilon` and apply the strict verdict. When `volume_epsilon` was
supplied and EVERY comparison the call performed routed to the B-rep engine, the assertion
SHALL emit a warning naming the assertion, so a test does not silently keep
recording a tolerance it no longer applies. When any comparison routed
mesh, the epsilon remains live for those comparisons and no warning is
emitted. In a run on the mesh engine no comparison routes to the B-rep engine, so
`volume_epsilon` is live for every comparison and the warning never fires;
the run's own volume epsilon has already been applied to each verdict the
assertion reads, so the two compose as a floor and a filter.

Fit SHALL be certified by the paired contract — Blocked beyond the play
limit AND Free within it; `assertBlockedBeyond` alone is insufficient
(anti-gaming, ADR-025).

#### Scenario: Keyed shaft fit

- **WHEN** a test asserts `assertFreeWithin(gear, 1.5, shaft,
  volume_epsilon=1e-6)` and `assertBlockedBeyond(gear, 3, shaft,
  volume_epsilon=1e-6)`
- **THEN** the pair passes only if the gear rotates freely within 1.5° of
  play and fouls the key beyond 3° in both directions

#### Scenario: Operations restored on failure

- **WHEN** a perturbation assertion raises
- **THEN** the injected operation has already been removed and
  `node.operations` is unchanged

#### Scenario: Translational mode

- **WHEN** `assertBlockedBeyond(pin, 2.0, housing, along=[0, 0, 1])` runs on
  a pin whose placement rotates it onto a bank
- **THEN** the perturbation translates the pin 2 mm along its local axis as
  carried by the placement rotations, not the world Z axis

#### Scenario: A node whose first operation is a rotation

- **WHEN** a perturbation assertion runs on a node whose operations are a
  Rotation of 90° about Z followed by a Translation, with `along=(1, 0, 0)`
- **THEN** the perturbation is inserted before the Rotation, the node is
  displaced along the world direction that Rotation carries local X to, and
  the verdict is the one that displacement reaches

#### Scenario: An epsilon with nothing to absorb is reported

- **WHEN** a perturbation assertion is given `volume_epsilon=1e-6` and both
  compared nodes have B-rep geometry
- **THEN** the verdict is the strict one and a warning names the assertion
  whose epsilon was ignored

#### Scenario: An epsilon still applies to a mesh comparison

- **WHEN** a perturbation assertion is given `volume_epsilon` and the
  comparison routes mesh
- **THEN** the epsilon filters the verdict as before and no warning is emitted

#### Scenario: A mesh run keeps every epsilon live

- **WHEN** a perturbation assertion is given `volume_epsilon=1e-6` on two
  B-rep nodes and the run's engine is `mesh`
- **THEN** the epsilon filters the mesh verdict and no warning is emitted

### Requirement: Accelerated intersection evaluation

All intersection-volume assertions (`assertNotIntersecting`,
`assertIntersecting`, `assertIntersectVolumeAbove`,
`assertIntersectVolumeBelow`, the perturbation assertions, and the pairwise
sweep) SHALL route through one shared `(is_empty, volume)` helper.

The helper SHALL select its evaluation path from the compared nodes and from
the run's comparison engine:

- When the run's engine is `brep` and BOTH nodes have B-rep geometry, it SHALL use the
  B-rep path: each node's
  `shape()` is placed by its composed matrix and the two are intersected by
  the B-rep engine. The result is empty when it contains no
  solid — boundary contact between coincident faces yields no solid and is
  therefore exactly empty with zero volume — and otherwise its volume is the
  summed volume of the solids it contains. A kernel failure raises under the
  `brep-geometry` capability rather than falling back.
- Otherwise, when both nodes expose an `stl_file`, it SHALL use the mesh
  fast path, unchanged. Under the mesh engine this is the path every pair
  of built solids takes, B-rep or not: a node's `shape()` is never read, and
  the B-rep stack is not imported by the test framework.
- Otherwise (e.g. test doubles implementing only `.mesh`) it falls back to
  intersecting the two `.mesh` geometries through the mesh engine, after
  trimesh's own check that each is a volume and with trimesh's own message
  when one is not, reading emptiness and volume off the resulting mesh as
  trimesh reads them, with identical verdict semantics. It SHALL NOT call
  `trimesh.boolean`, whose backend is the mesh engine's kernel reached outside
  the mesh engine.

The AABB broad-phase SHALL run ahead of every path: each part's local
bounding-box corners are transformed by its composed world matrix into a
conservative world AABB, and if the two boxes are disjoint the intersection is
reported as exactly empty without running any boolean. This is an
exact-negative shortcut that never changes a verdict, and it is what keeps the
B-rep path's cost proportional to interacting pairs.

For a pair of B-rep solids a SECOND exact-negative tier MAY run after that
broad phase and before any boolean: a FACE-BOX tier with a containment guard.
It SHALL report the pair exactly empty with zero volume, on the B-rep path,
only when both of the following hold:

- no bounding box of any face of either solid meets any bounding box of any
  face of the other, the two solids' face boxes being compared in one common
  frame, boxes that touch without overlapping counting as meeting rather than
  as separated; and
- one representative point of EVERY solid of each shape is classified strictly
  OUTSIDE every solid of the other shape's placed geometry, each classification
  being of one point against one solid rather than against a shape as a whole.

Each face's bounding box SHALL enclose that face's B-rep surface, and a box
carried into the common frame MAY be enlarged by a fixed absolute margin
absorbing the arithmetic of that frame change; enlargement SHALL only make the
tier decline, never make it decide. Both classification directions SHALL be
required, because two closed solids whose boundaries do not meet are either
disjoint or one lies wholly inside the other, and only the representative
points of the CONTAINED shape reveal containment. A shape carrying no faces or
no solids, a solid carrying no representative point, a non-finite relative
placement, and any classification that is not strictly outside — inside, on
the boundary, unknown, or refused by the classifier — SHALL each make the tier
DECLINE, and a declined pair SHALL be settled by the boolean exactly as it is
without the tier. The tier SHALL therefore be capable of removing boolean
work only, and SHALL NOT change any verdict, volume, message, or epsilon
semantics: a flush contact's face boxes touch, so it reaches the kernel and
still returns non-empty at exactly 0.0 mm³; a solid wholly inside another is
caught by the containment guard and reaches the kernel; a solid inside another
solid's cavity shares no material with it and is reported empty, which is the
verdict the kernel reports for it too. The tier SHALL run inside the memoized
computation, so its verdict is cached and served under the same identity any
boolean verdict is. The margin, the comparison frame and any internal chunking
of the comparison are internal tuning values and SHALL NOT be exposed as an
assertion argument, flag, or environment variable. The mesh path SHALL NOT
have this tier: a mesh verdict is read from the mesh engine's cached
solids, which carry no faces, and a mesh run reads no solid's B-rep
geometry at all.

The per-STL cache SHALL be split by what each part of it needs:

- a solid's local bounding box is read from the same cached base mesh the
  `mesh` property uses, keyed by `(stl_file, mtime)` with stale entries
  evicted on rebuild, whenever a solid is selected. This half SHALL NOT
  require the mesh engine and SHALL NOT judge the mesh: selecting a solid,
  placing it in the broad phase, or comparing it on the B-rep engine never
  raises for the state of its mesh;
- one mesh-engine solid per `(stl_file, mtime)` (module-level, stale
  entries evicted on rebuild) is built by the mesh engine from that same
  cached base mesh at the FIRST comparison that actually reads it, and never
  for a solid whose every comparison is decided by the B-rep
  engine. The core SHALL hold the solid as an opaque handle and ask the mesh
  engine for every operation on it. Repeated reads SHALL reuse the one cached
  solid, so deferring construction SHALL NOT increase the number of solids
  built for any assembly. The mesh engine's own judgement of the solid it
  built is the admissibility verdict: a solid the engine does not admit SHALL
  raise a `ValueError` naming the STL file and the engine's own word for the
  fault, with trimesh's watertightness verdict as a diagnostic, and SHALL NOT
  be cached; a mesh the engine accepts is compared whatever trimesh says of
  it. A flexible leaf's solid, built from its evaluated mesh at the current
  binding, is judged the same way and the error names the node.

The mesh fast path SHALL then place the cached solids by the mesh
engine's placement, which re-meshes and re-judges nothing, and intersect them
directly through the engine, reading the engine's emptiness and volume off the
result with no conversion back to trimesh, reading the volume only when
non-empty.

Under the mesh engine the helper SHALL apply the run's volume epsilon to
every verdict it returns, on either mesh path: a result whose volume does
not exceed the epsilon is reported as empty with zero volume. At the default
epsilon of 0.0 this changes nothing.

Verdict semantics on the MESH path SHALL be preserved exactly: `is_empty`
is the boolean engine's own emptiness — a non-empty result with exactly
0.0 mm³ volume (real flush contact) still counts as fouling at the strict
`volume_epsilon=0` default, and only a `volume_epsilon > 0` comparison may
treat it as clear (the volume-epsilon contract of ADR-025 depends on this;
folding zero volume into emptiness is explicitly rejected — ADR-029). On the
B-rep path that construction does not arise: flush contact produces no solid
and is genuinely empty, so there is no float-noise sliver for an epsilon to
absorb.

The bounding boxes the broad phase transforms SHALL come from the cached base
mesh for every solid, B-rep or mesh. The candidate pairs a given assembly
emits SHALL NOT depend on whether its solids carry B-rep geometry.

#### Scenario: Distant parts skip the boolean

- **WHEN** `assertNoPairwiseIntersections` sweeps an assembly where most
  leaf pairs are far apart
- **THEN** disjoint-box pairs are culled without any B-rep Boolean and the
  verdicts are identical to the unculled computation

#### Scenario: Flush contact still strict

- **WHEN** two MESH parts share a flush face producing a non-empty,
  zero-volume intersection and `volume_epsilon` is 0
- **THEN** the assertion reports a foul, forcing an explicit
  `volume_epsilon` opt-in

#### Scenario: Non-watertight part

- **WHEN** a mesh fast-path assertion reads an STL from which the mesh
  engine builds a solid it does not admit (a box missing a triangle, say)
- **THEN** it raises a `ValueError` naming that STL file and the engine's own
  word for the fault (`NotManifold` from the provider this framework
  resolves), and the solid is not cached

#### Scenario: A mesh trimesh doubts and the engine accepts

- **WHEN** a mesh fast-path assertion reads an STL whose edges are shared
  by four faces, so trimesh reports it non-watertight, and the mesh engine
  admits the solid it builds from it
- **THEN** the assertion compares the part and reaches the engine's verdict,
  with no error

#### Scenario: A B-rep run never judges a mesh

- **WHEN** the run's engine is `brep`, two B-rep solids are compared, and one
  of them has an STL the mesh engine would refuse
- **THEN** the verdict is the B-rep engine's, no
  mesh-engine solid is built, and the STL's state raises nothing

#### Scenario: The broad phase does not judge a mesh

- **WHEN** `assertNoSolidInterference` selects a solid whose STL the mesh
  engine would refuse and no candidate pair compares it mesh
- **THEN** the sweep completes with the kernel's verdicts and the solid's
  bounding box culls its pairs as any other's does

#### Scenario: A B-rep tight fit is not interference

- **WHEN** two B-rep solids meet on coincident cylindrical faces at zero
  nominal clearance, and one is rotated relative to the other
- **THEN** the B-rep intersection contains no solid, the helper reports empty
  with zero volume, and the facet phase of either part is irrelevant to the
  verdict

#### Scenario: A mixed pair uses the mesh path

- **WHEN** one compared node has B-rep geometry and the other is not
- **THEN** the helper uses the mesh path and its verdict semantics are
  those of that path

#### Scenario: A B-rep assembly builds no mesh-engine solid

- **WHEN** `assertNoSolidInterference` verifies an assembly whose every selected
  solid has B-rep geometry
- **THEN** no mesh-engine solid is constructed for any of those solids, and
  the verdict is the one the kernel reaches

#### Scenario: A mixed assembly builds a mesh-engine solid only for the solids it compares on meshes

- **WHEN** an assembly's selected solids include B-rep and mesh parts and only
  some candidate pairs route mesh
- **THEN** a mesh-engine solid is built for each solid a mesh comparison
  reads, once each, and for no other solid

#### Scenario: A mesh run compares B-rep parts on their meshes

- **WHEN** the run's engine is `mesh` and both compared nodes have B-rep geometry
- **THEN** the helper uses the mesh fast path over the nodes' built STLs,
  reads neither node's `shape()`, and the verdict semantics are those of the
  mesh path

#### Scenario: The run's epsilon absorbs tessellation contact

- **WHEN** the run's engine is `mesh` with a volume epsilon of 0.5 mm³ and
  two parts' meshes share 0.2 mm³ where their B-rep solids only touch
- **THEN** the helper reports the pair empty with zero volume, and
  `assertNotIntersecting` passes

#### Scenario: A real overlap survives the run's epsilon

- **WHEN** the run's engine is `mesh` with a volume epsilon of 0.5 mm³ and
  two parts share 12 mm³
- **THEN** the helper reports the measured volume and the assertion fails as
  it does on the B-rep engine

#### Scenario: An enclosed B-rep pair skips the boolean

- **WHEN** two B-rep solids' whole-solid bounds overlap — one solid lying
  inside the region the other spans — while no face of either comes near any
  face of the other
- **THEN** the helper reports the pair empty with zero volume on the B-rep
  path without running any boolean

#### Scenario: Containment is not mistaken for separation

- **WHEN** one B-rep solid lies wholly inside another, so their boundaries do
  not meet at all
- **THEN** the containment guard finds a representative point inside the
  partner, the boolean runs, and the helper reports the positive intersection
  volume

#### Scenario: A solid in a cavity is empty

- **WHEN** one B-rep solid lies wholly inside a cavity of another, touching no
  face of it
- **THEN** the helper reports the pair empty with zero volume, the same
  verdict the B-rep engine reports for it

#### Scenario: Flush contact still reaches the kernel

- **WHEN** two B-rep solids meet on a coincident face, their touching face
  boxes overlapping
- **THEN** the face-box tier declines, the boolean runs, and the verdict is
  the kernel's own — empty with zero volume for coincident B-rep faces, as it
  is without the tier

#### Scenario: A compound whose components straddle the partner

- **WHEN** one B-rep shape is a compound of two solids, one of them wholly
  inside the other shape and one wholly outside it, and no boundaries meet
- **THEN** the per-solid containment guard, classifying each shape's solids
  against each solid of the other, finds the inside component, the boolean
  runs, and the pair is reported with its positive volume

#### Scenario: A shape the tier cannot represent falls through

- **WHEN** a B-rep shape presented to the tier carries no faces, or a solid
  of it carries no representative point, or the pair's relative placement is
  not finite
- **THEN** the tier decides nothing and the pair is settled by the boolean
  exactly as it is without the tier

#### Scenario: A mesh pair has no face-box tier

- **WHEN** a pair is evaluated on the mesh path, whether because a solid has no B-rep geometry or because the run's engine is `mesh`
- **THEN** no face bounding box is computed, no solid's B-rep geometry is
  read, and the verdict is the mesh engine's own, read off its cached
  solids

#### Scenario: Mesh-only nodes are intersected through the mesh engine

- **WHEN** two test doubles that expose only `.mesh` are compared
- **THEN** their meshes are intersected by the mesh engine, emptiness and
  volume are those trimesh reads off the resulting mesh, exactly the values
  `trimesh.boolean.intersection` returned for them, and `trimesh.boolean` is
  not called

### Requirement: Whole-assembly solid interference assertion

The system SHALL provide `TestCase.assertNoSolidInterference(node)` as an
ordinary project assertion. Starting at `node`, it SHALL descend through
non-rigid nodes, select the first rigid node on each branch, and stop below each
selected node. These topmost rigid nodes are the printed solids whose assembled
world-space geometry SHALL be evaluated at the testing instant already set by
the runner. Rigid descendants inside a selected fusion SHALL NOT be evaluated
as separate assembly parts.

The assertion SHALL pass without geometric work when selection contains zero
or one solid. With multiple solids, a spatial index over conservative
bounds — taken on world axes, or in the indexing frame the index chose under
the `Broad-phase completeness` requirement — SHALL be the sole verification
path: it emits every potentially
interacting solid pair without first materializing every pairwise combination,
and each emitted pair is evaluated by B-rep Boolean intersection of the two
solids placed by their composed world transforms. In a run on the B-rep
engine a pair of B-rep solids SHALL be evaluated by the B-rep
engine and any other pair by the cached mesh-engine solids as before; on the mesh
engine every pair SHALL be evaluated by the cached mesh-engine solids and no solid's
B-rep geometry is read.

An emitted pair of B-rep solids MAY be decided empty BEFORE any boolean by the
face-box tier of the `Accelerated intersection evaluation` requirement, which
is an exact-negative shortcut of the same kind as the bounds index above it:
it may only remove boolean work, and may not change which pairs are emitted,
which pairs fail, or what a failure says. A pair the tier does not decide
SHALL be settled by the boolean, so the assertion's verdict is identical with
the tier and without it. The assertion SHALL NOT compute an
aggregate volume, Boolean union, or other whole-assembly measurement of the
selected solids.

Placing a solid for the spatial index SHALL NOT of itself construct that solid's
mesh representation. A solid's mesh-engine solid SHALL be built only when a candidate
pair it belongs to is actually evaluated by the mesh engine, so an assembly whose
every selected solid has B-rep geometry SHALL require no mesh engine at all — see the
`mesh-engine-dependency` capability.

Positive-volume overlap SHALL fail. Empty intersection and non-empty
zero-volume boundary contact SHALL pass. The assertion SHALL expose no overlap
epsilon and SHALL apply no numerical tolerance of its own: every positive
intersection volume reported by the kernel is interference. Under the mesh
engine the verdicts it reads have already had the run's volume epsilon
applied, like every other volume question in that run; the assertion adds
nothing to it.

For a candidate evaluated on the mesh representation, a finite negative
intersection volume SHALL NOT count as positive-volume interference and the
assertion SHALL continue to the remaining candidates. This rule SHALL NOT
alter the engine's raw emptiness or measured volume, apply a magnitude cutoff,
or change the shared verdict consumed by pairwise or fit assertions. The
representation of the candidate, not only the run's selected engine, SHALL
determine whether this rule applies. Non-empty candidates with non-finite
volume SHALL still fail; B-rep candidate behavior SHALL remain
unchanged.

When an offending candidate is found, the assertion SHALL raise
`AssertionError` naming both topmost rigid solids and their measured
intersection volume. The framework SHALL run the assertion only when ordinary
project test code calls it; builders and non-test commands SHALL NOT invoke it.

#### Scenario: A leaf project passes throughout early evolution

- **WHEN** `assertNoSolidInterference(self.node)` is called on a leaf root or a
  fusion root containing only one topmost rigid solid
- **THEN** the assertion passes without performing any candidate intersection

#### Scenario: Nested fusion ingredients are not assembly parts

- **WHEN** an assembly contains a fusion whose rigid ingredients overlap as
  part of forming that one printed solid
- **THEN** only the outer fusion is selected on that branch and its ingredients
  are not compared with one another

#### Scenario: Positive-volume assembly interference fails diagnostically

- **WHEN** two topmost rigid solids overlap by positive volume at the current
  testing instant
- **THEN** the assertion fails naming those solids and their intersection
  volume

#### Scenario: B-rep boundary contact is not material interference

- **WHEN** two topmost rigid solids meet only on a boundary and the kernel
  reports zero shared volume
- **THEN** the assertion passes that candidate without requiring a public
  epsilon

#### Scenario: Numerical uncertainty receives further verification

- **WHEN** a candidate pair's exact intersection is non-empty with a volume
  small enough to be indistinguishable from floating-point noise
- **THEN** the assertion fails on that candidate, applying no tolerance of its
  own that could turn numerical slack into permitted overlap

#### Scenario: No whole-assembly measurement is computed

- **WHEN** the assertion evaluates two or more topmost rigid solids
- **THEN** it performs no Boolean union, aggregate volume, or other
  whole-assembly measurement, and reaches its verdict from the spatial index's
  candidate pairs alone

#### Scenario: Overlap hidden from a global volume comparison still fails

- **WHEN** three or more topmost rigid solids share material, or one solid lies
  wholly inside another
- **THEN** the assertion fails naming an offending pair, established from that
  pair's own exact intersection rather than from any assembly-wide measurement

#### Scenario: Current keyframe controls assembled placement

- **WHEN** the assertion is run under two testing instants that place the same
  selected solids first apart and then overlapping
- **THEN** the first instant passes and the second fails without the assertion
  accepting or setting a keyframe argument itself

#### Scenario: Sparse assembly avoids exhaustive pair construction

- **WHEN** most selected solids have disjoint bounds in the frame the index
  took them in
- **THEN** the spatial index emits only bounds-overlapping candidates and the
  assertion does not construct all `N * (N - 1) / 2` pairs

#### Scenario: Assembly cost tracks interacting pairs, not total geometry

- **WHEN** the selected solids are numerous and detailed but pairwise separated
- **THEN** the assertion performs no work proportional to the assembly's total
  triangle count beyond building a bounded number of conservative bounds per
  solid — one per candidate indexing frame considered, each from the same
  eight local-bounds corners

#### Scenario: A B-rep assembly is verified on the B-rep engine

- **WHEN** every selected solid in the assembly has B-rep geometry
- **THEN** each candidate pair is evaluated by the B-rep
  engine, and a nominally exact fit between two of them does not register as
  interference

#### Scenario: A B-rep assembly is verified without the mesh engine

- **WHEN** every selected solid in the assembly has B-rep geometry and `manifold3d` cannot
  be imported
- **THEN** the assertion reaches the same verdict it reaches with the mesh
  engine installed

#### Scenario: A mixed assembly verifies each pair by what it has

- **WHEN** some selected solids have B-rep geometry and others are not
- **THEN** pairs of B-rep solids are evaluated on the B-rep engine, pairs involving a
  mesh solid are evaluated by the cached mesh-engine solids, and one assertion
  reports over both

#### Scenario: A mesh run verifies a B-rep assembly on its meshes

- **WHEN** every selected solid has B-rep geometry and the run's engine is `mesh`
- **THEN** each candidate pair is evaluated by the cached mesh-engine solids, no
  solid's `shape()` is read, and a pair whose meshes share no more than the
  run's volume epsilon passes

#### Scenario: A solid enclosed by another's bounds but touching none of its faces

- **WHEN** a B-rep assembly places a solid inside the region another solid
  spans — a wheel between two plates, say — so their bounds overlap in every
  frame, while no face of one comes near any face of the other
- **THEN** the index emits that pair, the face-box tier decides it empty
  without any boolean, and the assertion passes

#### Scenario: A solid wholly inside another still fails

- **WHEN** one topmost rigid B-rep solid lies wholly inside another, their
  boundaries not meeting
- **THEN** the assertion fails naming both solids and their intersection
  volume, the containment guard having sent the pair to the boolean

#### Scenario: A solid inside another's cavity passes

- **WHEN** one topmost rigid B-rep solid lies wholly inside a cavity of
  another, touching none of its faces
- **THEN** the assertion passes that candidate, the two sharing no material

#### Scenario: Flush contact in a B-rep assembly still reaches the kernel

- **WHEN** two topmost rigid B-rep solids meet on a coincident face
- **THEN** the boolean runs for that pair and reports it non-empty with
  exactly zero volume, which the assertion passes without a public epsilon

#### Scenario: A compound solid with one component inside the partner fails

- **WHEN** a topmost rigid B-rep solid comprises two solids, one wholly inside
  another topmost rigid solid and one wholly outside it
- **THEN** the assertion fails naming that pair, the containment guard being
  applied to every solid of a shape rather than to the shape as a whole

#### Scenario: Negative mesh volume is not positive shared material

- **WHEN** a non-empty mesh candidate reports a finite negative volume,
  including −9.947598300641403e−14 mm³, at zero run epsilon
- **THEN** the assembly assertion passes that candidate without rewriting
  its raw measurement or emptiness and continues checking the assembly

#### Scenario: A later positive candidate still fails

- **WHEN** a negative-volume mesh candidate is followed by a positive-volume
  candidate at zero run epsilon
- **THEN** the assertion fails naming the positive pair and its volume

#### Scenario: No positive-volume allowance is introduced

- **WHEN** a candidate reports the smallest representable positive volume
  at zero run epsilon
- **THEN** the assembly assertion fails without any absolute-value or
  magnitude-based forgiveness

#### Scenario: Mixed assembly preserves the representation boundary

- **WHEN** a pair involving a mesh solid is evaluated on meshes during
  a B-rep run and reports a finite negative volume
- **THEN** the assembly assertion passes that candidate, while a
  B-rep non-empty negative result retains its failure

#### Scenario: Non-finite volume is not a passing measurement

- **WHEN** a non-empty candidate reports NaN, positive infinity or negative
  infinity
- **THEN** the assembly assertion fails naming the pair and measurement

#### Scenario: Strict pairwise contact remains strict

- **WHEN** the mesh engine reports a non-empty negative or zero-volume
  result at zero run epsilon and the caller uses `assertNotIntersecting`
- **THEN** that pairwise assertion still fails under its engine-emptiness
  contract, even when the assembly integrity assertion passes the same pair

### Requirement: Whole-assembly gravity support assertion

The system SHALL provide
`TestCase.assertAssemblySupported(node, gravity=(0, 0, -1), max_drop=1.0, ground=None, supports=None, stability_margin=0.0)`
as an ordinary project assertion. Starting at `node`, it SHALL select topmost
rigid solids exactly as `assertNoSolidInterference` does, and SHALL evaluate
their assembled world-space geometry at the testing instant already set by the
runner. Selection of zero or one solid SHALL pass without geometric work.

The assertion SHALL prove that every selected solid is transitively supported
against gravity. A solid `A` is directly supported by a solid `B` when `A`,
displaced by `max_drop` along the normalized `gravity` vector in the world
frame, intersects `B` with positive volume; non-empty zero-volume boundary
contact after the displacement SHALL NOT count as support. The assertion SHALL
build the directed support graph of those relations, seed a grounded set, and
require every selected solid to reach the grounded set through support edges;
mutual-support cycles SHALL be grounded exactly when some member is
transitively supported by a grounded solid.

When support reachability holds, the assertion SHALL additionally prove
frictionless static equilibrium: there SHALL exist an assignment of
non-negative (push-only) normal contact forces over the detected contact
interfaces that simultaneously balances gravity's force and torque on every
non-anchored selected solid, decided by a deterministic linear feasibility
program. Contact interfaces SHALL be extracted from the displaced-intersection
geometry of detected contacts in both displacement directions: the drop
(`+max_drop` along gravity) and a lift (`−max_drop` against gravity), so
overhead restraints can complete force couples. Each interface's contact
points and outward normals SHALL lie on the undisplaced surface of the
supporting solid. Lift-detected contacts SHALL contribute contact interfaces
only; they SHALL NOT add support-graph edges. Contact extraction and mass
properties SHALL be evaluated on the placed mesh geometry at uniform
density; support-edge existence keeps its B-rep engine routing.

When `ground` is `None`, the grounded seeds SHALL be the selected solids whose
conservative world extent along gravity comes within `max_drop` of the
assembly's furthest extent along gravity, and the equilibrium phase SHALL
anchor only a virtual floor whose top plane lies at that furthest extent and
which spans the assembly laterally: default-seeded solids SHALL balance on
their detected floor contacts rather than being exempt. When `ground` is a
node or sequence of nodes, each SHALL be resolved to its selected topmost
rigid solid, those solids SHALL be the only seeds and the only anchored
bodies, no virtual floor SHALL exist, and a `ground` entry that resolves to no
selected solid SHALL raise an error rather than pass silently.

`supports`, when given, SHALL be an iterable of `(supported, supporter)` node
pairs, each resolved to selected topmost rigid solids, adding an explicit
support edge; an unresolvable pair SHALL raise an error. A declared edge SHALL
NOT ground a solid whose supporter is not itself transitively grounded. In the
equilibrium phase a declared edge SHALL transmit an unrestricted wrench —
force and torque in both signs — between its pair, exempting that hold from
frictionless statics while keeping the exemption visible in the test.

`stability_margin` (millimetres, default `0.0`) SHALL shrink each contact
interface toward its own centroid by the given distance before the
equilibrium decision, so a positive margin rejects balances that depend on
the boundary of a contact patch; at the default the check SHALL be pure
feasibility. A negative `stability_margin` SHALL raise an error.

A pair of B-rep solids SHALL be evaluated by the B-rep
engine; any other pair SHALL be evaluated by the cached mesh-engine solids placed by
composed world transforms with the displacement applied as a world-frame
translation. Only pairs whose conservative displaced-versus-placed world
bounds overlap SHALL be evaluated by Boolean intersection, in the drop and
lift sweeps alike. A zero `gravity` vector or a non-positive `max_drop` SHALL
raise an error.

On reachability failure the assertion SHALL raise `AssertionError` naming
every selected solid that is not transitively grounded, together with the
drop distance and gravity direction used. On equilibrium failure it SHALL
raise `AssertionError` naming every solid whose balance cannot be satisfied
and whether force or torque balance fails, and SHALL point at `supports` as
the declared-hold escape. A solid whose reachability rests on edges yielding
no extractable contact interface SHALL fail the equilibrium phase rather than
pass silently. The framework SHALL run the assertion only when ordinary
project test code calls it; builders and non-test commands SHALL NOT invoke
it. The assertion's documentation SHALL state its physical claims and
exclusions: support reachability, force balance, torque balance, and toppling
over detected contacts ARE claimed; friction, adhesion, purely lateral
(gravity-parallel) wall reactions, single-solid floor toppling, and all
dynamic effects are NOT.

#### Scenario: A single-solid project passes trivially

- **WHEN** `assertAssemblySupported(self.node)` is called on a leaf root or a
  fusion root containing only one topmost rigid solid
- **THEN** the assertion passes without performing any drop intersection

#### Scenario: A floating solid fails diagnostically

- **WHEN** a selected solid, displaced by `max_drop` along gravity, intersects
  no other selected solid and is not a grounded seed
- **THEN** the assertion fails naming that solid, the drop distance, and the
  gravity direction

#### Scenario: A balanced resting stack on the lowest solid passes

- **WHEN** solid `A` rests centred on solid `B`, `B` holds the assembly's
  furthest extent along gravity with `ground=None`, and each solid's weight
  is balanced by its detected contacts
- **THEN** `B` is a grounded seed, `A` is supported through its drop edge onto
  `B`, the equilibrium program is feasible, and the assertion passes

#### Scenario: Support through a floating supporter does not ground

- **WHEN** solid `A` rests on solid `B`, and `B` neither rests on anything nor
  is a grounded seed
- **THEN** the assertion fails naming every solid that is not transitively
  grounded

#### Scenario: A hanging solid held by balanced engagement passes

- **WHEN** a solid hangs below a grounded solid such that displacing it by
  `max_drop` along gravity makes the two intersect with positive volume, and
  the engagement's contact interfaces balance its hanging weight and torque
- **THEN** the hanging solid is supported, the equilibrium program is
  feasible, and the assertion passes

#### Scenario: Clearance play below the drop distance is not floating

- **WHEN** a solid sits above its seat by a clearance smaller than `max_drop`
- **THEN** its drop intersects the seat with positive volume and the solid
  counts as supported

#### Scenario: An explicit ground replaces the default seeds and anchors

- **WHEN** `ground` names a node whose topmost rigid solid is not at the
  assembly's furthest extent along gravity
- **THEN** only that solid seeds the grounded set and only that solid is
  anchored in the equilibrium phase; the default lowest-extent seeding and the
  virtual floor are not applied

#### Scenario: A declared support edge holds a friction-fit solid

- **WHEN** a solid held only by a press or friction fit is declared in
  `supports` with a transitively grounded supporter
- **THEN** the assertion passes: the declared edge grounds the solid without a
  drop intersection and transmits the unrestricted wrench that balances it

#### Scenario: Invalid knobs raise loud errors

- **WHEN** `gravity` is the zero vector, `max_drop` is not positive,
  `stability_margin` is negative, or a `ground` or `supports` entry resolves
  to no selected solid
- **THEN** the assertion raises an error instead of passing or silently
  ignoring the argument

#### Scenario: A B-rep assembly is verified on the B-rep engine

- **WHEN** every selected solid in the assembly has B-rep geometry
- **THEN** each evaluated drop pair's support-edge existence is decided by the
  B-rep engine, while contact interfaces and mass
  properties come from the placed mesh geometry

#### Scenario: Sparse assembly avoids exhaustive pair booleans

- **WHEN** most selected solids' displaced world bounds are disjoint from the
  others' placed bounds
- **THEN** only bounds-overlapping pairs are evaluated by Boolean
  intersection, in the drop and lift sweeps alike

#### Scenario: Current keyframe controls assembled placement

- **WHEN** the assertion is run under two testing instants that place a solid
  first resting on its support and then apart from it beyond `max_drop`
- **THEN** the first instant passes and the second fails without the assertion
  accepting or setting a keyframe argument itself

#### Scenario: A bar supported at one end fails on torque

- **WHEN** a horizontal bar's only detected contact interface lies under one
  end, so no non-negative normal force distribution cancels the torque of its
  centre of mass about that patch
- **THEN** the assertion fails naming the bar with an unbalanced torque, even
  though the bar transitively reaches ground

#### Scenario: A bar supported at both ends passes

- **WHEN** the same bar gains a second grounded contact interface under its
  other end
- **THEN** the equilibrium program is feasible and the assertion passes

#### Scenario: An offset stack whose cumulative mass leaves the base fails

- **WHEN** each solid in a stack rests stably on the one below, but the
  combined centre of mass of the upper solids passes beyond the lowest
  interface's patch
- **THEN** the assertion fails naming the unbalanced solid(s), although every
  single interface would balance its immediate top solid alone

#### Scenario: A counterweighted assembly passes

- **WHEN** a solid's own centre of mass overhangs its support patch, but a
  counterweight resting on it restores a feasible force distribution over the
  detected contacts
- **THEN** the equilibrium program is feasible and the assertion passes

#### Scenario: A cantilevered pin held by a snug hole passes

- **WHEN** a horizontal pin cantilevers from a grounded block's snug hole, the
  drop detecting the hole's lower-wall contact and the lift detecting its
  upper-wall contact
- **THEN** the two interfaces form the force couple that balances the pin and
  the assertion passes without a `supports` declaration

#### Scenario: A tippy default-seeded solid fails on the virtual floor

- **WHEN** with `ground=None` a default-seeded solid's centre of mass lies
  beyond its own detected contact patch on the virtual floor
- **THEN** the assertion fails naming that solid instead of exempting it as a
  seed

#### Scenario: A stability margin rejects a boundary-exact balance

- **WHEN** an assembly balances only at the boundary of a contact patch and
  the assertion is called with a positive `stability_margin`
- **THEN** the shrunken interfaces make the equilibrium program infeasible and
  the assertion fails, while the same assembly passes at the default margin

### Requirement: Pairwise adjacency sweep

The system SHALL retain the deprecated
`assertNoPairwiseIntersections(node, volume_epsilon=0.0)` compatibility API.
It SHALL preserve its historical behavior of walking the assembled tree to
its leaves, checking every leaf pair, and using `volume_epsilon` to filter
flush-contact noise on mesh comparisons. As with the perturbation
assertions, `volume_epsilon` SHALL be ignored for a pair that routes to the B-rep engine,
and a warning SHALL be emitted when an epsilon was supplied and every pair the
sweep evaluated routed to the B-rep engine. Each call SHALL emit a standard deprecation
warning that points to `assertNoSolidInterference` and explains that the
replacement checks topmost rigid solids without a public overlap epsilon.
Current documentation SHALL NOT recommend the deprecated sweep for new tests.

#### Scenario: Existing caller keeps its historical verdict

- **WHEN** an existing project calls the deprecated sweep on an assembly where
  two mesh leaves overlap by more than its supplied epsilon
- **THEN** an `AssertionError` still names the offending leaf pair

#### Scenario: Caller receives migration guidance

- **WHEN** a test invokes `assertNoPairwiseIntersections`
- **THEN** an explicitly captured deprecation warning points to
  `assertNoSolidInterference` and states the topmost-rigid scope difference

#### Scenario: An all-B-rep sweep reports its ignored epsilon

- **WHEN** the deprecated sweep is given an epsilon and every leaf pair it
  evaluates has B-rep geometry
- **THEN** the epsilon is ignored and a warning says so, alongside the
  deprecation warning

### Requirement: Explicit whole-solid connectivity assertion

The system SHALL provide `assertNoDisconnectedSolids(node)` as an ordinary
`TestCase` assertion.

Starting from `node`, the assertion SHALL descend through non-rigid nodes and
SHALL stop at the first rigid node on each branch, so each selected node is one
printed solid. In a run on the B-rep engine, for a B-rep solid the
assertion SHALL count the solids in that node's B-rep geometry and require
exactly one. For a solid that has no B-rep geometry, or for every solid on the
mesh engine, it SHALL read that node's own built STL, split it without filtering to watertight
components, and require exactly one connected component. A rigid node passed
directly SHALL be its own only selected solid, and rigid ingredients inside a
selected solid SHALL NOT be checked independently.

The assertion SHALL NOT compose node or ancestor operations and SHALL NOT read
a world-framed mesh. Connected-component count is invariant under rigid
placement, so assembly placement, animation instant, and unresolved `$t`
expressions SHALL have no effect on its verdict.

On violation the assertion SHALL raise `AssertionError` naming the solid and
the number of bodies found, and MAY fail at the first disconnected solid.

The framework SHALL execute this assertion only when project test code calls
it. The test runner, builder, node base classes, and scaffold SHALL NOT
register, schedule, or invoke it automatically, and no declaration attribute,
mixin, decorator, or registry SHALL cause it to run.

#### Scenario: A declared integrity test passes

- **WHEN** a test method calls `assertNoDisconnectedSolids(self.node)` and every
  selected solid is one body
- **THEN** it passes as one ordinary counted test

#### Scenario: A declared integrity test fails

- **WHEN** a test method calls the assertion and a selected solid has three
  bodies
- **THEN** the test fails with an `AssertionError` naming that solid and the
  three bodies, and the run's summary counts the failure

#### Scenario: An undeclared contract does not run

- **WHEN** a project whose geometry is disconnected declares no test calling
  `assertNoDisconnectedSolids`
- **THEN** `machinome test` adds no integrity test to its count and reports no
  connectivity failure

#### Scenario: An animated solid is asserted like a static one

- **WHEN** the assertion runs over an assembly that drives a selected solid's
  placement with an operation holding `$t`
- **THEN** it reads that solid's own unplaced geometry, resolves no operation
  value, and reaches the same verdict at every animation instant

#### Scenario: Pieces inside a solid are permitted

- **WHEN** a `FusionNode` joins ingredients that are each several separated
  solids, and the fused solid is one body
- **THEN** the fusion passes and its ingredients are not checked independently

#### Scenario: The assertion is scoped to the node it is given

- **WHEN** the assertion is called on one subassembly of a larger model
- **THEN** only the solids within that subtree are selected and checked

#### Scenario: A B-rep solid is counted exactly

- **WHEN** the assertion runs on a B-rep solid whose geometry comprises two
  disjoint solids
- **THEN** it fails naming that solid and two bodies, established from the
  B-rep geometry rather than from a mesh split

#### Scenario: A mesh run counts bodies on the STL

- **WHEN** the assertion runs on a B-rep solid and the run's engine is `mesh`
- **THEN** the bodies are counted by splitting that solid's own STL and the
  B-rep geometry is not read

### Requirement: Connectivity assertions

The system SHALL provide two connectivity assertions:

- `assertJoined(node1, node2, min_weld_volume=0.0)` — the two nodes are
  exactly one body, so the two features are genuinely the same printed part.
  In a run on the B-rep engine, for two B-rep nodes this SHALL be
  established by fusing their shapes and requiring the fuse to yield exactly
  one solid; otherwise, and for every pair on the mesh engine, by
  requiring the union of their meshes to be exactly one connected component.
  `min_weld_volume` (mm³) additionally requires the volume they share to reach
  that value. Solids that only touch tangentially SHALL NOT count as joined.

- `assertNoDisconnectedSolids(node)` — every printed solid in the selected
  subtree is one connected body, specified above.

Neither SHALL be invoked by the framework; both run only when project test code
calls them.

`assertOneBody`, `assertBodyCount` and `assertNoDisconnectedParts` SHALL NOT be
provided. `assertBodyCount` expressed the removed `bodies` declaration's
mistake that a solid may legitimately be several disconnected pieces, and
`assertNoDisconnectedParts` swept leaves, holding a leaf to a contract that
belongs to the solid enclosing it.

On the mesh path, components SHALL be counted by splitting the union without
filtering to watertight components — a fragment that is itself closed still
counts as a body. Watertightness SHALL NOT be treated as evidence of
connectedness: a mesh of several disjoint closed shells is watertight, has
positive volume, and exports a valid STL. Both assertions SHALL count the
components of a mesh as the mesh holds them, without repairing it: no hole is
filled before or while counting, so a mesh that is not watertight is counted
with the components it has, and counting needs no package outside machinome's
core dependencies.

Connectivity is a property of geometry inside one solid, so `assertJoined`
SHALL place both nodes in the frame of their nearest enclosing rigid node,
composing operations up to that node and no further, on either path. It SHALL
NOT compose operations at or above the topmost rigid node, which are placement
of a whole body and cannot change whether two features within it meet.
Collision assertions are unaffected and continue to operate on world-space
geometry, because whether two separately placed parts clash is a world-framed,
time-dependent question.

Both nodes SHALL belong to the same solid. When two assembled nodes resolve to
different topmost rigid ancestors, `assertJoined` SHALL fail naming both nodes
and both solids, rather than comparing them: each would be placed at its own
part's origin, discarding the distance the assembly holds between the parts and
reporting two features that share nothing as welded. A node not linked into a
tree SHALL NOT be treated as evidence of a second solid, so plain mesh geometry
remains comparable.

The two assertions answer different questions and neither implies the other. A
solid can be one connected component while the two features the designer cared
about reach each other only by a detour through others; and no body count can
express a required weld volume.

#### Scenario: Features of two different parts are refused

- **WHEN** `assertJoined` runs on two nodes whose enclosing solids differ,
  however far apart the assembly holds those solids
- **THEN** the assertion fails naming both nodes and both solids, and no
  geometric comparison is made

#### Scenario: Tangential contact is not a join

- **WHEN** `assertJoined` runs on two solids that meet exactly on a face
  without overlapping
- **THEN** the assertion fails, because they are still two bodies

#### Scenario: A weld below the stated minimum

- **WHEN** two features overlap, but by less than `min_weld_volume`
- **THEN** the assertion fails naming the weld volume and the required one

#### Scenario: A one-body solid whose named pair is not joined

- **WHEN** `assertJoined` runs on two features of a fusion that is itself a
  single connected body, but which reach each other only through a third
  feature
- **THEN** the assertion fails, because those two alone are two bodies

#### Scenario: An animated part is asserted like a static one

- **WHEN** `assertJoined` runs on two features inside a solid whose enclosing
  assembly drives its placement
- **THEN** the assertion composes only the operations inside that solid and
  reaches the same verdict at every animation instant

#### Scenario: The removed assertions are gone

- **WHEN** a test calls `assertOneBody`, `assertBodyCount` or
  `assertNoDisconnectedParts`
- **THEN** the attribute does not exist on the test case

#### Scenario: Two B-rep features are joined by their fuse

- **WHEN** `assertJoined` runs on two overlapping B-rep features of one solid
- **THEN** the verdict comes from fusing their shapes and finding one solid,
  and the weld volume from their B-rep intersection

#### Scenario: A mesh run welds on meshes

- **WHEN** `assertJoined` is called on two B-rep features and the run's
  engine is `mesh`
- **THEN** the verdict comes from the union of their meshes and neither
  shape is fused

#### Scenario: An open mesh is counted without a repair

- **WHEN** `assertNoDisconnectedSolids` runs on a solid whose STL is not
  watertight, such as an `StlNode` declaring `require_watertight = False`,
  in an environment where no package outside machinome's declared
  dependencies can be imported (trimesh's optional graph library `networkx`
  among them)
- **THEN** a solid of one connected body passes and a solid of two fails
  naming two bodies, the same verdicts as where that package is installed,
  and no import error is raised

### Requirement: Animation-instant decorators

The system SHALL provide `@testing_instant(instant)` and
`@testing_steps(steps, start=0, end=1)` setting `testing_instants` on a test
method; the runner executes the method once per instant with the keyframe
set. `testing_steps` requires `steps >= 2` and forces the final instant to
exactly `end`. An instant is handed to `set_keyframe` unchanged, so it means
what the tested root's time base says: a fraction of the timeline for a root
declaring none, and seconds for a root declaring `Time(loop=...)`. The
decorators' defaults do not change with the declaration; a test over a
declared root states the span it sweeps in seconds.

#### Scenario: Sweeping a rotation

- **WHEN** a method is decorated `@testing_steps(10)`
- **THEN** it runs at 10 evenly spaced instants from 0 to 1 inclusive

#### Scenario: Sweeping seconds under a declared time base

- **WHEN** a test over a root declaring `Time(loop=43200)` is decorated
  `@testing_steps(48, end=1.5)`
- **THEN** it runs at 48 instants from 0 to 1.5 seconds inclusive, and the
  root reads `time` as those seconds

### Requirement: Broad-phase completeness

The conservative bounds and the spatial index that emits candidate pairs SHALL
be complete: for any placement of any two solids whose exact Boolean
intersection is non-empty, the spatial index SHALL emit that pair. A bound
SHALL enclose its solid's placed geometry expressed in the frame the index
took it in — the world frame, or the INDEXING FRAME the index chose — under
any composed world matrix, and bounds that touch without overlapping SHALL be
treated as a candidate rather than culled.

The index MAY take its bounds in an indexing frame other than the world frame.
A bound in an indexing frame `F` is the axis-aligned box of a solid's local
bounds' eight corners under `inv(F)` composed with the solid's world matrix. A
bound taken in an indexing frame MAY be enlarged by a fixed absolute margin
absorbing the arithmetic of the frame change, and remains a superset of the
solid's placed geometry in that frame. Enlargement SHALL only add candidate
pairs, never remove one, so a pair whose bounds meet or touch in that frame —
including two solids in exact flush contact, whose intersection is non-empty
with zero volume — SHALL still be emitted. A bound taken on world axes SHALL
NOT be enlarged, so an index that chooses the world frame produces exactly the
bounds it produces with no indexing frame at all.
Completeness is preserved in any invertible frame, because such a frame
carries each solid inside its own transformed bound and preserves
intersection: two solids whose bounds are disjoint in ONE common frame cannot
share material in any frame. The choice of frame SHALL therefore be capable of
changing only WHICH candidate pairs are emitted and in what order, and SHALL
NOT change any assertion's verdict, message, or epsilon semantics.

Where an indexing frame is chosen, it SHALL be chosen by a deterministic rule
from a bounded candidate set: the world frame, and the placement frames of a
bounded number of the largest selected solids measured by their own local
bounds. The rule SHALL score each candidate by a cheap frame-comparable
measure of the bounds it would actually hand the sweep, enlargement included,
SHALL resolve ties to the earliest candidate with the world frame first, and
SHALL fall back to the world frame
for any candidate whose frame cannot be inverted or whose bounds are not
finite. The same selected solids in the same placements SHALL therefore choose
the same frame and emit the same ordered candidate pairs on every run. The
number of candidate frames, the scoring measure and the enlargement margin are
internal tuning values and SHALL NOT be exposed as an assertion argument,
flag, or environment variable.

Completeness SHALL be established by framework tests rather than by a runtime
cross-check inside an assertion, so that a project's assertion cost is not
charged for re-verifying framework code.

#### Scenario: Index agrees with exhaustive comparison

- **WHEN** framework tests evaluate an enumerated set of placements covering
  separation, face, edge and vertex contact, overlap, containment, coincident
  bounds, single-axis separation, zero-extent bounds, and rotation, together
  with an exhaustive lattice of placements at fixed offsets
- **THEN** every pair whose exact intersection is non-empty appears in the
  spatial index's emitted candidates, compared against exhaustive
  `N * (N - 1) / 2` evaluation

#### Scenario: Completeness holds in the chosen indexing frame

- **WHEN** the same enumerated boundary table and exhaustive lattice are
  indexed through the whole-assembly assertion's own index, which has chosen
  an indexing frame
- **THEN** every pair whose exact intersection is non-empty still appears in
  the emitted candidates, compared against the same exhaustive evaluation

#### Scenario: Rotated placement stays enclosed

- **WHEN** a solid is placed by a world matrix that rotates it
- **THEN** its conservative world bound encloses the rotated geometry, being a
  superset of the true placed footprint rather than the untransformed box

#### Scenario: A bound in an indexing frame stays enclosed

- **WHEN** a solid's bound is taken in an indexing frame that is not the world
  frame
- **THEN** that bound encloses the solid's placed geometry expressed in that
  same frame, being a superset of its true footprint there

#### Scenario: A common rigid turn does not cost candidates

- **WHEN** an assembly whose largest solid is axis-aligned and whose solids
  are separated by gaps far exceeding the enlargement margin is indexed, and
  then every one of its solids is placed by one additional common rigid turn
  and indexed again
- **THEN** the turned assembly's index, having chosen the largest solid's
  frame, emits exactly the candidate pairs the un-turned assembly's world-axis
  index emitted, while a world-axis index of the turned assembly emits further
  pairs whose solids never meet

#### Scenario: Flush contact under a common turn stays a candidate

- **WHEN** an assembly containing an axis-aligned face-contact pair and an
  axis-aligned edge-contact pair is placed by one common rigid turn applied to
  every solid, and indexed in a frame that is not the world frame
- **THEN** both pairs are emitted as candidates, the arithmetic of the frame
  change having been absorbed by the enlargement rather than separating bounds
  that touch

#### Scenario: The frame choice is deterministic

- **WHEN** the same selected solids in the same placements are indexed twice
  in one run
- **THEN** the same indexing frame is chosen and the same candidate pairs are
  emitted in the same order

#### Scenario: The frame choice never changes a verdict

- **WHEN** an assembly is verified through the chosen-frame index and through
  a world-axis index of the same placements
- **THEN** both reach the same verdict with the same message, differing only
  in how many candidate pairs were settled by a Boolean

#### Scenario: Gravity support keeps its world bounds

- **WHEN** the gravity support assertion computes its gravity extents,
  grounded seeds, virtual floor and directed drop candidates
- **THEN** it reads bounds taken on world axes, so that a projection along the
  world gravity vector remains meaningful, and no indexing frame is applied to
  them

### Requirement: An intersection verdict is computed once per run

The shared `(is_empty, volume)` helper SHALL answer from a per-run cache when
it is asked a comparison it has already decided, and SHALL compute a verdict
only for a comparison it has not.

A comparison's cache key SHALL identify everything the verdict depends on and
nothing else:

- the identity of each compared solid's geometry. A rigid solid has the
  identity the per-artifact caches already use, so a rebuilt part is a
  different key rather than a stale hit. A stock flexible leaf has its STATE:
  its technology, its defining module, the content of its tracked sources,
  its full structural identity, its exact bound values and a full digest of
  its serialized shape specification;
- the pair's RELATIVE placement — one node's composed world matrix inverted
  and applied to the other's — QUANTISED to the run's placement quantum;
- the run's placement quantum itself, so entries made under two different
  quanta in one process can never serve one another;
- the evaluation path taken (`brep`, `mesh`, or the `.mesh` fallback), so a
  pair is never served a B-rep answer from a mesh entry or the reverse.

The relative placement is sufficient because intersection emptiness and volume
are invariant under a common rigid transform: two solids moved together share
exactly the volume they shared before. A repeated key is therefore provably
the same verdict, and reusing it SHALL NOT change any assertion's outcome,
message, or epsilon semantics. This is a recomputation shortcut of the same
kind as the AABB broad phase, not a new tolerance on any assertion.

The quantised placement SHALL be built from the INTEGER cell indices of the
relative matrix — each entry divided by the quantum and rounded to the nearest
integer — and SHALL NOT be built from rounded floating-point values, so that
`-0.0` and `0.0` fall in one cell and two placements are one question exactly
when their integers are equal. A quantum of `0` SHALL restore the exact bytes
of the relative matrix as the placement term, keying the memo precisely as it
was keyed before the quantum existed. A relative matrix carrying a non-finite
entry SHALL yield no key, and its comparison SHALL be computed as an
uncacheable one.

Quantisation SHALL merge only placements that are indistinguishable at the
scale the run models: two relative matrices sharing a cell differ per entry by
less than the quantum `q`, so for a part of extent `L` from its own origin
every point of one solid in the other's frame moves by at most `3qL + √3 q`.
At the default quantum that bound is nanometres at metre scale. The failure
direction SHALL be a miss: two placements that straddle a cell boundary key
differently and are recomputed, exactly as they are today, so quantisation can
only add cache hits and never widens a verdict at a boundary.

Quantisation SHALL apply ONLY to the verdict key. The geometry a comparison is
handed SHALL still be placed by its own exact matrix, the B-rep placement and
bounding-box caches SHALL keep their exact keys, and the world-AABB broad phase
SHALL keep reading the real matrices.

The cache SHALL be keyed independently of which assertion asked, so the
animation sweep, the pairwise sweep, the whole-assembly interference
assertion and the perturbation assertions share one another's answers for the
same pair in the same relative placement.

A flexible leaf's identity SHALL be taken from the same evaluation that
supplies the geometry being compared. Two comparisons SHALL therefore share a
key only when their flexible geometry is the same geometry, in the same
relative placement. That is why a flexible part at a new binding is a new
question, and a flexible part at a binding already asked is not.

A node whose geometry has no stable identity SHALL NOT be cached, and its
comparisons SHALL be computed exactly as they are today. Such nodes are: a
test double exposing only `.mesh`; a flexible leaf whose class overrides the
stock evaluation seam the comparison reads (`base_mesh` on the mesh path,
`shape` on the B-rep path); and a flexible leaf whose tracked sources cannot
be read.

Beneath this per-run cache, the verdict store of "A decided verdict is kept
between runs of a project" MAY serve a comparison the run has not yet decided.

#### Scenario: A repeated comparison is not recomputed

- **WHEN** an assertion compares the same two solids in the same relative
  placement a second time within one run
- **THEN** the verdict returned equals the first verdict exactly, and no
  boolean is run by either engine

#### Scenario: A moved pair is recomputed

- **WHEN** two solids are compared, then one is placed differently relative
  to the other, and they are compared again
- **THEN** the second comparison runs its boolean and returns the verdict for
  the new placement

#### Scenario: A pair moved together is not recomputed

- **WHEN** two solids are compared, then BOTH are placed by the same
  additional rigid transform and compared again
- **THEN** the verdict is served from the cache and equals the first verdict

#### Scenario: A pair carried together through a parent is not recomputed

- **WHEN** two solids are compared, then both are carried by the same parent
  rotation composed so that their relative matrix differs from the first by
  float noise far below the run's placement quantum, and they are compared
  again
- **THEN** the verdict is served from the cache and no boolean is run

#### Scenario: A pair displaced by more than the quantum is recomputed

- **WHEN** two solids are compared, then one is displaced relative to the
  other by more than the run's placement quantum, and they are compared again
- **THEN** the second comparison runs its boolean and returns the verdict for
  the new placement

#### Scenario: A zero quantum restores the exact key

- **WHEN** a run's placement quantum is `0` and two solids are compared, then
  carried together so that their relative matrix differs only by float noise,
  and compared again
- **THEN** the second comparison runs its boolean, as it does under the
  exact-bytes key

#### Scenario: Signed zero does not split a cell

- **WHEN** two comparisons of the same pair produce relative matrices whose
  corresponding entries are `-0.0` and `0.0`, with a nonzero quantum
- **THEN** the second comparison is served from the cache

#### Scenario: The B-rep engine quantises too

- **WHEN** a B-rep run compares a pair of B-rep solids twice at relative
  placements that differ by less than the placement quantum
- **THEN** the second comparison is served from the cache and no B-rep Boolean
  is run

#### Scenario: A rebuilt part invalidates its entries

- **WHEN** a solid's geometry file is rebuilt and a comparison that involved
  it is repeated
- **THEN** the comparison is recomputed against the new geometry

#### Scenario: Flush contact keeps its verdict through the cache

- **WHEN** a flush abutment that reports non-empty with exactly 0.0 mm³ is
  compared twice
- **THEN** both comparisons report non-empty with 0.0 mm³, and the strict
  `volume_epsilon=0` default still reports the foul

#### Scenario: A flexible pair at one binding is not recomputed

- **WHEN** a stock flexible leaf is compared with a part, then compared again
  in the same run at the same binding and the same relative placement
- **THEN** the second comparison is served from the cache, no boolean is run,
  and its verdict equals the first

#### Scenario: A flexible pair at a new binding is recomputed

- **WHEN** a stock flexible leaf is compared with a part, then rebound to
  different port values and compared again at the same relative placement
- **THEN** the second comparison runs its boolean and returns the verdict for
  the new geometry

#### Scenario: A flexible leaf with a custom evaluation seam is not cached

- **WHEN** a comparison involves a flexible leaf whose class overrides
  `base_mesh` (mesh path) or `shape` (B-rep path)
- **THEN** the comparison is computed as it is today, and no cache entry
  serves a later comparison in its place

#### Scenario: A node without stable geometry identity is not cached

- **WHEN** a comparison involves a node exposing only `.mesh`
- **THEN** the comparison is computed as it is today and no cache entry
  serves a later comparison in its place

#### Scenario: The placed geometry is not quantised

- **WHEN** the same solid is compared at two relative placements differing by
  less than the placement quantum
- **THEN** each comparison that runs is handed geometry placed by its own
  exact matrix, and the B-rep placement cache keys those placements on their
  exact matrix bytes

### Requirement: Broad-phase work adapts to sparse orientation without changing candidates or order

For a set of conservative world AABBs, the spatial index SHALL estimate active-interval pressure on X, Y, and Z in bounded `O(N log N)` work and SHALL use the least-pressure axis for candidate discovery, tie-breaking X then Y then Z. Touching, degenerate, coincident, contained, and rotated conservative bounds SHALL retain the inclusive overlap semantics of the existing X sweep.

The emitted candidate set and order SHALL equal the existing X-axis sweep: each pair is canonicalized by input index, and accepted pairs are ordered by current-X-order rank then active-X-order rank. The implementation MAY buffer sparse accepted candidates only up to a finite internal limit. If that limit is reached, it SHALL discard the adaptive result and stream the existing X sweep so a dense true-overlap case does not retain `O(N²)` pair memory. Every emitted candidate SHALL still reach the selected narrow phase; the adaptive index SHALL NOT decide geometry or change B-rep/mesh routing.

#### Scenario: Unfavourable X orientation uses a sparse axis

- **WHEN** 1,024 disjoint boxes overlap along X but are separated along Y or Z
- **THEN** the index chooses a lower-pressure axis, emits no candidates, and does not construct or scan all `N * (N - 1) / 2` pairs

#### Scenario: Candidates and order match the current sweep

- **WHEN** adversarial and randomized bound sets include touching, zero extent, containment, coincidence, rotation, and input permutations
- **THEN** the adaptive path emits exactly the same canonical pairs in the same order as the current X sweep, and that set includes every exhaustive AABB overlap

#### Scenario: Dense candidates fall back to streaming

- **WHEN** true AABB overlaps fill the bounded candidate buffer
- **THEN** the index streams the current X sweep with bounded auxiliary memory and preserves its candidate order

### Requirement: Static-equilibrium storage is sparse and mathematically equivalent

The static-equilibrium phase of `assertAssemblySupported` SHALL express the same deterministic linear program required by the whole-assembly gravity support contract using sparse equality-matrix storage. It SHALL preserve variable and row order, targets, per-row tolerances, bounds, objective, HiGHS method, and elastic-slack interpretation. When several contributions address one cell, the coefficient builder SHALL accumulate them in the same nested-loop order as the current dense `+=` formulation before emitting one sparse value; it SHALL NOT delegate duplicate floating additions to an order-changing sparse coalescer. It SHALL use sparse slack identity blocks and SHALL NOT allocate a dense `rows × variables` coefficient matrix or dense `rows × rows` identity blocks.

For an equilibrium system, sparse storage SHALL produce the same feasibility result, optimized slack within the existing numerical contract, ordered body diagnostics, and force-versus-torque classification as the dense formulation. Memory required to construct the program SHALL scale with stored non-zero coefficients plus its row and column vectors, rather than with the square of free-body count solely because of slack identities.

#### Scenario: Existing statics verdicts are unchanged

- **WHEN** every existing balanced, unbalanced, counterweighted, cantilevered, declared-support, margin, and deterministic-repeat fixture is solved through sparse input
- **THEN** it produces the same pass/fail result and ordered diagnostic classification as the characterized dense formulation

#### Scenario: Duplicate contributions accumulate identically

- **WHEN** multiple contacts or declared-wrench terms contribute to the same matrix cell
- **THEN** the sparse coefficient equals the dense formulation's repeated `+=` result

#### Scenario: Near-tolerance diagnostics agree

- **WHEN** a generated small system places force or torque slack on either side of an existing tolerance boundary
- **THEN** sparse and dense reference formulations classify each body and balance kind identically

#### Scenario: A large sparse system allocates no dense slack blocks

- **WHEN** a representative system has 1,000 free bodies and sparse contacts
- **THEN** program construction uses sparse coefficient and identity structures, with no allocation proportional to `576 * F²` bytes for the two slack identities

### Requirement: A skipped test is not a failure

A test that declares itself inapplicable — by calling `skipTest(reason)` in
the test method or in its `setUp`, by raising the skip exception from its
test case's `setUpClass` or any other way, or by carrying `unittest`'s skip
decoration on the test method or on the whole test class — SHALL be reported
as SKIPPED: neither passed nor failed, named with its reason, counted in the
summary's own skipped count, and unable on its own to make the run exit 1.

A skipped test SHALL be distinguishable from a passing and from a failing one
by the words the runner writes, not by colour alone, so a run captured to a
log or a pipe still says which tests were skipped.

The unit of a skip is the INSTANT at which it was declared. Under an
animation-instant decorator, a method runs once per declared instant, and an
instant that declares itself skipped SHALL be skipped alone: the remaining
instants still run, and the method's verdict follows them. A method whose
every instant skipped SHALL be reported as one skipped test; a method some of
whose instants skipped and whose remaining instants all passed SHALL be
reported as passed, saying how many instants it skipped.

When a test class is decorated as skipped, no test method of that class SHALL
run, and the class's own set-up SHALL NOT run either; each of its test methods
is counted once as skipped. When a test class's `setUpClass` raises the skip
exception, no test method of that class SHALL run either, and each of its
test methods is counted once as skipped with the exception's reason, exactly
as for the decoration.

A skip SHALL NOT replace the report of a real failure: when one instant of a
method fails and another skips, the run reports the failure, with the failing
instant's traceback.

`--failfast` SHALL NOT stop on a skip, at either the instant or the test
level, because a skip is not a failure.

#### Scenario: A test that skips itself

- **WHEN** a test method calls `skipTest('no B-rep engine here')` and every
  other test passes
- **THEN** the run names that test as skipped with its reason, counts it as
  neither passed nor failed, reports one skipped test in the summary, and
  exits 0

#### Scenario: A skip at one instant of a sweep

- **WHEN** a method decorated to run at several instants skips itself at one
  of them and passes at the others
- **THEN** the remaining instants still run, the method is reported as passed
  saying one instant was skipped, and the run exits 0

#### Scenario: Every instant of a sweep skips

- **WHEN** a method decorated to run at several instants skips itself at
  every instant
- **THEN** the method is reported as one skipped test, not as several

#### Scenario: A skip does not hide a failure in the same method

- **WHEN** a method fails at one instant and skips at a later one
- **THEN** the method is reported as failed, with the traceback of the
  failing instant and not of the skip, and the run exits 1

#### Scenario: A whole test class declared skipped

- **WHEN** a companion test class carries `unittest`'s skip decoration
- **THEN** none of its test method bodies runs, its class set-up does not
  run, each of its test methods is counted once as skipped, and the run
  exits 0

#### Scenario: A skip declared in class set-up

- **WHEN** a companion test class's `setUpClass` raises the skip exception
  with a reason, and it has two test methods
- **THEN** neither method body runs, each is counted once as skipped with
  that reason, the run continues with the next test case, and exits 0

#### Scenario: A skip declared in set-up

- **WHEN** a test case's `setUp` calls `skipTest(reason)` before a test method
  runs
- **THEN** that method is reported as skipped with the reason, counted once,
  no instant of it runs, and the run continues with the next test and exits 0

#### Scenario: A skipped test in a log without colour

- **WHEN** a run whose output is captured to a file skips a test
- **THEN** the captured text says that test was skipped and gives its reason,
  without depending on colour

### Requirement: An expected failure is honoured and an unexpected success fails the run

A test method marked as expected to fail — `unittest`'s expected-failure
decoration — SHALL be reported as an EXPECTED FAILURE when it raises: neither
passed nor failed, counted in the summary's own expected-failure count,
unable on its own to make the run exit 1, and printed without the traceback a
real failure prints, because that failure is the declared outcome.

A test method marked as expected to fail that does NOT raise SHALL be
reported as an UNEXPECTED SUCCESS, counted in the summary's own
unexpected-success count, and SHALL make the run exit 1 — the marking is now
wrong, and a run must not stay green over a statement about the machine that
is no longer true.

Expectation is a property of the METHOD, not of an instant. A method marked
as expected to fail that is also decorated to run at several instants is an
expected failure when at least one of its instants raises, and an unexpected
success when none does; the run over the remaining instants is not abandoned
by the first raise.

A skip SHALL take precedence over the expectation: a method marked as
expected to fail whose every instant skipped is reported as skipped, not as
an expected failure and not as an unexpected success, which is what
`unittest` itself reports.

`--failfast` SHALL NOT stop on an expected failure, and SHALL stop on an
unexpected success, which is a failure of the run.

#### Scenario: A test expected to fail, that fails

- **WHEN** a test method marked as expected to fail raises an assertion error
- **THEN** the run names it an expected failure, prints no traceback for it,
  counts it as neither passed nor failed, reports one expected failure in the
  summary, and exits 0

#### Scenario: A test expected to fail, that passes

- **WHEN** a test method marked as expected to fail completes without raising
- **THEN** the run names it an unexpected success, reports one unexpected
  success in the summary, and exits 1

#### Scenario: A sweep expected to fail that raises at one instant

- **WHEN** a method marked as expected to fail is decorated to run at several
  instants and raises at one of them
- **THEN** every instant runs, the method is reported as one expected
  failure, and the run exits 0

#### Scenario: A sweep expected to fail that passes at every instant

- **WHEN** a method marked as expected to fail is decorated to run at several
  instants and raises at none of them
- **THEN** the method is reported as one unexpected success and the run
  exits 1

#### Scenario: A test expected to fail that skips instead

- **WHEN** a test method marked as expected to fail skips itself at every
  instant
- **THEN** it is reported as skipped, not as an expected failure and not as
  an unexpected success, and the run exits 0

#### Scenario: Failfast and an unexpected success

- **WHEN** `--failfast` is given and a test marked as expected to fail passes
- **THEN** the run stops there and exits 1

### Requirement: A decided verdict is kept between runs of a project

When a run's comparison policy has the verdict store on and the project under
test has a resolvable build root, the shared `(is_empty, volume)` helper SHALL
keep every verdict it computes in a verdict store, the directory `.verdicts` at
the top of that build root. A LATER process asking the same question of the
same state SHALL be served that verdict without running a boolean. The store
SHALL be consulted only for a comparison the run's own per-run cache has not
already decided. A process with no resolvable project build root SHALL keep no
store and SHALL behave as it does without one.

A project SHALL have one store. Every declared model of the project SHALL
share it, whether a run tests one model or every model with `--all`: a
verdict kept by a run of one declared model SHALL be served to a run of
another declared model of the same project that asks the same question.

A question kept across runs SHALL be identified by state, never by location or
time:

- a rigid solid by the CONTENT of the artifact its compared geometry was read
  from: its `.brep` artifact on the B-rep path, its mesh artifact on the
  mesh path. An artifact rewritten with identical content is still the same
  question, and so is a project moved or copied together with its build
  directory. An artifact whose content changed is a different question even
  when its modification time and size are unchanged;
- a flexible leaf by its state, as the per-run cache identifies it;
- the evaluation path, the run's placement quantum and the quantised relative
  placement, exactly as the per-run cache identifies them.

No filesystem path and no timestamp SHALL be part of what identifies a kept
question. Every kept verdict SHALL also be bound to the framework's own source
code, to the installed versions of the geometry kernels and the flexible
evaluator on the verdict path, and to the platform. A verdict kept under any
other framework source, kernel or evaluator version, or platform SHALL NOT be
served.

A verdict decided on the mesh path SHALL also be bound to the identity,
name and version, that the mesh engine resolved for the process reports of
itself; a verdict decided on the B-rep path SHALL NOT be bound to the mesh
engine. A mesh question whose mesh engine cannot be resolved, or reports no
version, SHALL be computed without being kept or served. What binds every
verdict SHALL be computed without importing a kernel; only a mesh
question SHALL ask the mesh engine for its identity.

The store SHALL hold the kernel's raw verdict (emptiness, volume, and whether
the B-rep engine produced it) and no geometry. The run's volume epsilon SHALL
be applied after a kept verdict is read, exactly as after a per-run hit. A
served verdict SHALL therefore be identical to the verdict the kernel produced
for the same question, including flush contact's non-empty 0.0 mm³, and SHALL
NOT change any assertion's outcome, message or epsilon semantics. This is a
recomputation shortcut of the same kind as the per-run cache, not a tolerance.

The store SHALL NOT keep a verdict:

- for a comparison the per-run cache does not cache: a node without a stable
  identity, or a relative placement with a non-finite entry;
- for a comparison whose computation raised;
- for a solid whose artifact changed after its geometry was read.

Such comparisons SHALL be computed exactly as they are without the store.

The store SHALL never make a run fail and SHALL never print. A store that is
corrupt, truncated, written under another framework or kernel version,
unreadable or unwritable SHALL be ignored, and the run SHALL compute whatever
it cannot serve, with the output and exit status it has without a store.

Two runs of one project in progress at once SHALL both complete without
error, and a later run SHALL be served the verdicts either of them kept. A
run whose reading of the store overlaps one reorganisation of it by another
process SHALL still be served every verdict the store held when that run
began, other than a verdict that reorganisation discards under the store's
bound.

The store SHALL be bounded by a fixed internal number of verdicts. When full,
it SHALL discard first the verdicts kept under another framework source,
kernel or evaluator version or platform, and then the verdicts least recently
used. The bound SHALL NOT be exposed as a flag or an environment variable.
Deleting the store SHALL always be safe: the next run SHALL compute what it
is no longer served, and SHALL reach the same verdicts.

Keeping the store SHALL require neither the mesh engine nor the B-rep
stack. A run that does not import them without the store SHALL NOT import them
with it.

#### Scenario: A second run is served from the store

- **WHEN** a project is tested, and then tested again by a new process with
  nothing changed
- **THEN** the second run runs no boolean for any comparison the first run
  decided, and reports the same outcome for every test

#### Scenario: An artifact rewritten with identical content is still served

- **WHEN** between two runs a solid's artifact is replaced by a file with
  identical content, under a new modification time
- **THEN** the second run serves that solid's comparisons from the store

#### Scenario: A moved project is still served

- **WHEN** a project directory is moved together with its build directory
  between two runs
- **THEN** the second run, in the new location, serves its comparisons from
  the store

#### Scenario: A content change under a preserved timestamp is recomputed

- **WHEN** between two runs a solid's artifact content changes while its
  modification time and size are restored to their previous values
- **THEN** every comparison involving that solid is recomputed, and its
  verdict is the one for the new content

#### Scenario: A framework or kernel change invalidates kept verdicts

- **WHEN** the framework's source code, or the installed version of a kernel
  or evaluator on the verdict path, differs from the one under which a
  verdict was kept
- **THEN** that verdict is not served and the comparison is computed

#### Scenario: A mesh engine upgrade invalidates mesh verdicts only

- **WHEN** a project's store holds mesh and B-rep verdicts kept under one
  version of the mesh engine, and a later run's mesh engine reports another
  version, everything else unchanged
- **THEN** the later run computes every mesh comparison again and is served
  every B-rep one

#### Scenario: A flexible pair is served at an equal state and recomputed at another

- **WHEN** a flexible leaf is compared with a part at one binding in one run,
  and a later run compares them at the same binding and relative placement
  and then at a different binding
- **THEN** the later run serves the equal binding from the store and computes
  the different binding

#### Scenario: A different placement quantum is a different question

- **WHEN** a verdict is kept under one placement quantum, and a later run asks
  the same pair under another quantum whose quantised relative placement
  coincides with the kept one
- **THEN** the kept verdict is not served

#### Scenario: Uncacheable comparisons are never kept

- **WHEN** a run compares a node exposing only `.mesh`, a pair whose relative
  placement has a non-finite entry, or a pair whose computation raises
- **THEN** nothing is kept for them, and a later run computes them again

#### Scenario: A flush contact survives the store

- **WHEN** a flush abutment that reports non-empty with exactly 0.0 mm³ is
  decided in one run and asked again in a later run
- **THEN** the later run reports non-empty with 0.0 mm³, and the strict
  `volume_epsilon=0` default still reports the foul

#### Scenario: A corrupt store is ignored

- **WHEN** the store holds a truncated, garbled or foreign file, or the store
  location cannot be written
- **THEN** the run completes with the verdicts, output and exit status it has
  without a store, and nothing from the store raises

#### Scenario: Two concurrent runs keep both their verdicts

- **WHEN** two processes testing one project keep verdicts in the store at
  the same time
- **THEN** neither fails, and a later run is served every verdict either of
  them decided

#### Scenario: A run that starts while the store is reorganised is still served

- **WHEN** a run begins reading a store within its bound while another
  process is merging the store's files and removing the ones it merged
- **THEN** the run is served every verdict the store held when it began, and
  neither process fails

#### Scenario: An interrupted run leaves a readable store

- **WHEN** a run is killed while it keeps verdicts
- **THEN** the next run reads the store without error, computes what it
  cannot serve, and reaches the same verdicts

#### Scenario: No project build root, no store

- **WHEN** assertions run in a process that has no resolvable project build
  root
- **THEN** no store is created, and comparisons are cached within the run
  only

#### Scenario: Declared models of one project share one store

- **WHEN** a run of one declared model keeps a verdict, and a later run of
  another declared model of the same project asks the same question, of two
  parts both models build identically at the same relative placement
- **THEN** the later run is served that verdict without running a boolean,
  whether each run tests one model or every model with `--all`

#### Scenario: A mesh run of a B-rep project still never reaches the B-rep stack

- **WHEN** an all-B-rep project whose build is current is tested on the
  mesh engine, in a fresh interpreter, with the store on
- **THEN** the test framework imports no `cadquery`, and reads no node's
  `shape()`

#### Scenario: An all-B-rep project keeps its store without the mesh engine

- **WHEN** an all-B-rep project is tested twice, with the store on, on a
  machine where the mesh engine is absent, neither `manifold3d` nor
  `machinome.engine.mesh` being importable
- **THEN** both runs complete as they do without the store, the second is
  served from it, and neither asks for the mesh engine

### Requirement: A B-rep placement is computed once per shape and matrix

On the B-rep path, the placed shape and the local bounding box a comparison needs SHALL be reused by their exact identities, in the same spirit as the per-STL mesh-solid cache. A placement SHALL be computed once per `(shape identity, exact matrix bytes)` while its cache entry is retained. Placed-shape retention SHALL be access ordered and limited to a finite internal number of entries. A hit SHALL reuse its placed shape; insertion beyond the limit SHALL dispose the least-recently-used cache entry. A later lookup for an evicted placement SHALL recompute it exactly and MAY retain it under the same bound, even if another caller still holds the previously returned placed object.

Placement caching and eviction SHALL NOT change the geometry or verdict any comparison sees: a cached or recomputed placed shape SHALL be the shape the kernel produces for that exact matrix, no tolerance or rounding SHALL enter the key, and a shape rebuilt under a new identity SHALL NOT be served a placement built from the old one. A shape with no stable identity SHALL remain uncached. Local bounding-box caching SHALL remain tied to current shape identity and disposed when that identity is replaced.

The B-rep memo module `machinome.brep_cache` SHALL own the bounded cache. A fresh build/develop process SHALL begin empty and disposal of that process SHALL dispose its cache. The test manager SHALL clear run caches when establishing a new comparison run. Direct in-process callers MAY share only the current interpreter's bounded cache and internal isolation tests SHALL be able to reset it.

#### Scenario: One retained placement serves repeated comparisons

- **WHEN** the same solid is placed by the same matrix for several comparisons while its entry remains in the working set
- **THEN** the placement is constructed once and the later comparisons reuse it

#### Scenario: A different placement is constructed

- **WHEN** the same solid is placed by a different exact matrix
- **THEN** a placement for that matrix is constructed and used

#### Scenario: A long changing trajectory plateaus

- **WHEN** one shape is placed at more distinct transforms than the internal limit
- **THEN** retained placed-shape entries never exceed the limit and old entries are disposed in least-recently-used order

#### Scenario: An evicted placement recomputes without changing verdict

- **WHEN** a transform is requested after its placement entry was evicted
- **THEN** the exact transform is recomputed and every Boolean result equals an uncached evaluation at that matrix

#### Scenario: A useful working set still hits

- **WHEN** a long run cycles among fewer distinct shape/matrix keys than the internal limit
- **THEN** each placement is constructed once after warm-up and later requests hit the bounded cache

### Requirement: An empty B-rep common contradicted by strict shared interior is refused

When a B-rep intersection Boolean reports no solids, the system SHALL refuse that result as a clearance verdict if an independent native section and zero-tolerance solid classifiers find one point classified inside both operands and demonstrably separated from every boundary face by more than that face's native tolerance, whose six neighbours at half its smaller distance to the two solids' faces, along ±x, ±y and ±z, the same classifiers also find inside both. A point unresolved at the boundary SHALL NOT count as a contradiction, and neither SHALL a point that any of those neighbours puts outside either solid, nor a point whose nearest boundary point in either solid lies inside a face or a two-faced edge and shows it outside that solid or within that face's native tolerance. The system SHALL NOT infer an overlap volume from that point, a section curve alone, or a mesh result. The same behavior SHALL apply to direct `machinome.engine.brep.intersect_shapes` calls, which the `brep-engine` capability specifies, and to B-rep test assertions, which reach that same operation through the B-rep engine seam. A finite search with no resolved witness SHALL retain the prior Boolean verdict, without claiming universal certification of its emptiness.

#### Scenario: Curta sphere/frame false-empty
- **WHEN** the unchanged Curta Type I positioning sphere and native frame are compared at the documented outer radial position and either 0.2 mm axial perturbation, where the B-rep engine's common is empty but a point is reliably inside both solids beyond their native face tolerances
- **THEN** the B-rep comparison refuses the inconsistent empty result instead of reporting clearance or manufacturing a positive volume

#### Scenario: Curta planar carry-guide contact
- **WHEN** a candidate lies within the native face tolerance of both opposed carry-slider and guide contact faces despite zero-tolerance classifiers reporting IN
- **THEN** that candidate does not contradict the empty common, and the finite search continues without an overlap waiver

#### Scenario: OpenAstroMount bearing seat
- **WHEN** OpenAstroMount's F206 housing and UC206 insert, which meet on two concentric spheres of radius 31 mm, are compared at a right ascension pose where the insert's classifier reports IN at one candidate 0.1357 mm outside its sphere and OUT at that candidate's neighbours
- **THEN** that candidate does not contradict the empty common, and the comparison returns the empty common as clearance

#### Scenario: Wall clock 02's weight shell on its screw
- **WHEN** wall clock 02's weight shell and its screw, which touch, are compared and the B-rep common is empty
- **THEN** the comparison returns the empty common as clearance without consulting the shell's classifier at any stencil point, each point the screw holds being read as outside the shell, or on the boundary of one of the two, from their nearest boundary points

#### Scenario: Zero-volume boundary contact
- **WHEN** B-rep solids only meet at a face or edge and no point is reliably inside both
- **THEN** the guard does not turn the contact into positive overlap or change its existing empty/non-empty and zero-volume policy

#### Scenario: Ordinary disjoint, overlapping and contained solids
- **WHEN** a B-rep common is correctly empty for disjoint solids, or correctly non-empty for overlapping or contained solids
- **THEN** the comparison retains the native Boolean's existing count and volume semantics

#### Scenario: Independent check fails
- **WHEN** the native section, classifier, face distance, or native face tolerance cannot be evaluated while checking an empty common
- **THEN** the B-rep comparison refuses to return a clearance verdict from that failed check

### Requirement: Run-level comparison engine

The test framework SHALL hold, for each run, one comparison engine (`brep`
or `mesh`), one volume epsilon in mm³, one placement quantum in mm and one
verdict-store switch (on or off). Together these are the run's comparison
policy. The engine is a property of the run,
never of the model: a node's `brep` attribute SHALL keep reporting whether
its geometry is a boundary representation, and neither the build nor any artifact SHALL depend on
the engine a test run selects.

`machinome test` SHALL resolve the engine from the mutually exclusive `--brep` /
`--mesh` flags, else from the `SOLID_TEST_ENGINE` environment variable
(`brep` or `mesh`; any other value is an error naming the variable), else
`brep`. `SOLID_TEST_KERNEL`, the variable's former name, SHALL NOT be read:
when it is set to a non-empty value, resolving the policy SHALL be an error
naming `SOLID_TEST_ENGINE` and its two accepted values, whatever its value
and whether or not an engine flag or `SOLID_TEST_ENGINE` is given, so a
checkout's stale setting cannot silently select another engine. It SHALL resolve the epsilon from `--volume-epsilon`, else from
`SOLID_TEST_VOLUME_EPSILON`, else `0.0`; a negative value is an error. The
epsilon exists only for the mesh engine: `--volume-epsilon` together with
a B-rep run is an error saying the B-rep engine has nothing to absorb, and
`SOLID_TEST_VOLUME_EPSILON` is not read on the B-rep engine. The
environment is the project's, loaded through the CLI's `.env` rule, so a
setting in an ignored checkout-local `.env` selects the engine for every run
in that checkout and nowhere else.

It SHALL resolve the placement quantum from `--placement-quantum`, else from
`SOLID_TEST_PLACEMENT_QUANTUM`, else the framework's default of `1e-9` mm. A
negative or non-finite value is an error naming the flag or the variable; an
environment value that is not a number is an error naming
`SOLID_TEST_PLACEMENT_QUANTUM` and saying it is a length in mm. Unlike the
volume epsilon, the placement quantum SHALL apply under BOTH engines and
SHALL be accepted by the B-rep engine, because it identifies a question and
not a quantity of material, and both engines' verdicts pass through the same
memo. A quantum of `0` SHALL be accepted and SHALL mean the exact-bytes key.

It SHALL resolve the verdict-store switch from `--verdict-store` /
`--no-verdict-store`, else from `SOLID_TEST_VERDICT_STORE`, else on. The
variable's value SHALL be `on` or `off`. Any other non-empty value is an
error naming the variable and the two accepted values, raised before any
node is built. Like the placement quantum, the switch SHALL apply under BOTH
engines. With the switch off, a run SHALL neither read nor write the verdict
store; its per-run cache is unaffected.

Outside `machinome test` — a `ScenarioTest` under pytest, an assertion driven
directly — the framework SHALL resolve the same policy from the environment
at the first comparison of the process, with the same defaults and the same
errors.

Under the B-rep engine every assertion behaves as specified elsewhere in
this capability. Under the mesh engine every intersection, containment,
connectivity and weld question SHALL be answered from the compared nodes'
meshes exactly as it is answered today for a node that has no B-rep geometry, and the
verdicts of the shared intersection helper SHALL have the run's epsilon
applied before any assertion reads them.

A run at the default placement quantum SHALL produce exactly the output it
produces today: no announcement, and no change to the summary line. A run at
any other placement quantum SHALL name it on the summary line, after the
preserved summary prefix and beside the mesh label when both apply.

A run with the verdict store on SHALL produce exactly the output it produces
without the store, whether or not any verdict was served from it. A run with
the store off SHALL say so on the summary line, after the preserved summary
prefix, in the same parenthesis as the mesh label and a non-default
quantum when those apply.

#### Scenario: The default run is the B-rep run

- **WHEN** `machinome test` runs with no engine flag and no `SOLID_TEST_ENGINE`
- **THEN** every comparison of two B-rep nodes uses the B-rep
  engine and the run's output is unchanged

#### Scenario: A checkout selects the mesh engine once

- **WHEN** the project's `.env` contains `SOLID_TEST_ENGINE=mesh` and
  `machinome test` runs without an engine flag
- **THEN** every comparison uses the mesh path and the run says so

#### Scenario: A flag overrides the environment

- **WHEN** `SOLID_TEST_ENGINE=mesh` is set and `machinome test --brep` runs
- **THEN** the run uses the B-rep engine and prints no engine line

#### Scenario: An epsilon offered to the B-rep engine is refused

- **WHEN** `machinome test --brep --volume-epsilon 0.5` or
  `machinome test --volume-epsilon 0.5` with no mesh selection is run
- **THEN** the command exits with an error saying the B-rep engine has nothing
  for an epsilon to absorb, before any node is built

#### Scenario: An unknown engine name is refused

- **WHEN** `SOLID_TEST_ENGINE=fast` is set
- **THEN** `machinome test` exits with an error naming the variable and the two
  accepted values

#### Scenario: The former variable is refused

- **WHEN** `SOLID_TEST_KERNEL` is set, to `mesh`, `faceted` or any other
  non-empty value, and `machinome test` runs with no engine flag, with
  `--brep` or with `--mesh`
- **THEN** the command exits with an error naming `SOLID_TEST_ENGINE` and its
  two accepted values, before any node is built, and the former variable's
  value selects nothing

#### Scenario: The default placement quantum needs no selection

- **WHEN** `machinome test` runs with no `--placement-quantum` and no
  `SOLID_TEST_PLACEMENT_QUANTUM`
- **THEN** the run's policy carries the framework's default quantum and the
  run's output is byte-for-byte what it is without this option

#### Scenario: A quantum offered to the B-rep engine is accepted

- **WHEN** `machinome test --brep --placement-quantum 1e-6` runs
- **THEN** the run compares on the B-rep engine with that quantum, and no
  error is raised

#### Scenario: A checkout selects a placement quantum

- **WHEN** the project's `.env` contains `SOLID_TEST_PLACEMENT_QUANTUM=1e-6`
  and `machinome test` runs without the flag
- **THEN** the run's policy carries `1e-6` mm

#### Scenario: The quantum flag beats the environment

- **WHEN** `SOLID_TEST_PLACEMENT_QUANTUM=1e-6` is set and
  `machinome test --placement-quantum 0` runs
- **THEN** the run's policy carries `0` and the memo keys on exact matrix
  bytes

#### Scenario: A negative or non-finite quantum is refused

- **WHEN** `machinome test --placement-quantum -1` runs, or
  `SOLID_TEST_PLACEMENT_QUANTUM=-1` is set, or `machinome test
  --placement-quantum inf` runs, or `SOLID_TEST_PLACEMENT_QUANTUM=nan` is set
- **THEN** the command exits with an error naming the flag or the variable,
  before any node is built

#### Scenario: A non-numeric quantum in the environment is refused

- **WHEN** `SOLID_TEST_PLACEMENT_QUANTUM=tight` is set
- **THEN** `machinome test` exits with an error naming the variable and saying the
  value is a length in mm

#### Scenario: A non-default quantum is named on the summary line

- **WHEN** a run uses a placement quantum other than the default
- **THEN** the summary line keeps its prefix verbatim and names the quantum,
  beside the mesh label and volume epsilon when the run's engine is `mesh`

#### Scenario: The verdict store is on by default

- **WHEN** `machinome test` runs with no verdict-store flag and no
  `SOLID_TEST_VERDICT_STORE`
- **THEN** the run's policy has the store on, and the run's output is
  byte-for-byte what it is without this option

#### Scenario: A checkout turns the verdict store off

- **WHEN** the project's `.env` contains `SOLID_TEST_VERDICT_STORE=off` and
  `machinome test` runs without a verdict-store flag
- **THEN** the run neither reads nor writes the store, and its summary line
  says the store is off

#### Scenario: The verdict-store flag beats the environment

- **WHEN** `SOLID_TEST_VERDICT_STORE=off` is set and
  `machinome test --verdict-store` runs, or `SOLID_TEST_VERDICT_STORE=on` is
  set and `machinome test --no-verdict-store` runs
- **THEN** the flag decides the run's switch

#### Scenario: An unknown verdict-store value is refused

- **WHEN** `SOLID_TEST_VERDICT_STORE=sometimes` is set
- **THEN** `machinome test` exits with an error naming the variable and the
  two accepted values, before any node is built

#### Scenario: A run without the store says so beside the other notes

- **WHEN** `machinome test --mesh --volume-epsilon 0.5 --no-verdict-store`
  runs
- **THEN** the summary line keeps its prefix verbatim and names the mesh
  engine, the epsilon and the store being off, in one parenthesis

#### Scenario: A mesh run of a B-rep project never reaches the B-rep stack

- **WHEN** an all-B-rep project is tested on the mesh engine in a fresh
  interpreter and its build is current
- **THEN** the test framework imports no `cadquery` and reads no node's
  `shape()`, and the verdicts are those of the mesh path

#### Scenario: The model is unaware of the engine

- **WHEN** a test reads `node.brep` on the mesh engine
- **THEN** it reports the geometry's `brep` as it does on the B-rep
  engine

#### Scenario: A scenario test under pytest reads the environment

- **WHEN** a `ScenarioTest` runs under plain pytest with
  `SOLID_TEST_ENGINE=mesh` in the environment
- **THEN** its geometric assertions use the mesh path with the
  environment's epsilon

### Requirement: A failing method reports its first failing instant, by name

When a test method fails — at least one of its instants raises, and it is
not marked as expected to fail — the runner SHALL print the traceback of
the FIRST instant that raised, in the order the instants were declared,
and no other instant's. Every instant SHALL still run, as before, unless
`--failfast` stops the method at its first failing instant.

For a method that declares its instants with `@testing_instant` or
`@testing_steps`, the failure SHALL be reported on the method's line, in
words and not by colour alone, as `FAIL! at instant T`, where T is the
first failing instant written so that it can be given back to
`@testing_instant` to reproduce it exactly: an integer as written, any
other number in the shortest form that reads back as the same float. When
the method declares more than one instant, the line SHALL continue with
` (K of N instants failed)`, K the instants that raised and N the instants
declared, or, when `--failfast` stopped the method at its first failing
instant before its last, with ` (--failfast stopped the sweep at instant P
of N)`, P that instant's position among the N.

A method that declares no instant SHALL report its failure with `FAIL!`
alone, as before.

`FAIL!` SHALL remain the first word written after the instants' marks, so
a reader matching it on the method's line still finds it.

#### Scenario: A sweep that fails twice, differently

- **WHEN** a method decorated to run at instants `0`, `0.5` and `1` raises
  one assertion at `0` and a different exception at `1`
- **THEN** its line reads `FAIL! at instant 0 (2 of 3 instants failed)`,
  the traceback printed is the one raised at `0`, and the one raised at
  `1` is not printed

#### Scenario: One declared instant

- **WHEN** a method decorated `@testing_instant(0.5)` fails
- **THEN** its line reads `FAIL! at instant 0.5`, with no count

#### Scenario: An instant that is not a round number

- **WHEN** a method swept over `@testing_steps(49)` first fails at its
  second instant
- **THEN** the line names that instant as `0.020833333333333332`, the
  float the runner handed to the keyframe, not a rounded value

#### Scenario: Failfast stops a sweep

- **WHEN** `--failfast` is given and a method decorated to run at three
  instants fails at its first
- **THEN** no further instant runs and its line reads `FAIL! at instant 0
  (--failfast stopped the sweep at instant 1 of 3)`

#### Scenario: A method that declares no instant

- **WHEN** a method with no instant decorator fails
- **THEN** its line ends with `FAIL!`, exactly as before

### Requirement: An exception in set-up is an error, and the run goes on

An exception other than a skip raised by a test case's `setUp` SHALL be
reported as an ERROR of the method being set up: the method's line SHALL
say `ERROR! (setUp raised)`, the exception's traceback SHALL be printed,
no instant of the method SHALL run, and the case's `tearDown` SHALL NOT be
called for it. An exception other than a skip raised by a test case's
`setUpClass` SHALL be reported as an ERROR of each of that class's test
methods, each line saying `ERROR! (setUpClass raised)`, the traceback
printed once; none of the class's methods SHALL run, and its
`tearDownClass` SHALL NOT be called.

An ERROR is neither passed nor failed. Each errored method SHALL be
counted once as a test and once in the summary's own error count, and an
error SHALL make the run exit 1. After an error the run SHALL continue
with the next test, the next test case and the next node, and SHALL print
its summary line, unless `--failfast` stops it there.

An expected-failure marking SHALL NOT turn an error in set-up into an
expected failure: the marking is a statement about the method's own body,
which never ran.

A developer's quit from the debugger in set-up SHALL still end the run,
as it does from a test method.

#### Scenario: setUp raises

- **WHEN** a test case whose `setUp` raises a `RuntimeError` has two test
  methods, and a second test case bound to the same node has one passing
  method
- **THEN** both methods of the first case are reported `ERROR! (setUp
  raised)` with the traceback, neither runs, the second case's method runs
  and passes, the summary reads `3` tests, `1 passed, 0 failed, 2 errors`,
  and the run exits 1

#### Scenario: setUpClass raises

- **WHEN** a test case whose `setUpClass` raises has one test method, and
  a second test case has one passing method
- **THEN** the first method is reported `ERROR! (setUpClass raised)` and
  does not run, the second runs and passes, the summary reads `1 passed,
  0 failed, 1 error`, and the run exits 1

#### Scenario: A class whose set-up raises, with several methods

- **WHEN** a test case's `setUpClass` raises and the case has two test
  methods
- **THEN** each method is counted once as a test and once as an error,
  the traceback is printed once, and `tearDownClass` is not called

#### Scenario: Failfast and an error

- **WHEN** `--failfast` is given and a test case's `setUp` raises
- **THEN** the run stops after reporting the first method's error, prints
  its summary line, and exits 1

#### Scenario: A method expected to fail whose set-up raises

- **WHEN** a method marked as expected to fail belongs to a test case
  whose `setUp` raises
- **THEN** the method is reported as an error, not as an expected failure,
  and the run exits 1

### Requirement: The interference assertion compares several pairs at once

In a run with a number of jobs, `assertNoSolidInterference` SHALL settle every
candidate pair the spatial index emits, up to that number of them at the same
time in processes of their own, and SHALL then fail if any shares positive
volume, naming both solids and the volume of each pair that does, the largest
first. One such pair SHALL be reported in the words the assertion uses without
jobs. Which pairs share a place, and by how much, SHALL be what the assertion
finds without jobs.

A verdict kept by this run or an earlier one SHALL be served and not computed,
and every verdict reached in a process SHALL be kept as one reached without
jobs is. The processes SHALL start clean and not as copies of the run's own. A
geometry file changed since the run read it SHALL NOT be compared in its place.

A comparison that raises SHALL NOT keep the others from being made. Where some
pair shares a place, the failure SHALL name after them each pair that could not
be compared, with its error. Where none does, one such error SHALL be raised as
it is without jobs, and several as one error naming each pair. A process that ends before it answers SHALL raise naming the two parts it was
comparing. When the run ends or is interrupted, however long the comparison on
its way, no process SHALL be left.

#### Scenario: Every overlap is named

- **WHEN** an assembly in which three pairs share a place is tested with two
  jobs
- **THEN** the assertion fails once, naming the three pairs with their volumes

#### Scenario: A pair that cannot be compared hides no other

- **WHEN** two pairs share a place and the kernel refuses to compare a third,
  in a run with jobs
- **THEN** the assertion fails naming the two pairs with their volumes and then
  the third with the kernel's words

#### Scenario: Without jobs the first is enough

- **WHEN** the same assembly is tested without the option
- **THEN** the assertion fails naming one pair, and starts no process

#### Scenario: A later run computes nothing

- **WHEN** a run with jobs has settled every pair and the project is tested
  again, with jobs or without
- **THEN** every pair is served and no process is started

#### Scenario: An earlier test has used the kernel

- **WHEN** a test that compares two parts runs before the assertion in the same
  run with jobs
- **THEN** the assertion finishes

#### Scenario: A process is killed

- **WHEN** the system ends a process in the middle of a comparison
- **THEN** the assertion raises naming the two parts and saying that fewer jobs
  need less memory, and the verdicts reached before are kept

