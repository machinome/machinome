## MODIFIED Requirements

### Requirement: Existing-joint mate aliases obey physical endpoint identity

Bare and descendant-path references to a reused-joint mate SHALL resolve to its original child joint for sources, targets and derived-coordinate terms. Canonical endpoint comparison SHALL identify the handle, explicit child-joint path and any supported inferred-node reference as the same coordinate. Duplicate writers and repeated grouped read/target entries SHALL be refused under the existing relation rules even when their written spellings differ. A `rate=` law or a `Play` reading the coordinate it drives SHALL retain that meaning when either side names its handle, and a position law reading it SHALL be refused whichever spelling it uses. Bound self reads SHALL remain refused rather than inherit that exception. Foreign same-name declaration references SHALL not be redirected into an unrelated tree.

#### Scenario: Mixed names do not hide two writers

- **WHEN** two relations target child.turn and its reused-joint handle
- **THEN** they are refused as writers of the same physical coordinate even when their values agree

#### Scenario: A retained law can use the handle

- **WHEN** one `Play` relation reads child.turn as its retained source and targets the reused-joint handle, or reads the handle and targets child.turn
- **THEN** it retains the same original endpoint and play behavior rather than creating a cycle between two values

#### Scenario: Derived expressions use the same endpoint

- **WHEN** a derived expression combines a reused-joint handle and its child-joint reference
- **THEN** both terms resolve the same original value with the original domain/unit and existing linear-expression arithmetic

#### Scenario: A wiring source can read the handle

- **WHEN** a permitted downward wiring uses a reused-joint mate handle as its source
- **THEN** it reads the original child coordinate under existing wiring ordering/unbound rules without creating an alias slot or an additional writer of the original joint

#### Scenario: Duplicate grouped aliases are refused

- **WHEN** one grouped end lists both the handle and child joint for the same physical coordinate
- **THEN** the existing duplicate-coordinate refusal identifies them rather than handing the law that coordinate twice

#### Scenario: A foreign same-name handle is not owned here

- **WHEN** a relation names a mate declaration belonging to an unrelated assembly with matching child and mate names
- **THEN** the existing ownership refusal applies before effective path resolution

### Requirement: A relation is stated by `drives` in a class body

The system SHALL provide `drives(other, ratio=None, offset=None,
law=None, rate=None)` on every declaration that can name a coordinate — a
child declaration, a port declaration, a joint declaration, a `Driver`
declaration, a `State` declaration, a path reference and a derived
coordinate — and SHALL require no import to use it. The machine's clock
SHALL be neither a source nor a driven end of `drives`: no model names
it. `drives` SHALL be
framework vocabulary and the ONLY vocabulary for relating two coordinates:
the framework SHALL look up no method, attribute or hook of any name on a
project's node class to discover what a relation means.

A `State` declaration SHALL be admitted as a SOURCE of `drives` exactly as a
`Driver` is, and SHALL be refused as the DRIVEN end, at class definition,
naming the relation and the state.

`drives` SHALL be a STATEMENT: written bare in a class body, as
`power.drives(centre, law=going_train)`, it SHALL be recorded on the
class being defined, without being assigned to a name. Assigning its
result, `great = power.drives(centre)`, SHALL additionally name the
relation, so that a test can reach it and every message about it can
say its name; the same relation SHALL be recorded once, not twice. A
named relation read off the CLASS SHALL yield the declaration with its
two ends and its law as written; read off an INSTANCE it SHALL yield
that instance's record of the relation: its two resolved coordinates,
its law, and which direction it was solved in on the last run. A
relation that resolves to SEVERAL records — a broadcast over a repeated
child — SHALL read off an instance as the tuple of those records, in
copy order.

A relation SHALL be recorded even when it is written inside a class-body
comprehension, where the executing frame reports a copy of the
declaring namespace rather than the namespace itself.

A class's relations SHALL be enumerable off the class without
constructing an instance, base-first through the inheritance chain. A
relation written as a BARE STATEMENT has no name, and a subclass ADDS
such a relation to the relations of its bases rather than overriding
them, because a statement is not a name. A relation ASSIGNED to a name
is reachable by that name, and a subclass assigning a relation to a name
one of its bases already used SHALL REPLACE the base's: the subclass
SHALL enumerate the replacing relation and NOT the replaced one, and the
replacing relation SHALL keep the POSITION the base's held in the
enumeration, so the order of the solving pass does not shift under
inheritance — the rule a redeclared joint already obeys. The base SHALL
be unaffected: it SHALL still enumerate its own relation, and an
instance of the base SHALL still resolve, solve and record it. Reading
the name off the SUBCLASS SHALL yield the replacing declaration, and off
one of its instances that instance's record of the replacing relation;
the replaced relation SHALL never be resolved or recorded for an
instance of the subclass. A subclass names an inherited declaration
through the class that declares it — `Base.rotor.spin` — because the
base's declarations are not names of the subclass's own body, and the
framework SHALL add no other vocabulary for it.

`drives` called with no node class body executing SHALL be refused by
name, saying that a relation is class metadata. A class that carries
relations and is not an assembly SHALL be refused when the class is
created, naming the class, because only an assembly has the simulate
phase a relation is solved at the end of.

Relations declared on a class SHALL apply per instance of that class:
each realized instance SHALL resolve, solve and refuse its own,
independently of every other instance of that class.

`rate=` SHALL state a MOTOR: a part that goes at a rate while a signal is
on. With `rate=` the relation's driven coordinate SHALL move as the
machine's time passes, at the rate the relation states, in the coordinate's
units a second. A NUMBER SHALL read the relation's one source: the part goes
that many of its units a second for each unit of the source, so a source of
range 0 to 1 switches it — `enabled.drives(shaft.turn, rate=6)`. With
several sources the rate SHALL be a LAW FACTORY under the protocol of "The
law of a relation is an affine pair, or project code passed in", called
exactly once at realization with the realized owners and returning a
callable over the sources' values —
`(key & throttle).drives(crankshaft.turn, rate=engine_speed)`. `rate=` MAY
be given on the same relation together with `law=`, or with `ratio=` and
`offset=` — `(angle & running).drives(crank.turn, law=set_angle,
rate=motor)` — and the part SHALL then stand at the position that law gives
plus what the rate has carried; given alone, the part SHALL stand where it
stood when the machine started plus what the rate has carried. While the
rate is zero the part SHALL hold where it stands, and it SHALL resume from
there. The developer SHALL declare no state, no event and no time for a
motor: the machine keeps what the rate has carried as memory of its own,
under the `simulation` capability. A rate law MAY read the driven part
itself among its sources, under "A relation may name several coordinates at
each end"; a position law SHALL NOT.

A coordinate driven from a part a `rate=` relation moves — a gear train
after a motor, a crank's connecting rod, a part that swings as a law of a
turning part — SHALL compose through that part's position as a relation
composes through any intermediate coordinate, with no further declaration:
a part that swings reads its swing from the part its machine's signal
turns, and the framework has no other word for a swing.

The system SHALL refuse by name, naming the relation or level as written and
what it reads, and changing nothing:

- when a simulation is constructed over the tree: a rate law curved in a
  source when an event reads the part the rate moves;
- an event whose level is curved in the machine's clock — one reading a
  part positioned by a curved law of a part a `rate=` relation moves, as a
  swing is;
- when the signal that would cause it is sent: a rate that multiplies two
  sources gliding together; a rate curved in a source that glides; a level
  that would be of degree above two in the clock, such as a part whose rate
  glides multiplied by an input that glides; and a piecewise or kinked
  level read over a part whose rate glides;
- a run in which a part a `rate=` relation moves runs against a stop that
  retreats more slowly than the part advances, naming the rate relation and
  the level.

#### Scenario: A bare statement is recorded on the class

- **WHEN** a class body contains `power.drives(centre, law=going_train)`
  with no assignment
- **THEN** the class carries that relation, enumerable off the class
  with its two ends and its law, and no instance was constructed

#### Scenario: A named relation is one relation

- **WHEN** a class body contains `great = power.drives(centre)`
- **THEN** the class carries exactly one relation, it is named `great`,
  reading `great` off the class yields the declaration, and reading it
  off a realized instance yields that instance's resolved record

#### Scenario: A subclass adds to its base's relations

- **WHEN** a class declaring two relations is subclassed by a class
  declaring a third
- **THEN** the subclass enumerates all three, base's first, and the
  base still enumerates its two

#### Scenario: A relation outside a class body is refused

- **WHEN** project code calls `drives` on a port declaration at module
  scope or inside a method
- **THEN** it raises by name, saying a relation is declared in a class
  body and is class metadata

#### Scenario: A relation on a leaf is refused

- **WHEN** a class body of a node that is not an assembly states a
  relation
- **THEN** class creation raises naming the class and saying that a
  relation is solved at the end of a simulate phase, which only an
  assembly has

#### Scenario: Every instance solves its own relations

- **WHEN** a class stating a relation is declared twice as two children
  of one parent, and the two are bound differently
- **THEN** each instance's relation resolves and solves against its own
  coordinates, and neither reads the other's values

#### Scenario: A subclass replaces a relation of its base by name

- **WHEN** a base declares `drive = input_angle.drives(rotor.spin,
  ratio=8.0)` and a subclass declares
  `drive = free_run.drives(Base.rotor.spin, ratio=1.0)`
- **THEN** the subclass enumerates ONE relation named `drive`, the
  replacing one, at the position the base's held; an instance of the
  subclass binds `rotor.spin` from `free_run` and nothing is refused as
  doubly bound; and the base still enumerates and solves its own

#### Scenario: A bare statement stays additive

- **WHEN** a base states two bare relations and a subclass states a
  third bare one and assigns a fourth to a name no base used
- **THEN** the subclass enumerates all four, the base's first, and
  nothing was replaced

#### Scenario: A state drives a coordinate

- **WHEN** a class body states `units.drives(dial.turn, law=digit_angle)`
  where `units` is a `State`
- **THEN** the relation is recorded and solves from the state's bound value,
  exactly as it would from a driver's

#### Scenario: A motor is stated with rate

- **WHEN** a class body states `enabled.drives(shaft.turn, rate=6)`, with
  `enabled` a driver of range 0 to 1
- **THEN** the class carries one relation whose rate is `6`, no state,
  event or time is declared for it, and under a simulation the shaft goes 6
  degrees a second while `enabled` stands at 1 and holds while it stands at 0

#### Scenario: The rate of several sources is a law factory

- **WHEN** a class body states
  `(key & throttle).drives(crankshaft.turn, rate=engine_speed)`
- **THEN** `engine_speed` is called once at realization with the owners of
  `key` and `throttle` in that order, and the callable it returns receives
  their values in that order and gives the crankshaft's rate in degrees a
  second

#### Scenario: A position and a rate on one relation

- **WHEN** a class body states
  `(angle & running).drives(crank.turn, law=set_angle, rate=motor)`
- **THEN** the crank stands at the position `set_angle` gives from the two
  sources plus what `motor` has carried since the machine started

#### Scenario: A part after a motor follows it

- **WHEN** a machine states `on = Driver(default=1)`,
  `on.drives(wheel.turn, rate=360)` and
  `wheel.turn.drives(pendulum.swing, law=swing)`, and is run for 0.25
  seconds from rest
- **THEN** the pendulum stands where `swing` puts it at a wheel angle of 90
  degrees, and nothing was declared for the pendulum but its relation

#### Scenario: A bound reading a motor's part is refused

- **WHEN** a joint's range is a `Bound` reading a shaft that
  `enabled.drives(shaft.turn, rate=6)` moves, and a `Sim` is constructed
  over the tree
- **THEN** the construction is refused by name, naming the bound and the
  rate relation, and no simulation exists

### Requirement: Relations are solved from the bound side, at the end of the owning simulate phase

The system SHALL ATTEMPT the relations of a class for one instance at
the end of that instance's simulate phase: after the author's
`simulate()` has returned and before the phase is popped — so that any
motion a relation causes is that assembly's motion, tagged with it and
swept before its next run, exactly as a hand-written rotation there is.
What that attempt cannot reach SHALL be DEFERRED to the enumeration's
own fixpoint rather than refused, under the requirement "Relations defer
to a whole-tree fixpoint". A relation the attempt CAN reach SHALL be
solved there and SHALL NOT be deferred, so nothing that solves in one
instance's phase moves out of it.

Every WIRING the class declared SHALL take part in the same solve, as a
forward-only relation carrying the identity law from the parent's
coordinate to the child's, binding through the same path and so
applying the child end's declared scale. A wiring SHALL therefore bind
in the same propagation as the relations rather than before it, so a
wiring whose source coordinate is itself solved by a relation — the
arbor coordinate a train solves, wired down into the wheel and the rod
that turn with it — binds once that relation has run, instead of
finding its source unbound. A wiring SHALL be a binder like any other:
a relation that would also bind its child end is a double binding, and
the rule that binding a wired child end by hand is refused is
unchanged.

Because a value slot keeps what was bound into it, the system SHALL
make freshness explicit. At the START of an assembly's simulate phase,
before the author's `simulate()` runs, the framework SHALL clear the
value and the binder record of every coordinate THIS assembly bound
DURING ITS PREVIOUS SIMULATE PHASE — which it recorded when it bound
them — whatever bound it there: a relation, a wiring, a derived formula,
or the author's own `simulate()`. The value and the MOTION of one
binding SHALL be dropped in the same moment and by the same rule, so a
coordinate can never go on holding a value whose operations the sweep
has already removed. The only values present when the solve runs are
therefore those bound during the current enumeration of the tree: by
this author's `simulate()`, by an ancestor's wiring or relation already
applied in this enumeration, or by a driver read.

Because a coordinate this instance's own attempt reads as an END is not
necessarily the current enumeration's value — tree order runs an
ancestor's own attempt before the descendant that owns a deferred
source has cleared and rebound it, so at the moment of the read that
source may still hold what the PREVIOUS enumeration left there — an end
whose value is not yet fresh for this enumeration SHALL read as UNBOUND
for as long as the assembly that bound it is still due to attempt again
before this pass concludes: that assembly's own attempt currently
running, or one of that assembly's own descendants'. It SHALL read as
bound, unchanged, when nothing left to run in this pass will touch it
again — a value bound outside any enumeration, or one whose binder's
assembly lies outside the subtree the current pass walks, exactly as a
node the walker revisits after its owning enumeration has already
closed is allowed to trust what is already there. This SHALL NOT change
which relation is deferred versus solved once a pass concludes, and
SHALL NOT change `_enum_marker`'s own meaning or the clear-with-the-
motion rule above: it decides only what one attempt, mid-pass, is
allowed to treat as already answered.

A binding made OUTSIDE any simulate phase — in `__init__`, in a test, or
through a `render()` no walker drove — SHALL NOT be recorded and SHALL
NOT be cleared, exactly as an operation applied outside a phase is never
swept. Two assemblies that bind coordinates of one node SHALL clear only
their own. Between one enumeration and the next a coordinate SHALL go on
reading what the last enumeration bound, so a test, a serializer or a
pose capture that reads a coordinate after a walk reads the pose that
walk produced.

Solving SHALL proceed as: INVENTORY, which of the coordinates the
class's relations and wirings name currently hold a value, and what
bound each; then PROPAGATE, applying every relation with exactly one
bound end from that end — through the law's `forward` when the driver
end is bound and through its `inverse` when the driven end is —
applying every wiring whose source is bound, and solving every derived
coordinate with at most one unknown, repeatedly, until nothing changes;
then REFUSE. Within one pass the order SHALL be declaration order, and
the result SHALL NOT depend on the order the author wrote the relations
in: a train written from the power arbor forwards SHALL solve
backwards from the one arbor `simulate()` bound, with no reordering.

A relation whose ends name SEVERAL coordinates SHALL be applied when
EVERY source end is bound and no driven end is, through the law's
`forward` over all its sources, binding all its driven ends together; it
SHALL NOT be applied while any source is unbound, and it SHALL NEVER be
applied backwards. All its driven ends SHALL be CLAIMED before any of
them is bound, so a driven end something else already bound is refused
without leaving part of one law applied.

A relation SHALL bind through the same path an author's binding takes,
so the driven end's declared scale applies as it always does, a joint's
declared range refuses an out-of-range numeric value as it always does,
and a joint's body is placed by the same operations, with the same
animator tag and the same sweep, as when an author binds it. The
framework SHALL perform no unit conversion of its own: what converts is
the ratio or law the author wrote.

A BROADCAST relation SHALL be resolved into ONE RELATION PER REALIZED
COPY, and those relations SHALL take part in the solve exactly as any
other relation does: each is bound, refused and recorded on its own. They
SHALL occupy the position of the declaration in the pass order, in COPY
ORDER within it, so declaration order remains the order of the pass. A
broadcast over a repeat that realized NO copies SHALL be zero relations:
it SHALL bind nothing and refuse nothing. A broadcast SHALL cover every
copy the repeat REALIZED, whether or not a `render()` later omitted it,
because the ends of a relation resolve at realization. A NAMED broadcast
read off a realized instance SHALL yield the tuple of its per-copy
records, in copy order, where a named ordinary relation yields one
record; every message about one of those records SHALL name the copy it
applies to as well as the relation as written.

Because each class attempts its own relations in its own instance's
phase, and every instance's phase runs before its children's, a relation
declared on an ancestor and reaching a descendant's coordinate by path
SHALL be solved BEFORE that descendant's `simulate()` runs and before
that descendant's own relations are attempted, so an ancestor's value is
a descendant's boundary condition. A relation whose two ends lie in
different subtrees SHALL be solved by the class that states it, both
ends resolving from that instance.

Values SHALL pass through a relation unresolved: a symbolic driver read,
or the position of a part a `rate=` relation moves, driven through an
`Affine` or a derived formula SHALL publish an expression in the serialized document, which
the viewer evaluates with the expression math it already has, and
SHALL be a plain number under `set_state`, `set_keyframe` and the test
runner.

#### Scenario: A relation of several ends waits for its last source

- **WHEN** a class states
  `(x & y & z).drives((rod.spin, rod.lean, rod.swing, rod.rise), law=delta_rod)`
  and its `simulate()` binds `x` and `y` while a relation elsewhere in
  the tree binds `z`
- **THEN** nothing was bound while `z` was unbound, and the four driven
  ends were bound together once it was

#### Scenario: One doubly bound target leaves the others untouched

- **WHEN** the same class's `simulate()` binds `rod.swing` by hand and
  all three sources are bound
- **THEN** solving raises the doubly-bound refusal naming `rod.swing`,
  the relation and the author's binding, and `rod.spin`, `rod.lean` and
  `rod.rise` were not bound by the relation

#### Scenario: A train solves backwards from the escapement

- **WHEN** an assembly declares four arbors and states
  `power.drives(centre, law=...)`, `centre.drives(third, law=...)` and
  `third.drives(escape, law=...)` in that order, and its `simulate()`
  binds only `escape.turn`
- **THEN** `third`, `centre` and `power` are each bound through the
  inverse of their law, every arbor's body is placed, and the order the
  relations were written in changed nothing

#### Scenario: A tooth count is the only thing that has to change

- **WHEN** one arbor's declared tooth count is changed and nothing else
  in the model is edited
- **THEN** every coordinate the train solves changes accordingly, and a
  test that reads the hands against elapsed time notices

#### Scenario: The second run re-solves from the author's binding

- **WHEN** the same train is enumerated at three successive instants,
  its `simulate()` binding only `escape.turn` each time
- **THEN** at each instant the coordinates this assembly solved in the
  previous run were cleared before the author's `simulate()` ran, the
  train re-solved from the fresh escapement value, and nothing was
  refused as doubly bound and nothing stayed frozen at the first
  instant's angles

#### Scenario: A wiring whose source a relation solves binds in the same pass

- **WHEN** an assembly solves an arbor's coordinate through a relation
  and that arbor declares wirings from that coordinate down into the
  wheel and the rod that turn with it
- **THEN** both children hold the solved value after the run, the
  wiring having bound once its source was solved rather than refusing
  an unbound source

#### Scenario: A relation runs with the wirings, after the author's simulate

- **WHEN** an assembly binds one joint in `simulate()`, declares a
  wiring into a child, and states a relation from that joint to another
  child's joint
- **THEN** the author's binding is present when the solve begins, the
  wiring and the relation are both applied in it, and the motion they
  cause is tagged with that assembly and swept before its next run

#### Scenario: A root driver reaches a joint three levels down

- **WHEN** a root declares `art3 = Driver(...)` and states
  `art3.drives(shoulder.art2.art3.elbow)`
- **THEN** the elbow is bound from the driver's value on every run, the
  forearm is placed about its own axis, and no intermediate class
  declares a port

#### Scenario: A relation publishes an expression

- **WHEN** a tree whose coordinates are related by `Affine` laws and a
  derived formula is serialized with nothing bound
- **THEN** the operations of every related body carry expressions in
  the driver ids, `set_keyframe` makes them numeric and
  `clear_keyframe` symbolic again

#### Scenario: A relation into a scaled port converts once

- **WHEN** a relation drives a port that declares a scale
- **THEN** the port holds the relation's result multiplied by that
  scale, exactly as a wiring or a `connect()` gives, and the framework
  applied no other conversion

#### Scenario: A broadcast solves in declaration order, copy by copy

- **WHEN** a class declares a relation, then a broadcast over four
  copies, then a third relation, and the assembly is simulated
- **THEN** the six relations solved are the first, the four copies in
  index order, and the third, and reading the named broadcast off the
  instance yields four records in copy order

#### Scenario: A broadcast over an empty repeat states nothing

- **WHEN** a class declaring `beads = Bead().repeat(count)` with a
  resolved `count` of zero states `earth.drives(beads.travel)` and binds
  `earth`
- **THEN** the assembly simulates with nothing bound by that relation and
  nothing refused

#### Scenario: A relation places a repeated child

- **WHEN** an assembly stating a relation between two of its own
  coordinates is repeated, so several identical assemblies are realized
- **THEN** each realized assembly solves its own relation against its
  own bound values, and each places its own bodies

#### Scenario: A relation an ancestor's value reaches is not deferred

- **WHEN** a root states a relation binding a coordinate three levels
  down and that level's own class reads the coordinate in its
  `simulate()`
- **THEN** the root's relation was solved in the root's own phase, the
  descendant's `simulate()` read the bound value, and nothing was
  deferred to the enumeration's fixpoint

#### Scenario: A phase clears the value it bound by hand

- **WHEN** an assembly's `simulate()` binds a child's joint under an
  `if <coordinate> is None:` guard and the tree is enumerated three
  times
- **THEN** each run finds the coordinate unbound, binds it and places
  the body, so the body stands at the bound value on every run instead
  of standing at rest holding a stale number

#### Scenario: A deferred relation's source is read fresh on every re-pose

- **WHEN** a root states a relation sourced from a coordinate a
  descendant's own relation solves — the shape "An ancestor sources
  from a coordinate a descendant solves" — and the tree is re-posed
  three or more times with different values for whatever the descendant
  ultimately reads its source from
- **THEN** after EVERY re-pose the driven end equals the law applied to
  the source's CURRENT enumeration's value, never the value the source
  held at the end of the PREVIOUS enumeration, because the root's own
  attempt — which runs before the descendant has cleared and rebound
  that source this enumeration — reads a value still carrying the
  previous enumeration's mark as UNBOUND and defers, and the pass's own
  fixpoint solves it only once the descendant's fresh rebind has landed

### Requirement: Three refusals keep a wrong drive network from becoming a pose

The system SHALL refuse, by name, each of the following, and SHALL name
in every message the node paths of the ends, the relation as written —
its name when it has one — and the coordinates involved. A DOUBLY BOUND
coordinate SHALL be refused at the moment the relations of the instance
that would bind it are attempted: it is a contradiction and not a
question of timing, so its message stays next to the class that caused
it. The other two SHALL be refused at the END of the enumeration's
fixpoint, once every assembly's phase has run and nothing changes any
more, because until then a statement elsewhere in the tree may still
reach the coordinate:

- an UNREACHED COORDINATE: a coordinate a relation names that no
  binding and no relation reached when propagation stopped changing
  anything, its message saying what it was waiting for, and for a
  derived formula with two unknowns naming the formula and both. For a
  relation naming SEVERAL SOURCES the message SHALL name exactly the
  sources that are unbound, and not the relation's ends at large,
  because a relation whose other sources are bound is waiting for those
  and nothing else;
- a DOUBLY BOUND coordinate: a relation would bind a coordinate that
  something else already bound during this enumeration of the tree —
  the author's `simulate()`, a wiring or another relation — or a
  relation both of whose ends were already bound by other binders. Two
  relations that would give the SAME value SHALL be refused as well:
  the framework SHALL NOT compare two values to decide whether a
  redundant statement agrees, because they are ordinarily symbolic
  expressions, and the message SHALL name both binders;
- a NOT INVERTIBLE relation: the driven end is the bound one and the
  relation's law offers no inverse, or is an affine law whose ratio is
  numerically zero, or the relation is one copy of a BROADCAST, or the
  relation NAMES SEVERAL COORDINATES at either end — neither of the
  last two SHALL ever be read backwards whatever its law offers, because
  in both the values on one side cannot be recovered from the other
  without comparing or solving values, which the framework does not do.
  The message SHALL say which of those reasons applies, for a broadcast
  SHALL name the copy, and for a relation of several ends SHALL name the
  bound driven end and the sources still unbound.

Each error SHALL be of its own kind, exported from the couplings
module, so a project or a test can catch exactly one.

Every message SHALL name the class that STATED the relation, whether the
relation was solved in its own instance's phase or in the enumeration's
fixpoint, and a message about a deferred relation SHALL say that it was
deferred until the descendants had solved.

#### Scenario: A coordinate nothing reaches is refused

- **WHEN** an assembly states a relation between two coordinates and
  binds neither, and no other relation reaches either
- **THEN** solving raises naming the relation, both node paths and both
  coordinates, and says nothing bound either end

#### Scenario: An author binding and a relation are two binders

- **WHEN** an assembly's `simulate()` binds a child's joint that a
  relation of the same class also drives
- **THEN** solving raises naming the coordinate, the relation and the
  author's binding as the two binders

#### Scenario: A wired coordinate driven by a relation is refused

- **WHEN** a class both wires its coordinate into a child's joint and
  states a relation driving that same joint
- **THEN** solving raises naming the wiring and the relation as the two
  binders

#### Scenario: Two relations reaching one coordinate are refused

- **WHEN** two relations of one class drive the same coordinate, even
  with laws that would give the same value
- **THEN** solving raises naming both relations and saying the framework
  does not compare two values to decide whether they agree

#### Scenario: A non-invertible law needed backwards is refused

- **WHEN** a relation carrying a forward-only `law=` has only its driven
  end bound
- **THEN** solving raises naming the relation, its law and both ends,
  and says the law has no inverse

#### Scenario: A broadcast is never read backwards

- **WHEN** a class states `earth.drives(beads.travel)` over four copies,
  leaves `earth` unbound, and its `simulate()` binds one copy's `travel`
- **THEN** solving raises the not-invertible error naming the relation,
  the copy, the bound coordinate and the fact that a broadcast is read
  forward only, and it says so even though the identity law it carries
  would invert

#### Scenario: A relation of several sources names the unbound ones

- **WHEN** a relation of three sources has two of them bound and nothing
  reaches the third, and its driven ends are unbound
- **THEN** the enumeration raises the unreached-coordinate error naming
  the relation and the ONE unbound source, not all three

#### Scenario: A relation of several ends is never read backwards

- **WHEN** a relation of two sources and two driven ends has one driven
  end bound by the author and a source unbound
- **THEN** the enumeration raises the not-invertible error naming the
  relation, the bound driven end and the unbound source, and saying that
  a relation naming several ends is read forward only

#### Scenario: A forward-only law used forwards is fine

- **WHEN** the same relation has its DRIVER end bound instead
- **THEN** the driven end is bound through the law's forward face and
  nothing is refused

### Requirement: A relation may name several coordinates at each end

A mechanism may read several coordinates and move several. The system
SHALL let ONE relation name several coordinates as its source, several
as its driven end, or both, and SHALL hand the whole of it to the
project's own law, which reads all the sources and returns all the
driven values in one call.

The system SHALL apply such a relation in ONE DIRECTION only: it SHALL
be applied when every source end is bound, binding every driven end
together, and SHALL NEVER be read backwards, whatever inverse its law
offers — for the reason a broadcast is never read backwards, that
recovering the sources from the driven values would mean comparing or
solving values, which the framework does not do. Asked to, the system
SHALL refuse by name.

A relation naming several coordinates at either end SHALL resolve to ONE
RECORD holding all its ends, in the order written — and, where its
driven end is a broadcast, to one such record PER REALIZED COPY, each
holding that copy's driven ends. The driven ends of one record SHALL be
bound by ONE application of one law, and SHALL NOT be bound, refused or
deferred one without the others; the system SHALL claim every one of
them before it binds any.

Such a relation SHALL take part in the solve exactly as any other does:
attempted at the end of its own instance's simulate phase, DEFERRED
while any source is unbound, applied as soon as the whole tree's
propagation binds the last of them, and refused only when nothing
changes any more. Its motion SHALL be the motion of the assembly that
stated it, tagged, swept and cleared with the rest of that assembly's
motion.

Values SHALL pass through it unresolved, exactly as through any other
relation: a law over several symbolic sources publishes several
expressions, one per driven end, and the operations they lower to are
those the same bindings written by hand would produce.

A coordinate named BOTH as a source and as a driven end of ONE such
relation SHALL be a READ of that driven end: the law SHALL be handed its
owner exactly as it is handed any source's owner, in the position the
source group writes it, and what the law reads there SHALL be the value
the coordinate HOLDS and never a value that same application is about to
give it. Such a relation SHALL be recognized only where an end names
SEVERAL coordinates and SHALL be applied FORWARD only like any other
relation of several ends. Only a RATE law SHALL read it: a relation
carrying `rate=` and no `law=` is a part that goes at the rate its rate law
gives from what it reads, its own position included —
`(enabled & wind & shaft.turn).drives(shaft.turn, rate=powered)` — and the
explicit `Play` law reads its retained coordinate under "A play law states
retained clearance contact". A POSITION law SHALL NOT read the coordinate
it drives.

Such a relation SHALL drive exactly ONE coordinate. A relation whose
driven end is a GROUP and whose source group names any member of that
group SHALL be REFUSED at class definition, naming the relation and the
coordinate, and saying that a relation reading its own driven end drives
one coordinate — whether that member reads ITSELF or a SIBLING driven end
of the same group. Where the driven end is a BROADCAST the relation still
drives one coordinate per copy, and the source group's repeated member —
the same broadcast — SHALL resolve per copy exactly as the driven end
does, so each copy reads ITSELF and each copy is its own record. A
coordinate named twice within ONE group SHALL stay refused, and a read of
a coordinate some OTHER relation drives SHALL stay the ordinary source it
has always been.

A relation whose source group names its own driven end and whose law is
a POSITION law — a `law=` that is not a `Play`, with or without `rate=`
beside it — SHALL be REFUSED by name at the close of the enumeration,
naming the relation and the class that stated it and saying that a position
law may not read the coordinate it drives and that what such a law
remembers is restated with a `State` written by committing relations —
rather than standing silently inert over a coordinate nothing moves.

A relation naming ONE coordinate at each end whose source IS its driven
end — `wheel.turn.drives(wheel.turn)`, or the same coordinate spelled
two ways: a node standing for its one joint and that joint's path, or a
reused-joint mate's handle and the joint it reuses — is NOT a read of
its driven end, and SHALL be REFUSED at class definition, after the
checks either end already has, naming the relation as written and saying
that its one source is its own driven end, so that it has no other value
to compute the driven one from, and how a relation that reads the
coordinate it drives is written instead: with another source beside it, as
a rate law (`rate=`) or a `Play`.

#### Scenario: A pawl deflects from two drums

- **WHEN** a position states
  `(count & next_count).drives(sautoir.pawl.swing, law=pawl_deflection)`
  and both ports are bound
- **THEN** the law was handed the tuple of the two sources' owners and
  the pawl's node, its `forward` was called with the two values in the
  order written, and the pawl's swing holds the one value it returned

#### Scenario: Three sources and four driven ends on every copy

- **WHEN** a delta printer declaring `rods = Rod().repeat(6)` states
  `(x & y & z).drives((rods.spin, rods.lean, rods.swing, rods.rise), law=delta_rod)`
  and binds its three drivers
- **THEN** each of the six rods holds its own four values, each copy's
  law was called once at realization with that copy, and each rod's body
  is placed by the four bindings exactly as if they had been written by
  hand

#### Scenario: Several sources and one driven end

- **WHEN** the same printer states
  `(x & y & z).drives(towers.height, law=delta_carriage)` over three
  repeated towers
- **THEN** each tower's height holds the value its own law returned, and
  the law returned that value rather than a sequence

#### Scenario: A relation of several ends is not applied while a source is unbound

- **WHEN** a relation of three sources has only two of them bound when
  its own instance's relations are attempted, and nothing else in the
  tree binds the third
- **THEN** nothing was bound by it, and the enumeration refuses naming
  the relation and the unbound source

#### Scenario: The driven ends of one law are bound together

- **WHEN** a relation of four driven ends is applied and one of those
  coordinates was already bound by the author's `simulate()`
- **THEN** the doubly-bound refusal names that coordinate and its two
  binders, and none of the other three was bound

#### Scenario: A rate law reads the part it drives

- **WHEN** a class states
  `(enabled & wind & shaft.turn).drives(shaft.turn, rate=powered)`
- **THEN** class definition succeeds, `powered` is called with the owners
  of `enabled`, `wind` and the shaft in that order, the callable it returns
  reads the position the shaft holds, and the relation's one record names
  `shaft.turn` as both a source and its driven end

#### Scenario: A driven group with a self-read is refused

- **WHEN** a class states
  `(crank & lever.swing & pawl.turn).drives((lever.swing, pawl.turn), law=hysteresis)`
- **THEN** class definition raises naming the relation and the coordinate
  read, and saying that a relation reading its own driven end drives one
  coordinate

#### Scenario: Each copy of a broadcast reads itself

- **WHEN** a class declaring `wheels = Wheel().repeat(6)` states
  `(ring & wheels.turn).drives(wheels.turn, law=missing_tooth)`
- **THEN** class definition succeeds although the source group names a
  broadcast, and the relation resolves to six records, one per copy, each
  naming that copy's OWN turn, rather than the first copy's, as both a
  source and its driven end

#### Scenario: A coordinate named twice in one group is still refused

- **WHEN** a class states
  `(rack & wheel.turn & wheel.turn).drives(wheel.turn, law=...)`
- **THEN** class definition raises naming the relation and the
  coordinate, because one value would take two positions of the law

#### Scenario: A position law reading its own driven end is refused

- **WHEN** a root states
  `(rack & wheel.turn).drives(wheel.turn, law=missing_tooth)` and the
  tree is rendered
- **THEN** the enumeration refuses at its close naming the relation and
  the class that stated it, and says that a position law may not read the
  coordinate it drives and that what it remembers is restated with a
  `State` written by committing relations

#### Scenario: A relation whose one source is its own driven end is refused

- **WHEN** a class states `wheel.turn.drives(wheel.turn)`, with or without
  a `law=`; or `turn.drives(turn)` over a port it declares; or
  `wheel.drives(wheel.turn)`, `wheel` declaring that one joint; or
  `mount = body.axle.on(seat, body.turn)` and `mount.drives(body.turn)`
- **THEN** class definition raises, naming the relation as written and
  saying that its one source is its own driven end, and pointing to a
  law that names another source beside it; while `crank.drives(crank)`
  over a `Driver` and `wheels.turn.drives(wheels.turn)` over a repeat
  are still refused by their own end checks, with their own messages

### Requirement: A grouped source commits states at an event

The system SHALL provide `commits(targets, at=, law=)` beside `drives`, on
every declaration that can name a coordinate and on the `&` group built from
them, requiring no import to use it, and SHALL be a STATEMENT recorded on the
class being defined exactly as `drives` is: bare, or assigned to a name that
reaches it and appears in every message about it. Read off the CLASS a named
committing relation SHALL yield the declaration with its sources, its targets
and its two factories as written; read off an INSTANCE it SHALL yield that
instance's resolved record. `commits` called with no node class body
executing SHALL be refused by name, and a class carrying one that is not an
assembly SHALL be refused when the class is created, by the rules `drives`
already obeys.

`targets` SHALL name one `State` or several, written as a tuple or with `&`,
in the order written. Every target SHALL be a `State`. A target that is not
one, and a target named TWICE among the targets of that relation, SHALL each
be refused at class definition, naming the relation as written and the
coordinate. The duplicate judgement SHALL be made on the target's PATH AS
WRITTEN — the path to the node that declares the state plus the local name —
and never on the local name alone: two children of one class each declare
their own state, so `a.digit` and `b.digit` are two targets and one relation
MAY name both.

A `State` a SECOND committing relation also targets SHALL NOT be refused,
neither at class definition nor at simulation construction: a value the
machine writes at two different events — a register digit written by the
stroke that adds to it and by the clearing reach that zeroes it — has two
writers and exactly one answer at each event. Two relations that would write
one state AT ONE EVENT are refused as the run's own conflict, by the
simulation capability, and nothing about that judgement belongs to a class
body, which cannot see a landing.

Every source SHALL be a `Driver`, a `State`, or a joint coordinate, read as
where the part stands whatever places it: a `rate=` relation, a law, a play,
a mate, or several of them one after the other; or a port a `rate=` relation
stated earlier in the same class body drives, read as that relation carries it;
the
same `&` group grammar applies, flat and left-associative, with the same
missing-parentheses refusal. Any other port, or a derived coordinate, named as a source
SHALL be refused at class definition, by name, saying to name the joint it
moves, or the drivers and states it follows. A source group MAY name a target of the same
relation: that is a READ of that target's value, and it SHALL be handed to
both factories in the position the group writes it.

The machine's clock SHALL NOT be named by a committing relation, as a
source or as a target: no model names the clock, and what an event reads of
the passing of time it reads through the position of a part a `rate=`
relation moves. No relation writes the clock.

A class body has no name `time` of the system's to refuse — no model
declares time — so the system SHALL NOT claim a refusal it cannot raise
there, and SHALL instead make the `&` group's refusals SYMMETRIC. A LEFT operand of `&` that is not a
coordinate SHALL be refused by name exactly as a right operand already is,
naming the operand and saying a group is a group of coordinates; where that
operand is a MODULE the message SHALL add that no model names the
machine's clock, and that a part moving as time passes is written with
`rate=`. That refusal SHALL be reached
only where the left operand carries no `&` of its own, so every group the
system admits today SHALL be admitted unchanged. A body that binds no `time`
at all SHALL raise Python's own `NameError` before any declaration is
reached, and the system SHALL promise no message of its own there.

`at` and `law` SHALL both be required and SHALL both follow the law-factory
protocol this capability already states: a callable of two arguments, called
exactly ONCE at realization with the realized owners — one owner for a side
naming one coordinate, the tuple of owners in written order for a side naming
several — returning a callable over the sources' values, one positional
argument per source in written order. Neither SHALL receive an event object,
a runtime handle, or any mutable state of a run, and a committing relation
SHALL add no second face to a law. `ratio=` and `offset=` SHALL be refused
with `commits`, a committing relation having no affine default; a `.repeat()`
broadcast on either side SHALL be refused by name.

Both factories SHALL read and write NATIVE values: a commit law receives its
sources as the state bank holds them and returns values in the same units,
and a returned value SHALL NOT be passed through the design-unit conversion
a driver applies to a move target. A target declaring `dtype=int` SHALL take
the nearest whole native unit, rounded once at the commit; a target declaring
a `scale` SHALL take the returned value unrescaled.

`targets` MAY name a state through a PATH to the node that declares it,
`carriage.result.units.digit`, exactly as a source may — a state belongs to
the part that holds the value, and the relation belongs to the assembly that
can see both ends.

A `State` SHALL be refused as the driven end of `drives`, at class
definition, naming the relation and the state: a state is written by its
committing relation and by nothing else. A `State` MAY be a SOURCE of
`drives`, exactly as a `Driver` may, which is how the pose is fed from the
state.

#### Scenario: A bare commits is recorded on the class

- **WHEN** a class body contains
  `(crank & units & tens).commits((units, tens), at=strokes, law=advance)`
  with no assignment
- **THEN** the class carries that committing relation, enumerable off the
  class with its sources, its targets and its two factories, and no instance
  was constructed

#### Scenario: A named committing relation resolves per instance

- **WHEN** a class body contains
  `stroke = (crank & result).commits(result, at=strokes, law=registers)` and
  two instances of that class are realized
- **THEN** reading `stroke` off the class yields the declaration, reading it
  off each instance yields that instance's own record, and each factory was
  called once per instance with that instance's realized owners

#### Scenario: A target is named through a path

- **WHEN** a root's class body states
  `(ring & dial.digit).commits(dial.digit, at=reach, law=clear)`, where
  `digit` is a `State` declared on the `dial` CHILD and not on the root
- **THEN** the relation is recorded on the root, both factories are handed
  the realized `dial`'s own `digit` owner, the state enumerates as
  `dial.digit`, and committing it writes that child's value

#### Scenario: A source group may name its own target

- **WHEN** a committing relation is written
  `(ring & digit).commits(digit, at=reach, law=clear)`
- **THEN** it is admitted, and both factories are handed the digit's owner in
  the position the group writes it

#### Scenario: Two relations may target one state

- **WHEN** one class body states two committing relations both naming
  `units` among their targets, on two different event levels
- **THEN** the class is created carrying both, and each resolves on an
  instance with its own two factories called once

#### Scenario: One relation naming one target twice is refused

- **WHEN** a class body states `.commits((a.digit, a.digit), at=..., law=...)`
- **THEN** class definition fails printing the path `a.digit` and saying a
  target is named once

#### Scenario: Two children of one class are two targets

- **WHEN** a class body states
  `(crank & a.digit & b.digit).commits((a.digit, b.digit), at=..., law=...)`
  where `a` and `b` are two children of ONE class declaring `digit`
- **THEN** the relation is recorded with two targets, and committing it
  writes each child's own value

#### Scenario: A state as a driven end is refused

- **WHEN** a class body states `crank.drives(units)` where `units` is a
  `State`
- **THEN** class definition fails naming the relation and the state, and says
  a state is written by its committing relation

#### Scenario: A ratio with commits is refused

- **WHEN** a class body states `.commits(units, ratio=2.0)`
- **THEN** class definition fails naming the relation, saying a committing
  relation has no affine default and requires `at` and `law`

#### Scenario: A broadcast commits is refused

- **WHEN** a committing relation names a path through a `.repeat()`ed child
  on either side
- **THEN** class definition fails by name

#### Scenario: An event reads a motor's part

- **WHEN** a class body states `on.drives(shaft.turn, rate=6)` and
  `(shaft.turn & turns).commits(turns, at=whole_turns, law=count)`
- **THEN** the class carries that committing relation with two sources in
  written order, both factories are called once at realization, and each
  returned callable receives the shaft's position first and the state's
  value second

#### Scenario: An event reads a part a law places

- **WHEN** a class body states `(screw & kept).drives(carriage.travel,
  law=lead)` and
  `(carriage.travel & kept).commits(kept, at=past_stop, law=caught_at)`
- **THEN** the class carries that committing relation with two sources in
  written order, and each returned callable receives where the carriage
  stands first and the state's value second

#### Scenario: A body that names the module time, and the group refuses it

- **WHEN** a module that imported the stdlib `time` contains a class body
  writing `time & engaged` among a committing relation's sources
- **THEN** class definition fails naming the operand, saying a group is a
  group of coordinates, and saying that no model names the machine's clock
  and that a part moving as time passes is written with `rate=`

#### Scenario: A body that binds no time at all gets Python's own answer

- **WHEN** a class body names `time` in a group and
  nothing in the module or the builtins binds that name
- **THEN** `NameError` is raised before any declaration of the framework is
  reached, and no framework refusal is claimed for that case

#### Scenario: A group of coordinates is admitted unchanged

- **WHEN** any group the system admits today is written, its left operand
  being a coordinate, a declaration or a group
- **THEN** it is built exactly as it is built today, the left operand's own
  `&` answering, and the left-operand refusal is never reached

### Requirement: A play law states retained clearance contact

The system SHALL export `Play(low=, high=)` from `machinome.simulation` for use as the `law=` of one relation written `(source & retained).drives(retained, law=Play(...))`.  It SHALL require finite native-unit offsets with `low < high`, one scalar source, and one scalar driven coordinate named as the second source, and it SHALL hold on every machine, carried by memory the simulation keeps under the `simulation` capability.  It SHALL preserve every callable `law=` relation unchanged.

The explicit `Play` declaration SHALL be the one exception to the
callable-factory protocol in "The law of a relation is an affine pair, or
project code passed in". It SHALL NOT be called as a factory or interpreted
as an ordinary stateless forward law; the existing callable protocol remains
unchanged for every other law.

#### Scenario: A dial states two contact flanks
- **WHEN** an assembly states `(dial & wheel.turn).drives(wheel.turn, law=Play(low=-329, high=3))`
- **THEN** the relation records one play law whose source is `dial`, retained and driven coordinate are `wheel.turn`, and contact offsets are `-329` and `3`

#### Scenario: Invalid offsets are refused
- **WHEN** either offset is non-finite or `low >= high`
- **THEN** class construction fails naming `Play`, both values, and the finite ordered requirement

#### Scenario: An unsupported relation shape is refused
- **WHEN** `Play` is used with another number or order of sources, a different driven coordinate, or a group
- **THEN** construction refuses the relation and states the exact `(source & retained).drives(retained, ...)` shape

#### Scenario: A callable law reading its retained coordinate is not a play
- **WHEN** a relation `(source & retained).drives(retained, law=...)` uses a callable law and does not name `Play`
- **THEN** the enumeration refuses it at its close, saying a position law may not read the coordinate it drives, and no play behavior is inferred

## REMOVED Requirements

### Requirement: A running clock is a read-only source of drives

**Reason**: The clock is no source of a relation: no model names time (ruling 14), and `time = Time.running()` is refused where it is written. A part that moved with the clock is a motor.

**Migration**: `time.drives(part, ratio=r)` becomes `on = Driver(default=1)` and `on.drives(part, rate=r)`; a law of the time and of other sources becomes a `rate=` law of those sources, under "A relation is stated by `drives` in a class body"; what repeats is a law of the part the motor turns.

### Requirement: Terminal retained follower

**Reason**: `Follow` is dropped (the pilot, 20 December 2026) with the engine that ran it.

**Migration**: `Follow(...)` raises `TypeError` where it is written, saying to write a `State` written by committing relations and a `drives` whose law reads it, as the Curta's ball is written.

### Requirement: An explicit two-envelope retained Follow relation

**Reason**: `Follow` is dropped (the pilot, 20 December 2026) with the engine that ran it.

**Migration**: `Follow(...)` raises `TypeError` where it is written, saying to write a `State` written by committing relations and a `drives` whose law reads it, as the Curta's ball is written.

### Requirement: Follow requires matched physical bounds

**Reason**: `Follow` is dropped (the pilot, 20 December 2026) with the engine that ran it.

**Migration**: `Follow(...)` raises `TypeError` where it is written, saying to write a `State` written by committing relations and a `drives` whose law reads it, as the Curta's ball is written.
