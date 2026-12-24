## ADDED Requirements

### Requirement: The viewer reads only the one document form

The viewer SHALL render either portable `manifest.json` or normal-build
`viewer.json`, reading their shared fields, and SHALL read ONE document
form: version 17, the form every machine is published in, which carries
what versions 14, 15 and 16 added — a colour chosen by a state, the
conditional and the look — and the coat and the sheen a look may carry. It
SHALL refuse every other version by name,
before anything is rendered, naming the version the document declares and
the version it reads and saying to export the model again. This is the one
place the viewer refuses an older document: no requirement of this package
reads one.

A document of the one form carries its tree, its `drivers`, `states` and
`instructions` tables, its `controls`, `bindings` and `layers`, its parts'
markings, colours, conditionals and looks, and one `machine` block: the
machine's identity, its clock, its reserved name for a bound's own
coordinate, its committing relations, its bounds and limits, its `rates`
and its `plays`. A machine whose model declares no `State` carries the same
block with no committing relation. The viewer SHALL load and validate that
block under the requirement "The viewer runs the machine's signals through
time", and SHALL refuse, naming what the document carries: a document with
no `machine` block; a document carrying a `program` object, a `clocked`
object or an `animation` object; and an expression naming `$t`, which no
document of the one form publishes.

The identifiers an expression may name SHALL be the document's declared
drivers and states, the entries of its `bindings` table, the machine's
clock `time` — which a document names only in the position of a part a
motor turns —, the ids the `machine` block publishes for the memory its
motors and plays keep, its reserved name for a bound's own coordinate, and,
inside a jump plan's own expressions, that plan's branch placeholders. A
document whose expressions name an identifier none of these declares is
malformed and SHALL fail loudly naming the id.

A loaded document SHALL be posed at its declared defaults — every driver
and state at its default, the clock at zero and the machine's memory at its
defaults — or, where the export page states an instant with `?t=`, at
that instant under the requirement "The machine's time advances every
animation frame".
The host supplies the document URL and an optional mesh base; the base
defaults to the document's directory, which for a document URL naming no
directory is the directory the document is served from and never the
server root. A fetch or parse failure SHALL name the document and the
reason.

#### Scenario: A build snapshot rooted elsewhere

- **WHEN** a host mounts a `viewer.json` with a mesh base unrelated to its
  document URL
- **THEN** models load from that base with the same tree, colours, and
  motion as the equivalent export

#### Scenario: A self-contained export

- **WHEN** a host mounts an export without supplying a mesh base
- **THEN** its model paths resolve beside the manifest and it renders

#### Scenario: An export served under a subpath

- **WHEN** a host mounts a document URL that names no directory, as the shipped
  export page does with `manifest.json`, and the page is served under a
  subpath rather than at the server root
- **THEN** model paths resolve beside that document under the same subpath, and
  no request is made to the server root

#### Scenario: An unreachable document

- **WHEN** the source document cannot be fetched
- **THEN** mounting fails with an error naming the document and failure

#### Scenario: A driver document renders at its defaults

- **WHEN** a host mounts a document whose `drivers` table declares
  `x_axis.motor` with default 8000
- **THEN** the model renders at the pose its expressions evaluate to
  with `x_axis.motor = 8000`, its machine is available on the handle, and
  no error is raised

#### Scenario: A malformed driver document is refused

- **WHEN** a mounted document's expressions reference a qualified id
  neither its `drivers` table nor its `bindings` table nor its `machine`
  block declares
- **THEN** mounting fails naming that id rather than rendering a wrong
  pose

#### Scenario: A document carrying a bindings table is rendered

- **WHEN** a host mounts a document of the one form carrying a non-empty
  `bindings` table
- **THEN** it renders at the pose its expressions evaluate to through that
  table

#### Scenario: A machine with no State is rendered and operated

- **WHEN** a host mounts a document whose model declares drivers and no
  `State`
- **THEN** it renders at its drivers' declared defaults, its `machine`
  block carries no committing relation, and its machine is available on the
  handle exactly as one with states is

#### Scenario: An older document is refused by name

- **WHEN** a host mounts a document declaring version 16, version 8 or
  version 2
- **THEN** mounting fails naming that version and version 17, saying to
  export the model again, and nothing is rendered

#### Scenario: A version beyond the one it reads is refused

- **WHEN** a host mounts a document declaring version 18
- **THEN** mounting fails naming that version and version 17

#### Scenario: A document carrying no machine block is refused

- **WHEN** a host mounts a document declaring version 17 with no `machine`
  key
- **THEN** mounting fails saying the document carries no machine, and
  nothing is rendered

#### Scenario: An expression naming `$t` is refused

- **WHEN** a host mounts a document of the one form one of whose operations
  names `$t`
- **THEN** mounting fails naming `$t` and the expression, saying to export
  the model again, and nothing is rendered

### Requirement: The host chooses how fast the machine's time runs

The viewer SHALL present no timeline, no play or pause control, no
scrubber and no toggle for one, for any document: a machine runs from the
moment it is loaded, its time advancing under the requirement "The
machine's time advances every animation frame", and nothing on screen
starts it. The full-screen control is not such a control; where it appears
is stated by "A maker watches the model full screen".

The SPEED SHALL be the one timescale: a positive multiple of real time,
defaulting to 1, by which the wall seconds of each frame are multiplied
into the machine's seconds. The host MAY set the initial speed through the
`speed` mount option, and the handle SHALL expose `speed()` and
`setSpeed(value)`. A non-positive or non-finite speed SHALL be refused
naming the value, and the current speed SHALL be kept; `setSpeed(0)` SHALL
be refused saying that time is stopped by `machine().stop()`. Speed SHALL
survive a document republish and a targeted update. Speed SHALL change how
fast the machine's time passes on the wall, and never what the machine does
over a given span of its own time.

With the chrome presented, the panel SHALL offer the speed on every
machine, over a fixed ladder of multiples of real time from slow motion to
thousands of times real time, a host-set speed outside the ladder being
offered as well, through the path `setSpeed` takes. The panel SHALL present
no readout of elapsed time, and nothing on the panel SHALL stop time.

The export page's `?autoplay=` SHALL be refused by name, the message saying
that a machine runs from the moment it is loaded and that `?t=` states an
instant in elapsed seconds.

The mount options that paced a timeline or a stepped run SHALL each be
refused when the viewer is mounted, by name, before anything is loaded, the
message naming the option and saying what to write: `animation`, saying
that there is no timeline and that a machine runs from the moment it is
loaded; `autoplay`, saying the same and naming `machine().stop()`; `time`,
naming `machine().run(seconds)` on a stopped machine, and the export page's
`?t=` for an instant from rest; and `run` carrying `dt`, `record` or
`autostart`, naming the key: `dt`, saying that there is no step; `record`,
naming what `machine().run(seconds)` answers; `autostart`, saying that a
machine runs from the moment it is loaded. `run` carrying `nudge` or `jog`
SHALL be refused with them, saying that nothing replaces either: the
panel's nudge and jog take the pace the model's own instruction states,
under the requirement "A maker operates the machine on screen". `speed`
SHALL stay.

#### Scenario: There is no play button

- **WHEN** any document is mounted with the chrome presented
- **THEN** no play, pause, step, timeline, scrubber or readout of elapsed
  time appears, the speed ladder is offered, and the machine's time is
  already running

#### Scenario: The panel offers the speed on every machine

- **WHEN** a maker picks 60 on the speed ladder of a machine whose model
  declares no `State`
- **THEN** `speed()` reports 60 and the machine's clock advances sixty
  seconds per wall second, exactly as after `setSpeed(60)`

#### Scenario: A mount option of the timeline is refused

- **WHEN** a host mounts the viewer with `animation: 'external'`,
  `autoplay: false` or `time: 0.5`
- **THEN** mounting fails naming that option and what to write, and nothing
  is loaded

#### Scenario: A mount option of the stepped run is refused

- **WHEN** a host mounts the viewer with `run: {dt: 0.01}` or
  `run: {nudge: {amount: 5}}`
- **THEN** mounting fails naming `run` and the key it carries, saying what
  to write or that nothing replaces it, and nothing is loaded

#### Scenario: The host sets the speed

- **WHEN** a host mounts a document with `speed: 60` and later calls
  `setSpeed(3600)`
- **THEN** the machine's clock advances sixty seconds per wall second, and
  after the call three thousand six hundred, and `speed()` reports each

#### Scenario: Speed zero is refused, naming the stop

- **WHEN** a host calls `setSpeed(0)`
- **THEN** the call fails naming `machine().stop()`, the current speed is
  kept, and time goes on running

#### Scenario: A bad speed is refused

- **WHEN** a host calls `setSpeed(-5)` or `setSpeed(NaN)`
- **THEN** the call fails naming the value and the current speed is kept

#### Scenario: Watching faster is not simulating coarser

- **WHEN** the same signal is sent on two mounts of one document, one at
  speed 1 and one at speed 720
- **THEN** at the same instant of the machine's clock both stand at the same
  bank

#### Scenario: Speed survives a republish

- **WHEN** a host sets a speed and the document is republished in place
- **THEN** `speed()` reports the speed the host set, and the republished
  machine's time runs at it

#### Scenario: Autoplay is refused

- **WHEN** the export page is opened with `?autoplay=1`
- **THEN** it is refused by name, saying the machine runs from the moment
  it is loaded and naming `?t=`

### Requirement: A host operates the machine of every document

The handle's `machine()` SHALL answer the machine of every document the
viewer has loaded, whatever the document's tree declares: nothing a host
reads or calls SHALL depend on what sort of machine a model is. The machine
SHALL answer `identity()`, `clock()` — which names the clock `time` —,
`order()`, `drivers()`, `states()` and `state()`, as it does today;
`signal(name, {to, by, duration})` and `signal(name)` under the
requirements "A host signals the machine's inputs" and "A host signals a
declared instruction by name"; `place(name)` under "A host reads where a
part stands"; `snapshot()`, `restore(snapshot)` and
`reset()` under the requirement "The viewer runs the machine's signals
through time"; and `stop()`, `run()` and `run(seconds)` under "The
machine's time advances every animation frame". The handle SHALL keep
`drivers()`, `instructions()`, `controls()`, `speed()`, `setSpeed()` and
`onMachineChange()`.

A member the one machine removes SHALL still be present and SHALL throw
when it is called, changing nothing, its message naming what was called and
what to write instead:

- on the handle: `run()`, naming `machine()`; `setDriver(id, value)`,
  naming `machine().signal(id, {to: value})`; `driver(id)`, naming
  `machine().state()[id]`; `onDriverChange(fn)`, naming
  `onMachineChange(fn)`; `setTime(t)`, naming `machine().run(seconds)` on a
  stopped machine and the export page's `?t=` for an instant from rest; and
  `trigger(name)`, naming `machine().signal(name)`;
- on the machine: `move(input, ...)`, naming `signal(input, ...)`;
  `trigger(name)`, naming `signal(name)`; `step()`, naming `run(seconds)`;
  `rate(input, r)`, naming a motor written
  in the model with `rate=` and a signal on the input that switches it;
  `clockPlaying()`, saying that nothing replaces it: a machine's time runs
  from the moment it is loaded until the page calls `stop()`;
  `setClockPlaying(playing)`, naming `run()` and `stop()`; and `drawing()`,
  saying that the bank at each frame is the motion and there is no drawn
  transition to wait for.

#### Scenario: A machine with no State has a machine

- **WHEN** a host mounts a document whose model declares drivers and no
  `State`, and calls `machine()`
- **THEN** it receives the machine, whose `identity()` is a string, whose
  `clock()` names `time`, and whose `state()` holds the drivers and the
  clock

#### Scenario: A removed member of the handle names what to write

- **WHEN** a host calls `setDriver('crank', 90)` on a mounted document
- **THEN** the call throws naming `setDriver` and `machine().signal`, and
  the bank, the pose and the model stand as they did

#### Scenario: A removed verb of the machine names what to write

- **WHEN** a host calls `machine().move('crank', {by: 360})`
- **THEN** the call throws naming `move` and `signal`, and nothing moves

#### Scenario: Nothing is drawn to wait for

- **WHEN** a host calls `machine().drawing()`
- **THEN** the call throws saying that the bank at each frame is the motion,
  and nothing changes

#### Scenario: Nothing answers whether time runs

- **WHEN** a host calls `machine().clockPlaying()`
- **THEN** the call throws saying that nothing replaces it and that time
  runs from the moment the machine is loaded until the page stops it, and
  nothing changes

### Requirement: A host reads where a part stands

The machine's `place(name)` SHALL answer, as a number, where the part a
joint moves stands in the bank the machine stands at, `name` being the
joint's qualified name in the model and the number in the joint's own unit,
degrees or millimetres. It SHALL be the place the part is drawn at, whatever
places it: a law, a part after a motor's, a play, a mate. It SHALL be read
from the document's `places` when it is asked for, and SHALL change nothing:
no frame SHALL evaluate a place nothing asked for.

Every other name SHALL be refused, changing nothing: an input or a state
naming `state()`; any other naming the joints nearest to it; and, on a
document that publishes no `places`, saying to export the model again. A
document whose `places` is not a table of expressions and numbers, or holds
an expression naming what the document does not declare, SHALL be refused by
name when it is loaded.

A machine a republish keeps SHALL answer by the new document's `places`,
through a handle the page kept as through a new one. `onMachineChange` SHALL
NOT be notified of a frame in which only a motor moved its parts, which its
own requirement says.

#### Scenario: A gear after a motor

- **WHEN** a host reads the place of a gear driven from a motor's shaft at
  ratio −0.5 while the motor turns
- **THEN** it receives, at each reading, the angle the gear is drawn at then

#### Scenario: An input is no part

- **WHEN** a host calls `machine().place('crank')`, `crank` being an input
- **THEN** the call throws saying to read `machine().state()['crank']`

#### Scenario: A document exported before

- **WHEN** a host asks a document without `places` where a part stands
- **THEN** the call throws saying to export the model again, and the
  document is otherwise shown as any other

### Requirement: A host signals the machine's inputs

The outside world SHALL change a machine's inputs by SIGNALS.
`machine().signal(name, {to, by, duration})` SHALL take exactly one of `to`
and `by`, in the driver's DESIGN units, converted to native units through
the driver table's scale and dtype once, a target whose declared type is a
whole number rounded to the nearest whole number with an exact half taken
to the EVEN one. A signal SHALL start at the instant the machine's clock
stands at when it is sent, from where its input stands then — `by` being
measured from there —, SHALL carry the input straight to its target over
its duration in the machine's seconds, and SHALL stand it exactly at the
target from its end instant on. An input declared a whole number SHALL be
carried the same way, through the values between, fractions included, and
SHALL stand at a whole number where its signal ends: a part it places, and
a relation that reads it while the signal is on its way, read the value it
stands at then. A signal given no duration SHALL take one
second. A signal sends nothing on its own: the input moves only as the
machine's time passes, under the requirement "The machine's time advances
every animation frame". Every signal sent between two runs SHALL take
effect in the next together, and a new signal on an input SHALL replace
the one on its way, from where the input stands at that instant, the
replaced one ending `cancelled`.

A signal SHALL answer a PROMISE of a LIST, one entry `{input, status,
admitted}` per input the signal moved — a list of one for a signal on one
input —, `admitted` being the travel since the signal was sent, in the
input's design units, and `status` one of `active`, `completed`, `blocked`
and `cancelled`: the words the producer's run reports a signal in. Each
entry SHALL also carry `stops`: for an entry that ended `blocked`, every
stop that halted that input in the run that blocked it, each the record a
run reports (`coordinate`, `side`, `bound`, `value`, `time`, `signals`);
for every other entry, an empty list. The
promise SHALL resolve once the signal has ended on every input it moved —
arrived, halted by a stop, or replaced —, so that a page waiting for it
before sending the next never sends two that overlap. A signal replaced
while the machine's time is stopped, or sent and replaced with no run
between, is one no run will list: its promise SHALL answer its input
`cancelled` when it is replaced.

A signal SHALL be refused when it is sent, the call throwing by name and
changing nothing:
both or neither of `to` and `by`; a duration that is negative, not finite
or not a number; a name that is a declared state; the name `time`, saying
that time passes by running and is not signalled; a name nothing declares,
listing the declared inputs and instructions; a signal of duration zero on
an input a part's position reads, naming the input and one such part; and
a signal that would make a level of degree above two with the signals
already on their way, naming the level as it is written and the names it
reads. A signal of duration zero on an input that only triggers events or
only switches a motor SHALL be admitted, and SHALL move first in the next
run, at the standing clock, before the clock moves.

The handle's `drivers()` SHALL answer the `drivers` table's entries
verbatim: id, default, range, unit, dtype and scale. A declared `range`
SHALL NOT clamp a signal: a target past the range is carried verbatim, and
what halts an input is a declared stop.

#### Scenario: A signal is carried as time passes

- **WHEN** a host sends `machine().signal('crank', {by: 360})` on a mounted
  machine whose time runs
- **THEN** the crank moves over the frames of the next second of the
  machine's time, stands exactly 360 degrees further on from that second's
  end, and the promise answers `[{input: 'crank', status: 'completed',
  admitted: 360}]`

#### Scenario: A signal waits while time is stopped

- **WHEN** a host calls `machine().stop()`, then sends a signal on the
  crank, and lets frames pass
- **THEN** the crank stands where it stood until time runs again, and moves
  from then over the signal's duration

#### Scenario: A new signal replaces the one on its way

- **WHEN** a host sends a signal on an input while an earlier signal is
  carrying it
- **THEN** the earlier promise answers its input `cancelled` with the
  travel admitted until then, and the new signal carries the input from
  where it stood when the new one was sent

#### Scenario: A signal replaced while time is stopped is answered at once

- **WHEN** a host calls `machine().stop()`, sends a signal on the crank,
  and sends another on the crank before time runs again
- **THEN** the first promise answers its input `cancelled` when the second
  is sent, and the second carries the crank once time runs

#### Scenario: A whole-number input glides through fractions

- **WHEN** a host stops the machine, signals an input declared a whole
  number from 0 to 10 over one second, and calls `machine().run(0.25)`
- **THEN** `machine().state()` holds that input at 2.5 and a part it places
  stands where 2.5 puts it; and after `machine().run(0.75)` the input
  stands at exactly 10

#### Scenario: A signal a stop halts says how far it got

- **WHEN** a signal carries an input into a declared stop part way
- **THEN** its promise answers the input `blocked` with the travel the
  machine admitted, and no remainder is executed later

#### Scenario: Both a target and a travel are refused

- **WHEN** a host sends `machine().signal('crank', {to: 90, by: 10})`
- **THEN** the call is refused saying exactly one of `to` and `by` is
  given, and nothing changes

#### Scenario: The clock is not signalled

- **WHEN** a host sends `machine().signal('time', {by: 5})`
- **THEN** the call is refused saying that time passes by running, and the
  clock stands where it stood

#### Scenario: A name nothing declares is refused

- **WHEN** a host sends a signal naming `z_axis.motor` on a machine that
  declares `x_axis.motor`, `y_axis.motor` and `x_axis.Home`
- **THEN** the call is refused naming the unknown name and listing the
  declared inputs and instructions, and nothing changes

#### Scenario: A part never moves in zero time

- **WHEN** a host sends a signal of `duration: 0` on an input a dial's
  placement reads
- **THEN** the call is refused naming the input and the dial, and nothing
  changes

#### Scenario: A switch may change at once

- **WHEN** a host sends `machine().signal('enabled', {to: 1, duration: 0})`
  on an input read only by a motor's rate
- **THEN** the signal is admitted, the motor's rate changes at the standing
  instant, and its part stands where it stood at that instant

#### Scenario: A range does not clamp a signal

- **WHEN** a host signals a driver to a value past its declared range, and
  no declared stop is in the way
- **THEN** the driver arrives at that value verbatim and the pose follows
  it

### Requirement: A host signals a declared instruction by name

The handle's `instructions()` SHALL answer the document's instruction
entries verbatim: qualified name, the targets or travels it states in
design units keyed by qualified driver id, and its duration.
`machine().signal(name)` naming a declared instruction SHALL send the
signals the instruction states — each target as a `to`, each travel as a
`by` — together, each over the instruction's declared duration in the
machine's seconds, under the requirement "A host signals the machine's
inputs", and SHALL answer the promise of a list, one entry per input the
instruction moved. An instruction naming several drivers is several
signals sent together.

A named signal SHALL take no `to`, `by` or `duration`: given any of them it
SHALL be refused, saying that the instruction states its own targets and
duration, and nothing changes. An instruction whose duration is zero on an
input a part's position reads SHALL load, and SHALL be refused when it is
signalled with the message a signal of duration zero on that input gets.

#### Scenario: A named signal homes one axis

- **WHEN** a host sends `machine().signal('x_axis.Home')` (target 0.0 mm
  over 2.0 s, driver scale 0.0125 mm/µstep, dtype int)
- **THEN** `x_axis.motor` is carried to exactly 0 native µsteps over two
  seconds of the machine's time, `y_axis.motor` holds, and the promise
  answers one entry for `x_axis.motor`, `completed`

#### Scenario: An instruction naming two drivers answers two entries

- **WHEN** a host signals an instruction that states targets for a shoulder
  and an elbow
- **THEN** both signals start together and arrive together, and the promise
  answers a list of two entries, one per input

#### Scenario: A named signal takes no target, travel or duration

- **WHEN** a host sends `machine().signal('x_axis.Home', {duration: 1})`
- **THEN** the call is refused saying the instruction states its own
  targets and duration, and nothing changes

#### Scenario: A zero-duration instruction on a placed input is refused when signalled

- **WHEN** a document declares an instruction of duration zero on an input
  a part's placement reads, and a host signals it
- **THEN** the document loaded, and the signal is refused naming the input
  and the part, and nothing changes

### Requirement: The viewer runs the machine's signals through time

A document's `machine` block is a compiled machine: a BANK of every
declared driver and every declared state at its published default, the
clock `time` at zero and the memory its motors and plays keep under the
ids the block publishes; a set of committing relations, each naming the
inputs it moves with, the event level it fires on and one law per value it
writes; and its bounds, its motors and its plays.

The viewer SHALL hold that bank, SHALL expose it and the machine's identity
on the machine, and SHALL let time pass as RUNS. A run of a stated number of
seconds SHALL move the clock and every input with a signal on its way
TOGETHER, along a path that is straight in the clock and the moving inputs
between the instants where a signal arrives, where a stop halts one, and
where the memory of a motor or a play is captured. Running SHALL, piece by
piece and without posing anything until it is done:

- examine every committing relation whose level reads a name that moves on
  the piece, and no others;
- locate every crossing of that relation's event level on the piece,
  classifying the level over the names that move on that piece from the
  per-input shapes the document publishes: solving a level straight in
  them by division, cutting a `kinked` level at its own breakpoints before
  solving each sub-piece, and solving a level of degree two by one square
  root per monotone stretch, the piece split at the parabola's vertex;
  merging crossings no further apart than the machine's published crossing
  tolerance;
- land each crossing on the nearest representable value on the FAR side of
  the surface, in the one moving name its level reads or, where it reads
  none, in the clock, deciding membership by reading the level's branch
  there and never by comparing a value to the surface: a square root never
  decides a landing;
- read the branch the path comes from where the path resumes, and never at
  a point between there and the crossing;
- fire a crossing only where the branch RISES between the piece the path
  came from and the landing, and only where the landing lies on the run's
  own path — a landing one representable value beyond the run's end belongs
  to the next run and SHALL NOT fire here, while a run resuming from its own
  landing SHALL fire nothing;
- take the events in the order they HAPPEN IN TIME, treating two relations
  as ONE event exactly when they landed in the same name on the same value,
  and two crossings at one instant landed in different names as two events
  in the order the bank lists those names;
- read, at each event, every firing relation's sources from the bank as it
  stood BEFORE that event with the moving names at the landing, so the
  order of relations at one event is not observable;
- refuse the run naming the value, both relations and the landing when two
  relations write one value at one event;
- write every firing relation's results together, advance to the landing,
  and locate the next event from there, so an event level that reads a
  value the machine just wrote moves with it;
- round a value written to a state whose declared type is a whole number to
  the nearest whole number ONCE, taking an exact half to the EVEN one, and
  apply no scaling to a committed value;
- refuse the run when a law produces a value that is not finite.

A run SHALL NOT be refused for the time it covers, nor for the number of
events that time holds. A run SHALL be refused, as too many events, when
one committing relation fires more events than the machine's published
maximum IN A ROW WITH NO TIME PASSING BETWEEN THEM: each at the instant of
the one before it, or landed in the same name at the same value or at the
next representable value beyond it. Any other event of that relation SHALL
start the row again, and each run SHALL start every row afresh. The
judgement SHALL be made over the events actually located, one by one, and
never over a count estimated from the travel and the spacing of the
surfaces. A signal of duration zero that carries its input across more
surfaces of one relation than that maximum is such a row, its events all
at one instant: the run SHALL be refused naming the input and saying to
give the signal a duration. A refusal for too many events SHALL name the
relation as its author wrote it and the maximum, SHALL say what the machine
does, and SHALL NOT say to split the run.

The run SHALL then pose the tree ONCE from the resulting bank, the pose
judged under the requirement "Final rendered transforms are admitted
atomically". A run the viewer refuses for any reason SHALL leave the bank,
the clock, every signal on its way, the pose and the model exactly as they
stood.

A run SHALL list one entry for every signal on its way at any instant of
it, naming its input, with the travel it admitted since it was sent and its
status. A signal a run has listed and that is replaced after that run SHALL
be listed once more, `cancelled`, by the next run; a signal sent and
replaced with no run between SHALL be listed by no run. The machine SHALL
keep, for each input, no more than the signal on its way and one replaced
signal still to be listed, however many signals are sent between two runs.

The viewer SHALL provide session control over that bank: a SNAPSHOT of
where the machine stands — the bank, the clock and the memory included, and
not the signals on their way —, a RESTORE of one taken against the SAME
machine — refused by name against another, judged by the machine's
published identity — and a RESET to every published default with the clock
at zero. A restore and a reset SHALL end every signal on its way where its
input stands, its promise answering `cancelled`.

#### Scenario: A run commits what the machine writes

- **WHEN** a host signals a machine's crank by one full turn and the
  machine's time passes the signal's second, and the machine commits its
  register at the end of a stroke
- **THEN** the register's new value stands in the bank, the model is posed
  with it, and the crank's signal answers `completed` with the whole turn
  admitted

#### Scenario: Several events on one path fire in time order

- **WHEN** a signal carries an input far enough to cross ten event surfaces
  within one run
- **THEN** ten events are committed in the order the input reaches them,
  each one reading what the events before it wrote

#### Scenario: Two relations landing on one value are one event

- **WHEN** two committing relations of one machine land on exactly the
  same value of the moving input
- **THEN** they are committed as ONE event, and each reads the bank as it
  stood before that event rather than what the other wrote

#### Scenario: Two surfaces one representable value apart are two events

- **WHEN** two committing relations land one representable value apart
- **THEN** they are committed as TWO events in path order, and the second
  reads what the first wrote

#### Scenario: A falling crossing fires nothing

- **WHEN** a run crosses an event surface in the direction that lowers the
  level's branch
- **THEN** no event is committed and nothing is written

#### Scenario: Two writers at one event refuse the run

- **WHEN** two committing relations would write one value at one landing
- **THEN** the run is refused naming that value, both relations as they
  are written in the model, and the landing, and the bank stands where it
  stood

#### Scenario: An integer commit takes an exact half to the even value

- **WHEN** a law lands a whole-number state on an exact half
- **THEN** the value banked is the nearest EVEN whole number, not the one
  a rounding toward positive infinity would give

#### Scenario: A run is refused whole

- **WHEN** a run would produce a value that is not finite, or one relation
  would fire more events in a row with no time passing between them than
  the machine admits
- **THEN** the run is refused naming what happened, and the bank, the
  clock, the signals, the pose and the model are exactly as they were
  before it

#### Scenario: A long run is not refused for its events

- **WHEN** a machine whose shaft a default-on motor turns sixty times a
  second, a committing relation counting each turn, is run for sixty
  seconds in one run
- **THEN** the run commits 3600 events, each at the instant its turn is
  reached, and is not refused

#### Scenario: A relation that fires again as soon as it has fired is refused

- **WHEN** a relation whose level is `crank > mark` writes `mark = crank`,
  and a signal carries the crank on
- **THEN** the run is refused naming that relation and the maximum, saying
  what the machine does and not to split the run, and nothing changes

#### Scenario: A signal of zero duration across too many surfaces is refused

- **WHEN** a signal of `duration: 0` carries a crank across more surfaces of
  one relation than the machine's published maximum
- **THEN** the run is refused naming the crank and saying to give the
  signal a duration, and nothing changes

#### Scenario: Signals sent again and again between two runs

- **WHEN** a host stops the machine, sends the crank a signal of two
  seconds, calls `machine().run(1)`, then sends the crank a thousand
  signals one after another, and calls `machine().run(1)` again
- **THEN** the second run lists two entries for the crank, the first signal
  `cancelled` with the travel it admitted and the last of the thousand on
  its way, and the machine kept one replaced signal between the two runs

#### Scenario: Two signals moving together are met together

- **WHEN** two inputs of one machine are each sent a signal of one second
  before one run of one second, and an event's level reads both
- **THEN** both start at the run's start and arrive at its end, and the
  event is found once, at the instant the two inputs together reach it

#### Scenario: The next event is the one that happens first

- **WHEN** two inputs move together and one relation's crossing lies at a
  smaller fraction of its input's travel but at a later instant than
  another's
- **THEN** the events are committed in the order of their instants

#### Scenario: An event just past where a run resumed is not lost

- **WHEN** a machine counts teeth as `floor(crank / 36)`, and signals carry
  the crank to 251.99999999999997 and then to 254.99999999999997
- **THEN** the event at 252 fires and the teeth stand at 7, as they do when
  the crank is carried to 251 and then to 255

#### Scenario: A bank is restored only onto the machine it was taken from

- **WHEN** a host restores a snapshot taken against a different machine
- **THEN** the restore is refused naming the two identities, and the
  machine stands where it stood

#### Scenario: A restore ends the signals on their way

- **WHEN** a host takes a snapshot, sends a signal, and restores the
  snapshot while the signal is on its way
- **THEN** the bank and the clock stand where the snapshot holds them, and
  the signal's promise answers its input `cancelled`

### Requirement: The machine's time advances every animation frame

Every machine SHALL have a clock: elapsed seconds, banked as `time`,
starting at zero when the document is loaded, that never loop and never run
backwards. A model reads no time: the clock reaches the picture only through
the position of a part a motor turns, under the requirement "A motor turns
a part while its signal is on".

In the `continuous` render mode the machine's time SHALL RUN from the
moment the document is loaded. Every animation frame SHALL run the machine,
under the requirement "The viewer runs the machine's signals through
time", by the wall seconds since the previous frame multiplied by the
speed, so that every event inside a frame is located and fired exactly and
in order and a long frame is simply a long run. The advance one frame may
make SHALL be capped: wall time beyond the cap is LOST rather than made up
in a burst. The cap SHALL be half a second of wall time at the current
speed, so that a host drawing as few as two frames a second keeps the
machine's time at the wall's pace, and only a stall longer than that
loses time. A frame AT REST — no signal on its way and no part a motor turns
moving — SHALL add its seconds to the clock and do nothing else: it SHALL
examine no relation, evaluate no level and no bound, pose nothing and draw
nothing, and the package's own work counters SHALL pin that.

`machine().stop()` SHALL stop time where it stands: frames SHALL then add
nothing to the clock, every signal on its way SHALL wait where its input
stands, and nothing moves. A page that calls `machine().stop()` as soon as
the document is loaded SHALL get the machine at rest, at time zero, no
frame having moved it. `machine().run()` SHALL let time run again from
the instant it stood at. `machine().run(seconds)` on a stopped machine SHALL
let that many seconds pass at once, as one run, and pose and draw the
result once. It SHALL answer, at once and not as a promise, what the
producer's run answers a test, as plain data under the same names:
`origin` and `end`, the run's two instants; `commits`, the events in order;
`stops`; and `signals`, the run's list of the signals on their way. On a
machine whose time is running, `machine().run(seconds)` SHALL be refused,
naming `machine().stop()`, and nothing changes. A run of negative or
non-finite seconds SHALL be refused naming the instant the machine stands
at; `run(0)` SHALL be admitted, the clock not moving and only the signals
of duration zero taking effect.

A run a frame makes that the machine REFUSES SHALL stop time, as
`machine().stop()` does, and SHALL be reported under the requirement "A
request reports its outcome where it was made", rather than the refused run
being made again once per frame.

The export page's `?t=` SHALL state an INSTANT in elapsed seconds: the
viewer SHALL build the machine at rest and run it to that instant with the
signals that are on by default and nothing sent, every event on the way
found, BEFORE the first picture is drawn, so the first picture shows the
machine at that instant, and its time SHALL run on from there. A machine
loaded with no such instant SHALL stand at zero for its first picture.

The clock SHALL be carried by the session verbs like every other banked
value: a snapshot holds the instant, a restore returns to it, and a reset
returns it to zero. In the `on-demand` render mode no frame runs the
machine: it stands stopped from its load, and its time passes only by
`machine().run(seconds)`.

#### Scenario: A motor runs from the moment the machine is loaded

- **WHEN** a document whose model states `on = Driver(default=1)` and
  `on.drives(hand.turn, rate=6)` is mounted and its clock reaches ten
  seconds
- **THEN** the hand stands at 60 degrees, nothing having been sent

#### Scenario: A frame at rest does nothing but add time

- **WHEN** a machine with no signal on its way and no motor turning a part
  is left for any number of animation frames
- **THEN** its clock advances by the frames' wall seconds times the speed,
  the work counters record no relation examined and no level evaluated,
  the rendered tree is not updated, and nothing is drawn

#### Scenario: A long frame loses time rather than firing a burst

- **WHEN** an animation frame arrives after a stall far longer than a frame
- **THEN** the clock advances by at most the capped amount, the events of
  that advance fire normally, and the time beyond the cap is lost

#### Scenario: A slow host keeps the wall's pace

- **WHEN** a host draws four frames a second and a signal of six seconds
  is sent at speed 1
- **THEN** each frame runs the machine by the quarter second since the
  frame before it, and the signal ends six seconds of wall time after it
  was sent, in a quarter of the frames a fast host would draw

#### Scenario: Stopping holds everything

- **WHEN** a host calls `machine().stop()` while a signal is on its way and
  frames go on being drawn
- **THEN** the clock, the input and the bank stand where they stood, and
  after `machine().run()` the signal goes on from there

#### Scenario: A stopped machine runs by a stated span

- **WHEN** a host stops the machine, signals the crank by 360, and calls
  `machine().run(1)`
- **THEN** the crank stands 360 degrees further on, the clock one second
  later, the model is posed once, and time stays stopped

#### Scenario: A run by a stated span answers what happened

- **WHEN** a host stops a machine that counts the crank's turns, signals the
  crank by 360, and calls `machine().run(1)`
- **THEN** the call returns, not a promise, a record whose `origin` and
  `end` are one second apart, whose `commits` holds the turn counted, whose
  `stops` is empty, and whose `signals` lists the crank `completed` with
  360 admitted

#### Scenario: Running by a span is refused while time runs

- **WHEN** a host calls `machine().run(1)` on a machine whose time is
  running
- **THEN** the call is refused naming `machine().stop()`, and the clock,
  the bank and the signals on their way stand where they stood

#### Scenario: A machine stopped as soon as it is loaded stands at rest

- **WHEN** a page calls `machine().stop()` as soon as the document is
  loaded
- **THEN** the machine stands at its declared defaults with the clock at
  zero, no frame having moved it

#### Scenario: Time does not run backwards

- **WHEN** a host calls `machine().run(-1)` on a stopped machine
- **THEN** the call is refused naming the instant the machine stands at,
  and nothing changes

#### Scenario: The first picture shows the stated instant

- **WHEN** the export page of the default-on motor's document is opened
  with `?t=2.5`
- **THEN** the first picture drawn shows the hand at 15 degrees, the clock
  reads 2.5, and time runs on from there

#### Scenario: A refused frame stops time

- **WHEN** the run a frame makes is refused by the machine
- **THEN** time stops, the refusal is reported, the machine stands where the
  previous frame left it, and no further run is made until a host or a
  maker lets time run

### Requirement: A declared stop halts the signals it blocks

A machine publishes one compiled CONSTRAINT per bounded coordinate and
side, each carrying the expression that gives the coordinate its value over
the bank, the bound itself, the level's jump plan, and the classification
of that level in each input that can move it.

At the start of a run the viewer SHALL, for each constraint:

- evaluate the coordinate's own expression over the bank as it stands and
  hold that value under the machine's published reserved name for the
  whole run, so a bound reading its own coordinate reads where it stood
  rather than where it is going;
- read its threshold ONCE, as the greater of zero and the level there, so a
  machine standing OUTSIDE a bound may move as long as it does not go
  further out, and nothing is ever clamped or silently repaired.

Along the run's path the viewer SHALL locate, piece by piece and by the
solving and landing rules events are located by, the earliest point at
which any constraint's level — the bound subtracted from the coordinate's
value on the high side and the reverse on the low — would exceed its
threshold, landing on the nearest representable value that still satisfies
the constraint, deciding membership by EVALUATING the level there and never
by comparing a value to a bound. There every input with a signal on its way
that the constraint's level reads SHALL HALT: it stands at the landing and
its signal ends there, `blocked`, with the travel it admitted. The clock
SHALL go on, every other signal SHALL go on, and the path SHALL continue,
so a later constraint may halt another signal in the same run. A signal
halted at zero travel SHALL end at once, admitted and not refused. Events
SHALL be located on the halted path only. A constraint whose level reads no
name that moves on a piece SHALL NOT be examined on it. The surfaces one
constraint's level crosses along a piece SHALL be bounded by the machine's
published maximum only on a piece along which no time passes; along a piece
along which time passes they SHALL NOT be bounded.

No constraint SHALL ever stop the clock: a declared range is a MECHANICAL
stop, and what it halts is the signals that push into it. A published
constraint whose value, bound, level or per-input classification names the
clock SHALL be refused at load under the requirement "A machine the viewer
cannot execute is refused by name". A declared range the producer judges
where a run ends rather than compiles as a stop — among them a range on a
part a motor turns, directly or through the relations after it — is not a
published constraint, and SHALL halt no signal.

Every constraint met at a halt SHALL be recorded as a STOP naming the
coordinate, the side, what the bound evaluates to there, what the
coordinate is worth there, the instant, and where each halted input stood.
The coordinate SHALL be named as the constraint publishes it: the part's
path of linked names and the joint's, joined by dots, with no rule on its
segments, such as `Column 9.earth_beads-3.travel`. That name labels the
constraint and is never read as a name of an expression.

After the last event and BEFORE the model is posed, the viewer SHALL judge
every constraint again over the bank the run ends at, through the same
expressions and against the same thresholds. A coordinate carried outside
its bound by a COMMIT SHALL refuse the whole run, naming the node, the
joint, the coordinate, the side, the bound and the value, and SHALL leave
the bank, the clock, the pose and the model exactly as they stood.

#### Scenario: An interlock halts a signal short

- **WHEN** a signal asks a machine's crank to turn further than a declared
  stop allows
- **THEN** the crank stands at the stop, its signal answers `blocked` with
  the travel it admitted, the stop is recorded by coordinate and side, and
  only the events on the travelled part of the path fired

#### Scenario: A held part admits nothing and says so

- **WHEN** a signal asks an input to move while an interlock holds it
- **THEN** the signal ends at once, `blocked` with zero travel admitted,
  nothing is committed, the model does not move, and no error is raised

#### Scenario: A machine standing outside a bound may move back

- **WHEN** a machine's bank stands outside a declared bound and a signal
  moves it back towards the bound
- **THEN** the signal is carried, and a signal that would carry it further
  out is halted where it stands

#### Scenario: A bound that reads its own coordinate holds it still

- **WHEN** both bounds of a coordinate read that coordinate's own value,
  and a signal would move it while the machine is off rest
- **THEN** the signal admits no travel at all, and the same signal with the
  machine at rest admits all of it

#### Scenario: A stop never stops time

- **WHEN** two signals are on their way in one run and a declared stop
  halts the first
- **THEN** the first ends `blocked` at the stop, the second goes on and
  arrives, and the clock completes the run

#### Scenario: A commit that carries a coordinate out of range refuses the run

- **WHEN** an event inside a run writes a value that carries a bounded
  coordinate outside its bound
- **THEN** the whole run is refused naming the joint, the coordinate, the
  side and the bound, nothing is committed, and the model is not posed

#### Scenario: A stop on a repeated part is named by its path

- **WHEN** a mounted document's constraint publishes the coordinate
  `Column 9.earth_beads-3.travel`, and a signal carries that bead into its
  stop
- **THEN** the document loaded, and the stop names
  `Column 9.earth_beads-3.travel` and the side

#### Scenario: A path past many surfaces is not refused for them

- **WHEN** a signal of one second asks a crank to travel across more
  surfaces of a bound's level than the machine's published maximum, and
  the bound halts it on the way
- **THEN** the signal is halted where the bound is met, `blocked`, and the
  run is not refused for the surfaces the bound's level crosses

#### Scenario: A stop that follows the clock is refused at load

- **WHEN** a mounted document's compiled constraint reads the clock in the
  value it bounds, in its bound or in the inputs it declares can move it
- **THEN** mounting fails naming that constraint and the clock

### Requirement: The two runtimes agree on the one corpus

The producer publishes ONE conformance corpus: one document of the one form
per machine, embedded verbatim; a script of steps — `signal`, `run`,
`restore` and `reset` —; and, per run, what the producer's run returns —
its two instants, the events it committed with the relations that fired
each, the values written, the instant and where every moving input stood,
the stops it met, and every signal on its way with the travel it admitted
and its status — and the whole bank afterwards; after every step, where each
joint stands; and, for a step the producer refused, the KIND of refusal and the qualified names its message
carries.

The package SHALL carry that corpus as the producer generated it, byte for
byte, its replay test pinning the bytes, and SHALL replay it. Agreement
SHALL be EXACT: every recorded number SHALL be reproduced bit for bit, and
the tolerance compared against SHALL be the one the corpus file itself
states rather than one the reader chooses. A disagreement SHALL be treated
as a defect of this engine, and SHALL NOT be answered by widening a
comparison, editing the fixture or omitting a scenario.

The replay SHALL load and execute EVERY machine of the corpus and EVERY
step of every script, and SHALL compare, per run, everything the corpus
records and the refusals by kind and by name, and SHALL compare, after every
step, where the document's `places` stand each joint with where the producer
held it, with no exception. No step SHALL be departed
from, deferred or passed over: a named signal is replayed exactly as a
signal on an input is, what the instruction MEANS being part of the
contract and not merely that the name was accepted.

A CENSUS of the machines, the steps and the recorded numbers SHALL be
asserted and SHALL be DERIVED from the corpus file itself rather than from a
list maintained by hand, so a corpus regenerated wider or narrower than the
one this build was written against fails loudly here without anyone running
the producer's generator; the census SHALL state that every step is
replayed. A COVERAGE census SHALL refuse, naming what is missing, a corpus
that does not carry each of: two signals moving together; an event landed
in the clock; a halt of one of two signals; a replacement; an event just
past where a run resumed; the next event chosen by when it happens; a
refused signal; a signal of duration zero admitted and one refused;
`run(0)`; a machine with no `State`; a motor read and a motor unread; a
rate gliding through zero; a position and a rate on one relation; a play
chain; a level of degree two; a refused product of degree three; and a run
refused for more events in a row with no time passing between them than
the machine admits.

#### Scenario: The engine reproduces the producer's own numbers

- **WHEN** the corpus is replayed through this package's runtime
- **THEN** every recorded bank value, instant, admitted travel, status,
  landing and written value is reproduced exactly, with no tolerance

#### Scenario: A refusal is matched by kind and by name

- **WHEN** the corpus records a step the producer refused
- **THEN** this engine refuses the same step with the same kind, its
  message carries every qualified name the corpus lists, and the bank
  afterwards is the one the corpus records

#### Scenario: A named signal is replayed like any other step

- **WHEN** the corpus records a named signal, one instruction stating a
  travel and one stating a target
- **THEN** each is replayed step by step, the signals the instruction sends
  are compared field for field against the recorded ones, and the steps
  after it are compared against the bank it left

#### Scenario: A landing one representable value off is caught

- **WHEN** a recorded landing in the clock is moved by one representable
  value
- **THEN** the replay fails, rather than accepting a value within any window

#### Scenario: A regenerated corpus is loud

- **WHEN** a corpus is copied in carrying more machines or more steps than
  this build was written against
- **THEN** the census fails naming the difference, rather than replaying a
  subset in silence

#### Scenario: A narrowed corpus is refused

- **WHEN** the committed corpus is replaced by one carrying no play chain,
  or no motor read by an event
- **THEN** the coverage census fails naming the feature no longer covered

### Requirement: A maker operates the machine on screen

For every document, with the chrome presented, the viewer SHALL present the
focused layer's declared inputs as HANDLES — the sliders, readouts and
editors of the requirement "A maker drives the focused layer's drivers and
instructions on screen" —, its declared states as follow-only READOUTS,
and its declared instructions as BUTTONS.

Every gesture on the panel SHALL send signals, through the path
`machine().signal` takes, so that a signal sent on screen and one sent by a
host are indistinguishable to the machine, to listeners and to readbacks:
a pressed button SHALL send its instruction's named signal; a value
committed in a handle's editor SHALL send one signal on that input TO that
value; and a drag of a handle's slider SHALL send, at each move of the
hand, one signal on that input TO where the thumb is, lasting the time the
hand took for that move in the machine's seconds (its wall seconds times
`speed()`). While a hand holds the thumb the thumb SHALL stay where the
hand put it; released, it SHALL show where the input stands. A thumb moved
with no time of a hand to measure — a click on the track, a key — SHALL
send one signal to where it is over the pace a value typed in the editor
takes. Each gesture SHALL report its outcome under the requirement "A request
reports its outcome where it was made", and a button SHALL indicate for as
long as its signals are on their way.

Every input's handle SHALL offer a NUDGE in each direction and a JOG in each
direction, on every machine. A nudge SHALL send one signal on that input
`by` the amount the panel shows, signed by the direction pressed, over the
pace the model's own instruction states for that input, or over 0.2 s where
it states none, in the machine's seconds. The amount SHALL be editable on
the panel, and editing it SHALL move nothing. Holding a jog SHALL send a
signal toward the end of the input's range in its direction, at the
nudge's pace, and on an input with no range SHALL keep it going at that
pace for as long as the jog is held; releasing the jog SHALL end the signal
where the input stands. One pace per input SHALL serve both the nudge and
the jog. A jog SHALL also end on a cancelled pointer, on lost pointer
capture, on lost window focus, and when the page stops being displayed.

A state SHALL NOT be presented as a handle and SHALL NOT be the source of
any signal; its readout SHALL follow the bank. The machine's clock SHALL
NOT be presented as a handle. A declared range SHALL be presentation only
and SHALL NOT clamp a signal.

The handles and the readouts SHALL show where the machine stands at each
frame: the bank at each frame is the motion a maker watches, and no
transition SHALL be drawn over it. A control a maker is EDITING SHALL NOT be
rewritten while the machine moves its input; every other handle and readout
follows the bank.

The chrome SHALL offer snapshot, restore and reset of the machine's bank,
and the speed under the requirement "The host chooses how fast the
machine's time runs". It SHALL NOT offer a play or pause control, a step, a
transport, a timeline or a readout of elapsed time, and nothing on it SHALL
stop time: the machine runs from the moment it is loaded.

#### Scenario: A maker enters a value and the machine carries it

- **WHEN** a maker commits a new value in a crank's handle
- **THEN** one signal is sent to move that input to that value, the model
  and the handle's reading follow the machine frame by frame as its time
  carries the crank, and the handle reports the travel admitted when the
  signal ends

#### Scenario: A register is read, never driven

- **WHEN** a machine's focused layer declares states
- **THEN** each is shown as a readout following the bank, with no control
  that could move it

#### Scenario: A declared instruction is pressed

- **WHEN** a maker presses a listed instruction
- **THEN** the machine receives that instruction's named signal, exactly as
  from `machine().signal(name)`, the button indicates while its signals are
  on their way, and it reports the outcome when they end

#### Scenario: A dragged slider sends signals

- **WHEN** a maker drags a handle's slider
- **THEN** the machine receives signals on that input, nothing writes the
  input or poses the model except the runs that carry those signals, and the
  model stands where the machine stands at every frame

#### Scenario: The input follows the hand at the hand's own speed

- **WHEN** a maker drags a ranged input's thumb steadily for one second
  with the speed at ×1, and lets go
- **THEN** each move of the thumb sent one signal to where the thumb was,
  lasting the time since the move before it, the input stood close behind
  the thumb throughout and stands where the thumb was let go once the last
  signal has ended

#### Scenario: A held thumb is the hand's

- **WHEN** a maker holds a thumb still while the input is still on its way
  to it
- **THEN** the thumb stays where the hand holds it, the readout shows
  where the input stands, and on release the thumb shows where the input
  stands

#### Scenario: A click on the track glides

- **WHEN** a maker clicks a slider's track away from its thumb
- **THEN** one signal carries the input there over the pace a typed value
  takes, and the model moves through every frame of it

#### Scenario: A field a maker is editing is left alone

- **WHEN** the machine moves an input while the maker's cursor is in that
  handle's own field
- **THEN** that field keeps what the maker typed, while the model, the other
  handles and the readouts follow the bank

#### Scenario: A nudge takes the pace the model states

- **WHEN** a model declares an instruction turning the crank `by` 360 over
  2 s, and a maker sets the crank's nudge amount to 90 and presses the
  forward nudge
- **THEN** one signal is sent on the crank `by` 90 over half a second of the
  machine's time, and at speed 10 it arrives in a twentieth of a second on
  the wall

#### Scenario: A nudge where the model states no pace

- **WHEN** a maker presses the forward nudge of an input no instruction
  states a travel for, its amount at 1
- **THEN** one signal is sent on that input `by` 1 over 0.2 s of the
  machine's time

#### Scenario: A held jog runs toward the end of the range

- **WHEN** a maker holds the forward jog of an input ranged 0 to 100 that
  stands at 20, and releases it before the input arrives
- **THEN** a signal carries the input toward 100 at the nudge's pace, and
  on release the signal ends where the input stands and the input stays
  there

#### Scenario: A jog on an input with no range keeps going

- **WHEN** a maker holds the forward jog of an input that declares no range
- **THEN** the input keeps moving at the nudge's pace for as long as the
  jog is held, and stops where it stands on release

#### Scenario: There is nothing to play

- **WHEN** a maker opens a machine's export with default options
- **THEN** the panel holds handles with their nudges and jogs, readouts,
  instruction buttons, the speed ladder and the snapshot, restore and reset
  controls, and no play, pause, step, timeline or readout of elapsed time

### Requirement: A play follows its source on the one runtime

A machine's `plays` list publishes each backlash pickup a model writes as
`Play(low, high)`: its source, its follower, `low` and `high`, the id of
the memory that holds where the follower was held, and `rest`, where the
follower stands when the machine is built, at which the viewer SHALL start
that memory. The follower's position
SHALL be the expression the document publishes for it over the bank and
that memory, evaluated by the one pose every part takes: between two
captures a signal moves the source one way, so the follower is a plain
formula of the source and of where it was held.

The viewer SHALL capture the held position at every instant at which a
signal on the input its chain starts from starts, is replaced, ends or is
halted, as the producer does, every follower of the chain read before any
is written; a capture is neither an event nor reported. No event writes
what a play reads, its source being an input or the follower of another
play. A
chain of plays, each following the one before it from one driver, SHALL
stay exact, each output moving one way between captures. A snapshot SHALL
carry the held position and a restore SHALL return it.

#### Scenario: Pickup and reversal

- **WHEN** a play follower is collected at either flank and a signal
  reverses its source into the clearance
- **THEN** it follows while pushed, is released at once on reversal, and
  stays exactly where it was held until the opposite flank reaches it

#### Scenario: A three-wheel chain follows in order

- **WHEN** one driver feeds three plays in a linear chain and a signal
  carries the driver forward and back
- **THEN** every follower stands where the one before it leaves it, and the
  bank after one run equals the bank after the same seconds passed in
  several runs

#### Scenario: A snapshot holds where a follower was held

- **WHEN** a host snapshots a machine with a follower held in its
  clearance, moves the source, and restores
- **THEN** the follower stands where it was held when the snapshot was
  taken

### Requirement: A motor turns a part while its signal is on

A machine's `rates` list publishes each relation a model writes with
`rate=`: its sources, its driven coordinate, its position law or none, its
rate law, the ids of the memory it keeps, and, per input that can move it,
its shape. The driven part's position SHALL be the expression the document
publishes for it over the bank, that memory and the clock `time`, evaluated
by the one pose every part takes: the position law, where there is one,
plus what the rate has carried. The part SHALL advance at the rate, in its
units a second, while the rate's sources hold it above zero, SHALL hold
where it stands while the rate is zero, and SHALL resume from there. A part
the model positions from the part a motor turns SHALL follow it through
the relations it states.

The viewer SHALL capture the motor's memory at every instant at which a
signal on one of its sources starts, is replaced, ends or is halted, where
an event writes a value the rate reads, and where a jump of the rate law
changes branch, as the producer does; a capture breaks the run's path, and
is neither an event nor reported. An event reading a part a motor turns
SHALL be located by the rules of "The viewer runs the machine's signals
through time", a rate gliding with a signal making the level one of degree
two.

A motor NOTHING READS SHALL cost nothing beyond the pose of its part: no
relation is examined, no level evaluated and nothing solved for it, however
fast it turns and however many frames pass, and the package's work
counters SHALL pin that. A signal of duration zero on an input read only
by a rate law SHALL be admitted: switching a motor changes its speed, and
not where its part stands.

A switch of a rate law SHALL be located as an event is, and is not
reported. A run in which one switch changes branch more times than the machine's
published maximum in a row with no time passing between the changes — the
part driven against a stop that retreats more slowly than it advances —
SHALL be refused naming the rate relation and the level, changing nothing.
A rate law that switches more times than that over a run whose time holds
the switches SHALL NOT be refused for their number.

#### Scenario: A motor runs while its signal is on

- **WHEN** a machine states `enabled.drives(shaft.turn, rate=6)` with
  `enabled` a driver of range 0 to 1 at `0`, is sent
  `machine().signal('enabled', {to: 1, duration: 0})` and its clock passes
  ten seconds
- **THEN** the shaft stands at 60 degrees

#### Scenario: A motor holds while its signal is off and resumes

- **WHEN** that machine is then sent `machine().signal('enabled', {to: 0,
  duration: 0})`, five seconds pass, and it is sent the signal to 1 again
  and one second passes
- **THEN** the shaft stands at 60 degrees after the five seconds and at 66
  degrees after the last second

#### Scenario: A gear after a motor follows it

- **WHEN** a gear is driven by `ratio=` from a shaft a default-on motor
  turns
- **THEN** at every frame the gear stands at the ratio of where the shaft
  stands

#### Scenario: A motor nothing reads costs nothing

- **WHEN** a motor whose part no event and no bound reads turns for any
  number of frames
- **THEN** the work counters record no relation examined, no level
  evaluated and nothing solved, and the part stands where the rate puts it

#### Scenario: Turns of a motor's part are counted

- **WHEN** a committing relation counts the turns of a part a motor turns
  at a rate a signal makes glide
- **THEN** each turn is committed at the instant the part reaches it, the
  level being solved by its square root and landed on the far side

#### Scenario: A rate that switches often over time is admitted

- **WHEN** a motor's rate law switches at every turn of its own part, and
  the machine is run for ten seconds in one run in which it switches some
  two thousand times
- **THEN** the run is admitted and the part stands where the rate puts it

#### Scenario: A part chasing a slower stop is refused

- **WHEN** a motor's rate law stops its part against a stop that retreats
  more slowly than the part advances, so that the switch changes branch at
  one representable instant after another
- **THEN** the run is refused naming the rate relation and the level, and
  nothing changes

#### Scenario: A snapshot restores a motor exactly

- **WHEN** a host snapshots a machine whose motor is turning, lets time
  pass, and restores
- **THEN** the motor's part and the clock stand exactly where they stood
  when the snapshot was taken

## MODIFIED Requirements

### Requirement: A host updates only what changed

The handle SHALL expose two targeted updates beside `reload()`.
`artifactChanged(path)` SHALL refetch the model file at that document-relative
path and replace the geometry of every node referencing it without adding or
removing nodes. `manifestChanged()` SHALL refetch the document and reconcile the
rendered tree in place, adding and removing nodes and applying changed operations
and colour. Both updates preserve the camera, orbit target, and every node the
document still names; where the republished machine's identity is unchanged
they keep the machine — its bank, its clock and its signals on their way.

#### Scenario: One artifact changes

- **WHEN** a host calls `artifactChanged()` with one model path
- **THEN** only that model is requested and replaced

#### Scenario: The model gains and loses parts

- **WHEN** a document adds one node and removes another, and the host calls
  `manifestChanged()`
- **THEN** the added node is rendered, the removed node and its resources are
  gone, and common nodes keep their meshes

#### Scenario: A placement edit costs no fetch

- **WHEN** a document changes only operations or colour
- **THEN** `manifestChanged()` updates the render without requesting a model

### Requirement: The viewer declares its API version

The package SHALL declare one API version, expose it on every mount handle and
the browser global, and make it readable without executing the bundle. It SHALL
be raised whenever the mount interface or handle changes incompatibly, and when
a capability a host may require is added. The declared version SHALL be 39.
Version 36 is the ONE MACHINE — every document read in its one form,
`machine()` answering on every document, its inputs and instructions moved
by signals and its time running every frame, where a build at the version
before it reads the older forms, refuses the one, and answers the members
this one removes. Version 37 adds, to each entry a signal's promise
answers, the stops that halted a blocked input. Version 38 is the drawing of
figures. Version 39 adds `machine().place(name)`. Each stands on top of every
capability an earlier version declared.

The package SHALL also declare, in the same one place, the document schema
versions this build reads, and SHALL report them beside the API version
wherever the API version is reported. A consumer asking which documents a
viewer reads SHALL be answered with that list rather than having to infer
it from the API version, and a consumer that receives no such list SHALL be
entitled to assume the versions every released viewer reads. This build's
list SHALL hold the one form's version, 17, alone. Reading a document's
controls table or a node's markings list SHALL NOT change that list: both are
additive within the one form, and the API version is the only capability
gate either moves.

#### Scenario: A host checks compatibility before mounting

- **WHEN** a host reads the installed viewer API version
- **THEN** it obtains the package's single declared version without running a
  browser bundle

#### Scenario: A mounted viewer reports its version

- **WHEN** a host inspects a mount handle or the browser global
- **THEN** both report the same declared API version

#### Scenario: A host requires targeted updates

- **WHEN** a host needs `artifactChanged()` and `manifestChanged()`
- **THEN** the declared API version tells it whether they are available

#### Scenario: A host requires camera orientation control

- **WHEN** a host needs to supply an up direction and field of view
- **THEN** the declared API version tells it whether they are available

#### Scenario: A host requires flexible geometry

- **WHEN** a host needs a document's flexible parts rendered
- **THEN** the declared API version tells it whether the capability is
  available

#### Scenario: A host requires documents carrying a bindings table

- **WHEN** a host needs a document's `bindings` table read
- **THEN** the declared API version tells it whether the capability is
  available

#### Scenario: A host requires the published navigation state

- **WHEN** a host needs to read the focused root and the hidden paths, and
  to be told when they change
- **THEN** the declared API version tells it whether the capability is
  available, before it mounts a bundle it cannot build a navigator on

#### Scenario: A host requires the mountable navigator

- **WHEN** a host means to present the package's own assembly navigator
  rather than build one
- **THEN** the declared API version tells it whether the bundle carries
  one, before it mounts a bundle that publishes the navigation state but
  no navigator

#### Scenario: A host requires the inspector layout

- **WHEN** a host means to mount the package's composed inspector —
  sidebar, navigator and viewer in one element — rather than lay those
  parts out itself
- **THEN** the declared API version tells it whether the bundle carries
  one, before it mounts a bundle that carries a navigator and no layout to
  put it in

#### Scenario: A host requires part controls

- **WHEN** a host means to present a machine a maker drives by touching it,
  rather than only from a panel
- **THEN** the declared API version tells it whether this bundle reads a
  document's controls table and binds a pick to it, before it mounts a
  bundle that would show the same document with no affordance at all

#### Scenario: A producer asks which documents this viewer reads

- **WHEN** a producer asks the installed viewer what it reads, before
  publishing a document
- **THEN** it receives the list of document schema versions this build
  renders — the one form's version 17 —, from the same declaration the
  bundle refuses by

#### Scenario: A host requires the markings drawn

- **WHEN** a host means to present a machine whose answer is printed on its
  parts — a calculator's digits, a dial's graduations — rather than a blank
  drum
- **THEN** the declared API version tells it whether this bundle draws a
  document's markings, before it mounts a bundle that would show the same
  document with nothing readable on it

#### Scenario: A host requires the one machine

- **WHEN** a host means to send a machine signals and let its time run,
  whatever the machine's model declares
- **THEN** the declared API version tells it whether this bundle does, before
  it mounts a bundle that would refuse the document's form by name

### Requirement: Client evaluation matches producer numerics

The viewer's expression evaluation — OpenSCAD degree trig, `^` as
exponentiation, the machine's clock `time`, qualified identifiers resolved
through the value map at every segment of the identifier, and binding names
resolved through the document's table —
SHALL match the producer's numeric resolution of the
same expressions to within floating-point rounding, and that agreement
SHALL be enforced by tests against the shipped evaluator module using
producer-computed expected values covering at least: linear and scaled
driver terms, degree-trig chains, `^` terms, sums whose leading term is
negative, expressions mixing `time` with drivers, expressions that are or
contain a binding name, and design-to-native
instruction target conversion for integer dtypes.

`sign` SHALL resolve as the producer's own definition does — which side of
zero its argument is on — including at negative zero, where a runtime's
own sign function does not.

The producer-generated corpus SHALL carry the bindings table its cases
reference, and the tests SHALL resolve a case's expression through that
table exactly as the viewer resolves a document's, so the corpus pins the
table's semantics as well as the functions': an entry naming an earlier
entry, an entry over a driver id as well as over `time`, and an entry
reached from more than one case. A case pinned by an earlier corpus SHALL
keep its key and its expected value.

Agreement SHALL include operator precedence and not only arithmetic. A
unary minus SHALL bind to the term beside it rather than to the rest of
the expression, so a sum whose leading term is negative resolves to that
negative term plus the rest and never to the negation of the whole; and
`^` SHALL bind tighter than a unary minus, as the producer's own
language does.

Agreement SHALL also include the form of the numbers themselves. The
client SHALL read every numeric literal the producer can write, in
particular a literal in exponent notation — which the producer emits
for any magnitude its language prints that way — and SHALL resolve it to
the value those digits name, at any magnitude and without loss from a
floating-point round-trip. A name that merely begins with or contains
the exponent marker SHALL remain a name.

Agreement SHALL hold however evaluation is organized. Sharing a
subexpression between the places that read it, reusing a value already
resolved for the same inputs, and reading a subexpression through a name
the producer published it under, SHALL NOT move a number: a shared
reading, a bound reading and a reading that walked every occurrence
separately SHALL agree exactly, and a
value that is not a number — an unresolved name, or a term that produced no
number — SHALL reach the caller as it does today rather than as a stale or
substituted one.

An expression form the viewer's evaluation cannot support SHALL be refused
when the document is loaded — with the refusals for an unreadable document
version, an unknown flexible technology, an unresolvable bindings table
and an undeclared driver id — naming
the form and quoting the expression, and quoting it in part rather than
whole, since a published expression may be megabytes long. The refusal
SHALL cover every expression the document carries, an operation's, a
flexible node's parameters, a binding's and the machine's alike, so that no
such expression is first met while a frame is being rendered or a run
solved.

#### Scenario: The parity corpus pins the shipped evaluator

- **WHEN** the widget test suite runs the producer-generated parity
  fixture against the shipped evaluator
- **THEN** every expression's client value matches the producer value
  within float rounding, and removing the `^` rewrite makes the suite
  fail

#### Scenario: The corpus pins the bindings table

- **WHEN** the suite runs a corpus whose cases name entries of its
  bindings table, including a case whose whole expression is one name
- **THEN** each value matches the producer value within float rounding,
  and running the same cases without the table installed fails

#### Scenario: A sum whose leading term is negative crosses the boundary

- **WHEN** the corpus carries an expression whose head is a negative
  literal, evaluated at more than one driver setting
- **THEN** the client value matches the producer value at every one of
  them, and a reader that bound the unary minus to the whole sum instead
  would agree at no more than one

#### Scenario: A driver scaled by an exponent-printed factor

- **WHEN** the corpus carries a driver term whose scale is small enough
  that the producer prints it in exponent notation, together with a bare
  tiny literal and a bare large one
- **THEN** the client resolves each to the producer's value, and a reader
  that could not read an exponent literal would fail to parse them at all

#### Scenario: An identifier is not a literal

- **WHEN** an expression names a driver whose id begins with the exponent
  marker, or calls a function whose name contains it
- **THEN** the evaluator reads it as that name and resolves it through
  the driver map or the math context, unchanged

#### Scenario: A shared reading is the same reading

- **WHEN** every expression of the parity corpus is evaluated through the
  sharing evaluation, one input set at a time
- **THEN** each value matches the producer value within float rounding,
  including the degree-trig chains, the `^` terms and the leading negative
  sums

#### Scenario: An unresolved name is still not a number

- **WHEN** an expression names a driver the document does not declare, or
  reaches through one whose value is not a map, and it is evaluated twice
  for the same inputs
- **THEN** both readings produce exactly what the viewer produces today for
  that expression — the same non-number, or the same failure — and neither
  substitutes another node's value

#### Scenario: An unsupported form is refused at load

- **WHEN** a document is loaded whose operation expression, whose flexible
  node's parameter expression, or whose bindings entry carries a form the
  viewer's evaluation does not support, such as an inline function
- **THEN** loading fails naming the form and quoting part of the
  expression, no tree is built for it, a model already standing is left
  standing, and no frame is ever rendered from it

#### Scenario: An identifier of any depth resolves to its value

- **WHEN** an expression names an identifier of three or more segments and
  the viewer holds a value under exactly that identifier
- **THEN** it resolves to that value, as a one- or two-segment identifier
  already does

#### Scenario: The sign of negative zero is the producer's

- **WHEN** an expression applies `sign` to a value that is negative zero
- **THEN** it resolves to what the producer resolves it to

### Requirement: A maker drives the focused layer's drivers and instructions on screen

For every document that declares drivers, the mounted viewer SHALL present
an on-screen control for each driver and each instruction declared at
the focused assembly layer: a button per instruction and a bounded
slider with a passive numeric readout per driver. Clicking or
keyboard-activating that readout SHALL replace it temporarily with a text
editor that carries no native numeric spinner arrows. Control labels SHALL be
the declared identifiers relative to the focused layer. Sliders, passive
readouts, and active editors SHALL present values in design units with the
declared unit, and SHALL follow the input as the machine moves it, at every
frame, except while the maker is actively editing that readout. Enter or focus
loss SHALL commit a non-empty finite numeric entry; Escape or an invalid entry
SHALL leave the driver unchanged and restore the passive readout. A committed
finite numeric entry SHALL send one signal on that driver TO that design-unit
value, including an entry outside the slider's declared range. A driver's
passive readout SHALL show a fixed number of decimal places and SHALL retain
the viewer's prior fixed-width, right-aligned, tabular-number appearance. It
SHALL hold the position of its digits, its sign, and everything laid out beside
it steady as the value changes: reading a value while dragging SHALL not
require following a moving target.
Interacting with a control SHALL send its signals through the path
`machine().signal` takes, so a signal sent on screen and one sent through
the handle are indistinguishable to expressions, listeners, and readbacks.
The declared `range` SHALL bound only the slider's travel, never the
underlying value: a value the machine stands at past the range SHALL survive
intact, with the slider pinned at its end and the numeric readout showing the
true value. Every control SHALL carry an accessible name for assistive tools.
A document declaring no drivers SHALL present none of this chrome.

#### Scenario: A maker homes an axis with a button

- **WHEN** the focused layer declares the instruction `Home` and the
  maker presses the button labelled `Home`
- **THEN** the same named signal is sent as a host's
  `machine().signal` of that qualified instruction, the affected driver's
  slider follows the machine to the target, and the button indicates the
  signal until it ends

#### Scenario: A maker moves a motor with a slider

- **WHEN** the maker drags the slider labelled `motor` on a focused
  axis whose driver declares `unit: ustep` and a millimetre scale
- **THEN** signals are sent on that driver, the readout shows the
  design-unit value the machine stands at with its unit, and
  `machine().state()` reports the corresponding native value

#### Scenario: A maker enters an exact calibration value

- **WHEN** the maker activates a bounded driver's passive numeric readout,
  enters a finite design-unit number and commits the edit
- **THEN** one signal carries the driver to that exact value through the
  same conversion as a host's signal, the slider follows or pins at its
  nearest endpoint, the unit remains visible, and the passive readout
  returns without persistent field chrome or spinner arrows

#### Scenario: A readout holds still while its value moves

- **WHEN** a driver's value passes through values of differing digit counts
  and across zero into negative travel
- **THEN** every passive value is written with the same number of decimal
  places, and neither the change of digit count nor the appearance of
  the minus sign moves the readout's digits or the unit beside them

#### Scenario: A re-pressed button replaces the signal

- **WHEN** the maker presses an instruction's button while its signal is
  still on its way
- **THEN** the new signal replaces the old one, which ends `cancelled`,
  exactly as a host's second signal does

#### Scenario: An out-of-range value is shown honestly

- **WHEN** the machine stands at a driver value past its declared range and
  the maker looks at that driver's control
- **THEN** the slider sits pinned at its nearest end, the passive readout
  shows the actual out-of-range value, and the value is unchanged by the
  chrome

#### Scenario: A driverless document is unchanged

- **WHEN** a document with an empty drivers table is mounted
- **THEN** no driver control, readout, or focus affordance appears and
  the widget presents exactly its pre-existing chrome

### Requirement: The host chooses how driver controls are presented

The host SHALL be able to choose at mount time whether the on-screen
chrome (controls and focus affordance) is presented — one switch over every
document. By default it is presented for documents that declare drivers.
Where the document names its model's own app and the chrome is presented,
the app SHALL be shown in place of that chrome under the `model-app`
capability, and no panel of the viewer's SHALL be drawn; suppressing the
chrome SHALL suppress the app with it. A host that suppresses it SHALL
retain the full machine API — its signals, its session verbs and its time
— unchanged.

The host SHALL be able to choose, **independently of that**, whether the
parts a document's controls table names are touchable. By default they are,
for a document that declares them. A host that suppresses the panel and
keeps the parts touchable SHALL get exactly that, and so SHALL a host that
does the opposite: the two choices gate different pixels and neither gates
an interface. A host that suppresses the part affordance SHALL retain the
listing of the document's controls on the handle, and the full machine API,
unchanged.

#### Scenario: A shop floor builds its own instrument panel

- **WHEN** a host mounts with the driver chrome suppressed
- **THEN** no on-screen driver control or focus affordance appears
  while `drivers()`, `instructions()`, `machine()` and `onMachineChange`
  behave exactly as when the chrome is shown

#### Scenario: A published export shows the controls

- **WHEN** a maker opens a self-contained export of a driver-declaring
  document with default options
- **THEN** the driver chrome is presented

#### Scenario: A host operates the machine from its own panel

- **WHEN** a host mounts a document with the chrome suppressed and signals
  its machine from the handle
- **THEN** no panel appears, while the machine runs and answers the signals
  exactly as it does when the chrome is shown

#### Scenario: A published export runs offline

- **WHEN** a maker opens a self-contained export from a static directory
  and with default options
- **THEN** the panel is presented and the machine runs offline

#### Scenario: A host keeps the dial pressable and builds its own panel

- **WHEN** a host mounts a document carrying controls with the panel
  suppressed and the part affordance left as it is
- **THEN** no panel appears, the parts the table names are still touchable,
  and a press reports its outcome beside the pointer

#### Scenario: A host suppresses the part affordance

- **WHEN** a host mounts a document carrying controls with the part
  affordance suppressed
- **THEN** no part shows a cursor, a highlight or a name, pressing a part
  moves the camera, and the handle still lists the document's controls
  and operates the machine unchanged

#### Scenario: A model's own app is presented in the chrome's place

- **WHEN** a maker opens, with default options, an export of a document
  that names its model's app
- **THEN** the app is shown and no panel or instruction button of the
  viewer's is drawn

#### Scenario: Suppressing the chrome suppresses the app

- **WHEN** a host mounts the same document with the chrome suppressed
- **THEN** neither the app nor any panel is drawn, and the machine API is
  unchanged

### Requirement: A request reports its outcome where it was made

Every signal a maker sends, from the panel or from a part, SHALL report its
outcome at the control that sent it, in the words a signal's promise
answers: completed; blocked, with the travel the machine admitted in the
input's design units and the coordinate that stopped it; cancelled, where a later signal on the same input
replaced it or a restore or a reset ended it; or refused when it was sent,
with the machine's own reason. A blocked signal SHALL NOT leave any
remainder to be executed later. For a signal that moved several inputs the
control SHALL report every entry.

A run the machine refuses as its time passes SHALL be reported across the
panel rather than at one control, carrying the machine's own message —
which names the relation as its author wrote it and the class that stated
it — and the machine's time SHALL stop on it rather than the refused run
being made again. The report SHALL clear when the machine's time next
passes without a refusal.

A signal on an input another signal is already carrying SHALL replace it,
and the replaced one SHALL be reported `cancelled` at the control that sent
it, so a control never appears to be carrying an input it no longer does.

#### Scenario: A blocked signal says how far it got

- **WHEN** a maker's gesture signals an input whose coordinate meets a
  declared stop part way
- **THEN** the control reports the signal blocked, the travel admitted and
  the coordinate that stopped it, and a new gesture sends a fresh signal
  from where the input stands rather than resuming the blocked one

#### Scenario: A page learns what stopped its signal

- **WHEN** a page awaits a signal on an input whose coordinate meets a
  declared stop part way
- **THEN** the entry answered for that input is `blocked` with the travel
  admitted, and its `stops` holds the stop as a run reports it: the
  coordinate that was stopped, the side of its range, what the bound and
  the coordinate were worth there and the instant; an entry that
  completed or was cancelled answers an empty `stops`

#### Scenario: A refused run names what disagreed

- **WHEN** a run is refused because two relations write one value at one
  event
- **THEN** the panel shows the machine's message naming both relations and
  the value, the machine stands where it stood, and its time is stopped

#### Scenario: A second signal on a busy input is answered

- **WHEN** a maker signals an input while an instruction's signal is
  carrying it
- **THEN** the instruction's signal is reported cancelled with the travel
  it admitted, and the maker's signal carries the input from where it stood

### Requirement: The viewer evaluates flexible geometry per frame

The package SHALL bundle the molejo JavaScript evaluator and render a
document's `flexible` nodes: each node's `params` expressions are
evaluated in the same scope as operation expressions (the machine's clock
`time` and the nested driver map), and the resulting values are handed to
the molejo evaluator, which writes vertex data into buffers the viewer
allocates once per node and reuses — vertex count and ordering are declared
by the spec and never change at frame rate, so no reallocation occurs.

Re-evaluation SHALL be bounded the way operation re-evaluation already
is: a flexible node's geometry is recomputed only on frames where a
free variable of one of its `params` expressions changed, and driving
a driver named by no `params` expression SHALL NOT re-evaluate it.

On such a frame the node's geometry SHALL be recomputed only when at
least one of its parameter values differs from the value its present
geometry was computed from, two values being the same only when they
are the same value (`-0` and `0` differ; `NaN` is the same as `NaN`).
When no value differs, the node SHALL keep its vertex data, its bounds
and its buffers as they are: the molejo evaluator is not called and
nothing is uploaded. A node whose geometry is kept SHALL hold exactly
the vertex data the evaluator produces from its spec and its current
parameter values. A node's first evaluation, an evaluation after its
`params` expressions or the document's bindings were replaced, and an
evaluation after the evaluator refused the node SHALL always recompute
its geometry.

A node's parameter values SHALL be, in value and in type, the numbers
that evaluating each of its `params` expressions by itself in the same
scope gives, and reading them SHALL refuse exactly what evaluating them
one by one in the order of their names refuses, with the first such
refusal, before anything of the node is written or forgotten. This
SHALL hold alike when a pose is shown and when it is judged without
being shown. A node SHALL prepare its `params` expressions only when it
reads them for the first time, for the first time after they or the
document's bindings were replaced, and for the first time after the
expression store was reclaimed; any other read SHALL prepare none of
them, and no read SHALL use anything prepared before a reclamation.

A recomputed node's bounding box and bounding sphere SHALL be, number
for number, the ones the bundled three.js computes from its vertex
data, negative zero, infinities and not-a-number included.

The loader SHALL refuse — naming the node and the technology — a
`flexible` node whose `tech` the package cannot evaluate, rather than
rendering a wrong or missing shape.

The binding seam SHALL be pinned by the producer-generated parity
fixture: at least one case evaluates a real flexible document's
parameter expression client-side, feeds it to the bundled molejo
evaluator, and matches the producer's Python-side evaluation of the
same spec and binding within the fixture's tolerance. (Vertex-level
agreement between the two molejo evaluators is molejo's own parity
contract; what this package pins is the expression-to-parameter
binding in front of it.)

#### Scenario: A spring moves in the browser

- **WHEN** a document containing a molejo spring whose `height`
  expression references a declared driver is mounted and a signal moves
  that driver
- **THEN** the spring's geometry re-evaluates into its existing
  buffers on the frames where the driver changed the spring's
  `height`, with vertex count unchanged

#### Scenario: An unrelated driver does not touch the spring

- **WHEN** a driver named by no `params` expression of the spring
  changes
- **THEN** the spring's geometry is not re-evaluated that frame

#### Scenario: A changed input that leaves every value as it was

- **WHEN** an input a spring's `params` expressions read changes and
  every one of the spring's parameter values is the same as the one its
  present geometry was computed from
- **THEN** the spring's geometry is not re-evaluated that frame: the
  evaluator is not called, and its vertex data, bounds and buffers are
  left as they are

#### Scenario: One input reaches two springs and changes only one

- **WHEN** an input read by two springs' `params` expressions changes
  so that one spring's parameter values change and the other's do not
- **THEN** only the first spring's geometry is re-evaluated that frame

#### Scenario: An unknown technology is refused loudly

- **WHEN** a document carries a `flexible` node whose `tech` the
  package cannot evaluate
- **THEN** loading fails naming the node and the technology, and no
  wrong shape is rendered

#### Scenario: The binding parity case pins the seam

- **WHEN** the widget test suite runs the parity fixture's flexible
  binding case against the shipped evaluator and bundled molejo
- **THEN** the client-side parameter value and resulting evaluation
  agree with the producer-computed expectation within the declared
  tolerance

#### Scenario: Parameters read again are not prepared again

- **WHEN** a spring's parameters are read on a later frame, shown or
  judged, while its expressions, the document's bindings and the
  expression store stand
- **THEN** none of its expressions is prepared again, and each value is
  the one evaluating that expression by itself in the same scope gives

#### Scenario: Parameters read after the store was reclaimed

- **WHEN** the expression store is reclaimed between two reads of a
  spring's parameters and other expressions are prepared before the
  second
- **THEN** the second read prepares the spring's expressions once and
  gives the values of its own expressions, never a value of anything
  prepared before the reclamation

#### Scenario: Two parameters that would refuse

- **WHEN** two of a spring's parameter expressions would refuse at a
  pose, shown or judged
- **THEN** the pose refuses with the refusal of the first of them in
  the order of their names, and the spring's vertex data, bounds and
  buffers stand as they were

#### Scenario: A recomputed spring's bounds are three.js's

- **WHEN** a spring's geometry is recomputed, its vertex data finite or
  not
- **THEN** its bounding box and bounding sphere are the numbers three.js
  computes from that vertex data

### Requirement: A repeated subexpression is evaluated once per pass

A published expression may paste the same subexpression many times over —
the producer builds an expression by string concatenation, so a reused value
arrives as its full text again — and one such expression may appear under
many operations of one document. Evaluating the document's expressions for
one set of inputs SHALL cost the number of DISTINCT subexpressions they
contain rather than the length of their text: a subexpression that occurs
more than once in an expression, or in more than one expression, SHALL be
resolved once for that set of inputs, whichever operation, flexible
parameter or caller asks for it.

A pose of a document whose bindings table the flat pass serves SHALL cost
less than that bound where its inputs moved only in part: the subexpressions
the flat pass covers SHALL be computed for a pose only when an input they
read changed since that table's last served pose, and once; the others SHALL
be resolved once per pass as above.

The widget SHALL expose, to its own tests, the number of subexpression
resolutions performed by the recursive evaluation, the number of values
computed by the flat pass, and the number of distinct subexpressions
prepared, so the bound is asserted as work performed and never as elapsed
time; the work a pose performs is the first two together. This is not a
host capability: it SHALL NOT appear on the mount handle, and the viewer API
version SHALL NOT rise for it.

Preparing an expression SHALL NOT retain its parsed form: what the viewer
keeps for a document is its distinct subexpressions, and what it keeps after
its last viewer is disposed of is nothing.

Re-evaluation SHALL stay bounded as it already is — an operation is
re-evaluated only when one of its own free variables changed, the machine's
clock `time` among them, and a free variable is still read from the parsed
expression, with a dotted driver id one name and a called function's name
never a variable.

#### Scenario: A pasted subexpression costs one resolution

- **WHEN** an expression is built by pasting a subexpression into itself
  repeatedly, so that its text holds thousands of nodes over a few dozen
  distinct ones, and it is evaluated for one set of inputs
- **THEN** its value is the value a reader that walked every pasted node
  would return, and the resolutions performed are of the order of the
  distinct subexpressions, not of the pasted text

#### Scenario: One expression under many operations

- **WHEN** several operations of one document carry the same expression and
  the document is evaluated for one set of inputs
- **THEN** the operations after the first perform no further resolutions,
  and every operation's matrix is the one its expressions name

#### Scenario: New inputs are evaluated afresh

- **WHEN** the machine's clock advances and the same operations are
  evaluated again
- **THEN** their distinct subexpressions that read the clock are computed
  again for the new instant, every other one is resolved again unless the
  flat pass serves it, and the values follow the new instant

#### Scenario: A driver nobody names still costs nothing

- **WHEN** a driver moves on a document whose operations do not name it
- **THEN** no operation of that document is re-evaluated because of it

#### Scenario: The parse is not kept

- **WHEN** a document's expressions have been prepared and evaluated
- **THEN** the viewer's retained expression state is of the order of the
  document's distinct subexpressions, and disposing of the last viewer on
  the page leaves none of it

### Requirement: Expression cache pressure does not change a machine

A supported document SHALL load, pose and execute with the same results
regardless of expression-cache reclamation or prior supported documents
loaded on the page. A document whose live expression working set exceeds
the cache's reclamation threshold SHALL NOT fail or evaluate differently
solely because it crosses that threshold. Existing malformed-document
refusals and document-local binding meanings SHALL remain unchanged.

This promise SHALL include a large portable export whose operations
and flexible parameters read a shared ordered binding table. The complete
valid export SHALL mount with its published rigid and flexible geometry,
driver defaults and declared instruction targets; loading SHALL not stall
indefinitely before geometry is requested solely because its valid binding
table exceeds expression-cache headroom. Invalid content in such a document
SHALL still be refused before rendering it, preserving any last good model.

A loaded document's prepared expression graph SHALL be reused across
consecutive operations on the loaded documents — poses, drawn frames and
runs — whatever the size of that graph. Operating
loaded documents SHALL NOT by itself reclaim and reprepare their graphs;
obsolete expression state SHALL be reclaimed where it is created: when a
document is loaded, when a replacement is installed, when a document is
refused, whether at validation or after it, and when any viewer is
disposed, whether or not it is the last. Repeating operations on a loaded
document SHALL NOT add expression state. This reuse SHALL NOT change the
machine's admitted travel, coordinate bank, event records, snapshot/replay
behavior, numerical semantics or refusal behavior.

Whenever no document is being loaded, expression retention SHALL be bounded
by the expression graphs of the currently loaded documents and finite cache
headroom, not by accumulated publication history, refused documents or
disposed viewers. Disposing of the last viewer SHALL release retained
expression state.

#### Scenario: A large operating machine opens

- **WHEN** a supported operating machine's expression working set crosses
  the cache reclamation threshold while its document is loaded
- **THEN** mounting completes and its initial pose and subsequent signal
  and run results match the same machine without cache pressure

#### Scenario: A complete binding-rich printer opens

- **WHEN** the complete supported Voron-2 portable export is opened with
  its ordered bindings, rigid model assets and flexible parts intact
- **THEN** the viewer mounts the full assembly, renders its default pose
  and permits its declared Home, Center and Present targets with the same
  placements and flexible shapes the published expressions describe

#### Scenario: Large invalid content is refused before replacement

- **WHEN** a large document carries an invalid binding or unsupported
  expression, including one reached through an operation or flexible parameter
- **THEN** loading refuses that content by the existing named error, no
  tree is rendered from it, and a last good model remains standing

#### Scenario: Consecutive operations reuse a loaded graph of any size

- **WHEN** a loaded document's prepared expression graph is larger than the
  cache's reclamation threshold and it is posed, drawn or run several times
  in succession
- **THEN** those operations reuse the prepared graph without a cache
  generation change or a repeated binding-table preparation between them,
  and produce the same values, banks and event records as evaluation under
  forced reclamation

#### Scenario: Consecutive runs reuse a fitting graph

- **WHEN** a supported document has a prepared graph within the finite
  cache capacity and is run several consecutive times
- **THEN** those runs reuse the prepared graph without a cache generation
  change between runs and produce the same complete bank and event records
  as evaluation under forced reclamation

#### Scenario: A large document is installed without being prepared again

- **WHEN** a document whose expression graph is larger than the
  reclamation threshold finishes loading and its viewer installs it
- **THEN** its first and later operations reuse the graph its load
  prepared, without preparing its expressions or its binding table again

#### Scenario: Documents of very different size are operated alternately

- **WHEN** two loaded documents, one with a graph larger than the
  reclamation threshold and one small, use the same binding names for
  different expressions and are operated alternately after both have loaded
- **THEN** neither graph is reclaimed between those operations, and each
  document poses and operates according to its own bindings

#### Scenario: Repeated operation adds no expression state

- **WHEN** a loaded document's runs or poses are repeated after they have
  run once
- **THEN** the repetition prepares no expression state that the first run
  did not

#### Scenario: A viewer that is not the last is disposed

- **WHEN** two viewers are mounted on one page, one of them showing a
  document whose expression graph is larger than the reclamation threshold,
  and that viewer is disposed while the other stays mounted
- **THEN** the disposed document's expression state is not retained beyond
  finite cache headroom, and the remaining viewer continues to pose and
  operate according to its own document

#### Scenario: A refused replacement leaves no partial graph behind

- **WHEN** a viewer refuses a replacement document after preparing a large
  part of its expressions, whether the refusal comes from validating its
  expressions or from a later step such as a required asset that fails to
  load, and the last good model is then operated
- **THEN** the refused document's expression state is not retained beyond
  finite cache headroom, and the last good model poses and operates as it
  did before the refusal

#### Scenario: Reclamation happens between operations

- **WHEN** the expression cache is reclaimed after a machine has loaded
  and before it is posed or run again
- **THEN** it produces the same values, stops and signal outcomes as it
  would without that reclamation, never values from another expression

#### Scenario: Documents keep their own binding meanings under pressure

- **WHEN** two mounted documents use the same binding names for different
  expressions and loading or operating either creates cache pressure
- **THEN** each continues to pose and operate according to its own bindings

#### Scenario: Reload history is not retained indefinitely

- **WHEN** a host repeatedly replaces a document with supported documents
  of a bounded working-set size, including a failed replacement
- **THEN** obsolete expression state is reclaimed, the last good model
  continues to operate correctly, and retained expression state does not
  grow with the number of past replacements

#### Scenario: The final viewer is disposed

- **WHEN** the last viewer is disposed after operation under cache pressure
- **THEN** no expression state remains retained by the viewer

### Requirement: A named binding is resolved where it is used

A published document may carry an ordered `bindings` table: named
expressions, published once and referenced by bare name from an
operation's expression, from a flexible leaf's `params`, and from later
entries of the table. The viewer SHALL resolve such a name, wherever it
occurs, to the value of that entry's expression under the same inputs —
the same instant of the machine's clock and the same driver values — as the
expression that named it.

A name SHALL be resolved as a binding BEFORE it is treated as a driver
id, and after the clock `time`. A binding name SHALL therefore never be
reported as an undeclared driver id.

An entry SHALL be evaluated only when something reads it, and SHALL cost
one resolution per evaluation pass however many operations, parameters or
other entries reach it — the bound the viewer already holds for a
repeated subexpression. A pose served by the flat pass MAY also compute an
entry the pose does not read, and only when an input that entry reads
changed; such a computation SHALL NOT throw, SHALL NOT change any value the
viewer computes, and SHALL be counted as the flat pass's work, never as a
resolution. Reading a document's expressions through its table SHALL NOT
move a number: an expression that names an entry SHALL resolve to what the
same expression resolves to with that entry's text written out in its
place.

The table SHALL belong to the document that carries it. Two documents
mounted on one page MAY use the same name for different expressions, and
neither SHALL ever resolve a name to the other's value.

A document that carries no table SHALL render exactly as it does when the
viewer knows nothing of bindings.

#### Scenario: A bound document poses as the flat one it was published from

- **WHEN** two documents describing one machine are mounted — one whose
  operations reference a bindings table, one with every reference written
  out in full — at the same instant and driver values
- **THEN** every operation's matrix is the same in both

#### Scenario: A binding read by many operations costs one resolution

- **WHEN** several operations of one document name the same entry and the
  document is evaluated for one set of inputs
- **THEN** the operations after the first perform no further subexpression
  resolutions, and every operation's matrix is the one its expressions name

#### Scenario: An entry nobody reads costs nothing

- **WHEN** a driver is moved on a document whose table holds entries no
  operation naming that driver reaches
- **THEN** those entries are not resolved, and the flat pass computes none
  of them that does not itself read that driver

#### Scenario: Two documents on one page keep their own names

- **WHEN** two documents are mounted on one page, each declaring an entry
  under the same name but with a different expression, and both are
  evaluated at the same instant and driver values
- **THEN** each renders at the pose its own entry names, and neither reads
  the other's value

#### Scenario: A binding name is not an undeclared driver

- **WHEN** a document declaring an empty `drivers` table carries bindings
  and its operations name them
- **THEN** it loads and renders, because every name its expressions carry
  is the clock `time`, an entry of its table, or a function of the
  expression language

### Requirement: Dependence flows through a binding

Where the viewer bounds work by the inputs an expression reads — deciding
whether an operation is re-evaluated, and whether a flexible leaf's
geometry is recomputed — an expression that names a binding SHALL be
treated as reading every input that binding transitively reads, through as
many entries as the chain runs.

An operation whose whole expression is a binding name resolving through
the table to an expression of the clock `time` SHALL therefore read the
clock: it SHALL be re-evaluated when the clock advances, exactly as it was
when its expression was written out in full. An operation reaching a
declared driver id through a binding SHALL be re-evaluated when that driver
moves, and SHALL NOT be re-evaluated when a driver nothing it reaches names
moves.

What an expression reads SHALL follow the table it is read through. When a
document is republished with a table whose entries read different inputs,
the viewer SHALL answer with the new table's inputs even where the
expressions naming those entries are unchanged — so an operation that comes
to read the clock on a republish is re-evaluated as the clock advances, one
that stops reading it is not, and each is bounded by what it now reads.

#### Scenario: An operation reaching the clock only through its table moves with it

- **WHEN** a document is mounted in which no operation's expression
  mentions `time`, and an operation that moves names an entry that
  resolves through the table to an expression of `time`
- **THEN** advancing the machine's clock moves that operation

#### Scenario: A driver reached through a binding moves the operation

- **WHEN** an entry's expression names a declared driver id, an operation
  names that entry, and the driver moves
- **THEN** that operation is re-evaluated and the model moves to the pose
  the new value names

#### Scenario: A driver reached by nothing still costs nothing

- **WHEN** a driver moves on a document whose operations, and the entries
  they reach, do not name it
- **THEN** no operation of that document is re-evaluated because of it

#### Scenario: A republished table changes what an unchanged expression reads

- **WHEN** a mounted document is republished with its operations unchanged
  — an operation whose whole expression is one entry name — and that
  entry's expression changed from one over `time` to one over a declared
  driver id
- **THEN** the operation moves when that driver moves and no longer moves
  when the machine's clock advances

#### Scenario: A chain of entries carries dependence to its end

- **WHEN** an operation names an entry that names a second entry that
  names `time`
- **THEN** the operation is re-evaluated when the machine's clock advances

### Requirement: A bindings table the viewer cannot resolve is refused by name

A bindings table decides where a machine's parts stand, so a table the
viewer cannot resolve SHALL be refused when the document is loaded —
beside the refusals for an unreadable document version, a flexible
technology or spec it cannot evaluate, an unsupported expression form and
an undeclared driver id — rather than rendering part of a machine from it.
The refusal SHALL name the entry or the name at fault, no tree SHALL be
built from the document, and a model already standing SHALL be left
standing.

The viewer SHALL refuse: a `bindings` value that is not an array of
entries carrying a name and an expression; two entries sharing a name; an
entry whose expression names itself or an entry later in the array; an
entry whose name is also a declared driver id; and a name reached from any
operation, any flexible parameter or any entry that is neither the clock
`time`, nor an entry of the table, nor a declared driver id — the refusal
the viewer already makes for an undeclared driver id, made after the
table's names are known and naming the name as absent from both tables. An
entry whose expression the viewer cannot read SHALL be refused as such an
expression already is.

The viewer SHALL read a `bindings` table whenever the document carries
one.

#### Scenario: A dangling reference is refused

- **WHEN** a document is loaded whose operation names an entry its table
  does not carry
- **THEN** loading fails naming that name, no tree is built, and a model
  already standing is left standing

#### Scenario: A table that names forward is refused

- **WHEN** a document is loaded whose entry names an entry appearing later
  in the array, or names itself
- **THEN** loading fails naming that entry

#### Scenario: Two entries under one name are refused

- **WHEN** a document is loaded whose table carries two entries with the
  same name
- **THEN** loading fails naming that name

#### Scenario: An entry named like a declared driver is refused

- **WHEN** a document is loaded whose entry's name is also a key of its
  `drivers` table
- **THEN** loading fails naming that name rather than resolving one of the
  two and leaving the other unreachable

#### Scenario: A malformed table is refused

- **WHEN** a document is loaded whose `bindings` value is not an array, or
  whose entry carries no name or no expression
- **THEN** loading fails naming the offending entry

#### Scenario: An undeclared driver is still refused

- **WHEN** a document carrying a table is loaded, and one of its
  expressions names an id that is neither an entry of the table nor a key
  of its `drivers` table
- **THEN** loading fails naming that id, as it does for a document with no
  table at all

### Requirement: A committed bank poses the geometry

For every document, the viewer SHALL pose the model from the bank the
machine last committed, by evaluating the document's own expressions with
the bank's identifiers — its drivers, its states, the clock `time` and the
memory its motors and plays keep — available as names, through the same
evaluation the viewer performs for any expression. No second pose path and
no second table of poses SHALL exist, and a flexible part's shape
parameters SHALL follow the bank by the same rule as a rigid part's
placement.

The clock SHALL resolve to the machine's elapsed seconds, which never wrap.
Before any time has passed, the model SHALL be posed at the declared
defaults, the clock standing at zero, the instant the rest pose is defined
at; an instant the export page states with `?t=` is reached by running the
machine from there.

Only the parts whose expressions read a value of the bank that moved SHALL
be re-evaluated, which is the bound the viewer already holds for a driver.

A qualified identifier SHALL resolve at every one of its segments, so an
identifier naming an instance path of any depth resolves to the value
published under it.

#### Scenario: A wheel follows its coordinate

- **WHEN** a run commits a bank in which one driver moved
- **THEN** the part whose placement names that driver is re-posed, parts
  naming only other values keep the matrices they have, and a flexible part
  whose parameter reads it changes shape

#### Scenario: A document opens at its rest pose

- **WHEN** a document is mounted with no initial instant stated and no time
  has passed
- **THEN** every part stands where the declared defaults put it

#### Scenario: A three-segment identifier resolves

- **WHEN** an expression names an identifier of three or more segments,
  such as a driver on a nested assembly
- **THEN** it resolves to that value rather than to nothing, and the pose
  is a number

### Requirement: A maker presses and turns the part itself

For a document carrying a table of controls, the mounted viewer SHALL make
each part that table names touchable, and SHALL leave every other part
exactly as it is today — a surface that moves the camera.

A touchable part SHALL, while the pointer is over it, present a pointer
cursor, a visible change distinguishing it from the parts around it
wherever its material admits one, and the declared display names of every
control that names it. A part the viewer is not currently showing — hidden
through the assembly navigation, or outside the focused subtree — SHALL NOT
be touchable, and a part standing in front of a touchable one SHALL NOT be
reached through.

A **press** — a pointer pressed and released on a touchable part without
travelling beyond a small threshold — SHALL send that part's declared
instruction to the machine as its named signal, and SHALL be
indistinguishable to the machine, to its listeners and to a readback from
pressing that instruction's button on the panel. A press on a part that
declares no instruction SHALL move nothing and report nothing.

A **drag** — a pointer travelling beyond that threshold while engaged on a
touchable part — SHALL send signals on the input the control names, the
gesture read about the joint the control names, in the sense and the units
of the coordinate that joint poses, through the ratio the document
publishes. How those signals follow the hand is not stated by this
requirement.

The part SHALL follow the bank the machine **commits** and never the
pointer: the pointer may run ahead while the machine catches up, and a
machine that will not move does not move.

While a gesture is engaged on a part the camera SHALL NOT move. A gesture
SHALL end on release, on a cancelled pointer, on lost pointer capture, on
lost window focus, and when the page stops being displayed, and on every
one of those the camera SHALL become movable again and the affordance SHALL
be cleared.

The outcome of a signal a gesture sent SHALL be reported where it was
made — beside the pointer — and at the panel's control for the same
instruction or input, through the one path every other signal is reported
by, in the same words.

Nothing in either gesture SHALL write a value of the bank, pose a part, or
move anything except by a signal the machine runs.

Every control a part carries SHALL also be reachable from the panel — a
declared instruction has a button there and a declared input has a handle —
so the affordance adds a way to ask and never the only way.

#### Scenario: A press advances the dial

- **WHEN** a maker presses a part the document declares a button on
- **THEN** the machine receives that instruction's named signal, the
  machine moves exactly as it moves when the panel's button for it is
  pressed, and the outcome is reported beside the pointer and on that button

#### Scenario: A part nothing declares still moves the camera

- **WHEN** a maker presses and drags a part the table does not name
- **THEN** the camera orbits exactly as it did before the viewer read
  controls, and no signal reaches the machine

#### Scenario: A part the navigator is not showing is not touchable

- **WHEN** a maker hides a touchable part, or focuses a subtree that does
  not contain it, and then presses where it stood
- **THEN** nothing is pressed, no signal reaches the machine, and the
  camera orbits instead

#### Scenario: A part in front is not pressed through

- **WHEN** a touchable part stands behind another part the maker presses
- **THEN** the front part is what was pressed, which declares no control,
  so no signal reaches the machine

#### Scenario: A drag sends signals on the control's input

- **WHEN** a maker drags a dial whose control names an input
- **THEN** the machine receives signals on that input, and nothing else
  moves the dial

#### Scenario: A gesture ends on every side an interaction can

- **WHEN** a maker drags a part and then releases, has the pointer
  cancelled, loses pointer capture, moves focus out of the window, or
  leaves the page
- **THEN** in every one of those cases the gesture ends, the camera becomes
  movable again, and nothing new is signalled

#### Scenario: The pointer never poses the part

- **WHEN** a maker drags a dial faster than the machine carries it
- **THEN** the part stands where the machine's bank puts it at every frame,
  and reaches a position only as the machine's time carries it there

### Requirement: A host reads the controls a document's parts carry

The mount handle SHALL expose the controls the loaded document declares.
For each it SHALL report the declared display name, the kind, the part and
the joint as node-name paths, the instruction it signals or the input it
signals with the published ratio, the coordinate it turns about, where the
part stands on screen at that moment, and a point at which a press reaches
that control at that moment — or nothing for either where the part is not
visible, is wholly off screen, or is reached at no point.

Positions SHALL be reported in the same coordinates and the same units as
the rectangles the host's own document elements report, so a host or a test
may act on them without converting.

The listing SHALL be answered for a document that declares no control, as
an empty listing, and SHALL be answered whether or not the affordance is
presented — what a presentation choice gates is the pixels and the pointer,
never the interface.

#### Scenario: A host labels the parts itself

- **WHEN** a host asks the handle for the document's controls and draws its
  own label beside each reported position
- **THEN** the labels stand over the parts, and move with them as the
  camera moves

#### Scenario: A test presses where the viewer says

- **WHEN** a test asks for the controls and sends a real pointer press to
  the point reported for one
- **THEN** that control's signal reaches the machine

#### Scenario: A part that is not shown reports no position

- **WHEN** a host asks for the controls while one control's part is hidden
- **THEN** that control is still listed, with its declaration intact and no
  position and no point

#### Scenario: A document declaring no control answers plainly

- **WHEN** a host asks a document that carries no controls
- **THEN** it receives an empty listing rather than an error or an absent
  operation

### Requirement: A controls table the viewer cannot resolve is refused by name

A document whose controls table the viewer cannot resolve SHALL be refused
when it is loaded, naming the document, the control and what is wrong,
before anything is rendered — the surface an undeclared driver id, an
unreadable bindings table and an inexecutable machine already stand on. A
document is refused when:

- the table, or an entry in it, is not of the published shape, or an
  entry's kind is neither a press nor a turn;
- an entry's part or joint does not name exactly one node of that
  document's own tree, or the joint is not that part or one of its
  ancestors;
- an entry names an instruction its document's instruction table does not
  declare, an input its drivers table does not declare, or a coordinate its
  document does not publish — each refusal naming what the document does
  declare;
- a turn's published ratio is missing, not a finite number, or zero, which
  would make the gesture meaningless;
- an entry's axis or origin is not three finite numbers, or its axis has no
  direction;
- the joint the entry names is not posed by the control's own input as
  the LEADING run of its own operations — zero or more translations and
  then exactly one rotation, or for a slide the translation along its
  axis, which that input moves by the ratio the entry publishes
  (`per_unit`) WHERE THE MACHINE RESTS, as the producer measures it; a
  button's joint, whose entry publishes no ratio, a placement something in
  the machine moves — which are the shapes the producer's joint placement
  publishes: the rotation alone, or a translation, the rotation and the
  translation back for a joint placed off its node's origin — the reading
  the gesture's geometry depends on. A placement SHALL NOT be refused for
  standing away from zero, for following a law that curves, or for being
  moved by another input, a state or a motor besides; nor for a law that
  jumps where the machine rests, as `(-crank) % 360` does at zero, where
  either way the input travels moves it by that ratio;
- two controls of the same kind name the same part and do not have distinct
  selected turn joints, so a gesture without a named handle would have two
  meanings and the viewer would have to choose; in particular two turns on
  the same part selecting the same joint SHALL be refused even if their
  names, inputs or coordinates differ.

Two valid turns naming one visible part but distinct selected joint paths
SHALL both load. Their separate named handles SHALL each signal only their
own declared input and measure about their own declared joint. A drag on
the shared body without selecting a handle SHALL signal neither turn.
This allowance SHALL NOT weaken any path, operation-span, coordinate,
domain or instruction validation above.

A document that carries no controls table SHALL load, pose, run and be
signalled exactly as it did before the viewer could read one.

#### Scenario: A part posed by more than a multiple of one input is read

- **WHEN** a document's turn moves a lever a curved law poses, which stands
  turned at rest, its slide a table two inputs move, and its buttons parts
  a state moves and a motor turns, each entry as the framework exports it
- **THEN** the document loads and each control is offered

#### Scenario: A part that does not resolve is named

- **WHEN** a document's control names a part its own tree does not contain
- **THEN** mounting fails naming the document, the control and the path,
  and nothing is rendered

#### Scenario: An instruction the document does not declare is named

- **WHEN** a document's press control names an instruction absent from its
  instruction table
- **THEN** mounting fails naming the control, the instruction and the
  instructions the document does declare

#### Scenario: A ratio of zero is refused

- **WHEN** a document's turn control publishes a ratio of zero
- **THEN** mounting fails saying the gesture has no meaning, rather than
  presenting a part that cannot be turned

#### Scenario: A joint that does not pose the coordinate is refused

- **WHEN** a document's control names a joint whose own operations do not
  begin with that coordinate's rotation, or with translations and then
  that rotation
- **THEN** mounting fails naming the control, the joint and what the joint
  is posed by, rather than turning the part about a line derived from it

#### Scenario: A joint placed off its node's origin is accepted

- **WHEN** a document's control names a joint whose operations are a
  translation, the rotation over the coordinate, and the translation back,
  and whose entry publishes the point it turns about as `origin`
- **THEN** mounting succeeds, and a drag on the part is measured about the
  line through the world image of `origin` along the world image of `axis`
  — the same line the joint's own placement turns the part about

#### Scenario: Distinct selected turn joints have distinct handles

- **WHEN** two valid turn controls name one part and select different joint
  paths, one of them an ancestor of the other
- **THEN** mounting succeeds and both named handles are reachable; a drag
  on either handle signals only its declared input about its own selected
  joint, while a drag on the undecided body signals neither

#### Scenario: Crossing the selected handle does not choose the part behind it

- **WHEN** a maker moves the pointer from a two-turn part onto either of
  its named handles while another controlled part lies behind the handle
- **THEN** that handle remains present and selected through pointerdown,
  and its gesture signals only its declared input; moving back to the
  canvas restores ordinary nearest-visible-part hover

#### Scenario: Same selected turn joint remains ambiguous

- **WHEN** two turn controls name one part and select the same joint, even
  with different display names, inputs, coordinates or operation spans
- **THEN** mounting fails naming both declarations and their shared part
  and joint; it does not silently choose one

#### Scenario: A machine with no State carries controls

- **WHEN** a document whose model declares drivers and no `State` carries a
  controls table
- **THEN** it loads, and its parts are touchable and signal its machine as
  any other document's are

#### Scenario: A document with no controls is untouched

- **WHEN** a document carrying no controls table is mounted
- **THEN** it loads, poses, runs and is signalled exactly as it was before
  this capability existed, and its parts move the camera

### Requirement: A declared bound may read other coordinates

A bound the document publishes MAY read, beside the bounded coordinate's
own identifier, other values of the machine's bank. The viewer SHALL read
such a bound as a CONSTRAINT between the bounded coordinate and what it
reads, and SHALL derive what it needs to execute one WHEN THE DOCUMENT IS
LOADED, from what the document already publishes — the producer publishes
no further table for it.

For each side of each bound whose expression names a value other than the
bounded coordinate, the viewer SHALL derive its READS: the free names of
that expression, CLOSED OVER the document's own bindings table, minus the
bounded coordinate's own identifier. A bound whose expression reaches a
coordinate only through a shared subexpression SHALL read that coordinate,
exactly as one naming it directly does; a bound whose expression never
names the bounded coordinate is well formed, because the test is
containment and not equality. What the constraint's level reads SHALL be
judged against the names moving on each piece of a run's path, under the
requirement "A declared stop halts the signals it blocks", so that a signal
moving any value the constraint reads is halted where the constraint is
met.

The reads SHALL NOT be published in the document, and the viewer SHALL NOT
require them to be: they are a projection of the expressions and the
bindings table the document already carries.

#### Scenario: A bound reaching a coordinate through a shared subexpression reads it

- **WHEN** a loaded document's bound names only entries of the bindings
  table, and those entries resolve to other values of the bank
- **THEN** the bound's reads are those values, and a run in which a signal
  moves one of them is measured along the run's path rather than against a
  number taken at its start

#### Scenario: A bound read by nothing that moves is not examined

- **WHEN** a run's signals move no value a bound's level reads
- **THEN** that bound is not examined on the run's path, and the run's
  result is what it is without it

#### Scenario: A signal on a value a bound reads is halted

- **WHEN** a signal moves a value a bound on another coordinate reads, far
  enough to meet that bound
- **THEN** the signal is halted where the bound is met, `blocked`, and the
  bounded coordinate stands within its bound

### Requirement: The viewer draws the markings a part carries

The viewer SHALL draw every marking a rigid node of the published document
carries, one per entry of that node's markings list, each from the artifact the
entry names and in the colour the entry declares. A marking SHALL be drawn in
its part's own place, moving with the part under every pose and every bank
the machine stands at, with no placement supplied by the viewer: the artifact
holds the artwork's surface in the part's own frame, and the part's own
operations place it.

A marking SHALL be drawn OVER the surface it lies on, from every viewing
distance and angle at which the part itself is drawn, and SHALL NOT be broken
up by the surface it marks. The bias that achieves this is the viewer's own
rendering constant and SHALL NOT be presented as, or derived from, anything the
document states about where the part's surface is. A marking whose artwork is
open on both sides SHALL be drawn from either side.

A node that carries no markings SHALL be drawn exactly as it is drawn when its
document carries no marking at all: the same geometry, the same material and
the same scene contents, nothing being added to it for markings. A document
whose nodes carry no markings SHALL be rendered, read back and photographed
identically to the same document carrying no markings key.

The viewer SHALL draw markings on every document it reads: the markings list
is additive to the document and is gated on nothing else.

#### Scenario: A part's markings are drawn in their own colours

- **WHEN** a document is mounted whose part carries two markings declaring
  different colours
- **THEN** both are drawn on that part, each in the colour its own entry
  declares, and the part is drawn in the colour it declares

#### Scenario: A marking goes where its part goes

- **WHEN** a signal or a motor moves a part that carries a marking
- **THEN** the marking moves with it, arriving in the same place on the part's
  surface it started on, without the viewer computing any placement for it

#### Scenario: A marking is visible over the surface it marks

- **WHEN** a marked part is photographed from a viewpoint that sees the marked
  surface
- **THEN** the marking's colour is what is seen where the marking is, and the
  part's is what is seen where it is not

#### Scenario: A marking on a colourless part

- **WHEN** a document is mounted whose marked part inherits no colour
- **THEN** the part renders with the normal-based material and its marking
  renders in its own declared colour

#### Scenario: An unmarked document is untouched

- **WHEN** a document whose parts carry no markings is mounted
- **THEN** it renders exactly the picture this viewer renders of the same
  document carrying no markings key, and its scene contains nothing a
  marking would have added

### Requirement: A markings list the viewer cannot read is refused by name

The viewer SHALL refuse a document whose markings it cannot read, before
anything is rendered, naming the document, the node and the marking at fault and
what is wrong with it — the same refusal surface an unresolvable bindings table,
an inexecutable machine and an unresolvable controls table already stand on. It
SHALL refuse a markings value that is not a list; an entry that is not an
object, or whose name or artifact reference is not a non-empty string, or whose
colour is not a six-digit hexadecimal colour; two markings of one node declaring
the same name; and a markings list on a node that is not rigid.

The viewer SHALL NOT draw a document's markings in part: a marking it cannot
read is a fault in the document that produced it, and rendering the rest would
present an incomplete marking as the machine's own answer.

A node carrying no markings key SHALL reach exactly the validation it reached
before this viewer could read one.

#### Scenario: A marking without a colour

- **WHEN** a document carries a marking whose entry declares no colour, or one
  that is not a six-digit hexadecimal colour
- **THEN** the document is refused naming it, before anything is rendered

#### Scenario: A marking without an artifact

- **WHEN** a document carries a marking whose entry names no artifact
- **THEN** the document is refused naming the node and the marking, and no
  geometry is fetched

#### Scenario: Two markings of one part share a name

- **WHEN** a node's markings list declares the same name twice
- **THEN** the document is refused naming the node and the repeated name

#### Scenario: A marking on a node that is not rigid

- **WHEN** a markings list appears on a node that carries children or a
  flexible spec
- **THEN** the document is refused naming that node

#### Scenario: A document with no markings is validated as before

- **WHEN** a document whose nodes carry no markings key is mounted
- **THEN** it is accepted or refused exactly as it was before this viewer could
  read a markings list

### Requirement: A piecewise-affine quantity is cut at its own kinks

Following a quantity along a piece of a run's path, the viewer SHALL
determine it from the piece's two endpoint values where it is AFFINE in the
names that move on the piece. The producer publishes, per input that can
move a committing relation's level or a bound's, the SHAPE of that quantity
in it — `constant`, `affine` or `kinked` —, and the viewer SHALL classify a
quantity over the names moving together on a piece from those per-input
shapes, deriving it at load, nothing further being published for it.

A quantity built over the CONTINUOUS SELECTIONS of the expression
vocabulary — `abs`, `min` and `max`, each of which returns one of its
operands exactly and is continuous where the operands meet — is PIECEWISE
AFFINE: affine on each stretch between the points where it changes which
operand it returns, and published `kinked`. The viewer SHALL solve such a
quantity on those stretches rather than over the whole piece. No document
version and no viewer API version moves for it, and nothing an author
writes, no host call, no option and no tolerance selects it.

**A kink's own breakpoints SHALL be SOLVED, never sampled.** A continuous
selection has a level quantity of its own — the argument of `abs`, and
the difference of the two operands of `min` and `max` — whose single
surface, at zero, is where it changes which operand it returns. Over a
piece those breakpoints SHALL be located by taking the kinks in the
expression's own postorder, so that a kink nested inside another's level
is cut first; by evaluating each kink's level at the two ends of each
sub-interval the earlier kinks have already produced, where that level is
affine in the fraction and its zero is therefore one division; by keeping
only a zero that lies strictly inside its sub-interval and strictly
between the two end values; and by folding the result into the
sub-division under the SAME crossing tolerance two crossings are folded
under. No sampling, no bisection and NO FURTHER TOLERANCE SHALL be
introduced. A level that does not move over a sub-interval reaches
nothing inside it.

**A kink breakpoint SHALL NOT be a crossing.** The quantity is continuous
there. A breakpoint SHALL NOT be committed as an event, SHALL NOT place a
value at the far side of a surface, and SHALL NOT count toward the
published crossing maximum. It exists only as a sub-division inside a
solve.

**A stop SHALL be solved on a kinked level.** Where a bounded coordinate's
expression over the bank is piecewise affine in what moves, the point of
the piece at which it reaches a declared bound SHALL be located by
bracketing the bound between two consecutive breakpoints and dividing, and
not by sampling. Where the constraint's level carries a jump plan, the
breakpoints are the union of that plan's own partition and the expression's
kinks, the kinks located inside each piece of the partition with that
piece's branch readings substituted, because a branch placeholder is
constant only within its own piece. Where a kinked level reaches no kink
over a piece, there are no breakpoints, the path IS affine over the whole
piece, and the single division SHALL be taken exactly as it is for an
affine level.

A quantity published `affine` SHALL be solved over the whole piece by one
division, and a machine none of whose quantities is published `kinked`
SHALL compute no breakpoint.

#### Scenario: A stop on a kinked level with no jump plan is solved

- **WHEN** a bounded coordinate's expression carries no jump node at all,
  clamps a driver into a window, a declared bound lies on the sloped piece
  and the run's path starts on the flat one
- **THEN** the halt is located at the point the bracketing division gives
  over the piece the bound lies in, which is the producer's own recorded
  landing, and not at the point a single division over the whole piece
  would give

#### Scenario: A kinked level's crossing is solved rather than searched

- **WHEN** a committing relation's level is built over a continuous
  selection and the run's path crosses one of its surfaces
- **THEN** the crossing is located by solving on the sub-interval between
  the level's own kinks, and the surface lying exactly on an interior
  breakpoint is located once and not twice

#### Scenario: A kink breakpoint is not an event

- **WHEN** a run's path passes a breakpoint of a kinked quantity
- **THEN** no event is committed there, no value is placed at a far side,
  and the breakpoint counts toward no published limit

#### Scenario: A machine with no kink pays nothing

- **WHEN** a machine none of whose quantities is published `kinked` is run
- **THEN** no breakpoint is computed, and every value it commits is the one
  a single division over each piece gives

#### Scenario: The classification is the published one

- **WHEN** the levels of a document's committing relations and bounds are
  classified over the names moving on each piece of a run
- **THEN** each classification is derived from the per-input shapes the
  document publishes, and the landings it leads to are the producer's in
  the one corpus

### Requirement: A machine the viewer cannot execute is refused by name

A document this viewer cannot execute SHALL be refused rather than
rendered in part, and the refusal SHALL name what the document carries.

The viewer SHALL refuse at load, naming the offending key and value: a
document of the one form carrying no `machine` block; a `machine` block
missing any of its published keys, or carrying one of the wrong type, or
whose clock is not `time`; a committing relation whose event level names a
primitive this viewer does not implement, whose shapes name a
classification it does not implement, or whose laws do not align with the
values it writes; a compiled constraint missing a published key, naming a
side that is neither low nor high, carrying a jump plan or a classification
this viewer does not implement, or naming the machine's CLOCK anywhere in
what it bounds or what can move it; a motor entry missing a published key
or naming a source, a driven coordinate or a memory id the document does
not declare; a play entry malformed under the requirement "A malformed play
is refused before execution"; a states table that is not a table of
declarations, or one whose names collide with the declared drivers or with
the machine's clock; an expression naming an identifier neither table nor
the machine's own published names declare.

It SHALL refuse at load, in the same place and by the same naming, an
INSTRUCTION this viewer could not signal: one stating neither a travel nor
a target or both, one naming no driver, one naming something the drivers
table does not declare — a state, the machine's clock, or a name nothing
declares — or one whose duration is not a finite number of seconds at or
above zero. A producer's own compile refuses each of these before a
document exists, so a document carrying one is a document this viewer
cannot trust to say what a press means, and every instruction a loaded
document carries is one a maker may press. An instruction naming several
drivers SHALL load: its named signal is several signals sent together.

The viewer SHALL refuse a SIGNAL when it is sent, leaving the document
loaded and the model posed, under the requirements "A host signals the
machine's inputs" and "A host signals a declared instruction by name", and
SHALL refuse a member the one machine removes under the requirement "A host
operates the machine of every document".

#### Scenario: A malformed machine is refused by name

- **WHEN** a mounted document's `machine` block carries a relation whose
  event level names a primitive this viewer does not implement
- **THEN** mounting fails naming that relation as it is written in the
  model and the primitive, rather than executing a machine it does not
  understand

#### Scenario: An instruction this viewer could not signal is refused at load

- **WHEN** a mounted document declares an instruction naming a state, or
  one naming the clock
- **THEN** mounting fails naming that instruction and what it names, rather
  than listing a button whose meaning the viewer would have to guess

#### Scenario: An instruction naming two drivers loads

- **WHEN** a mounted document declares an instruction stating targets for
  two drivers
- **THEN** the document loads and the instruction is listed and may be
  signalled

#### Scenario: A signal of a name nothing declares is refused

- **WHEN** a host sends a named signal the document does not carry
- **THEN** the call is refused listing the declared inputs and instruction
  names, the document stays loaded, and the model stays posed at the bank
  it showed

#### Scenario: A removed verb is refused naming what to write

- **WHEN** a host asks the machine to step, or to run at a rate
- **THEN** the call is refused naming what was asked and what to write
  instead, and nothing about the machine changes

### Requirement: On-screen machine controls leave the machine visible

The viewer's on-screen control panel SHALL occupy a bounded rail at one side
of the viewer rather than widening over most of the model. On an ordinary
wide pane the rail SHALL prefer approximately thirty percent of the pane,
SHALL have a finite maximum width, and SHALL leave the rest of the pane
directly visible and usable. On a pane too narrow for that proportion to
remain operable, the rail MAY use a larger proportion but SHALL never exceed
the pane.

A panel taller than the viewer SHALL scroll internally. Every input,
instruction, state readout and outcome the applicable requirements present
SHALL remain reachable; compacting the panel SHALL NOT suppress an
operation or change the signal it sends.

#### Scenario: A large machine leaves room to use the model

- **WHEN** a machine with dozens of handles and readouts is mounted in
  a normal desktop viewer
- **THEN** its chrome occupies a bounded side rail, the majority of the viewer
  remains available to see and manipulate the model, and controls beyond the
  rail's height are reached by scrolling the rail rather than the page

#### Scenario: A narrow host keeps the controls operable

- **WHEN** the same machine is mounted in a pane narrower than the rail's
  preferred desktop width
- **THEN** the rail stays within the pane and its controls wrap rather than
  being clipped or extending the page

### Requirement: The loader accepts current and legacy product formats

The viewer SHALL accept `format: "machinome-export"` as the current document
identity and `format: "solid-node-export"` as the legacy identity of committed
solid-node 0.6 and earlier artifacts. Format compatibility SHALL NOT change a
document's numerical schema version or the behavior associated with that
version. Any other format SHALL be refused by name.

#### Scenario: A Machinome document is mounted

- **WHEN** the document declares `format: "machinome-export"`
- **THEN** it loads according to its existing numerical version contract

#### Scenario: A committed 0.6 document is mounted

- **WHEN** the document declares `format: "solid-node-export"`
- **THEN** its format is accepted and its numerical version decides it: a
  version other than the one form's is refused by name, saying to export
  the model again

#### Scenario: An unrelated document is mounted

- **WHEN** its format is neither current nor legacy
- **THEN** mounting fails naming the unsupported format

### Requirement: A malformed play is refused before execution

The loader SHALL refuse a play entry of the `machine` block unless its
source and follower ids, its finite ordered offsets `low < high`, its memory
id, its initial held position, its single writer, its driver-rooted linear
chain and the absence of play fan-out match the producer contract. Refusal
SHALL name the play and the violated field or relationship and create no
machine.

#### Scenario: A play entry has the wrong shape

- **WHEN** its source or follower id is undeclared, its memory id is
  missing, or an offset is non-finite or unordered
- **THEN** loading fails by the play's identity before any time passes

#### Scenario: Initial retention is physically inconsistent

- **WHEN** the initial held position lies outside the interval the play's
  two flanks allow at its source's start
- **THEN** loading refuses rather than projecting or teleporting it

#### Scenario: A play source path is unsupported

- **WHEN** a play is rooted in something other than a driver or another
  play's follower, participates in a cycle, has an ambiguous writer, or
  branches to two play followers
- **THEN** loading refuses the unsupported path by the participating plays'
  identities

### Requirement: A stop reached through a play chain halts the originating signal

The viewer SHALL locate a stop reached through a play chain on the path of
the signal on the chain's originating driver, and SHALL halt only a signal
that pushes the stopped follower, the whole chain standing where that halt
leaves it.

#### Scenario: A downstream ranged follower halts the physical input

- **WHEN** `x=0` drives two play gaps of 10, a signal carries `x` to `100`,
  and the second follower has high stop 20
- **THEN** the signal on `x` is halted at `x=40`, `blocked`, with the first
  follower at 30 and the second at 20

#### Scenario: Release-side travel is free

- **WHEN** a bounded follower stands at contact and a signal reverses its
  source into the clearance while the follower remains still
- **THEN** the signal is not halted by that follower's bound

#### Scenario: A refused run is atomic

- **WHEN** a run carrying a play chain is refused
- **THEN** the bank, the clock, the held positions, the signals on their
  way and the posed tree remain exactly as before it

### Requirement: A non-finite law evaluation refuses its run

When running the machine, the viewer SHALL refuse a law evaluation it
performs if that law's result is `NaN`, positive infinity, or negative
infinity. It SHALL name the offending law, its author class, and the value
it writes; retain the existing `law` refusal kind; and leave the bank, the
clock, the signals on their way and the pose as they stood before that run.
Earlier runs SHALL remain committed. The viewer SHALL NOT evaluate a law at
any additional point merely to seek an error.

#### Scenario: A law reaches a non-finite value at an event

- **WHEN** a committing relation writes `slide = sqrt(0.1 - feed)` at an
  event, and a signal carries `feed` past `0.1` before that event is reached
  within one run
- **THEN** the run is refused as a law error naming `slide`, its law and
  author, and the bank, the clock and the pose stand where the previous run
  left them

#### Scenario: A non-finite later run retains the earlier one

- **WHEN** one run commits a finite value of that law at `feed=0.05`, and
  the next run would commit it at a `feed` past `0.1`
- **THEN** the second run is refused, and the bank, the clock and the pose
  stand where the first run left them

#### Scenario: A finite square-root boundary remains admissible

- **WHEN** that law is committed at an event where `feed` stands exactly at
  `0.1`
- **THEN** the run commits `slide = 0`, without a refusal

### Requirement: A maker watches the model full screen

A viewer mounted with continuous rendering in a document where the browser
permits full screen SHALL present one full-screen control. The control
SHALL be a keyboard-focusable button whose accessible name says whether it
enters or exits full screen, whose title names the `f` key, and whose icon
is drawn by the package itself rather than taken from a font or a
dependency. It SHALL be placed on the control surface the viewer draws:

- as a permanently visible overlay in the bottom-right corner of the
  viewer, for every model;
- while a model's own app is shown, as a permanently visible overlay in the
  bottom-right corner of the picture the app places, wherever the app places
  it.

Activating the control SHALL put the viewer's full-screen root into full
screen, or take it out when it is already full screen. The full-screen root
SHALL be the element the host gave the viewer, or the whole composed layout
when the viewer is part of a layout the package mounted, so the model, its
on-screen chrome or its app, and the control all remain on screen. The
canvas SHALL follow the full-screen size on entering and return to the
container's size on leaving, or, while an app is shown, to the size of the
place the app gives the picture. While in full screen the root SHALL be
painted with the page background it was seen on (white when none is set),
not the browser's black backdrop.

The `f` key, lower or upper case, SHALL toggle full screen when it is pressed
inside the viewer's full-screen root, or when nothing on the page has focus
and this is the only viewer in that document able to go full screen. It
SHALL NOT toggle while the target is a text field, a select, a textarea or
editable content, while Ctrl, Alt or Meta is held, on key repeat, or when
another handler has already consumed the key. The viewer SHALL NOT
intercept Escape. Leaving full screen by Escape or by any other means SHALL
leave the control showing the true state.

Where the browser does not permit full screen for the document, such as an
iframe without the full-screen permission or a browser without element full
screen, the viewer SHALL present no full-screen control, the `f` key SHALL
do nothing, and nothing SHALL imitate full screen. A viewer in on-demand
render mode SHALL present no full-screen control. Disposing a viewer whose
root is full screen SHALL leave full screen first. The control SHALL carry
the stable class `machinome-fullscreen`, so a host can style or hide it.

#### Scenario: Every model carries it in the corner

- **WHEN** a model is mounted, whether or not it declares drivers, states or
  instructions
- **THEN** the full-screen button stands in the bottom-right corner of the
  viewer, outside any bar, and stays there

#### Scenario: The f key goes full screen and Escape comes back

- **WHEN** the maker clicks the model and presses `f`
- **THEN** the full-screen root is the document's full-screen element, the
  canvas fills the screen and the button reads "Exit full screen"
- **AND WHEN** the maker then presses Escape
- **THEN** the browser leaves full screen, the canvas returns to its
  container's size and the button reads "Full screen" again

#### Scenario: Typing is not a shortcut

- **WHEN** the maker types `f` into a value field of the viewer's panel, or
  presses Ctrl+F
- **THEN** the viewer does not change full-screen state

#### Scenario: An iframe that does not permit full screen

- **WHEN** an export is embedded in an iframe without `allowfullscreen`
- **THEN** no full-screen button is drawn and `f` does nothing

#### Scenario: Two viewers on one page

- **WHEN** a page mounts two viewers and nothing has focus
- **THEN** `f` puts neither in full screen, and `f` pressed on a control
  inside one of them toggles only that one

#### Scenario: A model's app carries it in the picture's corner

- **WHEN** a document naming its model's app is mounted and the app
  places the picture above its own keyboard
- **THEN** the full-screen button stands in the bottom-right corner of the
  picture, not of the viewer's area, and activating it puts the whole app
  in full screen

### Requirement: A host reads where any part stands on screen

The mount handle SHALL answer, for any assembly path of the loaded tree, a
part or a subassembly, the on-screen rectangle enclosing its visible
geometry and a point at which its surface is the nearest visible surface,
for the pose and camera the host last set. It SHALL answer this whether or
not the document declares controls. Positions SHALL be in the same
coordinates and units as the positions reported for declared controls, and
the rectangle and point SHALL be computed by the same rule the controls
listing uses, so a control's part and the same path report the same
rectangle and point.

The answer SHALL be nothing when no geometry under the path is visible,
because the host hid it, focused elsewhere, or it has none, or when all of
it is outside the viewer's canvas; the point alone SHALL be nothing when
no probe of the bounded search finds the path's surface in front. An
unknown or ambiguous path SHALL be refused with an error naming the path.
Reading SHALL NOT draw a frame, change the view, the pose, visibility or
any material, or notify assembly listeners.

#### Scenario: An arrow follows a turning wheel

- **WHEN** a film host restores a bank and sets a view on a document that
  declares no controls and asks where a part stands on screen
- **THEN** it receives a rectangle around that part and a point on it, and
  after the host restores a later bank the answer moves with the part

#### Scenario: A subassembly is one target

- **WHEN** a host asks for a path naming a subassembly
- **THEN** the rectangle encloses the visible geometry of all its parts

#### Scenario: A hidden part is not on screen

- **WHEN** a host hides a path and asks where it stands
- **THEN** the answer is nothing

#### Scenario: A declared control and its part agree

- **WHEN** a document declares a control on a part and a host asks both for
  the controls listing and for that part's path
- **THEN** both report the same rectangle and the same point

#### Scenario: A misspelt path is refused

- **WHEN** a host asks for a path the tree does not have
- **THEN** the call fails with an error naming that path

#### Scenario: Reading draws nothing

- **WHEN** an on-demand viewer is asked where parts stand, any number of
  times, between two host changes
- **THEN** no frame is drawn by those reads and the next captured frame is
  the one the host's last change drew

### Requirement: An on-demand viewer poses and draws a machine

A viewer mounted in on-demand render mode, under the conditions that mode
already requires of its chrome (no driver controls and no part controls),
SHALL accept every document the viewer reads, whatever its machine
declares. Its machine SHALL stand stopped from its load: no frame runs it.

Under on-demand rendering, an accepted `machine().run(seconds)`, restore of
a saved bank or reset SHALL pose the model and draw it before the call
returns, with no frame loop running, so that a capture taken immediately
afterwards shows the new bank. A signal sent SHALL move nothing until a run
lets time pass, as on a stopped continuous machine. Changing the view SHALL
draw as well, and adopting the view the viewer reports SHALL redraw without
changing it. Posing the same bank twice SHALL draw the same frame.

Under on-demand rendering, `machine().run()` — letting time run — SHALL be
refused by name, before anything changes and without changing the bank or
the drawn pose, naming the render mode, because only a frame loop runs time
by wall seconds. `machine().stop()` SHALL be accepted. An on-demand viewer
SHALL present no control of its own: no panel, no part control and no
full-screen control.

#### Scenario: A film poses a stroke mid-path

- **WHEN** a host mounts a machine on demand, restores a bank whose
  crank stands halfway through its stroke and captures the frame
- **THEN** the frame differs from the frame captured at the stroke's
  origin, and equals a second capture taken after restoring the same bank
  again

#### Scenario: A run answers as on a stopped continuous mount

- **WHEN** a host sends the same signals and makes the same
  `machine().run(seconds)` calls on an on-demand mount and on a stopped
  continuous mount of the same document
- **THEN** each signal answers the same entries, and each run leaves the
  same bank and the same clock

#### Scenario: A named signal is run and drawn on demand

- **WHEN** a host signals a declared instruction of two seconds on an
  on-demand mount and calls `machine().run(2)`
- **THEN** the machine stands where the instruction leaves it, and the
  frame showing it is drawn before `run` returns

#### Scenario: Running time is refused on demand

- **WHEN** a host calls `machine().run()` on an on-demand mount
- **THEN** the call fails naming the on-demand render mode, the clock does
  not move, and `machine().run(seconds)` still works

#### Scenario: Nothing to press on a filmed machine

- **WHEN** a machine is mounted on demand
- **THEN** the page holds the canvas and no control of the viewer's own

#### Scenario: A host requires an on-demand mount of the one machine

- **WHEN** a host means to capture a machine frame by frame without a frame
  loop
- **THEN** the declared API version tells it whether this bundle mounts
  one on demand and runs it by a stated span, before it mounts a bundle
  that would refuse the document

### Requirement: Final rendered transforms are admitted atomically

As part of the requirement "The viewer runs the machine's signals through time", a machine SHALL refuse the pose a run ends at when an operation evaluated for that pose throws, yields a non-finite placement operand (`NaN`, positive infinity or negative infinity), or produces a non-finite local or composed rendered transform. The refusal SHALL reach the caller and name the assembly path and offending operation, or the assembly path whose transform composition failed. It SHALL leave the complete standing bank and every standing rendered placement unchanged, including earlier siblings and descendants of a changed ancestor; no events or successful outcome from the refused run SHALL be published. A subsequent render or public `partOnScreen` query SHALL still observe the standing finite pose. The same final-pose admission SHALL apply when a matching-machine snapshot is restored.

This judgement SHALL use operations selected by the existing change/dependency rules and their actual final scope, including shared bindings and ancestor placements. It SHALL NOT evaluate otherwise unused expressions or new intermediate path points to seek an error, treat Driver/State range metadata as a bound, or turn an invalid pose into an admitted halted signal. Finite valid runs SHALL retain their existing bank, events, signal outcomes, units and placement semantics without a document or public interface change.

#### Scenario: A rendered descendant consumes an undefined ancestor rotation

- **WHEN** a standard document's rendered descendant is placed by an ancestor operation containing a square root that is zero on its valid interval and undefined at the input a run would end at, and a host makes that run with `machine().run(seconds)`
- **THEN** the call throws a refusal naming that ancestor operation, the whole bank remains at its previous values, and the descendant retains its previous finite visible placement

#### Scenario: A later invalid node does not move an earlier sibling

- **WHEN** the bank a run would end at would validly move an earlier sibling and a later node's translation or rotation evaluates to NaN or either infinity, or throws
- **THEN** the run is refused and neither sibling nor any other rendered node changes its standing placement

#### Scenario: Events before an invalid final pose do not commit

- **WHEN** a run crosses a committing relation's event before the rendered transform it ends at becomes invalid
- **THEN** no driver value or event-written state is banked, no successful event outcome is published, and the next valid run computes its events from the original bank

#### Scenario: Finite local matrices compose to an invalid rendered placement

- **WHEN** a run's final pose has finite local matrices whose ancestor composition overflows to a non-finite rendered transform
- **THEN** the run is refused naming the affected path before any candidate placement or bank becomes standing

#### Scenario: A refused restore retains the visible pose

- **WHEN** a matching-machine snapshot asks to restore a bank producing an invalid final transform
- **THEN** the operation throws and leaves the prior bank and all prior visible placements standing

#### Scenario: Valid motion and recovery preserve normal behavior

- **WHEN** a finite valid run crosses an event, an invalid run is refused, and another finite valid run follows
- **THEN** each valid run retains its normal signal outcomes and events, all rendered parts remain finite, and the refused run contributes no state or visible movement to the later run

#### Scenario: Unused expressions and range metadata do not become new guards

- **WHEN** a final pose is finite under the existing selected operations even though an unused binding is undefined or a Driver/State value is outside its advertised range
- **THEN** this rendered-transform admission adds no refusal or halt, and unaffected branches are not re-evaluated

#### Scenario: A refused candidate cannot poison the standing scope or independent motion

- **WHEN** a refused run has populated a shared binding's numeric memo values, the tree is updated again at its original bank, and after another refusal a signal moves only an independent driver without resetting or remounting
- **THEN** the repeated original-bank pose remains finite and unchanged, an affected sibling reads the original input's binding together with the new independent-driver value, the failed branch remains selectively untouched at its standing finite pose, and a later valid run of the original input updates that branch correctly
- **AND** this recovery holds both when the earlier refusal came from a cached non-finite operation result and when operation evaluation threw

### Requirement: Model-selected colors follow the standing pose

The viewer SHALL accept the node color choice `{when, on, off}` the one document form carries, validate both fixed six-digit hex colors and the string scalar expression/binding scope before rendering, and select off for finite zero and on for finite nonzero. It SHALL update the existing body's declared base color from the same standing scope as placement, including ordinary controls, reset, restore and replay. An inherited choice SHALL obey existing nearest-ancestor/explicit-child override semantics, and SHALL NOT change fixed marking colors, geometry, body inventory or model asset identity. Public assembly colors SHALL remain resolved strings/null. An initial powered state SHALL be resolved before the first visible frame.

#### Scenario: An ordinary control changes the same glass

- **WHEN** ordinary model controls change an electrical observation off/on/off
- **THEN** the same glass displays the published off/on/off colors, without new geometry, asset refetch, host actions or a duplicate body

#### Scenario: Restore and replay select the saved state

- **WHEN** a valid powered state is saved, cleared, restored, reset and replayed
- **THEN** the same body returns to the color selected by each standing state with native-equivalent results

#### Scenario: Inheritance and markings keep their meaning

- **WHEN** an ancestor's choice changes while one child declares its own static color and another inherits, and either carries a fixed marking
- **THEN** only the inheriting body follows the ancestor; the explicit child and marking retain their own colors

#### Scenario: A powered default has no dark first frame

- **WHEN** a document's initial bank selects the on color
- **THEN** the first fully loaded visible frame already shows on

### Requirement: Color admission preserves standing appearance

A throwing or non-finite evaluated color condition SHALL refuse the candidate presentation before changing any standing base color or transform. For a run or a restore, this SHALL preserve the existing whole-run bank, events, pose and appearance atomicity. A later independent-input run SHALL use standing scope values rather than the refused candidate's memo values. The machine's admission of a run SHALL retain its existing authority; appearance SHALL NOT become a mechanical bound or a law.

#### Scenario: A later invalid color cannot recolor an earlier body

- **WHEN** a run would recolor one body and then evaluates an invalid condition on another
- **THEN** it is refused and neither body, the standing bank, nor the run's events change

#### Scenario: A failed candidate does not poison independent motion

- **WHEN** a candidate populates a shared color predicate and is refused, then an independent driver moves without reset/remount
- **THEN** the valid update uses the original standing state and a later valid color change still works

### Requirement: Conditional color has an explicit reader capability

The viewer SHALL read the node color choice in the one document form, on every machine, whatever the machine's model declares. Malformed choices and undeclared predicate inputs SHALL refuse before rendering. A reader that does not list the one form's version among the versions it reads SHALL refuse the document by its version list rather than display a static substitute.

#### Scenario: A color choice is read on every machine

- **WHEN** standard-produced documents carrying a color choice are mounted, one whose model declares a `State` and one whose model declares none
- **THEN** each runs on the one runtime and each chosen color follows its standing pose

#### Scenario: An old or malformed reader input does not silently darken the lamp

- **WHEN** an old reader receives the one form, or a color-choice document has invalid palette/scope data
- **THEN** it refuses before rendering the misleading appearance

#### Scenario: A document without a choice keeps its colors

- **WHEN** a document carrying no color choice is rendered
- **THEN** every part keeps the fixed color it publishes at every pose, and its geometry and host interfaces are those of any document

### Requirement: A pose evaluates a large document's formulas in one flat pass

When a pose is made — a tree update or a judgement of a pose without showing
it, whether for a frame in which the machine moved, a run's end, a restore,
a reset or a republish — of a document whose bindings table holds at least a
source-defined minimum of entries, the viewer SHALL first evaluate, in one
flat pass, the part of that table's expression graph the pass covers: numeric
literals, the clock `time`, binding names, names read from the scope, unary
minus, arithmetic, comparisons and equality, and calls of a fixed set of the
expression language's functions that never throw on numbers and keep no
state, wherever every operand is itself covered. Everything else SHALL be
evaluated as before, reading covered values where it reaches them.

Every value the flat pass hands out SHALL be identical to the one the
recursive evaluation gives for the same node and inputs, in value and in
type: negative zero and not-a-number included, and the result of a
comparison a boolean. The flat pass SHALL NOT throw, and a pose SHALL refuse
exactly what it refuses today, with the same message: anything that can throw
— a member read on a primitive owner, a call of something that is not a
function, a function that may throw, an unknown operator, the untaken side
of `&&`, `||` or a ternary — SHALL stay with the recursive evaluation, lazy
as it is.

An input the flat pass reads that a pose's scope does not supply as a number
— missing, holding something else, or reached through a member read on a
primitive owner — SHALL take off the flat pass, for that pose, only what
depends on it: whatever depends on such an input SHALL be evaluated as
before, when the pose reads it, with the value or the refusal it gives
without the flat pass, and everything else SHALL still be served by the
flat pass. A pose whose drivers are not a map of values, or that names a
driver like a function the flat pass calls, SHALL be evaluated wholly as
before. Neither SHALL leave anything of the flat pass that a later pose
could read stale: an input supplied again after a pose that did not supply
it SHALL count as changed whatever its value, and nothing that depends on
it SHALL be served again until it has been computed from the inputs of the
pose that serves it.

The flat pass SHALL compute only what the inputs that changed since the
table's last served pose feed, however many inputs the table reads, so a
pose that moves an input few formulas read SHALL compute few of them. A
document with no bindings table, or a smaller one, SHALL compile nothing and
SHALL be evaluated as before. The first pose of a table pays its
compilation.

The compiled form SHALL belong to the table and to the expression store's
generation: it SHALL be discarded wherever the store is reclaimed, SHALL
never serve a pose under another document's table, and SHALL keep serving
its own table after expressions are prepared that it does not contain. Two
documents operated alternately SHALL NOT recompile on each switch.
Evaluation outside a pose — the machine's solving of a run, a value followed
along a run's path, validation — SHALL NOT run the flat pass.

#### Scenario: A moved input computes only what it feeds

- **WHEN** a document whose table is served by the flat pass is posed, and
  then posed again with one input moved that only a few of its formulas read
- **THEN** the second pose computes only those formulas and the operations
  that read them, and every matrix is the one the recursive evaluation gives

#### Scenario: A comparison stays a boolean

- **WHEN** an entry of a served table is a comparison and an expression the
  flat pass does not cover tests it with `===` or `!==`
- **THEN** that expression receives `true` or `false`, as before

#### Scenario: An untaken side is still not evaluated

- **WHEN** an expression of a served table guards, with `&&`, `||` or a
  ternary, a side that would throw, and the guard does not take that side
- **THEN** the pose does not throw; and when the guard does take it, the
  pose refuses with the message it gives without the flat pass

#### Scenario: An input the scope does not supply

- **WHEN** a pose's scope lacks an input of a served table, or holds
  something other than a number there, and its other inputs are numbers
- **THEN** the formulas that do not depend on that input are served by the
  flat pass, and those that do give the values of the recursive evaluation,
  and its refusal only where the pose reads one of them

#### Scenario: An input supplied again

- **WHEN** an input absent from a pose is supplied again by a later pose,
  at the value it had before or another, after other inputs moved while it
  was absent
- **THEN** every formula, the ones that depend on it included, gives the
  values of the later pose's own inputs

#### Scenario: A scope the flat pass cannot serve

- **WHEN** a pose's scope names a driver like a function the table calls,
  or carries drivers that are not a map of values
- **THEN** the pose gives the values, and the refusal if any, of the
  recursive evaluation, and a later pose with an ordinary scope gives the
  values of its own inputs

#### Scenario: A small document compiles nothing

- **WHEN** a document with no bindings table, or one smaller than the flat
  pass's minimum, is posed
- **THEN** nothing is compiled and the pose is evaluated as before

#### Scenario: Two documents are posed alternately

- **WHEN** two documents whose tables bind the same names to different
  expressions are posed alternately several times
- **THEN** each poses by its own table, and each table is compiled once

#### Scenario: The store is reclaimed between poses

- **WHEN** the expression store is reclaimed after a served pose and the
  document is posed again
- **THEN** the table is compiled again and the pose gives the values of its
  own expressions, never a value of a node from before the reclamation

#### Scenario: A run's solving does not run the flat pass

- **WHEN** the machine solves a run
- **THEN** its evaluations do not run the flat pass, and its results and
  resolutions are what they are without it

### Requirement: A continuous viewer draws a frame only when its picture has changed

In the `continuous` render mode the canvas SHALL always show the viewer's current state: the pose, the camera, the canvas's size, which parts are shown, their colours and the overlays standing on them, and the geometry loaded. A change SHALL be shown no later than the first animation frame after it, and before the call that made it returns wherever that call draws. An animation frame in which nothing the picture depends on has changed SHALL draw nothing and SHALL re-evaluate no part of the pose, and the picture on screen SHALL stay the last one drawn. A frame in which the machine's time passed and nothing else moved — no signal on its way and no part a motor turns moving — is such a frame: it adds its seconds to the clock and draws nothing.

While a signal is on its way, a motor turns a part, or a gesture on a part is engaged, every animation frame SHALL be evaluated, and SHALL be drawn when it leaves something a draw reaches other than it was: a part placed elsewhere, a part looking otherwise, a flexible part shaped otherwise, a figure whose bones moved. The frame in which such a motion ends is drawn. A frame that leaves every part a draw reaches exactly where it stood, looking and shaped as it was, SHALL NOT be drawn, whatever the machine moved: a part placed again where it stands changes nothing in the picture, and neither does a part that is hidden or stands under a hidden part. A hidden part SHALL still be placed where the machine has it, and SHALL be drawn there in the first frame after it is shown. Places are compared number for number, with no tolerance, so the least movement of a part in sight is drawn. Drawn or not, a frame's values SHALL be what a page reads of the machine in it. From the first frame after the motion ends nothing SHALL be drawn until something changes.

A change of the container's size, entering and leaving full screen included, SHALL be drawn at the new size in the frame in which the canvas is resized, so that no frame shows a cleared canvas. After the browser restores a lost graphics context, and when a hidden page is shown again, the next animation frame SHALL be drawn. Every call that draws before it returns SHALL still draw before it returns. What the machine's time advances by SHALL be the wall time between animation frames times the speed, whether or not they were drawn.

A script that reads the canvas in the task of a call that draws SHALL read that call's picture. A script that reads the canvas's drawing buffer in an animation frame in which the viewer drew nothing reads what the browser keeps of it once shown, which the viewer's renderer does not preserve.

The `on-demand` render mode SHALL be unchanged: it runs no frame loop and draws exactly where its calls draw.

#### Scenario: A still page draws nothing

- **WHEN** a continuous viewer has drawn its picture and nothing changes for any number of animation frames but the machine's clock
- **THEN** no frame is drawn and no part of the pose is re-evaluated, and the canvas keeps showing the last picture drawn

#### Scenario: A turn of the model is drawn

- **WHEN** a maker turns, pans or zooms the model, or a host sets the view
- **THEN** each animation frame in which the camera moved shows the new view, and nothing is drawn once it stands still

#### Scenario: A resize is drawn in its own frame

- **WHEN** the container changes size, including when the viewer enters or leaves full screen and when it is first laid out
- **THEN** the canvas shows the picture at the new size in the frame in which it was resized, never a cleared canvas, and nothing more is drawn until something else changes

#### Scenario: A hover and its end are drawn

- **WHEN** the pointer comes to rest on a touchable part, leaves it, or the window loses focus while a part is lifted
- **THEN** the lift appears or goes in the next animation frame, and nothing more is drawn after it

#### Scenario: Several changes before one frame are drawn once

- **WHEN** more than one thing changes before an animation frame, such as a turn of the model and a hover
- **THEN** that frame is drawn once and shows all of them

#### Scenario: A moving machine is drawn

- **WHEN** a signal is on its way or a motor turns a part, and a part in sight moves, changes its look or changes its shape
- **THEN** every animation frame in which it does is drawn, the frame in which the motion ends included, and from the next frame nothing is drawn until something changes

#### Scenario: A motion that changes nothing in sight is not drawn

- **WHEN** a motor turns a shaft and every part in sight comes to stand where it stood, because the shaft is hidden, stands under a hidden part or outside the part shown alone, or because the parts it would turn are out of gear
- **THEN** no animation frame is drawn while it turns, each part is placed where the machine has it, a page reading the machine in any of those frames reads that frame's values, and a hidden part shown again is drawn where it stands

#### Scenario: A reload and a republish are drawn

- **WHEN** a host reloads the document or a republished document is applied in place
- **THEN** the new picture is shown no later than the next animation frame after it is applied

#### Scenario: A restored context and a page shown again are drawn

- **WHEN** the browser restores the viewer's lost graphics context, or a hidden page is shown again
- **THEN** the next animation frame is drawn

#### Scenario: A call that draws still draws

- **WHEN** a host calls a method that draws before it returns, such as setting the view or a part's visibility, focusing a subassembly, highlighting and putting back, a machine's restore, reset or `run(seconds)` on a stopped machine, or an in-place update
- **THEN** the picture is drawn before the call returns, a read of the canvas in that same task returns it, and nothing is drawn in the frames after it unless something else changes

#### Scenario: Still frames are not lost to the clock

- **WHEN** a signal is sent after any number of still frames
- **THEN** each still frame added its wall seconds times the speed to the machine's clock, the signal starts at the instant the clock stands at when it is sent, and it arrives when its duration has passed on the clock from there

#### Scenario: On demand is unchanged

- **WHEN** a viewer is mounted with `renderMode: 'on-demand'`
- **THEN** it runs no frame loop, draws exactly where its calls draw as before, and draws nothing when its container is resized

### Requirement: A page is told when the machine's bank changes

For every document, the mount handle SHALL let a page subscribe to the
machine's changes. A subscriber SHALL be notified once after every accepted
operation that changes the committed bank other than by the clock alone,
whatever made it — a gesture on the viewer's panel or on a part, a call on
the machine's handle, a frame in which a signal moved an input or an event
committed, a restore, a reset, or a load or republish that builds, rebuilds
or keeps the machine — and SHALL NOT be notified for a refused signal or a
refused run, nor for a frame in which only the clock moved. The
notification SHALL mean that what the page last read may be stale; it
SHALL carry no value, and the page reads the bank from the handle. The
subscription SHALL belong to the mount, so it SHALL survive a republish
that replaces the machine. A subscriber that throws SHALL NOT keep the
others from being notified. Disposing the viewer SHALL drop every
subscription and notify nobody.

#### Scenario: A named signal notifies while it moves its input

- **WHEN** a page sends a declared instruction's named signal of one second
  through the machine's handle
- **THEN** it is notified once for each frame in which the signal moved its
  input, the frame in which it arrives included, and in no frame after it
  in which only the clock moves

#### Scenario: A refused request notifies nobody

- **WHEN** a signal or a run is refused by the machine
- **THEN** no subscriber is notified and the bank is unchanged

#### Scenario: A republish keeps the subscription

- **WHEN** the document is republished with a changed machine and the page
  then signals the new machine
- **THEN** the page is notified of the republish and of the signal's
  motion, reading the new machine's bank

#### Scenario: A frame at rest notifies nobody

- **WHEN** a machine with no signal on its way is left for any number of
  frames
- **THEN** no subscriber is notified, however far its clock advances

### Requirement: A conditional is read and only its chosen side counts

The viewer SHALL read the conditional `(C ? A : B)` wherever a document of
the one form carries it, on every machine.

Wherever the viewer evaluates an expression holding a conditional — a pose,
the flat pass, a `bindings` entry, a law, a bound or an event level — the
result SHALL be the chosen side's value, its truth read from the comparison
that is the condition, and a side not chosen SHALL throw nothing and
contribute nothing to the result, whatever it holds. Every value SHALL agree
with the producer's in the parity fixture and the one corpus the framework
generates.

#### Scenario: The seat bench stops where the producer stops

- **WHEN** the framework's bench whose bounds are `when(lift >= 1, -TRAVEL, x)`
  and `when(lift >= 1, TRAVEL, x)` is mounted from its standard export and slid
  with the lever down and then lifted, through ordinary controls
- **THEN** its stops and positions are the producer's

#### Scenario: The lamp chooses its colour

- **WHEN** the framework's lamp whose colour is `when(switch > 0.5, '#ffe684',
  '#b4b1a4')` is mounted and switched off, on and off
- **THEN** `assembly().color` reads `#b4b1a4`, `#ffe684` and `#b4b1a4` and the
  glass is drawn in those colours

#### Scenario: A side not chosen divides by zero

- **WHEN** `((x != 0) ? (1 / x) : 7)` and the same with `(1 / x)` published in
  `bindings` are evaluated at `x = 0`
- **THEN** both give 7, through the walk and through a pose served by the flat
  pass

### Requirement: A part is drawn in its published look

The viewer SHALL draw each part in the look its document publishes in `color`,
or its nearest ancestor's: the base colour, as an sRGB `#rrggbb`, the
metalness and the roughness of the look, under the one lighting of the
surroundings and the sun. A `#rrggbb` string SHALL be drawn exactly as before
this change, at metalness 0.1 and roughness 0.6, so that a document publishing
no look object draws the picture it drew before.

A part whose look lets light through (`transmission_weight` T above 0) SHALL be
drawn as plain see-through: at an opacity of `1 − 0.9 × T`, a tenth of its own
colour where it lets everything through; after every opaque part, farther
see-through parts before nearer ones; without hiding a see-through part behind
it; showing its front faces only, as every part does; with nothing behind it
tinted. Hovering, highlighting and dimming SHALL act on it as on any part, at
its own opacity, and ghosting SHALL draw it at the lesser of its opacity and
the ghost's. Flexible parts SHALL be drawn by the same rules; a marking SHALL
keep its own opaque colour.

Picking SHALL stay as it was: a press or a hover SHALL name the nearest visible
part under the pointer whatever its look, so a control seen through a pane is
not pressed through it; locating a part on screen SHALL see through ghosted
parts only.

#### Scenario: A seat seen through the windscreen

- **WHEN** the framework's scratch model, a seat behind a pane of glass that
  lets everything through, is drawn from the front
- **THEN** the seat is seen through the pane, its colour faintly veiled by the
  pane's, and a second pane behind the seat is seen through the first

#### Scenario: Chrome and paint

- **WHEN** the scratch model's chromed knob (metallic 1, roughness 0.05) and
  painted seat are drawn
- **THEN** the knob reflects the surroundings as a metal and the seat is drawn
  in its paint's colour and finish

#### Scenario: A colour string is drawn as before

- **WHEN** a document of the one form whose parts publish only `#rrggbb`
  strings is drawn
- **THEN** every part is drawn in its colour at metalness 0.1 and roughness
  0.6, the picture this viewer drew of such a part before looks existed

#### Scenario: A ghosted pane

- **WHEN** a host highlights a part with the others ghosted and one of the
  others is a clear pane
- **THEN** the pane is drawn at an opacity of 0.1 and the highlighted part is
  seen through it

#### Scenario: A control behind glass

- **WHEN** a maker presses where a declared control is seen through a pane
- **THEN** the press names no control, as it names none through any part in
  front; with the pane hidden the same press names the control

### Requirement: A look chosen by state follows the standing pose

The viewer SHALL accept a node colour choice `{when, on, off}` whose `on` and
`off` are each a `#rrggbb` string or a look object, select `off` for a finite
zero and `on` for a finite non-zero, and show the chosen look on the same body
at every pose, from the same standing scope as placement, through ordinary
controls, reset, restore and replay, with the admission and overlay rules a
colour choice has. A look object SHALL have the keys `base_color`, `metallic`,
`roughness` and `transmission_weight`, a six-digit hex colour and numbers from
0 to 1, and besides them only the keys of a coat and of a sheen that the
requirement "A look's coat and sheen are read whole" admits; any other SHALL be
refused by name before rendering.
A look switched between see-through and opaque SHALL be drawn as each look
is. The public assembly colour SHALL remain a string or `null`: the base
colour of the look the part shows.

#### Scenario: A lamp's lens lit and dark

- **WHEN** the scratch model's lamp is switched off, on and off
- **THEN** its lens is see-through, opaque in its lit colour and see-through,
  on the same body, and `assembly().color` reads the base colour of each look

#### Scenario: A malformed look is refused

- **WHEN** a document of the one form carries a look with `metallic` 2, a
  colour `#5c7b8940` or a key that is none of a look's
- **THEN** the viewer refuses it before rendering, naming the node

### Requirement: A part with a coat or a sheen is drawn on three.js's physical material

The viewer SHALL draw a part whose look has a coat (a `coat_weight` above 0) or a
sheen (a `sheen_weight` above 0) on three.js's physical material, in the look's
base colour, metalness, roughness and transmission as any part, with three.js's
clear coat at the look's `coat_weight` and `coat_roughness`, and its sheen at
the look's `sheen_weight`, `sheen_roughness` and `sheen_tint`. The sheen's
colour SHALL always be the look's tint, white unless the look says otherwise,
and never three.js's own default. A part whose look has neither SHALL be drawn
on the standard material, exactly as a build of the viewer that draws no coat
and no sheen draws it, so that a document publishing neither draws the same
picture in both.

Hovering, highlighting, dimming and ghosting SHALL act on such a part as on any
part, through its colour, emissive colour and opacity, its coat and sheen
staying as its look gives them. A look chosen by state SHALL switch a part
between a look with a coat or a sheen and one without, on the same body. Flexible
parts SHALL be drawn by the same rules; a marking SHALL keep its own plain
colour. The public assembly colour SHALL remain the base colour of the look the
part shows.

#### Scenario: A lacquered panel beside its uncoated twin

- **WHEN** the framework's scratch model's lacquered panel (coat weight 0.5) and
  its uncoated twin are drawn
- **THEN** the lacquered panel's pixels differ from its twin's, on average, by
  more than those of one look drawn at two places do, while the twin is drawn as
  a part without a coat always was

#### Scenario: A cloth's sheen is white by default

- **WHEN** a part whose look has sheen weight 1 and the default tint is drawn
- **THEN** its sheen is drawn white, not black

#### Scenario: A document without a coat or a sheen is unchanged

- **WHEN** the scratch model of glass over an interior, a document of the one
  form that publishes no coat and no sheen, is drawn by this viewer and by a
  build of it that draws neither, from the same views
- **THEN** each pair of pictures is equal pixel for pixel

#### Scenario: A lamp switches a coat and a sheen

- **WHEN** the scratch model's lamp is switched on, off and on
- **THEN** its shade gains, loses and regains its coat, and its cushion its
  sheen, on the same bodies, and no other pixel changes

#### Scenario: A highlighted lacquered panel

- **WHEN** a host highlights a lacquered panel and ghosts the others
- **THEN** the panel is drawn in the highlight's emissive colour under its coat,
  and a ghosted coated part at the ghost's opacity

### Requirement: A look's coat and sheen are read whole

A look object SHALL have, besides the keys `base_color`, `metallic`,
`roughness` and `transmission_weight`, exactly one of: no other key; the coat's
`coat_weight` and `coat_roughness`; the sheen's `sheen_weight`,
`sheen_roughness` and `sheen_tint`; or both sets; each number from 0 to 1 and
each colour a six-digit hex colour. Any other set of keys, and any other value,
SHALL be refused by name before rendering, in a look object alone and in either
side of a choice.

#### Scenario: A coat and a sheen are read

- **WHEN** a document of the one form carries a look with a coat, a look with a
  sheen and a look with both
- **THEN** the viewer reads all three and draws each part with what its look
  carries

#### Scenario: A malformed coat or sheen is refused

- **WHEN** a document of the one form carries a look with `coat_weight` and no
  `coat_roughness`, a `sheen_tint` of `white`, or a `coat_roughness` of 2
- **THEN** the viewer refuses it before rendering, naming the node

## REMOVED Requirements

### Requirement: One loader reads either published document

**Reason**: The viewer reads one document form, version 17, and refuses
every other version by name; the versions 1 to 8 this requirement read, the
`program` and `clocked` objects and the `$t` animation over a bank go.

**Migration**: Export the model again. What the loader reads and refuses is
the requirement "The viewer reads only the one document form".

### Requirement: The host chooses how animation is presented

**Reason**: There is no timeline and no play: a machine runs from the moment
it is loaded, the loop and `$t` are gone, and the speed is the one positive
timescale; autoplay goes, and the mount options `animation`, `autoplay` and
`time` are refused.

**Migration**: "The host chooses how fast the machine's time runs" (the
speed and its ladder, `setSpeed(0)` refused naming `machine().stop()`,
autoplay and the mount options refused naming what to write) and "The
machine's time advances every animation frame" (an initial instant in
elapsed seconds; `machine().stop()` and `machine().run(seconds)`).

### Requirement: A host reads and drives the document's drivers

**Reason**: An input is moved by a signal over time, never set; `setDriver`,
`driver` and `onDriverChange` go and throw naming what to write.

**Migration**: `machine().signal(id, {to, by, duration})`, `machine().state()`
and `onMachineChange`, under "A host signals the machine's inputs" and "A
host operates the machine of every document"; `drivers()` stays.

### Requirement: A host triggers declared instructions

**Reason**: An instruction is a named signal; the handle's own `trigger` and
its ramp go and throw naming what to write.

**Migration**: `machine().signal(name)`, under "A host signals a declared
instruction by name"; `instructions()` stays.

### Requirement: A maker drives a running machine by requesting movement

**Reason**: There is no running machine and no running panel: every machine
is operated by one panel that sends signals. The nudge and the jog stay on
every input as signals at the pace the model's own instruction states; the
nudge's duration and the jog's rate are no longer settings, and `run:
{nudge, jog}` at mount is refused.

**Migration**: "A maker operates the machine on screen".

### Requirement: A maker runs, steps and resets the machine

**Reason**: There is no run, step, transport or readout of elapsed time: the
machine's time runs from the moment it is loaded, there is no play button,
and nothing on the panel stops time.

**Migration**: Reset and the speed ladder stay on the panel ("A maker
operates the machine on screen", "The host chooses how fast the machine's
time runs"); a host stops and runs time with `machine().stop()`,
`machine().run()` and `machine().run(seconds)` ("The machine's time
advances every animation frame").

### Requirement: The viewer executes a document's published program

**Reason**: No document carries a program: the mechanistic engine and its
compiled program go.

**Migration**: "The viewer runs the machine's signals through time".

### Requirement: The step reproduces the producer's own integration

**Reason**: Nothing is integrated: the one runtime evaluates every law at a
point, and there is no step.

**Migration**: "The viewer runs the machine's signals through time"; a motor
is "A motor turns a part while its signal is on".

### Requirement: A program the viewer cannot execute is refused by name

**Reason**: No document carries a program; a document of an older form,
programs included, is refused by its version.

**Migration**: "The viewer reads only the one document form" and "A machine
the viewer cannot execute is refused by name".

### Requirement: The two runtimes agree on a conformance corpus

**Reason**: The running corpus goes with the mechanistic engine.

**Migration**: "The two runtimes agree on the one corpus".

### Requirement: The worker executes a law that reads the coordinate it drives

**Reason**: A position law that reads the coordinate it drives is refused by
the producer; the one runtime integrates nothing.

**Migration**: The model restates the behaviour with a `State` and
committing relations; nothing in the viewer replaces it.

### Requirement: The worker orders a block per piece

**Reason**: A dependency cycle broken by selection is refused by the
producer; there are no blocks.

**Migration**: The model restates the behaviour with a `State` and
committing relations; nothing in the viewer replaces it.

### Requirement: Only what moves along a step's path is walked

**Reason**: The running step path goes with the mechanistic engine.

**Migration**: Only the relations and bounds whose levels read a name moving
on a piece of a run are examined, under "The viewer runs the machine's
signals through time" and "A declared stop halts the signals it blocks".

### Requirement: The viewer executes a clocked machine's requests

**Reason**: A request on one input goes; the one runtime runs signals
through time on every machine.

**Migration**: "The viewer runs the machine's signals through time".

### Requirement: A request may advance a clocked machine's clock

**Reason**: The clock is not an input and is not requested: every machine
has a clock, and its time advances every animation frame.

**Migration**: "The machine's time advances every animation frame";
`machine().run(seconds)` on a stopped machine.

### Requirement: A declared stop stops a clocked request on its path

**Reason**: A stop halts the signals it blocks along a run's path, never the
clock, instead of clipping one request.

**Migration**: "A declared stop halts the signals it blocks".

### Requirement: The two runtimes agree on the clocked corpus

**Reason**: The corpus becomes the one corpus of signals and runs.

**Migration**: "The two runtimes agree on the one corpus".

### Requirement: A maker operates a clocked machine on screen

**Reason**: The panel of every machine sends signals; the drawn transitions
and the followed drag go, the tempo a declared instruction states becomes
the pace of a nudge and a jog in the machine's seconds, and a dragged
slider sends a signal at each move of the hand.

**Migration**: "A maker operates the machine on screen".

### Requirement: A maker runs an elapsed clocked machine on screen

**Reason**: There is no clock transport, no step and no readout of elapsed
time: every machine's time runs from the moment it is loaded, there is no
play button, and nothing on the panel stops time.

**Migration**: A host stops and runs time with `machine().stop()`,
`machine().run()` and `machine().run(seconds)`, under "The machine's time
advances every animation frame"; the speed ladder stays on the panel, under
"The host chooses how fast the machine's time runs".

### Requirement: The viewer plays a clocked instruction as one drawn transition

**Reason**: There are no drawn transitions: the bank at each frame is the
motion, and an instruction is a named signal that takes its declared time.

**Migration**: `machine().signal(name)`, under "A host signals a declared
instruction by name"; nothing replaces the drawing.

### Requirement: The running engine executes published play edges

**Reason**: Plays are carried by the one runtime's memory, published in the
`machine` block's `plays`, not as program edges.

**Migration**: "A play follows its source on the one runtime".

### Requirement: The producer corpus pins play parity

**Reason**: The running corpus goes; plays are covered by the one corpus.

**Migration**: "The two runtimes agree on the one corpus", whose coverage
census requires a play chain.

### Requirement: A maker operates an autonomously powered running machine

**Reason**: There is no running machine and no time drive: a machine moves
because a signal makes it move.

**Migration**: A motor written with `rate=` on a driver, on by default where
it runs from the start, under "A motor turns a part while its signal is on".

### Requirement: An autonomous mechanical stop does not stop elapsed time

**Reason**: The time drives go; the halt rule of the one runtime states that
a stop halts only the signals it blocks and never the clock.

**Migration**: "A declared stop halts the signals it blocks".

### Requirement: Time-drive compatibility is checked before execution

**Reason**: Time drives and document version 10 go.

**Migration**: A motor (`rate=`), under "A motor turns a part while its
signal is on"; an older document is refused by "The viewer reads only the
one document form".

### Requirement: Producer time-drive parity includes browser acceptance

**Reason**: Time drives and their corpus go.

**Migration**: "The two runtimes agree on the one corpus", whose coverage
census requires motors.

### Requirement: Moving contacts preserve valid running requests

**Reason**: The running engine's moving contacts go with the mechanistic
engine.

**Migration**: Nothing replaces it; the one runtime locates events and stops
exactly under "The viewer runs the machine's signals through time".

### Requirement: Source-timed running programs are compatible by declaration

**Reason**: Source-timed running programs and document version 11 go.

**Migration**: An older document is refused by "The viewer reads only the
one document form"; export the model again.

### Requirement: Curta source timing is pinned by producer evidence

**Reason**: The Curta's source timing belonged to the mechanistic engine,
which goes; the Curta keeps its form with a `State`.

**Migration**: "The two runtimes agree on the one corpus".

### Requirement: A traced constraint search does not repeatedly resolve standing bound work

**Reason**: The running engine's constraint search goes.

**Migration**: Nothing replaces it; bounds are solved on a run's pieces
under "A declared stop halts the signals it blocks".

### Requirement: Version-12 Follow programs are accepted by content

**Reason**: `Follow` is removed from the framework.

**Migration**: The model restates the behaviour with a `State` written by
committing relations and a relation whose law reads it; an older document
is refused by "The viewer reads only the one document form".

### Requirement: A profile-capable document is version-gated and mount-isolated

**Reason**: Profile contact is removed from the framework.

**Migration**: The model restates the behaviour as a rule of the machine's
position or a `Bound`; an older document is refused by "The viewer reads
only the one document form".

### Requirement: A document of version 16 is read

**Reason**: The viewer reads only the one form, version 17, which carries
what version 16 added; the execution kinds this requirement named go.

**Migration**: "The viewer reads only the one document form"; the look's
shape is stated in "A look chosen by state follows the standing pose".

### Requirement: Offline posed capture can avoid idle rendering

**Reason**: It speaks of a posed model and of the host changing time, and
refuses, on an on-demand mount, a machine that runs or has instructions.
There is one machine model, a page no longer changes time, and every
machine is posed and drawn on demand.

**Migration**: "An on-demand viewer poses and draws a machine": the host
restores a saved bank or calls `machine().run(seconds)`, or changes the
view, and the viewer draws before the call returns, with no frame loop.

## RENAMED Requirements

- FROM: `### Requirement: A clocked machine the viewer cannot execute is refused by name`
- TO: `### Requirement: A machine the viewer cannot execute is refused by name`

- FROM: `### Requirement: A malformed play program is refused before execution`
- TO: `### Requirement: A malformed play is refused before execution`

- FROM: `### Requirement: Stops replay a play chain from its original input`
- TO: `### Requirement: A stop reached through a play chain halts the originating signal`

- FROM: `### Requirement: A non-finite running law evaluation refuses its request`
- TO: `### Requirement: A non-finite law evaluation refuses its run`

- FROM: `### Requirement: An on-demand viewer poses and draws a clocked machine`
- TO: `### Requirement: An on-demand viewer poses and draws a machine`

- FROM: `### Requirement: Clocked final rendered transforms are admitted atomically`
- TO: `### Requirement: Final rendered transforms are admitted atomically`

- FROM: `### Requirement: A page is told when a clocked machine's bank or drawing changes`
- TO: `### Requirement: A page is told when the machine's bank changes`

- FROM: `### Requirement: A document of version 17 is read`
- TO: `### Requirement: A look's coat and sheen are read whole`
