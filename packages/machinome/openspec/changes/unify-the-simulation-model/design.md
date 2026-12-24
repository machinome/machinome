## Context

### Where the authority is

Everything a developer writes in this change was put to the pilot and
ratified between 19 and 20 December 2026. It is gathered in the workspace's
`workflow/ongoing/unified-simulation-model.md` (called "the note" below),
section "What is ratified, in one place (20 December 2026)"; each ruling is
quoted with its evidence in "The open points, gone through one by one with
the pilot", whose rulings made after this plan was first written (the
thirteen items and the removal of `self.time`) override that summary where
they differ. The proposal lists them as "Ruled on 20 December 2026",
numbered as he was given them, and this design cites them as "ruling n".
Where this design needs something the note does not settle, the sentence
says "(Not ratified: for the pilot.)" and the item is listed in the
proposal's section of that name, with its smallest option and the
alternative.

Two spikes are the evidence for the mechanism. Their code is throwaway and
is not merged; this design takes their arithmetic and findings, never their
private spellings:

- **clock-with-inputs** (workspace
  `workflow/ongoing/unified-simulation-model-probes/clock_with_inputs/REPORT.md`;
  bench `machinome/WTs/clock-with-inputs-spike`, commits `644ed696` for
  Python and `5bfbe857` for the viewer's runtime). A request in which the
  clock and the inputs move together, measured on the Curta, the Pobeda car
  and the Enigma's `Operation`; eight findings.
- **rate-while-on** (`.../rate_while_on/REPORT.md`; commit `ec799a52`).
  `rate=` carried by memory the executor keeps; second-degree levels
  solved by a square root; the car's `shift*select` no longer refused.

Earlier drafts, `signal-the-machine-through-time` in the framework, the
viewer and the movie (bench of that name, uncommitted), were scoped to
event-driven machines and kept the kinds. The pilot rejected that scope on
20 December 2026. Their decisions about signals, runs, landings, halts, the
clock, counters and the corpus are carried here where they still hold;
everything in them that refuses "on an event-driven machine", keeps
`sim.move`, `trigger`, `drawing()`, `usePlay()` or leaves the other kinds
untouched is superseded.

### What exists today

`Sim.__init__` (`machinome/simulation/sim.py`, lines 122-230) asks what a
machine is before anything is bound: `tree_declares_states(node)` at line
130 sends a tree with a `State` to the event-driven executor
(`simulation/clocked.py`, class `Clocked`, 2,379 lines), a root declaring
`Time.running()` to the mechanistic one (`simulation/run.py`, 1,691 lines,
over `simulation/program.py`, 5,378 lines), and anything else to the stepped
loop in `sim.py` itself (`DriverState` ramps over integer ticks). Every
member of `Sim` then dispatches again (`_not_clocked`, `_clocked_only`,
`_running`). The document has three shapes (`core/serializer.py`: versions
2 to 4 posed; 5 to 7 and 9 to 13 with the `program` block; 8 with the
`clocked` block; 14 a colour chosen by a state). The viewer has two
runtimes (`widget/src/run`, 8,719 lines outside tests, and
`widget/src/clocked`, 2,267) and three page handles.

The event-driven executor does not stand alone. It imports its locator from
`program.py` (`clocked.py` line 53: `JumpPlan`, `_KinkCuts`, `_shape_of`,
`far_side_of`, `_branch_of`, `_along`, `_deduplicated`, `_on_surface`,
`_plan_of`, `_argument_graph`, `_published_plan`, `_placeholder_prefix`,
`checked_expression`, `TooManyCrossings`, `_MAX_CROSSINGS`,
`_CROSSING_TOLERANCE`, `_Jump`), and lazily `_units`, `_qualified`,
`_compiled_spans`, `qualified_coordinates`, `LandingInvariantError`,
`_restore`, `_snapshots` and `_unlanded`. The viewer's `clocked/` imports
`nextAfter`, `evaluateExpression`, `JUMP_PRIMITIVES` and the `PathHost` and
`ProgramJump` types from `run/jumps.ts` and `run/program.ts`. Those pieces
stay; everything else of the two mechanistic engines goes.

## Goals / Non-Goals

**Goals:**

- One engine and one set of words for every machine, with no property,
  branch, document block or page handle that names or asks what a machine
  is.
- Everything the ratified list says a model, a test, a page and an app
  write, on every machine.
- The cost of the event-driven engine kept: a run with one signal on its
  way does the work today's request does on the same travel, pinned by
  deterministic counters; a machine at rest, and a motor nothing reads, do
  no solving.
- Every removed word refused with a message saying what to write.
- Films of a take keep working, with their check of the viewer; a film on
  the loop is refused naming `Take`.
- Phases that each end with the framework's simulation suite green.

**Non-Goals:**

- Migrating any project. The catalogue is migrated on worktrees of the
  same name, each with the pilot's clearance, after phases 1 and 2.
- A timescale a model declares. Nothing in a machine states one today and
  the note leaves it unsaid; the viewer's speed stays the one timescale.
- Anything the seven known unsolved points would need beyond refusing by
  name (section 24); in particular no word for a swing, which reads the
  part its machine's signal turns (ruling 15).
- New film features.

## Decisions

### 1. The one engine is `clocked.py`, grown

What stays, unchanged in behaviour: the bank of drivers and states by
qualified id; `compile_clocked` and `_compiled` (committing relations, their
event levels, their laws called with the bank's numbers); `compile_bounds`
with `_Chains` (every bounded coordinate composed into one expression over
the bank); synchronous reads at an event; one event per identical landing
float; atomicity (a refused run commits nothing, `_posed` re-poses the
previous bank); one pose at the end of a run; the identity as a digest of
`described()`; `published()` as the projection a document carries; the
`TooManyEvents` cap of `_MAX_CROSSINGS` events of one relation (counted,
since ruling 20, over the events one relation fires in a row with no time
passing between them, never over a run: "Open Questions", item 3).

What it gains, each in its own section below: the clock in every bank;
signals; the run as one request over a path in time; landing in the one
moving name or the clock; the two corrections; second-degree levels; the
memory kept at signal instants; `rate=` and `Play` on that memory; halts;
`every` and `at`; zero duration; instructions as named signals; controls.

`Sim` constructs this engine for every tree. The line `clocked =
tree_declares_states(node)` and the three branches after it go; so do
`_not_clocked`, `_clocked_only`, `_running`, the `clocked` and `running`
properties, and `_refuse_control_without_a_run`.

### 2. Signals

`sim.signal(name, to=value, duration=seconds)` and `sim.signal(name,
by=travel, duration=seconds)` take exactly one of `to` and `by`, in the
driver's design units, converted once through its declared scale as an
instruction's target is today (`Driver.native`). The call returns nothing
(ratified 20 December 2026), moves nothing, commits nothing and poses
nothing.

A signal starts at the instant the clock stands at when it is sent, from the
value its input stands at then; `by=` is measured from that value. It
carries its input straight to its target over its duration and leaves it
exactly at its target from its end instant on. The end instant is computed
once, when the signal is sent, as start plus duration. A signal with no
duration takes one second (the pilot, 18 December 2026: "we can have 1s as
the default"). Every signal sent before a run starts at the run's start and
takes effect in it together. A new signal on an input that has one on its
way replaces it, from where the input stands at that instant; the rest of
the replaced one is forgotten and its status is `cancelled`. A signal's
status is one of `active`, `completed`, `blocked`, `cancelled` (ruling 4,
the words of today's mechanistic `Command`).

Refused when sent, by name, changing nothing: both or neither of `to` and
`by`; a duration that is negative, not finite or not a number; a name that
is a declared state; the name `time` (the clock is not a signal;
`sim.run` advances it); a name nothing declares, listing the declared
inputs and instructions; `to`, `by` or `duration` on a named signal (the
ratified text for `to` and `by`, ruling 7 for `duration`); a
zero-duration signal where a part's position reads the input
(section 13); a signal that would make a level of degree above two with the
signals already on their way (section 6).

*Not taken:* `by=` added to the target of the signal it replaces. It would
make a signal depend on one that never arrived; a page that wants two
presses to add up sends `to=` that sum itself.

### 3. A run is one request over a path in time

`sim.run(seconds)` lets `seconds` of machine time pass as one request. Its
path runs from the instant the bank stands at to that instant plus
`seconds`; along it the clock and every input with a signal on its way move
together and every other bank value stands. The path is piecewise straight
in (clock, moving inputs) and breaks where a signal arrives, where a stop
halts one, at a memory capture (section 8) and at an `every` or `at`
instant (section 12). Everything today's request does (the clip, exact
events, the far-side landing, synchronous reads, path order, atomicity, one
pose at the end) is done piece by piece, unchanged.

`sim.run(0)` is admitted: the clock does not move and only the zero-duration
signals take effect. Negative or non-finite seconds are refused, naming the
instant the machine stands at.

The spike built this as a private `_advance(seconds)` with `_set_motion`,
`_piecewise`, `_clip_piece`, `_clip_joint` and `_next_event_path`
(commit `644ed696`, `clocked.py` +637/-1). Its answer 1: each of today's
requests done as a run with that one input gliding over the run is
bit-identical (events, order, landing floats, values written, final states)
on both counter fixtures and the three machines.

What a run returns (ratified 20 December 2026, "1: accept recommendation";
words ratified with the Python half the same day): `origin` and `end`, the
two instants; `commits`, one per event in order, each keeping `relations`
and `targets` and giving `time` (the instant) and `signals` (where every
input with a signal on its way stood at that event) where today's `Commit`
has `fraction` and `value`; `stops`, each keeping `coordinate`, `side` and
`bound` and giving `time` and the `signals` it halted with where each was
halted; `signals`, per signal that was on its way during the run, `admitted`
and `status`. The result is a `Run` (ruling 3); `admitted` is the travel
since the signal was sent, in the input's units, and `status` one of the
four words of section 2 (ruling 4). `sim.commits` and `sim.stops` stay the
bounded rings `record=` asks for, now filled by runs.

What the machine keeps between runs for that list is bounded (task 3.16):
for each input the signal on its way and no more than one replaced signal,
the one a run has listed and that was replaced since, which the next run
lists `cancelled` once. A signal sent and replaced with no run between is
listed by no run. A page whose machine is stopped, its slider dragged,
sends signals without end and no run; as first built the machine kept
every one until the next run and that run listed them all.

*Not taken:* one request per signal, run one after another. Two signals
moving together would be taken as two motions in sequence, and an event
reading both would see each at the wrong moment; that is the car's "one
step late" read the spike removed (car `motor_base` -761.458 read at its own
instant against -752.5 read a step late).

### 4. Locating an event when several names move

On each piece a committing relation's level, or a bound's, is classified
over the set of names that move on that piece and that it reads: straight
(affine or kinked by `abs`, `min`, `max`) in that set, of degree two, or
neither. The classification is structural, as today's per-input one is
(`_standing_except`, `_shape_of`), made once per set and kept. Nothing is
published for it: the viewer derives the same shapes at load from the
per-input shapes the document already carries (spike, viewer stage:
"what several moving inputs need is derived at load"). Spike names:
`Committing._joint_jump`, `next_event_joint`, `_JointSteps`,
`_standing_except_all`.

A relation that reads no moving name on a piece is not examined
(today's `moves_with` and ADR-124's rule, carried over). This is what keeps
a run with one signal at today's counters.

### 5. Where an event lands, and which comes first

An event lands in the one moving name its level reads, otherwise in the
clock (spike finding 3). Landing in the moving input keeps a run with one
signal bit-identical to today's request; landing everything in the clock
was measured to move a law's reading by an ulp (396.00000000000006 for
396.0). Two relations are one event exactly when they landed in the same
name on the same float. Two crossings at one instant landed in different
names are two events, taken in the order the bank lists those names, so
declaration order is never observable. As built (21 December 2026): that
order is the sorted order of the names, the one `sim.state` lists; an
event later in it fires only where its level still rises over what the
earlier ones committed. No tolerance decides either.

The next event is the one that comes first in time, not the one solved at
the smallest fraction (finding 2, the second correction below).

### 6. Second-degree levels

A level is solved in closed form when it is of degree two in the clock
along a piece: a product of two names moving together (the car's selector
bound `shift*select`; `floor(a*time)`), or a part whose rate glides
(section 9). It is located by one square root per monotone stretch, the
piece split at the parabola's vertex, then landed by the existing far-side
walk (`far_side_of`): the square root never decides a landing (rate spike:
of 107 landings, 66 the first double at or past the exact instant, 39 one
double early, one three doubles early, one one double late, the same
distribution as straight levels today). Node recomputed 29 of 29 square
roots bit-identically (`runs/parity.txt`).

Still refused, by name, naming the level as written and the names it reads:
a level of degree above two along a piece (three moving names multiplied;
a gliding-rate part multiplied by a gliding input); a jump inside a bound
whose argument is of degree two (spike `clocked.py:2917`); a piecewise cam
(`piecewise`, a kinked argument) over a part whose rate glides; a rate that
multiplies two sources gliding together; a rate curved in a gliding source
(`R*sin(throttle)` with the throttle gliding). The refusal is made when the
signal that would make the names move together is sent, and nothing
changes. *Not taken:* refusing the run, which in the viewer would stop time
for a frame nobody can fix.

### 7. The two corrections

Both are defects of the event-driven engine as it ships, recorded in
`workflow/warts.md`, last section of 19 December 2026. Both are corrected
first, in phase 1, red-first on today's request, before anything else.

1. **The branch before a crossing is read where the path resumes**, not at
   the midpoint between the resuming point and the crossing (finding 1).
   `Committing.next_event` in `clocked.py`, the `else` branch at lines
   215-217 (`(edges[index] + where) / 2.0`); the viewer's
   `widget/src/clocked/events.ts` line 228. Reproduction: a fixture with
   `at = floor(crank / 36)`; `move('crank', to=251.99999999999997)` then
   `to=254.99999999999997` leaves the teeth at 6 with no event, where 251
   then 255 gives 7 (`lost_event.py`). On a 6000 rpm engine run frame by
   frame the defect loses 7 of 499 turns and then 490 of 500 sparks (rate
   spike).
   As built (21 December 2026): for the first crossing of a path that
   does not start on a surface. Read behind a surface the path starts
   on too, as the spike read it, one long request and two short ones
   disagree on the corpus's `Ceiling`; that case keeps today's rule,
   and the step it loses is in `workflow/warts.md` (`evidence.md`,
   1.4). The second correction was reproduced on one input moved by
   today's `move`, which the spike had not managed.
2. **The next event is chosen by its landing instant**, not by solved
   fraction (finding 2). `Clocked._next_event`, line 2305
   (`where < earliest[0]`); the viewer's `machine.ts` line 213. Shown only
   with several names moving (the `Mixer` fixture lost its tick at
   t = 2/3); the red test is written on the joint fixture if it cannot be
   reproduced on one input.

Neither correction changed any event on the three machines.

### 8. The clock, and the memory kept at signal instants

Every bank holds `time`, in seconds, from `0.0`, under the bare id the
state delivery already reserves (`CLOCK_NAME` in `motion/ports.py`). It is
a float advanced by addition, as today under `Time.elapsed()`.
`sim.time`, `sim.state['time']`, `Sim(model, state={'time': ...})`,
snapshots, `restore` and `reset` treat it as they do under that base today.
No model reads it (ruling 14): `self.time` is refused (section 22), so the
pose binds no node's time, and the `visit` binding `Clocked.pose` makes
under `Time.elapsed()` today (lines 1862-1873) goes. The clock enters a pose
only through the position of a part a `rate=` relation moves (section 9).
Time never runs backwards (today's refusal, `move('time')` to an earlier
instant, becomes `run` of negative seconds).

A run's end is computed by the same addition as a signal's end instant, so
`sim.signal(x, ..., duration=d)` then `sim.run(d)` always arrives exactly,
and a page that waits for a signal's promise before sending the next never
overlaps two. A sum of arbitrary shorter runs can stand a hair short of a
signal's end (finding 5: 240 additions of 1/60 give 3.9999999999999907);
the next run carries it the rest of the way. *Not taken:* an integer or
rational clock (sixty runs of the float 1/60 still do not sum to one, and
the viewer would pay exact arithmetic every frame); ending a signal within
a margin of its end instant (a tolerance, which the engine forbids).

**The memory.** For `rate=` (section 9) and `Play` (section 10) the engine
keeps values the developer does not declare: per `rate=` relation, what the
rate has carried, the instant of the last capture, the rate at that instant
and one branch per jump of the rate law; per `Play` relation, the held
position. They live in the bank under ids the engine mints, as the minted
`own` name is minted today (`_own_name`, published as `clocked.own`), so a
snapshot restores a machine exactly and a film's recorded bank poses it.
They are not listed in `sim.state`, which shows what the model declares and
the clock; a part's position is read from the part,
`sim.node.<part>.<joint>.value` (ruling 8). They are
captured when a signal on a source starts, is replaced, ends or is halted;
when an event writes a state the rate or the play reads; and when a jump of
the rate law changes branch. A capture breaks the run's path; it is not an
event and is not reported.

Snapshots carry the bank and not the signals on their way: `restore` and
`reset` end every signal on its way where it stands (finding 8: the spike's
private clock and motions survived both). *Not taken:* carrying signals in
a snapshot, which would change its shape for every caller.

As built (21 December 2026): a snapshot taken while a rate glides holds the
rate the glide started from. Restoring it ends the glide, so the motor is
captured at the restored instant with the rate its inputs give there; the
part stands where it stood, bit for bit, and the motor's memory then
differs from the snapshot's (found by a test: restored as taken, a switched
motor reached 20.625 where the closed form gives 19.125).

### 9. `rate=`: a part that goes at a rate while a signal is on

Ratified 20 December 2026 ("ratified"), alone, as a law of several sources,
and together with `law=` or `ratio=` on the same relation. For the Pobeda
car's engine, the astrarium's motor and the marble machine's four motors.

- `enabled.drives(shaft.turn, rate=6)`: a number reads one source; the shaft
  advances 6 of its units a second for each unit of `enabled`, so an input
  of range 0 to 1 switches it.
- `(key & throttle).drives(crankshaft.turn, rate=engine_speed)`: with
  several sources the rate is a law factory, called once with the realized
  owners as a law factory is today, returning a callable over the sources'
  values.
- `(angle & running).drives(crank.turn, law=set_angle, rate=motor)`: the
  part stands at the position law plus what the rate has carried.
- A rate law may read the driven part itself among its sources (the
  astrarium's `(enabled & wind & shaft.turn).drives(shaft.turn,
  rate=powered)`); a position law may not (section 16).

The part's position is
`position + carried + (time - since) * (rate_then + rate_now) / 2`, which is
exact when the rate is straight in what glides between two captures
(signals move their inputs linearly, so such a rate varies linearly in
time). It is published as that expression over the bank, the memory ids and
the clock (section 19), so a pose needs no special evaluator in either
runtime. While the rate is zero the part holds and resumes from where it
stood. No state, no event and no time is declared for it.

A coordinate driven from a part a `rate=` relation moves (a gear train
after a motor, a crank's connecting rod, a swing stated as a law of a
turning part) composes its chain through that part's expression, as a
chain composes through any intermediate port today. With `self.time`
removed (ruling 14) this is how every machine that moved with its timeline
moves: the part the formula of time turned gets a motor on a driver that is
on by default (`on = Driver(default=1)`, `on.drives(part, rate=...)`), and
everything after it follows by the relations it already states.

What the spike showed: every position at a scripted instant bit-identical
to an independent closed form (`reference.py`, `fractions.Fraction`) on the
switched motor, the engine, the engine through zero rate and the marble
crank; a position and a rate on one relation (720, 900 and 315 against the
closed form); events reading such a part found by the square root of
section 6 (turns at 8/7 s and 4 s; through zero rate 0.6127, 1.3873, 2.0).

As built (21 December 2026). A rate reads declared inputs, declared states
and its own part, and its own part only to switch (inside a comparison, a
`floor`, a `ceil` or a `sign`): read outside one, the part has no closed
form between two captures, and it is refused at construction, as are a rate
reading a part another relation moves, a remainder in a rate law and a
switch inside a switch. Each switch of a rate law is located as an event is
and fires either way; it is not reported, and its changes count toward a
row with no time passing between them (section 1; "Open Questions", item
3), which is how the part driven against a slower stop is refused. An
event names a motor's part among its sources only where the motor is stated
earlier in the same class body; a part after the motor (a gear) is read by
writing the level over the motor's part. On the stepped and mechanistic
paths a motor's part stands still until every tree is on the engine
(phase 3).

**A motor nothing reads costs nothing:** 0 `next_event` calls, 0 level
evaluations, 0 solves at rates 6 and 6000, over one request of 10 s or
1000 s and over 60 or 6000 frames, about 0.06 ms a request, the final
position bit-exact.

Refused at construction, by name: a rate curved in a source when an event
reads the part (spike `clocked.py:797`). A bound whose level reads a part a
`rate=` relation moves was refused too in this design as first written
(the clock cannot be halted, so such a stop has no signal to halt); by
ruling 18 it is judged as a range the engine cannot follow is (section 17):
not compiled as a stop, checked where a run ends and at scheduled instants,
a run that ends beyond it refused. A model that wants its motor to stand
against a stop states the stop in the rate law, which may read the part it
moves (the astrarium; the car's brake freeze).

### 10. `Play` on the memory

Ratified 20 December 2026 ("keep it"); the developer still writes
`source.drives(follower, law=Play(low, high))`. For the vault lock's wheel
pack (`Locks/Vault_with_combination_lock`, `simulation/kinematics.py`, three
pickups in a chain).

Between two captures a signal moves its input one way, so the follower is a
plain formula of the source and of where it was held when the signal
started: `max(source - high, min(held, source - low))`, the play keeping
`source - follower` between `low` and `high` as it does today (the
baseline's `Play(low=-329, high=3)`: the source at 1590 holds the follower
at 1587). A chain of plays
stays exact, each output moving one way too. `held` is captured at every
capture instant of the source (section 8). The source may only be a driver
or another play's output in one chain (today's rule, `concepts/running.rst`
and `_validate_play_graph` in `program.py`), checked at construction. A stop
reached through a play chain halts the signal on the chain's originating
input (today's requirement "Stops through play chains locate the
originating request", carried over). Nothing in this is measured: the note
records it as reasoning from the law's definition.

### 11. Halts: a stop halts the signals it blocks, never the clock

The pilot, 19 December 2026: "Stops: a machine stop if its inputs stop,
otherwise what can be stopped is time." At the start of a run every
compiled bound reads its threshold and its own coordinate once, as today.
Along the path the earliest point at which any bound's level would exceed
its threshold is located piece by piece, by the solver and landing rule of
sections 4 to 6. There every input with a signal on its way that the bound's
level reads halts: it stands at the landing and its signal ends there with
status `blocked`. The clock goes on, the other signals go on, and the path
continues, so a later bound may halt another signal in the same run. A
signal halted at zero travel ends at once. Events are located on the halted
path only. The end-of-run judgement of every bound over the final bank, and
the refusal of a run whose own commit carries a coordinate out of range,
are today's (`Clocked._judged`, `_commit_out_of_range`). This is the spike's
finding 6 choice.

*Not taken:* halting only the input pushing into the bound (a level reading
two moving inputs does not say which one pushes); halting every signal;
ending the run (which stops time); keeping a halted signal waiting to resume
(an input that keeps going, which no machine has asked for).

A strict surface reached exactly where a signal arrives or a run ends lands
one representable value beyond and fires when a later motion carries past
it; a non-strict one fires there (finding 7, today's containment rule).

### 12. `sim.every` and `sim.at` on every machine

Ratified 20 December 2026 ("Keep them."). Today both are refused on an
event-driven machine and count ticks on the others.

`sim.every(period, fn, *args)` calls `fn(*args)` at every instant that is a
whole multiple of `period` (computed as `k * period`, never accumulated, as
ADR-083 required of ticks), after the machine has been posed at that
instant. `sim.at(t)` registers what to do at instant `t`, which may not be
before `sim.time`; `sim.at(t).run(fn)` calls `fn(sim)` after the machine is
posed at `t`, and `sim.at(t).signal(name, ...)` sends a signal that starts
at `t`, with the words of `sim.signal` (ruling 6; it replaces
`sim.at(t).trigger`). Actions due
at an instant run before the cadences of that instant, as today (`_fire`
then the slots). A run crossing scheduled instants is split there into
consecutive requests; no instant needs to be a multiple of anything, since
there is no step. `cadence_costs` and `assertion_stats` stay.

Splitting a run at an instant is the same as two runs, so it changes no
event (the first correction removes the one way a split could lose one).
The cost is a pose at each scheduled instant, which is what a stepped test
pays today at each tick it asserts on.

**Tests, snapshots and pages at an instant** (ruling 10). The decorators
`@testing_instant(t)` and `@testing_steps(n, end=)` keep their names. An
instant is elapsed seconds: the runner builds the machine at rest,
constructs the engine, and runs it to the instant with the signals that are
on by default (every driver at its declared default, motors included) and
nothing sent, finding the events on the way; the test then sees the machine
as it stands. `@testing_steps` states its end (`end=` is required, as no
loop gives one); its instants are consecutive runs from the same rest, so
each is the same as a run from rest to it. `set_keyframe(t)` means the same
instant. `machinome snapshot --time`, `machinome viewer capture --time`, the
export page's `?t=` and the Sphinx directive's `:t:` take that meaning, the
viewer running the machine to the instant before it draws. `--fps`,
`--frames`, `?autoplay=` and `:autoplay:` go, each refused naming what to
write (section 22). By ruling 17 `set_state(inputs)` says where the
inputs stand when the machine starts, in place of their declared defaults,
with no signal and no time passed and the memory at its defaults; `time=t`
in the same call runs the machine from that start to `t`, so
`set_state(time=t)` alone is `set_keyframe(t)`; `clear_keyframe()` returns
the tree to rest. A start the memory disagrees with is known point 7,
shown red first in task 3.8. Counted in the catalogue's
main checkouts on 20 December 2026: `@testing_instant(` on 543 lines, 447
of them at instant zero, which is rest; `@testing_steps(` on 264.

### 13. Zero duration

Ratified 19 December 2026: a signal of `duration=0` changes its input at
once, as a request does today, and is refused where a part's position reads
the input. It moves first in the next run, at the standing clock, along one
straight path of its own together with every other zero-duration signal sent
with it; every event on that path is located; then the clock starts moving.
As built (21 December 2026): an event level or a bound reading two inputs
that both have a zero-duration signal on their way is refused when the
second is sent, by name, saying to give one of them a duration. Section 5
lands a level that reads several moving names in the clock, and this path
has none. Whether a machine of the catalogue needs it was not searched:
no project sends signals yet. Told to the pilot with the phase.

A part's position reads an input when a published pose expression of the
tree names it: a part's placement or a flexible part's shape, directly or
through a published binding. The set is derived from the symbolic pose the
build path already renders, once, the first time a zero-duration signal is
sent, and kept; the viewer derives it from the same expressions at load.
Two exclusions: a colour chosen by a state is not a position; and an input
read only by the rate law of a `rate=` relation is not a position read,
since switching a motor changes its speed and not where it stands. That is
what lets an on/off signal change at once ("a signal that only triggers may
change in zero time by the ratified rule", the note on continuous signals).
A state an event commits still changes at the event's instant, whatever
reads it. An `Instruction` with `duration=0` on such an input still
constructs; it is refused when it is signalled, with the same message
(*not taken:* refusing it at construction, which would make a model
unloadable for a declaration that is only wrong when used). Counted on
20 December 2026: 52 `duration=0` lines in the catalogue.

### 14. Instructions are named signals; inputs and instructions share names

Ratified 20 December 2026: "yes, remove trigger, signal is enough."
`sim.signal('Home')` sends the signals the instruction `Home` states:
`targets=` as `to=`, `by=` as `by=`, each over the instruction's `duration`
in machine seconds. An instruction naming several drivers is several
signals sent together (the robot arms' instructions; the note's sixth
point). The refusal in `compile_clocked` of an instruction naming more than
one driver (lines 443-465) goes; the refusal of one targeting a state
stays.

Inputs and instructions share one set of names. A class that declares a
`Driver` and an instruction under one name is refused when the class is
created (`NodeMeta`), naming both; the qualified rule makes a clash between
classes impossible. The catalogue was not searched for one.

`Instruction` itself is unchanged: `targets=` or `by=`, and `duration`. A
named signal takes no `to=`, `by=` or `duration=` (the ratified text for the
first two, ruling 7 for the third): the instruction states its own time.

### 15. Controls on every machine

Ratified 20 December 2026: "I want to have controls on parts on the unified
model." Today a control is refused outside `Time.running()`
(`_refuse_control_without_a_run`, `sim.py` line 670, and the serializer's
walk), by scope and not by dependency: `control.py` says "A control MOVES
NOTHING. It names a request the run already accepts".

In the one model a `Button(part, instruction)` sends the named signal and a
`Turn` or `Slide(part, input)` sends signals on its input as the hand
drags. The axis and pivot of the gesture are read off the tree as today
(`_posing_joint`, `_selected_joint`, `_published_span`). The two things the
mechanistic program supplied are replaced:

- **Reachability** (an input that cannot move the control's part is
  refused): the free names of the part's coordinate chain (`_Chains.of`)
  must include the input.
- **Travel per unit of input** (`per_unit`): today `Program._per_unit`
  measures the program's response to a displacement of `2**-20` seeded by
  `_control_displacement`, in both directions, and publishes the forward
  reading (`program.py` lines 3085-3125). The one model evaluates the
  coordinate's chain at the rest bank and at the rest bank displaced by the
  same seed, in both directions, and publishes the forward reading. For an
  affine chain the number is the same exact power-of-two division. A
  control whose two readings are both zero is refused as today.

The time a drag's signals take is the viewer's: the pilot's idea of
20 December 2026, "the slider moves the input following the time scale.
onslide on one side measures the percent, calculate the timescale, and
signal for it to follow. should work." The note's reading, not checked with
him: each move of the hand sends a signal to where the thumb is, over the
time the hand took, converted to machine seconds by the timescale. The
viewer's companion shows it on a real page before the panel's drag is
built. Projects: the Curta (the pilot's example), the three Pascalines, the
two Polenis, the door bolt.

### 16. What the engine refuses because it integrates nothing

The one model is the event-driven engine grown, which evaluates every law
at a point. These mechanistic abilities therefore go, each restated per
project with a `State` and `commits` as the event-driven Curta did (the
note's tenth point; "no further framework ability is needed" was told to
the pilot on 20 December 2026):

- a position law that reads the coordinate it drives (ADR-121):
  `_Chains._law` already refuses it for a bound ("A retained read is a
  HISTORY"); the one model refuses it at construction for every relation;
- a dependency cycle broken by selection (ADR-122): `_Chains._of_slot`
  already refuses a cycle; the block pre-pass (`_block_members`,
  `release_tree`) goes;
- a law whose jump the mechanistic engine subtracted: it is evaluated, and
  the part leaps. Nothing can refuse this structurally; the refusal of
  `Time.running()` is what makes every such model be rewritten knowingly.

### 17. A machine with no `State`, on the same engine

**Its bank** is its drivers and `time`; a `rate=` or `Play` relation adds
its memory. **Its compile** is `compile_clocked` over no committing
relation (returns `()` after its checks) and `compile_bounds` over its
ranged joints. **Its document** is the one form (section 19) with an empty
`commits` list. **Its identity** is the digest of its `described()`, so
`sim.identity` exists on every machine (today refused outside the
event-driven kind).

**Its cost.** A run with no signal on its way and no `rate=` part moving
examines no relation, evaluates no level and no bound, and poses once at its
end and once at every `every` or `at` instant inside it. A run with signals
on their way examines only the bounds whose levels read a moving input; a
motor that nothing reads examines nothing (section 9); there are no events.
This is the gate for the seventy-odd repositories posed today: a stepped
test of `n` ticks posed `n` times; the same test with `every(dt)` poses the
same `n` times and does nothing else. Pinned by a counter test on a fixture
with no `State` (task 3.3).

**Its motion.** A machine posed today that moved with its timeline (a
windmill's sails, a strandbeest's crank, a clock's train) reads no time
after the change (ruling 14). In its project's migration the part its
formula of time turned gets a motor on a driver that is on by default, and
an instant test runs it from rest (section 12). Counted for this plan: of
the catalogue's 74 Python files that read `self.time` as a word in their
main checkouts, the 99 lines of code are 68 plain multiples of the time
(a motor), 9 one-pass ramps clipped at their end (an `Instruction`, or a
driver a signal carries over the pass), 10 periodic formulas (a law of a
turning part, where the machine has one; see "Open Questions", item 2), and
12 others (sequences of several legs, a polynomial gear ratio, the Enigma's
algebra studies), which become laws of a driver one signal carries.

**Construction.** `compile_bounds` composes a chain for every ranged joint
at construction, which a stepped `Sim` never did. Two consequences, neither
measured:

- a cost at `Sim(...)` proportional to the ranged joints, paid once;
- a range on a coordinate that the model positions by its own code in
  `simulate()`, or through a law curved in the input (a robot's inverse
  kinematics), cannot be followed as a stop: `_Chains._of_slot` refuses the
  first ("bound BY HAND"), `_constrained` the second (`_curves`). By
  ruling 13 such a range is not compiled as a stop: it is judged where a
  run ends and at each `sim.every` instant, and a position beyond it
  refuses the run, which commits nothing; where the engine can follow the
  part, a range is a stop (section 11). Phase 3 counts the cases in the
  framework's fixtures and the catalogue, for the record.
- a third, met by task 3.12 on the abacus and corrected by task 3.14: the
  compile addressed every joint coordinate by a qualified id, whose
  segments must be identifiers, so a joint on a repeated or list-held
  child, or under a node given a name with a space, refused the whole
  simulation, where a stepped `Sim` ran it. As built, the engine's table
  of joint coordinates is keyed by the part's path of linked names with no
  rule on its segments (`Column 9.earth_beads-3.travel`), which is also
  the name a stop, a judged range and a refusal give it; a published
  expression never names such a coordinate, a bound's position being
  written over the bank. What a developer addresses by name keeps its
  refusal: a `Driver` or a `State` declared on such a child, a `Bound`
  that reads such a child's coordinate, and a part on such a child moved
  by a `rate=` relation or followed through a `Play`, whose id is a free
  name in what the document publishes. No model of the catalogue could
  state the last two before this change; a project that needs one at its
  migration brings it as a finding.

### 18. What is deleted, in what order

The order keeps the suite green at the end of each phase; nothing merges to
`main` before the end, so a phase may leave a path that a later phase
deletes.

- **Phase 1** adds signals and runs to the event-driven executor and removes
  `sim.move` and `sim.trigger` from it. The stepped and mechanistic paths
  keep theirs until phase 3 deletes them with their tests.
- **Phase 2** adds `rate=`, the memory and `Play` on the one engine. The
  mechanistic `Play` and `time.drives` stay until phase 3.
- **Phase 3**, in this order:
  1. controls compiled from chains (section 15), red against the running
     fixtures' published `per_unit`, while the mechanistic compile still
     exists to compare with;
  2. instructions as named signals, several drivers allowed; shared names;
  3. every tree on the one engine: `Sim` stops dispatching; the stepped
     loop, `DriverState` ramps, `RampProgram`, `dt`, ticks, `trajectory`
     and `ScenarioTest.dt` go; the stepped tests
     (`test_simulation_sim.py`, `test_simulation_scenario.py`,
     `test_simulation_drivers.py`) are rewritten as signals and runs;
  4. the `Time` declarations refused (`motion/ports.py` class `Time`
     becomes the refusal); `self.time` refused (`read_time` in
     `node/assembly.py` becomes the refusal, ruling 14); `time.drives` and
     `time.commits` go with it; `tests/test_time_base.py` rewritten; the
     test decorators, `set_keyframe` and the test runner take elapsed
     seconds and run the machine from rest (section 12, ruling 10);
  5. the mechanistic engine deleted: `simulation/run.py`,
     `simulation/trajectory.py`, `simulation/contact_proof.py`,
     `simulation/follow.py`, `simulation/profile.py`, the integrating parts
     of `simulation/program.py`, `RunBinder` and `run_owned` in
     `motion/ports.py`, the self-read and `Follow` branches of
     `motion/couplings.py`, the `_profile_call` hook of
     `expression_graph.py`; the serializer stops publishing `program`
     (no root can declare `Time.running()` any more); every
     `tests/test_running_*`, `test_*follow*`, `test_*profile*`,
     `test_time_drive_corpus.py`, `test_source_timing_document.py`,
     `source_timing_compatibility.py`, `running-corpus.json`,
     `time-drive-corpus.json` and the tools that generate them
     (`generate_running_corpus.py`, `generate_time_drive_corpus.py`,
     `generate_source_timing_fixtures.py`) deleted, each deletion named in
     the phase's record with what replaced the behaviour it proved;
  6. the kind words out of the code and the names (section 21).
- **Phase 4** changes the document (section 19), with the viewer's
  companion; until then the producer keeps the version 8 `clocked` block
  for machines with a `State` and versions 2 to 4 for the others.

**What of `program.py` the engine keeps** is extracted, before phase 3
deletes the rest, into a module the engine owns (an internal file; its name
is the builder's choice and nobody imports it): the jump vocabulary and
locator (`_Jump`, `JumpPlan`, `_KinkCuts`, `_shape_of`, `_plan_of`,
`_argument_graph`, `_skeleton`, `_degree_of`, `far_side_of`, `_branch_of`,
`_along`, `_surfaces`, `_deduplicated`, `_merged`, `_on_surface`,
`_ordinal`, `_from_ordinal`, `_unlanded`, `_too_many`,
`LandingInvariantError`, `TooManyCrossings` renamed per section 21,
`_MAX_CROSSINGS`, `_CROSSING_TOLERANCE`); the expression checks
(`checked_expression`, `_graph_of`, `_only_jumps`); publication helpers
(`_published_plan`, `_placeholder_prefix`, `_renamed`); the tree walks
(`qualified_coordinates`, `_units`, `_qualified`, `_compiled_spans`,
`_contributed_span`, `_qualified_reads`, `_checked_bound_graph`,
`_compiled_bound`, `_compiled_reading_bound`, `_declared_coordinates`,
`_snapshots`, `_restore`); the controls compile (`_compiled_controls`,
`_Control`, `ControlError`, `_control_displacement`, `_posing_joint`,
`_selected_joint`, `_published_span`, `_placed_geometry`,
`_checked_instruction`, `_checked_input`); and `_validate_play_graph`.
The list is read from the imports today; a builder confirms it with the
import graph before deleting.

### 19. The one document

Ratified 20 December 2026: "Only the new form. 0.9 bundles the viewer in the
application, so the loss is not that much." Every machine publishes one
form, version 17 (ruling 9). The number was 15 when the plan was written;
the materials campaign, merged into main on 20 December 2026, took 15 (a
conditional) and 16 (a look), and both are part of the one form.

- **The `machine` block** is today's `clocked` block renamed (ratified:
  "`Clocked` becomes `Machine` ... in the document's block"): `identity`,
  `clock`, `own`, `commits`, `bounds`, `limits`, and new lists for the
  `rate=` relations and the plays, named `rates` and `plays` (ruling 9);
  `clock` keeps its field and always reads `"time"`. A rate entry publishes
  its sources, its driven
  coordinate, its position law graph or none, its rate law graph, its
  memory ids and, per input that can move it, its shape; a play entry its
  source, follower, `low`, `high` and memory id. The part's placement in
  the tree is the expression of sections 9 and 10 over the bank, so the
  tree poses with no knowledge of either.
- **The clock** is published as the free name `time` in the formulas where
  a motor reads it, which is the only place a document names it, since no
  model reads time (rulings 9 and 14); a version 8 document of a root
  declaring `Time.elapsed()` names it so today. `$t` is never published.
- **Removed**: the `program` block; the `animation` object (`fps`,
  `frames`, `loop`), which only paced the timeline (ruling 9); everything
  versions 5 to 13 added for the mechanistic engine. `drivers`, `states`,
  `instructions`, `controls` (now on every
  machine), `bindings`, `layers`, markings, colours, conditionals, looks
  and the tree stay as version 16 has them.
- **Identity**: `described()` always lists `clock time`, and gains a line
  per rate and per play relation. Every identity changes once, so every
  recorded snapshot and every film take is refused until re-recorded;
  that is intended, a bank taken against one machine being meaningless
  against another.
- **Old versions**: the viewer opens only the new form and refuses every
  older version by name, saying to export again. The framework's own
  committed exports (`docs/_exports`, `tests/clocked_documents`, the
  corpus) are regenerated.

### 20. One conformance corpus

ADR-111 makes a corpus the contract between the Python engine and the
viewer's solver. Today there are three (`tests/clocked-corpus.json` with
`tools/generate_clocked_corpus.py`; `tests/running-corpus.json`;
`tests/time-drive-corpus.json`). The one model keeps one: the event-driven
corpus and its generator, renamed (section 21), its steps becoming
`signal`, `run`, `restore` and `reset`, each run recording the result of
section 3 and the bank after it. The generator refuses a corpus missing
any of: two signals moving together; an event landed in the clock; a halt
of one of two signals; a replacement; the two corrected cases; a refused
signal; a zero-duration signal admitted and refused; `run(0)`; a machine
with no `State`; a motor read and unread; a rate gliding through zero; a
position and a rate on one relation; a play chain; a second-degree level; a
refused product of degree three. The viewer copies the file byte for byte;
its replay test pins the bytes. The warts entry of 20 December 2026 (the
viewer's copy lacks `EndpointRelease`) is closed by the regeneration.

### 21. The names

The pilot, 20 December 2026: "I want to remove the property "kind" from
everywhere and not see this word anymore as an entity in code." The word's
other uses (the controls table's `kind` field and `control_kind`, a formula
node's, a material's) stay (ruling 11): "that reading is right. the work is
terrible, but let's not expand scope."

Python public names (rulings 2 and 3; where the code lives is the
builder's matter, and no public import path names it):

| Today | After |
| --- | --- |
| `machinome.simulation.clocked` (module, the import path of its names) | no public import path; the engine's file is renamed, an internal name the builder chooses |
| `ClockedError` | `MachineError`, imported from `machinome.simulation` |
| `ClockedSnapshot` | `MachineSnapshot`, imported from `machinome.simulation` |
| `Clocked` (the executor, `sim._clocked`) | `Machine` (internal) |
| `clocked_of(root)` | `machine_of(root)` (internal) |
| `compile_clocked` | `compile_machine` (internal) |
| `Request` (what `move` returned) | `Run` (what `sim.run` returns), fields of section 3 |
| `Commit` | `Commit`, fields of section 3 |
| `Stop` (clocked; exported `Stop` was the mechanistic one) | `Stop`, fields of section 3 |
| `TooManyEvents` | `TooManyEvents` |
| where `Run`, `Commit`, `Stop` and `TooManyEvents` are imported from | nowhere: they are what `sim.run` returns and raises; `TooManyEvents` is caught as `MachineError` (ruling 16) |
| `TooManyCrossings` (exported) | removed; `TooManyEvents` |
| `Crossing`, `RunConflict`, `UnsupportedLaw`, `RampProgram` (exported) | removed |
| `Follow`, `ConvexProfile`, `profile_overlap` | removed |
| `Time` (`machinome.motion.ports`) | the refusal only |
| `Sim.clocked`, `Sim.running` | removed |
| `serializer.CLOCKED_DOCUMENT_VERSION`, `running_root`, the version constants 5 to 14 | one constant for the new version |
| `motion.ports.clocked_marking`, `clocked_owned` | `machine_marking`, `machine_owned` (internal) |
| `motion.ports.RunBinder`, `run_owned` | removed |
| the file names `clocked-corpus.json`, `generate_clocked_corpus.py`, `tests/test_clocked_*.py`, `tests/clocked_project/`, `tests/clocked_documents/` | `machine-…` / `test_machine_*` |

The viewer's (companion): the four error classes and twelve interfaces
named `Clocked…`, the `Run…` names, the directories `widget/src/clocked`
and `widget/src/run`, `clockedControls.ts`. The document's: the `clocked`
block. The manual's: the pages named after a kind.

A test (phase 3, task 3.11) greps the framework's source and tests for the
identifiers `clocked`, `Clocked`, `CLOCKED`, `untimed`, `UNTIMED`,
`mechanistic`, `event_driven`, `event-driven`, `running_root`,
`RunBinder`, `Time.running`, `Time.elapsed` and `Time(loop` outside the one
table of refusals (section 22), and fails on any hit. Prose that uses
"posed" or "running" as ordinary words is not an identifier and is not
searched for.

### 22. Refusals

Ratified 20 December 2026: "every removed word ... is refused with a message
saying what to write". The table lives in one module, the only place the
old words are spelled (as built, one refusal is worded outside it: the
Sphinx directive's `:autoplay:`, in `machinome/sphinx.py`, since the
extension may import nothing of the framework but its seam). A removed word raises `TypeError`, as every refused
`Sim` member raises today, and a model the engine cannot take raises
`MachineError`; the message names what was written and what to write
(ruling 12). The texts below are the substance; their wording is the
builder's.

| Written | Where it is refused | What the message says to write |
| --- | --- | --- |
| `Sim(model, dt)`, `Sim(model, dt=...)` | `Sim.__init__` | `Sim(model)`; positions are exact at any instant; `sim.run(seconds)`, `sim.every(period, fn)` |
| `dt = ...` on a `ScenarioTest`, `simulation(dt=...)` | `ScenarioTest.simulation` | drop `dt` |
| `sim.tick`, `sim.dt` | the property | `sim.time` |
| `sim.move(name, by=|to=, duration=)` | `Sim.move` | `sim.signal(name, by=|to=, duration=)` then `sim.run(seconds)` |
| `sim.move('time', by=s)` | `Sim.move` | `sim.run(s)` |
| `sim.trigger(name)`, `sim.at(t).trigger(name)` | `Sim.trigger`, `_At.trigger` | `sim.signal(name)`, `sim.at(t).signal(name)` |
| `sim.rate(name, r)` | `Sim.rate` | `<on>.drives(<part>, rate=...)` in the model, and a signal on `<on>` |
| `sim.commands` | the property | the `signals` of what `sim.run` returns |
| `sim.program` | the property | `sim.identity` |
| `sim.crossings` | the property | `sim.commits` |
| `sim.trajectory` | the property | `sim.every(period, fn)` reading `sim.state` |
| `sim.clocked`, `sim.running` | the property | nothing: every machine is simulated the same way |
| `time = Time(loop=s)` | `Time.__set_name__` | a motor (`on.drives(part, rate=...)` with `on = Driver(default=1)`), what repeats stated as a law of the part the motor turns, or an `Instruction` for a sequence with an end |
| `time = Time.running()` | the same | delete it; a motor is `rate=`, a law that remembers is a `State` and `commits` |
| `time = Time.elapsed()` | the same | delete it; every machine has the clock, and a model reads no time: a signal and a `rate=` |
| `self.time`, read in a model | the node's `time`, where it is read (`read_time`) | a signal and a `rate=`: `on = Driver(default=1)`, `on.drives(part, rate=...)` (ruling 14) |
| `to=`, `by=` or `duration=` on a named signal | `Sim.signal`, `_At.signal` | `sim.signal(name)`; the instruction states its targets and duration |
| `Follow(lower, upper)` | `Follow.__init__` | a `State` written by committing relations and a `drives` whose law reads it, as the event-driven Curta's ball |
| `ConvexProfile(...)`, `profile_overlap(...)` | their constructors | a rule of the machine's position, as the event-driven Curta's lever (`held_off_rest`), or a `Bound` |
| a position law reading the coordinate it drives | construction of the `Sim` | a `State` and `commits` |
| a dependency cycle | construction of the `Sim` | a `State` and `commits` |
| `RampProgram`, `RunConflict`, `UnsupportedLaw`, `TooManyCrossings`, `Crossing` | `machinome.simulation.__getattr__` | `Instruction` and `sim.signal`; the signal's `status`; `MachineError`; `MachineError`, which is what too many events is caught as; the `commits` of what `sim.run` returns (ruling 16: `TooManyEvents` and `Commit` are imported from nowhere, so no message tells a developer to import them) |
| `machinome.simulation.clocked`, `ClockedError`, `ClockedSnapshot` | an import of the old module | `from machinome.simulation import MachineError, MachineSnapshot` |
| `@testing_steps(n)` with no `end=` | the decorator | `@testing_steps(n, end=seconds)` |
| `machinome export --fps`, `--frames` | the command | nothing: the viewer runs the machine (`machinome export` has no `--time`; an instant belongs to `snapshot --time`, `?t=` and `:t:`) |
| `?autoplay=`, `:autoplay:` | the export page, the Sphinx directive | nothing: a machine runs from the moment it is loaded; `?t=`, `:t:` for an instant |
| a document of version 2 to 16 | the viewer's loader | export again |
| `viewer.setSpeed(0)` | the viewer's companion | `machine().stop()` (ruling 1) |
| the page and app words | the viewer's companion | `machine().signal`, `machine().run()`, `machine().stop()`, `useMachine`, `usePlayer` |

### 23. The cost, pinned

The spike counted work deterministically: relations examined, `next_event`
calls, level evaluations, bound evaluations, quadratic solves, poses
(`_COUNTS`, `_counting`, `_counted`, off by default). The engine keeps such
counters as a private test seam in both runtimes, imported by no public
module. Tests pin:

- on the framework's fixtures, a run with one signal on its way gives the
  same events, values and banks as today's request of the same travel, and
  the same relations examined, `next_event` calls and level evaluations,
  with one pose; today's numbers are taken from the unmodified executor at
  the start of phase 1 and written into the test as numbers;
- a run with nothing on its way on a machine where nothing reads the clock
  examines no relation and evaluates no level;
- a motor nothing reads: no `next_event` call, no level, no solve;
- a machine with no `State`: one pose per scheduled instant and per run
  end, nothing else;
- the bookkeeping counters the spike saw move (`bound_clips`; relations
  examined on a piece only the clock moves) are bounded, not pinned: never
  more than today's plus the pieces of the run.

The three machines cannot be loaded by the framework's suite. They are
validated on scratch copies, never under `projects/`, with the spike's
scripts rewritten as signals and runs, against the spike's recorded
counters: the Curta 243 requests, 238 events, 57,357 `next_event` calls;
the car 450, 9, 2,255 (and 260 requests, 1,969 calls with the motor in
motion, which differs by design); the Enigma's `Operation` 301, 40, 3,631.
A difference is a finding, never a tolerance. Milliseconds are recorded,
not asserted (spike: Curta 41 ms a request in Python, 4.71 ms solver-only in
node; car 36 to 40 ms a request in Python, all but 0.5 to 0.85 ms its pose;
Enigma `Operation` 0.2 to 0.3 ms).

### 24. Known and not solved

The note's list, each with the smallest honest treatment.

1. **A part running against a stop that retreats more slowly than it
   advances** (the astrarium wound at 0.5/s against a shaft at 1/s). With
   the corrections on, captures chatter at ulp spacing and `TooManyEvents`
   is raised after 1000. Treatment: the run is refused by name, naming the
   rate relation and the level, with nothing changed. A later change would
   need the part to take the stop's own speed while in contact, a contact
   the engine keeps as memory; the astrarium is where it is first met.
2. **A cam read by a part whose rate glides.** Refused when the signal that
   makes the rate glide is sent (section 6). A later change would cut the
   piece at the cam's kinks in time and solve each sub-piece of degree two.
3. **Films of machines positioned from the old timeline.** The movie's
   `normalized-loop` mode
   (`machinome-movie/machinome/movie/document.py`, `TIME_MODES`) films a
   posed loop from `$t` in 0..1; seventeen films in the catalogue (thirteen
   Python movies declaring a `Loop`: nine of Leonardo's sawmill, two of
   the kossel, the Metamaquina2, the Enigma's proof; four YAML episodes
   in `normalized-loop`: three of the Lumière and one of Leonardo's;
   counted by the writer of the films' companion, the plan having first
   said four), the films' own fixture `tour` and the take transport's
   "posed loop is the trivial take" depend on it. Treatment: the films'
   companion (phase 5), by the pilot's rulings of 21 December 2026: a
   machine's performance in a movie is always written as a `Take`; `Loop`
   and `normalized-loop` are refused naming `Take`; the loop's code, its
   tests and the take transport's trivial take are removed, the fixture
   `tour` becomes a take, and the film's document names no kind and no
   time mode.
4. **How a slider follows the hand.** The viewer's companion (phase 4):
   shown on a real page, by the pilot's idea, before the panel's drag is
   built.
5. **Dum-E not measured.** Needs the native FreeCAD runtime; nothing here
   depends on it.
6. **A swing as a law of a part a motor turns, not tried.** By ruling 15
   a swing reads the part its machine's signal turns: the weight's wheel
   of a clock, the motor a current turns. The spikes did not show a
   part positioned by a law of a part a `rate=` relation moves (section
   9); it is shown red first in phase 2 (task 2.2). An event or a range
   reading the swing itself is a curved level in the clock and stays
   refused by name. The counts are in "Open Questions", item 2.
7. **A start the machine's memory disagrees with** (ruling 17). A test
   states where the inputs stand when the machine starts and the memory
   stands at its defaults; what the engine does when the two disagree was
   not checked. Shown red first in task 3.8.

8. **A stop compares by the document's remainder.** A part placed by
   `crank % 360` with a range to 200 stands at 330 with the crank turned back
   to −30, and is not stopped: the stop's chain is the law's graph, which the
   engine evaluates, and its `%` gives −30. The page does the same, so the
   two agree with each other and not with the part. Found on 24 December
   2026 while the page's drawing was corrected; no model of the catalogue
   takes a remainder of a negative. The chain in the floored form has two
   more edges to find in it, `%`'s quotient and the sign's; whether they may
   stand in a stop is what a correction would settle.

### 25. The companions

Written after the pilot has read this plan, each in its own package's
`openspec/changes/`, under the same name. Their contracts with this change:

- **`machinome-viewer`** (phase 4): one runtime, `widget/src/clocked`
  grown as the Python engine grows (sections 2 to 13), the rest of
  `widget/src/run` deleted except what the runtime imports
  (`run/jumps.ts`: `nextAfter` and the jump walk; `run/program.ts`:
  `evaluateExpression`, `JUMP_PRIMITIVES`, `PathHost`, `ProgramJump`).
  It reads only the new document version and refuses the others by name.
  It replays the one corpus byte for byte. It advances the machine's time
  every animation frame by the frame's wall seconds times `speed()`, capped
  as `clockAdvance` caps it today (`widget/src/clocked/clock.ts`); a frame
  at rest adds to `time` and does nothing else, pinned by the counters. On
  a page, `viewer.machine()` exists on every machine and answers
  `signal(name, {to, by, duration})` and `signal(name)` with a promise of
  a list, one `{input, status, admitted}` per input the signal moved, a
  list of one for a single input (ruling 5), `admitted` and `status` in the
  words of section 3 (ruling 4), `state`, `snapshot`, `restore`, `reset`, `run()`,
  `stop()` and `run(seconds)` on a stopped machine; `identity`, `clock`,
  `order`, `drivers`, `states` stay as they are; `move`, `step`, `rate`,
  `clockPlaying`, `setClockPlaying` and `drawing` go. On the viewer,
  `speed`, `setSpeed`, `onMachineChange`, `controls`, `drivers`,
  `instructions` stay; `run()`, `setDriver`, `driver`, `onDriverChange`,
  `setTime` and its own `trigger` go. In an app, `useMachine` and
  `usePlayer` work on every machine; `usePose` and `usePlay` go;
  `usePlayer().stop()` needs the runtime to end a signal where it stands
  (status `cancelled`), a viewer-internal operation with no Python word.
  A removed member throws, naming what to write. The panel's gestures send
  signals; the slider follows the hand by the pilot's idea; the drawn
  transitions (`clocked/drawing.ts`) go, the bank at each frame being the
  transition. `setSpeed(0)` is refused, naming `machine().stop()`, and the
  speed stays a positive timescale (ruling 1). By the page rulings of
  21 December 2026 (the companion's proposal): `machine().run(seconds)`
  answers the run's record at once and is refused while time runs, naming
  `machine().stop()`; nothing replaces `clockPlaying()`; the mount options
  `animation`, `autoplay`, `time` and `run` are refused at mount; the
  panel keeps a nudge and a jog on every input and the speed ladder, with
  no play, step or readout of elapsed time. The export page's `?t=` is
  elapsed seconds, the machine run from rest to it before the first
  drawing; `?autoplay=` goes (ruling 10). The clock is read as `time` in
  the formulas of a motor's position, and `$t` is refused by the loader
  with the older versions (ruling 9). It also owns its viewer API version,
  the four `Clocked…` error classes and twelve interfaces, and the viewer's
  warts of the spike.
- **`machinome-movie`** (phase 5): the recorder
  (`machinome/movie/evaluate.py`, `_record`, which calls `sim.move` and
  `sim.trigger` at lines 347-349) sends a step's signal and runs its
  duration; a recorded step keeps the meaning of `admitted`,
  `commits[].value` and `stops[].input`, read from the run's `signals`
  (the reason the pilot accepted the fuller result on 20 December 2026);
  banks hold `time`; a film's page restores a bank per frame and never
  advances the viewer's time; the films' check of the viewer
  (`js/src/render.mjs`, `replayTakeOnViewer`) uses `machine().run(seconds)`
  on the on-demand mount ("keep it", 20 December 2026); the take surface
  of the player stops time with `machine().stop()`; `Loop` and
  `normalized-loop` refused naming `Take`, and `take.kind` and
  `model.timeMode` gone (known point 3, answered on 21 December 2026).
- **`machinome-studio`** (phase 6): `shop-skills/machinome-api/SKILL.md`
  (2,964 lines on main `d6814812`; "Clocked simulations" from line 2391,
  the running and stepped sections, `Time` at lines 597-647; 177 of its
  lines name one of the three ways or a removed word, 40 in
  `shop-skills/machinome/SKILL.md`, by the companion's count)
  states the one model, a model that reads no time among it, under the
  Studio's own process, with its `CHANGELOG.md`.

### 26. Decision records

Accepted ADRs this change supersedes or amends (`docs/adrs/`):

- Superseded: ADR-056 (stepped simulation; still "Proposed"), ADR-072 (a
  declared time base), ADR-104 (the elapsed base), ADR-105 (the run owns
  the coordinates), ADR-106 (one law, two readings), ADR-107 (a jump
  subtracted inside the tick), ADR-108 (a range stops the connected
  group), ADR-110 (the compiled program published), ADR-121 (a law reading
  the coordinate it drives), ADR-122 (selection), ADR-129 (an instruction is
  one request), ADR-131 (play as a running law), ADR-133 (running time
  drives), ADR-135, ADR-136, ADR-137, ADR-139, ADR-140 (the running path's
  contacts and caches), ADR-141 (`Follow`), ADR-144 (profile contact).
- Amended: ADR-008 and ADR-051 (the 0..1 animation time: no longer
  published, and no model reads time; whether they are amended or
  superseded is read from their text in phase 6), ADR-083 (time finite and
  forward; no longer tick-aligned),
  ADR-109 and ADR-113 (bounds read on the one engine), ADR-111 (one
  corpus), ADR-112, ADR-117 and ADR-146 (controls on every machine, read
  from the chain), ADR-123 (kinks, on runs), ADR-124 (only what moves along
  a run's path), ADR-125 (a state: runs instead of requests), ADR-126 (a
  bound halts signals), ADR-127 (the clock in every bank, not a request's
  input), ADR-128 (the `machine` block on every machine), ADR-134
  (ancestor constraints, on the one engine).
- Kept: ADR-066, ADR-123's arithmetic, ADR-197 (state colour).

New records, extracted after implementation confirms them (the
framework-change procedure): one machine model with signals and runs and
no kinds (with the corrections, the landing rule, the halt rule and the
clock arithmetic); `rate=` and `Play` carried by memory kept at signal
instants, with second-degree levels; controls read from the position
formula; the one document and the one corpus. The viewer, the movie and
the Studio record their own beside these.

## Risks / Trade-offs

- [Every test, page and app of the catalogue breaks on purpose] → Each
  removed word says what to write; the catalogue is migrated on worktrees
  of the same name, project by project, with the pilot's clearance, and
  nothing merges until every project is done.
- [Ranges on coordinates a model positions by its own code or through a
  curved law (robots)] → Judged where a run ends and at each `sim.every`
  instant (ruling 13); counted in phase 3 for the record.
- [Every model that reads `self.time` is refused (ruling 14)] → Each is
  rewritten in its project's migration with a default-on driver and
  `rate=`, by the shapes counted in "Open Questions", item 2; the 49 clock
  models and the arm's wave follow ruling 15 (known point 6); a range
  after a motor is judged where a run ends and at scheduled instants
  (ruling 18).
- [A test at a late instant runs the machine from rest (ruling 10)] → A
  motor nothing reads costs nothing; a motor an event reads commits every
  event on the way, a run never being refused for being long (ruling 20).
- [The cost on machines posed today moves from ticks to scheduled
  instants and gains bound compilation at construction] → Pinned by the
  counter test on a fixture with no `State`; measured on representative
  projects posed today in phase 3 against their stepped runs.
- [Second-degree solving carries square roots across two runtimes] →
  Landings never depend on the root (the far-side walk decides); the
  corpus pins parity; the spike measured 29 of 29 bit-identical.
- [`sim.state` of every machine gains `time`] → A test comparing the whole
  bank to a literal adds it.
- [The memory ids appear in snapshots and documents] → Minted, declared in
  the `machine` block, refused as collisions as `own` is.
- [A gliding product of three names, a cam under a gliding rate, a part
  chasing a retreating stop] → Refused by name; no machine of the catalogue
  is known to need them now (the astrarium's case is known point 1).
- [The viewer's frame now always makes a request] → At rest it is one
  addition and the counters pin it; the Curta's page already makes one
  request a frame (19 ms with the pose, 24 November 2026).
- [Phases leave transitional paths on the branch] → Nothing merges before
  the end; the names test of phase 3 (task 3.11) is the guard that none
  survives.

## Migration Plan

Outside this change, as context. Counted in the catalogue's main checkouts
on 20 December 2026 unless said: 109 manifests in 87 repositories; a
`State` in 18, `Time.running()` in 13; `Time(loop=` 23 lines in 13 folders;
`trigger` on 529 Python lines in 145 files; `ScenarioTest` in 70 files;
`sim.every(` in 72 files; `sim.at(...)` with `trigger` or `run` in 52; a
step given to `Sim` in 91 files; `Instruction(` on 573 lines, `duration=0`
on 52; on pages and apps `setDriver(` 48 lines in 23 files, `usePose(` 26
in 23, `usePlayer(` 18 in 14, `.machine()` 32 in 24, `.move(` 51 in 30,
`.run()` 9 in 9. Counted for this plan on 20 December 2026 (main checkouts,
`rg`, worktrees excluded): `@testing_instant(` and `@testing_steps(` on 807
lines in 113 files (the note: `@testing_instant(` on 543, 447 of them at
instant zero, `@testing_steps(` on 264); `set_keyframe(` 142;
`clear_keyframe(` and `set_state(` with `time=` on 388 lines in 129 files;
`self.time` read in 74 Python files as a word (the note: 92 files, 81 with
no time declared in the same file), sorted by shape in "Open Questions",
item 2.

The framework's build is done by Opus (the pilot, 20 December 2026: "when
it's time to implement, use Opus."). The order is the pilot's: the
framework first; then the Curta and the Enigma (the first of the three
expensive models done by a Sonnet agent and assessed before the others, by
his note of 20 December 2026); then the car;
the machines that exist only in mechanistic form (the astrarium, the marble
machine, the vault lock, the pin tumbler lock, the door bolt, the Pascaline
module, the Poleni, Dum-E); the other machines of two forms; the machines
posed today. Each project
gets a worktree named `unified-model`. No project's model is touched
without his clearance, and the agent model is confirmed with him first:
"Get my clearance before working on the models and confirm the agent model
used first." (20 December 2026).

## Open Questions

Gaps found while planning and after the rulings of 20 December 2026. Nothing
a developer writes is left unsettled (rulings 1 to 20). The swing, settled by
ruling 15, keeps its counts in item 2.

1. **A bound reading a part a `rate=` relation moves is refused at
   construction** (section 9). The pilot's rule says a stop stops inputs or
   time, and a motor's part is neither. With `self.time` removed every
   motion of the timeline becomes a motor, so a model with a range on any
   part after a motor (a loom bench's `clip(..., 0, 360)` read as a range,
   a ranged joint in a windmill's train) meets the refusal; the catalogue
   has not been counted for it. Ruling 13 offers a treatment from what is
   ratified: such a range could be judged, as a range the engine cannot
   follow is, where a run ends and at each `sim.every` instant. This design
   keeps the refusal until the count is made (task 3.4) and brings the
   pilot the count with the two treatments.
   Met by the first real machine on 21 December 2026 (`evidence.md`, 2.9
   and "2.9, continued"): the Pobeda car's starter written as `rate=` is
   refused for the brake's freeze of the crank, a range on a part after the
   motor. Written the way the refusal's message says, the freeze stated in
   the starter's rate law, the car builds, runs and matches the hand-made
   motor (9 events at the same instants, values within 4 ulps, positions
   within 1 ulp of the closed form, fewer locations), and a brake released
   lets the starter go on without a new signal. What that form cannot hold:
   the hand pickup and the running turn, two inputs that turn the same
   crank and that the range halted, now complete with the brakes seated;
   and a run no longer reports a stop on the crank. The treatment is the
   pilot's, with the count of task 3.4.
   **Settled by ruling 18 (21 December 2026):** judged as a range the
   engine cannot follow is, never refused at construction. The count put to
   him: seven ranged joints in four models after a part a formula of
   `self.time` turns, and the car's freeze (`evidence.md`, 3.4).
2. **The swing, settled by ruling 15, and what it leaves to show** (known
   point 6). Counted for this plan on
   20 December 2026 by reading every line of the catalogue's main checkouts
   that reads `self.time` as a word (`rg 'self\.time\b' -g '*.py'` from
   `projects/`, project worktrees under `WTs/`, `enigma-i-worktrees/` and
   one upstream ROS file excluded: 74 files, 112 lines, 13 of them comments
   or docstrings; the note's 92 files was counted otherwise, and counting
   `self.time` also as the start of a longer name, with the Enigma's
   worktrees, gives 93). The 99 lines of code by shape:
   - a plain multiple of the time, with or without a phase or a factor
     that switches it (`360 * self.time`, `self.phase + 360 * self.run *
     self.time`, `crank_angle(self.time)` which is linear): **68 lines**;
     a motor. Some are one pass the loop replayed (the InMoov hand's
     fingers, the gear-shift's selector) and want an `Instruction` rather
     than a motor that keeps going;
   - a periodic formula of the time: **10 lines**. With a part the model
     already turns, the swing is a law of that part: 4 lines (the
     Pascaline restoration's fork lift `lift_expression(360 * self.time,
     ...)` in both of its repositories, the V8's `cam_lift(self.time, ...)`,
     the gear-shift lever `30 * animated_sin(540 * self.time) ** 2` beside
     an input shaft at `1440 * self.time`). 3 lines are the astrarium's
     probes (`connected_clock_probe.py`, `verge_probe.py`), whose machine
     already takes its verge's swing from its powered shaft
     (`simulation/escapement_motion.py`). **3 lines have no turning part**:
     the clocks of `3DPrintedClocks` (`simulation/shared/assemblies.py`,
     `movement.seconds = self.time`, and `simulation/shared/regulation.py`;
     every one of the 49 clock models of its manifest passes through them;
     the anchor is `amplitude * sin(360 * seconds / period + release)` in
     `shared/anchor.py`, the grasshopper's frame a sine in
     `shared/grasshopper.py`, and the escape wheel and the train are counted
     from the half swings with `floor`; the header of `assemblies.py`
     states the chain as `time -> movement.seconds -> power.turn` and on
     to `weight.drop`, so the weight and its powered wheel are parts of
     the model); and `Robotic-Arms/openarm`
     (`simulation/openarm.py`, `self.wave * sin(self.time * 360.0)` on the
     left wrist, `wave` a driver its instructions set);
   - a one-pass ramp clipped at its end (`clip(self.phase + 360 * self.run *
     self.time, 0, 360)` in three benches of Leonardo's loom, its model and
     its timing,
     `PASS_ANGLE * clip01(self.time / PASS_SECONDS)` in the sawmill,
     `clamp(self.time, 0, PASS_SECONDS)` in the Code-Atlanticus,
     `clamp01(...)` in the Pascaline baseline twice): **9 lines**; a driver
     one signal carries over the pass;
   - anything else: **12 lines**: there-and-back or several-leg sequences
     (the three locks' `demo_progress`, the abacus's `demo_levels` twice,
     the swivel crane's `demonstration`, the Pascaline's stylus schedule
     twice), the gear-shift's polynomial ratio of the time, and three lines
     of the Enigma's algebra study and test, which use `self.time` as a
     symbol. Each becomes a law of a driver one signal carries.

   Not in the count, being a `time.drives` law and not `self.time`: the
   marble machine's rotor, `30 * sin(45 * seconds)`, which swings beside
   three cranks turning at 45 degrees a second on the same switch, so it
   has a turning part.

   Ruled on 20 December 2026 (ruling 15), in the pilot's words: "the clock
   has a signal from the gravity on the weight." and "the real motor has
   current input. that's the signal we're modelling." So:

   - a clock's gravity is a driver on by default; it turns the weight's
     powered wheel by `rate=`, and the pendulum, the escape wheel and the
     train are laws of that wheel's angle, as they are laws of the seconds
     today. The clocks change in one shared module, not in 49;
   - a motor's current is a driver; it turns the motor by `rate=`, and the
     part that swings is a law of the motor's angle (the marble machine's
     rotor: `running.drives(servo_motor.turn, rate=45)`, then the rotor
     `30 * sin(...)` of the motor's angle);
   - the arm's wave is the arm's motors moved by signals, which its
     instructions already send.

   Left to show, none of it a word a developer writes: a part positioned
   by a law of a part a `rate=` relation moves (section 9), which the
   spikes did not try (they showed `law=` and `rate=` on one relation and
   events reading a rate part), is shown red first in task 2.2; an event
   or a range reading the swing itself is a curved level in the clock and
   stays refused by name, and the clocks' counting with `floor` reads the
   wheel's angle, which is straight. A test at a clock's `DAY` seconds is
   one pose: a motor nothing reads costs nothing.

3. **A run from rest to a late instant against the cap on events.** By
   ruling 10 a test at instant `t` runs the machine from rest to `t`, and
   by ruling 14 an engine's crank is a motor that is on by default. The cap
   of section 1 refuses more than 1000 events of one relation in one
   request; the rate spike's 6000 rpm engine made 499 turn events in ten
   seconds. A test at an instant of a minute on such a machine, or a
   `@testing_steps` whose end is far, is refused unless the runner splits
   the run into requests under the cap. Splitting at instants changes no
   event (section 12), so the smallest treatment is that the runner and
   `sim.run` split a run wherever the cap would be met; the alternative is
   the refusal as it stands. Not a word a developer writes; brought to the
   pilot with phase 1's evidence.
   **Settled by ruling 20 (21 December 2026):** neither. A run is never
   refused for being long; the count guards against a machine that never
   settles (events of one relation with no time passing between), which
   stays refused by name. Splitting at the cap was not taken: the limit
   would never bind and a runaway would hang. The engine's way of telling
   the two apart is a task of its own, red first: a minute of a fast engine
   passes, a relation that fires again as soon as it has fired and the
   motor against a slower stop are refused.
   **As built (task 3.15).** The engine keeps, per relation and per switch
   of a rate law, the instant, the name landed in and the landing of its
   last event, and how many it has fired in a row: an event at the same
   instant, or landed in the same name at the same value or at the next
   representable value beyond it, extends the row; any other starts it at
   one; more than `_MAX_CROSSINGS` in a row refuses the run. The astrarium
   wound slowly switches at exactly one representable instant after
   another, so the rule needs no tolerance. Locating the next event takes
   the first crossings in path order (eight, then eight times as many
   where none of them is the event) in place of every surface of the rest
   of the piece, with the same arithmetic for each, so a minute of a
   60 Hz motor is 3600 events in 0.9 s and the cost of an event does not
   grow with the run. A signal of zero duration across more than a
   thousand surfaces of one relation stays refused, saying to give it a
   duration: its events are all at one instant. `limits.max_crossings`
   keeps its key and its value and bounds the row. Seen on the way: a run
   split at scheduled instants gives the commits of the same runs made one
   after another (section 12), whose instants may differ by one
   representable value from those of the run left whole.
4. **What the OpenSCAD text writes for the clock** (`openscad-node`,
   rulings 9 and 14). OpenSCAD's own `$t` runs 0..1; after the change a
   model reads no time and the clock appears only in a motor's position.
   The smallest is the SCAD text at rest (the clock at zero), which is what
   `machinome develop` without the viewer then shows of a motor; the
   builder records the choice in phase 4, and brings it to the pilot if a
   maker would see less than today.
   **Settled on 21 December 2026**, by his statement: "supporting openscad
   for only static things is good for me". The SCAD text is static: the
   machine at rest, or at the instant a snapshot's `--time` ran it to,
   posed before the text is written. OpenSCAD's own animation plays
   nothing; motion is seen in the browser viewer.
5. **The films of machines positioned from the old timeline** (known
   point 3) keep a time mode that distinguishes a loop from a take; the
   plan leaves it until he chooses. The films' companion lays out three
   options in its own "Open Questions".
   **Settled on 21 December 2026**, in the films' companion (its
   proposal, rulings 1 and 2): a machine's performance in a movie is
   always written as a `Take`, and the document names no kind and no time
   mode; nothing distinguishes a loop from a take, there being no loop.
6. **What the document does not yet say** (found by the writers of the
   spec text, 20 and 21 December 2026; none is a word a developer writes
   in a model, a test, a page or an app, and each is settled in phase 4
   with its failing test first, the `export` and `viewer-package` deltas
   being completed then):
   - where a control's domain and unit are published, the `program`
     block that held its coordinate's being gone;
   - how a commit names a source that is a part a `rate=` relation
     moves, its sources being drivers, states and the clock today;
   - whether a range the engine cannot follow (ruling 13) is published,
     so that a page judges it as a test does; as written, the viewer has
     nothing to judge it by and its spec says nothing of it. Settled at
     the review of 21 December 2026, with ruling 18's ranges after a
     motor: not published. A page halts nothing at such a range and
     refuses no frame for it, which is what a page of a machine posed
     today does, its ranges being judged by its tests and never by the
     viewer; the viewer's delta says so, and the corpus holds no run
     refused at a judged range, since the viewer could not replay it;
   - the keys of a `rates` entry and of a `plays` entry, of which
     section 19 states the content and not the names;
   - whether the corpus (section 20) has a step that takes a snapshot,
     its `restore` step needing one.

   **Settled in task 4.1** (evidence, "What the document says, decided in
   task 4.1"; the `export` delta now carries each): a control publishes
   its coordinate's `unit` and `domain`; a commit names a motor's part
   among its `sources` by the rate entry's `coordinate` and reads it where
   the motor stands; a `rates` entry has `sources`, `coordinate`,
   `position`, `rate`, `memory`, `travel`, `switches` and `shapes`, a
   `plays` entry `source`, `follower`, `low`, `high` and `held`; the
   corpus already had a snapshot step, and its documents now carry the
   tree. Added when the viewer's runtime was built from the document
   alone (evidence, "What the document says, added for plays and for
   refusals"): a `plays` entry's `rest`, where the follower stands when
   the machine is built, which the engine takes from the model's rest and
   nothing else published; and `description` and `stated_by` on a `rates`
   and a `plays` entry and `written` on a switch, so that a second
   runtime's refusals name what Python's name.
7. **Promises of today's specs the plan does not carry and does not
   refuse** (found by the writer of the `simulation` delta; each is
   shown by a test in the phase named before the spec says either way):
   the whole intermediate values of a signal on an integer driver, which
   the mechanistic ramp guaranteed (phase 1; shown, and settled by ruling
   19: the input glides through fractions and stands whole where the
   signal ends); whether a signal replaced
   between two runs appears as `cancelled` in the next run's `signals`
   (phase 1); one simulation owning a tree, and a released simulation
   refusing to advance, which only the mechanistic run promised
   (phase 3); a number given as `rate=` on a relation of several
   sources, `rate=` on a broadcast and a negative or non-finite instant
   given to `set_keyframe` (phases 2 and 3; a refusal by name is the
   smallest).
8. **Where the hub's preview and the films read what a run gives.** A
   film's recorded `stops[].value` is read from the stop's `signals`,
   where each halted input stood (section 3). The Studio's hub
   photographs a model with `snapshot --time 0.1`, which becomes a tenth
   of a second from rest; the Studio's companion keeps it as its own
   open question.
