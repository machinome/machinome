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

## The page, first part: the one loader, the frame, the handle, the refusals

Bench at `7c5d2fdf`, the tree clean. The widget's suite at the start: 91
files, 2553 tests passed, 1 file skipped.

### The waiting list

`widget/waiting.ts` holds the one list of test files that wait for a later
task, each with the task and why; `vitest.config.ts` excludes them and
nothing else (`test.exclude`, after vitest's own defaults). Every test file
not on it must pass. Its entries as each task below leaves it are given at
the task; the list as this part leaves it is at its end.

### 4.1 The viewer reads only the one form

**Red**, new in `src/document.test.ts`, "assertRenderable reads only the
one form" (13 tests: a version 17 document with its `machine` block read;
versions 16, 8, 2 and 1 refused naming the version and 17 and saying to
export the model again; 18 refused naming it and 17; a version 17 document
with no `machine` refused saying it carries no machine; `program`,
`clocked` and `animation` each refused by name; `$t` in an operation, a
binding entry and a flexible parameter refused naming it and the
expression), `src/version.test.ts` (`machinomeDocumentVersions` `[17]`) and
`tests/test_bundle.py` (`document_versions()` and `describe()` `[17]`):

    npx --no-install vitest run src/document.test.ts src/version.test.ts
    × DOCUMENT_VERSIONS > is declared in package.json ... → expected [ 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, …(7) ] to deeply equal [ 17 ]
    × ... refuses a document of version 16 ... → expected [Function refused] to throw an error
    × ... refuses a document of version 8 ... → expected [Function refused] to throw error matching /\b17\b/ but got '/m.json carries a clocked machine thi…'
    × ... refuses a version 17 document carrying no machine block → ... but got '/m.json carries a clocked machine thi…'
    × ... carrying `clocked` / `animation` → expected [Function refused] to throw an error
    × ... refuses an expression naming `$t` ... → expected [Function refused] to throw an error

    pytest tests/test_bundle.py tests/test_version.py
    FAILED test_declares_the_document_versions_this_build_reads
    FAILED test_describe_reports_the_packages_own_document_versions   (BundleMissing: no bundle on the bench)

(`program` and 18 were refused already, by the program loader and the
version list.)

**Built** (`src/viewer.ts`, `assertRenderableScoped`): a version outside
`RENDERED_VERSIONS` is refused naming it and 17, an older one saying to
export the model again; a version 17 document carrying `program`,
`clocked` or `animation`, or no `machine`, is refused by name before
anything is read; every document is loaded by `loadClocked` and none by
`loadProgram` (`LoadedDocument.program` is `null` until 4.3 removes it);
the controls are read against `controlCoordinates`; the names an
expression may read are the drivers and the machine's `declaredNames`, a
binding entry also its placeholders and its own-name; `$t` reached from an
operation, a colour condition, a flexible parameter or a binding entry is
refused naming the expression. The conditional's version gate
(`assertNoConditional`, below 15) is deleted: no version below 17 is read.
`package.json`: `machinomeDocumentVersions` `[17]`. `loadClocked` still
reads a `clocked` block below 17: only the request path's tests give it
one, and both go in 4.3.

The bundle built once with `node build.mjs` (a build, not an install) for
`describe()`: `tests/test_bundle.py tests/test_version.py` 14 passed.
Neither the handle nor the browser global carries the document versions,
and none is added (no new member); `describe()` and the bundle's define
report `[17]`; the banner names the API version only, as before.

The framework's manual: `packages/machinome/docs/conf.py`
`source_document_versions` set to `'17 to 17'`, which is what
`test_the_viewer_facts_are_the_widget_s` builds from `[17]`
(`f'{versions[0]} to {versions[-1]}'`); `tests/test_docs_structure.py`: 49
passed. It reads "17 to 17" on the manual's pages; the manual's own
wording is the framework's phase 6.

**Tests rewritten to the new rule** (each one's subject the loader's
version gate, which the one form removes):

- `src/document.test.ts`: the document helper is the one form (version 17,
  a `machine` block with no relation, no `animation`); deleted "accepts a
  version 1 document", "leaves a $t document alone", "leaves a `$t`
  parameter alone" (each now refused, by the new block); "accepts a
  version 2/3/4 document ..." read as the one form; the version-18 test
  names 17; the bindings tests whose entries read `$t` read a declared
  driver instead; the framework's `marked` bench (version 2, no generator
  in the repository) is read into the one form by its `drivers` and
  `root`, the file untouched. **Deleted**, the section "assertRenderable
  on a document carrying a program" (18 tests: versions 5 to 13, the
  program's names, placeholders and computed values, a version 13 profile
  call), its subject the program the one form removes ("The viewer
  executes a document's published program", "A program the viewer cannot
  execute is refused by name", both removed by the delta); nothing
  replaces them. **Moved unchanged** to new `src/document-controls.test.ts`,
  with the helpers it reads, the section "assertRenderable on a document
  carrying controls" (9 tests), which waits for 4.8.
- `src/color.test.ts`: the lamp document is the one form; "loads a posed
  choice without inventing a missing running program" reads a machine on
  it; "selects the standard-produced %s runtime by payload" loads the
  `posed` and `stated` fixtures as machines (the `running` row and the
  fixture, a version 14 program, gone); deleted "refuses both execution
  payloads together in version fourteen" and "admits existing profile,
  Follow and time-drive payloads in version fourteen" (a program); "refuses
  old-version choices" keeps its second half, an undeclared binding input.
- `src/conditional.test.ts`: deleted the sections "a version 15 document
  is executed by its payload" (4 tests) and "a conditional in a document
  declaring less than 15 is refused" (6 tests) but its last test, their
  subject the versions before 17; in their place "a conditional is read in
  a document of the one form" (in an operation, a binding entry, a colour
  condition); "a text holding ? that does not parse" reads a version 17
  document.
- `src/validation-pressure.test.ts`, `src/surroundings-viewer.test.ts`,
  `src/share-one-geometry-viewer.test.ts`: the hand-written document
  declared version 17 with a `machine` block and no `animation`, nothing
  else (their subjects are the expression table, the lighting and shared
  geometry, which the plan does not touch).

**The waiting list after 4.1**: `src/app.test.ts` (4.9),
`src/document-controls.test.ts` (4.8), `src/layers.test.ts` (4.9),
`src/look.test.ts` (no task of 4.7 to 4.16 names it: its
`tests/fixtures/materials/` regenerated at 17), `src/follow-the-slider.test.ts`
(4.11), `src/draw-on-change.test.ts` and `src/machine-change.test.ts` (4.4,
this part), `src/expression-reuse.test.ts`, `src/flat-pass-parity.test.ts`,
`src/run/source-timing-version.test.ts`, `src/run/time-drives.test.ts`
(4.3, this part). Without the list the suite failed in 16 files.

**Green**: the widget's whole suite, the list in force: **81 files passed,
1 skipped; 2165 tests passed, 2 skipped**. Both type checks clean.

### 4.3 What the runtime imported from `src/run`, moved; `src/run` and the request path deleted

**The move, confirmed against the import graph.** What the runtime
(`src/clocked/*.ts`) imported from `src/run` before any change, read from
its import statements: `run/jumps` -- `along`, `branchOf`, `copySign`,
`deduplicated`, `farSideOf`, `kinkBreaks`, `merged`, `nextAfter`,
`noLevel`, `onSurface`, `surfacesOf`; `run/program` -- `evaluateExpression`,
`kinkLevel`, `LandingInvariantError`, `JUMP_PRIMITIVES` and the types
`JumpPrimitive`, `PathHost`, `ProgramJump`, `ProgramLimits`, `ProgramPlan`;
`run/scope` -- `nest` (`degree.ts`), which the design's list did not name.
Outside the runtime the page imported `run/pose` (`clockedScope`, `posed`)
and `drivers.ts` `run/scope` (`nest`); `expressions.ts` imported
`run/profiles` (`profileOverlap`), a removed capability.

Moved, the code verbatim but for comments that named the deleted
runtime, into modules the runtime owns: `src/clocked/primitives.ts` (the
above and what they call: `whole`, the comparisons, `ordinalOf`,
`fromOrdinal`, `ulpOf`, `halved`, `WALK_STRIDES`; `UnsupportedLaw`,
`TooManyCrossings`), `src/clocked/scope.ts` (`nest`, `assertNestable`) and
`src/clocked/pose.ts` (`clockedScope`, `posed`). Two things are not
verbatim: `along` reads `start + delta * t` itself, the run's registry of
curved source paths (`motion.ts`) having nothing registered by the
runtime; and `PathHost` and the evaluation scope lose `profiles`, which
no machine set. With only the imports re-pointed and before anything was
deleted, the runtime's tests: **15 files, 376 passed**, `tsc` clean.

**Deleted** with `rm`: `widget/src/run/` whole (its worker, engine,
program, jumps, contacts, profiles, Follow and the rest: 20,030 lines with
its tests, among them the fixtures `follow-wrapped-v12.json`,
`follow-wrapped-commands-v12.json`, `profile-overlap-v13.json`,
`profile-overlap-v13-outcome.json`, `profile-overlap-numeric-corpus.json`),
`src/running-corpus.json`, `src/time-drive-corpus.json`,
`src/clocked/request-corpus.json`, `widget/tools/expression-pressure.ts`
(a census tool over `loadProgram` and `Run`), `tests/fixtures/source-timing/`
and `tests/fixtures/nonfinite-running-law-v11.json` (read only by deleted
tests). `build.mjs` builds no worker and defines no `__WORKER_SOURCE__`,
nor does `vitest.config.ts`.

**The request path** (`move`, `trigger`, `step`, `rate` on the runtime's
machine, and what only they used): `machine.ts`'s `move`, `trigger`,
`step`, `rate`, `declarationOf`, `eventOn`, `clipped`, `judged`;
`bounds.ts`'s `boundAt`, `valueAt`; `events.ts`'s every-crossing mode of
`nextEvent` (its `first` flag and default endpoint) and `located`'s count
refusal; `document.ts`'s reading of a `clocked` block below version 17
(`ONE_FORM_VERSION`). The types `ClockedRequest`, `ClockedCommit` and
`ClockedStop` stay: the panel and `clocked/drawing.ts` (4.9's) name them.

**`viewer.ts`, the program path**: `RunHandle`, `viewer.run()`, the run's
state, `startRuntime`, `request`, `refreshTransport`, the run chrome
(`rebuildRunChrome`, `runLayerInput`, `buildRunChrome`,
`buildInstructionControl`, `buildRunInputRow`, `buildTransportBar`,
`summarise`) and `LoadedDocument.program` deleted; the part surface's press
and turn answer nothing (they were requests of the run; 4.8). The
machine's old verbs on the page: `machine().move` and `machine().trigger`
gone from the handle (4.6 refuses them); the panel's requests, its drawn
presses and its followed slider call `noRequest`, which throws naming the
request and `machine().signal(...)` -- compiled, refused when pressed,
nothing called at import or mount. `app/index.tsx`: `posed()` reads
`machine()` alone and `usePlay`'s callback throws an `AppRefusal` (4.7).
`runControls.ts` and its test are untouched (4.9). `expressions.ts` loses
`profileOverlap` and `EvalScope.profiles`; the loader's inspector still
refuses a `profileOverlap` call by name.

**Deleted test files**, each with what it proved and what replaces it:

| file | proved | replaced by |
|---|---|---|
| `src/run/acceptance.test.ts`, `program.test.ts`, `run.test.ts`, `jumps.test.ts`, `edges.test.ts`, `motion.test.ts`, `commands.test.ts`, `protocol.test.ts`, `runtime.test.ts`, `republish.test.ts`, `running-corpus.test.ts`, `cost.test.ts` | the mechanistic program executed in the worker, its corpus, its cost, its republish ("The viewer executes a document's published program", "The step reproduces the producer's own integration", "A program the viewer cannot execute is refused by name", "The two runtimes agree on a conformance corpus", "The worker executes a law that reads the coordinate it drives", "The worker orders a block per piece", "Only what moves along a step's path is walked", all removed) | the one runtime's corpus replay, counters and signal tests |
| `src/run/constant-block-motion-reuse.test.ts`, `contact-proof.test.ts`, `kink-probe-cache.test.ts`, `periodic-constraints.test.ts`, `profile-cache.test.ts`, `profile-contact.test.ts`, `profile-installed-benchmark.test.ts` | the removed capabilities `constant-block-motion-reuse`, `running-two-envelope-follow`, `kink-probe-throughput`, `standing-bound-bind-cache`, `finite-convex-profile-contact` | nothing: removed with their capabilities |
| `src/run/time-drives.test.ts`, `source-timing.test.ts`, `source-timing-curta.test.ts`, `source-timing-version.test.ts` | time drives and source timing ("A maker operates an autonomously powered running machine", "Time-drive compatibility is checked before execution", "Source-timed running programs are compatible by declaration", "Curta source timing is pinned by producer evidence", removed) | `rate.test.ts` and the corpus's motors |
| `src/run/pose.test.ts`, `src/run/scope.test.ts` | the bank's pose scope; `nest` | moved to `src/clocked/pose.test.ts` (the `poseScope` cases, a program's clock name, gone; `clockedScope` and `posed` kept) and `src/clocked/scope.test.ts` unchanged |
| `src/clocked/cost.test.ts` | milliseconds of `move` and `trigger` and of the clock transport's frames | `counters.test.ts` (1.11, 2.4) |
| `tests/test_running_document.py`, `tests/test_time_drive_document.py`, `tests/test_source_timing_browser.py`, `tests/test_profile_document.py` | the Pascaline, the astrarium's time drive, the Curta's source timing and the version 13 Bound in a browser through `run()` | nothing yet: the browser checks of the one machine are 4.18's |

**Tests of the request path deleted or written again on signals**, in the
eight files that read `request-corpus.json` and the runtime's others:

- `clocked/machine.test.ts` (48 tests to 14): the commit's three cases
  (pre-event bank, a comparison coerced, a non-finite commit refused) and
  atomicity (a refused run never posed, a refused pose standing) written
  again on signals and runs, on a hand-written document of the one form
  and the corpus's `Shut`; the session on signals; deleted "one request"'s
  conversion, resumption, same-float and conflict cases (the corpus replay
  of `ScaledStroke`, `Calculator`, `Counter`, `SamePair`, `UlpPair`,
  `Conflict` proves them on runs), its crossing-count refusal (ruling 20
  removes it), "a request this machine has no meaning for", "a request
  that moves the CLOCK", "a request reports both ends", "a declared
  instruction is ONE request" (no request, no moving the clock; the
  signal refusals are `signals.test.ts`'s);
- `clocked/clock.test.ts`: "what the cap is FOR" deleted (its case, a
  stalled frame refused for its crossings, is gone by ruling 20); the
  advance's four tests kept;
- `clocked/split.test.ts`: "splitting a request where NO constraint binds"
  written again as **a run split into several** on the 18 corpus machines
  with no bound, motor or play (each run of one second made as 2, 4 and 8
  runs: the same events, by relations, targets and signalled positions,
  the same refusals, the same final snapshot); "where a constraint DOES
  bind" (`Gate`, the clip read once per request) deleted; the
  `CHATTERING` document regenerated at version 17 (below);
- `clocked/document.test.ts`: re-pointed to the corpus of the one form
  (the same 44 machine names), `document.clocked` read as
  `document.machine`; rewritten to it: Calculator's identity read from its
  document, Regulator's order (it gained `gravity`), "carries no `machine`
  object", the block named `machine.*` in three refusals, the clock read
  through a binding by `reads`, the clock guard over all 37 bounds of the
  corpus (every machine banks the clock);
- `clocked/events.test.ts`: the two corrections (`Teeth`, `LandingOrder`)
  written again on signals and runs; `nextEvent`'s direct tests pass the
  endpoint; the hand-written helper and the `ENDLESS` and `REFIRING`
  documents of the one form;
- `clocked/counters.test.ts`: "today's numbers" (the script as `move`
  requests) deleted -- `TODAY` and `RECORDS` are held by 1.11's tests of
  the same script as signals and runs, unchanged; the counting seam's two
  tests on a signal and a run;
- `clocked/time.test.ts`: "is not moved by a request on a driver" deleted;
- `clocked/signals.test.ts`: "is refused by the request path, which moves
  one input" (`trigger`) deleted;
- `expression-lifetime.test.ts`: its document the one form, loaded by
  `loadClocked`; "replays all clocked corpus operations unchanged under
  pressure" on the corpus of the one form with signals and runs (every
  machine, `KinkedCounter`'s kinked level among them); deleted "keeps a
  running bank stable while traversing a kink", "reconstructs a held path"
  (`Run`, `LevelPaths`), "classifies root plus bindings above the
  threshold" and "reconstructs retained kink operands" (the program's
  derived shapes and kinks; the runtime's kinked levels across
  reclamations are the corpus replay under pressure);
- `expression-reuse.test.ts`: C's corpus pass on signals and runs, its
  running-corpus pass deleted; `wide` the one form;
- `flat-pass-parity.test.ts`: every corpus machine with a bindings table
  driven through its own script of signals and runs (32 tests); deleted
  the nine `tests/fixtures/` documents of versions 5 to 10 (seven of them
  programs), the source-timing, running-corpus, time-drive and Follow
  cases;
- `expressions.test.ts`: "1.8 differential" over the running corpus and
  three program fixtures deleted (`PathValue` over a program's followed
  quantities, the removed `incremental-path-piece-evaluation`);
- `flat-pass.test.ts`: E12 (`profileOverlap` with profiles in the scope)
  deleted, the profile capability removed;
- `color.test.ts`: two assertions on `loaded.program`, a field no more;
- `tests/test_bundle.py`: "the bundle carries the worker and is one file"
  is "the bundle is one file".

**Regenerated**: `Endless`, `Refiring` and `Chattering`, embedded in
`events.test.ts` and `split.test.ts`, by the earlier builder's script
(`.../scratchpad/p19a/documents.py`, the framework's corpus generator's
`document_of`, read-only), now publishing version 17.

**Found: a split run derives an event's instant one representable value
apart.** `Clearer`'s ring signalled by 60 over a second fires at
0.8333333333333334 in one run of 1 s and at 0.8333333333333333 in two of
0.5 s; the landing, the targets and the bank are the same. The
framework's engine does exactly the same (`Sim` on `Clearer`, run 1.0
against 0.5 twice, from a scratch script on the bench's venv:
`[[0.8333333333333334]]` against `[[], [0.8333333333333333]]`). So the
split test compares events without their instants. A page's frames cut
every run, so an event's reported instant depends on the frame it falls
in, by an ulp; nothing else does.

**The waiting list after 4.3**: `app/app.test.tsx` (4.7, new: `usePlay`
played `machine().trigger`, P6 and Q6 read `viewer.run()`),
`src/clocked/drawing.test.ts` (4.9, new: drawn transitions of requests),
and those after 4.1 less the four of 4.3 (`expression-reuse`,
`flat-pass-parity` taken up; `run/source-timing-version`,
`run/time-drives` deleted).

**Green**: the runtime's tests **15 files, 314 passed** (the corpus: all
44 machines, `cmp` equal to the framework's; `counters.test.ts` with
`TODAY`, `RECORDS`, 1.11's and 2.4's numbers unchanged). The widget's whole
suite, the list in force: **60 files, 1548 tests passed**. Both type
checks clean. No source imports `src/run` (`grep`), but
`src/draw-on-change.test.ts`, on the list. The bundle rebuilt with
`node build.mjs`; `tests/test_bundle.py tests/test_version.py` 14 passed;
the package's Python tests collect (343).

### 4.4 Every frame runs the machine; the clock transport deleted

**Where the red went.** `src/draw-on-change.test.ts` and
`src/machine-change.test.ts`, which the task names, are written against
documents of versions before 17 and against the timeline, the ramps, the
clock transport, the run, drawn presses and part presses; neither could
hold a running test of the frame without rewriting what belongs to later
tasks. The frame's tests are in the new `src/machine-handle.test.ts`
(which 4.5 names), on the bench of `machine-change.test.ts` (the real
`mount()` in jsdom, a counting renderer, the animation loop driven frame
by frame) over the corpus's own documents of the one form, `Counter` (at
rest: no motor, nothing on its way) and `Regulator` (a motor on from rest,
its wheel placed by its travel, a release counted once a second). The two
named files stay on the waiting list, for 4.9 and 4.7 (below).

**Red**, 8 tests:

    npx --no-install vitest run src/machine-handle.test.ts
    × advances the clock of a machine at rest, frame by frame  → expected +0 to be 0.4800000000000003
    × multiplies the wall seconds by the speed                 → expected +0 to be 9.600000000000001
    × caps a stalled frame at what clockAdvance allows         → expected +0 to be 0.06666666666666667
    × runs nothing on an on-demand mount                       → on-demand rendering requires external animation, autoplay false and no interactive controls
    × a frame at rest ... poses nothing and draws nothing      → expected 0 to be greater than 0   (time did not move)
    × poses and draws once a frame while the motor turns       → Cannot pose wheel operation 0 (r, "_b5"): expression "_b5" evaluated to NaN
    ✓ is not told of frames that move only time                 (nothing moved at all)
    × is told once in each frame an event changes the bank     → Cannot pose wheel operation 0 (r, "_b5") ...
    Tests  7 failed | 1 passed (8)

The on-demand case is 4.6's (the mount options) and was taken out of this
file; it is written there.

**Found: a page could not mount a machine with a motor.** The page posed
the tree from `machine.state()`, which leaves out the memory a motor keeps
(`_rate0_carried`, `_rate0_since`, `_rate0_rate`), and the published
placement of a motor's part reads it: `Regulator` failed to mount. The
page now poses from the whole bank (`machine.snapshot().bank`) at load, on
a republish and in the pose hook.

**Built** (`src/viewer.ts`):

- `runFrame`: while the machine's time runs (`timeRuns`, true from every
  load), every animation frame makes one `machine.run(clockAdvance(wall
  seconds, speed()))`; a run the machine refuses stops time and is kept in
  `clockRefusal` for the panel, the machine standing where the previous
  frame left it.
- The pose hook, during a frame's run (`framing`), updates the tree only
  where it reads what moved (`WidgetTree.reads(changes)`, new in
  `tree.ts`: an operation, a colour condition or a flexible parameter) and
  draws nothing, the frame loop drawing a picture that changed (ADR-080);
  a host's operation poses and draws as before. The page is told of a
  change (`onMachineChange`) where a bank value other than `time` moved --
  the motor's memory is not a value the page reads -- and of nothing else.
- Deleted: the clock transport's frame (`clockFrame`, one `move(clock)` a
  frame), its door (`setClockPlaying`) and its state (`clockPlaying`), and
  with them `machine().clockPlaying()` and `machine().setClockPlaying()`
  from the handle (4.6 refuses both by name). The panel's transport DOM is
  4.9's: its play button does nothing and its step is a request
  (`noRequest`).

**Green**: `machine-handle.test.ts` 7 passed. A frame at rest on `Counter`,
thirty frames: no relation examined, no `nextEvent` call, no level, no
bound evaluation, no solve, no event, no tree update and no draw; the
clock alone advanced. The runtime's own `requests` and `poses` counters
read one each per frame: a run with nothing on its way calls the pose hook
once (1.11 pins it), and the page poses nothing there. On `Regulator`
every frame poses (one tree update) and draws once; the page is told once
in each frame the count moved and in no other.

**Where the viewer's text and the counters differ**: the delta's scenario
"A frame at rest does nothing but add time" says the work counters record
no pose; the runtime's `poses` counter counts the pose hook, which a run
calls once whatever moved (the corpus's and 1.11's pinned numbers), and
the page's pose -- the tree update -- is what a frame at rest does not
make. Not changed: the runtime's counters stay equal.

**The waiting list after 4.4**: `src/draw-on-change.test.ts` now waits for
4.9 (its documents and its moving cases: the timeline, ramps, transport,
run, drawn press and part press) and `src/machine-change.test.ts` for 4.7
(the notifications of requests, drawings, the transport and the slider,
which `useMachine` reads); the rest as after 4.3.

The widget's whole suite, the list in force: **61 files, 1553 tests
passed**. Both type checks clean.

### 4.5 and 4.5a The page's handle

**Red**, new in `src/machine-handle.test.ts` (11 tests on the corpus's
`Soroban`, `Counter`, `Product` and `Regulator`): `machine()` on a machine
with no `State`, its clock `time` in its bank; a signal answering a
promise of `[{input, status, admitted}]` once it has ended, pending before;
a named signal of two drivers (`Product` given `Both`, as in 3.1) answering
two entries; a refused signal thrown when sent, nothing changed; `stop()`
holding the clock, the bank and a signal on its way over thirty frames,
`run()` letting it go on; `run(1)` on a stopped machine drawing once and
answering, not a promise, a record equal field for field to the corpus's
record of the same run (`Counter`'s step 1), time staying stopped;
`run(1)` while time runs refused naming `machine().stop()`, nothing
changed; a page stopping `Regulator` as soon as the mount answers getting
it at its defaults at time zero after thirty frames; and 4.5a's three --
on a stopped machine a signal replaced before time runs answered
`cancelled` at 0 at once; on a running machine the first of two signals
sent between two frames answered `cancelled` at once and the second
`completed`; a signal a frame's run listed, replaced, answered `cancelled`
with the travel it made, `run(0)` then listing it once (`cancelled`, then
the new one `active`) and the next `run(0)` not again.

    npx --no-install vitest run src/machine-handle.test.ts
    ✓ viewer.machine() answers on every document > on a machine whose model declares no State ...
    × ... resolves when the signal has ended → viewer.machine(...).signal is not a function
    × ... answers a named signal of two drivers → viewer.machine(...).stop is not a function
    × ... throws a refused signal when it is sent → ... but got 'machine.signal is not a function'
    × (the seven others)                       → machine.signal / machine.stop is not a function
    Tests  10 failed | 8 passed (18)

(The first passed already: every document carries its machine since 4.1.)

**Built** (`src/viewer.ts`): `MachineHandle` gains `signal(name, words)`
(a `Promise<Outcome[]>`), `stop()`, `run()` and `run(seconds)` (a `Run`),
the runtime's own `SignalsAndRuns` no longer kept off the handle. The page
keeps, per input, the answer it owes the signal on its way (its group --
one promise per call -- its place, where its input stood when sent and the
input's scale): a signal sent replaces the answer owed on each of its
inputs, answered `cancelled` at once with the travel its input made, as
the runtime computes it (`admittedOf`); every run a frame or
`run(seconds)` makes answers the owed signals it lists `completed` or
`blocked` with their travel (a `cancelled` entry is a replaced signal,
answered already); a restore, a reset and a new machine loaded answer
every owed signal `cancelled`. A group resolves when every input it moved
has its entry. `stop()` stops the frames' runs; `run()` lets them go on
(refused on demand by `assertFrameLoop`, naming `run(seconds)`);
`run(seconds)` is refused while time runs, naming `machine().stop()`, and
otherwise makes one run, posed and drawn once by the pose hook, and
answers a plain copy of the run's record (`structuredClone`). No frame
runs the machine until the mount has answered its handle (`handed`). A
signal answered `cancelled` at once includes a signal a frame's run
listed: the runtime still lists it once in the next run, which the page
reads and leaves alone.

**The manual's entries** (`documentation.test.ts` wants one for every
member of `MachineHandle`): the viewer's reference pages are the
framework's, `packages/machinome/docs/reference/viewer/clocked.rst`, so
three entries were written there, the smallest form, before
`MachineHandle.move`: `MachineHandle.signal(name, words)` (one sentence:
what it sends and the promise it answers), `MachineHandle.stop()` (one
line) and `MachineHandle.run(seconds)` (one sentence: both forms). This is
a second file outside the viewer's package beside `conf.py`; the
assignment asks for these entries and the manual lives there. The page's
text around them still describes the old handle (task 5.1).
`documentation.test.ts` 94 passed; the framework's
`tests/test_docs_structure.py` 49 passed.

**Green**: `machine-handle.test.ts` 18 passed. The widget's whole suite,
the list in force: **61 files, 1568 tests passed**. Both type checks
clean.

**For the next builders**: `machine()` answers every document; its
`signal` answers a promise and `run(seconds)` a record. `state()` leaves
out the memory a motor keeps, so a scope that poses the tree must read
`snapshot().bank`, as the page now does. The old members of the handle
(`move`, `trigger`, `clockPlaying`, `setClockPlaying`, and `viewer.run()`)
are absent until 4.6 refuses them by name.

### 4.6 One module of refusals

**Red**, new `src/refusals.test.ts` (one test per row of the proposal's
table this task builds: `viewer.run()`, `setDriver`, `driver`,
`onDriverChange`, `setTime` (and its `?t=`), `trigger`; `machine().move`,
`trigger`, `step`, `rate` (and its signal), `clockPlaying` (nothing
replaces it, `machine().stop()`), `setClockPlaying` (`run()` and
`stop()`), `drawing` (the bank at each frame, `state()`); `setSpeed(0)`
naming `machine().stop()`, a positive speed accepted, a negative and a
non-finite one refused by value; the mount options `animation`,
`autoplay`, `time` (and `?t=`), `run: {dt}`, `{record}`, `{autostart}`,
`{nudge}`, `{jog}`, each naming the option and what to write, `speed` and
the other options kept), new in `src/options.test.ts` ("resolveOptions:
the one machine": each option refused by `resolveOptions`, `speed` kept,
an on-demand mount given no `animation` and no `autoplay` accepted, one
that presents the chrome or the parts still refused) and in
`src/machine-handle.test.ts` (the mounted handle throws for every removed
member, nothing changed; `setSpeed(0)` refused naming `machine().stop()`,
the speed kept and time running; `autoplay: false` refused at mount with
nothing fetched; an on-demand mount with neither option, its time stopped,
running by `run(1)`):

    npx --no-install vitest run src/refusals.test.ts
    Error: Cannot find module './refusals' imported from '.../src/refusals.test.ts'
    npx --no-install vitest run src/options.test.ts src/machine-handle.test.ts
    × refuses {"animation":"external"} at mount → expected [Function] to throw an error   (and the seven others)
    × accepts an on-demand mount given no animation and no autoplay → on-demand rendering requires external animation, autoplay false and no interactive controls
    × throws for each removed member ... → expected [Function] to throw error matching /viewer\.machine\(\)/ but got 'handle.run is not a function'
    × refuses setSpeed(0) ... → ... but got 'Playback speed must be a positive fin…'
    × refuses a mount option of the timeline at mount → promise resolved "{ apiVersion: 35, …(30) }" instead of rejecting
    × mounts on demand with no animation and no autoplay → on-demand rendering requires external animation, ...
    Tests  13 failed | 66 passed (79)

**Built**: `src/refusals.ts`, the one module that spells the removed
words: `VIEWER_REFUSALS` and `MACHINE_REFUSALS` (each a function that
throws naming what was called, with its arguments, and what to write),
`refuseMountOptions` and `refuseSpeedZero`. The handle carries them in
place of the members (`viewer.ts`; `ViewerHandle` and `MachineHandle`
declare them returning `never`); `playback.assertSpeed` refuses zero
first; `options.resolveOptions` refuses the options first, before
anything is resolved or loaded, and an on-demand mount asks only that
`driverControls` and `partControls` be `'none'`;
`assertOnDemandDocument` accepts every document carrying its `machine`.
`app/index.tsx` keeps compiling by two type annotations (4.7's file:
`usePose`'s store and `usePlayer` call refused members at run time).
`develop.ts` mounts the inspector without `animation` and `autoplay`, so
the development page mounts at all (4.14's file, one line).

**Tests rewritten to the new rule** (`src/options.test.ts`): "allows
on-demand rendering only for an externally controlled capture" without
`animation` and `autoplay`; "reproduces the published export behavior" and
"keeps what the host asked for" without the three fields; deleted "clamps
time into the animation cycle", the four tests of "resolveOptions: the
run" and the four of "resolveOptions: the running controls" (the options
are refused; `refusals.test.ts` and "the one machine" hold their refusal);
`assertOnDemandDocument`'s machine is the `machine` key.
`src/surroundings-viewer.test.ts`'s on-demand mode drops `animation` and
`autoplay`.

**Green**: `refusals.test.ts`, `options.test.ts`, `machine-handle.test.ts`
and `documentation.test.ts` 151 passed (no manual entry was needed: every
refused member keeps its entry). The widget's whole suite, the list in
force: **61 files, 1601 tests passed**. Both type checks clean. The
corpus: `cmp` equal, all 44 machines replayed; `counters.test.ts` 28
passed, `TODAY`, `RECORDS`, 1.11's and 2.4's numbers unchanged.

**What still mounts with a refused option** (each a later task's):
`capture.py` stages `animation`, `time` and `autoplay` (4.13: the capture
is refused at mount until then); the export page passes `autoplay: false`
for `?autoplay=0` (4.12); the development page's test (`develop.test.ts`,
on the list for 4.14) still expects the two options.

## The waiting list, as this part leaves it

| file | task | why |
|---|---|---|
| `app/app.test.tsx` | 4.7 | `usePlay` played `machine().trigger`; P6 and Q6 read `viewer.run()` |
| `src/app.test.ts` | 4.9 | version 8 documents with a `$t` part; the app shown in place of the clocked panel and the animation bar |
| `src/document-controls.test.ts` | 4.8 | the controls table on a document carrying a program, moved unchanged from `document.test.ts` |
| `src/layers.test.ts` | 4.9 | documents of versions 3 and 5; its V16 and V17 check the posed and running panels |
| `src/look.test.ts` | none of 4.7 to 4.16 names it | `tests/fixtures/materials/` at version 16, `running` a program: regenerated at 17 by the framework's `tests/materials_project/export_fixtures.py` |
| `src/follow-the-slider.test.ts` | 4.11 | the drag of ADR-081 on documents of versions before 17 |
| `src/clocked/drawing.test.ts` | 4.9 | drawn transitions of requests; deleted with `clocked/drawing.ts` |
| `src/develop.test.ts` | 4.14 | expects the development page to mount with `animation` and `autoplay` |
| `src/draw-on-change.test.ts` | 4.9 | documents before 17; the timeline, ramps, transport, run, drawn press and part press |
| `src/machine-change.test.ts` | 4.7 | a version 8 document; the notifications of requests, drawings, the transport and a dragged slider |

## Review of the page, first part (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched). Outside `packages/machinome-viewer/` it changed two
files of the framework's manual: the fact of the document versions in
`docs/conf.py`, as its assignment said, and three short entries in
`docs/reference/viewer/clocked.rst` for `MachineHandle.signal`, `stop` and
`run`, which the widget's own documentation test reads there. Both
accepted; the pages are rewritten with the manual (the framework's task
6.1), where "17 to 17" becomes a sentence a reader can read.

Run again: the widget's whole suite with the waiting list in force, **61
files, 1601 tests passed**; both type checks clean; the corpus the
framework's byte for byte (`cmp`), all 44 machines replaying. About 53,000
lines deleted: the request path, `src/run`, the corpora and tests of the
capabilities that are gone.

The framework's whole suite, run by this review with the bundle the
builder built (`widget/dist`, version 17 alone): **5072 passed, 13 failed,
35 skipped**. The thirteen:

- the tutorial's two (the framework's task 6.1);
- four that open a page (`test_layers` x1, `test_model_app` x1 and x2,
  `test_export_one_layer` x2): the app's hooks, the controls and the
  development page, tasks 4.7, 4.8 and 4.14;
- seven of the framework's own tests that still name older versions to
  the viewer: five of `test_sphinx_ext` (their test export declares
  version 1, which the viewer now refuses), `test_viewer_seam`'s
  declarations (it looks for 13 in `[17]`) and one of
  `test_web_viewer_capture` (17 not in `(2, 3)`). They are the
  framework's to update with the capture and the export page (tasks 4.12
  and 4.13, with the builder of the page's third part).

Accepted as built. Noted for later text: the delta's scenario of a frame
at rest says the work counters record no pose; the runtime's counter
counts the pose hook, called once a run, and what does not happen at rest
is the page's tree update. The scenario is reworded when the group ends.
An event's instant differs by one representable value between a run and
the same seconds split over several runs, in both runtimes alike (seen
before in the framework's task 3.15); nothing promises otherwise.

## The page, second part: the app's hooks, the controls, the panel

Bench at `e081ba13`, the tree clean. The widget's suite at the start, the
waiting list in force: **61 files, 1601 tests passed**.

### 4.7 The app's hooks on every machine

**Red**, `app/app.test.tsx` rewritten on a fake host of ONE machine (its
`state()`, its `signal()` answering a promise the test settles, and the
host's `end`): H1 `useMachine()` answers `{bank}` frozen, the same reading
after a render for another reason and after time alone moved, one render
for one notification; H2 a change before the subscription kept; H3 an app
calling `usePose()` refused naming `useMachine()`, one calling `usePlay()`
refused naming `usePlayer()`; H6 every hook on a machine with no `State`,
refusing nothing; H7 the reading holds `bank` alone; L the layers (L6 now
on a machine with no `State`, a change of the bank alone telling the hook
nothing); Q `usePlayer()`: a play sends the named signal and resolves
`'ended'` when its signals end (completed or blocked), `stop()` ends its
signals where they stand through the host and resolves `'stopped'`, a
second play is sent before the first is ended (`signal:Reach`,
`signal:Stand`, `end:Reach`), a refused instruction throws the handle's own
error and ends nothing, unmounting ends the play, a play after unmounting
sends nothing, a signal sent on the handle is not reported and a play it
takes over resolves `'ended'` with nothing ended. P (`usePose` on a posed
model) deleted: its subject is removed; H3 holds its refusal.

    npx --no-install vitest run app/app.test.tsx
    × H1 ... → AssertionError: one subscription per host: expected +0 to be 1   (TypeError: machine.drawing is not a function)
    × H3 ... usePose() → expected 'this model is not posed; usePose() re…' to match /useMachine\(\)/
    × H6, H7, Q1 to Q8 → AppRefusal: this model is not posed; usePlayer() plays a posed model's instructions
    Tests  15 failed | 11 passed (26)

`src/machine-change.test.ts` rewritten on the corpus's documents of the
one form (version 17): M1 a host signal notifies once in each frame it
moves its input, the arriving frame included, none after; a named signal
(`Calculator`'s `Set four`) likewise; M3 a refused signal and a refused
`run(1)` (`Conflict`) notify nobody; M4 sixty frames at rest notify
nobody; M5 a republish of another machine at the same address and a
republish keeping it, and a reload; M6 a throwing listener; M7 dispose;
M8 a machine with no `State` (`Soroban`); M9 the viewer's end of a signal
where it stands, reached through what the viewer hands an app's host (the
module `./app` mocked to catch it). M1 to M8 passed at once (what a frame
tells a page was built at 4.4); M9 red:

    npx --no-install vitest run src/machine-change.test.ts
    × M9 (three tests) → Error: the app host carries no end
    Tests  3 failed | 10 passed (13)

**Built**:

- the runtime (`clocked/machine.ts`) gains `end(inputs)`: each input's
  signal on its way ends where the input stands, `cancelled`, kept for the
  next run to list once if a run had listed it (as a replaced signal is);
  a motor whose rate reads such an input, and a play whose chain it
  starts, is captured there. Kept off the page's handle (`machine()`
  leaves it out with `signal` and `run`).
- the page (`viewer.ts`): each promise a signal answers keeps its group;
  `endSignal(answer)` ends, through the runtime's `end`, the inputs that
  call still carries -- an input another call has taken over since is left
  alone -- and answers them `cancelled` with their travel. It is handed to
  the app's host as `end` (`src/app.ts`, `app/host.tsx`: `AppHost.end`, a
  member of the contract between the viewer and the helper, which no app
  writes; the design's "viewer-internal operation with no page member").
- the helper (`app/index.tsx`): `useMachine()` answers `{bank}` from
  `state()`, frozen, on every machine, re-read on each notification;
  `usePlayer()` plays by `machine().signal(name)` and stops by the host's
  `end`, on every machine; `usePose()` and `usePlay()` throw an
  `AppRefusal` naming `useMachine()` and `usePlayer()`. Their texts are in
  `app/host.tsx` and not in `src/refusals.ts`: an app's bundle may read no
  viewer file outside `app/` (found below).

**Found: the helper cannot import the viewer's table of refusals.** Put
first in `src/refusals.ts`, the hooks' refusals made every app refused at
bundling: `app_project/app/index.tsx reads .../widget/src/refusals.ts,
which is outside the project ...; an app's files are the project's own`
(`app-build.mjs` admits the helper's own `app/` and React only). So the
two removed hook names are spelled in `app/host.tsx` too, beside the
viewer's one table: the renames' test (4.16) is to admit both.

**`tests/test_model_app.py`** (the framework's): its app
(`tests/app_project/app/index.tsx`) used `usePlay()` and
`useMachine().drawing`, and failed in the review's run (x1, x2: "the app's
hooks"). Ported to `usePlayer()` (`playing` disables the keys,
`player.play(name)`) and `useMachine().bank`. x2 then passed; x1 failed
waiting for the app because the export page mounted with
`animation: 'inline'`, refused at mount since 4.6: `widget.ts` now mounts
with no such option (one line, 4.12's file, as `develop.ts` was given one
line at 4.6; `?t=` and `?autoplay=` are left to 4.12). The bundle rebuilt
with `node build.mjs`. `tests/test_model_app.py`: **44 passed, 18
subtests** (x1: the export page shows the app, `Set four` then `Stroke`
keep the keys disabled more than a second, the window reads 4).

**Green**: `app/app.test.tsx` 26 passed, `src/machine-change.test.ts` 13
passed; both type checks clean; both files off the waiting list. The
widget's whole suite: **63 files, 1640 tests passed**. No manual entry was
needed (`documentation.test.ts` reads no hook).

### 4.8 Controls on every machine

**The fixtures, regenerated.** `tests/fixtures/direct-motion/{columns,
selector,crank,tilted,register}/manifest.json` written again by the
framework's own `tools/generate_control_fixtures.py` (run from
`packages/machinome` on the bench's venv, into the scratchpad, then the
five manifests copied over; the `models/` trees came out byte-equal and
were left): each now version 17, its machine block and its controls
naming a coordinate by its part's path (`crank.turn`), each joint posed by
the INPUT the control moves (`(360.0 * rotation)`, `(6.0 * setting)`).
The `touched` fixture (a version 5 probe build of a project, which no
generator here writes) is left for the browser tests that read it (4.19);
the widget's test that read it now reads the `columns` export.

**Red.** `src/selectedControls.test.ts`, its producer exports read as the
loader reads them (`controlCoordinates`, no `program`) and its hand-written
document put in the one form (the joint posed by `(360 * rotation)` and
`lift`, each entry its `unit` and `domain`):

    npx --no-install vitest run src/selectedControls.test.ts
    × reads columns → ... the control "tens dial" whose joint tens is not posed by "tens.turn" as the leading run of its own operations ...; it is posed by "((36.0 * tens_entry) + ...)"
    × reads selector / crank / tilted / register → ... whose operation span [0,1] is not the complete placement of "selector.travel"
    × reads independent slide and turn controls on one body, and three more
    Tests  9 failed | 16 passed (25)

This is the placement check the loader's builder left a note on: it
compared a joint's operations with the coordinate's name, which a
coordinate named by its path never appears in.

`src/document-controls.test.ts` (off the waiting list) rewritten on the
five exports: each read through `assertRenderable` in its key order; the
`crank` export as its twin with no `State` publishes it (`states: {}` and
no relation, which `tests/machine_project/controls.py` says is the only
difference; the generator writes only the twins with a `State`) reads its
slide, turn and button; the refusals (an unknown part, an undeclared
instruction naming the declared one, a ratio of zero, a span its input
does not pose at the published ratio, the table read before the tree).
Passed once the reader was changed (below).

New `src/part-signals.test.ts`, on the real mount (the bench of
`machine-change.test.ts`), over the `columns` and `selector` exports as
their twins with no `State`: a press on the units dial sends `Add one` as
its named signal (time stopped: nothing moves, then `run(1)` lists
`units_entry` completed at 1); a drag round the units dial sends quanta of
`units_entry` (the pointer goes round with time stopped and the bank does
not move; let run, it stands at a whole nonzero number and `tens_entry`
has not moved); a drag along the selector's rail does the same for
`setting`. Written once the part's press and turn were wired, so its red
was shown by putting back the `() => null` the page's part surface had
(`trigger`, `move`), then restored:

    npx --no-install vitest run src/part-signals.test.ts
    × on a machine with no State, the press is the instruction's signal → expected [] to deeply equal [ { input: 'units_entry', …(2) } ]
    × a turn sends quanta ... → expected 0 to be greater than 0
    × a slide sends quanta ... → expected 0 to be greater than 0

**Built**:

- `partControls.ts`, `readControls`' placement check for the one form: a
  span's block is the complete placement of its freedom posed by an
  INPUT, affine with no offset -- a turn's or a slide's own input at its
  published `per_unit` (a translation's components along the axis times
  the ratio), a button, which states no ratio, by any one input of the
  document's; a joint with no span ends its leading run in a rotation.
  The unit and the domain are the control's own entry's
  (`controlCoordinates`, built with the loader).
- `viewer.ts`: one door for every signal (`sendSignal`), which the
  handle's `signal`, the parts and the panel take; a gesture's signal
  (`gestureSignal`) is reported where it was made -- `active` at once,
  then what its entries say (blocked if any input was, cancelled if any
  was ended otherwise, completed; every entry kept), or the machine's
  refusal -- at the panel's control and, for a part, beside the pointer.
  The part surface's press sends the instruction's named signal, its turn
  and slide a signal `by` one quantum of the input over the pace the
  model's instruction states for that input (`gestureSeconds`), the
  quantum the panel's nudge amount for that input.

**Tests rewritten to the new rule** (`src/partControls.test.ts`): the
document helper is version 17, its joints posed by `(-36.0 *
units_entry)`, each entry its unit and domain, read through
`controlCoordinates`; "refuses a joint whose leading operations are not
the placement" is a span posed by another input, a span posed at another
ratio, and a joint with no rotation; deleted "refuses a coordinate the
program does not publish" and "refuses a controls table on a document that
carries no program" (a coordinate is any name the control states and no
program exists); "reads the committed `touched` fixture" reads the
`columns` export instead (four entries, every field carried).

**Green**: `selectedControls.test.ts` 25, `partControls.test.ts` 52,
`document-controls.test.ts` 12, `part-signals.test.ts` 3; the widget's
whole suite **65 files, 1653 tests passed**; both type checks clean.

**Not tested here, for the browser**: the outcome's label beside the
pointer and the camera held while a gesture is engaged are the part
surface's, unchanged (`partSurface.test.ts`); the Python browser test of
the direct-motion exports (`tests/test_direct_motion.py`) reads the
regenerated manifests and is 4.19's.

### 4.9 The panel of one machine

**Red.** `src/clockedControls.test.ts` rewritten as the panel's data: no
clock shown (neither a handle nor an elapsed readout, its `follow` neither);
the speed ladder offered on every machine and no transport (the layer's
keys `breadcrumb, children, inputs, instructions, present, readouts,
refusal, speed`); a refused run carried across the panel; a nudge as one
signal `by` the amount over the pace the model states (`Turn crank`, `by`
360 over 2 s: 90 over 0.5 s) or 0.2 s; a typed value as one signal `to`
it at the input's pace; a jog toward the end of the range at the nudge's
speed (at 20 of 0..100, nudge 1 over 0.2 s: `to` 100 over 16 s), nothing
at or past the end, and on an input with no range a stretch of
`JOG_SECONDS` of that speed; the outcome's words for `active`,
`cancelled`, `blocked` and a signal of several inputs; K3 lists no clock.

    npx --no-install vitest run src/clockedControls.test.ts
    × shows no clock / offers the speed ladder on every machine, and no transport / carries a refused run across the panel
    × sends a nudge ... / sends a typed value ... / jogs toward the end of the range ...   (panel.nudgeSignal is not a function)
    × says what became of a signal ... / does not follow the clock / K3 x3
    Tests  11 failed | 15 passed (26)

New `src/panel.test.ts` (21 tests) on the real mount over the corpus's
`Calculator`, `Counter`, `Bench`, `Soroban` (no `State`) and `Conflict`:
there is nothing to play (each input's row has its nudges, amount, two
jogs and its value; the instruction buttons; the speed; snapshot, restore
and reset; no play, pause, step, transport, clock, elapsed readout, bar or
posed panel; on `Calculator` and on `Soroban`); nothing on the panel stops
time (every button of it pressed, time still runs); a nudge of 90 on
`Calculator`'s crank lists `active` 45 after 0.25 s and `completed` 90
after 0.5 s, reported `moved 90 deg`; `Counter`'s crank nudged down lists
-0.5 after 0.1 s and -1 after 0.2 s; editing the amount moves nothing; a
held jog on `Soroban`'s bead (0..4) lists `active` 2 after 0.4 s and its
release ends the signal there, `cancelled after 2`, the next run listing
it once; a jog on `Counter`'s unranged crank keeps going over 200 frames
(past one stretch) and stops where it stands on release; a jog ends on a
lost capture, a cancelled pointer, the window's blur and a hidden page; a
pressed `Stroke` indicates (`aria-busy`) until its signal completes at 360;
an instruction a reset ends is reported cancelled; a value committed in
`operand`'s editor (Enter) is one signal to 4, Escape sends nothing; a
drag of a slider's thumb sends nothing and moves nothing, the thumb back
where the input stands; a slider and a readout follow a signal frame by
frame; a state (`units`) is a readout with no handle; snapshot, restore
and reset operate the bank; the speed ladder sets the speed; a run
`Conflict` refuses is reported across the panel and its time stops.
Against today's panel (the panel's data module as it was):

    npx --no-install vitest run src/panel.test.ts
    × (19 tests) e.g. → expected  to have a length of 2 but got +0 (no jogs); Error: nothing matches .clocked-snapshot; expected [] to deeply equal [ { input: 'crank', …(2) } ] (a nudge sent nothing); expected null to be 'true' (no busy button); Error: nothing matches .clocked-refusal
    Tests  19 failed | 2 passed (21)

**Built.**

- `clockedControls.ts`: the layer has no `transport` and no clock readout;
  `speed: {speed, ladder}` and `refusal` instead; `nudgeSignal`,
  `valueSignal`, `jogSignal` and `JOG_SECONDS` (1 s of the machine's time);
  `GESTURE_SECONDS` and `gestureSeconds` read in machine seconds;
  `formatClockedOutcome` speaks `running…`, `cancelled after`, `blocked
  after` and every entry of a signal of several inputs.
- `viewer.ts`, the panel (`rebuildClockedChrome`, `buildClockedChrome`,
  `buildClockedRow`): each input a handle -- where it declares a range, a
  slider that SHOWS where it stands; a passive readout of its design value
  which, activated, is a text editor whose Enter or blur commits one signal
  `to` the value at the input's pace (Escape sends nothing; a field being
  edited is not rewritten); a nudge pair `by` the amount at the pace the
  model states; the editable amount; a jog pair, held (pointer capture,
  and five ways of letting go: pointerup, pointercancel, lost capture, the
  window's blur, the page hidden). States are readouts. Instruction buttons
  send the named signal and stay `aria-busy` until it ends. The speed
  ladder (a select), Snapshot, Restore (enabled once a snapshot is kept)
  and Reset; a refused run is shown across the panel (`stopped: ...`).
  The panel follows the bank field by field from the pose hook, never
  rebuilt per frame. A jog on an input with no range is kept going by the
  frame (`keepJogging`): before a frame whose run would carry its signal to
  its end, the next stretch, long enough for the frame, is sent from where
  the input stands, replacing it; release ends it through `endSignal`
  (4.7's). Only the last signal a control sent speaks at it, so a jog's
  stretch replaced by the next is not reported `cancelled`.
- **The slider's drag**, not ruled: `slid(id, slider)` in
  `rebuildClockedChrome` is its one place -- the thumb is written back to
  where the input stands, nothing sent (tasks 4.10 and 4.11 replace it).
- **Deleted** from `viewer.ts`: the drawn transitions (`drawFrame`,
  `landDrawing`, `startDrawing`, `drawingFrame`, `judging`, `drawnBank`),
  the old request path (`noRequest`, `clockedRequest`, `clockedPlay`,
  `publishJudged`), the slider press (`SliderPress`, `beginPress`,
  `askPosition`, `endPress`, `dropPress`, `releasePress`, `pressFrame`),
  the posed driver chrome (`buildDriverChrome`, `buildDriverRow`,
  `buildInstructionButton`, `rebuildDriverChrome`, `driveTo`), the
  timeline (`setTime`, `buildControls`, `playing`, `animation`,
  `cycleSeconds`, the animation bar) and the clock transport's DOM
  (`buildClockTransport`). `src/clocked/drawing.ts` and
  `src/clocked/drawing.test.ts` deleted with `rm` (off the waiting list).
  `options.ts`: the resolved `animation`, `time`, `autoplay` and `run`
  (`dt`, `record`, `autostart`, `nudge`, `jog`) and `controlPlan`,
  `showsDriverChrome` deleted, the options still refused at mount by
  `refusals.ts`. `drivers.ts`: the store keeps the declared tables and
  `toNative`; its values, ramps, triggers and listeners deleted.
  `playback.ts`: the speed ladder and `assertSpeed`; the timeline and the
  elapsed readout deleted. `runControls.ts`: a part's quantum
  (`NudgePlan`) and its report (`OutcomeReport`, `formatOutcome`); the run
  panel's data deleted.

**Decided where the ruling and the delta say nothing** (today's panel
taken, or the smallest choice, each for the pilot to see):

- a typed value's duration: the travel at the input's pace, as today's
  panel drew a typed value over `gestureSeconds`;
- the labels and glyphs: the nudge `-`/`+` and the jog `◂`/`▸` of today's
  panels; `Snapshot`, `Restore`, `Reset` (`Reset` today's; the first two
  new, the delta asking for them); the refusal line `stopped: <message>`;
- the panel's Restore and Reset let a machine whose time a refused run
  stopped run again (and clear the report); a time the page stopped stays
  stopped. Nothing else on the panel touches time;
- `JOG_SECONDS`, the length of one stretch of a jog on an input with no
  range, is 1 s of the machine's time, lengthened to cover a long frame.

**Tests rewritten to the new rule**: `src/clockedControls.test.ts` (as
above: "makes a CLOCK a readout too" now "shows no clock"; the transport's
four tests now the speed and the refusal; "takes a step AMOUNT" deleted,
there is no step; "follows a CLOCK as a readout" now "does not follow the
clock"); `src/drivers.test.ts` (the store's values, notifications and ramps
deleted, their subject the posed driver state the handle refuses; the
tables and `toNative` kept); `src/playback.test.ts` (the timeline's
`timelineStep`, `cycleSecondsFor`, `advance`, `formatMachineTime` and the
elapsed readout's `formatElapsed` deleted; `ladderFor`, `assertSpeed`
kept); `src/runControls.test.ts` (the run panel's `runControlLayer`,
`transportPlan` and K2 deleted; `formatOutcome` kept); `src/options.test.ts`
(`controlPlan` and `showsDriverChrome` deleted, the timeline bar and the
posed panel gone); `src/tree.test.ts` (two assertions on `controlPlan`'s
bar removed, the trees' `animated` kept); `src/app.test.ts` (off the
list: its document the one form, a fan turned by the wheel and not by
`$t`; A1, A7, A9 expect no animation bar); `src/layers.test.ts` (off the
list: its documents the one form, no `autoplay` at mount; V16 the one
panel's call site; V17, the running panel's, deleted with that panel).

**Green**: `clockedControls.test.ts` 26, `panel.test.ts` 21,
`app.test.ts` 29, `layers.test.ts` 53. The widget's whole suite **68
files, 1691 tests passed**; both type checks clean; the corpus test (56)
and `counters.test.ts` (28) green with their numbers unchanged.

### 4.15 The inspector's machine chrome

The inspector hides, by its own stylesheet, the panel's descent buttons
and their separators and its Reset (`inspector.ts`). Every machine now has
the one panel, whose classes are the `clocked-` ones until the renames
(4.16); the rule also named the descent of the posed panel and of the
running panel, which no machine has any more.

**Red**, `src/inspector.test.ts`, "suppresses chrome controls the
inspector navigator and host API make redundant": the stylesheet hides
`.machinome-inspector :is(.clocked-descend, .clocked-descend-separator)`
and `.machinome-inspector .clocked-reset`, and no rule names
`.driver-descend` or `.run-descend`:

    npx --no-install vitest run src/inspector.test.ts
    × suppresses chrome controls ... → expected '\n.machinome-inspector {\n  --machino…' to contain '.machinome-inspector :is(.clocked-des…'
    Tests  1 failed | 21 passed (22)

**Built**: the rule reads the one panel's classes alone. **Green**: 22
passed. A plain viewer keeps both on every machine: `panel.test.ts` finds
`.clocked-reset` on `Calculator` and on `Soroban` (no `State`), and
`layers.test.ts` V16 finds the `chassis ▸` descent of a whole document's
panel. The handle's `reset()` is unchanged (`machine-handle.test.ts`). The
test reads the stylesheet's text, as it did: jsdom computes no `:is()`.

### The `materials` fixtures at version 17 (`src/look.test.ts`, no task)

**The script.** `packages/machinome/tests/materials_project/export_fixtures.py`
asserted version 16 and wrote the folder `clocked` and the receipt fields
`program` and `clocked`, which `tests/test_machine_names.py` exempted for
it in `PINNED`. It now asserts 17 and writes the folders `posed` (`Cabin`)
and `counting` (`CountingCabin`), and the receipt field `machine` (every
document of the one form carries one). The exemption is removed from
`PINNED`, and the comment above it no longer names the fixtures. **Red**:
with the exemption gone and the script as it was,

    pytest tests/test_machine_names.py
    AssertionError: ... "tests/materials_project/export_fixtures.py:59: ('clocked', CountingCabin)):", "tests/materials_project/export_fixtures.py:68: 'clocked': 'clocked' in "

and with the script renamed: 5 passed, 6 subtests.

**Regenerated** with that script (`python -m
tests.materials_project.export_fixtures` from `packages/machinome` on the
bench's venv): `tests/fixtures/materials/posed/` and the new
`tests/fixtures/materials/counting/`, and `receipt.json`, both documents
version 17 with their `machine`. **Deleted** with `rm`: the folders
`clocked` (the same cabin at version 16, now `counting`) and `running`
(the cabin as a mechanistic program, a capability gone, which the script
no longer wrote). The fixtures' `README.md` states the two exports and
version 17 in place.

**`src/look.test.ts`** (off the waiting list) reads `posed` and
`counting`; rewritten to the new rule: "reads the standard-produced %s
document as its own kind" (posed, running, clocked: `machine`, `program`)
is now "reads the standard-produced %s document with its machine" (posed,
counting); "refuses a look object in a document declaring version 15" and
"refuses a choice with a look-object side below version 16" are now one
test, "refuses a document of a version before 17 by its version, before
its looks are read" (14, 15, 16), the loader refusing every older version;
the hand-written flexible document of "a flexible part switches between
see-through and opaque" is the one form. **Green**: 41 passed.

The framework's tests reading those fixtures or that script:
`tests/test_machine_names.py tests/test_material_document.py` **41
passed, 20 subtests**. The viewer's browser test of the materials
(`tests/test_material_drawing.py`) reads the folders `running` and
`clocked` and `capture.py`'s `carries_clocked`/`carries_program`: it is
left for the capture (4.13) and the group's end (4.19).

## The waiting list, as the page's second part leaves it

| file | task | why |
|---|---|---|
| `src/follow-the-slider.test.ts` | 4.11 | the drag of ADR-081, rewritten to the pilot's answer of 4.10 |
| `src/draw-on-change.test.ts` | 4.9, left | it imports the deleted `run/runtime` and mounts twelve documents of versions 2 to 14, four of them committed fixtures no generator here writes at 17 (`touched`, `spinner`, `marked`, `calculator`); its moving cases (M1 to M7, W1, G1) are ramps, the timeline, the clock transport, the run and drawn presses, to be written again as signals and motors. What it pinned of the one machine is held elsewhere: the frame at rest and a frame a motor moves (`machine-handle.test.ts`), a page told per frame (`machine-change.test.ts`), the panel (`panel.test.ts`) |
| `src/develop.test.ts` | 4.14 | expects the development page to mount with `animation` and `autoplay` |

**The end of this part**: the widget's whole suite, the list in force,
**69 files, 1732 tests passed**; both type checks clean; the corpus `cmp`
equal to the framework's, all 44 machines replayed
(`clocked-corpus.test.ts` 56); `counters.test.ts` 28, `TODAY`, `RECORDS`,
1.11's and 2.4's numbers unchanged. The bundle rebuilt with `node
build.mjs`; the framework's `tests/test_model_app.py` x1 and x2 pass on it.

### Left for the next builders

- **The export page** (`widget.ts`, 4.12) now mounts with no option of
  its own; `?t=` still sets the refused `time` and `?autoplay=0` the
  refused `autoplay`, each refused at mount until 4.12.
- **The capture** (4.13): `capture.py` stages `animation`, `time`,
  `autoplay`; the viewer's `tests/test_material_drawing.py` reads the
  deleted `materials/running` and `materials/clocked` and
  `carries_clocked`/`carries_program`.
- **The development page** (4.14): `develop.test.ts` is on the list.
- **The browser tests of the package** (4.19) that drive the panel by
  class: the one panel keeps the `clocked-` classes, but `.clocked-value`
  is now the passive readout (a `span`, role `button`) and
  `.clocked-value-editor` the text editor it opens; there is no
  `.clocked-play`, `.clocked-step`, `.clocked-step-amount`,
  `.clocked-elapsed`, `.clocked-transport`, `.clocked-clock`,
  `.driver-controls`, `.run-controls` or `.animation-controls`;
  `.clocked-jog`, `.clocked-snapshot`, `.clocked-restore`,
  `.clocked-session`, `.clocked-speed` and `.clocked-refusal` are new.
  The direct-motion manifests are version 17 now (`test_direct_motion.py`).
- **The renames** (4.16): the panel's classes and `clockedControls.ts`;
  the helper's two removed hook names are spelled in `app/host.tsx`
  (`APP_REFUSALS`) besides `src/refusals.ts`, an app's bundle reading no
  viewer file outside `app/`; `AppHost.end` is the contract's.
- **The slider's drag** (4.10, 4.11): its one place is `slid` in
  `rebuildClockedChrome`.
- Comments in `viewer.ts` outside what this part rewrote still speak of
  requests in places; the API version is unchanged (4.17).

## Review of the page, second part (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched). Outside `packages/machinome-viewer/` it changed
three files of the framework's tests, each as its assignment or a task of
its own named: the app of `tests/app_project` (ported to `usePlayer`, task
4.7), the materials fixtures' script and the names test's exemption for
it.

Run again: the widget's whole suite with the waiting list in force, **69
files, 1732 tests passed**; both type checks clean; the corpus the
framework's byte for byte, all 44 machines replaying; the framework's
`test_machine_names`, `test_material_document`, `test_when` and
`test_state_color`, 100 passed.

Accepted as built. The waiting list holds three files:
`src/follow-the-slider.test.ts` (4.11, the pilot's answer),
`src/develop.test.ts` (4.14) and `src/draw-on-change.test.ts`, which the
builder left with its reason (twelve documents of versions 2 to 14, four
of them fixtures with no generator here, its moving cases all of the old
ways): it goes to the builder of the third part.

Text to bring in line when the group ends, the delta having been written
before the code: a control's placement check (a span posed by the
control's input at its `per_unit`, where the delta says "over that
coordinate"); the frame at rest (no tree update, where the scenario says
no pose is counted); what a blocked signal's outcome shows (the page's
promise carries no stop).

For the pilot, with the slider on a real page (task 4.10): what the panel
shows, input by input, is in the builder's section above, with the four
things it decided that he has not ruled: a typed value takes the input's
pace, as today's panel did; the glyphs and the words "Snapshot",
"Restore" and "stopped: ..."; Restore and Reset start again the time a
refused run stopped; a jog on an input with no range goes on in stretches
of one second.

## The page, third part: the export page, the capture, the development page, the names

Bench at `61410bdf`, the tree clean. The widget's suite at the start, the
waiting list in force: **69 files, 1732 tests passed**.

### 4.12 The export page's `?t=` and `?autoplay=`

**Red**, new in `src/options.test.ts` ("exportPageInstant": no `?t=`
stands at zero; `?t=2.5`, `?t=0`, `?t=600` read as elapsed seconds;
`?t=-1`, `abc`, `Infinity`, `NaN` refused naming `?t=` and the value;
`?autoplay=0`, `1` and empty refused saying that a machine runs from the
moment it is loaded and naming `?t=`) and in `src/widget.test.ts` (now in
jsdom: `widget.ts` imported over a page with a `data-machinome-widget`
container, on the bench of `machine-handle.test.ts`, over the corpus's
`Regulator`, a motor on from rest whose release is counted once a second:
`?t=2.5`, plain and in the inspector layout, draws nothing before the first
frame, and the first picture is posed from the bank a stopped machine
reaches by `run(2.5)` from rest -- `time` 2.5, the same `count`, `gravity`
untouched -- after which time runs on; no `?t=` draws its first picture at
zero; `?autoplay=0` and `?t=-1` are refused on the page, naming them, with
nothing fetched):

    npx --no-install vitest run src/options.test.ts
    × exportPageInstant > ... → TypeError: (0 , exportPageInstant) is not a function   (9 tests)
    Tests  9 failed | 38 passed (47)
    npx --no-install vitest run src/widget.test.ts
    × ?t=2.5 runs the machine from rest to 2.5 s before the first drawing (layout undefined / inspector)
        → AssertionError: expected null not to be null   (the mount option `time` is no longer read: ...)
    × refuses ?autoplay= ... → expected 'machinome-viewer: the mount option `a…' to contain '?autoplay='
    × refuses a negative ?t= ... → expected 'machinome-viewer: the mount option `t…' to contain '?t=-1'
    Tests  4 failed | 10 passed (14)

(The case with no `?t=` passed already.)

**Built**: `options.ts`, `exportPageInstant(search)`: `?autoplay=` refused
(its text in `refusals.ts`, `refuseAutoplayQuery`, the one module that
spells the removed words), `?t=` read as seconds, refused naming the value
unless finite and at or after zero, zero where the page states none.
`viewer.ts`: `mount` is `mountAt(..., 0)`; `mountAt` (exported from the
module for `widget.ts`, not re-exported by `widget.ts`, so no page writes
it) runs the loaded machine from rest by one `run(instant)` inside the
initial load -- a refused run refuses the mount and releases what it took
-- posed where the tree reads what moved, as a frame's run is, and drawn by
the first frame, which draws because nothing has been. `widget.ts`: the
page reads its instant once and mounts every container through `mountAt`,
the inspector layout by its seam `mountInspectorWith`; a refusal is written
into each container with nothing fetched. No mount option, member or query
word is added.

**Green**: `widget.test.ts` 14, `options.test.ts` 47; both type checks
clean.

### 4.13 The capture's `--time`

**The fixtures it photographs, regenerated at 17** by the framework's own
export, run from `packages/machinome` on the bench's venv into the
scratchpad (`GIT_CEILING_DIRECTORIES` above the package, so no `source`
record), then copied over the old files, which were removed with `rm`:

- `tests/fixtures/spinner/` from `machinome export
  tests/spinner_project/spinner.py --no-widget`: the spinner whose motor
  `on` (default 1) turns three blades a full turn a second. Its
  `manifest.json` is byte for byte the framework's committed
  `docs/_exports/spinner/manifest.json` (its task 4.5); the blade's mesh is
  `blade-SpinningBlade-12706701e906.stl` in place of
  `blade-Blade-b300137c3d8c.stl`.
- `tests/fixtures/marked/` from `machinome export
  tests/markings_project/assembly.py:Bench --no-widget` (was version 2):
  the dial's two meshes byte-equal, the plate's three regenerated.
- `tests/fixtures/calculator/` from `machinome export
  tests/machine_project/calculator.py:Calculator --no-widget` (was
  version 8, from `tests/clocked_project`, renamed since): `Set four` and
  `Stroke` kept, the meshes now under `models/machine_project/`.

**Red**, `tests/test_capture.py` rewritten to the one form (below), and
the framework's command test `tests/test_manager_viewer.py`
(`machinome viewer capture` is the framework's command; its `--time` check
was left by the framework's task 4.4 to this task):

    pytest tests/test_capture.py -q
    E   TypeError: Capture.render() got an unexpected keyword argument 'time'          (17)
    E   AssertionError: {'animation': 'external', 'time': 0.0, 'dri[40 chars]one'} != {'renderMode': 'on-demand', ...}
    E   CaptureError: Browser viewer failed to mount: Error: the mount option `animation` is no longer read: ...
    E   TypeError: Capture.write_mount_page() takes 2 positional arguments but 3 were given
    28 failed, 14 passed
    pytest tests/test_manager_viewer.py -k time      (framework)
    E   - (2, '', 'Error: --time must be between 0.0 and 1.0, got 2.5\n')
    SUBFAILED(time='-1'), (time='nan'), (time='inf') ... test_a_negative_or_non_finite_time_is_refused_before_the_viewer
    4 failed, 1 passed

**Built**:

- `capture.py`: `mount_options(view, up, fov)` mounts every still on
  demand (`renderMode: 'on-demand'`, no chrome, no part controls) and
  carries no `animation`, `time` or `autoplay`; `Capture.render(output,
  imgsize, options, time=0.0)` refuses, before anything is copied or any
  browser starts, an instant that is not a finite number of seconds at or
  after zero (naming `--time` and the value) and a staged document whose
  version is not one the bundle reads (naming the version, saying 17 and
  to export the model again; a document that is not an object or names no
  version stays the loader's to refuse); the mount page lets the instant
  pass with `viewer.machine().run(seconds)` right after the mount answers
  (nothing at rest), then draws the public view once (`setView(view())`)
  and records the bank in `data-state`. `carries_clocked`,
  `carries_program`, `animates_time` and the continuous path deleted.
  `__init__.capture` hands `request.time` to `render` as the instant.
- `stage.py`: the staged document is assembled from `compiled_machine`
  alone, its drivers the machine's; `compiled_program` is no longer asked
  (the framework's serializer still defines it, answering `(None, None)`
  for this caller only: the framework may delete it).
- The framework's command (`packages/machinome/machinome/manager/viewer.py`):
  `--time` is elapsed seconds, a negative or non-finite one refused before
  the viewer is asked, in the words `machinome snapshot --time` uses; its
  help says so.

**Tests rewritten to the new rule** (`tests/test_capture.py`):
`MountOptionsTest` (no timeline option, on demand); `StillCaptureSelectionTest`
("eligible stills use all on-demand companion options" is now "every staged
document is captured on demand", instructions and a malformed document
included; "running and instruction documents keep the continuous path"
deleted, its subject gone; the page's order: the run to the instant, then
the redraw, then ready; nothing run at rest); new `InstantTest` in place
of `RunningStagedDocumentTest` (a negative or non-finite `--time` refused
before any browser; 2.5 taken; versions 16, 8, 5 and 2 refused naming the
version, 17 and the export; the staging with no document still named
first) -- its program and `$t` cases deleted, their subject gone;
`RunningCapturePageTest` deleted (a program's rest state, gone); new
`MotorInstantCaptureTest` (the spinner photographed with no `--time` at
`{on: 1, time: 0}` and with `--time 2.5` at `{on: 1, time: 2.5}`, the two
pictures different); `StillCapturePageTest`'s probe reads `machine()`
alone, counts every signal, restore and reset (none) and every run (the
instant's alone), and holds every still on demand with one redraw and no
frame; its cases are the spinner at rest and at 2.5 s with a camera, the
calculator's instructions on demand at 0.25 s sending nothing, and a
document with its `machine` deleted refused by the loader.

The framework's tests updated: `tests/test_manager_viewer.py`
("a time outside the cycle is refused" is now "a time is elapsed seconds
from rest" and "a negative or non-finite time is refused before the
viewer"), `tests/test_web_viewer_capture.py` (the staged document is
version 17, where it read 2 or 3; the instant reaches `render` as `time`,
not as a mount option).

**Green**: `tests/test_capture.py` **29 passed, 13 subtests**; the
framework's `tests/test_manager_viewer.py`, `tests/test_web_viewer_capture.py`,
`tests/test_snapshot.py` **161 passed, 1 skipped, 35 subtests** (then the
two updated: `test_web_viewer_capture.py` 22 passed, 1 skipped).

### 4.14 The development page

**Red.** `src/develop.test.ts` off the waiting list: its stub cases now
hold `mountInspector` to `{sidebar: 'open'}` (or the sidebar given) with
no `animation` and no `autoplay` -- they passed at once, the page having
been given its one line at 4.6 -- and three new cases mount the REAL
development page (`mountDevelopment`, the real inspector and viewer on the
counting renderer of `machine-handle.test.ts`) on the corpus's
`Calculator` served as `/build/viewer.json`: no animation bar, play, step,
transport or elapsed readout, and the clock running frame by frame; a
signal `crank` by 360 over 2 s part way when the same machine is
republished with its tree's colour changed: the bank and the clock exactly
as before, the promise unanswered, the signal arriving at 360 `completed`
afterwards, and the page saying the same machine was kept; a republish of
`Counter` (another identity): its bank at rest, the clock at zero, its
identity, the replaced machine's signal answered `cancelled`, and the page
saying the machine was reset.

    npx --no-install vitest run src/develop.test.ts
    × ... keeps the bank, the clock and a signal on its way when the identity is the same → TypeError: .toMatch() expects to receive a string, but got object
    × ... loads a machine of another identity at rest and says it was reset → TypeError: .toMatch() expects to receive a string, but got object
    Tests  2 failed | 8 passed (10)

Every assertion before the notice passed: the viewer keeps or replaces the
machine by its identity since 4.1 (`manifestChanged`, `keepMachine`); what
the page did not do was say which. (The test's fake socket was given the
`close()` the page's dispose calls.)

**Built** (`src/develop.ts`): before each republish the page reads the
machine's `identity()`, and after `manifestChanged()` reads it again and
says, in a notice of its own at the page's corner (`p` with role
`status`, class `machinome-develop-notice`, removed on dispose), either
that the same machine was republished and stands where it was, its
signals still on their way, or that the rebuild published a different
mechanism and the machine was reset to its rest state (the words of the
run's notice this change deleted with `run/republish.ts`). Nothing is
added to the viewer: the keep and the reset by identity are the viewer's
own, from 4.1.

**`tests/test_server.py`**: new `DevelopmentPageMachineTest` (the served
development page over the spinner of version 17, its handle kept by the
test from `mountDevelopment`): no animation bar, play, transport or
elapsed readout; the clock past 0.5 s; the machine stopped, its tree's
colour republished: the same state, the notice saying the same machine;
the machine's identity republished different: the clock back below where
it stood, `on` at its default, the notice saying reset. Written after the
code; its red shown by building the bundle with the page's notice not
shown (then restored and rebuilt):

    pytest tests/test_server.py -k machine_is_kept
    E   playwright._impl._errors.TimeoutError: Page.wait_for_selector: Timeout 30000ms exceeded.
    E     - waiting for locator(".machinome-develop-notice") to be visible

`src/reloader.test.ts` needed no change: the reloader decides when to
call `manifestChanged()`, which the one machine does not touch.

**Green**: `develop.test.ts` 10 and `reloader.test.ts` 9 (19 passed);
`tests/test_server.py` 16 passed with the bundle rebuilt (its spinner, now
version 17, renders red and blue; a republish still updates the page in
place). Type check clean.

### `src/draw-on-change.test.ts`, rewritten for the one form (no task number)

Off the waiting list. Before: it imported the deleted `run/runtime` and
failed at import (`RunRuntime`), so no case ran. Its bench (the real
`mount()`, the counting renderer, the detector D, the frame driver) is
kept as it was; its documents and moving cases are new.

**Documents**, every one of version 17: from the corpus `Counter`,
`Calculator`, `Regulator`, `Soroban` (no models: still pages and the
first frame only); the regenerated fixtures `calculator` (4.13; the
corpus's `Calculator` with meshes, used wherever the picture is read),
`direct-motion/columns` (4.8; controls), `spinner` and `marked` (4.13),
`state-color/posed` (the framework's script, before this part); and
`VALVETRAIN`, the framework's `tests/flexible_project/spring.py:Valvetrain`
exported on the bench (`machinome export ... --no-widget`) and embedded
verbatim, in place of the hand-written flexible document, no fixture
holding a flexible part at 17. The hover cases read the `columns` export
with a colour put on its root in the test (`COLOURED_COLUMNS`): a part
drawn in no colour is drawn by its normals, which a hover's lift does not
change, so on the export as published a hover draws nothing, rightly. The
hand-written documents of versions 2, 3, 8 and 14 (`V2`, `POSED`,
`INSTRUCTED`, `FLEXIBLE`, `MARKED`, `CLOCKED`) and the fixtures `touched`,
`regulator` (version 8) and the old spinner are no longer read.

**Cases, each with what it proved and where it went:**

- D0, I2, S0 to S8, S10, the S9 calls `setView`, `setVisible`, `setRoot`,
  `highlight` and its put-back, `artifactChanged`, `manifestChanged`:
  kept, on documents of the one form.
- I1 "a still page draws and updates nothing": now over the documents at
  rest, thirty frames drawing and updating nothing WHILE their time runs
  (the clock asserted to have moved): the frame at rest.
- S9 `setDriver`, `setTime` (draw inside the call): gone, both refused
  (`refusals.test.ts`); in their place `machine().run(seconds)` on a
  stopped machine with a signal on its way, `restore` and `reset` after it
  (each draws inside the call, then nothing). `machine().move` likewise
  became the run.
- S11 "a republish applied while its new program starts is drawn by the
  next frame": deleted, its subject (a worker program's asynchronous
  start) gone with the run.
- W1 (recorded constants of the clock transport, a drawn press, a ramp):
  now a signal sent after sixty frames at rest moves in the next frame by
  that frame's seconds only (the clock and the crank computed from
  `clockAdvance`), and `Set four` sent after sixty frames at rest ends in
  the first frame whose clock reaches its half second, `completed` with
  3, the operand at 4.
- M1 to M7 (recorded per-frame constants of ramps, the timeline, the clock
  transport, a drawn press, a run, a held press): the constants are gone
  with their subjects; the rule is asserted frame by frame instead. M1 a
  signal on an input a part reads: one draw and one pose a frame until it
  ends, then nothing; M2 and M3 the spinner's and the regulator's motors:
  one draw a frame, then nothing once the page stops time; M4 `Stroke`'s
  named signal: one draw a frame until it ends; M5 (a run) gone, the
  motors are M2 and M3; M6 a press on a button part: its instruction's
  signal drawn every frame until the input has moved by one; M7 a signal
  to where the input stands: NO draw and no pose on any frame, the one it
  ends in included, answered `completed` with 0 -- the reverse of the old
  M7, whose ramp drew every frame though it moved nothing.
- O1 on demand: a colour choice and the calculator, one draw per call that
  changes the picture (`setView`, a run that moves something, `setVisible`,
  `highlight`, put-back, `restore`, `reset`), none for a signal sent (it
  moves nothing until a run), a resize, a restored context or a page shown
  again, and no animation loop; asserted as a list in the test rather than
  as a constant recorded on the old base, which held `setTime`,
  `setDriver` and `move`.
- G1: 200 seeded sequences of 30 steps, on `state-color`, `regulator`,
  `calculator` and the coloured `columns`: the common steps (less
  `setTime`) and, per document, signals, restore, reset, `stop()`, `run()`,
  `run(seconds)` on a stopped machine, named signals and hovers; D after
  every frame, and twenty frames after the page stops time drawing and
  updating nothing.

**Green**: 51 passed; G1 0 of 200 sequences failed. Type check clean.

### 4.16 The names

Done after the behaviour tasks above were green: the widget's whole suite,
the waiting list in force, **71 files, 1807 tests passed** before the
first rename (its test names kept for the comparison below).

**Red.** New `src/names.test.ts` reads the text of every file but a JSON
document, and the path of every file and directory, under the widget's
`src` and `app`, the package's `machinome/viewer/web` and `tests`, for the
identifiers of the framework's design section 21 (`clocked`, `Clocked`,
`CLOCKED`, `untimed`, `UNTIMED`, `mechanistic`, `event_driven`,
`event-driven`, `running_root`, `RunBinder`, `Time.running`,
`Time.elapsed`, `Time(loop`), the table of refusals (`src/refusals.ts`, its
test, the app helper's `app/host.tsx`) and itself excepted, and the files
on the waiting list (`src/follow-the-slider.test.ts`) with its Python
twin `tests/test_follow_the_slider.py` (task 4.11) read when they come
off. It was written after a first scripted pass of the identifiers below
(a slip of order, said here); before that pass the same words stood on
about 1,000 lines in 70 files and 4 paths (`grep`). Its red, on what that
pass left:

    npx --no-install vitest run src/names.test.ts
    × ... finds none in the widget, its app helper or the package's Python
      → AssertionError: expected [ …(270) ] to deeply equal []

**The names, before and after** (moved with `mv`, never git):

| before | after |
|---|---|
| `widget/src/clocked/` | `widget/src/runtime/` |
| `src/clockedControls.ts`, `.test.ts` | `src/panelControls.ts`, `.test.ts` |
| `src/clocked-corpus.json`, `src/clocked/clocked-corpus.test.ts` | `src/machine-corpus.json`, `src/runtime/machine-corpus.test.ts` (the bytes unchanged, `cmp` equal to the framework's `tests/machine-corpus.json`) |
| `ClockedError`, `ClockedConflict`, `ClockedRangeError`, `ClockedRequestError` | `MachineError`, `MachineConflict`, `MachineRangeError`, `MachineRequestError` |
| `ClockedMachine`, `ClockedDocument`, `ClockedSnapshot`, `ClockedStop`, `ClockedCommit`, `ClockedRequest`, `ClockedRefusalKind` | `MachineRuntime`, `MachineDocument`, `MachineSnapshot`, `MachineStop`, `MachineCommit`, `MachineRequest`, `MachineRefusalKind` |
| `clockedMachine()`, `loadClocked()`, `loadClockedScoped()`, `clockedScope()` | `runtimeOf()`, `readMachine()`, `readMachineScoped()`, `bankScope()` |
| the panel: `ClockedOutcome`, `formatClockedOutcome`, `ClockedChrome`, `ClockedChromeActions`, `ClockedControlLayer`, `clockedControlLayer`, `ClockedControlsInput`, `ClockedInputControl`, `clockedInputControl`, `ClockedInstructionControl`, `ClockedMachineView`, `ClockedReadout`, `clockedFollowing`, `clockedChrome`, `rebuildClockedChrome`, `buildClockedChrome`, `buildClockedRow`, `buildClockedInstruction`, `clockedNudge`, `clockedOutcomes`, `CLOCKED_PANEL_STYLE` | `PanelOutcome`, `formatPanelOutcome`, `PanelChrome`, `PanelChromeActions`, `PanelControlLayer`, `panelControlLayer`, `PanelControlsInput`, `PanelInputControl`, `panelInputControl`, `PanelInstructionControl`, `PanelMachineView`, `PanelReadout`, `panelFollowing`, `panelChrome`, `rebuildPanelChrome`, `buildPanelChrome`, `buildPanelRow`, `buildPanelInstruction`, `panelNudge`, `panelOutcomes`, `PANEL_STYLE` (the alias deleted) |
| the panel's classes `.clocked-…` (`controls`, `input`, `value`, `value-editor`, `slider`, `nudge`, `minus`, `plus`, `jog`, `readout`, `readout-value`, `readout-box`, `instruction`, `instructions`, `instruction-control`, `outcome`, `speed`, `snapshot`, `restore`, `reset`, `session`, `refusal`, `descend`, `descend-separator`, `breadcrumb-step`) | `.panel-…`, the same suffixes; the breadcrumb's mode `'clocked'` is `'panel'` |
| the loader's refused blocks `['program', 'clocked', 'animation']` spelled in `viewer.ts` and its tests | `REMOVED_BLOCKS` in `src/refusals.ts`, read by `viewer.ts`, `document.test.ts` and the corpus test |
| the framework's manual page `docs/reference/viewer/clocked.rst` | `docs/reference/viewer/machine.rst` (moved: the widget's `documentation.test.ts` reads every page of the folder, so it lets it move; the toctree, `howto/embed-the-viewer.rst`'s link, the framework's `test_docs_structure.py` list and the package's `test_documentation.py` updated; the page's title and text are the manual's, task 5.1) |

Comments and messages that named the kind of machine say the thing itself
("a machine", "the bank", "the panel", "the executor's" for the
framework's `executor.py`); the corpus, rate and play tests' translation
of the framework's `MachineError` to the runtime's class is gone, the two
names being one. The test `color.test.ts` "loads the standard-produced
clocked document" names the fixture it reads, `stated`. `tree.test.ts`'s
"ELAPSED document" reads the `regulator` fixture, regenerated at 17 for
it (`machinome export tests/machine_project/pendulum.py:Regulator
--no-widget`; its models now under `machine_project/`).

**The difference is names.** The widget's whole suite after the renames:
**72 files, 1808 passed, 1 failed** -- the names test, on the package's
Python tests only (below) -- and its test names compared with those taken
before: every test of the 1807 is there under the same name or under the
name with its kind word taken out (49 names, in `app.test.ts` V18,
`color.test.ts`, `panelControls.test.ts`, `runtime/document.test.ts`,
`tree.test.ts`), and the two names tests are new. The corpus, all 44
machines, and the counters green and equal. Both type checks clean.

**The framework's names test** (`tests/test_machine_names.py`): `PINNED`
loses the exemptions of `tests/test_model_app.py` (it reads
`.panel-controls`) and `tests/test_viewer_report.py` (the seam is read for
the new block's name quoted, `'machine'` and `"machine"`, beside `State`
and `states`, the old one being spelled nowhere); `tests/test_docs_structure.py`
keeps its exemption, `09-clocked` and the examples' `'clocked'`, the
manual's (task 6.1). `test_machine_names.py`, `test_viewer_report.py`,
`test_docs_structure.py`: **66 passed, 6799 subtests**.

**Left**: the package's Python tests still spell the old words on 150
lines (`test_curta_drawing.py`, `test_calculator_document.py`,
`test_regulator_document.py`, `test_state_color.py`,
`test_documentation.py`, `test_conditional_document.py`,
`test_widget_e2e.py`, `support.py`, `test_material_drawing.py`,
`test_one_lighting.py`, `test_bundle.py`, `test_model_app.py`,
`test_clocked_pose_admission.py`), each of them a test of the group's end
(4.19), and the names test passes when they are.

### 4.17 The API version and the package's records

**Red**: `src/version.test.ts` "declares the one machine as API 36" (35's
test now "35 or later") and `tests/test_bundle.py`
`test_declares_api_version_fifteen` expecting 36:

    × API_VERSION > declares the one machine as API 36 → expected 35 to be 36
    E       AssertionError: 35 != 36

**Built**: `package.json` `machinomeViewerApi` 36, raised once; the bundle
rebuilt (`node build.mjs`): `version.test.ts` and `documentation.test.ts`
110 passed, `tests/test_bundle.py tests/test_version.py` 14 passed
(`describe()`'s `apiVersion` and the handle's `API_VERSION` are the
declaration's). `README.md`: "the controls of a posed, running or clocked
machine" is "the controls of its machine", nothing added.
`CHANGELOG.md`, "Unreleased": one entry, the one machine, naming viewer
API 36 and document version 17. `workflow/warts.md`: "A slider cannot be
held while the clock's transport plays" and "An event-driven request loses
an event that lies a few ulps past its start" each recorded as taken up by
this change, in place of "Not taken up".

### The framework's tests that read the viewer

Updated to the one form, changing only what that required:

- `tests/test_sphinx_ext.py`: the fake export the directive tests embed
  declares version 17 with no `animation` (it declared 1, which the
  installed viewer refuses, so the build warned and five tests failed).
- `tests/test_viewer_seam.py` `test_the_declarations`: the web viewer
  reads 17 (it looked for 13).
- `tests/test_web_viewer_capture.py`: two (at 4.13).
- `tests/test_manager_viewer.py`: the command's `--time` (at 4.13).
- `tests/test_layers.py` x1: its project's app
  (`tests/layers_project/app/index.tsx`) read the layers from
  `useMachine()`, which answers `{bank}` alone since 4.7; it reads them from
  `useLayers()`, the hook for them. Found by loading the exported page and
  reading its error: "Cannot read properties of undefined (reading 'map')".
- `tests/test_model_app.py`: the panel's class `.panel-controls` (4.16).
- `tests/test_viewer_report.py`, `tests/test_machine_names.py`,
  `tests/test_docs_structure.py`: 4.16.

`tests/test_sphinx_ext.py tests/test_viewer_seam.py`: 56 passed;
`tests/test_layers.py -k x1`: passed; `tests/test_model_app.py
tests/test_export_one_layer.py tests/test_layers.py`: passed in the same
run as the first five (163 passed of 170, the seven failures being the
ones above, before their change).

### 4.19 The group's end: where it stands

**Not done.** The widget's suite and the framework's are in the state
below; the package's Python and browser suite is not green.

- The widget's whole suite, the waiting list holding
  `src/follow-the-slider.test.ts` alone: **72 files, 1809 passed, 1
  failed** -- `src/names.test.ts`, on the old words still spelled in the
  package's Python tests listed under 4.16. Both type checks clean; the
  corpus `cmp` equal to the framework's `tests/machine-corpus.json`, all 44
  machines replayed; `counters.test.ts` with `TODAY`, `RECORDS`, 1.11's
  and 2.4's numbers unchanged (green in the same run).
- The package's Python and browser suite (`pytest tests`, the bundle
  built, after 4.17): **100 failed, 187 passed, 3 skipped, 12 errors**,
  and four modules that do not import (`test_conditional_document.py`,
  `test_material_drawing.py`, `test_one_lighting.py`, `test_state_color.py`:
  each imports `carries_clocked`, `carries_program` or `animates_time`,
  deleted at 4.13). The failures by file: `test_widget_e2e.py` 36,
  `test_model_app.py` 7, `test_rigid_part_normals.py` 6,
  `test_regulator_document.py` 5, `test_follow_the_slider.py` 5 (4.11's),
  `test_documentation.py` 5, `test_direct_motion.py` 5,
  `test_calculator_document.py` 5, `test_real_time_playback.py` 4,
  `test_draw_on_change.py` 4, `test_asset_load_order.py` 4,
  `test_share_one_geometry.py` 3, `test_carriage_document.py` 3,
  `test_clocked_pose_admission.py` 2, `test_lock_document.py` 1,
  `test_clearing_document.py` 1, `test_cli.py` 1 (fixed since: it read the
  document versions 1 to 16; now `[17]`, 5 passed), `test_licence.py` 1.
  The 12 errors are class set-ups calling `machine().move`, refused.
  Their causes, read from the failures: pages that mount with
  `animation`, `autoplay` or `time` (refused at mount since 4.6); pages and
  apps calling `setDriver`, `setTime`, `run()`, `machine().move` or
  `trigger`; documents of versions before 17 (the fixtures `pascaline`,
  `lock`, `touched`, `carriage`, `clearing`, `astrarium`, `pose-admission`,
  `state-color/running`, `calculator-app`, `posed-app`); and the panel's
  old classes and transport. `test_licence.py` fails on
  `git ls-files`: the index still names the paths 4.16 moved
  (`src/clocked-corpus.json` first), which only the commit that records
  the moves can change -- not a fault of the files.
- The fixtures: `spinner`, `marked`, `calculator`, `regulator` regenerated
  at 17 (4.13, 4.16); `direct-motion`, `materials`, `conditional`,
  `state-color` (but `state-color/running`, version 14, which its script
  no longer writes) already at 17. Still before 17, each read by a test
  above: `astrarium` (10), `carriage` (7), `clearing` (6), `lock`,
  `pascaline`, `touched` (5), `pose-admission` (8), `state-color/running`
  (14); `tree.test.ts` reads `pascaline` as a tree only. `lock`,
  `pascaline`, `touched` and `astrarium` were published from projects and
  no framework script writes them; `carriage` and `clearing` from
  framework test projects of the removed program runtime.

**The framework's whole suite**, once, with the bundle built (API 36):
**5 failed, 5081 passed, 35 skipped**. The tutorial's two
(`test_tutorial_counter.py`, the manual's); and three, each taken up:

- `test_docs_structure.py` `test_the_viewer_facts_are_the_widget_s`:
  `docs/conf.py` `source_viewer_api` '35' is '36', the declaration's.
- `test_machine_publication.py` `ReaimedGateTest.test_each_producer_reaches_it`:
  a fault of 4.13 -- `stage.py` read the drivers of a machine that did not
  compile before the document body could refuse it; it now leaves that to
  the body, which refuses naming the root, as every producer's does.
  `test_machine_publication.py`, `test_docs_structure.py`,
  `test_web_viewer_capture.py`: 81 passed, 1 skipped.
- `test_release_records.py` `test_the_sdist_carries_what_the_manual_s_build_reads`:
  it lists the files `git ls-files --cached` names, and the index still
  names `docs/reference/viewer/clocked.rst`, moved at 4.16; as with the
  package's `test_licence.py`, only the commit that records the move
  changes that.

So the framework's suite stands at the tutorial's two, and the two that
read the index, which pass once the moves are committed.

## Review of the page, third part (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched). The builder stopped at a task boundary, as told:
4.12, 4.13, 4.14, the redrawing test and 4.17 are done; 4.16 is done in
the widget; 4.19 is not.

Run again: the widget's whole suite, **71 files passed and 1 failed, 1809
tests passed and 1 failed**, the one being `src/names.test.ts`, which
still finds the old words in the package's Python tests; both type checks
clean; the corpus (now `src/machine-corpus.json`) the framework's byte for
byte, all 44 machines replaying; the waiting list holds
`src/follow-the-slider.test.ts` alone (4.11, the pilot's answer).

Outside the viewer's package the builder changed what the capture's
`--time` and the renames required and named each: the command's check in
`manager/viewer.py`, the manual's facts and the moved reference page, the
layers project's app, and eight of the framework's test files.

Not rerun here, read from the builder's report: the framework's whole
suite, 5 failed of which the tutorial's two are expected, two fixed after
that run, and one that reads git's list of files and waits for this
commit; and the package's own Python and browser suite, **100 failed, 187
passed, 12 errors**, four modules not importing. That suite is what is
left of the group: pages mounted with refused options, removed members,
fixtures before 17, the old panel classes. It goes to a fresh builder
with task 4.16's last hits and task 4.19.

## The package's own Python and browser tests (4.19, and the rest of 4.16)

Bench at `aadc37ea`, the tree clean. The bundle built with `node
build.mjs`. A first run of the whole package suite stopped at collection
(four modules importing what 4.13 deleted); a second, past the collection
errors, was stopped by hand after 51% (each failing browser test waits out
its own timeout), the last builder's count standing as the start: 100
failed, 187 passed, 12 errors, four modules not importing.

Each file below is ported, deleted or left waiting test by test, and
recorded as it is finished. "Ported" keeps the requirement the test proved
and its assertions, written in today's words on a document of version 17;
where the red was shown by breaking the behaviour it is said, otherwise
the red is the old test failing (at import, at mount or on a removed
member) and the port passing on the viewer as built.

### `tests/test_conditional_document.py` (10 tests before, 6 after)

- **Deleted, 4** (`VersionFifteenKindTest`: "a posed version fifteen
  document is neither clocked nor running", "a clocked ... is clocked", "a
  running ... carries its program", "the rules below fourteen do not
  move"): their subject is which runtime a version 14 to 16 document's
  payload chose (`carries_clocked`, `carries_program`, `animates_time`,
  deleted at 4.13); "One loader reads either published document" is
  REMOVED by the delta and nothing replaces them.
- **Ported, 6**: the fixture's receipt (version 17, the bytes the
  producer's); "each holds a conditional and its machine" (the bench's
  `machine.bounds` and the lamp's tree hold `?`, both carry `machine` and
  no `program`); the receipt's seat catch; the bench in the browser, on
  demand: each step of the receipt's script is `machine().signal(input,
  words)` and `machine().run(1)`, as `seat_record` makes it with `Sim`, and
  the bank, the signal's `admitted`, the commits `[relations, time,
  signals, targets]` and the stops `[coordinate, side, bound, value, time,
  signals]` equal the producer's, the seat drawn where its bank puts it
  (requirement "A conditional is read and only its chosen side counts",
  "The two runtimes agree on the one corpus"); the lamp chooses its colour,
  the switch now typed in the panel's exact value (`.panel-value`, its
  editor, Enter: one signal), the panel's slider sending nothing until
  4.11 ("Model-selected colors follow the standing pose"); both exports
  captured. The lamp's two assertions that a posed document has no
  `run()` and no `machine()` are deleted with the rule ("A host operates
  the machine of every document").
- Green: 6 passed.

### `tests/test_material_drawing.py` (14 tests, 3 skipped without their variables)

The fixture `materials` had lost the running cabin whose knob is a
`Button` (the framework removed `RunningCabin` with the mechanistic
engine), and with it the only document of the press through a pane
("A maker presses and turns the part itself", MODIFIED: ported). The
framework's fixture project `tests/materials_project/model.py` gains
`PushKnob` and `PressingCabin(Cabin)` (the knob on a push rod the switch
drives at ratio 2, the instruction `Switch on`, the control `press knob`),
and its `export_fixtures.py` exports it as `pressing`; the three exports
and the receipt regenerated by that script (`posed` and `counting` differ
from before in their `mtime` alone). The fixtures' `README.md` names the
third export.

- **Ported, 11**: the receipt (version 17, `machine` carried); "each export
  mounts with its machine" (was "each kind of version 16 runs as its own":
  every export has `machine()`, its switch at 0, read by `state()`); the
  looks, see-through, film, highlight, ghost and picking tests, mounted on
  demand with no timeline option; the lens switched by
  `signal('switch', {to})` and `run(1)`; the press through the pane on
  `pressing`, continuous: through the pane the press changes nothing
  (`onMachineChange` never called, `switch` 0), the pane hidden it sends
  the instruction's signal and `switch` reaches 1.
- **Skipped as before, 3**: `PicturesTest` (only with
  `MACHINOME_MATERIALS_PICTURES`); its `setDriver` written as a signal and a
  run.
- Green: 11 passed, 3 skipped (with `test_conditional_document.py`: 17 passed, 19 subtests).

### `tests/test_one_lighting.py` and `tests/test_rigid_part_normals.py`

Both write their documents by hand (`document()` of
`test_rigid_part_normals.py`): now version 17 with a `machine` block of no
relation and no `animation`; `OPTIONS` without `animation` and `autoplay`.
`capture_options` is what the capture mounts every still with
(`mount_options()`, on demand), where it copied the selection by kind 4.13
deleted. `PicturesTest` of `test_one_lighting.py` (only with
`MACHINOME_LIGHTING_BUILDS`) photographs the fixtures of version 17,
`spinner`, `calculator`, `regulator` and `marked`, in place of the
documents before 17 (`pascaline`, `lock`, `touched`, `astrarium`,
`carriage`, `clearing`). **Ported**: all (12 run, 1 skipped as before);
nothing deleted. Green: 12 passed, 1 skipped, 34 subtests.

### `tests/test_state_color.py` (12 tests before, 11 after)

The fixtures are the framework's `color_project/export_fixtures.py`'s at
version 17 already (`posed`, `powered`, `stated`, `invalid-stated`,
`relation-property`, `stated-color`, `publication-safe`,
`publication-unsafe`). **Deleted** with `rm`: `fixtures/state-color/running`
(version 14, a program, which the script no longer writes; read only by
the test deleted below). The fixtures' `README.md` names the eight exports
in place of the kinds.

- **Deleted, 1**: "running committed frames restore reset and replay" (the
  colour through a running program's `run().move`, `step`, `snapshot`):
  the running machine is gone ("A maker drives a running machine by
  requesting movement", REMOVED); the same snapshot, reset, restore and
  replay of a colour is held by the next test on `stated`.
- **Ported, 11**: the receipt (version 17); "every export carries its
  machine" (was "execution kind is selected by payload for version
  fourteen": each carries `machine`, no `program`, its identity the
  receipt's); "snapshot reset restore replay and event parity" on
  `stated`, each request a signal and `run(1)` on demand; "an invalid
  colour keeps bank events and pixels then recovers" on `invalid-stated`:
  `signal('powered', {to: 3})` and `run(1)` refused naming the later
  colour, the bank, the colours and the picture standing, a restore of a
  bank at 3 refused alike; the machine runs again once the refused signal,
  which still waits on `powered`, is replaced (`signal('powered', {to:
  0})`) -- a signal is not withdrawn by a refused run, the one model's rule
  (a refused frame stops time, the signals wait); the republish refusal;
  "a new identity uses its incoming initial bank" (the bank now carries
  `time`, 0); "a publication with no state can admit an incoming machine
  with one"; "the same identity keeps the state-selected colour"; the
  relation property (`setDriver` now a signal and a run); the capture of
  `posed`, `powered` and `stated`, the first and the last drawn alike.
- **Rewritten to the new rule**, "the panel, default, overlay and reload
  use the same glass" (was "ordinary slider ..."): the switch is typed in
  the panel's exact value, its slider sending nothing until 4.11; and a
  `reload()` now shows the glass OFF, as the machine reloaded at rest
  selects it, where it kept the posed driver at 1 and showed it ON. The
  viewer's `reload()` loads the document anew and starts its machine at
  rest (`replaceTree`, `startMachine`), as it always did for a document
  carrying a machine; the posed driver store that carried a value across a
  reload is gone (4.9). The delta states what `manifestChanged()` and
  `artifactChanged()` keep (the machine, by its identity) and says nothing
  of `reload()`: **for the reviewer**, whether a reload should keep a
  machine of the same identity as a republish does.
- Green: 11 passed, 8 subtests.

### `tests/test_documentation.py` (17 tests, 17 after)

It reads the viewer's pages of the framework's manual (rewritten by task
5.1) and the package's records. **Ported, 17**, five of them changed:

- "model colour is an unreleased source capability" and "release facts
  stay separate from current source capability": the source's facts are
  API 36 and `[17]`, `conf.py`'s `source_viewer_api` '36' and
  `source_document_versions` '17 to 17' (4.1, 4.17), where they read 35 and
  1 to 16.
- "profile contact is documented as part of the release" and "film
  annotations are documented as part of the 0.8.0 release": the line that
  asked the source to read version 13 (or 1 to 13) is deleted, profile
  contact and every version before 17 being removed from the source
  ("finite-convex-profile-contact" REMOVED, "The viewer reads only the one
  document form"); the release records they pin (0.7.0, 0.8.0) are
  unchanged.
- "on-demand capture is documented" (was "on-demand clocked capture ..."):
  the two assertions that the mount page says the on-demand mount "accepts
  a clocked machine" and "refuses a running program" are deleted, their
  subject gone ("An on-demand viewer poses and draws a machine": every
  document); "a model's app is documented": the assertion that the app
  page names the refusal "this model is not a clocked machine" is deleted,
  `useMachine()` answering every machine (4.7). The manual's new words are
  task 5.1's, with its own tests.
- Green: 17 passed.

### `tests/test_model_app.py` (8 tests, 8 after) and the fixture apps

The fixture apps are test sources, not documents. `fixtures/calculator-app/app/index.tsx`
ported as the framework's `tests/app_project` was at 4.7: `usePlayer()`
(the keys disabled while `player.playing`) and `useMachine().bank`, where
it used `usePlay()` and `useMachine().drawing`; `fixtures/posed-app/app/index.tsx`
reads the angle from `useMachine().bank`, where it used `usePose()`. Their
READMEs say so in place (the model a version 17 build).

**Ported, 8**: B1/B2 on the export page (no `.animation-controls` asserted
any more: no such bar exists to be absent); B3, B4, B7 unchanged; B5 (a
host that suppresses the chrome requests no app) with its two requests as
`await machine.signal('operand', {to: 4, duration: 0.5})` and `await
machine.signal('crank', {by: 360})`, the window reading 4; B8, now "an app
reads the bank, plays and shows a layer" on the marked bench (a machine
with no `State`): `Turn` plays to 90, a page's `signal('angle', {to: 30,
duration: 0.2})` reaches the readout (a zero duration is refused by the
viewer, the dial's position reading `angle`, as the one model says), the
layer buttons; the development page's B1/B2 and B6. Their red was the old
apps refused in place (`usePlay`, `usePose`) and the old page calls
refused; not shown again by breaking the viewer. Green: 8 passed.

### `tests/test_regulator_document.py` (5 tests, 5 after)

On the `regulator` fixture regenerated at 17 by the last builder (4.16) (a motor
`gravity` turns the wheel; the bob swings by the wheel's travel; a count
per release). **Ported, 5**:

- the four fixture tests: the meshes (two, where the version 8 export
  named one), "the document is the framework's own regulator" (version 17,
  4,216 bytes, its `machine` identity, clock `time`, own `_own`, one commit
  at `((_b5 + 0.5) / 1.0)`, the motor `gravity drives wheel.turn`, no
  bound), "no program, no controls and no animation" (it asserted an
  animation cycle was published: the one form publishes none), "its pose
  reads the clock through the motor alone" (no operation names `time`; the
  bindings do; no `$t` anywhere) -- ruling 14, where it asserted the bob
  read `time` itself;
- the browser test, now "the time runs, stops, runs by a span and resets"
  ("The machine's time advances every animation frame", ADDED, in place of
  "A maker runs an elapsed clocked machine on screen", REMOVED): mounted at
  rest (`{engaged: 1, gravity: 1, count: 0, time: 0}`, order drivers,
  states, clock), stopped as soon as the mount answers and still at rest
  300 ms later; one panel with the speed and no transport, play, step,
  clock handle or elapsed readout, the inputs `engaged`, `gravity` and the
  readout `count`; time running for a wall second (0.3 to 1.3 s, the count
  `int(t + 0.5)`, the bob drawn in three places, the panel's count
  following); `stop()` holding the bank 300 ms; `run(2)` advancing the
  clock by exactly 2 and the count by 2, its record answered at once (two
  commits, no stop) and time staying stopped; `run(1)` refused while time
  runs naming `machine().stop()`; the panel's Reset to the defaults, the
  clock at zero, the page's stop kept; two instants, two pictures; the
  panel following a host's `run(4.75)`; `run(-1)` refused naming 5.25; the
  cost of a frame-sized run under one frame's budget; a mount with no
  chrome running its time.
- **Deleted within it**: the play button, pause label, step amount, the
  step while playing, the elapsed readout `0:05.25` and the clock's
  readout (removed: "A maker runs, steps and resets the machine" and the
  pilot's ruling 4, no transport, no elapsed readout); and "a refused frame
  pauses the transport" at speed 100000 -- the machine refused a run
  crossing more surfaces than `max_crossings`, which ruling 20 removes (a
  run is never refused for being long); "A refused frame stops time" is
  held by `panel.test.ts` on the corpus's `Conflict`.
- Measured, software rendering in this machine's headless Chromium, three
  runs each: a run of 1/60 s 0.0/0.1/0.1 ms, of 1 s 0.2/0.1/0.1 ms, of 60 s
  3.2/2.5/2.1 ms; a pose by restore 1.1/1.1/1.0 ms.
- Green: 5 passed.

### `tests/test_direct_motion.py` (6 tests, 6 after)

On the `direct-motion` exports regenerated at 17 at 4.8. **Ported, 6**
("A maker presses and turns the part itself"): the page reads
`viewer.machine().state()` where it read `run().state()`; an independent
hand is `machine().signal(input, {by, duration: 0.1})` where it was
`run().move` and `start()`; "the ambiguous body drag does not move either
freedom" counts `onMachineChange` calls (none) where it collected the
run's outcomes. Two assertions read a joint coordinate from the run's
state (`selector.travel` = 6 x `setting`, `stack.shift` = -2.5 x `reach`):
in the one form a coordinate is the pose's formula of the input, not a
bank value, and the bank holds the input alone; the selector's is replaced
by the part seen to follow the bank along its rail (the control's point
moved the way it was dragged), the stack's by its sign and the angle kept
(as before). Green: 6 passed, 2 subtests.

### `tests/test_calculator_document.py` (15 tests before, 8 after)

On the `calculator` fixture regenerated at 17 at 4.13. Every number the
old drive recorded holds in the one model, step for step (probed first:
`operand` to 4 admits 3; `crank` by 1100 admits 1100, three commits, the
digits 2 1 0 0; `setting` by 1 off rest blocked at 0 by `knob.travel` high
0; `crank` by -30 blocked at -2 by `crank_dial.turn` low 1098; +10 to
1108; `ring` by 500 clears; an undeclared input refused).

- **Ported, 4** fixture tests: the meshes; "the framework's own calculator"
  (version 17, 15,170 bytes, `machine` identity, clock `time` -- it
  asserted `None` -- six commits, the three bounds); its two instructions;
  "no program, no controls and no animation" (it asserted an animation
  cycle published).
- **Ported**, "the machine cranks, carries, clears and is held by its
  stops": each step `signal` and `run(1)` on the stopped machine, each
  answer's `admitted` and `status` read off the run's `signals` (blocked
  for the freeze and the ratchet), the stops as before, the pictures
  (dials turned, knob still); the cost of a signal and its run (stroke
  0.6/0.5/0.5 ms, clip 0.4/0.4/0.3, sweep 0.6/1.0/0.5, a pose 1.6/1.7/1.7,
  software rendering) under a frame's budget; the panel's rows, no
  transport, play or step. **Rewritten to the new rule**: the nudge on
  `setting` the freeze holds is reported `blocked after 0 digit`, where it
  was `held by knob.travel`: the delta's "A request reports its outcome
  where it was made" asks for blocked and the travel admitted, and the
  page's promise carries no stop (the review of the second part named
  this). **Deleted within it**: `viewer.run()` null, `clockPlaying()` false
  and `setClockPlaying(true)` refused on a machine with no clock (every
  machine has a clock; `refusals.test.ts` holds the refusal).
- **Ported**, "the inspector keeps the panel in a side rail": the gesture
  that must not move the panel's scroll is a nudge on `operand` (to 2),
  where it was a slider's change -- the slider sends nothing until 4.11.
- **Ported**, "a pressed instruction is one signal over its duration" (was
  "... one request drawn over its duration"): pressable, busy at once,
  nothing moved in the press's task, the crank rising frame by frame with
  the bank (the panel's figure the bank's to four places) to 360 over
  2.0 to 2.2 s of machine time, `moved 360`; the landing equal, but the
  clock, to `signal('Stroke')` and `run(2)` (one commit, crank completed
  360); the commit drawn at the frame the crank reaches 360 and not
  before; an unknown instruction refused listing the declared. 119 frames
  over 2.02 s (58.8 fps), a frame's run and pose median 0.50 ms, worst
  7.20 ms. **Deleted within it**, their subject the drawn transition
  ("The viewer plays a clocked instruction as one drawn transition",
  REMOVED): the bank the same at every frame (one solve); two presses as
  two strokes, a gesture or a restore landing a drawing; the posed
  `viewer.trigger` refused pointing at the machine's (`refusals.test.ts`).
- **Ported**, "a gesture on a handle is one signal at its pace" (was "...
  one request drawn at its tempo", ruling 4 keeps the pace): a nudge of
  360 on `crank` takes 2.017 s of machine time, 30 takes 0.183 s, 720
  takes 4.016 s, `feed` (named by no instruction) 0.200 s, a typed 360
  2.000 s, each rising frame by frame, its value reached and reported
  `moved`; a field being edited is not rewritten while a signal moves the
  machine. **Deleted within it**: one solve; the slider's commit and a real
  pointer on its track (the slider sends nothing, 4.10 and 4.11); the
  host's own request landing at once undrawn (a host's signal is carried
  over its duration like every other); the clipped gesture drawn for its
  admitted travel (a blocked signal is reported blocked, held by the
  drive above).
- **Deleted, 7** (`PressDrawnFromItsFirstFrameInABrowserTest`: the page
  logged no errors, the watched part moves with the crank, a publishing
  door draws in its own task, a drawn press draws nothing in its own task,
  the first frame after a press reads the origin, a slow press still
  begins at the origin, the part stands where it stood at the press and at
  the first frame): their subject is a drawn press's first frame
  (`draw-a-press-from-its-first-frame`), gone with the drawn transitions;
  what a frame draws while a signal moves a part is held by
  `src/draw-on-change.test.ts` (M1, M4, M6) and the instruction test above.
- Green: 8 passed, 5 subtests.

### `tests/test_curta_drawing.py` (2 tests, deleted with `rm`)

Both skipped on every machine but the pilot's (they read the Curta
project's own builds, `_build/clocked_curta` at version 8 and
`_build/fast_curta` at version 4, through symlinks; on the bench the path
names no build). **Deleted, 2**: "the stroke is drawn on both builds and
timed" and "the pilot's own nudge is drawn on the Curta and timed"
measured a DRAWN transition of a request ("The viewer plays a clocked
instruction as one drawn transition", REMOVED) and compared a clocked
build with a posed one, two kinds the one model has not. What replaces
them is task 4.18: the Curta's crank signal, milliseconds and counters, in
a real page on a scratch copy of the project once it publishes version
17.

### `tests/test_clocked_pose_admission.py`, now `tests/test_pose_admission.py` (3 tests, 3 after)

Renamed with `mv` (the names test). The fixture `pose-admission` carries
its own development generator, `regenerate.py` (the standard `machinome
export` and the native `Sim` oracle); it called `sim.move`, removed, and
now sends `sim.signal("press", to=...)` and `sim.run(1)` (a fresh `Sim`
after each refusal, the refused signal waiting on `press`). Tried first on
a scratch copy, then run in place: `manifest.json` version 17 (the
binding `(press * 10)` unchanged, the mesh byte-equal), `receipt.json`
three native refusals ("math domain error") with the bank and the joint
unchanged, the valid bank `{press: 1.5, independent: 4, count: 1, time:
2}`. `README.md` says so in place.

- **Ported, 3** ("Final rendered transforms are admitted atomically", "A
  refused frame stops time"): the fixture's receipt (version 17); "an
  invalid signal or restore keeps bank, pixels and recovery": each refused
  `signal` and `run(1)` on demand and a refused restore leave the snapshot,
  the part bounds and the screenshot bytes, recovery by replacing the
  waiting signal and a signal on `independent`, then a valid press
  (`run`'s `signals` the completed press, one commit); **rewritten to the
  new rule**, "a refused frame stops time where the last frame left it"
  (was "continuous instruction refuses before drawing or committing"):
  `machine().trigger('Invalid')` was refused when called, nothing moved;
  `signal('Invalid')` is admitted when sent and carried by the frames, and
  the frame whose run passes `press` 2 is refused -- time stops with the
  bank where the previous frame left it (press between 0 and 2), no later
  frame moving it, the picture that bank's. That is the one model's rule
  (the delta's "A refused frame stops time"), not a weakening: an
  instruction is a signal, and a signal is judged as time passes.
- Green: 3 passed.

### `tests/test_real_time_playback.py` (4 tests before, 3 after)

It mounted the spinner with an `animation.loop` the test wrote in, and
read the timeline's speed select and machine-time readout.

- **Ported, 2** ("The host chooses how fast the machine's time runs"):
  "every machine is offered the speed ladder" (was "a declared loop earns
  a speed control and a readout": the panel's `select.panel-speed`, label
  `Speed`, the same ladder, ×1 selected, on the spinner as exported, and
  no readout of elapsed time); "the control and the handle are one door"
  (a host's 720 offered in order, the control and `setSpeed` one door,
  `setSpeed(0)` refused naming `machine().stop()`).
- **Deleted, 2**: "the timeline reaches the complete loop" (the timeline's
  slider to the loop's end) and "a document without a loop keeps the bar it
  had" (the animation bar): the timeline, its bar and `animation.loop` are
  removed ("The host chooses how animation is presented", REMOVED; ruling
  9).
- **New, 1**: "the speed multiplies the machine's time" -- at ×10 a wall
  second carries the spinner's clock between half and all of ten seconds
  (the delta's scenario of the speed; the time a frame loses past its cap
  is the lower bound's slack).
- Green: 3 passed.

### `tests/test_draw_on_change.py` (5 tests, 5 after)

**Ported, 5** ("A continuous viewer draws a frame only when its picture
has changed"), on fixtures of version 17: `touched` (version 5, the
Pascaline module's) replaced by the `direct-motion` export `columns`, given
a colour on its parts in the test's own temporary copy (a part drawn in no
colour has no emissive lift, so a hover would draw nothing, as the
widget's `draw-on-change.test.ts` found), the committed fixture untouched;
the forced redraw is `setView(view())` where it was `setTime(0)`.

- B1 "a still page makes no draw call": `marked`, `calculator`, `columns`;
  thirty frames, no draw call, and the machine's clock moved (a frame at
  rest adds time), where it asserted no transport or run was playing.
  `regulator` left this list: its motor turns from the load, so its page
  is not still.
- B2 on `columns`: the same steps; "run().step(240) after a trigger" is
  "an instruction signalled to its end" (`await
  machine().signal('Add one')`). The wheel step now takes the pointer off
  the model afterwards: the hover step that follows must start from no
  part hovered, and with the parts coloured a pointer left over a dial
  hovered it already (the old fixture, colourless, drew no lift at all).
- B2 on `regulator`, stopped as soon as it is mounted: `run(0.25)`,
  restore, `run(0.75)`, reset, "the time ran for half a second and
  stopped" (`run()`, `stop()`), where it moved the clock by requests and
  the transport.
- B3 on `columns`. B4 "a press is drawn until its signal ends and not
  after": `Stroke` on `calculator`, a draw call every frame while it is on
  its way, none in thirty frames after.
- Green: 5 passed.

### `tests/test_asset_load_order.py` (4 tests, 4 after) and `tests/test_share_one_geometry.py` (3 tests, 3 after)

Both write their documents by hand: now version 17 with a `machine` block
of no relation and no `animation`; the on-demand mounts lose `animation`,
`autoplay` and `time`; the redraw of the same state is
`setView(view())` where it was `setTime(0.25)`; the load-order test's API
check reads 36; its chosen colour (`{when: 'powered', ...}`) is switched by
`machine().signal('powered', {to})` and `run(1)` where it was `setDriver`
(the version-14 override deleted, the document being 17). **Ported, 7**,
each proving what it proved ("Final rendered transforms are admitted
atomically", the shared geometry of `share-one-geometry`). Green: 4 and 3
passed.

### `tests/test_carriage_document.py` (7 tests) and `tests/test_clearing_document.py` (4 tests), deleted with their fixtures

**Deleted, 11**, the two files with `rm`, and the fixtures `carriage`
(version 7) and `clearing` (version 6) with them. Both were exported from
framework test projects of the mechanistic program
(`tests/carriage_project`, `tests/clearing_project`), which the framework
deleted with that engine (its commit `c57e8b4d`); no script writes them
at 17. What they proved: the carriage's nine law edges holding ONE BLOCK
ordered per piece of a tick, its shift interlock and a cyclic piece
refusing a tick ("The worker orders a block per piece", REMOVED); the
clearing ring's six laws each reading the coordinate it drives ("The
worker executes a law that reads the coordinate it drives", REMOVED); both
run by `viewer.run()` at the program's `dt`. Nothing replaces them: law
edges, ticks and blocks are gone with the program. Their one requirement
that stays, "A declared bound may read other coordinates" (the carriage's
seat span), is shown in a browser by the calculator's freeze (above) and
replayed on the corpus's `Lock`, `Kinked` and `Freeze` by the widget.

### `tests/test_lock_document.py` (5 tests): waiting

The fixture `lock` is the pin tumbler lock project's own published build
(version 5, a program); no framework script writes it and the project is
not to be touched. No corpus document or framework fixture shows its
interlock -- the plug turns only while five pins stand at the shear line,
read through bindings, and the turned plug captures the key. **Left
waiting, 5**: new `tests/waiting.py` is the package's one list of waiting
test files, each with what it waits for and why (as the widget's
`waiting.ts`); new `tests/conftest.py` skips every test of a listed file
by name with that reason, and nothing else. The lock waits for its
project's migration to the one model; the fixture and the test are left
in place. `pytest -rs` prints the reason.

### The fixture `astrarium`, deleted

Read by no test any more: `test_one_lighting.py`'s pictures were its last
reader (the widget's `runtime/rate.test.ts` replays its own
`rate-fixtures.json` case of that name, not this file). A version 10
program from the astrarium project; deleted with `rm`.

### `src/tree.test.ts` (widget)

"is not animated for a document a committed bank poses" read `pascaline`
(version 5) as a plain tree: it reads the `direct-motion/columns` export
(version 17, its joints posed by inputs) instead, asserting version 17
and `animated` false. 74 passed.

### The fixtures `pascaline` and `touched`, kept; `support.py`

Both are version 5 builds of the Pascaline module's project. No Python or
browser test mounts them any more (the e2e file below took up
`direct-motion/columns` and the calculator in their place), but the
widget's `src/flexible-rebuild.test.ts` (B2, "arrays molejo produces")
reads the molejo `flexible.spec` of `lock`, `touched` and `pascaline` --
specs independent of the document's form. They were removed with `rm` in
error and put back byte for byte from the bench's head (`git archive
HEAD ... | tar -x`, read-only to the repository); they stay, read for
their molejo specs alone. **For the next builder**: when the lock's
project migrates, that test may read the specs of a document of 17.

`tests/support.py`: the constants and helpers of the deleted fixtures go
(`PASCALINE`, `TOUCHED`, `CLEARING`, `CARRIAGE`, `published_run`,
`published_carriage`, `published_touched`, `export_touched`); the
descriptions of `spinner`, `marked`, `calculator` and `regulator` say what
they are at version 17; `LOCK` names its waiting.
`tests/fixtures/conditional/README.md`: version 17, a machine with a
`State`, the script as signals and runs, in place.

### 4.16, finished

The package's Python tests no longer spell the identifiers of the
framework's section 21 (the files above, `test_clocked_pose_admission.py`
renamed `test_pose_admission.py`, `test_curta_drawing.py` deleted, the
fixtures' READMEs of `calculator-app`, `conditional`, `pose-admission` and
`state-color` said in place). `src/names.test.ts`: **2 passed**. The
framework's `tests/test_machine_names.py`: 5 passed, 6 subtests; its
`PINNED` list holds the manual's exemption alone (`test_docs_structure.py`,
the manual's page names), which stays -- no exemption of it was made
unnecessary by this work. 4.16 ticked.

### `tests/test_widget_e2e.py` (66 tests before, 63 after)

36 failed at the start of this part. Every page now mounts with no
timeline option; the spinner's parts are named as its version 17 export
names them (`hub`, `b0`..`b2`, where the old export said `Hub`); the test's
own variants of the spinner (`driven.json`, `nested-driven.json`) ADD the
ranged driver `turns` (`hub.turns`) beside the motor's `on`, where they
replaced the drivers a machine block now reads.

- **Ported, 63.** `WidgetE2ETest` (3: colours, `?t=` poses the machine
  at the instant, a whole turn returns to start): it shot the export page
  with headless Chrome's `--virtual-time-budget`, which lets the spinner's
  motor run on past the instant; it now opens the page in Playwright with
  the page's clock held by Playwright's fake timers
  (`page.clock.install`, `pause_at`), waits for the load, and lets ONE
  animation frame through (`run_for(16)`): the first, which draws the
  machine at the instant `?t=` states, run from rest ("The first picture
  shows the stated instant"). `?autoplay=0` is gone from the queries.
  `ViewerMountApiTest`: the API test reads 36 and a machine on every
  document (it asserted `run()` and `machine()` null for the spinner);
  "a readout accepts an exact number" (was "a slider readout ..."): the
  panel's row `.panel-input[data-input="turns"]`, its `.panel-value` and
  `.panel-value-editor`, each commit one signal awaited until the input
  stands there (25.82; 400, past the range, the slider pinned at 306 and
  the readout truthful; an empty value and Escape send nothing), the
  amount box (`.panel-nudge`) the one number input in the row; the film
  tests pose by `machine().run(seconds)` on demand where they called
  `setTime` (a blade's rectangle moves after `run(0.25)`, a run on demand
  draws one frame, reading positions draws none); "a declared control and
  its part agree" on the `direct-motion/columns` export in place of
  `touched`; the breadcrumb's descent is `.panel-descend`. Two tests,
  "navigation reads focus and hidden ..." and "a targeted update notifies
  once ...", expected `navigation()` without its `layer` (null), which the
  layers change added at API 32: stale before this change; the expectation
  now carries it. `MarkedDocumentPixelsTest`: the dial turned by
  `signal('angle', {to: 180})` and `run(1)` on the stopped machine.
  `FullscreenE2ETest`: the button in the corner on the spinner (was "last
  on the animation bar"), on the marked bench and on the calculator (was
  "... on a clocked machine"); `f` in a value field typed into the
  `.panel-value-editor`; the plain mount in a 200 x 150 host mounts with
  `driverControls: 'none'`: the one panel now covers that whole canvas,
  so the click that gives the page the key could not reach it. **For the
  reviewer**: in a host that small the panel covers the entire model; the
  delta's "A narrow host keeps the controls operable" allows the rail to
  take the pane, and the old animation bar, the spinner's only chrome
  before, did not cover it. `OnDemandMachineTest` (was
  `OnDemandClockedTest`): poses by restore, its time standing between
  frames (it asserted `clockPlaying()` false); "on-demand runs answer as
  continuous" (the five signals and runs equal on both mounts, the
  continuous one stopped first); "a named signal waits on demand for a
  run" (was "trigger is refused on demand": `signal('Stroke')` changes
  neither the bank nor the frame until `run(2)` carries it, crank +360,
  completed); "time passes on demand only by a run" (was "a clock does not
  play on demand": `run()` refused naming `run(seconds)`, `run(0.5)` from 0
  to 0.5); no control on an on-demand mount.
- **Deleted, 3**: "the toggle presentation starts collapsed" (the
  timeline's toggle, `animation: 'toggle'`, refused at mount: "The host
  chooses how animation is presented", REMOVED); "the button is last on
  the run transport" (`touched`'s run transport: gone with the run; the
  corner placement is held on three machines above); "a program is still
  refused on demand" (`pascaline`'s program: the loader refuses every
  document before 17 by its version whatever the mount,
  `src/document.test.ts`).
- Green: 63 passed (60 in one run, then the three above).

### 4.19 The group's end

- **The widget's whole suite**, the waiting list holding
  `src/follow-the-slider.test.ts` alone (4.11): **72 files passed, 1810
  tests passed**; no `onTaskUpdate` timeout this run. Both type checks
  clean (`tsc --noEmit`, and `-p tsconfig.app.json`). The corpus
  (`src/machine-corpus.json`) `cmp` equal to the framework's
  `tests/machine-corpus.json`, `runtime/machine-corpus.test.ts` 56 passed,
  all 44 machines replayed; `runtime/counters.test.ts` 28 passed, its
  literals (`TODAY`, `RECORDS`, 1.11's and 2.4's numbers) untouched by this
  part, so the counters equal their recorded values; `src/names.test.ts` 2
  passed.
- **The package's Python and browser suite, whole** (`pytest tests`, the
  bundle built with `node build.mjs` first, in the background, alone):
  **293 passed, 10 skipped, 6 failed, 237 subtests** (326 s). Where it
  stood at the start: 100 failed, 187 passed, 12 errors, four modules not
  importing. The six:
  - `tests/test_follow_the_slider.py`, 5 (and 1 skipped): task 4.11's,
    left failing by name, as assigned (the slider's drag waits for the
    pilot's answer of 4.10);
  - `tests/test_licence.py` "every header states the grant": it lists the
    files `git ls-files` names, and the index still names files this part
    and the last removed or moved (`tests/fixtures/astrarium/README.md`
    first); only the commit that records them changes that -- not a fault
    of the files. The new files (`tests/conftest.py`, `tests/waiting.py`,
    `tests/test_pose_admission.py`) carry the grant.
  The ten skipped: the lock's five (waiting, `tests/waiting.py`), the
  pictures that run only with their variables (materials 3, one lighting
  1), and the slider's one.
- **The framework's whole suite**, once, in the background, alone, with the
  bundle built (API 36): **2 failed, 5084 passed, 35 skipped, 14,254
  subtests** (874 s) -- the tutorial's two (`test_tutorial_counter.py`,
  "every chapter builds", "every companion test passes": the manual's,
  task 6.1), and nothing else. The framework files this part changed are
  the materials fixture project's `model.py` and `export_fixtures.py`
  (`PressingCabin`); `test_material_document.py`, which exports the
  colour and materials fixtures again and compares them, passes in it.

**4.19 is left unticked**, the box reading "the package's Python and
browser suites green": they end with the slider's five (task 4.11, the
pilot's answer of 4.10) and the licence test that reads git's index, which
only the commit recording this part's removals and moves can satisfy.
Everything else of the group's end holds: the widget's suite green, the
counters at their recorded values, the corpus the framework's byte for
byte, the framework's suite at the tutorial's two.

**Left for the next builders**: tasks 4.10 and 4.11 (the slider, with
`tests/test_follow_the_slider.py` and `src/follow-the-slider.test.ts`);
4.18 (the Curta, the car and the Enigma on scratch copies; the deleted
`test_curta_drawing.py` was its predecessor); the lock's test waits on
`tests/waiting.py` for its project's migration; `pascaline` and `touched`
stay only for `src/flexible-rebuild.test.ts`'s molejo specs;
`tests/test_server.py`'s hand-written served document still declares
version 1 (the server serves it as bytes, no viewer reads it).

## Review of the package's own Python and browser tests (21 December 2026)

Read and run again before the commit, by the session that assigned it.

- **The widget's suite, run again**: 72 files, 1810 tests passed; both type
  checks clean. `src/names.test.ts` is among them.
- **The framework's `tests/test_machine_names.py` and
  `tests/test_material_document.py`, run again**: 41 passed, 20 subtests.
  The second exports the materials fixtures anew and compares them, so the
  new `pressing` export is the script's own.
- **The package's Python and browser suite, run again whole with this
  part's files staged** (so that `git ls-files` names them): 294 passed,
  10 skipped, 5 failed, 279 subtests, 329 s. The five are
  `tests/test_follow_the_slider.py`'s, task 4.11's. `tests/test_licence.py`
  passes, as the builder said it would once the index named the moves and
  removals. The ten skipped are the lock's five by `tests/waiting.py`, the
  four that run only with their environment variables, and the slider's
  Firefox case.
- **The framework's whole suite was not run again**; the builder's count
  stands (5084 passed, 35 skipped, the tutorial's two failing).
- **What was deleted, checked against its source**: the carriage's and the
  clearing ring's fixture projects were removed from the framework by
  `c57e8b4d`, with the mechanistic engine, and no script can write those
  fixtures again; `pascaline` and `touched` show no difference from the
  bench's head.
- **The framework's fixture project gained a class** (`PushKnob`,
  `PressingCabin` in `tests/materials_project/model.py`), written with
  `Button` and `Instruction` as the other fixture projects write them. It
  is a test's model, no interface.

Decided here, on the builder's four points for the reviewer:

1. **`reload()` starts the machine at rest.** The baseline requirement
   says what `reload()` keeps: the view ("rebuild the document while
   preserving the view"). It never promised the values of a posed machine,
   and a document that carried a machine always restarted. What keeps a
   machine across a change of its document is `manifestChanged()`, by its
   identity. No change to the delta.
2. **A blocked gesture on the panel reads "blocked after 0 digit"** and
   names no stop: the delta's text. Whether the panel should also say what
   held it is with the panel's details for the pilot (below).
3. **A refused run leaves its signal waiting**, in the viewer as in the
   framework's `Sim`: a page replaces the signal, or restores or resets,
   before time runs again. As built in both; not a ruling.
4. **In a host of 200 by 150 pixels the panel covers the whole picture.**
   The delta allows it. It goes to the pilot with the panel's other
   details, when he sees the panel.

The panel's details to show the pilot with the slider are now five: a
typed value takes the input's pace; the glyphs and the words "Snapshot",
"Restore", "stopped: ..."; Restore and Reset restart the time a refused
run stopped; a jog on an input with no range goes in stretches of one
second; and a small host is covered whole by the panel, a blocked gesture
naming no stop.

Task 4.19 stays unticked until the slider's tests (4.11) are green.

## 4.10 The slider shown to the pilot (21 December 2026)

Shown on the floor's port from an export, made on the bench, of a scratch
copy of the OpenMANIPULATOR-X project (version 17; five ranged inputs,
five instructions; its app line removed in the scratch copy so that the
viewer's own panel shows). The drag was built as a proposal over
`5592a59e`, in the widget's `viewer.ts` alone, kept as a patch in the
workspace (`workflow/ongoing/unified-simulation-model-build/slider_proposal.patch`)
and never committed; the bench's source and bundle were put back as
committed once the export was made.

What the proposal does:

- each `input` event of the thumb while a hand holds it sends one signal
  `to` where the thumb is, its duration the wall seconds since the hand's
  last move times `speed()`, never under a sixtieth of a second times the
  speed;
- from pointer down to release the frames do not write the thumb;
  released, it shows where the input stands;
- the first move after the hand takes hold, a click on the track and a
  key send one signal over the input's own pace, as a typed value.

Checked with a real pointer in a headless Chromium, software rendering:
dragged right over forty moves, the `shoulder` input read 0.43, 8.00,
14.88, 21.00, 27.22, 34.21, 40.15, 49.36, 56.25, 63.10 degrees against the
thumb's 1.71, 8.57, 15.45, 22.30, 29.18, 36.06, 42.91, 49.79, 56.67, 63.52,
and stood on the thumb (68.6883) after release; a click on the track far
from the thumb carried the input there in a fifth of a second; no error
on the page.

**The pilot's answer, 21 December 2026: "slider is great".** Task 4.11
builds this, red first.

Seen on the page and left to 4.11: the line under the input reports the
last small signal's travel ("moved 2.321025 deg"), each move of the hand
being its own signal; what a drag reports when it ends is to be the whole
travel of the drag.

## The delta's text brought in line with what was built (21 December 2026)

The three points the review of the page's second part listed, the delta
having been written before the code:

- **A control's placement check**: the requirement now says the joint is
  posed by the control's own input at the ratio its entry publishes
  (`per_unit`), with no offset, a button's by any one input; it said
  "over that coordinate", which a coordinate named by its part's path
  never appears in.
- **A frame at rest**: the scenario now says the rendered tree is not
  updated; it said the counters record no pose, and no counter counts
  poses.
- **A blocked signal's outcome**: nothing to change. The requirement "A
  request reports its outcome where it was made" already asks for
  `blocked` with the travel admitted and names no stop, which is what the
  panel shows.

## 4.11 The slider's drag, as the pilot approved it (21 December 2026)

Built to the proposal he saw (`slider_proposal.patch`, over `5592a59e`) and
to design Decision 6, "The slider", point by point.

### Red

**The pure functions** (`src/panelControls.test.ts`, four new tests): a
move of the hand is one signal `to` the thumb over the hand's wall seconds
times the speed (50 ms at ×1: 0.05 s; at ×10: 0.5 s); never under a
sixtieth of a wall second (4 ms and 0 ms: 1/60 s; at ×10: 10/60 s); a
thumb with no time of a hand goes over the input's own pace, the speed not
scaling it (the Curta's `Turn crank`, 90 over 0.5 s at ×1 and at ×10;
0.2 s where no instruction states a pace); a drag's report is its whole
travel (`completed` 3 sent from 5 of a drag taken at 0: `moved 8 mm`;
`blocked` 0 sent from 6: `blocked after 6 mm`; `cancelled` -1 sent from 7
of a drag taken at 4: `cancelled after 2 mm`; `active` and `refused` left
as they are).

**The panel** (`src/panel.test.ts`): "a drag of a slider's thumb sends
nothing and moves nothing", written around the drag's absence, is now "a
slider's thumb moved sends one signal to where it is, which the machine
carries": `Bench`'s `lift` set to 1 with no hand on the thumb lists
`active` 0.5 after 0.1 s and `completed` 1 after 0.2 s (the pace), the
thumb at 1, the row `moved 1`.

**The drag** (`src/follow-the-slider.test.ts`, written again whole, 29
tests, on the corpus's `Bench`, `Calculator` and `Soroban` at version 17;
the machine the viewer builds passed through with its `signal` logged,
the wall clock the test's own): listed below with the old tests each
replaces or why none does.

**The waiting list**: `widget/waiting.ts` held this file alone; taken off,
the list was empty and had no use, so `waiting.ts` is deleted (`rm`) with
what read it: the exclusion in `vitest.config.ts` and the exemption in
`src/names.test.ts` (which also exempted `tests/test_follow_the_slider.py`;
it is read again).

    npx --no-install vitest run src/panelControls.test.ts src/panel.test.ts src/follow-the-slider.test.ts src/names.test.ts
    × panelControls: slideSignal is not a function (3) / dragOutcome is not a function
    × panel: a slider's thumb moved ... → expected [] to deeply equal [ { input: 'lift', …(2) } ]
    × follow-the-slider (29 of 29): e.g. expected [] to deeply equal [ [ 2, 0.2 ], [ 5, 0.05 ], [ 6, 0.03 ] ];
      a frame wrote the held thumb: expected +0 to be 0.25; expected '' to be 'cancelled after 0 mm'
    × names: tests/test_follow_the_slider.py:5 "A clocked slider ...", :85-:95 `.clocked-slider`, `.clocked-value`, ...
    Tests  35 failed | 47 passed (82)

**The Python twin** (`tests/test_follow_the_slider.py`, written again,
B1 to B5) and the three Python tests written around the drag's absence,
brought back to the slider:

- `tests/test_conditional_document.py`, "the lamp chooses its colour": the
  switch set by its slider (`.panel-slider`, Playwright's `fill`, one
  `input`: one signal at the pace), where it was typed in the exact value;
- `tests/test_state_color.py`, "the panel, default, overlay and reload use
  the same glass": `powered` set by its slider, the same way;
- `tests/test_calculator_document.py`, "the inspector keeps the panel in a
  side rail": the gesture that must not move the panel's scroll is the
  slider of `operand` to 4 again (`input` and `change`), where it was a
  nudge; and "a gesture on a handle is one signal at its pace" gains the
  slider of `operand` moved to 9 with no hand on it: one signal, 0.2 s of
  machine time, the readings rising, `moved 8`.

A first run of the four files was spoiled: another session on the bench
ran `node build.mjs` at 22:19:10, mid-run, from this task's half-written
source, so the later files ran against a bundle with the drag in it. The
red was shown again on a bundle built from the committed `viewer.ts` and
`panelControls.ts` (both put back as they were at once, `cmp` checked;
the bundle `cmp` equal to that build at the end of the run):

    pytest tests/test_follow_the_slider.py (first run, on the bundle without the drag)
    B1: 0 not greater than 1.9 (the thumb went back, nothing sent); B2: 0 != 9; B3: 0 not greater than 5
    B4: viewer track: no change in [... 'input', 'pointermove#1', 'input', 'pointerup#1'] (the old slid wrote the thumb back)
    B5: 0 not greater than 1.5; lamp: Page.wait_for_function: Timeout 60000ms exceeded
    5 failed (B4's Firefox leg skipped: Playwright's Firefox absent)

    pytest (the glass, the side rail, the gesture) on the bundle without the drag
    glass: Page.wait_for_function: Timeout 30000ms exceeded; side rail: 1 != 4; gesture: 1 != 9
    3 failed

### Built

- `panelControls.ts`: `SHORTEST_MOVE_SECONDS` (1/60); `slideSignal(id, to,
  stands, took, speed, instructions)`, what a move of the thumb sends: `to`
  the thumb, over `max(took, 1/60) × speed`, or `valueSignal`'s pace where
  `took` is null; `dragOutcome(report, from, sentFrom)`, a drag signal's
  report made the drag's: its travel plus where it was sent from less
  where the hand took the thumb. Internal to the widget: no word a page,
  an app or a command writes.
- `viewer.ts`, in the panel's row: the thumb's `pointerdown` takes hold
  (the row's `held`, its `lastMove` cleared, the mount's `hold(id)`
  noting where the input stands); `pointerup`, `pointercancel`, `change`
  and the thumb's `blur` let go (`letGo(id)`); each `input` measures the
  wall seconds since the hand's last move (`performance.now()`), null for
  the first move of a hold and for a thumb no hand holds, and calls
  `slid(id, thumb, took)`; a frame writes the thumb only while no hand
  holds it, and the readout's pinned colour always. In the mount: `slid`
  sends `slideSignal` through `gestureSignal`, which now takes how its
  entries are reported, here `dragOutcome` from where the hand took the
  thumb; `letGo` writes the row from the bank at once (below); the hold's
  record is cleared when the panel is rebuilt.

**One place the built drag differs from the proposal he saw**, found red
by this task's own tests: in the proposal a thumb let go showed where the
input stands only when a later frame moved the input. A thumb let go past
a stop the input cannot pass (`Bench`'s `slide` with `lift` down: thumb at
10, input held at 6), or a key's move the machine cannot make, left the
thumb where the hand or the key put it, as nothing moved again:

    follow-the-slider.test.ts:661  a drag past a stop ... expected 10 to be 6
    generated drags, seed 1: the thumb of lift at rest: expected 0.792 to be close to 1
    (after the first fix) seed 1: the thumb of slide at rest: expected 1.962 to be close to 4.54963

Design Decision 6 says "let go, it shows where the input stands", so the
release, and the `change` that ends a key's move, write the row from the
bank at once (`letGo`). A click on the track or a key therefore puts the
thumb back where the input stands at once, and the frames carry it to
where it was put, as they carry the input; in the proposal the first frame
did the same. A test added for the key ("a key's move the machine cannot
make: its change puts the thumb back where the input stands").

Not taken from the proposal: its `if (!(duration > 0)) return`, which
sent nothing where the pace is zero (an input whose declared instruction
takes no time); a signal of zero duration is a signal like any other
(the framework's design, zero duration), and a typed value already sends
one. No test of the corpus reaches it.

### The old tests, one by one

`src/follow-the-slider.test.ts` was the drag of ADR-081 on version 8 and 14
documents, one posed request a frame, a jump drawn, every request logged
from a module (`clocked/machine`) that no longer exists.

| Old | Now |
| --- | --- |
| R1 one request a frame, posed and drawn in that frame | the request per frame deleted with "the posed request per frame"; what it also proved (the model where the machine stands at every frame; the slider and the panel not replaced) in "a steady drag at ×1 ..." and "one signal for each move and none for the release ..." |
| R2 the release asks nothing, keeps the element and its focus, no window listener | "one signal for each move and none for the release; nothing drawn, rebuilt or replaced by the hand, and nothing held on the window" |
| R3 several positions before a frame make one request, for the latest; a still thumb asks nothing | deleted: the rule is now the opposite, one signal per move ("one signal for each move ...") |
| R4 the last position asked at the release | deleted with the request per frame: each move has sent its signal already |
| R5 a press ended by pointercancel, lost capture, pointerup elsewhere; the window's blur and a hidden page end nothing | "%s lets go" for pointerup, pointercancel, the release's change and the thumb's blur; lost capture and a pointerup elsewhere are not read (a range input keeps its pointer and ends its drag with `change`); the window's blur blurs the thumb in a browser, which lets go, so its old rule is not kept |
| R6 a track press drawn from the press; a click on the track one request drawn from where the input stood | "a click on the track: one signal over the input's own pace, the model moving through every frame of it"; B3 in Chromium |
| R7, R8 the positions after a drawn jump wait for it; released or a host request during the jump | deleted with "the drawn follow": a later move replaces the jump's signal ("each signal replaces the one before it ...") |
| R9 the first position of a pinned thumb drawn | "a thumb pinned at an end with the readout truthful; its first move one signal over the input's pace" |
| R10 a stop holds the model and the reading while the thumb stays under the pointer, reported once | "a drag past a stop: the model and the readout at the stop, the thumb under the hand, the drag reported blocked after its travel"; "reported once" is not kept: each signal of the drag reports when it ends, the last as the drag's whole travel |
| R11 a refused position (too many crossings) leaves the last admitted, reported once | deleted: no run is refused for being long (the framework's ruling 20); a run the machine refuses is reported across the panel (`panel.test.ts`) |
| R12 back and forth across a commit fires it at each crossing | "back and forth across a commit fires it at each crossing" (`Bench`'s `lifts`, 2) |
| R13 a whole-number input asked and posed whole at every frame | "a whole-number input: the thumb in whole steps and each signal to a whole number; the input glides through the fractions between ..." (ruling 19); B2 in Chromium |
| R14 a scaled input asked in design units | "a scaled input: the thumb and its signals speak design units, the bank holds the native value" (`Soroban`'s `earth_1` at scale 2) |
| R15 a drawing running at the press writes the field and not the held thumb | "taken while another signal carries the input: the frames write the readout and not the thumb, and the first move replaces that signal" |
| R16 fifteen doors end the press first | deleted: nothing is pending to be asked; a host's signal on the input replaces the drag's ("a host's signal on the dragged input replaces the drag's, which is reported cancelled at the row"), the panel's Reset ends it (V1 below) |
| R17 no press while the clock plays; paused, followed | deleted with the clock transport; "a drag while the page has stopped the machine's time sends its signals, which wait" |
| R18 a key, an input with no press, a typed value and a nudge as on the base; a change after a release | "a key, and a value set with no hand on the thumb: one signal each over the input's own pace, as a typed value"; "the first move of a hold after a release is measured from nothing"; the nudge and the typed value in `panel.test.ts` |
| R19 a followed frame: one draw, one named update, no rebuild | "one signal for each move ...": nothing drawn in the hand's task, the panel not rebuilt; the frame's cost is the runtime's counters' |
| R20 a second pointer ignored, another slider takes the press over, a right button no press | "a drag on two inputs: each thumb measured by its own hand, and the thumb the hand left no longer held"; the pointer's id and button are not read (a thumb moves only for the browser's own drag) |
| O1 an on-demand mount presents no slider | deleted: on demand is held by `draw-on-change.test.ts` and `tests/test_widget_e2e.py` |
| V1 the panel's Reset during a drag | "the panel's Reset during a drag ends its signal, cancelled, and the machine stands reset" |
| V2 a click on the track that starts no drawing | deleted with the drawing |
| V3 the speed ends no press | "the speed the ladder sets in the middle of a drag takes the next move, and ends no hold" |
| V4 a drag begun during a drawing reports its travel from that drawing's end | "the outcome reported when the drag ends is its whole travel, from where the input stood when the hand took the thumb" |
| V5 a thumb pinned by what the model shows, not a bank a drawing has yet to reach | deleted: the model is the bank at every frame |
| V6, V9 a republish or dispose during a drag leaves no listener on the window | deleted: the drag puts no listener on the window ("... nothing held on the window") |
| V7 a key in the task of a release is a request | "a key, and a value set with no hand on the thumb ..." |
| V8 another pointer's movement and lost capture leave the press | deleted: neither is read |
| G1 200 generated sequences, every drag asked what its hand did | "40 seeded sequences of 30 steps: every move one signal to the thumb over its hand's time, the model the bank at every frame, the panel the bank at rest": 212 held moves, 352 free, 172 host signals, 745 frames checked |

New, from the design's paragraph: one signal per move at ×1 and at ×10
with the test's clock; the sixtieth of a wall second; the thumb not
written while held and written again once released; the first move after
taking hold, a click on the track and a key each over the input's pace;
a drag's signal replacing the one before it; the drag's outcome its whole
travel; a drag on a narrow host (200 by 150); a field being edited left
alone while the drag's signal moves its input.

`tests/test_follow_the_slider.py`: B1 (a float input with a commit) now
asserts the input behind the thumb and never more than three moves
behind it, its readout, `count` the whole millimetres crossed, the input
monotone, standing at the thumb once held still, still afterwards but for
the clock, the drag's whole travel at the release (`moved 2 mm`), the
slider and the panel not replaced and the focus kept (it asserted the bank
equal to the thumb at every step: the request per frame); B2 (a whole
number) the thumb whole at every frame, the input monotone and standing
whole at 9, `moved 9` (it asserted the bank whole at every frame:
ruling 19 has the input glide through fractions); B3 (a track press held)
the thumb held at the press point while the input glides over the pace,
from below it, monotone, more than two values, to it (it asserted the bank
at the press from the first frame: the drawn jump); B4 reads the order the
drag reads -- the hold before the first `input`, the release after the
last, a `change` after it (it read `pointermove` against `input`, which
the drag does not read); B5 touch: the input behind the thumb and at it
after the release, a tap gliding from where the input stood.

### Green

    npx --no-install vitest run src/panelControls.test.ts src/panel.test.ts src/follow-the-slider.test.ts src/names.test.ts
    Tests  83 passed (follow-the-slider 30 with the key's test added, panelControls 30, panel 21, names 2)

    pytest tests/test_follow_the_slider.py tests/test_conditional_document.py tests/test_state_color.py tests/test_calculator_document.py
    (the bundle built by `node build.mjs` after the last source change, `cmp` equal at the end)
    5 + 25 passed, 1 skipped (B4's Firefox leg), 26 subtests
    (B1 and B3 first failed on the test's own `assert_still`, which compared the bank with its
    `time`, which runs every frame; it now compares the bank without the clock and asserts the
    clock ran)

Printed by B1 to B3 in Chromium (SwiftShader): B1 (thumb, input) per step
(0.125, 0.0417), (0.25, 0.198), (0.375, 0.375), (0.5, 0.5) ... (1, 0.969),
(1.125, 1.125) ... (2, 1.99975); B2 (1, 0.25), (2, 1.25), (3, 2.50) ...
(9, 8.50), standing at 9 once released; B3 pressed at 8, the input 0.66,
1.33, 2.00 ... 7.996, 8 over twelve frames; the calculator's slider to 9:
0.200 s of machine time over 12 frames.

The tests that asserted a drag sends nothing, by name: `src/panel.test.ts`
"a drag of a slider's thumb sends nothing and moves nothing" (rewritten,
above); `src/panelControls.test.ts` had none (four tests added); the
Python tests typed or nudged in its place are the three named above. The
manual's test (`src/documentation.test.ts`) says nothing of the drag.
`CHANGELOG.md`'s entry of this change listed the panel's signals without
the slider; "a dragged slider at each move of the hand, over the time the
hand took" added to that list, in place.

### 4.19, the slider's part

- The widget's whole suite: **73 files, 1844 tests passed**; no
  `onTaskUpdate` timeout this run. Both type checks clean. The corpus `cmp`
  equal to the framework's; `runtime/machine-corpus.test.ts` 56 and
  `runtime/counters.test.ts` 28 passed, the runtime untouched, so the
  counters equal their recorded values.
- The package's Python files changed here, run by name: all pass (above).
  **The package's whole Python suite was not run by this task.** Known
  without running it: `tests/test_licence.py` reads `git ls-files`, and the
  index still names `widget/waiting.ts`, deleted here, until the commit
  records it.

## Review of the slider's drag (21 December 2026)

Read and run again before the commit, by the session that assigned it.

- **The widget's suite, run again**: 73 files, 1844 tests passed; both
  type checks clean.
- **The package's Python and browser suite, run again whole**, the bundle
  built from this source and this part's files staged: 299 passed, 10
  skipped, none failed (353 s). The ten skipped are the lock's five by
  `tests/waiting.py`, the four that run only with their environment
  variables and the slider's Firefox case. The group's end (4.19) holds:
  the builder's tick stands.
- **The code**: what a move of the hand sends and what a drag reports are
  two pure functions beside the nudge's and the jog's (`slideSignal`,
  `dragOutcome`), with their unit tests; the thumb's listeners take hold
  at pointer down and let go at pointer up, cancel, `change` and blur; a
  frame does not write a held thumb. Nothing a page, an app or a command
  writes was added.
- **The bundle rebuilt mid-run was not another session's doing.** No
  other run of this work was on the bench then. The package makes its own
  bundle current before the report, the development server, the capture
  and packaging hand it out (`machinome/viewer/web/currency.py`): a Python
  test that goes through one of those exits rebuilt it from the source as
  it stood, half-written. The builder showed the red again on a bundle of
  the committed source, which is what counts. For the next builders: a
  Python run on a tree whose widget source is newer than its bundle
  rebuilds the bundle.

Two differences from the page the pilot saw, both within what the design
states and told to him:

1. **Released, the thumb shows at once where the input stands.** On the
   page a released thumb moved only when a later frame moved the input, so
   past a stop it stayed where the hand left it. Decision 6 says "let go,
   it shows where the input stands".
2. **An input whose declared pace is zero is sent a signal of no
   duration**, as a typed value sends it; the proposal sent nothing there.

## 4.18, the Curta in a real page (22 December 2026)

Not on a scratch copy: on the Curta project's own worktree
`unified-model`, as the first steps of its migration, which the pilot
cleared on 21 December 2026 ("you can start curta"). The project's
record is its change `make-the-three-curtas-one` (its `evidence.md`,
groups 1 to 4, project commit `923a8a1`); the framework was at
`5494b868`.

- **The engine's counters, the spike's sequence as signals and runs**
  (973 set on three slides, two revolutions in 240 signals of three
  degrees, a run each): 243 requests, 238 events, 243 poses, 76,320
  relations examined, 57,357 `next_event` calls, 173,533 level
  evaluations, 11,456 bound evaluations, the registers 1946 and 2. Every
  one equals the figure recorded for the Curta before the one model. A
  run of one three-degree signal takes 40 ms in Python in the median
  (41 ms recorded).
- **The page** (the bench's build of the model `curta`, version 17: 25
  inputs, 52 remembered values, 160 committing relations, 39 bounds;
  headless Chromium, software rendering): 120 signals of three degrees,
  one a frame, each answered `completed`; a frame's run 11.9 ms in the
  median (7.7 to 25.7), against 19 ms recorded in November; the page's
  bank equal to Python's at every settled point (77 values), the
  registers 973 and 1, then 1946 and 2.
- **A finding: the machine's time ran slow on a slow host.** `Turn crank`
  (six machine seconds) at speed 1 took 23.35 s of wall time over 90
  drawn frames, against 6.5 s in November: this host draws the Curta
  about four times a second, and a frame advanced the clock by at most
  four sixtieths of a second. Taken up as task 4.20 (the cap is half a
  wall second; design, decision 2; the delta's new scenario "A slow host
  keeps the wall's pace").
- The Curta's own panel does not show on the page until the project
  rewrites it (its group 7): the viewer shows its notice in the app's
  place and the machine runs.

The car's frame and the Enigma's key press follow with their own
migrations, cleared by the pilot on 22 December 2026 ("After Curta you
can proceed to Enigma and the Car.").

## A blocked signal says what stopped it: ruled (22 December 2026)

Put to the pilot on 22 December 2026 as the one open point of the
Curta's plan and as this package's own gap (the review of the page's
second part: the panel says "blocked after 0 digit" where it said "held
by knob.travel"): a page's signal answered `{input, status, admitted}`
and no stop, while a test reads the stops from `sim.run`. The two
choices: add the stops to each entry of a page's answer, in the words a
test reads; or leave the interface and have each app work the stopping
part out again from the bank. **His answer: "add the stops".** The
framework's ruling 21; this change's proposal, the requirements "A host
operates the machine of every document" (the entry's `stops`) and "A
request reports its outcome where it was made" (the panel names the
coordinate), a new scenario, and task 4.21.

## 4.20 A slow host keeps the wall's pace (22 December 2026)

### Red

**The pure function** (`src/runtime/clock.test.ts`): "CAPS a stall at
four frames' worth of the current speed", which pinned the old cap
(`clockCap(1)` equal to `4 * 1 * CLOCK_FRAME_BUDGET`, `clockCap(3600)`
equal to 240), is now "CAPS a stall at half a second of wall time at the
current speed": `clockCap(1)` 0.5, `clockCap(10)` 5, a stall of ten
seconds advancing 0.5 at speed 1 and 5 at speed 10, `clockCap(3600)` 1800,
a sixtieth at ×3600 still 60. New, "runs each frame of a host drawing four
frames a second in full": a quarter second of wall time is a quarter
second of the machine's, twenty-four of them six seconds, half a second
in full.

**The mount** (`src/machine-handle.test.ts`, the real `mount()` with the
frame loop driven by the test's timestamps): "caps a stalled frame at what
clockAdvance allows, the rest lost", which read `clockCap(1)` and so held
whatever the cap was, now states its figure: "caps a stall of ten seconds
at half a second at speed 1, the rest lost" (and still equals
`clockCap(1)`). New: "caps a stall of ten seconds at five seconds at speed
10, the rest lost"; "ends a signal of six seconds six seconds of wall time
after it was sent, at four frames a second" (`Counter`'s crank by 360 over
6 s: each of 23 frames of 250 ms runs the clock by 0.25, the signal still
on its way, the 24th answers `completed` 360, 6000 ms of wall time and 6
machine seconds after it was sent); and "fires the events of half a second
in one frame as in thirty-two" (the crank by 3700 over 0.5 s, one frame of
500 ms on one mount, 32 frames of 15.625 ms on another: the same bank,
`{crank: 3700, tens: 1, units: 0, time: 0.5}`, and the same answer).

    npx --no-install vitest run src/runtime/clock.test.ts src/machine-handle.test.ts
    × clock: runs each frame of a host drawing four frames a second in full
      → expected 0.06666666666666667 to be 0.25
    × clock: CAPS a stall at half a second ... → expected 0.06666666666666667 to be 0.5
    × handle: caps a stall of ten seconds at half a second at speed 1 → expected 0.06666666666666667 to be 0.5
    × handle: ... at five seconds at speed 10 → expected 0.6666666666666666 to be 5
    × handle: ends a signal of six seconds ... → expected [ 0.06666666666666667, …(22) ] to deeply equal [ Array(23) ]
    × handle: fires the events of half a second in one frame as in thirty-two
      → expected { crank: 3700, tens: 1, …(2) } to deeply equal { crank: 493.3333333333333, …(3) }
    Tests  6 failed | 24 passed (30)

### Built

`src/runtime/clock.ts`: `clockCap(speed)` is half a second of wall time at
the current speed; `CLOCK_FRAME_BUDGET` and the `frameBudget` parameters,
read by nothing else, are gone. The file's comment says what the cap is
for: a stall (a hidden tab, a blocked thread), not a slow host, a long
frame being one run whose events are fired in order. Nothing a page, an
app or a document writes changed.

### The tests that read the cap

The widget: the two above, by name; no other widget test pinned four
frames' worth (`draw-on-change.test.ts` sums `clockAdvance` over frames
of 16 ms, inside either cap). The package's Python and browser tests:
none reads the cap or a lost stall (searched `tests/` for the figure, for
`stall`, `cap` and for the page's clock: `test_widget_e2e.py` lets one
frame of 16 ms through, inside either cap), so none was changed.

### Green

    npx --no-install vitest run src/runtime/clock.test.ts src/machine-handle.test.ts
    Tests  30 passed (30)
    npx --no-install vitest run      (the widget's suite)
    Test Files  73 passed (73)
    Tests  1848 passed (1848)        (1844 before, and the four new)

The corpus replay (`src/runtime/machine-corpus.test.ts`) and the counters
(`src/runtime/counters.test.ts`) passed unchanged: a frame at rest adds
time and does nothing else, whatever its length.

## 4.21 A blocked signal says what stopped it (22 December 2026)

### Red

**The handle** (`src/machine-handle.test.ts`, the real `mount()`), a new
group "a blocked signal says what stopped it", five tests: `Bench`'s slide
by 30 after the lift, on a stopped machine, answers `blocked` 20 with
`stops` equal to what `run(1)` reports for it (and that run equal to the
corpus's `Bench` request 3: `seat.travel`, high, 20); the same signal on a
machine whose frames run it answers the same stop (`seat.travel`, high,
bound 20, value 20, `signals: {slide: 20}`); a named signal of two inputs
on `Soroban` (`earth_2` to 2.5, `earth_9` to 4) answers `earth_2`
`completed` with `[]` and `earth_9` `blocked` with the run's one stop
(`Column 9.earth_beads-3.travel`, the corpus's request 2); `Product`'s
`Both`, whose one stop halts `a` and `b` together, lists that stop in
both entries; each promise holds its own copy of a stop, not the run
record's object. The completed and cancelled entries the file already
pinned answer `stops: []` (below).

**The panel** (`src/panel.test.ts`): "a nudge a declared stop blocks is
reported with its travel and the coordinate that stopped it" (`Bench`,
slide nudged by 30: `blocked after 20 mm, held by seat.travel (high
20)`). **The part's label** (`src/partSurface.test.ts`): "names the
coordinate that stopped a blocked gesture". **The formatter**
(`src/panelControls.test.ts`): a signal of two inputs names the stop of
the blocked one.

**The API** (`src/version.test.ts`): "declares the stops of a blocked
signal as API 37" (36's test now "36 or later"); `tests/test_bundle.py`
expecting 37.

    npx --no-install vitest run src/machine-handle.test.ts src/panel.test.ts src/panelControls.test.ts src/partSurface.test.ts src/version.test.ts
    × handle: answers a signal a declared stop blocks with that stop, as run(seconds) reports it
      → expected [ { input: 'slide', …(2) } ] to deeply equal [ { input: 'slide', …(3) } ]
    × handle: answers the stop on a machine whose frames run it → expected undefined to match object [ { coordinate: 'seat.travel', …(4) } ]
    × handle: lists each input's own stops ... → expected [ { input: 'earth_2', …(2) }, …(1) ] to deeply equal [ { input: 'earth_2', …(3) }, …(1) ]
    × handle: lists a stop that halted two inputs ... → expected [ undefined, undefined ] to deeply equal [ [ { …(6) } ], [ { …(6) } ] ]
    × handle: gives each promise its own copy → Cannot read properties of undefined (reading '0')
    × handle: four tests pinning completed or cancelled entries → expected [ { input: 'crank', …(2) } ] to deeply equal [ { input: 'crank', …(3) } ]
    × panel: a nudge a declared stop blocks ... → expected 'blocked after 20 mm' to be 'blocked after 20 mm, held by seat.tra…'
    × part label: names the coordinate ... → expected 'blocked after 0 digit' to be 'blocked after 0 digit, held by knob.t…'
    × panelControls: three (below)
    × version: declares the stops of a blocked signal as API 37 → expected 36 to be 37
    Tests  16 failed | 115 passed (131)
    pytest tests/test_bundle.py → AssertionError: 36 != 37   (1 failed, 10 passed)
    pytest packages/machinome tests/test_docs_structure.py -k test_the_viewer_facts_are_the_widget_s
      → AssertionError: '36' != '37'   (before `conf.py` was changed)

### Built

- `src/viewer.ts`: what a page's signal answers is `Outcome`, the run's
  entry and `stops` (the runtime's `Stop` records); the run's own record
  (`run(seconds)`, the corpus) is unchanged. When a run ends a signal
  `blocked`, the viewer answers its promise with every stop of that run
  whose `signals` names the input (a stop names there the inputs it
  halted), each copied; `completed` and `cancelled` entries answer `[]`.
- The panel's report (`reportOf`) carries the entries' stops; a blocked
  report reads `blocked after <travel>, held by <coordinate> (<side>
  <bound>)` (`panelControls.ts` `ended`, and `runControls.ts`
  `formatOutcome` for the part's label, through one `heldBy`). For a
  signal of several inputs each entry names its own.
- `package.json` `machinomeViewerApi` 37, the bundle rebuilt (`node
  build.mjs`); the framework's `docs/conf.py` `source_viewer_api = '37'`,
  its test `test_the_viewer_facts_are_the_widget_s` passed.
  `CHANGELOG.md`, "Unreleased", the one machine's entry in place: each
  entry `{input, status, admitted, stops}`, `stops` the stops that halted
  a blocked one; Viewer API 37.

### Tests brought to the rule

The widget, each because an entry now carries `stops` (`[]` where it did
not end blocked) or a blocked report now names the coordinate:

- `src/machine-handle.test.ts`: "resolves when the signal has ended,
  `completed` with its travel", "on a stopped machine, answers the
  replaced signal `cancelled` at once", "on a running machine, answers the
  first of two signals sent between two frames at once", "answers a signal
  a frame's run listed, when replaced, ...", and 4.20's "ends a signal of
  six seconds ...": `stops: []` added.
- `src/machine-change.test.ts` "M1: a named signal of an instruction
  notifies while it moves its input" and "M9: the signal ends cancelled
  where its input stands, and stays there"; `src/draw-on-change.test.ts`
  "a named signal sent after sixty frames at rest ends on the frame its
  duration is reached" and "M7: a signal that moves nothing draws
  nothing, ..."; `src/develop.test.ts` "keeps the bank, the clock and a
  signal on its way when the identity is the same": `stops: []` added.
- `src/follow-the-slider.test.ts` "a key's move the machine cannot make:
  ..." (`blocked after 0 mm, held by seat.travel (high 0)`) and "a drag
  past a stop: ..." (`blocked after 6 mm, held by seat.travel (high 6)`).
- `src/panelControls.test.ts` "reports a press WHERE IT WAS MADE, ..."
  and "reports the STOPS that truncated a request, at the control that
  made it" (now "... that blocked a signal ..."): both pinned the old
  request's report, a `completed` request with stops read "held by
  knob.travel (low 0)" or "moved 12 deg, held by ...". On the one model
  only a blocked entry has stops: they are `blocked` with the run's
  `Stop` records, reading "blocked after 0 digit, held by knob.travel
  (low 0)" and "blocked after 12 deg, held by knob.travel (high 0)".

The package's Python and browser tests: `tests/test_calculator_document.py`
reads the panel's blocked report, now `blocked after 0 digit, held by
knob.travel (high 0)`; the API figure 36 to 37 in
`tests/test_bundle.py`, `tests/test_calculator_document.py` (two),
`tests/test_regulator_document.py`, `tests/test_asset_load_order.py`
(two), `tests/test_documentation.py` (two) and `tests/test_widget_e2e.py`.
The tests that read a run's `signals` (`test_pose_admission.py`,
`test_widget_e2e.py`, `test_lock_document.py`, `test_conditional_document.py`)
read the run's record, which carries no `stops` per signal, and stand.

### Green

    npx --no-install vitest run      (the widget's suite)
    Test Files  73 passed (73)
    Tests  1856 passed (1856)        (1848 after 4.20, and the eight new)
    tsc --noEmit; tsc --noEmit -p tsconfig.app.json: clean
    cmp packages/machinome/tests/machine-corpus.json widget/src/machine-corpus.json: equal;
    machine-corpus.test.ts 56 passed, counters.test.ts 28 passed, unchanged
    pytest tests/test_bundle.py tests/test_documentation.py tests/test_asset_load_order.py
           tests/test_regulator_document.py tests/test_calculator_document.py: 49 passed
    pytest tests/test_widget_e2e.py: 63 passed

### Not done, and why

- **`usePlayer`'s promise.** The assignment and the task ask that its
  promise answer the same entries. The model-app delta this change
  ratified ("An app plays the machine's instructions") says a play's
  promise resolves to `'ended'` or `'stopped'`, a landing, a halt and a
  take-over "SHALL NOT be told apart", and the user-documentation delta
  says the same; `app/app.test.tsx` Q1 to Q8 pin it. Answering entries
  there would change what an app writes against the ratified text, so
  `usePlayer` is unchanged. An app reads a stop from the handle's own
  promise, `useViewer().machine().signal(name)`, whose entries carry
  `stops`.
- **The manual's entry.** `src/documentation.test.ts` reads the
  framework's manual (`packages/machinome/docs/reference/viewer/`); an
  entry for the entry's `stops` there is a file outside this package
  that this assignment did not name, so neither the test's entry nor the
  manual's line was written. `machine.rst` still says "one ``{input,
  status, admitted}`` per input it moved".
- **The delta's figure.** The viewer-package delta, "The viewer declares
  its API version", still says "The declared version SHALL be 36".

4.21 is left unticked for these.

## Review of 4.20 and 4.21 (22 December 2026)

Read and run again before the commit, by the session that assigned them.

- **The widget's suite, run again**: 73 files, 1856 tests passed; both
  type checks clean; the bundle built (API 37).
- **The package's Python and browser suite, run again whole**: 299
  passed, 10 skipped, none failed (336 s).
- **The framework's manual and names tests**
  (`tests/test_docs_structure.py`, `tests/test_machine_names.py`): 54
  passed.
- **4.20 stands ticked.** A frame of half a second fires the same events
  as the same half second in thirty-two frames, bank and answer equal:
  the builder's own check, which is what makes a longer frame safe.
- **4.21 is ticked by this review**, after the three things the builder
  rightly left:
  - `usePlayer()` is NOT changed. The task's first wording asked that
    its promise carry the stops; that was this session's mistake. The
    hook is ratified to answer `'ended'` or `'stopped'`, a halt and a
    landing not told apart, and the pilot's ruling ("add the stops") was
    on what `machine().signal(...)` answers. The task's text is
    corrected.
  - The delta's requirement on the API version said 36; it says 37 and
    what each of the two numbers added.
  - The manual's line on `MachineHandle.signal`
    (`packages/machinome/docs/reference/viewer/machine.rst`) said
    `{input, status, admitted}`; it names `stops` and what it holds. No
    entry was added to the manual's test: the entry's type is no
    interface of the handle.

## 4.22 Stopped after the third step: a machine green for two steps turns red again

On the bench at `f78f08e5`. Steps 1 to 3 of the four are in the tree; the
fourth is not. The assignment stops the work where a step turns a passing
case red, and the third does: `TwinLevers`. What follows of the fourth step
was measured with the edit applied in memory to the bench's own sources (a
vitest configuration outside the bench whose `load` answers the edited
file). The box is not ticked.

### Red

The framework's `tests/machine-corpus.json` copied over
`src/machine-corpus.json` with `cp`; `cmp` equal, SHA-256
`93c0fa805dc055d67e014ebcca512abe67a0f10674592aad2270179d12cad1d1`.

    npx --no-install vitest run src/runtime/machine-corpus.test.ts
    Tests  18 failed | 52 passed (70)

Five of the 18 are the pins of the old file and the replay's own count. The
other 13 are new machines; the 44 old ones pass.

| machine | what the runtime answered |
| --- | --- |
| `LiftedLever` | `JointRangeError`: `slide.travel` ends at 3.9075, its bound 3.9074999999999998 |
| `PairedLevers` | `JointRangeError`: `back.travel` ends at 3.9075, its bound 3.9074999999999993 |
| `SeatedByTwo` | nothing admitted: its stop at 0 s for 0.6499999999999999 |
| `SummedSlide` | `JointRangeError`: `slide.travel` ends at 7.2652, its bound 7.265199999999999 |
| `HalfwayLevers` | `JointRangeError`: `two.travel` ends at 3.2, its bound 3.1999999999999997 |
| `TwinLevers` | `JointRangeError`: `one.travel` ends at 3.9075, its bound 3.9074999999999998 |
| `LateLevers` | one stop for two |
| `LeverAndFree` | the free sleeve at 3.099999999999999 for 3.1 |
| `SummedLevers` | `JointRangeError`: `two.travel` ends at 1.6500000000000004, its bound 1.6500000000000001 |
| `LeadingLevers` | `JointRangeError`: `two.travel` ends at 1.35, its bound 1.3499999999999999 |
| `RestingLevers` | `JointRangeError`: `two.travel` ends at 1.0547118733938987e-15, its bound 0 |
| `LiftBesideTwo` | `JointRangeError`: `one.travel` ends at 8.1, its bound 8.099999999999998 |
| `Latches` | one stop for two |

**`Seated` is the fourteenth and passes on the old runtime.** The framework
records that an engine without the halfway reading admits nothing there. It
does, where the play's kink is solved at 0.39 of the path: 0.39 * 5 reads the
bound 8.9e-16 above its limit. The runtime solves it at 0.38999999999999996,
which reads the limit exactly. See "The order of the kinks" below.

So two of the changes had no red in the corpus, and a new
`src/runtime/stops.test.ts` (17 tests, on the corpus's documents, values by
hand) gives them one, seen with step 1 in the tree:

- the halfway reading for one signal: `Seated` sent to
  1.9500000000000002, 2.5 and 3 degrees, each way, six failed with nothing
  admitted; to 5 and 10 it passed, as in the corpus;
- two stops in one input told apart by their landings: the corpus publishes
  its bounds sorted by coordinate, so in `PairedLevers` the nearer is always
  read first and step 1 alone puts it right. With the two bounds exchanged
  in the document: `JointRangeError`, `front.travel` ending at
  3.9074999999999998, its bound 3.9074999999999993.

The pins of the copied file: `machine-corpus.test.ts` (411,426 bytes, md5
`15347aa1f1fa01b9aeb17c8cc5ac45c8`, 58 machines, 302 steps, 2,740 recorded
numbers) and `document.test.ts` (61 bounds for 37).

### The steps

| after | machines of the corpus still failing |
| --- | --- |
| 1, a landing short of the end is a stop | `LiftedLever` (its end 1.3000000000000003 for 1.3), `SeatedByTwo`, `HalfwayLevers`, `LateLevers`, `LeverAndFree`, `SummedLevers`, `LeadingLevers`, `RestingLevers`, `LiftBesideTwo`, `Latches` |
| 2, a flat bound stops where it rises | the same without `SeatedByTwo`; `Seated`'s six tests pass |
| 3, stops in one input by landing, no name past its end at a fraction of 1 | `HalfwayLevers`, **`TwinLevers`**, `LateLevers`, `LeverAndFree`, `SummedLevers`, `LeadingLevers`, `RestingLevers`, `LiftBesideTwo`, `Latches`; the exchanged pair passes |

**`TwinLevers`, green after steps 1 and 2 and red after 3.** Two levers sent
from -4.9425 to 3.9075, each bound 3.9074999999999998. The first lever's stop
is a fraction of 1. Before step 3 the second lever was put at
`-4.9425 + 8.85 * 1`, which rounds to 3.9074999999999998, its own bound, by
accident. Step 3 puts it at its end, 3.9075, and only the fourth step holds
it to its own landing.

The framework's engine did the same. Its first and third steps were one
commit, so it never stood between them; its engine at `94a4dd26`, which has
the three steps and not the fourth, run over the same scripts, fails on
these nine machines and no other, each at the step of the script where the
runtime does, `TwinLevers` with `JointRangeError`.

### The tree as it stands

    npx --no-install vitest run
    Test Files  1 failed | 73 passed (74)
    Tests  11 failed | 1883 passed (1894)

the nine machines and the replay's two closing counts. `counters.test.ts`
28 passed. Both type checks clean.

### The fourth step, in memory

`halted` (`path.ts`), `exceeded` and `drawnBack` (`bounds.ts`), called by
`clipPiece`, as `_halted`, `_exceeded` and `_drawn_back`. The nearer of two
places is chosen by a comparison and not by `Math.min`, which answers -0 for
0 and -0 where the framework's `min` keeps the first.

- The corpus: 58 machines, 302 steps, 2,740 numbers, bit for bit. The whole
  suite: 74 files, 1,894 tests passed. Its types are clean.
- 1,396 random machines on the framework's engine and on the runtime (two
  levers half way and at any tenth, one unit short of their ends, one beside
  a free signal, a slide shared at the sum, the lead, the lag and a sum flat
  up to a kink, one beside two others; each way, from 0 s and from two
  decimals, some run in two parts): every counter equal; every status,
  place, instant and stop equal but the sign of a zero in 4 (below). The
  tree as it stands answers 183 of the 1,396 otherwise, those 4 included.

### The counters

The corpus's scripts counted on both. With the fourth step, 55 of 58
machines are equal in every counter the two share. `Register` and
`Calculator` differ by two locator calls each, the difference recorded in
1.1. `Seated` costs 18 bound evaluations for 14.

**The order of the kinks.** `kinkLevels` (`src/expressions.ts`) says it lists
an expression's kinks in its own postorder, and walks the last operand first;
the framework's `postorder` walks the first operand first. A kink nested in
another is still cut first, so each is solved; but two beside each other are
cut in the other order, and the second is solved on a shorter stretch, a
rounding away. With the operands pushed last first, in memory: `Seated` 14
for 14 and 56 machines of 58 equal. On 1,500 random paths of a bound with two
ramps, for one signal and for two, no answer differs either way; the bound
evaluations differ in 110 as the file is and in none with the order
corrected. The whole suite passes with it. Not changed: the task does not
name the file.

**A zero's sign.** A bound the document publishes as -0.0 is read as 0
(`document.ts`, `String(bound.bound)`), so a stop there reports a bound of 0
where the framework's reports -0.0. No machine of the corpus has one. Found
by the count above and not changed.

## 4.22 The order of the kinks and the fourth step

On the tree the section above left, still uncommitted at `f78f08e5`. The
nine machines it leaves red were decided to be expected, and both edits it
measured in memory to go in: the order of the kinks first, then the fourth
step.

### The order of the kinks: red

Two tests, on the tree as found:

    npx --no-install vitest run src/expressions.test.ts src/runtime/counters.test.ts
    Tests  2 failed | 115 passed (117)

- `expressions.test.ts`, "reports two kinks beside each other in the order
  written": of `4 max(0, lever - 1) + 4 max(0, lever - 3)`, `kinkLevels`
  lists the second first (`expected [ 59, 97 ] to deeply equal [ 97, 59 ]`,
  the ids of the two operands).
- `counters.test.ts`, "the bound of `Seated` is read as often": `expected
  18 to be 14`. 14 is what the framework's engine counts over the same
  script, counted again here.

### The order of the kinks: built

`kinkLevels` (`src/expressions.ts`) pushes an expression's operands last
first, as `expression_graph.postorder` does with `reversed(node.children)`,
so the first is walked first. Both tests pass. `Seated`'s kinks on the way
to 5 degrees are cut at 0.39 and 0.78, where the framework cuts them, for
0.38999999999999996 and 0.78 before. The corpus: the same nine machines
red and no other.

### The fourth step: red

`machine-corpus.test.ts` with the kinks in order and without the step, 11
failed: the replay's two closing counts and

| machine | what the runtime answered |
| --- | --- |
| `HalfwayLevers` | `two.travel` ends at 3.2, its bound 3.1999999999999997 |
| `TwinLevers` | `two.travel` ends at 3.9075, its bound 3.9074999999999998 |
| `LateLevers` | one stop for two |
| `LeverAndFree` | the free sleeve at 3.099999999999999 for 3.1 |
| `SummedLevers` | `two.travel` ends at 1.6500000000000004, its bound 1.6500000000000001 |
| `LeadingLevers` | `two.travel` ends at 1.35, its bound 1.3499999999999999 |
| `RestingLevers` | `two.travel` ends at 1.0547118733938987e-15, its bound 0 |
| `LiftBesideTwo` | `two.travel` ends at 5.7, its bound 5.699999999999999 |
| `Latches` | one stop for two |

### The fourth step: built

| the runtime | the framework's `executor.py` |
| --- | --- |
| `halted` (`path.ts`) | `_halted` |
| `exceeded` (`bounds.ts`) | `_exceeded` |
| `drawnBack` (`bounds.ts`) | `_drawn_back`, with `Bounded.straight` read where it is asked |
| the end of `clipPiece` (`machine.ts`) | the end of `Machine._clip_piece` |

All 58 machines of the corpus replay, 302 steps and 2,740 numbers, bit for
bit; the file is the framework's (`cmp`, SHA-256 `93c0fa80...`).

**Which test holds which part.** Eleven changes were made to the step in
memory, one at a time, and `stops.test.ts`, the replay and the counters run
on each. The corpus sees eight. The three it did not see:

- a level that is not straight in the inputs that move it, where the input
  landed in itself is not left standing: now held by two tests added to
  `stops.test.ts`, "a level flat in an input past a kink", the framework's
  `test_an_input_a_level_is_flat_in_is_not_carried_back_along_it` on the
  document of `SummedLevers` with its second slide, rests and bounds
  changed. Written after the step was in; run on the sources without it,
  both fail (`two.travel` ends at 0.44999999999999996, its bound
  0.44999999999999984; -1.4000000000000001 and -1.4000000000000004);
- the same for a level that jumps, which no test of the runtime holds;
- asking the levels already met whether they are exceeded, which changes no
  answer in these tests.

### The counters

The corpus's own scripts counted on both engines, in the twelve counters
the two share: 56 machines of 58 equal in every one. The other two:

| machine | `nextEvent` calls | level evaluations | solves |
| --- | --- | --- | --- |
| `Register` | 18 for 20 | 122 for 132 | 18 for 20 |
| `Calculator` | 43 for 45 | 292 for 302 | 43 for 45 |

It is the difference 1.1 found on `Register`: one call, five evaluations
and one solve for each run that moves `operand` alone, whose level the
stroke does not move and the document does not publish. Each script has two
such runs.

### Both engines on machines the corpus does not have

With new seeds, and both edits in the tree:

- 1,427 machines whose stops meet at one instant (the eight families of the
  section above): every counter equal, and every answer but one, a bound
  published as -0.0 and read as 0, the difference recorded above;
- 1,500 paths of a bound with two ramps, for one signal and for two: no
  answer and no count of bound evaluations differs.

### Green

    npx --no-install vitest run
    Test Files  74 passed (74)
    Tests  1898 passed (1898)

1,894 and the four new. `tsc --noEmit` and `tsc --noEmit -p
tsconfig.app.json` clean. The bundle in `dist/` was not rebuilt: the
sources are newer than it.

## Review of task 4.22 (23 December 2026)

By the session that ordered the work, on the two builders' uncommitted
tree. The first builder stopped after the third step, as it was told to
when a passing machine turned red; it showed that the framework's engine
with three steps and not the fourth fails the same nine machines at the
same steps, and going on was decided by this session, with the order of
the kinks. The second applied both.

Read: `bounds.ts`, `machine.ts`, `path.ts` and `expressions.ts` against
`executor.py` and `expression_graph.py` as committed at `93516791`,
function for function (`clip`, `crossedOn`, `clipJoint`, `crossedJoint`,
`derived`, `halted`, `exceeded`, `drawnBack`, the end of `clipPiece`,
`kinkLevels`). No tolerance; the nearer of two places is chosen by
comparison where Python's `min` and `max` keep the sign of a zero.

Run again: the widget's corpus is the framework's file (`cmp`); the
whole suite, 74 files and 1,898 tests passed, 25 s; `tsc --noEmit` and
`-p tsconfig.app.json` clean. The counters over the corpus's scripts and
the random machines on both engines are the builders' runs and were not
run again.

Left, recorded in the two packages' `workflow/warts.md`: a bound
published as `-0.0` is read as `0`; no test in either engine notices a
level that jumps being drawn back as if it were straight, or the levels
already met being asked again what they exceed. The bundle is not
rebuilt in the tree: it is made current where it is handed out.


## What a step evaluates, counted on the framework's own ground (23 December 2026)

Bench `unified-model-speed`, cut from `unified-model` at `c1a9de02`. The
finding is the viewer's log's, "The fresh scope of every evaluation, on
the one model".

No machine of the viewer's tests or of the corpus has some tens of
readings: the largest of the corpus, `Calculator`, has eleven. So a
machine of thirty-four was written, published and run by the framework's
engine (`src/runtime/rack-fixture.json`): one lever carried slowly to 90
degrees, eight slides, none of which may move while the lever is down or a
slide before it is out (sixteen bounds), and twenty-four counts, each
written where the lever passes a place of its own. Its record holds the
three separate runs of the first pull, one slide stopped, and an opening
and a pull back.

Counted per step of a sixtieth of a second, over 60 steps with the lever
or the crank under way. "The least" is each node computed once in the step
for each set of values of the names it reads.

| | guarded rack | `Calculator` |
| --- | --- | --- |
| readings | 34 | 11 |
| evaluations | 553.1 | 35.6 |
| copies `nest` makes | 554.1 | 36.6 |
| ids it splits | 4,724.1 | 131.1 |
| passes the memo starts | 544.7 | 34.5 |
| nodes computed | 3,032.6 | 258.4 |
| values of the moving input in the step | 4.7 | 4.1 |
| nodes at the least | 412.8 | 79.8 |

One copy of each is the pose's, which is owed. The readings change four or
five times in a step: where a piece of the path starts, where it ends, and
the points between at which a bound's jumps are judged. That is what the
copies and the passes should be at the most; they are one for each
evaluation, because every evaluation gets a record of its own (the names
that expression may read, with a bound's own coordinate or its jumps'
branches set beside them) and the memo compares whole scopes.

On the Pilot press's document (42 readings, 28 commits, 30 bounds, 3,809
bindings), in node, no page:

| a step | at rest | lever pulled | press opened |
| --- | --- | --- | --- |
| evaluations | 90 | 2,909.8 | 2,909.7 |
| copies | 90 | 2,909.8 | 2,909.8 |
| ids split | 382 | 44,816 | 44,836 |
| passes | 77 | 2,883.2 | 2,883.5 |
| nodes computed | 3,259 | 19,653 | 19,632 |

A step of the pull reads the lever at four values. Of one step's 2,890
evaluations, 1,955 are `partitionOf` in `bounds.ts` reading the branches
of a bound's earlier jumps again at each later one: that is how both
engines walk a plan, and it is left as it is.

## The test that holds a step to what it needs, red (23 December 2026)

`src/runtime/evaluation.test.ts`, fourteen tests. On the runtime as it
stood, `npx --no-install vitest run src/runtime/evaluation.test.ts`: five
failed, nine passed. The five:

    copies the readings of the guarded rack at most once for each state
      it reads the machine in
        step 0: expected 537 to be less than or equal to 3
    computes a node of the guarded rack again only where a name it reads
      was read as another value since
        step 0: expected 2979 to be less than or equal to 329
    copies the readings of the corpus's calculator at most once for each
      state it reads the machine in
        step 0: expected 36 to be less than or equal to 3
    computes a node of the corpus's calculator again only where a name it
      reads was read as another value since
        step 0: expected 254 to be less than or equal to 105
    two expressions evaluated against the same state compute what they
      share once, each handed the names it reads
        expected 18 to be less than or equal to 7

The nine that passed hold what may not change: the rack answers what the
framework's engine answered, and a number is the plain walk's over the
values handed to it, after the caller has changed its record, with another
expression evaluated in between, with -0 and 0, with a name not held,
through each document's own bindings, after the store was let go, where the
walk refuses, at a kink's level, and for every expression of the corpus's
machines and of the rack, 686 of them evaluated twice each, over values
changed a few at a time.

The bound on the nodes was first written as the least of the table above,
the pose's nodes counted in. A correction that keeps one value a node does
not reach it: where a name goes to another value and comes back, the node
is computed again, and the pose keeps a memo of its own. The bound the test
holds is the one named in its title, over the runtime's nodes alone.

## What the runtime does now when it evaluates (23 December 2026)

In `expressions.ts` (`KeptValues`), `runtime/primitives.ts`
(`evaluateNode`, which `evaluateExpression` and `kinkLevel` call) and
`runtime/degree.ts`. `events.ts`, `bounds.ts`, `machine.ts`, the document
and the page are not touched.

The assignment asks for a new scope for each state. There is no scope any
more: a machine keeps, for each node of its expressions, the last value and
the names it was computed from. Every evaluation first reads each name of
its expression from the record it was handed, a qualified id by its whole
name; a node stands only while every name it reads is still read as the
same value (`Object.is`), and is otherwise computed by the same walk the
pose uses, its children read through this memo and not the shared one. No
record is copied and none is kept, so there is no object that could change
under an expression. What is kept is dropped when the store of expressions
is let go or the document's bindings are another table.

`along` in `primitives.ts` builds its record with a plain loop, the same
names in the same order: it was the first function of the profile once the
copies were gone, and is 0.3 to 0.4 ms of a step of the Pilot by itself.

The test: fourteen of fourteen. The counts per step, on the same machines
and by the same script:

| | rack before | rack after | `Calculator` before | after |
| --- | --- | --- | --- | --- |
| evaluations | 553.1 | 553.1 | 35.6 | 35.6 |
| copies | 554.1 | 1.0 | 36.6 | 1.0 |
| ids split | 4,724.1 | 34.0 | 131.1 | 11.0 |
| passes | 544.7 | 0.0 | 34.5 | 0.0 |
| nodes computed | 3,032.6 | 458.4 | 258.4 | 107.1 |
| nodes at the least | 412.8 | | 79.8 | |

The one copy left is the pose's. On the Pilot's document, in node:

| a step | rest before | after | pull before | after |
| --- | --- | --- | --- | --- |
| evaluations | 90 | 90 | 2,909.8 | 2,909.8 |
| copies | 90 | 0 | 2,909.8 | 0 |
| passes | 77 | 0 | 2,883.2 | 0 |
| nodes computed | 3,259 | 7.2 | 19,653 | 1,006.9 |

The runtime's own counters (`counters.ts`) are the same number for number
in both: 74 level evaluations, 46.3 bound evaluations and 23 clips a step
of the pull. The processor's time of a step in node, three runs of each,
six rounds of a pull and an opening, load 1.7 to 1.9: 5.7 to 6.6 ms before,
1.1 to 1.8 ms after, the first round of each run the slowest.

The answers, before against after:

- a digest of every run and every bank of those rounds (1,560 steps) is the
  same, `0da774b72d47bab8`; of six rounds of the New Series' cycle too,
  `b686f43ac32bd510`;
- 40,000 evaluations of the Pilot's 4,026 expressions and 40,000 of the New
  Series' 1,119, over values changed a few at a time and records handed
  whole or in part: none differs, compared with `Object.is`.

A machine of the Pilot's size holds 861 KB more after a pull and an
opening where it held 427 KB. The pose's walk costs what it cost: about 0.5
ms over all 3,809 bindings, before and after.

Four answers do change, none of them in a document the framework
publishes, by the same probe on both:

- `random()` was drawn again at every new set of values, and repeated while
  they stood; it is drawn once now and repeated while the names beside it
  stand. No module of the framework or of the mechanics names `random`;
- `dial.turn`, where the record holds `dial` and not `dial.turn`, threw a
  `TypeError`, and is `NaN` now, as any other name the record does not hold
  was and is;
- `dial`, where the record holds `dial` and `dial.turn`, was `NaN`, the
  nested copy having lost it, and is its value now;
- `max(1, 2)`, where the record holds `max.turn`, threw, and is 2 now.

No recorded number of the suite moved, and no test was changed.

## The page, before and after (23 December 2026)

By the press builder's `frame.py` and `calls.py`, copied to scratch, on the
museum's export, the one-model export as it was, and a copy of that with
`machinome-viewer.js` replaced by this bench's bundle. The three took turns
in one run, twice, the order reversed the second time. Milliseconds of
script a frame (script, native and collection), nothing drawn. Nothing is
said of drawing time.

The Pilot, load 2.4 to 3.9:

| | museum | one model before | one model after |
| --- | --- | --- | --- |
| the movements from their buttons | 6.357 | 7.172 | 4.272 |
| turn 1, turn 2 | 6.501, 6.216 | 7.349, 6.999 | 4.209, 4.333 |
| drag of the lever | 8.141 | 9.187 | 6.006 |
| Play | 7.889 | 8.666 | 5.954 |
| at rest | 0.093 | 0.507 | 0.191 |
| copies a frame, a pull and an opening | 358.8 | 2,602.2 | 1.0 |
| copies a frame at rest | 0 | 90.0 | 0 |
| calls a frame, a pull and an opening | 131,006 | 204,207 | 149,136 |
| calls a frame at rest | 62 | 18,733 | 6,418 |

`nest` was 1.65 ms of the frame before, and is not among the page's first
twenty-five functions after. The three drew 305, 265 and 248 frames for the
same two movements, so the calls a frame compare only roughly: in all they
are 40.0, 54.1 and 37.0 million.

The New Series, its own script of the same work (`frame.py` of its folder,
made to take turns), load 0.4 to 1.9; `calls.py` ran for half a minute
beside the first turn by mistake, and was run again alone for the counts:

| | museum | one model before | one model after |
| --- | --- | --- | --- |
| the movements from their buttons | 2.249 | 2.128 | 2.016 |
| turn 1, turn 2 | 2.381, 2.117 | 2.174, 2.082 | 2.062, 1.970 |
| drag of the flywheel | 2.209 | 2.434 | 2.208 |
| Play | 2.082 | 1.999 | 1.710 |
| at rest | 0.054 | 0.160 | 0.100 |
| copies a frame, a paper and the wheel home | 106.0 | 214.6 | 0.9 |
| copies a frame at rest | 0 | 30.0 | 0 |
| calls a frame, the same | 47,306 | 49,372 | 45,384 |
| calls a frame at rest | 32 | 3,970 | 2,523 |

The page at rest gained too, though nothing here leaves it alone: its
evaluations are made as before (90 a step on the Pilot) and nearly all
find their nodes standing.

## The whole suite after it (23 December 2026)

    npx --no-install vitest run
    Test Files  76 passed (76)
    Tests  1966 passed (1966)

load 0.4 to 2.7, 27 s; fourteen of them are `evaluation.test.ts`.
`tsc --noEmit` and `tsc --noEmit -p tsconfig.app.json` clean. The corpus,
`expression-lifetime`, `expression-reuse`, `flat-pass-parity` and
`counters` as they were. The bundle was made by `currency.ensure_current()`
on the bench's python. Of the package's Python tests, those that check the
bundle or run a machine in it (`test_bundle`, `test_currency`,
`test_app_bundle`, `test_packaging`, `test_licence`,
`test_calculator_document`, `test_lock_document`,
`test_regulator_document`, `test_conditional_document`,
`test_direct_motion`, `test_real_time_playback`): 89 passed, 5 skipped, the
five of `test_lock_document`, which wait for that project's migration. The
package's other Python tests were not run.

Left as it is, and what it would take: `partitionOf` in `bounds.ts` reads
the branch of every earlier jump again at each later one, 1,955 of a step's
2,890 evaluations on the Pilot. It is the walk of both engines, so it is
changed in both or in neither; each of those evaluations is now a lookup
and a comparison of its names.

## Review of the evaluation without copies (23 December 2026)

By the session that ordered the work, on the builder's uncommitted tree on
the bench `WTs/unified-model-speed`.

**Run again by me**, the host's load between 3 and 6: the widget's whole
suite, 76 files, 1966 passed; both type checks clean. **Not run again**:
the counts per step, the digests of the two presses' runs, the 80,000
evaluations compared, the pages' frames, the package's Python tests (run
after the two benches are joined, on the bundle that holds both).

**Taken as built.** The assignment asked for one scope per state; the
builder kept no scope at all, and a node's value stands only while every
name it reads is read as the same value from the record handed in. The
rule the fresh scope served holds by construction, and the tests that
guard it pass untouched. No word a page or an app writes changed, and no
recorded number moved.

**The four answers that change** are all outside what the framework
publishes: `random()` is in no law the framework or the mechanics can
write, and the other three were a throw or a lost value where a record
held a name and a longer name beside it.

**Left for a later hand**, measured here and not built: `partitionOf` in
`runtime/bounds.ts` reads every earlier jump's branch again at each later
one, 1,955 of the 2,890 evaluations of a step of the Pilot press, in both
engines alike.

## A control's placement is read where the machine rests (24 December 2026)

From the 1К62 lathe (`soviet-reconstruction`): its lever "start and reverse"
follows a curved law, the framework exported the control, and the page then
refused the whole document.

**The page was wrong.** The framework's `export` requirement publishes
`per_unit` as a reading at rest and says a law that curves costs the gesture
tightness and never correctness; the released viewer reads such a control.
On this branch 4.8 asked for a multiple of the one input, with no offset,
and `a3a800d7` wrote the requirement as built. That also refused a part two
inputs move, a part standing away from zero at rest, a button on a part a
state or a motor moves, and an input with a scale, whose `per_unit` was
compared with its response in native units.

**The correction.** `readControls` takes the bank the machine is built with
and asks what the framework measured: that the control's input, displaced as
the framework displaces it, moves the placement by `per_unit` within the
framework's own window. A button's placement is one something in the machine
moves. The shape of the span, its axis and its origin are checked as before,
and a span of another input, another ratio or another axis is still refused
by name. The requirement says this now, with a scenario.

**Red.** `src/document-controls.test.ts` on the framework's new export
`linkage`: refused at "move table", "press latch" and "turn lever". Green:
read, and refused at another ratio, by another input, over an operation
nothing moves and along another axis. `tests/test_direct_motion.py`, with a
real pointer: the lever turns and the table slides by whole steps of its
integer input. The lathe's own document with that lever's control put back
(a scratch copy): refused by the page as it was, read by the page as it is.

## Projecting a point asks the camera alone (24 December 2026)

From the same lathe, whose panel puts 24 labels on the machine: every call of
`project()` brought the whole scene up to date, which where a point lands
does not depend on. It asks the camera alone now. **Red**, in
`src/part-signals.test.ts`: 24 points updated 264 objects of a small
machine, and update none now; a view set and not yet drawn is still the one
the point lands by.

## The bundle and the suites (24 December 2026)

Made again by `currency.ensure_current()`: 736,044 bytes, MD5 `08ed63b0...`.
The widget's whole suite: 82 files, 2208 passed; both type checks clean. The
census of the corpus is the framework's new one, 66 machines, 359 steps and
3181 numbers.

The viewer's Python and browser tests, in two parts at a load of 32 to 50:
316 passed, 14 skipped, 311 subtests, and one failed, for time:
`test_pose_admission.py`,
`test_a_refused_frame_stops_time_where_the_last_frame_left_it`, whose first
frame was longer than the 0.07 s the machine has before the refusal. Alone
it passes.

## A page reads where a part stands (24 December 2026)

The page's half of the framework's evidence of the same date.
`src/places.ts` evaluates a place when it is asked for, through the pass's
own cache of shared names, and refuses any other name by saying what to read
or which joints are near. `usePlace` is told by the pose of a frame that
moved a part, not by the draw and not by `onMachineChange`, which is as it
was; React renders the component when the number it reads has changed.

**Red.** `src/places.test.ts`, `app/app.test.tsx` (H8) and, in a browser,
`tests/test_model_app.py` (B9): a component reading a blade a motor turns is
rendered in the frames it turns in, one reading the bank in none of them, and
neither once the motor is off. The replay of the corpus compares every place
the framework recorded, exactly.

**On the lathe**, a run of its page's machine with the mains on, the clutch
moved, the handwheel turned and both feeds worked: the spindle, the lead
screw, the carriage and the cross slide read as its page works them out by
hand, but while the clutch lever is moving, where the page's own arithmetic
is wrong, by up to 96°: it takes a motor to have turned at the last speed it
remembers, and the speed is changing. A place there is the expression the
part is drawn by. All 589 places read in 13 ms the first time; four readings
in a frame while the spindle turns, 0.2 ms.

## The joined tree's suites (24 December 2026)

With `unified-model` at `6628218f` joined: the widget's whole suite, 84
files, 2264 passed; both type checks clean; the viewer's Python and browser
tests, in two parts, 319 passed, 14 skipped, 317 subtests, none failed. The
bundle: 745,362 bytes, MD5 `c61f0672...`.

## The page and the remainder (24 December 2026)

The page's half of the framework's evidence of the same date. The replay of
the corpus compares every place of every machine with no exception, `Geared`'s
among them, a zero's sign apart, which the export specification allows.

**Red**, `src/document-controls.test.ts`: the `crank` export with its turn
written `(-rotation * 360) % 360`, as the framework now publishes it, was
refused whole, its control's ratio asked only forward, where the law jumps a
turn. It is asked either way; a wrong ratio is refused as before. The Curta's
document with its 26 controls, and the documents of the eight other models
that changed, are read.

The widget's suite, 84 files; the package's Python and browser tests, 319
passed and 14 skipped.
