# Evidence of the viewer's `unify-the-simulation-model`

Bench `/home/asa/devel/machinome/machinome/WTs/unified-model`, branch
`unified-model`, head `d3c6d123`, the tree clean. Widget tests run from
`packages/machinome-viewer/machinome/viewer/web/widget` as
`npx --no-install vitest run <files>`.

## 1.1 The counters, and today's numbers

**Red.** New `src/clocked/counters.test.ts`, asking `./counters` for a
counting context:

    npx --no-install vitest run src/clocked/counters.test.ts
    Error: Cannot find module './counters' imported from '.../src/clocked/counters.test.ts'
    Test Files  1 failed (1)

**Built.** `src/clocked/counters.ts`: `COUNTERS`, `COUNTING` (the open
context's counts, `null` when none is open), `count`, and
`counting(action)` (the framework's `_counting`, every counter present
from zero). Imported by the runtime's own modules to count
(`events.ts`, `bounds.ts`, `commit.ts`, `machine.ts`) and by no other.
The sites are the framework's: `requests` and `events` in `move`,
`relations_examined` per relation in its event loop (before the relation
is asked whether the input moves it), `next_event_calls` at the head of
`nextEvent`, `level_evaluations` in its `levelAt`, at the midpoint and the
opening level and two per solve, `solves`, `kink_cut_calls`, `commits` in
`committed`, `bound_clips` at the head of `clip`, `bound_evaluations` in
its `satisfied` and two per stretch of `crossedOn`, `poses` in `posed`.
`quadratic_solves` is present and zero.

**The script** is the framework's (`tests/test_machine_cost.py`,
`SCRIPT`), over the documents of today's `src/clocked-corpus.json`:
Counter (crank by 540, by 1080, to 3, by 3 three times, by 720),
KinkedCounter (crank by -100, by 800), Register (operand to 7, crank by
360, by 720, ring by 350, ring to 0, crank by 360), Clearer from
`dial.digit = 7` (restored into it; ring by 60, to 0, by 60), Pawl (crank
by 720, by -10, by 3 twice, by 365), Stroke (lift by 12, crank by 360,
lift by -5).

**Today's numbers**, taken from the runtime before any other change and
written into the test as `TODAY`:

| fixture | requests | events | commits | relations examined | `nextEvent` calls | level evaluations | solves | quadratic solves | kink cuts | bound clips | bound evaluations | poses |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| counter | 7 | 6 | 6 | 13 | 13 | 99 | 13 | 0 | 0 | 0 | 0 | 7 |
| kinked | 2 | 1 | 1 | 3 | 3 | 22 | 4 | 0 | 3 | 0 | 0 | 2 |
| register | 6 | 7 | 7 | 40 | 19 | 140 | 19 | 0 | 0 | 0 | 0 | 6 |
| clearing | 3 | 3 | 3 | 6 | 6 | 39 | 6 | 0 | 0 | 0 | 0 | 3 |
| pawl | 5 | 3 | 3 | 6 | 6 | 39 | 6 | 0 | 0 | 5 | 10 | 5 |
| stroke | 3 | 1 | 1 | 3 | 1 | 9 | 1 | 0 | 0 | 6 | 10 | 3 |

`RECORDS` (each event's landing and targets, the stops by coordinate and
side, the drivers and states after each request) equal the framework's
`RECORDS` value for value.

**Finding: the register's locator calls differ from the framework's
`TODAY`** by one call: 19 `nextEvent` calls, 140 level evaluations and 19
solves where the framework recorded 20, 145 and 20; every other number of
every fixture is the framework's. The framework's `Committing.jumps`
keeps an input whose level is `constant` in it (`operand`, a source of
the stroke whose level `floor(crank / 360)` it does not move), so `operand
to 7` asks that relation once (one solve, two evaluations; the opening
level; the branch at the start and one value past it: five). A document
publishes a commit's `shapes` as `affine` or `kinked` only, so the viewer
holds no jump for that input and asks nothing. The results are the same.
The viewer's numbers above are the ones later tasks are held to.

`counters.test.ts`: 14 passed.

## 1.2 The corpus of signals and runs, copied

The framework's `packages/machinome/tests/machine-corpus.json` (final for
its phases 1 to 3) copied over `src/clocked-corpus.json` with `cp`; `cmp`
finds them equal: 271,374 bytes, md5 `83683a8257b13dd8c824cc4b1f658297`,
43 machines, 233 steps, 2,292 recorded numbers, no negative zero.

`src/clocked/clocked-corpus.test.ts` rewritten to it: the bytes pinned
(length and md5), the census derived from the file, a script step a
`signal` (`machine.signal(name, {to, by, duration})`) or a `run`
(`machine.run(seconds)`, compared field for field with `origin`, `end`,
`commits` (`relations`, `time`, `signals`, `targets`), `stops`
(`coordinate`, `side`, `bound`, `value`, `time`, `signals`) and `signals`
(`input`, `admitted`, `status`)), a snapshot, a restore or a reset, and
after every step the whole bank a snapshot carries against the recorded
one; a refused step by its kind and the names its message must carry,
the bank unchanged. The refusal kind `MachineError` the corpus records is
read as this runtime's `ClockedError` in one function (`kindOf`), which
says why. The exactness checks move a recorded landing (`UlpPair`'s
commit `signals.crank`) and a recorded instant (`Pawl`'s stop `time`) by
one representable value and expect the replay to fail on that very
field. `Calculator`'s named `Stroke` and the same signal by hand are
replayed both ways.

**`WAITING`**, the one constant that skips anything, names twelve
machines, each with the step it stops at and what it waits for:

- from their first step, the ten whose event levels read a motor's memory
  (`_rate0_carried`, `_rate0_since`, `_rate0_rate`, and `MarbleCrank`'s
  `_rate0_b0`), which a version 8 document does not declare: `Regulator`,
  `Lift`, `ClockAlone`, `Joint`, `Bilinear`, `Cubic`, `SwitchMotor`,
  `FastMotor`, `ReversibleEngine`, `MarbleCrank` -- waiting for `rate=` in
  the runtime and the document's `rates`;
- from its first step, `BoundedTrain`, whose bank holds two plays' held
  positions (`_play0_held`, `_play1_held`) -- waiting for `Play` in the
  runtime and the document's `plays`;
- from its step 4, `Teeth`: see the finding below.

A test of the census checks that the machines listed from their first
step are exactly those whose recorded banks hold an id the document
declares nowhere.

**Red**:

    npx --no-install vitest run src/clocked/clocked-corpus.test.ts
    TypeError: machine.signal is not a function        (33 replays, and the named-signal test)
    AssertionError: expected 32 to be 175               (the closing census: 32 machines, no step compared)
    Tests  36 failed | 7 passed (43)

Every replayed machine fails at its first step, which in every one is a
signal; its runs, restores and resets are not reached.

**Finding: the corpus's documents do not carry what the framework's
zero-duration refusal reads.** `Teeth`'s last step, `signal('crank',
by=90, duration=0)`, is refused by the framework naming `crank_dial`,
because the dial's position reads the crank (`_position_reads`, over the
tree's published pose expressions). The generator writes a document's
`format`, `version`, `drivers`, `states`, `instructions`, `bindings` and
`clocked` only (`DOCUMENT_KEYS`), not its `root`, so no runtime reading
the corpus can know that a part's position reads the crank. The replay
stops `Teeth` before that step; steps 0 to 3 (the first correction) are
replayed.

**Finding: the other tests that read `src/clocked-corpus.json`.** Nine
test files read the corpus as their fixture of documents; with the new
file 40 of their tests failed, every one on the old request path (`move`
and the declared clock) or on loading every machine: `clocked/document`
12 (the clock of `Regulator`, every machine loading, the clock guards),
`clocked/machine` 9 (requests that move `Regulator`'s, `ClockAlone`'s
and `Lift`'s declared clock, the four refusal kinds), `clocked/split` 9,
`clocked/clock` 1, `clocked/cost` 3, `expression-lifetime` 1,
`expression-reuse` 1 and `flat-pass-parity` 2 (each loading a motor's
document). Their subject is the request path the page still uses until
group 4 removes it, and today's corpus is the fixture they were written
against. So today's `src/clocked-corpus.json` is kept, byte for byte from
`HEAD`, as `src/clocked/request-corpus.json` (md5
`823ddefd8c5061fa074efbdbc7e6934e`), and those eight files read it in
place of the corpus (the URL and the label of their documents changed,
nothing else); `clocked/drawing` and `conditional` read only machines
both files carry alike and were left on the corpus. All nine pass. That
file goes with the request path's tests. This is the builder's choice of
test fixture, for the session to accept or undo.

## 1.3 The two corrections, on today's request

**Red**, two new tests in `src/clocked/events.test.ts` on the corpus's own
`Teeth` and `LandingOrder`, each through today's `move`:

    npx --no-install vitest run src/clocked/events.test.ts
    × the branch before a crossing is read where the path resumed > fires a crossing a few representable values past the start
      AssertionError: expected [] to deeply equal [ 252 ]
    × the next event is the one whose landing comes first > fires two landings in the opposite order to their solved fractions, in landing order
      AssertionError: expected [ 13 ] to deeply equal [ 12.999999999999998, 13 ]

`move('crank', {to: 251.99999999999997})` then `{to: 254.99999999999997}`
left the teeth at 6 with no event in the second request; `move('crank',
{to: 14})` on `LandingOrder` fired the floor at 13.0 alone.

**Built**, as the framework built them: in `nextEvent`
(`src/clocked/events.ts`) the branch before the FIRST crossing of a path
that does not begin on a surface is read at the path's start
(`branchAt(start)`, the framework's `elif index == 0`), every later one
at the midpoint as before; in `move`'s event loop (`src/clocked/machine.ts`)
the next event is the one whose landing comes first along the path
(`direction * (found.landing - earliest.landing) < 0`), not the smallest
solved fraction. The framework's reading behind a surface the path
begins on (its evidence "1.4", `Ceiling`) is not taken, as it did not.

Both pass, with `b` reading 11; `counters.test.ts` passes unchanged, so
1.1's numbers and records are unchanged (the branch read at the start
replaces one midpoint evaluation by one evaluation at the start). The
runtime's other tests pass (199; the 36 of the corpus replay wait on
signals).

## 1.4 The clock in every bank

**Red**, new `src/clocked/time.test.ts` (3 tests, on the corpus's
`Counter`, whose document's `clocked.clock` is null):

    npx --no-install vitest run src/clocked/time.test.ts
    AssertionError: expected { crank: +0, tens: +0, units: +0 } to deeply equal { Object (crank, tens, ...) }
    AssertionError: expected undefined to be +0 // Object.is equality
    AssertionError: expected { crank: 400, tens: +0, units: 1 } to deeply equal { Object (crank, tens, ...) }
    Tests  3 failed (3)

**Built**, in `src/clocked/document.ts`: `CLOCK = 'time'`; every machine's
`order` ends with it and its `initial` holds it at 0, so `state()`,
`snapshot`, `restore` and `reset` carry it as any bank value; a commit's
`shapes` and level may name it whatever `clocked.clock` says, and a bound
may not, as before; a driver or state named `time` is refused, and a
`clocked.clock` other than `null` or `"time"` is refused (no document of
either corpus has one). `LoadedMachine.clock` keeps meaning what it meant
-- the clock the document declares, so only a declared one may be moved
by `move` and offered a transport by the panel (the framework's 1.6 kept
`move('time')` refused on a root declaring no base the same way). The
runtime's `clock()` answers `'time'` on every machine. In `viewer.ts`
the four places that read `machine.clock()` to mean "the document declares
a clock" (the transport's frame, `setClockPlaying`, the panel's step and
the slider press) now read the loaded machine's declared clock, so the
page offers, runs and refuses the transport exactly as before.

Tests whose subject was the clock's absence, rewritten to the clock in
every bank (each still asserting what else it asserted):

- `clocked/document.test.ts`: "DERIVES the bank's id order" (Calculator's
  order ends with `time`), "banks every declaration at its default, and the
  clock at zero" (Calculator's `initial` gains `time: 0`), "when the clock
  collides with a declared id" (now a driver named `time`; the old case, a
  declared clock named `crank`, is kept as the new "when the document
  declares a clock other than `time`");
- `clocked/machine.test.ts`: "resumes the solve from each landing..." and
  "snapshots, restores and resets the bank" (bank literals gain `time: 0`);
  "refuses a request naming a CLOCK on a machine that declares none":
  `clock()` answers `'time'`, and `move('time', ...)` is still refused as
  an undeclared input, the bank unchanged;
- `machine-change.test.ts`: M1 (both bank assertions) and the two M5
  tests: bank literals gain `time: 0`;
- `follow-the-slider.test.ts`: R11's bank and R18's four recorded banks
  gain `"time": 0`;
- the generated sequences' harnesses of `draw-on-change.test.ts` and
  `follow-the-slider.test.ts` (G1) stopped the transport where
  `machine.clock() !== null`; they stop it where `clockPlaying()`, which
  is the same machines today (the transport plays only on a declared
  clock). G1: 0 of 200 failed in each.

The whole widget suite after it (the two G1 suites rerun after their
harness line): 86 files passed, 1 skipped, and the corpus replay failing
as in 1.2 (36 tests), nothing else.

## 1.5 Signals, and the run as one request over a piecewise path

**Red**, new `src/clocked/signals.test.ts`, 26 tests on the corpus's
`Counter`, `Register`, `ScaledStroke`, `Stroke` and `Calculator` (the
framework's `test_machine_signals.py` where it has the case): a signal
moves nothing; one second by default; a run of a signal's duration lands
exactly on its target at 0.1, 1/3 and 0.07 s after 0.7 s; two signals sent
before a run start together; events in the order they happen with their
instants and where each signalled input stood; `admitted` across two runs
in design units (scale 0.5); a replaced signal `cancelled` with its
travel, `by` measured from where the input stands; `run(0)`; a run with
nothing on its way; `run` of -1, NaN, Infinity, `'1'` and `true` refused
naming the instant 1.5; a stop halting the signal and not the clock; a
named signal; the refusals when sent (both or neither of `to` and `by`, a
duration negative, infinite, NaN, text or a boolean, a state, `time`, an
unknown name listing inputs and instructions, words of its own on a named
signal).

    npx --no-install vitest run src/clocked/signals.test.ts
    TypeError: machine.signal is not a function      (and machine.run)
    Tests  26 failed (26)

**Built**, ported from the framework's `executor.py` and kept in the same
arithmetic and the same order:

- `src/clocked/path.ts`: a `Signal` (`input`, `origin`, `began`,
  `target`, `ends`, `scale`, `status`, `reached`), its position at an
  instant read from its own line (`signalAt`, `_Signal.at`) and its
  `admitted` travel in design units (`admittedOf`); a path `Point`;
  `samePoint`, `derived` (`_derived`), `atInstant` (`_at_instant`),
  `sooner` (`_sooner`).
- `src/clocked/machine.ts`: `signal(name, {to, by, duration})` (an
  instruction's name sends the signals it states, each over its declared
  duration; every refusal made when sent, nothing changed: `_signalled`,
  `_prepared`, `_named`); its end instant computed once, `now + seconds`;
  a new signal on an input replacing the one on its way, `cancelled` where
  the input stands; `run(seconds)` refused naming the instant for seconds
  negative, not finite or not a number, then one request from the clock
  to `clock + seconds` (`run_to`): the path cut into straight pieces
  where a zero-duration signal has been carried, where a signal arrives
  and where a stop halts one, every stop located once over the bank the
  run found (`pathOf`, `piece`, `clipPiece`); on each piece the events in
  the order they happen (`nextEvents`, `locate`, `still`: one moving name
  per relation, landed in it, the event's point derived from the piece's
  own first point; ties across names at one instant in sorted name order);
  synchronous reads and commits as `move` makes them; the judgement of
  every bound over the final bank; one pose; then each signal's outcome
  (`blocked` where halted, `completed` where its end instant is reached,
  `active` otherwise), the replaced ones listed first. The answer is a
  `Run`: `origin`, `end`, `commits` (`relations`, `targets`, `time`,
  `signals`), `stops` (`coordinate`, `side`, `bound`, `value`, `time`,
  `signals`), `signals` (`input`, `admitted`, `status`).
- `src/clocked/events.ts`: `nextEvent` takes the path's admitted
  `endpoint` and reads the path's end verbatim (`alongTo`, the
  framework's `_RequestSteps`): the corpus's `EndpointRelease` is that
  case; `move` passes nothing and reads `start + delta` as before. The
  level is evaluated over `commit.reads` (the sources and every bank id
  the level reads, `document.ts`), so a level reading `time` has it.
- Until 1.6 and 1.7, a signal that would move together two names one
  level reads (an event level, or a bound) is refused when sent, by name,
  as the framework's first run did before its 1.11.

The runtime's `signal` and `run` are declared in their own interface,
`SignalsAndRuns`, which `clockedMachine` answers beside `ClockedMachine`,
and `viewer.ts` leaves both out of what `viewer.machine()` spreads: a
page's signal answers a promise and its run is refused while time runs,
which group 4's handle gives them, so today's page gains no member. (Put
first on `ClockedMachine`, `documentation.test.ts` asked the manual to
document `MachineHandle.signal` and `MachineHandle.run`.)

**Green**: `signals.test.ts` 26 passed. The corpus replay: 30 of the 32
machines it replays pass; `Counter` fails at its step 13 (`run 0.0`
lists the zero-duration signal the refused `run 1.0` never listed: task
1.5b) and `Product` at its step 1 (two signals moving together under one
bound: task 1.7). The rest of the runtime's tests, `counters.test.ts`
included, pass; the whole widget suite fails nowhere else.

## 1.5a A whole-number input glides (ruling 19)

New `signals.test.ts` "a whole-number input glides through fractions", 3
tests: `Counter` with its crank declared `dtype: "int"`, signalled from 0
to 10 over one second and run 0.25 s, stands at 2.5 and is posed there
(the `pose` hook's bank), then at exactly 10; `Calculator`'s operand
(`int`) from 1 to 4 over two seconds with the crank stroking at one
second: the stroke reads the operand at 2.5 and its whole-number digit
takes 2 (half to even), the operand standing at 4 after the next second,
`completed` with 3; the crank at scale 0.3 signalled to 1 (3.33 native,
rounded once to 3) stands at 1.5 half way and ends on 3.

**No red**: the three passed when first run (3 passed, 26 skipped). The
run of 1.5 already converts a target once (`native`, `halfToEven` on the
target) and reads an input on its way from the signal's own line
(`signalAt`), never rounding a banked driver value at a run's end; the
framework's engine did the same before ruling 19 confirmed it.

## 1.5b What a run lists of replaced signals is bounded

**Red**, new `signals.test.ts` "what a run lists of replaced signals is
bounded", 5 tests on `Counter` (the framework's `StormTest` and the
refused run):

    npx --no-install vitest run src/clocked/signals.test.ts -t bounded
    × lists a listed signal replaced a thousand times as two entries
      → expected [ …(1001) ] to deeply equal [ [ 'crank', 'cancelled', 180 ], …(1) ]
    × lists only the last of a storm no run saw
      → expected [ …(1000) ] to deeply equal [ [ 'crank', 'active', 499.5 ] ]
    × lists by no run a signal a restore ended before any run
      → expected [ [ 'crank', 'active', 180 ] ] to deeply equal []
    ✓ lists `active` at 0 a signal a run of zero seconds listed, and the next run lists it `cancelled`
    × keeps through a refused run the replaced signal it would list
      → expected [ [ 'crank', 'cancelled', 180 ], …(2) ] to deeply equal [ [ 'crank', 'cancelled', 180 ], …(1) ]
    Tests  4 failed | 1 passed

(The run of zero seconds guards the rule against reading "listed by a
run" as "time passed while it was on its way"; it passes before and after,
as in the framework.) The refused run: a signal listed by a run, replaced
by a signal of zero duration across 400000 degrees whose run is refused,
that one replaced in its turn with no run having listed it; the next run
lists the first `cancelled` at 180 and the last `completed`, and not the
refused one.

**Built** (the framework's "3.16, built"): a `Signal` carries `listed`,
set when a run lists it on its way (a run of zero seconds included);
`replaced` is a map by input in place of a list: a signal replaced by
`signal`, or ended by `restore` or `reset`, is kept there only if it is
`listed`, and is otherwise dropped; the next run lists the kept one
`cancelled` and empties the map. A refused run changes none of it: the
listing is written after the pose, as before.

**Built here for the restore case, which 1.10 names too**: `restore` and
`reset`, once the tree has taken their bank, end every signal on its way
where its input stood, `cancelled` (`endSignals`), keeping a listed one
for the next run. The case "ended by `restore` before any run" cannot be
shown without it. 1.10's red is therefore what is left of it.

**Green**: `signals.test.ts` 34 passed. The corpus replay now passes
`Counter` (its step 13, `run 0.0`, lists only the zero-duration signal by
1080); 31 of the 32 machines it replays pass, `Product` waiting on 1.7.

## 1.6 Several names moving: located per set, landed by rule

The corpus's joint cases are `Joint`'s, which waits on a motor (1.2). Its
motor is on from rest and never switched, so its part stands at
`_rate0_carried + ((time - _rate0_since) * (_rate0_rate + 1 * on)) / 2`
with the memory at 0, 0, 1 and `on` at 1, which is `(t * 2) / 2`, `t`
exactly in IEEE arithmetic. New `src/clocked/joint.test.ts` reads that
expression in `Joint`'s document as `time` (the only change, checked by
its first test) and replays `Joint`'s whole script against the recorded
runs bit for bit, the banks without the motor's memory; and the crank
alone to 720 over two seconds: 31 events, the beats at 0.5, 1, 1.5 and 2
each at the instant of a tooth, after it (`crank` before `time`), reading
the teeth it wrote (5, 10, 15, 20).

**Red**:

    npx --no-install vitest run src/clocked/joint.test.ts
    × replays the corpus's `Joint` bit for bit
      Error: (crank, lever, sums) commits sums: its event level reads crank, lever, which signal('lever', ...) would move together, and an event is located on one moving name at a time. ...
    Tests  1 failed | 2 passed (3)

The tie at one instant passed when first run: 1.5's run already takes
ties across names in sorted name order and fires a later one only where it
is still located over the bank the earlier left (`still`).

**Built**: a relation's jump along a SET of moving names, classified the
first time that set moves and kept per relation and per set (`jointOf`,
the framework's `Committing.joint`), its shape derived from the level the
document publishes with every name but the moving ones held
(`shapeAlong` in `events.ts`: the viewer's `shapeOf` over the framework's
`_standing_except_all`); `nextEventJoint` (`next_event_joint` and
`_first_rising_joint`): located along every moving name the level reads,
the branch before the first crossing read where the piece resumed, landed
in the clock by the far-side walk, every name read at the landing instant
at its fraction of the piece from the piece's first point (`atInstant`);
`locate` sends a relation reading one moving name to `nextEvent` and one
reading several to `nextEventJoint`, landed in `time`. The refusal when
sent is narrowed to the framework's: an event level reading several names
that would move together is refused only where it curves in them
together, and one reading two zero-duration signals always ("give one of
them a duration"); a bound reading two moving names is still refused, until
1.7.

"Derived at load from the per-input shapes" is read as: derived from the
published expressions by the rule that gave the per-input shapes, the
first time a set moves, and kept. New in `joint.test.ts`: on every
document of the corpus this runtime loads (33), the derivation for one
input reproduces every shape the document publishes per input -- 102
commit, constraint-skeleton and constraint-jump shapes.

**Green**: `joint.test.ts` 4 passed; `Joint`'s whole script, by the clock
its timer equals, bit for bit (34 events of the first run in their
instants, the sums and beats landed in the clock, the teeth in the crank;
the replacement `cancelled` at 18; `run(0)`). The runtime's other tests
pass, `counters.test.ts` included; the corpus replay as after 1.5b.

## 1.7 Levels of degree two

The corpus's second-degree cases are `Bilinear` and `Cubic`, which wait on
a motor like `Joint` (read by the clock their timer equals, as in 1.6),
and `Product`, which the corpus replay runs as it is. New in
`joint.test.ts`, "levels of degree two": `Bilinear`'s script replayed bit
for bit (`floor(a * time)` with `a` from 0 to 5 over one second, five
events); `Product`'s run (a slide at `a * b / 10` ranged to 50, both
signalled from 0 to 30: both halted at the last instant the bound holds,
the stop and the banks as recorded); `Cubic`'s script (the signal on `b`
refused, `ClockedError` naming `a`, `b`, `hits` and `time`, nothing
changed; the run of `a` alone, four events).

**Red**:

    npx --no-install vitest run src/clocked/joint.test.ts
    × locates `floor(a * time)` with `a` gliding: the corpus's `Bilinear`
      Error: (a, timer.turn, hits) commits hits: its event level (a * time) reads a, time, and curves when they move together. ...
    × halts both signals at the last instant a bound of degree two holds: the corpus's `Product`
      Error: the high bound of 'slide.travel': its level reads a, b, which signal('b', ...) would move together, and a stop is located on one moving name at a time. ...
    × refuses a level of degree three when the signal that makes it so is sent, nothing changed: the corpus's `Cubic`
      Error: (a, b, timer.turn, hits) commits hits: its event level ((a * b) * time) reads a, time, and curves ...   (refused one signal too early)
    Tests  3 failed | 4 passed (7)

**Built**, the framework's 1.12 ported: `src/clocked/degree.ts`
(`degreeOf`, `_degree`, reading every binding through; `coefficientsOf`,
`_coefficients`, the same three-term products and sums in the same order,
a node it does not expand evaluated over the standing values;
`quadraticRoot` (counted `quadratic_solves`), `monotone`,
`firstExceeding`, `quadraticCrossings`); a relation's joint jump is
`quadratic` where its level is not straight in the set but of degree two
(`jointOf`), located by `quadraticCrossings` in `located` (one solve, two
level evaluations per monotone stretch) and landed by the far-side walk as
any other; a constraint's plan along a set (`together`, the framework's
`Bounded.together`: a skeleton straight or of degree two, every jump's
argument straight, `null` otherwise) and its clip landed in the clock
(`clipJoint`, `crossedJoint` in `bounds.ts`: one division on a straight
skeleton, `firstExceeding` per stretch on one of degree two, the last
satisfied instant by the far-side walk); `clipPiece` lands a constraint
reading one moving input in it and one reading several in the clock. The
refusal when sent now refuses a bound only where `together` gives `null`,
or where it reads two zero-duration signals.

Not built the framework's way, recorded: the joint clip partitions the
piece with the viewer's `planPartition`, which reads the piece's end as
`start + delta`, where the framework's `_JointSteps` reads it verbatim;
the skeleton's own evaluation in `crossedJoint` reads it verbatim
(`alongTo`). The two differ only for a constraint with jumps whose
surface lies exactly at a piece's end where `start + (end - start)`
rounds off `end`; no corpus machine has one. Task 1.9a replaces the
partition of a clocked constraint (its cap moves to pieces of no
duration), and reads the end verbatim there.

**Green**: `joint.test.ts` 7 passed (`Bilinear` and `Cubic` bit for bit
by the clock; `Product` as recorded). The corpus replay passes whole for
the first time: 43 tests, all 32 machines it replays (31 whole, `Teeth` to
its step 4). The runtime's tests: 280 passed.

## 1.8 Zero duration, and the inputs a part's position reads

The corpus's documents carry no tree (1.2), so the tests give `Teeth` and
`Counter` one: a `crank_dial` turned by the crank, a `units_dial` by the
units digit, a lamp coloured by the crank. New in `signals.test.ts`, "a
signal of zero duration", 4 tests: on `Teeth`, `signal('crank', {by: 90,
duration: 0})` refused naming `crank`, `crank_dial` and `time`, the
signal on its way before it still the one a run moves; an instruction of
zero duration on the crank loads and is refused when signalled, by the
same message; on `Counter`, a zero-duration signal by 1080 at 0.5 s fires
its three strokes at 0.5 in the next run, the clock then going to 1.5;
on an input only a colour reads, admitted.

**Red**:

    npx --no-install vitest run src/clocked/signals.test.ts -t 'zero duration'
    × is refused on an input a part's placement reads, naming the input and the part, nothing changed
      → nothing was refused
    × is refused the same way when an instruction of zero duration states it, the document loading
      → nothing was refused
    Tests  2 failed | 2 passed

The two admitted cases passed before any change: 1.5's run already
carries zero-duration signals on a piece of their own at the standing
clock (as the framework found in its 1.13).

**Built**: `LoadedMachine.positions` (`document.ts`, `positionReads`), the
free names, through the bindings, of every operation of every node of the
document's `root` and of a flexible part's `params`, each with the path of
the first part in a depth-first walk that reads it (the root itself by its
`type`), the colour not walked: read once, at load, as the framework's
`_position_reads` reads the published tree. `prepared` refuses
`duration: 0` on such an input, by the framework's words. A document with
no `root` (the corpus's) reads none.

**Green**: `signals.test.ts` 38 passed; the runtime's tests 284.

## 1.9 Halts, piece by piece

New in `src/clocked/split.test.ts`, on the corpus's documents of signals
and runs (the framework's `HaltTest`, `SignalTargetTest` and `RunEndTest`;
its `TwoInputs` built here as `Stroke` with a feed whose slide stops at 5
mm), 6 tests: the lift halted at 0.45 s while the crank completes its
stroke at 1.0, the run ending at 1.0; the lift halted at 0.45 s and the
feed at 0.5 s in one run, each `blocked` with its own travel; a halted
lift not resuming over ten more seconds, a new signal into the same stop
`blocked` at 0 at the run's first instant (11 s), one back out
`completed`; `Strict` (`crank > 100`) reached exactly where a signal
arrives inside a run fires nothing until a later signal carries past it,
then once at `100.00000000000001`; `NonStrict` (`>=`) fires at the
signal's end instant 0.5; the same at a run's end, the signal still on
its way: strict fires in the next run, after 1.0, non-strict at 1.0 and
never again. With them, the corpus's halt cases (`Stroke`, `Lock`,
`Kinked`, `Freeze`, `Standing`, `Calculator`, `Product`) replay.

**No red**: the six passed when first run (`split.test.ts` 24 passed).
The halt piece by piece, halting only the signals a met level reads, was
built with the run in 1.5 (`pathOf`, `piece`, `clipPiece`) and its joint
form in 1.7, as the framework found in its 1.14.

## 1.9a A run is never refused for being long (ruling 20)

Three of the framework's own fixtures, published by its corpus
generator's `document_of` from a scratch script run with the bench's venv
(`.../scratchpad/p19a/documents.py`; read-only use of the framework,
nothing written under `packages/machinome/`), and embedded in the tests:
`Endless` (`floor(crank / 360)` counting `value`, of
`tests/test_machine_solver.py`), `Refiring` (`crank > mark` writing `mark
= crank`, `tests/machine_project/refiring.py`) and `Chattering` (a slide
ranged to `54 * (turn - 6 * floor(turn / 6) < 1)`,
`tests/machine_project/bounds_unsupported.py`).

**Red**, new in `events.test.ts` ("a run is never refused for being
long", 3 tests) and `split.test.ts` (1 test):

    npx --no-install vitest run src/clocked/events.test.ts src/clocked/split.test.ts -t 'long|maximum'
    × halts the signal at the bound over a second, never refuses it
      → the request move('crank', by=100000) would cross more than surfaces of the high bound of 'slide.travel', and 1000 is the most one constraint is admitted on one request. ... Split it into shorter requests.
    × commits 1001 events of a crank signalled 1001 turns over one second
      → the request move('crank', by=360360) would cross 1001 surfaces of the committing relation (crank, value) commits value, and 1000 is the most one relation is admitted on one request. ... Split it into shorter requests.
    × refuses a relation that fires again as soon as it has fired, naming it and the maximum and saying what the machine does, nothing committed
      → expected undefined to be 'TooManyEvents'
    × refuses a signal of zero duration across more surfaces of one relation than the maximum, naming the input and saying to give it a duration
      → expected 'the request move(\'crank\', by=360360…' to contain 'Give the signal a duration'
    Tests  4 failed

The first two are the runtime's refusals by count (`events.ts`,
`found.length > limits.maxCrossings`; `surfacesOf`'s `span >
maxCrossings` through the bound's `planPartition`). The refiring relation
is driven from 1 by `1e-12`, some 4500 representable values: today's run
commits them all, with no refusal. (From rest by a whole turn it would
not end: today's runtime has no bound on a relation that refires.)

**Built**, the framework's list in its "3.15" done the same way:

1. *No count over a run, no cap on a location over a piece with
   duration.* A run's event locator (`nextEvent(..., first: true)`,
   `nextEventJoint`) takes the first crossings in path order, at least
   `FIRST` (8), with whether any lie beyond (`firstSurfaces`, the
   framework's `_first_surfaces`; `solved(first)`, `located(first)`,
   `quadraticCrossings(first)`), and only where none of them is the event
   and more lie beyond, eight times as many; each crossing solved by the
   same arithmetic as among all of them; a kinked level solves every
   stretch between its kinks and keeps crossings only up to the first
   stretch not taken whole. `move` keeps today's enumeration of every
   crossing and its refusal past `max_crossings`: its tests
   (`follow-the-slider` R11 among them) pin that, and `move` goes in
   group 4.
2. *A row of events with no time between them*, per relation, started
   afresh by each run (`settling`, `noTimeBetween` in `machine.ts`): an
   event at the instant of the relation's last, or landed in the same name
   at the same value or the next representable one beyond it, extends the
   row; any other starts it at one; a row over `limits.max_crossings`
   refuses the run, nothing committed -- on a piece of no duration saying
   to give the signal a duration, otherwise that the machine never
   settles. (No rate switches yet: they are group 2's, and count toward
   the same rows.)
3. *A constraint's partition capped only on a piece of no duration*:
   `bounds.ts` partitions a clocked constraint's path itself
   (`partitionOf`, `crossingsBetween`, `surfacesBetween`, `branchesOf`:
   the framework's `JumpPlan.cuts`, `_partition`, `_crossings_of`,
   `_solved`, `_surfaces` and `_branches`, the jump levels by the plain
   evaluator) in place of the mechanistic run's `planPartition` and
   `branchesAt`; `clip` takes `most` (`max_crossings` for `move` and for
   a piece of no duration, `null` along a piece time passes on) and the
   refusal to make, `tooManyStopsAtOnce` for a zero-duration signal
   (`_too_many_stops`). The joint clip reads the piece's end verbatim
   (`alongTo`) in its partition too, which closes 1.7's recorded
   difference.
4. The corpus's `Counter` step (400000 degrees at zero duration) is
   replayed as that refusal, naming `crank`, `tens` and `units`.

**Green**: the four tests pass (1001 events; the refiring relation refused
at its 1001st event in a row, `TooManyEvents`, naming it and 1000, saying
it never settles and nothing of splitting, the snapshot unchanged; the
zero-duration signal refused naming `'crank'` and saying to give it a
duration; `Chattering`'s crank halted at `nextafter(1, 0)`, `blocked`,
its 33,000-odd cuts admitted). The runtime's tests: 294 passed,
`counters.test.ts` unchanged. The whole widget suite: **89 files passed,
1 skipped; 2469 tests passed, 2 skipped**; vitest printed its known
unhandled `Timeout calling "onTaskUpdate"` once, not a failing test.

## 1.10 A snapshot carries the bank, not the signals

New in `src/clocked/machine.test.ts`, "signals across a snapshot, a
restore and a reset", 4 tests on `Counter` (the framework's own case from
its "1.15"): a snapshot taken with the crank's signal on its way holds
`identity` and `bank` alone, the bank at the crank's 90 and the clock's
1; restored after another second, the next run lists the signal
`cancelled` with the 180 it had made, the crank standing at the restored
90 and nothing on its way after; a reset ends it the same way,
`cancelled` at 90; a restore refused (another machine's snapshot) leaves
the signal on its way, the next run listing it `active` at 180.

**No red here**: the four passed when first run. The behaviour was built
in 1.5b, whose test "lists by no run a signal a restore ended before any
run" needed it and is its red (`expected [ [ 'crank', 'active', 180 ] ]
to deeply equal []`); see 1.5b.

## 1.11 Signals cost what requests cost

New in `counters.test.ts`, "signals and runs cost what today's requests
cost", 18 tests (three per fixture): 1.1's script as signals of the same
travel, each followed by `run(1)`, finds what `RECORDS` holds (each
event's landing read as where the signalled input stood at it, the stops,
the drivers and states), the clock at the number of steps; counts what
`TODAY` holds in `events`, `commits`, `relations_examined`,
`next_event_calls`, `level_evaluations`, `solves`, `quadratic_solves` and
`kink_cut_calls`, with `requests` and `poses` equal (one pose a run) and
`bound_clips` and `bound_evaluations` no more; and `run(10)` with nothing
on its way counts `requests` 1, `poses` 1 and nothing else (nothing on
these machines reads the clock).

**No red**: the 18 passed when first run (`counters.test.ts` 32 passed).
The run built in 1.5 already examines no relation on a piece along which
only the clock moves where no relation reads it, and otherwise locates
what a request does. Measured once (a scratch copy printing the counts):

| fixture | requests | events | commits | relations examined | `nextEvent` calls | level evaluations | solves | kink cuts | bound clips | bound evaluations | poses |
|---|---|---|---|---|---|---|---|---|---|---|---|
| counter | 7 | 6 | 6 | 13 | 13 | 99 | 13 | 0 | 0 | 0 | 7 |
| kinked | 2 | 1 | 1 | 3 | 3 | 22 | 4 | 3 | 0 | 0 | 2 |
| register | 6 | 7 | 7 | 40 | 19 | 140 | 19 | 0 | 0 | 0 | 6 |
| clearing | 3 | 3 | 3 | 6 | 6 | 39 | 6 | 0 | 0 | 0 | 3 |
| pawl | 5 | 3 | 3 | 6 | 6 | 39 | 6 | 0 | 5 | 10 | 5 |
| stroke | 3 | 1 | 1 | 3 | 1 | 9 | 1 | 0 | **4** | 10 | 3 |

Every counter is today's but `bound_clips` on stroke, 4 where today's
requests make 6: a run enters no constraint the moving input cannot move,
where a request entered every one and returned (the framework found the
same 4 against 6 in its 1.9). `quadratic_solves` 0 throughout.

## 1.12 Group end

- The widget's whole suite, once: **89 files passed, 1 skipped; 2491
  tests passed, 2 skipped** (66.6 s). At the start: 85 files, 2399 tests,
  1 file skipped; the four new files are `counters.test.ts`,
  `time.test.ts`, `signals.test.ts` and `joint.test.ts`. vitest printed
  its known unhandled `Timeout calling "onTaskUpdate"` once; no test
  failed.
- `npx --no-install tsc --noEmit` and `... -p tsconfig.app.json`: clean.
- The corpus: `src/clocked-corpus.json` and the framework's
  `tests/machine-corpus.json` compare equal (`cmp`); its replay passes,
  every step and every recorded number of the 32 machines not waiting
  (31 whole, `Teeth` to its step 4), compared bit for bit and counted by
  the closing census.
- The counters: `counters.test.ts` holds 1.1's `TODAY` and `RECORDS` for
  today's `move` requests and for the same script as signals and runs
  (1.11), and a run with nothing on its way at `requests` 1, `poses` 1.

**Left for the next builder**, the constant `WAITING` of
`clocked-corpus.test.ts`, each machine with the step it stops at:

| machine | from step | waits for |
|---|---|---|
| `Regulator`, `Lift`, `ClockAlone`, `Joint`, `Bilinear`, `Cubic`, `SwitchMotor`, `FastMotor`, `ReversibleEngine`, `MarbleCrank` | 0 | the memory of a `rate=` relation (`_rate0_carried`, `_rate0_since`, `_rate0_rate`, `MarbleCrank`'s `_rate0_b0`), which their levels read and a version 8 document does not declare: `rate=` in the runtime (group 2) and a document that declares the memory (the `rates` of version 17, group 4) |
| `BoundedTrain` | 0 | two `Play` relations' held positions (`_play0_held`, `_play1_held`): `Play` in the runtime (group 2) and the `plays` of the document |
| `Teeth` | 4 | the inputs a part's position reads, from the document's tree, which the corpus's documents do not carry (the generator's `DOCUMENT_KEYS` leave out `root`) |

`Joint`, `Bilinear` and `Cubic` are replayed bit for bit by
`joint.test.ts`, their timer read as the clock it equals while their
motor is never switched (1.6, 1.7).


## Review of group 1 (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched, every change inside `packages/machinome-viewer/`).

Run again: the widget's whole suite, **89 files passed, 1 skipped; 2491
tests passed, 2 skipped** (vitest's `Timeout calling "onTaskUpdate"`
printed once, as on the tree before any change; no test failed);
`tsc --noEmit` and `tsc --noEmit -p tsconfig.app.json` clean. The widget's
`src/clocked-corpus.json` is the framework's `tests/machine-corpus.json`
byte for byte (`cmp`), and `src/clocked/request-corpus.json` is the corpus
of the commit before, byte for byte.

Accepted as the builder left them, each to go with the group named:

- the old corpus kept as `request-corpus.json` for the eight test files of
  the request path (`move`), and `move`'s own caps: gone with the request
  path in group 4;
- `signal` and `run` kept off the page's handle in an interface of their
  own until group 4 puts them there with the manual's entries;
- the register's counters (19 `nextEvent` calls, 140 level evaluations, 19
  solves against the framework's 20, 145, 20): the viewer's own recorded
  numbers, taken from its runtime before any change, are what its tests
  hold it to; the difference is a jump the framework keeps for an input
  its level is constant in, which a document does not publish;
- words given to a named signal refused with the viewer's request error
  where Python raises `TypeError`: the corpus does not pin it; the table of
  refusals of group 4 decides the page's classes.

Found, and what is done with each:

- **The corpus's documents publish neither motors nor plays.** The
  framework's `published()` does not write `rates` or `plays` yet: that is
  its task 4.1, with the one form. So group 2 here cannot be built against
  the corpus as it stands, whatever its "waits on" line said. The order is
  changed: the framework's tasks 4.1 to 4.3 (the one document, its
  `machine` block with `rates` and `plays`, the corpus regenerated) are
  built first, then this change's groups 2 and 3 with the loader of the
  one form (task 4.1 here), on a corpus that declares what they need. The
  ten machines waiting for a motor and the one waiting for a play stay on
  the replay's `WAITING` list until then.
- **Teeth's last step** (a zero-duration signal refused naming the part
  that reads the input) cannot be replayed because the corpus's documents
  carry no tree. The framework's task 4.3 gives the corpus's documents
  what a runtime needs to know which inputs a part's placement reads.

## The loader of the one form, the corpus of version 17, motors and instructions of several drivers

Bench at `1d172b4c`, the tree clean. The widget's suite at 89 files: 86
passed, 3 failed (`src/color.test.ts`, `src/conditional.test.ts`,
`src/draw-on-change.test.ts`, on the `state-color` fixtures the framework's
task 4.5 regenerated as version 17 and renamed), 1 skipped.

### 4.2 The corpus of version 17, copied (done first)

Done before the loader, so the loader's tests read the producer's own
version 17 documents rather than hand-written ones. The framework's
`packages/machinome/tests/machine-corpus.json` copied over
`src/clocked-corpus.json` with `cp`; `cmp` finds them equal: 337,765
bytes, md5 `af5c4c25c375f04399920133776f7b03`, 44 machines, 236 steps,
2,312 recorded numbers, no negative zero; every document version 17 with
its `machine` block and its `root`, none carrying `clocked`, `program` or
`animation`; refusal kinds `ValueError` 3, `MachineError` 2,
`TooManyEvents` 1, `JointRangeError` 1.

`src/clocked/clocked-corpus.test.ts`: the bytes pinned (length, md5), the
form pinned (44 machines, version 17, `machine` and `root` present,
`clocked`, `program`, `animation` absent), the census 236 steps and 2,312
numbers. **Red**:

    npx --no-install vitest run src/clocked/clocked-corpus.test.ts
    Error: clocked-corpus.json#Counter carries a clocked machine this viewer cannot execute: it declares version 8 and carries no `clocked` object. ...
    Tests  37 failed | 7 passed (44)

Every replayed machine fails to load (the pins, the census and the
recorded named-signal comparison pass).

### 4.1, the part that loads: the one form read beside the older versions

**Red**, new in `src/clocked/document.test.ts` ("a version 17 document is
read from its `machine` block", 6 tests, on the corpus's `SwitchMotor`,
`MarbleCrank` and `BoundedTrain` and on `tests/fixtures/state-color/posed`,
a version 17 machine with no `State`), in `src/partControls.test.ts` ("the
one form: a control carries its coordinate's unit and domain", 2 tests,
the controls of the framework's `machine_project/controls.py` `Selector`
as `tests/base.published_document` publishes them, from a scratch script
on the bench's venv, nothing written under `packages/machinome/`), and
`src/version.test.ts` (`machinomeDocumentVersions` 1 to 17):

    npx --no-install vitest run src/clocked/document.test.ts src/version.test.ts src/partControls.test.ts
    → machine.json carries a clocked machine this viewer cannot execute: it declares version 8 and carries no `clocked` object. ...   (the six loader tests)
    → (0 , controlCoordinates) is not a function
    → expected [ 1, 2, ..., 16 ] to deeply equal [ 1, 2, ..., 17 ]
    Tests  9 failed | 107 passed (116)

**Built.**

- `src/clocked/document.ts`: a document declaring version 17 or above is
  read from `machine` (`ONE_FORM_VERSION`), an older one from `clocked`,
  field for field the same, every refusal naming the block it read;
  `machine.clock` must be `"time"`. `rates` and `plays` are read
  (lists, refused by name otherwise). Each `rates` entry is read whole
  (`readRate`: `sources` drivers, states or the part itself;
  `coordinate`; `position` and `rate` and `travel` as expressions over
  the bank and the memory; `switches`, one per branch its memory keeps,
  each with its primitive, level, branch and shapes; `shapes` affine,
  kinked or curved per driver); its memory ids are refused where they
  collide with a declared id, the clock, the own-name or one another.
  The memory is in the bank (`initial`, and so every snapshot) and in the
  names an expression may read, and NOT in `order`; it starts at zero and
  every motor is captured at the rest bank (`capturedAt`, the
  framework's `_captured`), so `initial` is the corpus's first recorded
  bank for `SwitchMotor` and `MarbleCrank`. A commit may name a motor's
  part among its `sources` (`MarbleCrank`'s `crank.turn`), which its
  `reads` leave out; each commit knows the inputs its level reads only
  through a rate's `travel` (`rated`, the framework's `_rated`: the
  drivers read, less those read without descending into a `travel`
  binding). Each switch an input can move becomes a relation of the
  runtime's own (`captures`: `either`, its `motor`, its published level
  and shapes). The inputs a part's position reads (zero duration) are read
  without descending into a `travel` binding, as the framework's
  `_position_reads` poses the tree with `travel=False`. `LoadedMachine.clock`
  is, for the one form, the clock where a motor reads it and `null`
  otherwise, so a page offers its transport and `move('time')` exactly
  where the clock moves something, as for an older document that declared
  one.
- `src/viewer.ts`: a document of version 17 or above is loaded as a
  machine whatever it declares; with no `program`, its controls are read
  against `controlCoordinates(document)` (`src/partControls.ts`): each
  coordinate's `unit` and `domain` off the controls naming it, a `unit`
  neither text nor null, a `domain` neither rotational nor translational,
  or two controls disagreeing on one coordinate refused by the control's
  name. A document carrying no `animation` keeps the timeline the viewer
  starts with (`{fps: 30, frames: 360}`); nothing of it reads `$t`.
- `package.json`: `machinomeDocumentVersions` 1 to 17. The API version is
  not raised (task 4.17).

**Found: the document does not publish where a play holds its follower at
rest.** The engine starts a play's `held` memory where the rest render left
the follower (`_rest_held`, `executor.py`), which is the model's own
rest-default guard in `simulate()`. The `plays` entry publishes `source`,
`follower`, `low`, `high` and the `held` id; the tree places the follower
from the `held` id itself; `drivers`, `states` and `machine` carry nothing
else; the spec ("The machine block publishes its plays", and "`machine`
SHALL NOT carry a table of the BANK... every value in it is already
published") assumes the memory needs no value of its own, and the
generator's own consumer derivation (`_initial`) leaves the memory out.
Shown by `BoundedTrain`'s step 0 (`signal x to 100`): the recorded bank
holds `_play0_held: 0.0`, `_play1_held: 0.0`, which the document carries
nowhere. A runtime starting the follower anywhere else poses the machine
where it never stood. Not decided here: the loader refuses a document
whose `plays` holds an entry, naming the entry, the follower, its source,
the `held` id and that no rest position is published. Task 2.3 is stopped
on it (below).

**Not reached: a control of the one form still fails the placement
check.** `readControls` checks that a turn's joint is posed by the
coordinate (`leadingRotation(jointNode) !== control.coordinate`) and that
an operation span is affine in it (`affineCoordinate(expression,
control.coordinate)`), which a document of an earlier version satisfied
because its operations read the program's coordinates; the one form's
operations read the inputs (`Selector`: `["t", ["0", "(6.0 * setting)",
"0"]]`). Controls on every machine are the viewer's task 4.8.

**The three red files, green, changing only what the renaming and the new
form required:**

- `src/color.test.ts`: the fixture import `state-color/clocked` ->
  `state-color/stated`; "selects the standard-produced posed runtime by
  payload" now expects a machine for the posed fixture, which, being the
  one form, carries one.
- `src/conditional.test.ts`: the same import; the three tests that
  declare a fixture or the corpus's `Bench` at 15 or 14 do it through a
  new helper `dated(raw, version)`, which puts the block under the name it
  had below 17 (`clocked` on a machine with a `State`, none without);
  "the producer's own version 15 machines load as their kinds" reads
  `Bench` at the version the framework now publishes, 17.
- `src/draw-on-change.test.ts`: unchanged; its three failures were the
  viewer reading `document.animation` of a document that carries none.

Other tests that read the corpus's old block or the old version list,
rewritten to the new form: `src/clocked/joint.test.ts` (`byTheClock`
puts the clock where the motor's `travel` binding stands, drops the
bindings of the memory and the `rates` entry, as it replaced the
motor's inline expression before), `src/clocked/split.test.ts`
(`twoInputs` pushes its bound into `machine`), `src/clocked/time.test.ts`
(`Counter` has no motor, where it read `clocked.clock` null),
`src/document.test.ts` (the refused version is 18; versions 1 to 17).
`src/clocked/clocked-corpus.test.ts`: `Teeth` off `WAITING` (its last
step, refused naming `crank`, `time` and `crank_dial`, now replays from
the document's tree); `Regulator`, `Lift`, `ClockAlone`, `Joint`,
`Bilinear` and `Cubic` off it (their motors are never switched, and they
replay whole as published); `SwitchMotor`, `FastMotor`,
`ReversibleEngine`, `MarbleCrank` waiting from their step 1 for the
captures (group 2); `BoundedTrain` from 0, refused at load. The census
test "keeps out of the list every machine whose documents need no
memory" is rewritten as "holds in every recorded bank only what the
document declares" (drivers, states, the clock, the memory of `rates`
and `plays`), the corpus now declaring the memory.

**Green**: `document.test.ts`, `version.test.ts`, `partControls.test.ts`
116 passed; the replay 54 passed. Python: `tests/test_bundle.py` pinned
to 1 to 17 (two places); `tests/test_bundle.py tests/test_version.py`: 12
passed, 1 skipped, 1 failed, `test_describe_reports_the_packages_own_document_versions`
on `BundleMissing` (no `widget/dist` on the bench). Both type checks clean.
The whole widget suite: **89 files passed, 1 skipped; 2510 tests passed,
2 skipped**.

### 2.1 The corpus's motors fail on the runtime

The corpus is the one copied at 4.2. With the loader of the one form, the
replay taken off `WAITING` for every motor machine:

    npx --no-install vitest run src/clocked/clocked-corpus.test.ts
    × replays SwitchMotor       → SwitchMotor step 1 {"run":0} bank _rate0_rate: expected +0 to be 6
    × replays FastMotor         → FastMotor step 1 {"run":1} bank _rate0_carried: expected +0 to be 45
    × replays ReversibleEngine  → ReversibleEngine step 1 {"run":1} commits: expected +0 to be 1
    × replays MarbleCrank       → MarbleCrank step 1 {"run":4} bank _rate0_b0: expected +0 to be 1

Each is a motor whose memory a signal must capture: switched on in zero
time (`SwitchMotor`, `ReversibleEngine`'s key), signalled on over a second
(`FastMotor`), switched at a switch of its rate law (`MarbleCrank`). The
six motors never switched (`Regulator`, `Lift`, `ClockAlone`, `Joint`,
`Bilinear`, `Cubic`) replay whole already: their memory, captured at the
rest bank by the loader, never changes, and their parts and events read
it through the published `travel`. The four wait from their step 1.

### 2.2 The memory, its captures and the pose through the published expression

**Built** against 2.1's red, ported from `executor.py` in the same
arithmetic and order (`src/clocked/machine.ts`, `document.ts`,
`events.ts`):

- `capturedAt` (`_captured`): what each rate carried, read from the bank
  before; `since` the instant; the branches in switch order, then the
  rate, read from the bank after with those written.
- `capture` (`Machine._capture`): the motors whose rate reads an input of
  the given set, whose rate or switches read a state an event wrote, or
  which switched there.
- The run: captured at its start for the inputs whose signal starts
  there (`began === origin`) and those `pathOf` stops before any piece
  (`early`); at each event for the states it wrote and the switches that
  fired, what was carried read before the event (`atEvent`) and the rate
  after (`working`); where a piece ends, for the inputs whose signal
  arrived or was halted there. `pathOf` returns, per piece, the inputs
  that stop moving where it ends, and `early` (`_path`'s `stopped`).
- The switches of a rate law (`machine.captures`, read by the loader) are
  located beside the commits (`located`), as an event is, firing on a
  change of branch EITHER way (`either`, in `nextEvent` and
  `nextEventJoint`), writing nothing (no `committed` call, so no
  `commits` count), never reported nor counted as an event, and counted
  toward the relation's row with no time between (`settling`; past the
  maximum, `TooManyEvents` saying the rate never settles, the
  framework's `_chattering`).
- `locate` drops the inputs a relation reads only through a rate when
  the clock does not move (`rated`); `refuseMovingTogether` does the same
  for signals of zero duration, over every located relation.
- `state()` leaves the memory out; `snapshot()` carries it; `restore`
  captures, at the restored instant, every motor whose rate at the
  restored bank is not the rate it was captured with (the glide a
  snapshot was taken in, the framework's "Found on the way").
- The pose: the bank a run poses carries the memory and the clock, and
  the tree places a motor's part by the published `travel` binding; no
  evaluator of the viewer's own.

**Fixtures**: `src/clocked/rate-fixtures.json`, 16 scenarios over the
framework's `tests/machine_project/motors.py` (its `test_machine_rate.py`
scripts: the switched motor, the engine switched, a glide in one run and
split, the key off during a glide, through zero rate, the marble crank,
the train, the memory, the astrarium; and the refusals of 2.5 and the
long runs of 2.5a), each the document `tests/base.published_document`
publishes and, after each step, the engine's whole bank, its run record
or refusal, and each named part's value: written by a scratch script run
on the bench's venv (`.../scratchpad/p2/rates.py`, read-only use of the
framework), the trees' `mtime` dropped.

**Red**, new `src/clocked/rate.test.ts` (11 tests: each scenario replayed,
the run's record, the whole bank, `state()` without the memory and each
part's value by its published placement compared bit for bit; the memory
in the snapshot and not in `state()` or `order`), shown against the
runtime with its captures switched off (`memorised` made false, one line,
put back):

    npx --no-install vitest run src/clocked/rate.test.ts
    → switched step 1 {"run":10} bank: expected { current: 1, presses: 1, …(4) } to deeply equal { _rate0_carried: +0, …(5) }
    → engine step 2 {"run":10} commits: expected [ …(8) ] to deeply equal [ …(33) ]
    → marble step 2 {"run":4} commits: expected [ { …(4) } ] to deeply equal [ { …(4) }, { …(4) } ]
    → astrarium step 0 {"run":20} bank: expected { Object (enabled, wind, ...) } to deeply equal { _rate0_b0: 1, _rate0_b1: +0, …(7) }
    → memory step 2 {"run":0.25} commits: expected [] to deeply equal [ { …(4) } ]
    Tests  9 failed | 2 passed (11)

(The train passes either way: its motor is never switched.)

**Green**: `rate.test.ts` 11 passed, every number bit for bit, the
astrarium included (its positions 0, -2, -1, -1, -1 doubles from the
closed form, as the engine's). The corpus: `SwitchMotor`, `FastMotor`,
`ReversibleEngine` and `MarbleCrank` replay whole and are off `WAITING`,
`SwitchMotor`'s restore of a snapshot taken during a glide included.
The runtime's tests: 14 files, 344 passed, `counters.test.ts` unchanged.

### 2.3 `Play` in the runtime: stopped

Not built. The document does not publish where a play holds its follower
at rest (the finding under 4.1 above), so a runtime cannot start the
`held` memory where the engine does, and the corpus's `BoundedTrain`
shows it at its step 0. The loader refuses a document carrying a play by
name; `BoundedTrain` stays on `WAITING` from its step 0, with that
reason. The rest of the task (the captures of `held` where a signal on
the chain's input starts, arrives or is halted, `_capture`'s
`play.origin`; the follower placed by its published expression; a stop
through the chain) waits on the decision of what the document publishes.

### 2.4 A motor nothing reads costs a run nothing but its pose

New in `src/clocked/counters.test.ts`, "a motor nothing reads costs a run
nothing but its pose", 8 tests: the framework's `motor_class(6)` and
`motor_class(6000)` (`rate-fixtures.json`'s `unread`, the documents as
published and where the engine stands the shaft and the clock), switched
on in zero time and run 0 s, then one run of 10 s, one of 1000 s, 60 runs
and 6000 runs of 1/60 s: the counters read `requests` and `poses` equal
to the runs and every other counter zero (no relation examined, no
`nextEvent` call, no level evaluation, no solve); the bank changes in
`time` alone, the memory included; the shaft, by its published placement
over the bank the last run posed, and the clock bit for bit where the
engine stands them (60.0, 6000.0, 6.000000000000008, 599.9999999999736
at 6 degrees a second; 60000.0 to 599999.9999999737 at 6000).

**Red then green**: the 8 passed when first run. Shown red against the
runtime with its captures switched off (`memorised` false, one line, put
back), the motor never captured at its switch:

    npx --no-install vitest run src/clocked/counters.test.ts -t "nothing but its pose"
    → expected 30 to be 60
    → expected 3.000000000000004 to be 6.000000000000008
    → expected 299.9999999999868 to be 599.9999999999736

`counters.test.ts`: 40 passed, `TODAY` and `RECORDS` and 1.11's numbers
unchanged. A frame at rest belongs to the page (task 4.4); what it will
make, a run with nothing on its way, counts `requests` 1 and `poses` 1
and changes `time` alone on such a machine.

### 2.5 Refused by name when the signal is sent, nothing changed

New in `src/clocked/rate.test.ts`, "refused by name when the signal is
sent, nothing changed", 4 tests on the framework's `Cam`, `ProductRate`,
`SineRateUnread` and `CubicPart` (`rate-fixtures.json`): each refusal of
kind `ClockedError` (the framework's `MachineError`), naming the part,
the inputs and the signal (`signal('throttle', ...)`), and saying why;
the bank unchanged, a run of no time listing only the signals already on
their way; then each scenario replayed against the engine (switched in
zero time, the cam and the sine admitted, the sine's part at `600 *
sin(2)` bit for bit). The fifth case, "a rate curved in a source when an
event reads the part" (`SineRate`), is refused by the framework at
construction (`_Motor.readable`): no document of it exists.

**Red**:

    npx --no-install vitest run src/clocked/rate.test.ts
    × a rate multiplying two sources gliding together
      → expected '(crankshaft.turn, turns) commits turn…' to contain 'multiplies'
    × a rate curved in a gliding source; switched in zero time, admitted and exact
      → sine refused: expected null not to be null
    Tests  2 failed | 13 passed (15)

The cam and the cubic part were refused already, by the event level
curving along the names moving together (1.6's refusal, now over the
level read through the motor's `travel`); the product was refused by the
same rule, one relation too late and for the wrong reason; the sine
rate, read by no event, was not refused at all.

**Built** (`Machine._refuse_gliding_rates`, in `refuseMovingTogether`
before the relations, as the framework calls it): for each motor, the
inputs its rate reads that would glide on a timed piece, one of them
sent; the rate's shape along them together (`shapeAlong`, the shape a
level takes with every other name held) must be constant or affine;
otherwise refused, saying the rate `multiplies` them where it is of
degree two in them together, and `curves as ... glide(s)` otherwise. A
rate relation has no description in the document, so it is named by its
part (`the rate= relation moving 'crankshaft.turn'`) and its rate law
shown with every binding written out (`LoadedRate.shown`:
`((600.0 * key) * throttle)`, `(600.0 * sin(throttle))`, the framework's
own texts).

**A range on a part a motor moves** (ruling 18) is not refused at load:
new "a range on a motor's part is not refused at load", 2 tests, on the
framework's `RangedMotor` and `RangedShaft`, whose documents publish no
bound (the engine judges the range, `judged`, and compiles no
constraint); each loads and a run of 100 s halts nothing. They passed
when first run: the loader of 4.1 refuses only a published constraint
that reads the clock, and none is published (design decision 1, ruling
18).

**Green**: `rate.test.ts` 17 passed.

### 2.5a A rate's switches are never refused for their number (ruling 20)

New in `src/clocked/rate.test.ts`, "a rate's switches are never refused
for their number", 2 tests:

- the framework's `Alternating` (a rate of `72000` degrees a second on an
  even turn of its own part and half of it on an odd one), one run of
  ten seconds: no event, its two switches examined at 1334 instants
  (`relations_examined` 2668: 1999 switches, 666 of them whole pairs
  landing with a whole turn), admitted; the bank and the shaft
  (`480060.00000001094`) bit for bit where the engine stands them;
- the astrarium held at 20 s and wound slowly (`wind` 0 to 2 over 4 s,
  half a degree a second against the shaft's one): the run refused,
  `TooManyEvents`, naming the rate relation (`the rate= relation moving
  'shaft.turn'`) and the switch's level as published, saying it
  "retreats more slowly" and "no time passing", saying nothing of
  splitting or of shorter runs; the snapshot and the state unchanged; and
  the scenario replayed against the engine's refusal.

**Red**: the row for each switch was built with the captures in 2.2 (a
switch is located as a relation and counted by `settling`, which every
fired relation goes through); both tests passed when first run. Shown red
with the switch's own refusal switched off (the `relation.motor !== null`
branch of `settling` made unreachable, one line, put back), the refusal
then saying what a committing relation does:

    npx --no-install vitest run src/clocked/rate.test.ts -t "retreats"
    → expected 'the run machine.run(4): the committin…' to contain 'retreats more slowly'

Without the row at all the run does not end: the switch fires at every
representable instant over four seconds. Not shown for that reason.

**Green**: `rate.test.ts` 19 passed.

### 2.6 Group end

Not closed: 2.3 is stopped (a play's rest position, above). Everything
else of the group is built and shown; the suite and the counters are at
3.2 below.

### 3.1 An instruction naming several drivers

**Red**, new in `src/clocked/signals.test.ts`, "an instruction naming
several drivers", 4 tests: the corpus's `Product` given `Both: {targets:
{a: 30, b: 30}, duration: 1}` and `Soroban` given `Push: {by: {earth_2:
2.5, earth_9: 4}, duration: 1}` -- the two signals their scripts send by
hand -- each signalled by name and run one second: the run equal, field
for field, to the corpus's record of the same signals sent by hand (two
entries, in the order the instruction states them; `Product` both
`blocked` at the bound of degree two, `Soroban` one `completed` and one
`blocked` on the repeated part), the whole bank as recorded; an
instruction targeting a state still refused at load; and the request
path's `trigger`, which moves one input, refusing such an instruction by
name, nothing changed. `src/clocked/document.test.ts`'s "refuses one
naming TWO drivers" is rewritten to the new rule, "accepts one naming TWO
drivers, the signals it sends".

    npx --no-install vitest run src/clocked/signals.test.ts src/clocked/document.test.ts
    → signals.json carries a clocked machine this viewer cannot execute: its `instructions.Both` names 2 drivers ("a", "b"); an instruction under a clocked root is ONE request over ONE driver, and sequencing several is a program's job. ...
    Tests  5 failed | 89 passed (94)

**Built**: `readInstructions` (`src/clocked/document.ts`) checks every
driver an instruction names (a state, the clock, an id nothing declares,
an amount that is not a finite number each refused by name, as for one)
and refuses only one naming none; `signal(name)` already sent the signals
an instruction states, one per driver in the order stated (`named`, the
framework's `Machine._named`). `trigger(name)` (`src/clocked/machine.ts`),
the request path the page's buttons still take until group 4, plays one
request and so refuses an instruction naming several drivers by name,
rather than moving the first of them alone.

**Green**: 94 passed.

### 3.2 Group end, and the replay

- The widget's whole suite, once: **90 files passed, 1 skipped; 2541
  tests passed, 2 skipped** (70 s). At the start: 89 files, 86 passed and
  3 failed. The new file is `src/clocked/rate.test.ts` (19 tests) with its
  fixture `src/clocked/rate-fixtures.json`. vitest printed its known
  unhandled `Timeout calling "onTaskUpdate"` once; no test failed.
- `npx --no-install tsc --noEmit` and `... -p tsconfig.app.json`: clean.
- The corpus: `src/clocked-corpus.json` and the framework's
  `tests/machine-corpus.json` compare equal (`cmp`); the replay passes
  every step and every recorded number of 43 of its 44 machines, bit for
  bit, `Teeth`'s last step (from the document's tree) and the `Soroban`
  included. `WAITING` holds one machine, `BoundedTrain`, from its step 0:
  the document publishes no rest position for a play's follower (4.1's
  finding), and the loader refuses it by name.
- The counters: `counters.test.ts` holds 1.1's `TODAY` and `RECORDS` and
  1.11's numbers unchanged, and 2.4's motor nothing reads at `requests`
  and `poses` alone.
- Tasks ticked: 2.1, 2.2, 2.4, 2.5, 2.5a, 3.1, 3.2, 4.2. Left: 2.3 and
  2.6 (a play's rest position), 4.1 (its refusals of the older versions,
  the next builder's).

**The loader as left, for the next builder.** Every version 1 to 17
loads (`package.json`'s `machinomeDocumentVersions`; the API version is
still 35). The two paths meet in `assertRenderableScoped`
(`src/viewer.ts`): a document of version 8, of version 17 or above, or
carrying a `clocked` object is loaded by `loadClocked`
(`src/clocked/document.ts`), which reads its block from `machine` from
version 17 (`ONE_FORM_VERSION`) and from `clocked` below; a document of
version 5 to 13 or carrying a `program` goes to `loadProgram`; one
carrying both is refused. So a version 17 machine with no `State` is
now a clocked machine on the page: `viewer.machine()` answers it, the
posed driver chrome is not built for it, and `setDriver` writes the
driver table it is not posed from (the next builder's handle and
refusals). `LoadedMachine.clock`, which decides the transport and
`move('time')`, is for version 17 the clock where a motor reads it (a
`rates` entry exists) and `null` otherwise. Its controls are read against
the controls' own `unit` and `domain` (`controlCoordinates`), and still
fail the joint-placement check, which compares the joint's operations
with the coordinate's name (task 4.8). A document with no `animation`
keeps the viewer's starting timeline. `trigger` and the panel's presses
refuse an instruction naming several drivers; `signal(name)` sends them.

## Review of the loader of the one form and of groups 2 and 3 (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched, every change inside `packages/machinome-viewer/`).

Run again: the widget's whole suite, **90 files passed, 1 skipped; 2541
tests passed, 2 skipped**; both type checks clean; the widget's
`src/clocked-corpus.json` is the framework's corpus byte for byte (`cmp`).
43 of the corpus's 44 machines replay whole; `BoundedTrain` waits.

Accepted as built. What it found, and what is done with each:

- **A play's follower at rest is not in the document.** The engine starts
  each play's held memory where the model's rest render left the follower
  (`_rest_held`), a value the model's own code gives and nothing in the
  document carries, so a second runtime cannot start a play. Not a word a
  developer writes: the framework publishes it in the play's entry, red
  first, and the corpus is regenerated; then task 2.3 here (`Play`) and
  2.6 are built and `BoundedTrain` leaves the waiting list. One builder
  does both sides.
- **A rate's refusals cannot name the relation as written.** A commit
  publishes `description` and `stated_by` so that a consumer's refusal
  names what a reader finds in the model; a `rates` entry and its switches
  publish neither, so the viewer names "the rate= relation moving
  '<part>'" where Python names the relation and the switch as written.
  The framework publishes them the same way, with the same builder.
- **Controls of version 17 fail the placement check** that compared the
  joint's operations with the coordinate's name: task 4.8's.

For the next builder of the page: a version 17 machine with no `State` is
now answered by `viewer.machine()`, the posed driver chrome is not built
for it and `setDriver` writes a table nothing is posed from; versions 1 to
17 all load, meeting in `assertRenderableScoped` (`src/viewer.ts`).

## `Play` in the runtime, and refusals that name what was written (tasks 2.3 and 2.6)

Bench at `abbbf048`. First the framework's part (its evidence, "What the
document says, added for plays and for refusals"): a `plays` entry now
publishes `rest` (where the follower stands where the machine is built,
where `held` starts), `description` and `stated_by`; a `rates` entry
`description` and `stated_by`; each switch `written`, the switch as
written. The framework's corpus was regenerated: every script and every
recorded step result byte for byte as before, only the eleven documents
with a motor or a play changed, by those keys alone, every identity equal.

### The fixtures

- `src/clocked-corpus.json`: the framework's `tests/machine-corpus.json`
  copied with `cp`; `cmp` equal: 339,059 bytes, md5
  `63228848bff20b067a7e27706b7159e5`, 44 machines, 236 steps, 2,312
  recorded numbers (the census unchanged).
- New `src/clocked/play-fixtures.json`, written from the framework's engine
  by a scratch script on the bench's venv
  (`.../scratchpad/play/plays.py`, reading the framework only), the trees'
  `mtime` dropped: four scenarios over `tests/machine_project/plays.py`
  -- `rest`, the vault's wheel pack built with `wheel_pack(initial=5.0)`,
  every follower resting at 5 degrees, carried both ways, a snapshot taken
  in a glide and restored, a reset, a signal of zero duration on the dial
  refused (`ValueError`, the position of `wheel3` reads it); `stopped`, the
  last wheel ranged to 20 degrees either way, a stop through the chain
  halting the dial both ways; `pointer`, the pointer turned back twice the
  last wheel, ranged; `train`, `BoundedTrain` with a signal replaced on its
  way and the button counted -- each with its document, script and, after
  each step, the engine's whole bank, run record or refusal and each
  part's value; and `outside`, `PlayTrain`'s document with the engine's own
  refusal of it started at `x = 100` (`Sim(PlayTrain(), state={'x':
  100.0})`).
- `src/clocked/rate-fixtures.json`: its twenty documents republished from
  the framework (`.../scratchpad/play/refresh_rates.py`), each shown to
  differ from the one it replaced only by the added keys; the recorded
  numbers and messages left as they were (the engine's behaviour is
  unchanged, as the corpus shows).

### Red

Written before the runtime was touched, and run against the committed
`src/clocked/document.ts` and `machine.ts` (the runtime as built was put
aside and the committed files printed back with `git show HEAD:<path>`,
then the built files put back) and against the corpus not yet copied:

- `src/clocked/clocked-corpus.test.ts`: the bytes pinned to the new file,
  `WAITING` emptied, and a new "waits for nothing: every machine of the
  corpus replays whole" (44 machines, 236 steps, 2,312 numbers compared);
- `src/clocked/document.test.ts`: "loads every machine of the corpus" (it
  left `BoundedTrain` out), "reads a chain of plays...", "starts a play's
  held memory at the rest the document publishes, wherever that is", "names
  a rate relation, its switch and a play as the document publishes
  them...", "refuses a play whose follower stands outside what its source
  admits...", "refuses a play whose source neither an input nor a follower
  carries...", and the malformed-entry test given a missing `rest`,
  `written` and `description`; "refuses a play, whose follower's rest
  position the document does not publish" deleted, its subject gone;
- new `src/clocked/play.test.ts` (5 tests over `play-fixtures.json`);
- `src/clocked/rate.test.ts`: the product's refusal equal word for word to
  the framework's recorded message; the astrarium's refusal naming the
  switch as the framework does, and equal to its message but for how the
  run is asked (`machine.run(4)` for `sim.run(4)`).

      npx --no-install vitest run src/clocked/clocked-corpus.test.ts src/clocked/document.test.ts src/clocked/play.test.ts src/clocked/rate.test.ts
      Test Files  4 failed (4)
      Tests  18 failed | 118 passed (136)
      → expected 337765 to be 339059
      → clocked-corpus.json#BoundedTrain carries a clocked machine this viewer cannot execute: its `machine.plays[0]` holds the follower "y.turn" of "x" under "_play0_held", and the document publishes no rest position to hold it at ...
      → expected 222 to be 236                                  (the census closed)
      → play-fixtures.json#rest carries a clocked machine this viewer cannot execute: its `machine.plays[0]` holds the follower "wheel3.turn" of "dial" ...   (and #stopped, #pointer, #train)
      → expected 'machine.json carries a clocked machin…' to contain '(x, y.turn) drives y.turn: its source…'
      → expected 'the rate= relation moving \'crank.tur…' to be '(angle, running) drives crank.turn'
      → expected 'the rate= relation moving \'crankshaf…' to be '(key, throttle) drives crankshaft.tur…'
      → expected 'the run machine.run(4): the rate of t…' to contain 'the rate of (enabled, wind, shaft.tur…'

One message of each, red: the rate relation (the product, "the rate=
relation moving 'crankshaft.turn'" where the framework writes "(key,
throttle) drives crankshaft.turn"), the switch (the astrarium, "would
switch at < of <level>" where the framework writes "would switch at
((shaft.turn - wind) < 10)"), the play (a document of `PlayTrain` with its
input started at 100, refused by the old loader for a missing rest
position rather than naming the play).

### Built

- `src/clocked/document.ts`: `readPlays` reads each `plays` entry whole
  (`source`, `follower`, `low`, `high`, `held` minted as a rate's memory
  is, `rest`, `description`, `stated_by`), refuses as the framework's
  `_compiled_plays` does and naming the play as written (one source of two
  plays; a source neither a declared input nor the follower of another
  play; a chain reaching a follower from itself), finds each play's
  `origin` by following its source through the other entries' followers,
  and writes its `value`, the follower over the bank, as the framework's
  graph is: `max((S - high), min(held, (S - low)))`, `S` the source's own
  value down the chain. The held ids join the memory (in the bank and every
  snapshot, never in `order` or `state()`), and each starts at its entry's
  `rest`. `admitted` refuses a starting bank whose follower stands outside
  what its source admits (`_admitted`), naming the play. A rate and a play
  carry `description` and `statedBy` off the document (`named`), and a
  switch its `written`; the runtime's relation on a switch is described
  `<rate>, its rate switching at <written>` and carries `written`.
- `src/clocked/machine.ts`: `capture` holds every play whose chain an
  input of `inputs` starts at its follower's value read from `before`,
  every follower read before any is written (`Machine._capture`; the
  framework builds the dictionary first for the same reason); a machine
  with a play keeps memory (`memorised`); the chattering refusal names the
  switch as written. Nothing else changed: the stop through the chain is
  the published bound's chain over the input and the held memory, clipped
  as any kinked level is, and halts the signal on the input.

### Green

    npx --no-install vitest run src/clocked/clocked-corpus.test.ts src/clocked/document.test.ts src/clocked/play.test.ts src/clocked/rate.test.ts
    Tests  135 passed, 1 failed: the malformed-entry test's patterns, written
    as `machine\.plays\[0\]\.rest`, missed the backquote the loader writes
    after a block's name (`` its `machine.plays[0]`.rest ``); the patterns
    corrected to the loader's own quoting: 136 passed.

Every play scenario replays bit for bit: the banks with each `held`, the
runs (the stops on `wheel1.turn` and `pointer.turn` halting the dial
`blocked`), each part by its published placement, the zero-duration
refusal. **The corpus: all 44 machines replay whole, every recorded float
equal; `WAITING` is empty.** `BoundedTrain` replays from its step 0 (its
stops on `z.turn` both ways, the snapshot, the restore and the reset).
The product's refusal is now the framework's message word for word; the
astrarium's the framework's but for `machine.run(4)`.

Both type checks clean (`npx --no-install tsc --noEmit` and `-p
tsconfig.app.json`).

New after the suite below began, and run on its own: "a chain of three
plays stands after one run where it stands after the same seconds passed
in several" (`play.test.ts`, the spec's scenario "A three-wheel chain
follows in order"): the wheel pack's dial sent to -300 over two seconds,
run once for 3 s and, on a second machine, as 0.5, 0.25, 1.75 and 0.5 s,
the two snapshots equal. It passed when first run (a split run captures
nothing a whole one does not: a play is captured only where a signal on
its chain's input starts, arrives or is halted, and the input's value is
the signal's own straight line at every instant). `play.test.ts` and
`counters.test.ts` together: 46 passed.

### 2.6 Group end

- The widget's whole suite, once (`npx --no-install vitest run`, 64 s):
  **91 files passed, 1 skipped; 2552 tests passed, 2 skipped** (90 files
  and 2541 tests at the start: the new file `src/clocked/play.test.ts`
  with 5 tests, `BoundedTrain`'s replay now run, and the tests of
  `document.test.ts` and `clocked-corpus.test.ts` above). No unhandled
  `onTaskUpdate` timeout this time. The split test was added after this
  run collected its files; with it the suite holds 2553.
- Both type checks clean.
- The corpus: `src/clocked-corpus.json` and the framework's
  `tests/machine-corpus.json` equal (`cmp`); **all 44 machines replay
  whole, 236 steps and 2,312 recorded numbers, every float equal;
  `WAITING` is empty.**
- The counters: `counters.test.ts` unchanged and green (40 passed): 1.1's
  `TODAY` and `RECORDS`, 1.11's numbers and 2.4's motor nothing reads, as
  recorded. A play adds no counter: its captures evaluate its published
  value at a signal's start, arrival or halt, as a motor's captures do,
  and are counted by nothing.
- Tasks ticked: 2.3 and 2.6.

**Where the viewer's text and the engine differ.** The spec's "A play
follows its source on the one runtime" says the viewer captures the held
position also "where an event writes a value the play reads", and that "a
capture breaks the run's path". The engine does neither: a play's source
is an input or another play's follower, which no event writes, so
`Machine._capture` holds a play only where a signal on its chain's input
starts, arrives or is halted, and the path breaks there for the signal and
not for the capture. The runtime follows the engine; the text is the
ordering session's to settle.

**Tests rewritten to the new rule.** `document.test.ts`: "loads every
machine of the corpus but the one keeping a play" becomes "loads every
machine of the corpus"; "refuses a play, whose follower's rest position
the document does not publish" is deleted (the document publishes it);
`rate.test.ts`: the comment saying a rate relation has no description;
`clocked-corpus.test.ts`: the pinned bytes and `WAITING`.

The framework's whole suite at the end (its evidence): 11 failed, 5053
passed, 56 skipped; the ten expected and
`test_docs_structure...test_the_viewer_facts_are_the_widget_s` (`'1 to
16' != '1 to 17'`), the manual's `conf.py` not yet following this
package's `machinomeDocumentVersions` 1 to 17 of the loader of the one
form.

## Review of the play's rest, the published names and `Play` (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched; both packages, each for its part). Run again: the
framework's simulation suite, **1013 passed, 1240 subtests**; the widget's
whole suite, **91 files passed, 1 skipped; 2553 tests passed, 2 skipped**;
both type checks clean; the widget's corpus the framework's byte for byte
(`cmp`), its waiting list empty: all 44 machines replay. The whole
framework suite is the builder's run: 5053 passed, 11 failed, ten expected
(the tutorial's two, eight on a viewer bundle the bench has not built) and
one the manual's fact of the document versions the viewer reads
(`docs/conf.py` says 1 to 16, the widget 1 to 17 since the loader read the
one form); it is set when the viewer reads 17 alone (task 4.1).

Accepted as built: the switch's key `written`, the identity unchanged
(`rest` is a value of the first bank). Written at this review into the
`export` delta (a play's `rest`, `description` and `stated_by`; a rate's
`description` and `stated_by`; a switch's `written`) and into the
`viewer-package` delta, whose play requirement said the viewer captures
where an event writes what a play reads: the engine makes no such capture,
nothing an event writes being a play's source, and the runtime follows the
engine.

With this the runtime does what the Python engine does on every machine of
the corpus. What stands around it (the page's handle, the hooks, the
controls, the panel) still speaks the old way: group 4.
