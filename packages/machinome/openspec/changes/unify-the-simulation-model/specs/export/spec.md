## ADDED Requirements

### Requirement: Every document publishes its machine

Every document — the export `manifest.json`, the normal-build `viewer.json`
and every other producer's — SHALL carry a top-level `machine` object, beside
`drivers`, `instructions` and `bindings` and ahead of `root`, holding what
COMPILE TIME decided about the machine and nothing a run computes, whatever
its tree declares. A machine whose tree declares no `State` SHALL publish the
same object, its `commits` list empty. Nothing in the document SHALL say what
sort of machine it describes.

The one function every document producer passes through SHALL REFUSE a
document body assembled WITHOUT its compiled machine, naming the root class.
That refusal is a PRODUCER error and not a model error: it is what stops a
producer from reaching a document without its machine by a route the check
does not cover, which is why the check is placed there and not on the
symbolic walk that a browser-rendered snapshot bypasses.

Every expression the object carries SHALL be written in the document's
existing expression language and SHALL participate in the SAME ordered
`bindings` table the tree's expressions use, so no subexpression is published
twice and no producer-local sharing syntax appears anywhere in the document.
The object SHALL be ordered deterministically for a given tree, so
republishing an unchanged model produces a byte-identical document.

`machine` SHALL carry:

- `identity`: a digest over the root class, the bank's ids with their
  declared `dtype` and `scale`, the clock, every committing relation's ends,
  event primitive and law, every compiled constraint's coordinate, side and
  level, and every `rate=` and `Play` relation — so a bank taken against one
  machine is refused against another, and so a changed range changes the
  identity.
- `clock`: the free name elapsed seconds bind to, which SHALL be `"time"` in
  every document, under the requirement "Every document's clock is the free
  name time".
- `own`: the free name every published bound reads its own coordinate's
  start-of-run value under. It SHALL be a legal name of the document's
  expression language, minted so that it collides with no published id, and a
  consumer SHALL evaluate that bound's `value` over the bank at the run's
  start and hold the result under this name for the whole run.
- `commits`: one entry per committing relation, in the tree's own order,
  defined by the requirement "A published commit says what it reads, writes
  and fires on".
- `bounds`: one entry per COMPILED CONSTRAINT — one side of one bounded
  coordinate's declared range — defined by the requirement "A published bound
  says where signals halt".
- `limits`: the constants the shared locator is defined by, as numbers, so a
  consumer cannot silently differ from the producer: `crossing_tolerance` —
  which the engine introduces no NEW use of but does REACH, when a kinked
  event level's crossings are merged and when a jumped constraint level's
  cuts are folded — and `max_crossings`, the most events one relation
  may fire, or changes one switch of a rate law may make, in a row with no
  time passing between them, and the most surfaces one level may cross on
  a piece of a run along which no time passes; it bounds no run for its
  length. The object SHALL NOT publish a
  subdivision count, a bisection count or an increment-agreement window: the
  engine never searches, never bisects and never compares two increments, and
  publishing them would state a contract this discipline has not got.
- `rates`: one entry per `rate=` relation, defined by the requirement "The
  machine block publishes its rates".
- `plays`: one entry per `Play` relation, defined by the requirement "The
  machine block publishes its plays".

A document SHALL carry EVERY declared instruction in its `instructions`
table: each entry carrying exactly one of `targets` (where the drivers land)
and `by` (how far they travel from where they stand), both keyed by qualified
driver id and both in design units, beside `duration` in seconds. An
instruction naming SEVERAL drivers SHALL be published with every driver it
names. An instruction naming a STATE as a target SHALL NOT appear in any
document: the machine's compile refuses it before a document exists, and
every producer compiles before it publishes. An instruction whose `duration`
is zero SHALL be published as declared; it is refused when it is signalled
where a part's position reads one of its drivers, and not when the document
is written.

A published instruction MEANS the signals it states, sent together, one per
driver it names — `targets` a signal TO that value and `by` a signal BY that
travel — each over the instruction's `duration` in seconds of machine time,
stated by the simulation capability and executed by the same published
machine every other signal is executed by. The document SHALL carry NO
field, key or version saying so.

`machine` SHALL NOT carry a table of the BANK. The bank holds no joint
coordinate — it is every declared driver and every declared state at its
declared default, the clock at zero, and the memory the `rates` and `plays`
entries name — so every value in it is already published by the `drivers`
and `states` tables, by `clock` and by those entries, and repeating a
declaration inside `machine` is forbidden. A value set as SESSION SETUP
SHALL NOT be published: a document says where the machine RESTS.

Publication SHALL compile the machine through the same construction a
simulation makes, so the published machine is the simulation's by
construction rather than by two implementations agreeing, and SHALL leave the
tree posed exactly as it found it — every node's snapshot restored and the
tree re-rendered — so a producer that arrives holding a posed tree still
holds one afterwards.

#### Scenario: A machine with a state publishes its machine

- **WHEN** a root whose tree declares `units = State(default=0)` is serialized
- **THEN** the document declares `version: 17`, carries a `machine` object
  with `identity`, `clock`, `own`, `commits`, `bounds`, `limits`, `rates` and
  `plays`, and the pose expressions of the parts its states move read those
  states by qualified id

#### Scenario: A machine with no state publishes the same object

- **WHEN** a root whose tree declares drivers and no `State` is serialized
- **THEN** the document declares `version: 17` and carries a `machine` object
  of the same keys, its `clock` reading `"time"` and its `commits` list empty

#### Scenario: Every document producer publishes the machine

- **WHEN** a machine is published through a build, through an export and
  through the development server's publish
- **THEN** each writes a version 17 document carrying the same `machine`
  object

#### Scenario: A producer that publishes without compiling the machine is refused

- **WHEN** a document body is assembled for a tree with no compiled machine
  supplied
- **THEN** it is refused naming the root class, and no document is written

#### Scenario: Republishing an unchanged machine changes nothing

- **WHEN** an unchanged machine is published twice
- **THEN** the two documents are byte-identical, the `machine` object's
  ordering and its minted names included

#### Scenario: Publication leaves the tree as it found it

- **WHEN** a machine posed at chosen driver values has its document
  serialized in the same process
- **THEN** the document is produced and every node holds the snapshot and
  the rendered operations it held before

#### Scenario: A machine is still built, tested and photographed

- **WHEN** a machine is rendered, assembled, has its STLs built, is run under
  the test runner, and is photographed at rest with the OpenSCAD viewer
- **THEN** each succeeds, and the OpenSCAD image shows the bank at rest —
  every state at its declared default, with `--drive` posing declared
  drivers and a state named there refused by name

#### Scenario: A document publishes both instruction forms

- **WHEN** a root declares an absolute instruction and a relative one, each
  naming a declared driver
- **THEN** the document's `instructions` table carries both, the first with
  `targets` and no `by` and the second with `by` and no `targets`

#### Scenario: An instruction naming two drivers is published whole

- **WHEN** a root declares an instruction whose `targets` name two drivers
- **THEN** the document is written, its `instructions` entry names both
  drivers, and signalling it sends one signal to each, together, over its
  `duration`

### Requirement: The bank poses the geometry

The producer SHALL serialize the tree with every declared driver and every
declared state bound to a symbolic token of its own qualified id, through
the same internal binding path the symbolic driver mode uses and never
through the numeric snapshot door. The document's ordinary pose expressions
SHALL therefore be expressions over the bank: a part's placement, a plain
port, a derived coordinate and a flexible leaf's `params` SHALL be composed,
through the relations that determine them, down to keys of `drivers` and of
`states`, the memory ids the `machine` object's `rates` and `plays` entries
publish, and the clock's name where a `rate=` relation moves the part; an
intermediate port SHALL be composed THROUGH and never appear.

A consumer therefore evaluates, per frame, exactly the expressions it
evaluates for any other document, from a scope holding the whole bank. No
second table of poses SHALL be published for a consumer to draw by, and
flexible parts SHALL follow this rule unchanged.

A pose expression SHALL give the REMAINDER the simulation's pose gives. The
simulation poses a part by calling the model's own Python with numbers — a
relation's law, a `render()`, a colour's condition — and Python's `%` takes
the sign of the DIVISOR, while the document's takes the sign of the DIVIDEND.
A remainder that Python takes of a symbolic value while the tree is
published SHALL therefore be written in the floored form a commit's law is
written in, wherever in the tree it is taken. An expression the engine itself
evaluates and the pose only reads — what a `rate=` relation has carried,
where a play holds its follower — SHALL be published as the engine evaluates
it.

The producer SHALL restore every value it bound — its value, its binder and
its freshness marks — and SHALL re-place the joints from what they then
hold, so a caller that held a posed tree still holds one. A declared range
SHALL NOT judge a symbolic binding.

The restore SHALL leave the tree able to be POSED again, not only read: a
tree whose coordinates an enumeration bound before the publication SHALL,
after the publication, clear and re-solve exactly as it would have if
nothing had been published. Whatever record the framework keeps of which
coordinates an enumeration bound — the record the next pass reads to decide
what is stale — SHALL therefore be restored beside the coordinates
themselves, because the publication's own enumeration replaces it while
binding none of those coordinates itself.

PUBLISHING SHALL REFUSE NO DECLARATION a pose accepts. A relation's SOURCE
SHALL NEVER be reported as one of its binders.

#### Scenario: A crank turned back past zero

- **WHEN** a part stands at `crank % 360`, or at an amount a law, a port or a
  `render()` works out from such a remainder, and the crank is turned to −20
- **THEN** the document's expressions give, over the bank the simulation
  holds, the very numbers the simulation poses the tree by, a remainder of
  340 and not of −20 among them

#### Scenario: A rate law's remainder is the engine's

- **WHEN** a motor's rate law takes a remainder and the motor turns a part
- **THEN** the part's published place stands where the engine's own travel
  carries it

#### Scenario: A part posed from a state names the state

- **WHEN** a machine's dial is posed from a declared state through a relation
  and its document is published
- **THEN** that dial's rotation operation is an expression over that state's
  qualified id, and no joint coordinate's id appears in it

#### Scenario: A plain port is composed through

- **WHEN** a machine's readout port is driven from a driver at ratio −1, and
  a part is posed from that port
- **THEN** that part's pose expression is an expression over the driver's
  qualified id, and the port's id appears nowhere in the document

#### Scenario: A flexible part follows the bank

- **WHEN** a machine holds a flexible leaf whose shape parameter is driven
  from a driver
- **THEN** its `params` expression names that driver's qualified id and its
  `spec` is unchanged

#### Scenario: Every name the document reads is declared

- **WHEN** a document is published
- **THEN** every free name its operation and `params` expressions read, after
  the bindings table is resolved, is the clock's name, a key of the `drivers`
  table, a key of the `states` table, or a memory id a `rates` or `plays`
  entry publishes

#### Scenario: The tree is left as it was found

- **WHEN** a posed tree is serialized and the producer returns
- **THEN** every coordinate holds the value, binder and placement it held
  before, and rendering it again reproduces the same pose

#### Scenario: A posed tree re-solves after publication

- **WHEN** a tree posed by `set_state` is published and then posed again
- **THEN** every coordinate holds the value that pose computes, each bound by
  the relation that states it, and no coordinate is reported as bound by two
  statements

### Requirement: A document says where each joint stands

The build's document and the export's SHALL carry `places`, an object from
the qualified name of each joint coordinate of the tree, in the order the
tree is walked, to where the part that joint moves stands: the expression
over the bank its placement is composed of, a motor's travel and a play's
follower among them, in the coordinate's own unit; or a number where nothing
moves it. A joint nothing gives a value to SHALL be left out, and the key
SHALL be absent where no joint stands anywhere. A capture of one instant
SHALL carry none.

The table SHALL be ADDITIVE: it moves no version, a consumer that ignores it
draws and runs the whole machine, and nothing else the document says SHALL
be another text for its being there. A place SHALL be written with the names
the `bindings` table holds for the document's other expressions; what only
places share SHALL be named by entries added at the table's end.

#### Scenario: A gear after a motor's shaft

- **WHEN** a model whose motor turns a shaft, and whose shaft drives a gear
  at ratio −0.5, is exported
- **THEN** the document's `places` holds `shaft.turn` and `gear.turn`, the
  second an expression over the motor's memory and the clock

#### Scenario: The rest of the document stands

- **WHEN** a model is published with its places and without them
- **THEN** every other key is the same to the byte, `bindings` but for
  entries added at its end

#### Scenario: A model whose parts have no joint

- **WHEN** a model none of whose parts declares a joint is published
- **THEN** its document carries no `places`

### Requirement: Every document's clock is the free name time

Every document SHALL publish the machine's clock as the free name `time`,
and SHALL publish that name as `machine.clock`. No model reads the clock, so
a document SHALL name it only inside the published placement of a part a
`rate=` relation moves, and in the expressions composed through such a
part. The animation variable `$t` SHALL NEVER be published, and no document
SHALL carry an `animation` object, `fps`, `frames` or `loop`.

A consumer running the machine SHALL bind `time` to ELAPSED SECONDS of
machine time, from zero, which never wrap and never run backwards; a
consumer that poses the document without running it SHALL bind it to ZERO
with the bank at rest, which is the rest pose.

The name `time` is the clock's: a declared driver or state whose qualified
id is `time` SHALL be refused, naming the id and that `time` is the clock's.

#### Scenario: A motor's part reads the clock by name

- **WHEN** a machine stating `enabled.drives(shaft.turn, rate=6)` is published
- **THEN** the shaft's placement reads the free name `time`,
  `machine.clock` is `"time"`, and no expression anywhere in the document
  reads `$t`

#### Scenario: A machine with no motor names no clock in its tree

- **WHEN** a machine stating no `rate=` relation is published
- **THEN** `machine.clock` is `"time"`, no operation, `params` or `bindings`
  expression names `time`, and the document carries no `animation` key

#### Scenario: A driver named like the clock is refused

- **WHEN** a root declares a driver whose qualified id is `time`
- **THEN** the declaration is refused naming the id and that `time` is the
  clock's, and no document is written

### Requirement: The machine block publishes its rates

`machine.rates` SHALL carry one entry per `rate=` relation, in the tree's
own order. Each entry SHALL publish the relation's sources, in written order;
its driven coordinate; its position law, an expression over its sources, or
none where the relation states no position; its rate law, an expression over
its sources; the memory ids the engine minted for it; and, per input that
can move it, the rate's structural shape in that input. Every expression
SHALL be written in the document's expression language and SHALL share the
document's `bindings`.

Each entry SHALL carry these keys: `sources`, qualified ids in written
order, the driven part among them where the rate law reads it;
`coordinate`, the driven part's qualified id, which no expression reads;
`position`, the position law, or `null`; `rate`, the rate law, each of its
switches standing as the memory id of its branch; `memory`, an object
naming the ids `carried`, `since`, `rate` and `branches`, one branch per
switch; `travel`, the expression of what the rate has carried by now, over
those ids, the clock and the sources, which the part's placement reads and
which is therefore one of the document's `bindings`; `switches`, one entry
per switch of the rate law, each with its `primitive`, its `level` (which
reads the part where the motor stands), its `branch` (the memory id) and
its `shapes`, per input that can move the level as a commit's are, empty
where only an event's write moves it, and `written`, the switch as the
model writes it; `shapes`, the rate's shape in each declared input it
reads, `affine`, `kinked` or `curved`; and, as a commit carries them,
`description`, the relation as written, and `stated_by`, the class that
stated it, so that a consumer's refusal names the relation and the switch
by what a reader finds in the model.

The memory ids SHALL be legal names of the expression language, minted so
that they collide with no published id, as `own` is, and SHALL be listed in
neither `drivers` nor `states`. They hold what the rate has carried, the
instant of the last capture, the rate at that instant and one branch per
jump of the rate law; a consumer running the machine SHALL capture them when
a signal on a source starts, is replaced, ends or is halted, when an event
writes a state the rate reads, and when a jump of the rate law changes
branch, and a capture SHALL NOT be reported as an event.

The driven part's published placement SHALL be the position its law gives,
where the relation states one, plus what the rate has carried, plus the
seconds since
the last capture times the mean of the rate at that capture and the rate
now — an expression over the bank, the memory ids and the clock — so the
tree poses with no knowledge of the relation. While the rate is zero the
part SHALL hold where it stands. No state, no event and no time declaration
SHALL be published for it.

Each entry SHALL participate in the machine's identity. A document whose
tree states no `rate=` relation SHALL publish `rates` with no entry.

#### Scenario: A switched motor is published

- **WHEN** a machine stating `enabled.drives(shaft.turn, rate=6)` is published
- **THEN** `machine.rates` has one entry naming `enabled` as its source, the
  shaft's coordinate as driven, no position law, a rate law over `enabled`
  and its memory ids, and no key of `drivers` or `states` is a memory id

#### Scenario: A position and a rate on one relation

- **WHEN** a machine stating
  `(angle & running).drives(crank.turn, law=set_angle, rate=motor)` is
  published
- **THEN** its `rates` entry carries both the position law and the rate law
  over `angle` and `running`, and the crank's placement is the position law
  plus what the rate has carried

#### Scenario: A rate changes the identity

- **WHEN** the rate of a published `rate=` relation is changed and the
  machine is published again
- **THEN** `machine.identity` differs, and a snapshot taken against the first
  is refused against the second

### Requirement: The machine block publishes its plays

`machine.plays` SHALL carry one entry per `Play(low, high)` relation, in the
tree's own order, each publishing its source, its follower, `low` and
`high` as finite numbers, and the memory id under which the engine holds the
follower's held position. The memory id SHALL be minted as a rate's are and
listed in neither `drivers` nor `states`.

Each entry SHALL carry the keys `source` and `follower`, qualified ids,
`low`, `high`, `held`, the memory id, `rest`, a finite number, and
`description` and `stated_by` as a commit carries them. `rest` SHALL be
where the follower stands when the machine is built, as the model's own
rest leaves it, which is where the held position starts: a consumer has
nothing else to start a play from. It is a value of the first bank and
SHALL NOT participate in the machine's identity, a snapshot carrying the
held position whole.

The follower's published placement SHALL be
`max(source - high, min(held, source - low))`, the source composed down the
chain to its input — an expression over the bank and the memory id — so the
tree poses with no knowledge of the relation. A consumer running the machine SHALL capture the held position at
every capture instant of the source. The source SHALL be a driver or the
follower of another play in one chain; any other source is refused at
construction and SHALL never appear in a document.

Each entry, its ends and its two offsets SHALL participate in the machine's
identity. A document whose tree states no play SHALL publish `plays` with no
entry.

#### Scenario: A play model publishes its play

- **WHEN** a machine declaring `Play(low=-329, high=3)` is published
- **THEN** its `machine.plays` entry names the source and the follower, the
  two offsets and its memory id, and the machine's identity changes if either
  offset changes

#### Scenario: A chain of plays publishes each link

- **WHEN** a wheel pack of three pickups in a chain is published
- **THEN** `machine.plays` holds three entries, each but the first taking as
  its source the follower of the one before

### Requirement: The two runtimes share one conformance corpus

The framework SHALL provide a generator that writes a JSON conformance
fixture from its own engine, covering a set of small machines, and the
framework's own suite SHALL replay that committed fixture and reproduce it.
The fixture is the contract between the framework's engine and any other
runtime executing a published document: every expected value in it SHALL be
a value the framework's engine PRODUCED, never a value recomputed a second
way, so a disagreement means the other runtime drifted. There SHALL be one
such corpus.

The fixture SHALL carry, per machine: its name; the published document's
machine-bearing keys — `format`, `version`, `drivers`, `states`,
`instructions`, `bindings`, `machine` and `places` — VERBATIM, with `root`, the
document's tree less its models' files and their times, from which a
runtime derives the inputs a part's placement reads; and a SCRIPT of steps,
each a `signal`, a `run`, a `restore` or a `reset`. A run step SHALL record
the whole result of the run — its two instants, every event committed in the
order it happened with its relations, its targets and their new values, its
instant and where every signalled input stood there, every stop with its
coordinate, its side, the bound evaluated at the landing, its instant and the
signals it halted, and every signal on its way with its admitted travel and
its status — and the whole bank after it. Every step SHALL record where the
simulation holds each joint after it.

A signal naming an instruction SHALL be recorded as the signals it sends,
so that the fixture pins what an instruction MEANS and not merely that it
was accepted. The declared `duration` of an instruction SHALL NOT appear in
a recorded step: it is published in the document the fixture already carries
verbatim.

A step the engine REFUSED SHALL be recorded as the refusal's KIND and the
qualified names its message must name, together with the bank AFTER it,
which SHALL be the bank before it: a refused step commits nothing. The
message TEXT SHALL NOT be pinned — prose is edited for clarity, and a fixture
that pinned it would make every such edit a regeneration — while the kind
and the names are the contract a second runtime must reproduce.

**Agreement SHALL be EXACT, bit for bit, for every value including floats**,
and the fixture SHALL state that as a field of its own rather than leave it
to a reader's convention. The engine has no window inside which it declines
to distinguish two values: there is no step, every event is solved by
division or, on a level of degree two, by one square root before the
landing walk, and two relations are ONE event exactly when their landings
are the SAME floating-point value in the same name — so a consumer agreeing
only within a tolerance would merge events this framework keeps apart and
split events it joins.

The claim SHALL rest on operations that are exact or identically rounded in
both runtimes, and the fixture SHALL exercise no others: IEEE addition,
subtraction, multiplication, division and square root; the truncated
remainder, which is exact; the floored remainder composed from it, whose
correction is one addition; floor, ceiling, absolute value, sign, minimum,
maximum and the comparisons, which select rather than round; and the LANDING
WALK, which is a bisection in the ORDINAL space of a double's own bits and
which a second runtime SHALL reproduce as a bit walk rather than by stepping
a small quantity. A TRANSCENDENTAL function and a POWER are OUTSIDE the
claim, so the generator SHALL REFUSE a machine carrying one in a published
commit law, event level, constraint level, chain, rate law or position law.
That is a stated limitation, not a hidden assumption.

The generator SHALL REFUSE to write a corpus that does not exercise each of:
the four event primitives (`floor`, `ceil`, `sign` and a comparison); a
commit law taking a remainder of a NEGATIVE operand; a multi-source commit
law; a commit writing several targets; an integer state rounded once; an
integer state whose law lands exactly halfway between two whole native
units; a scaled state; a rising step that fires; a falling step that fires
nothing; a kinked event level cut at its breakpoints; two relations landing
on ONE float; two surfaces one representable value apart taken as two
events; two relations writing one state at one landing refusing the run; an
event level that reads the state it commits; one state written by two
relations on two inputs; a signal halted at a numeric bound; a signal halted
at a bound stated as an expression; a bound reading ANOTHER coordinate; a
bound reading its OWN coordinate; a bound pair both of whose sides read the
own coordinate; a constraint level partitioned at its own jump surfaces; a
kinked constraint level; a signal halted at ZERO travel; a declared range
nothing binds; a bank standing outside a bound and moving back inside it; an
end-of-run judgement refusing a run whose own commit carried a coordinate out
of range; a chain composed through an intermediate port; a restore; a reset;
an instruction signalled BY a travel; an instruction signalled TO a target;
two signals moving together; an event landed in the clock; a halt of one of
two signals; a replacement; the branch before a crossing read where the path
resumes; the next event chosen by its landing instant; a refused signal; a
zero-duration signal admitted and one refused; `run(0)`; a machine with no
`State`; a motor read and a motor unread; a rate gliding through zero; a
position and a rate on one relation; a play chain; a second-degree level; a
refused product of degree three; a run of negative seconds refused; a run no
bound halts; a run refused for exceeding the crossing maximum; a STRICT
surface reached exactly where a signal arrives and fired by a later motion
carrying past it; and a signal halted at a bound from an input standing at
exactly ZERO. The framework's suite SHALL test that refusal directly, so the
corpus's width is visible without running the generator.

A framework test SHALL assert that each fixture machine's REAL published
document reproduces the fixture's own copy, so the fixture cannot drift from
the producer it claims to come from.

The corpus SHALL include one machine carrying, together, several banked
wheels of ONE class, a state written at two different events by two
relations on two inputs, an event level that reads the state it commits, a
bound reading its own coordinate, a bound pair that freezes a coordinate
while another input is off its rest, and a chain composed through an
intermediate port — because the cases a second runtime gets wrong are the
interactions, and a corpus of machines that each carry one feature exercises
none of them.

#### Scenario: The framework reproduces its own corpus

- **WHEN** the committed fixture is replayed through the framework's engine,
  machine by machine, applying each script step in order
- **THEN** every bank, run result, event, stop and signal outcome matches the
  fixture exactly, floats included

#### Scenario: The corpus carries the document it was run against

- **WHEN** a fixture machine's document is published afresh
- **THEN** its `machine`, `drivers`, `states`, `instructions` and `bindings`
  equal the fixture's copy

#### Scenario: A corpus missing an event primitive is refused

- **WHEN** the generator is asked to write a corpus whose machines state no
  `sign` event
- **THEN** it refuses naming the uncovered feature and writes nothing

#### Scenario: A corpus missing two signals moving together is refused

- **WHEN** the generator is asked to write a corpus none of whose runs moves
  two signalled inputs together
- **THEN** it refuses naming the uncovered feature and writes nothing

#### Scenario: A corpus missing a motor is refused

- **WHEN** the generator is asked to write a corpus none of whose machines
  states a `rate=` relation an event reads
- **THEN** it refuses naming the uncovered feature and writes nothing

#### Scenario: A corpus missing a halt is refused

- **WHEN** the generator is asked to write a corpus none of whose runs halts
  a signal at a declared bound, or none of which halts one at zero travel
- **THEN** it refuses naming the uncovered feature and writes nothing

#### Scenario: A machine whose machinery is not exactly reproducible is refused

- **WHEN** the generator is asked to include a machine whose commit law or
  whose event level calls a trigonometric function
- **THEN** it refuses naming the operation the exactness claim does not
  cover, and writes nothing

#### Scenario: A refused step is recorded as its kind and its names

- **WHEN** a corpus step runs a machine whose own commit carries a coordinate
  out of range
- **THEN** the fixture records the refusal's kind and the coordinate and side
  its message names, and the bank after the step equals the bank before it

#### Scenario: A signalled instruction records the signals it sent

- **WHEN** a corpus script signals an instruction declared `by` a travel over
  a machine whose stroke commits on the way, and runs its duration
- **THEN** the fixture records that run exactly as it records the same
  signal sent by hand and run, and the replay reproduces it

### Requirement: A document publishes the controls its parts carry

A document whose root's tree declares at least one control SHALL carry a
top-level `controls` object, beside `instructions`, keyed by the control's
QUALIFIED name and ordered by it, so republishing an unchanged model produces
a byte-identical document. A control SHALL be published on every machine.

Each entry SHALL carry, in this order:

- `kind`: `"button"`, `"turn"` or `"slide"`.
- `part`: the LIST of node names, from the document's root down, of the
  node a person touches — the names the document's own tree publishes,
  so a consumer walks to it without parsing a dotted string.
- for a button, `instruction`: the QUALIFIED instruction name, which
  SHALL be a key of the same document's `instructions` table.
- for a turn or slide, `input`: the qualified driver id, which SHALL be a
  key of the same document's `drivers` table; and `per_unit`, defined below.
- `joint`: the LIST of node names of the node the control's coordinate
  poses.
- `coordinate`: the name of the joint coordinate the control poses, its
  part's path of linked names and the joint's, joined by dots.
- `unit`: that coordinate's declared unit, or `null`; and `domain`,
  `rotational` or `translational`.
- `axis`: the selected joint's axis, as three numbers in its interaction
  frame.
- `origin`: a point on the selected joint's axis, as three numbers in that
  same frame, including the actual pivot of an off-centre rotational joint.
- when needed for a translational or explicitly selected coordinate,
  `operation_span`: the half-open pair of operation indices identifying
  the selected joint's complete placement in the named node.

For an entry with an operation span, the interaction frame SHALL be carried
into the world by the joint node's parent and the node operations outside
and after the selected block, evaluated at the current committed state.
The producer SHALL derive the selected block from the actual placement's
ownership, not an independently authored axis or a search for expression
text. The selected coordinate SHALL pose exactly the identified block.

Inferred rotational entries SHALL omit the span and carry their axis and
origin values in the joint node's own frame. No expression SHALL be added to
the controls table for recovering a current interaction frame.

The entry SHALL carry no EXPRESSION, so the `controls` table SHALL NOT
participate in the document's `bindings` table and SHALL NOT change it.

An input that cannot move the control's part SHALL be REFUSED, naming the
part and the input: the free names of the chain that composes the control's
coordinate over the bank SHALL include the input.

`per_unit` SHALL be the coordinate units the part moves per DESIGN unit
the input travels, MEASURED by evaluating the coordinate's chain at the REST
BANK and at the rest bank with that input displaced by a small amount in each
direction and by nothing else. The two readings SHALL agree within a stated
relative window; a disagreement SHALL be REFUSED naming both readings, the
coordinate and the input. A measurement of ZERO in both directions SHALL be
REFUSED saying the part does not move with that input at rest. The published
value is a reading AT REST: a law whose response to that input changes with
state makes a pointer built on it lead or lag the part, which costs the
gesture tightness and never correctness, because the part is posed only by
what the machine commits.

The table SHALL be ADDITIVE: it SHALL NOT change the document's version,
because a consumer that ignores it still drives the machine from the
declarations the document already published. A document whose tree declares
NO control SHALL OMIT the key entirely. The `machine` object's `identity`,
ordering and published shape SHALL be unchanged by the presence or absence
of a control, so a snapshot taken against a machine is neither refused nor
accepted differently because one was declared.

A control whose part THIS render OMITTED SHALL be left out of the table
rather than refused, because the document does not contain that part;
every other unresolvable part is refused where the control is declared.

The producers that publish the model's own declarations — the build's
`viewer.json` and the export's `manifest.json` — SHALL publish this
table. The headless browser-snapshot capture SHALL NOT: a photograph is
handled by no one, and it publishes an empty `instructions` table, so a
button naming an instruction that document does not list would be
inconsistent.

#### Scenario: A document publishes its controls

- **WHEN** a root declaring
  `controls = {'units dial': Button(units.dial, 'Add one'),
  'turn units': Turn(units.dial, units_entry)}` is built and exported
- **THEN** each document carries a `controls` object with those two
  keys, the button entry naming `Add one` — a key of its own
  `instructions` table — and the turn entry naming `units_entry`, a key
  of its own `drivers` table

#### Scenario: Controls are published on a machine with a state

- **WHEN** a root whose tree declares a `State` declares a `Button` and a
  `Turn`
- **THEN** its document carries a `controls` object with both entries beside
  its `machine` object

#### Scenario: The gesture's geometry comes from the tree

- **WHEN** the part is a leaf under a node posed by
  `turn = Revolute(axis=(1, 0, 0))`, at ratio `-36` from its input
- **THEN** the entry's `part` is the leaf's node-name path, `joint` is
  the posing node's node-name path, `coordinate` is that node's joint
  coordinate id, `axis` is `[1, 0, 0]`, `origin` is `[0, 0, 0]`, and
  `per_unit` is `-36.0`

#### Scenario: An off-centre joint publishes the point it turns about

- **WHEN** the posing node declares `Revolute(axis=(1, 0, 0), at=(0, 3, 0))`
- **THEN** the entry's `origin` is `[0, 3, 0]` — the point the placement
  turns the part about, in that node's own frame — and `axis` is still
  `[1, 0, 0]`

#### Scenario: A part reached by two inputs publishes the declared one

- **WHEN** a coordinate is reached by two inputs and the author declared
  `Turn` against one of them
- **THEN** the entry's `input` is the declared one and `per_unit` is
  measured against that input alone, the other input's contribution
  being held at zero

#### Scenario: A document with no controls carries no table

- **WHEN** a root declaring no control is published
- **THEN** its document carries no `controls` key

#### Scenario: The machine and the corpus are untouched

- **WHEN** a root's controls are added, changed or removed
- **THEN** its `machine` object is unchanged in every byte, and the
  regenerated conformance corpus is identical to the committed one

#### Scenario: An input that cannot move the part is refused

- **WHEN** a `Turn` names an input that appears nowhere in the chain of the
  control's coordinate
- **THEN** publication is refused naming the part and the input

#### Scenario: A part does not move with its input at rest

- **WHEN** a `Turn` or `Slide` names an input whose displacement at the rest
  bank moves the control's coordinate by nothing
- **THEN** publication is refused naming the part, the input and the
  coordinate, and saying the part does not move with that input at rest

#### Scenario: A part the render omitted drops its control

- **WHEN** a parameter makes the render omit the part a declared control
  names
- **THEN** the published document's tree does not contain that part, its
  `controls` table has no entry for that control, the other controls are
  published unchanged, and the build is not refused

#### Scenario: Republishing an unchanged model changes nothing

- **WHEN** a model carrying controls is published twice
- **THEN** the two documents are byte-identical, the `controls` table's
  key order and each entry's field order included

#### Scenario: A captured photograph publishes no controls

- **WHEN** a root carrying controls is captured with the headless browser
  snapshot
- **THEN** that document carries no `controls` key, exactly as it carries an
  empty `instructions` table

#### Scenario: A sliding selector publishes its physical direction

- **WHEN** a selector's prismatic coordinate moves by six millimetres per
  design unit of the Slide's named input
- **THEN** its exported entry names kind slide, that input and coordinate,
  a per-unit ratio of six and the actual prismatic placement block

#### Scenario: Two controls identify two placements on one body

- **WHEN** a crank that both lifts and turns is exported with explicitly
  selected Slide and Turn controls
- **THEN** their part and joint-node paths agree, their selected coordinate
  ids and placement spans differ, and each span identifies the placement of
  the coordinate it names

#### Scenario: An inner motion does not rotate an outer joint's axis

- **WHEN** a body has non-parallel inner and outer joint placements and
  both are separately selected by controls
- **THEN** the published blocks distinguish the joints so their axis frames
  can be recovered at every committed pose without applying the inner
  joint's motion to the outer joint's axis

#### Scenario: A press on a prismatic coordinate is publishable

- **WHEN** a Button names a selector posed by a prismatic joint
- **THEN** its entry carries the instruction and the prismatic placement
  span without requiring or inventing a rotational placement

#### Scenario: Unsupported joint placement is not guessed

- **WHEN** a selected control coordinate cannot be associated with exactly
  its complete block of actual placement operations
- **THEN** publication refuses the control naming its coordinate and joint
  rather than publishing an invented or ambiguous interaction frame

## MODIFIED Requirements

### Requirement: Manifest contract

The manifest SHALL retain the document name `manifest.json` and SHALL declare
`format: "machinome-export"`, `version: 17`, a `drivers` table, an
`instructions` table, the `machine` object of the requirement "Every document
publishes its machine", and a `root` tree with the same observable schema and
child-name behavior as the normal-build `viewer.json`. Every document SHALL be
of this ONE FORM, whatever its tree declares: its version SHALL NOT be derived
from the tree's content or from its root's declarations, and no document
SHALL carry a `program` key, an `animation` object, `fps`, `frames`, `loop` or
the animation variable `$t`. When the exported node's project root is inside a
Git work tree with a commit checked out the manifest SHALL also carry a
top-level `source` object, the record of the revision the export was made
from, and SHALL omit the key otherwise. A rigid node SHALL emit one `model`
reference and stop recursion; a non-rigid node whose render result is a list
or tuple SHALL recurse into its children; a flexible leaf SHALL emit one
`flexible` object and stop recursion. Each node SHALL carry `name`, `type`,
`color`, `mtime`, and its operations as unevaluated expressions so the
machine's motion is preserved rather than baked to the constants of one
instant. A rigid model reference SHALL be derived relative to the selected
build directory that owns the artifact, SHALL remain rooted beneath the
export's `models/` directory with no parent traversal, and SHALL resolve to a
copied artifact so the export remains portable and self-contained regardless
of the caller's working directory. An artifact outside that build directory
SHALL make export fail before it creates or modifies the requested output.
Changes to the shared tree shape or operation serialization are breaking and
MUST bump `version` and update every producer and consumer of the shared
schema together.

A consumer SHALL read only the version of this one form and SHALL REFUSE a
document declaring any other version by name, before rendering or running
it, saying that the document is to be exported again. This is the one
refusal a consumer makes on a document's version, for every earlier version
alike: no requirement of this capability states another.

When the serialized document contains a subexpression occurring more than
once, the manifest SHALL carry a non-empty `bindings` table beside `drivers`
and `instructions`, under the shared-subexpression requirement above; when it
contains no such subexpression the `bindings` key SHALL be absent. A consumer
SHALL resolve the table before it evaluates any other expression: a consumer
ignoring `bindings` would resolve a binding name to nothing and place the
machine in a wrong pose, so a consumer that cannot resolve the table SHALL
refuse the document rather than render it.

The `instructions` table SHALL publish EVERY declared instruction, each entry
carrying exactly one of `targets` (where the drivers land) and `by` (how far
they travel from where they stand), both keyed by qualified driver id and both
in design units, beside `duration` in seconds.

A rigid node that declares markings under the `markings` capability SHALL
additionally carry a `markings` list, one entry per declared marking in
declaration order, each entry carrying the marking's `name`, a `model`
reference to its artifact under the same rules and the same portability
guarantee as the node's own `model`, its `color` in `#RRGGBB` form, and its own
`mtime` — the marking artifact's, not the node's, so a consumer that reloads on
change sees a redrawn decal without the part appearing to change. The key SHALL
be ABSENT on a node that declares no marking.

A marking entry SHALL NOT publish its placement: the artifact already holds the
artwork's surface in the part's own frame, so a consumer applies the part's
operations to it exactly as it applies them to the part's model, and no
consumer reproduces the placement arithmetic. A marking SHALL NOT carry a
`piece`, and SHALL NOT appear in the piece inventory.

The `markings` list SHALL be treated as ADDITIVE and SHALL NOT change
`version`. A consumer that ignores it renders exactly the picture it renders
without it, because a marking adds no solid, enters no operation, no binding
and no machine, and describes nothing the existing fields describe
differently — which is the `piece` precedent. A document whose tree declares
no marking SHALL carry no `markings` key on any node.

A published marking artifact's triangles SHALL wind so that each triangle's
normal points **away from the part**: radially outward from the wrap axis for a
`Wrapped` placement, and along the declared `normal` for a `Flat` one. The
promise SHALL hold whatever orientation the drawing tool gave the regions the
artwork was read from. A consumer MAY therefore treat a decal's own vertex and
face normals as the outward direction — to lift it clear of the surface it lies
on, to offset it, or to light it — without inspecting the part the decal
belongs to, and SHALL NOT be required to infer a side from the part's geometry.
This is a promise about the ARTIFACT, not an offset: the surface still sits on
the nominal cylinder or plane with no separation of its own.

The `source` object SHALL carry exactly two keys: `revision`, the full object
name of the commit checked out in the work tree containing the project root —
the root `project_root` gives for the exported node, on which the build
directory is anchored — as `git rev-parse --verify HEAD` prints it, whether
`HEAD` is a branch or detached; and `dirty`, a boolean that SHALL be true
exactly when `git status --porcelain --untracked-files=normal` run at that
root lists anything: a tracked file modified, staged, deleted or renamed, or
an untracked file that is not ignored. A file the repository ignores SHALL
NOT make the record dirty. The record SHALL be taken once, when the export
starts and before it builds, so the export's own build artifacts cannot mark
it dirty, and Git SHALL be asked without writing anything in the repository.
The export SHALL NOT refuse, and SHALL NOT warn about, a dirty tree: exporting
work in progress is normal, and the marker leaves the decision to the
consumer. The key SHALL be ABSENT, with no warning, when the root is not
inside a Git work tree, when the repository has no commit checked out, or when
Git cannot be run; nothing beyond the revision and the marker is recorded.

The `source` object SHALL be treated as ADDITIVE and SHALL NOT change
`version`. A consumer that ignores it renders exactly the picture it renders
without it, because a source record adds no solid, enters no operation, no
binding and no machine, and describes nothing the existing fields describe
differently — which is the `piece` precedent. An export whose project root is
not inside a Git work tree SHALL carry no `source` key.

#### Scenario: Every document is of the one form

- **WHEN** a root whose tree declares a `State`, a root declaring drivers and
  no `State`, and a root declaring nothing are each exported
- **THEN** each `manifest.json` declares `version: 17` and carries a
  `machine` object, and none carries a `program` key or an `animation`
  object

#### Scenario: A consumer refuses an earlier version by name

- **WHEN** a consumer of the one form is given a document declaring version
  8, and another declaring version 16
- **THEN** it refuses each by name before rendering it, saying the document
  is to be exported again

#### Scenario: Nothing publishes the animation variable

- **WHEN** any model is exported
- **THEN** no expression of its `manifest.json` reads `$t`

#### Scenario: Both instruction forms are published

- **WHEN** a root declares `Instruction(by={'crank': 10.0}, duration=0.5)`
  beside `Instruction({'crank': 40.0}, duration=0.5)`
- **THEN** the document's `instructions` table has an entry for each, the
  first carrying `by` and no `targets`, the second carrying `targets` and no
  `by`, both keyed by qualified driver id

#### Scenario: A document with nothing shared carries no bindings

- **WHEN** a tree whose expressions repeat no subexpression is exported
- **THEN** `manifest.json` has no `bindings` key and declares `version: 17`

#### Scenario: A document with sharing carries its bindings

- **WHEN** a tree whose expressions repeat a subexpression is exported
- **THEN** `manifest.json` declares `version: 17` and carries a non-empty
  `bindings` array, and a flexible leaf's `params` may reference the table

#### Scenario: Export starts in a project subdirectory

- **WHEN** a project model is exported from a working directory below its
  project root to an output directory elsewhere
- **THEN** every model reference contains no parent traversal and resolves to
  its copied artifact beneath the output's `models/` directory

#### Scenario: Export uses a configured or selected build directory

- **WHEN** export uses a relative configured build root or a named model's
  selected build directory
- **THEN** model references preserve artifact paths relative to that resolved
  directory and resolve beneath the export's `models/` directory

#### Scenario: A model artifact is outside its build directory

- **WHEN** a rigid node names an STL whose canonical path is outside its
  resolved build directory
- **THEN** direct export raises `ExportModelPathError`, CLI export exits
  nonzero with that diagnostic, and the requested output is not created or
  modified

#### Scenario: A part publishes the markings it carries

- **WHEN** a rigid node declaring `digits` and then `arrows` is exported
- **THEN** its entry carries a `markings` list of two entries in that order,
  each with `name`, `model`, `color` and `mtime`, and neither carries a
  placement or a `piece`

#### Scenario: A consumer reads a decal's outward side off the decal

- **WHEN** a document publishing a wrapped marking and a flat marking is read
  and each marking artifact's face normals are computed
- **THEN** every wrapped face normal points away from its wrap axis and every
  flat face normal points along the placement's declared normal, so displacing
  each vertex along its own normal moves the decal clear of the part and never
  into it

#### Scenario: A document with no marking carries no markings

- **WHEN** a tree whose parts declare no marking is exported
- **THEN** no node's entry has a `markings` key, and the document declares
  `version: 17`

#### Scenario: A marking's mtime is its own

- **WHEN** a marking's artwork is edited and the project is exported again
- **THEN** that marking entry's `mtime` has moved and the node's own `mtime`
  and `model` have not

#### Scenario: The picture is unchanged for a consumer that ignores markings

- **WHEN** a consumer that does not read markings reads a document whose
  parts carry them
- **THEN** it finds the same `format`, `version`, `machine` and `root` tree,
  with every other node field as the same tree publishes it without markings

#### Scenario: The OpenSCAD renderer does not draw markings

- **WHEN** a model whose parts declare markings is photographed with the
  OpenSCAD snapshot renderer, or opened by `machinome develop` without the viewer
  extra
- **THEN** it renders exactly as the same model without the markings, and
  neither the build nor the render fails

#### Scenario: An export of a committed project records its revision

- **WHEN** a project whose root is a Git work tree with one commit and
  nothing modified or untracked is exported
- **THEN** `manifest.json` carries `source` with `revision` equal to that
  commit's full hash and `dirty` false, and declares `version: 17`

#### Scenario: A modified tracked file marks the record dirty

- **WHEN** a tracked source file of that project is modified and the project
  is exported again
- **THEN** `source.revision` is the same commit and `source.dirty` is true,
  and the export is written

#### Scenario: An untracked file marks the record dirty

- **WHEN** a file that is neither tracked nor ignored is added to the
  committed project and it is exported
- **THEN** `source.dirty` is true

#### Scenario: An ignored file leaves the record clean

- **WHEN** the committed project holds only files its `.gitignore` ignores
  beside its tracked ones, including the build directory of an earlier export
- **THEN** `source.dirty` is false

#### Scenario: An export outside a repository carries no record

- **WHEN** a project whose root is not inside any Git work tree is exported
- **THEN** `manifest.json` has no `source` key and nothing warns

#### Scenario: No commit and no Git record nothing

- **WHEN** the project root is a Git repository with no commit yet, or the
  `git` executable cannot be found
- **THEN** no source record is taken and nothing warns

### Requirement: Embeddable widget behavior

The export channel SHALL ship the installed viewer's bundle as an auto-mounting
bundle, so an export directory renders on any static host with no machinome
process running. It SHALL keep its published names — the bundle
`machinome-viewer.js`, the auto-mount attribute
`data-solid-widget="<manifest url>"`, and the browser global
`MachinomeViewer` — and SHALL auto-mount every element carrying that attribute
once the page is ready, the machine running from the moment it is loaded. The
page query string SHALL set the initial state: `?t=<seconds>` is an instant
in elapsed seconds, a finite number not below zero, and the machine SHALL be
built at rest and run to it, with the signals that are on by default and
nothing sent, before it is first drawn. The former query `?autoplay=` SHALL be
refused, with a message saying that a machine runs from the moment it is
loaded and naming `?t=` for an instant. How the model itself is rendered —
tree composition, camera, colour, and the machine's motion — is the
`viewer-package` capability of machinome-viewer, which the export channel
embeds rather than reimplements.

#### Scenario: An instant in the query

- **WHEN** the export's `index.html` is loaded with `?t=2.5`
- **THEN** the machine is run from rest to 2.5 elapsed seconds before it is
  first drawn, and runs on from there

#### Scenario: The former autoplay query is refused

- **WHEN** the export's `index.html` is loaded with `?autoplay=0`
- **THEN** the page refuses it, saying a machine runs from the moment it is
  loaded and naming `?t=`

#### Scenario: Serving requires no backend

- **WHEN** the export directory is served by any static file host or opened
  through an iframe
- **THEN** the widget renders and runs the machine with no machinome process
  running

#### Scenario: An existing host page keeps working

- **WHEN** a hand-written page embeds an export by the documented bundle
  filename, auto-mount attribute, and browser global
- **THEN** it mounts and renders as before

### Requirement: A shared subexpression is published once

A published document — the export `manifest.json` and the normal-build
`viewer.json` alike — SHALL publish each subexpression that occurs more than
once among its expressions exactly once, as a named entry in an ordered
`bindings` table, and SHALL reference that entry by name everywhere the
subexpression occurred.

The expressions this covers are every operation's expression strings and every
flexible leaf's `params` values. A subexpression that is a single number or a
single name — a literal, an id of the bank or the clock's name — SHALL NOT be
bound: it is shorter written out than referenced.

`bindings` SHALL be a JSON array of objects, each carrying a `name` and an
`expression`, and SHALL be ordered so that an entry's expression names only
the clock's name `time`, ids of the bank the document publishes — keys of
its `drivers` and `states` tables and the memory ids of its `machine` object —
and entries appearing **earlier** in the array. A consumer SHALL therefore be
able to evaluate the table in one forward pass, into the same scope in which
it resolves the clock and the bank's values, before evaluating any operation
or `params` expression.

An entry SHALL NOT carry the inputs its expression depends on. The ordering
guarantee is what lets a consumer derive them: an entry's inputs are the names
it mentions together with the inputs of the entries it names.

A reference SHALL be the binding's name written where an expression would
otherwise be, with nothing marking it as a reference. It is an ordinary name
in the expression language and SHALL be resolved as the clock's name and an
id of the bank are resolved.

The table SHALL be ordered deterministically for a given tree, so that
republishing an unchanged model produces a byte-identical document.

An expression the producer cannot read SHALL be published **verbatim and
unshared**, and SHALL NOT prevent the document from being written. Sharing is
an improvement to a document that already published and already rendered, so an
expression the framework fails to understand SHALL cost only that expression's
share of the improvement. The producer SHALL warn once per such expression,
naming the offending text and identifying the expression — truncated, because a
published expression may be megabytes — and the rest of the document SHALL be
bound as usual.

The producer SHALL refuse to write a document only when the table it would
publish would be wrong: an entry naming a later entry, a name colliding with a
declared driver id, or a rewritten expression that does not reproduce what the
producer built. Those are defects in the framework, not in the model, and SHALL
be reported as such.

#### Scenario: A subexpression reused across operations is published once

- **WHEN** a document is published in which one subexpression appears in the
  operations of several nodes
- **THEN** its text appears once, as one `bindings` entry, and each of those
  operations carries that entry's name in place of the subexpression

#### Scenario: No expression text is repeated

- **WHEN** a document carrying repeated subexpressions, every one of them
  readable by the producer, is published
- **THEN** no operator application, call, or parenthesised group appears twice
  anywhere in the document's expressions and bindings taken together

#### Scenario: An expression the producer cannot read is still published

- **WHEN** a tree carries an expression the producer cannot read, beside
  expressions it can
- **THEN** the document is written, that expression appears verbatim and
  unshared, every readable expression is bound as usual, and a warning names
  the offending text and identifies the expression without printing all of it

#### Scenario: An unreadable expression does not silence the rest

- **WHEN** a tree carries one unreadable expression and a subexpression shared
  between two readable ones
- **THEN** the shared subexpression is still published once as a binding

#### Scenario: A bare number or name is not bound

- **WHEN** a document is published in which a literal and a driver id each
  occur many times
- **THEN** neither becomes a `bindings` entry, and both stay written out where
  they occur

#### Scenario: The table is ordered so one forward pass suffices

- **WHEN** a document carrying bindings is published
- **THEN** every name each entry's expression mentions is either the clock's
  name `time`, a key of the `drivers` or `states` table, a memory id of the
  `machine` object, a name defined by the expression language's own
  functions, or the name of an entry appearing earlier in the array

#### Scenario: Republishing an unchanged model changes nothing

- **WHEN** an unchanged model is published twice
- **THEN** the two documents are byte-identical, bindings and their order
  included

#### Scenario: The published document evaluates to what the flat one did

- **WHEN** a document carrying bindings is published, and each binding is
  substituted back into the expressions that reference it
- **THEN** the reconstructed expressions evaluate, at every value of the
  clock and of every id of the bank, to what the expressions the producer
  built evaluate to

### Requirement: Binding names cannot collide with anything the consumer resolves

Binding names SHALL be `_b0`, `_b1`, … in table order, so that a name is short
and cannot collide with the clock's name `time` or with any function the
expression language defines.

Where a qualified driver id in the same document would collide with a name the
table is about to use, the producer SHALL lengthen the prefix by a leading
underscore and re-derive the names, repeating until no collision remains. A
model SHALL NOT be refused because of the names its drivers were given, and a
driver id SHALL NOT be altered to make room.

#### Scenario: Ordinary names

- **WHEN** a document with bindings is published from a tree declaring no
  driver whose id begins with an underscore
- **THEN** its bindings are named `_b0`, `_b1`, … in table order

#### Scenario: A driver named like a binding

- **WHEN** a tree declares a driver whose qualified id is `_b0` and its
  document carries bindings
- **THEN** the document is published, the driver keeps the id `_b0` in its
  expressions and in the `drivers` table, and the bindings are named under a
  longer prefix that collides with nothing

### Requirement: What a binding name means to a consumer

The table is resolved before the document's other names, and dependence flows
through it. A consumer SHALL read a published document by these rules.

**Bindings resolve first.** A name appearing in an operation's expression, in a
flexible leaf's `params`, or in another binding SHALL be resolved as a binding
before it is treated as a driver id. A binding name SHALL NOT be reported as an
undeclared driver: a consumer that refuses a document naming an id absent from
the `drivers` table SHALL make that check after the table's names are known.

**Dependence flows through a binding.** Where a consumer bounds re-evaluation by
the inputs an expression depends on — the clock, an id of the bank, or both —
an expression naming a binding SHALL be treated as depending on every input
that binding transitively depends on. An operation whose whole expression is a
binding name that resolves through the table to an expression reading the
clock's name — which only the placement of a part a `rate=` relation moves,
and what composes through it, does — is a time-dependent operation and SHALL
be re-evaluated when time changes, exactly as it was when its expression was
written out in full.

**Every other name is unchanged.** A name that is neither the clock's name,
nor a binding, nor an id of the bank means what it means today: a function of
the expression language where the language defines one, and otherwise the
same unresolved name it was before bindings existed. This change introduces no
new name kind and no new resolution failure.

#### Scenario: An operation that is only a binding name still follows time

- **WHEN** an operation's expression is a binding name, and that binding
  resolves through the table to an expression over the clock's name `time`
- **THEN** a consumer bounding re-evaluation by inputs re-evaluates that
  operation when time changes, as it did when the expression was written out

#### Scenario: A driver reached through a binding is a dependence of the operation

- **WHEN** a binding's expression names a declared driver id, and an operation
  names that binding
- **THEN** the operation depends on that driver, and changing the driver's
  value re-evaluates the operation

#### Scenario: A binding name is not an undeclared driver

- **WHEN** a document declaring an empty `drivers` table carries bindings, and
  its operations name them
- **THEN** a consumer that refuses documents naming undeclared driver ids
  accepts it, because every name its expressions carry is the clock's name, a
  binding, or a function of the expression language

### Requirement: Publication preserves sharing from motion construction

The ordinary build and export producers SHALL preserve shared framework motion
values through final publication without first rendering their fully expanded
strings. Operations and flexible parameters SHALL participate together in the
existing shared-subexpression binding contract. Publication SHALL retain the
document's one form and version, expression vocabulary, deterministic
ordering, name-collision handling and legacy unreadable-text fallback.

SCAD-local sharing syntax and internal graph identifiers SHALL NOT occur as new
syntax in generated viewer expressions. A compact standalone scalar recognized
by the framework SHALL be lowered into the existing document language, rather
than forwarded as unreadable legacy text. Publishing SHALL preserve live
values and restore driver bindings according to the existing symbolic mode.

#### Scenario: A shared law reaches rigid and flexible outputs

- **WHEN** a framework motion value is reused in rigid operations and flexible
  parameters in a build or export
- **THEN** their document shares repeated compounds through its ordered
  bindings and no producer step constructs the fully expanded formulas

#### Scenario: Existing viewer consumes the result

- **WHEN** the producer publishes a shared machine to a viewer that reads the
  one form
- **THEN** the viewer evaluates its operations and flexible parameters with
  the existing expression language and controls, without a format upgrade

#### Scenario: Deterministic publication

- **WHEN** the same machine is published repeatedly with unchanged content
- **THEN** bindings and expression text are identical regardless of prior
  unrelated publications in the same process

#### Scenario: Nothing requires sharing

- **WHEN** a document contains no repeated compound expression
- **THEN** it omits bindings and retains the expression spelling appropriate
  to its content

#### Scenario: Legacy text sits beside native motion

- **WHEN** a document combines native shared motion and unreadable legacy text
- **THEN** native motion receives sharing, the legacy text remains verbatim with
  a truncated warning, and the existing table validity checks still apply

#### Scenario: A framework compact scalar returns through custom serialization

- **WHEN** a custom operation supplies the framework's compact standalone scalar
  text to a node-tree document producer
- **THEN** the scalar publishes through the existing expression language and
  bindings instead of introducing SCAD-local syntax into the document

### Requirement: A document publishes its states beside its drivers

A document whose tree declares a `State` SHALL carry a top-level `states`
table beside `drivers`, keyed by each declared state's qualified id and
ordered by it, each entry carrying `default`, `range`, `unit`, `dtype` and
`scale` under exactly the rules the `drivers` table follows: `default` in
NATIVE units, `range` in DESIGN units and never a clamp, `dtype` published by
name because a document is JSON, and `scale` and `unit` verbatim.

The two tables SHALL name DISJOINT sets of ids, and the split SHALL be the
HANDLE rule: every key of `drivers` is an input a person may move, and no key
of `states` ever is — a state is written by the machine at an event, and a
consumer that offered one as a handle would be offering what the framework
refuses. A consumer SHALL therefore drive the machine only by signals on keys
of `drivers` and by letting time pass.

Every free name a document's pose expressions read SHALL be a key of
`drivers`, a key of `states`, the published clock, a memory id of the
`machine` object, or a name of the document's own `bindings` table.

A document whose tree declares no state SHALL NOT carry the key at all.

#### Scenario: States publish their declarations

- **WHEN** a root holding two children of one class declaring
  `digit = State(default=0, range=(0, 9), dtype=int)` is published
- **THEN** the `states` table holds exactly `a.digit` and `b.digit`, each
  carrying that default, that range in design units, and `dtype: "int"`

#### Scenario: A state is not a handle

- **WHEN** a document of a tree declaring a `State` is published
- **THEN** no key of `states` is a key of `drivers`, no `instructions` entry
  targets a key of `states`, and no `controls` entry names a key of `states`
  as its input

#### Scenario: Every pose expression resolves

- **WHEN** a root's dials are posed from its states and its drivers
- **THEN** every free name in every operation of the tree is a key of
  `drivers`, a key of `states`, the published clock, a memory id of the
  `machine` object or a `bindings` name

#### Scenario: A tree with no state carries no table

- **WHEN** a root whose tree declares no `State` is published
- **THEN** its document carries no `states` key

### Requirement: A published commit says what it reads, writes and fires on

Each `machine.commits` entry SHALL carry `sources` and `targets` as lists of
qualified ids IN WRITTEN ORDER, `description` — the relation AS WRITTEN — and
`stated_by`, the class that stated it, so a consumer's refusal names what a
reader can find in the model. Every id in `sources` SHALL be a key of
`drivers`, a key of `states`, the published clock, or the `coordinate` of a
`rates` entry, a part a motor moves; every id in `targets` SHALL be a key
of `states`. In the place of a source that is a part other laws place,
`sources` SHALL carry what its place is reckoned from — those ids, once each —
since the document names no such part elsewhere. Every expression the entry
publishes SHALL read a part through where it stands, so that no published
expression names a part.

`at` SHALL carry `primitive` — `floor`, `ceil`, `sign`, or one of the six
comparisons — and `level`, the expression of the LEVEL QUANTITY whose surfaces
that primitive crosses. The level SHALL carry no jump node that a moving name
enters, one event being ONE surface family: a jump inside it, in the law of a
part it reads, is constant between events, and `shapes` classifies the level
with it standing. A remainder SHALL NOT appear as an event
primitive. The SURFACES of a primitive and the BRANCH it reads on a piece are
the ones the published jump vocabulary already defines and SHALL NOT be
published again.

`law` SHALL be a list of expressions ALIGNED WITH `targets`: the project's law
applied once to a symbolic token per source, which is exactly what the
framework inspects it as. A law returning a plain number SHALL publish a
numeric literal and never a null — a commit's law IS the value written, so a
constant is an answer and not an absence. A consumer SHALL evaluate those
expressions at the event's landing — in the one moving name its level reads,
otherwise in the clock — with every other moving name where it stands at that
instant, and at the PRE-EVENT value of every state.

A published law SHALL say what the framework's engine COMPUTES, which is not
always what the author's text spells. The engine calls the project's own
callable with numbers, and that callable's REMAINDER takes the sign of the
DIVISOR, while the document's `%` primitive is the truncated remainder — the
sign of the DIVIDEND — that both runtimes already evaluate identically. A
published law SHALL therefore carry a remainder in the floored form, composed
from the document's own `%` and its arithmetic, so that the published graph and
the callable give the SAME double for every pair of operands, the SIGN of a
zero result excepted, which compares equal as a number in either runtime. A
divisor that is a positive number SHALL be written in the short form, the
document's remainder and the divisor again where that is below zero. The
document's `%` SHALL keep its existing meaning in a published CHAIN, BOUND
and constraint LEVEL, because the framework evaluates THOSE through the
graph, and a published graph must say what was evaluated; what draws a part
follows the requirement "The bank poses the geometry".

A target declaring `dtype: "int"` SHALL be rounded ONCE, at the commit, to the
nearest whole NATIVE unit, and a value exactly halfway between two of them
SHALL take the EVEN one. NO conversion by `scale` SHALL be applied at a commit:
a commit law speaks native units already. The consumer SHALL read the
declaration from the `states` table and no key SHALL be added for it. The rule
is stated rather than left to a consumer because the runtimes' own rounding
functions disagree — one takes a half toward positive infinity, another away
from zero — on a value a counting machine lands on constantly.

A commit whose law cannot be evaluated — a remainder by zero being the case the
framework raises on — SHALL refuse the WHOLE run and commit nothing, which is
the atomicity a run already has. A document cannot express a raise, so a
consumer that computes a NON-FINITE value for a commit SHALL refuse the run
rather than bank it.

`shapes` SHALL carry one entry per input that can MOVE this relation's event
level, keyed by that input's id, whose value is the level's structural shape
in that input — `"affine"`, solved by one division, or `"kinked"`, cut at its
own breakpoints and each piece solved the same way. An input ABSENT from
`shapes` cannot move the level, and a consumer SHALL NOT examine the relation
for it. A CURVED level is refused at simulation construction and SHALL
therefore never appear. The kink BREAKPOINTS SHALL NOT be published: they are
the continuous selections in the published expression, which a consumer
re-derives.

#### Scenario: A commit publishes its event and its law

- **WHEN** a root states
  `(crank & units & tens).commits((units, tens), at=floor(crank / 360), law=advance)`
- **THEN** its `commits` entry names `crank`, `units`, `tens` as sources in
  that order, `units` and `tens` as targets, `at.primitive` is `"floor"`,
  `at.level` is the crank id divided by 360, and `law` holds two expressions
  whose free names are drawn from the sources

#### Scenario: An event level that reads the state it commits publishes it

- **WHEN** a clearing relation states
  `at = ring >= START + PITCH * (10 - digit)` over the digit it writes
- **THEN** `at.primitive` is `">="`, `at.level` is the difference whose zero
  is that surface, and the digit's id appears in it as an ordinary free name
  with no marking of any kind

#### Scenario: A relation an input cannot move is not listed for it

- **WHEN** a root has one relation on a crank level and one on a ring level
- **THEN** the first entry's `shapes` names the crank and not the ring, and
  the second names the ring and not the crank

#### Scenario: A law taking a remainder of a negative publishes what the engine computes

- **WHEN** a commit law states a remainder over a quantity a signal drives
  NEGATIVE
- **THEN** the value the framework banks is the remainder carrying the
  divisor's sign, the published law evaluated under the document's own
  expression semantics gives that same double, and no bare `%` stands where
  the two would differ

#### Scenario: An integer state landing on an exact half takes the even unit

- **WHEN** a commit law lands a `dtype: "int"` state exactly halfway between
  two whole native units
- **THEN** the banked value is the EVEN one, and that is the value the
  conformance corpus records for a second runtime to reproduce

#### Scenario: A kinked event level says so

- **WHEN** a committing relation's `at` is `floor(max(crank, 0) / 360)`
- **THEN** its `shapes` entry for the crank reads `"kinked"`, and the
  continuous selection stands in the published level for a consumer to cut at

### Requirement: A published bound says where signals halt

Each `machine.bounds` entry SHALL be ONE COMPILED CONSTRAINT — one side of one
bounded coordinate's declared range — and SHALL carry `coordinate` (the joint
coordinate's name: its part's path of linked names and the joint's, joined
by dots, with no rule on the path's segments, so that it is a label and
never a name an expression reads), `side` (`"low"` or `"high"`), `unit`,
`node` and
`joint` naming what a stop report must name, and `description`.

`value` SHALL be the CHAIN: one expression over the bank's ids giving that
coordinate's value, composed by substitution from the relations that determine
it, down to declared drivers and declared states, which stay free names. An
intermediate port SHALL be composed THROUGH and never appear. Every free name
of `value` SHALL be a key of `drivers` or of `states`.

`bound` SHALL be the declared bound compiled to an expression, reading the
coordinate's own start-of-run value under the document's published `own`
name and every coordinate it declares itself to read through that
coordinate's own chain. A numeric bound SHALL publish a number.

The LEVEL SHALL NOT be published: it is `value − bound` on the high side and
`bound − value` on the low side, `side` says which, and publishing it as well
would publish the bound twice. A consumer SHALL take the threshold
`max(0, level)` at the run's start; SHALL locate, along the run's path, the
earliest point at which any constraint's level would exceed its own
threshold, landing on the LAST REPRESENTABLE value — of the one moving name
the level reads, otherwise of the clock — that satisfies it, deciding
membership by EVALUATING the level there and never by comparing a float to a
bound; SHALL halt there every input with a signal on its way that the level
reads, that input standing at the landing and its signal ending with status
`blocked`, while the clock and every other signal go on; and SHALL judge
every constraint again over the bank the run ends at, refusing the whole run
where one is violated. A halt SHALL never stop the clock.

`plan` SHALL be the level's JUMP PLAN where the level carries a discontinuous
primitive and `null` otherwise: `skeleton`, the whole level with every jump
node replaced by a branch placeholder, and `jumps`, the jump nodes in the
expression's postorder, each with `name`, `primitive` and `level`.
Placeholders SHALL be minted at publication and be unique across the WHOLE
document, because a placeholder repeated across two plans would let two
different jump nodes share one published subexpression.

`shapes` SHALL carry one entry per input that can move the level, keyed by
that input's id, carrying the SKELETON's structural shape and one shape per
published jump, aligned with `plan.jumps`. An input absent cannot move the
level and SHALL NOT be examined for it. A CURVED level is refused at
simulation construction and SHALL never appear.

A declared range that NOTHING binds SHALL still be published, its `value` a
constant and its `shapes` empty: a decorative range on a part that rests is a
range the machine really declares, and a consumer examining it finds it moves
with nothing.

A document SHALL NOT publish a `spans` table: the bank holds no joint
coordinate, so there is no banked coordinate for a span to be keyed by, and a
bounded coordinate is reached only through its chain.

#### Scenario: A numeric range publishes its chain

- **WHEN** a root declares `range=(0, 9)` on a lift a driver reaches through
  one relation
- **THEN** two entries appear, `low` and `high`, each with the same `value`
  chain over that driver's id, `bound` a number, `plan` null, and `shapes`
  naming that driver

#### Scenario: A ratchet publishes a bound reading its own coordinate

- **WHEN** a root declares
  `range=(lambda turn: PITCH * floor(turn / PITCH), None)` on a crank's joint
- **THEN** one `low` entry appears whose `bound` reads the document's `own`
  name, whose `plan` carries the `floor` node with its level, and whose
  `shapes` entry for the crank carries a shape for the skeleton and one for
  that jump

#### Scenario: A freeze publishes both sides reading the own coordinate

- **WHEN** a root states both bounds of a selector's joint over that
  coordinate's own value and a comparison on the crank's phase
- **THEN** both entries publish, each reading the `own` name and the crank's
  id, and the crank's `shapes` entry names the comparison's jump

#### Scenario: A chain through a port carries no port

- **WHEN** a selector is wired `setting.drives(knob.travel, ratio=6)` through
  a plain `Port` and the knob's joint declares a range
- **THEN** the entry's `value` is an expression over the selector's driver id
  alone, the port's id appears nowhere in the document's `machine` object, and
  no `intermediates` list is published

#### Scenario: A decorative range publishes as a constant

- **WHEN** a root declares a range on a part no relation, wiring, formula or
  author code binds
- **THEN** its entries publish with a constant `value` and an empty `shapes`

#### Scenario: A bound halts the signal it blocks and time goes on

- **WHEN** a consumer runs a machine for two seconds with a signal on an input
  whose ranged lift reaches its `high` bound after one second, and a signal on
  another input the bound does not read
- **THEN** the first input stands at the landing with its signal `blocked`,
  the second signal goes on to its end, and the clock stands two seconds
  later than where the run began

### Requirement: A selected placement is complete and ordered

Publication of a selected joint placement SHALL refuse a missing, truncated,
duplicated or reordered operation block even when its surviving operations
are contiguous and carry the correct joint slot. An unchanged complete block
SHALL remain publishable after normal rebind and checkpoint restoration.
This validation SHALL NOT add serialized fields.

#### Scenario: One centring translation is missing
- **WHEN** one operation of an off-centre revolute placement is missing
- **THEN** span publication refuses the control and names its incomplete
  placement instead of publishing the contiguous surviving operations

#### Scenario: The pivot block is reordered
- **WHEN** the pivot's complete operations remain contiguous but change order
- **THEN** span publication refuses the control rather than describing a
  different motion as the selected joint

#### Scenario: A normal rebound block is unchanged
- **WHEN** the machine runs, restores a snapshot and republishes a complete
  selected joint placement
- **THEN** the span still identifies the correct complete block and the
  `machine` object and document shape remain unchanged

### Requirement: State-selected node colors are published as a choice

A document containing a symbolic color choice between two plain colours SHALL
publish that node's `color` as exactly `{when: <scalar expression>, on:
'#RRGGBB', off: '#RRGGBB'}`. `when` SHALL be a string in the existing scalar
expression grammar and SHALL use the existing shared-binding machinery, with
the same qualified scope as placement. The choice is part of the document's
one form and SHALL NOT change its version. No appearance bank or electrical
behavior SHALL be published. A color choice SHALL be published in this form
whether `machinome.math.when` made it over two `Color`s or two strings, or the
deprecated `machinome.color.color_when` made it, and they SHALL publish the
same bytes for the same colours written in lower case.

Ordinary build, export and snapshot producers SHALL use the common color
serialization. A numeric snapshot containing only a selected static hex SHALL
publish that static colour, since it contains no deferred choice. A node with
no symbolic choice and no look object SHALL publish its colour as a
`#RRGGBB` string or `null`.

#### Scenario: A live observed glass publishes its choice

- **WHEN** the glass's state-dependent color is built or exported through the standard producer
- **THEN** its existing node and model reference carry one conditional color and the document declares version 17

#### Scenario: Every machine publishes its choice the same way

- **WHEN** a root whose tree declares a `State` and a root declaring only
  drivers each carry a symbolic color choice
- **THEN** each publishes the choice as `{when, on, off}` beside its
  `machine` object, and each declares version 17

#### Scenario: A static colour stays a string

- **WHEN** a document carries only hex/None colors, including the numeric result of a constant `color_when` or `when` call
- **THEN** each of those nodes' `color` is a `#RRGGBB` string or `null`

#### Scenario: Shared state predicates remain shared

- **WHEN** multiple lamps and placements reuse one predicate graph
- **THEN** normal publication preserves its sharing through bindings rather than duplicating its ancestry per lamp

#### Scenario: A colour choice beside a conditional

- **WHEN** a document carries a symbolic color choice and a conditional placement
- **THEN** it declares version 17 and its color is still published as `{when, on, off}`

#### Scenario: Two Colors publish what two strings published

- **WHEN** a lamp's colour is chosen by `when` over `Color('#ffe684')` and `Color('#b4b1a4')`, and its twin by `color_when` over the same strings
- **THEN** both publish the same bytes

### Requirement: A document may publish a conditional

A conditional SHALL be published in the scalar expression language as
`(C ? A : B)`, OpenSCAD's own conditional, wherever an expression is published:
an operation, a flexible part's parameter, a `bindings` entry and the
`machine` object. `C` SHALL always be a comparison, written in place or
published once in `bindings` and read by its entry's name: a condition whose
expression is not already one SHALL be published as `(c != 0)`. A
subexpression of a side SHALL be shared through `bindings` as any other.

The conditional is part of the document's one form and SHALL NOT change its
version. A conditional with a plain-number condition chose at once and SHALL
publish only the side it chose.

#### Scenario: A placement chosen by a driver

- **WHEN** a model translates a part by `when(lever > 0.5, 10, 0)` and is
  built
- **THEN** the operation reads `((lever > 0.5) ? 10 : 0)` and the document
  declares version 17

#### Scenario: A condition that is not a comparison

- **WHEN** a placement is `when(lever, 10, 0)` for a symbolic `lever`
- **THEN** it is published as `((lever != 0) ? 10 : 0)`

#### Scenario: A plain-number condition publishes its choice

- **WHEN** a placement is `when(1, 10, 0)`
- **THEN** it is published as `10`, with no conditional

#### Scenario: A conditional in the machine

- **WHEN** a root's declared range has a bound written with `when` over a
  driver
- **THEN** that bound's published `bound` carries the conditional, and the
  document declares version 17

### Requirement: The conformance corpus exercises the conditional

The conformance corpus SHALL carry the bench whose two bounds are the seat
line written with `when`. The generator SHALL refuse to write a corpus that
does not exercise a conditional in a published bound, beside the features it
already refuses to miss, and its framework replay SHALL reproduce it.

#### Scenario: A corpus without the conditional is refused

- **WHEN** the generator is run with its conditional machine removed
- **THEN** it refuses to write, naming the conditional as uncovered

### Requirement: A node's colour publishes its look

A node's `color` SHALL carry the node's own look (`materials` capability) in
one of four forms:

- `null`, when it has none;
- a `#rrggbb` string, when its look equals a plain colour — metallic 0.1,
  roughness 0.6, transmission 0, and neither a coat nor a sheen — however it
  was declared: a colour string is published as written, and any other look as
  its lower-case hex;
- the look object `{"base_color": "#rrggbb", "metallic": m, "roughness": r,
  "transmission_weight": t}`, each number from 0 to 1, for every other look,
  carrying exactly these four keys when the look has neither a coat nor a
  sheen, and otherwise the keys of a coat or a sheen as well, as the
  requirement "A look with a coat or a sheen publishes its keys" says;
- the choice `{"when": C, "on": A, "off": B}`, for a look chosen by state, `C`
  published as the two-colour choice publishes its condition, in the same scope
  and through the same shared bindings as placement, and `A`, chosen where `C`
  is not zero, and `B` each a `#rrggbb` string or a look object.

The look is part of the document's one form and SHALL NOT change its version.
Every producer — build, export and snapshot — SHALL publish the same forms; a
numeric snapshot SHALL publish the look its state chose.

#### Scenario: A pane of glass

- **WHEN** a model with a part declaring only `material = GLASS` is built
- **THEN** that part's `color` is the look object of the glass, with exactly its
  four keys, and the document declares version 17

#### Scenario: Paint over steel stays a colour

- **WHEN** a part declares `material = STEEL` and `color = Color('#5288a4')`
- **THEN** its `color` is the string `#5288a4`

#### Scenario: A lens chosen between lit and clear

- **WHEN** a lens's `color` is `when(switch > 0.5, Color('#ffe684'), CLEAR)` over
  `material = GLASS`, `CLEAR` letting everything through
- **THEN** its `color` is `{when, on, off}` with `on` the string `#ffe684` and
  `off` a look object whose transmission is 1

#### Scenario: A look beside a conditional

- **WHEN** a root whose tree declares a `State` publishes a look object and a
  conditional placement
- **THEN** it declares version 17 and carries its `machine` object, its look
  object and its conditional

### Requirement: A look with a coat or a sheen publishes its keys

A look object (`materials` capability) whose look has a coat, a coat weight
above 0, SHALL carry `coat_weight` and `coat_roughness` beside its four keys,
and one whose look has a sheen, a sheen weight above 0, SHALL carry
`sheen_weight`, `sheen_roughness` and `sheen_tint`, each number from 0 to 1 and
the tint a `#rrggbb` string. A look with a coat weight of 0 SHALL carry no coat
key, and one with a sheen weight of 0 no sheen key, whatever its other coat or
sheen parameters. A look with a coat or a sheen SHALL NOT be published as a
`#rrggbb` string. The keys SHALL be written in the order `base_color`,
`metallic`, `roughness`, `transmission_weight`, `coat_weight`,
`coat_roughness`, `sheen_weight`, `sheen_roughness`, `sheen_tint`.

A coat and a sheen are part of the document's one form and SHALL NOT change its
version. Every producer — build, export and snapshot — SHALL publish the same
forms.

#### Scenario: A lacquered panel

- **WHEN** a model with a part whose surface is
  `SurfaceMaterial('lacquered paint', base_color='#5288a4', metallic=0.15,
  roughness=0.27, coat_weight=0.5)` is built
- **THEN** that part's `color` is `{"base_color": "#5288a4", "metallic": 0.15,
  "roughness": 0.27, "transmission_weight": 0.0, "coat_weight": 0.5,
  "coat_roughness": 0.03}` and the document declares version 17

#### Scenario: A cloth with a sheen

- **WHEN** a part's surface has sheen weight 1 and nothing else beyond the four
- **THEN** its look object carries `sheen_weight`, `sheen_roughness` and
  `sheen_tint` and no coat key

#### Scenario: A roughness without a coat is not published

- **WHEN** a part's surface sets `coat_roughness=0.2` and leaves `coat_weight`
  at 0
- **THEN** its look is published as it would be without the coat roughness

#### Scenario: A coat on one side of a choice

- **WHEN** a part's `color` is `when(switch > 0.5, LACQUER, MATT)`, only
  `LACQUER` coated
- **THEN** the choice's `on` is a look object carrying the coat's two keys and
  its `off` a look object carrying neither

#### Scenario: A coat beside a state and beside a conditional

- **WHEN** a root whose tree declares a `State` publishes a coated look, and
  another publishes a coated look and a conditional placement
- **THEN** each declares version 17 and carries its `machine` object and its
  coated look

### Requirement: A one-layer export cuts the tree

The tree of a one-layer export SHALL be the whole tree with every part not on
the layer removed, and then, in one walk from the leaves up that keeps every
child order:

- a group left with no child SHALL be removed;
- a group whose only remaining child is a group SHALL be joined to that child,
  repeatedly, into one entry, except that a group a kept entry of the
  document's `controls` table names as its joint SHALL NOT be joined to the
  group below it;
- a group with exactly one child that is a part, or with two or more children,
  SHALL be left as it is;
- the root SHALL always be kept, SHALL join an only-child group by the same
  rule, and SHALL be named with the layer's label.

A joined entry made of an outer group and its only child group SHALL carry:
the two names joined by a space, U+00B7 and a space, outer first (except at the
root, which takes the label); the child's operations followed by the outer
group's, so the innermost node's operations come first and the outermost's
last, and every node below keeps the world transform it has in the whole
export at every value of the machine's inputs, states and clock; the child's
`color` when it is not null and the outer group's otherwise; the larger of the
two `mtime`s; the child's `type`; the outer group's layer keys followed by the
child's keys the outer does not already name, the key absent when neither
names one; and the child's kept children. The root of a one-layer export SHALL
carry the operations of every group it absorbed, innermost first, followed by
its own.

#### Scenario: A chain of single groups becomes one entry

- **WHEN** a corner holds a tyre off the layer and an upright, the upright
  holds only a knuckle and the knuckle holds only a brake on the layer with
  two parts
- **THEN** the cut tree holds one entry named `left · upright · knuckle ·
  brake` with the brake's two parts, whose operations are the brake's, the
  knuckle's, the upright's and the corner's, in that order

#### Scenario: The root absorbs its only child

- **WHEN** the only child of the car's root left by the cut is its chassis
- **THEN** the cut root is named with the layer's label, carries the
  chassis's operations and holds the chassis's kept children

#### Scenario: A part keeps its place

- **WHEN** a part of the cut is posed at any value of the inputs
- **THEN** its world transform composed down the cut document equals the one
  composed down the whole export

#### Scenario: A joined entry keeps the nearest colour

- **WHEN** a knuckle declares a colour and the brake joined below it declares
  none
- **THEN** the joined entry carries the knuckle's colour

#### Scenario: A group with one part is left alone

- **WHEN** a pedal box on the layer holds one part
- **THEN** the cut tree keeps the pedal box with its part, unjoined

#### Scenario: A control's joint is never joined below

- **WHEN** the joint node of a kept control holds, after the cut, only a
  group
- **THEN** the two are not joined, and the joint keeps its own entry in the
  cut tree

### Requirement: A one-layer export keeps the whole machine's behaviour

A one-layer export SHALL carry the whole model's `drivers`, `states`,
`instructions`, `machine` and `places` objects and its `app` record, as the whole export
carries them, so the export behaves exactly as the whole model; a driver, a
state, an instruction, a commit, a rate or a play that moves no kept part
SHALL stay. Its `bindings` SHALL be those of its own document. In the
document's `controls` table, an entry whose part is not kept SHALL be left
out; every other entry SHALL name its part and its joint by their paths in
the cut tree and SHALL keep its `operation_span`, or its absence, its `axis`
and its `origin` as the whole export publishes them. The joint's own
operations SHALL lead the entry that holds them, at the indices they have in
the whole export, which the tree rule guarantees by never joining a kept
entry's joint to the group below it.

#### Scenario: The car still runs whole

- **WHEN** the car is exported with the key `brakes`
- **THEN** its `drivers`, `states`, `instructions` and `app` equal the whole
  export's, and its `machine` object equals the whole export's once each
  document's bindings are resolved

#### Scenario: A control on a dropped part

- **WHEN** a model's button is declared on a part that is not on the layer
- **THEN** the one-layer document's `controls` has no entry for it, and its
  instruction is still in `instructions`

#### Scenario: A turn whose joint holds only a group

- **WHEN** the joint node of a kept turn holds, after the cut, only a group
- **THEN** the two are not joined, the entry names the joint by its own name
  in the cut tree, and its span, axis and origin are the whole export's

#### Scenario: A joint joined to the group above it

- **WHEN** the joint node of a kept control is the only child of a group that
  holds nothing else
- **THEN** the two are joined, the entry names the joined entry as its joint,
  and its span is the whole export's

### Requirement: A one-layer document names its layer

The `manifest.json` of a one-layer export SHALL carry a top-level `layer`, the
key the export was made for, written by the export alone and placed before
`root`. A whole export SHALL NOT carry the key. The key SHALL NOT change the
document's version: a one-layer document SHALL be of the one form of the
manifest contract and declare its version, as a whole export does.

#### Scenario: The document says which layer it holds

- **WHEN** the car is exported with the key `brakes`
- **THEN** `manifest.json` carries `"layer": "brakes"`

#### Scenario: A whole export carries no layer

- **WHEN** a model declaring layers is exported without a key
- **THEN** its `manifest.json` carries no `layer`

#### Scenario: The cut leaves out a colour choice

- **WHEN** the only colour choice of a car whose tree declares a `State` is
  on a part off the exported layer
- **THEN** the whole export and the one-layer export each declare version 17

## REMOVED Requirements

### Requirement: A running root's document publishes the compiled program

**Reason**: No model declares a time base and nothing integrates a program
any more; every machine is simulated by one engine and every document
publishes the `machine` object instead of a `program` block. The version
ladder of the program (versions 5 to 13) goes with it.

**Migration**: Nothing replaces the `program` block. What a document says
about the machine is the requirement "Every document publishes its machine";
a document carrying `program` is refused by its version under "Manifest
contract", and is exported again.

### Requirement: The published edges say what each one reads, gives and computes

**Reason**: The program's edges were the published form of an integrated
program, which no longer exists; relations are published as commits, rates
and plays of the `machine` object, and every placement as an expression over
the bank.

**Migration**: Read a relation from `machine.commits`, `machine.rates` or
`machine.plays` (requirements "A published commit says what it reads, writes
and fires on", "The machine block publishes its rates", "The machine block
publishes its plays") and a placement from the tree's own expressions
("The bank poses the geometry").

### Requirement: A committed bank poses the geometry

**Reason**: The bank no longer holds joint coordinates; a part's placement is
composed through its relations down to drivers, states, the engine's memory
and the clock.

**Migration**: "The bank poses the geometry".

### Requirement: A running document's clock is a published name

**Reason**: Every machine has a clock, so the clock is published the same way
in every document, whatever its root declares; `program.clock` goes with the
`program` block.

**Migration**: "Every document's clock is the free name time": the clock is
`machine.clock`, always `"time"`.

### Requirement: The two runtimes share a conformance corpus

**Reason**: This corpus pinned the integrated program, its steps and its
agreement window, all of which go with the engine that integrated it.

**Migration**: "The two runtimes share one conformance corpus", which records
signals and runs exactly, bit for bit.

### Requirement: A running document publishes the controls its parts carry

**Reason**: Controls are published on every machine, whatever its tree
declares, and they are measured from the coordinate's chain rather than
from a compiled program.

**Migration**: "A document publishes the controls its parts carry".

### Requirement: A clocked root's document publishes its compiled machine

**Reason**: The block is published by every document, whatever its tree
declares, under the name `machine`, with the clock always present and the
`rates` and `plays` lists added; no producer asks whether a tree declares a
`State`.

**Migration**: "Every document publishes its machine". The block formerly
named `clocked` is `machine`, and a document of version 8 is refused by its
version under "Manifest contract", and is exported again.

### Requirement: A clocked document's clock and animation variable

**Reason**: There is no animation variable and no root without a clock: the
clock is always `time` and no model reads it.

**Migration**: "Every document's clock is the free name time".

### Requirement: The two runtimes share a clocked conformance corpus

**Reason**: Its steps were requests and triggers, which go; the one engine's
corpus records signals and runs, and adds the cases of several signals moving
together, motors and plays.

**Migration**: "The two runtimes share one conformance corpus".

### Requirement: A play edge is explicit in a version 9 running document

**Reason**: Plays are carried by the one engine's memory and published in the
`machine` object, not as an edge of an integrated program.

**Migration**: "The machine block publishes its plays".

### Requirement: The running corpus covers play semantics

**Reason**: This corpus goes with the integrated program it pinned.

**Migration**: The one corpus covers a play chain, under "The two runtimes
share one conformance corpus".

### Requirement: A time-driven program publishes its independent drives

**Reason**: A relation driven by the clock (`time.drives(...)`) is refused; a
part that moves at a rate is driven by a signal and a `rate=` relation.

**Migration**: "The machine block publishes its rates". In the model, write
`on = Driver(default=1)` and `on.drives(part, rate=...)`.

### Requirement: The producer corpus pins retained time-drive behavior

**Reason**: The time-drive corpus goes with clock-driven relations.

**Migration**: The one corpus covers a motor read and unread, a rate gliding
through zero and a position and a rate on one relation, under "The two
runtimes share one conformance corpus".

### Requirement: A running profile contact publishes compact immutable data behind a version gate

**Reason**: `ConvexProfile` and `profile_overlap` are refused: the one engine
integrates nothing and evaluates every law at a point.

**Migration**: Nothing replaces the `program.profiles` table. A model states
the contact as a rule of the machine's position or as a `Bound`.

### Requirement: Follow has an explicit versioned running edge

**Reason**: `Follow` is refused: the one engine integrates nothing.

**Migration**: Nothing replaces the follow edge. A model states the motion
with a `State` written by committing relations and a `drives` whose law reads
it, published under "A published commit says what it reads, writes and fires
on".

## RENAMED Requirements

- FROM: `### Requirement: A clocked document publishes its states beside its drivers`
- TO: `### Requirement: A document publishes its states beside its drivers`

- FROM: `### Requirement: A published bound says where a clocked request stops`
- TO: `### Requirement: A published bound says where signals halt`

- FROM: `### Requirement: State-selected node colors carry an explicit format gate`
- TO: `### Requirement: State-selected node colors are published as a choice`

- FROM: `### Requirement: A document that publishes a conditional declares version 15`
- TO: `### Requirement: A document may publish a conditional`

- FROM: `### Requirement: The engines' corpora exercise the conditional`
- TO: `### Requirement: The conformance corpus exercises the conditional`

- FROM: `### Requirement: A document that publishes a look declares version 16`
- TO: `### Requirement: A node's colour publishes its look`

- FROM: `### Requirement: A document that publishes a coat or a sheen declares version 17`
- TO: `### Requirement: A look with a coat or a sheen publishes its keys`
