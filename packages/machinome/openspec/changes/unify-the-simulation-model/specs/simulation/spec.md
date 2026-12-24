## ADDED Requirements

### Requirement: Every machine is simulated by one model of signals and time

The system SHALL simulate every machine the same way, whatever its tree
declares: `Sim(model)` SHALL take no step, and nothing in the framework
SHALL ask or name what sort of machine a model is. The machine SHALL have a
clock in seconds from `0.0`, banked as `time` and read by a test as
`sim.time`; it SHALL never loop and SHALL run only when a run lets time
pass. A model SHALL NOT read the clock: `self.time` read in a model SHALL
raise `TypeError` with a message saying to write a signal and a `rate=`.

The outside world SHALL change a machine's inputs by SIGNALS.
`sim.signal(name, to=value, duration=seconds)` and `sim.signal(name,
by=travel, duration=seconds)` SHALL take exactly one of `to` and `by`, in
the driver's design units, and SHALL return nothing, having moved nothing.
A signal SHALL start at the instant the clock stands at when it is sent,
from where its input stands then, and SHALL carry the input straight to its
target over its duration, standing exactly at the target from its end
instant on. An input declared a whole number SHALL be carried the same way,
through the values between, fractions included, and SHALL stand at a whole
number where its signal ends; whatever reads it while the signal is on its
way reads the value it stands at then. A signal given no duration SHALL take
one second. Every signal
sent before a run SHALL take effect in it together, and a new signal on an
input SHALL replace the one on its way. `sim.signal(name)` naming a
declared instruction SHALL send the signals the instruction states, over
its declared duration in machine seconds.

`sim.run(seconds)` SHALL let `seconds` of machine time pass, moving the
clock and every input with a signal on its way together, locating every
event on the way exactly and committing it in the order it happens, and
posing the tree once at its end. It SHALL return a `Run`: `origin` and
`end`, the two instants; `commits`, the events in order, each with its
`relations`, `targets`, `time` and `signals`; `stops`, each with its
`coordinate`, `side`, `bound`, `time` and `signals`; and `signals`, one
entry per signal, its `admitted` being the travel since the signal was
sent, in the input's units, and its `status` one of `active`,
`completed`, `blocked` and `cancelled`.

A signal of `duration=0` SHALL be refused when it is sent, naming the input
and one part, where a part's position reads that input; it SHALL be
admitted on an input that only triggers events or only switches a rate.

`drives` SHALL accept `rate=`: the driven part SHALL advance at that rate,
in its units a second, while the rate's sources hold it above zero, SHALL
hold where it stands while the rate is zero, and SHALL resume from there.
The developer SHALL declare no state and no time for it.

A declaration of a time base — `Time(loop=...)`, `Time.running()`,
`Time.elapsed()` — SHALL be refused where it is written, with a message
saying what to write instead.

`@testing_instant(t)` SHALL test the machine at `t` elapsed seconds: built
at rest and run to `t` with the signals that are on by default and nothing
sent, every event on the way committed.

#### Scenario: A signal is sent and nothing happens until time passes

- **WHEN** a counter fixture standing at rest, whose crank's teeth are
  counted by a committing relation, is sent `sim.signal('crank', by=360)`
- **THEN** the call returns `None`, `sim.time` reads `0.0`, the crank's
  value and every state stand as they stood, and nothing is committed

#### Scenario: A signal with no duration takes one second

- **WHEN** the same fixture is then run with `sim.run(1)`
- **THEN** the crank stands exactly 360 degrees from where it started,
  `sim.time` reads `1.0`, and the result's `signals` reports the crank's
  signal `completed` with its whole travel admitted

#### Scenario: A run finds every event on its way, in order

- **WHEN** the fixture is sent `sim.signal('crank', by=720, duration=2)` and
  run with `sim.run(2)`
- **THEN** the result's `origin` is the instant the run started and its
  `end` that instant plus two seconds, every tooth the crank passes is one
  entry of `commits`, in the order the crank reaches them, each entry's
  `time` lies between `origin` and `end`, and the counted teeth equal those
  a crank turned 720 degrees passes

#### Scenario: Two signals sent together move together

- **WHEN** two inputs of one machine are each sent a signal of one second
  before one `sim.run(1)`
- **THEN** both start at the run's start and arrive at its end, and an event
  whose level reads both is found once, at the instant the two inputs
  together reach it

#### Scenario: A motor runs while its signal is on

- **WHEN** a machine states `enabled.drives(shaft.turn, rate=6)` with
  `enabled` a driver of range 0 to 1 at `0`, is sent
  `sim.signal('enabled', to=1, duration=0)` and run for ten seconds
- **THEN** the shaft stands at 60 degrees, and no state, event or time
  declaration was written for it

#### Scenario: A motor holds while its signal is off and resumes

- **WHEN** that machine is then sent `sim.signal('enabled', to=0,
  duration=0)` and run for five seconds, then sent
  `sim.signal('enabled', to=1, duration=0)` and run for one second
- **THEN** the shaft stands at 60 degrees after the five seconds and at 66
  degrees after the last second

#### Scenario: A machine with no state is simulated the same way

- **WHEN** `Sim(arm)` is constructed over an arm whose tree declares
  drivers and no `State`, the arm is sent `sim.signal('shoulder', to=45)`,
  `sim.every(0.25, check)` is registered, and the arm is run for one second
- **THEN** the construction takes no step, `check` is called at 0.25, 0.5,
  0.75 and 1.0 with the arm posed at each instant, and the shoulder stands
  at 45 after the run

#### Scenario: Nothing names what sort of machine a model is

- **WHEN** a test reads `sim.clocked` or `sim.running`, or constructs
  `Sim(model, dt=0.1)`, over any model
- **THEN** each is refused by name, with a message saying what to write
  instead, and the simulation is unchanged

#### Scenario: A model that reads the clock is refused

- **WHEN** a model's `simulate()` writes `self.hand.turn = 6 * self.time`
- **THEN** reading `self.time` raises `TypeError`, the message naming a
  signal and a `rate=` as what to write, and nothing is posed

#### Scenario: A default-on motor stands where its time puts it at a tested instant

- **WHEN** a machine states `on = Driver(default=1)` and
  `on.drives(hand.turn, rate=6)`, and a test method is decorated
  `@testing_instant(2.5)`
- **THEN** the method sees the hand at 15 degrees, nothing having been
  sent

#### Scenario: A time base is refused where it is written

- **WHEN** a class body declares `time = Time.running()`
- **THEN** the class is refused where it is created, the message naming
  `rate=` for a motor and a `State` with `commits` for what the machine
  remembers

#### Scenario: A part never moves in zero time

- **WHEN** a machine whose dial is placed from an input is sent a signal of
  `duration=0` on that input
- **THEN** the signal is refused when it is sent, naming the input and the
  dial, and nothing changes

### Requirement: A signal names one declared input and reports its outcome in the run

A signal SHALL name a declared driver, by the qualified id the driver
enumeration gives it, or a declared instruction, by its qualified name.
`to=` and `by=` SHALL be stated in the driver's DESIGN units and converted
once through its declared scale, rounding to the nearest native unit for an
integer-typed driver; a driver with no scale SHALL take the value verbatim.
`by=` SHALL be measured from where the input stands when the signal is
sent, and SHALL NOT be added to the target of a signal it replaces. A
signal's end instant SHALL be computed once, when it is sent, as its start
plus its duration. A REVERSE signal — a negative `by`, a `to` below where
the input stands — SHALL be admitted and SHALL meet a stop exactly as a
forward one does.

Each of the following SHALL be refused when the signal is sent, by name,
changing nothing — no signal on its way, no bank value, no clock and no
pose:

- both or neither of `to` and `by`;
- a `duration` that is negative, not finite or not a number;
- a name that is a declared state, naming the state and saying a state is
  written by the machine at an event;
- the name `time`, saying the clock is not a signal and naming
  `sim.run(seconds)` as what advances it;
- a name nothing declares — a joint coordinate, a port or an unknown id —
  naming it and listing the declared inputs and the declared instructions;
- a signal the requirement "A run solves its path event by event" or the
  requirement "A motor is a relation with `rate=`" refuses when it is sent.

**Zero duration.** A signal of `duration=0` SHALL change its input at once:
it SHALL move first in the run that follows it, at the standing clock,
along one straight path of its own together with every other zero-duration
signal sent with it, every event on that path located, before the clock
starts to move. An event level or a bound that reads TWO inputs with
zero-duration signals on their way SHALL be refused when the second is
sent, naming the level and the inputs and changing nothing: that path has
no clock for the event to land in, and the message says to give one of
them a duration. A part's position SHALL be said to read an input when a
published pose expression of the tree names it — a part's placement or a
flexible part's shape, directly or through a published binding. A colour a
state chooses SHALL NOT be a position, and an input read only by the rate
law of a `rate=` relation SHALL NOT be a position read. A state an event
commits SHALL change at the event's instant, whatever reads it. An
`Instruction` of `duration=0` over an input a part's position reads SHALL
construct, and SHALL be refused when it is signalled, by the message a
zero-duration signal on that input receives.

**The outcome.** The `signals` of a `Run` SHALL hold one entry for every
signal on its way at any instant of that run — sent before it, or sent at an
instant scheduled inside it — naming its input. Its `admitted` SHALL be the
travel the input has made since the signal was sent, across every run, in
the input's DESIGN units and signed; its `status` SHALL be `active` when
the signal is still on its way at the run's end, `completed` when the input
stands at its target, `blocked` when a stop halted it, and `cancelled` when
a later signal on its input replaced it. A signal that a run has listed
and that is replaced after that run SHALL be listed once more, `cancelled`,
by the next run; a signal sent and replaced with no run between SHALL be
listed by no run. The simulation SHALL keep, for each input, no more than
the signal on its way and one replaced signal still to be listed, however
many signals are sent between two runs. A halted signal SHALL NOT resume:
no travel it did not make SHALL be remembered anywhere, and no later run
SHALL continue it. A new signal on that input SHALL be accepted at once,
and SHALL be halted again with `0` admitted if it pushes into the same
stop. A signal arriving EXACTLY on a bound SHALL report `completed`, the
bounds being inclusive. Where one instruction names several inputs, EACH
signal SHALL report for itself and no instruction-level summary SHALL be
owed: one of them halted SHALL hold none of the others back.

The same signals, runs and scheduled actions, made in the same order from
the same bank, SHALL give the same entries, the same bank and the same
records.

#### Scenario: A new signal replaces the one on its way

- **WHEN** a crank standing at `0` is sent `sim.signal('crank', by=360,
  duration=2)`, `sim.at(1).signal('crank', to=0, duration=1)` is
  registered, and the machine is run for two seconds
- **THEN** the run's `signals` reports the first signal `cancelled` with
  `180` admitted and the second `completed` with `-180` admitted, and the
  crank stands at `0`

#### Scenario: Signals sent again and again between two runs

- **WHEN** a crank is sent `sim.signal('crank', by=360, duration=2)`, the
  machine is run for one second, the crank is then sent a thousand signals
  one after another with no run between, and the machine is run again
- **THEN** the second run's `signals` holds two entries for the crank, the
  first signal `cancelled` with `180` admitted and the last of the thousand
  on its way, and the simulation kept one replaced signal between the two
  runs

#### Scenario: A halted signal does not resume and reports its travel

- **WHEN** a rack declaring `range=(None, 50)` stands at `45`, driven by
  `steer` at ratio `1.0`, is sent `sim.signal('steer', by=10, duration=1)`
  and run for one second, then run for ten more
- **THEN** the first run reports the signal `blocked` with `5` admitted,
  the rack stands at `50` through the ten seconds, a new
  `sim.signal('steer', by=10)` is accepted and reports `blocked` with `0`
  admitted, and a `sim.signal('steer', by=-4)` reports `completed`

#### Scenario: An instruction naming two inputs reports each for itself

- **WHEN** an instruction moves a stopped input and a free one over the
  same duration, and the machine is run for that duration
- **THEN** the run's `signals` holds one `blocked` entry with the travel
  its input made and one `completed` entry with all of its own, and the
  free input was not held back

#### Scenario: Only a declared input can be signalled

- **WHEN** `sim.signal('first.turn', by=10)` names a joint coordinate, or
  `sim.signal('units', to=3)` names a declared state, or
  `sim.signal('time', by=1)` names the clock
- **THEN** each is refused by name — the first listing the declared inputs
  and instructions, the second saying the machine writes a state, the third
  naming `sim.run` — and nothing changes

#### Scenario: A zero-duration signal moves before the clock

- **WHEN** a machine whose `count` commits on the rising steps of
  `floor(press)`, and of which no part's position reads `press`, is sent
  `sim.signal('press', to=3, duration=0)` from `0` and run for one second
- **THEN** three commits are reported, each at instant `0.0`, `press`
  stands at `3`, and `sim.time` reads `1.0`

#### Scenario: A zero-duration instruction on a position is refused when signalled

- **WHEN** a root declares `'Set': Instruction({'crank': 90.0},
  duration=0.0)` over a crank that places a part
- **THEN** the simulation is constructed, and `sim.signal('Set')` is
  refused naming `crank` and the part, with nothing changed

#### Scenario: The same script gives the same answers

- **WHEN** the same machine is given the same signals, runs and scheduled
  actions in the same order twice from the same bank
- **THEN** every run's `commits`, `stops` and `signals`, and the bank after
  each run, are equal

### Requirement: An absolute signal lands on its stated target

For `sim.signal(input, to=target, duration=...)` the machine SHALL hold the
once-converted native target apart from the travel `target - current`. At
the signal's end instant the input SHALL stand at that exact native target,
its signed-zero bit included, and every chain and `Bound` that reads it SHALL
see that endpoint before the stop judgement and the commit. A signal
arriving exactly on an inclusive bound SHALL complete without a stop. This
SHALL hold for zero- and positive-duration signals and in both rounding
directions, without changing where the input stands at earlier instants or
the meaning of `by=`. A signal that genuinely travels beyond a bound SHALL
still be halted and report its actually admitted travel; the system SHALL
NOT relabel a halt after committing an overshoot, nor introduce a clearance
tolerance.

#### Scenario: A rounded travel does not turn an exact upper landing into a stop

- **WHEN** a driver at the binary64 value immediately above `-4.9425`
  drives a Prismatic joint whose inclusive upper bound is `3.9075`, and
  `sim.signal(name, to=3.9075)` is sent and the machine run for one second
- **THEN** the input ends at exactly `3.9075` and the joint at its bound,
  the signal reports `completed`, and no stop is reported, even though
  adding the rounded travel to the starting value would have produced
  `3.9075000000000006`

#### Scenario: A read-dependent bound agrees at its endpoint

- **WHEN** the same signal meets an upper `Bound` reading a standing
  coordinate at `3.9075`
- **THEN** the bound sees the exact target at the signal's end and the
  signal completes without a stop

#### Scenario: An actual crossing is not hidden

- **WHEN** the same mechanism is sent a target strictly beyond the stated
  upper bound
- **THEN** the signal reports `blocked`, the input stands where the stop
  halted it, and the requested endpoint is not silently landed

#### Scenario: Relative and signed-zero semantics remain distinct

- **WHEN** an otherwise identical `sim.signal(name, by=...)` is sent, or an
  absolute target is negative zero
- **THEN** the relative signal keeps its additive travel, while the
  absolute signal ends on the requested native endpoint bit

#### Scenario: Shorter runs leave the rest of a signal to the next run

- **WHEN** a signal of `duration=4` is sent and the machine is then run
  240 times for `1/60` of a second
- **THEN** the clock stands a rounding short of `4`, the signal is still
  `active`, and the next run carries the input exactly to its target and
  reports it `completed`

### Requirement: A simulation is built at rest and scheduled at exact instants

`Sim(node, meshes=False, state=None, record=None)` SHALL be constructed over
one assembly with no step. On construction it SHALL enumerate the declared
drivers and states across the whole linked tree and bind each default
through `set_state` by qualified id, so a state-consuming assembly —
including one whose drivers live only on descendants — renders under a
complete snapshot from the first render, and SHALL pose the tree once.
`state` MAY give initial values for declared drivers, declared states and
the clock by qualified id, bound over the declared defaults before that
first render; a name in it that is not a declared driver, state or `time`
SHALL be refused as `set_state` refuses it, and a joint coordinate id SHALL
be refused too, because a joint coordinate is computed from the bank.

`sim.run(seconds)` SHALL require a finite, non-negative number of seconds
and SHALL reject any other before firing an action or changing anything,
naming the instant the machine stands at. `sim.run(0)` SHALL be admitted:
the clock does not move, and only the zero-duration signals and the actions
due at that instant take effect.

`sim.at(t)` SHALL treat `t` as an absolute instant in elapsed seconds, SHALL
refuse an instant before `sim.time` with `ValueError` naming the instant and
the current time, registering nothing, and SHALL accept the current instant,
whose actions run in the next run, `run(0)` included. Scheduled actions
SHALL be deferred, never eagerly evaluated expressions:
`sim.at(t).run(fn)` SHALL call `fn(sim)` once, with the machine posed at
`t`; `sim.at(t).signal(...)` SHALL take exactly the words of `sim.signal`,
SHALL be refused for what `sim.signal` refuses, and SHALL send a signal that
starts at `t`. `sim.every(period, fn, *args)` SHALL require a finite
positive period and SHALL call `fn(*args)` at every instant `k * period`
the machine passes after it is registered, the run's end included, with
the machine posed at that instant; each instant SHALL be computed as
`k * period` and never accumulated. Actions due at an instant SHALL run
before the cadences of that instant. The cost of each cadence SHALL be
accounted per slot, so scenario reports can state assertion cost separately
from the cost of the runs.

No instant need be a multiple of anything. A run that crosses scheduled
instants SHALL pose the machine at each of them, and SHALL locate exactly
the events, in the same order, at the same landings and with the same
values, that the same span made as consecutive runs meeting at those
instants locates; the `Run` it returns SHALL report the whole span.

#### Scenario: Defaults bind before first render

- **WHEN** a simulation is constructed over an assembly whose `render()`
  reads a declared driver
- **THEN** construction succeeds with the declared default bound, with no
  unbound-state error

#### Scenario: A driverless root with driver-declaring children simulates

- **WHEN** a driverless root holds `x_axis` and `y_axis` instances of one
  class declaring `motor`
- **THEN** construction binds both children's defaults under
  `x_axis.motor` and `y_axis.motor`, and a signal addresses each
  independently

#### Scenario: Initial values bind over the defaults

- **WHEN** `Sim(node, state={'crank': 30.0})` is constructed over a root
  whose `crank` declares a default of `0.0`
- **THEN** `sim.state['crank']` is `30.0` before any run and the first
  render was posed at it, while `Sim(node, state={'first.turn': 10.0})`
  naming a joint coordinate is refused

#### Scenario: A deferred action sees the machine at its instant

- **WHEN** `sim.at(2.5).run(fn)` is registered and the machine runs for
  three seconds
- **THEN** `fn` is called once, with `sim.time` reading `2.5` and the tree
  posed at that instant

#### Scenario: Any instant is an instant

- **WHEN** `sim.at(0.05).run(fn)` and `sim.every(0.07, check)` are
  registered on a machine standing at `0.0`
- **THEN** both are accepted, `fn` runs at `0.05`, and `check` runs at
  `0.07`, `0.14` and every later multiple the machine passes

#### Scenario: A negative run has no effects

- **WHEN** a machine with an action due at its current instant calls
  `sim.run(-1)`
- **THEN** the call is refused naming the instant the machine stands at,
  and its clock, bank, pending actions, cadences and signals on their way
  are unchanged

#### Scenario: Past scheduling is refused

- **WHEN** a machine standing at `10.0` registers an action at `9.0`
- **THEN** `ValueError` is raised naming the instant and the current time,
  and no action is registered or executed

#### Scenario: Current-instant scheduling remains valid

- **WHEN** a machine standing at `10.0` registers an action at `10.0` and
  calls `sim.run(0)`
- **THEN** that action runs once at `10.0` and the clock does not move

#### Scenario: A signal sent at an instant starts there

- **WHEN** `sim.at(2.0).signal('Crouch')` is registered on a machine at
  rest and the machine runs for four seconds
- **THEN** the instruction's signals start at `2.0`, the inputs stand still
  before it, and the run's `signals` reports them

#### Scenario: A run split at scheduled instants finds the same events

- **WHEN** one machine is run for four seconds with a cadence every half
  second, and a second machine from the same bank is run eight times for
  half a second with no cadence
- **THEN** both report the same commits in the same order, at the same
  instants, with the same values, and end at the same bank

### Requirement: Snapshot, restore and reset act on the machine's bank

`sim.snapshot()` SHALL return a `MachineSnapshot`: a value object holding
the machine's identity and its whole bank — every driver, every state, the
clock and the memory the engine keeps for `rate=` and `Play` relations. Two
snapshots of one bank SHALL compare equal. A snapshot SHALL NOT carry the
signals on their way.

`sim.restore(snapshot)` SHALL compare the snapshot's identity with the
simulation's FIRST, under the requirement "A simulation publishes its
machine's identity", and refuse a mismatch touching nothing. It SHALL then
replace the bank, end every signal on its way, clear the records, and pose
the tree over the restored bank, the pose being made before that bank
becomes the simulation's: a snapshot whose pose the tree refuses SHALL leave
the previous bank, the previous signals and the previous pose standing. A
signal a restore ended SHALL move nothing afterwards. `sim.initial` SHALL be
the snapshot taken at construction and `sim.reset()` SHALL be
`restore(sim.initial)`.

`sim.state` SHALL return the drivers, the states and the clock by qualified
id, as a fresh mapping, and SHALL NOT list the memory the engine keeps; a
part's position SHALL be read from the part, as
`sim.node.<part>.<joint>.value`.

#### Scenario: A snapshot restores the bank and not the signal

- **WHEN** a crank is sent `sim.signal('crank', by=360, duration=2)` and
  run for one second, a snapshot is taken, the machine is run one more
  second, the snapshot is restored and the machine run one second again
- **THEN** after the restore the bank, the clock and the tree equal the
  snapshot's, with the crank at `180`, and the last run leaves the crank at
  `180`, the signal having ended

#### Scenario: A motor is restored exactly

- **WHEN** a machine whose shaft a `rate=` relation turns is run, a
  snapshot is taken, the machine is run and switched, and the snapshot is
  restored into a new simulation of the same model
- **THEN** the shaft's value read from the part is, bit for bit, the value
  it held when the snapshot was taken, and the same later runs give the
  same values in both simulations

#### Scenario: Reset returns to the initial snapshot

- **WHEN** a simulation has run and `sim.reset()` is called
- **THEN** `sim.snapshot() == sim.initial`, the clock reads `0.0`, the bank
  is the rest bank, no signal is on its way and the records are empty

#### Scenario: The engine's memory is not a state

- **WHEN** a machine with a `rate=` relation and a `Play` relation has run
- **THEN** `sim.state` holds exactly its drivers, its states and `time`,
  and each part's position is read from the part

### Requirement: A run solves its path event by event

A run SHALL be ONE path in time, from the instant the bank stands at to
that instant plus the run's seconds, along which the clock and every input
with a signal on its way move together and every other bank value stands.
The path SHALL be piecewise straight in the clock and the moving inputs,
and SHALL break where a signal arrives, where a stop halts one, where the
engine captures the memory it keeps for `rate=` and `Play` relations, and at
every scheduled instant. Every rule below SHALL be applied piece by piece.
The bank SHALL hold every driver, every state, the clock and that memory by
qualified id; joint coordinates and ports SHALL NOT be in it, being what the
ordinary enumeration computes from it on every pose.

Along that path the system SHALL locate events EXACTLY, with no sampling,
no bisection, no tolerance and no knob:

1. On each piece each committing relation's `at` level SHALL be classified
   structurally, over the set of names that move on that piece and that it
   reads, once per set and kept. A level that reads no moving name on a
   piece SHALL NOT be examined there. An AFFINE level's surfaces SHALL be
   solved by division; a KINKED level SHALL be cut at its own breakpoints
   and each sub-interval solved the same way; a level of DEGREE TWO in the
   clock along the piece — a product of two names moving together, or a
   part whose rate glides — SHALL be solved by one square root per monotone
   stretch, the piece split at the parabola's vertex, and the square root
   SHALL NOT decide a landing. A level CURVED in a name a signal or a rate
   can move SHALL be refused at simulation construction, by name, naming
   the relation, the name whose motion curves it and the primitive, and
   saying an event is solved and never searched.
2. A crossing SHALL fire only when the step is RISING — `at`'s branch
   after the crossing greater than its branch before. For the first
   crossing of a path that does not start on a surface, the branch before
   SHALL be read at the point from which the path resumed — the run's
   start, a piece's start or the previous landing — and never between
   that point and the crossing; the branch after SHALL be read AT THE
   LANDING. A falling step SHALL fire nothing; a mechanism
   that commits on the other edge states it by negating its own level.
   Where the level stands exactly on a surface where the path starts, the
   branch before SHALL be read there and the far side asked for at the next
   representable value the path reaches.
3. The next event SHALL be the rising crossing whose landing comes FIRST IN
   TIME over all committing relations, never the one solved at the
   smallest fraction of a piece. A crossing SHALL land in the one moving
   name its level reads, and otherwise in the clock. Two crossings SHALL be
   ONE event exactly when they landed in the same name on the same
   floating-point value; two crossings at one instant landed in different
   names SHALL be two events, taken in the sorted order of those names,
   which is the order `sim.state` lists them in, the later reading what
   the earlier committed and firing only where its level still rises
   there. No tolerance SHALL
   decide either question, and declaration order SHALL NOT be observable.
4. The landing name SHALL take the NEAREST REPRESENTABLE VALUE ON THE FAR
   SIDE of the surface, found by walking the solved value in float space,
   and that one value SHALL be used both for the event's reads and for the
   resumption of the remaining path, so no event can fire twice.
   Membership of a value in the far side SHALL be decided by evaluating the
   jump node's BRANCH at that value, never by comparing it to the surface.
   The walk SHALL bracket in a first step sized by the segment it walks on —
   the larger of the landed value's own magnitude and the magnitudes of the
   piece's ends — and never by the magnitude of a value that happens to be
   zero.
5. **A crossing belongs to the run whose path CONTAINS its landing.** A
   landing ON the run's end, or on the instant a signal arrives, is reached
   there, so a NON-STRICT surface reached exactly there fires. A landing one
   representable value BEYOND that point — which a STRICT comparison
   reached exactly produces — SHALL fire when a later motion carries the
   path past it. A crossing solved at the start of a piece whose far side
   lies ahead inside the path IS an event, and a path resuming from its OWN
   landing fires nothing.
6. Every relation firing at that event SHALL evaluate its `at` and `law`
   callables at the landing and at the PRE-EVENT value of every state —
   including a state the same relation writes and a state another relation
   writes at the same event — and the targets SHALL take the results
   together. Two relations firing at one event and writing the SAME state
   is a CONFLICT, and the whole RUN SHALL be refused, naming the state by
   its qualified id, both relations as written and the landing, and
   committing nothing.
7. The remaining path SHALL be solved again from the landing with the new
   bank, so an event surface that reads a committed state moves with it,
   until the path is exhausted. At a landing in one name every other moving
   name SHALL stand where its own path puts it at that instant, and never
   further back than where the path resumed: an event landed in the clock
   SHALL NOT take an input back over the place an event before it landed
   that input in.

Each of the following SHALL be refused when the signal that would make its
names move together is sent, by name, naming the level as written and the
names it reads, and changing nothing: a level of degree above two along a
piece; a jump inside a bound whose argument is of degree two; and a cam —
`piecewise`, or a kinked argument — over a part whose rate glides.

A commit value that is not a FINITE number SHALL refuse the WHOLE run,
naming the relation as written, the state by its qualified id and the value,
judged BEFORE an integer state's rounding.

A run SHALL NOT pose the tree between events: `at` and `law` read only
banked values, and the tree SHALL be bound once at the run's end and once at
every scheduled instant inside it. A run SHALL be ATOMIC: a refused run
SHALL commit nothing and SHALL leave the bank, the clock, the signals on
their way, the tree and the records exactly as they were. That atomicity
SHALL include the final pose: the tree SHALL be posed over the run's
working bank BEFORE that bank becomes the simulation's, and a pose the tree
refuses SHALL leave everything standing, the refusal being raised to the
caller.

A committing relation that no signal and no rate can reach — one whose
every source is a state — SHALL be refused at simulation construction, by
name, saying that its event level moves with no declared driver and with no
part a `rate=` relation moves.

A run SHALL NOT be refused for the time it covers, nor for the number of
events that time holds. A run SHALL be refused with `TooManyEvents`, which
is a `MachineError`, when one committing relation fires more than one
thousand events IN A ROW WITH NO TIME PASSING BETWEEN THEM: each at the
instant of the one before it, or landed in the same name at the same value
or at the next representable value beyond it. Any other event of that
relation SHALL start the row again, and the row SHALL be kept over a run
split at scheduled instants. The judgement SHALL be made over the events
ACTUALLY LOCATED, one by one, never over a count estimated from the travel
and the surface spacing; the refusal SHALL name the relation as written and
the maximum, SHALL say what the machine does, SHALL NOT say to split the
run, and the run SHALL commit nothing. A signal of zero duration that
carries an input across more than one thousand surfaces of one relation is
such a row, its events all at one instant: it SHALL be refused naming the
input, the refusal saying to give the signal a duration.

Each entry of a run's `commits` SHALL name the relations that fired as
written, the targets with their new values, the instant of the event and
where every input with a signal on its way stood at it, each in its native
units as the bank holds it. A run in which one signal moves its input alone
SHALL land every event in that input, so that its events, their order,
their landing floats and the values written are those of the path along
that input alone.

#### Scenario: One run fires one event

- **WHEN** a register fixture standing at `units = 0` with
  `at = floor(crank / 360)` is sent `sim.signal('crank', by=360)` and run
  for one second
- **THEN** exactly one commit is reported, at the instant its landing
  gives, `sim.state['units']` is `1`, and `sim.state['crank']` is `360`

#### Scenario: Ten events in one run equal ten runs of one

- **WHEN** one `sim.signal('crank', by=3600, duration=10)` run for ten
  seconds is compared with ten successive `sim.signal('crank', by=360)`
  each run for one second, from the same initial bank
- **THEN** both give the same bank, entry for entry, and the same ten
  events in the same order with the same landing values

#### Scenario: A backwards signal fires nothing

- **WHEN** a register fixture standing at `units = 9` is sent
  `sim.signal('crank', by=-3600)` and run
- **THEN** no event is reported, `units` and `tens` hold, `crank` has moved
  the whole travel, and the pose follows the crank

#### Scenario: An event surface that reads its own state moves with it

- **WHEN** a clearing fixture whose `at` is
  `ring >= START + PITCH * (10 - digit)` sweeps its ring far enough to clear
  a dial, and then sweeps further
- **THEN** exactly one event fires on the first sweep, the digit is zero
  after it, and the second sweep fires nothing

#### Scenario: The landing is on the far side of the surface

- **WHEN** a crossing of `floor(crank / 360)` is solved at `crank = 360`
- **THEN** the law is evaluated at exactly `360.0`, the floor branch there
  is `1`, and resuming the path from that value does not fire the event
  again

#### Scenario: Simultaneous commits read the same pre-event state

- **WHEN** two committing relations cross at one landing and each law reads
  a state the other writes
- **THEN** both read the values that stood before the event and both sets
  of targets take their results together

#### Scenario: Surfaces one ulp apart are two events

- **WHEN** two committing relations have comparison surfaces differing by
  one representable value, and one run crosses both
- **THEN** two events are reported, in path order, the second law reading
  what the first committed, whether the crossing happens inside one long
  run or inside the shorter run that reaches just past it

#### Scenario: The branch before a crossing is read where the path resumed

- **WHEN** a fixture with `at = floor(crank / 36)` is signalled to
  `251.99999999999997` and run, then signalled to `254.99999999999997` and
  run
- **THEN** the second run fires one event and the teeth stand at `7`, as
  signalling to `251` and then to `255` leaves them

#### Scenario: The earliest event in time comes first

- **WHEN** two inputs are signalled together and two committing relations,
  each reading one of them, cross on one piece, the first in time being the
  later of the two in its own input's fraction of travel
- **THEN** the event that happens first in time is committed first, and the
  later one reads what it committed

#### Scenario: An event read by two moving inputs lands in the clock

- **WHEN** a committing relation whose level reads `a + b` is crossed while
  `a` and `b` are both signalled in one run
- **THEN** the event is landed in the clock, at the first representable
  instant on its far side, and the commit reports where `a` and `b` stood
  at that instant

#### Scenario: A product of two moving inputs is solved

- **WHEN** a committing relation's level is `floor(a * b / 100)` and `a` and
  `b` are signalled together from `0` to `20` over one second
- **THEN** the event is located where `a * b` first reaches `100`, by the
  square root of its degree-two equation, and landed by the far-side walk

#### Scenario: A level of degree three is refused when signalled

- **WHEN** a level reads `a * b * c` and a signal would set the third of
  the three moving while the other two are on their way
- **THEN** that signal is refused naming the level and the three names,
  and nothing changes

#### Scenario: A curved at is refused at construction

- **WHEN** a committing relation's `at` is `floor(sin(crank))`
- **THEN** simulation construction is refused naming the relation, `crank`
  and the primitive

#### Scenario: A refused run commits nothing

- **WHEN** a run's third event evaluates a law that raises
- **THEN** the bank, the clock, the signals on their way, the tree and the
  records stand exactly as they did before the run

#### Scenario: Two relations writing one state at one event refuse the run

- **WHEN** two committing relations of one tree write the same state and
  their landings in one run are the same value of the same name
- **THEN** the run is refused naming that state, both relations and the
  landing, and nothing changes

#### Scenario: A non-finite commit refuses the run

- **WHEN** a committing relation's law computes an infinity or a NaN for a
  state it writes, whether that state declares `dtype=int` or not
- **THEN** the run is refused naming the relation, the state and the value,
  and nothing changes

#### Scenario: A relation nothing can reach is refused

- **WHEN** a committing relation's sources are all states
- **THEN** simulation construction is refused naming the relation and
  saying its event level moves with no declared driver and no motor

#### Scenario: A strict surface reached exactly is left for the next motion

- **WHEN** a committing relation states `at` as a STRICT comparison against
  a representable threshold and a signal arrives exactly ON that threshold
  at the run's end
- **THEN** the run fires nothing, and the next run that carries the input
  past the threshold fires the event once at the first representable value
  beyond it, while the non-strict twin of the same relation fires in the
  first run, at the threshold itself, and fires nothing after it

#### Scenario: A measured descending non-strict endpoint commits exactly once

- **WHEN** a machine starts `press` at `6.442137473829186` and an integer
  `count` at zero, commits `count + 1` on the rising comparison
  `press <= 1.0571271006818843`, and a signal moves `press` exactly to that
  threshold
- **THEN** the run commits once at the exact threshold, the bank holds that
  exact input and a count of one, and a run of zero seconds or a signal
  continuing toward zero fires no duplicate

#### Scenario: A long run commits every event its time holds

- **WHEN** a motor turns a shaft sixty times a second, a relation commits
  at each turn, and the machine is run for a minute
- **THEN** the run commits 3600 events and is not refused

#### Scenario: A relation that fires again as soon as it has fired is refused

- **WHEN** a committing relation's law sets the surface its level crosses
  where it fired, so that the next representable value of its input fires
  it again, and a run reaches it
- **THEN** the run is refused with `TooManyEvents`, caught as
  `MachineError`, naming the relation and saying that the machine never
  settles, and nothing changes

#### Scenario: A signal of zero duration across too many surfaces is refused

- **WHEN** a signal of zero duration would carry an input across more than
  one thousand surfaces of one committing relation
- **THEN** the run is refused with `TooManyEvents`, naming the input and
  saying to give the signal a duration, and nothing changes

### Requirement: A bound halts the signals its level reads, never the clock

A joint coordinate's declared `range` SHALL be a STOP: a signal whose input
would carry the coordinate past a declared bound SHALL be halted where every
bound is still satisfied, and the run SHALL NOT be refused for it. A
`Driver`'s own declared `range` SHALL remain presentation metadata, never a
clamp and never a stop. Nothing SHALL halt the clock.

**The compile.** At simulation construction, for every joint coordinate of
the tree whose joint declares a `range` with a bound that is not `None`, and
that the machine can follow, the system SHALL compile:

1. a CHAIN — one expression graph over the bank's qualified ids giving that
   coordinate's value — composed by SUBSTITUTION from the relations that
   determine it, each determining relation's law graph with every source
   name replaced by that source's own chain, down to declared drivers and
   declared states, which stay free names. A wiring SHALL contribute its
   ratio and offset, a derived coordinate its linear formula, and a `law=`
   relation the graph its law is inspected into. An INTERMEDIATE PORT SHALL
   be traversed as any other link. The composition SHALL substitute and
   SHALL NOT simplify;
2. the BOUND — a number, `None`, or an expression graph over the
   coordinate's own qualified id and the qualified ids its `reads` resolve
   to, with jumps admitted — and a chain as above for each read.

**The constraint level.** For each bounded side the LEVEL SHALL be the
coordinate's value minus the evaluated upper bound, or the evaluated lower
bound minus the coordinate's value, so that OUTSIDE is positive. The
bound's OWN coordinate SHALL take the value it holds when the RUN STARTS,
evaluated once from its chain; every coordinate the bound READS SHALL take
its value along the path, through its own chain; and every name that does
not move on a piece SHALL be a standing number there.

**The classification.** How a level moves on a piece SHALL be decided
structurally, over the names that move on that piece, as the requirement "A
run solves its path event by event" decides it for an event level: a level
that reads no moving name SHALL NOT be examined; an AFFINE level's zero
SHALL be solved by division; a KINKED level SHALL be cut at its own
breakpoints; a level carrying JUMPS SHALL be partitioned at its own jump
surfaces and its skeleton solved on each piece; a level of DEGREE TWO SHALL
be solved by the square root that requirement states.

**The halt.** At the start of a run each constraint SHALL take the level it
stands at and the threshold `max(0, that level)`, so that a coordinate
standing OUTSIDE a bound may move inward and may return to where it stood
but SHALL NOT go further outside. Along the path the earliest point at
which any constraint's level would exceed its threshold SHALL be located
piece by piece, and landed on the NEAREST REPRESENTABLE VALUE ON THE
SATISFIED SIDE, in the one moving name the level reads and otherwise in the
clock, membership decided by EVALUATING the level there and never by
comparing a value to a bound — so that a bound met exactly at a
representable value lands ON it, both bounds being INCLUSIVE, and a level
that jumps across its zero lands on the last representable value before its
surface. There every input with a signal on its way that the level reads
SHALL HALT: it stands at the landing and its signal ends there, reporting
`blocked`. The clock SHALL go on, every other signal SHALL go on, and the
path SHALL continue, so a later bound may halt another signal in the same
run. A signal halted at zero travel SHALL end at once, moving nothing, and
SHALL NOT raise. Events SHALL be located on the halted path only. The
coordinate that stopped SHALL NOT be clamped or written: the machine banks
no joint coordinate, and its value SHALL follow from the pose.

**A ranged coordinate NOTHING binds SHALL be admitted as a CONSTANT**: where
the rest render shows that no relation, wiring or derived formula resolved
to a bounded coordinate and no author code bound it, the chain SHALL be the
value it holds at rest, the constraint SHALL halt nothing, and a `Bound`
that reads it SHALL take that same constant.

**What is refused at construction**, each by name, naming the joint, the
node and the side, and each saying what to state instead: a chain or a read
that passes through a law that is not an expression; a `Bound` whose reads
name a coordinate no chain reaches; and a cyclic chain. A bound on a
coordinate the model positions by its own code, or through a law curved in
an input, or on a part a `rate=` relation moves, directly or through the
relations after it, SHALL NOT be refused: it is judged as the requirement
"A range the engine cannot follow is judged where a run ends" states.

**What a run reports.** Each entry of a run's `stops` SHALL name the bounded
coordinate by its part's path of linked names and the joint's, joined by
dots, with no rule on the path's segments (`Column 9.earth_beads-3.travel`
for a joint on a repeated part under a node named `Column 9`), the side,
the bound EVALUATED at the
landing, the instant, and the signals it halted with where each was halted.
Several constraints met at ONE landing SHALL be several entries.

**Which authority judges what.** During a RUN the machine SHALL be the SOLE
AUTHORITY for the constraints it compiled: a coordinate it compiled a
constraint for SHALL NOT be judged by the enumeration at a pose that run
makes. At the END of every run the machine SHALL judge each compiled
constraint ITSELF, over the FINAL bank and THROUGH THE CHAIN, against the
same threshold. A constraint violated there — which a run can reach only
where a state an event COMMITTED moved the coordinate or its bound — SHALL
refuse the run, raising the joint range error naming the node, the joint,
the side, the bound as the chain evaluates it over that bank, and the value
the chain gives the coordinate there, before the tree is posed, committing
nothing. A pose that is NOT a run — construction, `state=` or `restore` —
SHALL be judged by the enumeration: a bound violated by such a pose is an
impossible pose and SHALL raise the joint range error.

**Cost.** A tree whose joints declare no range SHALL compile no constraint,
and its runs SHALL report no stop.

#### Scenario: A pawl halts a backwards signal at the last seated tooth

- **WHEN** a register whose crank drives a joint declaring
  `range=(lambda turn: 6 * floor(turn / 6), None)` stands at a settled state
  and is sent `sim.signal('crank', by=-3600)` and run
- **THEN** the signal is `blocked` with exactly the travel back to that
  tooth admitted, no event fires, the states stand, and one stop names
  that coordinate, `low` and the evaluated tooth

#### Scenario: A halted signal leaves the clock and the other signals going on

- **WHEN** a rack declaring `range=(None, 50)` and standing at `45` is
  driven from `steer`, an unrelated wheel is driven from `motor`, `steer` is
  signalled `by=10` and `motor` `by=90`, each over one second, and the
  machine is run for two seconds
- **THEN** `steer` is halted with `5` admitted where the rack reaches `50`,
  the wheel makes its whole travel, and `sim.time` reads `2.0`

#### Scenario: Events are located on the halted path only

- **WHEN** a signal whose full travel would cross three event surfaces is
  halted by a bound after the first
- **THEN** exactly one event is reported, at the landing the shorter
  unhalted signal reports it at, and the bank holds the state that event
  committed

#### Scenario: A halt at zero travel is admitted

- **WHEN** an interlocked knob is signalled while the coordinate its bound
  reads holds the interlock closed
- **THEN** the run returns, the knob's signal is `blocked` with `0`
  admitted, one stop names the knob's coordinate, the side and the
  evaluated bound, and no exception is raised

#### Scenario: A plug does not turn while a pin crosses the shear line

- **WHEN** `plug.turn` declares
  `range=(0, Bound(lambda turn, a, b: 90 * (abs(a) <= 0.05) * (abs(b) <= 0.05), reads=(p1.lift, p2.lift)))`,
  the key stands where the pins are lifted, and `turn` is signalled
  `by=30`
- **THEN** the signal is `blocked` with `0` admitted and one stop names
  `plug.turn`, `high`, the evaluated bound `0` and the `turn` signal; and
  once the key has been signalled to where both pins clear, the same signal
  on `turn` completes

#### Scenario: A numeric range lands on the bound

- **WHEN** a lift joint declaring `range=(0, 9)` is driven by a signal of
  twenty
- **THEN** the coordinate stands at exactly `9`, the pose accepts it, and
  the stop names `high` and `9`

#### Scenario: A level that jumps lands before its surface

- **WHEN** a bound gated by a comparison closes as the driver crosses a
  representable threshold
- **THEN** the driver lands on the last representable value at which the
  level is satisfied

#### Scenario: A coordinate standing outside its bound may move inward

- **WHEN** a machine is constructed standing outside a bound, and signalled
  back toward the bound, back to where it stood, and further outside
- **THEN** the first two signals complete, and the third is halted with
  `0` admitted

#### Scenario: The bound's own coordinate is read at the run's start

- **WHEN** the pawled register is sent one signal of `-3600` and run, and a
  second simulation from the same bank is sent ten signals of `-360`, each
  run in turn
- **THEN** both end at the same value, the last seated tooth

#### Scenario: A constraint reading a motor's part is judged, not compiled

- **WHEN** a ranged joint is driven from a part a `rate=` relation moves
- **THEN** the simulation is constructed, the range halts no signal, and a
  run that ends with the joint beyond it is refused naming the joint, the
  side, the bound and the value

#### Scenario: A cyclic chain is refused

- **WHEN** a root declares `range=(0, 9)` on `a.travel` and states
  `a.travel.drives(b.travel, ratio=2)` with
  `b.travel.drives(a.travel, ratio=0.5)`
- **THEN** simulation construction is refused naming both relations as
  written, the joint and the side

#### Scenario: A commit that carries a coordinate out of range refuses the run

- **WHEN** a run's committed state carries a compiled bounded coordinate
  outside its range
- **THEN** the machine's own end-of-run judgement raises the joint range
  error naming the node, the joint, the side, the bound and the value, the
  tree is never posed over that bank, and nothing changes

#### Scenario: A compiled coordinate is not judged twice

- **WHEN** a signal is halted so that a coordinate lands EXACTLY on an
  inclusive bound and the tree is posed at the end of that run
- **THEN** the enumeration does not judge that coordinate, the run is
  admitted, and the same tree posed by `restore` to a bank outside that
  bound is refused by the enumeration

#### Scenario: A machine with no ranged joint reports no stop

- **WHEN** a register fixture whose joints declare no range is run
- **THEN** every signal makes its whole travel and no run reports a stop

### Requirement: A range the engine cannot follow is judged where a run ends

A declared range on a coordinate the machine cannot follow along a path — a
coordinate the model positions by its own code in `simulate()`, one
positioned through a law curved in an input, or a part a `rate=` relation
moves, directly or through the relations after it — SHALL NOT be compiled
as a stop and SHALL halt no signal. It SHALL be judged over the pose the machine
takes where a run ends and at each `sim.every` instant inside it. A position
beyond it SHALL refuse the run, raising the joint range error naming the
node, the joint, the side, the bound and the value, and the run SHALL commit
nothing, leaving the bank, the clock, the signals on their way, the tree and
the records as they stood before it. Where the machine can follow a
coordinate, its range SHALL be a stop, under the requirement "A bound halts
the signals its level reads, never the clock".

#### Scenario: An arm's range behind a curved law is judged at the run's end

- **WHEN** an arm whose elbow is positioned through an inverse-kinematics
  law curved in its input is signalled to a target that leaves the elbow
  past its range, and run
- **THEN** the run is refused naming the elbow, the side, the bound and the
  value, and the machine stands as it stood before the run; and a target
  inside the range runs, reporting no stop

#### Scenario: A range on a part a motor moves is judged, not refused

- **WHEN** a shaft a `rate=` relation turns declares `range=(0, 90)`, the
  machine is switched on at `30` units a second and run for two seconds,
  then for two more
- **THEN** the simulation is constructed; the first run stands with the
  shaft at `60` and reports no stop; the second is refused naming the
  shaft, the side, the bound and the value, and the machine stands as it
  stood after the first

#### Scenario: A range on a coordinate the model positions is admitted

- **WHEN** a root's `simulate()` binds a ranged coordinate by hand
- **THEN** the simulation is constructed, and a run that leaves the
  coordinate beyond its range at a `sim.every` instant is refused

### Requirement: Only what moves along a run's path is examined

On each piece of a run's path the machine SHALL examine only the committing
relations and the bounds whose levels read a name that moves on that piece:
an input with a signal on its way, or the clock where a level reads a part a
`rate=` relation moves. Which names move on a piece SHALL be the run's own
statement and never inferred from sampling or from a tolerance.

Within a level that is examined, the part of its expression that reads no
moving name SHALL be computed once per piece and under that piece's own
branches, and read back at every point of that piece; only the remainder
SHALL be evaluated per point. The arithmetic SHALL be unchanged: the same
nodes, in the same order, through the same operators, on the same operand
values, so that a level's value at any point SHALL be the SAME FLOAT, bit
for bit, that evaluating its whole expression there gives. This SHALL
change no event, no landing, no halt, no refusal and no committed value.
The saving SHALL be structural and unconditional: no declaration, option,
tolerance or cache size SHALL be introduced, and nothing an author writes
SHALL select it.

The work a run does SHALL be countable by a probe the tests use and no
public module imports: relations examined, event searches, level
evaluations, bound evaluations, square-root solves and poses. By those
counts:

- a run in which one signal moves its input alone SHALL do the work of the
  path along that input: it SHALL examine only the relations and bounds
  whose levels read that input, and SHALL pose once at its end;
- a run with no signal on its way, on a machine where no level reads the
  clock, SHALL examine no relation and evaluate no level;
- a part a `rate=` relation moves that no event and no bound reads SHALL
  cost no search, no level evaluation and no solve, at any rate and over
  any span;
- the work the pieces of a path add SHALL be bounded by the number of
  pieces.

#### Scenario: A motor nothing reads costs nothing

- **WHEN** a shaft a `rate=` relation turns at `6` and at `6000` units a
  second, read by no event and no bound, is run once for ten seconds, once
  for a thousand, and sixty and six thousand times for short spans
- **THEN** no event search, no level evaluation and no solve is counted,
  and the shaft's value is the exact closed form of its rate and its time

#### Scenario: An unrelated relation is not examined

- **WHEN** a register fixture with a crank and an unrelated ring is sent a
  signal on its crank and run
- **THEN** no relation and no bound whose level reads only the ring is
  examined, and the run poses once

#### Scenario: What stands is computed once and changes nothing

- **WHEN** a level whose expression mostly reads names that stand on a
  piece is crossed on that piece
- **THEN** its landing, its commit and the bank are, bit for bit, those of
  evaluating its whole expression at every point

### Requirement: A machine with no events does no solving

A machine whose tree declares no `State` SHALL be simulated by the same
engine as every other. Its bank SHALL be its drivers and the clock, with
the memory of its `rate=` and `Play` relations; it SHALL compile no
committing relation and a constraint for each ranged joint it can follow;
and its identity SHALL be that of the requirement "A simulation publishes
its machine's identity", so `sim.identity` exists on it.

A run on such a machine with no signal on its way and no part a `rate=`
relation moves SHALL examine no relation and evaluate no level and no
bound, and SHALL pose the tree once at its end and once at every scheduled
instant inside it. A run with signals on their way SHALL examine only the
bounds whose levels read a moving input, and SHALL locate no event. A test
that registers `sim.every(period, ...)` over `n` periods SHALL therefore
pose the machine `n` times and do nothing else. The chain of every ranged
joint SHALL be composed once, at construction.

#### Scenario: A stateless machine poses at its instants and nothing else

- **WHEN** a machine whose tree declares drivers and no `State`, and no
  `rate=` relation, registers `sim.every(0.1, check)` and is run for two
  seconds with nothing sent
- **THEN** the tree is posed twenty times, once at each instant, and no
  relation, level or bound is evaluated

#### Scenario: A stateless machine has an identity

- **WHEN** `sim.identity` is read on a `Sim` over a machine whose tree
  declares no `State`
- **THEN** it returns that machine's identity, the same string its document
  carries

### Requirement: Every machine banks its clock

The clock SHALL be held in the bank under the bare qualified id `time`, in
seconds, a float advanced by addition from `0.0`. It SHALL be settable at
construction by `Sim(model, state={'time': ...})` as session setup, SHALL
appear in `sim.state` beside the drivers and the states, SHALL be carried by
`sim.snapshot()` and put back by `sim.restore()`, and SHALL be returned to
`0.0` by `sim.reset()`. A declaration whose qualified id would be `time`
SHALL be refused, naming the id and saying it is the machine's clock.

The clock SHALL never run backwards: `sim.run` of negative or non-finite
seconds SHALL be refused, by name, naming the instant the machine stands
at, and changing nothing. It SHALL be a refusal and not a stop.

A run's end SHALL be computed by the same addition as a signal's end
instant, so that a signal of `duration=d` followed by `sim.run(d)` arrives
exactly. A sum of shorter runs MAY stand short of a signal's end instant by
a rounding; the next run SHALL carry the signal the rest of the way.

The pose SHALL bind no node's time: the clock SHALL enter a pose only
through the position of a part a `rate=` relation moves.

#### Scenario: The clock is in the bank and the session carries it

- **WHEN** a machine is run for three seconds, a snapshot is taken, the
  machine is run again, and the snapshot is restored
- **THEN** `sim.state['time']` and `sim.time` read `3.0`, then the later
  instant, then `3.0` again, and `sim.reset()` returns the clock to `0.0`

#### Scenario: A signal followed by a run of its duration arrives exactly

- **WHEN** a signal of `duration=0.1` is sent and the machine is run with
  `sim.run(0.1)`
- **THEN** the signal reports `completed` and its input stands exactly at
  its target

#### Scenario: Time backwards is refused

- **WHEN** `sim.run(-1)` or `sim.run(float('nan'))` is called
- **THEN** each is refused naming the instant the machine stands at, and the
  bank and the pose stand

#### Scenario: A driver named for the clock is refused

- **WHEN** a root declares a driver whose qualified id would be `time`
- **THEN** it is refused naming the id and saying `time` is the machine's
  clock

### Requirement: `Play` holds its follower between the instants its source changes

`source.drives(follower, law=Play(low, high))` SHALL keep
`source - follower` within `[low, high]`: while its source moves one way,
the follower SHALL stand at `max(source - high, min(held, source - low))`,
`held` being where the follower stood when its source last changed course.
It SHALL collect the follower at either flank, keep it where it stands
throughout the clearance, and release it at once when the source reverses
away from that flank, with no tolerance. A chain of plays SHALL be exact,
each output moving one way while its source does.

`held` SHALL be captured at every instant a signal moving the source starts,
is replaced, ends or is halted, and when an event writes a state the source
reads. It is memory the engine keeps: the developer SHALL declare no state,
no event and no time for it; it SHALL NOT be listed in `sim.state`; it SHALL
be carried by `sim.snapshot()`; and the follower's position SHALL be read
from the part.

#### Scenario: Forward pickup and immediate reversal

- **WHEN** `Play(low=-329, high=3)` starts at source and follower zero, the
  source is signalled through `3` to `1590`, and then to `1580`
- **THEN** the follower reaches `1587` and stays exactly `1587` during the
  reversal

#### Scenario: The opposite flank picks up after clearance

- **WHEN** the same source is signalled further backward across the
  332-degree clearance
- **THEN** the follower stays where it stands until
  `source - follower == -329` and then follows the source backward at that
  offset

#### Scenario: Split signals equal one

- **WHEN** one monotonic travel is sent as one signal, or as consecutive
  signals with the same path, and run
- **THEN** every play coordinate ends at the same value, and a snapshot
  restored and replayed gives the same bank

### Requirement: A motor is a relation with `rate=`

`drives(..., rate=...)` SHALL move its driven part at a rate. A NUMBER SHALL
read exactly one source: the part SHALL advance that many of its units a
second for each unit of the source, so an input of range 0 to 1 switches
it. With SEVERAL sources `rate` SHALL be a law factory, called exactly once
at realization with the realized owners as a `law=` factory is, returning a
callable over the sources' values that gives the part's rate in its units
a second; that callable SHALL be an expression over its sources, inspected
as every law the machine compiles is. With `law=` or `ratio=` on the same
relation the part SHALL stand at the position that law gives plus what the
rate has carried. A rate law MAY read the driven part itself among its
sources, and SHALL read it only to SWITCH — inside a comparison, a `floor`,
a `ceil` or a `sign`; a position law SHALL NOT read it. A rate law SHALL
read declared inputs, declared states and its own part, and nothing else.
A committing relation MAY name such a part among its sources, and SHALL then
read where the part stands at the event.

Between two captures the part SHALL stand at
`position + carried + (time - since) * (rate_then + rate_now) / 2`, which is
exact while the rate is straight in what glides; while the rate is zero the
part SHALL hold and resume from where it stood. The engine SHALL capture
what the rate has carried, the instant and the rate at that instant, and one
branch per jump of the rate law, when a signal on a source starts, is
replaced, ends or is halted, when an event writes a state the rate reads,
and when a jump of the rate law changes branch. A capture SHALL break the
run's path and SHALL NOT be an event nor be reported. That memory SHALL NOT
be listed in `sim.state`, SHALL be carried by `sim.snapshot()`, and the
part's position SHALL be read from the part. Restoring a snapshot taken while a
rate glided SHALL end the glide there, as it ends the signal that made it:
the part SHALL stand where it stood in the snapshot and SHALL go on at the
rate its inputs give there.

A part a `rate=` relation moves that no event and no bound reads SHALL cost
a run nothing but its pose.

Refused at simulation construction, with `MachineError`, by name: a rate law
curved in a source where an event reads the part; a rate law that reads
its own part outside a switch; a
rate law that reads a part another relation moves; a rate law that takes a
remainder; and a switch of a rate law written inside another switch. Refused when the signal that would cause it is sent, by
name, naming the rate relation and its sources, and changing nothing: a rate
that multiplies two sources gliding together; a rate curved in a gliding
source; and a part whose rate glides multiplied, in a level, by a gliding
input. A run in which a rate law reading its own driven part would switch
the rate at ever closer instants — the part driven against a stop that
retreats more slowly than it advances — SHALL be refused by name, naming the
rate relation and the level, and changing nothing: the refusal SHALL be
`TooManyEvents`, made when one switch of a rate law changes branch more
than one thousand times in a row with no time passing between the changes,
each at the next representable instant after the one before. A rate law
that switches more than one thousand times over a run whose time holds
those switches SHALL NOT be refused for their number.

#### Scenario: A rate of several sources

- **WHEN** a machine states `(key & throttle).drives(crank.turn,
  rate=speed)` with `speed` returning `360 * key * throttle`, is sent
  `sim.signal('key', to=1, duration=0)` and
  `sim.signal('throttle', to=0.5, duration=0)`, and is run for two seconds
- **THEN** the crank stands at `360`

#### Scenario: A gliding rate is exact

- **WHEN** the same machine, with `key` on and `throttle` at `0`, is sent
  `sim.signal('throttle', to=1, duration=2)` and run for two seconds
- **THEN** the crank stands at exactly `360`, the closed form of the rate
  over the two seconds

#### Scenario: A position and a rate on one relation

- **WHEN** a machine states `(angle & running).drives(crank.turn,
  law=set_angle, rate=motor)`, the law giving the angle and the rate
  `10 * running`, `angle` stands at `30`, and `running` is switched on and
  the machine run for three seconds
- **THEN** the crank stands at `60`

#### Scenario: An event reads a motor's part

- **WHEN** `enabled.drives(shaft.turn, rate=90)` turns a shaft and a
  committing relation counts `floor(turn / 360)` of it, and the machine is
  switched on and run for nine seconds
- **THEN** two commits are reported, landed in the clock at the instants
  the shaft reaches `360` and `720`

#### Scenario: Two gliding sources multiplied in a rate are refused

- **WHEN** `key` is on its way and `throttle` is signalled with a duration
  under the rate `360 * key * throttle`
- **THEN** the second signal is refused naming the rate relation and both
  sources, and nothing changes

#### Scenario: A part against a slower stop is refused by name

- **WHEN** a shaft whose rate law stops it at `wind + 10` runs against
  `wind` signalled forward more slowly than the shaft advances
- **THEN** the run is refused naming the rate relation and the level, and
  nothing changes

### Requirement: `set_state` says where the inputs stand when the machine starts

In a test, `node.set_state(...)` naming declared inputs SHALL say where
those inputs stand when the machine starts: nothing SHALL move, no signal
SHALL be sent and no time SHALL pass; the values SHALL take the place of
the declared defaults for that test, and the memory the engine keeps SHALL
stand at its defaults. `time=t` in the same call SHALL run the machine from
that start to `t` elapsed seconds, with the signals that are on by default
and nothing sent, every event on the way committed, as `@testing_instant(t)`
does from rest. `set_state(time=t)` alone SHALL be `set_keyframe(t)`, and
`clear_keyframe()` SHALL return the tree to rest. `set_state` SHALL refuse
a declared state by name.

#### Scenario: A start is not a motion

- **WHEN** a test calls `node.set_state(crank=30)` on a machine whose
  committing relation counts the crank's turns
- **THEN** the crank stands at `30`, the clock at `0.0`, and nothing is
  committed

#### Scenario: A start and an instant together

- **WHEN** a machine states `on = Driver(default=1)` and
  `on.drives(hand.turn, rate=6)` beside a `crank` input, and a test calls
  `node.set_state(time=10.0, crank=30)`
- **THEN** the crank stands at `30` and the hand at `60`

#### Scenario: An instant alone is a keyframe

- **WHEN** `node.set_state(time=2.5)` and `node.set_keyframe(2.5)` are
  called on two fresh instances of one model
- **THEN** both are posed alike, and `clear_keyframe()` returns either to
  rest

### Requirement: A removed word of the simulation is refused with what to write

Each of the following SHALL raise `TypeError` where it is written, the
message naming what was written and what to write instead:

- `sim.tick` and `sim.dt`: `sim.time`;
- `sim.move(name, by=..., to=..., duration=...)`:
  `sim.signal(name, ...)` then `sim.run(seconds)`, and
  `sim.move('time', by=s)`: `sim.run(s)`;
- `sim.trigger(name)` and `sim.at(t).trigger(name)`: `sim.signal(name)`
  and `sim.at(t).signal(name)`;
- `sim.rate(name, r)`: `rate=` on the relation that moves the part, in the
  model, and a signal on its source;
- `sim.commands`: the `signals` of what `sim.run` returns;
- `sim.program`: `sim.identity`;
- `sim.crossings`: `sim.commits`;
- `sim.trajectory`: `sim.every(period, fn)` reading `sim.state`;
- `to=`, `by=` or `duration=` on a signal naming an instruction, through
  `sim.signal` or `sim.at(t).signal`: `sim.signal(name)`, the instruction
  stating its targets and its duration;
- `RampProgram`, `RunConflict`, `UnsupportedLaw`, `TooManyCrossings` and
  `Crossing` read from `machinome.simulation`: `Instruction` and
  `sim.signal`; the signal's `status`; `MachineError`; `MachineError`,
  which the cap on events raises; and the `commits` of what `sim.run`
  returns;
- `ClockedError` and `ClockedSnapshot` read from `machinome.simulation`:
  `MachineError` and `MachineSnapshot`;
- `Follow(lower, upper)`: a `State` written by committing relations and a
  `drives` whose law reads it;
- `ConvexProfile(...)` and `profile_overlap(...)`: a rule of the machine's
  position, or a `Bound`.

An import of `machinome.simulation.clocked` SHALL be refused, the message
naming `from machinome.simulation import MachineError, MachineSnapshot`.
`MachineError` and `MachineSnapshot` SHALL be imported from
`machinome.simulation`, beside `Sim`. `Run`, `Commit`, `Stop` and
`TooManyEvents` SHALL be what `sim.run` returns and raises and SHALL NOT be
imported from `machinome.simulation`; `TooManyEvents` SHALL be a
`MachineError`.

Each of the following SHALL raise `MachineError` at simulation
construction, by name, naming the relations as written and saying to state
what the machine remembers as a `State` written by `commits`: a position law
that reads the coordinate it drives; and relations whose dependencies form a
cycle.

#### Scenario: The removed members say what to write

- **WHEN** a test calls `sim.move('crank', by=10)`, `sim.trigger('Home')`,
  `sim.rate('crank', 90)` or reads `sim.tick`, `sim.commands`,
  `sim.program`, `sim.crossings` or `sim.trajectory`
- **THEN** each raises `TypeError` naming what was written and what to
  write, and the simulation is unchanged

#### Scenario: A named signal carries no words of its own

- **WHEN** a test calls `sim.signal('Home', duration=2)` or
  `sim.signal('Home', to=0)`
- **THEN** each raises `TypeError` saying the instruction states its
  targets and its duration, and nothing is sent

#### Scenario: The renamed names are imported from one place

- **WHEN** a test writes `from machinome.simulation import MachineError,
  MachineSnapshot`, and another writes
  `from machinome.simulation import ClockedError`
- **THEN** the first imports both names, and the second raises `TypeError`
  naming `MachineError`

#### Scenario: A law reading its own driven coordinate is refused

- **WHEN** a root states `(rack & wheel.turn).drives(wheel.turn,
  law=missing_tooth)`
- **THEN** simulation construction raises `MachineError` naming the
  relation and saying to state the history as a `State` written by
  `commits`

#### Scenario: A cycle of relations is refused

- **WHEN** a root states `(a & b.turn).drives(c.turn, law=...)` and
  `(a & c.turn).drives(b.turn, law=...)`
- **THEN** simulation construction raises `MachineError` naming both
  relations

## MODIFIED Requirements

### Requirement: Existing-joint attachments retain dial operating history

An existing-joint attachment SHALL retain the original qualified joint id, rest/default binding and scalar coordinate count. The handle SHALL create no bank entry, identity wiring or additional compiled state. Explicit controls SHALL use the original joint node, axis, anchor and placement span. Equivalent ordinary-joint and frame-attached fixtures SHALL agree on admitted travel, stops, readouts, composed pose and replay under existing tolerances. Old fresh-freedom and rigid mate fixtures and non-mate documents SHALL retain their existing behavior, and the attachment SHALL add nothing to their documents.

#### Scenario: Seventeen dials remain seventeen original endpoints

- **WHEN** a Curta-shaped register fixture attaches eleven result dials and six counter dials through their existing site turn joints
- **THEN** all seventeen original child.turn ids remain the dials' only coordinates, each published once, guarded defaults are preserved, and register readings consume those same coordinates

#### Scenario: Explicit controls select the original joint

- **WHEN** Turn/Button select a reused revolute mate or Slide/Button select a reused prismatic mate
- **THEN** the control publishes the original joint id and placement span, and the existing ancestry, domain, input-reachability and bank-determination refusals remain effective

#### Scenario: Publication has no alias state

- **WHEN** an existing-joint attached fixture is exported
- **THEN** only its original qualified joint binding and ordinary frame-placement operations are published with no alias binding or new field

#### Scenario: Existing modes are unchanged

- **WHEN** old non-mate, fresh-freedom mate and rigid-mate fixtures are run and exported without the new form
- **THEN** existing binding/refusal behavior, bank and documents are those of the same fixtures without the attachment form

### Requirement: Driver declarations separate from simulation state

The system SHALL let an assembly declare its drivers as stateless
class attributes: `Driver(default, range=None, unit=None, dtype=None,
scale=None)`, where `dtype=int` marks a discrete device whose state is
integer-typed and `scale` declares design units per native unit. A
declared `range` SHALL be expressed in design units — the units a
maker thinks and instruction targets are stated in — regardless of
`scale`; it is presentation metadata and never a clamp. A node class's
declared drivers SHALL be discoverable by name off the class without
instantiating it. Mutable driver state SHALL live only in a simulation's
bank, never on the declaration and never shared between node instances or
between simulations.

#### Scenario: Declarations carry no state

- **WHEN** two simulations run over nodes of the same class, signalling
  the same declared driver differently
- **THEN** each simulation observes only its own values and the class
  declaration is unchanged

#### Scenario: Declared drivers are discoverable

- **WHEN** a consumer inspects an assembly class declaring
  `x = Driver(default=100, range=(0, 200), unit='mm')`
- **THEN** it can enumerate the driver with its default, range, unit,
  dtype, and scale without constructing the assembly

#### Scenario: A scaled driver's range reads in design units

- **WHEN** an axis declares
  `motor = Driver(default=0, range=(0, 100), unit='ustep', dtype=int, scale=0.0125)`
- **THEN** the range means 0 to 100 design units of travel — 0 to 8000
  native microsteps — and a presenter converts through `scale` to
  relate it to native state, while nothing anywhere clamps state to it

### Requirement: Instructions carry design-unit targets

The system SHALL let an assembly declare named instructions:
`Instruction(targets, duration)` with targets keyed by driver name and
expressed in design units, or `Instruction(by=..., duration)` with
RELATIVE travel keyed the same way and expressed in the same units. An
instruction SHALL state exactly one of `targets` and `by`; both, or
neither, SHALL be refused at declaration naming the rule, and the one
given SHALL read back off the declaration with the other reading `None`.
An instruction duration SHALL be a finite real number of seconds greater
than or equal to zero. Instructions declared on any node in the tree SHALL
be discoverable and signalled through the simulation by qualified name —
the declaring node's instance path joined with the instruction name, with
root-declared instructions keeping their bare names — and each
instruction's local target names SHALL resolve to the declaring node's
qualified driver ids.

An instruction SHALL be a NAMED SIGNAL. `sim.signal(name)` SHALL send one
signal per driver the instruction names, together, each over the
instruction's `duration` in MACHINE SECONDS: a `targets=` entry as a signal
`to=` that target and a `by=` entry as a signal `by=` that travel, each
converted to native driver state through that driver's declared scale
(rounding to the nearest native unit for an integer-typed driver; a driver
with no scale takes the value verbatim), under the requirement "A signal
names one declared input and reports its outcome in the run". Each of
those signals SHALL replace whatever signal its input had on its way, and
SHALL report for itself in the run's `signals`. A signal naming an
instruction SHALL take no `to=`, `by=` or `duration=`: the instruction
states them. An instruction naming a STATE SHALL be refused where the
machine is compiled, at simulation construction, naming the instruction
and the state. Signalling an unknown name SHALL fail listing the declared
inputs and the known qualified instruction names, leaving the bank and the
tree exactly as they stood. Instruction semantics are held to
target-plus-duration and travel-plus-duration straight signals; sequencing
and richer sequences are explicitly out of scope. The serialized document's
instructions table SHALL OMIT a relative instruction until a later change
publishes it under a new schema version, because the shipped viewer reads
`targets` off every entry; a root whose instructions are all relative SHALL
publish an empty table, and the rest of the document SHALL be unchanged.

#### Scenario: Millimetre target reaches a microstep driver

- **WHEN** an instruction targets `x=0` (mm) for a driver declared
  with `scale` millimetres-per-microstep and dtype `int`, and is signalled
  and run for its duration
- **THEN** the signal's native target is 0 microsteps and the driver
  stands exactly there at the signal's end

#### Scenario: A child's instruction homes only that child

- **WHEN** both axis instances declare `'Home': Instruction({'motor':
  0.0}, duration=2.0)` and the scenario signals `x_axis.Home`
- **THEN** only `x_axis.motor` moves to its native target while
  `y_axis.motor` holds its state

#### Scenario: The declared duration is machine time

- **WHEN** an instruction with `duration=2.0` is signalled and the machine
  is run for one second, then for one more
- **THEN** after the first second its input stands halfway and its signal
  reports `active`, and after the second it stands at its target and
  reports `completed`

#### Scenario: A zero-duration instruction settles in the next run

- **WHEN** an instruction with duration zero over inputs no part's position
  reads is signalled and the machine is run with `sim.run(0)`
- **THEN** its targets are visible in `sim.state` and the clock has not
  moved

#### Scenario: An invalid instruction duration is refused

- **WHEN** an instruction is declared with a negative, infinite, NaN,
  boolean, or non-numeric duration
- **THEN** construction raises `ValueError` naming the duration

#### Scenario: A relative instruction moves from where the driver stands

- **WHEN** a root declares
  `'Advance': Instruction(by={'motor': 10.0}, duration=1.0)` over a scaled
  integer driver and the scenario signals it, runs one second, signals it
  again and runs one more
- **THEN** after two seconds the driver stands at its start plus twice the
  travel converted through its scale, and `Instruction.by` reads
  `{'motor': 10.0}` while `Instruction.targets` reads `None`

#### Scenario: An instruction names exactly one of targets and by

- **WHEN** an instruction is declared with both `targets` and `by`, or with
  neither
- **THEN** declaration raises naming the rule

#### Scenario: An instruction is the signal it names

- **WHEN** a root declaring `'Stroke': Instruction(by={'crank': 360.0},
  duration=2.0)` over a register whose stroke commits at every completed
  revolution signals `Stroke` from rest and runs two seconds, and a second
  simulation from the same bank is sent
  `sim.signal('crank', by=360.0, duration=2.0)` and runs two seconds
- **THEN** both runs report the same events in the same order, the same
  admitted travel and the same two instants, and the banks after them are
  equal entry for entry

#### Scenario: An instruction lands an absolute target

- **WHEN** a root declares `'Set four': Instruction({'operand': 4},
  duration=0.5)` over an integer driver and signals it, then runs half a
  second
- **THEN** the signal is the one `sim.signal('operand', to=4,
  duration=0.5)` sends, and the driver stands at its converted native
  target

#### Scenario: An instruction naming two drivers sends two signals together

- **WHEN** a root declares `Instruction(by={'crank': 360.0, 'ring': 90.0},
  duration=1.0)`, signals it and runs one second
- **THEN** both inputs move together over the second, and the run's
  `signals` holds one entry for `crank` and one for `ring`

#### Scenario: A named signal replaces what is on its way

- **WHEN** a signal on `crank` is on its way and an instruction naming
  `crank` and a second input is signalled at an instant inside a run
- **THEN** the earlier signal on `crank` reports `cancelled`, and both
  signals of the instruction start at that instant

#### Scenario: A relative instruction is not yet published

- **WHEN** a root declares `'Advance': Instruction(by={'crank': 10.0}, duration=0.5)`
  beside `'Park': Instruction({'crank': 40.0}, duration=0.5)` and is
  serialized
- **THEN** the instructions table carries `Park` with its targets and no
  entry for `Advance`, and the document is otherwise the one the root
  publishes without `Advance`

#### Scenario: An unknown instruction is refused by name

- **WHEN** a simulation signals a name nothing declares
- **THEN** it fails listing the declared inputs and the declared qualified
  instruction names, and the bank and the tree stand exactly as they did

### Requirement: Scenario testing

The system SHALL provide a scenario test base extending the existing
CAD `TestCase`: a scenario method builds the node once (assembling and
generating STLs where mesh assertions need them), obtains a fresh
simulation per scenario with no step, sends signals and schedules actions
and assertions against it, and runs a bounded span of machine time.
Scenario tests SHALL pass under the plain pytest suite and under the
`machinome test` runner without modification to either runner. A `dt`
declared on a `ScenarioTest`, or given to its `simulation()`, SHALL raise
`TypeError` saying to drop it.

#### Scenario: A homing scenario asserts along the way

- **WHEN** a scenario sends `sim.signal('Home')` at `0.0`, registers an
  interference assertion with `sim.every(0.1, ...)`, checks the terminal
  state with `sim.at(3.0).run(...)`, and runs three seconds
- **THEN** the assertions execute at their scheduled instants and the
  test passes exactly when every one holds

#### Scenario: A step on a scenario is refused

- **WHEN** a `ScenarioTest` declares `dt = 0.02`
- **THEN** its simulation raises `TypeError` saying to drop `dt`

### Requirement: Qualified tree-wide driver enumeration

The system SHALL provide one enumeration authority that walks a
constructed assembly's linked tree and returns its declared drivers
keyed by qualified id (dotted instance path plus local name;
root-declared drivers keep bare names). This enumeration SHALL be the
single source feeding the simulation state bank, instruction-target
resolution, build-path default binding, and the serialized document's
driver table, so the id in the document and the key in the bank are
the same string by construction. Enumeration SHALL fail loudly on a
driver reachable only through an illegal id segment, per the
qualified-identity requirement.

The same walk SHALL return every declared `State` keyed by the same rule,
from the same pass rather than an additional one, and that table SHALL be the
single source feeding the machine's bank, the refusal of a state as a
`set_state`, signal, instruction or control target, and the publication
refusal. A qualified id SHALL name at most one declaration: an id two
declarations of one tree would both claim SHALL be refused naming both,
whether the two are two drivers, two states, or one of each.

Inputs and instructions SHALL share one set of names, because
`sim.signal(name)` reads either. A class that declares a `Driver` and an
instruction under one name SHALL be refused when the class is created,
naming both.

#### Scenario: Drivers on descendants are enumerated qualified

- **WHEN** a driverless root holds `x_axis` and `y_axis` instances of
  one class declaring `motor = Driver(default=8000)`
- **THEN** enumeration yields exactly `x_axis.motor` and
  `y_axis.motor`, each carrying the declaration's default, range,
  unit, dtype, and scale

#### Scenario: A driver and a state claiming one id are refused

- **WHEN** one class declares a `Driver` and a `State` that qualify to the
  same id
- **THEN** the enumeration refuses naming the id and both declarations

#### Scenario: An input and an instruction of one name are refused

- **WHEN** one class declares `home = Driver(default=0)` and
  `instructions = {'home': Instruction({'home': 0.0}, duration=1.0)}`
- **THEN** the class is refused when it is created, naming the driver and
  the instruction

### Requirement: A driver states a relation to a coordinate

The system SHALL give every `Driver` declaration the verb that states a
relation between two coordinates, so a root class body may write
`art3.drives(shoulder.art2.art3.elbow)` and a driver reach a joint or a
port at any depth without every class between them declaring and
forwarding one. The driver's value SHALL be what reaches the relation:
the bound number under `set_state`, the test runner and a simulation, and
the driver's symbolic token when nothing is bound, so the relation
publishes an expression in that driver's qualified id.

`drives` SHALL also accept `rate=`, from one driver or from a group of
sources, under the requirement "A motor is a relation with `rate=`".

A driver SHALL be a SOURCE only. A `Driver` named as the DRIVEN end of
a relation SHALL be refused at class definition, naming the driver and
saying that its value belongs to the bound snapshot and is set with
`set_state`, which is the rule an assignment to a driver already
states.

A driver's declared range SHALL remain presentation metadata and never
a clamp; a relation SHALL NOT read it and SHALL NOT check against it.
A range declared by a joint the relation drives SHALL apply to the
value that reaches that joint, exactly as it does for a hand binding.

Reaching a driver sideways — reading one off a child declaration in a
class body — SHALL be refused, because a driver is addressed by the
qualified id its position in the tree gives it and a second address for
one value is what that qualification exists to prevent.

#### Scenario: A driver reaches a deep joint

- **WHEN** a root declares `art3 = Driver(...)`, three levels of
  children below it, and states
  `art3.drives(shoulder.art2.art3.elbow)`
- **THEN** the elbow coordinate holds the driver's value on every run,
  the forearm is placed by it, and no intermediate class declares a
  port for it

#### Scenario: A driver drives through a ratio

- **WHEN** a root states `art1.drives(base.pinion.turn, ratio=5.0)` and
  binds `art1` to `12` with `set_state`
- **THEN** the pinion's coordinate reads `60`

#### Scenario: A driver's symbolic read rides through a relation

- **WHEN** the same tree is serialized with nothing bound
- **THEN** the pinion's operation carries an expression in the driver's
  qualified id, and `set_state` makes it numeric

#### Scenario: A driver drives a part at a rate

- **WHEN** a root states `on.drives(wheel.turn, rate=6)` with
  `on = Driver(default=1)` and a simulation over it runs for two seconds
- **THEN** the wheel stands at `12`

#### Scenario: A driver cannot be driven

- **WHEN** a class body states `some_port.drives(art3)` where `art3` is
  a `Driver` declaration
- **THEN** class definition raises naming the driver and pointing at
  `set_state`

#### Scenario: A driver read off a declaration is refused

- **WHEN** a class body reads a `Driver` off a child declaration
- **THEN** class definition raises, naming the declaration and the
  driver, and the driver's qualified id remains its one address

### Requirement: Recording is explicit and bounded

The simulation SHALL keep no record across runs unless asked:
`Sim(..., record=None)` keeps nothing and `sim.commits` and `sim.stops`
read empty; `record=N`, a positive integer, SHALL keep a ring of the most
recent `N` commits, readable through `sim.commits` oldest first, each the
entry a run's `commits` reports — the relations as written, the targets
with their new values, the instant and where every input with a signal on
its way stood — and a SECOND ring of the most recent `N` stops, readable
through `sim.stops` oldest first, each the entry a run's `stops` reports —
the coordinate that stopped, its side, the bound's evaluated value, the
instant and the signals it halted. Any other value SHALL be refused naming
the option. Entries SHALL be appended in the order the run commits them,
and only when the run commits: a refused run SHALL add none. Restore and
reset SHALL clear both rings. Unbounded recording SHALL NOT be offered. A
run's own result SHALL be complete without recording.

#### Scenario: Nothing is recorded by default

- **WHEN** a machine with a counting relation runs ten thousand times with
  no `record` option
- **THEN** `sim.commits` and `sim.stops` are empty and the simulation's
  memory does not grow with the number of runs

#### Scenario: The stop ring names the coordinate, the bound and the signals

- **WHEN** `Sim(node, record=8)` signals an input that carries a ranged
  coordinate into its bound
- **THEN** `sim.stops` holds one entry naming the coordinate, the side, the
  bound's value, the instant and the signal it halted, and a run refused
  for another reason adds none

#### Scenario: The commit ring keeps the most recent commits

- **WHEN** `Sim(node, record=4)` runs a counting relation through six
  commits
- **THEN** `sim.commits` holds exactly four entries, the last four, oldest
  first, each naming the relation as written, its targets and the instant

#### Scenario: An invalid recording option is refused

- **WHEN** `record=0`, `record=-1`, `record=True` or `record='all'` is
  given
- **THEN** construction is refused naming `record`

### Requirement: A range bound may read other coordinates

A `Bound(expression, reads=(...))` stated as either bound of a joint
coordinate's range SHALL be compiled once, at simulation construction,
exactly as a one-argument bound is: its reads resolved against the joint's
declarer to qualified ids, the expression applied to a symbolic token for
the joint's own coordinate and one per read in declared order, and the
graph walked for raw text and for calls outside the symbolic vocabulary. A
read SHALL be a declared driver, a declared state or a joint coordinate,
each of which the machine follows through its chain; a read resolving to a
plain port or a derived coordinate SHALL be refused at construction by joint
and node identity, saying that a bound reads the state and naming the joint
the port follows. A read the expression never uses SHALL be refused at
construction by joint and node identity. Jumps SHALL be admitted, under the
requirement "A bound halts the signals its level reads, never the clock".

The bound's level SHALL read the bounded coordinate at the value it held
when the run started and every read along the run's path, so that what the
bound reads, moving, can halt a signal while the bounded coordinate stands,
and a signal relieving the constraint runs on.

The machine SHALL carry, for each such bound, the ids it reads and their
chains; the machine's described listing and therefore its identity SHALL
change with the reads, so a snapshot cannot restore into a machine whose
constraints moved.

A stop located by such a bound SHALL be reported like any other: the
bounded coordinate, the side, the bound evaluated at the landing, the
instant and the signals it halted, with where each was halted.

#### Scenario: A read is resolved to its qualified id

- **WHEN** a root's `Plug` body declares `p1 = Pin()` and
  `turn = Revolute(..., range=(0, Bound(..., reads=(p1.lift,))))` and the
  plug is held as `plug`
- **THEN** the compiled bound's graph reads `plug.p1.lift`, and the
  machine's described listing names it in the bound's line

#### Scenario: A read of a plain port is refused at construction

- **WHEN** a `Bound`'s `reads` names a port an author's `simulate()`
  binds rather than a joint coordinate
- **THEN** construction is refused by joint and node identity, naming the
  port and saying a bound reads the state

#### Scenario: A read the expression never uses is refused at construction

- **WHEN** a `Bound` declares `reads=(p1.lift, p2.lift)` and its
  expression reads only the first, or returns a plain number
- **THEN** construction is refused by joint and node identity, naming
  the read the expression never uses, because a bound reads every
  coordinate it names

#### Scenario: A bound over other coordinates changes the identity

- **WHEN** two roots differ only in the window a bound reads its pins
  against
- **THEN** their identities differ and a snapshot of one is refused by the
  other

#### Scenario: A read of a driver moves with its signal

- **WHEN** a `Bound` on a class-declared joint reads a driver of the same
  class and that driver is signalled
- **THEN** the compiled bound's graph reads that driver's qualified id and
  the level is evaluated along the run's path as the signal carries the
  driver

#### Scenario: Withdrawing the key from a turned plug halts the key

- **WHEN** the plug stands turned and the key is signalled to withdraw
  past where a pin's lift leaves its window
- **THEN** the key's signal is `blocked` where the bound would close, the
  plug stands where it stood, and the stop names `plug.turn`, `high`, the
  evaluated bound and the key's signal

### Requirement: A control says which part a person presses or turns

The system SHALL let an assembly declare a `controls` mapping beside
`instructions`, of display name to CONTROL, stating how a person sends a
signal by touching a part of the machine, on every machine:

- `Button(part, instruction, *, coordinate=None)` — a press on `part`
  sends the named instruction's signals;
- `Turn(part, input, *, coordinate=None)` — a drag about the selected
  rotational coordinate is a sequence of signals on `input`; and
- `Slide(part, input, *, coordinate=None)` — a drag along the selected
  translational coordinate is a sequence of signals on `input`.

A control SHALL move nothing itself. It names a signal the machine already
accepts, and every rule about replacement, admission, stops and outcomes
SHALL be the one `sim.signal` states. A control SHALL carry no state and
SHALL NOT repeat an instruction's definition.

`part` SHALL be a NODE, named in the class body the way a relation's
path ends are named — a declared child, or a path of declared children
and child declarations through one (`units.input.dial`). A `Turn` or `Slide` control's
`input` SHALL be a `Driver` declared on the class that declares the
control; a driver of a child is named by declaring the control on the
child, exactly as an instruction over a child's driver is.

Controls declared on any node in the tree SHALL be discoverable by
QUALIFIED name — the declaring node's instance path joined with the
declared name, a root-declared control keeping its bare name — and a
`Button`'s instruction reference SHALL qualify through that same path,
so it equals a key of the tree's instruction table by construction.

Without explicit selection, a control's COORDINATE SHALL be the one owned
by the nearest ancestor-or-self of the part that declares a joint whose
coordinate the machine determines from its bank. The joint's declaring node
SHALL be the node that coordinate poses.

An explicit `coordinate` SHALL name one existing single-coordinate joint,
using its declaration or a declaration path from the class declaring the
control. An explicit selection SHALL also accept a moving mate declared on
that class or reached through its declared children, resolving to the
mate's existing generated child joint and the body that joint poses. The joint SHALL pose the touched part or one of its ancestors in
that same tree, and its coordinate SHALL be determined from the bank.
Selection SHALL permit independently controlled sliding and turning joints
on the same body without changing the body, its placement, or the
machine's identity. `Button` SHALL accept either a translational or
rotational selected joint. Omitting selection SHALL preserve the existing
ambiguity refusal.

A `Turn` or `Slide` SHALL carry the travel of its coordinate per unit of its
input, read from the coordinate's chain at the bank the machine is built at,
displaced by one small exact step of the input in each direction, the
forward reading being the one carried; for a coordinate straight in its
input the number SHALL be exact.

Each of the following SHALL be REFUSED, naming the facts a reader can
find in the model:

- a `controls` value that is not a mapping of names to controls, or an
  entry that is not a control — refused AT CLASS DEFINITION naming the
  entry and the reservation of the name;
- a `part` that is not a node reference — a coordinate, a driver, a
  repeated child, a list-held child or a plain value — refused where it
  is written, naming what was written;
- a `part` whose first segment is not a child the DECLARING class
  declares — refused at class definition, naming the class and the
  control;
- a `Turn` or `Slide` whose `input` is not a `Driver` declared on the declaring
  class — refused at class definition, listing the drivers that class
  declares;
- a `Button` whose instruction is not a declared instruction — refused
  when the tree is enumerated, listing the known qualified instruction
  names;
- a part no coordinate the bank determines poses — refused naming the part
  and saying nothing the machine's inputs move moves it;
- a control without explicit selection whose nearest posing node declares
  MORE THAN ONE joint, or any selected joint owning MORE THAN ONE coordinate
  — refused naming them and saying a control names one coordinate;
- an explicit coordinate that is neither a joint nor moving mate declaration/reference,
  names a rigid mate, is not
  determined from the bank, or does not pose this part or an ancestor in this tree —
  refused naming the control, part and selected reference;
- a `Turn` whose coordinate's domain is not `rotational`, or a `Slide`
  whose coordinate's domain is not `translational` — refused naming the
  actual and required domains;
- a `Turn` or `Slide` whose `input` is not among the free names of its
  coordinate's chain — refused naming the coordinate and the inputs that DO
  reach it;
- a `Turn` or `Slide` whose input moves its coordinate in neither direction
  from the bank the machine is built at — refused naming the control, the
  coordinate and the input.

#### Scenario: A control is declared beside the instructions

- **WHEN** a root declares
  `instructions = {'Add one': Instruction(by={'units_entry': 1.0}, duration=1.0)}`
  and
  `controls = {'units dial': Button(units.dial, 'Add one'),
  'turn units': Turn(units.dial, units_entry)}`,
  where `units` declares `turn = Revolute(axis=(1, 0, 0))` and holds the
  leaf `dial`
- **THEN** the simulation is constructed, both controls are discovered
  under their bare names, each names the part `units.dial`, the
  coordinate `units.turn` and the joint node `units`, and nothing about
  the machine's bank or identity differs from the same root declaring
  no controls

#### Scenario: A control on a child qualifies through its path

- **WHEN** a root holds `column`, an assembly that declares both
  `'Add one'` and `controls = {'dial': Button(arbor.dial, 'Add one')}`
- **THEN** the control is discovered as `column.dial`, its instruction
  reference is `column.Add one` — a key of the tree's instruction table
  — and its part is `column.arbor.dial`

#### Scenario: A misspelt part is refused where it is written

- **WHEN** a class body writes `Button(units.dail, 'Add one')` and
  `units`'s class declares no `dail`
- **THEN** class definition raises naming `units.dail`, saying that
  class declares no port, joint or child of that name, and listing what
  it does declare

#### Scenario: A part of another class is refused at class definition

- **WHEN** a class declares `controls` whose part's first segment is a
  child declaration some OTHER class holds
- **THEN** class definition raises naming the declaring class, the
  control's name, and that a control's part is walked from the assembly
  that declares it

#### Scenario: A coordinate is not a part

- **WHEN** a class body writes `Turn(units.turn, units_entry)`, naming
  the joint rather than the body it moves
- **THEN** declaration raises saying a control names a PART — a node
  whose geometry a hand touches — not a coordinate

#### Scenario: An input of another class is refused

- **WHEN** a class declares `Turn(units.dial, other_entry)` where
  `other_entry` is a `Driver` that class does not declare
- **THEN** class definition raises naming the driver and listing the
  drivers the declaring class does declare

#### Scenario: A button names an instruction that is not declared

- **WHEN** a root declares `Button(units.dial, 'Add two')` and
  no instruction of that qualified name exists
- **THEN** construction is refused naming `Add two` and listing the
  known qualified instruction names

#### Scenario: A part nothing moves is refused

- **WHEN** a root declares `Button(frame, 'Add one')` where
  `frame` is a leaf the root holds and no ancestor-or-self of it
  declares a joint
- **THEN** construction is refused naming `frame` and saying nothing the
  machine's inputs move moves that part

#### Scenario: A turn on a coordinate that does not turn is refused

- **WHEN** a root declares `Turn(carriage.plate, feed)` and
  `carriage` declares `travel = Prismatic(...)`
- **THEN** construction is refused naming `carriage.travel`, its
  `translational` domain, and that a turn is about a rotational
  coordinate

#### Scenario: A turn whose input does not reach the part is refused

- **WHEN** a root's `tens.turn` is reached by `tens_entry` and
  `units_entry` while `units.turn` is reached by `units_entry` alone,
  and the root declares `Turn(units.dial, tens_entry)`
- **THEN** construction is refused naming `units.turn` and listing
  `units_entry` as the input that reaches it

#### Scenario: A dial two inputs reach is bound to the one the author names

- **WHEN** the same root declares `Turn(tens.dial, tens_entry)`
- **THEN** it is admitted, its coordinate is `tens.turn`, and its input
  is `tens_entry` — the other input that reaches that coordinate having
  no bearing on the gesture

#### Scenario: A control carries its travel per unit of input

- **WHEN** a root states `entry.drives(units.turn, ratio=36.0)` and declares
  `Turn(units.dial, entry)`
- **THEN** the control carries exactly `36` units of `units.turn` per unit
  of `entry`

#### Scenario: A joint owning several coordinates is refused

- **WHEN** a root declares a control on a part whose nearest
  posing node declares `pose = Free(...)`
- **THEN** construction is refused naming the joint, the coordinates it
  owns, and that a control names one coordinate

#### Scenario: A control works on a machine with no state

- **WHEN** a root whose tree declares drivers and no `State` declares
  `Turn(units.dial, units_entry)`, and a simulation is constructed over it
  and its document is published
- **THEN** both admit the control with the coordinate `units.turn` and the
  input `units_entry`, as on a machine whose tree declares a `State`

#### Scenario: A controls attribute that is not a control table is refused

- **WHEN** a node class declares `controls = {'speed': 3}`
- **THEN** class definition raises naming the entry and saying
  `controls` names the machine's controls on a node class

#### Scenario: A selector is handled along its sliding joint

- **WHEN** a root declares `Slide(selector.knob, setting)` and
  setting reaches the selector's single prismatic joint
- **THEN** construction admits the control with that coordinate and input,
  and the control neither moves the part nor changes the machine's identity

#### Scenario: One body can be lifted and turned independently

- **WHEN** a crank declares single-coordinate revolute and prismatic joints
  and its controls explicitly select turn for a Turn and lift for a Slide
- **THEN** both controls are admitted on the same body, each resolving to its
  selected coordinate and the input that reaches it

#### Scenario: Ambiguity is not resolved by guessing

- **WHEN** the same two-joint crank declares a control without selection
- **THEN** construction is refused naming both joints and the ambiguous control

#### Scenario: A press can move a sliding part

- **WHEN** a Button names a selector with one prismatic joint and a declared
  instruction requesting one detent
- **THEN** construction admits it and a press sends the signals
  `sim.signal` sends for that instruction

#### Scenario: Selection cannot reach sideways

- **WHEN** a control on a crank explicitly selects a carriage joint that
  poses neither the crank nor any ancestor of it
- **THEN** construction refuses the control naming the part and selected joint

#### Scenario: An explicit ancestor coordinate remains reachable

- **WHEN** a touched knob sits beneath a jointed child on a carriage, and
  its Slide explicitly selects the carriage's prismatic joint
- **THEN** construction admits that ancestral coordinate instead of
  silently selecting the nearer child's different joint

#### Scenario: Selecting a joint does not unpack a multi-coordinate joint

- **WHEN** a control explicitly selects a Free joint
- **THEN** construction refuses it naming the joint and its multiple coordinates

#### Scenario: A slide cannot masquerade as a turn

- **WHEN** a Slide selects a rotational joint
- **THEN** construction is refused naming the coordinate's rotational domain
  and the required translational domain

#### Scenario: Sliding cannot bypass a stop or change another control

- **WHEN** a signal sent through a sliding control meets a declared bound
  dependent on a second mechanism
- **THEN** the machine admits exactly the travel the same `sim.signal` on
  that input admits, reports the same outcome, and does not reposition that
  second mechanism

#### Scenario: Turn and Button select a mate on a body with another freedom

- **WHEN** an assembly selects its revolute mate in `Turn(part, input, coordinate=turn)` and `Button(part, instruction, coordinate=turn)`, while the mated child also declares a prismatic lift
- **THEN** both controls resolve the generated revolute child joint and its existing placement block, without ambiguity or an extra bank coordinate

#### Scenario: A slide selects a nested prismatic mate

- **WHEN** a control selects `coordinate=unit.mount.travel` where travel is a prismatic mate and the touched part descends from its moving child
- **THEN** the published control uses that generated child joint's translational coordinate, axis, anchor and operation span

#### Scenario: Selection retains its ancestry and kind checks

- **WHEN** a control selects a mate that moves a sibling of the touched part, a Turn selects a prismatic mate, or a Slide selects a revolute mate
- **THEN** selection is refused naming the control and reference by the existing ancestry or domain rule

#### Scenario: A rigid mate cannot be selected

- **WHEN** a Turn, Slide or Button selects a rigid mate
- **THEN** it is refused by name because the mate owns no coordinate

### Requirement: A kink is a cut, and a piecewise-affine quantity is solved

A quantity the machine has to follow along a piece of a run's path — an
event level, a bound's level, a chain's value — SHALL be classified from its
expression alone, over the names that move on that piece:

- AFFINE in the moving names: a number, a name, a branch placeholder (a
  constant on the piece being cut), a unary minus, a sum or difference of
  affine operands, a product with a constant operand, or a quotient by a
  constant one.
- PIECEWISE AFFINE in the moving names: the same, admitting KINK NODES whose
  operands are themselves affine or piecewise affine. The KINK NODES
  SHALL be exactly the CONTINUOUS SELECTIONS of the symbolic vocabulary —
  `abs(x)`, `min(a, b)` and `max(a, b)` — each of which returns one of
  its operands exactly and is continuous where they meet. `clamp`,
  `clamp01`, `ramp` and `piecewise` are compositions of those over their
  arguments and SHALL therefore be piecewise affine wherever their
  arguments are.
- OF DEGREE TWO in the clock: a product of two affine operands that both
  move, or the position of a part whose rate glides, solved as the
  requirement "A run solves its path event by event" states.
- Neither: a call outside the kinks — `sin`, `cos`, `tan`, `asin`,
  `acos`, `atan`, `atan2`, `sqrt` — a power, or a quotient of two operands
  that both move, wherever its argument moves.

A kink node SHALL have a LEVEL of its own — `x` for `abs(x)`, `a − b` for
`min(a, b)` and `max(a, b)` — and ONE surface, at zero. Its BREAKPOINTS
over a stretch of the path SHALL be the points at which that level
reaches zero, computed in the graph's POSTORDER so that a kink nested
inside another's level is cut first: on each sub-interval its inner kinks
have already produced, the level is affine, and its zero SHALL be SOLVED
from the sub-interval's two endpoint values. No sampling, no bisection
and NO TOLERANCE SHALL be introduced.

**A kink breakpoint is NOT a crossing.** The quantity is CONTINUOUS
there: the breakpoint SHALL NOT be an event, SHALL NOT land a moving name
on the far side of anything, and SHALL NOT count toward the maximum number
of events a run admits. It is a sub-division used to SOLVE, and a machine
whose levels carry no kink SHALL pay nothing for this requirement.

Classification SHALL be conservative and structural. A quantity the rules
above do not classify SHALL NOT be searched: where it is an event level or
a bound's level it SHALL be refused as the requirements on events and on
bounds state, and where it positions a part a range reads, that range SHALL
be judged as the requirement "A range the engine cannot follow is judged
where a run ends" states. In particular a kink over a CURVED operand —
`max(0, sin(x))` — is not piecewise affine, even though a particular piece
of it may happen to be constant.

The classification SHALL remain internal to the engine. Nothing SHALL be
published for a classification over several moving names: a consumer
derives it from the per-input shapes the document carries.

#### Scenario: A clamped window's crossing is solved

- **WHEN** a committing relation gates on a comparison whose level reads
  `clamp01((control − 0.1) / 0.8)` of a driver, and the gate's surface is
  crossed strictly inside a piece on which the clamp is at neither of its
  kinks
- **THEN** the crossing is located where the affine solution puts it and
  landed by the far-side walk, and the run evaluates the level a small
  bounded number of times

#### Scenario: A path that crosses the kink is cut there before it is solved

- **WHEN** the same level is carried over a piece whose path takes the
  clamp from inside its window out past `1`, and the gate's surface lies
  beyond the kink
- **THEN** the crossing is located exactly on the sloped piece it actually
  lies in, and the answer equals the one the same motion gives when it is
  split into two runs meeting at the kink

#### Scenario: A stop on a kinked chain that carries no jump at all

- **WHEN** a coordinate declaring a range is driven by a law with no jump
  node in it whose value is `4 + 72 * clamp01((lever − 113.5) / 11.25)`,
  and one signal's path starts on the law's FLAT piece and would end past
  the bound on its SLOPED one
- **THEN** the signal is halted on the sloped piece where the coordinate
  reaches its bound, and the answer is not the one a single straight
  division over the whole path would give

#### Scenario: A product of two moving names is of degree two

- **WHEN** a bound's level reads `shift * select` and both are signalled
  together
- **THEN** the halt is located by the square root of the level's degree-two
  equation and landed by the walk on the satisfied side

#### Scenario: A curved event level is not searched

- **WHEN** a committing relation's level carries `sin` or `cos` of a
  signalled input
- **THEN** simulation construction is refused naming the relation, the
  input and the primitive

### Requirement: A state is a value the machine writes

The system SHALL provide `State(default, range=None, unit=None, dtype=None,
scale=None)`, declared as a class attribute on an assembly exactly where a
`Driver` may be declared, taking exactly `Driver`'s arguments with exactly
their meanings: `default` is the value in NATIVE units, `range` is
presentation metadata in design units that clamps nothing, `unit` names the
design unit, `dtype=int` makes the value a whole number of native units, and
`scale` states design units per native unit. A `State` SHALL be read off the
declaring node as `self.<name>` and SHALL enter an expression exactly as a
driver's value does — symbolic where a driver's is symbolic, numeric under a
bound snapshot. A declaration shadowing a node member SHALL fail at class
definition, as a driver's does.

A `State`'s public identity SHALL be its instance-qualified id, by the rule a
driver's follows: the dotted attribute path to the declaring node plus the
local name, or the bare name for a root-declared one. One enumeration
authority SHALL walk the linked tree and return every declared state by that
id, and it SHALL be the enumeration that already walks the tree for drivers,
instructions and controls rather than an additional pass.

Every ordinary enumeration of a tree that declares a `State` SHALL bind each
state's current value — the declared default outside a simulation, the
committed value under one — before the tree is posed, exactly as declared
driver defaults are bound.

Everything that distinguishes a `State` from a `Driver` SHALL be about who
writes it, and each refusal SHALL be raised where its facts exist, naming the
state by its qualified id:

- `set_state` SHALL refuse a state by name, saying that a state is written by
  the machine at an event and naming the relation that commits it.
- A signal SHALL refuse a state by name, an `Instruction` SHALL refuse a
  state among its targets, and a `Button`, `Turn` or `Slide` SHALL refuse a
  state as its input.
- A state SHALL be refused as the driven end of `drives`.
- A state MAY be the target of SEVERAL committing relations, in one class
  body or across the tree — a value a machine writes at two different events
  has two writers and one answer at each — and SHALL be refused only when
  two relations would write it AT ONE EVENT, which is a judgement of the
  run and is stated by the requirement "A run solves its path event by
  event".
- A target named twice among the targets of ONE committing relation SHALL be
  refused at class definition. That judgement SHALL be made on the target's
  PATH AS WRITTEN — the path to the node that declares the state plus the
  local name — and never on the local name alone, so that two children of
  one class declaring one state are two states and a relation may write
  both; the message SHALL print that path.
- A state that no committing relation targets SHALL be refused at simulation
  construction, saying that nothing writes it.

A state SHALL be settable only as session setup: `Sim(model, state={...})` by
qualified id, and `sim.restore(saved)`. A state SHALL be carried by
`sim.snapshot()` and restored by `sim.restore()` beside the drivers.

#### Scenario: A state reads like a driver

- **WHEN** a root declares `units = State(default=0, range=(0, 9), dtype=int)`
  and its `simulate()` poses a dial from `self.units`
- **THEN** the tree renders with `units` bound to `0` and the dial posed at
  the value that default gives

#### Scenario: States enumerate qualified beside drivers

- **WHEN** a root holding `bank_a` and `bank_b` instances of one class
  declaring `digit = State(default=0)` is enumerated
- **THEN** exactly `bank_a.digit` and `bank_b.digit` are returned, each
  carrying the declaration's default, range, unit, dtype and scale

#### Scenario: set_state refuses a state by name

- **WHEN** `node.set_state(units=3)` is called on a root declaring the state
  `units`
- **THEN** it is refused naming `units` and the relation that commits it,
  and no value is bound

#### Scenario: A state is not a driven end

- **WHEN** a class body states `crank.drives(units)` where `units` is a
  `State`
- **THEN** class definition fails naming the relation and the state

#### Scenario: A state nothing writes is refused

- **WHEN** a simulation is constructed over a root declaring a `State` that
  no committing relation targets
- **THEN** construction is refused naming the state and saying nothing
  writes it

#### Scenario: Two children of one class are two states

- **WHEN** a root holds two children of one class declaring `digit` and one
  committing relation names both `a.digit` and `b.digit` among its targets
- **THEN** the class is created, the simulation constructs, and one run
  writes both digits

#### Scenario: One state written at two events is admitted

- **WHEN** one class body states two committing relations both targeting
  `dial.digit`, one on a `crank` level and one on a `ring` level
- **THEN** both are recorded, the simulation constructs, and a signal on
  either input fires only the relation whose level it moves

### Requirement: A committing relation writes states at an event

The system SHALL provide `commits(targets, at=, law=)` as a verb in a class
body beside `drives`, available on the same ends and on the same `&` groups,
with the same flat chaining and the same missing-parentheses refusal. It
SHALL be recorded as a class attribute like a relation: read off the class it
is the declaration, read off an instance it is that instance's resolved
record. It SHALL be available on every machine.

`targets` SHALL name one `State` or several, written as a tuple or with `&`,
in order. Every target SHALL be a `State`; anything else SHALL be refused at
class definition naming what it is instead.

Every source SHALL be a `Driver`, a `State`, or a joint coordinate, whose
value is where the part stands. A part a `rate=` relation moves is read as
that relation carries it. Any other is read through the laws that place it,
composed down to the inputs, the states, the clock's motors and the plays'
memory exactly as a stop composes the coordinate it stops, so an event and
the pose SHALL agree on where the part stands. A port a `rate=` relation of the
same class body moves SHALL be read as that relation carries it. Any other
port, or a derived coordinate, named as a source SHALL be refused at class
definition, by name, saying to name the joint it moves, or the drivers and
states it follows. A source group MAY
name a target of the same relation, which is a READ of that target's value.

An event SHALL be located on the level so composed under the rule every event
level obeys: straight, or kinked, in each input that moves it. A part whose
place curves, or jumps, in an input its event level reads it through SHALL be
refused at simulation construction, by name, saying which part, where its
laws place it and which input. A jump in a law that no input enters is
constant between events and SHALL be admitted. The law a relation COMMITS by
is evaluated at the event and never located, so it MAY read a part whose
place curves. A part the model positions by its own code, and a level that
nothing a signal moves reaches, SHALL each be refused at simulation
construction, by name.

`at` and `law` SHALL both follow the existing law-factory protocol: each is a
callable of two arguments, called exactly ONCE at realization with the
realized OWNERS — one owner for a side naming one coordinate, the tuple of
owners in written order for a side naming several — returning a callable over
the sources' VALUES, one positional argument per source in written order.
Neither SHALL be handed an event object, a runtime handle, or any mutable
state of the simulation. `at` and `law` SHALL both be required; `ratio=` and
`offset=` SHALL be refused; a `.repeat()` broadcast on either side SHALL be
refused by name.

**`at` SHALL be exactly one jump node** — `floor(x)`, `ceil(x)`, `sign(x)`,
or a comparison — whose LEVEL QUANTITY and SURFACES are the ones the jump
vocabulary already defines. Any other shape, including a sum of jump nodes, a
bare arithmetic expression and `a % b`, SHALL be refused at simulation
construction, by name, saying that one event is one surface family and that
two are two committing relations. An event SHALL land as the requirement "A
run solves its path event by event" states: in the one moving name its
level reads, and otherwise in the clock.

**`law`'s returned callable SHALL be an expression over its sources**,
inspected as every law the machine compiles is: applied to one symbolic
token per source's qualified id, with raw text and calls outside the
symbolic vocabulary refused naming the relation. Because a commit is
evaluated at ONE POINT, every jump primitive in a commit law SHALL mean what
it says and nothing SHALL be subtracted: a law made entirely of jumps is a
valid commit. `law` SHALL return one value for one target, or a sequence of
exactly as many values as there are targets, in written order; any other
shape SHALL be refused naming the relation, the law, the targets as written
and what came back.

A commit law SHALL read its sources as the bank holds them — in NATIVE units
— and SHALL return NATIVE values. A returned value SHALL NOT be passed
through the design-unit conversion a signal's target takes, which would
divide a scaled value by its scale a second time. A target declaring
`dtype=int` SHALL take the nearest whole native unit of the returned value,
rounded ONCE, at the commit; a target declaring a `scale` and no `dtype`
SHALL take the returned value unchanged.

#### Scenario: An event reads where a part stands

- **WHEN** a screw and a hand move a carriage by
  `(screw & hand & kept).drives(carriage.travel, law=lead)`, one event reads
  `carriage.travel` and, on a second machine, the same event is written over
  `screw`, `hand` and `kept` with the law repeated, and both are sent the
  same signals, the two inputs moving together
- **THEN** the two machines report the same events, at the same instants and
  with the same values, to the last digit

#### Scenario: A port a motor moves is read

- **WHEN** `open.drives(sand, rate=5)` moves a port of the assembly's own and
  an event is located where `sand` passes 40
- **THEN** the event is landed in the clock at eight seconds

#### Scenario: A gear after a motor is read

- **WHEN** a motor turns a shaft at 90 degrees a second, the shaft drives a
  gear by a ratio of a half, and an event counts the gear's whole turns
- **THEN** the events are landed in the clock at eight and at sixteen seconds

#### Scenario: A part whose place curves is refused in a level and read in a law

- **WHEN** a crank places a slide by a cosine, and one event is located on
  `slide.travel` while another, located on a button, writes `slide.travel`
- **THEN** the first is refused at simulation construction, naming
  `slide.travel`, where its law places it and the crank, and the second
  writes exactly where the slide stands

#### Scenario: A grouped source commits two states

- **WHEN** a class body states
  `(crank & units & tens).commits((units, tens), at=strokes, law=advance)`
- **THEN** the declaration resolves on an instance with both factories called
  once, each handed the tuple of realized source owners and the tuple of
  realized target owners

#### Scenario: A target that is not a state is refused

- **WHEN** a class body states `(crank & units).commits(dial.turn, at=..., law=...)`
- **THEN** class definition fails naming the relation and `dial.turn`

#### Scenario: A port source is refused

- **WHEN** a committing relation names a plain port among its sources
- **THEN** class definition fails naming the relation and the port, and says
  to name the drivers and states the port follows

#### Scenario: A motor's part is a source

- **WHEN** `enabled.drives(shaft.turn, rate=90)` turns a shaft and
  `(shaft.turn & count).commits(count, at=turns, law=add_one)` counts its
  revolutions, and the shaft is switched on and run for nine seconds
- **THEN** the simulation constructs and `count` reads `2`, its two commits
  at the instants the shaft reached `360` and `720`

#### Scenario: A joint coordinate no motor drives is refused as a source

- **WHEN** a committing relation names a joint coordinate that a `ratio=`
  relation drives among its sources
- **THEN** simulation construction is refused naming the relation and the
  coordinate, and says to name the drivers and states it follows

#### Scenario: A compound at is refused

- **WHEN** `at` returns `floor(a / 360) + floor(b / 360)`
- **THEN** simulation construction is refused naming the relation and saying
  one event is one surface family

#### Scenario: A commit law made of jumps is admitted

- **WHEN** `law` returns `floor(crank / 360) % 10`
- **THEN** it compiles, and committing it at an event gives the digit that
  expression evaluates to at that point

#### Scenario: A law returning the wrong number of values is refused

- **WHEN** a relation naming two targets has a law returning one value
- **THEN** it is refused naming the relation, the law, both targets as
  written and what came back

#### Scenario: A scaled state is committed unrescaled

- **WHEN** a committing relation targets a `State(default=0, scale=10)` and
  its law returns `4.0`
- **THEN** the state holds `4.0` and the pose reads the design value `40.0`,
  the value having been converted once and not twice

#### Scenario: An integer state rounds once at the commit

- **WHEN** a committing relation targets a `State(default=0, dtype=int)` and
  its law returns `9 - 1e-12`
- **THEN** the state reads `9`, and the same law returning the same value to
  a float state reads `9 - 1e-12`

#### Scenario: A commits without at is refused

- **WHEN** a class body states `.commits(units, law=advance)` with no `at`
- **THEN** class definition fails naming the relation and saying an event is
  required

### Requirement: A play source path is proved before it runs

The machine SHALL admit a play source only when it is a declared driver or the unique output of another play edge rooted transitively at one declared driver. It SHALL refuse cycles, ambiguous writers, ordinary law, wiring, formula, or otherwise potentially reversing sources at simulation construction. Each coordinate SHALL source at most one play edge; ordinary downstream observers do not count as play branches.

#### Scenario: Play fan-out is refused
- **WHEN** one coordinate sources two different play edges
- **THEN** construction refuses the branching play graph by relation identity, while ordinary downstream observers remain permitted

#### Scenario: Three wheels form a play chain
- **WHEN** a driver feeds three play edges in sequence
- **THEN** construction orders one linear chain and a monotonic signal on the driver carries through all three edges

#### Scenario: A source can reverse along a piece
- **WHEN** a play edge reads an ordinary law or formula whose path can rise and fall along one piece while its net change is zero
- **THEN** simulation construction refuses the play edge by identity rather than applying the play to the net change

#### Scenario: An invalid initial state is not teleported
- **WHEN** simulation construction finds the follower outside `[source-high, source-low]`
- **THEN** construction refuses with the relation, source, follower value, and admissible interval, and changes no state

### Requirement: Stops through play chains halt the originating signal

A stop on a coordinate produced by a play chain SHALL be located by carrying the complete chain from the originating driver's signalled path. The run SHALL halt the signal on that originating input at the located landing, the input and every play coordinate standing there together, halt it only when it pushes the stopped coordinate, and keep the run atomic on refusal.

#### Scenario: A downstream stop is located through both clearances
- **WHEN** source `x=0` drives two play gaps of `10`, `x` is signalled to `100`, and the second follower has a high stop at `20`
- **THEN** the signal is halted with `x=40`, the first follower `30`, and the second follower `20`, rather than located from the first follower's net change

#### Scenario: A released follower does not block its source
- **WHEN** a bounded follower stands at contact and the source reverses into the clearance so that the follower remains still
- **THEN** the source's signal remains free and the follower's bound reports no stop

#### Scenario: A refused run is atomic
- **WHEN** a play chain or a stop judgement refuses a run
- **THEN** the bank, the clock, the signals on their way, the records and the posed tree remain exactly as before the run

#### Scenario: Reset and restore carry the play's memory
- **WHEN** a play simulation is snapshotted, advanced, restored, and reset
- **THEN** subsequent answers derive only from the restored bank, the play's held value included, and match a fresh simulation at that state

### Requirement: Ancestor constraints stop the existing mechanical coordinates

A simulation SHALL enforce constraints declared on existing descendant
joints by their ancestors through the same stop semantics as the target's
own range. The own-coordinate argument SHALL be read when the run starts
and additional reads SHALL follow the run's path. A read SHALL be a declared
driver, a declared state or a joint coordinate the machine follows through
its chain; ordinary and derived ports SHALL remain refused.

Halted signals SHALL report admitted travel on the existing inputs and
actual constrained coordinate, with no retained backlog or automatic
resumption. Motion of a read that would invalidate a standing target SHALL
be halted according to the cross-coordinate constraint rule.
Relieving or unrelated motion SHALL retain its admissibility, and the clock
SHALL go on. Atomicity, snapshot, restore and reset behavior SHALL remain
unchanged. Constraints SHALL retain the machine's supported expression
classes and refusals.

#### Scenario: A nested crank stops against a retained shaft

- **WHEN** an existing nested crank joint is constrained by an ancestor's
  bound reading a separately nested shaft, and a crank signal crosses that
  limit
- **THEN** the signal is halted at the allowed boundary, reports `blocked`
  with its admitted travel, and neither moves the held shaft nor completes
  the rejected remainder

#### Scenario: A moving read cannot overrun a standing target

- **WHEN** the constrained target stands still and motion of a read would
  carry its constraint outward
- **THEN** the responsible signal is halted by the same rule as for an
  ordinary joint-local `Bound`, without snapping the target

#### Scenario: A halted signal is not queued for later relief

- **WHEN** a constraint halts a crank signal and a subsequent signal
  relieves the obstacle
- **THEN** the old signal does not resume; a new signal is needed to move
  the crank, and restoring and replaying the same history reproduces the
  result

#### Scenario: An added constraint halts one of two signals

- **WHEN** a nested joint moved by one signal reaches an ancestor
  constraint while another signal moves an independent part
- **THEN** only the signal the constraint's level reads is halted, and the
  clock and the other signal go on

#### Scenario: The final pose does not judge a boundary twice

- **WHEN** a signal reaches an ancestor constraint whose level the machine
  supports
- **THEN** it admits only travel up to that limit and the final pose does
  not reject an already judged boundary through a second authority

### Requirement: Composed constraints preserve publication and replay identity

Compiled publication SHALL represent the intersection using the existing
qualified coordinate ids, bound shape and expression vocabulary. Additional
constraints SHALL add no state, proxy coordinate, driver or control entry.
Equivalent effective limits SHALL execute through the consumer contract
without a document field of their own. Changing an effective constraint
SHALL change the machine's identity and refuse an incompatible snapshot.
Models declaring no additional constraints SHALL gain nothing from this
requirement: no bound, no line of their identity and no stop.

#### Scenario: Publication describes the real nested crank

- **WHEN** a Curta diagnostic adds a constraint to its existing nested
  crank and publishes its machine
- **THEN** the bound names that crank and the actual shaft read, and the
  assembly and control paths are unchanged with no new bank value

#### Scenario: An existing consumer reproduces the nested stop

- **WHEN** the installed viewer consumes the published nested diagnostic
  and receives the same crank signal through its public control API
- **THEN** its admitted travel and stop agree with Python under the
  existing tolerances and retain the same assembly tree

#### Scenario: An incompatible snapshot is refused

- **WHEN** a snapshot is restored into a model whose effective ancestor
  constraint differs
- **THEN** the identity check refuses the restore without committing a
  partial bank

#### Scenario: Old models do not acquire a new cost path

- **WHEN** an existing model declares no ancestor constraints
- **THEN** its bounds, identity and document carry nothing of the form, and
  it executes through the uncontributed-range path

### Requirement: Preserved inherited controls follow a compatible replaced child

When a node subclass explicitly preserves a control from an ancestor's `controls` table under the same name, and replaces the control's first named child at the same path with a subclass-compatible child, the system SHALL validate and resolve that control against the effective child tree. The part and any explicit selected coordinate SHALL resolve on that effective tree, and the existing control ownership, selected-joint ancestry, bank-determined-coordinate, domain, driver, and input-reachability checks SHALL remain in force. The control SHALL publish the effective part and coordinate without changing the document schema or the machine's identity.

This inheritance allowance SHALL NOT turn a subclass `controls` mapping into an automatic merge. A newly authored control or one borrowed from an unrelated class SHALL NOT gain permission from a matching child name alone.

#### Scenario: A Curta carriage replacement preserves its inherited controls
- **WHEN** a Curta subclass replaces `carriage` with a compatible specialized carriage and declares `controls = {**OperatingCurta.controls, 'deploy loop': Turn(...)}`
- **THEN** class definition succeeds, the inherited controls resolve to the effective carriage and their selected effective joints, and the additional control is enumerated and compiled alongside them

#### Scenario: A subclass-only table replaces inherited controls
- **WHEN** a subclass declares a `controls` mapping containing only a new control, or declares `controls = {}`
- **THEN** its effective control table contains only those explicit entries, or no entries respectively

#### Scenario: A foreign same-name reference remains refused
- **WHEN** a subclass writes a new control referring to another class's child declaration that happens to have the same local name as its own child
- **THEN** class definition refuses the foreign part or coordinate, naming the control and declaring class

#### Scenario: An incompatible or missing effective path remains refused
- **WHEN** a preserved inherited control names a child that is replaced incompatibly, or its part or selected joint does not exist on the effective tree
- **THEN** class definition or compilation refuses that control; it does not publish an ancestor declaration or infer a different gesture

#### Scenario: Existing gesture checks still apply after rebinding
- **WHEN** a preserved inherited control's effective selected joint poses a different branch, has the wrong domain, is not determined from the bank, or is not reached by its declared input
- **THEN** the corresponding existing control compilation refusal still applies

### Requirement: A law's non-finite evaluation refuses the run

When a relation's law, evaluated at a point the run already visits — a
chain on the run's path, an event level, a rate, or the pose at the run's
end or at a scheduled instant — raises a numeric domain error or returns
`NaN` or either infinity, the simulation SHALL refuse the run with a
`MachineError` naming the relation as authored, its declarer, and the
driven coordinate. The refused run SHALL change no bank value, no clock, no
signal on its way, no record and no posed tree. It SHALL NOT evaluate the
law at new points merely to find an error.

#### Scenario: A signal past a law's domain refuses the run

- **WHEN** a machine starts with `feed=0` and `shaft.turn=sqrt(0.1)`, its
  law is `shaft.turn=sqrt(0.1-feed)`, and `feed` is signalled to `0.2` and
  the machine run for the signal's duration
- **THEN** the run is refused with `MachineError` naming the relation,
  declarer and `shaft.turn`; the bank, the clock, the records and the pose
  stand at rest

#### Scenario: A failed later run preserves the earlier one

- **WHEN** `feed` is signalled to `0.2` over two seconds and the machine is
  run for one second, reaching `feed=0.1`, and then for one more
- **THEN** the second run is refused, and the first run's bank, clock,
  records and pose remain

#### Scenario: A finite source does not overflow a law into the bank

- **WHEN** a machine starts with `feed=1` and `shaft.turn=1` under the law
  `shaft.turn=feed*feed`, and `feed` is signalled to `1e308` and the
  machine run
- **THEN** the law's infinity is refused with `MachineError` naming the
  relation, declarer and `shaft.turn`; the bank remains finite at its rest
  values and no record is appended

#### Scenario: A finite boundary remains valid

- **WHEN** the machine is signalled from `feed=0` to its finite law
  boundary at `feed=0.1` and run
- **THEN** the run keeps the law's ordinary finite result and the signal
  completes without a refusal

### Requirement: Mate mechanical contracts retain existing execution and publication

The machine's compilation SHALL resolve moving mate Bound reads, ranges and additive constraints to the existing child joint and SHALL introduce no second coordinate for the mate's assembly port. For a fresh-freedom mate, the mate wiring SHALL remain the existing identity
edge into that joint. A reused-joint mate SHALL add no wiring edge and SHALL
retain its original qualified joint id and guarded rest defaults. The enumeration's judgement of a pose that is not a run, and the machine's Bounds, SHALL retain their expression validation, supported expression classes, outward admission, own-coordinate reading at the run's start, atomic refusal and replay rules. Explicit mate control selections SHALL use the selected child joint's existing placement and publish the existing control fields, including operation_span where explicit selection requires it. The mate contract SHALL add no document field. A model using none of the new mate contract forms SHALL retain its existing caller behavior.

#### Scenario: A mate is one coordinate

- **WHEN** a crank mate reads another moving mate in its Bound and has an added constraint plus an explicit control
- **THEN** the machine's chains read each generated joint by its one id, its constraint reads use those joint ids, and its control selects the same joint id without an assembly-port alias

#### Scenario: Contact retains admission and replay

- **WHEN** a Curta-shaped mated crank signal meets the pawl-dependent stop, then a later signal relieves it
- **THEN** halted travel, release and snapshot replay match the corresponding ordinary-joint fixture under existing tolerances and atomicity

#### Scenario: A pose that is not a run keeps its judgement

- **WHEN** a run, or a binding outside a simulation, uses a Bound or added constraint through a moving mate
- **THEN** it is checked against the generated joint by the machine or by the enumeration, and existing unsupported cases remain refused

#### Scenario: The mate contract adds nothing to a document

- **WHEN** existing non-mate fixtures and existing simple-mate fixtures are exported without the new contract forms
- **THEN** their documents carry no field of the mate contract

### Requirement: A simulation publishes its machine's identity

The system SHALL provide a read-only `sim.identity` on every `Sim`. It SHALL
be the compiled machine's identity, the same string every document producer
publishes as `machine.identity` for the same model. A consumer that records
signals and runs through `Sim` can therefore compare it with an export's
`machine.identity`, and refuse a recording made over a machine that differs
from the one the export carries.

The identity SHALL describe the machine and not its bank. A `Sim` opened
with `state=`, moved by signals and runs, restored from a snapshot or reset
SHALL report the same identity as a `Sim` over the same model at its
declared rest. Two models whose compiled machines differ SHALL report
different identities, by the definition of the identity in the export
requirement that defines the `machine` object.

A snapshot — every value `sim.snapshot()` returns, and `sim.initial` — SHALL
carry this identity. `sim.restore(snapshot)` SHALL compare the snapshot's
identity with the simulation's before touching the bank, the signals, the
tree or the records, and SHALL refuse a snapshot whose identity differs with
a `ValueError` naming both identities and both models. A snapshot taken over
a machine whose joint range, commit law, rate or play has since changed
under the same class name and the same bank ids SHALL therefore be refused.
A snapshot SHALL restore into any simulation of the machine it was taken
over, the one it was taken from or a new one over a fresh instance of the
same model. Every published document SHALL be unchanged by this member and
by the snapshot's identity.

#### Scenario: The identity is the one the export carries

- **WHEN** a model is exported and a `Sim` is constructed over a fresh
  instance of the same model
- **THEN** `sim.identity` equals the manifest's `machine.identity`

#### Scenario: The identity does not move with the bank

- **WHEN** a `Sim` is opened with `state=` naming a state away from its
  default, moved by signals and runs, restored to an earlier snapshot and
  reset
- **THEN** `sim.identity` is the same string at every step, and equal to the
  identity of a `Sim` over the same model at its declared rest

#### Scenario: Different machines have different identities

- **WHEN** two models whose compiled machines differ are each simulated
- **THEN** their `sim.identity` values differ

#### Scenario: Every machine has an identity

- **WHEN** `sim.identity` is read on a `Sim` over a model whose tree
  declares no `State`
- **THEN** it returns that machine's identity, and no refusal is raised

#### Scenario: A snapshot carries the machine's identity

- **WHEN** a snapshot is taken after a run
- **THEN** its identity equals `sim.identity`, and so does the identity of
  `sim.initial`

#### Scenario: A snapshot restores into a new simulation of the same machine

- **WHEN** a snapshot taken after a run is restored into a `Sim` over a
  fresh instance of the same model
- **THEN** the restore is accepted, and the bank and the pose are the ones
  the snapshot was taken at

#### Scenario: A machine changed under the same name refuses the snapshot

- **WHEN** a snapshot is restored into a `Sim` over a model with the same
  module, class name and bank ids whose one joint range differs, and into
  another whose commit law differs
- **THEN** each restore raises `ValueError` naming both identities, and the
  bank and the pose stand as they did before it

### Requirement: A conditional in a planned law or bound selects by its condition

A relation's law, a declared range's bound and a commit law MAY hold a
conditional (`machinome.math.when` with a symbolic condition). An event
level keeps its rule of exactly one jump, which a conditional's condition
beside the level's own comparison exceeds. Where the machine follows a
conditional along a run's path — in a bound's level, through every chain
that level composes — its condition, a comparison, SHALL be a jump of that
level like any other comparison, located on the path and read on each piece
as every jump's branch is read. Wherever it is evaluated, the conditional
SHALL take the side its condition chooses, and a side not chosen SHALL raise
nothing.

A side whose quantity is affine in the moving names on a piece SHALL be
solved as any affine quantity is, and a conditional over two affine sides
SHALL be classified affine; over a kinked side, kinked. A kink inside a side
whose level cannot be evaluated at a point SHALL cut nothing there. For the
judgement of a dependency cycle a conditional SHALL read every coordinate
its condition or either of its sides reads: the union, as the viewer reads
it, so that the two runtimes refuse the same cycles.

A bound that holds a jump inside a side of a conditional, through every
chain its level composes — a comparison, `floor`, `ceil`, `sign` or `%`
there, a nested conditional's condition included — SHALL be refused with
`MachineError` when the machine is built, naming the bound as authored, its
declarer and the coordinate, and saying that a side of a conditional cannot
itself jump where the machine follows it along a path. A conditional in a
condition SHALL be accepted. A commit law, and a relation's law that no
bound's level composes, which are evaluated at a point and never followed
along a path, SHALL NOT be refused for it: a jump inside a side of one is
admitted as any jump there already is.

#### Scenario: The seat bound written with when

- **WHEN** a bench declares the bounds `when(lift >= 1, -TRAVEL, x)` and
  `when(lift >= 1, TRAVEL, x)` on its travel and is signalled to slide with
  the lever down and then with it lifted
- **THEN** its stops, admitted travel and banks are those of the same bench
  declared with `x + (-TRAVEL - x) * (lift >= 1)` and `x + (TRAVEL - x) *
  (lift >= 1)`

#### Scenario: A law whose unchosen side leaves its domain

- **WHEN** a relation's law is `when(feed < 0.05, sqrt(0.1 - feed), 0)` and
  `feed` is signalled from 0 to 0.2, past the point where the side not
  chosen takes the root of a negative
- **THEN** no run is refused, and the driven coordinate stands at the
  chosen side's value at every pose

#### Scenario: A jump inside a side is refused when the machine is built

- **WHEN** a bound is `when(a > 0, floor(b), 0)` or
  `when(a > 0, when(b > 0, 1, 2), 0)`
- **THEN** building the simulation raises `MachineError` naming the bound,
  its declarer, the coordinate and the jump inside a side

#### Scenario: A cycle reads both sides of a conditional

- **WHEN** two relations' laws each read the other's coordinate in one side
  only of a conditional, on sides that are never chosen together
- **THEN** building the simulation refuses the cycle, as the viewer refuses
  it

#### Scenario: A conditional in a condition is accepted

- **WHEN** a relation's law is `when(when(a > 0, a, b) > 1, 2 * a, 0)`
- **THEN** the machine builds and runs

## REMOVED Requirements

### Requirement: An absolute move preserves its stated terminal coordinate

**Reason**: `sim.move` and the step go; an input moves by a signal.

**Migration**: `sim.signal(input, to=target, duration=...)` then
`sim.run(seconds)`; see "An absolute signal lands on its stated target".

### Requirement: Programs advance driver state deterministically

**Reason**: there is no step and no ramp; `RampProgram` goes.

**Migration**: an `Instruction` sent with `sim.signal(name)`, or
`sim.signal(input, to=..., duration=...)`, which carries its input straight
over its duration; see "A signal names one declared input and reports its
outcome in the run". `RampProgram` is refused naming them.

### Requirement: Fixed-dt stepping loop with deferred actions

**Reason**: `Sim(model)` takes no step; instants are exact on every machine.

**Migration**: `Sim(model)`, `sim.run(seconds)`, `sim.every(period, fn)`,
`sim.at(t).run(fn)` and `sim.at(t).signal(...)`; see "A simulation is built
at rest and scheduled at exact instants". `Sim(model, dt)` is refused naming
them.

### Requirement: A running root's simulation owns every driver and joint coordinate

**Reason**: no simulation owns or banks a joint coordinate; the bank is the
drivers, the states, the clock and the engine's memory.

**Migration**: none in a model: a joint coordinate is computed from the bank
by the relations stated; see "A run solves its path event by event". A
history the coordinate kept is a `State` written by `commits`.

### Requirement: Qualified bank delivery is scoped to each coordinate's owner

**Reason**: no joint coordinate is banked or delivered from a bank.

**Migration**: nothing replaces it; a part's position is read from the part,
`sim.node.<part>.<joint>.value`.

### Requirement: A continuous law is integrated over a tick and increments propagate

**Reason**: the one engine integrates nothing; every law is evaluated at a
point.

**Migration**: a motor is `rate=` ("A motor is a relation with `rate=`"); a
history is a `State` written by `commits`.

### Requirement: A relation's law is compiled to an expression over coordinate ids

**Reason**: the compiled form of the integrating engine goes.

**Migration**: nothing in a model; the machine composes chains for its
bounds ("A bound halts the signals its level reads, never the clock") and
compiles its committing and `rate=` relations ("A run solves its path event
by event", "A motor is a relation with `rate=`").

### Requirement: A jump is located inside the tick and subtracted

**Reason**: no jump is subtracted; a law's jump is evaluated and the part
leaps.

**Migration**: a mechanism that counted through a jump states the count as a
`State` written by `commits` at the event.

### Requirement: A law that can only jump is refused as arithmetic

**Reason**: a law made of jumps is evaluated at a point, never integrated,
so nothing makes it arithmetic.

**Migration**: nothing to write; such a law poses its part by its value, and
a commit law made of jumps remains valid.

### Requirement: Commands have one owner per input and report their outcome

**Reason**: `sim.move`, `sim.rate` and their handles go; a signal replaces
the one on its way rather than being refused by an owner.

**Migration**: `sim.signal` and the `signals` of what `sim.run` returns;
see "A signal names one declared input and reports its outcome in the run".

### Requirement: Snapshot, restore and reset act on the run's bank

**Reason**: the step and the commands leave the snapshot.

**Migration**: see "Snapshot, restore and reset act on the machine's bank".

### Requirement: A declared range is a physical stop located inside the tick

**Reason**: there is no step; a stop halts signals along a run's path.

**Migration**: see "A bound halts the signals its level reads, never the
clock" and "A range the engine cannot follow is judged where a run ends".

### Requirement: Profile contact is a numeric term in an existing running Bound

**Reason**: profile contact is dropped.

**Migration**: a rule of the machine's position, or a `Bound`;
`ConvexProfile` and `profile_overlap` are refused naming them.

### Requirement: A law may read the coordinate it drives

**Reason**: the one engine keeps no retained value for a position law to
read back.

**Migration**: a `State` written by `commits`, and a `drives` whose law
reads it; such a law is refused at construction naming them. A rate law may
read its own part ("A motor is a relation with `rate=`").

### Requirement: A selection decides which sources a law reads

**Reason**: a dependency cycle broken by selection goes with the block
ordering of the integrating engine.

**Migration**: a `State` written by `commits`; a cycle is refused at
construction naming its relations.

### Requirement: Only what moves along a tick's path is evaluated

**Reason**: there is no step; a run's path is examined piece by piece.

**Migration**: see "Only what moves along a run's path is examined".

### Requirement: A clocked simulation solves a request path event by event

**Reason**: `sim.move` goes and every machine is simulated one way.

**Migration**: `sim.signal` then `sim.run(seconds)`; see "A run solves its
path event by event".

### Requirement: A bound stops a clocked request on its path

**Reason**: a stop halts the signals its level reads, never the clock, on
every machine.

**Migration**: see "A bound halts the signals its level reads, never the
clock".

### Requirement: A clocked discipline costs a stateless model nothing

**Reason**: every machine runs on the one engine; there is no other path to
stay out of.

**Migration**: see "A machine with no events does no solving".

### Requirement: An elapsed clocked root banks its clock

**Reason**: every machine banks its clock, and no model declares or reads
it.

**Migration**: delete `time = Time.elapsed()`; see "Every machine banks its
clock". A relation that read the clock is a motor, `rate=`.

### Requirement: A running play law collects and releases a retained coordinate

**Reason**: `Play` is carried by the held value captured where its source
changes, on every machine.

**Migration**: `Play(low, high)` is written as before; see "`Play` holds its
follower between the instants its source changes".

### Requirement: Declared time drives retain motion across operating history

**Reason**: `time.drives` goes; motors are `rate=`.

**Migration**: `on = Driver(default=1)` and `on.drives(part, rate=...)`, or
a rate law of several sources; see "A motor is a relation with `rate=`".

### Requirement: Moving engagement thresholds preserve valid running motion

**Reason**: the relative-crossing admission of the integrating engine goes.

**Migration**: nothing to write; events and stops are located on a run's
path by "A run solves its path event by event" and "A bound halts the
signals its level reads, never the clock".

### Requirement: Source-timed execution is declared in exports and snapshots

**Reason**: the integrating engine's document versions and source timing go.

**Migration**: nothing to write; every machine publishes the one form.

### Requirement: An unchanged standing constraint subgraph is not rebound on every running tick

**Reason**: the sampled constraint search of the integrating engine goes.

**Migration**: nothing to write; see "Only what moves along a run's path is
examined".

### Requirement: A path may reuse its immediately preceding successful identical bind

**Reason**: the sampled constraint search of the integrating engine goes.

**Migration**: nothing to write; see "Only what moves along a run's path is
examined".

### Requirement: Certified swept two-envelope following

**Reason**: `Follow` is dropped.

**Migration**: a `State` written by committing relations and a `drives`
whose law reads it, as the Curta's ball; `Follow` is refused naming them.

### Requirement: Matched Bounds stop incompatible Follow envelopes

**Reason**: `Follow` is dropped.

**Migration**: a `State` and `commits`, with a `Bound` where the parts
meet.

### Requirement: Equivalent Follow Bound prefix probes may reuse a successful propagation

**Reason**: `Follow` is dropped.

**Migration**: nothing replaces it.

### Requirement: Equivalent running law folds share only successful tick-local structure

**Reason**: the fold cache of the integrating engine goes.

**Migration**: nothing to write; see "Only what moves along a run's path is
examined".

## RENAMED Requirements

- FROM: `### Requirement: Recording is explicit and bounded under a running root`
- TO: `### Requirement: Recording is explicit and bounded`

- FROM: `### Requirement: Stops through play chains locate the originating request`
- TO: `### Requirement: Stops through play chains halt the originating signal`

- FROM: `### Requirement: A running law's non-finite evaluation refuses its tick`
- TO: `### Requirement: A law's non-finite evaluation refuses the run`

- FROM: `### Requirement: A clocked simulation publishes its machine's identity`
- TO: `### Requirement: A simulation publishes its machine's identity`
