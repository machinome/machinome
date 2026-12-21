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
