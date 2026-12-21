## MODIFIED Requirements

### Requirement: Binding a joint places the body

The system SHALL move the node a joint is declared on when that joint's
coordinate is bound, composing the motion onto the node's rest
placement. Motion composes innermost — in the node's own frame, before
the placement its parent's `render()` applied — and a class-declared
joint's `axis`, `at` and further points are ALREADY stated in that frame
(see "A joint is stated in the frame of whoever declares it"), so the
framework SHALL use them as they resolved, without transforming them
through the rest placement or through anything else. A SITE-declared
joint's are stated one placement out, in the declaring parent's frame,
and the framework SHALL carry every one of its directions and every one
of its points into the node's own frame through the inverse of the node's
rest placement — the node's non-motion operations composed in list order
— before using them, so that its operations too are placed innermost. It
SHALL apply, as operations of that node:

- for a `Revolute`, `translate(-anchor)`, `rotate(value, axis)`,
  `translate(anchor)` in the node's own frame, in that order, the two
  centring translations OMITTED when every component of the anchor
  is zero within `1e-9`, so a joint through the node's own origin
  produces one rotation and nothing else;
- for a `Prismatic`, `translate(value * axis)` along the unit axis in
  the node's own frame, each component of the translation being a plain
  numeric `0` where the corresponding axis component is zero, rather
  than an expression multiplied by zero;
- for an `Orbit`, ONE translation in the node's own frame, being the
  displacement the carried point undergoes when it is turned by the bound
  value about the line. Writing `n` for the unit axis,
  `a` for the anchor, `p` for the carried point, `v` for the
  component of `p - a` across the line and `b` for `n` crossed with `v`,
  that displacement SHALL be `(cos(value) - 1) * v + sin(value) * b`,
  computed in DEGREES through the framework's own trigonometry so a
  symbolic value publishes an expression the viewer already evaluates.
  Each component whose `v` and `b` entries are both zero within `1e-9`
  SHALL be a plain numeric `0`, for the reason a `Prismatic`'s are. The
  operation SHALL carry no rotation at all: the composed transform's
  rotation block SHALL be unchanged by the binding, at every value, which
  is what it means for an orbit to carry a body without turning it;
- for a `Free`, up to SIX operations in the node's own frame — the
  centring pair around three rotations about the node's own three unit
  directions, and one translation outermost — as "A free joint places a
  floating body by a fixed composition" states.

A joint owning SEVERAL coordinates SHALL be re-placed in full whenever
ANY of them is bound, from the values its coordinates then hold, so its
composition never depends on the order they were bound in; an unbound
coordinate of such a joint SHALL contribute no motion while still reading
as unbound.

The operations SHALL be the framework's ordinary rotation and
translation objects, and the bound value SHALL be carried into them
unresolved, so a symbolic binding publishes a symbolic angle or offset
in the serialized document and the viewer evaluates it with the
expression math it already has. The axis and the anchor SHALL be plain
numbers by the time they are used.

The motion SHALL be applied at the moment of binding, so code that binds
a joint and then reads or measures the node sees the moved body. Binding
one joint twice SHALL leave one motion, the last: the framework SHALL
remove the operations the previous binding of that joint applied before
applying the new ones, tolerating operations a sweep has already dropped
from the node.

A joint's operations SHALL always be placed as motion — innermost,
before every rest operation — and marked as motion, WHATEVER lifecycle
phase is current, because by the time they are placed they are stated in
the node's own frame and an operation appended after the rest placement
would be read in the parent's frame instead. That holds for a
site-declared joint as much as for a class-declared one: its arguments
were carried into the node's own frame first, so its run occupies its own
position in the one composition order above rather than a second position
outside the rest placement. Under a `simulate()` phase they
SHALL additionally be tagged with that assembly and swept before its next
run, exactly as a hand-written rotation there is — the assembly whose
`simulate()` bound it owns the tag, whether the joint is its own or a
child's. Bound outside any lifecycle phase — a test binding a joint
directly, a script posing a tree — they SHALL be untagged, so no sweep
removes them, and they SHALL persist until that same joint is bound
again.

**A node's motion SHALL compose innermost-first as the operations of its
joints in that node's joint order, each joint's own operations contiguous
and in the order that joint's placement produces them, followed by every
hand-written motion in the order it was applied.** A node's joint order
SHALL be its class's declaration order with the declaration site's
contribution folded in: a site-declared joint whose name the class also
declares REPLACES that declaration and keeps its position, exactly as a
subclass redeclaring an inherited joint does, and a site-declared joint
of a new name follows every class-declared joint, in the order the
keywords were written. That is: the FIRST joint of that order is applied
closest to the body and the last is outermost, WHATEVER order the
joints' coordinates were bound in — by hand, by a wiring, by a relation,
or by several relations a solver reached in an order the class body does
not show — and whatever order they were bound in on a previous run. A
joint's operations SHALL be one unbroken run, so a joint whose placement
produces several operations occupies exactly one position in that order,
and a joint whose placement produces ONE operation occupies exactly one
position in it too. A joint owning several coordinates SHALL occupy ONE
position as well, however many operations its placement produces and
however many of its coordinates are bound. Hand-written motion SHALL sit
OUTSIDE the whole joint block, keeping its call order among itself.
Re-binding one joint of several SHALL return its operations to its own
position rather than moving them relative to its siblings, and the
composition after a sweep and a re-bind SHALL be the same as before it,
including when two independent assemblies each animate a different joint
of one node. A node's rest placement SHALL be unaffected: it is what the
whole motion block is composed inside.

#### Scenario: A pivot away from the origin turns as Thor turns it

- **WHEN** a parent's `render()` places a forearm with
  `rotate(90, [1, 0, 0])` then `translate([0, 241.5, 68])`, the forearm
  declares `elbow = Revolute(axis=(0, 1, 0), at=(0, 0, 81.5),
  unit='deg')` — its own frame's statement of the line Thor's `art2.py`
  calls `ELBOW_PIVOT_AXIS` through `ELBOW_PIVOT` — and the parent's
  `simulate()` binds `elbow` to `30`
- **THEN** the forearm's operations begin with
  `translate([0, 0, -81.5])`, `rotate(30, [0, 1, 0])`,
  `translate([0, 0, 81.5])`, followed by the two rest operations
  unchanged, and nothing was inverted to get there

#### Scenario: A joint through the placed origin needs no anchor

- **WHEN** an arbor placed by `translate([x, y, 0])` declares
  `turn = Revolute(axis=(0, 0, 1), unit='deg')` with no `at` and is
  bound to an angle
- **THEN** its motion is one rotation about `[0, 0, 1]` in its own
  frame, with no centring translations, and the whole body turns at its
  bearing

#### Scenario: A joint bound outside any lifecycle phase still moves the body

- **WHEN** a test realizes a node, places it by hand and binds its joint
  with no `render()` or `simulate()` running
- **THEN** the joint's operations sit before the rest placement, marked
  as motion and tagged with no animator, the body is placed about the
  line its own frame stated, and binding the joint again replaces
  them rather than adding to them

#### Scenario: A slide moves along its axis

- **WHEN** a carriage declaring
  `travel = Prismatic(axis=(1, 0, 0), range=(0, 200), unit='mm')` is
  bound to `120`, its parent having placed it with
  `rotate(90, [0, 0, 1])`
- **THEN** the carriage carries one translation of 120 along its OWN `x`,
  published as `['120', '0', '0']` with plain numeric zeros in the two
  idle components, and its declared `at` changed nothing

#### Scenario: A carried body moves without turning

- **WHEN** a disk placed away from the parent's origin declares
  `orbit = Orbit(axis=(0, 0, 1), carries=(0, 2.5, 0), unit='deg')` and
  the coordinate is bound to a series of angles
- **THEN** the disk carries exactly one translation at each binding, the
  composed transform's rotation block is unchanged from the rest
  placement's at every one of them, and the carried point lies at each
  angle where turning it about the joint's line would put it

#### Scenario: An orbit composes with a turn of the same body

- **WHEN** a disk declares `spin = Revolute(...)` about its own centre
  and then `orbit = Orbit(...)` about a line of its own frame, and both
  coordinates are bound in either order
- **THEN** the spin's run is innermost and the orbit's single
  translation outermost, the body spins about its own moving centre, and
  the pose is the same whichever order the two were bound in

#### Scenario: The bound value stays symbolic

- **WHEN** a joint is bound from an expression in a driver and the tree
  is serialized with nothing bound
- **THEN** the published operation carries that expression as its angle,
  and `set_keyframe` makes it numeric and `clear_keyframe` symbolic
  again, exactly as a hand-written rotation does

#### Scenario: An orbit's translation stays symbolic

- **WHEN** an orbit is bound from an expression in a driver and the tree
  is serialized with nothing bound
- **THEN** its published translation carries the two trigonometric
  expressions in that value, in degrees, through the same builtins the
  viewer already evaluates, with a plain numeric zero in any component
  the circle does not reach; and `set_keyframe` makes them numeric and
  `clear_keyframe` symbolic again

#### Scenario: Two joints on one body compose in declaration order

- **WHEN** a class declares `pivot = Revolute(...)` at an anchor away
  from its own origin and then `slide = Prismatic(...)` along an axis
  the pivot turns, and one assembly binds `pivot` then `slide` while
  another binds `slide` then `pivot`
- **THEN** both nodes carry the same operations in the same order — the
  pivot's run first, innermost, then the slide's — and both are placed
  by the same composed transform, the slide applied outside the pivot

#### Scenario: The order a solver reaches two joints in changes nothing

- **WHEN** two `Revolute`s declared on one body, `spin` then `orbit`,
  are both bound by relations from one shaft coordinate, and the two
  relation statements are then written in the other order
- **THEN** the body is placed identically in both cases, with `spin`
  applied inside `orbit`, and the composition is what the class body
  reads rather than what the solve order was

#### Scenario: Re-binding one joint of several keeps the order

- **WHEN** a node's first-declared and second-declared joints are bound
  in turn, and then the first-declared one is bound again to a new value
- **THEN** the node carries one motion per joint, the first-declared
  joint's operations are still innermost, and the composed transform is
  the same as if the two had been bound once in either order

#### Scenario: Re-binding is absolute

- **WHEN** an assembly binding a child's joint is simulated twice at the
  same instant, and once more at another
- **THEN** the child carries exactly one joint motion each time, for
  that instant, with nothing accumulated

#### Scenario: Hand-written motion and joint motion coexist

- **WHEN** an assembly's `simulate()` rotates a child by hand, then
  binds that child's joint, then translates the same child by hand again
- **THEN** the child's operations read: the joint's run first, innermost;
  then the hand-written rotation and the hand-written translation in the
  order they were called; then the child's rest placement — and all the
  motion is swept before the next run

#### Scenario: Inherited joints compose inside a subclass's own

- **WHEN** a base class declares `a` then `b`, a subclass declares `c`
  and redeclares `a` with a different anchor, and all three are bound
- **THEN** the body is placed with `a` innermost, then `b`, then `c`
  outermost, and `a` moves about the subclass's anchor, read in the
  subclass's own body frame like every other class-declared joint

#### Scenario: Two assemblies animating one node keep each other's order

- **WHEN** one assembly binds the first-declared joint of a node, a
  second assembly binds its second-declared joint, and the first
  assembly is then walked again so its previous operations are swept and
  re-applied
- **THEN** the first-declared joint's operations are innermost of the
  second's, before and after the sweep, and each assembly's sweep
  removed only what it tagged

#### Scenario: A joint bound by the node's own simulate moves it

- **WHEN** an assembly declaring its own joint binds it in its own
  `simulate()` from a port it was handed
- **THEN** the assembly itself carries the joint motion, tagged with
  itself, and it is swept before its own next run

#### Scenario: A serialized node reads innermost-first

- **WHEN** a node carrying two bound joints and one hand-written motion
  is serialized
- **THEN** its published operations list reads, in order, the
  first-declared joint's operations, the second-declared joint's, the
  hand-written motion, and the rest placement, so a viewer applying them
  in list order reproduces the same pose the framework composed

#### Scenario: A joint's line does not move when the rest placement changes

- **WHEN** two instances of one class declaring
  `turn = Revolute(axis=(0, 0, 1), at=(0, 10, 0), unit='deg')` are placed
  by their parents with two different rotations and translations, and both
  are bound to the same angle
- **THEN** both carry identical joint operations, and each body turns
  about the line its own frame states

#### Scenario: A six-coordinate joint is one unbroken run at its own slot

- **WHEN** a class declares `slide = Prismatic(...)`, `pose = Free()` and
  `spin = Revolute(...)` at an off-origin anchor, and an assembly binds
  their coordinates in a scrambled order with a hand-written rotation in
  between
- **THEN** the node's operations read the slide, then every operation the
  free joint placed unbroken, then the revolute's three, then the
  hand-written rotation, then the rest placement — and re-binding one
  coordinate of the free joint returns its whole run to that same
  position

#### Scenario: A site joint's run sits at its own slot, inside the rest placement

- **WHEN** a drive declares `disk = CycloidalDisk(orbit=Orbit(axis=(0, 0, 1), unit='deg'))`,
  the disk's own class declares `spin = Revolute(axis=(0, 0, 1), unit='deg')`,
  the drive places the disk with a translation, and both coordinates are
  bound
- **THEN** the disk's operations read, innermost first, the `spin` run,
  then the `orbit` run, then the rest placement — the class's joint
  closest to the body and the site's outside it — and the composed pose
  is the one the same two joints produced when both were declared on the
  class

#### Scenario: A site joint of a name the class declares keeps that slot

- **WHEN** a class declares `pip` then `mcp` and a parent's declaration
  site redeclares both with its own arguments, and both are bound
- **THEN** `pip`'s run is still innermost of the two, the site's
  arguments are the ones used, and no other freedom of that body changed
  position

#### Scenario: One declaration, one set of arguments, one carry per copy

- **WHEN** a parent declares `bearings = Bearing(orbit=Orbit(axis=(0, 0, 1), unit='deg')).repeat(4)`
  and places the four copies at four different points, and a relation
  broadcasts one angle to all four
- **THEN** the four copies resolved identical joint arguments, each was
  carried through its OWN rest placement, and each travels its own circle
  at its own radius and phase

### Requirement: Joint arguments resolve against the instance at realization

The system SHALL resolve a joint's `axis`, `at`, `range` and, where the
joint declares one, its further points such as an `Orbit`'s `carries`,
against the DECLARER: for a class-declared joint, each realized instance
of the declaring class, at realization, once its parameters are resolved;
for a SITE-declared joint, the realized DECLARING PARENT, at the moment
the child is realized, once that parent's parameters are resolved and its
`check()` has run. Each component MAY be a plain number, a
declared-parameter token, or a derived formula over such tokens,
resolved against that declarer's values exactly as a child
declaration's arguments are; `axis`, `at`, `carries` or `range` as a
whole MAY instead be a callable of ONE argument, which the framework
SHALL call with the realized DECLARER — the node itself for a
class-declared joint, the declaring parent for a site-declared one — and
which SHALL return the components as plain numbers. EITHER BOUND of a
`range` pair MAY instead be `None`, meaning unbounded on that side, or
a CALLABLE of one argument, which states the bound as an expression
over the joint's OWN COORDINATE and which the framework SHALL NOT
resolve to a number at realization — it is applied where the bound is
used, under the requirement "A declared range refuses a binding outside
it" — or a `Bound(expression, reads=(...))`, which states the bound as
an expression over the joint's own coordinate AND the coordinates it
names. `expression` SHALL be a callable applied to the joint's own
coordinate first and then to each read in the order `reads` states
them, so a `Bound` with no reads means exactly what the one-argument
callable means. Each read SHALL be named as a relation's end is named
in a class body — a joint or port that body owns, a path through child
declarations, or a driver of the declaring class, including a moving mate reference
identifying its generated child joint — and SHALL be
refused at CLASS DEFINITION by the same rules: a declaration held in a
list, a repeated child, a child whose class declares no joint or
several, a driver read sideways, and, additionally, a read that names
the bounded coordinate itself. A Bound returned by a mate's whole-range
function SHALL receive these same reference and self-read checks when the
returned pair becomes available at realization; read values SHALL still
remain unresolved until ordinary evaluation. Under a simulation a read
SHALL additionally be a declared driver, a declared state or a joint
coordinate a chain from the machine's bank reaches — a read of a plain port
or a derived coordinate being refused when the `Sim` is constructed, under
the simulation requirement "A range bound may read other coordinates";
outside a simulation such a read is resolved and judged like any other. A
`Bound`'s reads SHALL be resolved against the joint's DECLARER — the
node itself for a class-declared joint, the declaring parent for a
site-declared one, or the declaring assembly for a joint generated by a
mate — where the values
are needed and never at realization: at the close of the enumeration
that bound the coordinate, and when a `Sim` is constructed over the
tree. A callable given as the whole `range` and a
callable or `Bound` given as one of its bounds SHALL be told apart by
POSITION and SHALL keep their separate meanings. A site-declared
joint's callable SHALL be able to read the declaring parent's resolved
parameters and flags and anything that parent's own `__init__` has set,
and SHALL NOT be able to read the child's placement, which does not exist
yet, or anything the parent's `render()` produces. A joint on a
`.repeat()` declaration SHALL be resolved once per copy against the same
declaring parent, so every copy carries identical resolved arguments; a
copy's own position SHALL NOT be handed to the callable.
Geometric argument resolutions SHALL yield values in the DECLARER's
frame and SHALL be complete at realization. For a mate-generated joint,
its axis and anchor SHALL instead retain their moving child's own rest
frame under the mates requirements: the Bound read scope and the receiver
of a mate's freedom factory are the declaring assembly, not a change of
geometric frame. No joint argument
of a class-declared joint SHALL depend on the node's placement, so an
`Orbit`'s `carries` left unstated on a CLASS declaration SHALL resolve at
realization to `(0, 0, 0)`, the body's own origin, like any other
defaulted vector; left unstated on a SITE declaration it names the
child's own origin, which is not a number until the body is placed and is
resolved when the joint is carried. A
`Free`'s `at` SHALL resolve by exactly the same path as every other
joint's; a `Free` declares no `axis` and no `range`, so it resolves
neither.

Resolved joint arguments SHALL NOT enter the node's identity: a joint
states where a body may move, not what geometry is built, and two
instances differing only in a joint argument SHALL share their
artifacts.

An argument that cannot resolve SHALL fail at realization, naming the
class, the joint and the argument: a token that is not a declared
parameter of the class, an `axis`, `at` or `carries` that is not three
numbers, an `axis` of zero length, or a `range` that is not a `(lo, hi)`
pair whose bounds are each a number, `None`, a callable or a `Bound` —
the `lo <= hi` ordering being required where both resolve to numbers
at realization and checked where each bound is evaluated otherwise.

#### Scenario: A joint sized by a parameter

- **WHEN** a class declares `reach = Length(160.0)` and
  `elbow = Revolute(axis=(0, 0, 1), at=(0, reach, 68), unit='deg')`, and
  two instances are realized with different `reach`
- **THEN** each instance's joint anchor carries its own resolved number,
  read in that instance's own frame

#### Scenario: A joint anchored on a built position

- **WHEN** a class declares
  `turn = Revolute(axis=(0, 0, 1), at=lambda node: node.built.bearings[node.index])`,
  where `built` is a library object the node constructs from its
  parameters
- **THEN** the callable is called once with the realized node and its
  three numbers become that instance's anchor, read in that instance's
  own frame

#### Scenario: An unresolvable argument fails by name

- **WHEN** a joint declares an `at` naming a token the class does not
  declare, or an `axis` of two components, or a zero-length `axis`, or a
  reversed `range`
- **THEN** realization raises naming the class, the joint and the
  argument at fault, and the instance realized no child

#### Scenario: A joint argument is not identity

- **WHEN** two instances of one class differ only in the resolved value
  of a joint anchor
- **THEN** they share one build identity and one set of artifacts

#### Scenario: An expression bound is carried through realization

- **WHEN** a class declares
  `turn = Revolute(axis=(1, 0, 0), range=(lambda turn: 36 * floor(turn / 36), None))`
  and the instance is realized
- **THEN** realization succeeds, the joint's resolved range carries the
  callable and the open bound as declared, and no number was computed
  for either

#### Scenario: A bound naming other coordinates is carried through realization

- **WHEN** a class declares `p1 = Pin()`, `p2 = Pin()` and then
  `turn = Revolute(axis=(0, 0, 1), range=(0, Bound(lambda turn, a, b: 90 * (abs(a) <= 0.05) * (abs(b) <= 0.05), reads=(p1.lift, p2.lift))))`
  and the instance is realized
- **THEN** realization succeeds, the joint's resolved range carries the
  `Bound` as declared, no read was resolved and no number was computed

#### Scenario: A bound on a site joint reads the declaring parent's subtree

- **WHEN** a parent declares `key = Key()` and then
  `plug = Plug(turn=Revolute(axis=(0, 0, 1), range=(0, Bound(lambda turn, travel: 90 * (travel >= 20), reads=(key.travel,)))))`
- **THEN** the read `key.travel` is resolved against the realized
  PARENT, the node that declared the site, and names that parent's
  `key` child's coordinate

#### Scenario: A read a class body cannot name is refused at class definition

- **WHEN** a class body writes a `Bound` whose `reads` names a child
  held in a list, a repeated child, a child whose class declares two
  joints, a driver read off a child declaration, or the bounded
  coordinate itself
- **THEN** class definition raises naming the read and the rule it
  breaks, exactly as the same end of a relation is refused

#### Scenario: A defaulted carried point resolves at realization

- **WHEN** an `Orbit` is declared with no `carries` and the instance is
  realized
- **THEN** its resolved carried point is `(0, 0, 0)`, the body's own
  origin, available before the body has been placed

#### Scenario: A site joint's callable is handed the declaring parent

- **WHEN** an assembly declares `dir` and `side` as parameters and
  `camera = Link('link-camera', tilt=Revolute(axis=lambda parent: (0.0, -parent.side, 0.0), at=lambda parent: (parent.dir * parent.side * X, Y, Z), unit='deg'))`,
  and two instances are realized with different `dir` and `side`
- **THEN** each callable was called once per realized child with the
  realized ASSEMBLY, and each child carries the arguments its own
  parent's handedness produced

#### Scenario: A site joint's arguments are not identity

- **WHEN** two parents declare the same child class at sites differing
  only in the joint they pass
- **THEN** the two realized children share one build identity and one set
  of artifacts, and neither joint reached the child's constructor

### Requirement: A declared range refuses a binding outside it

The system SHALL refuse, at the moment of binding, a plain numeric value
outside a joint's declared `range`, raising an error of a kind exported
from the joints module and naming the joint, the value, the range, the
unit and the node — by its path in the tree when the node is linked
under a root, and otherwise by its name and class, because a node bound
before any walker linked it has no path to name. For a joint a MATE gave
the node — the joint a fresh freedom installs on the moving child — the
error SHALL name, in place of the joint and the node, the MATE and the
assembly that states it, by that assembly's path, or its name and class
when it is the root: the mate's coordinate on that assembly is the one
place the value can be bound, and the joint on the child is written
nowhere. A child not yet linked under that assembly SHALL be named as
any unlinked node is. Every refusal of this requirement, and the
simulation's refusals of a bound it compiled for such a coordinate, SHALL
name a mate's coordinate so. A binding that is not a plain
number — a symbolic expression, a driver token — SHALL NOT be checked at
bind time, because its value is not known there; a joint with no
declared range, and a bound stated as `None`, SHALL accept any binding
on that side. A `Driver` bound to a joint
SHALL keep its own declared range, which is presentation metadata and
never a clamp, and the joint's range SHALL apply to the value that
reaches the joint.

A bound stated as a CALLABLE SHALL be applied, at the moment of
binding, to THE VALUE BEING BOUND, and the binding refused when that
value lies outside the pair so evaluated — the refusal naming the
evaluated bound as well as the joint, the value, the unit and the node,
and refusing likewise when the evaluated pair is reversed or is not a
number. A bound that is not satisfied at its own argument therefore
forbids every value and says so by name at the first binding. Under a
simulation the same declaration is additionally a bound of the machine.
Where the engine can follow the coordinate's position from the machine's
bank, the range SHALL be a STOP on a RUN'S PATH: it SHALL halt the signals
its level reads at the point the coordinate reaches it, each halted signal
standing there and ending with status `blocked`, while the clock and every
other signal go on, under the `simulation` capability. Where the engine
cannot follow it — a coordinate the model positions by its own code in
`simulate()`, one reached through a law curved in the input, or a part a
`rate=` relation moves, directly or through the relations after it — the
range SHALL NOT be a stop: it SHALL be judged at the pose a run makes where the
run ends and at each `sim.every` instant, and a value outside it SHALL
refuse the run, which then commits nothing. Outside a simulation a range
refuses a binding and never clamps or stops.

A bound stated as a `Bound` that reads other coordinates SHALL NOT be
applied at the moment of binding, because the coordinates it reads
are bound by the solver in an order the author does not state; the
binding SHALL be recorded on the open enumeration and JUDGED WHEN THAT
ENUMERATION CLOSES, after deferred relations have propagated, over the
values then bound: the reads resolved against the declarer, the
expression applied to the bound value and the read values, the pair
ordered, and the value checked inclusive. A value outside the pair so
evaluated SHALL raise the joint range error naming the node, the joint,
the value, the unit, the evaluated bound AND every coordinate the bound
read with the value it read. A read that holds no value or a symbolic
one at the close SHALL NOT be judged, on the rule a symbolic binding
already has. A coordinate the simulation compiled a stop for SHALL
NOT be judged by the enumeration at the pose a RUN makes — neither at the
moment of binding nor at the close of that enumeration — because the
simulation halted the signals at that bound and judges the constraint
itself, over the bank the run ends at, and one authority judges one
binding. Every pose that is NOT a run — construction, `state=`,
`restore` — SHALL be judged here as it is judged today. A binding made outside any
enumeration SHALL place the body and SHALL NOT be judged there, no pass
being open to record it on — exactly as a read of an unbound coordinate
made outside an enumeration is not recorded; it SHALL be judged at the
close of the next enumeration that binds the coordinate again.

#### Scenario: An out-of-range angle is refused by name

- **WHEN** a joint declaring `range=(-135, 135)` in degrees is bound to
  `170`
- **THEN** the binding raises an error naming the node's path, the
  joint, `170`, the range and `deg`, and the node carries no motion from
  that binding

#### Scenario: A symbolic binding is not checked

- **WHEN** the same joint is bound from an expression in a driver whose
  values pass outside the range
- **THEN** the binding succeeds and publishes the expression, because
  the value is not known at bind time

#### Scenario: A binding inside the range is placed

- **WHEN** the same joint is bound to `-135` and then to `135`
- **THEN** both bindings succeed, the bounds being inclusive

#### Scenario: An open bound accepts anything on its side

- **WHEN** a joint declares `range=(0, None)` and is bound to `10000`,
  and then to `-1`
- **THEN** the first binding succeeds and the second is refused naming
  the joint, `-1` and the lower bound

#### Scenario: A bound reading other coordinates is judged when the enumeration closes

- **WHEN** a root drives `plug.turn`, whose range is
  `(0, Bound(lambda turn, a, b: 90 * (abs(a) <= 0.05) * (abs(b) <= 0.05), reads=(p1.lift, p2.lift)))`,
  from a `turn` driver and the two lifts from a `feed` driver, and
  `set_state(turn=30, feed=0)` leaves a lift at `5`
- **THEN** the enumeration's close raises the joint range error naming
  `plug.turn`, `30`, the evaluated upper bound `0`, `p1.lift` and
  `p2.lift` with the values they held, whatever order the solver bound
  them in

#### Scenario: A bound reading other coordinates admits a possible pose

- **WHEN** the same root is bound with `set_state(turn=30, feed=20)`,
  which leaves both lifts at `0`
- **THEN** the enumeration closes without error and the plug's body
  carries the 30-degree turn

#### Scenario: A read holding no value is not judged

- **WHEN** a coordinate whose bound reads another is bound while that
  other coordinate is left unbound by the enumeration
- **THEN** the binding is placed and the enumeration closes without
  judging that bound

#### Scenario: A self-referential bound is evaluated at the value being bound

- **WHEN** a joint declaring
  `range=(lambda turn: 36 * floor(turn / 36), None)` is bound to `40`,
  and then to `36`, and then to `0`
- **THEN** every binding succeeds, because the lower bound evaluates to
  `36`, `36` and `0` respectively, and the body carries the motion of
  each

#### Scenario: A bound no value can satisfy is refused by name

- **WHEN** a joint declaring `range=(lambda turn: turn + 1, None)` is
  bound to any number
- **THEN** the binding is refused naming the joint, the value and the
  evaluated bound

#### Scenario: A signal is halted at the bound instead of being refused

- **WHEN** a signal sent to a machine would carry a coordinate declaring
  `range=(0, 9)` to `20` within one run
- **THEN** the signal is halted where the coordinate reaches `9` and ends
  with status `blocked`, the clock goes on to the run's end, the pose binds
  `9` without judging it here, no joint range error is raised, and the run
  reports the stop it met

#### Scenario: A pose that is not a run is judged here as before

- **WHEN** the same model is constructed with a `state=` whose bank poses
  that coordinate at `20`
- **THEN** the binding is refused here, naming the node, the joint, `20` and
  the range, because a construction has no signal to halt and a machine
  cannot be put where it cannot be

#### Scenario: A range the engine cannot follow is judged where the run ends

- **WHEN** a joint declaring `range=(0, 90)` is positioned by the model's own
  code in `simulate()` from a driver, and a signal on that driver would
  leave the joint at `120` when a run ends
- **THEN** the run is refused, naming the joint, `120` and the range, and
  commits nothing

#### Scenario: A range refusal on a mate's joint names the mate

- **WHEN** a root `Gripper` holds `wrist`, which holds `palm`, which
  states the mate `left_grip = left_finger.origin.on(left_seat,
  Prismatic(axis=(0, 1, 0), range=(-11, 20), unit='mm'))`, and the root's
  `grip` driver, driving `wrist.palm.left_grip`, is bound to `25`
- **THEN** the binding is refused with a message beginning
  `wrist.palm: mate 'left_grip' declares the range -11 to 20 mm`, naming
  `25`, and not naming the moving child `left_finger`

### Requirement: A free joint places a floating body by a fixed composition

The system SHALL place the body a `Free` is declared on from the values
of its six coordinates, composing INNERMOST FIRST, about its anchor:

`R(roll, x̂) · R(pitch, ŷ) · R(yaw, ẑ) · T(x, y, z)`

read as an APPLICATION order — the roll closest to the body, the
translation outermost — which as a matrix product acting on a point of
the body is `T(x, y, z) · R(yaw, ẑ) · R(pitch, ŷ) · R(roll, x̂)`. That
order SHALL be fixed by this contract and SHALL NOT be an argument of the
declaration.

The three directions x̂, ŷ and ẑ SHALL be the unit directions of the
DECLARING BODY's REST FRAME — `(1, 0, 0)`, `(0, 1, 0)` and `(0, 0, 1)`
exactly, with nothing to carry and nothing to snap. The three
rotations SHALL therefore be about FIXED directions of that rest frame
rather than about axes that turn with each other, which is the extrinsic
x-y-z sequence — the same rotation the aircraft convention states as
intrinsic yaw, then pitch, then roll. The three translational coordinates
SHALL displace along those SAME three rest-frame directions: the
translation is the OUTERMOST operation of the joint's run, so binding `x`
SHALL move the body along the rest frame's x̂ whatever `roll`, `pitch` and
`yaw` hold, and SHALL NOT follow the rotated body. A `Free` body
therefore floats against its own rest frame, which is its parent's frame
displaced and turned by the rest placement, and is identical to its
parent's frame where that placement is the identity.

The operations SHALL be, in list order:

- `translate(-anchor)`, OMITTED when every component of the
  anchor is zero within `1e-9`, exactly as a `Revolute`'s centring
  translation is;
- `rotate(roll, x̂)`, `rotate(pitch, ŷ)`, `rotate(yaw, ẑ)`, each OMITTED
  when its coordinate is unbound;
- `translate(anchor)`, omitted with its pair;
- `translate([x, y, z])`, OMITTED when all three translational
  coordinates are unbound, and otherwise carrying a plain numeric `0` for
  each component whose coordinate is unbound, rather than an expression
  multiplied by zero.

An UNBOUND coordinate of a `Free` SHALL contribute NO motion — no
rotation, and a plain zero offset — while still READING as unbound. That
is the same rule every joint already obeys, stated per coordinate instead
of per joint: an unbound coordinate places nothing. It SHALL NOT make the
coordinate read as zero, and the port enumerator SHALL still report it as
an unbound port.

Binding ANY of the six SHALL re-place the whole joint from the values the
six then hold, dropping the operations the previous placement applied, so
the composition never depends on the order the six were bound in. The
whole placement SHALL be ONE contiguous run at the joint's own
declaration slot, so a `Free` composes with a `Revolute`, a `Prismatic`
or an `Orbit` on the same body by declaration order like any other joint.

#### Scenario: The composition is the one a floating chassis hand-inverts

- **WHEN** a body declaring `pose = Free()` is bound at a set of poses
  including a quarter turn in pitch, and its composed world matrix is
  compared with the product `T(x, y, z) · Rz(yaw) · Ry(pitch) · Rx(roll)`
- **THEN** the two agree at every pose within the tolerance the fixture
  states, and the inverse of that product returns a point of the world to
  the body's frame

#### Scenario: A bound translation does not follow the rotations

- **WHEN** a body declaring `pose = Free()` binds `yaw` to a quarter turn
  and `x` to a displacement, and another body binds `x` alone
- **THEN** both are displaced along the SAME direction of the body's rest
  frame, the yaw having turned the body about its anchor without turning
  the direction the translation runs along

#### Scenario: Two of six coordinates left unbound place nothing

- **WHEN** a body binds `roll`, `pitch`, `yaw` and `z` and leaves `x` and
  `y` unbound
- **THEN** the placement carries no sideways offset, `pose.x.value` and
  `pose.y.value` read as unbound, the published translation carries the
  plain `0` in those two components, and the composed matrix equals the
  same pose with `x` and `y` bound to zero

#### Scenario: The binding order of the six changes nothing

- **WHEN** one body binds the six in declaration order and another binds
  them in the reverse order, from the same values
- **THEN** both carry the same operations in the same order and the same
  composed matrix

#### Scenario: A free joint composes with a sibling joint by declaration order

- **WHEN** a class declares `pose = Free()` then `lift = Prismatic(...)`,
  and another declares them the other way round, both bound to the same
  values
- **THEN** each body is placed with the first-declared joint's operations
  innermost, the free joint's operations one unbroken run, and the two
  bodies land in different places

#### Scenario: An anchored free joint turns about its anchor

- **WHEN** a body placed by its parent away from the origin declares
  `pose = Free(at=<a point of its own rest frame>)` and binds `yaw`
- **THEN** the body turns about the line through that point of its own
  rest frame, the two centring translations appear in the run, and a `Free` at
  the default anchor on the same body produces neither and turns about
  the body's own origin

#### Scenario: A free joint's placement stays symbolic

- **WHEN** the six coordinates are bound from expressions in drivers and
  the tree is serialized with nothing keyframed
- **THEN** the published operations are three ordinary rotations and one
  ordinary translation carrying those expressions unresolved, the
  document gains no new key and no new operation kind, and `set_keyframe`
  makes them numeric

### Requirement: An author-bound joint is cleared with its motion

A joint's coordinate holds a value and the joint's placement holds
operations, and the two are halves of ONE binding. The system SHALL drop
them together: at the start of an assembly's simulate phase, in the same
moment as the sweep that removes the operations that assembly applied,
the framework SHALL clear the value and the binder record of every
coordinate that assembly bound DURING ITS PREVIOUS SIMULATE PHASE —
including a coordinate the author's own `simulate()` bound — AND SHALL
remove that coordinate's joint's whole placement from the node that owns
it, whatever applied that placement and whether or not the sweep can see
it.

A coordinate SHALL therefore never go on holding a value whose motion
has been swept, and a joint's motion SHALL NOT outlive its coordinate's
value: a body SHALL NOT stand at a pose no coordinate states. An assembly
that binds a joint under a guard such as `if <coordinate>.value is None:`
SHALL find the coordinate unbound on every run and SHALL rebind and
re-place the body on every run, so the pose it states on the first
enumeration is the pose it states on the second and the tenth; and an
assembly that binds a joint under a guard that is TRUE on one instant and
FALSE on the next SHALL leave the body at rest on that next instant, with
nothing of the previous instant's placement on it.

A binding made OUTSIDE any simulate phase — in `__init__`, in a test, or
through a `render()` no walker drove — SHALL NOT be cleared, exactly as
an operation applied outside a phase is never swept, and two assemblies
that bind coordinates of one node SHALL clear only their own.

Between one enumeration and the next, a joint's coordinate SHALL go on
reading what the last enumeration bound, so a test, a serializer or a
pose capture that reads a joint after a walk reads the pose that walk
produced.

#### Scenario: A rest-default joint stands where it says it stands

- **WHEN** a root whose `simulate()` reads a child's prismatic
  coordinate, finds it unbound and binds it to a non-zero rest default
  is enumerated three times
- **THEN** the child carries the translation of that default on every
  run, and the coordinate reads that default after each of them

#### Scenario: A stale value cannot outlive its motion

- **WHEN** the same tree is enumerated a second time
- **THEN** at no point does the coordinate hold a value while the body
  carries no operation from it: the value and the operations were
  dropped together and rebound together

#### Scenario: A joint bound outside a phase keeps its value

- **WHEN** a test binds a joint of a node it constructed itself, with no
  walker and no simulate phase running, and then reads it
- **THEN** the value and the placement are still there, because nothing
  recorded the binding on a phase and nothing swept it

#### Scenario: A stale motion cannot outlive its value

- **WHEN** a root binds a root-level leaf's joint under a guard that is
  true at one instant and false at the next, and the placement standing
  at the second instant was applied outside any simulate phase — so no
  sweep can reach it
- **THEN** the body is at rest at that second instant, carrying no
  operation of the first instant's placement, and the coordinate is
  unbound

### Requirement: Installed constraints narrow but never replace joint travel

Every additional constraint SHALL intersect with the target's own range and
every other applicable constraint. The effective lower limit SHALL be the
maximum of present lower limits and the effective upper limit the minimum
of present upper limits. `None` SHALL contribute no limit on its side. An
empty numeric intersection SHALL be refused with target and limits named.
An invalid bound contribution SHALL be refused even when another constraint
would be tighter.

An enumeration SHALL judge available added constraints after its
relations finish, using each contribution's own declaration scope, without
depending on sibling order. An unknown or symbolic read SHALL defer only
its contribution; other known limits SHALL remain enforceable. The
exemption of a coordinate the simulation compiled a stop for, at the pose
a run makes, SHALL remain in force.

#### Scenario: A wide installation limit does not remove a part's own stop

- **WHEN** a descendant joint has range `(0, 90)` and its ancestor adds
  `(-10, 120)`
- **THEN** its permitted travel remains `(0, 90)`

#### Scenario: Independent scopes contribute both sides

- **WHEN** a joint, its parent and a higher ancestor each declare limits
  reading coordinates in their respective scopes
- **THEN** all limits constrain the same actual coordinate and each read
  resolves in the scope where that contribution was written

#### Scenario: An unknown read does not disable a known stop

- **WHEN** an enumeration's pose exceeds the joint's own numeric upper limit while
  an ancestor constraint has an unbound read
- **THEN** the known limit still refuses the pose and identifies the joint

#### Scenario: A scoped obstacle refuses an impossible pose

- **WHEN** an enumeration finishes with a target beyond a bound
  declared in an ancestor and all its reads are numeric
- **THEN** the joint range error names the target, evaluated limit and reads,
  regardless of the order in which sibling relations bound them
