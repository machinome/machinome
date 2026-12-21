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
