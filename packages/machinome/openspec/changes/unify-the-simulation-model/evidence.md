# Evidence of `unify-the-simulation-model`

Every red, every measured number and every recorded count of the build, by
task. Commands run from `packages/machinome` on the bench's own venv:

    env -C /home/asa/devel/machinome/machinome/WTs/unified-model/packages/machinome \
        /home/asa/devel/machinome/machinome/WTs/unified-model/.venv/bin/python -m pytest <files> -q

"The simulation suite" is the set the head of `tasks.md` names:

    tests/test_clocked_*.py tests/test_simulation_*.py tests/test_controls.py
    tests/test_couplings.py tests/test_state_*.py

## Phase 1: the baseline

21 December 2026, bench `unified-model` at `e3ba3905`, nothing changed:
the simulation suite gave **733 passed, 530 subtests passed** (41
warnings, 25.7 s).

## 1.1 The cost counters: red

`tests/test_machine_cost.py` written first, asking
`machinome.simulation.clocked._counting()` for a counting context:

    pytest tests/test_machine_cost.py -q
    E   ImportError: cannot import name '_counting' from 'machinome.simulation.clocked'
    1 error in 0.44s

## 1.2 The counters, and today's numbers

`simulation/clocked.py` gains `_COUNTS`, `_counting()` (a context manager
yielding the dict, every counter present from zero) and `_count`, private,
imported by no public module. Counted sites, the spike's: `requests` and
`events` in `Clocked.move`, `relations_examined` per relation in
`Clocked._next_event`, `next_event_calls` at the head of
`Committing.next_event`, `level_evaluations` in its `level_at` and in
`Committing._level_at` and two for each `solves` (`JumpPlan._solved`
evaluates the level at both ends of a stretch), `kink_cut_calls`,
`commits` in `Committing.commit`, `bound_clips` at the head of
`Bounded.clip`, `bound_evaluations` in its `satisfied` and two per
stretch in `Bounded._crossed`, `poses` in `Clocked._posed`.
`quadratic_solves` is present and zero: nothing solves a square root yet.

The fixed script (`SCRIPT` in the test): Counter (crank by 540, by 1080,
to 3, by 3 three times, by 720), KinkedCounter (crank by -100, by 800),
Register (operand to 7, crank by 360, by 720, ring by 350, ring to 0,
crank by 360), Clearer from `dial.digit = 7` (ring by 60, to 0, by 60),
Pawl (crank by 720, by -10, by 3 twice, by 365), Stroke (lift by 12, crank
by 360, lift by -5). Taken from the executor before signals, runs and the
two corrections:

| fixture | requests | events | commits | relations examined | `next_event` calls | level evaluations | solves | kink cuts | bound clips | bound evaluations | poses |
|---|---|---|---|---|---|---|---|---|---|---|---|
| counter | 7 | 6 | 6 | 13 | 13 | 99 | 13 | 0 | 0 | 0 | 7 |
| kinked | 2 | 1 | 1 | 3 | 3 | 22 | 4 | 3 | 0 | 0 | 2 |
| register | 6 | 7 | 7 | 40 | 20 | 145 | 20 | 0 | 0 | 0 | 6 |
| clearing | 3 | 3 | 3 | 6 | 6 | 39 | 6 | 0 | 0 | 0 | 3 |
| pawl | 5 | 3 | 3 | 6 | 6 | 39 | 6 | 0 | 5 | 10 | 5 |
| stroke | 3 | 1 | 1 | 3 | 1 | 9 | 1 | 0 | 6 | 10 | 3 |

`quadratic_solves` is 0 everywhere. The test holds these as `TODAY`, and
as `RECORDS` every request's events (landing and targets written), stops
(coordinate and side) and the drivers and states after it.

## 1.3 The event lost near the start of a path: red

New fixture `tests/clocked_project/teeth.py` (`Teeth`, `at =
floor(crank / 36)`), test
`test_clocked_solver.ResumingNearASurfaceTest.test_a_crossing_ulps_past_the_start_fires`:

    pytest tests/test_clocked_solver.py -q -k ResumingNear
    >       self.assertEqual(len(request.commits), 1)
    E       AssertionError: 0 != 1
    1 failed, 1 passed

`move('crank', to=251.99999999999997)` then `to=254.99999999999997`: no
event in the second request, the teeth stay at 6 (251 then 255 gives 7).

## 1.4 The branch read where the path resumed

In `Committing.next_event`, the branch before the FIRST crossing of a
path that does not begin on a surface is read at the path's start
(`branch_at(start)`) instead of at the midpoint. 1.3 passes; `TODAY` and
`RECORDS` unchanged; the simulation suite green.

**Finding, task left unticked.** The spike's correction, and the spec's
text ("the branch before SHALL be read at the point from which the path
last resumed toward the crossing — the run's start, a piece's start or the
previous landing"), also read it there for a crossing BEHIND a surface the
path began on (the spike read `nextafter(start)` there). Applied so, the
corpus test fails:

    tests/test_clocked_corpus.py::CorpusReplayTest::test_the_framework_reproduces_its_own_corpus
    E   AssertionError: 2 != 1 : Ceiling step 0 {'move': {'input': 'crank', 'by': 500.0}}

`Ceiling` (`tests/clocked_project/calculator.py`, `at = ceil(crank / 360)`)
stands at `0`, on a surface. `ceil` steps from 0 to 1 at the first float
`x` with `x / 360 > 0`, `8.94e-322`, hundreds of ulps past the start
(division underflow). The start-surface rule reads the branch at
`nextafter(0) = 5e-324`, finds 0 there too, and takes the surface as not
this request's. With the spike's reading behind it, the crossing at 360
reads its branch before as 0, the far-side walk lands at `8.94e-322`, and
a second event appears: `move('crank', by=500)` gives two events
(`8.94e-322`, `360.00000000000006`, count 2) where `by=1` then `by=499`
gives one (count 1). The executor before the change gives one either
way, which is what the committed corpus records. So the full reading
makes one request disagree with two shorter ones on this fixture; the
reading built here (first crossing only) keeps them agreeing, and keeps
losing the 0-to-1 step of a `ceil` standing on its surface at 0, as the
executor always has. What the start-surface rule should do when the step
lies beyond the next representable value is for the session that ordered
the work.

## 1.5 The next event by landing: red and green

Reproduced on ONE input, today's `move`: new fixture
`tests/clocked_project/landing_order.py` (`LandingOrder`: `floor(crank *
(1/13))` declared first, landing at `13.0`; `crank >= 12.999999999999998`
declared second; the floor's law writes `b = a * 10 + 1`), found by a
scratch search over multipliers and thresholds one ulp off a floor surface.
Test `test_clocked_solver.LandingOrderTest.test_both_fire_in_landing_order`,
crank from 0 to 14:

    E       AssertionError: Lists differ: [13.0] != [12.999999999999998, 13.0]

The comparison's surface is left behind and lost. `Clocked._next_event`
now chooses the landing that comes first along the path
(`direction * (landed - landing) < 0`); both fire, in landing order, and
`b` reads `11`. `TODAY` and `RECORDS` unchanged; the simulation suite
739 passed, 536 subtests passed.

## 1.6 The clock on every machine with a `State`

Red, new `tests/test_machine_time.py` (`Counter`, which declares no time
base):

    pytest tests/test_machine_time.py -q
    E   AssertionError: {'crank': 0, 'tens': 0, 'units': 0} != {'crank': 0, 'tens': 0, 'time': 0.0, 'units': 0}
    E   ValueError: state={'time': ...} names no declared driver or state of Counter. ...   (twice)
    3 failed

`Clocked.__init__` banks `time` at `0.0` on every root; `Clocked.time`
reads it. `self.clock` keeps meaning only that the root's relations may
read the clock (the elapsed base), so `described()`, the identity,
`published()` and the pose are unchanged; the model string a refused
snapshot names lists the declared ids, as before. `move('time', ...)` is
still refused on a root that declares no base.

Tests whose subject was the clock's absence, rewritten to the clock in
every bank (each still asserting what else it asserted):

- `test_clocked_time.BankTest.test_a_clocked_root_with_no_base_has_no_clock_in_its_bank`
  became `test_a_clocked_root_with_no_base_banks_its_clock_too`;
- `test_clocked_sim.TimeTest.test_time_is_absent_from_the_bank` became
  `test_the_banked_clock_is_not_bound_into_the_pose`;
- `test_clocked_sim.CadenceRefusalTest`: `time` moved from the refused
  names to the admitted surface;
- the bank literals of `test_clocked_bounds.ZeroBehaviourChangeTest.test_a_clocked_fixture_with_no_ranged_joint_is_cycle_ones`,
  `test_clocked_document.PublishedRemainderTest.test_the_three_existing_remainder_fixtures_are_unmoved`,
  `test_clocked_document.CompiledForPublicationTest.test_the_compile_returns_the_machine_and_its_rest_bank`,
  `...test_publication_leaves_a_posed_tree_as_it_found_it` and
  `test_clocked_sim.ConstructionTest.test_a_clocked_sim_takes_no_dt_and_holds_the_bank`
  gained `'time': 0.0`;
- `test_clocked_corpus.CorpusReplayTest`: the committed corpus records the
  clock only for a root that declares one; for every other root the replay
  now asserts the clock stands at exactly `0.0` and leaves it out of the
  bank comparison (`banked`). The corpus file and its generator are
  unchanged; task 1.19 regenerates them.

Suite: 743 passed, 536 subtests passed.

## 1.7 Signals and runs: red

New `tests/test_machine_signals.py`, 21 tests (sending, one second by
default, exact arrival after a run of the signal's duration at 0.1, 1/3
and 0.07 s from 0.7 s, two signals starting together, events in the order
they happen with their instants and where each input stood, replacement
from where the input stands with `cancelled`, `admitted` across runs and
in design units (`ScaledStroke`, scale 0.5: by 4 is 8 native, admitted 4),
a stop blocking the signal and not the clock, the four status words, the
rings, `run(0)`, a run with nothing on its way, `run(-1)`, `nan`, `inf`,
`'1'`, `True` refused naming the instant `1.5`, and the refusals of a
signal: both or neither of `to`/`by`, a duration negative, infinite, NaN,
text or a bool, a state, `time`, an unknown name listing the inputs and
the instructions):

    pytest tests/test_machine_signals.py -q
    E       AttributeError: 'Sim' object has no attribute 'signal'      (24)
    E       TypeError: run() belongs to a simulation with a CLOCK, and Counter is CLOCKED ...   (2)
    26 failed (tests and subtests)

## 1.8 One signal on its way, the run, the `Run`

In `simulation/clocked.py`: `_Signal` (its line, its end instant computed
once as start plus duration), `Clocked.signal` (refusals when sent),
`Clocked.run` over `_path` (pieces broken where a zero-duration signal has
been carried, where a signal arrives, where a stop halts one; the stops
located once, over the bank the run found, before the first event, as a
request clips its path), `_piece`, `_clip_piece`, `_next_event_path`
(one moving name per relation, landed in it; the event point derived from
the piece's own first point; the earliest by landing in one name, by
instant across names), `_derived`, `_sooner`; `Run` (`origin`, `end`,
`commits`, `stops`, `signals`), `_Outcome` (`input`, `admitted`,
`status`); `Commit` and `Stop` gain `time` and `signals`. In `sim.py`:
`Sim.signal`, and `Sim.run` on a root with a `State`. The rings hold what
runs find. A refused run changes no signal.

Tests rewritten because `run` is now admitted on these roots:
`test_clocked_sim.CadenceRefusalTest` and
`test_clocked_time.RefusedNamesTest` (`run` moved from the refused names
to the admitted surface, with `signal`).

Suite: 764 passed, then 767 with 1.9.

## 1.9 Signals cost what requests cost

`tests/test_machine_cost.py` gains `SignalledTest`: the script as signals
of the same travel, each followed by `run(1)`.

Red, on first run: `test_signals_cost_what_requests_cost`, stroke:
`relations_examined` 1 where today gives 3. The run skipped every piece
no relation's level could move, where today's request loops over the
relations whenever an input moves (the lift, which no relation reads).
Changed so that only a piece along which nothing but the clock moves, on
a machine no relation of which reads the clock, examines no relation.

Green: on every fixture the events, landings (the signalled input's value
at each event), targets, stops and drivers and states equal `RECORDS`;
`events`, `commits`, `relations_examined`, `next_event_calls`,
`level_evaluations`, `solves`, `quadratic_solves` and `kink_cut_calls`
equal `TODAY`; `requests` and `poses` equal today's, one pose a run. The
only counter that differs is `bound_clips` on stroke, 4 where today gives
6 (a run enters no bound the moving input cannot move; today's request
enters every bound and returns). `run(10)` with nothing on its way, on
every fixture: `requests` 1, `poses` 1, every other counter 0.

## After 1.9: the whole framework suite

First run (`-x`): stopped at
`test_mate_existing_joint.ExistingJointTest.test_clocked_state_drives_original_joint_through_handle`,
which asserted the bank is exactly `{'crank', 'count'}` (the handle adds
no bank entry); rewritten to `{'crank', 'count', 'time'}`, the clock being
in every bank (1.6).

Second run, whole suite, no `-x` (20 min 41 s): **6 failed, 5562 passed,
71 skipped, 14601 subtests passed**. None is in simulation:

- `test_model_app.ExportTest.test_e2_a_missing_app_fails_the_export_naming_the_class_and_file`
  and `test_snapshot.SnapshotIntegrationTest.test_load_and_prepare_for_the_web_viewer_writes_no_root_scad`:
  `WidgetBundleMissing`, the bench has no built viewer bundle
  (`packages/machinome-viewer/.../widget/dist/machinome-viewer.js`); no
  build was made, by the brief.
- `test_profile_documentation.ProfileDocumentationTest.test_released_status_changelog_and_history`:
  `'current source' unexpectedly found` in the manual's status page; no
  page was touched.
- `test_material_declaration.StepTest` (three tests): fail in the whole
  run and pass alone (3 passed in isolation); order-dependent, STEP parts,
  nothing simulated.

No whole-suite run was made before the change to compare these with.

## 1.10 A named signal

New fixture `Adding` in `tests/clocked_project/register.py` (the register
with `'Add one': Instruction(by={'crank': 360.0}, duration=2.0)`; a
subclass, so `register.json` and the register's identity are untouched).
New `test_machine_signals.NamedSignalTest`, 6 tests: `Add one` over its two
seconds (half at one second, `active`; the stroke's commit at `2.0`), equal
to `signal('crank', by=360, duration=2)` in commits, signals, instants and
bank; `Set four` on the calculator lands `operand` at 4; `to=`, `by=`,
`duration=` on a named signal refused with `TypeError` naming the word and
`sim.signal('Add one')`, nothing sent; a class declaring `home = Driver`
and an instruction `home` refused at class creation, and so a subclass
declaring a driver under an inherited instruction's name.

    pytest tests/test_machine_signals.py -q -k NamedSignal
    E       ValueError: signal('Add one', ...) names nothing Adding declares: ... instructions: Add one.
    E       AssertionError: TypeError not raised          (the two class tests)
    8 failed, 1 passed

Implemented: `Clocked.signal` sends an instruction's signals (each
checked and converted by `_prepared`, all before any is sent) before the
unknown-name refusal; `NodeMeta` calls
`_refuse_an_input_named_as_an_instruction`. Simulation suite green.

## 1.11 Several names moving: located per set, landed by rule

New fixture `tests/clocked_project/joint.py` (`Joint`: `time =
Time.elapsed()`, drivers `crank` and `lever`; `sums` reads crank and
lever, `floor((crank + lever) / 100)`; `beats` reads the clock and the
lever, `floor(2 * time + lever / 40)`, and writes the teeth it saw;
`teeth` reads the crank alone, `floor(crank / 36)`, and writes the crank
its law read). The clock is read through the elapsed base because no
other way for a committing relation to read it exists until phase 3.
New `test_machine_signals.JointLocationTest`, 4 tests. Crank to 720 and
lever to 100, both over two seconds, one `run(2)`: 34 events (8 + 6 + 20
by hand) in instant order, each within 1e-12 of its exact instant; every
tooth landed in the crank, its law reading `36 k` exactly (the eleventh
`396.0`); every sum and beat landed in the clock (the commit's inputs are
those of the piece at that instant, the level on the new branch there and
on the old one a representable instant earlier). The crank alone: 31
events, each of the four beats at the same instant as a tooth, after it,
reading the teeth the tooth committed.

    pytest tests/test_machine_signals.py -q -k JointLocation
    E   ClockedError: (crank, lever, sums) commits sums: its event level reads crank, lever, which this signal would move together ...   (3 tests)
    E   AssertionError: 27 != 31

The tie lost four teeth: the beat at 0.5 s fired first (first found), and
the tooth's surface then stood where the path resumed, read as already
crossed.

Implemented: `Committing.joint(names)` (classified once per set, kept),
`Committing.next_event_joint` (landed in the clock, every name read at
its fraction of the piece from the piece's first point; the branch before
the first crossing read where the piece resumed); `Clocked._next_events`
and `_locate` (one moving name: today's `next_event`, landed in it;
several: joint, landed in the clock); ties across names at one instant
fired as further events in sorted name order, each re-located over the
bank the earlier ones left (`_still`) and fired only where it still
lands there; the path resumes from every name's own landing.
`_refuse_moving_together` now refuses, when the signal is sent, only a
level curved in the names that would move together, a level reading two
zero-duration signals (that piece has no clock to land in; not stated by
the design, kept from the executor before), and a bound reading two
moving names (until 1.14). "The order the bank lists those names" is
read as sorted qualified id, the order `sim.state` lists them; the
bank's own insertion order is declaration order, which design section 5
says must not be observable.

Simulation suite: 777 passed, 588 subtests; `TODAY` and `RECORDS`
unchanged.

## 1.12 Levels of degree two

New fixtures `tests/clocked_project/degree_two.py`: `Bilinear` (`time =
Time.elapsed()`, `floor(a * time)`), `Product` (a slide placed by `(a &
b).drives(slide.travel, law=a * b / 10)`, ranged `(None, 50)`; it carries
a count of `a`'s thousands no test reaches, because a root with no
`State` is not on this engine until phase 3), `Cubic` (`floor(a * b *
time)`). New `tests/test_machine_degree_two.py`, 3 tests: `a` signalled
0 to 5 over one second gives 5 events within 1e-12 of `sqrt(k/5)`, each
landed on the far side by the walk (the level reads `k` at the landing
and `k - 1` one instant before), `quadratic_solves` counted; `a` and `b`
each signalled 0 to 30 over one second halt together at the last instant
`a*b/10 <= 50` holds (within 1e-12 of `sqrt(5/9)`; the next instant is
past it), both `blocked`, the clock at `1.0`; with `a` on its way,
`signal('b', ...)` refused naming `(a * b) * time` and `a`, `b`, `time`,
nothing changed (the run after it moves `a` only).

    pytest tests/test_machine_degree_two.py -q
    E   ClockedError: (a, time, hits) commits hits: its event level (a * time) reads a, time, and curves when they move together ...
    E   ClockedError: the high bound of 'slide.travel': its level reads a, b, which signal('b', ...) would move together, and a stop is located on one moving name at a time ...
    E   ClockedError: (a, b, time, hits) commits hits: its event level ((a * b) * time) reads a, time ...   (refused one signal too early)
    3 failed

Implemented: `_degree`, `_coefficients`, `_quadratic_root`, `_monotone`,
`_first_exceeding`, `_quadratic_crossings` (one square root per monotone
stretch, the piece split at the vertex; the root only starts the
far-side walk); `Committing.joint` classifies a set `quadratic` where
`_degree` is two; `Bounded.together(names)` (a skeleton straight or of
degree two, every jump argument straight, else refused when the signal is
sent) and `Bounded.clip_joint` (landed in the clock, the last satisfied
instant); `_clip_piece` lands a constraint reading one moving input in it
and one reading several in the clock; a stop reports the bound and value
evaluated over the landed point. A bound reading two signals of zero
duration is refused as an event level is (no clock on that piece). Not
tested: the refusal of a jump inside a bound whose argument is of degree
two (implemented in `Bounded.together`). Simulation suite 780 passed, 593
subtests; `TODAY` and `RECORDS` unchanged.

## 1.13 Zero duration

New `test_machine_signals.ZeroDurationTest`, 4 tests: on `Teeth`, whose
crank places `crank_dial`, `signal('crank', by=90, duration=0)` is refused
naming `'crank'` and `crank_dial`, nothing sent; on `Counter`, whose
crank places no part (its strokes commit the units, which turn the units
dial), `signal('crank', by=1080, duration=0)` at 0.5 s is admitted and
the next `run(1)` fires its three strokes at `0.5`, the crank at 360,
720, 1080, then lets the clock go to 1.5; `run(0)` after a zero-duration
stroke leaves the clock at 0 and the units dial turned 36 degrees; an
instruction `'Set': Instruction({'crank': 90.0}, duration=0.0)` on a
subclass of `Teeth` constructs and is refused when signalled, by the same
message.

    pytest tests/test_machine_signals.py -q -k ZeroDuration
    E       AssertionError: ValueError not raised      (the two refusals)
    2 failed, 2 passed

The two admitted cases passed before any change: the run's piece of zero
duration (1.8) already carried them.

Implemented: `_position_reads(root)`, the free names of every operation
and flexible `params` of the tree `serialize_node(..., graph_values=True)`
publishes inside `symbolic_document`, each with the first part (by path)
that reads it, the colour not walked; derived once, at the first
zero-duration signal (`Clocked._placed`), and kept. `_prepared` refuses
`duration=0` on such an input. Simulation suite 784 passed.

## 1.14 Halts, piece by piece

Every scenario of `tests/test_clocked_bounds.py` on a root with a
`State` now sends a signal and runs its second (a helper `signalled`),
asserting what it asserted with the run's words: `admitted` and the
status from the run's `signals`, a commit's value as
`commit.signals[input]`, a stop's input value and fraction as
`stop.signals` and `stop.time`; a refused run's message names
`sim.run(1)` where it named the `move`. The two running-root tests keep
`move`. New fixture `TwoInputs` in `tests/clocked_project/pawl.py`
(`Stroke` with a feed whose slide stops at 5). New
`test_clocked_bounds.HaltTest`, 3 tests: the lift halted at 0.45 s
while the crank completes its stroke at 1.0; the lift halted at 0.45 s
and the feed at 0.5 s in the same run, each `blocked` with its own
travel; a halted lift does not resume over ten more seconds, a new
signal into the same stop is `blocked` with 0 at the run's first
instant, and one back out completes.

No red: the scenarios and the new tests passed when first run (47
passed). The halt piece by piece, halting only the signals a met level
reads, was built with the run in 1.8 (`_path`, `_piece`); its joint form,
`Bounded.clip_joint` over the piece's moving names, in 1.12, whose
`BoundTest` was its red.

## 1.15 Endpoints, and the session

`tests/test_clocked_endpoint.py` now sends signals and runs: the measured
descending (and ascending) endpoint scenarios of the five forms, the
strict endpoint, the partition and the reconstructable control, each as
`signal('press', to=...)` and `run(1)`, asserting what they asserted, the
commit's value read as `commit.signals['press']` and the clock left out
where a direct and a split script ran a different number of seconds. New:
`SignalTargetTest` (a strict surface reached exactly where a signal
arrives inside a run fires nothing until a later signal carries past it,
then once, at `UP`; the non-strict twin fires at the target, at the
signal's end instant 0.5) and `RunEndTest` (the same at a run's end, the
signal still on its way: strict fires in the next run, just after 1.0;
non-strict fires at 1.0 and never again). These passed when first run:
the containment rule of 1.8's run already held them.

Red, new `test_clocked_sim.SignalSessionTest`, 3 tests:

    pytest tests/test_clocked_sim.py -q -k SignalSession
    E       AssertionError: <clocked snapshot ...: {'crank': 90.0, ...}> != <clocked snapshot ...: {'crank': 90.0, ...}>
    E       AssertionError: <clocked snapshot ...: {'crank': 0, ...}> != <clocked snapshot ...: {'crank': 0, ...}>
    2 failed, 1 passed

Two snapshots of one bank did not compare equal; past that line, the
signal survived the restore and the rings kept what runs before it
found. Implemented: `ClockedSnapshot.__eq__`; `Clocked.restore` (and so
`reset`), once the tree has taken the snapshot's pose, ends every signal
on its way where its input stood, `cancelled`, and clears the rings; a
restore whose pose is refused leaves the signals and the rings as they
were (the third test, which passed before and after).

**What a restore's cancellation looks like** (shown, not ruled): the run
after the restore reports each ended signal `cancelled` with the travel it
had made when it ended (`signal('crank', by=360, duration=4)`, `run(1)`,
snapshot, `run(1)`, restore, `run(1)` reports `('crank', 'cancelled',
180.0)` and leaves the crank at the restored 90). It is the same place a
signal replaced between two runs is reported, which the design's "Open
Questions", item 7, asked to be shown in this phase:
`test_machine_signals.ReplacementTest.test_a_new_signal_starts_where_the_input_stands`
shows the replaced signal `cancelled` with 180 admitted in the NEXT run's
`signals`, before the replacing one. The spec does not yet say either way.

**An integer driver while a signal is on its way** (design "Open
Questions", item 7; shown by
`/tmp/claude-1000/-home-asa-devel-machinome/a6184d5b-2786-48be-a858-53a90b7a9eb7/scratchpad/intdriver.py`,
not pinned by a test, not decided). `Calculator.operand` (`dtype=int`,
default 1) signalled `to=4` over two seconds with the crank signalled
`by=360` over one: after `run(1)` the bank holds `operand = 2.5`, a
`float`; the stroke at `1.0` read `operand = 2.5`, its law computed a
total of 2.5 and the `int` state `w0.digit` was committed as `2` (the
state's rounding, half to even); after `run(1)` more the bank holds `4`,
an `int`, the signal `completed` with `3` admitted. `Set four` (to 4 over
0.5 s) stands at `2.5` after 0.25 s and at the `int` 4 after 0.5 s. The
mechanistic ramp held only whole values on such a driver.

## 1.16 `every` and `at` on a machine with a `State`

Red, new `tests/test_machine_schedule.py`, 9 tests then 10: a cadence
every 0.5 s called at 0.5, 1.0 and 1.5 during `run(1.6)` with the crank
and the dial posed there (50, 100, 150), the teeth at 0.36, 0.72, 1.08,
1.44 in one `Run` from 0 to 1.6; a period that is zero, negative or not
finite refused; `at(1.2).run(fn)` sees 1.2 and the crank posed at 120;
`at(0.4).signal('crank', by=36)` starts at 0.4 (the tooth at 1.4,
`completed` with 36 admitted); `at(t).signal` refusing what `signal`
refuses, registering nothing; `at(0.5)` at 1.0 refused naming both
instants; an action at the current instant waits through a refused
`run(-1)` and runs in `run(0)`; at one instant the action before the
cadence; a run of zero seconds calls no cadence (added after the first
implementation called the cadence of the instant twice); `run(4)` with a
cadence every 0.5 s and eight runs of 0.5 s on the joint fixture (crank
and lever both signalled) give the same 69 commits, field for field, and
the same bank, the one `Run` reporting 0 to 4 and both signals
`completed`.

    pytest tests/test_machine_schedule.py -q
    E       TypeError: every() belongs to a simulation with a CLOCK, and Teeth is CLOCKED ...
    E       TypeError: at() belongs to a simulation with a CLOCK, and Teeth is CLOCKED ...
    15 failed, 1 passed (tests and subtests)

Implemented: `Sim.at` and `Sim.every` on such a machine (instants in
seconds, `k * period` never accumulated, `_Cadence.next_after` and
`due`); `_At.signal` (checked by `Clocked.checked` when registered, sent
when due); `Sim._run_clocked` splits a run at every action or cadence
instant inside it (`Clocked.run_to`, the run to an instant, which
`Clocked.run(seconds)` now calls), fires the actions and then the
cadences of each instant with the machine posed there, and returns the
consecutive runs as one (`_merged`: the first origin, the last end, every
commit and stop in order, one entry per signal, its last outcome, in the
order first reported). An exception from an action or a cadence leaves
the machine at that instant, as a stepped scenario's did.

Tests rewritten to the new rule (`at` and `every` are no longer refused on
such a machine): `test_clocked_sim.CadenceRefusalTest` and
`test_clocked_time.RefusedNamesTest`, both names moved from the refused
list to the admitted surface. Simulation suite 804 passed, 600 subtests.

## 1.17 `move` and `trigger` refused on the engine's machines

Red, new `test_clocked_refusals.RemovedWordsTest`, 4 tests (on the
`Adding` register, a ring signal on its way): `sim.move('crank', by=360)`,
`to=360` and `by=360, duration=2` refused with `TypeError` naming what was
written and `sim.signal('crank', ...)` then `sim.run(...)`;
`sim.move('time', by=2.5)` naming `sim.run(2.5)`; `sim.trigger('Add
one')` naming `sim.signal('Add one')`; `sim.at(0.5).trigger('Add one')`
naming `sim.at(0.5).signal('Add one')`; in each, the bank unchanged and
the ring's signal still on its way.

    pytest tests/test_clocked_refusals.py -q -k RemovedWords
    E   AssertionError: TypeError not raised        (move, trigger, at().trigger)
    E   ValueError: move('time', ...) names this machine's clock, and Adding declares no time base ...
    6 failed, 1 passed (tests and subtests)

Implemented in `simulation/sim.py`, on a root with a `State` only:
`Sim.move` and `Sim.trigger` raise the refusal, and `_At.trigger` raises
it when registered; the stepped and mechanistic paths keep both words.
The two refusals that told a developer to write `sim.move` (a `dt` over
such a root, and a cadence word on it) now name `sim.signal` and
`sim.run`; `test_clocked_sim.ConstructionTest.test_a_dt_over_a_clocked_root_is_refused`
asserts `sim.signal` where it asserted `requests`. The engine's own
request path (`Clocked.move`) stays, private: only the cost baseline of
`tests/test_machine_cost.py` (1.2) calls it.

## 1.18 The framework's tests on signals and runs

Every `sim.move` and `sim.trigger` on a root with a `State` in the
framework's tests now sends a signal and runs: `test_clocked_sim`,
`test_clocked_solver`, `test_clocked_time`, `test_clocked_register`,
`test_clocked_identity`, `test_clocked_document`, `test_clocked_bounds`
(1.14), `test_clocked_endpoint` (1.15), `test_machine_cost`, and the
clocked roots of `test_ancestor_constraints`, `test_mate_contracts`,
`test_state_color`, `test_mate_existing_joint`, `test_unit_labels` and
`test_when_engines`; `test_controls` has none (its clocked roots refuse
controls). A `move(input, by|to=...)` became `signal(input, by|to=...)`
then `run(1)`; a commit's `value` is read as `commit.signals[input]`, its
`fraction` as its `time` within a run of one second, a request's
`admitted` from the run's `signals`; a literal bank gained the second the
run let pass. The stepped and mechanistic roots keep `move` and
`trigger`. Every test file of the framework that calls either, 40 files,
passed afterwards outside the corpus (1083 passed, 1 skipped), and the
corpus with 1.19.

Tests whose subject was a removed behaviour, rewritten to the new rule:

- `test_clocked_sim.TriggerTest`, all five: an instruction is the named
  signal it states (`Stroke` over two seconds equal, run for run, to
  `signal('crank', by=360, duration=2)`; `Set four` to `signal('operand',
  to=4, duration=0.5)`); `test_the_declared_duration_does_not_reach_the_machine`
  now shows the opposite rule, the declared duration IS machine time (two
  roots differing only in it: after one second the slow one has made one
  stroke and the instant one two, at 0.0; after two they stand alike);
  an unknown name is refused by `signal` with `ValueError` listing the
  inputs and the instructions, where `trigger` raised `KeyError`; a
  child's instruction is signalled as `left.Stroke`.
- `test_clocked_sim.PathEndsTest`, all five: a `Request`'s `origin`, `end`
  and `by` (the input's two ends and the ask) are read as the bank before
  and after the run, the signal's `admitted` and status and the stop's
  `signals`; the ask itself has no counterpart in a `Run`.
- `test_clocked_sim.RequestTest`: `request.input`, `commit.value` and
  `commit.fraction` read as the run's `signals`, `commit.signals` and
  `commit.time`; ten strokes in one request against ten of one are one
  signal over ten seconds against ten runs of one second; the refusals of
  a state, a joint coordinate and both/neither of `to`/`by` are
  `signal`'s.
- `test_clocked_sim.CadenceRefusalTest.test_the_clocked_surface_is_admitted`
  and `test_clocked_time.RefusedNamesTest.test_the_clocked_surface_and_the_clock_are_admitted`:
  `move` and `trigger` left the admitted surface; `test_trigger_is_not_refused_as_a_cadence`
  expects the removed-word `TypeError` naming `sim.signal('Home')`, not
  the instruction resolver's `KeyError`, and still not the cadence
  refusal.
- `test_clocked_sim.ConstructionTest.test_a_dt_over_a_clocked_root_is_refused`:
  the message names `sim.signal` where it named requests (1.17).
- `test_clocked_time.RequestTest`, all seven (the clock moved as a
  request's input): `run(T)` and `run(2T)` reporting their instants; a
  negative run, and one "to" an earlier instant, refused naming the
  instant; `run(0)` committing nothing; a root that declares no time base
  runs one second (the request on its clock was refused); a signal on a
  state or a coordinate refused; a signal on `time` refused naming
  `sim.run`, where both `by` and `to` on the clock were.
- `test_clocked_time.EventsOnTheClockTest.test_a_driver_request_at_a_standing_clock_fires_nothing`:
  a signal of zero duration and `run(0)`.
- `test_clocked_time.BoundsAndTheClockTest.test_a_driver_request_is_clipped_and_a_time_request_is_not`:
  the lift's signal takes its second of clock, so the run of ten periods
  after it ends at 21 s with 21 releases (by hand) where the clock's
  request ended at 20 with 20.
- `test_clocked_document.InstructionTest.test_both_forms_construct_and_both_are_played`:
  `Park` and `Advance` signalled by name and run for their half second,
  their travel read from the run.
- `test_clocked_bounds.RequestTest.test_admitted_is_in_design_units_on_a_scaled_driver`:
  the assertion on `request.by` (the ask) dropped, having no counterpart;
  `test_a_request_stopped_at_zero_travel_is_admitted`: `stop.input` and
  `stop.fraction` read as `stop.signals` and `stop.time`.
- `test_clocked_bounds.ClassificationTest.test_too_many_crossings_is_re_raised_as_the_clocked_refusal`,
  `test_clocked_solver.CrossingMaximumTest.test_more_events_than_the_maximum_are_refused`,
  `test_clocked_bounds.AuthorityTest.test_a_commit_out_of_range_refuses_the_request_by_name`:
  the messages name the moving input and `sim.run(1)`, and say to split
  into shorter runs, where they named the `move`.
- `test_machine_cost.CountingTest`, both: the counting seam over one run
  of one signal (the same counts). `TodayTest` keeps measuring today's
  requests through the engine's own request path, `sim._clocked.move`,
  which `TODAY` and `RECORDS` were taken from.
- `test_state_color.NativeAppearanceAdmissionTest.test_invalid_later_color_preserves_clocked_bank_events_and_earlier_glass`:
  a refused run leaves its signal on its way, so the test replaces it
  with one keeping the input where it stands before going on.
- `test_when_engines.SeatTest`: the two benches' records are the runs'
  (`time` and `signals` of commits and stops, `admitted` from the run's
  `signals`).

Also in this task, the cap on events per run: red,
`test_clocked_solver.CrossingMaximumTest.test_the_maximum_is_judged_over_the_events_of_a_run`
(the joint fixture's teeth, 1200 in one run over two pieces of 600):

    E       AssertionError: TooManyEvents not raised

`Clocked.run_to` now counts the events of each relation over the run and
refuses past `_MAX_CROSSINGS` (`_too_many_in_a_run`), the run committing
nothing; the refusal of more surfaces than the maximum on one piece
stays, its message naming the moving input and a run. Under
`sim.run` split at scheduled instants the count is per engine run, so a
cadence can carry a run past the cap; design "Open Questions", item 3,
is still the pilot's.

## 1.19 The corpus of signals and runs

Red, new `test_clocked_corpus.SignalInventoryTest`, 10 tests, each
removing the machines that carry one feature:

    pytest tests/test_clocked_corpus.py -q -k SignalInventory
    E       AssertionError: 'two signals moving together' not found in []
    E       AssertionError: 'an event landed in the clock' not found in []
    ...   (10 failed)

`tools/generate_clocked_corpus.py`: a script step is `{'signal': {'name':
..., 'to'|'by': ..., 'duration': ...}}` (a name may be an instruction's),
`{'run': seconds}`, `snapshot`, `restore` or `reset`; a run is recorded
as its `origin`, `end`, `commits` (`relations`, `time`, `signals`,
`targets`), `stops` (`coordinate`, `side`, `bound`, `value`, `time`,
`signals`) and `signals` (`input`, `admitted`, `status`), and the bank
after it, which now always holds the clock. Every earlier script became
signals of one second each followed by `run(1)` (the clock's requests
`run(seconds)`, a trigger its named signal and a run of its declared
duration, the by-hand `Stroke` a crank signal over two seconds). The
inventory gained twelve features and renamed nine to the words of
signals and runs (`a signal halted at a numeric bound`, `an end-of-run
judgement refusing a run`, `an instruction signalled BY a travel`, `a run
refused for running backwards`, `a run on the clock no bound halts`, `a
run refused for exceeding the event maximum`, ...). New scripts: `Counter`
adds a signal naming a state (refused) and a zero-duration signal whose
three strokes `run(0)` fires; `Stroke` adds the lift halted beside a
completing crank; new machines `Joint` (two signals together, events
landed in the clock, a replacement, `run(0)`), `Teeth` (the first
correction; a zero-duration signal refused), `LandingOrder` (the
second), `Bilinear` and `Product` (degree two, an event and a halt of
both signals), `Cubic` (degree three refused when signalled). 38 machines,
198 steps, 236,398 bytes; the replay
(`CorpusReplayTest.test_the_framework_reproduces_its_own_corpus`) compares
every field bit for bit. `CoverageGuardTest`, `TriggeredStepTest` and
`TriggerInventoryTest` were rewritten to the new shapes and labels (a
named signal and the run after it in place of a trigger; removing
`UlpPair` and `Signed` no longer loses "two surfaces one representable
value apart", which `LandingOrder` also has). The corpus test file: 48
passed, 290 subtests.

Handed to the viewer's companion: `tests/clocked-corpus.json` as it now
stands. Nothing under `packages/machinome-viewer/` was touched or run;
its replay test of its own copy will disagree with this corpus until the
viewer's phase.

## 1.20 The three machines, as signals and runs

On scratch copies, nothing run or written under `projects/`: the Curta's
`pyproject.toml`, `simulation/`, `STLs/`, `Drawings/` and `CAD/` copied
from its main `f2f429e` (the working tree clean in those paths); the
Enigma's `pyproject.toml` and `simulation/` from its main `4f8b6b7e`
(clean; its tests not run); the car on the existing copy of
`engines-reconstruction` at `03d8ce36`. The spike's scripts rewritten
(`.../scratchpad/machines/curta1.py`, `enigma1.py`, `car1.py`,
`measure1.py`, outputs beside them), each run with this bench's venv, the
copy as working directory, a scratch build directory. "Today" is the
engine's own request path (`Clocked.move`, which `sim.move` called); a
request becomes `sim.signal(input, to|by=..., duration=1/60)` and
`sim.run(1/60)`.

| | Curta: today / signals / one long signal | Car: today / signals / motor in motion | Enigma `Operation`: today / signals / one long signal |
|---|---|---|---|
| requests (runs) | 243 / 243 / 244 | 450 / 450 / 260 | 301 / 301 / 316 |
| events | 238 / 238 / 238 | 9 / 9 / 9 | 40 / 40 / 40 |
| events and values identical to today | - / yes / yes | - / yes / no, by design | - / yes / yes |
| states bit-identical to today | - / yes / yes | - / yes / no | - / yes / yes |
| relations examined | 76320 / 76320 / 76960 | 4550 / 4550 / 2730 | 3641 / 3641 / 3806 |
| `next_event` calls | 57357 / 57357 / 57841 | 2255 / 2255 / 1969 | 3631 / 3631 / 3796 |
| level evaluations | 173533 / 173533 / 174979 | 7113 / 7113 / 6239 | 16895 / 16895 / 17570 |
| kink cuts | 0 | 93 / 93 / 99 | 0 |
| bound clips | 9477 / 5526 / 5549 | 15300 / 1080 / 1120 | 0 |
| bound evaluations | 11456 / 11456 / 11502 | 2160 / 2160 / 2240 | 0 |
| poses | 243 / 243 / 244 | 450 / 450 / 260 | 301 / 301 / 316 |
| quadratic solves | 0 | 0 | 0 |

Against the spike's records (`clock_with_inputs/runs/curta.txt`,
`car.txt`, `enigma.txt`): the Curta's 243 requests, 238 events and 57,357
`next_event` calls, the car's 450, 9 and 2,255 (and 260 runs and 1,969
calls with the motor in motion), the Enigma's 301, 40 and 3,631, are met
exactly, and so is every other counter of the today and signal columns.
The register after the Curta's script is 973 x 2 (`[6, 4, 9, 1, 0, ...]`,
turns `[2, 0, ...]`), the Enigma's final states those the spike printed,
the car's nine events those of today with today's values.

Differences from the spike's records, each a finding:

- **Relations examined with one long signal**: the Curta 76,960 where the
  spike recorded 77,120 (160 fewer, its 160 relations once), the Enigma
  3,806 where it recorded 3,993 (187 fewer, its 11 relations seventeen
  times). Every other counter of those columns is the spike's. A piece
  along which only the clock moves, on a machine no relation of which
  reads the clock, examines no relation (1.9's change); the spike's
  `_advance` examined every relation there. These are the pieces left
  after a long signal arrives a few ulps before a frame's end (241 frames
  for 240, design section 8's rounding). Design section 23 bounds this
  bookkeeping counter and does not pin it.
- **The car's motor in motion**: the same nine events, relations and
  counters as the spike's, and values within a few ulps of its
  (`battery` at the clutch's detach 1505.0000000000005 where the spike's
  was 1505.0000000000007; final `motor_base` 3117.4999999999914 where it
  was 3117.499999999992, `phase` -112.49999999999969 where it was
  -112.49999999999962). The spike moved `battery` at a rate, `origin +
  rate * (t - began)`; here it is one signal over 300 frames, `origin +
  travel * ((t - began) / duration)`, which rounds otherwise. A motor as
  `rate=` is phase 2's; that column differs from today by design (an
  event reads the motor at its own instant), as the spike found.

Milliseconds, counters off, recorded and not asserted (this VM, shared):
the Curta 39.4 / 39.8 / 39.2 ms a crank request or run (pose 24.3);
the car 71.3 / 74.2 ms a frame of two requests or runs and 38.0 ms a
frame of one run with the motor in motion (pose 36 to 37 of each); the
Enigma 0.175 / 0.209 / 0.202 ms (pose 0.03). Construction: Curta 2.5 s,
577 MB; car 9.0 s, 579 MB; Enigma 0.3 s, 518 MB.

## 1.21 Phase end

The simulation suite (`tests/test_clocked_*.py tests/test_simulation_*.py
tests/test_controls.py tests/test_couplings.py tests/test_state_*.py
tests/test_machine_*.py`): **819 passed, 715 subtests passed**.
`tests/test_machine_cost.py`: `TODAY` and `RECORDS` met by today's
request path and by signals and runs; the run with nothing on its way
does no work.

The whole framework suite, once, in the background (17 min 9 s): **4
failed, 5616 passed, 71 skipped, 14754 subtests passed**.

- Not this work's, as before: `test_model_app.ExportTest.test_e2_a_missing_app_fails_the_export_naming_the_class_and_file`
  and `test_snapshot.SnapshotIntegrationTest.test_load_and_prepare_for_the_web_viewer_writes_no_root_scad`
  (no built viewer bundle on the bench),
  `test_profile_documentation.ProfileDocumentationTest.test_released_status_changelog_and_history`.
  The three `test_material_declaration.StepTest` tests passed in this run.
- This work's, left for the manual (task 6.1):
  `test_tutorial_counter.TutorialCounterTest.test_every_companion_test_passes`.
  `machinome test --all` over the tutorial's counter runs
  `docs/tutorial/counter/test_c09_clocked.py`, whose five calls of
  `sim.move` and `sim.trigger` on the clocked counter are now refused
  (`TypeError` naming `sim.signal`). That file is the companion
  `docs/tutorial/09-clocked.rst` includes literally (line 73), and the
  page's prose explains what `sim.trigger('Turn once')` returns (line
  100), so changing the test alone would make the page say one thing and
  show another. The page and its companion are rewritten together under
  the workspace's `skills/write-the-manual/SKILL.md`, which task 6.1
  names; not touched here.

Not run, by the brief: the viewer's suite, whose corpus replay test will
disagree with the regenerated `tests/clocked-corpus.json` until its
companion phase, and the movie's suite, whose recorder still calls
`sim.move` and `sim.trigger` (phase 5) and will be refused on a machine
with a `State`.

## Review of tasks 1.10 to 1.21 (21 December 2026)

By the session that ordered the work, before the commit.

- The simulation suite rerun with `tests/test_mate_existing_joint.py`,
  which the command above leaves out: **843 passed, 743 subtests passed**.
  Only `packages/machinome/` changed; the viewer's and the movie's
  packages, the primary checkout and the projects were not touched.
- Accepted as built, and written into the design and the spec:
  ties at one instant in different names are taken in the sorted order of
  the names (`sim.state`'s order); an event level or a bound reading two
  inputs that both have a zero-duration signal on their way is refused
  when the second is sent.
- Not accepted, carried as task 1.22: under a `sim.run` split at scheduled
  instants the maximum of events is counted per piece and a refusal after
  a scheduled instant leaves the machine at that instant, where the spec
  promises one count for the run and a refused run that changes nothing.
  With it, the test of the refused jump of degree two inside a bound.
- Shown and not decided, for the pilot (design "Open Questions", item 7):
  an integer driver holds a fraction while its signal is on its way
  (`operand` from 1 to 4 over two seconds reads 2.5 after one, and a
  stroke then committed the digit 2).
- The tutorial's companion stays red until task 6.1 (see 1.21).

## 1.22 One run, however it is split

Red, new `test_machine_schedule.WholeRunTest`, 2 tests, on the joint
fixture with the crank signalled through 1200 teeth over two seconds:
with a cadence every half second (four pieces of 300) the run is refused
as it is with none; with `record=50`, a first run of two teeth, and
actions at 1.1 s and 2.9 s, the run is refused in its second piece (1140
teeth counted) after the action at 1.1 was called, and the bank, the
clock, the snapshot, the rings, the dial's pose and the actions still due
stand as before the call, twice over; a run of 0.2 s after it reaches the
action at 1.1 again and reports the crank's signal `active`.

    pytest tests/test_machine_schedule.py -q -k WholeRun
    E       AssertionError: TooManyEvents not raised
    E       AssertionError: {..., 'crank': 2232.000000000002, ..., 'time': 1.1} != {..., 'crank': 72.0, ..., 'time': 1.0}
    E       AssertionError: Lists differ: [1.1] != [1.1, 1.1]

Implemented: `Clocked.run_to(end, asked, fired)` takes the count of
events per relation from its caller; `Sim._run_clocked` gives one count
to every piece, keeps the machine (`Clocked.kept`: the bank, the signals
on their way, every signal's status and where it stood, the signals
replaced and not yet reported, the rings) and the actions registered,
and on a refusal of a piece, or of a signal an `at(t).signal` sends
inside the run, puts them back (`Clocked.put_back`, the kept bank posed
again under the simulation's own marking). An exception from a called
function (`at(t).run(fn)`, a cadence) still leaves the machine at the
instant it was called, as 1.16 built it. The rate memory of phase 2 is
bank, so it is put back with it.

New `test_machine_degree_two.BoundJumpTest` (fixture `SteppedProduct`,
a slide at `10 * floor(a * b / 100)` ranged to 50): with `a` on its way,
`signal('b', ...)` is refused naming the bound, `a, b` and the jump,
nothing changed. It passed when first run: `Bounded.together` built the
refusal in 1.12; no red exists for it.

Simulation suite: 846 passed, 745 subtests; `TODAY` and `RECORDS`
unchanged.

## Phase 2: `rate=` and the memory kept at signal instants

The fixtures of the rate spike's `rate_machines.py` are ported to
`tests/clocked_project/motors.py`, every machine with no time base and
no read of the clock (a `State` each, the engine taking only such trees
until phase 3): `SwitchMotor`, `motor_class(rate)`, `FastMotor` (90
degrees a second and its whole turns), `Engine` (`R = 600`, turns and
sparks), `ReversibleEngine`, `Astrarium`, `MarbleCrank`, `Train` (a
motor, a gear by `ratio=-0.5` from its part, a pendulum
`30 * sin(2 * angle)` of its angle), and the refused `ProductRate`,
`SineRate`, `SineRateUnread`, `RangedMotor`, `Cam` (`floor(abs(angle -
180) / 90)`), `CubicPart` (`floor(angle * gain / 1000)`). The spike's
`reference.py` is the helper at the head of the closed forms in
`tests/test_machine_rate.py` (`trace`, `value_at`, `crossings`,
`multiples`, `root_fraction`, exact rationals).

**Order of work, stated plainly.** 2.1's tests were written first and
seen red. The engine of 2.2 to 2.5 was then written before their tests;
each of those tests was afterwards run against the engine with the
motors switched off (`_compiled_motors` returning nothing, a scratch
edit undone at once), which is the engine before this phase, and failed
there for the reasons below. 2.6's red was shown the same way, with its
own rule switched off.

## 2.1 `rate=` on `drives`

Red, new `tests/test_machine_rate.py`, `WordsTest` (and the fixtures
module, which states the three forms):

    pytest tests/test_machine_rate.py -q
    E   TypeError: DriverDeclaration.drives() got an unexpected keyword argument 'rate'

Implemented in `motion/couplings.py`: `relate(..., rate=)`,
`CoordinateRef.drives` and `Coordinates.drives` (and the driver's own
`drives` in `node/qualified.py`, which `enabled.drives(...)` is) pass
`rate=` on; `_relate_motor` makes the refusals where the class body
writes them, `TypeError` naming what was written: a rate that is neither
a finite number nor a law factory; a rate moving several coordinates or
a repeated child ("a rate moves ONE part"); a number with several
sources (naming them, "a law factory"); a position (`law=`, `ratio=` or
`offset=`) on a relation whose sources name its own part ("Only its rate
may read the part it moves"); `ratio=` beside a rate of several sources.
A motor's record (`_motor_record`) poses its part by `MotorLaw`, the
position its relation states plus what the rate has carried, from every
source but the part itself; the rate law factory is called once at
realization with the realized owners. A committing relation of the same
class body may name a part a motor of that body moves as a source
(`_moved_by_a_motor`). `WordsTest`, 5 tests, green.

## 2.2 The memory, the captures, the chain, the pose

`simulation/clocked.py`: `_compiled_motors` compiles every motor of the
tree (`_Motor`): its part's qualified id, its sources (drivers, states,
the part itself), its position as an expression, its rate law applied
once to symbols, each jump of it a branch kept as memory, the skeleton,
what it reads, its switches, and the closed form `position + carried +
(time - since) * (rate_then + rate_now) / 2` as one graph over the bank.
The memory lives in the bank under ids minted under the prefix `_rate`
(lengthened by a leading underscore while a declared id starts with
it): `_rate<n>_carried`, `_since`, `_rate`, `_b<k>`. It is not in
`sim.state` (`Clocked.state` leaves it out), `state=` refuses it, a
snapshot carries it. Every motor is captured at construction.
`Clocked.pose` sets each motor's `MotorLaw.carried` from the bank
before the tree is posed, so a part driven from a motor's part (a gear
by `ratio=`, a pendulum by a law of its angle) is posed through its own
relation.

Captures (`Clocked._capture`, `_captured`): at a run's start, the motors
whose rate reads an input a signal starts to carry there; where a piece
ends, those whose rate reads an input whose signal arrived or was halted
there (`_path` now returns, per piece, the inputs that stop moving at
its end); at an event, those whose rate or switches read a state the
event wrote, what was carried read before the event and the rate after;
and where a switch of the rate law changes branch. A switch is the
simulation's own relation (`_Capture`), located as an event is, firing
on a change of branch either way, writing nothing, never reported nor
counted as an event, but counted against the maximum of a run.

Tests, `test_machine_rate.py`: `MotorTest` (the switched motor; the
engine switched; a glide in one run; split across runs; the key off
during a glide; through zero rate; the marble crank), `ChainTest` (the
rotor, the gear and the pendulum after 0.5, 1.75 and 4.75 s),
`MemoryTest` (the memory not in `sim.state`, carried by a snapshot, a
restore putting the part back, a replay from the restore arriving where
the first did; `state=` refusing a memory id). Every position at every
scripted instant equals the closed form rounded once, bit for bit.

Red, against the engine with the motors switched off:

    pytest tests/test_machine_rate.py -q
    E   AssertionError: 0.0 != 60.0           (and 120.0, 45.0, 157.5, 427.5)
    E   ClockedError: (crankshaft.turn, turns) commits turns: its source 'crankshaft.turn' is neither a declared driver nor a declared state of this tree.   (7)
    14 failed, 7 passed

## 2.3 Events reading a motor's part

A committing relation reading a motor's part is compiled over the
part's closed form (`_through_motors`): its level reads the bank ids
that form reads (`read_ids`), the clock among them whatever the root's
time base, and `rated` names the inputs it reads only through a rate,
which cannot move it while the clock stands. Its law is called with the
part's value at the event. Located by the solver of phase 1: affine in
the clock while the rate stands, of degree two while it glides.

`test_machine_rate.EventTest`, 6 tests, every event in order and within
`1e-14` of the exact root, every checked position bit-identical: a turn
counter on the switched motor (5 turns); turns and sparks of the engine
switched (46 events); turns and sparks while the throttle glides (9
events over the script, quadratic solves counted); the backward counter
through zero rate at `0.6127`, `1.3873`, `2.0` (rounded to four places
from the exact roots); `law=` and `rate=` together standing at `720.0`,
`900.0`, `315.0` with their turns at `8/7` s and `4` s; the astrarium's
`halts` at `10.0` and `25.333333333333336` (`76/3`, one double past the
nearest). The astrarium's positions stand `0, -2, -1, -1, -1` doubles
from the closed form at its five checks: the weight releases the shaft
at 20 s on the first instant the switch's level reads released, one
double late, as the spike recorded ("the astrarium 1 to 2 ulps"); the
test pins those numbers. `ScenarioTest`, 4 tests, the requirement's
scenarios: 360 from `360 * key * throttle` switched; exactly 360 from
the throttle gliding 0 to 1 over two seconds; 30 then 60 from a position
and `10 * running`; two commits at `4.0` and `8.0`.

Red, against the engine with the motors switched off: 11 failed
(`ClockedError ... is neither a declared driver nor a declared state`,
and `0.0 != ...`).

## 2.4 A motor nothing reads costs nothing

`test_machine_cost.MotorTest`: `motor_class(6)` and `motor_class(6000)`,
switched on and `run(0)`, then one run of 10 s, one of 1000 s, 60 runs
and 6000 runs of `1/60`: the counters read `requests` and `poses` equal
to the runs and every other counter zero (no relation examined, no
`next_event` call, no level evaluation, no solve), and the shaft stands
at `float(Fraction(rate) * Fraction(sim.time))`, bit for bit. Red,
against the engine with the motors switched off: `0.0 != 60.0`,
`0.0 != 599.9999999999736`, ... (8 subtests). Milliseconds, counters
off, recorded and not asserted (this VM): 0.070 to 0.081 ms a run at
either rate, whatever the length of the run, the pose included (the
spike: about 0.06 ms a request).

## 2.5 Refused by name, nothing changed

`test_machine_rate.RefusalTest`, 7 tests:

- `Sim(SineRate())` refused, `ClockedError`: the counter reads
  `crankshaft.turn`, which `throttle drives crankshaft.turn` moves at
  `600.0 * sin(throttle)`, curving as `throttle` moves
  (`_Motor.readable`, at construction).
- `Sim(RangedMotor())` refused: the slide's high bound reads a part a
  motor moves; a stop halts signals and never the clock (`_Chains._law`).
  Kept until the count of task 3.4 is brought to the pilot.
- `Cam`, the throttle signalled over a second: refused when sent, naming
  `abs((crankshaft.turn - 180))`, the part and the motor; switched in
  zero time it is admitted (1200.0 after a second).
- `ProductRate`, `key` gliding, then `throttle` signalled with a
  duration: refused naming the motor, its rate `((600.0 * key) *
  throttle)`, `key, throttle` and "multiplies"
  (`Clocked._refuse_gliding_rates`).
- `SineRateUnread`, the throttle signalled over a second: refused, "curves
  as throttle glides"; switched in zero time, admitted, and the part at
  `600 * sin(2)` after a second.
- `CubicPart`, the throttle and then `gain` gliding: refused when `gain`
  is sent (degree three), naming the level, the part and the motor.
- `Astrarium` held at 20 s, the wind signalled 0 to 2 over 4 s (half a
  degree a second against the shaft's one): the run refused,
  `TooManyEvents`, naming `(enabled, wind, shaft.turn) drives shaft.turn`
  and `((shaft.turn - wind) < 10)`, "retreats more slowly"; the bank, the
  snapshot and the shaft as before.

In each refusal of a signal the bank is unchanged and a run after it
reports only the signals already on their way. Red, against the engine
with the motors switched off: every one failed (`ClockedError ... is
neither a declared driver nor a declared state`, `ClockedError not
raised`, the message not naming the motor).

## 2.6 Zero duration on an input only a rate reads

`test_machine_signals.ZeroDurationTest`, 3 new tests: `SwitchMotor`
switched on in zero time after two seconds stands at 0.0 after `run(0)`
and at 6.0 a second later, and switched off holds at 6.0; `Engine`'s
`key` and `throttle` both switched in zero time at once, a counter
reading the crankshaft, are admitted and the crankshaft stands at 600.0
two seconds later with one turn counted; `MarbleCrank`'s `angle`, which
the motor's position reads, is still refused in zero time.

Red, with the rule that an input read only through a rate cannot move a
level while the clock stands switched off (`_locate` and
`_refuse_moving_together`):

    pytest tests/test_machine_signals.py -q -k ZeroDuration
    E   ClockedError: (crankshaft.turn, turns) commits turns: its event level reads key, throttle, which signals of zero duration would move together before the clock starts, ...
    1 failed, 6 passed

The part does not leap by construction: a motor whose rate reads the
input is captured where the signal starts, so on the piece of zero
duration `time - since` is zero.

## After 2.6

Simulation suite (with `tests/test_mate_existing_joint.py`): **882
passed, 857 subtests**. `tests/test_running_*.py`: 514 passed, 684
subtests, unchanged by `couplings.py`. `TODAY` and `RECORDS` of
`tests/test_machine_cost.py` unchanged.

## Review of tasks 1.22 and 2.1 to 2.6 (21 December 2026)

By the session that ordered the work, before the commit.

- Rerun: the simulation suite **882 passed, 857 subtests passed**;
  `tests/test_running_*.py` **514 passed, 684 subtests passed**. Only
  `packages/machinome/` changed.
- The engine for 2.2 to 2.5 was written before its tests, each test then
  shown failing with the motors switched off; recorded above by the
  builder. Accepted as shown, not as the order the tasks ask for.
- Accepted as built and written into the design (section 9, "As built")
  and the spec ("A motor is a relation with `rate=`"): a rate reads its own
  part only to switch; the four refusals at construction; switches counted
  toward a run's maximum; an event names a motor's part only where the
  motor is stated earlier in the same class body.
- For task 2.9: the car's events and its motor are stated in one class
  body (`pobeda-car-1955/simulation/car.py`), so that last limit should not
  bind there; if it does, it is reported and not worked around.

## 2.7 `Play` on the engine

New fixtures `tests/clocked_project/plays.py`, every machine with a
`State` (a button counting its presses, which no play reads):
`PlayTrain` (the shape of `tests/test_running_play.py`'s, `x` carrying
`y` carrying `z`, ten degrees either way), `BoundedTrain` (the same, `z`
stopped at 20 degrees either way), `wheel_pack(...)` (the vault lock's
wheel pack, `Locks/Vault_with_combination_lock`, `simulation/vault.py`
and `kinematics.py`: the dial carrying `wheel3`, `wheel2`, `wheel1` with
the contacts computed as the vault computes them, a cam the dial turns,
a pointer at `-2` times the last wheel, a motor input nothing in the
chain reads, optional ranges on the last wheel or the pointer),
`Measured` (`Play(-329, 3)`), and the refused `OrdinarySource`,
`Branched`, `Cycle`, `Ambiguous`, `InvalidRest`. Each keeps the running
fixtures' rest-default guard in `simulate()`.

Red, new `tests/test_machine_play.py`, 21 tests:

    pytest tests/test_machine_play.py -q
    E   machinome.motion.couplings.CouplingError: (x, y.turn) drives y.turn, stated by PlayTrain: it reads y.turn, the coordinate it drives, and a relation that reads its own driven end states INCREMENTS ... which only a run integrates. Declare time = Time.running() on the root ...
    21 failed

Built:

- `motion/couplings.py`: a play in a tree with a `State` and no running
  time base binds nothing at rest, as under a running root
  (`_play_under_the_engine`); everywhere else the refusal stands, so a
  play on the stepped path is refused as before.
- `simulation/clocked.py`: `_compiled_plays` finds every play of the
  tree, refuses by name a source that is neither a declared input nor
  the follower of another play, a chain reaching a follower from itself,
  one source of two plays and a follower another relation drives too,
  and orders the plays along their chain. Each keeps `held` under an id
  minted with `_memory_prefix(taken, '_play')` (`_play<n>_held`), in
  `self._memory`: not in `sim.state`, refused by `state=`, carried by a
  snapshot. `held` starts where the rest render left the follower (a
  follower left unbound is refused, the running engine's own rule), and
  a start outside `[source - high, source - low]` is refused, `state=`
  included. The follower is `max(source - high, min(held, source - low))`,
  composed down the chain into one graph over the bank. The pose binds
  each follower from it before anything renders, as the running engine
  binds its retained coordinates (`_HeldBinder`, a `RunBinder`), so a
  rest-default guard finds it bound and the enumeration leaves the play
  to the engine; `Sim` releases the followers a previous simulation over
  the same tree posed (`release_followers`). `Clocked._capture` holds
  every play whose chain an input of `inputs` starts, where its follower
  stands: at a run's start, where a piece ends with the signal arriving
  or halted, and at the instants `sim.at` splits a run at. A bound
  composes a follower through the play's formula over its source's chain
  and the held id (`_Chains`), so a stop through the chain halts the
  signal on the chain's input and no other. The inputs a play chain
  places a part from are positions read (`_placed`), so a signal of zero
  duration on one is refused.

Green: 22 passed (with `test_a_new_simulation_over_the_same_tree_starts_at_rest`
added after), 118 subtests. With the captures switched off (each play's
input made unmatchable, a scratch patch): 85 failures over 11 tests
(the flank and the reversal, the chain against the running engine, the
recollected clearance, the memory). Without the release, a second `Sim`
over a posed tree is refused for a follower outside its interval.

What was compared with the running engine, on one-way signals of one
second each (`dt=1`, one tick a move): `PlayTrain` against
`test_running_play.PlayTrain` over `by` 100, -5, -30, 47.5, and the
wheel pack against `test_running_play_review.machine()` over the
review's seeded path of 40 targets; every follower, the dial, the cam
and the independent motor bit for bit, and every signal's status.
`by` 100 then -5 gives `x, y, z` = 100, 90, 80 then 95, 90, 80, as the
running test asserts. The review's stops scenario (the motor by 7 and
the dial to 100 together, the last wheel ranged to 20) gives the dial
`blocked` at 50 with the motor `completed`, the wheels 40, 30, 20, and
the same admitted travel as the running engine; pushed again `blocked`
at zero travel; `-9` completes with no stop and the last wheel at 20;
`-100` blocked at -50 with -40, -30, -20. The spec's scenarios: the
pickup through 3 to 1590 and back to 1580 holds 1587 exactly; backward
across the 332 degrees of clearance the wheel stands at 1587 until the
dial passes 1258 and then at `dial + 329`, 1329 at 1000; two gaps of ten
with the second stopped at 20 halt `x` at 40 with 30 and 20; split
signals equal one; a snapshot restored and replayed, in the same
simulation and a new one, gives the same bank; a refused run (its
judgement made to raise) leaves bank, memory, wheels and records as
they were.

Differences found, none in a play's follower:

- The vault's contacts as the vault computes them
  (`end - 360 + 0.02`, `start - 0.02`) are not the review test's
  decimals (`-328.77881080000003` for `-328.7788108`), so the comparison
  with the running engine uses the running fixture's contacts.
- The pointer, an ordinary relation after the chain (`ratio=-2`), is
  posed by the engine as exactly `-2` times the last wheel; the running
  engine adds up its increments tick by tick and stands a few ulps away
  at 37 of the 40 targets (`-2782.9495292` where the engine's is
  `-2782.9495291999997`); the engine's equals `-2 * wheel1` at all 40.
  The test pins the engine's pointer to `-2 * wheel1`.
- The design's "between two captures a signal moves its input one way"
  held in every case met: a source that is another play's output moves
  one way while its own source does, and a signal replaced inside a run
  (`sim.at(1.0).signal(...)`) starts a new piece with its capture
  (`test_a_reversal_sent_inside_a_run`: `x` to 100 then back to 50, `y`
  60 and `z` 70).

Not built, not asked: an event reading a follower (a committing
relation's sources are drivers, states and motors' parts; a follower is
refused there as before), and the play's lines in `described()` (task
4.2), so two wheel packs differing only in their contacts share an
identity unless a bound reads the chain.

### Found on the way: a motor restored from a snapshot taken during a glide

A snapshot carries no signal. Restored, a snapshot taken while a
motor's rate glided left the motor's memory as captured at the glide's
start, so the part went on at the trapezoid of the glide rather than at
the rate where the input now stands. `SwitchMotor`: the current from 1
to 0 over half a second, a snapshot a quarter of a second in, restored,
one second on: 20.625 where the closed form is 19.125 (16.125, then 3
degrees a second), in the same simulation and in a new one. Red, new
`test_machine_rate.MemoryTest.test_a_glide_ends_where_a_snapshot_taken_during_it_is_restored`:

    E   AssertionError: 20.625 != 19.125      (2 subtests)

Fixed in `Clocked.restore`, by design section 8's rule that a motor is
captured where a signal on its source ends: a motor whose rate at the
restored bank is not the rate it was captured with was gliding, and is
captured at the restored instant. Its part stands bit for bit where it
stood (16.125). The memory after such a restore is therefore not the
snapshot's memory: `sim.snapshot()` after it differs from the snapshot
restored in the motor's memory ids, never in a declared value or a
part's position. A motor that was not gliding, and every machine with
no motor, restore exactly as before.

## 2.8 The corpus

Red, new `test_clocked_corpus.MemoryInventoryTest`, 7 tests, each
removing the machines that carry one feature:

    pytest tests/test_clocked_corpus.py -q -k MemoryInventory
    E   AssertionError: 'a motor nothing reads' not found in []
    E   AssertionError: 'a motor an event reads' not found in []
    E   AssertionError: 'a rate gliding through zero' not found in []
    E   AssertionError: 'a position and a rate on one relation' not found in []
    E   AssertionError: 'a chain of plays' not found in []
    E   AssertionError: 'a signal halted through a chain of plays' not found in []
    E   KeyError: 'SwitchMotor' / 'BoundedTrain'   (a bank carrying the memory)

`tools/generate_clocked_corpus.py`: six features in `REQUIRED`; the
modules `motors` and `plays`; five machines: `SwitchMotor` (unread,
switched in zero time, a glide off, a snapshot restored during the
glide), `FastMotor` (its turns counted, the first while the rate
glides), `ReversibleEngine` (the throttle from 1 to -1 with the key on,
turns and backs), `MarbleCrank` (a position and a rate, the angle
signalled while it runs), `BoundedTrain` (halted at 40 through both
clearances, released to 25, halted at -40, a signal across a snapshot,
a reset). Every recorded bank is now the whole bank a snapshot carries,
sorted (`banked`), so a replay can pose a motor's part and a play's
follower; for a machine with no memory it is `sim.state`, and the 38
machines already recorded are byte for byte as they were (the file
gains 1303 lines and loses none). The document does not publish rates
and plays yet (phase 4), so what a machine states is read off its class
(`_memory_of`, as `_through_a_port` reads its ports) and what it does
off the recorded memory: an id of a recorded bank the document declares
no driver, state or clock for. 43 machines, 233 steps, 266,539 bytes.

`CorpusReplayTest.apply` compares the whole bank (`sim.snapshot().values`)
where it compared `sim.state`. Two inventories of 1.19 name the new
machines among those carrying their feature: `a zero-duration signal
admitted` (`SwitchMotor`, `ReversibleEngine`, `MarbleCrank`) and `a run
of zero seconds` (`SwitchMotor`); `a motor an event reads` names
`MarbleCrank` with the two engines. The corpus test file: 55 passed,
343 subtests.

Handed to the viewer's companion: `tests/clocked-corpus.json` as it now
stands. Its banks carry `_rate<n>_*` and `_play<n>_held` ids the viewer
has no document entry for until phase 4; nothing under
`packages/machinome-viewer/` was touched or run.

## 2.9 The three machines again; the car with `rate=`

The scripts of 1.20 run again, unchanged, on the same scratch copies,
one at a time, with this bench's venv (outputs beside the first ones:
`.../scratchpad/machines/curta2.txt`, `car2.txt`, `enigma2.txt`). Every
counter of every column equals 1.20's: the Curta 243 / 238 / 57,357
(and every other row), the car 450 / 9 / 2,255 and 260 / 1,969 with the
motor in motion, the Enigma 301 / 40 / 3,631; every event, value and
state the same, the rows identical.

The car with its motor as `rate=`, on a further scratch copy
(`.../scratchpad/car_rate_copy`, the diff in
`.../scratchpad/machines/car_rate.diff`). The motor the car makes by hand
is the starter's: the page advances the driver `battery` while the
switch is closed, and the states `motor_base` and `extra_base` keep
where the starter and the hand pickup stood when the switch made or
broke. Rewritten with the ratified words and nothing else:

- `closed.drives(powertrain.starter.motor.shaft.spin, rate=-STARTER)`
  after the switch's two commits, `STARTER = 75 * 129 / 9` degrees a
  second (the crank at 75 a second, the page's own speed and 1.20's);
  it replaces `(battery & motor_base & closed).drives(...,
  law=-(m + b * c))`;
- `battery` and `motor_base` are gone; the switch's commits read
  `press & pickup & extra_base` and write `(closed, extra_base)`;
- the crank and the four commits that read the crank (the clutch's two
  and the gear's engagement and withdrawal) read the starter shaft in
  place of `battery & motor_base`, and `crank_angle` in
  `powertrain/gearbox/engagement.py` takes it (`-s * 9 / 129 + x + e * c
  + running`), `engage` and `withdraw` with it.

Construction is refused, by the limit of design section 9 (the second
refusal at construction) and "Open Questions", item 1:

    ClockedError: Powertrain.Engine.Crank: joint 'spin' -- the coordinate 'Powertrain.Engine.Crank.spin' -- declares a low bound, and the coordinate 'Powertrain.Engine.Crank.spin' is moved by closed drives powertrain.starter.motor.shaft.spin, stated by PobedaCar, a motor. A stop halts the signals its level reads and never the clock, and a motor's part goes on with the clock: there would be no signal for this stop to halt. ...

The range is the car's brake freeze of the crank,
`pobeda-car-1955/simulation/car.py` lines 390 to 392 of the copy at
`03d8ce36`:

    powertrain.engine.shaft.spin.constrain(
        range=drum_stop((brake, hand, detached, slope, on_road), crank_free)
    )

`drum_stop` (`running/braking/stops.py`, line 13) states both sides as
`Bound`s reading the own coordinate; collected instead of raised (a
diagnostic, nothing run with it), they are the only two of the car's 34
bound levels the motor stops: 32 compile. With the hand-made motor this
stop halted the page's `battery` signal ("Drive held by brakes" in
`app/useStarter.tsx`); with the starter as a motor there is no signal
for it to halt. The rewrite stops there: no events or states were
recorded against the hand-made motor's, and the run from rest to 60 s
with the motor on by default was not made. Read off the model and not
measured: no event level of the car reads the starter shaft or the crank
(they read `press`, `clutch_pedal`, `shift` and `select`), and the rate
`-STARTER * closed` has no switch, so such a run would fire no event and
no switch of the rate law.

## 2.10 Phase end

The simulation suite (`tests/test_clocked_*.py tests/test_simulation_*.py
tests/test_controls.py tests/test_couplings.py tests/test_state_*.py
tests/test_machine_*.py tests/test_mate_existing_joint.py`): **912
passed, 1030 subtests passed** (882 before: 22 in
`test_machine_play.py`, one in `test_machine_rate.py`, seven in
`test_clocked_corpus.py`). `tests/test_machine_cost.py`: 7 passed, `TODAY`,
`RECORDS` and the motor's zeros as recorded. `tests/test_running_*.py`:
**514 passed, 684 subtests passed**, unchanged.

The whole framework suite, once, in the background (19 min 20 s;
`.../scratchpad/whole-phase2.txt`): **5 failed, 5684 passed, 71
skipped, 15069 subtests passed**. Four are the known ones: the two of a
viewer bundle the bench has not got
(`test_model_app.ExportTest.test_e2_...`,
`test_snapshot.SnapshotIntegrationTest.test_load_and_prepare_for_the_web_viewer_writes_no_root_scad`),
the manual's status page
(`test_profile_documentation...test_released_status_changelog_and_history`)
and `test_tutorial_counter` (task 6.1). The three
`test_material_declaration.StepTest` tests passed. The fifth was this
phase's: `test_core_names_no_split_words` flagged the adjective of the
split twice in `Clocked._refuse_gliding_rates` (its docstring and its
message, written in task 2.5, committed in `34fb8192`). Both reworded,
the behaviour and the refusal unchanged; the gate and
`test_machine_rate.py` pass (44 passed), and the simulation suite again
912 passed, 1030 subtests. The whole suite was not run a second time.

## Review of tasks 2.7 to 2.10 (21 December 2026)

By the session that ordered the work, before the commit.

- Rerun: the simulation suite **912 passed, 1030 subtests passed**;
  `tests/test_running_*.py` **514 passed, 684 subtests passed**;
  `tests/test_core_names_no_split_words.py` passes after the rewording.
  Only `packages/machinome/` changed.
- Accepted as built and written into the design (section 8, "As built")
  and the spec: restoring a snapshot taken while a rate glided ends the
  glide there.
- Task 2.9 stays unticked. The car with its starter as `rate=` meets the
  refusal of design "Open Questions", item 1, on its own model: the
  brake's freeze of the crank is a range on a part after the motor. A
  further probe on the scratch copy states that freeze in the motor's
  rate law, which is what the refusal's message says to write; its result
  is recorded below when it is in, and the treatment is the pilot's.

## 2.9, continued: the car's brake freeze stated in the motor's rate law

A third scratch copy, `.../scratchpad/car_rate_law_copy`, copied whole
from `car_rate_copy` (its `_build` with it). Only
`pobeda-car-1955/simulation/car.py` changed; the diff against
`car_rate_copy` is `.../scratchpad/machines/car_rate_law.diff`. Every
script run with this bench's venv at `725a0c14`, the copy as working
directory, one process at a time (`env -C <copy>
.../WTs/unified-model/.venv/bin/python <script>`); scripts and outputs
in `.../scratchpad/machines/` (`car_law1.py`, `car_law_compare.py`,
`car_law_freeze.py`, `car_law_60.py`, each with its `*_law.txt` and
`*_hand.txt`; `hand` is the same script on `car_copy`, the hand-made
motor, unchanged). Nothing framework-side changed.

**The model.** The range on the crank is removed:

    powertrain.engine.shaft.spin.constrain(
        range=drum_stop((brake, hand, detached, slope, on_road), crank_free)
    )

and the starter's motor becomes a relation of six sources whose rate law
is the car's own `crank_free`:

    (closed & brake & hand & detached & slope & on_road).drives(
        powertrain.starter.motor.shaft.spin,
        rate=lambda *_: lambda c, p, h, d, k, r: -STARTER
        * c
        * crank_free(p, h, d, k, r),
    )

The five declarations it reads (`brake`, `hand`, `on_road`, `detached`,
`slope`) are moved, unchanged, above it: a committing relation names
the motor's part only where the motor is stated earlier in the same
class body (the clutch's two commits and the gear's two read the
starter shaft), and the rate law must name the five. No other line
changed; every other range of the car stays.

Constructed (`car_law_probe.txt`): 94 drivers, 11 states, 10 committing
relations, **32 bound levels** (the two refused sides gone), one motor,
its memory `_rate0_carried`, `_since`, `_rate` and three branches: the
rate law's switches `(brake < 59.9999999)`, `(hand < 23.9999999)` and
`(abs(slope) > 0)`; its rate reads `closed`, `detached` and `on_road`
outside a switch. Construction 15.9 s here against 15.1 s for the
hand-made car in the same session (9.0 s in 1.20; the VM's load, not the
model).

**What else turned the crank.** In `car_copy` one relation moves the
crank, `(battery & pickup & motor_base & extra_base & closed &
running_turn).drives(powertrain.engine.shaft.spin, law=crank_angle)`,
`(m + b * c) * 9 / 129 + x + e * c + running`: the starter through
`battery` (an input), the hand pickup `pickup` (an input, while the
switch is closed), `running_turn` (an input, always), and the states
`motor_base`, `extra_base`, `closed`, which the switch's commits write
continuously. Nothing else in the tree drives the crank. With the range
each of the three inputs was halted by the freeze: on `car_copy` with
first gear engaged, the clutch closed, the brake seated and the switch
closed, `pickup` by 360 over 1 s and `running_turn` by 360 over 1 s each
stop at once, `STOP coordinate=Powertrain.Engine.Crank.spin side=high
signals={'pickup': 0.0}` (`{'running_turn': 0.0}`), status `blocked`,
crank 0 (`car_law_freeze_hand.txt`, D). On the law copy the same two
signals complete: crank +360.0, gearbox output +115.57669441141498,
starter shaft 0 (`car_law_freeze_law.txt`, D). **Nothing holds them
now.** No coordinate they reach stands before the motor: `pickup`
reaches only the crank and `powertrain.starter.drive.hub.spin`, whose
relation reads `starter.drive.clutch.spin`, which the starter shaft
drives (`powertrain/assembly.py`, line 24); `running_turn` reaches only
the crank. A range on either would read a part the motor moves and be
refused as this one was; a `Driver`'s range is numbers. The ratified
words have no way to state the freeze on those two inputs; the model is
not changed for them. On the page, `useStarter.tsx` lines 55 to 57 stop
its own `pickup` animation where `brakeState(bank).coupled && rearHeld`.

**The script of 1.20, motion mode** (`car_law1.py`: the phases of
1.20's motion column, each input signalled over its frames,
`sim.run(1/60)` a frame; `battery` signalled once on the hand-made car,
none on the law copy). Both: 9 events, 0 stops, 260 runs, 5 frames
beyond 255. The hand-made car's counters equal 1.20's motion column
(2730 / 1969 / 6239 / 99 / 1120 / 2240). Event by event
(`car_law_compare.txt`): the relations, the instants (bit for bit), the
inputs where they fired and every value written are identical, except:

| event | state | hand-made | rate law | |
|---|---|---|---|---|
| clutch detach, t=1.4000000000000006 | `phase` | 51.87500000000003 | 51.875000000000036 | 1 ulp |
| gear approach, t=2.0749999999999975 | `alignment` | -4.240487514863267 | -4.24048751486327 | 4 ulps |
| gear entry, t=2.1999999999999975 | `phase` | 51.87500000000003 | 51.875000000000036 | 1 ulp |
| clutch seat, t=2.899999999999996 | `phase` | -112.49999999999969 | -112.49999999999963 | 4 ulps |

and `motor_base` (-761.4583333333334 at the make, 3117.4999999999914 at
the break) exists only in the hand-made car. Final states: identical but
`phase` (4 ulps above). Frame by frame over 260 frames: the clock
identical in all; the starter shaft identical in 120, the crank in 126;
the largest difference 4.55e-13 on the shaft (23 ulps) and 5.68e-14 on
the crank (26 ulps). Against `-STARTER * (t - t_make)` between the make
and the break, rounded once from the floats of the frame's clock and the
make: the law copy's shaft equal in 191 of 260 frames, never more than
1 ulp off; the hand-made shaft (`-(motor_base + battery)`) in 112, up to
23 ulps. Final crank 217.49999999999943 against 217.4999999999994,
shaft -3117.499999999992 against -3117.4999999999914 (`motor_base`).
The today and single columns of 1.20 advance `battery` in requests
between the inputs' and are not this script; their phase at the detach,
52.50000000000011, is 1.20's by-design difference.

Counters, the same script (hand-made / rate law): requests 260 / 260,
relations examined 2730 / 2484, `next_event` calls 1969 / 745, solves
1969 / 745, level evaluations 6239 / 2567, kink cuts 99 / 99, bound clips
1120 / 588, bound evaluations 2240 / 1176, quadratic solves 0 / 0,
events 9 / 9, commits 9 / 9, poses 260 / 260. The four commits that read
the starter shaft are no longer examined on every piece: their levels
read `clutch_pedal` and `shift`, and only `battery` moved on every piece.
Script time with counters on 9.6 s / 9.8 s (the pose dominates, as in
1.20).

**The freeze** (`car_law_freeze.py`): from rest, `clutch_pedal` to 140
(0.5 s), `select` to 12 (0.25 s), `shift` to -24 (0.5 s), `clutch_pedal`
to 0 (0.5 s), `brake` to 60 (0.5 s; halted at 59.99999999999999 by the
service rod's stop, `Chassis.Brakes.Service.rod.slide`, which
`SEATED = 60 - 1e-7` admits), `press` to 36 (0.75 s; `closed` 1 at
t=2.958333333333333). States: `closed` 1, `detached` 0, `slope`
0.3210463733650416. Then 2 s with the switch closed: on the law copy the
shaft, the crank and the output stand at 0.0 at every half second; on
the hand-made car the `battery` signal is halted at once
(`STOP t=3.0 coordinate=Powertrain.Engine.Crank.spin side=high bound=0.0
value=0.0 signals={'battery': 0.0}`). From that snapshot (t=5.0):

- **A, the brake released** (to 0 over 1 s): the rate switches where
  `brake < 59.9999999`, at 5.000000001666667, 2.37e-16 s after the exact
  crossing (`(b0 - SEATED) / b0` of 1 s); from that landed instant,
  rounded once, the shaft is bit-identical at every quarter second to
  t=7.0 (-2149.999998208333, crank 149.999999875); against the exact
  crossing 5 ulps at the first quarter, then 2, 2, 1, 1, 1, 1, 1. On the
  hand-made car the range halts BOTH the brake's signal and a new
  `battery` signal at 0 admitted (its level reads `brake`, section 11):
  the brake cannot be released while the starter pushes, and nothing
  moves.
- **B, the clutch opened** (to 140 over 1 s): the detach event at
  t=5.3 (`clutch_pedal` 42.00000000000001) captures the motor; the shaft
  is `-STARTER * (t - 5.3)` bit for bit at all seven checks to t=7.0
  (-1827.5000000000002; crank 127.50000000000003, 1 ulp off its own
  closed form at the last), the output still. Hand-made: `battery`
  halted at t=5.0 before the detach, and a halted signal does not
  resume: nothing moves until the page sends another.
- **C, the lever withdrawn to neutral** (to 0 over 0.5 s): the
  withdrawal commit at t=5.458333333333333 writes `slope` 0; the shaft is
  `-STARTER * (t - 5.458333333333333)` bit for bit at all three checks.
  Hand-made: as B.

**What a page loses.** With the range a run halted by the freeze
reports a `Stop` (coordinate `Powertrain.Engine.Crank.spin`, side, bound,
value, and in `signals` the halted `battery` or `pickup` where it
stood) and the signal's status `blocked`. The app reads it in
`useInstallation.tsx` (`write`, lines 118 to 147): where
`machine().move(input, {to})` ends short of `to` on `battery` or
`pickup` it shows "Rear drums held. Release both brakes or open the
clutch to crank." Its "Drive held by brakes" (`useStarter.tsx` line 86)
does not read the stop: it is `locked = brakes.coupled && rearHeld`
(`useInstallation.tsx` line 57) from `brakeState(bank)` in
`readings.ts`, which reads `brake`, `hand`, `detached` and `slope`. With
the freeze in the rate law no stop and no blocked signal is reported:
the starter's switch is closed and the motor stands. What says so is the
rate law itself over `sim.state`: `closed == 1` and `crank_free(brake,
hand, detached, slope, on_road) == 0`, every one of them in
`sim.state`; the app's `locked` is that condition less `on_road` and
less `closed`. What the page loses besides is the crank's angle:
`readings.ts` computes `crank(b)` from `motor_base` and `battery` (five
panels read it), and `sim.state` holds neither the starter shaft's
position nor the motor's memory (its 106 keys are the inputs, the
states and `time`); the angle is the part's position, which only the
pose gives. Nothing in the app was changed.

**From rest to 60 s** (`car_law_60.py`; counted once, timed once with
the counters off):

| | events | busiest relation | rate-law switches | wall (counters off) | relations examined | `next_event` | solves | level evals | bound clips | bound evals | kink | quadratic | requests / poses |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (i) law: the switch pressed at rest (`press` to 36 over 0.75 s), one run of 60 s | 3 | 1 | 0 | 37.8 ms | 36 | 15 | 15 | 209 | 2 | 4 | 0 | 0 | 1 / 1 |
| (i) hand-made: the same, `battery` signalled over the 60 s | 3 | 1 | - | 38.3 ms | 40 | 33 | 33 | 263 | 6 | 12 | 0 | 0 | 1 / 1 |
| (ii) law: `Sim(node, state={'closed': 1})`, one run of 60 s | 0 | 0 | 0 | 38.7 ms | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 / 1 |
| (iii) law: frozen (gear, clutch closed, brake seated), the switch pressed, `sim.at(+10).signal('brake', to=0, duration=20)`, one run of 60 s | 3 | 1 | 1 | 74.9 ms | 60 | 19 | 19 | 225 | 10 | 32 | 0 | 0 | 2 / 2 |

Every count against the maximum of 1000 a run: 1 event of the busiest
relation, at most 1 switch. End positions: (i) both cars shaft
-63738.541666666664, crank 4446.875, equal to `-STARTER * (60 -
0.7083333333333334)` rounded once; (ii) shaft -64500.0, crank 4500.0
exactly; (iii) shaft -53749.999964166665, equal to the closed form from
the brake leaving the seat at 12.25000003333333. The scheduled instant
of (iii) splits the run in two requests and two poses (section 12).

**Found.** The framework as built constructs and runs the car with the
freeze in the rate law, and refuses nothing of it. The freeze no longer
holds the hand pickup and the crank's own travel after firing, which no
ratified word can hold now that every coordinate they reach is after the
motor. The design's "Open Questions", item 1, stands: this records one
model's treatment by the refusal's own message, not the count of task
3.4. Task 2.9 is not ticked.

## Phase 3: every machine on the one engine (tasks 3.1 to 3.5)

Bench at `3d5a462d`, clean; the simulation suite (with
`tests/test_machine_*.py` and `tests/test_mate_existing_joint.py`) at
**912 passed, 1030 subtests** before anything was changed.

## 3.1 What the engine uses of `program.py`, in a module it owns

New `machinome/simulation/solving.py`: every top-level definition of
`program.py` the engine reaches, moved byte for byte (comments
included) by a script that walks the import graph
(`.../scratchpad/p3/extract.py`): the seeds are every name `clocked.py`
imported from `.program` (at the top and inside functions),
`qualified_coordinates` (which `manager/snapshot.py` imports), `_law_call`,
and the controls compile of design section 18; the closure is taken over
every name a moved definition reads. 83 statements, 2,326 lines;
`program.py` goes from 5,560 to 3,262 lines and imports all 83 back, so
every `program.X` a caller or a test reaches is the same object.
`clocked.py` and `manager/snapshot.py` import from `solving`; what still
imports `program` is the running engine and its producers (`run.py`,
`trajectory.py`, the running branch of `sim.py`, `enumeration.py`'s
block pre-pass, `serializer.compiled_program`) and tests.

Against design section 18's list, as the import graph has it:

- Reached by the engine and not in the list: `_PathValue`, `_LevelPaths`,
  `_StandingBindSnapshot`, `_path_node_value` and their helpers
  (`JumpPlan.cuts`, which `Bounded.clip` calls, partitions through
  them), `_law_call`, `UnsupportedLaw` and `_refuse_a_jump_in_a_side`
  (the bound compile refuses with them), `_leveled`, `_no_level`,
  `_kink_level`, `_is_jump`, `_joined`, `_Rewritten`, `_chosen`,
  `_visited`, the constants of the jump vocabulary and `_THE_RUN`.
- In the list and not reached: `_graph_of`, `_only_jumps` (moved neither)
  and `_validate_play_graph` (the engine's `_compiled_plays` makes its
  own checks); they stay in `program.py`. `_declared_coordinates` and the
  controls compile were not reached before 3.2 and were moved for it.
- Left in `program.py` though `JumpPlan` names them: `Crossing` and
  `_Retained` (with `_Walk` and its `_chattering`), the running engine's
  record and walk. `JumpPlan.retained` and the crossing record of
  `JumpPlan._partition` import them from `program` where they are used,
  which only the running engine does. `JumpPlan.increment` and
  `retained`, and the `_profile_call` reads inside `_PathValue`, moved
  with their classes: they are the running engine's, and go with it in
  task 3.9.

No behaviour changed. Tests that replaced a moved name inside `program`
had to replace it where the code now lives, or they would pass without
testing anything: `tests/test_identical_path_bind.py`,
`tests/test_bound_standing_bind_cache.py` (patch
`solving._path_node_value`), `tests/test_path_value_order.py` (patch
`solving.postorder`), `tests/base.py`'s `graph_node_visits` (patches
`postorder` in `solving` as well, and `solving._visited`), and
`tests/test_clocked_time.py::...test_no_tolerance_is_introduced_on_the_clock`,
which pins the import line naming `_CROSSING_TOLERANCE` (now
`from .solving import ...`). Shown on `test_running_paths.py`'s fixture,
`graph_node_visits` over its 40 ticks: **126,956** on the tree before the
move (`git archive HEAD` into the scratchpad, run there), **126,956** after
it with the probe retargeted, and **15** with the old probe on the moved
tree (the vacuous pass the retargeting prevents). `tests/test_running_*.py`:
514 passed, 684 subtests, unchanged; the simulation suite 912 / 1030.

## 3.2 Controls compiled from chains

Fixtures `tests/clocked_project/controls.py`: `Columns`, `Selector`,
`Crank`, `Tilted`, `Register` (the five machines
`tools/generate_control_fixtures.py` exports) and `Unreached`, each the
running fixture of that name with `time = Time.running()` taken out and a
`State` counting one input's whole units put in. Red, new
`test_controls.MachineControlTest`, 5 tests:

    pytest tests/test_controls.py -q -k MachineControl
    E   TypeError: Columns declares the control 'tens dial', and Columns declares no running time base. A control is how a person issues a movement request, and only a running simulation takes one: ...
    13 failed, 2 passed   (failures counted with subtests)

Implemented: `Sim` passes the controls to the engine and no longer refuses
them on a tree with a `State`; `Clocked` compiles them at construction
with `solving._compiled_controls`, given `_Reached` (each coordinate's
declared unit and domain, and the declared inputs among the free names of
its chain, `_Chains.of`) where a running program gives its own;
`Clocked.published_controls` writes the table a running program writes,
`per_unit` measured by `_per_unit` on the chain at the rest bank and the
rest bank displaced by `_control_displacement`'s seed both ways, refused
as the program refuses (zero both ways; two readings outside
`_CONTROL_AGREEMENT`). `serializer.compiled_controls(program, initial,
clocked)` takes the machine; `core/export.py` and `core/builder.py` pass
it; the publication walk's refusal stands only for a tree with no `State`
and no running root. Nothing new in the document: the `controls` table of
version 5, under a version 8 document.

Green: every entry of every control of the five machines exported
(`export_node(..., widget=False)`, as the generator does) equals the
running twin's, `per_unit` included, bit for bit (`Columns` -36.0 and
36.0; the others as the generator records them); `Unreached` refused at
construction naming `turn units`, `tens_entry`, `units.turn` and
`units_entry`; the `Button` 'units dial' names 'Add one' and
`sim.signal('Add one')` turns the dial -36 and commits `added` 1; the
`Turn` 'turn units' names `units_entry`, and a signal of 0.5 on it turns
the dial `per_unit * 0.5`.

Rewritten to the new rule, named:
`test_clocked_document.ClockAndAnimationVariableTest.test_the_control_refusal_is_unchanged_in_both_places`,
now `test_a_control_on_a_clocked_root_is_admitted_in_both_places` (its
subject was the refusal this task lifts).

Not done here, being phase 4's: a control on a tree with NO `State` is
compiled by the engine under `Sim(model)` (task 3.3), but the document of
such a tree is still versions 2 to 4, whose publication walk still
refuses a control (design section 18, phase 4); the spec's scenario "A
control works on a machine with no state" is half met until then.

## 3.3 A machine with no `State`, on the engine

Fixture `tests/clocked_project/arm.py`, `Arm`: three drivers posing a
base (ranged -90..90), a shoulder (`ratio=0.5`, ranged -45..45) and a jaw
(unranged), two instructions, no `State`. Red, new
`tests/test_machine_without_state.py`, 11 tests:

    pytest tests/test_machine_without_state.py -q
    E   TypeError: Sim(Arm) gives no dt. A stepped simulation is constructed over one assembly and a fixed dt in seconds; only a CLOCKED root -- one whose tree declares a State -- takes none.
    11 failed

Implemented in `Sim.__init__`. How a tree reaches an engine until tasks
3.6 and 3.9 delete the other two:

- a tree that declares a `State`: the engine, and a `dt` refused, as
  before;
- any other tree constructed with NO `dt` -- `Sim(model)` -- the engine;
- any other tree given a `dt`: the stepped loop, or the running engine
  where its root declares `Time.running()`, exactly as before;
- a root declaring `Time.running()` with no `State` and no `dt`: refused,
  naming `Time.running()` and saying the running engine needs a `dt`.

Green: `Sim(Arm())` stands at 0 s with `sim.state` the three drivers and
`time`; `sim.identity` a digest, the same under `state=`; a signal of 30
degrees over a second turns the base 30; `sim.signal('Open')` opens the
jaw 5; `every(0.5)` sees 10, 20, 30, 40 degrees at 0.5 to 2.0 s; `at(1.2)`
runs at 1.2 and `at(0.4).signal(...)` starts there; snapshot and restore.
Counters (`CostTest`, 4 tests): a run of 5 s with nothing on its way, 1
pose and 1 request; with `every(0.5)` over 2 s, 4 and 4; with
`at(0.3).run(fn)` over 1 s, 2 and 2; with `every(0.25)` and a signal on the
jaw, which no range reads, 4 and 4; every other counter (events, commits,
relations examined, `next_event` calls, level and bound evaluations,
solves, quadratic solves, kink cuts, bound clips) 0 in all four.

Rewritten to the new rule, named:
`test_clocked_sim.ConstructionTest.test_a_stateless_root_still_requires_a_dt`,
now `test_a_stateless_root_constructs_with_no_dt`.

Left as they are, on purpose: a `Play` in a tree with no `State` is still
refused by `couplings._play_under_the_engine`, on both paths (the stepped
loop cannot pose a follower); a model reading `self.time` under
`Sim(model)` with no elapsed base is posed with the clock unbound, so it
reads the symbolic animation time as a build does (task 3.7 refuses it).

## 3.4 Ranges the engine cannot follow (ruling 13)

Fixtures in `tests/clocked_project/arm.py`: `HandArm` (a wrist ranged
0..90 that `simulate()` sets to twice the reach) and `CurvedArm` (an elbow
ranged -45..45 placed by `60 * sin(reach)`, beside a base ranged -90..90
driven straight). Red, `test_machine_without_state.RangeTest`, 6 tests,
shown with the two cases switched off (a runner replacing
`_curved_in` by `None` and constructing `_Chains` with `judging=False`,
`.../scratchpad/p3/red34.py`; no file edited):

    E   ClockedError: wrist: joint 'turn' -- the coordinate 'wrist.turn' -- declares a low bound, and the coordinate 'wrist.turn' is bound BY HAND, in HandArm.simulate(): ...
    E   ClockedError: elbow: joint 'turn' -- the coordinate 'elbow.turn' -- declares a low bound, and its constraint level CURVES as 'reach' moves: 'reach' enters it through *, sin. ...
    6 failed

Implemented in `clocked.py`: `compile_bounds` builds its chains with
`judging=True`, so a coordinate bound by hand ends a chain as
`_Unfollowed` rather than as a refusal; `_constrained` asks `_curved_in`
of the bounded coordinate's chain and of each chain its `Bound` reads,
which classifies a position as a level is classified, and raises
`_Unfollowed` where one curves in an input. A joint either side of which is
unfollowed is compiled for neither side and left unmarked, so the pose a
run makes where it ends, and at each instant scheduled inside it, judges
it through the enumeration, and a position beyond it raises
`JointRangeError`, which `Sim._run_clocked` answers by putting the machine
back as it stood. `Clocked.judged` lists each such coordinate with why.
The range refusal of `motion/joints.py`, and the deferred one of
`couplings.refuse_bounds`, now name the side (`... is outside it, above
its high bound.`). Kept exactly: the refusal of a bound reading a motor's
part (`test_machine_rate.RefusalTest`, `RangedMotor`, unchanged and
green), and the refusal of a bound whose OWN expression curves
(`bounds_unsupported.Curved`, `sin` of a read coordinate in the `Bound`):
ruling 13 names positions, not the bound's own arithmetic.

Green: `HandArm` and `CurvedArm` construct, the base still a stop
(`[('base.turn', 'low'), ('base.turn', 'high')]`); the wrist at 80 after a
reach of 40; a reach of 60 refused, naming `wrist`, `joint 'turn'`,
`120.0`, `0 to 90` and `above its high bound`, the state and the snapshot
as before and the signal still on its way (0.5 s later the wrist stands at
60); the elbow at `60 * sin(30)`, and at a reach of 90 refused naming
`60.0`; a reach from 0 to 180 over 2 s runs (the elbow passes 60 at 1 s,
between the run's ends) and with `every(0.5)` is refused at 1.0, the
cadence having been called once, at 0.5; `yaw` to 120 with `reach`
signalled together: `yaw` blocked at 90, `reach` completed, one stop
`('base.turn', 'high')`, the clock at 1.0.

Judged as before at a pose that is not a run (construction, `state=`,
`restore`), and at the instants of `sim.at` as well as `sim.every`, since
the machine is posed at both. A run whose path passes beyond such a range
between two of those instants is not refused (ruling 13's own terms).

Rewritten to the new rule, named:
`test_clocked_bounds.RefusalTest.test_a_bounded_coordinate_bound_by_hand_is_refused`
and `test_a_bound_reading_an_unreached_coordinate_is_refused`, now
`..._bound_by_hand_is_judged` and `..._reading_a_coordinate_bound_by_hand_is_judged`
(the second shows `UnreachedRead`'s `9 - lift` judged where the run ends:
feed to 8 refused, to 6 admitted).

## 3.5 An instruction naming several drivers

Red, `test_machine_signals.SeveralDriversTest`, 4 tests (the
`unsupported.TwoInputs` fixture's `Sweep`, by 360 on `crank` and 90 on
`ring` over a second; an `Arm` homing `yaw` and `pitch` together; the
State target):

    pytest tests/test_machine_signals.py -q -k SeveralDrivers
    E   ClockedError: the instruction 'Sweep' names 2 drivers: crank, ring. Under a CLOCKED root an instruction is ONE REQUEST, ...
    E   ClockedError: the instruction 'Home' names 2 drivers: pitch, yaw. ...
    3 failed, 1 passed

Implemented: the arity refusal of `compile_clocked` is gone; `_named`
already sent one signal per driver an instruction states. Green: after
0.5 s `crank` 180 and `ring` 45, both `active`; after 1 s both
`completed` (360, 90) and the stroke committed; the same commits, signals
and state as two signals sent by hand; the arm's base and shoulder home
together from 40 and -20 (20 and -10 half way); `Instructed`'s State
target still refused, "which is a State".

Kept, and reworded: an instruction naming NO driver is still refused
where the several-driver one was, now saying it "names no driver" and
would send nothing (the task lifts the refusal of several; none is not a
case the plan rules on). Rewritten to the new rule, named:
`test_clocked_refusals.InstructionArityRefusalTest.test_an_instruction_naming_two_drivers_is_refused`
(now `..._is_admitted`) and its `..._naming_no_driver_is_refused` (asserts
"names no driver" for "exactly one"), and
`test_clocked_document...test_an_instruction_naming_two_drivers_reaches_no_document`
(now `..._is_published`: the document carries `Sweep` as declared,
`NoInput` still reaches none).

## 3.4, the counts

Scripts and raw outputs in `.../scratchpad/p3/`. The catalogue was read
with `rg` only, from `/home/asa/devel/machinome/projects/`, following
links, `projects/engines-reconstruction` never entered (the car is read
from the scratch copy of 2.9), its outputs processed in the scratchpad:

    EX=(--glob '!engines-reconstruction' --glob '!**/WTs/**' --glob '!enigma-i-worktrees' \
        --glob '!**/node_modules/**' --glob '!**/_build/**' --glob '!**/orangepi-build/**')
    rg -L "${EX[@]}" -n 'self\.time\b' -g '*.py' .          # selftime.txt: 114 lines, 75 files
    rg -L "${EX[@]}" -n -B3 'range\s*=' -g '*.py' .         # ranges_ctx.txt (1,423 range= lines)
    rg -L "${EX[@]}" -n -A60 'def simulate\(' -g '*.py' .   # simulate_ctx.txt (295 files)
    rg -L "${EX[@]}" -n -U 'drives\(\s*[\w.]+,\s*law=[^\n]*' -g '*.py' .   # lawdrives.txt

**The framework's fixtures**, recognised by the engine's own compile
(`fixture_count.py`: every assembly class of `tests/*_project/` built at
rest and passed to `compile_bounds` with `judged`; roots declaring
`Time.running()` left out, 41 of them, their ranges being the running
engine's until task 3.9): 88 classes with a ranged joint, 105 ranged
coordinates, 93 compiled as stops, **8 judged**: **6 positioned by the
model's own code** (`arm.HandArm` wrist, `bounds_unsupported.HandBound`
plate and `UnreachedRead` slide, `joint_project.arm` `Arm` and `SiteArm`
elbow and `Gantry` carriage) and **2 through a curved law**
(`arm.CurvedArm` elbow, `running_project.machine.CurvedBody` dial); 4
refused as before (`OpaqueChain`, `Curved`, `RangedMotor`, `Captured`).

**The catalogue, positioned by the model's own code.** Recognised as an
assignment `self.<path>.<name> = ...` inside a `simulate()` body whose
`<name>` a ranged joint of the same project declares (`byhand.py`): 35
candidates, each then read. **13 confirmed, on 10 joints in 4
repositories**: Code-Atlanticus `ca1078r` (6 sites: the sluice gate's
lift from the gate opening in `riverbank.py`, and set to a constant in
`test_axle.py`, `feed_release.py`, `feed_linkage.py`, `carriage.py`
twice), enigma-i (3: the rotor flap, the hood and the battery lid, each
from a driver), the Curta (2: the positioning ball's slide set to 0, the
slide ranged in its event-driven, mechanistic and trial models), the
Prusa (2: the X and Y carriages, set mid travel where an axis is built on
its own). The other 22 name a joint whose namesake elsewhere in the
project is ranged and which is not. Not reached by this search: a ranged
coordinate whose CHAIN passes through a port the model sets in
`simulate()`; met while reading, and judged the same way by the engine:
Leonardo's `rack_and_pinion` (carriage slide after `crank_angle`) and
`pulley_block` (block lift and effort travel after `rise`), Code-Atlanticus
`LoopedSawmill` (the inputs it sets from the clock), the Deepseek
sawmill (everything after `wheel.turn`).

**The catalogue, through a law curved in its input.** Recognised as
`<x>.<name>.drives(..., law=...)` naming a ranged joint of the project,
with the law's text (the lambda, or 40 lines from `def <law>`) carrying
`sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sqrt`, `hypot`, `exp`, `log`
or `**` (`curved.py`): 161 law-driven candidates, **78 with a curved
primitive in that text** (Poleni-1709 42, the Curta 19, enigma-i 10, the
vibecoded locks 4, thomas-1850 2, Code-Atlanticus 1). This count is NOT
confirmed joint by joint and over-counts: `enigma-i`'s `case_swing`,
counted, is kinked (`max`), its neighbour `stay_swing` being the curved
one. Confirmed by reading: the vibecoded warded lock,
`key.turn.drives(bolt.slide, law=bolt_law)`, `6*unit*(cos(angle) -
cos(30))`, the bolt ranged `(-12*unit*cos(30), 0)`.

**Ranges on parts after a part a formula of `self.time` turns** (design
"Open Questions", item 1; for the pilot). From the 75 files reading
`self.time` (comments dropped), grouped by project with the project's
joint ranges, 12 projects have both; each was read. Counted where the
formula is a plain multiple of the time, the shape that becomes a motor
(`on.drives(part, rate=...)`): **7 ranged joints in 4 models**, every one
reached from the motor's part through a law curved in its angle, so every
one meets the refusal of a bound reading a motor's part:

- Leonardo `rack_and_pinion`: `cos(self.phase + 360 * self.time)` sets
  `crank_angle`, the pinion turns with it and drives the carriage's
  `slide`, ranged `(0, 24 * module)`;
- Leonardo `pulley_block`: the same formula sets `rise`, which drives
  `block.lift` (0..40) and, by `ratio=-3`, `effort.travel` (-120..0);
- Leonardo `cam_hammer`: `self.cycle = self.phase + 360 * self.run *
  self.time`, `cycle.drives(lever.swing, law=follower_law)`, the swing
  ranged 0..20.001;
- the Deepseek hydraulic sawmill: `self.wheel.turn = WHEEL_SPEED *
  self.time * self.sluice`, the wheel driving `sash.stroke`
  (slider-crank), `feed.pawl.lever.swing` and `feed.pawl.lever.tip.lift`,
  ranged.

Beside them, and not counted, being formulas the migration turns into
signals rather than motors (design section 17's shapes): the loom's five
clipped one-pass ramps (9 ranged joint lines in its folder, not traced),
Code-Atlanticus's clamped pass (the same 11 range lines of `ca1078r`), the
three vibecoded locks' `demo_progress(self.time)` (10 range lines), and
`openarm`'s wrist `-self.wrist_roll + self.wave * sin(self.time * 360)`,
whose joint is itself ranged (ruling 15: the wave is the arm's motors moved
by signals). The 49 clocks of `3DPrintedClocks` declare no joint range (their
`range=` lines are drivers'). The Pascaline module's `RatchetBench`, the
pascaline restorations and the windmills, gearbox, strandbeest and V8s have no
ranged joint after their formulas. The Enigma's three reads are its algebra
study, not a motion. The one real case met by a model is the car's
(2.9, "continued"): its starter is a motor the page makes, not a formula of
`self.time`, and the brake's freeze of the crank is a range after it.

## After 3.5

Simulation suite (with `tests/test_machine_*.py` and
`tests/test_mate_existing_joint.py`): **938 passed, 1038 subtests**
(912 / 1030 before: 5 in `test_controls.MachineControlTest`, 17 in
`test_machine_without_state.py`, 4 in `test_machine_signals.SeveralDriversTest`;
subtests: 10 added by the controls, 2 gone with the rewritten document
test of 3.5). `tests/test_running_*.py`: **514 passed, 684 subtests**,
unchanged. `tests/test_machine_cost.py`: 7 passed, `TODAY`, `RECORDS` and
the motor's zeros as recorded. `tests/test_core_names_no_split_words.py`
passes.

The whole framework suite, once, at the end of 3.1 to 3.5, in the
background (16 min 58 s; `.../scratchpad/whole-phase3a.txt`): **4 failed,
5711 passed, 71 skipped, 15092 subtests passed**, the four known: the two
of a viewer bundle the bench has not got
(`test_model_app.ExportTest.test_e2_...`,
`test_snapshot.SnapshotIntegrationTest.test_load_and_prepare_for_the_web_viewer_writes_no_root_scad`),
the manual's status page and `test_tutorial_counter` (task 6.1). The
three `test_material_declaration.StepTest` tests passed.

Task 3.4 is left unticked: the engine's part and its tests are done, the
counts are recorded above, but the catalogue's count of ranges through a
curved law is a text-search count not confirmed joint by joint, and the
count of ranges after a formula of `self.time` is the pilot's to rule on
(design "Open Questions", item 1).

## Review of tasks 3.1 to 3.5 (21 December 2026)

By the session that ordered the work, before the commit.

- Rerun: the simulation suite **938 passed, 1038 subtests passed**;
  `tests/test_running_*.py` with the naming test and the three tests
  whose probes moved to `solving`: **535 passed, 755 subtests passed**.
  The 68 objects `solving.py` defines are the same objects `program.py`
  exposes. Only `packages/machinome/` changed.
- Task 3.4 is built and stays unticked on its count alone: the ranges
  moved through a curved law in the catalogue are 78 candidates of a text
  search, not confirmed joint by joint. The seven ranged joints after a
  part a formula of `self.time` turns are confirmed by reading and go to
  the pilot with the car's case.
- Known and left for phase 4: a control on a tree with no `State` is
  compiled by the engine and still refused by the publication walk, whose
  document for such a tree is the old form.

## Phase 3, continued (tasks 3.5a to 3.9)

Picked up from a builder cut off by a reboot, which had recorded
nothing. Its work stood uncommitted in the bench (49 files deleted, 27
modified); one deletion of it, `machinome/simulation/program.py`, had
been staged and was swept into the ruling commit `e76e3ba4`, so the
committed head already lacks the file. The tree imported. The
simulation suite did not collect: `tests/test_clocked_bounds.py` imports
`tests/running_project/machine.py`, whose `Time.running()` the
interrupted work had already turned into a refusal.

## 3.5a A range after a motor, judged (ruling 18)

Fixtures in `tests/clocked_project/motors.py`: `RangedShaft` (a shaft a
motor turns at 30 degrees a second, ranged 0..90, and a gear it drives by
`ratio=-0.5`, ranged -30..0) and `StoppedShaft` (the same shaft, its stop
stated in the rate law, `30 * (on > 0.5) * (angle < 90)`), beside
`RangedMotor`. Red, new `test_machine_rate.RangeAfterAMotorTest`, 6 tests:

    pytest tests/test_machine_rate.py -q -k RangeAfterAMotor
    E   ClockedError: slide: joint 'travel' -- the coordinate 'slide.travel' -- declares a high bound, and the coordinate 'slide.travel' is moved by on drives slide.travel, stated by RangedMotor, a motor. ...
    E   ClockedError: gear: joint 'turn' -- the coordinate 'gear.turn' -- declares a low bound, and the coordinate 'gear.turn' is moved by on drives shaft.turn, stated by RangedShaft, a motor. ...
    E   ClockedError: shaft: joint 'turn' -- ... is moved by (on, shaft.turn) drives shaft.turn, stated by StoppedShaft, a motor. ...
    6 failed

Implemented in `_Chains._law`: where a bounded coordinate's chain meets a
motor and the chains are built for the bounds (`judging`), it raises
`_Unfollowed`, as a coordinate bound by hand does, so the joint is left
uncompiled and unmarked and the pose a run makes where it ends, and at
each instant scheduled inside it, judges it through the enumeration.
Outside the bounds' compile the refusal stands, reworded.

Green: `RangedMotor` and `RangedShaft` construct with no compiled bound,
`judged` naming `slide.travel`, and `gear.turn` and `shaft.turn`; the
slide at 40 after four seconds on, then two more refused naming `slide`,
`joint 'travel'`, `above its high bound`, `50` and `60.0`, the state, the
snapshot and the commits as before; the spec's scenario (two seconds at
30 stand at 60, no stop; two more refused naming the shaft and `120.0`,
the machine as after the first); the gear judged alone at 2.5 s (shaft at
75 inside, gear at -37.5 refused, `below its low bound`); with
`every(1.0)` the cadence saw the gear at -15 and -30 and the run was
refused at the instant 3.0 (-45.0); a signal on `on` over a second is
`completed` with 1.0 admitted and no stop; `StoppedShaft` stands at
exactly 90.0 after ten seconds and after ten more, with a cadence every
second, and is never refused. `tests/test_machine_rate.py`: 38 passed,
106 subtests.

Rewritten to the new rule, named:
`test_machine_rate.RefusalTest.test_a_range_on_a_motors_part` (asserted
the refusal at construction) is removed from `RefusalTest` and its
subject is `RangeAfterAMotorTest.test_a_range_on_a_motors_part_is_judged`.

## 3.6 The stepped loop deleted

Done by the interrupted builder and kept after reading it whole:

- `machinome/simulation/sim.py`, 833 to 466 lines: `Sim(model, dt)` and
  `Sim(model, dt=...)` (any value, `None` included) raise `TypeError`
  naming `Sim(model)`, `sim.run(seconds)` and `sim.every(period, fn)`;
  the dispatch on what a machine is (`tree_declares_states`,
  `declared_time`, the three branches), `_not_clocked`, `_clocked_only`,
  `_running`, `_bind_initial`, `_ticks`, `_instruction`, `_driver`,
  `_refuse_control_without_a_run`, the trajectory and the stepping body of
  `run` are gone; `at`, `every` and `run` are the engine's alone.
  `sim.tick`, `sim.dt`, `sim.trajectory`, `sim.commands`, `sim.program`,
  `sim.crossings`, `sim.clocked`, `sim.running`, `sim.move`,
  `sim.trigger`, `sim.rate` and `sim.at(t).trigger` are refused by name,
  with section 22's texts. `sim.drivers` is now the declarations by
  qualified id (it held `DriverState`s).
- `machinome/simulation/driver.py`, 225 to 113 lines: `Program`,
  `RampProgram`, `DriverState` and `driver_states` deleted.
- `machinome/simulation/scenario.py`, 81 to 88 lines: `ScenarioTest.dt`
  gone; a `dt` declared on the class or given to `simulation()` raises
  `TypeError` saying to drop it.
- `machinome/simulation/__init__.py`: `RampProgram`, `RunConflict`,
  `UnsupportedLaw`, `TooManyCrossings`, `Crossing` and the mechanistic
  `Stop` are no longer exported; reading one raises `TypeError` saying
  what to write (`_REMOVED`, read by the package's `__getattr__`). The
  messages still name `ClockedError`, the name task 3.11 renames.

Shown red on the committed head (`git archive HEAD` into
`.../scratchpad/p3b/head`, the rewritten test files copied in, run
there; see "Red on the committed head" below).

Rewritten to signals and runs, each still asserting what it asserted
where the behaviour survives (`tests/test_simulation_sim.py`, 66 tests;
`tests/test_simulation_drivers.py`; `tests/test_simulation_scenario.py`,
which gains `StepRefusalTest`, 2 tests; the scenario it imports,
`tests/meta_project/test_axis.py`, declares no `dt`):

- the trajectory's tests read the state at instants with `sim.every`
  (`test_the_states_along_a_run_are_read_at_instants`: 150 instants of
  0.02 s, `7920` at the first and `0` at the hundredth, as the ticks
  read); two fresh runs compare equal the same way;
- "a non-whole instant is rejected" and "a non-whole cadence period is
  rejected" asserted the step's own refusal: rewritten to the new rule,
  `test_any_instant_is_an_instant` (an action at 0.05 s and a cadence of
  0.07 s are reached where they fall);
- `test_a_zero_duration_instruction_binds_its_target_immediately`
  asserted a jump of an input a part's position reads: rewritten to the
  new rule, refused naming zero time
  (`..._on_a_positioned_input_is_refused`), and
  `..._on_an_unpositioned_input_lands` shows the zero-duration signal
  where it is admitted;
- `test_an_untimed_trigger_still_returns_nothing` is
  `test_a_signal_returns_nothing`; an unknown instruction is a
  `ValueError` of `sim.signal` (it was a `KeyError` of `trigger`);
- `SimulationClockTest.test_symbolic_time_returns_after_the_run` read
  `node.time`, which is refused (3.7): deleted, its subject gone;
- `tests/test_simulation_drivers.py`: the ramp's tests
  (`RampProgramTest`) are signals (`SignalTest`): an integer driver lands
  exactly, an indivisible target lands exactly, a float signal passes the
  values of its straight path (3.0 to 5.0 at whole seconds), a signal
  holds its target past its end, the same signal gives the same values,
  and a zero-duration signal on a positioned driver is refused. Not
  carried, by design ("Open Questions", item 7, shown in phase 1):
  `test_an_integer_ramp_lands_exactly_on_whole_steps` asserted every
  intermediate value an `int`; a signal on an integer driver holds a
  fraction while it is on its way, and only its landing is asserted now.

## 3.7 The time declarations and `self.time` refused

Source, done by the interrupted builder and kept: `Time`
(`machinome/motion/ports.py`) is the refusal only -- `Time(loop=...)`,
`Time()`, `Time.running()` and `Time.elapsed()` each raise `TypeError`
where the class body is evaluated, with section 22's texts (a word list
built wrongly when `loop` and other words were both given was
corrected); `declared_time` is gone. `read_time`
(`machinome/node/assembly.py`) raises `TypeError` naming the class,
`self.time`, `on = Driver(default=1)`, `on.drives(<part>, rate=...)` and
`sim.time`, and the node base's `time` reads it; the `time` properties of
`FusionNode`, `InternalNode` and `LeafNode`, which raised their own
exceptions, are removed so the one refusal answers on every node
(node-model, "No node reads time"). `ClockRef` and every clock branch of
`relate`, `commit` and `_check_commitment_ends` in
`motion/couplings.py` are gone, and with them the clock in the engine
(`Clocked.clock`, `_ClockInput`, the `visit` that bound the seconds,
`refuse_states_under_a_clock`, `_decide_block_membership`). The
`program`, `$t` and `loop` paths of `core/serializer.py`'s symbolic walk
and `animation_block` are gone; `manager/snapshot.py` keyframes
`--time` unchanged (its 0..1 check and meaning are task 4.4's).

Red: the rewritten `tests/test_time_base.py` (13 tests), run on the
committed head (see "Red on the committed head" below).

Framework fixtures that read `self.time` rewritten with a default-on
driver and `rate=` (ruling 14), each still asserting what it asserted:

- `tests/meta_project/`: `slider.py`, `nested.py`, `collider.py`,
  `assembly_integrity_animated.py`, `assembly_supported_lifted.py`,
  `welded.py` -- a part on a joint (`SlidingCube`, `RisingCube` in
  `parts.py`, `RisingBlock` in `support_parts.py`, a `Revolute` on the
  welded `Bracket`) that a motor moves at the rate the formula of time
  gave; `steered_wheel.py` and `steered_collision.py` -- the wheel lifted
  by its axle's motor and the axle carried by the steering's, where two
  assemblies' render-time operations were; `conrod.py` -- the crank at
  the input `crank` plus one turn a second (`law=` and `rate=` on one
  relation) and the rod's swing a law of the crank's angle; `machine.py`
  -- the cover's mixed formula reads a curved term of the driver where it
  read time. Their companions read where the motor stands from the part
  (`test_slider.py`, `test_steered_wheel.py`, `test_conrod.py`), and
  every `@testing_steps` states `end=1`.
- `tests/spinner_project/spinner.py` (three blades a motor spins),
  `tests/scad_where_read_project/machine.py` (`FineCylinder` turned by a
  motor; the machine's children are now declared, so the tests read them
  as `fine`, `spring`, `group`, `fused`), the verdict-store CLI's fixture
  (`tests/test_verdict_store_cli.py`, the pin lifted by a motor).
- `tests/clocked_project/joint.py`, `degree_two.py`, `pendulum.py`: the
  clock read through a timer's arbor, or the weight's wheel gravity turns
  (ruling 15), which a motor turns one degree a second, so its angle IS
  the elapsed seconds. The regenerated corpus shows the rewrite exact:
  for `Regulator`, `Lift`, `ClockAlone`, `Joint`, `Bilinear` and `Cubic`
  every commit's instant and targets, every signal's status and admitted
  travel, every refusal and every bank value the model declares are
  identical to the corpus written from the `Time.elapsed()` fixtures (the
  banks gain the driver and the motor's memory; nothing else differs).
  `tests/clocked_documents/pendulum.json` regenerated.
- Fixtures whose expressions read time only to be symbolic read a second
  driver instead (inventory: "it reads a driver"), and their tests read
  the symbol in the document's symbolic walk (`symbolic_drivers`):
  `tests/expression_project/{vocabulary,sharing,conditional}.py`
  (`phase`), `tests/expression_type_project/machine.py` (`cycle`),
  `tests/when_project/model.py` (`phase`), `spike/expressions/
  machine_model.py`, and the inline fixtures of `test_joints.py`,
  `test_simulate_split.py`, `test_declarative_render.py`,
  `test_couplings.py`, `test_expression_bindings.py`,
  `test_expression_graphs.py`, `test_animator_tag.py`. The OpenSCAD test
  of the published conditional (`test_when_openscad.py`) gives OpenSCAD
  the driver as a variable of its name where it gave `$t`. Tests that only
  needed a symbol take the expression language's own
  (`get_animation_time()`, which phase 4 removes): `test_expression_type.py`,
  `test_expression_faces.py`, `test_expression_type_cost.py`,
  `test_openscad_node.py`.
- `tests/running_project/machine.py`: every `time = Time.running()` and
  `Time(loop=...)` removed (118 lines), the classes kept under their
  names; `Conditional` guards on a state a timer's motor commits at half
  a degree, where it guarded on `self.time`; `ClockedBody` and `Clocked`
  (a clock read in `simulate()`) deleted. `tests/color_project/model.py`
  loses `Running`; `tests/materials_project/model.py` loses `PushKnob`
  and `RunningCabin`; `tests/constraint_project.py` loses `TwoTimeDrives`
  and `limited_machine`'s running form; `tests/layer_export_project/
  running.py`'s `Rig` gains a `State` so its document carries its
  controls.

Deleted, their subject gone (each a removed requirement or the declared
time base): `tests/test_clocked_time.py`'s `StatelessElapsedTest`,
`PoseDeliveryTest.test_a_descendant_reads_the_banked_seconds`,
`ClockAsASourceTest`, `ProducerTest`,
`BoundsAndTheClockTest.test_a_chain_that_carries_the_clock_is_refused_at_construction`;
`test_clocked_sim.TimeTest` (3) with `units.Timed`/`TimedTwin`;
`test_clocked_document`'s elapsed-clock and animation-variable tests (2)
and its state-only document test (an event needs an input to move it);
`test_clocked_refusals.WriterRefusalTest`'s two State-under-a-base tests;
`test_simulate_split.LegacyRenderTest.test_a_render_reading_time_keeps_animating_and_warns_once`
(time read in render is refused, `test_time_base`);
`test_export.ExportAnimationTest` (3, `$t` exported raw);
`test_molejo_adapter.MolejoTimeFedSnapshotTest`'s four time-fed tests
with `flexible_project.TimedValvetrain`/`TimedEngine`;
`test_document_drivers.test_animation_time_stays_symbolic_beside_a_driver`
(now `test_a_curved_term_stays_symbolic_beside_a_linear_one`);
`test_motion_package`'s declared-time-base test (now the refusal).
Rewritten to the new rule: `test_clocked_time.py` (bank, runs, events on
the wheel's angle, `RefusedNamesTest` asserting the step's words are not
words of this simulation), `test_state_binding.py`'s time tests (an
instant poses the motor's part; clearing returns it to rest),
`test_snapshot.test_assembly_node_with_time` (reads the instant from the
snapshot entry), `test_build_defaults.test_a_driverless_project_loads_untouched`
and `test_simulation_enumeration.test_a_driverless_tree_is_not_even_rendered`
(a driverless tree; `Nested` now declares a driver).

`tests/test_material_document.py`'s check of the committed conditional
fixtures no longer compares `lamp`: the lamp's marker read time, its
document changed with it, and the viewer's committed copy
(`packages/machinome-viewer/tests/fixtures/...`) is the viewer's to
regenerate with the one form. The committed parity fixture in the viewer
package is stale the same way (task 4.5): `tools/generate_parity_fixture.py`
now produces the rewritten corpora's numbers, keyed by `phase` where they
were by `time`.

## 3.8 An instant is a run from rest; `set_state` states the start

Implemented in `machinome/node/assembly.py`: `set_state` checks a `time`
entry is a finite number of seconds, zero or more (refused by name
otherwise, "Open Questions" item 7's smallest), puts what a simulation
wrote back to rest on every node it delivers to (each declared state at
its default, what each motor's law carried at nothing, the play
followers released: `_at_rest`), renders the start, and, where the
`time` entry is not zero and the tree states a motor, constructs the
engine over the tree from the inputs its snapshot holds and runs it to
the instant (`_run_to_the_instant`). A tree that states no motor stands
at its start at every instant, so nothing is run there: nothing moves
without a signal, and the decorators send none. `clear_state` returns to
rest the same way and runs to the instant still bound. In
`machinome/test.py`, `testing_steps` requires `end=` (`TypeError` naming
`@testing_steps(n, end=seconds)`); both decorators' docstrings state
elapsed seconds. The runner and `machinome snapshot` call `set_keyframe`
unchanged.

Red: `tests/test_decorators.py` (new `InstantTest`, `StartTest`,
`DisagreeingStartTest`, `test_the_end_is_required`,
`test_steps_run_from_zero_to_the_end`) and the rewritten
`tests/test_keyframe_reversal.py`, run on the committed head (below).
Green: `@testing_steps(4, end=2.0)` is `[0, 2/3, 4/3, 2.0]`; a default-on
motor at 6 degrees a second stands at 15 at 2.5 s; a crank a motor turns
at 90 a second has committed three whole turns at 13 s, as a run of 13 s
from rest commits them; each instant of a sweep keyframed in turn equals
a fresh keyframe at it; `set_keyframe(0)` after 13 s is rest (the count
at 0); -1, nan and inf refused naming the value; `set_state(crank=30)`
poses the dial at 30 with the count at its default; `set_state(time=10,
crank=30)` stands the crank at 30 and the hand at 60;
`set_state(time=2.5)` and `set_keyframe(2.5)` pose alike and
`clear_keyframe()` returns both to rest; an instant after a stated start
runs from it, and clearing keeps the stated input.
`tests/test_keyframe_reversal.py` (7 tests) rewritten to the new rule:
clearing returns the motor's part, two assemblies down, to rest; the
cleared operations equal a never-keyframed render's; the conrod's
`asin((0.25 * sin(crank)))` is published again after a keyframe and a
clear; no cycle accumulates operations.

Known point 7 (ruling 17), shown and for the pilot: a start the memory
disagrees with is NOT a plain event at the start. `Wound` (a `crank`
input and `turns`, a committing count of its whole turns): with the
crank started at 720 the count stands at its default 0, a run with
nothing sent finds no event, and a signal of one turn more crosses 1080
and commits ONE turn, so the count reads 1 where a crank turned three
turns from 0 reads 3. The engine locates events only where a level is
crossed along a run's path; it never compares the memory with the start.
(`DisagreeingStartTest`, 2 tests.)

## 3.9 The mechanistic engine deleted; `program` no longer published

Source deleted (lines at the committed head): `machinome/simulation/
run.py` (1,691), `trajectory.py` (677), `contact_proof.py` (109), and
`program.py` (3,254 after 3.1's extraction; its deletion was swept into
`e76e3ba4`). `follow.py` (to 17 lines) and `profile.py` (to 25) keep only
the refusals of `Follow`, `ConvexProfile` and `profile_overlap` that
section 22 places in their constructors (task 3.10 gathers them).
Shrunk: `motion/ports.py` (`RunBinder`, `run_owned` and the declared
time base gone; a slot the engine itself holds -- a play's follower -- is
recognised by its binder's `holds`, `held(slot)`), `motion/couplings.py`
(the self-read rest rule, `Follow`'s relation checks, `block_member` and
the running root's refusals gone; a position law reading its driven end
is refused at the close of the enumeration saying to state a `State`
written by `commits`), `simulation/solving.py` (`JumpPlan.increment`,
`retained`, the crossing record, `_law_call` and every `profile` read
gone), `expression_graph.py` (the `profile` node and `_profile_call`
gone), `node/assembly.py` (`CoordinateDelivery`: `set_state` names
inputs only), `simulation/enumeration.py` (the block pre-pass),
`clocked.py` (`_HeldBinder` stands on its own), `core/serializer.py`
(`program_block`, `_collect_program_slots`, `_reads_its_own`,
`_carries_a_block` and the program rungs of `document_version` gone;
`document_body` refuses a program given; `compiled_program` answers
`(None, None)` for the browser viewer's capture stage, which still asks);
`core/export.py` and `core/builder.py` ask for no program. The version
constants 5 to 13 stay for phase 4.

Tools deleted: `tools/generate_running_corpus.py` (942),
`generate_time_drive_corpus.py` (160), `generate_source_timing_fixtures.py`
(99), `bench_selection.py` (124, a bench of the running engine's
selection). `tools/generate_control_fixtures.py` exports the machines of
`tests/clocked_project/controls.py` (version 8 documents, their controls
tables equal to the stateless twins' as compiled by the engine).

Test files deleted, each with the requirement it proved (the
`simulation` delta's REMOVED list unless named) and what replaces it:

| File (lines) | Requirement | Replaced by |
| --- | --- | --- |
| `test_running_simulation.py` (1,254) | A running root's simulation owns every driver and joint coordinate; Programs advance driver state deterministically | `test_machine_signals.py`, `test_machine_without_state.py` |
| `test_running_jumps.py` (896) | A jump is located inside the tick and subtracted; A law that can only jump is refused as arithmetic | a law is evaluated at a point (design 16); jumps of levels: `test_clocked_solver.py` |
| `test_running_stops.py` (1,264) | A declared range is a physical stop located inside the tick | "A bound halts the signals its level reads": `test_clocked_bounds.py`, `test_machine_without_state.RangeTest` |
| `test_running_document.py` (1,679) | export: A running root's document publishes the compiled program; The published edges say...; A running document's clock is a published name; A running document publishes the controls its parts carry | the version 8 machine document (`test_clocked_document.py`); its `document()` helper is `tests/base.published_document` |
| `test_running_reads.py` (817), `test_retained_coordinate_delivery.py` (397) | A law may read the coordinate it drives; Qualified bank delivery is scoped to each coordinate's owner | the refusal of a self-reading position law (`test_couplings.SelfReadTest`); `set_state` names inputs (`test_state_binding.py`) |
| `test_running_selection.py` (756) | A selection decides which sources a law reads | refused as a cycle (3.10's table) |
| `test_running_follow.py` (462), `test_follow_prefix_cache.py` (209), `test_following_contact_repro.py` (15) | Certified swept two-envelope following; Matched Bounds stop incompatible Follow envelopes; Equivalent Follow Bound prefix probes... | `Follow(...)` refused (section 22) |
| `test_running_play.py` (179), `test_running_play_review.py` (371) | A running play law collects and releases a retained coordinate | `test_machine_play.py` (its comparisons with the running engine now against the follower's formula) |
| `test_running_time_drive.py` (367), `test_time_drive_corpus.py` (54), `time-drive-corpus.json` | Declared time drives retain motion across operating history; export: The producer corpus pins retained time-drive behavior | `rate=` (`test_machine_rate.py`) |
| `test_running_carry_timing.py` (139), `carriage_project/` (945) | Source-timed execution is declared in exports and snapshots | removed |
| `test_running_corpus.py` (528), `running-corpus.json` | export: The two runtimes share a conformance corpus; The running corpus covers play semantics | the one corpus, `test_clocked_corpus.py` |
| `test_running_paths.py` (244), `test_traced_constraint_path.py` (120), `test_bound_read_demand.py` (85) | Only what moves along a tick's path is evaluated; motion-expression-sharing: Running Bound reads demand their actual motion paths; Rebinding an expression path uses current piece values | "Only what moves along a run's path is examined": `test_machine_cost.py` |
| `test_running_nonfinite_law.py` (138) | A running law's non-finite evaluation refuses its tick | renamed "A law's non-finite evaluation refuses the run": the engine's own non-finite refusals (`test_clocked_solver.py`) |
| `test_bound_standing_bind_cache.py` (173) | An unchanged standing constraint subgraph is not rebound on every running tick | removed (the `_PathValue` it patched is still tested by `test_identical_path_bind.py`, `test_compiled_path_evaluation.py`, `test_numeric_path_calls.py`) |
| `test_folded_law_tick_cache.py` (153) | Equivalent running law folds share only successful tick-local structure | removed |
| `test_mixed_threshold_landing.py` (31), `mixed_threshold_project.py` (70) | Moving engagement thresholds preserve valid running motion | removed |
| `test_periodic_constraints.py` (181), `periodic_constraint_project.py` (105) | A declared range is a physical stop located inside the tick (periodic surfaces) | `test_clocked_bounds.py` |
| `test_absolute_move_target.py` (418) | An absolute move preserves its stated terminal coordinate | "An absolute signal lands on its stated target": `test_machine_signals.py`, `test_simulation_drivers.SignalTest` |
| `test_source_timing_document.py` (42), `source_timing_compatibility.py` (23) | Source-timed execution is declared in exports and snapshots | removed |
| `test_contact_proof.py` (48), `test_convex_profile_contact.py` (204), `test_profile_integration_cache.py` (273), `test_profile_running_bound.py` (134) | convex-profile-contact (capability removed); Profile contact is a numeric term in an existing running Bound | `ConvexProfile(...)`, `profile_overlap(...)` refused |
| `test_profile_documentation.py` (56) | user-documentation: Profile contact is documented as a current-source, pointwise capability (removed, both its scenarios) | nothing; its second test was the known red of the manual's status page |
| `clearing_project/` (266) | the Curta's clearing as a self-reading running law (A law may read the coordinate it drives) | a `State` with `commits` |
| `running_project/flexible.py` (49), `running_project/time_drive.py` (134) | running flexible publication; Declared time drives | removed (both deletions swept into `cd5cc9f1`, see below) |
| `expression_type_project/running.py` (66) | a running law's compiled text over a SolidPython operand | `test_expression_graphs` keeps the operand-order half |

Tests removed from files that stay, their subject the mechanistic engine:
`test_controls.ProgramArithmeticTest` (5, `Program.values_of`,
`deltas_of`, `response`); `test_couplings.RunBinderTest` (4, ports: A
run-owned coordinate has one binder, the run); `test_clocked_identity.
IdentityRefusalTest` (2, identity now on every machine:
`test_machine_without_state.py`); `test_clocked_bounds`'s two running
comparisons; `test_mate_existing_joint`'s three running-history tests
(the retained self-targeting dial law, simulation: "Existing-joint
attachments retain dial operating history", modified);
`test_ancestor_constraints.test_only_the_pushing_time_drive_stops`;
`test_when_engines`' running-law, classification, kink-in-a-side,
side-not-chosen and block tests (a running law's integration and
selection); `test_graph_value_scalar_dispatch.test_custom_binary_operands_keep_left_then_right_order`
(only a `profile` node carried a custom operand into an evaluation);
`test_snapshot.test_a_non_zero_time_on_a_running_root_is_refused`;
`test_lazy_test_framework.EXPECTED_EXPORTS` loses the six removed names
(cli-startup-cost, modified).

Rewritten from running roots to the one engine, each still asserting
what it asserted: `test_controls.py` (controls compiled from chains:
`controls_of(sim)`, `per_unit` read off the chain, identity and
stepping with signals; `MachineControlTest` compares each machine's table
with its stateless twin's as the engine compiles it, where it compared
with the running program's), `test_ancestor_constraints.py`,
`test_mate_contracts.py`, `test_mate_existing_joint.py`,
`test_mate_contract_docs.py`, `test_inherited_replaced_child_controls.py`,
`test_direct_part_motion_review.py`, `test_manager_test.py`'s checkpoint
tests, `test_state_color.py`, `test_unit_labels.py` (a label in the
machine's identity), `test_model_consumption.py`, `test_when_engines.py`
(a range bound holding a conditional, a conditional in a condition),
`test_export.py`, `test_build_publication.py` and
`test_web_viewer_capture.py` (the warning and refusal of an unreadable
version, now version 8).
`test_couplings`' refusal of a relation driving itself no longer asserts
the advice to write a self-reading law under `Time.running()`.

The corpus generator (`tools/generate_clocked_corpus.py`) counts the
clock as banked on every machine, under the one name, and its guards in
`test_clocked_corpus.py` remove every machine that now carries each
feature. Found on the way, not fixed (tooling, phase 4's corpus):
`_degree_of` answers 0 for a level whose text inlines no binding (the
parsed graph is not converted to the engine's), so 'a level of degree
two' is seen only on `Product` and `ReversibleEngine`.

## Red on the committed head

The interrupted builder wrote the source of 3.6 and 3.7 before any red
was taken, and recorded none. The rewritten and new tests were therefore
run on the committed head instead (`git archive HEAD` of `packages/
machinome` into `.../scratchpad/p3b/head`, the tests and the fixtures
they need copied in, pytest run there, which imports that tree's
`machinome`):

    pytest tests/test_time_base.py                  11 failed, 3 passed
      E   AssertionError: TypeError not raised           (Time(loop=60), Time.running(), Time.elapsed(), self.time in simulate())
      E   Exception: FusionNode cannot rely on time; use AssemblyNode for animation
      E   Exception: Leaf node cannot rely on time, animation should be done on internal nodes. ...
      E   FutureWarning: InRender.render() read time 'time'. Reading drivers, time or ports in render(), ... is deprecated
    pytest tests/test_simulation_sim.py             11 failed, 39 passed
      E   ValueError: dt must be greater than zero, not 0     (a step is refused, not range-checked)
      E   AssertionError: TypeError not raised                (sim.tick, sim.dt, sim.trajectory, sim.trigger)
    pytest tests/test_simulation_scenario.py        5 failed
      E   ValueError: AxisScenarioTest must declare dt: a scenario is deterministic because its step size is fixed
    pytest tests/test_decorators.py                 11 failed, 11 passed
      E   AssertionError: TypeError not raised                (@testing_steps(3) with no end)
      E   AssertionError: 0.0 != 15.0                         (set_keyframe(2.5) ran nothing)
      E   AssertionError: 0.0 != 1170.0
    pytest tests/test_keyframe_reversal.py          3 failed, 4 passed
      E   AssertionError: Lists differ: [['t', ['0.0', '0', '0']]] != [['t', ['5.0', '0', '0']]]

`tests/test_simulation_drivers.py`, rewritten, passes there (19): a
`Sim(model)` with no step was already the engine's since 3.3, and its
tests were rewritten to it, not newly red.

## After 3.5a to 3.9

The simulation suite (with `tests/test_machine_*.py` and
`tests/test_mate_existing_joint.py`): **902 passed, 1008 subtests**. With `tests/test_time_base.py`,
`tests/test_decorators.py` and `tests/test_keyframe_reversal.py`: 947.
`tests/test_machine_cost.py` unchanged and green: `TODAY`, `RECORDS` and
the motor's zeros as recorded. `tests/test_core_names_no_split_words.py`
passes.

The whole framework suite, once (13 min 34 s;
`.../scratchpad/p3b/whole-1.txt`): **7 failed, 4977 passed, 71 skipped,
11893 subtests passed**:

- the two of a viewer bundle the bench has not got (known);
- `test_tutorial_counter.test_every_companion_test_passes` (known, task
  6.1) and `test_tutorial_counter.test_every_chapter_builds`, red until
  6.1 as well: chapter 8's model, `docs/tutorial/counter/c08_running.py`,
  declares `time = Time.running()`, and chapter 9's imports it;
- THREE caused by another package: `packages/machinome-node-freecad/
  machinome/node/freecad/adapter.py` imports `run_owned` from
  `machinome.motion.ports`, which design section 18 deletes, so
  `machinome.node.freecad` cannot be imported at all:
  `test_leaf_capability_set.TheBrepMemberTest.test_no_node_class_defines_the_former_member`
  and the two subtests `FreeCADAssemblyNode` and `FreeCADJoint` of
  `test_supported_node_types.TheTableTest.test_the_root_refuses_each_class_naming_its_module`.
  The FreeCAD node type has no companion change (design section 25
  lists the viewer, the movie and the Studio). Task 3.9 is left
  unticked on this alone: the adapter reads, in `_Carrier.simulate`,
  whether the simulation holds its joint's slot, which `held(slot)` now
  answers; who changes the adapter is the pilot's.

Two git accidents, both of the index, both swept into commits the
ordering session made while this work stood uncommitted: the
interrupted builder had staged the deletion of `program.py` (in
`e76e3ba4`); this builder staged the deletions of
`tests/running_project/flexible.py` and `time_drive.py` with `git rm
--cached` (in `cd5cc9f1`, "Rule what run(seconds) answers on a page").
Both deletions are intended by task 3.9; the commits they landed in are
not theirs.

## Review of tasks 3.5a and 3.6 to 3.9 (21 December 2026)

By the session that ordered the work, before the commit.

- Rerun: the simulation suite with `tests/test_time_base.py`,
  `tests/test_decorators.py`, `tests/test_keyframe_reversal.py` and the
  naming test: **948 passed, 1081 subtests passed**. The whole suite as the
  builder ran it: 7 failed, 4977 passed; two need a viewer bundle the bench
  lacks, two are the tutorial's (red until task 6.1: its chapters 8 and 9
  declare `Time.running()` and call `move` and `trigger`), three were the
  FreeCAD node type's.
- The FreeCAD node type, a package beside the framework with no companion
  change of its own: its adapter imported `run_owned`, removed with the
  mechanistic engine. It now reads `held`, which says the same of a slot
  (it holds a value the simulation put there). With it
  `tests/test_leaf_capability_set.py` and `tests/test_supported_node_types.py`
  pass (26 passed, 99 subtests), and 3.9 is ticked.
- Two commits made while the removals were uncommitted in the tree carried
  deletions their messages do not name, the index having held them:
  `e76e3ba4` deleted `machinome/simulation/program.py` (staged by the
  builder the reboot cut off), and `cd5cc9f1` deleted
  `tests/running_project/flexible.py` and `time_drive.py` (unstaged from
  the index by the builder after it, by mistake). All three deletions are
  task 3.9's; between those commits and this one the branch does not
  import. Commits made over a builder's working tree name their paths from
  now on.
- Shown and not decided, for the pilot (known point 7): a start the
  memory disagrees with is not an event at the start. A crank started at
  two turns with its counter at zero keeps the counter at zero; one more
  turn counts one, where three turns from rest count three
  (`DisagreeingStartTest`).
- Left to the builder of 3.10 to 3.13: what the report's last point lists
  (the engine's old error names, `CouplingError` where the spec wants
  `MachineError`, the refusal modules, the stale golden file, helper names).
- Other packages not touched and waiting for their companions: the
  viewer's `stage.py` (a stub keeps `compiled_program` answering) and its
  committed fixtures; the movie's `evaluate.py` (`sim.move`, `sim.trigger`)
  and its seesaw fixture (`Time(loop=20)`, `self.time`).

## Phase 3, closed (tasks 3.10 to 3.13)

Bench at `c57e8b4d`, clean; the simulation suite (the command of the
review above) at **948 passed, 1081 subtests** before anything was
changed.

## 3.10 The table of refusals, in one module

New `machinome/simulation/refusals.py`: every removed word of design
section 22 that the framework refuses in this phase, spelled there and
nowhere else, with the function or class each place of refusal calls:
a simulation's removed members (`simulation_member`, read by
`Sim.__getattr__`; `instant_member`, read by `_At.__getattr__`, so
`sim.py` defines no member named after a removed word), a step given to
`Sim` or to a scenario, words on a named signal, `@testing_steps(n)`
with no end, the three time declarations (`Time` in `motion/ports.py`
raises what the table builds) and `self.time` (`read_time`), `Follow`,
`ConvexProfile` and `profile_overlap`, the names
`machinome.simulation` no longer exports (`REMOVED_EXPORTS`, read by
the package's `__getattr__`), the module that is no longer there
(`REMOVED_MODULES`, refused by an import hook the package installs at
the end of `sys.meta_path`, asked only for a module no finder found),
and the two models the engine cannot take. The module imports nothing
when it is imported; the error class of a refused model is imported
when a model is refused. Texts kept as they were where a refusal
already stood; changed: the removed exports now name `MachineError`
imported from `machinome.simulation` (they named `ClockedError` at its
old path).

- `MachineError` (was `ClockedError`) and `TooManyEvents` are defined
  in `simulation/solving.py`, under the engine, so the locator raises
  them itself: `UnsupportedLaw` and `TooManyCrossings` are gone, their
  raises `MachineError` and `TooManyEvents` (whose inner message no
  longer speaks of ticks; the executor restates it). `ClockedSnapshot`
  is `MachineSnapshot`. Both public names are exported from
  `machinome.simulation` (`_EXPORTS`), `ClockedError` and
  `ClockedSnapshot` are refused there by name.
- A position law reading the coordinate it drives and a dependency
  cycle raise `MachineError` where the tree is first enumerated, which
  `Sim(...)` does on construction (`motion/couplings.py`: `_refuse`,
  and `_refuse_a_cycle` wherever a relation of the cycle is bound twice
  or left waiting). A cycle is found among one assembly's relations of
  several ends (the ones read forward only), a play excluded (the
  engine refuses a cycle of plays by name, as before); it is looked for
  only on a refusal's path, so an enumeration that succeeds pays
  nothing. `MachineError` is a `CouplingError`, as `ClockedError` was,
  so a plain build that met the self-read before still refuses with the
  class it caught.
- `simulation/follow.py` deleted (`Follow` is exported from the table);
  `simulation/profile.py` is the import path of `ConvexProfile` and
  `profile_overlap` (the Curta's tools import them from it) and only
  re-exports them from the table.

Red, new `tests/test_machine_refusals.py` (one test per row; the rows of
a command, a page and the viewer are phase 4's and the companion's),
run on the committed head (`git archive HEAD` into
`.../scratchpad/p3c/head`, the test copied in):

    pytest tests/test_machine_refusals.py -q          12 failed, 21 passed
      E   ImportError: cannot import name 'MachineError' from 'machinome.simulation'
      E   AssertionError: 'MachineError' not found in 'machinome.simulation.UnsupportedLaw is not a name of machinome: a model the simulation cannot take raises ClockedError, imported from machinome.simulation.clocked.'
      E   AssertionError: 'MachineError' not found in '... TooManyCrossings ... raise ClockedError, imported from machinome.simulation.clocked.'
      E   AssertionError: TypeError not raised                (import machinome.simulation.clocked, three ways)

and what the two models raised there (`.../scratchpad/p3c/red310.txt`):

    ReadsItself, CountingReadsItself    CouplingError -- (rack, wheel.turn) drives wheel.turn, stated by ...
    Cycle, CountingCycle                UnreachedCoordinate -- (a, b.turn) drives c.turn: waiting for b.turn. ...
    RestingCycle                        DoublyBound -- c.turn would be bound by the relation (a, b.turn) drives c.turn and by the author's simulate(). ...

Green after the table: every row but the import of the old module (its
three ways stay red until task 3.11 renames the engine's file).
Tests moved to the renamed names, each still asserting what it
asserted: every `ClockedError`, `ClockedSnapshot` and `UnsupportedLaw`
of the framework's tests is `MachineError` or `MachineSnapshot`
imported from `machinome.simulation`, and `TooManyEvents` is imported
from `machinome.simulation.solving`;
`test_clocked_time...test_no_tolerance_is_introduced_on_the_clock` pins
the import line naming `TooManyEvents`; `test_lazy_test_framework`'s
table of exports gains `MachineError` and `MachineSnapshot` and reads
`Follow` from the table.

The last row of the table, the import of the module that is no longer
there (`import`, `from ... import` and `importlib.import_module`), went
green with task 3.11, which renamed the engine's file: 37 passed, 50
subtests (`tests/test_machine_refusals.py` with `tests/test_machine_names.py`).

## 3.11 The names

Red, new `tests/test_machine_names.py`, before any rename (with the
table of 3.10 in place):

    pytest tests/test_machine_names.py -q
    E   AssertionError: Lists differ: ['machinome/core/builder.py:22: compiled_c[77855 chars]ine'] != []
    E   First list contains 889 additional elements.
    (889 lines in 114 files: `tests/test_clocked_document.py` 134,
     `machinome/core/serializer.py` 62, the engine 56, the corpus generator 49, ...)

What it reads: the text of every file of `machinome/`, `tests/` and
`tools/` but a JSON document (a published document or the corpus, whose
form is phase 4's), and the path of every Python module and directory,
for the identifiers of design section 21; outside the table of refusals,
its test and itself. Two spellings of the published document are left to
phase 4 and not read: the quoted (or back-quoted) name of the document's
block, `clocked`, and `CLOCKED_DOCUMENT_VERSION`. And, by file, names
another package's committed files still hold (`PINNED`), each to go when
the viewer's fixtures, page and capture stage and the manual are written
for the one document: the classes `Clocked`, `InvalidClocked` and
`ClockedStateColor` of `tests/color_project/model.py` (their names are in
the identities of the viewer's committed `state-color` documents, which
`tests/test_when.py` and `tests/test_material_document.py` compare byte
for byte), the receipt's `clocked_identity` and the fixture folders
`invalid-clocked`, `clocked-state` of those export scripts, the manual's
page `09-clocked`, the viewer panel's class `clocked-controls`, and in
the serializer the name `compiled_clocked` and the keyword `clocked=` of
`document_body`, which the viewer package's capture stage
(`machinome/viewer/web/stage.py`) imports and passes: kept as a
three-line forward to `compiled_machine` and `machine=`, so a capture
does not break before the viewer's companion is written. It also pins
ruling 2 and ruling 16: `MachineError` and `MachineSnapshot` in
`machinome.simulation.__all__` and in no other `__all__` of the
framework, `Run`, `Commit`, `Stop` and `TooManyEvents` in none, and
`TooManyEvents` a `MachineError`.

Files renamed (old path to new), with `mv`:

| Old | New |
| --- | --- |
| `machinome/simulation/clocked.py` | `machinome/simulation/executor.py` |
| `machinome/simulation/follow.py` | deleted (`Follow` is the table's, exported from `machinome.simulation`) |
| `tools/generate_clocked_corpus.py` | `tools/generate_machine_corpus.py` |
| `tests/clocked-corpus.json` | `tests/machine-corpus.json` |
| `tests/clocked_project/` | `tests/machine_project/` |
| `tests/clocked_documents/` | `tests/machine_documents/` |
| `tests/test_clocked_time.py` | `tests/test_machine_clock.py` (`test_machine_time.py` exists) |
| `tests/test_clocked_refusals.py` | `tests/test_machine_state_refusals.py` (`test_machine_refusals.py` is 3.10's) |
| `tests/test_clocked_{bounds,corpus,declaration,document,endpoint,identity,publication,register,sim,solver}.py` | `tests/test_machine_{...}.py` |

Names renamed, design section 21 and the internal names that follow it:
`ClockedError` -> `MachineError` and `TooManyEvents`, defined in
`simulation/solving.py` (`TooManyEvents` a `MachineError`);
`ClockedSnapshot` -> `MachineSnapshot` (the executor); both exported from
`machinome.simulation` only. `Clocked` -> `Machine`, `clocked_of` ->
`machine_of`, `compile_clocked` -> `compile_machine`, `Sim._clocked` ->
`Sim._machine`, `motion.ports.clocked_marking`/`clocked_owned` ->
`machine_marking`/`machine_owned`; in the serializer `compiled_clocked`
-> `compiled_machine`, `clocked_block` -> `machine_block`,
`ClockedDocumentError` -> `MachineDocumentError`, the parameter
`clocked=` of `document_version`, `bind_document`, `document_body` and
`compiled_controls` -> `machine=`. `UnsupportedLaw` -> `MachineError`,
`TooManyCrossings` -> `TooManyEvents` (both classes gone).
`Request` -> `Run`: the request path that survived as a private path of
the executor (`Machine.move`, `Request`, `_clipped`, `_next_event`,
`_input`, `Bounded.bound_at`/`value_at`) is deleted, and `Commit` keeps
`relations`, `targets`, `time`, `signals` (no `fraction`, `value`),
`Stop` keeps `coordinate`, `side`, `bound`, `value`, `time`, `signals`
(no `input`, `fraction`; `value`, the coordinate where it stopped, is
read by `test_machine_bounds`). `_RequestSteps` is not the request path:
the run's own locator (`Committing.next_event`, called by `_locate`)
uses it, so it stays under its name. Docstrings and comments that said
"clocked", "CLOCKED", "untimed" or cited the archived change
`publish-the-clocked-machine` by name now say what they meant (a machine,
a root with a `State`, the simulation, the executor).

Tests rewritten to the new rule, named: `test_machine_cost.TodayTest`
(1 test) is deleted with the request path it drove; `TODAY` and
`RECORDS` stay literals and stay asserted by signals and runs
(`SignalledTest`: every record equal, the pinned counters, `requests`
and `poses` equal to `TODAY`, `bound_clips` and `bound_evaluations` no
more than `TODAY`'s, design section 23). Moved, each assertion kept:
`test_time_base.DeclarationRefusedTest` (6) and
`test_motion_package...test_the_moved_time_base_is_the_refusal_of_one`
into `test_machine_refusals.DeclarationRefusedTest`;
`test_clocked_sim...test_trigger_is_not_refused_as_a_cadence` into
`test_machine_refusals.SimulationWordsTest`. Removed as a duplicate of
`SimulationWordsTest.test_what_a_machine_was`: the loop over
`sim.running`/`sim.clocked` in
`test_machine_sim...test_a_machine_sim_takes_no_dt_and_holds_the_bank`.
Test fixtures renamed: `materials_project.ClockedCabin` ->
`CountingCabin`; test-local `Clocked` classes -> `Retaining`
(`constraint_project.limited_machine(retaining=)`,
`test_ancestor_constraints`, `test_mate_contracts`) and `Counting`
(`unit_label_roots`); `self.untimed` -> `self.body`,
`untimed_stdout` -> `stdout_without_times`, and the test methods whose
names held a removed word.

Committed fixtures regenerated, each diff shown to be the rename only:
`tests/machine-corpus.json` (`tools/generate_machine_corpus.py`): 42
identities (a fixture's identity reads its module, now
`tests.machine_project.*`), two refusal kinds `ClockedError` ->
`MachineError`, `generated_by` and `corpus`; the five
`tests/machine_documents/*.json`: each its identity only. The digest
`test_model_app.P4_SHA256` of the calculator's `viewer.json`: the same
document built on the committed head and on the bench differs only in
the fixtures' folder in its model paths and in the identity
(`.../scratchpad/p3c/p4_head.json`, `p4_bench.json`); the literal is the
bench's, `77c10100...`, its comment saying so.

Found on the way and fixed (tooling): the corpus generator's
`_degree_of` read a level with no binding as a constant (`as_node` of a
parsed tree wraps it whole); it now rebuilds the parsed tree as the
engine's graph, so `Bilinear` and `Cubic` count as degree two in the
corpus's inventory (the guard already removes them with `Product` and
`ReversibleEngine`).

Other packages: the FreeCAD node type and the engine and node-type
packages import none of the renamed names; nothing in them changed. The
viewer's, the movie's and the studio's are listed in the phase's report
for their companions.

Green: `tests/test_machine_names.py` 5 passed; the simulation suite (its
command now names `tests/test_machine_*.py`, the clocked files being
renamed) **976 passed, 1125 subtests**; the other files the renames
touched (26 files: `test_lazy_test_framework`, `test_ancestor_constraints`,
`test_mate_contracts`, `test_when*`, `test_material_document`,
`test_layers`, `test_unit_labels`, `test_manager_test`, `test_snapshot`,
`test_web_viewer_capture`, `test_export*`, `test_model_app`, ...): 761
passed, 32 skipped, the two reds of the missing viewer bundle, and
`test_model_app.NoAppTest.test_p4_...` until its digest was taken again
(above).

## 3.12 Three projects posed today, stepped against the one engine

Copies in `.../scratchpad/p312/{today,bench}/` (rsync of the project's
`pyproject.toml` and the folders its model and tests read, no `_build`,
no `.git`; read from `projects/` only), one copy run unchanged with the
workspace's environment, which runs framework main (`2f426ae3`), the
other rewritten and run with the bench's. Measured by
`.../scratchpad/p312/measure.py <side> <project>`, run in the copy: the
import, the node's construction, `Sim(...)`'s construction, the meshes,
and the project's own scenario (its instructions at its instants and
its runs, with a cadence where the test has one, a counter standing for
the test's assertion), counting the poses (today: the stepped loop's
`node.set_state` calls; the bench: the executor's `poses` counter).

Chosen: the calculator `Calculators/calculators-reconstruction/abacus`
(`c624c9f`; CadQuery; fourteen ranged drivers, two instructions, a
scenario at `dt = 0.05`), the robot `Robotic-Arms/open_manipulator`
(`33dc35f`; STL; four ranged revolute joints and a ranged gripper, five
instructions, a scenario at `dt = 0.1`), and the motor of
`Actuators/OpenTorque-Actuator` (`4a3446a`; CadQuery and STEP;
`ActuatorPosePreview` turns the rotor `360 * self.time`, a scenario at
`dt = 0.5`): the windmill's case, a part a formula of the time turns,
which becomes a default-on motor.

### The abacus

Today, unchanged copy: `{"import_s": 1.619, "node_s": 0.141, "sim_s":
0.806, "meshes_s": 0.038, "scenario_s": 0.09, "poses": 60,
"cadence_calls": 6, "time": 3.0}`, every driver at 0 after `Clear`
(meshes from the copy's warm build).

Bench copy, rewritten: `dt = 0.05` dropped from `AbacusScenarioTest`,
`sim.at(0.0).trigger(...)` and `sim.at(1.5).trigger(...)` written
`.signal(...)`. **Finding: `Sim(Abacus())` is refused at construction**:

    machinome.node.qualified.DriverIdError: cannot qualify driver 'travel' through node segment 'Column 7': a qualified driver id must be a legal identifier in the runtimes that evaluate it, and 'Column 7' is not (a list-held child is named <attribute>-<index>). Hold the node on its own attribute, or move the driver off it.
      (executor.py `compile_bounds` -> solving.py `qualified_coordinates` -> qualified.py `driver_id`)

The abacus names its list-held columns `name=f"Column {n}"`. A stepped
`Sim` never compiled the ranges of a posed machine; the one engine
compiles every ranged joint at construction (design section 17,
"Construction", which counted two consequences, neither measured), and
the chain of each is addressed by a qualified id, which a node name
with a space cannot be part of. A third consequence, met here: a
posed machine whose children carry names that are not identifiers, and
whose descendants declare ranged joints, cannot be simulated until its
names are. Not a missing word: the project names its columns as
identifiers.

With the columns named `column_{n}` on the copy, the next refusal is
the framework's own naming:

    machinome.node.qualified.DriverIdError: cannot qualify driver 'travel' through node segment 'earth_beads-0': ... (a list-held child is named <attribute>-<index>). Hold the node on its own attribute, or move the driver off it.

`qualified_coordinates` (`simulation/solving.py`), which
`compile_bounds` calls on every construction, qualifies EVERY joint
coordinate of the tree, ranged or not, and a joint of a node held in a
list -- named `<attribute>-<index>` by the framework -- has no
qualified id. So a posed machine with a joint on a list-held child
cannot be built into a simulation at all on the one engine, where its
stepped `Sim` ran (and where, on framework main, a machine with a
`State` or a running root would have been refused the same way). Making
the abacus run would mean holding each of its 35 beads on an attribute
of its own: not the smallest rewrite. **Finding, for the pilot; not
fixed** (the qualification of every coordinate at construction is the
engine's compile as the design states it; which coordinates it should
qualify is a design decision). The abacus is left there and the
calculator measured is the mechanical multiplier.

### The mechanical multiplier, in the abacus's place

`Calculators/mechanical-multiplier` (`d8223e4`; STL; two integer
drivers `west_factor` and `east_factor`, `dtype=int`; two prismatic feet
ranged by numbers and by a `Bound` reading the west factor; three
instructions of one second; `MechanicalMultiplierScenario` at
`dt = 0.1` with a cadence of 0.2 s). Copied: `pyproject.toml`,
`simulation/`, `sources/`.

Today, unchanged copy, twice (the second with the copy's meshes warm):

    {"import_s": 0.901, "node_s": 0.091, "sim_s": 0.003, "meshes_s": 0.734, "scenario_s": 0.01, "poses": 30, "cadence_calls": 15, "time": 3.0, "state": {"east_factor": 12, "west_factor": 2}}
    {"import_s": 0.879, "node_s": 0.087, "sim_s": 0.003, "meshes_s": 0.004, "scenario_s": 0.01, "poses": 30, "cadence_calls": 15, "time": 3.0, "state": {"east_factor": 12, "west_factor": 2}}

Bench copy, rewritten: `dt = 0.1` dropped, the three
`sim.at(t).trigger(...)` written `.signal(...)`. The simulation is
built (node 0.087 s, `Sim` 0.004 s; the four ranges of the feet
compiled as stops, none judged), and **the first run is refused**:

    ValueError: select numbered stations 1–10 and west + 2 through 12
      (the project's `simulation/kinematics.py:pose`, reached from the
       pose the cadence makes at 0.1 s; the machine stays at 0 s)

The model's law takes whole stations only, and the stepped loop's ramp
of an integer driver held a whole number at every tick; a signal carries
`east_factor` from 12 to 11 through 11.9 at 0.1 s. This is design "Open
Questions", item 7 ("the whole intermediate values of a signal on an
integer driver, which the mechanistic ramp guaranteed"), met by a
project that depends on it. **Finding, for the pilot.** Running it on
the bench needs the model's law to accept a fraction (or to be given a
`floor`), which changes what the model says; not done.

### The robot arm

`Robotic-Arms/open_manipulator`, model `OpenManipulatorX` (`33dc35f`;
STL; five ranged drivers, four ranged revolute joints and two ranged
gripper slides; five instructions; `OpenManipulatorXScenarioTest` at
`dt = 0.1`: each instruction at the instant the last ended, run for its
duration, 7.5 s in all). Copied: `pyproject.toml`, `simulation/`, the
`open_manipulator_x` meshes and URDF of `open_manipulator_description/`.

Rewritten on the bench copy: `dt = 0.1` dropped and
`sim.at(sim.time).trigger(instruction)` written `.signal(instruction)`;
nothing else.

    today  {"import_s": 0.874, "node_s": 0.126, "sim_s": 0.004, "meshes_s": 0.969, "scenario_s": 0.055, "poses": 75, "time": 7.5, "state": {"base_yaw": 35.0, "elbow": -35.0, "grip": 20.0, "shoulder": 15.0, "wrist": 20.0}}
    today  {"import_s": 0.893, "node_s": 0.126, "sim_s": 0.004, "meshes_s": 0.019, "scenario_s": 0.054, "poses": 75, ...the same state}
    bench  {"import_s": 0.658, "node_s": 0.116, "sim_s": 0.008, "meshes_s": 0.936, "scenario_s": 0.004, "poses": 5, ...the same state}
    bench  {"import_s": 0.743, "node_s": 0.121, "sim_s": 0.009, "meshes_s": 0.019, "scenario_s": 0.004, "poses": 5, ...the same state}

The bench compiles 12 stops on the six ranged coordinates (none judged)
at construction, which a stepped `Sim` never did: construction 4 ms to
8-9 ms. The scenario poses once a run (5) where the stepped loop posed
once a tick (75), and takes 4 ms where it took 55 ms; it lands every
instruction exactly, as the test asserts.

The project's whole test module through `machinome test
--no-verdict-store simulation/test_open_manipulator_x.py` (14 tests, the
scenario among them), meshes warm: today `Ran 14 tests in 2.26 seconds:
14 passed`, wall 3.35 s; bench `Ran 14 tests in 2.26 seconds: 14
passed`, wall 3.16 s.

### The motor: the actuator's rotor

`Actuators/OpenTorque-Actuator` (`4a3446a`; CadQuery and STEP).
`OpenTorqueActuator` is posed (one ranged driver, three instructions,
`ActuatorInstructionScenarioTest` at `dt = 0.5` with a cadence of
0.5 s over 17 s); `ActuatorPosePreview` turns the motor's rotor
`self.input_angle + 360.0 * self.time`, the windmill's case, and its
test keyframes `time=1.0` for one motor turn. Copied: `pyproject.toml`,
`simulation/`, `STEP/`.

Rewritten on the bench copy: `dt = 0.5` dropped and the three
`sim.at(...).trigger(...)` written `.signal(...)` in `test_actuator.py`;
the preview's formula of the time written as a motor on a driver that
is on from the moment the machine is built, the base class's
`simulate()` (which binds the rotor to the input) replaced by none:

    def _turned(sources, target):
        return lambda input_angle, on: input_angle

    def _motor(sources, target):
        return lambda input_angle, on: 360.0 * on

    class ActuatorPosePreview(OpenTorqueActuator):
        on = Driver(default=1, range=(0, 1))
        (OpenTorqueActuator.input_angle & on).drives(
            OpenTorqueActuator.motor_rotor.spin, law=_turned, rate=_motor)

        def simulate(self):
            pass

(`simulation/reducer.py`'s `ReducerPosePreview` reads `self.time` the
same way, for `test_reducer.py`, which was not measured.)

The scenario (`measure.py`):

    today  {"import_s": 1.63, "node_s": 0.106, "sim_s": 0.768, "meshes_s": 4.011, "scenario_s": 0.017, "poses": 34, "cadence_calls": 34, "time": 17.0, "state": {"input_angle": 0.0}}
    today  {"import_s": 1.575, "node_s": 0.099, "sim_s": 0.784, "meshes_s": 0.014, "scenario_s": 0.016, "poses": 34, ...}
    bench  {"import_s": 1.555, "node_s": 0.107, "sim_s": 0.599, "meshes_s": 3.701, "scenario_s": 0.014, "poses": 34, ...}
    bench  {"import_s": 1.653, "node_s": 0.115, "sim_s": 0.61, "meshes_s": 0.014, "scenario_s": 0.015, "poses": 34, ...}

34 poses on both sides: the stepped loop poses each of its 34 ticks, the
one engine each of the 34 cadence instants (design section 17, "the same
test with `every(dt)` poses the same `n` times"). Every instruction
lands; the driver ends at 0.

The motor (`.../scratchpad/p312/preview.py`: the preview built with its
defaults bound, keyframed at 1, 0.25 and 8 s, then 37 keyframes from 0
to 1 s, as a film of it would take them):

    today  {"node_s": 0.917, "keyframe_1.0": {"s": 0.001, "sun": 360.0, "carrier": 45.0}, "keyframe_0.25": {"s": 0.0, "sun": 90.0, "carrier": 11.25}, "keyframe_8.0": {"s": 0.0, "sun": 2880.0, "carrier": 360.0}, "sweep_37_instants_0_to_1_s": 0.015, "sweep_last": 360.0}
    bench  {"node_s": 0.666, "keyframe_1.0": {"s": 0.004, "poses": 1, "sun": 360.0, "carrier": 45.0}, "keyframe_0.25": {"s": 0.004, "poses": 1, "sun": 90.0, "carrier": 11.25}, "keyframe_8.0": {"s": 0.004, "poses": 1, "sun": 2880.0, "carrier": 360.0}, "sweep_37_instants_0_to_1_s": 0.102, "sweep_last": 360.0}

The same positions at every instant. A keyframe is a run from rest on
the bench (ruling 10): it builds the engine over the tree and runs to
the instant, one pose, 4 ms where today's keyframe bound the time in
under 1 ms; a sweep of 37 instants 102 ms where it took 15 ms.

The project's test module through `machinome test --no-verdict-store
simulation/test_actuator.py` (6 tests; the scenario checks the seat
inventory, B-rep, at each of its 34 cadence instants), meshes warm:
today `Ran 6 tests in 2094.89 seconds: 6 passed`, wall 2098.38 s.
Bench, rewritten copy: `Ran 6 tests in 2121.66 seconds: 6 passed`, wall
2125.14 s, the preview's keyframe test among them (one motor turn at
1 s: sun 360, carrier 45). The 34 B-rep checks are the time on both
sides; the engine's own work in it is the scenario's 15 ms.

### 3.12 in a table

| Project | What was rewritten | Poses of its scenario, today / one engine | `Sim(...)` built in, today / one engine | Its scenario, today / one engine | Its tests, today / one engine |
| --- | --- | --- | --- | --- | --- |
| The arm (`open_manipulator`, ranged joints) | `dt` dropped; `trigger` to `signal` | 75 / 5 | 4 ms / 8-9 ms (12 stops compiled) | 55 ms / 4 ms | 14 passed, 3.35 s / 14 passed, 3.16 s |
| The actuator (`OpenTorque`, the rotor a motor) | `dt` dropped; `trigger` to `signal`; the rotor's formula of time a default-on driver and `rate=` | 34 / 34 | 0.78 s / 0.60 s | 16 ms / 15 ms | 6 passed, 2098 s / 6 passed, 2125 s |
| ... its motor, keyframed | (the rewrite above) | - / 1 a keyframe | - | 37 keyframes from 0 to 1 s: 15 ms / 102 ms | (in the line above) |
| The multiplier (a calculator) | `dt` dropped; `trigger` to `signal` | 30 / refused | 3 ms / 4 ms | 10 ms / refused at its first cadence | not run |
| The abacus (a calculator) | as the multiplier, and its columns named as identifiers | 60 / not built | 0.81 s / refused | 90 ms / - | not run |

Same positions and the same final states where both ran. Two findings,
for the pilot, neither fixed: a posed machine whose joints sit on a
list-held child cannot be built into a simulation (the abacus), and a
model whose law takes only whole values of an integer driver is refused
on a signal's way (the multiplier, design "Open Questions" item 7).

## 3.13 Phase end

The simulation suite, its files renamed:

    env -C .../packages/machinome bash -c ".venv/bin/python -m pytest tests/test_machine_*.py tests/test_simulation_*.py tests/test_controls.py tests/test_couplings.py tests/test_state_*.py tests/test_mate_existing_joint.py tests/test_time_base.py tests/test_decorators.py tests/test_keyframe_reversal.py tests/test_core_names_no_split_words.py -q"
    976 passed, 1125 subtests passed

(948 / 1081 at the start of 3.10: +28 tests of `test_machine_refusals.py`
and `test_machine_names.py`, the moved ones counted once, less
`TodayTest`.) `tests/test_machine_cost.py`: 6 passed, 26 subtests;
`RECORDS` equal by signals and runs, the counters `TODAY` pins equal,
`bound_clips` and `bound_evaluations` within them, the motor's zeros as
recorded.

The whole framework suite, once, in the background (14 min;
`.../scratchpad/p3c/whole.txt`): **4 failed, 5005 passed, 71 skipped,
14066 subtests passed**, the four expected and no other: the two of a
viewer bundle the bench has not got
(`test_model_app.ExportTest.test_e2_...`,
`test_snapshot.SnapshotIntegrationTest.test_load_and_prepare_for_the_web_viewer_writes_no_root_scad`)
and the tutorial's two (`test_tutorial_counter...test_every_chapter_builds`,
`...test_every_companion_test_passes`, red until task 6.1). The three
`test_material_declaration.StepTest` tests passed.

Left as found, for phase 4: `tests/expression_type_golden.py --check`
(not collected by pytest) no longer runs at all: its fixture reads the
driver `cycle` where it read the time since 3.7, and the flexible leaf
it builds refuses the symbolic expression (`TypeError: coil cannot be
evaluated: its port 'height' is bound to the expression ...`), so
`tests/data/expression_type_golden.json` cannot be regenerated by it as
it stands; the document it pins changes again with the one form.
`Machine.published` still writes `'clock': None` (design section 19
says `"time"`; the document's form is phase 4's).

## Review of tasks 3.10 to 3.13 (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched this time, every change inside `packages/machinome/`).

Run again: the simulation suite, by the command of 3.13, **976 passed,
1125 subtests**; the whole framework suite, once, **4 failed, 5005 passed, 71 skipped, 14066 subtests passed**, the
four the expected ones (the two of the viewer bundle the bench has not
got, the tutorial's two).

Read: `machinome/simulation/refusals.py` whole against the table of
design section 22 (every row has its text; the import of the old module
is refused by a finder appended to `sys.meta_path`, asked only for a
name no other finder found, raising `TypeError` as the section says a
removed word does); `tests/test_machine_names.py` against the list of
design section 21 (the same identifiers, no more; the word "kind" where
it names a formula's node, a control or a material is left, ruling 11).
Accepted as the builder left them, each to go with the phase named: the
exemptions of `PINNED` and the quoted block name (phase 4 and the
viewer's fixtures; the manual's page with task 6.1), the three-line
forward in the serializer (the viewer's capture stage, phase 4),
`profile.py` as the import path of two refusals (the Curta's tools
import from it, gone at its migration), `_RequestSteps` under its name.

The two findings of 3.12, and what is done with each:

- **The multiplier** is not a new question. Ruling 19, given on
  21 December 2026 after this builder's brief was written, already says a
  whole-number input glides through fractions and a model that needs a
  whole number rounds in its own law; the multiplier is the first project
  met whose law refuses a fraction, and its law is changed at its
  migration. The count that ruling was given with was short, and is
  corrected in `proposal.md` (61 drivers on 11 machines, counted by
  syntax tree: `int_drivers.py`, kept with the measurement's scripts in
  the workspace's
  `workflow/ongoing/unified-simulation-model-probes/posed_projects_measured/`).
  The pilot is told of the corrected count.
- **The abacus** is a fault of the engine as built, not a question for
  the pilot: a machine that is simulated today must be simulated on the
  one engine, and holding 35 beads each on an attribute of its own is not
  a migration. The abacus holds its columns in a list under names with a
  space, and each column its beads by `.repeat()`, a relation fanned over
  them: declarations the framework documents. Files of the catalogue's
  main checkouts that write `.repeat(` (the word counted, not what each
  repeats): the car 77, the Metamaquina 44, the calculators 12, and
  some twenty-five other projects. The wart of the
  same refusal under a running root (`workflow/warts.md`, "A `.repeat()`
  child that owns a JOINT cannot run under a running root") was left open
  when only two of the three engines met it; on one engine every machine
  meets it. Task 3.14 closes it, red first, with nothing changed in what
  a developer writes: a driver or a `State` on such a child stays refused
  by name, as the baseline `kinematics` requirement has it.

Added to `tasks.md` at this review: 3.14 (above), 3.15 (ruling 20: a run
is never refused for being long) and 3.16 (the signals replaced on a
machine whose time is not running are bounded), which waited for this
builder to release the file. The head of `tasks.md` now names the
simulation suite's files as they are.

The measurement's scripts and outputs were in the scratchpad only; they
are copied to the workspace folder named above.

## 3.14 A joint on a repeated or list-held child

**Red.** New `tests/test_machine_repeated.py` on the fixture
`tests/machine_project/repeated.py`, shaped as the abacus is: a root
`Soroban` with three ranged drivers; a `Columns` node (named `Columns`)
holding two columns in a list under the names `Column 2` and `Column 1`,
fed in the root's own `simulate()` as the abacus feeds its columns; each
column holding four beads by `.repeat()` (`earth_beads-0` ... `-3`), each
bead a prismatic `travel`, one relation fanned over them from the
column's port (`earth.drives(earth_beads.travel, law=earth_lift)`, the
abacus's law shape over `clamp01`); a third column on an attribute under
the name `Column 9`, fed by `earth_9.drives(ninth.earth)`, whose beads are
ranged 0 to 5 mm (a stop), and the beads of `Column 1` ranged the same
way (reached through the root's code: judged, ruling 13). `TwinSoroban`
is the same machine with every part on an attribute of its own. The
abacus declares no control, so the fixture has none.

    env -C .../packages/machinome bash -c ".venv/bin/python -m pytest tests/test_machine_repeated.py -q"
    7 failed, 2 passed

Every test that builds the soroban failed at construction with the
refusal 3.12 met:

    DriverIdError: cannot qualify driver 'travel' through node segment 'Column 2': ...

and the motor's refusal named the part by its class, not its path:

    AssertionError: 'Gate 1.plate.lift' not found in 'on drives gate.plate.lift: the part it moves, Plate.lift, has no qualified id in this tree, ...'

The two that passed red are refusals that stay as they were (a driver
on a repeated child, a state on a list-held child).

**Implemented.** `qualified_coordinates` (`solving.py`) keys the engine's
table of joint coordinates by the part's path of linked names and the
joint's, joined by dots, with no segment rule: `Column 9.earth_beads-3.travel`,
`Columns.Column 1.earth_beads-0.travel`. The key labels a stop, a bound,
a judged range and a control's coordinate; it is never a free name of an
expression. `driver_id` is unchanged, and everything still qualified
through it keeps its refusal: a driver or a state on such a child
(`drive_tree`), a bound's `reads=` of such a coordinate
(`_qualified_reads`), a motor's part and a play's follower (their memory
is published under the part's id). The refusals' messages name such an
end by its path where they named it `<ClassName>.<name>`
(`solving._named`, used by `_qualified` and `executor._slot_name`): a
bound's read is refused as `reads 'Gate 1.plate.lift', which the run
does not bank`, a motor as `the part it moves, Gate 1.plate.lift, has no
qualified id`.

**Green.** `tests/test_machine_repeated.py`: 9 passed, 8 subtests. What
they show: the soroban is built (8 bounds, on `Column 9.earth_beads-0..3.travel`;
4 judged ranges, on `Columns.Column 1.earth_beads-0..3.travel`); signals
`earth_2` to 2.5, `earth_1` to 0.5, `earth_9` to 0.5 and a run of 1 s
give every bead's travel, every bead's serialized placement, the bank and
every signal's entry exactly as the twin does; `earth_9` to 4 is halted at
`Column 9.earth_beads-3.travel` high 5.0 at the twin's instant (the twin's
stop is `ninth.bead_3.travel`), `blocked`, while `earth_2` completes;
`earth_1` to 4 is refused at the pose,
`Columns.Column 1.earth_beads-0: joint 'travel' declares the range 0.0 to 5.0 mm, and 7.0 is outside it, above its high bound`,
with the bank and the snapshot unchanged; every free name of every
published bound's `value` and `bound` is in `published_names()` (the
bank and the own-name). Still refused, each by name: `Driver` on a
repeated child (`DriverIdError`, `'push'`, `'rods-0'`), `State` on a
list-held child (`'count'`, `'Tally 1'`), a `Bound` reading
`Gate 1.plate.lift`, a motor moving it.

`tests/test_machine_cost.py`: 6 passed, 26 subtests, the counters as
recorded. The simulation suite: **985 passed, 1133 subtests** (976 / 1125
+ the 9 tests and 8 subtests of the new file). Also run, for the messages
`_named` now words: `tests/test_ancestor_constraints.py`,
`tests/test_joints.py`, `tests/test_direct_part_motion_review.py`,
228 passed.

Where a published expression would have to name such a coordinate: a
motor's part (its id is a free name of the rates, and of an event that
reads the part) and a play's follower (the held memory is keyed by it).
Both stay refused at construction by name, as before; neither occurs in
the abacus. Nothing else of the block names a coordinate in an
expression: a bound's chain and bound read only the bank (shown above),
a control publishes its coordinate as a label, and `commits` read drivers
and states.

**The abacus.** The scratch copies of 3.12
(`.../scratchpad/p312/{today,bench}/abacus`) were still there. On the
bench copy the columns' names were put back as the project has them
(`Column {n}`; the copy is now the project's `abacus.py`, byte for
byte), the rewrite of 3.12 kept (`dt` dropped, `trigger` written
`signal`). Measured with 3.12's `measure.py` and with a script
(`.../scratchpad/p314/positions.py`) that runs the project's scenario
(`Show 1 234 567` at 0, `Clear` at 1.5, runs of 1.5 and 1.5, a cadence of
0.5) and records every bead's travel at each cadence instant, at 1.5 s
and at the end, today's side on the workspace's environment (framework
main) and the bench's on its own:

| | today | one engine |
| --- | --- | --- |
| `Sim(...)` built in | 0.81 s (`measure.py`), 1.21 s (`positions.py`) | 0.65 s, 0.60 s |
| its scenario | 90 ms, 95 ms | 8 ms, 7 ms |
| poses of its scenario | 60 | 6 |
| cadence calls | 6 | 6 |
| final state | every driver 0 at 3.0 s | the same |
| bead travels at 0.5, 1.0, 1.5, 2.0, 2.5, 3.0 s | | equal, all 35 beads at every instant |

The project's test module was not run on either side: it checks
`assertNoSolidInterference` over the CadQuery assembly at six instants
and in `test_assembly_integrity`, with several more CadQuery checks, the
kind 3.12 measured at about 35 minutes on the actuator.

## 3.15 Ruling 20: a run is never refused for being long

**Red.** New `LongRunTest` in `tests/test_machine_rate.py` (fixtures
`motors.SixtyHertz`, `motors.Alternating`, and the astrarium) and in
`tests/test_machine_time.py` (the solver's `Endless`, and the new
`machine_project/refiring.py`):

    env -C .../packages/machinome bash -c ".venv/bin/python -m pytest tests/test_machine_time.py tests/test_machine_rate.py -q -k LongRun"
    6 failed

- a minute of a shaft turning sixty times a second, an event each turn:
  `TooManyEvents: moving 'time' by 60.0 would cross 3599 surfaces of the committing relation (shaft.turn, turns) commits turns, and 1000 is the most one relation is admitted on one run. ... Split it into shorter runs.`
  (refused before a single event, by the cap on the surfaces one
  location enumerates over a piece);
- a rate of its own part switching at every turn, ten seconds:
  `TooManyEvents: moving 'time' by 10.0 would cross 1999 surfaces of the committing relation (on, shaft.turn) drives shaft.turn, its rate switching at floor((shaft.turn / 360)), ...`;
- a crank signalled 1001 turns over one second:
  `TooManyEvents: moving 'crank' by 360360.0 would cross 1001 surfaces ... Split it into shorter runs.`;
- the relation that fires again as soon as it has fired
  (`crank > mark`, writing `mark = crank`): refused, but as
  `would commit more than 1000 events ... Split it into shorter runs.`,
  which does not say what the machine does;
- a signal of zero duration carrying the crank across 1001 surfaces:
  refused, the message saying to split the run, not to give a duration;
- the astrarium wound slowly: refused as
  `... would switch more than 1000 times at ((shaft.turn - wind) < 10), and 1000 is the most one relation is admitted on one run. ...`,
  with no word of time not passing.

**How the engine tells a long run from a machine that never settles.**
It no longer counts a relation's events over a run. It counts, per
relation (a rate's switch included), the events it fires IN A ROW WITH
NO TIME PASSING BETWEEN THEM: an event at the same instant as that
relation's previous one, or landed in the same name at the same value or
at the next representable value beyond it, extends the row; any other
event of it starts the row again at one (`_settling`,
`_no_time_between`). More than `_MAX_CROSSINGS` (1000, unchanged) in a
row refuses the run, nothing committed. The row is kept over the pieces
of one run split at scheduled instants. Measured on the astrarium wound
slowly: its 1000 switches before the refusal are each exactly one ulp of
the clock after the one before (`3.552713678800501e-15` at 20 s, every
gap), so the rule is exact in floats and needs no tolerance; the
relation of `machine_project/refiring.py` fires at the next representable
value of the crank each time.

The other half: locating the next event no longer enumerates every
surface of the rest of a piece (which made a minute of a 60 Hz motor
3599 surfaces in one call, refused before any event). `_located` takes
the first crossings in path order, at least `_FIRST` (8), with whether
any lie beyond (`solving._first_surfaces`, `JumpPlan._solved(first=)`,
`_quadratic_crossings(first)`); `next_event` and `next_event_joint` look
for the event among them and, only where none of them is the event and
more lie beyond, among eight times as many. Each crossing is solved by
the same arithmetic as among all of them, so what is found is unchanged;
a kinked level still solves every stretch between its kinks (the counters
`solves` and `level_evaluations` stay as recorded) and keeps the
crossings only up to the first stretch not taken whole. The cap on the
surfaces one level crosses along a piece stays only where the piece has
no duration (`Bounded.clip(timed=)`, `JumpPlan.cuts(most=)`): a bound's
partition of a piece along which time passes is never capped.

A signal of zero duration carrying an input across more than a thousand
surfaces of one relation: **kept refused** (`_never_settles`, its first
branch), with a message saying to give the signal a duration
(`sim.signal('crank', ..., duration=...)`). Its events are all at one
instant, which is exactly what the guard is for; admitting them would
count a piece of no duration differently from every other place where no
time passes, and a zero-duration signal across a million surfaces would
be a million events at one instant.

**Green.** The six of `LongRunTest` pass: the minute of the 60 Hz motor
commits 3600 events, each turn `k` at the representable instant nearest
`k / 60` on its far side (within 2 ulps; the third is
`0.049999999999999996`, where `floor(21600 t / 360)` first reads 3), the
last at 60.0, `turns` 3600, the shaft at 1296000.0, in 0.27 s; the
alternating rate switches 1999 times in 10 s (1333 at a whole turn, 666 at a whole pair) and stands at 480060
(`assertAlmostEqual`, 6 places), 0.20 s; the crank signalled 1001 turns
over a second commits 1001; the refiring relation, the zero-duration
signal and the astrarium are refused, each by a message saying what the
machine does, none saying to split the run, the bank and the snapshot
unchanged.

Measured (`.../scratchpad/p314/long.py`, under `tracemalloc`): the 60 Hz
motor run for 60 s, 3600 events, 0.88 s, peak 1.5 MiB; for 600 s, 36000
events, 9.9 s, peak 15 MiB; one `next_event` call and one solve per
event, about ten level evaluations per event (the far-side landing),
one pose. Linear in the events, and the memory is the `Run`'s own
commits.

What grows with a run, besides what it returns: `fired` holds one entry
per relation; `_located` holds at most the first crossings asked for;
the pieces of a run are one per signal arrival, halt or stop; a bound's
partition of one piece with duration holds every surface its level
crosses on that piece while the piece is clipped (transient, never
kept); and `Sim.run` keeps one `Run` per scheduled instant inside the
run until it merges them at the end (grows with the `every` and `at`
instants of the run, not with its events; not changed here).

**Tests rewritten to the new rule** (each asserted the refusal of a run
for the count of its events or surfaces, which ruling 20 removes):

- `test_machine_solver.CrossingMaximumTest.test_more_events_than_the_maximum_are_refused`
  becomes `test_more_events_than_the_maximum_over_a_second_are_admitted`
  (1001 events committed);
- `test_machine_solver.CrossingMaximumTest.test_the_maximum_is_judged_over_the_events_of_a_run`
  becomes `test_events_over_two_pieces_are_admitted_every_one` (1200
  teeth);
- `test_machine_schedule.WholeRunTest.test_the_maximum_of_events_is_judged_over_the_whole_run`
  becomes `test_a_long_run_split_at_its_instants_commits_what_it_holds`
  (1200 teeth with a cadence, the same commits as four runs of half a
  second);
- `test_machine_schedule.WholeRunTest.test_a_refusal_after_a_scheduled_instant_changes_nothing`
  keeps its subject on a runaway (`refiring.ArmedRefiring`, which starts
  firing again and again at 72 degrees, 2.24 s) in place of the 1200
  teeth;
- `test_machine_clock.EventsOnTheClockTest.test_a_request_crossing_the_maximum_is_refused`
  becomes `test_a_run_of_more_releases_than_the_maximum_is_admitted`
  (1001 releases in 1001 s);
- `test_machine_bounds.ClassificationTest.test_too_many_crossings_is_re_raised_as_the_machine_refusal`
  becomes `test_a_path_past_more_surfaces_than_the_maximum_is_admitted`
  (the crank halted at the first tooth's edge, `nextafter(1.0, 0.0)`,
  blocked; the partition of its 100000 degrees, some 33000 cuts, takes
  0.34 s); the `Chattering` fixture's docstring says so.

**The corpus.** The Counter's run refused for the count
(`crank by 400000.0` over one second, 1111 events) is now admitted, which
would leave the corpus without the feature "a run refused for exceeding
the event maximum" (the generator refuses to write it so). The script's
signal is given `'duration': 0`: 1111 events at one instant, refused.
Regenerated with `tools/generate_machine_corpus.py`; `diff` against the
committed `tests/machine-corpus.json` is the script line alone,
`"by": 400000.0` gaining `"duration": 0`. Every recorded bank, refusal
kind and named name is unchanged (the zero-duration message is worded
without the bank name `time`, so the names a refusal must mention stay
`crank`, `tens`, `units`).

For the viewer's companion, what its runtime must do the same way (the
viewer is not edited here): (1) drop the count of a relation's events
over a run and the cap on the surfaces one event location enumerates
(`jumps.ts` `span > limits.maxCrossings`, `found.length >
limits.maxCrossings`, the run's `taken > maxCrossings`); (2) keep, per
relation and per rate switch, the instant, the name landed in and the
landing of its last event and how many it has fired in a row: an event
at the same instant, or landed in the same name at the same value or at
the next representable value beyond it, extends the row, anything else
starts it at one; a row over `limits.max_crossings` refuses the run,
nothing committed; the row carries over a run split at scheduled
instants and starts afresh with each run; (3) cap a bound's partition
only on a piece of no duration (signals of zero duration at the standing
clock), at `max_crossings` surfaces of one level; (4) replay the corpus's
Counter step as a refusal of a zero-duration signal, naming `crank`.
`limits.max_crossings` keeps its key and its value, 1000; what it bounds
is the row, not the run.

The simulation suite: **991 passed, 1133 subtests** (985 after 3.14, +6
of `LongRunTest`; the six rewritten counted once).
`tests/test_machine_cost.py`: 6 passed, 26 subtests, every counter as
recorded.

**Where the evidence differs from the change's text** (not edited here):
`specs/simulation/spec.md` still requires a run refused when "one
committing relation's located events in it exceed one thousand" (the
requirement and its scenario "Too many events of one relation are
refused") and a rate refused "when one switch of a rate law changes
branch more than one thousand times in one run, whatever the cause";
`specs/export/spec.md` defines `max_crossings` as a constant of the
locator without saying what it bounds; `design.md` section 1 ("a
`TooManyEvents` cap of `_MAX_CROSSINGS` events of one relation") and
section 9 ("it counts toward the maximum of a run").

## 3.16 The signals replaced on a machine whose time is not running

**Red**, written in `tests/test_machine_signals.py` and run:

```python
class StormTest(BaseNodeTest):
    def stormed(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360, duration=2)
        sim.run(1)
        for index in range(1000):
            sim.signal('crank', to=float(index), duration=2)
        return sim

    def test_a_thousand_signals_keep_no_more_than_an_input_each(self):
        sim = self.stormed()
        self.assertLessEqual(len(sim._machine._replaced),
                             len(sim._machine.drivers))
```

    AssertionError: 1000 not less than or equal to 1

**What a run lists today** after that storm (one run of 1 s;
`.../scratchpad/p314/storm.py`): `Run.signals` has **1001 entries**, in
order: `('crank', 'cancelled', 180.0)` (the signal on its way before the
storm, which the run before reported `active` at 180.0), then **999
entries `('crank', 'cancelled', 0.0)`** (every signal of the storm but the
last, each sent from where the crank stood and replaced before any time
passed), then `('crank', 'active', 409.5)` (the last, to 999 over 2 s,
half way). The run after lists `('crank', 'completed', 819.0)` alone.
Snapshots carry the bank only (`{'crank': 180.0, 'units': 0, 'tens': 0,
'time': 1.0}`, no signal); `kept()`, what a refused run puts back,
carries the replaced list whole. A `restore` during a storm of five adds
the five to the list as `cancelled` (the run after lists six entries).

So bounding what is kept changes what a run returns (ruling 16), and
**the task is stopped there**, its box left unticked, nothing changed in
the engine, the test above taken back out of the suite so that the suite
stays green. Ways forward, for the ordering session:

1. **The smallest bounded record.** Keep, per input, only the first
   signal replaced since the last run (the one a run saw on its way, or
   the first sent after it) and the signal on its way. A run after the
   storm then lists two entries for the crank:
   `('crank', 'cancelled', 180.0)` and `('crank', 'active', 409.5)`; the
   999 signals that never moved are not listed. Kept: at most one
   replaced signal per input. Changes what `Run.signals` lists: a signal
   sent and replaced before any run is never reported.
2. **The same listing, bounded storage.** Every signal replaced with no
   time passing since it was sent travelled nothing and is
   `('<input>', 'cancelled', 0.0)`; keep, per input, the first replaced
   signal and a count of such signals, and write the count's entries when
   the run reports. `Run.signals` lists exactly what it lists today; the
   machine keeps one entry and one number per input between runs, but
   the run that follows still returns a list as long as the storm.

## After 3.14 to 3.16

The simulation suite, by the command at the head of `tasks.md`: **991
passed, 1133 subtests** (976 / 1125 at the start: +9 tests and 8
subtests of `test_machine_repeated.py`, +6 of `LongRunTest`; the six
rewritten tests counted once). `tests/test_machine_cost.py`: 6 passed,
26 subtests, every counter as recorded.

The whole framework suite, once, in the background (15 min,
`.../scratchpad/p314/whole.txt`): **4 failed, 5020 passed, 71 skipped,
14097 subtests passed**, the four the expected ones: the two of a viewer
bundle the bench has not got
(`test_model_app.ExportTest.test_e2_...`,
`test_snapshot.SnapshotIntegrationTest.test_load_and_prepare_for_the_web_viewer_writes_no_root_scad`)
and the tutorial's two. (Begun before `_located` lost its unused
parameter; the simulation suite was run again after it, with the result
above.)

3.16 is left unticked: its red stands in its section, and it waits on
what a run lists after a storm of signals.

## Review of tasks 3.14 to 3.16 (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched, every change inside `packages/machinome/`).

Run again: the simulation suite, **991 passed, 1133 subtests**. The whole
suite is the builder's run (4 failed, 5020 passed, the four expected); it
is run again when 3.16 is built.

**3.14** is accepted as built. The abacus runs with its columns named as
the project names them and its beads repeated, the same travels as today
at every instant measured, 6 poses where it posed 60. What stays refused
by name is what a developer addresses: a driver or a state on such a
child, a bound reading such a child's coordinate, and a part on such a
child moved by a `rate=` relation or followed through a `Play`. The last
two are new to every model (no model could state them before this
change), so nothing that runs today loses them; recorded in design
section 17, a project that needs one brings it as a finding. The wart of
the repeated joint under a running root is closed by this for what it
said; `workflow/warts.md` is edited in task 6.4.

**3.15** is accepted as built. How the engine tells a long run from a
machine that never settles is in its section above and now in the spec
text and the design, which the builder rightly left alone: the
`simulation` requirement and its scenario that refused a thousand events
of one relation in a run are rewritten to ruling 20 (a row of events with
no time passing between them; three scenarios in place of one), the
rate's refusal the same way, `max_crossings` is said to bound the row in
the `export` delta, and design section 1 and "Open Questions" item 3
carry an "As built". The zero-duration signal across more than a
thousand surfaces stays refused, saying to give it a duration: it was
refused before this change too, and its events are all at one instant.
The builder's report adds, and this review did not rerun it: the commits
of a run split at scheduled instants equal those of the same runs made
one after another (the spec's scenario, asserted by
`test_a_long_run_split_at_its_instants_commits_what_it_holds`), and
their instants can differ by one representable value from those of the
run left whole. Nothing promises the latter.

**3.16**, stopped by the builder as its assignment said. Decided here,
not by the pilot, and told to him: the spec says a run lists the signals
on their way during it, and he was told on 21 December that only a signal
that was on its way during a run needs remembering, at most one for each
input. So: for each input the machine keeps the signal on its way and no
more than one replaced signal, the one a run has listed and that was
replaced since, listed `cancelled` once by the next run; a signal sent
and replaced with no run between is listed by no run. The run after the
storm lists two entries where it listed a thousand and one. Written into
task 3.16, the `simulation` delta (a sentence and a scenario) and design
section 3; built by a fresh builder.

For the viewer's companion (phase 4), from these three: the runtime keys
its coordinates as the engine does; it counts the row and not the run
(the builder's list in "3.15"); and a signal's promise on a page whose
machine is stopped is answered `cancelled` when the signal is replaced,
since no run will list it.

## 3.16, built

**Red**, `StormTest` in `tests/test_machine_signals.py` (the first
builder's test, with the listing the review decided), run by
`pytest tests/test_machine_signals.py -q -k StormTest` before the engine
was touched: **3 failed, 1 passed**.

- `test_a_thousand_signals_keep_no_more_than_an_input_each` (one signal
  listed by a run, then a thousand on the crank, then a run that must list
  `('crank', 'cancelled', 180.0)` and `('crank', 'active', 409.5)`):
  `AssertionError: 1000 not less than or equal to 1`.
- `test_with_nothing_on_its_way_before_a_run_lists_the_last` (the storm
  alone, then a run that must list `('crank', 'active', 499.5)` alone):
  `AssertionError: 999 not less than or equal to 1`.
- `test_a_signal_a_restore_ends_before_any_run_is_listed_by_none` (a
  signal sent and ended by a restore, no run between):
  `Lists differ: [('crank', 'cancelled', 0)] != []`.
- `test_a_signal_a_run_of_zero_seconds_listed_is_listed_cancelled`
  passes before and after: it guards the rule against reading "listed by
  a run" as "time passed while it was on its way" (a run of zero seconds
  lists the signal `active` at 0, and the next run lists it `cancelled`
  at 0).

**Built**, in `machinome/simulation/executor.py`: a `_Signal` carries
`listed`, set when a run (`run_to`, a run of zero seconds and each piece
of a run split at a scheduled instant included) lists it on its way.
`Machine._replaced` is a dict by input in place of a list: a signal
replaced by `signal()` (a scheduled one inside a run included), or ended
by `restore`/`reset`, is kept there only if it is `listed`, and is
otherwise dropped; the next run lists the kept one `cancelled` and empties
the dict. `kept()` carries `listed` with each signal's outcome and
`put_back` restores it, so a refused run's pieces mark nothing and what it
puts back is the bounded dict it took. Green: `tests/test_machine_signals.py`
**46 passed, 32 subtests**.

What a run lists now, by a scratch script
(`.../scratchpad/p316/inside.py`):

- a signal on its way replaced at a scheduled instant inside the run is
  listed by it as before: `[('crank', 'cancelled', 90.0), ('crank',
  'active', 5.0)]`;
- two signals scheduled at the same instant inside a run on one input:
  the first, sent and replaced at that instant with no piece of the run
  between, is listed by no run (before: a third entry `('crank',
  'cancelled', 0.0)`): `[('crank', 'cancelled', 90.0), ('crank',
  'active', 10.0)]`;
- the first builder's `restore` during a storm of five, after a run that
  listed the first signal: the run after lists one entry, `('crank',
  'cancelled', 180.0)`, where it listed six; nothing is kept after it.

**Tests rewritten**: none. No test of the suite asserted an entry for a
signal sent and replaced, or ended by a restore, with no run between; the
"storm of five" was the first builder's scratch script, not a test.

**The corpus** changes in one place, and the generator was run again
(`tools/generate_machine_corpus.py`): the Counter's last step (`run 0.0`)
listed `('crank', 'cancelled', 0)` for the signal of zero duration by
400000 that the refused `run 1.0` never listed, replaced by the signal by
1080; under the rule it is listed by no run. `diff` of the corpus before
and after is those five lines (`758,762d757`) and nothing else. "A signal
replaced on its way" is still covered, by the Joint's script (`cancelled`
with 18.0 admitted). Before regenerating, the corpus replay failed there
alone: `AssertionError: 1 != 2 : Counter step 13 {'run': 0.0}`.

The simulation suite, by the command at the head of `tasks.md`: **995
passed, 1133 subtests** (991 / 1133 at the start: +4 tests of
`StormTest`). `tests/test_machine_cost.py`: 6 passed, 26 subtests, every
counter as recorded.

The whole framework suite, once, in the background (14 min 22 s,
`.../scratchpad/p316/whole.txt`): **4 failed, 5024 passed, 71 skipped,
14097 subtests passed**, the four the expected ones:
`test_model_app.py::ExportTest::test_e2_a_missing_app_fails_the_export_naming_the_class_and_file`,
`test_snapshot.py::SnapshotIntegrationTest::test_load_and_prepare_for_the_web_viewer_writes_no_root_scad`
and the tutorial's two (`test_every_chapter_builds`,
`test_every_companion_test_passes`). 5024 = 5020 + the four of
`StormTest`.

For the viewer's runtime (phase 4): it keeps, per input, the signal on its
way and at most one replaced signal, the one a run listed; a signal sent
and replaced (or ended by a restore or reset) with no run between is
answered `cancelled` at once and never listed, and a run of zero seconds
counts as a run that lists.

## Review of task 3.16 (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched). Run again: the simulation suite, **995 passed, 1133
subtests**. The whole suite is the builder's run of the final tree, read
from its output: 4 failed, 5024 passed, 71 skipped, the four the expected
ones. Accepted as built. The corpus's one change is the Counter's last
step, which no longer lists a signal no run saw on its way. A listing that
changes inside a run, named by the builder and accepted as the rule's
consequence: of two signals scheduled at one instant on one input, the
first is listed by no run. With this the corrections after phase 3's end
are done; phase 4 is next.

## 4.1 The one document

Bench at `3a1d54ad` plus the ordering session's edits to two `tasks.md`;
the simulation suite at **995 passed, 1133 subtests** as the assignment
states (not run again before the first edit).

**Red**, new `OneFormTest` in `tests/test_machine_document.py` (14 tests,
written before the serializer or the engine was touched):

    env -C .../packages/machinome bash -c ".venv/bin/python -m pytest tests/test_machine_document.py -q -k OneFormTest"
    18 failed, 4 passed (subtests counted)

- `test_the_serializer_has_one_version`: `AssertionError: 2 != 17`;
- `test_every_machine_publishes_the_one_form` (the Counter, the
  Stateless twin, a bare `Dial`, `SwitchMotor`, `BoundedTrain`):
  `AssertionError: 8 != 17` and `2 != 17`;
- every test reading the block: `KeyError: 'machine'`;
- `test_every_relative_instruction_is_published_on_every_machine`: a
  stateless root's `by=` instruction left out (`{} != {'Advance': ...}`);
- `test_a_control_publishes_its_coordinates_unit_and_domain`:
  `['coordinate', 'axis'] != ['unit', 'domain']`.

Passing red, as guards: a machine with no motor names no clock, and the
three whose subtest passed before the block existed.

**Red**, `tests/test_machine_names.py` with the two exemptions of the
published document removed (the quoted block name and
`CLOCKED_DOCUMENT_VERSION`) and the serializer's `PINNED` entry (the
forward `compiled_clocked` and `clocked=`): **61 found** in 19 files
(the serializer 10, `test_machine_document.py` 11, the generator 5, the
fixtures' export scripts and the tests that compare their documents,
...).

### What the document says, decided in task 4.1

Asked of every key: what does a second runtime need in order to do
exactly what `machinome/simulation/executor.py` does, reading nothing but
the document? Each key below is that, and nothing a runtime does not
need. None is a word a developer writes.

**The document.** `format`, `version` (17, `DOCUMENT_VERSION`, the one
constant left in `core/serializer.py`), `drivers`, `states` (on every
machine, `{}` where none is declared), `instructions` (every declared
instruction, `targets` or `by`, on every machine: nothing is left out for
an older consumer), `controls`, `layers`, `bindings` (where present),
`machine`, `app`, then the producer's `root` and `pieces`. No
`animation`, no `program`, no `clocked`. A producer that assembles a body
without its compiled machine is refused naming the root class, a root
with no `State` included (`MachineDocumentError`); `compiled_machine`
compiles every root (`machine_of`), and importing the serializer still
imports no engine.

**`machine`**: `identity`, `clock` (always `"time"`), `own`, `commits`,
`bounds`, `limits` (unchanged), `rates`, `plays`, in that order.

**The tree.** A part a `rate=` relation moves is placed at its position
(where the relation states one) plus its rate's `travel`; a play's
follower at `max(source - high, min(held, source - low))`, its source
composed down the chain to the input. `symbolic_document(node, machine)`
poses both before the walk and puts back what each held after it (the
motor law's carried travel, each follower's value, binder and mark).
Every free name a pose expression reads is a key of `drivers` or
`states`, a memory id of a `rates` or `plays` entry, or `time`; `time`
only where a motor moves a part (`OneFormTest`).

**A `rates` entry**, one per `rate=` relation in the tree's order:

| key | what | why a runtime needs it |
| --- | --- | --- |
| `sources` | the relation's sources in written order, qualified ids, the part itself among them where the rate switches on it | the inputs whose signals capture the motor (`_capture`: `motor.reads`) |
| `coordinate` | the part's qualified id (task 3.14: a part on a repeated child stays refused) | a commit's `sources` name it; no expression reads it |
| `position` | the position law over the sources, or `null` | the inputs a part's position reads (zero duration) |
| `rate` | the rate law, each switch standing as its branch's memory id (the engine's skeleton) | the rate captured into `memory.rate`, and the rate now inside `travel` |
| `memory` | `{carried, since, rate, branches: [...]}`, ids minted as `own` is, in neither table | what to write at a capture: carried from the bank before, `since` the instant, branches then rate from the bank after (`_captured`) |
| `travel` | `carried + (time - since) * (rate + <rate>) / 2`, an expression | what the rate has carried by now; the placement reads it, and it is always a binding of the document, since the placement and the entry both carry it |
| `switches` | per switch of the rate law, `{primitive, level, branch, shapes}`; `level` with the part read through where the motor stands; `shapes` per input that can move the level (`affine`/`kinked`, as a commit's), `{}` for a switch only an event's write moves | to locate a switch as the engine does (`_Capture`), fire it either way, count it toward a row with no time between, and capture the motor where it fires |
| `shapes` | the rate's shape in each declared input it reads (`affine`, `kinked`, or `curved`) | a signal that makes a rate glide other than straight is refused (`_refuse_gliding_rates`); `curved` is published because such a rate is admitted while nothing reads its part and no input of it glides |

**A `plays` entry**, one per `Play` in the order of its chain: `source`,
`follower` (qualified ids), `low`, `high` (floats) and `held`, the
memory id. A runtime captures `held` at the follower's value whenever a
signal on the chain's input starts, arrives or is halted
(`_capture`: `play.origin`), the origin found by following `source`
through the other entries' `follower`s.

**A commit** names a part a motor moves among its `sources` by its
qualified id, the rate entry's `coordinate`, and every expression it
publishes reads the part through where the motor stands: its event level
(already so) and now its laws too (`_through_parts`), so no published
expression names a part.

**A control** publishes its coordinate's declared `unit` (text or null)
and `domain` (`rotational` or `translational`) after `coordinate`: the
`program` block that held them is gone, and the viewer's control check
reads the domain (`partControls.ts`).

**Which inputs a part's position reads** (zero duration, design
section 13): the free names of every part's placement and flexible
`params`, the bindings resolved, not descending into a binding that a
`rates` entry names as its `travel`. The engine derives the same set from
the same tree posed with `travel=False` (`_position_reads`); a play's
follower now counts, its placement reading the chain's input.

**Built.** `core/serializer.py`: one constant, `DOCUMENT_VERSION = 17`
(the ladder 2 to 16, `document_version` and its content readers, and
`animation_block` deleted); `document_body` writes the one form, the
block `machine`, takes no `fps`, `frames` or `clocked=`, and refuses a
body without a machine for every root; `compiled_machine` compiles every
root and the forward `compiled_clocked` is gone; `instructions_table`
publishes every instruction (`version_five_or_above` gone);
`symbolic_document(node, machine=None, travel=True)` poses motors and
plays; `_collect_machine_slots` takes the rates' expressions into the
one binding pass; the refusal of a control on a tree with no `State` is
gone (controls are published on every machine). `simulation/executor.py`:
`Machine.published` writes `clock: "time"`, `rates` and `plays`
(`_published_rate`, `_published_play`), commit laws read a motor's part
where the motor stands (`_through_parts`), `published_names` includes the
memory and the clock, `published_controls` writes `unit` and `domain`,
`carried_by_rates` and `held_by_plays` give the symbolic walk what to
pose, `_position_reads` reads the tree posed with `travel=False`. The
producers (`core/export.py`, `core/builder.py`, `tests/base.py`, the
corpus generator) pass the machine to the walk. Exception 1: the
viewer's `stage.py` imports `compiled_machine` and passes `machine=`
(three lines).

**Green.** `OneFormTest` 12 passed, 10 subtests; `tests/test_machine_names.py`
5 passed. Remaining exemptions (`PINNED`): the manual's pages
(`tests/test_docs_structure.py`: `09-clock…` and the examples' and the
viewer section's page names, task 6.1), `tests/test_model_app.py`'s panel
class `clock…-controls` (the viewer's panel), `tests/test_viewer_report.py`
(reads the viewer's seam for the old block's name), and
`tests/materials_project/export_fixtures.py` (the folder and receipt
field of the viewer's `materials` fixtures, which no framework test reads
and which were not regenerated). The colour fixtures' exemptions are gone
with their renaming (task 4.5 below).

Tests rewritten to the one form, each named in the report:
`test_machine_document` (`VersionLadderTest` deleted, its rule replaced by
`OneFormTest`; `PublishedObjectTest.KEYS`; the clock now `"time"`; the
stateless compile; the re-aimed gate naming the root class; no
`animation`; every instruction published; the deferred import now on any
model; the document helper is `tests/base.published_document`),
`test_machine_publication` (the stateless tree publishes through its
machine; `test_a_stateless_tree_costs_one_structural_walk` and
`test_a_stateless_document_is_byte_identical` deleted, their subject, a
document without a machine, being removed; the browser refusal and the
gate at 17 and the root class), `test_machine_time` (the identity and
the document name the clock), `test_web_viewer_capture` (versions to 17;
`test_a_posed_model_is_unaffected` becomes
`test_a_model_with_no_state_stages_the_one_form`), `test_flexible_document`
and `test_expression_bindings` (version rules: one version; the
no-bindings export on `Stateless`, `Nested` now sharing its motor's
travel), `test_material_document` (`_tree_expressions` gone with the
version readers; that half of the look-slot test removed), and the
version numbers and the block's name in `test_build_publication`,
`test_export*`, `test_when*`, `test_state_color`, `test_unit_labels`,
`test_layers`, `test_document_drivers`, `test_machine_corpus`,
`test_machine_identity`.

The simulation suite after 4.1 and 4.2: 969 passed, 1097 subtests, 132
failed: every failure the corpus (not yet regenerated, 4.3) and the five
golden documents (4.5); `test_machine_cost.py` green.

## 4.2 The identity lists the clock, the rates and the plays

**Red**, new `DescribedTest` in `tests/test_machine_identity.py` (7
tests), run with `described()` as it stood (the listing drivers, states,
commits and bounds):

    pytest tests/test_machine_identity.py -q -k DescribedTest     7 failed
    E   Lists differ: [] != ['clock time']
    E   Lists differ: [] != ["rate ['current'] -> shaft.turn position None | rate (6 * current)"]
    E   Lists differ: [] != ['play x -> y.turn low -10.0 high 10.0', ...]
    E   AssertionError: 'e757…' == 'e757…'   (two rates, one identity)
    E   AssertionError: '9ef4…' == '9ef4…'   (two plays, one identity)
    E   AssertionError: ValueError not raised (a snapshot of rate 6 restored into rate 7; of a play into another)

**Built**: `described()` lists `clock time` after the states, a line per
motor (`rate [sources] -> part position <law or None> | rate <rate law,
switches as branches> | switch <each switch as written>`) and a line per
play (`play source -> follower low <low> high <high>`). **Green**:
`tests/test_machine_identity.py` and `tests/test_machine_time.py` 21
passed. Rewritten: `test_machine_time...test_the_identity_does_not_change`
(it pinned "no clock line until the document says otherwise"; the
document says so now).

## 4.3 The corpus in the one form

**Red**, `tests/test_machine_corpus.py` before regenerating (new:
`test_every_machine_publishes_the_one_form`,
`test_a_runtime_finds_the_input_a_part_is_placed_from`,
`test_the_soroban_names_its_stop_by_the_parts_path`,
`test_the_corpus_holds_no_run_refused_at_a_judged_range`,
`MemoryInventoryTest.test_a_stop_on_a_repeated_part`):

    pytest tests/test_machine_corpus.py -q -k 'one_form or the_input_a_part or judged_range or soroban or repeated_part'
    46 failed, 2 passed (subtests counted)
    E   AssertionError: 8 != 17          (every machine)
    E   KeyError: 'root'                 (Teeth: the documents carry no tree)
    E   ValueError: not enough values to unpack (expected 1, got 0)   (no Soroban)

The judged-range guard passed red and after: the corpus's one refused
end-of-run judgement is `Shut`'s, a commit carrying `shutter.travel` out
of its range (`JointRangeError`), a range the engine follows and not a
judged one (`Sim(Shut())._machine.judged` is empty).

**Generator** (`tools/generate_machine_corpus.py`): `DOCUMENT_KEYS`
names `machine`; each document also carries `root`, the published tree
without each node's `model` and `mtime` (`TREE_OMITTED`: what the
producer and the checkout decide), so a runtime reads which inputs a
part's position reads; `_memory_of` reads the motors and plays off the
document's `rates` and `plays` (it read the fixture's class, the
document publishing neither); the module `repeated` and the scenario
`Soroban` (`earth_2` to 2.5 and `earth_9` to 4 together, one run of a
second: `earth_9` halted at `Column 9.earth_beads-3.travel` high,
`blocked`, `earth_2` `completed`); a census feature of its own, 'a
signal halted at a stop on a repeated part' (a stop whose coordinate has
a segment that is not an identifier), and its guard test.

**Whether the corpus has a step that takes a snapshot**: it has, and
had: `{"snapshot": "<name>"}` saves the bank under a name, `{"restore":
"<name>"}` restores it (Counter, the bounds' scripts, SwitchMotor across
a motor's memory, BoundedTrain across a play's); a snapshot step is
recorded as the bank after it.

**Regenerated** (`PYTHONPATH=$PWD python tools/generate_machine_corpus.py`):
44 scenarios over 44 machines, 236 steps, 337765 bytes. Against the
corpus before (`.../scratchpad/p4/corpus_before.json`): every machine's
`script` and `requests` (every bank, run, commit, stop, signal and
refusal) identical, byte for byte as JSON; Soroban added; every identity
changed (the `clock time` line, and the rate and play lines); the
`bindings` and `commits` of the ten motor machines changed only by the
travel, now a shared binding the commits' levels and the part's
placement both read; `rates` published on those ten, `plays` on
BoundedTrain. No refused run at a judged range.

**Green**: `tests/test_machine_corpus.py` 59 passed, 436 subtests, one
failed: `CorpusDocumentAgreesWithTheGoldenTest` (the Calculator's golden
document, regenerated in 4.5). New, passing:
`test_a_runtime_reads_off_the_tree_what_the_engine_does` -- for each of
the 44 machines, the inputs read off the corpus's own tree by the rule
of "What the document says" equal the engine's `_position_reads`.
Rewritten: `SignalInventoryTest.test_two_signals_moving_together` and
`test_a_halt_of_one_of_two_signals` also leave out Soroban, which covers
both now.

Not copied into the viewer (its builder's work).

## 4.4 The commands' instants, the framework's side

What was left of ruling 10 after task 3.8 (which made `set_keyframe`,
and so `snapshot --time`, run the machine from rest): the command's own
check of `--time` (it refused anything outside 0..1), the directive's
`:t:` (the same check) and `:autoplay:`, and `export --fps`/`--frames`.

**Red** (written before the code was touched):

    pytest tests/test_snapshot.py tests/test_sphinx_ext.py tests/test_export.py -q -k '...'
    9 failed, 4 passed
    E   SystemExit: 1                                  (snapshot --time 1.5 and 3600)
    E   invalid option value: (option: "t"; value: '2.5') expected a value between 0 and 1.
    E   AssertionError: ':autoplay:' not found in ''   (:autoplay: no accepted silently)
    E   AssertionError: TypeError not raised           (export_node(..., fps=12, frames=60))
    E   AssertionError: 30 is not None                 (the command's --fps default)
    E   AssertionError: '--fps' not found in 'Error: Viewer bundle not found ...'

**The OpenSCAD text is static** (design "Open Questions", item 4):
`SnapshotIntegrationTest.test_the_openscad_text_is_the_machine_at_its_instant`
on a new fixture `tests/flat_project/turning.py` (`on = Driver(default=1)`,
`on.drives(arm.turn, rate=6)`), through `Snapshot._load_and_prepare_node`
with the OpenSCAD viewer: at `--time 0` the arm stands at 0 and at
`--time 2.0` at 12 degrees, the text written being

    rotate(a = 12.0, v = [0, 0, 1]) {
    	cube(size = [20, 2, 2]);
    }

with no `$t` anywhere. It passed on first run: task 3.8's `set_keyframe`
already runs the machine before the viewer presents it, so this test
shows and pins it (it was not red).

**Built.** `machinome snapshot --time`: elapsed seconds, any finite
number not below 0 (help text says so); `machinome/sphinx.py`: `:t:` the
same, verbatim into `?t=`; `:autoplay:` refused naming `:t:` (Sphinx's
"invalid option value" warning carries the message); `machinome export
--fps`/`--frames`: hidden options kept only to be refused before
anything is loaded or the viewer is asked, naming `snapshot --time`,
`?t=` and `:t:`; `export_node` takes no `fps` or `frames`. The two
messages live in the table of refusals (`refusals.export_pacing`,
`refusals.directive_autoplay`). `machinome viewer capture --time` and the
page's `?t=` and `?autoplay=` are the viewer's (its tasks 4.12, 4.13).

**Green**: `tests/test_snapshot.py`, `tests/test_sphinx_ext.py`,
`tests/test_export.py`, `tests/test_machine_refusals.py`: 182 passed, 60
subtests, 1 failed, the expected
`test_load_and_prepare_for_the_web_viewer_writes_no_root_scad` (no viewer
bundle on the bench). Rewritten: `test_time_invalid_above_one` and
`test_time_invalid_two` (0..1 refused) become
`test_time_is_elapsed_seconds_beyond_one` and
`test_a_time_that_is_not_finite_is_refused`;
`test_time_and_autoplay_options` becomes `test_time_is_elapsed_seconds`
and `test_autoplay_is_refused_naming_what_to_write`;
`test_invalid_time_option_warns` uses `:t: -1`;
`test_manifest_has_format_and_animation_defaults` and
`test_animation_parameters_are_configurable` become
`test_manifest_is_the_one_form_with_no_animation` and
`test_the_export_takes_no_animation_parameters`; the CLI defaults test
reads `None` for the two refused options.

## 4.5 The framework's committed exports regenerated

`docs/_exports`: seven directories (28 files). Before starting: six are
regenerated with `machinome export <model> --no-widget` (the tutorial's
`c01`, `c02`, `c04`, `c05`, `c09` from `docs/tutorial/`, the spinner from
`tests/spinner_project/spinner.py`), CadQuery and SolidPython builds of a
handful of parts, mostly cached under `docs/tutorial/_build`: expected a
few minutes, run as the one heavy process. `counter-08` cannot be: its
model, `docs/tutorial/counter/c08_running.py`, declares
`time = Time.running()`, which is refused (task 3.7); the chapter is
rewritten with the manual (task 6.1), and its export with it.

Ran in 20 s. The first pass wrote a `source` record (the bench is a Git
work tree) and refused `c09`: `docs/tutorial/counter/c09_clocked.py`
imports its `Crank` from `c08_running.py`, whose `Time.running()` is
refused on import. `counter-09` was put back as committed (from the copy
taken first, `.../scratchpad/p4/exports_before/`), and the five others
exported again with `GIT_CEILING_DIRECTORIES` above the package, so no
`source` record is written, as before. Against the copies taken first:
each manifest loses `animation`, gains `states` and `machine`, declares
17; every tree node's operations, model and colour unchanged in the four
counters; the piece ids of `pieces` changed and nothing else in them
(sizes, volumes, model paths equal); no counter STL changed. The spinner
export is of `tests/spinner_project/spinner.py` as it stands since task
3.7 (blades turned by motors, `SpinningBlade`), so its tree, drivers,
bindings and its blade's STL (`blade-SpinningBlade-12706701e906.stl` in
place of `blade-Blade-b300137c3d8c.stl`) are new. **Left as committed,
for task 6.1**: `counter-08` and `counter-09`, whose models the manual's
rewrite of chapters 8 and 9 changes; they are version 5 and 8 documents
the new viewer refuses.

The other committed documents, each compared with what it held:

- `tests/machine_documents/*.json` (the five golden documents,
  regenerated through the test's own `published` and `normalized`): each
  loses `animation` and `clocked` and gains `machine`; `version` 17; the
  block's `clock` (`"time"`) and `identity` changed, `rates` and `plays`
  added; the pendulum (`Regulator`, whose clock is a motor) also gains
  `bindings` and its tree reads the motor's travel and commits read it
  through a binding.
- `tests/fixtures/export_outside_a_repository.json`
  (`test_export_source`, written by the test's own `export`): loses
  `animation`, gains `states` and `machine`, `version` 17.
- The digests: `test_model_app.P4_SHA256` (`20ab7123…`),
  `test_export_one_layer.WHOLE_SHA256` (`cdea27d1…`),
  `test_layers.UNTAGGED_SHA256` (`dd4e5fca…`), each the value its test
  computes now, the documents being the one form.
- The expression parity fixture: `tests/expression_type_golden.py
  --check` raised inside the symbolic walk (`TypeError: coil cannot be
  evaluated: its port 'height' is bound to the expression ...`, the SCAD
  text of a flexible part asked for in symbolic mode). It now reads the
  operations' texts in symbolic mode and the SCAD text at rest, the
  OpenSCAD text being static. Its check before regenerating, 13 of 17
  values different: each operation text 3 characters longer per read of
  the fixture's driver `cycle` where it read `$t` (task 3.7's fixture),
  the bindings likewise, the document (version 4 to 17, with its
  machine), and the SCAD texts (now the rest pose). Regenerated
  `tests/data/expression_type_golden.json`; `--check`: 17 values, 0
  differences.
- Exception 2, the viewer's fixtures the framework's tests read:
  `state-color` (`python -m tests.color_project.export_fixtures`) and
  `conditional` (`python -m tests.when_project.export_fixtures`), every
  document version 17 with its `machine`; renamed with it: the classes
  `Stated`, `InvalidStated`, `StatedColor` of `tests/color_project/model.py`,
  the folders `stated`, `invalid-stated`, `stated-color` (the old three
  removed), the receipts' `machine_identity`. The colour script imported
  `Running`, which task 3.7 removed from the model, so it no longer ran:
  the `running` entry is dropped from the script (the viewer's committed
  `state-color/running` folder is left, its receipt entry gone). Their
  exemptions in `tests/test_machine_names.py` are removed.

"The manual's embedded models open in the new viewer" is not checked:
the viewer cannot open version 17 yet (its task 4.1). Left so.

Fixed after the first whole-suite run (27 failed, 5037 passed, 56
skipped, 14208 subtests, `.../scratchpad/p4/whole.txt`), each a test
reading the old form, a fixture of it, or a change of this task:

- `tests/base_documents/mate_free_arm.json`, `mated_elbow_machine.json`,
  `mated_shoulder_machine.json` (`test_mates`): regenerated through the
  test's `published`; each loses `animation`, gains `states` and
  `machine`, version 17; trees unchanged.
- `test_markings.ByteIdentityTest.published` compiles the machine and
  passes it (the body refuses one without); `marked['animation']`
  compared becomes the two documents' keys compared.
- `test_build_lock...test_export_releases_the_lock_after_building` and
  `test_builder_lifecycle...test_document_construction_failure_preserves_previous_error`
  publish a `Mock` node and stop at `serialize_node`; `compiled_machine`
  now runs before it on every node, so they patch it to `(None, None)`.
- Version numbers: `test_builder_lifecycle` (2, and `animation`),
  `test_expression_graphs` (4), `test_model_app` (8), `test_markings` (2).
- `test_export_source`: the export now warns that the installed viewer
  cannot read version 17; the two byte tests ignore that one warning
  (`unrelated_warnings`) and still refuse any other.
- `test_core_names_no_scad`: a comment of `manager/snapshot.py` reworded.
- `test_docs_exports...test_the_extension_loads_no_cad_runtime`: the
  extension may import nothing of the framework but its seam, so the
  `:autoplay:` message is spelled in `machinome/sphinx.py` itself and
  not in the table of refusals (a difference from design section 22's
  "the table lives in one module": a directive's word, refused where the
  directive reads it).

Not fixed, and not this task's: `test_release_records...test_the_sdist_carries_what_the_manual_s_build_reads`
lists `docs/_exports/spinner/models/spinner_project/blade-Blade-b300137c3d8c.stl`,
which git still tracks and the regeneration deleted: it goes green when
the deletion and the new STL are committed. The bench has no viewer
bundle (`widget/dist` absent since 13:55 today, before this work began):
`test_model_app` `e1`, both `e2`, `x1`, both `x2`, `test_layers...x1` and
`test_snapshot...writes_no_root_scad` fail on `WidgetBundleMissing`.

**Exception 3, the widget's suite** (`npx --no-install vitest run`, once):
**3 files failed, 86 passed, 1 skipped; 3 tests failed, 2445 passed, 2
skipped**, one unhandled error (it gave 89 files and 2491 tests passed
before): `src/color.test.ts` and `src/conditional.test.ts` fail to load
(`state-color/clocked/manifest.json` renamed to `stated/`); in
`src/draw-on-change.test.ts` three tests (I1, O1, S0 on
`state-color/posed`) and the unhandled error refuse "document version 17,
which this viewer does not render". The vitest worker's `Timeout calling
"onTaskUpdate"` was printed as before.

**The whole framework suite, at the end** (once more after the fixes,
20 min, `.../scratchpad/p4/whole2.txt`): **11 failed, 5051 passed, 56
skipped, 14219 subtests passed**. The eleven: the tutorial's two
(`test_every_chapter_builds`, `test_every_companion_test_passes`:
chapters 8 and 9 still declare `Time.running()`, task 6.1); the seven of
the missing viewer bundle (`test_model_app` `e1`, both `e2`, `x1`, both
`x2`; `test_layers...x1`) and `test_snapshot...writes_no_root_scad`
(the same bundle); `test_release_records...sdist` (the deleted spinner
STL git still tracks, until committed). The simulation suite: **1011
passed, 1238 subtests**; `tests/test_machine_cost.py` 6 passed, 26
subtests, every counter as recorded.

4.5 is left unticked: `counter-08` and `counter-09` wait for the
manual's chapters (6.1), and "the manual's embedded models open in the
new viewer" for the viewer's loader of version 17.

## Review of tasks 4.1 to 4.5 (21 December 2026)

By the session that ordered the work, on the builder's uncommitted tree
(the index untouched). Outside `packages/machinome/` it changed what its
assignment allowed and nothing else: three lines of the viewer's
`stage.py`, and the viewer's `state-color` and `conditional` fixtures.

Run again: the simulation suite, **1011 passed, 1238 subtests**. The whole
suite is the builder's run of its final tree, read from its output: 11
failed, 5051 passed, 56 skipped. The eleven, and why each is expected:

- the tutorial's two (chapters 8 and 9, task 6.1);
- eight that export or open a page and find no viewer bundle
  (`WidgetBundleMissing`): the two of every earlier run and six more that
  were SKIPPED until this review's session copied the JavaScript
  dependencies onto the bench at 13:55 (71 skipped then, 56 now). The
  bundle is not built on the bench, and one built today would refuse
  version 17: they go green with the viewer's loader (its group 4);
- `test_release_records`' source archive test, which reads git's list of
  files: green once this tree is committed (checked after the commit).

Accepted as built. Written from "What the document says, decided in task
4.1" into the `export` delta, which the builder rightly left alone: the
keys of a `rates` entry and of a `plays` entry, a control's `unit` and
`domain`, a commit's sources naming a motor's part, the tree in the
corpus's documents; and the plays requirement's placement, which still
carried the formula found wrong in task 2.7. Design "Open Questions" item
6 is marked settled, and section 22 says where the one refusal outside
the table is worded.

Task 4.5 stays unticked for what it cannot do yet: the exports of the
tutorial's chapters 8 and 9 (task 6.1) and opening the manual's models in
a viewer that reads version 17.

For the viewer's next builder: the builder's list "What the viewer must
regenerate or change", and the three widget test files that fail on the
regenerated fixtures (`src/color.test.ts`, `src/conditional.test.ts`,
`src/draw-on-change.test.ts`).

## What the document says, added for plays and for refusals

Found by the viewer's builder (its evidence, "Found: the document does not
publish where a play holds its follower at rest", and the review after
its groups 2 and 3): a second runtime reads nothing but the document, and
the document lacked where a play holds its follower at rest, and what a
refusal names a rate relation, its switches and a play by. Bench at
`abbbf048`, the tree clean; the simulation suite at 1011 passed, 1238
subtests as the assignment states (not run again before the first edit).

**Red**, in `tests/test_machine_document.py` `OneFormTest`, written before
the engine was touched: two new tests,
`test_a_play_publishes_where_its_follower_rests` (the vault's wheel pack
built with `wheel_pack(initial=5.0)`, an existing fixture whose three
followers rest at 5 degrees, so the test cannot pass on a default; and
`BoundedTrain` at 0) and
`test_a_rate_and_a_play_are_named_as_the_engine_refuses_them` (the
`Astrarium`'s rate and its two switches against the engine's own
`TooManyEvents` refusal, "the rate of ... would switch at ...";
`ProductRate`'s against its refusal of two gliding sources; `PlayTrain`'s
two plays against the refusal of a follower outside its interval), and
the key lists of three tests stated as the new form
(`test_a_switched_motor_publishes_its_rate`,
`test_a_rate_switching_on_its_own_part_publishes_its_switch`,
`test_a_chain_of_plays_publishes_each_link`):

    pytest tests/test_machine_document.py -q -k OneFormTest
    6 failed, 10 passed, 10 subtests passed
    E   KeyError: 'rest'                       (WheelPack, BoundedTrain)
    E   KeyError: 'description'
    E   AssertionError: Lists differ: ['primitive', 'level', 'branch', 'shapes'] != ['primitive', 'level', 'branch', 'shapes', 'written']
    E   AssertionError: Lists differ: ['sou[47 chars]y', 'travel', 'switches', 'shapes'] != [... 'shapes', 'description', 'stated_by']
    E   AssertionError: Lists differ: [... 'held'] != [... 'held', 'rest', 'description', 'stated_by']

**The keys**, each what a refusal or a start of the engine reads, none a
word a developer writes:

| entry | key | what | why a runtime needs it |
| --- | --- | --- | --- |
| `plays[]` | `rest` | a finite number: where the follower stands where the machine is built, where `held` starts (`_rest_held`: the follower's value as the model's rest render left it) | the engine's first bank holds `held` at that value; a runtime starting it anywhere else poses the follower where the machine never stood, and nothing else in the document carries it (`BoundedTrain`'s `_play0_held: 0.0` at step 0) |
| `rates[]` | `description` | the relation as written (`motor.described`, the record's `described()`: `(key, throttle) drives crankshaft.turn`) | every refusal the engine makes of a motor begins with it (`_refuse_gliding_rates`, `_chattering`'s "the rate of ... would switch at ...", `readable`) |
| `rates[]` | `stated_by` | the class whose body states the relation (`type(node).__name__`, as a commit's is taken) | the commit's pair, so a consumer's refusal can name the class a reader opens; the engine's own message that gives the stating class of a motor (`_Chain._law`, "..., stated by <class>") is a construction refusal, and so is the commit's |
| `rates[].switches[]` | `written` | the switch as written, `_text(jump)` (`(running > 0.5)`, `((shaft.turn - wind) < 10)`), the part read as written and not through where the motor stands | the engine names a switch by it (`_Capture.written`; "its rate switching at ...", "would switch at ... more than ... times"); the key is the engine's own attribute name, a word like its neighbours `primitive`, `level`, `branch` saying what the value is |
| `plays[]` | `description` | the relation as written (`play.described`: `(x, y.turn) drives y.turn`) | every refusal the engine makes of a play begins with it (`_admitted`, the chain refusals) |
| `plays[]` | `stated_by` | the class whose body states it | as a rate's |

Order: a `rates` entry `sources, coordinate, position, rate, memory,
travel, switches, shapes, description, stated_by` (a commit's two last, as
a commit's are); a switch `primitive, level, branch, shapes, written`; a
`plays` entry `source, follower, low, high, held, rest, description,
stated_by`.

**The identity does not change.** `described()` is untouched. `rest` is
a value of the first bank, not of what a bank means: a snapshot carries
`held` and restores it whole, so two machines that differ only in where a
follower rests run every restored bank alike, exactly as two that differ
only in a driver's `default` do (the identity lists no default). The
description and the class are names, not behaviour, and a commit's are
not in the identity either. Every identity in the corpus is the one it
had.

**Built** (`simulation/executor.py`): `Machine._rest` holds `_rest_held`'s
values, which the bank starts from as before; `_published_play` writes
`rest`, `description`, `stated_by`; `_published_rate` writes `description`
and `stated_by`, and each switch its `written`; `_Motor` and `_Play` carry
`stated_by`, set where `_compiled_motors` and `_compiled_plays` find the
record on its node.

**Green**: `OneFormTest` 14 passed, 12 subtests.

**Regenerated.**

- The corpus (`PYTHONPATH=$PWD python tools/generate_machine_corpus.py`):
  44 scenarios over 44 machines, 236 steps, 339,059 bytes (337,765
  before), md5 `63228848bff20b067a7e27706b7159e5`. Against the copy taken
  first (`.../scratchpad/play/corpus_before.json`): `generated_by`,
  `corpus`, `tolerance` equal; every machine's `script` and `requests`
  (every bank, run, commit, stop, signal and refusal) equal byte for byte
  as JSON; the documents of the 33 machines with no motor and no play
  equal; in the eleven with one (Regulator, Lift, ClockAlone, Joint,
  Bilinear, Cubic, SwitchMotor, FastMotor, ReversibleEngine, MarbleCrank,
  BoundedTrain) only `machine.rates` or `machine.plays` changed, every
  identity equal; with the added keys removed, the new corpus equals the
  old one (`==` on the parsed files, and on `json.dumps(sort_keys=True)`).
  The values added: ten `description`s (`gravity drives wheel.turn`,
  `on drives timer.turn`, `current drives shaft.turn`, `enabled drives
  shaft.turn`, `(key, throttle) drives crankshaft.turn`, `(angle,
  running) drives crank.turn`), their `stated_by` the machine's class,
  MarbleCrank's one switch `written` `(running > 0.5)`; BoundedTrain's two
  plays `rest` 0.0, `(x, y.turn) drives y.turn` and `(y.turn, z.turn)
  drives z.turn`, `stated_by` `BoundedTrain`.
- `tests/machine_documents/pendulum.json` (the one golden document with a
  motor), through the test's own `published` and `normalized`: two lines
  added, `"description": "gravity drives wheel.turn"` and
  `"stated_by": "Regulator"`; the other four goldens have no motor and
  no play and are unchanged.
- `docs/_exports/spinner/manifest.json` (the one committed export with a
  motor; no test reads its content, the manual's page and the viewer
  do): exported again to the scratchpad with `machinome export
  tests/spinner_project/spinner.py --no-widget` under
  `GIT_CEILING_DIRECTORIES` (no `source` record, as in 4.5); both STLs
  equal (`cmp`); the manifest differs only by each blade motor's
  `description` (`on drives b0.turn` ...) and `stated_by` (`Spinner`);
  copied over the committed one.
- No other committed document carries a motor or a play (searched: every
  JSON file under `packages/`, outside `node_modules` and `dist`, whose
  `machine` holds a non-empty `rates` or `plays`: the corpus, its viewer
  copy, the viewer's `rate-fixtures.json`, the pendulum golden and the
  spinner manifest). The digests (`P4_SHA256`, `WHOLE_SHA256`,
  `UNTAGGED_SHA256`) are of documents with neither. The viewer's
  `rate-fixtures.json`, which no framework test reads, is regenerated in
  part 2 with the viewer.

**The suites, part 1.** The simulation suite: **1013 passed, 1240
subtests** (1011 and 1238 at the start: the two new tests and their
subtests), `tests/test_machine_cost.py` 6 passed, 26 subtests, every
counter as recorded. The files that pin documents and digests
(`test_model_app`, `test_export_one_layer`, `test_layers`, `test_mates`,
`test_markings`, `test_export`, `test_export_source`, `test_docs_exports`,
`test_expression_bindings`, `test_when*`, `test_flexible_document`,
`test_material_document`): 545 passed, 3 skipped, 737 subtests, 7 failed,
each `WidgetBundleMissing` (`test_model_app` `e1`, both `e2`, `x1`, both
`x2`; `test_layers...x1`), as before this change.

**The whole framework suite, once, at the end of part 2** (`pytest tests
-q`, 20 min, `.../scratchpad/play/whole.txt`): **11 failed, 5053 passed, 56
skipped, 14221 subtests passed**. Ten are the expected: the tutorial's two
(`test_every_chapter_builds`, `test_every_companion_test_passes`, chapters
8 and 9, task 6.1) and eight on `WidgetBundleMissing` (`test_model_app`
`e1`, both `e2`, `x1`, both `x2`; `test_layers...x1`;
`test_snapshot...writes_no_root_scad`). The eleventh is not of this change
and not on the assignment's list:
`test_docs_structure.py::ReleaseFactsTest::test_the_viewer_facts_are_the_widget_s`,
`'1 to 16' != '1 to 17'`: the manual's `conf.py` states the document
versions 1 to 16, and the widget's `package.json` declares 1 to 17 since
the viewer's loader of the one form (commit `abbbf048`, which neither file
of this assignment touches). Left for the ordering session (the manual's
release facts, with the viewer's API version, task 4.17 / 6.1).

## 3.17 A landing one unit short of the target is a stop

On the bench at `7f8a41df`. `tests/test_machine_bounds.py`,
`ShortOfTheTargetTest`, on small machines in the test file (`lever`,
`paired`, `LiftedLever`): a lever resting at -4.9425 sent to 3.9075, its
bound `math.nextafter(3.9075, 0.0)`. The first test asserts that the
rounded fraction of the travel is 1.0 before it sends the signal.

**Red** (`pytest tests/test_machine_bounds.py -q -k ShortOfTheTarget`):
6 failed, 1 passed (the test of the pair counts its two subtests), each
for the reason the task states:

    JointRangeError: slide: joint 'travel' -- the coordinate 'slide.travel'
    -- declares a high bound of 3.9074999999999998 mm, and the run
    sim.run(1) ends with it at 3.9075, which is outside it.

and the same from above for a low bound of -3.9074999999999998.

| test | what it holds |
| --- | --- |
| `test_a_high_bound_just_below_the_target_blocks_the_signal` | `blocked`, `SHORT - rest` admitted, one stop, nothing raised |
| `test_a_low_bound_just_above_the_target_blocks_the_signal` | the same for a low bound |
| `test_the_target_is_read_and_not_the_start_plus_the_travel` | from -0.12 the start plus the rounded travel is the bound itself, so the clip found no crossing at all and the run was refused; from just above -4.9425 it is beyond the target, and a signal whose target IS the bound still completes (the spec's "A rounded travel does not turn an exact upper landing into a stop", which no test of the suite held on a bound) |
| `test_the_nearer_of_two_bounds_one_unit_apart_stops_the_signal` | two bounds on one input, one and two units short: the nearer stops it whichever is declared first |
| `test_the_clock_does_not_pass_the_end_of_the_path` | a second input's stop breaks the path at 0.298469387755102 of 1.3 s; the lever's stop and the run's end are at 1.3 |

**Built** (`simulation/executor.py`).

- `Bounded.clip` is given the path's `endpoint`, as a relation's
  `next_event` is, and reads the level there (`_RequestSteps`). The
  landing is compared with it: `direction * (endpoint - landing) <= 0.0`
  stops nothing, where `fraction >= 1.0` did. The endpoint and not
  `start + delta`: the two differ by the rounding of the travel, in either
  direction (the third test).
- Two consequences, each seen red with the first change alone. A fraction
  of 1.0 now reaches two readers that a clip never gave one:
  `Machine._clip_piece` chose the earliest stop by the fraction, and of two
  that round to one number took the first declared (`JointRangeError` on
  the other); two stops landed in one name are now told apart by their
  landings. `_derived` carried the clock to
  `point + (end - point) * 1.0`, which is 1.3000000000000003 in the fifth
  test; at a fraction of 1.0 every other name now stands at its own end.

**Green**: `ShortOfTheTargetTest` 5 passed, 2 subtests;
`tests/test_machine_bounds.py` and `tests/test_machine_cost.py` 56 passed,
37 subtests.

## 3.18 A bound flat at its limit stops the path where it rises

`tests/test_machine_bounds.py`, `RisingFromAKinkTest`, on `Seated` and
`Pinned` in the test file: a carriage standing on a low bound of 2 mm that
rises 4 mm per degree once a ring has turned 1.95 degrees either way.

**How the test knows the residue is there.** 1.95 was taken from a scan of
plays and travels in plain floats for one whose kink, solved as the engine
solves it (one division), lands a unit in the last place past the play:
1.9500000000000002 for every target of the test. `residue` finds that kink
with the constraint's own `kinks`, evaluates the constraint's own level
there and halfway to it, and the test asserts, before the signal is sent,
that the first is above the limit by less than 1e-15 (8.9e-16) and the
second is not.

**Red** (`pytest tests/test_machine_bounds.py -q -k RisingFromAKink`):
16 failed, 5 passed, 10 subtests passed.

    test_the_signal_is_stopped_where_the_bound_rises (2.5, 3, 5, 10, each way)
    AssertionError: Tuples differ: ('blocked', 0.0) != ('blocked', 1.95)
    AssertionError: Tuples differ: ('blocked', 0.0) != ('blocked', -1.95)
    test_a_path_ending_a_rounding_past_the_kink_is_stopped_at_it
    AssertionError: Tuples differ: ('blocked', 0.0) != ('blocked', 1.95)
    test_a_rounding_inside_the_limit_does_not_pass_the_pin
    AssertionError: Tuples differ: ('completed', 2.4) != ('blocked', 1.95)
    AssertionError: Tuples differ: ('blocked', 2.5) != ('blocked', 1.95)

The third is the same residue doing worse than the record of the Curta
says, and it is the committed engine's own answer (run on
`git show HEAD:.../executor.py`): with the carriage one unit in the last
place ABOVE its bound the crossing is put halfway along the play, not at its
start, so the walk is made; from there its doubling strides step over a pin
0.01 degrees long, and the signal passes a rise of 0.02 mm the bound
forbids, to its target or to the wall behind.

Green before and after, and held: the play itself is admitted whole, its
end included (`test_the_play_itself_is_admitted_whole`); from the end of
the play, where the bound rises from the start of the path, nothing is
admitted, with a further kink ahead or none
(`test_a_bound_rising_from_the_start_admits_nothing`).

**Built** (`Bounded._crossed`, `simulation/executor.py`; `clip` is not
changed for it). A stretch between two kinks is straight, so where it rises
it is above its threshold everywhere past its crossing. Where a kinked level
crosses, it is evaluated once more, halfway from the crossing to the
stretch's end; satisfied there, the stretch does not rise, and the crossing
answered is its end, the solved kink. `clip` then walks from there, back to
the last value the level is satisfied at. No tolerance: the level is
evaluated and compared with its threshold, as everywhere else. A level with
no kink in the moving input is one straight line between its jumps and is
not asked.

**Against an exact oracle.** Random profiles, 20,000 paths each, the clip
called directly and checked with `fractions.Fraction`; "early" is stopped
more than 1e-9 before the exact level is 1e-12 above its limit, "passed"
is admitted through an exact level more than 1e-12 above it:

| profile | committed engine | now |
| --- | --- | --- |
| three ramps, flat exactly at the limit before the first | 736 early | none |
| a pin 0.001 to 1 degree long and a ramp, read on a phase that jumps every 36, the carriage at its limit or one unit above | 1,680 early, 1,030 raised `LandingInvariantError`, 316 passed the pin | none, none, none |
| three ramps from any start | 57 early, none passed | 29 early, none passed |
| a top flat only because two slopes cancel, then a rise | 3,004 early, none passed | 1,956 early, none passed |
| rising from the start, a kink as near as 1e-16 ahead | 42 admitted under one unit of the bound's last place | 64, no farther |

**What is left, and what it would take.** In the third and fourth rows the
level is flat in exact arithmetic but not as evaluated: two slopes cancel
with a rounding that differs from one angle to the next, and halfway the
level itself reads above its limit. The path is then stopped where it reads
so, at worst at its start. Telling that from a rise needs a tolerance, a few
units in the last place of the terms the level sums; none is introduced.
Nothing here says which of the two the Curta's ring is: its residue of
1.3e-15 at the end of the play fits a solved kink.

**The same fault with two signals on their way.** `clip_joint` and
`_crossed_joint`, which clip a level read by several moving inputs, hold the
same division and the same answer at `crossed == 0.0`. On `Seated` with the
ring the sum of two inputs, both signalled (2 and 1, 4 and 1, 1.25 and
1.25, 5 and 5, -2 and -1), both are `blocked` with nothing admitted, before
this task and after it. The task names `clip` and `_crossed`; the joint pair
is not changed. 3.17 has no such twin: the joint clip lands in the clock,
which is never negative, so a landing short of the piece's end is never the
whole of it as a fraction.

**The cost.** One more evaluation of the level where a level kinked in the
moving input stops a path, none where nothing is stopped or the level has no
kink. The script of `tests/test_machine_cost.py` gives every counter as on
the committed engine, `bound_evaluations` equal to `TODAY` on all six
fixtures (`bound_clips` 4 for the stroke's 6, as before this task).

**Green**: `tests/test_machine_bounds.py` and `tests/test_machine_cost.py`
61 passed, 63 subtests. The simulation suite: **1023 passed, 1268
subtests**, no failure. The whole framework suite was not run.

**The viewer's runtime has both faults.** `runtime/bounds.ts` of
`packages/machinome-viewer` is the same clip (`fraction >= 1` returning
null, `crossed === 0` returning no travel) and is not touched here: until it
follows, a page stops these paths where the engine no longer does. No
scenario of the conformance corpus meets either, so no test says so.

## Review of tasks 3.17 and 3.18 (22 December 2026)

By the session that ordered the work, over the builder's tree before its
commit. The diff of `simulation/executor.py` and the ten new tests of
`tests/test_machine_bounds.py` were read.

| Run again | Result |
| --- | --- |
| `tests/test_machine_bounds.py`, `tests/test_machine_cost.py` | 61 passed, 63 sub-tests |
| The simulation suite of the head of `tasks.md` | 1023 passed, 1268 sub-tests |
| The Curta's cost gate (its change's M2), on its worktree at `62322f2` | every counter as recorded: 243 requests, 238 events, 243 poses, 76,320 relations examined, 57,357 `next_event` calls, 173,533 level evaluations, 11,456 bound evaluations, 5,526 bound clips, registers 1946 and 2, the same identity |
| The Curta's `test_interlocks` | 9 passed: the ring's three backward cases, red before, pass |
| The Curta's `test_reverser_operation` | the lever's return no longer raises: it is `blocked` at 3.9074999999999998 with its stop, which is what its bound says until the Curta's own law is restated |

Judged: no tolerance is introduced. 3.17 compares the landing with the
path's end and no longer a rounded fraction; 3.18 reads the level once
more, halfway along a straight stretch, and the landing is still the last
value at which the level evaluates as satisfied. The one evaluation 3.18
adds is paid only where a kinked level stops a path, and the Curta's gate
meets none.

Left by the builder and made tasks: the same flat stretch in the path of
several signals together (`clip_joint`, task 3.19); the viewer's own copy
of both (`runtime/bounds.ts`, the viewer's task 4.22), which the corpus
does not tell apart today. Recorded and not made a task: a stretch flat
only because two slopes cancel still stops early where the level halfway
itself reads above its limit, and curing it would need a tolerance.

## 3.20 The first signal of no duration visits a shared expression once

On the bench at `3db0100e`. The nodes are counted by a counter of
`_counting` of their own, `position_nodes`, counted in `_names_in`: none of
the twelve before it is touched, and it stands at zero for any run or signal
that asks nothing.

**The machine of the test** (`train(parts, terms)` in
`tests/test_machine_cost.py`): a crank turns a shaft through a law of
`terms` additions, the shaft turns `parts` dials, and a button that places
no part is sent the signal. The shaft's expression is `1 + 2 * terms`
nodes; a dial adds its multiplication and its ratio.

**Red**, with the counter over the committed walk
(`pytest tests/test_machine_cost.py -q`): 4 failed, 11 passed, 26 subtests,
the four being the sizes of `test_a_shared_expression_is_visited_once`:

    AssertionError: 616 != 111     (5 dials, 50 terms)
    AssertionError: 1131 != 121    (10 dials, 50 terms)
    AssertionError: 2161 != 141    (20 dials, 50 terms)
    AssertionError: 4261 != 241    (20 dials, 100 terms)

`(parts + 1) * (1 + 2 * terms) + 2 * parts` before,
`1 + 2 * terms + 2 * parts` after. On 800 dials over 1,000 terms: 1,604,401
nodes and 0.71 s before, 3,601 nodes and 0.06 s after, the tree's own
serialization, which is not changed, included in both times.

**Built.** `postorder` (`expression_graph.py`) takes the set of nodes
already visited from a caller that walks one graph in several calls; left
out, it is as it was. `_position_reads` keeps one such set for the whole
tree. A name below a node already visited was found there, for the same part
or for one before it in the walk, and a name keeps the first part it is
given: so what is not walked again could add nothing.

**What it answers is unchanged.** Compared as ordered lists of
`(input, part)`, so the order the names are found in too:

| compared | how | result |
| --- | --- | --- |
| every class of `tests/machine_project/` and `tests/flexible_project/spring.py` a simulation can be built over, 101 of them, 75 with an answer that is not empty | the answers written to a file on the committed walk and again after | the two files are identical, byte for byte |
| every machine the simulation suite builds a `Sim` over: 939 machines of 168 classes, 782 not empty, 39 with a play, one with a flexible part | after each test, both walks over the same machine, by a plugin kept out of the repository | no difference |

Three that differ in kind are held by tests, which passed on the committed
walk as well: `Rig`, in the test, where a flexible spring is the first part
to read `preload` and shares the expression before it
(`test_a_part_reads_what_an_earlier_part_does_not`); `PlayTrain`, whose
follower `y` is named for `x` and for what the play holds, and `Gate`, whose
document gives the crank to the shutter only through a binding
(`test_a_play_and_a_shared_quotient`). The refusal is compared whole, word
for word, in `test_the_first_part_is_named_for_each_input`; and
`test_it_is_asked_once` counts no node for the second signal.

**Green**: `tests/test_machine_cost.py` and `tests/test_expression_graphs.py`
26 passed, 54 subtests; the counters recorded in `TODAY` as they were. The
simulation suite, run with that plugin: 1028 passed, 1272 subtests. The
Enigma was not run: its two minutes are the project's to measure again.

## 3.19 Stopped: the halfway reading alone does not put the joint path right

Not done, and nothing of it is in the tree: no engine line, no test, no case
of the corpus. The task takes the joint path to be cured by the check 3.18
gave `_crossed`; its assignment says to stop where that check alone does not
suffice. It does not. What follows was measured with the edits applied in
memory to the bench's own source, on the bench at `3db0100e` with 3.20.

**The red is as the task says.** On `Seated` with the dial turned by the sum
of two inputs, both signalled over a second (2 and 1, 4 and 1, 1.25 and 1.25,
5 and 5, each way): both `blocked`, nothing admitted, the stop at the run's
start. On `Pinned` the same way, the carriage one unit in the last place
above its bound, the narrow pin is passed: 2 and 1 are stopped at a sum of
2.5, the wall; 1.25 and 1.25 complete.

**The halfway reading cures that**, in `_crossed_joint` as in `_crossed`:

    where = low + (high - low) * (threshold - below) / (above - below)
    if kinks:
        halfway = plan._substituted(walk, steps, (where + high) / 2.0,
                                    branches)
        if halfway <= threshold:
            return high
    return where

`clip_joint` called directly on 3,000 random paths a profile, two inputs
moving, checked with `fractions.Fraction`; "early" is stopped more than 1e-9
of the path before the exact level is 1e-12 above its limit, "passed" is
admitted beyond that point:

| profile | the bench | with the halfway reading |
| --- | --- | --- |
| three ramps, flat exactly at the limit before the first | 330 early | none |
| three ramps from any start | 103 early | none |
| a pin 0.001 to 1 degree long and a ramp, the carriage at its limit | 768 early, 352 passed the pin | none, none |
| the same, one unit above its limit | 649 early, 452 passed the pin | none, none |
| of degree two, flat up to a jump and a product of two inputs past it | none | none |
| of degree two, the same from any start | none | none |
| of degree two with no jump | 2 early | 2 early |

**Degree two needs no such reading.** A level of degree two holds no kink
(`_degree` refuses one), and a polynomial flat along a stretch is flat
everywhere, so it can only rise from a flat stretch at a jump, where the path
is already cut. The two early stops are not flat: both rise from the start of
the path, with a slope so small that the exact level is 1e-12 above its limit
only a millionth of the way along.

**What it does not cure.** `clip_joint` ends with `if fraction >= 1.0: return
None`, the comparison 3.17 took out of `clip`. "3.18" above says it has no
such twin because the clock is never negative; that is wrong. From an instant
whose last place is finer than that of the path's end, the distances to the
end and to the number before it can round to one:

    (1.7500000000000004 - 0.5000000000000003)      1.25
    (nextafter(1.7500000000000004, 0) - 0.5000000000000003)      1.25

The stop is then taken for none, and the run is refused at its end with
`JointRangeError`. It needs no flat stretch and is there today. A bound one
unit in the last place short of the sum of two targets, 1,500 runs each:

| sent at | over | refused with `JointRangeError` |
| --- | --- | --- |
| 0 s | 0.10 to 3.00 s | none |
| 0.01 to 3.00 s, two decimals | 0.10 to 3.00 s, two decimals | 14 |
| any instant under 1 s | 1.01 to 1.99 s, two decimals | 44 |

One of the 14: a run of 1.11 s, then `ring` from -3.1811 to 4.5534 and
`sleeve` from -7.6438 to 2.7118 over 2.68 s, their sum bounded at
`math.nextafter(4.5534 + 2.7118, -math.inf)`. A duration of exactly one
second hides it: the distance is then a power of two and exact.

**The two meet on a flat stretch**, where a path ends a rounding past the
kink. 300 paths on the two-input `Seated` ending at
`math.nextafter(PLAY, math.inf)`, the clock starting at 0.5000000000000003 s:

| | stopped at the kink | nothing admitted | `JointRangeError` |
| --- | --- | --- | --- |
| the bench | 140 | 146 | 14 |
| the halfway reading alone | 279 | 0 | 21 |
| and the landing compared with the end | 300 | 0 | 0 |

So the halfway reading alone turns seven answers that admit too little into
refused runs. From 0 s it stops all 300 at the kink.

**What would put it right**, not applied because it is more than the check
the task names: 3.17's own comparison, in `clip_joint`,

    if landing >= stop:
        return None

in place of the rounded fraction. No tolerance. With both edits in memory the
simulation suite is as without them (1028 passed, 1272 subtests, the cost
counters as recorded), as it is with the first alone, and the five tests
drafted for the task pass (17 failures and subtest failures on the bench, one
with the first edit alone: the path above).

**The corpus** is not begun. Its cases for two signals wait on this, and the
viewer's task 4.22 waits on one corpus with all of them; regenerated now it
would be regenerated again. It stands at 44 machines, 236 steps, SHA-256
`6454f3056637ceffa13102633cf98975897d7e83f542e25264710d5d497ce774`. The
viewer's `clipJoint` holds the same `fraction >= 1` (`runtime/bounds.ts`),
which its task does not name.

## Review of task 3.20, and what 3.19 is given (23 December 2026)

By the session that ordered the work, on the builder's uncommitted tree.

**3.20.** The change read: `postorder` takes the nodes already visited,
`_position_reads` keeps one such set for its whole walk, and the set
holds the nodes themselves, so none is freed and met again under another
identity while the walk lasts. A name below a node already visited was
given to the part whose walk visited it, which is that part or one before
it, so `setdefault` answers as before. The simulation suite of the head
of `tasks.md`: 1028 passed, 1272 subtests, 30 s. The Curta's cost gate on
this engine (its worktree `unified-model`, `_build-scratch/m2.py`): the
machine's identity and every recorded counter as before, the new counter
at 0, a stroke of the crank asking no such question. The Enigma's two
minutes are measured in its own worktree once its environment holds this
commit, and recorded there.

**3.19.** The builder's stop is right, and so is what it found: the
check the task named does not suffice. `clip_joint` is to compare the
landing with the end of the piece itself, as 3.17 gave `clip`
(`if landing >= stop: return None`). That is no tolerance: a landing
short of the end is a stop however near, and the two instants are
compared as they are. Task 3.19 is reworded to say so, and its
assignment written again
(`assignment_3_19b.md` of the workspace's build folder, with the
builder's drafts kept beside it). The viewer's task 4.22 follows the
same line in `clipJoint`.


## 3.19 Several signals over a flat stretch, and a landing at the end of a joint piece

On the bench at `6700faae`, with both edits of the reworded task. The
machines are in a new module of the fixtures,
`tests/machine_project/stops.py`, since the corpus runs them too: those of
3.17 and 3.18 (`lever`, `paired`, `LiftedLever`, `Seated`, `Pinned` and
their constants) moved there from `tests/test_machine_bounds.py` with the
two bounds of `Seated` and `Pinned` written as functions, and beside them
`SeatedByTwo` and `PinnedByTwo`, whose dial two inputs turn together,
`summed` with its `SummedSlide`, and `PairedLevers`. The tests of 3.17 and
3.18 are not changed by it and pass before and after.

**Red** (`pytest tests/test_machine_bounds.py -q -k 'RisingFromAKinkTogether
or ShortOfTheTarget'`, on the committed engine): 36 failed, 11 passed, 12
subtests passed.

    test_both_are_stopped_where_the_bound_rises (five pairs, each way)
    AssertionError: 1.5e-323 not greater than 1.95 : stopped at 0.0 s inside the play, [0.0, 0.0] admitted
    test_the_narrow_pin_is_not_passed (the carriage at its limit: ten)
    AssertionError: 1.5e-323 not greater than 1.95 : stopped at 0.0 s inside the play, [0.0, 0.0] admitted
    test_the_narrow_pin_is_not_passed (one unit above its limit: ten)
    AssertionError: 2.5 not less than or equal to 1.95
    AssertionError: {'ring': 'completed', 'sleeve': 'completed'} != {'ring': 'blocked', 'sleeve': 'blocked'}
    test_a_path_ending_a_rounding_past_the_kink_is_stopped_at_it (from 0 s and from 0.5000000000000003 s, each way)
    AssertionError: 0.81 not greater than 1.95 : stopped at 0.5000000000000003 s inside the play, [0.0, 0.0] admitted
    test_two_signals_are_stopped_an_instant_before_their_end (each way)
    JointRangeError: slide: joint 'travel' -- the coordinate 'slide.travel' -- declares a high bound of 7.265199999999999 mm, and the run sim.run(2.68) ends with it at 7.2652, which is outside it.

| test | what it holds |
| --- | --- |
| `RisingFromAKinkTogetherTest.test_both_are_stopped_where_the_bound_rises` | two inputs of a sign and against each other, each way: both `blocked` by the one stop, at the last instant at which the two add to no more than the play |
| `test_the_narrow_pin_is_not_passed` | the same before a pin 0.01 degrees long, the carriage at its limit and one unit in the last place above it |
| `test_a_path_ending_a_rounding_past_the_kink_is_stopped_at_it` | the two faults together: from 0.5000000000000003 s this path admits nothing on the committed engine and with the landing's edit alone, and is refused with `JointRangeError` with the halfway reading alone |
| `test_the_play_itself_is_admitted_whole`, `test_a_bound_rising_from_the_start_admits_nothing` | green before and after |
| `ShortOfTheTargetTest.test_two_signals_are_stopped_an_instant_before_their_end` | no flat stretch: a run of 1.11 s, then two signals of 2.68 s whose sum is bounded one unit short, for a high and a low bound; the stop is at the last instant before the end |

How a test knows: `residue` finds the first kink of the joint path as the
engine solves it and asserts that the level there reads above its limit (by
less than 1e-15 on `Seated`) and halfway to it does not, before a signal is
sent; `halted` computes where the two inputs stand at an instant by hand and
asserts that they add to no more than `PLAY` at the stop and to more one
instant later. No number of a test comes from the engine's own level.

**Each edit is needed.** Applied alone, in memory, to the committed source:
the halfway reading leaves 4 failures (the landing of the slide and of the
path ending past the kink from the finer clock, each way), the landing's
comparison leaves 34 (every flat stretch).

**Built** (`simulation/executor.py`). `Bounded._crossed_joint`: where a
kinked level crosses on a straight stretch it is evaluated once more, halfway
from the crossing to the stretch's end, and one still satisfied there answers
the stretch's end. `Bounded.clip_joint`: `if landing >= stop: return None` in
place of `if fraction >= 1.0`. No tolerance. Neither admits what a bound
forbids: the first only says where the walk of `clip_joint` starts, and that
walk ends at an instant at which the level itself evaluates as satisfied,
with the next instant not; the second only turns answers of "no stop" into
stops at such an instant.

**The stop against exact fractions, the edits in the tree.** `clip_joint`
called directly on the profiles of "3.19 Stopped", the same seed, 3,000 paths
each; the first column is the committed engine, run again and equal to that
section's:

| profile | committed | now |
| --- | --- | --- |
| three ramps, flat exactly at the limit before the first | 330 early | none |
| three ramps from any start | 103 early | none |
| a pin and a ramp, the carriage at its limit | 768 early, 352 passed the pin | none, none |
| the same, one unit above its limit | 649 early, 452 passed the pin | none, none |
| of degree two, flat up to a jump | none | none |
| of degree two, the same from any start | none | none |
| of degree two with no jump | 2 early | 2 early |

"Now" equals that section's column with both edits in memory, count for
count. A check it did not make: whether the engine's own level, where the
piece ends or is stopped, is above its limit, which is what the end of a run
refuses. On the committed engine it is for 8 paths of the two pin rows; now
for none of any row. 6,000 paths a row with another seed: none early, none
passed, none above, in all seven rows.

The two early stops of the last row are rises from the start of the path,
as that section says, seen again in exact fractions: the level stands at its
limit exactly, with a slope of 0 and a curve of 0.93 in one and a slope of
0.0003 in the other. Admitting nothing is right.

**Whole runs**, the campaigns of "3.19 Stopped":

| | committed | now |
| --- | --- | --- |
| a sum bounded one unit short, 1,500 runs from 0 s | all stopped | all stopped |
| after a run, both of two decimals, 1,500 | 14 `JointRangeError` | all stopped, inside |
| from any instant under 1 s, 1,500 | 44 `JointRangeError` | all stopped, inside |
| 300 paths ending a rounding past the kink, from 0 s | 146 with nothing admitted | 300 at the kink |
| the same from 0.5000000000000003 s | 146 with nothing admitted, 14 `JointRangeError` | 300 at the kink |

**The cost.** The six fixtures of `tests/test_machine_cost.py` give every
counter as on the committed engine, `bound_evaluations` equal to `TODAY`
on all six and `bound_clips` 4 for the stroke's 6, as before 3.17. The
reading costs one evaluation where a joint path is stopped by a kinked level
(`SeatedByTwo`, 2 and 0.4: 8 bound evaluations for 7) and none where it is
not stopped, or the level has no kink, or is of degree two (2, 5 and 5, as
before).

**Green**: `tests/test_machine_bounds.py` and `tests/test_machine_cost.py`
72 passed, 113 subtests.

### The corpus

**Red** (`pytest tests/test_machine_corpus.py -q -k RoundedStop`, the corpus
as committed), new `RoundedStopTest`: 9 failed.

    AssertionError: 'a stop a rounding short of its signal's target' not found in []
    AssertionError: 'a stop a rounding short of the end of two signals' path' not found in []
    AssertionError: 'a bound flat at its limit up to a kink' not found in []
    AssertionError: 'two signals moving a bound flat at its limit up to a kink' not found in []
    ValueError: not enough values to unpack (expected 1, got 0)      (the five tests of what each machine records)

and with the generator's features named and the corpus still the committed
one, `test_the_committed_corpus_covers_every_stated_feature` lists the four as
missing. They were renamed while they were written, to the names below: the
third as first written was met by `Kinked`, whose kink at 30 of 90 degrees
every engine solves exactly, so a corpus without `Seated` was not refused. It
now asks that the kink, solved as a fraction of the path, reads the level
above its limit.

**Generator** (`tools/generate_machine_corpus.py`): the module `stops`; four
features in `REQUIRED` ('a stop a rounding short of where its signal is
sent', 'a stop a rounding short of the instant two signals end', 'a bound
flat up to a kink solved past it', 'two signals moving a bound flat up to a
kink solved past it'), read off the published document and the records; five
machines at the end of `CORPUS`, eleven runs. `_degree_of`'s inlining of the
bindings is now `_inlined`, which the kinks are read from too.

What each older engine answers where its answer differs (`7f8a41df` is before
3.17; the committed one has 3.17 and 3.18). On the 44 machines the corpus had,
all of them answer as recorded.

| machine, run | recorded | before 3.17 | committed | halfway reading alone | landing alone |
| --- | --- | --- | --- | --- | --- |
| `LiftedLever`, alone | stopped at 3.9074999999999998 | `JointRangeError` | | | |
| `LiftedLever`, beside the plate | the same, at 1.3 s | `JointRangeError` | | | |
| `PairedLevers` | stopped by the nearer | `JointRangeError` | | | |
| `Seated`, to 5 and to -5 | stopped at 1.95 and -1.95 | nothing admitted | | | |
| `SeatedByTwo`, 2 and 1, -4 and 1 | stopped at 0.6499999999999999 s | nothing admitted | nothing admitted | | nothing admitted |
| `SeatedByTwo`, ending past the kink | stopped at 1.7500000000000002 s | nothing admitted | nothing admitted | `JointRangeError` | nothing admitted |
| `SummedSlide` | stopped at 3.6999999999999997 s | `JointRangeError` | `JointRangeError` | `JointRangeError` | |

`LiftedLever` beside its plate and `PairedLevers` are 3.17's two consequences
(no other name carried past its end where the fraction is 1; two stops in one
input told apart by their landings), which the viewer's task 4.22 names.

`SummedSlide` runs 1.2 s and then 2.5 s, where `tests/test_machine_bounds.py`
has the 1.11 s and 2.68 s of "3.19 Stopped": the corpus holds for every run
that its end less its origin is the seconds asked
(`test_every_recorded_run_carries_both_its_instants`), and 3.79 less 1.11 is
2.6799999999999997.

**Regenerated** (`PYTHONPATH=$PWD python tools/generate_machine_corpus.py`):

| | before | after |
| --- | --- | --- |
| machines (one scenario each) | 44 | 49 |
| steps | 236 | 267 |
| of them runs | 111 | 122 |
| bytes | 339,059 | 366,607 |
| SHA-256 | `6454f3056637ceffa13102633cf98975897d7e83f542e25264710d5d497ce774` | `a07a65269f621b76559cbcae99122f0fa4a55d0ba15d4a40f886890589c54778` |

The file gains 1,185 lines and loses none: the committed text, up to its
closing brackets, is the beginning of the new one.

**Rewritten**: `SignalInventoryTest.test_two_signals_moving_together` also
leaves out `LiftedLever`, `SeatedByTwo` and `SummedSlide`, which cover it now.

**Green**: `tests/test_machine_corpus.py` 69 passed, 486 subtests. The
simulation suite of the head of `tasks.md`: **1043 passed, 1368 subtests**,
no failure (1028 and 1272 before; six tests more in
`tests/test_machine_bounds.py`, nine in `tests/test_machine_corpus.py`). The
whole framework suite was not run. Nothing under `packages/machinome-viewer/`
was changed or run: its copy of the corpus is the old one until its task 4.22.

### A finding, not part of this task and not changed: two inputs stopped at one instant by bounds of their own

Two inputs, each carrying a slide of its own to a high bound of its own, both
signalled at once, both bounds met at the same instant. The run is refused
with `JointRangeError` in 621 of 3,000 such pairs, as many on the engine
before 3.17 (`7f8a41df`) and on the committed one as now. One of them:
`ring` from -1.0 to 6.7 with its bound at 2.85, `sleeve` from -1.8 to 8.2
with its bound at 3.1999999999999997, over one second: both bounds are met
halfway, and the run ends with the second slide at 3.2.

`Machine._clip_piece` finds both stops, halts the piece at the first by its
fraction, and puts every other name where that stop's fraction of the piece
puts it (`_derived`): the second input lands a rounding past its own bound.
The next piece halts it there with nothing admitted, and the end of the run
finds it outside. `clip_joint` and `_crossed_joint` have no part in it.
The same happens at the end of a path, where two stops round to one fraction
of 1.0 (two levers of `ShortOfTheTargetTest` sent at once), and between a
stop landed in an input and one landed in the clock (6 of 3,000, before and
after this task). 3.17 tells apart by their landings two stops of ONE input;
stops of different inputs are compared by fraction alone. Two stops whose
instants differ by more than a rounding are not affected (each bound a
million units in the last place short of its target: 3,000 of 3,000 are
stopped).

## Review of task 3.19 (23 December 2026)

By the session that ordered the work, on the builder's uncommitted tree.
The engine's change read: the two lines decided, and no other
(`clip_joint` compares the landing with the end of its piece;
`_crossed_joint` reads the level halfway where it holds a kink). The
corpus gained 1,185 lines and lost none; its digest is the one recorded.
The simulation suite of the head of `tasks.md`: 1043 passed, 1368
subtests, 31 s. The Curta on this engine (its worktree `unified-model`):
its cost gate as recorded, identity and every counter; the installed
pawl's bench, which stops the crank on its pawl, 7 passed.

The builder's finding, two inputs stopped at one instant by bounds of
their own, is recorded in `workflow/warts.md` and taken to task 3.21,
before the viewer's task 4.22 so that the runtime follows the engine
once.

## 3.21 Two inputs stopped at one instant, each by a bound of its own

On the bench at `1b2a48d1`. The machines are in
`tests/machine_project/stops.py`: `levers` (two inputs, a slide each),
`shared` (the ring carries a slide alone and places a second with the
sleeve, at their sum or at how far one stands ahead of the other), `beside`
(one input on a slide, two others on another), `Latches` (two inputs that
place no part, each closing the range of a slide). The tests are
`AtOneInstantTest` in `tests/test_machine_bounds.py`.

**Red** (`pytest tests/test_machine_bounds.py -q -k AtOneInstant`, on the
committed engine): **52 failed, 10 passed**, 22 subtests; 40 of the 52 are
`JointRangeError`, 4 say `completed` for `blocked`, 4 leave a free signal off
its target, 4 leave a latch partway.

    test_two_inputs_stopped_half_way_at_one_instant
    test_two_inputs_stopped_at_the_end_of_their_path (from 0 s and from 2.9 s)
    test_a_stop_in_an_input_and_one_in_the_clock
    test_a_stop_in_the_clock_beside_one_in_an_input
    test_a_level_two_inputs_move_is_inside_where_one_is_held_back
    test_an_input_a_level_is_flat_in_is_not_carried_back_along_it
    test_a_part_resting_against_one_that_is_stopped
    JointRangeError: two: joint 'travel' -- the coordinate 'two.travel' -- declares a high bound of 3.1999999999999997 mm, and the run sim.run(1.0) ends with it at 3.2, which is outside it.
    test_two_inputs_stopped_at_the_end_of_their_path (from 3 s and from 1.9 s)
    AssertionError: {'ring': 'blocked', 'sleeve': 'completed'} != {'ring': 'blocked', 'sleeve': 'blocked'}
    test_a_signal_another_ones_stop_leaves_at_its_target
    AssertionError: Tuples differ: (2.6999999999999997, 2.4999999999999996) != (2.6999999999999997, 2.5)
    test_two_signals_of_no_duration_are_each_carried_to_their_own
    AssertionError: {'left': ('blocked', 2.0), 'right': ('completed', 2.5)} != {'left': ('blocked', 2.0), 'right': ('blocked', 2.0)}
    AssertionError: Tuples differ: (2.0, 0.4) != (2.0, 1.0)

`test_two_stops_apart_are_met_in_their_order` is green before and after: two
stops 1, 2, 1,000 and 1,000,000 units in the last place of the instant apart,
each order of declaration, are two pieces and two instants, to the number.

A test knows that its bounds are met at one instant by exact fractions
(`part`): each is within 2**-52 of half the way. `landed` reads the level of
the input's own bound on both sides: satisfied where the input stands, not at
the next number. For a sum two inputs share the second half is not asked where
the sum reads its limit exactly: the test as first written asked it, and failed
on the engine as built for `ring` 2.45 and `sleeve` 1.0999999999999996, whose
sum is 3.55, the limit, and is still 3.55 at the sleeve's next number. A level
at its limit admits no travel (`Bounded.clip`), so the test was wrong.

### The rule the task gives is needed and is not enough

"On a piece that is halted no input is carried past a landing found for it on
that piece" ends the 621. Four things it does not reach, each seen on the
committed engine:

1. **The run is over before the second input is at its bound, and nothing is
   raised.** The first stop is a fraction of the piece short of 1, and the
   clock at that fraction rounds to the piece's end. The second input is then
   a rounding SHORT of its landing, not past it; no time is left, so no piece
   follows, and the run answers `completed` for a signal its bound forbids,
   with its stop lost. It needs a run that does not start at 0 s, which is why
   the counts of 3.19 do not have it: 403 of 1,000 pairs whose bounds are one
   unit short of their targets, sent from an instant of two decimals; 719 of
   1,000 from an instant about 1,000 s.
2. **The same leaves a signal with no bound short of its target**, and says
   `completed`: 316 of 1,000. One stop is enough.
3. **Two signals of no duration** have no instant between them, and are halted
   at a fraction all the same: the one that is not first is left there, far
   from its target or its bound, and `completed`. The latch sent to 1 mm stands
   at 0.4.
4. **A level that two inputs move** is read at a point off their path. With
   the ring held at its own bound a rounding before the fraction the sleeve is
   put at, `sleeve - ring` reads above its limit: neither input is past a
   landing of its own, and the run is refused. With round numbers it is
   frequent: 6 of the first 98 pairs of one decimal sent half way for
   `ring - sleeve`, 6 of the first 70 for a part resting against another that
   meets a wall.

What is built, therefore:

- where the clock stands at the piece's end, the piece is over: every other
  input stands at its own end, or where the first stop landed in the clock puts
  it, if one is found (1, 2, 3);
- no input stands past a landing found for it: the rule of the task;
- a level several inputs move is read at the point the piece is halted at, and
  where it is above its limit the piece is drawn back to the last instant at
  which it is not (4).

### What was built (`simulation/executor.py`)

- `_halted`, called by `Machine._clip_piece` once the earliest stop is found:
  the first two rules above. Where the clock is short of the piece's end only
  the second acts, and it moves an input only toward where it came from.
- a stop is met where the inputs IT reads stand at its landing. The whole
  point was compared, every other name and the clock included, which is a
  rounding of another stop's fraction.
- `_exceeded` and `_drawn_back`: the third rule. An input landed in itself
  stays at its own bound while the others come back, where every level that
  reads it is straight along the piece (`Bounded.straight`) and is inside with
  it there; otherwise all come back together. The instant is found by
  `far_side_of`, the walk by representable numbers `clip_joint` uses.

There is no tolerance: each comparison is of two numbers for equality or
order. `_derived` and `_at_instant`, which events use too, are unchanged, and
so are `clip` and `clip_joint`.

Why nothing a bound forbids is admitted. Each input's place on a halted piece
is one of: the landing of a bound of its own, which `clip` returns satisfied; a
place nearer its start than that; or, with the clock at the piece's end, its
end, where no bound of its own was found on the way to it. Every level several
inputs move is then read at that very point, and one above its limit draws the
piece back until none is. The judgement at the end of a run is unchanged and
raises as before if any of this were wrong; in all the counts below it does
not raise once.

Each part taken out in turn, `tests/test_machine_bounds.py` and
`tests/test_machine_corpus.py` on the engine that is left (counted before the
last test named below was written):

| left out | failures |
| --- | --- |
| everything but the task's own rule | 39 |
| the piece over where the clock is at its end | 18 |
| no input past a landing found for it (the task's rule) | 27 |
| a stop met by the inputs it reads | 22 |
| the piece drawn back | 21 |
| an input at its own bound staying there meanwhile | 12 |
| that only where the levels reading it are straight | 0, then 2 |
| that only where they are inside with it there | 5 |

The straightness was pinned by nothing until
`test_an_input_a_level_is_flat_in_is_not_carried_back_along_it` was written for
it: a level the sleeve stops moving a quarter of the way along. Without the
condition 206 of 1,500 such pairs carry the sleeve back to that quarter, from
-0.75 to -4.1 in the first; the committed engine refuses the same 206.

### Counted again

The counters of 3.19, the same pairs and seeds:

| | committed | with this task |
| --- | --- | --- |
| both half way, 3,000 | 621 `JointRangeError` | 3,000 stopped |
| two levers, both bounds 1 unit short, 3,000 | 760 | 3,000 stopped |
| 2 units short | 228 | 3,000 stopped |
| 3 units short | 211 | 3,000 stopped |
| 1,000,000 units short | 0 | 3,000 stopped |
| levers of two decimals, both half way | 617 | 3,000 stopped |
| a stop in an input and one in the clock, 3,000, each order of declaration | 6 and 6 | 0 and 0; 2,726 with one stop, 274 with two |
| whole runs of two signals to a kink, 3 of 1,500 | all inside | all inside |
| 300 paths ending past the kink, twice | at the kink | at the kink |

Those counts ask whether a run raises. The families below ask what it answers:
statuses, places, that a `completed` signal is at its target, that a `blocked`
one has a stop, and that all of it is what the same machine answers in exact
fractions, its limits moved by no more than 10**-12. 1,000 machines a line,
from 0 s and from an instant of two decimals; the bounds are exact fractions
rounded once, for the engine's own formula hides the fault.

| both met at one instant | committed, right (0 s / two decimals) | with this task |
| --- | --- | --- |
| own and own, half way | 777 / 789 | 1,000 / 1,000 |
| own and own, at any fraction | 870 / 882 | 1,000 / 1,000 |
| own and own, one unit short of the end | 778 / 368 | 1,000 / 1,000 |
| own and own, one to three units short | 909 / 592 | 1,000 / 1,000 |
| own and own, a million units short | 1,000 / 1,000 | 1,000 / 1,000 |
| three of their own | 770 / 752 | 1,000 / 1,000 |
| own, and a signal with no bound | 1,000 / 684 | 1,000 / 1,000 |
| own, and a sum with it, at a fraction | 974 / 986 | 1,000 / 1,000 |
| own, and a sum with it, one unit short | 993 / 998 | 1,000 / 1,000 |
| own, and how far the other is ahead | 943 / 953 | 1,000 / 1,000 |
| own, and how far it is ahead of the other | 897 / 937 | 1,000 / 1,000 |
| own, and a sum of two others, at a fraction | 987 / 993 | 1,000 / 1,000 |
| own, and a sum of two others, one unit short | 999 / 998 | 1,000 / 1,000 |
| two sums of four inputs | 1,000 / 1,000 | 1,000 / 1,000 |
| two levels sharing one of three inputs | 983 / 993 | 1,000 / 1,000 |
| resting against one that meets a wall | 958 / 969 | 1,000 / 1,000 |
| 0.25 mm from one that meets a wall | 1,000 / 1,000 | 1,000 / 1,000 |
| resting, beside a third that meets a wall | 944 / 956 | 1,000 / 1,000 |
| one short of its end, another ending there or later | 823 | 1,000 |

A bent or a squared level beside an input's own bound (a product, the larger
of two, a sum flat up to a kink, seven laws, 200 machines each half way and at
the end; not judged by exact fractions): of the 2,647 whose level moves, 44
`JointRangeError` and 14
`completed` off their target before, none of either after, and nothing past
its own bound.

**Not always two stops.** Where the two bounds share an input and the level
both inputs move is met a rounding before the input's own bound, it halts both
inputs and the input stands that rounding short of its own bound, which it has
not reached. Both are `blocked`, inside both bounds, and the run lists one
stop, on the committed engine as with this task: 328 of 1,000 for a sum from
0 s, 674 from an instant of two decimals, 888 and 922 for how far the input is
ahead of the other. `LeadingLevers` of the corpus is one. To list the second
stop the engine would have to call a bound met from a rounding away, which is a
tolerance. Two bounds that share no input list both stops in every pair
counted, whether landed in an input or in the clock.

**What is apart is answered as before.** 2,000 pairs whose stops are a million
units of the instant apart, and 2,000 machines of one to four inputs and one
to four slides with limits anywhere on the way: status, place, every field of
every stop, equal to the last bit on both engines, 4,000 of 4,000.

**The cost.** The six fixtures of `tests/test_machine_cost.py` give every
counter as on the committed engine, and so do the four paths two signals move
together that 3.19 counted (8, 2, 5 and 5 bound evaluations). A halted piece
now evaluates once each level that several moving inputs move and that is not
itself met there; a piece that is not halted, and a machine whose levels each
read one moving input, evaluate nothing more. Of the 2,000 random machines
1,160 have such a level: 27,847 bound evaluations for 26,756 over all of them.
The 2,000 pairs of two inputs on a slide each: 34,823 on both. `bound_clips`
is equal machine by machine.

### The corpus

**Red** (`pytest tests/test_machine_corpus.py -q`, the features and machines
named, the corpus still the committed one), new `OneInstantTest`: 10 failed:
`test_the_committed_corpus_covers_every_stated_feature` lists the five features
as missing, and nine say `not enough values to unpack (expected 1, got 0)`, no
such machine being in it.

**Generator**: five features in `REQUIRED`, read off the published document and
the records by `_halted_at_one_instant`; nine machines at the end of `CORPUS`,
13 runs. The first run of the generator refused its own corpus: the first
machine chosen for "an input another stop would leave short of its own as the
run ends" loses its stop but stands exactly at its bound. Another pair was
found that is left short, and `LateLevers` and `LeverAndFree` are made of it.

What the committed engine answers for the same scripts. On the 49 machines the
corpus had, it answers as recorded, and so does the engine as built.

| machine | recorded | committed engine |
| --- | --- | --- |
| `HalfwayLevers` | both `blocked` at their own bounds | `JointRangeError` |
| `TwinLevers` | both `blocked` at the end of the path | `JointRangeError` |
| `LateLevers` | both `blocked`, both stops at 4.0 s | the second `completed`, its stop lost |
| `LeverAndFree` | the free one `completed` at its target | `completed` short of it |
| `SummedLevers` | both `blocked` | `JointRangeError` |
| `LeadingLevers` | both `blocked` | `JointRangeError` |
| `RestingLevers` | both `blocked` | `JointRangeError` |
| `LiftBesideTwo` | all three `blocked` | `JointRangeError` |
| `Latches`, 5 and 2.5 | both `blocked` at 2 mm | the second `completed`, partway |
| `Latches`, 1 and 5 | at 1 mm and stopped at 2 mm | the first `completed` at 0.4 mm |

**Regenerated**:

| | before | after |
| --- | --- | --- |
| machines (one scenario each) | 49 | 58 |
| steps | 267 | 302 |
| of them runs | 122 | 135 |
| bytes | 366,607 | 411,426 |
| SHA-256 | `a07a65269f621b76559cbcae99122f0fa4a55d0ba15d4a40f886890589c54778` | `93c0fa805dc055d67e014ebcca512abe67a0f10674592aad2270179d12cad1d1` |

The file gains 1,892 lines and loses none: the committed text, up to its
closing brackets, is the beginning of the new one.

**Rewritten**: five tests of `tests/test_machine_corpus.py` leave out, of the
corpus they ask to be refused, the new machines that carry the feature too.
What each asserts is unchanged.
`SignalInventoryTest.test_two_signals_moving_together` (all nine),
`test_a_halt_of_one_of_two_signals` (`LeverAndFree`, `Latches`),
`test_a_zero_duration_signal_admitted_and_refused` (`Latches`);
`RoundedStopTest.test_a_stop_a_rounding_short_of_where_its_signal_is_sent`
(`TwinLevers`, `LateLevers`, `LiftBesideTwo`),
`test_a_stop_a_rounding_short_of_the_instant_two_signals_end`
(`LiftBesideTwo`).

**Green**: `tests/test_machine_bounds.py` and `tests/test_machine_cost.py` 82
passed, 187 subtests; `tests/test_machine_corpus.py` 79 passed, 565 subtests.
The simulation suite of the head of `tasks.md`: **1063 passed, 1521 subtests**,
no failure (1043 and 1368 before). The whole framework suite was not run.

### The page's runtime (read, not changed and not run)

It has the same fault, in `runtime/machine.ts` of the viewer's widget and not
in `bounds.ts`: `clipPiece` takes the earliest stop by its fraction, puts every
other name where that fraction does, and compares whole points (`samePoint`)
to say what is met. `pathOf` has the same loop, so the run that ends with an
input or a free signal short, and two signals of no duration halted partway,
are there too. For its task 4.22: `derived` (`path.ts`) and both
`if (fraction >= 1) return null` of `bounds.ts` are still those of before 3.17
and 3.19, and `clipPiece` does not tell two stops in one input apart by their
landings.

## Review of task 3.21 (23 December 2026)

By the session that ordered the work, on the builder's uncommitted tree.

The engine's change read. `_clip_piece` still finds each stop as before
(`clip`, `clip_joint`, `_derived` and `_at_instant` are untouched); what
is new is where the piece is halted. `_halted` moves no input further
than its own landing, and carries a name to its end only where the clock
already stands at the piece's end. `_exceeded` and `_drawn_back` only
take travel away: the piece is drawn back, by the walk every landing
uses, to the last instant at which no level several inputs move is above
its limit. Nothing reaches a value its own level was not evaluated at
and found satisfied. No tolerance.

Run again: the simulation suite of the head of `tasks.md`, 1063 passed,
1521 subtests, 33 s; the corpus gained 1,892 lines and lost none, its
digest the one recorded. The Curta on this engine (its worktree
`unified-model`): its cost gate as recorded, identity and every counter;
the installed pawl's bench 7 passed, the drive's capture bench 8 passed,
its machine's tests (`test_curta.py` without the mesh class) 21 passed
and 52 subtests.

One limit stays, as the builder says: where two bounds share an input
and are met within a rounding, both signals are `blocked` inside both
bounds and only one stop is listed. It is recorded in
`workflow/warts.md`, not triaged. The page's runtime has the fault this
task removes, and the viewer's task 4.22 is reworded to take it.


## A run is not refused where the same run in pieces is not (23 December 2026)

On the bench `WTs/unified-model-runs`, cut from `unified-model` at
`c1a9de02`. Ordered beside `tasks.md`, which does not list it.

### Red

On a copy of the calculators' Poleni in the scratchpad, by the kept
script: one signal of nine turns as one run of 54 s raises
`JointRangeError`, `Register_and_carry.Units.weight.rise` ending at
175.58 mm for a bound of 146, "Split the request at that event"; nine runs
of 6 s end `blocked` at 146.0, at 36.73909132586961 s, the drive at
7964.345479552177.

The cause: every stop of a run was located over the bank the run started
from. A turn completed inside the run changes a state the weight's height
reads, the stop is not where it was looked for, and the judgement at the
run's end finds the weight past it.

Two small machines of the framework's tests, `tests/machine_project/winder.py`:
`Winder` (a weight wound 10 mm in each turn, the turns a state, the thread
42.5 mm) and `Shutter` (a crank closes and opens a limit a slide runs to).
`tests/test_machine_long_run.py`, 15 tests, on the engine before the
change:

    pytest tests/test_machine_long_run.py -q
    machinome.motion.joints.JointRangeError: weight: ... high bound of 42.5 mm, and the run sim.run(8) ends with it at 80.0 ...
    machinome.motion.joints.JointRangeError: slide: ... high bound of 3.0 mm, and the run sim.run(1.0) ends with it at 8.0 ...
    AssertionError: {'crank': ('completed', 360.0), 'feed': ('completed', 8.0)} != {'crank': ('completed', 360.0), 'feed': ('blocked', 3.0)}
    21 failed, 4 passed, 8 subtests passed     (the failed subtests counted)

The third is the same fault without a refusal: where the limit has opened
again by the run's end, the long run carried the slide through it.

### Built

`machinome/simulation/executor.py`:

- an event that changes a state a stop reads has that stop read again,
  over the bank the event left (`_Level.after`, `Machine._read_again`), and
  the first place the rest of the path meets one is kept (`_first_met`); a
  later event reads again, so a limit that opens before the part comes to
  it halts nothing. Where the machine comes to that place the path ends and
  goes on as after any stop (`_cut_short`). An event that changes no state
  a stop reads costs nothing (`_bound_states`);
- a stop located where the run starts stays where it is. So a run none of
  whose events moves a stop nearer is what it was, to the last bit;
- the path is a list of `_Piece`, each with the stops met where it ends and
  the inputs that stop moving there, in place of five lists kept in step;
- `_commit_out_of_range` no longer says to split the run. It is raised only
  where an event itself leaves a part outside its range, which shorter runs
  do not avoid, and its message says so.

**The page's runtime had the same fault** (`runtime/machine.ts`,
`runtime/bounds.ts`): a new `runtime/long-run.test.ts`, 6 tests on
the two machines' documents, 5 failed on the sources before the change
with the same refusals. A page meets it where it opens at an instant, one
run from rest. Corrected function for function: `levelAfter`, `readAgain`,
`firstMet`, `cutShort`, `reachedOn`, `arrived`.

### Green

    pytest tests/test_machine_long_run.py     15 passed
    the simulation suite of the head of tasks.md     1078 passed, 1564 subtests passed
    npx --no-install vitest run src/runtime     16 files, 330 tests passed
    tsc --noEmit, and -p tsconfig.app.json     clean

`tests/test_machine_cost.py`: every counter at its record. The corpus, the
framework's and the page's replay of it: unchanged. The guard against a
machine that never settles: its tests untouched and green. The Poleni: the
run of 54 s answers what the nine runs answer, digit for digit.

Random machines, in the scratchpad:

- 1,500 runs on the engine before and after: 1,349 equal to the last bit
  (112 refused by both), 116 refused before and run now, 35 another answer
  (a part halted at a limit it was carried through before);
- 700 runs of 2 s against the same in 512 pieces: before, 5 refused where
  the pieces are not; now, none;
- 3,004 runs on both engines, this one and the page's: every bank, event,
  stop, status and refusal equal to the last bit, and the counters
  `events` and `bound_clips` equal.

### Where a long run and its pieces still differ

- **A limit an event OPENS.** The long run is halted where the limit stood
  when the run began; its pieces go on (`Gate`: 300 admitted for 1000).
  ADR-126 decided it, `test_the_gate_shows_the_coarseness_of_one_clip_per_request`
  pins it as deliberate and the corpus records it. Left as it is; 4 of the
  700 runs above. Nothing is refused by it.
- **An event that itself leaves a part outside**, brought back inside by
  its signal before the run ends: the long run is judged at its end and
  stands; a piece that ends between is refused. 59 of the 700. As before.

### Texts that say otherwise now

Not changed, for the session: that the stops are read once per run and not
again between events is written in ADR-126, in `docs/architecture.md` (the
paragraph before "Nothing stops a clock"), in the studio's skills
`machinome-api` ("The clip is computed ONCE") and `machinome` ("A request
is the unit"); the viewer's spec says of the threshold that it is read
ONCE. The simulation spec's "The halt" does not say what an event inside
the run does to a stop.

## An event on the edge a run ended on is found by the run that leaves it (23 December 2026)

On the same bench, after the section above.

### Red

`strict_departure.py` on the engine as it was: 0 events of 1 in each of the
nine cases. The wheel stands at 0.5, where `ceil(-wheel - .5)` reads -1.
The engine asked for the far side of a surface a path starts on at the
next representable value only; `-wheel - .5` at the value next to 0.5 still
rounds to -1, so the surface was taken as already passed.

New machines, `tests/machine_project/edges.py`, and
`tests/test_machine_edges.py`, 8 tests: the nine cases; the event found
once, and once in each of three more goings and returns; two inputs that
leave the edge together, where the event lands in the clock; a run that
ends before the level has left the rounding of its edge; the switch of a
motor's rate; and the surface touched and not crossed (nine cases), crossed
by the next run, and stood on.

    pytest tests/test_machine_edges.py -q
    AssertionError: 0 != 1
    AssertionError: 0.0 != 100.0 within 9 places (100.0 difference)
    23 failed, 7 passed, 16 subtests passed     (the failed subtests counted)

The second is the fault where a motor's rate switches at the edge
(`10 * (wheel + .5 < 1)`): the switch was lost and the fan stood still for
the whole run, 0 degrees for 100. With two inputs, landed in the clock, the
event was lost in every case that began at 0 s.

**The page lost the same events.** `runtime/edges.test.ts` in the viewer's
suite, 38 tests on the same documents: 22 failed on the sources as they
were, the nine cases, four of the nine with two inputs, and the nine of
the motor.

### Built

`Committing._first_rising` and `_first_rising_joint` in
`machinome/simulation/executor.py`; `nextEvent` and `nextEventJoint` in the
viewer's `runtime/events.ts`, the same way. Where the next representable
value reads the branch the path starts in, the branch is read once more
further on, half way to the next crossing or at the path's end where there
is none. Another branch there is an event of this path, landed by the walk
every landing uses, from the start. The same branch is a surface already
passed, or one the run has not left yet, which the next run finds.

The added reading is made only where a value of the level beside the
surface reads a higher branch (`_may_leave`, `mayLeave`), which is told from
the surface and evaluates no level: a `floor` or a `>=` reads its highest
branch on the surface. No tolerance is added.

### Green

    strict_departure.py          1 event of 1, nine times
    pytest tests/test_machine_edges.py      8 passed, 38 subtests passed
    npx --no-install vitest run src/runtime/edges.test.ts      38 passed

`tests/test_machine_cost.py` at its records and the viewer's
`counters.test.ts` green: no recorded counter moved. In the scratchpad:

- 1,956 runs that end on a surface of a random straight level or leave it,
  one input or two: the events against how far the level's own branch rose.
  Before, 62 were wrong; now none, nor in 9,852 more;
- 5,912 runs of the machines of `edges.py` and of `Ceiling` on both
  engines: banks, events and statuses equal to the last bit, and the five
  counters compared equal.

### A record this moves: the corpus's `Ceiling`

One test is red in each suite, and the record was not changed:

    tests/test_machine_corpus.py  CorpusReplayTest.test_the_framework_reproduces_its_own_corpus
    AssertionError: 2 != 1 : Ceiling step 1 {'run': 1.0}
    src/runtime/machine-corpus.test.ts  "replays Ceiling": expected 2 to be 1

`Ceiling` counts at `ceil(crank / 360)` and starts at 0, on the edge: 0
there and 1 past it. Its step from 0 to 1 is at 8.94e-322, the first value
whose 360th part is not rounded to 0, hundreds of values past the start. It
is this same fault, which 1.4 above found, recorded and left for the
session. The run by 500 now commits two events, at 8.94e-322 and at
360.00000000000006, and the count ends at 2 for 1; by 1 and then by 499
also gives 2. No rule was found that gives the nine cases and leaves this
one out, short of a threshold on how small a step counts, which would be a
tolerance.

The generator, run into the scratchpad, changes `Ceiling` and nothing else:
one commit added and the count 2 for 1 in two places, SHA-256
`bbd1326b2a9effcdb974a23d6827a7729fbd87ca93aefabc7e39e98135f6c5e6`. Against
that file the framework's replay passes and so does the viewer's, but for
its pins: 411,724 bytes for 411,426, the digest, and 2,743 recorded numbers
for 2,740 in two places. To take it: `tools/generate_machine_corpus.py`, the copy
to the viewer's `src/machine-corpus.json`, and those pins in
`machine-corpus.test.ts`.

In the projects' sources (read, not run) `ceil` states an event in the Enigma,
whose law is kept clear of the half on purpose, and in the Lumiere of 1896,
which starts off its surface; the comparisons were not searched.

### Texts that say otherwise now

Not changed, for the session: the simulation spec, "A run solves its path
event by event", point 2, last sentence ("the far side asked for at the
next representable value the path reaches"), and the entry of
`workflow/warts.md` on `Ceiling`.

## A machine at rest costs a page nothing but its clock (23 December 2026)

On the same bench, after the two sections above. The page's runtime only.

### Measured

A frame at rest is one run of the frame's seconds with nothing on its way.
On the corpus's documents, in Node, the runtime alone, a run of 1/60 s
(medians of 21 series of 300, after 3,000 runs, on a host shared with
other work):

| machine | bounds | before | now |
| --- | --- | --- | --- |
| `Soroban` | 8 | 44.2 us | 0.26 us |
| `Calculator` | 3 | 15.0 us | 0.40 us |
| `Gate` | 2 | 12.7 us | 0.31 us |
| `Counter` | none | 4.0 us | 0.73 us |
| `Joint`, whose events read the time | none | 33 us | the same work |

And a whole frame of the mounted viewer (jsdom, three.js's renderer
replaced by one that draws nothing), `Soroban` with its bounds repeated in
the document to stand for a larger machine:

| bounds | before | now |
| --- | --- | --- |
| 8 | 70 us | 4.8 us |
| 40 | 260 us | 3.5 us |
| 160 | 884 us | 2.4 us |

884 us is what the Leibniz's builder measured on a page, 0.7 to 0.9 ms.
The projects themselves were not run.

**Where the time goes: the stops.** By V8's profiler, of the 812 us a run
takes with 160 bounds, 642 are in `levelReading`, which reads where each
bounded part stands and how far from its bound, and 124 in `judgedRun`,
which reads each again at the end. Three expressions a bound a run,
whatever moves: nothing did. The committing relations cost nothing at
rest, unless one reads the time. The time grows with the number of bounds,
whether or not anything is asked.

### Red

`runtime/rest.test.ts`, 62 tests on the corpus's 58 machines, counting
every expression the runtime evaluates:

    npx --no-install vitest run src/runtime/rest.test.ts
    Soroban: a frame moves the clock and evaluates nothing → expected 1536 to be +0
    Calculator: ... → expected 576 to be +0
    Tests  30 failed | 32 passed (62)

in 64 frames each, on every machine with a bound and no event on the time.

### Built

Six lines at the head of `runTo` (`runtime/machine.ts`): with no signal on
its way, none to list as ended since the last run, and no event level that
reads the clock, the run moves the clock, poses and answers an empty run.
A stop cannot read the clock, a document whose stop does being refused at
load, so each stands as the last run left it. The pose is made as before,
so a part a motor turns, which stands by the time, still moves.

What the tests show goes on, and why it is safe:

- the nine machines of the corpus whose events read the time, named in the
  test, evaluate in every frame, and `Joint` fires its beats at 0.5 and
  1 s with nothing asked;
- a signal on its way keeps the machine going until the frame it ends in,
  and the frame after it lists nothing and evaluates nothing;
- a signal ended between two runs is still listed `cancelled` by the next;
- the first frame after a signal, and the 39 after it, answer and evaluate
  exactly what they do on a machine that made one run in place of the
  frames at rest (`Gate`, its bound met on the way).

What it does not touch: a frame while anything is on its way reads every
bound, as before, and so does a machine whose events read the time. The
framework's `sim.run` reads them too with nothing on its way; it is called
once and not sixty times a second, and was left.

### Green

    npx --no-install vitest run src/runtime/rest.test.ts      62 passed
    counters.test.ts      green, every record as it was

## The suites after the three corrections of runs (23 December 2026)

On the bench `WTs/unified-model-runs`, with everything above in the tree:

    the simulation suite of the head of tasks.md
      1 failed, 1086 passed, 1601 subtests passed
    npx --no-install vitest run      (the widget's suite)
      1 failed, 2057 passed (2058)
    tsc --noEmit, and -p tsconfig.app.json      clean
    pytest tests      (the viewer's Python and browser tests, on the bundle
                       made again by currency.ensure_current())
      305 passed, 14 skipped, 285 subtests passed
    pytest tests      (the framework's whole suite, once)
      6 failed, 5248 passed, 35 skipped, 19194 subtests passed

The one failure of the first two is `Ceiling`, above. Of the six of the
last, it is one; three (`test_material_declaration.StepTest`) read
`tests/step_project/two_products.step`, which git ignores and
`test_step_node.py` writes later in the same run, so they fail the first
time in a checkout that never ran it (run again after: that file's 46
passed); two (`test_tutorial_counter`) build chapters 7 to 9 of the
tutorial, still written in the earlier form (`Time.running()`,
`Sim(..., dt=)`). None of the five is about a run's path or events; they
were not run on the engine before the change.

## Review of the three corrections of runs (23 December 2026)

By the session that ordered the work, on the builder's uncommitted tree on
the bench `WTs/unified-model-runs`.

**The corpus's `Ceiling` is taken.** `ceil(crank / 360)` is 0 at 0 and 1
past it, and a run by 500 ends at 2: the two events the engine now commits
are the right count, and the one event recorded before was the fault this
work corrects, which task 1.4 had found and left. Regenerated by me with
`tools/generate_machine_corpus.py`: 411,724 bytes, SHA-256 `bbd1326b…`, as
the builder's scratch copy; compared machine by machine with the file
before, `Ceiling` is the only one of the 58 that differs. Copied to the
viewer's `src/machine-corpus.json` byte for byte, and the pins of
`machine-corpus.test.ts` moved with it: the size, the digest
(`3a276cac…`), and 2,743 recorded numbers for 2,740 in two places.

**Run again by me**, the host's load between 2 and 6:

- the kept reproduction `strict_departure.py`: 1 event of 1 in its nine
  cases;
- `tests/test_machine_long_run.py`, `test_machine_edges.py`,
  `test_machine_cost.py`, `test_machine_corpus.py`: 113 passed, 676
  subtests;
- the simulation suite of the head of `tasks.md`: 1086 passed, 1602
  subtests, none failed;
- the viewer's `machine-corpus`, `edges`, `long-run`, `rest` and
  `counters` tests: 205 passed; its whole suite: 78 files, 2058 passed;
  both type checks clean.

**Not run again**: the Poleni's run of 54 s on the scratch copy, the
random comparisons of the two engines, the measures of a frame at rest,
the framework's whole suite, the viewer's Python and browser tests (run
after the two benches are joined).

**What a run now does, against what was decided before.** ADR-126 reads
every stop once, where the request starts, and tells a project that needs
more to split its request. With time running nobody splits a run: a page
runs frame by frame and a test runs to a late instant, and ruling 20 says a
run is never refused for being long. A stop that an event of the run moves
NEARER is therefore read again and halts the part in the same run; the
refusal that said to split is gone. A stop that an event moves AWAY is
still read where the run began (`Gate`, 300 for 1000), because ADR-126, a
test and the corpus hold it so and no project has met it; a page, which
runs in frames, already goes on through such a gate. That asymmetry is
left as a finding and is the pilot's to rule if a project meets it.

**Texts to bring in line when the change's documents are closed**, none
changed here: ADR-126 ("NOT recomputed between events", "splits the
request"); `docs/architecture.md`, the paragraph before "Nothing stops a
clock"; the studio's skills `machinome-api` ("The clip is computed ONCE")
and `machinome` ("A request is the unit"); the simulation spec, "A run
solves its path event by event", point 2, last sentence; the viewer's spec,
"threshold ONCE"; the entry on `Ceiling` in `workflow/warts.md`.

**Before the branch is taken into `unified-model`**: the projects already
moved are run on it (an event on an edge a machine starts on now fires as
the machine leaves it, which a project's law may never have met), and the
Curta's cost is read again.

## The projects already moved, on the corrections joined (23 December 2026)

By the session that ordered the work. The corrections of runs (`c7566be3`)
and the viewer's evaluation without copies (`1cfe1461`, from the bench
`WTs/unified-model-speed`) are joined on this branch at `c22e9685`; the
bundle made again by `currency.ensure_current()`, 719,649 bytes. The
widget's whole suite on the joined tree: 79 files, 2072 passed; both type
checks clean.

**The projects' own tests**, each from a copy of its committed tree in the
scratchpad (`git archive`), on this bench's interpreter, one at a time, the
host's load between 5 and 40:

| | Result | As on `c1a9de02` |
| --- | --- | --- |
| the Leibniz (`calculators-reconstruction` `b304f09`) | 44 passed | 44 |
| the Braun | 51 passed | 51 |
| the abacus, `machinome test abacus/abacus.py --mesh --volume-epsilon 0.000001 --no-verdict-store` | 32 passed | 32, run beside it |
| Moxon's press (`printing-presses-reconstruction` `b57ad14`) | 10 passed | 10 |
| the New Series press | 12 passed | 12 |
| the Pilot press | 36 passed | 36 |

**The Curta's cost** (`_build-scratch/m2.py` of its worktree at `6f5b797`):
requests 243, events 238, poses 243, relations examined 76,320, next-event
calls 57,357, level evaluations 173,533, engine commits 242, commits 238,
registers 1946 and 2: all as recorded. Two counters rise, as the builder
foresaw: bound clips 5,760 for 5,526 and bound evaluations 11,924 for
11,456, the stops read again after an event that changes a state they
read. That is 234 more readings in 238 events, 4 % of the bound
evaluations and nothing of the 173,533 level evaluations. Taken: it is
what the correction costs, and the Curta's record of these two counters is
now these numbers.

**The pages**, each a copy of the export served to the pilot with this
bench's bundle in place of its own, by the project's own check, one at a
time, the load between 11 and 23:

| | Result |
| --- | --- |
| the Braun, `scripts/check_app.py` | status 0, 48 s |
| the Leibniz, `scripts/check_browser.py` | status 0, 72 s |
| the calculators' `scripts/check_animation_speed.py`, `braun` and `leibniz` | both passed, 59 s |
| Moxon's press, `scripts/check_browser.py` | status 0, 337 s |
| the New Series press, `scripts/browser.py` with the longer click limit | status 0, 301 s |
| the Pilot press, `scripts/check_app.py` whole | status 0, 935 s, where the same check took 1,165 s on the bundle before |

Not run: the Curta's tests, the Enigma (it holds a copy of the framework of
its own, at `374fa78e`), the projects other sessions moved (the water
works, the lathe, the sewing machine, the Engenho), the frames' script
time on a page by my own hand.

## A limit that comes to stand exactly where the part is (24 December 2026)

Found by the move of the Thomas arithmometer to the one model (the
framework's log on its main checkout, "A limit that comes to stand where
the part already is"). Work done on the bench `WTs/unified-model-runs`
from `bc065e24`; load averages are named beside the runs.

**The machine** (`tests/machine_project/on_the_spot.py`): a crank turns a
wheel, and a choice sets how far the wheel may turn. Short of 1 there is
no limit; from 1 on the limit stands `360 * (choice - 1)` degrees from the
wheel's rest. Where the choice passes 1 the limit comes to stand on the
wheel itself and goes on past it: nothing is past its limit at any choice.
Beside it a wheel limited by a gauge two inputs place (`LimitedByTwo`), one
whose limit is opened by a product (`LimitedByProduct`, degree two), and
one whose limit closes again over a thousandth of the choice's way, a stop
further on (`Gated`).

**Red**, on the engine of `bc065e24` (`tests/test_machine_on_the_spot.py`,
load about 60): 235 failures counted with their subtests, 1640 subtests
passed, in the two ways the finding names: 184 `LandingInvariantError`
("the level was crossed on this request and no value of 'choice' within
reach of the crossing's own arithmetic reads the satisfied side") and 51
signals that ended `blocked` for `completed`. By test: every signal past it
45 of 300, back over it 4, sent from one to five roundings short of it 50
of 50, two signals together 46, a product 42, in frames 4 of 24 and 8, a
frame that ends a rounding short of it 1 of 1, no duration 7, and a stop
further on 36 hidden behind the error. The two tests beside the spot, the
limit before the part and beyond it, were green and stay so.

The diagnosis kept with the finding reads the beginning of a stretch. The
same fault was found in two more places. A signal sent BACK over 1 raises
too (7 of 300 from 2.7), where a stretch ends at the jump and not where it
begins. And a signal that starts a few roundings short of the jump ends
`blocked` with nothing admitted, 50 of 50, whatever its end: a cut within
`_CROSSING_TOLERANCE` of the path's start is no cut, so the whole path is
one stretch read with the far side's branches. A page meets that one
whenever a frame ends there.

**Built.** `Bounded.clip` and `Bounded.clip_joint` took the place where a
stretch is solved to be above its threshold as a crossing, and then walked
for the last value inside it, with no end to the walk in the direction the
part was going. They now take from `_above` and `_above_joint` (which were
`_crossed` and `_crossed_joint`) the PART of the stretch that is solved to
be above, where it begins and where it ends, and ask the same walk for the
last value inside the limit up to that end (`_last_inside`). Where no value
of that part is past the limit there is nothing to stop at, and the path
goes on to the next stretch. Where the part ends is one division more, on
a straight stretch that begins above and comes back
(`_back_inside`), and one square root more on a level of degree two. No
tolerance is added and none is read: `far_side_of` is untouched, and
whether a value is inside its limit is decided by evaluating the level
there, as ADR-126 and ADR-128 have it.

**Why this is right at the edge.** A path is cut at the jumps of the level,
and between two cuts every jump is held at the branch read in the middle of
the piece, so what is read on a piece is a straight line (or one of degree
two) that is the level itself wherever the jumps truly stand as they are
held. That is everywhere on the piece but at its two edges, because a cut
is a solved fraction: it is the jump rounded, and may lie a rounding on the
other side of it. There the line is read at a place the branches do not
belong to, and with a slope of 360 it reads a few times 1e-14 past a limit
the part is exactly on. So a reading above the threshold at an edge proves
nothing by itself; it says where to look. What decides is the level
evaluated at numbers the input can stand at, with every jump read where it
is. The line being straight, the part of it above the threshold is one
interval, from the edge to where the line comes back, and past that place
the line stays inside to the end of the stretch. If the first number of
that interval at which the machine can stand is inside, and the last is,
then nothing the machine can reach there is past its limit, and the limit
is on the part at that edge and not before it. If a number of that interval
is past the limit, the part truly is, and the landing is the last number
before it, which is what the engine did and still does: where the limit
comes to stand before the part by as little as 1e-9 every value past the
jump is past it, and the signal stops at the last number short of 1.

**Green** (load 40 to 63): `test_machine_on_the_spot.py`, with
`test_machine_bounds.py`, `test_machine_cost.py` and
`test_machine_corpus.py`: 172 passed, 2626 subtests. The reproduction the
assignment names prints 300 completed of 300, for 255. In frames of 1/60 s
and of random lengths between 4 and 250 ms every signal ends as in one run:
on the spot and beyond it completed, 1e-9 and 0.5 before it `blocked` at
the last number short of 1 (100 ends each).

**Beyond the tests**, by scripts of the scratch folder, load 10 to 45:

- *Against exact fractions.* Random limits of one to four stretches, each
  beginning or ending on the part, 1e-6 or 0.5 to either side of it; one
  input or the sum of two; one run or random frames; from rest, or from a
  number or a few beside a jump; about 0 and about 36,000. Where the
  signal must stop was worked out in exact fractions, and compared within
  1e-9. 37,738 signals judged: the corrected engine stops every one where it must and no other.
  The engine of `bc065e24`, on the same signals, raised 699 times, ended
  359 short of where they must end, and let one through its limit.
- *No signal stopped where nothing is past its limit.* The small machine
  with one input, a sum, a difference and a product, at six places of the
  jump and five slopes, starting anywhere or up to four numbers from the
  jump, in one run, a page's frames and random ones: 4,800 of 4,800
  completed. Before: 44 raised and 221 ended `blocked`.
- *Nothing else moves.* Random machines whose limits are straight, kinked,
  jumped and of degree two, several signals at once, on the engine before
  and after: 2,353 of 2,353 record the same to the bit over 69,765 steps,
  937 of them runs that met a stop, with the same 51,687 bound clips.

**The cost.** Every counter of `tests/test_machine_cost.py` stands as
recorded. Where a run begins or passes within a rounding of an edge at
which the limit is read past, the engine now evaluates the level there
instead of answering from the edge: 27 evaluations more in 140,623 over
those 2,353 machines, in 7 of them, one square root more in an eighth, and
up to about 70 evaluations for one such place, where the walk starts from
zero.

**What stays as it was**, met on the way and not corrected here:

- *A limit whose own arithmetic reads past the part.* Written
  `k * (c - p)`, `k * c - k * p` or in steps of 360/10, a limit that jumps
  to the part at a tenth stops nothing at 300 of 300 places. Written with
  its constant rounded by hand (`k * c - 20.4`), it evaluates about 1e-14
  before the part at the jump itself at some places, and the signal is
  `blocked` there, before (54 of 300) and after. So are 77 of 2,700 whose
  jump is itself a multiple, a floor or a quotient at tenths. At those
  numbers the level, evaluated, IS past its limit, and that is what decides;
  letting them through needs a width below which past is not past, a
  tolerance this change does not have and the pilot's to rule.
- *A signal sent exactly to the jump* where the limit comes to stand
  BEFORE the part, or to within 1e-12 of its way past it, is refused with
  `JointRangeError` where one sent further is `blocked` short of the jump:
  the cut is within `_CROSSING_TOLERANCE` of the path's end and is no cut,
  and the judgement of the run's end finds the part past its limit. In
  frames too, at the frame that ends there. Nothing reached is wrong, but
  the machine refuses where it should stop.

## The page meets the same limit the same way (24 December 2026)

The viewer's runtime reads its stops in `src/runtime/bounds.ts` by the same
arithmetic, and had the same fault: on the ends of the reproduction it
raised for the same 45 of 300. Four machines join the corpus, so that both
engines are held to them: `OnTheSpot`, `LimitedByTwo`, `LimitedByProduct`
and `Gated`, each sent to round places at which the engine of `bc065e24`
raised (1.27; 1.1 and 0.6; 1.9 and 8; 2.37), and `OnTheSpot` also out and
back, and through a run that ends at the last number short of 1. The tool
refuses a corpus without them by three features of its own: a limit on the
spot read past at its jump, for one signal and for two, and a stop beyond
one.

**Red** (load 15), the page's runtime as it was, the new corpus in place:
`on-the-spot.test.ts` 7 of 9 failed, with the same two messages, the two
tests beside the spot green; `machine-corpus.test.ts` 9 failed, the replay
of each new machine and the five pins of the corpus's size. Counted over
the many ends by a script: past it 37 of 300, back over it 5 of 300, from
one to five roundings short of it 50 of 50 `blocked`, two signals together
58 of 300, a product 33, a stop further on hidden 36 times of 300.

**Built.** `clip` and `clipJoint` as the framework's: `aboveOn` and
`aboveJoint` (which were `crossedOn` and `crossedJoint`) give the parts of
a stretch solved to be above, `lastInside` asks `farSideOf` for the last
value inside up to the part's end, and the path goes on where there is
nothing to stop at. **Green**: the same script counts none left.

**The numbers that moved**, all of them because the corpus gained four
machines; each of its 58 others is unchanged:

| Pin | Was | Is |
| --- | --- | --- |
| `machine-corpus.test.ts`: bytes | 411,724 | 433,613 |
| its digest | `3a276cac...` | `96997031...` |
| machines | 58 | 62 |
| steps (two places) | 302 | 321 |
| recorded numbers (two places) | 2,743 | 2,836 |
| `document.test.ts`: bounds checked against the clock | 61 | 65 |

In the framework's `test_machine_corpus.py` two tests that take away every
machine carrying a feature name the new ones too: `LimitedByTwo` and
`LimitedByProduct` where two signals move together, `LimitedByProduct`
where a level is of degree two. No counter of `counters.test.ts` or
`test_machine_cost.py` moved. The bundle was made again by
`currency.ensure_current()`: 719,986 bytes for 719,649.

**The two engines held to each other** on random machines, by the
documents the framework publishes and what its engine records: 2,281 of
2,282 the same to the bit over 59,395 steps and 1,365 stops (2,229 with the
page's runtime as it was). The one left differs before and after alike, and
in a refusal only: a signal of no duration that two rules refuse is refused
for its range by the framework (`JointRangeError`) and for its duration by
the page (`ValueError`). A run costs what it did: 12 microseconds on the
page and 232 in Python, before and after.

**Suites** (one at a time):

- the simulation suite of the head of `tasks.md`: 1100 passed, 3519
  subtests, none failed, 58 s, load 15 (1086 and 1602 before: 11 tests of
  the new file and 3 of the corpus);
- the widget's whole suite: 80 files, 2093 passed, 44 s, load 14 to 20 (79
  and 2072 before: 9 of the new file, and 4 each of the replay, `rest` and
  `flat-pass-parity`, which go through the corpus machine by machine);
- both type checks clean.

Not run: the framework's whole suite, the viewer's Python and browser
tests, any project, and the Thomas in particular.

**Texts that name what was renamed**, none changed here: tasks 3.18 and
3.19 of this change and 4.22 of the viewer's write `_crossed` and
`_crossed_joint`, which are now `_above` and `_above_joint`.

## What a frame the machine refuses leaves (24 December 2026)

Read in the viewer's sources of this bench
(`packages/machinome-viewer/machinome/viewer/web/widget/`), not run on a
page; nothing built.

The frame's run throws before anything of it is written
(`src/runtime/machine.ts:1270` to 1276), so the bank, the pose and the clock
stand where the frame began and the signal stays on its way, neither ended
nor listed, and the promise the page holds for it settles only when a later
run ends it, another signal takes its input, its player stops it, or the
machine is restored or reset (`src/viewer.ts:701` and 687). The viewer stops
the machine's time and keeps the message for its own panel
(`src/viewer.ts:1446` to 1450), and a model's own app is told nothing:
`useMachine()` goes on answering the last bank (`app/index.tsx:72` and 84),
`usePlayer()` goes on saying the instruction plays (`app/index.tsx:257`), and
no member of the handle says that time stopped or why. What an app can do is
infer it, from a `time` that no longer moves or by calling
`machine().run(seconds)`, which is refused while time runs
(`src/viewer.ts:2156`) and otherwise makes the run and throws the machine's
message, and then restore or reset and call `machine().run()`, because only
the framework's panel starts time again by itself after a reset
(`resumeAfterRefusal`, `src/viewer.ts:1523`, against the handle's `reset` at
2179).

**Run again by the session that ordered the correction** (24 December
2026, the builder's tree before its commit, load 10 to 18, one run at a
time): the workspace's reproduction, 300 completed of 300 where the engine
of `bc065e24` gave 255 and 45 `LandingInvariantError` to the same session;
`test_machine_on_the_spot.py` with the bounds, the cost and the corpus, 175
passed and 2669 subtests in 24 s; the simulation suite of the head of
`tasks.md`, 1100 passed and 3519 subtests in 52 s; the widget's whole
suite, 80 files and 2093 tests in 41 s; both type checks clean. Not run by
it: the builder's scripts against exact fractions and against the engine
before, and the framework's whole suite. The two things this change leaves
as they were (a limit whose own arithmetic reads past the part, and a
signal sent exactly to a jump where the limit stands before the part) are
in the framework's log of findings on its main.

## A motor that stands still draws nothing (24 December 2026)

On the bench `WTs/unified-model-runs`, from `369e7644`. Task 1 of five:
the machine that shows it, and the correction in the page's runtime.

### Measured

A page redrew in every frame if its machine had a motor whose part
something reads, at any rate, 0 included. Two places decided it. The pose
hook in `viewer.ts` compared the bank before and after a frame, found the
clock changed, and asked the tree whether anything reads the clock; a
motor's part does, through `carried + (time - since) * rate`. And `runTo`
looked for events whenever some event's level names the clock, which every
event on a motor's part does.

### Red

`Flywheel` (new in `tests/machine_project/motors.py`): `speed` drives
`wheel.turn` at `rate=1`, its default 0, beside a `frame` nothing moves.
`OneTurnClutch`: a press of the pedal starts the shaft, and its own whole
turn stops it. In `draw-on-change.test.ts`, section N1, on the code as it
was:

| | draws | tree updates | questions to the tree | placements |
| --- | --- | --- | --- | --- |
| `Flywheel`, 30 frames at rate 0 | 30 | 30 | 60 | 30 |
| `Flywheel`, 200 frames after it stopped | 200 | 200 | 400 | 200 |
| `OneTurnClutch`, 20 frames at rest | 20 | 20 | not counted | not counted |

### Built

- `runtime/machine.ts`: the runtime itself says which ids moved, and hands
  them to the pose hook with the bank (`movedTo`, `turning`); it looks for
  events only while the clock can move one's level (`clockMoves`).
- `runtime/document.ts`: two flags read once at load, for a document whose
  event, placement or colour reads the clock itself.
- `viewer.ts`: a frame in which nothing moved ends there, with no question
  to the tree. The copy of the bank it made in every frame is gone.

**Why it is right.** What cannot have moved is decided from the bank and
from each motor's captured rate, never from the parts. Every value that
differs between the two banks is named, except the clock and the instants
the motors were captured at, because those two move a part only while its
motor turns. A motor turns if the rate it was captured with is not 0, or
if a signal with some way to go is on an input its rate reads; it is then
named by its own instant, which everything that reads its part reads. This
is enough because the rate is captured again wherever its course changes:
where a signal on an input it reads starts, arrives or is halted, where an
event writes a state it reads, where it switches. So with no such signal on
its way the rate kept is the rate now, and a rate of 0 carries nothing. A
rate that an event or an input changes in the middle of a frame is still
seen: if the motor is turning when the frame ends it is named as turning,
and if it turned and stopped inside the frame, what it carried differs, or
its captured rate does, or its part stands where it stood.

A document written by hand may read the clock itself in an event, a
placement or a colour. The framework publishes none (held over the corpus,
and none was found in 15 exported documents of the projects that have a
motor), but the loader admits it, and such a document goes on as before. My
first rule lost an event of `joint.test.ts` this way; the flags came from
that, each with a red test.

### Green

Every number of the table above is 0. With a speed, the wheel is drawn in
every frame and only the wheel is placed; back at 0 it stands where it
stopped to the last digit. New tests:

- `draw-on-change.test.ts` N1: four on the two machines, two on a document
  that reads the clock itself;
- `runtime/moved.test.ts`, 7: over the whole corpus, its runs whole and in
  frames of 1/64 s, every expression of the picture that changed has an id
  named. Taking out the naming of a turning motor fails 5 of the tests, and
  ignoring the signal on its way fails 1;
- `figure.test.ts`, 2: a figure beside a stopped motor is drawn in the 3
  frames that bend it (23 as it was), and an arm that follows a motor's
  part is bent while it turns and left while it stands.

## Of two motors, only what the turning one carries is placed (24 December 2026)

Task 2. `TwoMotors`: a drum and the pinion that follows it by a law, and a
fan, each motor with its own switch, beside a frame nothing moves. Placements
in 10 frames, `draw-on-change.test.ts` N2:

| motors on | as it was | now |
| --- | --- | --- |
| none | drum, pinion, fan 10 each; 10 draws | none; 0 draws |
| the drum's | not counted | drum 10, pinion 10 |
| both | not counted | drum, pinion, fan 10 each |
| the fan's | not counted | fan 10 |

Nothing more was built for it: each motor is named by its own memory.

## The same in Python, and the corpus (24 December 2026)

Task 3. Ten runs at rest with every motor stopped, by the engine's
counters:

| machine | `relations_examined` | `next_event_calls` | `level_evaluations` | `solves` |
| --- | --- | --- | --- | --- |
| `Flywheel`, `TwoMotors`, `SwitchMotor` | 0 | 0 | 0 | 0 |
| `OneTurnClutch` | 20 | 10 | 50 | 10 |
| `FastMotor` | 10 | 10 | 50 | 10 |
| `MarbleCrank` | 20 | 10 | 50 | 10 |
| `Engine` | 20 | 20 | 80 | 20 |
| `ReversibleEngine` | 20 | 20 | 100 | 20 |

Now all 0. `_next_events` returned early only where no level reads the
clock; it now asks whether a motor whose part some level reads turns
(`_turning`, the page's rule). `Train` and `Cam`, whose motors turn, count
what they did. The page's runtime evaluated 320 to 640 expressions in 64
frames at rest on the same machines, and now none.

**What still happens at rest.** Python poses the tree once a run, motor or
not, and the page's runtime counts one `poses` a run, the bank handed over
once. Both are the recorded numbers and were left. On a page that pose
places nothing.

**The corpus** gained `Flywheel`, `TwoMotors` and `OneTurnClutch`, and its
generator three required features. Regenerated by its tool and copied to
the viewer. The records of the 62 other machines are unchanged, compared
one by one. The numbers that moved, all because of the three:

| Pin | Was | Is |
| --- | --- | --- |
| `machine-corpus.test.ts`: bytes | 433,613 | 462,345 |
| its digest | `5de3093a...` | `ad1f3783...` |
| machines | 62 | 65 |
| steps (two places) | 321 | 354 |
| recorded numbers (two places) | 2,836 | 3,124 |

No recorded counter of `test_machine_cost.py` or `counters.test.ts` moved.
New tests: `StandingMotorTest` (4) in the first, 8 in the second, 4 in
`test_machine_corpus.py`.

**Rewritten to the new rule.** `rest.test.ts` listed `MarbleCrank`,
`FastMotor` and `ReversibleEngine` among the machines that evaluate in every
frame at rest. Their motors start stopped, so they now evaluate nothing and
left the list; the test is now "goes on: its events read a turning part".
Two tests were added for a motor that stops. Three tests of
`test_machine_corpus.py` that take away every machine carrying a feature
name the new ones too.

## A frame at rest asks nothing of any part (24 December 2026)

Task 4. A machine of 4,403 parts made in the test, ten frames at rest,
`draw-on-change.test.ts` N3, counting every method of every part:

| | as it was | now |
| --- | --- | --- |
| no motor: `reads` | 44,030 | 0 |
| a stopped motor that an event and 800 parts read: `needsUpdate`, `prepareTransforms`, `updateShapes` | 44,030 each | 0 |

It could be nothing, and is: the runtime already knows that nothing moved.
When the motor starts, 801 parts are placed in a frame.

One frame at rest of the mounted viewer (jsdom, three.js's renderer
replaced by one that draws nothing), the median of 1,500, load 34 to 36.
The test was a temporary one. The press and the car are the exported
documents their projects already had, read only, the press's declaring
version 17 and read as 18; the page's own drawing is not in the time.

| machine | parts | as it was | now |
| --- | --- | --- | --- |
| made in the test, no motor | 4,403 | 0.299 ms | 0.002 ms |
| made in the test, a stopped motor | 4,403 | 12.7 ms, 801 placed | 0.004 ms |
| the New Series press, 3 motors stopped | 175 | 1.16 ms, 37 placed | 0.006 ms |
| the car's small export, 11 motors stopped | 1,373 | 2.36 ms, 13 placed | 0.020 ms |

What is left grows with the values in the bank (57 on the press, 169 on the
car), not with the parts: the bank is copied and compared once. With time
stopped a frame takes 0.001 to 0.002 ms.

On the same two documents every input was sent through its range (27
signals and 261), and each expression that changed had an id named: 5,961
changes on the press with its 3 motors turned, 10,483 on the car with 10 of
its 11.

**Not touched:** while any motor turns, or a signal is on its way, every
part is still asked in every frame, as before.

## The bundle, and the two engines against what they were (24 December 2026)

Task 5. Made again by `currency.ensure_current()`: 735,568 bytes for
734,447, MD5 `67b6f85b...`. Nothing was installed.

Two comparisons by temporary scripts, kept out of the tree, since a
correction that skips work can only be wrong by skipping too much:

- **Python**: 13 machines with a motor, 60 random scripts each, against the
  same engine made to look for every event whether or not the motor turns:
  780 scripts, 8,568 runs, 4,390 commits and 735 refusals, the same records
  and the same bank to the bit, with 7,126 fewer relations examined.
- **The page's runtime**: the 65 machines of the corpus and the 16 of
  `rate-fixtures.json`, 40 random scripts each, against the runtime of
  `369e7644`: 3,240 scripts, 19,110 runs, 7,646,376 commits and 4,227
  refusals, every run, message and snapshot equal. The script went through
  to its last line, but over the 500 s the test runner had been given, so
  the runner itself marked it failed for its time.

**Suites**, one at a time, on the tree as it is left:

- the simulation suite of the head of `tasks.md`: 1108 passed, 3589
  subtests, none failed, 82 s, load 44 to 39, 4.7 GB free;
- the widget's whole suite: 82 files, 2197 passed, 63 s, load 42 to 45, 3.1
  GB free; the first run of it had 3 failures, all mine and corrected (a
  flag named with a word this change removed, `names.test.ts`, and a
  colour's condition read before it was known to be text, `color.test.ts`
  and `look.test.ts`);
- both type checks clean;
- the viewer's Python and browser tests on the new bundle: 1 failed, 314
  passed, 14 skipped, 310 subtests, 560 s, load 43 falling to 24.

The one failure is a time and not a count: `test_calculator_document.py`,
`test_the_machine_cranks_carries_clears_and_is_held_by_its_stops`, whose
whole pose took 17.4 ms at best where it allows 16. By itself at load 21 it
passes, 2.0 to 4.1 ms over six runs, and 2.2 to 6.4 over three on a bundle
of the three sources as they were at `369e7644`; so the load, not this
correction. That suite was not run whole again.

Not run: the framework's whole suite, and any project's tests or page.

## The motors at rest, reviewed by the session that ordered the work (24 December 2026)

On the builder's tree as committed (`3119d99b`, on `369e7644`), bench `unified-model-runs`, one process at a time.

| Run again | Result | Seconds, load |
| --- | --- | --- |
| `tests/test_machine_cost.py` and `tests/test_machine_corpus.py` | 101 passed, 708 subtests (93 before the three machines joined) | 20, 13 |
| The six widget files the change touches (`draw-on-change`, `runtime/moved`, `runtime/rest`, `figure`, `runtime/counters`, `runtime/machine-corpus`) | 319 passed | 37, 11 |
| `tsc --noEmit` in the widget | clean | 3 |
| The viewer's `test_the_machine_cranks_carries_clears_and_is_held_by_its_stops`, which the builder saw fail once on its limit of 16 ms inside the whole suite at a load of 43 | passed alone | 4, 15 |
| The bundle | 735,568 bytes, current | |

**On real pages**, each exported with this bench into a scratch folder and served beside the export the pilot has, the drawing calls to WebGL counted over three stretches of six seconds at rest in a headless browser (the count is the evidence; the frames are what a browser without a graphics card managed):

| Page | Viewer before | Corrected |
| --- | --- | --- |
| The New Series press with its treadle and flywheel (branch `treadle-drive`), three motors, all stopped | 151 drawing calls in every frame; 40 to 45 frames in six seconds | 0 calls; 361 frames |
| The Poleni | 0 calls; 361 frames | 0 calls; 361 frames |
| The Adams press, as served | 0 calls; 361 frames | not exported again |

Then the pages' own whole checks on the corrected viewer: the treadle press's `scripts/browser.py` (the treadle pressed, the wheel turning and coming to rest, the ink, the three widths), status 0 in 659 s at a load of 20 to 53; the Poleni's `scripts/browser_check.py`, status 0 in 123 s, ending at 999,880. (The Poleni's first run failed on my own link: its check refuses a file reached through a link out of the export's folder. With the export copied in place it passes.)

Read: `runtime/machine.ts`, `runtime/document.ts`, `viewer.ts` and `simulation/executor.py`, whole. In Python a relation reads the clock only through the part of a motor (a source is a declared driver or state, `_through_motors`), so "no relation reads a motor that turns" examines exactly what "no relation reads the clock" did, less the pieces in which every such motor stands still. Nothing a developer writes changes: the second argument of `pose` and the two flags of a loaded machine are the runtime's own.

Not run again: the simulation suite whole (the builder: 1,108 passed), the widget suite whole (2,197), the viewer's Python and browser suite whole (314 passed and the one above), the random scripts against the engines as they were (780 and 3,240, no difference), the framework's whole suite, the car.

## Two events of different names at one place (24 December 2026)

From the 1К62 lathe (`soviet-reconstruction`, its half-nut), on the bench
`lathe-warts`, from `a7bb6561`. A lever past 0.024 lets the nut fall, and at
0.024 itself nothing is left to fall, so a second event comes at the same
place. Closing the lever to 0.05 or 0.1 in half a second, or to 1 in 0.3,
raised `TooManyEvents`; at other speeds it worked. The project had put the
two places 1e-6 apart.

**The cause.** The first event is landed in the lever, exactly, at
0.024000000000000004. The second reads the lever and what a motor has
carried, and is landed in the clock; the lever was then put at the fraction
of its way that instant is, which rounds to 0.024 or 0.023999999999999945,
behind the first landing. It crossed the first event's surface again, and so
on without end. The page's runtime did the same.

**The correction.** A name put at a fraction of the whole piece is held
between where the run stands and the piece's end (`_onward` in
`simulation/executor.py`, `onward` in the page's `runtime/path.ts`), at a
landing, at an instant, and where the walk to a landing in the clock reads
the line up to the piece's end; beyond the end the walk still reads the line
on. No tolerance is added and nothing a developer writes changes.

**Red.** `tests/test_machine_onward.py` on the new machine `HalfNut`
(`tests/machine_project/crest.py`): of 160 closings, four targets at forty
speeds, five raised `TooManyEvents`; all settle now, with two commits each.

**The corpus** gains `HalfNut` and the feature "an event landed in the clock
at the place of one landed in an input": 66 machines, 359 steps, 471,017
bytes, MD5 `35505022...`. The 65 machines before it are unchanged to the
byte of their records. With the correction taken out, both of the new
machine's runs are recorded refused.

## Controls on parts posed by more than a multiple of one input (24 December 2026)

`tests/machine_project/controls.py` gains `Linkage`, exported by
`tools/generate_control_fixtures.py` as the viewer's fixture `linkage`: a
lever of a curved law that rests turned, a table two inputs move, the one
with a control an integer with a scale, a latch a state moves and a wheel a
motor turns. The export published such controls already
(`tests/test_controls.py` now says so); what refused them was the page. The
other five fixtures, made again, differ from the committed ones in `mtime`
and the source's revision alone, and are left as they were.

## A machine's identity is made when it is asked (24 December 2026)

From the same lathe. The identity is a digest of a listing with every law
written out as text, 5,210 expressions of that machine, and it was made each
time a `Sim` was, though only a snapshot restored
into another `Sim`, an export and somebody reading `sim.identity` need it.
It is made at the first of those now, and once; a snapshot asks its machine
for it, and one restored into the simulation it was taken from asks nobody.

Building the lathe's `Sim`: 16.3 s of processor time before, 4.8 s now, and
10.7 s at the first reading of the identity, which is the same 64 digits.
The identity of every machine of the corpus is unchanged: the file made
again is the same to the byte.

**Red**, `tests/test_machine_identity.py`: a machine built, signalled, run,
reset and restored wrote the listing once; it writes none now. A snapshot is
pickled with its identity and without its machine.

## The suites (24 December 2026)

The host's load was between 32 and 50, other sessions at work beside.

- **The framework's whole suite**, in three parts on copies of the worktree,
  before the identity was moved: what failed there failed for the copy (its
  path, no git repository, a STEP file another part's tests write) and
  passes in the worktree, but for the guards of the corpus, which now name
  `HalfNut`, and the tutorial's two (known, task 6.1).
- **The simulation suite** of the head of `tasks.md`, with the identity and
  export tests, on the tree as it is left: 1216 passed, 3816 subtests, none
  failed.
- **The lathe's own tests**, on a copy of the project at `618baeb`: 151
  passed; one, the inventory, failed for the sources left out of the copy
  and passes with them. Its lever and page tests were run again on the tree
  as it is left: 40 passed.

## An event reads where a part stands (24 December 2026)

From the 1К62 lathe (`workflow/warts.md`, "An event cannot read a driven
joint"). Presented to the pilot in prose and ratified the same day: a joint
coordinate is a source of `commits` whatever places the part, spelled as a
motor's part already was; no new name; a part whose place curves is refused
where an event is located on it.

A source that is such a part is composed over the bank by the chains a stop
is compiled with (`_Chains`), a motor's part ending a chain as itself, and
put in its place in the event's level; the law a relation writes by reads the
same place, so there it may curve. The document says nothing new: a published
event names what the place is reckoned from, and its version stays 18. No
model compiled before is compiled differently: the 66 machines of the corpus
are the same to the byte, identities included. Four join it, 70 machines and
375 steps: `Carriage`, `Geared`, `GearTrain` and `Backlash`; the page replays
them to the digit with no change to its code.

**Red**, `tests/test_machine_placed.py`: every machine of
`tests/machine_project/placed.py` was refused in its class body.

**Who it serves.** Not the four events at the ends of the lathe's ways, for
which it was asked: tried on a copy, the carriage's place curves as the
gear-change drum moves (`drum_pull`; the gears turn a little as they slide
into mesh), which the project's shorter law leaves out on purpose, and the
event is refused, naming the drum. The Podolsk 2-М sewing machine
(`soviet-reconstruction`, branch `podolsk-2m`) writes two laws twice, the
arm shaft's in the event of the needle and the winder's in the event of the
full bobbin. On a copy with both events reading `turn` instead, sewn by hand
and by motor with the lever, the stitch height and the clutch moved, and a
bobbin wound full: 1,894 events and the final state, the same to the last
digit as the machine as it is, and no slower (131 s against 135). Neither
project was changed.

## A document says where each joint stands (24 December 2026)

From the 1К62 lathe, the Vandercook press, the Lumière camera and the car,
whose pages work out again, in TypeScript, laws the models already state in
Python, because a page had no way to ask where a part stands
(`machinome-viewer/workflow/warts.md`, "A page cannot read where a motor's
part stands"). Presented to the pilot in prose and ratified the same day: in
the page, `machine().place(name)` and `usePlace(name)`; in the document, the
key `places`; the model writes nothing.

`part_places` reads each joint's composed expression where the tree is
already bound for publication, a motor's travel and a play's follower among
them, so a place is the very expression the part is drawn by. They are
written with the names the `bindings` table holds already; what only they
share is named at its end, so no other byte of a document changes. The
version stays 18: a document without the key is read as before.

**Red**, `tests/test_part_places.py`: no document had the key. The corpus
records where the engine holds every joint after every step, 785 places over
70 machines and 375 steps; everything else in it is the same to the byte.
The five pinned documents of `tests/machine_documents/` differ by the key
alone.

**What it costs.** The lathe, 589 joints: 36 KB of 2.4 MB, 5.6 KB of 223 KB
compressed, no name added to its table.

**A joint drawn elsewhere.** One place of the 785 is not the engine's: the
carriage of the fixture `Geared`, whose law takes the remainder of a negative
crank. The simulation poses it by Python's remainder and the document
publishes the truncated one, which is the finding held for the pilot in
`workflow/warts.md`, "The framework's two meanings of `%`". The page answers
where it draws the part. The exception is named in the page's test, which
holds it to be the only one.

## A part placed again where it stood is not drawn again (24 December 2026)

On the bench `WTs/unified-model-runs`, from `a7bb6561`. From the Pobeda
car's record, "The smallest page, and its frame (9.6)": its engine idling
in neutral, five of 1,373 nodes placed again in every frame where they
stood, and the whole picture drawn for them. Everything here is the
page's: `tree.ts`, one argument in `flexible.ts`, a comment in
`picture.ts`.

### The smallest machine (task 1), red

`Neutral`, exported once by the framework into the viewer's
`tests/fixtures/neutral/`, its source in the README there: `engine` turns
`shaft` at 77.7 degrees a second from the load, `wheel` follows the shaft
times the factor `gear` sets, which is 0, and nothing moves `frame`.
`draw-on-change.test.ts`, section N4, on the code as it was:

| the shaft | draws in 30 frames in neutral | in 200 frames back in neutral |
| --- | --- | --- |
| no node of the picture, as the car's crank | 30 | 200 |
| hidden (`setVisible`) | 30 | 200 |
| outside the part shown alone (`setRoot`) | 30 | 200 |
| shown | 30 | 200 |

    npx --no-install vitest run src/draw-on-change.test.ts -t N4
    × ... the wheel in neutral is placed in every frame and nothing is drawn
      → expected 30 to be +0
    × ... in gear every frame is drawn, and back in neutral none
      → expected 200 to be +0
    Tests  7 failed | 1 passed

### The correction (task 2), `tree.ts`

`prepareTransforms` puts a node in `prepared` when its matrix is unlike
the one it has, and no longer whenever one of its inputs changed; an
update that prepares nothing raises nothing.

**Why the comparison is right.** It is `Matrix4.equals`: the sixteen
numbers compared one by one, with no tolerance, so the least movement a
double can hold is a movement (`1` and the next double after it are two
places; a wheel that creeps a thousand-millionth of a degree a frame is
drawn in every frame). The matrix a node has is the one the scene draws
it by, so equal numbers are an equal picture. A negative zero counts as
the zero it equals: both carry every point to the same place. It is a
case that does not arise, since each element of a placement is a sum with
`+0` among its terms, which is never `-0`; the test looks for one and then
puts them there by hand. A number that is not finite never reaches the
comparison: the operation, the composition with the parts above, the
colour's condition and the figure's turns are each worked out and refused
first, in `update` and in `admit` alike, in the order they were and with
the words they had. The composition below a part that stands where it
stood is still checked.

**The hidden part.** The comparison alone leaves the second and third rows
of the table red: a hidden shaft does come to stand elsewhere. The walk
therefore also carries down whether a draw reaches the node, and only a
node it reaches raises the picture. three.js passes by an object that is
not `visible` and all that is under it (`WebGLRenderer.projectObject`,
0.156.1), and the one writer of `visible`, `applyVisibility`, raises the
picture itself. A hidden part is placed as before, so it is shown where it
stands. It is one condition in three places and can be taken out alone.

The detector of `draw-on-change.test.ts`, which compares what a draw reads
with what was last drawn, read the world matrix of hidden parts too, which
a draw does not. It now stops at an object that is not visible, as
three.js does.

### A look and a figure (task 3)

| | draws in frames that change nothing, as it was | now |
| --- | --- | --- |
| a colour that follows the shaft, twice a turn, 400 frames with 2 changes | 400 | 2 |
| a figure whose arm follows the shaft times 0, 20 frames | 0 | 0 |

A look is judged by `sameLook`, nine values, only where the condition
reads what moved: `setLook` made the same comparison already, after the
picture was raised. A figure compared its bones already
(`Figure.motions`), so only a test was added; a hidden figure drew in
every frame and no longer does.

### Flexible parts (task 4)

The spring of the Valvetrain, its height following the shaft times 0:

| 30 frames in neutral | as it was | now |
| --- | --- | --- |
| buffers written | 0 | 0 |
| draws | 30 | 0 |

The buffers were already left alone: `FlexibleShape.evaluate` compares the
parameters with those the buffers were built from. The picture was raised
before asking. `evaluate` now takes a function it calls when a parameter
changed, before anything is written, and the tree raises the picture
there. No comparison was added.

### Red of tasks 2 to 5

Written before the correction and run on the code as it was:

    npx --no-install vitest run src/draw-on-change.test.ts src/picture-revision.test.ts src/figure.test.ts -t "N4|N5|N6|N7|U1|figure poses"
    Tests  18 failed | 19 passed | 136 skipped

Seven are N4's, above. The others:

| test | failing line |
| --- | --- |
| U1, a node placed where it stands | `expected 1 to be +0` |
| U1, the least a double can move is a move | `expected 1 to be +0` (the update that moves nothing) |
| U1, a zero that changes its sign | `expected 1 to be +0` |
| U1, a look that comes out the look it has | `expected 1 to be +0` |
| U1, a flexible part whose parameters come out as they were | `expected 1 to be +0` |
| U1, what is hidden may move and be stretched | `expected 2 to be +0` |
| N5, a colour that follows the turning shaft | `frame 0: expected 1 to be +0` |
| N6, a spring that follows the shaft in neutral | `expected { draws: 30, written: +0 } to deeply equal { draws: +0, written: +0 }` |
| N6, hidden, it draws nothing while it is stretched | `expected 20 to be +0` |
| N7, the machine answers in every frame | `expected 55 to be 3` |
| a figure hidden, its arm moving | `expected 32 to be 12` |

The refusals in U1, by `update` and by `admit`, pass before and after: the
words are the ones there were. The test of the zero was written again
after the correction, because no placement holds a negative zero: it now
looks for one and sets them by hand, and fails where the comparison is
taken out or made with `Object.is`.

### What a page reads (task 5)

`draw-on-change.test.ts`, N7, with the shaft no part of the picture. In
20 frames of the motor alone the shaft's angle, read from `snapshot()`,
advances 0.016 x 77.7 degrees a frame, `state().time` 0.016 s, and
`project()` answers the same point. While a signal slows the engine,
`onMachineChange` is told once a frame, 30 frames and more, and `state()`
gives the input where the signal has it. No frame draws. On the code as
it was the same reading passes to its last line, which counts the draws
(`expected 55 to be 3`), so what a page reads and is told is what it was.

The notification was already apart from the drawing: `viewer.ts` tells it
where a value a page is told of changed, and that file is not touched. A
motor's angle is not such a value, so the motor alone tells nothing, as
before. An app's `useMachine` reads `state()` again at that notification,
and its own tests are unchanged; no hook reads the drawing.

### What the comparison costs (task 6)

3,000 parts in 300 groups, each with the dial of `Neutral`, mounted by the
viewer as it was and as it is, frames of the two by turns.

In node, by the processor time of the script, the drawing replaced by the
update of the world matrices, 150 turns of 5 frames, ten processes, the
order of loading changed from one to the next, against the same measure of
the old viewer beside a copy of itself (load 3.6 to 13.9, 11 GB available):

| every part moved by one input | median frame | after minus before, turn by turn, median of each process |
| --- | --- | --- |
| before, and after | 6.70 and 7.27 ms | mean +0.75 ms, from -0.74 to +1.84 |
| before, and its copy | 6.16 and 6.08 ms | mean +0.23 ms, from -0.43 to +0.67 |

About half a millisecond for 3,000 parts that all move, on a frame of
seven, inside the spread of the measure.

In headless Chromium with the software renderer, both pages in one window,
the script of a frame with its drawing, by the clock on the wall, the
median of 80 to 120 frames, load 14 to 27:

| 3,000 parts | before | after | after minus before, frame by frame | draw calls a frame |
| --- | --- | --- | --- | --- |
| all moved by one input, first run | 22.3 ms | 25.1 ms | +2.7 ms | 3,000 and 3,000 |
| second run | 17.6 ms | 19.0 ms | +0.5 ms | 3,000 and 3,000 |
| third run, the new page loaded first | 19.4 ms | 22.0 ms | +2.1 ms | 3,000 and 3,000 |
| the old bundle beside itself, first run | 25.4 ms | 29.3 ms | +2.1 ms | 3,000 and 3,000 |
| second run | 17.1 ms | 15.9 ms | -1.1 ms | 3,000 and 3,000 |
| third run, loaded the other way round | 15.4 ms | 14.6 ms | +0.4 ms | 3,000 and 3,000 |
| all placed again where they stood | 20.7 ms | 7.5 ms | -12.6 ms | 3,000 and 0 |
| five placed again where they stood | 18.7 ms | 1.7 ms | -15.6 ms | 3,000 and 0 |

The browser puts the cost of the comparison between nothing and two
milliseconds on a frame of twenty, and cannot tell it from the difference
between two like pages. The saving, 13 and 16 ms a frame, is plain. The
machine was shared with other builders' runs: the differences are to be
read, not the levels.

### Pages that draw on request (task 7)

`drawPicture`, called by a capture and by what a page asks for between
frames, does not ask whether anything changed, and is not touched. The
new B5 of `tests/test_draw_on_change.py` counts WebGL draw calls on the
built bundle in headless Chromium, with the shaft hidden:

| | the bundle before | after |
| --- | --- | --- |
| draw calls in 30 frames in neutral (0.5 s of the machine) | 60 | 0 |
| in each frame with the shaft shown | 3 | 3 |
| in each frame in gear | 2 | 2 |

    AssertionError: 60 != 0 : a wheel in neutral was drawn again

While the wheel stands, the canvas is the one a forced redraw gives after
loading, after a part is hidden and shown, after `setView`, after a wheel
step of the mouse, and after a part is shown alone and all are again.

### The engine in Python (task 8)

It does the same needless work and is left: `Neutral` run 30 times by a
sixtieth of a second counts 30 requests and 30 poses and nothing else, and
a pose places the whole tree. That is the recorded rule of
`tests/test_machine_cost.py`, where a run is one pose, moving or not.

### The bundle (task 9)

Remade by `machinome.viewer.web.currency.ensure_current()`: 735,746 bytes,
178 more than the 735,568 it was (MD5 `770a59f9`, was `67b6f85b`). No new
name, option or field; the viewer API stays 38 and the document version
18.

### Taken apart

The correction changed on a copy, against the eight test files that read
the tree, the look, the figure, the flexible part and the drawing (357
tests):

| the change | tests that fail |
| --- | --- |
| a tolerance of 1e-9 in the comparison | 3 |
| `Object.is` in place of `===` | 1 |
| no comparison of matrices | 14 |
| a moved part never prepared | 50 |
| the node's own visibility not asked | 7 |
| the visibility above not asked | 1 |
| a hidden part not placed | 4 |
| raised only where every changed part is drawn | 4 |
| looks not compared | 4 |
| a changed look not prepared | 13 |
| a stretched part not raised for | 5 |
| a hidden stretched part raised for | 2 |
| raised after the buffers are written | 1 |
| raised for parameters that did not change | 3 |
| the composition not checked below a part that stands still | 0 |

The last changes nothing that can be seen: below a part that stands where
it stood, a composition that is not finite needs a part of its own that
moved, and that part is checked for itself. The check stays as it was.

### Against the written rule

The viewer's delta says, in the requirement on drawing only when the
picture has changed: "While a signal is on its way, a motor turns a part,
or a gesture on a part is engaged, every animation frame SHALL be drawn",
and its scenario "A moving machine is drawn" says the same. A frame of
such a time that leaves every part in sight as it was is now not drawn. It
also says that an undrawn frame re-evaluates no part of the pose: here the
wheel is worked out and found where it stands. ADR-080, point 2, has
`update` raise the picture "when its change set reaches a node", where it
now raises it when a node a draw reaches changes. The specs and the ADR
are left as they are, for the session that ordered the work.

### Tests changed to the rule

In `draw-on-change.test.ts`, one test of a document that reads the clock
itself. For a colour's condition it asked for a draw in each of ten
frames; it now asks for one in each of the thirty frames that change the
colour, and none in the others, and is named "... and drawn in those that
change it". On the correction, before it was changed, it was the one test
of the widget suite that failed (2,220 passed). The detector's reading of
hidden parts, above, is the other change to what was there.

### Suites

One at a time, on the tree as it is left:

- the viewer's widget suite: 82 files, 2,221 tests, none failing (2,197
  before, 24 new), and both type checks;
- the viewer's Python and browser suite: 316 passed, 14 skipped, 311
  subtests (314 and a failure by the clock before; B5 is new);
- the simulation suite of the head of `tasks.md`: 1108 passed, 3589
  subtests, the counters of `tests/test_machine_cost.py` at their recorded
  values. No Python of the framework is changed.

### Reviewed by the session that ordered the work (24 December 2026)

The builder's work is `b32b0f98`. It was then joined with `unified-model`
at `8aa6c19c`, the lathe's corrections and cloth (`7d8ecb78`; this file is
the one both wrote, and keeps both texts), and the bench was given the
shared bench's molejo 0.3.0, Python and JavaScript, by copying its two
folders. Everything below was run on that joined tree.

**The addition past the comparison stays.** A part no draw reaches, hidden
itself or under a hidden part, is placed and raises no picture. It is what
the car needed: its engine turns under a layer that is not shown, and a
turning part does not stand where it stood. What reads where a part stands
between draws was read for it: `partOnScreen`, the controls on parts and
the framing each bring the scene's matrices up to date themselves
(`viewer.ts`), `project` asks the camera alone, and `applyVisibility`, the
one writer of `visible`, raises the picture when a part is shown, so it is
drawn where the machine has it. The fifteenth way of breaking it that no
test caught, the composition check skipped below a part that stands still,
is left as the builder read it.

**The written rule is brought in line**, in the viewer's change: the
requirement "A continuous viewer draws a frame only when its picture has
changed" now says that a frame is drawn when it leaves something a draw
reaches other than it was, with a new scenario, "A motion that changes
nothing in sight is not drawn"; its design says how, and that this narrows
points 2 and 4 of ADR-080, whose own text is left as accepted for the
change's archive; the viewer's changelog has its sentence. The change is
valid (`openspec validate unify-the-simulation-model --strict`).

**Run again**, one at a time, load 22 to 46:

| | result |
| --- | --- |
| the bundle, made by `ensure_current()` | 743,367 bytes, MD5 `43ed4ad0a1d596a551f49c6d6a148eb0` |
| `tsc --noEmit`, and with `tsconfig.app.json` | both pass |
| the widget's suite, `vitest run` | 83 files, 2,233 passed (44 s) |
| the viewer's suite, `pytest tests`, first run | 317 passed, 14 skipped, 1 failed (502 s) |
| the one that failed, `FullscreenE2ETest`, alone, twice | 11 passed, 11 passed |
| its file, `tests/test_widget_e2e.py`, whole | 63 passed (129 s) |
| the viewer's suite, second run | 318 passed, 14 skipped (640 s) |
| `test_machine_cost.py`, `_corpus`, `_onward`, `_identity` | 120 passed, 881 subtests (31 s) |

The one failure of the first run was
`test_a_plain_mount_goes_full_screen_and_the_canvas_grows_to_the_viewport`,
at a load of 25; its words were not kept. It passed in each of the four
runs after it and is taken for the load, not for this change.

**The car** (Pobeda, `engines-reconstruction`, its smallest page as
exported at `5021511`, the same export twice: once with the bundle of
`8aa6c19c`, once with this one; `car2/scripts/frame_split.py`, three turns
each, the processor time of the page's thread in ms a frame, load 17 to
29):

| | before | after |
| --- | --- | --- |
| idling in neutral, settled | 10.12 (9.06, 10.44, 10.12) | 1.93 (2.31, 1.67, 1.93) |
| of which inside the drawing | 10.01 | 0.24 |
| frames drawn | every one of 247 | 8 of 251 |
| the same, measured again before pulling away | 9.20 | 2.96 |
| pulling away | 11.54 (10.15, 11.96, 11.54) | 11.58 (9.53, 11.58, 12.21) |
| at rest, the key off | 0.51 | 0.52 |

The museum's page idles at 5.18 by the car's own record. Driving, where
every part in sight moves, costs what it did. The page read the same
after each work: 425 rpm firing at idle, and 24.8 against 25.1 km/h at the
end of the pull, which is the spread of when the measure stops.

Not run again: the builder's 3,000 parts in node and in Chromium, its
fifteen ways of breaking the correction, the simulation suite of the head
of `tasks.md`, and the framework's long suite, which the cloth's session
ran on `8aa6c19c`.

## The joined tree's suites (24 December 2026)

`unified-model` at `6628218f` (cloth, and the frame not drawn) joined into
`lathe-warts`, whose two commits let an event and a page read where a part
stands. The corpus made again is the same to the byte, with molejo 0.3.0.

The framework's whole suite, in four parts on copies of the worktree: what
failed there failed for the copy, its path and the git repository it is not,
and passes in the worktree, but for the tutorial's two (known, task 6.1).
Seven stored documents and hashes of older bases are compared with the
places set aside, their committed bytes untouched.

## A port a motor moves is an event's source again (24 December 2026)

Letting an event read where any part stands (`8dd12424`) had taken away
something the rule before it allowed: a port moved by a `rate=` relation of
the same class body. The tea works (`water-power-reconstruction`,
`nine_mills`: `brook.drives(water.flow, rate=1)` and four events reading
`water.flow`) loaded on `unified-model` and not on `lathe-warts`; no machine
of this suite had one. Red first: `Hourglass`, whose event reads a port at
five a second, refused at its class body, and now landed at eight seconds.
Any other port is refused as before.

Because only a project's own model had shown it, the models of the
projects moved to the one model were run on both trees, `unified-model` at
`6628218f` and this branch, from their own checkouts and writing nothing
there: each loaded, each of its signals taken to its end and back, with
every coordinate and state read to nine decimals after each move. All 39
give the same digest on both: the engines and the Pobeda car (244
coordinates, 87 signals, 65 events), the two cameras, the seven presses, the
lathe (592 coordinates, 40 signals, 245 events), the sewing machine, the
lubricator, the water works, five pieces of the slavery gallery, the slave
ship, the Enigma (177 coordinates, 160 events), the Curta and eight
calculators. Not in the comparison are the signals that reach so far that
they did not end within seconds on either tree: 6 of the 31 of the
Vandercook, 6 of the 12 of the 1950 Chandler & Price, 13 of the 27 of the
Thomas and 12 of the 19 of the Petersson.

The suites again, with `machinome test --jobs` beside it
(`compare-several-pairs-at-once`): the framework's in four parts on copies,
the copies' own failures rerun in the worktree, everything but the
tutorial's two known; the viewer's Python and browser tests, 319 passed and
14 skipped.

## A part is drawn by the remainder the simulation places it by (24 December 2026)

Held for the pilot since version 2 of the document (`workflow/warts.md`, "The
framework's two meanings of `%`"), counted over the 39 models of the one
model, and decided by the pilot the same day: the page follows the
simulation. Nothing is added that a model or a page would write.

**Red**, `tests/test_drawn_remainder.py`, with `floored_remainders` made to
answer what it is given and nothing else changed: at every one of seven
settings of a crank a part was drawn elsewhere, the dial at −20 where the
simulation holds it at 340. The whole drawn tree is compared, a law, a
`simulate()`, a `render()` and a colour among it, with divisors of both signs.

**A simpler correction than the one planned.** The plan kept apart what the
engine evaluates and the pose only reads. A rate law refuses a remainder and a
play follows no part a law places, so nothing of that kind holds one, and the
expressions are written in one place, `bind_document`.

**The models.** The documents of all 39 published by `unified-model` at
`6e83330f` and by this branch: 30 the same to the byte; nine changed, the
Curta, the Lumière and five presses, which draw by a remainder, and the
Sergipe mill and the Enigma, whose events take one. The seven were evaluated
over banks their simulations reached, 60 each but the two 1950 presses (24
and 9, being slow): the old document, the new one and the simulation's own
tree give the same numbers, with no difference at all. Compressed, the
Gutenberg's grows most, 29.3 to 29.7 KB; three presses' shrink, a remainder by
a number being written short. Publishing takes what it took.

**The corpus** gains `TurnedBack` (71 machines, 384 steps, 4213 numbers); no
recorded run of another machine changed.

**Found on the way, not corrected**: a stop compares by the document's
remainder (design section 24, item 8). No limit of the 39 models reads one.
