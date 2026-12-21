## MODIFIED Requirements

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
machine run from rest to that instant as "Animation-instant decorators" states,
a colored pass/fail dot printed per instant, and each
child's operations checkpoint restored between instants and between tests. A
restored child SHALL be left standing at the coordinates it holds: after the
child's operation list is restored, every joint that child declares is placed
again from that child's own coordinate values, and a joint whose coordinates
are not all bound is cleared. So a test never measures a child whose placement
and whose coordinates disagree — including a child a previous test posed
through a simulation. This applies to the CHILDREN of the node under test and to them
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

- **WHEN** a scenario test runs a simulation over the node the runner
  built, and a later test of the same run reads a root-level leaf that owns a
  joint
- **THEN** that leaf carries exactly one placement from its joint, stating the
  coordinate the leaf holds

#### Scenario: A checkpoint taken while a run's placement stands

- **WHEN** the node is posed by a simulation before a test's
  checkpoint is taken, and a later test poses it again
- **THEN** the leaf carries one placement, not two, and does not stand at
  twice its coordinate's travel

#### Scenario: A leaked operation is still reverted

- **WHEN** a test inserts an operation anywhere in a child's operation list
- **THEN** the next instant and the next test see that operation gone, exactly
  as they did before the restore re-placed anything

#### Scenario: A project posed by its relations is measured where they put it

- **WHEN** a project whose joints are bound by relations as the enumeration
  solves them is run
- **THEN** every test sees the placement those relations state at its
  instant, and the run's output is unchanged

#### Scenario: A guarded binding leaves the body at rest on the instant it skips

- **WHEN** a project's root binds a root-level leaf's joint only
  under a guard, and a test method runs over two instants, the first of which
  binds it and the second of which does not
- **THEN** the second instant measures the leaf at rest, carrying no operation
  from that joint, exactly as it did before the restore re-placed anything

#### Scenario: A joint on the node under test is left alone

- **WHEN** the node under test declares a joint of its own and a test poses it
- **THEN** the restore neither reverts nor re-places that joint's operations,
  because the node under test is not among the children the runner
  checkpoints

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
placement, so assembly placement, the instant tested, and unresolved
symbolic expressions SHALL have no effect on its verdict.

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
  placement with an operation holding a symbolic driver expression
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

### Requirement: Animation-instant decorators

The system SHALL provide `@testing_instant(instant)` and
`@testing_steps(steps, start=0, end=...)` setting `testing_instants` on a test
method; the runner executes the method once per instant. An instant SHALL be
ELAPSED SECONDS of the machine's clock, on every machine: for each instant
the machine is built at rest — every input at its declared default, the
machine's memory at its defaults, no time passed — and run to the instant
with the signals that are on by default and nothing sent, every event on the
way found and committed in the order it happens, and the method sees the
machine as that run leaves it. Instant `0` is rest: nothing is run. An
instant is handed to `set_keyframe` unchanged, which means the same instant.

`testing_steps` requires `steps >= 2` and requires `end=`, the last instant
of the sweep in seconds, since a machine's clock never loops and nothing else
gives a sweep its end; it forces the final instant to exactly `end`.
`@testing_steps(n)` written with no `end=` SHALL raise `TypeError` where it is
written, its message saying to write `@testing_steps(n, end=seconds)`. Each
instant of a sweep SHALL see what a run from rest to that instant leaves,
whether the runner reaches the instants by one run each or by consecutive
runs from one rest.

#### Scenario: Sweeping a rotation

- **WHEN** a method is decorated `@testing_steps(10, end=1)`
- **THEN** it runs at 10 evenly spaced instants from 0 to 1 second inclusive

#### Scenario: A default-on motor at the instants of a sweep

- **WHEN** a machine states `on = Driver(default=1)` and
  `on.drives(wheel.turn, rate=360)`, and a method is decorated
  `@testing_steps(5, end=1)`
- **THEN** the method sees the wheel at 0, 90, 180, 270 and 360 degrees,
  nothing having been sent

#### Scenario: An instant finds the events on its way

- **WHEN** a counter whose crank is turned by a default-on motor, and whose
  teeth are counted by a committing relation, is tested with
  `@testing_instant(t)`
- **THEN** the method sees every tooth the crank passed between rest and `t`
  committed, as a run of `t` seconds from rest commits them

#### Scenario: A sweep with no end is refused

- **WHEN** a method is decorated `@testing_steps(10)`
- **THEN** `TypeError` is raised where the decorator is written, its message
  saying to write `@testing_steps(n, end=seconds)`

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

- **WHEN** a method swept over `@testing_steps(49, end=1)` first fails at
  its second instant
- **THEN** the line names that instant as `0.020833333333333332`, the
  float the runner ran the machine to, not a rounded value

#### Scenario: Failfast stops a sweep

- **WHEN** `--failfast` is given and a method decorated to run at three
  instants fails at its first
- **THEN** no further instant runs and its line reads `FAIL! at instant 0
  (--failfast stopped the sweep at instant 1 of 3)`

#### Scenario: A method that declares no instant

- **WHEN** a method with no instant decorator fails
- **THEN** its line ends with `FAIL!`, exactly as before
