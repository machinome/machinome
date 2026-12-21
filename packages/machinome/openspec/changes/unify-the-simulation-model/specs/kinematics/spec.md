## ADDED Requirements

### Requirement: An instant is reached by running the machine from rest

The system SHALL provide `set_keyframe(t)` on `AssemblyNode`, `t` being
ELAPSED SECONDS of the machine's clock. It SHALL build the machine at rest —
every input at its declared default, or at the value a `set_state` call
stated for the start; the machine's memory at its defaults; no time passed —
run it to `t` with the signals that are on by default and nothing sent,
finding every event on the way and committing it in the order it happens,
and pose the tree numerically as that run leaves it, recursing into rendered
children so nested assemblies also render numerically. `set_keyframe(0)`
SHALL be rest: nothing is run. `set_keyframe(t)` SHALL be equivalent to
`set_state(time=t)`, the time-only surface over the state snapshot, and
`set_state(time=t, **inputs)` SHALL state where the inputs stand when the
machine starts and run it from that start to `t` in one call. An instant
SHALL mean the same here as it means to the test decorators
(`test-framework`) and to `machinome snapshot --time`. No model reads the
instant: a part stands at `t` where the machine's drivers, states and
relations put it.

Returning to rest SHALL be reversible. `clear_keyframe()` SHALL be
equivalent to `clear_state('time')`: it SHALL drop the instant, re-render,
and recurse into rendered children exactly as `set_keyframe` does, returning
the subtree to rest while leaving any input a `set_state` call stated in
place. Because an assembly's re-render sweeps only the operations it drove,
the operations a cleared subtree carries, with no input stated, SHALL be the
same symbolic expressions a never-keyframed render produces — including
expressions built through `machinome.math` — while static placement applied
outside any assembly render SHALL survive unchanged and operations SHALL NOT
accumulate across repeated `set_keyframe`/`clear_keyframe` cycles.
`clear_keyframe()` SHALL be a no-op on non-animated nodes, mirroring
`set_keyframe`.

Both `set_keyframe` and `clear_keyframe` SHALL tolerate an assembly whose
`render()` returns a value that is not a list or tuple, recursing into no
children rather than raising, matching the partial-node tolerance the
document serializer already has.

#### Scenario: Keyframe poses a nested assembly

- **WHEN** `set_keyframe(0.25)` is called on a root assembly containing a
  nested assembly
- **THEN** both assemblies render numerically, as the machine stands 0.25
  seconds after rest, and `node.mesh` resolves numerically

#### Scenario: A default-on motor stands where its time puts it

- **WHEN** a machine states `on = Driver(default=1)` and
  `on.drives(hand.turn, rate=6)`, and `set_keyframe(2.5)` is called
- **THEN** the hand stands at 15 degrees, nothing having been sent

#### Scenario: An event on the way is committed

- **WHEN** a counter whose crank is turned by a default-on motor, and whose
  teeth are counted by a committing relation, is keyframed at an instant
  the crank reaches after passing three teeth
- **THEN** the counted state reads three teeth more than its declared
  default, as a run of the same seconds from rest commits them

#### Scenario: Inputs stated alone run nothing

- **WHEN** `set_state(crank=30)` is called on a machine declaring the driver
  `crank`
- **THEN** the tree is posed with `crank` at 30, no signal is sent, no time
  has passed, and every state reads its declared default

#### Scenario: An instant run from a stated start

- **WHEN** `set_state(time=3600.0, rod_turns=0.0)` is called on a clock
  declaring the driver `rod_turns`
- **THEN** the clock is posed as started with `rod_turns` at 0 and run for
  3600 seconds, the same pose `set_state(rod_turns=0.0)` followed by
  `set_keyframe(3600.0)` gives

#### Scenario: Clearing a keyframe returns the tree to rest

- **WHEN** `set_keyframe(0.5)` is called on a root assembly containing a
  nested assembly and `clear_keyframe()` is then called on the root
- **THEN** the nested child's operations serialize to the same expression
  strings a never-keyframed render produces

#### Scenario: Clearing restores a non-linear symbolic expression

- **WHEN** an assembly whose rotation is built with `machinome.math` from a
  driver (for example `asin((r/l) * sin(crank))`) is keyframed and then
  cleared
- **THEN** its operation serializes to the deferred expression string,
  identical to the one a fresh render produces, not to the numeric value the
  keyframe computed

#### Scenario: Keyframe cycles do not accumulate operations

- **WHEN** `set_keyframe` and `clear_keyframe` are alternated several times on
  the same assembly
- **THEN** each driven child holds exactly the operations one render applies,
  and static placement applied outside any assembly render is still present

#### Scenario: A non-list render result is tolerated

- **WHEN** `set_keyframe` or `clear_keyframe` is called on an assembly whose
  `render()` returns a single node rather than a list or tuple
- **THEN** the call completes without raising and recurses into no children

#### Scenario: Keyframe equivalence with state binding

- **WHEN** `set_keyframe(0.3)` is called on an assembly that already holds
  another bound snapshot entry
- **THEN** the effect is exactly `set_state(time=0.3)`: the machine is run
  0.3 seconds from the start that entry states, and the entry is preserved

## MODIFIED Requirements

### Requirement: Degree-convention dual-mode math

The system SHALL provide `machinome/math.py` as the single semantics of the
framework's expression math — OpenSCAD's degree conventions (`sin(90) == 1.0`, `asin(0.5) ==
30.0`). Each function SHALL compute numerically when given a real number and
emit an equivalent deferred OpenSCAD expression when given a symbolic value.
Every runtime that evaluates published expressions (`math.py`, OpenSCAD,
and the one TypeScript evaluator in the viewer package) reproduces these
semantics function-for-function, treating `^` as exponentiation. That
agreement is enforced by the parity fixture, whose expected values are
producer values.

The module SHALL export, beyond the degree trigonometry and `sqrt`:

- **Direct builtins**, each emitting the OpenSCAD builtin of the same name in
  symbolic mode: `abs`, `floor`, `ceil`, `sign` of one argument, and `min`
  and `max` of exactly two arguments.
- **Compositions** over those primitives and the existing functions:
  `clamp(x, low, high)`, `clamp01(x)`, `ramp(x, start, end)`,
  `lerp(a, b, u)`, `wrap(value, period=360.0)`, `piecewise(x, points)` and
  `bump(u)`.

`clamp` SHALL return `x` bounded below by `low` and above by `high`;
`clamp01` SHALL be `clamp(x, 0.0, 1.0)`. `ramp` SHALL be the fraction of the
way `x` has travelled from `start` to `end`, clamped to `[0, 1]`, and SHALL
raise when `start` and `end` are equal numbers. `lerp` SHALL be
`a + (b - a) * u`, unclamped. `wrap` SHALL fold `value` into the half-open
interval `(-period/2, period/2]`, so `wrap(180) == 180`, `wrap(-180) == 180`
and `wrap(181) == -179`, for a `period` that is a positive number. `piecewise` SHALL interpolate
linearly through a sequence of at least two `(x, y)` waypoints whose `x`
coordinates are plain numbers in strictly increasing order, holding the first
`y` below the first waypoint and the last `y` above the last, and SHALL raise
naming the offending waypoints otherwise. `bump` SHALL be the smooth polynomial pulse
`16 p²(1-p)²` over `p = clamp01(u)`: zero at and below `0`, one at `0.5`,
zero at and above `1`, zero outside `[0, 1]`, and with zero slope at each
end. It SHALL NOT be built on the degree trigonometry, because `sin` requires
an `Angle` and a pulse's argument is dimensionless, which would leave the
function with no declared face.

A composition SHALL emit only expressions every runtime evaluates
identically. A function whose runtimes disagree SHALL NOT be exported: in
particular the module SHALL NOT export a rounding function, because OpenSCAD
rounds a half away from zero, JavaScript's `Math.round` rounds a half toward
positive infinity and Python rounds a half to even; and it SHALL NOT export a
modulo function, because OpenSCAD spells the operation as the `%` operator
rather than a `mod()` function and Python's `%` takes the sign of the divisor
where OpenSCAD's and JavaScript's take the sign of the dividend.

A composition's declared face is the composition itself, so a bound or a
period stated as a bare number against a dimensioned quantity SHALL be
refused there, in the same way `length + 1` is refused: `clamp01(length)`,
`max(length, 0.0)` and `wrap(angle)` on its bare default period all raise. A
declared call states the second operand as a quantity — `wrap(angle,
Angle(360.0))` — and the numeric and symbolic faces are unaffected, plain
numbers carrying no dimension to disagree about.

These names deliberately shadow Python builtins of the same name in a module
that imports them, exactly as `from math import floor` does; the module SHALL
retain its own access to the shadowed builtins.

A call that mixes a symbolic value with a declared parameter token or formula
SHALL raise, naming both operands, rather than rendering the declaration into
the emitted expression string.

#### Scenario: Dual-mode trig

- **WHEN** `math.sin` is called with a float under `set_keyframe`
- **THEN** it returns the numeric degree-convention result
- **WHEN** the same call receives a symbolic driver expression
- **THEN** it returns an OpenSCAD expression string for deferred evaluation

#### Scenario: A direct builtin emits the builtin's own call

- **WHEN** `floor`, `abs`, `ceil`, `sign`, `min` and `max` are each called
  with a symbolic argument
- **THEN** each returns a symbolic value whose string is exactly that
  OpenSCAD builtin applied to the rendered arguments — `floor(x)` and
  `min(x, 1.0)` for a symbolic `x` — and never a `sqrt`-based stand-in

#### Scenario: The same function computes numerically

- **WHEN** the same six functions are called with plain numbers, including a
  negative argument
- **THEN** each returns the standard library's own result, and `floor(-2.5)`
  is `-3`, `ceil(-2.5)` is `-2` and `sign(0)` is `0`, agreeing with what
  OpenSCAD and the browser compute for the symbolic form

#### Scenario: A clamp needs no square root

- **WHEN** a project clamps a symbolic driver expression to `[0, 1]`
- **THEN** `clamp01` returns `min(max(<expr>, 0.0), 1.0)` and the project
  needs neither `sqrt(x * x)` nor a hand-rolled `OpenSCADConstant`

#### Scenario: An angle folds into one turn

- **WHEN** `wrap` is called with `180`, `181`, `-180`, `-181` and `540`
- **THEN** the results are `180`, `-179`, `180`, `179` and `180` — both edges
  of the interval pinned, the upper one closed and the lower one open — and
  the symbolic form of the same call evaluates to the same numbers at the
  same inputs

#### Scenario: A waypoint path interpolates and clamps

- **WHEN** `piecewise` is called with waypoints `[(0, 0), (10, 4), (20, 6)]`
  at `-5`, `0`, `5`, `15`, `20` and `40`
- **THEN** the results are `0`, `0`, `2`, `5`, `6` and `6`

#### Scenario: A malformed waypoint sequence is refused

- **WHEN** `piecewise` is called with one waypoint, or with waypoints whose
  `x` coordinates do not strictly increase
- **THEN** it raises naming the offending waypoints, at call time, rather
  than emitting an expression that divides by zero

#### Scenario: A pulse rises and falls

- **WHEN** `bump` is called at `-1`, `0`, `0.25`, `0.5`, `1` and `2`
- **THEN** the results are `0`, `0`, `0.5625`, `1`, `0` and `0` — the interior
  value pinning the curve's shape and not only its endpoints and peak — and
  the symbolic form agrees at every sampled value

#### Scenario: A declared period folds a declared angle

- **WHEN** a class body computes `wrap(bearing, Angle(360.0))` over a
  declared `Angle`, and `wrap(bearing)` on the bare default period
- **THEN** the first is a derived `Angle` and the second raises a dimension
  error, because the default period is a plain number and a plain number is
  dimensionless — the same refusal `clamp01(length)` gives

#### Scenario: Numeric and symbolic agree over the new vocabulary

- **WHEN** an expression composed from the new functions is built once
  symbolically and once numerically at a sampled instant
- **THEN** evaluating the symbolic string at that instant equals the numeric
  result

#### Scenario: A mixed symbolic and declared call is refused

- **WHEN** `min` is called with a symbolic driver expression and a declared
  parameter token
- **THEN** it raises naming both operands, rather than rendering the
  declaration's `repr()` into the expression

### Requirement: The parity corpus covers every symbolic function

The system SHALL name, in one place in `machinome/math.py`, every OpenSCAD
builtin the module may emit as a call, and every function that emits one
SHALL take its name from that inventory rather than spelling it a second
time. That inventory is the source of truth for what the corpus must cover;
no consumer SHALL keep a second, hand-maintained list of the same names.

The system SHALL pin every function `machinome.math` can emit symbolically
in the cross-runtime parity corpus, so no exported symbolic name reaches a
published document without a fixture case behind it. The corpus SHALL keep
its existing discipline: an expected value is a producer value, obtained by
serializing one node tree twice — once bound to a numeric snapshot and once
symbolically — and pairing the two walks by structure, never by evaluating an
expression a second way.

The corpus SHALL carry the document's `bindings` table beside its cases, and a
case's expression MAY be, or reference, a binding name. The coverage check
SHALL therefore read emitted builtin names across the bindings and the cases
together: an emitted name that appears only inside a binding SHALL count as
covered, and a name appearing in neither SHALL fail the regeneration. A corpus
whose cases were self-contained SHALL NOT be able to hide an emitted builtin
by moving it into the table.

Adding a symbolic function to the module SHALL therefore add at least one
case exercising it to the corpus. The corpus SHALL be extended by adding a
new tree beside the existing one rather than by altering the existing cases,
so a regeneration changes no expected value that was already pinned. An
existing case's expression MAY be rewritten to reference a binding where the
producer now shares a subexpression, because the expression is how the value
is written and not the value itself; its key and its expected value SHALL be
unchanged.

The corpus SHALL include at least one tree whose expressions repeat a
subexpression, so the fixture pins the table's own semantics: an entry
referring to an earlier entry, a binding referenced from more than one node,
and a binding over a driver id.

#### Scenario: Every emitted name is pinned

- **WHEN** the parity fixture is regenerated
- **THEN** it carries at least one case whose expression, or one binding the
  case reaches, contains each name in the module's own inventory of emitted
  builtins, and the check that says so reads that inventory rather than a list
  of its own

#### Scenario: A new emitted name cannot slip through

- **WHEN** a function emitting a builtin absent from the corpus is added to
  the module and the fixture is regenerated
- **THEN** the regeneration fails naming the uncovered builtin

#### Scenario: A name inside a binding is covered

- **WHEN** the corpus reuses a subexpression so that an emitted builtin ends
  up only inside a `bindings` entry and in no case's own expression
- **THEN** the regeneration succeeds and reports that builtin as covered

#### Scenario: The corpus pins the table

- **WHEN** the parity fixture is regenerated
- **THEN** it carries a `bindings` array holding at least one entry that names
  an earlier entry and at least one entry referenced from more than one case

#### Scenario: Regeneration leaves the existing corpus alone

- **WHEN** the fixture is regenerated after the new corpus is added
- **THEN** every case the previous fixture carried is present under the same
  key and with the same expected value, whether or not its expression was
  rewritten to reference a binding

### Requirement: Animator-tagged idempotent renders

The system SHALL make assembly re-simulation absolute, never cumulative.
Operations applied while an assembly's `simulate()` — or a legacy
`render()` that reads a driver — is on the phase stack are tagged with that
assembly as its animator, and before each run the assembly removes only
operations it applied (`op._animator is self`). Untagged operations (rest
placement applied in a once-only `render()`, in `__init__`, or outside any
phase) SHALL never be swept, and two independent assemblies animating the
same node SHALL not disturb each other's operations.

#### Scenario: Re-simulation expresses absolute pose

- **WHEN** an assembly rotating a wheel by `self.crank * 360`, `crank` a
  driver it declares, in `simulate()` is simulated twice under the same
  binding
- **THEN** the wheel holds one rotation operation with the same angle, not
  two accumulated rotations

#### Scenario: Rest placement survives re-simulation

- **WHEN** a node was translated by its parent's once-only `render()`, or
  during construction, and its simulating assembly re-simulates
- **THEN** the translation remains in `node.operations`, after the motion

### Requirement: Render at rest, simulate per instant

The system SHALL split an assembly's lifecycle into a rest build and a
per-instant motion. `render()` SHALL build the machine at rest — structure,
`omit()`, and the placement of every part that does not move — and SHALL
read no driver and no port. `AssemblyNode.simulate()`, a
no-op in the base, SHALL be run by the framework after `render()` ONCE
PER ENUMERATION of the tree the assembly hangs in, under whatever
binding is current: symbolic values when nothing is bound, plain numbers under
`set_state`, `set_keyframe`, the test runner, the snapshot tool and the
simulator. Drivers, states and ports SHALL be read and bound in
`simulate()`, and a joint's coordinate is a port for this purpose. No time
SHALL be read there or anywhere else in a model, under the `node-model`
requirement "No node reads time".

An operation applied during `simulate()` SHALL compose innermost: it is
inserted before every operation `render()` or construction applied to the
node, so the node moves in its own frame and is then carried by its rest
placement. Operations applied during `simulate()` SHALL be tagged with the
simulating assembly and swept before that assembly's next `simulate()`, so
poses are absolute and never accumulate; two assemblies simulating one node
SHALL keep their operations apart. A joint bound during `simulate()` SHALL
apply its motion as operations of the node the joint is declared on,
tagged with the assembly whose `simulate()` is running and swept with the
rest of that assembly's motion, whether the joint is that assembly's own or
one of a node below it.

The simulate phase of one assembly SHALL run in a fixed order: FIRST
the framework clears the value and the binder record of every
coordinate this assembly bound during its PREVIOUS simulate phase —
whatever bound it there, the author's own `simulate()` included — in the
same moment as the sweep that drops the operations it applied, so a
coordinate never goes on holding a value whose motion has been swept and
the run that follows sees only values bound in the current enumeration;
THEN the author's `simulate()` runs; THEN the wirings and the relations
the class declared are attempted together, each wiring binding once its
source is bound and each relation applied from whichever of its ends is.
All of it happens while the phase is still that assembly's, so every
motion it causes carries that assembly's tag and is swept before its
next run. A binding made outside any simulate phase — in `__init__`, in
a test, through a `render()` no walker drove — SHALL NOT be cleared,
exactly as an operation applied outside a phase is never swept.

The simulate phases of ONE ENUMERATION SHALL run as one pass, owned by
the assembly whose `render()` began it: it drives every assembly's phase
in its subtree, parents before children and in declaration order among
siblings, before that `render()` returns, and each assembly's phase runs
ONCE. Because each class attempts its own relations in its own
instance's phase, a relation stated on an ancestor and reaching a
descendant's coordinate by path SHALL be solved before that descendant's
`simulate()` runs and before that descendant's own relations are
attempted. What an assembly's own attempt cannot reach SHALL be deferred
to that pass's own fixpoint, which runs once every phase has run, and
refused only then — the couplings capability states the deferral, the
propagation order and the refusals.

An assembly whose first `render()` read nothing SHALL run that `render()`
once per instance: later calls SHALL return the same children and SHALL NOT
re-run the author's `render()`, and the operations it applied SHALL persist
unswept. `omit()` called during `simulate()` SHALL raise `StructureError`.

#### Scenario: Motion composes innermost

- **WHEN** an assembly's `render()` translates a child to `[10, 0, 0]` and
  its `simulate()` rotates the child by `90` degrees about z
- **THEN** the child's operations are the rotation then the translation,
  and its origin lands at `[10, 0, 0]` rather than `[0, 10, 0]`

#### Scenario: Rest render runs once

- **WHEN** an assembly whose `render()` reads nothing is rendered under
  three successive `set_state` bindings
- **THEN** the author's `render()` ran once, the placement operation
  objects are the same objects each time, and the `simulate()` operation
  holds the current binding's value with no accumulation

#### Scenario: Symbolic simulate in the build path

- **WHEN** an assembly is rendered with nothing bound
- **THEN** the operation `simulate()` applied carries a symbolic
  expression in the driver it read, `set_keyframe(0.25)` makes it numeric,
  and `clear_keyframe()` restores the symbolic form

#### Scenario: Two simulators of one node

- **WHEN** two assemblies each simulate the same node and one re-simulates
- **THEN** only that assembly's operation is replaced and the other's is
  untouched

#### Scenario: Joint motion is swept like any motion

- **WHEN** an assembly binds a child's joint in its `simulate()` and the
  tree is enumerated twice at different instants
- **THEN** the child carries one joint motion for the current instant,
  tagged with that assembly, and the rest placement its parent applied is
  untouched

#### Scenario: The phase solves the wirings and the relations together

- **WHEN** an assembly binds one joint in `simulate()`, declares a
  wiring whose source another relation of the same class solves, and
  states that relation
- **THEN** the relation is applied and the wiring binds from its solved
  source in the same solve, all the motion is tagged with that
  assembly, and all of it is swept before its next run

#### Scenario: A phase clears what it bound last run

- **WHEN** an assembly whose relations solve a train from one binding
  in `simulate()` is enumerated at three successive instants
- **THEN** each run cleared the coordinates it had bound in the
  previous one before the author's `simulate()` ran, and each run's
  solve produced that instant's angles rather than refusing or
  repeating the first instant's

#### Scenario: An ancestor's relation binds before the descendant solves

- **WHEN** a root states a relation reaching a joint declared two levels
  down, and that level's own class states relations over the same joint's
  neighbours
- **THEN** the root's relation bound the joint before the descendant's
  relations were solved, and the descendant solved against that value

#### Scenario: Structure cannot move

- **WHEN** `simulate()` calls `omit()` on a declared child
- **THEN** `StructureError` is raised naming the node

#### Scenario: A phase is not re-run by the walk that follows it

- **WHEN** a three-level tree is assembled
- **THEN** each assembly's `simulate()` ran once, before any of the
  tree's geometry was read, and the walker's descent into each child
  re-ran no phase

#### Scenario: What a hand binding leaves behind is cleared

- **WHEN** an assembly's `simulate()` binds a child's joint only when
  the coordinate is unbound, and the tree is enumerated three times
- **THEN** every run rebinds it and the child holds one joint motion for
  the current instant, instead of standing at rest from the second run
  on while the coordinate still reads the first run's number

### Requirement: Reading a driver in render is deprecated, not refused

The system SHALL keep every current model working. An assembly whose
`render()` reads a declared driver or a port value SHALL keep
the previous behaviour for that instance — the author's `render()` re-runs
on every call, its operations are tagged and swept, and rest placement
applied outside any render survives — and the framework SHALL emit one
`FutureWarning` per class naming the class, the first read, and
`simulate()` as the new home. The decision SHALL be made on the instance's
first `render()`. Placement applied in `__init__` SHALL continue to
survive, composed before rest placement. Time SHALL NOT be among the reads
this keeps working: `self.time` read in `render()` SHALL raise `TypeError`,
as it does everywhere in a model, its message saying to write a signal and a
`rate=`.

#### Scenario: A legacy assembly still animates

- **WHEN** an assembly rotates a child by `self.crank * 360` in
  `render()`, `crank` a driver it declares, and is rendered under two
  `set_state` bindings of `crank`
- **THEN** the child holds one rotation with the second binding's angle,
  and a `FutureWarning` was emitted once naming the class and `crank`

#### Scenario: A port read in render warns

- **WHEN** an assembly reads a child's port value in `render()`
- **THEN** a `FutureWarning` names the class and the port, and the render
  keeps re-running per binding

#### Scenario: Time read in render is refused

- **WHEN** an assembly rotates a child by `self.time * 360` in `render()`
- **THEN** reading `self.time` raises `TypeError`, its message naming a
  signal and a `rate=` as what to write, and no `FutureWarning` stands in
  for the refusal

### Requirement: Multi-driver state binding

The system SHALL let an `AssemblyNode` bind a snapshot of named numeric
driver values with `set_state(**states)`. Binding SHALL merge the given
entries into the assembly's current snapshot (an entry is replaced when
re-given, preserved otherwise), deliver every entry to the node it is
addressed to across the whole subtree BEFORE any of it is enumerated,
and then enumerate the subtree ONCE — so that every node's snapshot is
current for the whole of that enumeration, and no node simulates against
the snapshot of a previous binding. The delivery walk SHALL use the
children each node holds at rest and SHALL link them as it descends, so
qualification is computed against the same names every linked pass
derives, and SHALL tolerate a `render()` result that is not a list or
tuple by descending into no children. Snapshot values SHALL be plain
numbers.

Entries SHALL be addressable by qualified id: an entry named with a
dotted instance path (`x_axis.motor`) SHALL be delivered only to the
addressed instance's subtree, with the consumed leading segment
stripped as propagation descends, so sibling instances of one class
hold independent values for a same-named driver. The `time` entry
SHALL remain global: it is the instant of the whole tree and takes no
qualification. A bare (unqualified) entry for a project driver SHALL
remain valid while exactly one declared driver in the subtree bears
that local name; when the bare name is ambiguous, binding SHALL fail
loudly listing the colliding qualified ids rather than delivering one
value to all of them.

Every bound name SHALL name a declared driver. A bare name that no
declared driver in the tree bears, and a dotted name that is not a
qualified id the tree publishes, SHALL both fail loudly naming the
rejected entry and the declared ids, because nothing can read an entry
with no declaration behind it. A name the machine writes — a declared
`State` — SHALL be refused likewise: the values a call gives say where the
machine's INPUTS stand when it starts, in place of their declared defaults,
with no signal sent and no time passed, and the machine's memory stands at
its defaults. `time` is the one exception: it names no declaration and
SHALL remain bindable, as the instant in elapsed seconds to which the
machine is run from the start the call states, under "An instant is reached
by running the machine from rest". A
refused binding SHALL leave the tree's snapshot exactly as it was, in
the same way an ambiguous binding does.

A bound name that is the qualified id of a JOINT COORDINATE the tree
publishes — `first.turn`, `chassis.pose.roll` — SHALL be refused exactly as
an undeclared name is: a joint coordinate is not an input, and it stands
where the machine's inputs and relations put it.

`render()` SHALL read a driver DECLARED on that node as an attribute of
the node, under the name the declaration was made with: a node
declaring `x = Driver(...)` reads its bound value as `self.x`. This
SHALL be the only surface for reading a driver value off a node; no
mapping view of the bound snapshot is exposed. The read SHALL yield
exactly the entry bound for that node under that local name, in
whichever binding mode is active — the plain number under a numeric
snapshot, the symbolic token under the document's symbolic mode.
Reading a declared driver whose entry is not bound SHALL raise an
error naming the driver and `set_state`, so a state-consuming assembly
rendered without a snapshot fails loudly rather than guessing.

Assigning to a declared driver on an instance SHALL raise an error
naming the driver and `set_state`. A driver's value belongs to the
bound snapshot, and an instance attribute of the same name would
shadow the declaration silently for every later read.

Declaring a driver under a name already carried by the node class from
any base SHALL raise at class-definition time, naming the collision, so
a driver cannot silently displace a node member such as `render` or
`time`. Redeclaring a driver inherited from a base SHALL remain legal,
which is how a subclass overrides an inherited declaration.

No node SHALL read the `time` entry: reading `self.time` raises
`TypeError` under the `node-model` requirement "No node reads time".

`clear_state(*names)` SHALL remove the named entries from the snapshot
— all entries when called with no names, accepting qualified names the
same way `set_state` does — deliver and enumerate the same way, and,
named `time`, drop the instant, so the tree stands at its start with no time
run. Because re-renders sweep
only the operations the assembly drove, repeated
`set_state`/`clear_state` cycles SHALL NOT accumulate operations, and
static placement applied outside any assembly render SHALL survive,
exactly as the idempotent-render requirement already guarantees.

On nodes that do not animate (leaves, fusions), `set_state` and
`clear_state` SHALL be no-ops, mirroring `set_keyframe`.

#### Scenario: A declared driver reads as an attribute

- **WHEN** an assembly declaring `motor = Driver(default=0)` is bound
  with `set_state(motor=4000)` and its `render()` derives a
  translation from `self.motor`
- **THEN** `self.motor` reads `4000` and the assembly re-renders at
  the pose that value implies, absolutely

#### Scenario: Sibling instances read their own attribute value

- **WHEN** a parent holding `x_axis` and `y_axis` instances of one
  `motor`-declaring class binds `{'x_axis.motor': 8000,
  'y_axis.motor': 2000}`
- **THEN** `x_axis.motor` reads `8000` and `y_axis.motor` reads
  `2000`, the two poses differ accordingly, and no value is shared
  between the instances

#### Scenario: The declaration is still readable off the class

- **WHEN** a driver declared as `motor = Driver(default=8000, ...)` is
  read from the CLASS rather than from an instance
- **THEN** the declaration object itself is returned, and driver
  discovery, qualification, and the serialized driver table are
  unaffected

#### Scenario: Attribute read under symbolic binding

- **WHEN** a driver-declaring tree is walked in the document's
  symbolic mode and its `render()` reads the driver as an attribute
- **THEN** the read yields the symbolic driver token carrying the
  qualified id, and the restored numeric snapshot reads numbers again
  afterwards

#### Scenario: Unbound attribute read fails loudly

- **WHEN** an assembly whose `render()` reads `self.motor` is rendered
  with no snapshot bound
- **THEN** an error is raised naming `motor` and `set_state`

#### Scenario: Assigning to a driver fails loudly

- **WHEN** code assigns `node.motor = 5` on an instance whose class
  declares `motor` as a driver
- **THEN** an error is raised naming `motor` and `set_state`, and the
  bound snapshot is unchanged

#### Scenario: A shadowing driver name is rejected at declaration

- **WHEN** a node class declares a driver under a name its bases
  already carry, such as `render` or `time`
- **THEN** the class definition fails with an error naming the
  colliding name

#### Scenario: Redeclaring an inherited driver stays legal

- **WHEN** a subclass of a `motor`-declaring assembly redeclares
  `motor` with a different default
- **THEN** the class defines successfully and the subclass's
  declaration is the one discovery finds

#### Scenario: An undeclared bare name is refused

- **WHEN** `set_state(motr=4000)` is called on a tree whose only
  declared driver is `motor`
- **THEN** binding fails naming `motr` and listing the declared ids,
  and no entry is left bound anywhere in the tree

#### Scenario: An unknown qualified id is refused

- **WHEN** `set_state(**{'z_axis.motor': 100})` is called on a tree
  holding only `x_axis` and `y_axis`
- **THEN** binding fails naming `z_axis.motor` and listing the
  declared ids, and no entry is left bound anywhere in the tree

#### Scenario: Two named drivers bind numerically

- **WHEN** `set_state(motor=4000, lift=2.5)` is called on an assembly
  declaring both and deriving operations from `self.motor` and
  `self.lift`
- **THEN** the assembly re-renders with both values as plain numbers
  and `node.mesh` reflects the resulting pose absolutely

#### Scenario: Merging preserves unrelated entries

- **WHEN** `set_state(motor=4000)` is followed by `set_state(lift=1.0)`
- **THEN** the assembly reads `motor` as `4000` and `lift` as `1.0`

#### Scenario: Ambiguous bare name fails loudly

- **WHEN** `set_state(motor=1234)` is called on a tree where two
  sibling instances both declare `motor`
- **THEN** binding fails listing `x_axis.motor` and `y_axis.motor`,
  and neither instance's state changes

#### Scenario: Time stays global

- **WHEN** `set_state(time=0.25)` is called on a tree with colliding
  project-driver names
- **THEN** the whole tree is run from rest to 0.25 seconds, with no
  qualification required, and no project driver is bound by that entry

#### Scenario: State cycles do not accumulate operations

- **WHEN** `set_state` is called many times in sequence on the same
  assembly
- **THEN** each driven child holds exactly the operations one render
  applies, and static placement applied outside any assembly render is
  still present

#### Scenario: Clearing state drops the instant and unbinds drivers

- **WHEN** `set_state(time=0.5, motor=100)` is followed by
  `clear_state()`
- **THEN** the tree stands where nothing has run, and reading
  `self.motor` raises naming `motor` and `set_state`

#### Scenario: Leaf tolerance

- **WHEN** `set_state(motor=10)` propagation reaches a leaf node
- **THEN** the call is a no-op on that leaf

#### Scenario: A descendant simulates against the snapshot just bound

- **WHEN** `set_state(step=90)` is called on a machine whose child axis
  declares `step` and reads it in its own `simulate()`, after an earlier
  `set_state(step=10)`
- **THEN** the child reads `90` throughout that enumeration, including
  while its parent's phase runs, rather than `10`

#### Scenario: A joint coordinate id is refused

- **WHEN** `set_state(**{'first.turn': 12.0})` is called on any tree,
  `first` being a leaf owning the joint `turn`
- **THEN** binding fails naming `first.turn` and listing the declared
  driver ids, and no entry is left bound anywhere in the tree

#### Scenario: A state the machine writes is refused

- **WHEN** `set_state(units=3)` is called on a machine whose `units` is a
  `State` and not a driver
- **THEN** binding fails naming `units` and listing the declared driver
  ids, no entry is left bound anywhere in the tree, and `units` reads its
  declared default when the machine starts

### Requirement: A conditional chooses one of two values, and only the chosen one counts

`machinome.math` SHALL export `when(condition, something, otherwise)`, whose
three parameters are positional only. It SHALL choose `something` when the
condition is not zero and `otherwise` when it is zero; a condition that is not
a number (NaN) or is infinite is not zero and SHALL choose `something`.

With a plain-number condition (a `bool` or a real number) `when` SHALL return
the chosen value itself, unchanged. With a symbolic condition it SHALL return
a symbolic value that chooses when it is evaluated, and SHALL NOT ask Python
for the condition's truth. A condition that is a declared parameter or a
formula over declared parameters SHALL be refused with `TypeError`, as a
comparison of declarations is today; any other condition SHALL be refused with
`TypeError` naming it.

The two values SHALL be of one kind, checked whatever the condition chooses:

- two scalars: plain numbers (`int` or `float`, not `bool`) or symbolic
  scalars, in any mixture;
- two declared quantities or formulas, or one of them and a plain number,
  where the parameter algebra allows the two in one sum: equal dimensions, or
  either unchecked; a mismatch SHALL raise `DimensionError` naming both;
- two six-digit `#RRGGBB` strings, whose result a node's `color` accepts: the
  chosen string for a plain-number condition, and the two-colour choice of the
  `state-color` capability for a symbolic one; a string that is not six-digit
  hex SHALL raise `ValueError` naming the argument; a colour string being
  deprecated, the call SHALL warn once at its line (`materials` capability);
- two materials of one kind, under the `materials` capability: two
  `SurfaceMaterial`s, `Color` included, the chosen one for a plain-number
  condition and a choice a node's `color` accepts for a symbolic one; or two
  `Material`s, the chosen one for a plain-number condition, a symbolic one
  being refused with `TypeError`.

Values of two different kinds — a `Material` with a `SurfaceMaterial`, a
colour string with a `SurfaceMaterial` among them — a `bool`, a sequence,
`None` and any other value SHALL be refused with `TypeError` naming them, and
the refusal SHALL name the kinds `when` chooses between. A symbolic condition
with a declared quantity or formula SHALL be refused as any other call mixing
the two is. A symbolic condition over a colour or a surface that is itself
chosen by a symbolic condition SHALL be refused with `TypeError`.

Wherever the symbolic value is evaluated — by the framework in Python, by the
machine's engine, by the browser viewer and by OpenSCAD — the
result SHALL be the chosen side's value, and a side not chosen SHALL raise
nothing and contribute nothing to the result, whatever it holds: a square root
of a negative, a division by zero, an inverse sine out of range. That SHALL
hold where the side's subexpressions are published once in the document's
`bindings` table and evaluated before the conditional is.

Called with plain numbers, Python computes `something` and `otherwise` before
`when` receives them, as for any function, so a side that cannot be computed
raises there whether it is chosen or not; the manual SHALL say so. That
includes a model's own code wherever the framework runs it on numbers: a
model posed at its drivers' values, and a machine's laws and bounds computed
at its starting state when the simulation is built. A side that cannot be
computed at that state therefore refuses the model there, chosen or not; a
side that can be computed and gives not-a-number or an infinity does not, and
its value never reaches the result. No existing function of `machinome.math`
changes what it returns or raises.

#### Scenario: Plain numbers are computed before when sees them

- **WHEN** `when(x > 0, sqrt(x), 0)` is called with the plain number `x = -4`
- **THEN** it raises what `sqrt(-4)` raises, as before this change

#### Scenario: A machine whose unchosen side cannot be computed at its start

- **WHEN** a machine's relation law is `when(a > 1, 1 / a, 0)` and `a` starts
  at 0
- **THEN** building its simulation raises the division by zero, as the same
  law written without `when` would

#### Scenario: The seat line chooses its stop

- **WHEN** a bound is written `lambda x, h: when(h >= 1, -TRAVEL, x)` and
  evaluated with `h` at 0 and at 1
- **THEN** it is `x` at 0 and `-TRAVEL` at 1, numerically and through the
  symbolic value

#### Scenario: A plain condition returns the chosen object

- **WHEN** `when(True, a, b)` is called with `a` a symbolic value and `b` a
  number
- **THEN** the result is `a` itself and no new symbolic value is built

#### Scenario: The side not chosen does not count

- **WHEN** `when(x > 0, sqrt(x), 0)` is published for a symbolic `x` and
  evaluated at `x = -4` by the framework, the viewer and OpenSCAD
- **THEN** each gives 0, with no error and no not-a-number

#### Scenario: A shared subexpression of an unchosen side

- **WHEN** a side not chosen holds a subexpression the document publishes once
  in `bindings`, and that subexpression divides by zero at the evaluated point
- **THEN** the result is the chosen side's value and no evaluator raises

#### Scenario: Kinds must match

- **WHEN** `when(c, length, 0.0)` is written in a class body with `length` a
  `Length`, or `when(c, 1.0, '#ff0000')`, or `when(c, True, False)`, or
  `when(c, GLASS, Color('#ffffff'))` with `GLASS` a `Material`, or
  `when(c, '#ffffff', Color('#000000'))`
- **THEN** the first raises `DimensionError` and the others `TypeError`,
  whatever `c` is

#### Scenario: A declaration is not a condition

- **WHEN** a class body writes `when(flag, a, b)` with `flag` a `Flag`, or
  `when(length, a, b)` with `length` a `Length`
- **THEN** it raises `TypeError` saying a condition on a declaration belongs
  where the declaration is a value

#### Scenario: A colour choice by state

- **WHEN** a node's `color` is `when(self.live.value > 0.5, '#ff4b22',
  '#682e2a')` under a numeric and under a symbolic observation
- **THEN** the numeric result is one of the two strings and the symbolic one is
  the same two-colour choice `color_when` gives for the same arguments, and the
  call warns once at its line

#### Scenario: A surface choice by state

- **WHEN** `when(c, Color('#ff4b22'), CLEAR)` is called with `CLEAR` a
  `SurfaceMaterial`, under a plain and under a symbolic `c`
- **THEN** the plain result is one of the two objects itself and the symbolic
  one is a choice a node's `color` accepts

### Requirement: The parity corpus pins the conditional

The cross-runtime parity corpus SHALL carry cases whose published expressions
hold the conditional: over a driver; a condition that
is not a comparison; a conditional nested in a side and one nested in a
condition; and a subexpression of a side that the document publishes once in
`bindings`. A side not chosen that cannot be computed has no producer value in
plain Python and SHALL be pinned instead by tests that evaluate the published
text in the framework and in the viewer against the chosen side's value. The
corpus cases SHALL be added as a tree beside the
existing ones, changing no case already pinned. The checks that say every
emitted builtin is covered SHALL also refuse a corpus that carries no
conditional.

#### Scenario: The conditional is pinned

- **WHEN** the parity fixture is regenerated
- **THEN** it carries conditional cases with producer values, every case the
  previous fixture carried keeps its key and its expected value, and removing
  the conditional tree makes the coverage check fail naming the conditional

## REMOVED Requirements

### Requirement: Declared time base

**Reason**: No model declares or reads time (ruling 14). Every machine has one clock, in elapsed seconds from `0.0`, which never loops and which a test reads as `sim.time`; there is nothing left for a root to declare and no `time` property to scale.

**Migration**: Delete the declaration. `time = Time(loop=...)`, `time = Time.running()` and `time = Time.elapsed()` raise `TypeError` where they are written, saying what to write: a part that moved with time is a motor, `on = Driver(default=1)` and `on.drives(part, rate=...)`; what repeats is a law of the part the motor turns; what the machine remembers is a `State` with `commits`; a sequence with an end is an `Instruction`. Reading `self.time` raises `TypeError` under the `node-model` requirement "No node reads time".

### Requirement: Normalized animation time

**Reason**: The `time` property and its normalized 0..1 timeline go (rulings 9 and 14): no model reads time and no document publishes the timeline variable. An instant is elapsed seconds of the machine's clock (ruling 10).

**Migration**: "An instant is reached by running the machine from rest": `set_keyframe(t)` and `set_state(time=t)` take elapsed seconds and run the machine from rest to `t`; `set_state(**inputs)` states where the inputs stand when the machine starts; `clear_keyframe()` returns the tree to rest.

### Requirement: Qualified joint assignments affect only their addressed owner

**Reason**: A joint coordinate is no longer an entry `set_state` binds: `set_state` says where the machine's inputs stand when it starts (ruling 17), and no simulation owns a joint coordinate, so the qualified joint-coordinate assignment this requirement governed does not exist.

**Migration**: Name the input that moves the joint. A joint coordinate id given to `set_state` is refused as an undeclared name is, under "Multi-driver state binding", whose qualification and ambiguity rules govern every entry.
