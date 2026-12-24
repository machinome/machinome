How to read these tasks:

- Every behaviour is proved failing before it is implemented: write the
  test, run it on the worktree's venv from `packages/machinome`, see it
  fail for the reason stated, then implement until it passes.
- Run the tests a task names and the simulation suite
  (`tests/test_machine_*.py`, `tests/test_simulation_*.py`,
  `tests/test_controls.py`, `tests/test_couplings.py`,
  `tests/test_state_*.py`, `tests/test_mate_existing_joint.py`,
  `tests/test_time_base.py`, `tests/test_decorators.py`,
  `tests/test_keyframe_reversal.py`,
  `tests/test_core_names_no_split_words.py`). The whole suite runs once at
  the end of each phase. One heavy process at a time.
- **Phase end**: every phase ends with that suite green and the cost
  counters of `tests/test_machine_cost.py` equal to their recorded values.
- Nothing merges to `main` before phase 6 is done and every project is
  migrated. Nothing is pushed or published.
- New test files get their final names from the start (`test_machine_*`),
  so no new name says what a machine is.

## 0. Before anything is applied

- [ ] 0.1 The pilot reads `proposal.md` (not read by him when the work
  was resumed on his order, "Rebase from main and resume work", late on
  20 December 2026). The thirteen items first left open
  and the removal of `self.time` were ruled on 20 December 2026 and are
  written into the plan ("Ruled on 20 December 2026"), with the swing
  (ruling 15) and, later the same day, the names of a run (ruling 16) and
  `set_state` (ruling 17). Nothing a developer writes is left unsettled.
- [x] 0.2 Ask him how the phases are committed. The framework-change
  procedure makes one planning commit and one completion commit; this
  change is built in six phases over weeks, and the Curta and the Enigma
  are migrated against the branch after phase 2. Smallest: a commit at the
  end of each phase, never amended. Record the answer here. Not asked:
  taken from what he had said, "leave things commited" and his standing
  rule that a cycle's commit is never amended, so each phase and each
  step of the planning is its own commit; told to him, his to overrule.
- [x] 0.3 Write the spec deltas, capability by capability, from
  `inventory.md` (every row whose fate is not "kept"), and run
  `openspec validate unify-the-simulation-model --strict`. Done on
  21 December 2026 by three Opus writers, 27 capabilities; the table and
  the deltas agree row by row (`inventory.md`, "How it was searched",
  item 6).
- [x] 0.4 The companion changes of the same name are written by others in
  `packages/machinome-viewer/openspec/changes/`,
  `packages/machinome-movie/openspec/changes/` and
  `packages/machinome-studio/openspec/changes/`, from section 25 of
  `design.md`; each validates strictly. Done the same day by three Opus
  writers. What each found that is the pilot's to say is in its own
  proposal: four things about a page and three open changes of the
  viewer; the films of known point 3 and a field of the take document.
- [x] 0.5 With the pilot's authority only: the planning commit on branch
  `unified-model`.

## 1. Signals and time

- [x] 1.1 Red: new `tests/test_machine_cost.py` asks a counting context of
  the executor for relations examined, `next_event` calls, level
  evaluations, bound evaluations, quadratic solves and poses over one
  request; fails, there is no seam.
- [x] 1.2 Add the counters to `simulation/clocked.py`, private, off unless a
  test turns them on, imported by no public module (the spike's `_COUNTS`,
  `_counting`, `_counted` as a pattern). Run a fixed script of today's
  `move` requests over the register, clearing, pawl and counter fixtures of
  `tests/clocked_project/`; write the numbers and the script into the test
  as literals and into the change's `evidence.md`. These are "today's
  numbers" for every later cost task.
- [x] 1.3 Red: in `tests/test_clocked_solver.py`, a fixture with
  `at = floor(crank / 36)` (new, in `tests/clocked_project/`) moved to
  `251.99999999999997` then `254.99999999999997` counts 7 teeth; fails
  with 6 (the spike's `lost_event.py`).
- [x] 1.4 Read the branch before a crossing at the point the path resumes
  from, in `Committing.next_event` (`clocked.py` lines 215-217). 1.3
  passes; the suite and 1.2's counters are unchanged. Built for the first
  crossing of a path that does not start on a surface: read behind a
  surface the path starts on as well, as the spike did, one long request
  and two short ones disagree on the corpus's `Ceiling` (`evidence.md`,
  1.4). The rule for a path starting on a surface stays as it was, with
  the step it loses recorded in `workflow/warts.md`; the spec says so.
- [x] 1.5 Red: two relations whose landings come in the opposite order to
  their solved fractions both fire, in landing order. If one input cannot
  reproduce it, write it with the joint fixture of 1.11 and make it pass
  there. Choose the next event by landing instant in `Clocked._next_event`
  (line 2305).
- [x] 1.6 Red, new `tests/test_machine_time.py`: a root with a `State` and
  no time base has `time` in `sim.state`; `sim.time` reads `0.0`;
  `Sim(model, state={'time': 2.0})` is accepted; snapshot, `restore` and
  `reset` carry it. Each fails today (refused). Implement in
  `Clocked.__init__` and `Clocked.time`; `described()` and `published()`
  are left to phase 4. The pose binds no node's time: `self.time` is
  refused in phase 3 (task 3.7, ruling 14).
- [x] 1.7 Red, new `tests/test_machine_signals.py`: `sim.signal` returns
  `None` and moves nothing; no duration means one second; `run(d)` after
  `signal(duration=d)` lands exactly on the target; two signals sent before
  a run start together; a new signal replaces the one on its way from
  where its input stands and the old one reports `cancelled`; a signal's
  `admitted` is its travel since it was sent, in the input's units, across
  two runs, and its `status` one of `active`, `completed`, `blocked`,
  `cancelled` (ruling 4); `run(0)`;
  `run(-1)` and `run(nan)` refused naming the instant; refusals of both or
  neither of `to`/`by`, a negative or non-finite duration, a state, `time`,
  an unknown name (listing inputs and instructions).
- [x] 1.8 Implement one signal on its way: the signal's motion and exact end
  instant, the run as one request over a piecewise path, the `Run` of
  design section 3 (ruling 3: `origin`, `end`, `commits` with `relations`, `targets`,
  `time`, `signals`; `stops` with `coordinate`, `side`, `bound`, `time`,
  `signals`; `signals` with `admitted` and `status`), the rings.
  `Sim.signal`, `Sim.run`, `Sim.time` in `simulation/sim.py`.
- [x] 1.9 Red then green, `tests/test_machine_cost.py`: 1.2's script as
  signals of the same travel, each followed by a run of its duration, gives
  the recorded events, landings, values and banks, and the recorded counts
  of relations examined, `next_event` calls and level evaluations, with one
  pose a run; a run with nothing on its way on a fixture where nothing
  reads the clock examines no relation and evaluates no level.
- [x] 1.10 Red: a named signal. `sim.signal('Add one')` on the register
  fixture sends the instruction's one signal over its declared duration in
  machine seconds; `to=`, `by=` and `duration=` on a named signal refused
  (ruling 7). A class declaring a `Driver` and an instruction under
  one name is refused at class creation naming both (new test in
  `tests/test_machine_signals.py`). Implement in `Sim.signal` and
  `NodeMeta`.
- [x] 1.11 Red: a joint fixture in `tests/clocked_project/` (two inputs and
  the clock: one relation reading both inputs, one reading the clock and an
  input, one reading the crank alone), tests in
  `tests/test_machine_signals.py`: every firing found once, in instant
  order; one moving name lands in it (its law reads `396.0` exactly); two
  land in the clock; two crossings at one instant in different names are
  two events in bank order. Implement the classification per set of moving
  names, kept per set (design section 4) and the landing rule (section 5).
- [x] 1.12 Red: second-degree levels (new `tests/test_machine_degree_two.py`):
  `floor(a * time)` with `a` gliding fires its 5 events at `sqrt(k/5)`; a
  bound `50 - a*b/10` with `a` and `b` gliding together halts at the last
  instant it holds; a level of degree three is refused when the signal that
  makes it so is sent, naming the level and the names, and nothing changes.
  Implement the square root per monotone stretch, split at the vertex,
  landed by `far_side_of`.
- [x] 1.13 Red, `tests/test_machine_signals.py`: `duration=0` on an input a
  dial's placement reads is refused naming the input and the dial; on an
  input read only by a committing relation it is admitted, moves first in
  the next run at the standing clock, and fires its event; a state
  committed there moves its part at once. Implement the set of inputs a
  part's position reads (design section 13), derived once, colours
  excluded.
- [x] 1.14 Red, `tests/test_clocked_bounds.py`: every scenario of "A bound
  stops a clocked request on its path" as signals and runs; new: a halt
  stops only the signals its level reads, the clock goes on, a later bound
  halts another signal in the same run, a halted signal does not resume,
  halted at zero travel ends at once with status `blocked`. Implement the
  halt piece by piece (`Bounded.clip` over the piece's moving names).
- [x] 1.15 Red, `tests/test_clocked_endpoint.py`: strict and non-strict
  surfaces at a signal's target and at a run's end, the measured descending
  endpoint scenarios as signals. Red, `tests/test_clocked_sim.py`: a
  snapshot carries the bank and not the signals; `restore` and `reset` end
  every signal on its way with status `cancelled`.
- [x] 1.16 Red, new `tests/test_machine_schedule.py`: on a machine with a
  `State`, `sim.every(0.5, fn)` is called at 0.5, 1.0, 1.5 during
  `run(1.6)` with the machine posed at each; `sim.at(1.2).run(fn)` sees
  `sim.time == 1.2`; `sim.at(0.4).signal('crank', by=36)` starts at 0.4
  (ruling 6);
  `at(t)` before `sim.time` refused; actions before cadences at one
  instant; splitting a run at instants changes no event. Implement in
  `Sim.every`, `Sim.at`, `_At.signal`, `Sim.run`.
- [x] 1.17 Red, `tests/test_clocked_refusals.py`: on the engine's machines
  `sim.move(...)`, `sim.move('time', ...)`, `sim.trigger(name)` and
  `sim.at(t).trigger(name)` are refused naming what to write (design
  section 22). Implement on the engine's path only; the stepped and
  mechanistic paths keep theirs until phase 3.
- [x] 1.18 Move every `sim.move` and `sim.trigger` on a root with a `State`
  in the framework's tests to signals and runs: `tests/test_clocked_*.py`,
  and the clocked roots among `tests/test_ancestor_constraints.py`,
  `tests/test_controls.py`, `tests/test_mate_contracts.py`,
  `tests/test_state_color.py`, each test still asserting what it asserted.
  A test whose subject was a removed behaviour (a duration the machine did
  not read; a request on time) is rewritten to the new rule and named in
  the phase's record.
- [x] 1.19 The corpus: `tests/clocked-corpus.json` regenerated with signal
  and run steps by `tools/generate_clocked_corpus.py`; red first in
  `tests/test_clocked_corpus.py`: the generator refuses a corpus missing
  two signals together, an event landed in the clock, a halt of one of two
  signals, a replacement, the two corrected cases, a refused signal, a
  zero-duration signal admitted and refused, `run(0)`, a second-degree
  level, a refused degree three. Hand it to the viewer's companion.
- [x] 1.20 On scratch copies, never under `projects/`: the spike's scripts
  for the Curta (`EventDrivenCurta`), the car (`PobedaCar`) and the
  Enigma's `Operation` rewritten as signals and runs; record events,
  states and counters against 243/238/57,357, 450/9/2,255 (and 260/1,969
  with the motor in motion) and 301/40/3,631 in `evidence.md`. A
  difference is a finding brought back, never a tolerance.
- [x] 1.21 Phase end. The simulation suite: 843 passed, 743 subtests, with
  `tests/test_mate_existing_joint.py`; the counters equal their recorded
  values by today's request path and by signals and runs. The whole suite,
  once: 4 failed, 5616 passed. Three are the bench's own (no built viewer
  bundle, twice; the manual's status page). One is this work's and stays
  red until task 6.1: `test_tutorial_counter`, whose companion
  `docs/tutorial/counter/test_c09_clocked.py` calls `sim.move` and
  `sim.trigger` and is included word for word by the page that explains
  them; the page and its companion are rewritten together there.
- [x] 1.22 Found at the phase's review, done before phase 2 starts. Red,
  `tests/test_machine_schedule.py`: (a) the maximum of events is judged
  over the whole `sim.run`, whatever is scheduled inside it: the joint
  fixture's 1200 teeth in one run with a cadence inside are refused as
  they are with none (today the count starts again at each scheduled
  instant); (b) a run refused after a scheduled instant inside it leaves
  the bank, the clock, the signals on their way, the tree, the records and
  the actions registered at instants inside it exactly as they stood
  before the call, so the same run can be made again (today the machine
  stands at the last scheduled instant reached); what a called function
  did outside the machine is its own. Red, `tests/test_machine_degree_two.py`:
  a jump inside a bound whose argument is of degree two along the piece is
  refused when the signal is sent (built, never tested). Implement (a) and
  (b) in `Sim.run` and the engine's `run_to`; nothing a developer writes
  changes.

## 2. `rate=`, the memory kept at signal instants, `Play`

- [x] 2.1 Red, new `tests/test_machine_rate.py`: `enabled.drives(shaft.turn,
  rate=6)`, `(key & throttle).drives(crankshaft.turn, rate=factory)` and
  `(angle & running).drives(crank.turn, law=..., rate=...)` are accepted;
  a numeric rate with several sources, a rate driving several coordinates,
  and a position law reading its own driven end are refused by name.
  Implement `rate=` in `motion/couplings.py` (`relate`, both `drives`).
- [x] 2.2 Red: positions at scripted instants bit-identical to closed forms
  computed with `fractions.Fraction` (port the rate spike's
  `rate_machines.py` and `reference.py` as fixtures under
  `tests/clocked_project/` and a helper in the test): the switched motor,
  the engine, the engine through zero rate, the marble crank; a glide in
  one run, split across runs, the key off during a glide; a gear driven by
  `ratio=` from the motor's part, and a part placed by a law of its angle,
  stand where the closed form says (the chain through a rate part, design
  section 9). The memory ids are not in `sim.state`; a snapshot carries
  them; the shaft's position is read as `sim.node.shaft.turn.value`
  (ruling 8). Implement the memory per `rate=` relation in the bank under
  minted ids (design section 8), the captures, the chain through a rate
  part, and the pose expression of section 9.
- [x] 2.3 Red: events reading a rate part (a turn counter `floor(a/360)`,
  `a - 360*turns >= 180`, a backward counter, the astrarium's
  `angle - wind >= 10`) found at the closed-form instants; through zero rate
  0.6127, 1.3873, 2.0; `law=` and `rate=` together give 720, 900 and 315
  and their turn events at 8/7 s and 4 s.
- [x] 2.4 Red then green, `tests/test_machine_cost.py`: a motor nothing reads
  does 0 `next_event` calls, 0 level evaluations and 0 solves at rates 6 and
  6000 over one run of 10 s or 1000 s and over 60 or 6000 runs; the final
  position bit-exact.
- [x] 2.5 Red: refused by name, nothing changed: a rate curved in a source
  when an event reads the part; a bound whose level reads a rate part
  (kept until the count of task 3.4 was brought to the pilot; ruling 18
  then made it a judged range, task 3.5a); a
  cam over a part whose rate glides; a rate multiplying two sources gliding
  together; `R*sin(throttle)` with the throttle gliding; a part running
  against a stop that retreats more slowly than it advances (known point
  1: refused by name, naming the rate relation and the level).
- [x] 2.6 Red, `tests/test_machine_signals.py`: a zero-duration signal on
  an input only a rate law reads is admitted, and the part's position does
  not leap.
- [x] 2.7 Red, new `tests/test_machine_play.py`: `Play(low, high)` on the
  one engine: the follower is `max(source - high, min(held, source - low))`
  between captures (design section 10, which keeps `source - follower`
  between `low` and `high`); it is collected at a flank and released on reversal; a
  chain of three plays (the vault lock's wheel pack, as a fixture); a
  source that is neither a driver nor a play's output refused at
  construction; a stop through the chain halts the originating signal.
  Where the inputs move one way per signal, the outcomes equal those of
  `tests/test_running_play.py` on the same fixture. Implement the held
  memory and its captures.
- [x] 2.8 The corpus gains a motor read and unread, a rate gliding through
  zero, a position and a rate on one relation, a play chain; regenerated,
  handed to the viewer's companion.
- [ ] 2.9 On scratch copies: the three machines of 1.20 again, no `rate=`
  in them, counters unchanged; the car with its motor as `rate=` on a
  copy, its events and states recorded; and on that copy, the motor on by
  default, one run from rest to 60 s: record the events of its busiest
  relation against the cap of 1000 (design "Open Questions", item 3), and
  bring the result to the pilot with the phase's report.
- [x] 2.10 Phase end.
- [ ] 2.11 **Gate.** Stop. Report phases 1 and 2 to the pilot and wait for
  his clearance before any project's model is touched. His words,
  20 December 2026: "Get my clearance before working on the models and
  confirm the agent model used first." With it: the Curta and the Enigma
  first, each on a worktree named `unified-model`, the first of them by a
  Sonnet agent and assessed before the other ("Do the first one with
  sonnet, and then assess if it's not degrading the model. If it degrades,
  I prefer to go with Opus."); then the car. The Curta's controls need
  3.2 first. The 49 clock models of `3DPrintedClocks` and the arm of
  `Robotic-Arms/openarm` follow ruling 15, after task 2.2 has shown a
  swing as a law of a part a motor turns.

## 3. Every machine on the one engine, the removals, the names

- [x] 3.1 Extract what the engine uses of `simulation/program.py` (design
  section 18's list, confirmed against the import graph) into a module the
  engine owns; no behaviour changes; the whole suite passes.
- [x] 3.2 Red, `tests/test_controls.py`: a `Button`, a `Turn` and a `Slide`
  declared on a root with a `State` and no time base construct and publish
  (today refused by `_refuse_control_without_a_run`), with `per_unit`
  equal to what `tools/generate_control_fixtures.py` records for the same
  part under `Time.running()`; a control whose part its input cannot reach
  refused; a `Button` sends its named signal; a `Turn` names its input.
  Implement controls compiled from chains (design section 15).
- [x] 3.3 Red, new `tests/test_machine_without_state.py`: `Sim(Arm())`
  constructs with no step on a root with no `State`; `sim.signal`,
  `sim.run`, `sim.every`, `sim.at` work; `sim.identity` exists; the
  counters show one pose per scheduled instant and per run end and nothing
  else. Implement: `Sim.__init__` constructs the engine for every tree.
- [x] 3.4 (built by the builder of 3.1 to 3.5; ticked at the review once
  the count had been put to the pilot and ruling 18 given. The ranges
  through a curved law in the catalogue stand as 78 candidates of a text
  search, not confirmed joint by joint; no decision waits on them.)
  Red, `tests/test_machine_without_state.py`, ruling 13: a range on
  a coordinate the model positions in `simulate()`, and one through a law
  curved in its input, are not compiled as stops; a run that ends with
  either beyond its range, or passes beyond it at a `sim.every` instant, is
  refused naming the joint and commits nothing; a range the engine can
  follow halts the signals its level reads. Implement. Count, in the
  framework's fixtures and in the catalogue's main checkouts (read only),
  both cases and, separately, ranges on parts after a part a formula of
  `self.time` turns (the bound of design "Open Questions", item 1); record
  the counts in `evidence.md` and bring the second to the pilot.
- [x] 3.5a Ruling 18. Red, `tests/test_machine_rate.py`: a range on a part
  a `rate=` relation moves, and one on a part driven after it by `ratio=`,
  no longer refuse the construction; neither is a stop nor halts a signal;
  a run that ends with the part beyond its range, or stands beyond it at a
  `sim.every` instant, is refused naming the joint, the side, the bound
  and the value, and commits nothing; a run that ends inside it stands. A
  motor whose rate law states the stop (reading its own part) never meets
  the refusal. The test of task 2.5 that asserted the refusal at
  construction (`RangedMotor`) is rewritten to this rule and named in the
  record. Implement where the chain of a bounded coordinate meets a motor
  (`_Chains._law`): unfollowed, as a range through a curved law is.
- [x] 3.5 Red: an instruction naming two drivers sends two signals together
  over its duration; the refusal of `compile_clocked` lines 443-465 goes,
  the refusal of a state target stays.
- [x] 3.6 Delete the stepped loop: `DriverState` ramps and `RampProgram` in
  `simulation/driver.py`, `dt`, ticks, `trajectory`, `cadence` by ticks in
  `sim.py`, `ScenarioTest.dt`. Rewrite `tests/test_simulation_sim.py`,
  `tests/test_simulation_scenario.py` and `tests/test_simulation_drivers.py`
  as signals and runs, each test still asserting what it asserted where the
  behaviour survives.
- [x] 3.7 Red, `tests/test_time_base.py` rewritten: `time = Time(loop=60)`,
  `Time.running()` and `Time.elapsed()` are refused at class creation with
  the messages of design section 22; `self.time` read in a model's
  `render()` or `simulate()`, under a `Sim` or in a build, raises
  `TypeError` naming a signal and a `rate=` (ruling 14). Implement: `Time`
  in `motion/ports.py` becomes the refusal; `read_time` in
  `node/assembly.py` becomes the refusal of `self.time`; the clock branches
  of `relate` and `commit` in `motion/couplings.py` go. Rewrite every
  framework fixture and test that reads `self.time` with a default-on
  driver and `rate=`, each still asserting what it asserted where the
  behaviour survives, and name the others in the phase's record.
- [x] 3.8 Ruling 10, red first in `tests/test_decorators.py` and
  `tests/test_keyframe_reversal.py`: `@testing_instant(2.5)` builds the
  machine at rest and runs it to 2.5 s with the signals that are on by
  default and nothing sent, a default-on motor standing where its closed
  form says and the events on the way committed; `@testing_steps(4,
  end=2.0)` runs at 0, 2/3, 4/3 and 2.0 s; `@testing_steps(4)` with no
  `end=` is refused naming `end=`; `set_keyframe(t)` means the same
  instant. `set_state(inputs)` states the start, `time=t` in it
  runs from that start to `t`, `clear_keyframe()` returns the tree to rest
  (ruling 17); a start the memory at its defaults disagrees with (a crank
  two turns in, a turn counter at zero) is shown, and what the engine does
  with it is brought to the pilot if it is not a plain event at the start
  (known point 7). Implement in
  `machinome/test.py` and `node/assembly.py`.
- [x] 3.9 (ticked at the review, once the FreeCAD node type's adapter read
  `held` in place of the removed `run_owned`.) Delete the mechanistic engine and its tests (design section 18,
  phase 3, step 5), and stop publishing `program` in
  `core/serializer.py`. In the phase's record, name each deleted test file
  with the requirement it proved and what replaces it (`inventory.md`).
- [x] 3.10 Red, new `tests/test_machine_refusals.py`: one test per row of
  design section 22's table, asserting the exception (`TypeError` for a
  removed word, `MachineError` for a model the engine cannot take,
  ruling 12) and that the message names what was written and what to
  write. Implement the table in one module.
- [x] 3.11 Rename (design section 21): the engine's file (an internal
  name), the classes, the internal names, the test files and fixture
  folders, the tools; `MachineError` and `MachineSnapshot` exported from
  `machinome.simulation` and nowhere else as a public path (ruling 2); the
  result `Run` (ruling 3); `Run`, `Commit`, `Stop` and `TooManyEvents`
  exported from no module, `TooManyEvents` a `MachineError` (ruling 16). Red first:
  new `tests/test_machine_names.py` greps `machinome/`, `tests/` and
  `tools/` for the identifiers of section 21 outside the refusal module and
  fails on every hit; it passes when the renames and the docstrings are
  done.
- [x] 3.12 Measure two or three projects posed today on scratch copies
  (a robot with ranged joints, a windmill whose sails become a default-on
  motor, a calculator), stepped against the one engine: poses,
  construction time, test time; record in `evidence.md`.
- [x] 3.13 Phase end, with the whole suite.

- [x] 3.14 Found by 3.12 on the abacus: a joint on a repeated or list-held
      child, or under a node whose name is not an identifier, refuses the
      whole simulation at construction (`qualified_coordinates` qualifies
      every joint coordinate through `driver_id`), where the stepped `Sim`
      ran such a machine. Red first, a fixture shaped as the abacus is (a
      list of children given names with a space, each holding `.repeat()`
      children with a joint, a relation fanned over them from a port the
      root feeds; one of those joints ranged and met as a stop): `Sim(...)`
      is built, signals and runs give the positions the same tree gives
      with every part held on an attribute of its own, the stop is met and
      reported under the part's path of names. Nothing a developer writes
      changes: a driver or a `State` on such a child stays refused by name
      as today, and so does a law that reads such a child's coordinate.
      Then the abacus's scratch copy, rewritten as 3.12 wrote it and with
      its columns' names left as they are, against today's positions.
- [x] 3.15 Ruling 20, red first in `tests/test_machine_rate.py` and
      `tests/test_machine_time.py`: a run is never refused for being long
      (a motor turning sixty times a second with an event each turn, run
      for a minute, commits its 3600 events), and a machine that never
      settles is still refused by name with nothing committed: a relation
      that fires again as soon as it has fired, and a motor against a stop
      that retreats more slowly than it advances. How the engine tells the
      two apart is the builder's to find and to show red first; where no
      clean way exists the task stops and returns to the pilot. The
      messages no longer say "Split it into shorter runs".
- [x] 3.16 Red: a machine whose time is not running, signalled a thousand
      times on one input with no run between, keeps no more replaced
      signals than it has inputs. Stopped by its first builder where the
      listing would change (evidence, "3.16"): today the run after such a
      storm lists a thousand and one entries. Decided at the review, by
      the spec's own sentence (a run lists the signals on their way during
      it): the machine keeps, for each input, the signal on its way and no
      more than one replaced signal, the one a run has listed and that was
      replaced, or ended by a restore or a reset, since; the next run lists
      that one `cancelled`, once. A signal sent and replaced with no run
      between is listed by no run. So the run after the storm lists two
      entries for the input (the one the run before saw on its way,
      `cancelled` with what it had admitted, and the last, on its way),
      or one where nothing was on its way before. What a refused run puts
      back is bounded the same way. Then the simulation suite and the
      whole suite again.

- [x] 3.17 Found by the Curta's reversing lever (`workflow/warts.md`,
      22 December 2026). Red, in `tests/test_machine_bounds.py`: an input
      whose high bound is one unit in the last place below the value a
      signal sends it to (and the same from above, for a low bound). The
      run raises `JointRangeError` today. It is answered as any other
      stop: the signal `blocked` at the bound with what it admitted, its
      stop among the run's `stops`, nothing raised. Then `Bounded.clip`
      no longer takes a landing short of the target for no stop.
- [x] 3.18 Found by the Curta's clearing ring (the same record). Red, in
      the same file: a bound that stands at its limit along the first
      stretch of a path and rises from a kink, where the level at the end
      of the flat stretch reads a rounding residue above the limit (the
      test builds one that does, and says how it knows). The signal is
      answered `blocked` with nothing admitted today. It is stopped where
      the bound rises, in both directions of travel. Then `Bounded.clip`
      and `_crossed` find it there. No tolerance a developer could meet
      elsewhere is introduced without being named in the report; the
      counters of `tests/test_machine_cost.py` stay as recorded.

- [x] 3.19 Left by 3.18. Red, in `tests/test_machine_bounds.py`: two
      signals moving one level together across a stretch where it stands
      at its limit and then rises are both answered `blocked` with
      nothing admitted today; they are stopped where the bound rises.
      And a landing a rounding short of the end of a joint piece, which
      `clip_joint` takes for no stop today, so that the run is refused
      with `JointRangeError` (evidence, "3.19 Stopped"): it is a stop.
      Then `_crossed_joint` reads the level once more halfway along a
      straight stretch, as 3.18 gave `_crossed`, and `clip_joint`
      compares the landing with the end of its piece itself, as 3.17
      gave `clip`; no tolerance. Then the corpus the viewer replays
      (`tests/test_machine_corpus.py` and its generator) gains cases
      that only an engine with 3.17, 3.18 and this task answers rightly:
      a bound one unit in the last place short of a signal's target, a
      bound flat at its limit up to a kink for one signal, the same for
      two together, and a landing a rounding short of the end of a joint
      piece; the corpus regenerated, the cost counters as recorded.

- [x] 3.20 Found by the Enigma's keys (`workflow/warts.md`, 23 December
      2026). Red, in `tests/test_machine_cost.py`: a machine of many
      parts whose positions share one long expression is sent its first
      signal of no duration, and the nodes visited to find which inputs
      its positions read are counted: today they grow with the parts
      times the expression, where the parts plus the expression suffice.
      Then `_position_reads` visits a node of the published tree once
      however many expressions share it. What it answers is unchanged,
      the part named for each input included, on that machine and on
      every machine of the suite; a signal of no duration is refused and
      taken exactly as before; the counters already recorded in
      `tests/test_machine_cost.py` stay as recorded.

- [x] 3.21 Found building 3.19 (`workflow/warts.md`, 23 December 2026).
      Red, in `tests/test_machine_bounds.py`: two inputs, each carrying a
      part to a bound of its own, signalled at once so that both bounds
      are met at one instant; the run raises `JointRangeError` today, the
      second input a rounding past its own bound. Both are answered
      `blocked`, each standing where its own bound lands it, both stops
      among the run's `stops`, nothing raised; the same where the two
      stops are at the end of the path, and where one is landed in an
      input and the other in the clock. Then on a piece that is halted
      `Machine._clip_piece` carries no input past a landing found for it
      on that piece. No tolerance: stops whose instants differ by more
      than a rounding are answered as today, in the order they are met.
      The corpus gains cases only an engine with this task answers
      rightly; the cost counters as recorded.

## 4. The one document, with the viewer's companion

- [x] 4.1 Red, `tests/test_machine_document.py` (renamed from
  `test_clocked_document.py`) and the export tests: every machine publishes
  version 17 with the `machine` block; a machine with no `State` has
  an empty `commits`; `rates` and `plays` carry what design section 19
  says; the clock is the free name `time` in a motor's position and
  nowhere else, and `$t` is never published; no `program`, no `animation`
  (ruling 9). Implement in
  `core/serializer.py` (`document_version`, `symbolic_document`, the
  version constants) and `Machine.published`.
- [x] 4.2 Red, `tests/test_machine_identity.py`: `described()` lists
  `clock time` and a line per rate and play relation; a changed rate law
  changes the identity; a snapshot of another identity is refused.
- [x] 4.3 The corpus: regenerated as the new version, renamed; its test
  pins the bytes; handed to the viewer. It gains the soroban of
  `tests/machine_project/repeated.py` with a signal halted at a stop on a
  repeated part, so that both runtimes name that stop by the part's path
  (task 3.14; nothing pins it in the viewer otherwise), and it holds no
  run refused at a judged range (design, "Open Questions", item 6). Its
  documents carry what a runtime needs to know which inputs a part's
  placement reads (the tree's pose expressions), which they left out: the
  viewer could not replay the step of `Teeth` that refuses a
  zero-duration signal naming the part that reads the input (the viewer's
  evidence, review of group 1). Built before the viewer's groups 2 and 3,
  which need a document that publishes `rates` and `plays`.
- [x] 4.4 Ruling 10, red first in the command tests and
  `tests/test_sphinx_ext.py`: `machinome snapshot --time`, `machinome
  viewer capture --time`, the export page's `?t=` and the Sphinx
  directive's `:t:` take elapsed seconds, the machine run from rest to
  that instant; `machinome export --fps` and `--frames`, `?autoplay=` and
  `:autoplay:` are refused naming what to write (design section 22).
  The OpenSCAD text is static, by the pilot's statement of 21 December
  2026 (design "Open Questions", item 4): the machine at rest, or at the
  instant a snapshot's `--time` ran it to, posed before the text is
  written.
- [ ] 4.5 Regenerate the framework's committed exports
  (`docs/_exports`, the document fixtures) and the expression parity
  fixture; the manual's embedded models open in the new viewer.
  The change `pose-a-figure-by-its-bones` wrote them once more, at version
  18: `counter-01`, `-02`, `-04`, `-05` and `spinner`, and the document
  fixtures. `counter-08` and `counter-09` are left as they were, at versions
  5 and 8: the tutorial's models they come from, `c08_running` and
  `c09_clocked`, still declare `Time.running()` and do not load.
- [ ] 4.6 Carry out the viewer's companion change (one runtime, the page's
  `machine()` whose every signal answers a list, the hooks, the panel, the
  slider shown on a real page first, `setSpeed(0)` refused naming
  `machine().stop()`, the refusal of old versions, the corpus replay, the
  counters).
- [ ] 4.7 In a real page, on scratch copies: the Curta's crank request
  (19 ms with the pose on 24 November 2026), the car's frame with its motor
  as `rate=`, the visible Enigma's key press; recorded in `evidence.md`.
- [ ] 4.8 Phase end, with the viewer's suite.

## 5. The films' companion

- [ ] 5.1 Carry out the movie's companion change: the recorder sends
  signals and runs; the three take fields keep their meaning; the films'
  check uses `machine().run(seconds)`; the take surface stops time; the
  movie's suite passes with its film tests kept, none skipped.
- [x] 5.2 Known point 3: the companion's options for films of machines
  posed today go to the pilot before any `normalized-loop` film changes;
  record his answer. Answered on 21 December 2026, in three rulings
  written in the films' companion (its proposal): a machine's performance
  in a movie is always a `Take`; the film's document names no kind and no
  time mode; the YAML form of a film is removed.
- [ ] 5.3 Phase end, with the movie's suite.

## 6. The manual, the Studio's skill, the history

- [ ] 6.1 The manual, under the workspace's `skills/write-the-manual/SKILL.md`:
  `docs/concepts/execution-models.rst` and `docs/concepts/running.rst`
  removed; `docs/concepts/clocked.rst` becomes the one page on how a
  machine is simulated; `docs/tutorial/09-clocked.rst`;
  `docs/reference/api.rst`; `docs/reference/viewer/clocked.rst`;
  `docs/project/upgrading.rst` (every removed word and what to write); that
  an event reads where any part stands; that a page does,
  `machine().place(name)` and `usePlace(name)`, and the document's
  `places`. The manual's own tests and a strict Sphinx build.
- [ ] 6.2 `HISTORY.rst` under "Unreleased": one entry, which names the
  document's `places` and an event that reads where a part stands.
- [ ] 6.3 The Studio's companion: `shop-skills/machinome-api/SKILL.md` and
  its `CHANGELOG.md`, with an event reading where any part stands and the
  document's `places`.
- [ ] 6.4 `workflow/warts.md`: the two findings of 19 December 2026 and the
  corpus finding of 20 December 2026 recorded as taken up, with the
  commits.
- [ ] 6.5 After implementation, the decision records of design section 26,
  their index entries, the superseded and amended ADRs marked, and
  `docs/architecture.md`.
- [ ] 6.5b A drawn part's remainder is the simulation's (the pilot, 24 December
  2026): red first over a law, a port, a `render()`, a colour, a negative
  divisor and a rate law; the corpus's one exception withdrawn; the page
  admits a turned part whose remainder jumps where the machine rests.
- [ ] 6.6 The whole framework suite; the viewer's and the movie's suites;
  `openspec validate --strict` for this change and its companions; sync
  and archive as the framework-change procedure says.
- [ ] 6.7 Nothing merges to `main` until every project of the catalogue is
  migrated on its worktree and the pilot directs it.
