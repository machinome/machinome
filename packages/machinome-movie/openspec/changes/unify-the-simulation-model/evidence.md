# Implementation evidence

## Authority and scope

Built on the framework's bench `machinome/WTs/unified-model`, branch
`unified-model`, from `5592a59e` with a clean tree: the framework's phases
1 to 4 built (`Sim(model)`, `sim.signal`, `sim.run(seconds)`; the old words
refused by name; `machinome export` writing version 17 with one `machine`
block), the viewer's companion built. This part: group 1 whole (1.1 to 1.8)
and tasks 2.1 to 2.5 of group 2. Tasks 2.6 to 2.9 and groups 3, 4 and 5
are another builder's. Nothing was committed, pushed, published or
installed; no git command that changes anything was run. Python ran on the
bench's venv (`.venv/bin/python`, Python 3.12); Node v24.11.1 with the
bench's own `node_modules` (`npm test`, vitest 5.0.3), one test process at
a time.

## Where the suites stood before anything was changed

Python, from `packages/machinome-movie`
(`python -m pytest tests -q -p no:cacheprovider
--continue-on-collection-errors -W ignore::FutureWarning`), 393 s:

    10 failed, 119 passed, 3 errors in 393.10s (0:06:33)

Every failure and every error is the fixture seesaw, which the framework
refuses at class creation (`models/seesaw.py` declares `time =
Time(loop=20)`: "time = Time(loop=20) is not a word of machinome: a machine
does not loop, and a model reads no time. ..."):

- collection errors: `tests/test_declarations.py`,
  `tests/test_evaluation.py`, `tests/test_take.py` (each imports
  `models.seesaw`; `test_take.py` also imports `videos.takes`, whose
  `Playground` films the seesaw);
- `test_cli.py::test_evaluate_writes_beside_the_movie`,
  `test_cli.py::test_evaluate_to_a_chosen_file`,
  `test_command.py::test_a_project_and_a_movie_are_evaluated_first`,
  `test_fixtures.py::test_document_is_the_evaluation_of_its_movie[minimal|tour|count]`,
  `test_repository.py::test_every_emitted_document_validates[minimal|tour|count]`
  (`count` imports `videos.takes` too), and
  `test_watch.py::test_the_command_line_evaluates_again_when_a_module_changes_and_stops_cleanly`.

The last one does not fail by itself: its `next_line` blocks in
`readline()` on the watcher's stdout and reads its deadline only between
lines, so when the movie never evaluates the test waits for ever. The
watcher it started was stopped by hand after six minutes (the one child
process of this run), and the test then failed on its deadline. Until the
seesaw evaluates (task 4.1) every full run of the suite hangs there.

Node, from `machinome/movie/js` (`npm test`, no bundle selected), 844 s:

    Test Files  52 passed (52)
         Tests  489 passed | 16 skipped (505)

The 16 skipped are the viewer layer's (`test/viewer/`), which runs only
with `VIDEOMAKER_VIEWER_BUNDLE`. Every test passed though the seesaw is
refused: the Node suite reads the committed documents and exports and
never evaluates the seesaw.

## The order this part was built in, and why

The plan builds groups 1 and 2 before group 4 (the seesaw's take). The
fixture project makes that order impossible as written, in three places;
each is recorded here and was resolved without a design of its own:

1. **The counter's take lived beside the seesaw's loop.** `Turns` was
   declared in `videos/takes.py` with `Playground`, so importing it (the
   movie `count`, `tests/test_take.py`) imported `models/seesaw.py`, which
   the framework refuses at class creation, and, after task 1.7, declared a
   class on `Loop`, which is refused. Nothing of `count` could be evaluated
   before task 4.1. `Turns` was moved, unchanged, to its own module,
   `videos/turns.py`; `videos/count/movie.py` imports it from there, and
   `videos/takes.py` keeps `Playground` alone (its docstring says so). The
   document `count` evaluates to is unchanged by the move (the take's
   `export` and its excerpt are relative to the same directory).
2. **Evaluation checks its own document.** `evaluate` ends with
   `check_document`, whose schema required `model.timeMode` and
   `take.kind`; a document written without them (task 1.7) is refused by
   the schema until task 2.5 removes them. So the Python half of 2.5 (the
   schema, `check_document`'s refusal of a time mode, `check_take` on the
   `machine` block and the clock) was built with 1.7, after the reds of
   1.1 to 1.6 and of the Python twins of 2.2 to 2.4 were written and run.
3. **The fixture project has one revision.** Its recipe commits every file
   but `export/`, and every export records that commit; the Node suite's
   `fixtureProjectCopy` (`test/support/fixture-movie.mjs`) refuses a copy
   whose commit is not the one `export/seesaw/manifest.json` records.
   Moving `Turns` and adding the model task 1.4 needs changed the commit
   (from `55ad41bf` to `1acd63d1`); the counter's and the new model's
   exports were made from the new commit, and the seesaw's cannot be until
   the seesaw is a model the framework simulates (task 4.1). Every Node
   test that copies the fixture project waits for 4.1 from here on, as
   every one that loads `tour` or `minimal` would after task 2.5 anyway.

The tests that wait are on one list, `machinome/movie/js/waiting.json`,
read by both runners: `vitest.config.mjs` does not run a Node test file
on it, `tests/conftest.py` does not collect a Python test file on it and
skips a Python test on it with its task and reason. A test not on it must
pass.

## Group 1, the recorder

### The fixture project and its exports (needed by 1.1 to 1.5)

- `videos/turns.py`: `Turns`, moved from `videos/takes.py` (point 1
  above).
- `models/two_cranks.py`, registered as `two_cranks` in the project's
  `pyproject.toml`: `TwoCranks(Counter)` with a second driver `winder`
  driving a spare `PlainCrank`, and the instruction `Turn both`,
  `Instruction(by={'crank': 360.0, 'winder': 90.0}, duration=2.0)`, the
  shape of the framework's own fixtures `TwoInputs`
  (`tests/machine_project/unsupported.py`) and `TrainBody`'s `Wind`
  (`tests/running_project/machine.py`).
- Both exports made by the recipe of `js/fixtures/README.md` with the
  bench's `.venv/bin/machinome export <model> -o <dir> --no-widget`, from
  the recipe commit `1acd63d121f8b16d85608358913594dcdc936ec5`, each
  manifest recording it clean. `scripts/pin-fixture-project.mjs` exports
  every model and refuses at the seesaw, so its recipe was run by hand for
  `counter` and `two_cranks` (its `exportFromTheRecipe` steps, copied to a
  scratch script with the list given); `two_cranks` was added to its
  `EXPORTS`. The counter's manifest is version 17 with a `machine` block
  (`identity` `20e4eb13...`, `clock` `time`, no `rates`, no `plays`) and
  no `clocked`, `animation` or `program`; its four STL files came out byte
  for byte as committed.

### 1.1 to 1.6, red

Written in `tests/test_take.py` (1.6 too: `tests/test_declarations.py`
cannot be collected until 4.1, its every test filming `Playground`, so the
refusal of `Loop` is proved beside the other declarations of a take):

- 1.1 `test_the_take_is_what_each_run_did_and_its_banks_hold_the_clock`;
- 1.2 `test_the_clock_in_a_bank_is_the_machines_own_sum`;
- 1.3 `test_a_step_to_where_its_input_stands_is_recorded`;
- 1.4 `test_a_step_the_machine_stops_before_it_travels` (now naming
  `blocked`) and `test_an_instruction_that_moves_two_inputs_is_refused`
  (on `TwoCranks`, `Trigger('Turn once')` then `Trigger('Turn both')`);
- 1.5 `test_the_model_block_and_the_marks_name_no_time_mode`, the `kind`
  assertion of 1.1's test, and
  `test_a_take_on_an_export_made_before_the_one_form` (the counter's
  manifest without its `machine` block, in a temporary export);
- 1.6 `test_a_class_declared_on_loop_is_refused_naming_take`.

Run on the unchanged recorder with the version 17 export
(`python -m pytest tests/test_take.py -q -p no:cacheprovider`):

    14 failed, 40 passed, 32 errors in 15.45s

Every recording failed on the old recorder's refusal of the export, which
comes before any step: `MovieError: Take Turns: the export
../../export/counter publishes no clocked machine (its manifest has no
clocked block); a Take films a clocked machine, exported by machinome
export` (34 times for `Turns`, 7 for the tests' own takes, among them the
two-input trigger); and `test_a_class_declared_on_loop_is_refused_naming_take`
failed `DID NOT RAISE MovieError`. Past that refusal the old recorder's
next words are refused by the framework, as the task says (probed on the
bench): `sim.clocked` raises `TypeError: sim.clocked is not a word of this
simulation: every machine is simulated the same way, and there is nothing
to ask.`, and `sim.move('crank', by=360)` raises `TypeError:
sim.move('crank', by=360) is not a word of this simulation: an input
changes by a signal over a duration of machine time, and a run lets that
time pass. Write sim.signal('crank', by=360) then sim.run(...`.

### 1.7, the recorder

`machinome/movie/evaluate.py`: every movie is recorded through `_record`
(the loop branch, the read of `animation.loop` and the import of `Loop`
gone); the document writes no `model.timeMode` and always a `take` block.
`_record` refuses an export with a `program` block or without a `machine`
block, naming the export and `machine` and saying to export the model
again; holds `Sim(model).identity` to `machine.identity`; then for each
step sends `sim.signal(input, to=|by=, duration=over)` or
`sim.signal(instruction)` and runs `sim.run(duration)`. A `Trigger`'s one
input and its `to` or `by` are read from the simulation's instruction
table (`sim.instructions[name]`: the instruction's `by` or `targets`); an
instruction that moves more than one input is refused naming the step and
the inputs. A step's `origin` and `end` are the input in the bank before
and after the run (`sim.state`), `admitted` the step's signal's in
`Run.signals`, each commit's `value` and each stop's `input` the step's
input in the event's `signals`, `fraction` `(time - start) / duration`; a
step is refused when its signal is `blocked` having admitted nothing. The
block has no `kind`. `machinome/movie/take.py`: `Loop` refuses a class
declared on it at class creation, naming the class, `Loop` and `Take`;
the module's, `_Declared`'s, `_Take`'s, `run`'s, `Trigger`'s, `Planned`'s
and `Take`'s docstrings and the section comment name no kind and no loop;
`Simulation.check` holds model time to the take always.
`machinome/movie/__init__.py`'s docstring likewise. With them, the Python
half of 2.5 (point 2 above).

Green: `tests/test_take.py`, 86 passed in 17.35 s. What the counter
records, read from the evaluated document:

- `initial` `{"crank": 0, "tens": 0, "time": 0, "units": 0}`;
- `step-2`: `origin` 360, `end` 3240, `admitted` 2880, eight commits at
  fractions 0.125, 0.25, ... 1 exactly, values 720 to 3240, the last
  writing `units` 9;
- banks `one` `{crank 360, tens 0, time 2, units 1}`, `nine` `{3240, 0, 6,
  9}`, `ten` `{3600, 1, 8, 0}`;
- three crank moves of 1.2 s: marks 1.2, 2.4, 3.6 and, in the bank at the
  last, `time` `3.5999999999999996`;
- `Move(Counter.crank, to=0, over=3)` from rest: `origin` 0, `end` 0,
  `admitted` 0, no stop, length 3, not refused (design, Risks: the
  framework neither halts nor refuses a signal of no travel);
- back against the ratchet: `Take Trial, step-2, Move(Counter.crank,
  by=-100, over=1): the machine stopped the step's signal before it
  travelled (its signal blocked, admitting nothing: <stop handle.turn low
  at 360.0 (value 360.0, at 2.0 s, halting {'crank': 360.0})>); ...`;
- two inputs: `Take Trial, step-2, Trigger('Turn both'): the instruction
  'Turn both' moves crank, winder; a step of a take moves one input, so a
  Trigger names an instruction that moves one`;
- an input the machine lacks, in the framework's words: `... the framework
  refused the step: signal('cranky', ...) names nothing Counter declares:
  ... Declared inputs: crank; instructions: Turn once.`;
- stopped part way (to 50, then by -30): the stop `{coordinate
  handle.turn, side low, bound 36, value 36, input 36, fraction
  0.4666666666666668}`.

### 1.8, the loop's tests

Deleted, each with the requirement it proved:

- `tests/test_take.py::test_a_loop_on_a_clocked_export_is_refused` (a
  `Loop` on an export with a clocked block refused naming
  `animation.loop` and `Take`): replaced by
  `test_a_class_declared_on_loop_is_refused_naming_take`, `Loop` itself
  being refused.
- `tests/test_take.py::test_a_take_block_on_a_loop_document` (a
  `normalized-loop` document carrying a take block refused): the time mode
  is gone; such a document is refused before its schema
  (`test_a_document_that_writes_a_time_mode_is_refused_before_its_schema`).
- `tests/test_take.py::test_a_take_on_a_model_the_framework_does_not_clock`
  (a take on the seesaw refused because `sim.clocked` was false): every
  model is one machine and `sim.clocked` is refused by the framework;
  nothing replaces it.
- `tests/test_evaluation.py::test_export_that_is_not_a_posed_loop` and the
  `loop=` case of its `stale_export` (an export with no `animation.loop`
  refused for a `Loop`): evaluation reads no `animation`.

Written again to the new rule, their assertions kept:

- `tests/test_take.py::test_a_take_on_an_export_with_no_clocked_machine`
  as `test_a_take_on_an_export_made_before_the_one_form` (1.5), and
  `test_a_take_document_on_an_export_with_no_clocked_machine` as
  `test_a_take_document_on_an_export_made_before_the_one_form` (no
  `machine` block, or a `program` block), both on the counter's manifest
  in place of the seesaw's, which task 4.1 gives a `machine` block.
- `tests/test_take.py::test_a_request_the_framework_refuses` as
  `test_a_signal_the_framework_refuses`: the framework's words changed
  (`names no declared driver`, `declared: crank` were `sim.move`'s; the
  signal's name `cranky` and `crank`).
- `tests/test_take.py::test_the_document_carries_the_exact_sums`: its
  assertion that `3.5999999999999996` is nowhere in the document becomes
  that it is there once, the machine's clock at the last mark; the marks,
  `at`s and length stay exact.
- `tests/test_take.py::test_a_take_document_is_refused_naming_its_fault`:
  `timeMode='clocked'` (now refused before the schema, below);
  `pop('take')` names `take` and `required`; the identity names
  `machine.identity`; `initial.update(time=0)`, refused while `time` was
  not a bank's id, becomes `initial.pop('time')`; with `banks.ten.time=9`
  and `take.kind` added.
- `tests/test_declarations.py`: `Elsewhere` (a second take for the
  camera refusals) and `Marked` (a mark that is not an identifier) are
  `Take`s of the counter, `Marked`'s mark a `Mark("pull-start")`;
  `tests/test_evaluation.py`: the expected model block of `tour` without
  `timeMode`, and `Elsewhere` a `Take` of the counter. Both files wait for
  4.1 (they import the seesaw), so these are written and not yet run.
- `tests/test_repository.py::test_the_counter_is_the_framework_tutorials_clocked_export`
  as `test_the_counter_is_the_framework_tutorials_export` (version 17, a
  `machine` block whose clock is `time`), and
  `test_the_fixture_revision_is_a_reproducible_commit_of_the_project`
  holding the exports `counter`, `seesaw` and `two_cranks` (waiting for
  4.1: the seesaw's export records the commit before).

Python, whole suite: `151 passed, 71 skipped in 23.96s`, every skip on
the waiting list, nothing failing. 1.8 is left unticked: the rewrites in
`tests/test_declarations.py` and `tests/test_evaluation.py` run only when
the seesaw does (4.1).

### What differs from the films' text

- **`stops[].value`** (design, decision 2 and Risks): the framework's
  `Stop` does carry `value` (`executor.py`, `Stop.__slots__ = ('coordinate',
  'side', 'bound', 'value', 'time', 'signals')`), so the field is kept and
  filled from it.
- **A stop's `fraction`** is the share of the step's duration at the stop's
  `time`, `0.4666666666666668` for the counter stopped at 36 on its way
  from 50 to 20 over 1 s; the share of the travel, today's, was 14/30,
  `0.4666666666666667`. The test holds it with `approx`, as before.
- **A signal of no travel** is neither halted nor refused: the Risk of
  task 1.3 did not happen.

## Group 2, the document with the clock

### 2.1, the counter's export, its document and the invalid documents

- The export: made by the recipe (group 1, above), version 17.
- `js/fixtures/documents/count.json`: evaluated again by the command the
  pin script runs (`python -m machinome.movie evaluate
  tests/fixtures/project count --out js/fixtures/documents/count.json`,
  `PYTHONPATH` the package, the bench's venv). Its difference from the
  committed document, and nothing else: `model.timeMode` gone,
  `model.sourceRevision` `1acd63d1...` (was `55ad41bf...`), `take.kind`
  gone, `take.identity` `20e4eb13...` (was `d46d4f1e...`), and `time` in
  `initial` (0) and in the banks `one` (2), `nine` (6) and `ten` (8). Every
  step, commit, fraction, value, target and stop is the same: "the
  recorded document keeps its fields and their meaning" holds for the
  counter.
- `js/fixtures/takes/count/counting.json` is unchanged: it is the speech
  double of the chapter's narration, which did not change, and no script
  writes it.
- `js/fixtures/resolved/count.json`: pinned again with
  `node scripts/pin-resolved.mjs count` and reviewed: it differs from the
  committed pin exactly where the document does (no `timeMode`, no
  `kind`, the identity, the revision, `time` in the four banks); every
  shot's start, end, model and the crossing of `nine` are unchanged.
- The seven invalid documents made from `count`
  (`take-bank-differs`, `take-block-missing`, `take-identity-differs`,
  `take-initial-incomplete`, `take-mark-summed-in-floats`,
  `take-model-time-past-the-end`, `take-step-input-unknown`): each written
  again as the new `count` with the one mutation it had (read as its
  difference from the old `count`; the stale revisions some carried, which
  no static check reads, left out). Their words are kept but for two that
  named what is gone: `take-block-missing` names `take` (it named
  `model.timeMode` and `missing`; the schema now requires `take`, and its
  two runtimes word a missing field differently, `'take' is a required
  property` and `Missing field: take`), and `take-identity-differs` names
  `machine.identity` for `clocked.identity`.
- **Not done: the 63 invalid documents made from `tour` and `minimal`.**
  Task 2.1 says every document of `js/fixtures/invalid/` is written again
  with a take block. A take block of the tour or the minimal movie is the
  seesaw's take, which task 4.1 makes; there is none to write before it,
  and the seesaw's export has no `machine` block for a take to be checked
  against. They are left as they were. 62 of them now fail in both
  runtimes, refused as a loop's document (`model.timeMode is
  normalized-loop: ...`) before the fault each pins; `unknown-format`
  still passes, the format being read first. They are on the waiting list
  for 4.1, to be written again from the tour and minimal documents it
  evaluates, their words kept.

### 2.2 and 2.3, the new invalid documents

Written, each one mutation of the new `count` or a document as written
before this build:

| Fixture | The document | Its words |
| --- | --- | --- |
| `take-initial-without-the-clock` | `count`, `take.initial` without `time` | `take.initial`, `time` |
| `take-bank-clock-differs` | `count`, `take.banks.ten.time` 9 | `take.banks.ten`, `ten`, `time` |
| `take-export-without-a-machine` | `count`, its manifest `js/fixtures/exports/before-the-one-form/manifest.json` | `export`, `machine`, `export the model again` |
| `take-export-with-a-program` | `count`, its manifest `js/fixtures/exports/with-a-program/manifest.json` | `export`, `program`, `export the model again` |
| `take-block-missing` (2.1) | `count` without `take` | `take` |
| `take-kind-without-a-time-mode` | `count`, `take.kind` `clocked` | `take`, `kind` |
| `time-mode-normalized-loop` | `minimal` as committed before this change | `model.timeMode`, `normalized-loop`, `Take` |
| `time-mode-take-with-a-kind` | `count` as committed before this change | `model.timeMode`, `evaluate the movie again` |

The two manifests under `js/fixtures/exports/` are fixtures of these
documents, not exports of the project: `before-the-one-form` is the
counter's manifest as the framework wrote it at version 8 (with its
`clocked` block and no `machine`), copied from the committed export before
it was made again; `with-a-program` is the counter's version 17 manifest
with an empty `program` added by hand. Neither runtime lists that
directory.

Red, Python: the Python checker was changed with 1.7 (point 2 of the
order), before these files existed, so their red was taken against the
checker as committed: `document.py` and the schema of `HEAD` read with
`git show` into a scratch copy of the package and given each fixture with
its manifest through its root. Every one but one was refused for another
reason (`The movie document is invalid at field take: 'kind' is a required
property` for the four on `count` with a take block; `... at field model:
'timeMode' is a required property` for `take-block-missing` and
`take-kind-without-a-time-mode`); `time-mode-normalized-loop` was
accepted; `time-mode-take-with-a-kind` was refused only because the
counter's export had just lost its `clocked` block (`model.timeMode is
take, and the export publishes no clocked machine`), and is accepted
against the export it was recorded on. The Python twins in
`tests/test_take.py` were red before the change, but only by the errors of
the `count` fixture (point 1 of the order): the parametrized faults of
`test_a_take_document_is_refused_naming_its_fault`,
`test_a_take_document_on_an_export_made_before_the_one_form` and
`test_a_document_that_writes_a_time_mode_is_refused_before_its_schema`.

Red, Node, on the unchanged Node sources (the schema, one file for both
runtimes, already changed): `npm test -- test/take.test.mjs
test/live.test.mjs`, `Tests 31 failed | 5 passed (36)`; the new test of the
shared fixtures failed `take-bank-clock-differs.json: refused for another
reason: "model.timeMode 'undefined' is not a time mode; a document films a
normalized-loop or a take" does not name "take.banks.ten"`, as did 16
others on `model.timeMode 'undefined'`.

### 2.4, the clock in the pose rule and the replay

`js/test/take.test.mjs`: "the counter's bank at take time 4, half-way
through step-2, holds the clock at 4" (`{crank: 1800, tens: 0, time: 4,
units: 5}`, and at the mark `nine` the recorded clock), and "the replay
moves the clock by each step's duration as the machine adds it: three
steps of 1.2 s end at 3.5999999999999996, and the banks recorded so are
accepted" (the replay's clocks `[1.2, 2.4, 3.5999999999999996]`, the bank
at the mark 3.6, and a forged `time` 3.6 refused naming
`take.banks.third`, `third`, `time`). Red as above: `take.banks.first:
the bank recorded at the mark first differs from the replay of the steps
at time: recorded 1.2, replayed 0`. The Python twin,
`test_the_replay_adds_each_steps_duration_to_the_clock_as_the_machine_does`
(`tests/test_take.py`): the evaluated take of three 1.2 s steps is
accepted with `3.5999999999999996` at its last mark, and refused with 3.6
there, naming `take.banks.third`, `third`, `time`. Python has no pose rule
of its own: only the replay.

### 2.5, both runtimes

- Python (built with 1.7): `machinome/movie/document.py` refuses a
  document that writes `model.timeMode` after its format and before its
  schema (`_refuse_time_mode`: `normalized-loop` naming `model.timeMode`,
  `normalized-loop` and `Take`; any other naming `model.timeMode` and
  saying to evaluate the movie again); `TIME_MODES` and the mode branch of
  `check_take` are gone; `check_take` refuses an export with a `program`
  block or without a `machine` block, holds `take.identity` to
  `machine.identity`, requires `time` in `take.initial`, holds `initial`'s
  ids to the drivers, states, clock and memory ids (`rates[].memory`
  `carried`, `since`, `rate`, `branches`; `plays[].held`) the `machine`
  block banks, and replays the clock.
- The schema `js/schema/machinome-movie-0.2.json`: `model.timeMode` and
  `take.kind` gone, `take` required, the bank's and the take's
  descriptions name no kind. **Finding:** "both copies of the schema" are
  one file: `machinome/movie/machinome-movie-0.2.json` is a symbolic link
  to it.
- Node: `js/src/take.mjs`, the replay adds each step's duration to the
  clock and the pose rule moves the clock by `t - at` inside a step (the
  clock's name is the module's own constant: `src/take.mjs` exports
  functions only, which `test/transport-boundary.test.mjs` holds);
  `js/src/movie.mjs`, `refuseTimeMode` between the format and the schema,
  `TIME_MODES` gone, `checkTake` as Python's, `recordCrossings` for every
  film, `movieViewerApi` API 29 for every film (its reason `clocked take`
  left to task 3.5, decision 8), `checkProject` without the loop's branch,
  refusing an export with a `program` block or without a `machine` block
  saying to export the model again; `js/src/live.mjs`, the outline's one
  take `{duration, marks, url}` with no `kind`, `takeDocument` for every
  film; `js/src/timeline.mjs`, a view's pose is always its bank (the
  loop's `time` pose gone); `js/src/check.mjs` prints the take line for
  every film; `js/src/render.mjs`, the bundle's `take.identity` and the
  check of the viewer for every film.
- Tests of the time modes deleted or written again (Node):
  `take.test.mjs` "the load films a take on a clocked export, and refuses a
  clocked export filmed as a loop and a running program" as "the load films
  a take on an export of the one form, and refuses one with a program or
  without a machine, saying to export it again" (the loop's half, and the
  tour checked against `animation.loop`, deleted: no loop is filmed);
  `TAKE`, `DOC` and `decimal` of `take.test.mjs` without `kind` and
  `timeMode`, their banks holding `time`, and every bank they assert
  holding the clock of its take time; "a take document whose steps,
  length or marks were summed in floats" giving its banks the clock the
  machine banks; `live.test.mjs`, the counter's outline without `kind`,
  the tour's under `take` with its length and marks (it was `loop`, `kind
  loop`) and API 29 (it was 28), "a loop has none" and its assertion that
  the tour has no take document deleted, the loop's comments and names
  gone.

Green, Node: `npm test -- test/take.test.mjs test/live.test.mjs
test/transport-boundary.test.mjs`, `Tests 41 passed (41)`. Python: the
whole suite, above.

### The Node tests the change broke outside group 2's files

Run whole after the Node change (`npm test`, 80 s): `Test Files 31 failed |
21 passed (52)`, `Tests 211 failed | 281 passed | 16 skipped (508)`. Each
failing file, by its first error:

- `test/timeline.test.mjs` (17) and `test/reframe.test.mjs` (4): their
  inline resolved films had no take and no `timeMode`, so the frame posed
  them by the loop's rule; with the pose always the bank they read
  `undefined.initial`. Neither is in 2.8's list or waits for another task,
  so both were written again on a take: each film is given a take of one
  step of 20 s (`initial` `{crank: 0, time: 0}`), and the timeline's
  assertions on the loop's normalized `time` read the bank's clock, the
  same instants in take seconds (`2/20` became `2`). Both pass, 25 tests.
- `test/repository.test.mjs`: it pins the config's projects; it now pins
  that every project leaves out the waiting list too.
- The rest wait, each file on the list with its reason: on 4.1, the files
  that copy the fixture project or load `tour` or `minimal`
  (`movie-document`, `browser/layout`, `player`, `reframe`, `stage`,
  `take`, `pipeline/live`, `pipeline/movie-pipeline`); on 2.8, every file
  that loads a YAML episode, which has no take (`reading 'initial'`,
  `'identity'` or `'steps'`, from the frame, the bundle's take and check's
  take line): `annotations`, `camera`, `graphic-overlays`, `highlight`,
  `keyframes`, `review-samples`, `source-only-shots`, `text-animation`,
  `transitions`, `words`, `workflow`, `pipeline/incremental-rendering`,
  `pictures`, `provenance`, `review-pack`, `source-scenes`,
  `browser/render`, `browser-seam`, `source-only-browser`, each in 2.8's
  list; on 3.4, `transport/take.test.ts` and `test/browser/transport.test.mjs`,
  whose `attachTake` refuses the counter's take block for having no `kind`.

## Where the suites stand at the end

Python (`python -m pytest tests -q -p no:cacheprovider`):

    151 passed, 71 skipped in 23.55s

against `10 failed, 119 passed, 3 errors` and a hang at the start. The 71
skipped and the two files not collected (`test_declarations.py`,
`test_evaluation.py`) are on the waiting list, all for 4.1: the seesaw's
tests (8), the fixture project's revision (1), and the 62 invalid documents
made from `tour` and `minimal`.

Node (`npm test`, no bundle):

    Test Files  23 passed (23)
         Tests  214 passed | 16 skipped (230)

against `52 passed`, `489 passed | 16 skipped` at the start. The 16
skipped are the viewer layer's, as before; 29 test files are on the
waiting list (8 for 4.1, 19 for 2.8, 2 for 3.4), and no file off it
fails.

The framework's `tests/test_machine_names.py` (from `packages/machinome`):
`5 passed, 6 subtests passed`. It reads the framework's package alone
(`machinome`, `tests`, `tools` under `packages/machinome`), so it reports
nothing of the films' package. The films' Python and Node sources this part
touched name no kind; what still says `clocked` in them is the reason
`clocked take` of `movieViewerApi` (task 3.5, decision 8, the API a take
requires), `js/src/take.d.mts`'s `ClockedTake` with its `kind: 'clocked'`
and `transport/`, `player/`, `stage/` (group 3), `js/src/episode.mjs`
(2.9), the manual's pages and their tests in `tests/test_repository.py`
(5.2), the movie `count`'s own learning goal ("Film a clocked take: ..."),
and the old `kind` value written into the refused documents of the tests.

## What is left, for the next builders

- **1.8** is done but not shown whole: `Elsewhere` and `Marked` in
  `tests/test_declarations.py`, and the expected model block and
  `Elsewhere` in `tests/test_evaluation.py`, are written on takes of the
  counter and run only when those files can be collected (4.1).
- **2.1** is done but for the 63 invalid documents made from `tour` and
  `minimal`: they need the tour's and the minimal's documents evaluated on
  the seesaw's take (4.1), then each written again with its mutation and
  its words. They stay as they were, 62 of them on the waiting list.
- **2.5** is built in both runtimes; the tests of the time modes in files
  that wait are not yet deleted or written again: in
  `test/movie-document.test.mjs`, "movieViewerApi names every reason a
  movie needs Viewer API 28" (no film needs 28 now; written again on the
  API a take needs, 3.5) and the converted YAML episode (2.8).
- **Task 4.1 should come next**: it unblocks more than any other. Its
  builder makes the seesaw a model the framework simulates and
  `Playground` a `Take`, then runs `node scripts/pin-fixture-project.mjs
  --python <bench venv python> --machinome <bench venv machinome>`, which
  now exports `counter`, `seesaw` and `two_cranks` and evaluates every
  registered document; then `scripts/pin-resolved.mjs` for what changed;
  then writes the 63 invalid documents again and takes off the list every
  entry for 4.1. Until then the Python `watch` test would hang were it not
  on the list (its `readline()` has no deadline).
- **2.6 to 2.9 (the YAML form)**: the 19 files waiting for 2.8 fail only
  because an episode has no take; the loader and its tests are as they
  were. `check.mjs` now prints the take line for every film and
  `render.mjs` puts the take's identity in every bundle, so an episode
  reaches neither cleanly; nothing else of the episode path was changed.
- **Group 3**: `attachTake` still requires `take.kind` (3.4); the
  player's take surface still chooses `attachLoop` when the outline's
  entry has no `kind` (`player/index.ts`, 3.5), and the outline's entry
  now has none; `movieViewerApi` asks API 29 and the reason `clocked take`
  of every film (3.5 gives it the companion's number and the reason
  `take`); `take.d.mts`'s `ClockedTake` still declares `kind`.
- The waiting list is `machinome/movie/js/waiting.json`; a task that takes
  a test up takes it off.

## Review of the recorder and the document with the clock (21 December 2026)

Read and run again before the commit, by the session that assigned it.

- **The Python suite, run again**: 151 passed, 71 skipped, none failed
  (24 s). **The Node suite, run again**: 23 files, 214 tests passed, 16
  skipped (the viewer layer, no bundle selected). Both are the builder's
  numbers.
- **The recorder** (`evaluate.py`, `_record`) read line by line: one
  signal and one run a step; `origin` and `end` from the banks around the
  run, `admitted` from the run's entry for the step's input, each
  commit's and stop's share from its time over the step's duration; no
  kind written. For a `Trigger` it reads the instruction's own amounts
  from the simulation's table of instructions (`sim.instructions`), which
  a test does not write: the films' package reading the framework's
  object, nothing new for a developer.
- **The order changed by the builder is accepted.** The counter's take
  could not be evaluated while it shared a module with the seesaw's loop;
  the Python half of 2.5 had to come with 1.7 because evaluation checks
  its own document; and the fixture project's one commit ties every copy
  of it to the seesaw's export. None of the three is a design of the
  builder's own, and none adds a word a film's author writes.
- **What waits is much**: 71 Python tests and two Python files, and 29 of
  the Node suite's 52 files, on one list (`machinome/movie/js/waiting.json`)
  read by both runners. Most wait for the seesaw's take (task 4.1), 19
  Node files for the YAML form's removal (2.8), two for the transport
  (3.4). Tasks 1.8, 2.1 and 2.5 are built as far as the seesaw allows and
  stay unticked until 4.1 lets their tests run.

The next builder takes 4.1 first, as the builder advised, then what 4.1
frees: the rest of 2.1 (the 63 invalid documents made from `tour` and
`minimal`), the ticks of 1.8, 2.1 and 2.5 with their tests off the list.

## The seesaw's take (4.1), and what it frees (1.8, 2.1, 2.5)

Built on the same bench, branch `unified-model`, from `e8117cdd` with the
films' tree clean. Nothing was committed, pushed, published or installed;
no git command that changes anything was run in the bench's repository
(the pin script's commit is made in a temporary copy). Python on the
bench's venv, Node with the bench's own `node_modules`, one test process at
a time.

### Where the suites stood before anything was changed

Python (`python -m pytest tests -q -p no:cacheprovider`, from
`packages/machinome-movie`):

    151 passed, 71 skipped, 7 warnings in 23.41s

Node (`npm test`, no bundle selected):

    Test Files  23 passed (23)
         Tests  214 passed | 16 skipped (230)

The review's numbers. The waiting list holds 71 Python tests and two
Python files for 4.1, 8 Node files for 4.1, 19 for 2.8 and 2 for 3.4.

### 4.1, red

1. Every test that evaluates `tour` or `minimal` fails at import, the
   seesaw declaring `Time(loop=20)`. The command the pin script runs,
   `python -m machinome.movie evaluate tests/fixtures/project tour` (and
   `minimal`), on the unchanged project, exits 1:

       TypeError: time = Time(loop=20) is not a word of machinome: a machine
       does not loop, and a model reads no time. A part that moved with time
       is a motor, on = Driver(default=1) and on.drives(<part>, rate=...);
       what repeats is a law of the part the motor turns; a sequence with an
       end is an Instruction.

2. `tests/test_take.py::test_the_tour_films_the_seesaws_take_through_its_marks`
   (new): the tour's document carries a take block whose steps are four of
   5 s, its initial bank `{rock 0, time 0}`, its banks at `rise`, `top` and
   `fall` `{rock 5, time 5}`, `{10, 10}`, `{15, 15}`, its marks `rise` 5,
   `top` 10, `fall` 15 and its length 20. Run first on the unchanged
   project, it failed on the same `Time(loop=20)` refusal at import; with
   the seesaw's model written again (below) and `Playground` still on
   `Loop`, it failed as the task states:

       MovieError: Playground: a class declared on Loop films a loop of time,
       which this build does not record; ... declare Playground on Take

   then, `Playground` a `Take`, on the export made before the one form
   (`the export ../../export/seesaw publishes no machine (its manifest has
   no machine block) ... export the model again`), and passed once the
   project was pinned again.

### 4.1, the seesaw's take

- `models/seesaw.py`: the line `time = Time(loop=20)` is
  `rock = Driver(default=0.0, range=(0.0, 20.0))`, its import
  `from machinome.simulation import Driver` in place of `Time`'s, and
  `simulate()` tips the beam by the same law with the driver in place of
  the time, `self.beam.rotate(20 - 4 * abs(self.rock - 10), [0, 1, 0])`,
  the form the framework's own fixtures write (`when_project/model.py`,
  `layer_export_project/car.py`: a driver read in `simulate()`). The tree,
  its part names, the render and the line numbers are unchanged, so the
  excerpt `declaration` (lines 22 to 24) and the cues that type through
  line 24 and emphasise line 22 show the same text. The export proves the
  law the same: the beam's operation was
  `["r", "(20 - (4 * abs((($t * 20.0) - 10))))", [0, 1, 0]]` then
  `["t", [0, 0, 55]]`, and is `["r", "(20 - (4 * abs((rock - 10))))",
  [0, 1, 0]]` then the same translation; every other part's operations, the
  one piece and its STL (`seesaw-Block-211d0bb8cf4f.stl`, byte for byte)
  are unchanged.
- `videos/takes.py`: `Playground` is a `Take` of the seesaw whose steps
  are `Move(Seesaw.rock, to=5, over=5)`, `Mark("rise")`, `to=10`,
  `Mark("top")`, `to=15`, `Mark("fall")`, `to=20`, each over 5 s (decision
  9): the driver moves straight over each step, so the take's second `t`
  stands the driver at `t` and the beam at `20 - 4 |t - 10|`, the tilt the
  loop gave it at `t` seconds of its 20 (`$t` was `t / 20`). Its
  `readiness` says "the beam tips on its pivot as the seesaw rocks" (it
  said "through the loop"); its docstring names no loop. The
  `pyproject.toml`'s comment calls the seesaw a seesaw ("a trivial posed
  model" before).
- `js/scripts/pin-fixture-project.mjs`: the seesaw exported at the
  command's defaults (`--fps 30 --frames 600` are options `machinome
  export` no longer has).
- `node scripts/pin-fixture-project.mjs --python <bench venv python>
  --machinome <bench venv machinome>`: the recipe commit is
  `7baddaed7fa7759c9f08bb684c4b919c938acc40` (was `1acd63d1`); the seesaw's
  manifest is version 17 with a `machine` block (identity `5bbcc5c2...`,
  clock `time`, no commits, bounds, rates or plays) and the driver `rock`;
  the counter's and `two_cranks`'s manifests changed only in their
  `mtime`s and the revision, their identities unchanged.
- The documents: `count.json` changed only in `model.sourceRevision`.
  `tour.json` and `minimal.json` changed in `model` (no `timeMode`, the new
  readiness and revision) and gained the take block; every chapter, shot,
  cue, camera, layer, excerpt, still, stage and mark is unchanged.

The resolved pins (`node scripts/pin-resolved.mjs minimal tour count`),
read against the pins before:

- `count`: `model.sourceRevision` alone.
- `minimal`: `model` as its document's, and the take block. Its one shot's
  start, end, model (0 to 2), places and until are unchanged.
- `tour`: `model` and the take block as its document's, and two
  `crossing` records, nothing else: every shot's start, end, places, cues
  and model keys are as pinned. `holds` (model 8 to 10) runs on through
  its 0.6 s dissolve into `source` to take time 10.62, past the mark
  `top`, inside `step-3`; `rise` (keys to the mark `fall`, 15) runs on
  through its 0.6 s dissolve into `rhythm` to 16.10, inside `step-4`. These
  are the take's: `recordCrossings` reports a continuation past a mark for
  every film since 2.5 (it read only takes before), and the tour's marks
  are now a take's. A crossing is a report, written on the outgoing shot's
  model and printed by `check`, which no frame reads (`movie.mjs`: it is
  kept out of the modules whose hashes key the shot cache) and the frames
  are the ones the loop gave: the take time a continuation poses is the
  loop's, at the same rate. No frame, camera or part place moved.

### 2.1, the invalid documents made from `tour` and `minimal`

The right number is **63**: 77 files in `js/fixtures/invalid/`, 14 made
from `count` or written as documents before this change (the seven
`take-*` of 2.1, the six of 2.2 and the two `time-mode-*` of 2.3, of which
`take-block-missing` is both), leave 63 made from `tour` (54) or `minimal`
(9). The list held 62 because `unknown-format`, also made from
`minimal`, kept passing: its format is read before the time mode, so it
was refused for its own fault and never waited. All 63 are written again.

Each fixture was compared with the document it was made from as committed
before this build. Beyond its fault, all of them carried the same drift
of older documents (an old `readiness` and revision, `spokenEnd` for
`narrationEnd`, the question shot on `playbill` before it was a reframe,
and so on), which no refusal names. Each is written again as the new
`tour.json` or `minimal.json` (with the take block, without
`model.timeMode`, `root` as before) with its one fault and nothing else,
its `name` and `must_mention` unchanged. 59 faults are the one or two
fields the fixture changed, applied at the same path; four needed the
shape the fixture was written against:

- `action-on-an-unplaced-element`: hook's second cue shows `title`, which
  hook does not place (the fixture's own `chapters`, written whole, made
  it look like `minimal`'s);
- `module-not-typescript`: the four `stage.tsx` of the stage block are
  `stage.py`;
- `typing-a-completed-panel`: push begins with a cue typing `code`
  through line 24 over 0.5 s, the panel source has already typed through;
  push's cues follow it, so the refusal names `cues[0].actions[0]`;
- `arrow-part-and-point`: push's arrow names a point beside its part; the
  fixture was written before push emphasised `Block`, its arrow push's
  second cue, so the emphasis is left out and the refusal names
  `cues[1].actions[0]` as it must.

`narration-end-not-true` and `reframe-without-a-shared-view` had their own
stale revision, left out like the rest.

Both runtimes refuse every one naming its words: Python,
`tests/test_fixtures.py` 84 passed (the 62 off the list); Node,
`test/movie-document.test.mjs` "every invalid fixture is refused by the
static checks, naming every word it must" passed. Read through
`check_document`, no refusal of the 63 names the take, the clock or a
time mode.

### Off the list: what each freed test needed

The four groups that waited for 4.1 are off `waiting.json`. Run once
they were off, before anything else was changed, the Python suite gave
`2 failed, 270 passed, 62 skipped` and the Node suite `Test Files 8
failed | 23 passed (31)`, `Tests 35 failed | 261 passed | 16 skipped
(312)`. Each failure, and what was done:

Python.

- `tests/test_watch.py::test_the_command_line_evaluates_again_when_a_module_changes_and_stops_cleanly`,
  run alone first under `timeout 120`: passed in 2.25 s, no child left.
  It hung before only because the seesaw never evaluated.
- `tests/test_evaluation.py::test_evaluation_opens_only_the_manifest_and_emphasised_excerpts`
  (filmed the loop to prove that evaluation opens nothing but the
  manifest and the excerpts an emphasis lights): written again on the
  take. Recording the take constructs the framework's simulation, which
  reads the project's `pyproject.toml` (and looks for one beside the
  model); the test now allows those two, as the counter's twin
  `tests/test_take.py::test_recording_reads_no_clock_randomness_network_or_cad`
  already does, and holds the rest to exactly the manifest and the
  excerpt as before.
- `tests/test_evaluation.py::test_model_block_and_paths_relative_to_root`:
  the readiness the take states.
- `tests/test_repository.py::test_the_manuals_examples_are_the_fixtures_code`:
  **on the list for task 5.2**, a new entry. It holds every line of the
  framework manual's examples (`packages/machinome/docs/howto/declare-a-movie.rst`)
  to the fixture project's code, and the manual shows the seesaw's take as
  it was, `class Playground(Loop):` with `marks = {...}` and the loop's
  readiness. The manual is outside this package and its movie pages are
  revised in 5.2.

Node.

- **The waiting list now names single Node tests too.** Three files that
  waited for 4.1 (`test/movie-document.test.mjs`,
  `test/pipeline/live.test.mjs`, `test/pipeline/movie-pipeline.test.mjs`)
  hold, beside the tests 4.1 frees, tests of a YAML episode that fail
  because an episode has no take and that task 2.8 names for deletion or
  rewriting. A file-level entry would have hidden the freed tests, so
  `waiting.json` takes a Node test as `<file>::<full name>`, as it takes a
  Python one: `vitest.config.mjs` leaves out of every project only the
  files without `::`, and a setup file of every project,
  `test/support/waiting.mjs`, skips a listed test in `beforeEach` with
  `context.skip(<task and why>)`, which the memo reporter lists under its
  note. The four YAML tests are a second group for 2.8. Proved on
  `test/movie-document.test.mjs`: `21 passed | 1 skipped`, the converted
  episode skipped with its task and reason.
- **The double follows the seesaw.** The viewer double's machine placed
  its part rects at the counter's `units` alone (`FOLLOWS`,
  `test/support/fixture-movie.mjs`) and refused to mount the tour ("the
  double's machine follows units, which its bank does not hold (rock,
  time)"); it now follows the first of `units` (0 to 9) and `rock` (0 to
  20) its take's bank holds, so a tour's part rect stands where the
  loop's time placed it (`rock / 20` is the loop's normalized time).
  Most failures of `browser/layout`, `reframe`, `stage`, `take` and the
  pipeline's tour and minimal began there.
- **The double draws its bank in its canvas's pixels.** It drew the bank
  as the canvas's CSS `outline`, an attribute of the page. On the tour,
  every pose at another instant changed that attribute, so the stage
  repainted the page ("a frame of the view alone at another instant
  requests no animation frame": 4 frames, not 0), and the outline's top
  edge lay in the band "a set with no Chrome draws no masthead" reads as
  the view's one flat colour (`191,90,253` beside `111,143,168`). Neither
  happens with a real viewer, whose bank changes nothing of the page's
  content. The double now fills a band along the bottom edge of its
  canvas's own bitmap in the bank's colour: two banks are still two
  pictures, and the page's content does not change with the bank.
- **API 29 for every tour.** The doubles `test/browser/stage.test.mjs` and
  `reframe.test.mjs` made for the tour declared API 28 and no machine; the
  tour now films a take, which needs API 29 and a machine answering its
  steps (the stage refused: "This movie needs Viewer API 29 for clocked
  take, ...; the selected viewer declares API 28"). Each now declares 29
  and carries `takeMachine` of the tour's take, a test's own options over
  them. The stage's refusal of an API 27 double names `Viewer API 29 for
  clocked take, highlight (shot source)` (it named API 28 and the
  highlight). The reason `clocked take` and the number are task 3.5's.
- `test/movie-document.test.mjs`: "movieViewerApi names every reason a
  movie needs Viewer API 28" written again as "... needs the Viewer API
  its take requires": the tour needs 29 for `clocked take` and its seven
  other reasons, the minimal for `clocked take` alone, a move to a camera
  with the mounted lens and up adds no reason, one to `side` adds `camera
  up/field of view (shot whole)`; "the refusal the stage shows a movie on
  an older viewer calls it a movie", the refusal names API 29 and
  `clocked take` first. (The previous builder left this test to 3.5; it
  is written here on today's API, and 3.5 changes its number and reason.)
- `test/browser/take.test.mjs`: "window.film.transport reports ... and
  null on a loop" written again on the seesaw's take: the tour's first
  view is posed through the transport too, which reports the seesaw's
  identity and the frame's bank, the take's initial bank at the tour's
  start (decision 9 lists this test). "a double whose machine follows no
  input ..." names the bank's ids with the clock, `crank, tens, time,
  units` (2.5: a bank holds `time`).
- `test/browser/stage.test.mjs`, besides the double: "a pose waits for
  what can change the picture" compares the two instants of `holds` by
  their bank and camera (it compared their loop time and camera; a view on
  a take has no time); "a view that leaves frees its instance ..." leaves
  out of each pose's calls the machine's restore of the frame's bank, as
  it left out the camera's `setView` (the double records that restore as
  `['restore', bank]`, beside a highlight's `['restore']`); "two views in
  one shot ..." and "no order of frames ..." name the frame they build by
  hand `invitation`, the shot its `tip.wide` is taken from (it was
  `two-views`). The stage's check of a view on a take finds the frame's
  shot to read its take time (`takeTimeOf`, `src/render.mjs`), and a
  name no shot has failed there with `TypeError: Cannot read properties of
  undefined (reading 'shot')`; named `rise`, the shot whose instant it is
  posed at, the frame took rise's elements as well (`pose` keeps the
  baseline's elements when the override's shot is the baseline's) and was
  refused, "Element did not reach the stage: tip.heading in rise". At an
  instant of rise, `invitation`'s take time is its first, 18 s, no mark,
  so the check holds each view to its own bank only, as the test means.
  **Finding for 3.5:** on a take, `takeTimeOf` throws a `TypeError` for a
  frame whose shot is no shot of the film, where it could refuse by name;
  only a test builds such a frame.
- `test/pipeline/live.test.mjs`: the counter's outline without `kind`;
  the tour's outline under `take`, with its length, marks and
  `/take.json`, which serves the seesaw's take document verbatim (it was
  `loop` with `kind loop`, and `/take.json` answered 404).
- `test/pipeline/movie-pipeline.test.mjs`: "the clocked take count ..."
  asserts the document names no time mode and no kind (it asserted
  `timeMode` `take`); "the speech step refuses what the load refuses
  without a take" refuses an export with a `program` block in the one
  form's words (`take: the export publishes no machine (its manifest has
  a program block): ... export the model again`) and a forged identity
  under `machine.identity` (it named `clocked.identity`).
- `test/browser/player.test.mjs`: **two tests on the list for 3.3**, a new
  group. "the take surface poses the counter's take on the viewer alone"
  fails because the outline's take entry has no `kind` since 2.5 and the
  player still attaches the loop transport to an entry without one, so it
  never reads `/take.json` (the previous builder recorded this in the
  player's code); "on the tour: ... and the loop on the take surface"
  passes its movie surface (dissolve, wipe, reframe, fade) and then waits
  for `#take/loop` with `kind loop`, which the tour no longer has. Both
  are task 3.3's tests and 3.5's player.

### 1.8, 2.1, 2.5 and 4.1 ticked

- **1.8**: the rewrites the previous builder made in
  `tests/test_declarations.py` (`Elsewhere`, `Marked` on takes of the
  counter) and `tests/test_evaluation.py` (the tour's model block without
  `timeMode`, `Elsewhere`) now run and pass, both files collected again
  (127 passed with `test_repository.py`); with them the evaluation's reads
  written again on the take (above). No Python test of the loop is left.
- **2.1**: the counter's export, `count.json` and its resolution made
  again from the one commit; every document of `js/fixtures/invalid/`
  written without `model.timeMode` and with a take block, the 63 from
  `tour` and `minimal` included.
- **2.5**: built in both runtimes by the previous builder; its time-mode
  tests in the files that waited are written again or deleted (above). What
  is left of the loop in tests belongs to other tasks: the YAML episode's
  tests (2.8), the player's loop surface (3.3, 3.5) and the loop transport
  (3.4, 3.5).
- **4.1**: both reds green; every test of `tour` and `minimal` passes with
  its shots unchanged, but the two player tests on the list for 3.3.

### Where the suites stand at the end

Python (`python -m pytest tests -q -p no:cacheprovider -rs`):

    333 passed, 1 skipped, 8 warnings in 29.13s

against `151 passed, 71 skipped` at the start of this part. The one skip
is `tests/test_repository.py::test_the_manuals_examples_are_the_fixtures_code`,
on the list for 5.2. No file is left uncollected.

Node (`npm test`, no bundle selected):

    Test Files  31 passed (31)
         Tests  290 passed | 22 skipped (312)

against 23 files, `214 passed | 16 skipped` at the start of this part (52
files run whole before the first part). The run before it, cold (no memo
hit: `vitest.config.mjs`, `test/support/` and the double changed), ran all
290 and failed two (the hand-built frames, above); the last run passed 63
slow tests from the memo, their inputs unchanged since they passed, and
ran the rest. Skipped: 16 of the viewer layer (no bundle), 4 YAML tests
(2.8) and 2 player tests (3.3). 21 files are on the list: 19 for 2.8 and
2 for 3.4.

The waiting list holds: 2.8, the 19 files of YAML episodes and the 4
YAML tests in files that otherwise run; 3.3, the two player tests of the
take surface; 3.4, `transport/take.test.ts` and
`test/browser/transport.test.mjs`, unchanged; 5.2, the manual's examples
test. Nothing waits for 4.1.

## Review of the seesaw's take and what it frees (21 December 2026)

Read and run again before the commit, by the session that assigned it.

- **The Python suite, run again**: 333 passed, 1 skipped (the manual's
  example, which waits for task 5.2), none failed (29 s). **The Node
  suite, run again**: 31 files, 290 tests passed, 22 skipped. Both are
  the builder's numbers.
- **The seesaw** read in the fixture project: one `Driver` (`rock`, 0 to
  20) in place of the time, the beam's angle the same formula of it, the
  lines of the excerpt unmoved; `Playground` a `Take` of four moves of
  five seconds with the marks `rise`, `top` and `fall` between them. The
  builder's reading of the pins is accepted as recorded: the model block
  and the take block changed, two crossing reports appeared in `tour`,
  and no frame, camera or part moved.
- **The waiting list** now holds what waits for the YAML form's removal
  (the 19 files, and four single tests in files this part freed), the
  transport (3.4), the player's take surface (3.3) and the manual's
  example (5.2). Nothing waits for 4.1.
- **Two things for the builder of group 3**, both the builder's findings:
  `takeTimeOf` in `src/render.mjs` throws a plain error for a frame whose
  shot is not in the film, where it could refuse by name; the player
  still attaches the loop transport when the outline's take has no kind.

## The YAML form removed (2.6 to 2.9)

Built on the same bench, branch `unified-model`, from `6d5e467a` with the
films' tree clean. Nothing was committed, pushed, published or installed; no
git command that changes anything was run in the bench's repository. Python
on the bench's venv, Node with the bench's own `node_modules`, one test
process at a time.

### Where the suites stood before anything was changed

Python (`python -m pytest tests -q -p no:cacheprovider -rs`, from
`packages/machinome-movie`):

    333 passed, 1 skipped, 8 warnings in 28.04s

the one skip the manual's example (5.2). Node (`npm test`, no bundle
selected):

    Test Files  31 passed (31)
         Tests  290 passed | 22 skipped (312)

the 22 skipped: 16 of the viewer layer, 4 YAML tests (2.8), 2 of the player
(3.3); 21 files on the list, 19 for 2.8 and 2 for 3.4. The review's numbers.

### 2.6, the command refuses a YAML episode

`tests/test_command.py::test_a_yaml_episode_is_refused_by_name_before_node_is_sought`
(new): `check`, `speech`, `preview`, `render`, `build` and `live` given
`film.yaml`, and `check` given `film.yml`, with no Node on the PATH, the
Node side's dependencies not installed and no file of that name, each exit 1
with the one line `Error: film.yaml is a YAML episode, a form machinome movie
no longer reads: a film is written as a Python movie, given as its project
directory and the movie's name, or as the document machinome movie evaluate
writes`, and no Node is run. Red on the unchanged command:

    E   - Error: film.yaml is a YAML episode, a form machinome movie no longer reads: ...
    E   + Error: the Node dependencies of machinome movie are not installed; run: machinome movie setup
    1 failed, 17 passed in 6.24s

(with the dependencies marked installed, it is Node's absence that is said
first). The eleven tests that gave `film.yaml` to the fake Node to prove the
arguments the command passes give `film.json`, their assertions unchanged;
`test_a_directory_needs_a_movie_and_a_file_takes_none` writes `film.json`.

The refusal was built at once (it is 2.9's, but the Python side has no
episode path a test of 2.8 needs): `refuse_a_yaml_episode` in
`machinome/movie/cli.py`, called first in `Movie.node` for every verb that
takes a source, before the dependencies and Node are sought; it reads the
name alone (a directory whose name ends `.yaml` is not refused). `SOURCE`
names a movie document or a project directory, and the refusal of a movie
name after a file says "a movie document stands alone". Green:
`tests/test_command.py tests/test_cli.py`, 23 passed.

### 2.7, the Node side's refusal and the kind `paper`

Written:

- `test/pipeline/movie-pipeline.test.mjs`, "every command refuses a YAML
  episode by name, reading nothing of it, and live serves nothing" (new, in
  place of the YAML episode's pipeline, which 2.8 deletes): an
  `episode.yaml` in a throwaway project whose `production` names no file;
  `check`, `speech`, `preview`, `render` and `build` through
  `bin/videomaker.mjs` each exit 1 printing exactly the Python command's
  line (without its `Error: ` prefix, which the Python command adds to all
  its refusals), and `live` exits 1 with the same line and no `Live:`.
- `test/repository.test.mjs`, "the manual and the records say how a film
  is served live": the usage lines are `videomaker check|speech|preview|
  render|build MOVIE.json ...` and `videomaker live MOVIE.json ...`, and
  the script names no `EPISODE` and no `.yaml|`.
- `test/movie-document.test.mjs`, "a project set may take the kind paper,
  which the tool does not ship; paper without a module is refused naming
  the shipped sets": the tour with a set `paper`, `paper-split` or
  `source-only` carrying `module: stage.tsx` passes `checkMovie`; with
  `paper` and no module it is refused naming `stage.sets.paper`, `frame`
  and `split`.
- Python: `tests/test_declarations.py::test_a_project_set_may_take_a_kind_the_tool_does_not_ship`
  (`class Paper(Set)`, a `kind = "paper-split"` and `class SourceOnly(Set)`,
  each with its module) and
  `tests/test_fixtures.py::test_a_project_set_may_take_the_kind_paper_and_paper_needs_its_module`
  (the tour's document through `check_document`, as the Node test).

Red, Node (`npm test -- test/movie-document.test.mjs test/repository.test.mjs
test/pipeline/movie-pipeline.test.mjs -t ...`), `Tests 3 failed`:

    Error: stage.sets.paper: paper is a set the tool ships; a project set takes another kind
    AssertionError: the usage line
    AssertionError: check
    + "ENOENT: no such file or directory, realpath '/tmp/videomaker-project-Rjl75g/no-such-production.yaml'\n"

(the episode's production file read). Red, Python, `2 failed`:

    MovieError: Set Paper: its kind paper is a set the tool ships; name the project's set differently or write kind = "..."
    MovieError: stage.sets.paper: paper is a set the tool ships; a project set takes another kind

The `paper` without a module was already refused naming the three words in
both runtimes: that half is green before and after.

### 2.8, the episode tests written again on movie documents, then deleted

The order inside each file: the tests on movie documents written and seen
green with the loader still in place (`src/episode.mjs` untouched until
2.9), the episode's tests deleted in the same file, the file taken off the
waiting list. A test file rewritten in place keeps its name. The pure tests
build their resolved movies with one helper, `test/inline-movie.mjs`
(`inlineMovie`: shots given by their lengths, the take one step of 20 s
moving `crank`, so a view's `bank.time` is its take time, as
`timeline.test.mjs` builds its own), kept outside `test/support/` so it is
not an input of every slow test's memo key.

**`test/workflow.test.mjs`**: 3 tests, green (`Tests 3 passed`).

- Written again on an inline movie of two chapters: "the take time follows
  the shot's model, the camera mixes along its move and a cut shows the
  next view's layers" (7 assertions of "video clock maps to model seconds,
  camera interpolates and cuts restore visibility": `bank.time` 10 at 1 s
  where the episode's normalized time was 10/296, the camera `[5,0,10]`
  between a and b, `[['Frame']]` hidden, the cut at 2 s to `second` with
  nothing hidden, 12 at 3 s, 4 s outside the film); "model keys
  synchronize stroke boundaries with spoken cues" (2: 10 at 1.5 s, 11 at
  1.75 s); "captions follow supplied speech timestamps" kept as it was (it
  never loaded an episode: `captionsFromAlignment`).
- Deleted, nothing replaces them: "YAML refuses duplicates, tags, aliases
  and non-string keys" (`parseSource`); "stale model duration, gaps and
  unknown layers fail before rendering" (the loop's length is gone; a
  movie's shots are lengths and cannot leave a gap; a view hiding an
  unknown layer is refused for a movie by `invalid/view-layer-unknown`);
  "0.2 episodes are unchanged", "constant up and field of view are
  unchanged", "0.2 and 0.3 frames are unchanged" and "a converted 0.2 frame
  is pinned whole" (the formats' and the conversion's pins).

**`test/text-animation.test.mjs`**: 2 tests, green (`Tests 2 passed`), on
the minimal fixture document with its chapter rewritten (30 fps, a project
set of four slots, three titles) and resolved by `resolveMovie` against a
take of its narration, 1/20 s a character.

- Written again: "spoken, even and title reveals give the same frames every
  time, and a plain title stays as authored" (the 10 frame assertions of
  "0.4 measured, even and title frames are deterministic, while plain
  frames stay authored": 2 words revealed as spoken and 2 evenly at 0.8 s,
  3 words, the title's opacity 1, 0 and 0.5, its state whole, the frame
  twice identical, a plain title whole in its slot); "a title's entrance,
  exit and even reveal are refused by name when they cannot be drawn" (the
  five of "0.4 closed fields, position rules, durations and title overlap"
  that a movie shares: a `draw` entrance on a title, an entrance or exit of
  no duration, an even reveal longer than its cue, an unknown easing).
- Not written again: `requiredViewerApi` (the episode's API; a movie's is
  `movieViewerApi`, proved in `movie-document.test.mjs`); "Word timing is
  not resolved: shot first" (a movie's spoken reveal is resolved against
  its take by `resolveMovie`, and a chapter without one is refused by "a
  chapter that needs a take and has none is refused ..."); an enter and a
  leave overlapping each other (a movie holds each to its cue, not their
  sum); a subtitle, enter or leave refused by a title's position (the paper
  sets' positions); two titles overlapping in one position (a movie refuses
  overlapping shows of one element only, the third thing task 5.2a
  records).
- Deleted, nothing replaces them: "new text fields require 0.4, while older
  unknown fields remain ignored", the closed fields of "0.4 closed fields
  ...", "0.4 closes entrance, exit, code, typing and emphasis fields without
  closing old code", and "the literal 0.3 frame with three overlay positions
  and typed Python remains pinned" (text-animation "Older episodes are
  handled explicitly", removed; a movie's closed fields are its schema's,
  proved by `invalid/action-field-unknown` and `element-field-unknown`).

**`test/keyframes.test.mjs`**: 3 tests, green (`Tests 3 passed`), on the
restaged Revolutions shots as an inline movie of one chapter (a take of
1460 s; the genome shot's camera keys a view's `move` to `linkage` until
9.615 s, eased out).

- Written again: "a camera move follows its ease, position, target, field
  of view and up alike" (all of "a camera move follows the ease of the key
  it ends at ...": camera, target and field of view at seven instants, out
  against smooth in the first second, the exact hold after the move, a
  linear move's constant speed, the up eased in to `rolled`, the field of
  view eased in to `tight`); "model time follows the ease of the key it
  runs to, meets every key and never runs back" (the take time of every
  frame against `keyedValue` of the shot's keys, every key met, in leaving
  the hold from rest and out arriving at rest, and for every easing of
  `EASINGS` the take time never running back and never leaving its keys'
  interval). The episode compared normalized times exactly; the bank's
  clock is compared within 1e-9, since the pose rule reaches it through
  the take's step. Red-free: the move's weight first written as
  `local/9.615` differed from the frame's `(start+local-start)/9.615` in
  the last bit of one up vector; the test now computes it as the frame
  does, as the episode's did.
- "ease is refused ... when unknown ..., naming the shot": its unknown
  easings written again on an unresolved movie through `checkMovie`
  ("an unknown easing of a model key or a move is refused naming the shot
  and the field": `model.keys[1].ease` `ease-out`, `cues[0].actions[0]`
  `bounce`). An ease on a first key is refused only by the episode's
  loader; a movie has no such rule and none is added.
- Deleted, nothing replaces them: "a 0.4 episode without ease gives the
  frames of the same episode in 0.3", "ease is refused outside format 0.4"
  (its format half), "in format 0.4 a shot, its simulation, its keyframes
  and its camera keys refuse unknown fields" and "0.4 means everything 0.3
  means, and needs no newer viewer for easing" (keyframe-easing "Format
  0.4, and older episodes unchanged", removed).

**`test/camera.test.mjs`**: 3 tests, green (`Tests 3 passed`), on inline
movies whose view moves from `wide` over the first 2 s of shot `narrow`.

- Written again: "field of view eases between cameras and holds after the
  move" (all 6 assertions of "field of view eases between presets and
  holds after the last key", the same numbers: 28.5 at 1 s, 37 − 17 ×
  0.15625 at 0.5 s, 20 after, held into the chapter's next shot); "up is
  mixed by direction and is always a unit vector" (all of "up interpolates
  by direction ...", the held up `[1,0,1]` carried as written by a second
  chapter's view at `rolled`); "a move to a camera whose up lies along the
  view direction is refused, naming the shot" (the `along` case of
  "impossible or unsupported camera moves are refused"): `checkFilm`
  refuses it `in shot narrow (places.stage) at 1.90 s`, the instant the
  episode named.
- Deleted, nothing replaces them: the 0.2 refusal of a change of lens
  within a shot, the up reversed between two keys (an episode's check
  only; design, Risks) and "any change of up or field of view requires
  Viewer API 28" (`requiredViewerApi`; a movie's reasons are
  `movieViewerApi`'s, in `movie-document.test.mjs`).

**`test/transitions.test.mjs`**: 7 tests, green (`Tests 7 passed`), on an
unresolved movie document built in the test (`movieDocument`, added to
`test/inline-movie.mjs`) of five chapters of one shot each, the episode's
five shots with the same lengths, models, cameras and joins, resolved by
`resolveMovie` (no spoken anchor, so no take) and framed with its excerpt.
The pawls shot's overlays are two titles in a project set's slots, its
highlight, arrow and label view actions; its label, at a point in the
episode, is on the part `Frame` (a movie's label takes a part only, the
first thing task 5.2a records).

- Written again, every assertion kept: "a movie joining shots by every
  kind resolves, and the incoming timeline is untouched" (every frame
  against the same movie without joins, `checkFilm` accepting it);
  "progress follows the named easing ..."; "the outgoing shot continues
  past its end ..." (the take time on the view's bank in place of the
  normalized time, within 1e-9; the camera held where the move ended in
  place of the episode's `cameraAt` of its keys); "fades: through the
  colour ..."; "an outgoing model that would run past the export is
  refused; a held one at its end is not" (the movie's words: "... end its
  model earlier", where the episode said "simulation"); "the end slope of
  each curve ..." (it never loaded an episode).
- "invalid transitions are refused before rendering, naming the shot",
  written again in the movie's terms: "invalid joins are refused before
  rendering, naming the shot; a join longer than the shot before it is
  not" (13 refusals through `resolveMovie`: an unknown easing of a
  transition and of a fade-out, a transition's and a fade-out's colour,
  the default colour `style.background` named by the fadeIn and by the
  fade, a duration under two frames and of zero (the schema's `greater
  than 0`), a transition, fade-in and fade-out longer than their own shot,
  a transition on the first shot; and a 4.5 s dissolve out of the 4 s code
  shot accepted). Not written again: the format gates, the closed fields
  of a transition, fadeIn and fadeOut, `kind` and `direction` and `color`
  on the wrong kind (a movie's are its schema's: `invalid/transition-unknown`),
  `fadeIn` not on the first shot and `fadeOut` not on the last (a movie's:
  `invalid/fadein-not-first`, `fadeout-not-last`), and the episode's sum of
  a shot's join and fade-out (a movie accepts them overlapping:
  `movie-document.test.mjs`, "an incoming join overlapping a fade-out is
  accepted").
- Deleted, nothing replaces it: "transitions raise no viewer requirement"
  (`requiredViewerApi`; shot-transitions "Older episodes are unchanged",
  removed).

**`test/highlight.test.mjs`**: 1 test, green, on an inline movie whose view
highlights from 0 to 2 s and 2 to 3 s of a 4 s shot, a second shot after.

- Written again: "the active highlight is emitted with explicit others and
  colour, and ends at its cue or cut" (its 4 assertions, the same values).
- Deleted: "invalid highlights are refused before rendering, naming the
  shot" (the episode's; a movie's highlight of an unknown part is refused
  by `invalid/unknown-part`, overlapping highlights of one view by
  `movie-document.test.mjs`, "two highlights of one view overlapping in
  time are refused naming both"; a highlight of a hidden part is not
  refused for a movie, the first wart of task 5.2a); "highlights require
  Viewer API 28" (part-highlighting "Older episodes and older viewers are
  handled explicitly", removed).

**`test/annotations.test.mjs`**: 3 tests, green (`Tests 4 passed` with
highlight's), on an inline movie whose view shows an arrow on a path and a
label on a layer.

- Written again: "an arrow on a path and a label on a layer are emitted
  only while active" (its 7 assertions on the marks, the place and offset
  now the view box's fractions as written, where the episode's were the
  safe area's converted into the paper set's box). Its label aimed at a
  world point is not: a movie's label takes a part only (task 5.2a, known).
  "marks need the Viewer API a take requires, confirmed from the bundle
  banner by check" (`viewerApiFromBanner` and `confirmViewerApi` kept on
  the take's API, `movieViewerApi` giving `{api: 29, reasons: ['clocked
  take', 'marks (shot pawls)']}`; 27 read from a banner, none from a
  bundle without one, 28 refused, a missing banner or bundle refused, 29
  and 30 confirmed); "the viewer refusal calls a movie a movie"
  (`viewerApiRefusal` whole, and `confirmViewerApi`'s refusals name no
  episode). They pass `'movie'` explicitly until 2.9 removes the subject.
- Deleted: "invalid annotations are refused before rendering" (a movie's:
  `invalid/arrow-part-and-point`, `unknown-part`, `label-draws-in`; a mark
  on a hidden part is not refused for a movie, task 5.2a); the episode's
  half of "the viewer refusal calls an episode an episode and a movie a
  movie" and "a 21 episode never needs the bundle" (part-annotations
  "Older episodes and older viewers are handled explicitly", removed).

**`test/graphic-overlays.test.mjs`**: 8 tests, green (`Tests 8 passed`).
The marks are a movie's view actions in one chapter (`movieDocument`,
resolved by `resolveMovie`): a ring on a path, a ring on a two-path layer
with padding 0.02, an arrow drawn on, a label fading in and out.

- Written again, their assertions kept: "rings are emitted with explicit
  padding, and end at their until" (of "a 0.4 episode with rings ...
  validates ...": the resolution accepting it, the two rings whole, the
  first gone at 1 s; the padding the view box's fraction as written, 0.01
  by default); "opacity and drawn fraction follow the entrance and exit
  through their easing" (all 20 of its assertions and the loop over
  `EASINGS`, the arrow's place and the label's offset as written); "into a
  transition, a mark that leaves is gone, and one that does not continues
  at full strength" (all, the plain shot joined by a 1 s dissolve).
- "invalid rings, entrances and exits are refused ...": what a movie
  shares written again through `resolveMovie`, "rings, entrances and exits
  a movie cannot draw are refused before rendering, naming the shot and the
  mark" (11 refusals: a ring at a point, a ring with text, padding on an
  arrow, entrance kind `scale`, exit kind `draw`, a label drawn on, unknown
  easings of an entrance and an exit, an entrance under two frames, an
  entrance and an exit longer than their cue; and an entrance and exit
  filling the cue accepted). **Finding:** a ring given a point, and an
  arrow given `padding`, are refused by the schema naming the shot and the
  action but saying `Missing field: camera` (the first branch of the
  action's schema it tried), not the field at fault; the two refusals are
  held to name the action only. Not written again: the padding's range
  0 to 0.25, a mark on a hidden part, and an entrance and exit refused for
  their sum (none is a movie's rule: task 5.2a's first two warts; a movie
  holds each to its cue).
- Kept as they were: "simultaneous fades preserve an opaque intervening
  label ..." (`fadeSubsets` on a hand-built frame, its set named `frame`
  where it said `paper`) and the three proofs on synthetic images
  (`proveMark`).
- Deleted, nothing replaces them: "a 0.4 cue without enter, leave or
  padding is emitted exactly as the same cue in 0.3", "rings, padding,
  entrances and exits need format 0.4", "rings and entrances need no newer
  viewer than annotations do" and "the annotated 0.3 frames, and the same
  fixture in 0.4, are unchanged" (graphic-overlays "Older episodes and
  plain 0.4 marks are unchanged", removed).

**`test/source-only-shots.test.mjs`** and
**`test/browser/source-only-browser.test.mjs`**: deleted whole, off the
list, nothing replaces them (`source-only-shots`, removed whole). They
proved the episode's `layout: source-only` (its format gate, its refusals
of a view's annotations, highlight and pictures, the shot cache keying a
changed layout) and the shipped `source-only` set in the browser (literal
typing, the overflow refusal, the panel's check, the source/model joins'
same-instant pixel rules, the split's changed lens proved by projection),
all on episodes. A movie's source panel alone in a slot is proved by the
narrated-source-scenes tests (`pipeline/source-scenes.test.mjs`, below).

**`test/words.test.mjs`**: 13 tests, green (`Tests 13 passed`). Its nine
tests of the word functions themselves (`splitWords`, `spokenOnsets`,
`resolveEmphasis`, `evenCount`, `activeEmphasis`, `fadeOpacity`) never
loaded an episode and are kept as they were. The four that built their
films with `episodeFilm` are written again on resolved movie documents
(`movieDocument` resolved by `resolveMovie` against a take of the
chapter's narration, or `inlineMovie`):

- "an astral source character before a token does not make an already
  typed word appear untyped": all 5 assertions (the take's checksum
  recorded by `resolveWordTiming` for the shot, the onset at 1 s and the
  clear at 2 s, the emphasis lit at UTF-16 offsets 6 to 16), with
  `checkFilm` accepting the token as typed;
- "a lower render fps refuses words with no delivered frame": all three
  (30 fps accepted, 10 fps refused, two words arriving together accepted);
  the refusal names `shot short, cues[0].actions[0]` where the episode
  named `overlay #0 in shot short`;
- "silent build reads measured timing from cache and refuses a missing
  take without generation": the one read, the recorded checksum, the
  refusal of a missing take, a narrated build reading nothing and recording
  nothing; the onsets are the resolution's (`resolveMovie`), which the
  command's timing leaves as they are, so the episode's "no onsets before
  speech" has no movie counterpart;
- "resolved emphasis refuses a word not typed at onset, and lights each
  word from its onset to the phrase's end plus the hold": the untyped word
  refused by `checkFilm` naming the shot, `words[0].token` and the word; the
  onset at 1 s and the clear at 1 + 2.8 s. **Finding:** the episode
  refused two emphasis cues of one panel overlapping in time ("Emphasis
  cues overlap in shot source"); a movie accepts them (probed: two
  overlapping emphasize cues pass `resolveMovie` and `checkFilm`). No
  movie rule is added; the assertion is not written again.

**`test/review-samples.test.mjs`**: 12 tests, green (`Tests 12 passed`),
every one written again on inline resolved movies (one chapter per shot,
the shots A, B and C of 1.45, 2 and 1.05 s, B in by a 1.3 s dissolve and C
by a 0.5 s fade, as the episode's), a measured word's onsets and an
emphasis's instants written on its action as resolution writes them, a
take's checksum recorded for the shot that reads one (visual-review-packs
"Render records resolved review events"):

- "frame requests and shot keys are deterministic and untouched by
  planning": the three movies in place of `base02`, `cues03` and the
  typed 0.4 episode (plain; an arrow and a highlight; a typed source
  panel), each planned and fingerprinted twice;
- "fractional global requests pair a join, measured word, source token and
  clearing exactly": every assertion, the source emphasis's
  `authoredIndex` now 2 (its cue's index in the shot) where the episode's
  was its emphasis list's 0, and the elements `B.words` and `B.code`. The
  episode's "a document's cue, which has no YAML authored index, is
  labelled by its index in its shot" asserted exactly those two indices on
  the converted film with the episode's indices stripped; on a movie they
  are this test's own, so it is folded in here;
- "identical even reveals on two titles retain two cue identities, not
  text-based identity" (two titles `first` and `second` of the same words,
  `B.first` and `B.second` at cue indices 0 and 1, as the task says);
- "different shots keep cue index zero distinct ...", "two measured words
  resolved onto one global frame ...", "fade samples its selected side
  ...", "film and shot ends use filmed indices ...", "back-to-back
  dissolves ...", "fadeIn and fadeOut each retain ...", "emphasis clearing
  on continued outgoing shot ...", "a frame-zero reveal ..." and "coarse
  render grid keeps fade-delayed first incoming picture ...": every
  assertion, the same indices.

**`test/movie-document.test.mjs`**: "a YAML episode is one chapter per
shot, its offsets bit for bit, its duration a whole number of frames"
deleted, nothing replaces it (movie-document "A YAML episode loads into the
same resolved shape", removed), with its imports (`validateEpisode`,
`episodeFilm`, `outputShotUnits`) and its entry on the list. A movie's
offsets bit for bit are this file's "a shot reads its chapter's take at
the chapter's offset" and "an anchor on a cut made of literal durations
lands exactly on it". The file runs `21 passed`, and fails only 2.7's red
of the kind `paper`, which 2.9 turns green.

**`test/pipeline/pictures.test.mjs`**: 14 tests, green (`Tests 14
passed`). A movie's media are loaded as its load loads them
(`loadPictures` of `{source: 'movie', stills, clips, paths}`, the project
directory its repository), its picture shown by a `picture` element in
slot `plate` of a project set, enlargement and views checked by
`checkEnlargements` and `checkPictureViews` against a slot box given as the
stage's measurement reports it, clips decoded by `extractClips` over
`clipUses` of the film.

- Kept as they were (no episode): "clips choose the frame on screen ...",
  "clip probe normalizes first PTS ...", and "sample-and-hold cadence ..."
  but for its two lines on `clipCadenceForCue` (the episode's cue reader;
  the same numbers are its `clipCadence(..., .4)` line above them).
- Written again, their assertions kept: "picture geometry fits, covers,
  holds and keeps zoom fixed point" (the paper set's `STAGE_AREAS` are
  gone; the same two boxes written as the test's own, the four
  `pictureRect` results unchanged); "loading a movie's media probes real
  files, hashes and committed status; its slot's box refuses unallowed
  enlargement" (the probe's size, committed status, SVG format and clip
  timestamps; the still refused at an allowance of 1 and accepted at 20 in
  a full-frame box, `peak 13.50×`; the clip decoded once, its index of 5
  frames or more); "media loader accepts three raster formats and an
  internal SVG paint reference" and "media loader refuses escape, wrong
  bytes, animated and scripted stills, and incomplete provenance" (the
  same media, every refusal, on the movie's load); "enlargement is
  explicit, a smaller slot enlarges less, and a larger output is checked
  again" (of "museum enlargement is explicit ...": 1.38× refused at 1 and
  accepted at 1.4, 0.87× in the smaller box, refused in the box measured
  at a 3840-pixel output, 1.66× with a 1.2 zoom refused); "a moving view
  is checked between valid keys ..." and "a zoom that exposes a plate at
  its ending key is refused" (`checkPictureViews` in the full-frame box);
  "real 30 fps PTS ticks ..." (the movie's load); "a clip must cover the
  cue and the outgoing join's continuation, even if it leaves"
  (`checkFilm` with the clip's probed end: an exact 2 s clip accepted, a
  fade or dissolve after it, leaving or not, and an in-point of 1 s
  refused); "fractional picture boundaries and outgoing continuation
  preserve a still or advance a clip" (all 7, on frames); "extraction uses
  only source frames whose presentation instants precede the exclusive cue
  end" (frames 3, 4 and 5).
- Deleted, nothing replaces them: "picture cue structure is closed and
  format-gated without changing old frames" (a YAML shot's picture cues,
  their format and areas; a movie's picture fields and view keys are its
  schema's and `checkMovie`'s, `invalid/picture-still-unknown`) and "older
  production media maps are ignored ..." (stills-and-clips "Format 0.4
  only; older episodes unchanged", removed).

**`test/movie-project.mjs`** (new helper, outside `test/support/` for the
memo's sake): `movieProject`, the movie's counterpart of
`test/support/yaml-project.mjs`. It writes a movie document into a
throwaway Git project beside an export of a machine of one driver `crank`
(identity `machine`, clock `time`, the take `movieDocument` writes), pins
the export to the project's commit, and loads it with `loadMovie` as the
command line does; `commit()`, `setManifest()`, `write()`, `film()` and
`pending()` (`pendingMovie`) as the YAML helper's.

**`test/pipeline/speech.test.mjs`** (it ran: speech needs no take): 8
tests, green (`Tests 8 passed`), every one on a one-chapter movie document
in a throwaway project, its take cached at the key `pendingMovie` gives
before the document is loaded:

- every assertion kept of "cached speech overflow is refused ..." (the
  movie's words, "Narration exceeds chapter timing; revise the movie", where
  the episode's said "shot timing; revise YAML"), "cache-only rendering
  refuses missing speech ...", "corrupt cached speech is refused ...", "word
  timing reads only the exact cached take ...", and the three tests of the
  key's lookup;
- "speech leaves its cached take and written captions when measured text
  differs from the take" written again as "a take whose measured text
  differs from the narration is refused at the load, and the take is
  kept": a movie's spoken reveal is measured when the document is
  resolved, so the refusal comes at the load, in the same words (`Missing
  spoken phrase in recorded speech: chapter hook, shot hook,
  cues[0].actions[0], reveal (Hello.)`), and the take's bytes are kept. Its
  assertion that `captions.srt` was written before the refusal has no
  movie counterpart: the load refuses before speech writes captions.

**`test/pipeline/source-scenes.test.mjs`**: 5 tests, green (`Tests 5
passed`).

- "typing follows local time, holds between cues, restores and escapes
  markup" written again on a movie document in a throwaway project (a
  source panel of lines 10 to 11 typed by two `type` actions at 1 s and
  5 s, over 2 s each): all 9 frame assertions kept. Its "same rules as the
  YAML validation states them" (`validateCode`, the episode's) written as
  the load's: a panel left incomplete is refused naming the shot,
  `places.left`, `code` and `complete`. **Finding:** the episode refused a
  typing cue starting before the one before it ended (`/typing/`); a
  movie's typing actions chain, each starting where the one before stopped,
  and the load accepts a type action at 2 s while the one at 1 s runs to
  3 s. Not written again; no rule added.
- "source excerpts match pinned Git bytes ..." kept, its film given the
  movie's paths (`base` in place of the episode's `production`).
- The other three never loaded an episode, kept as they were.

**`test/browser/browser-seam.test.mjs`**: 3 tests, green. Its fixture, the
one-shot YAML episode, written again as a one-shot movie document in a
throwaway project, drawn by a Viewer API 29 double whose machine is the
take's (`writeViewer`, added to `test/movie-project.mjs`); every assertion
of the three tests kept.

**`test/pipeline/provenance.test.mjs`**: 2 tests, green (`Tests 2 passed`,
17.8 s). Its fixture, a two-second YAML shot with every release field set,
written again as a movie document of one chapter carrying the same
`release` block (`movieProject.write` resolves its description template
against the project as it does the excerpts and media), committed with the
project, the export pinned to the commit before it and the viewer double
(the take's machine) in the ignored export directory. Every assertion of
both tests kept: the project tree's and the export's lines of `check`,
`render` and `preview`, the manifest's and the report's provenance, the
release issues, the four frames captured then reused, the common key, and
the refusal of an export with no source.

**`test/pipeline/review-pack.test.mjs`**: 18 tests, green (`Tests 18
passed`). Its 14 tests of the standalone review pack read a manifest and
an encoded film and never loaded an episode: kept as they were. Its
`renderFixture`, the two-shot YAML episode joined by a dissolve and drawn
by a hand-written API 28 viewer that posed by `setTime`, written again as a
two-chapter movie document in a throwaway project, the second shot in by a
1 s dissolve, drawn by the viewer double of its take (API 29); the four
tests on it ("render writes a review-samples-v1 plan on a cold capture and
on a full shot-cache hit", "a warm full shot-cache hit still records the
resolved review plan", "automatic pack failure warns after a good film and
standalone retry succeeds", "render CLI exits zero with a published film
even when its automatic pack fails") keep every assertion: four frames, a
join label, four reused, the warning and the standalone retry, the command
line exiting 0 on the movie document.

**`test/pipeline/incremental-rendering.test.mjs`**: 20 tests, green
(`Tests 20 passed`, 201 s; the one with no line in the run's list, "a
pre-resolved measured cue cannot hide its now-missing cached speech take",
run alone: `1 passed | 19 skipped`). Its fixture, a four-shot YAML episode
in the paper sets drawn by a hand-written API 28 viewer posing by
`setTime`, written again as a four-chapter movie document (`a`, `b`, `c`,
`d`, 2 s each, the model 0 to 8 s, `b` showing the title `BEFORE` in its
headline, `c` in by a 1 s wipe) in a throwaway project holding the tour
fixture's stage module and stylesheet, its shots in the set `playbill`,
drawn by the viewer double of its take (`writeViewer`;
`movieProject.write` now also resolves the stage's module paths against
the project). Each edit of the episode is the same edit of the movie: the
title's text, a lens on `b`'s view, two source panels typed and a second
title revealed evenly (in the plate and the aside), each kind of join on
`c`, a still and clips shown in a chapter's plate, the release's URL, the
boundary between `a` and `b` moved to 1.3 s and 1.45 s, the style's
accent, the sets' `series` prop (the episode's `series`), the viewer's
bytes, the export's manifest, the width, the fps and `d` made 4 s long,
`b`'s narration and its title revealed as spoken. Every assertion kept;
three read the movie's terms: the fractional request's `b.view`
`bank.time` 1.5 where the episode's normalized `time` was 1.5/8; the
excerpt names `sample-a` and `sample-b` (a movie's names are slugs); and
"a pre-resolved measured cue ..." loads the movie with its take installed
(a movie's spoken reveal is resolved at the load), then deletes the take
before rendering, where the episode loaded without one and forged the
onsets: the render refuses in the same words (`Word timing needs cached
speech for shot b; run the speech command first`).

**`stage/stage.test.tsx`**: 19 tests, green (`Tests 19 passed`; 20
before). Deleted: "the paper sets draw their masthead from props only, and
every indexed slot" (react-stage "The tool ships two sets and four
elements": the paper sets go), with the paper sets of the test's config.
The tests that drew a title, a picture and the purity frame B in `paper`
draw them in the test's own set `board` (slots `stage`, `title`, `plate`,
defined beside `bill` and `bare`), every assertion kept.

**`test/pipeline/movie-pipeline.test.mjs`** and
**`test/pipeline/live.test.mjs`**: deleted, nothing replaces them but 2.7's
refusal: "a YAML episode keeps its take keys, captions, measured words and
frames" and "the YAML fixture episode is checked, previewed, rendered twice
and reviewed" (with their helpers `YAML_SHOTS`, `yamlFixture`,
`installYamlTakes` and the base's literal pins `BASE`), and "a session on
the YAML episode reloads when its production settings change, and refuses
an excerpt source that left its pin" (live-preview "A change to a film's
inputs reloads it…": its `production.yaml`). In their place stands "every
command refuses a YAML episode by name, reading nothing of it, and live
serves nothing" (2.7). The second group of 2.8 on the waiting list is gone.
The two files' headers name the movies alone, and the other loads of a
`.json` document in them call `loadMovie`.

**The tests that imported `loadEpisode` only to load a `.json` document**
(`test/browser/layout`, `player`, `reframe`, `stage`, `take`,
`test/viewer/real-viewer`, `test/viewer/take`, and the two pipeline files
above) import `loadMovie` from `src/movie.mjs`; nothing else in them
changed.

**Helpers**: `test/frame-fixtures.mjs` deleted (nothing imports it: its
episodes `base02`, `order02`, `lens03`, `cues03`, `cuesManifest` and its
conversion readers `yamlFrame`, `viewAt`, `placeInBox`, `offsetInBox`,
`paddingInBox` went with the tests rewritten above; `element` is
`test/inline-movie.mjs`'s); `yamlEpisode` of `test/project-fixture.mjs`
deleted (nothing imports it after the two pipeline files), the file's
header naming the tests that share it. `test/support/yaml-project.mjs`
stays while `test/browser/render.test.mjs` imports it.

### Where this part stopped, and why

This part stops at a file boundary of 2.8, as its assignment allows when
the builder's context runs short: **every file of 2.8's list is done but
`test/browser/render.test.mjs`** (17 tests of the YAML episode drawn in the
paper sets, through `test/support/yaml-project.mjs`), which stays on the
waiting list for 2.8. Because the order of 2.8 binds (every episode
assertion written again before anything of the loader is deleted), **2.9
is not started** but for the Python half of 2.6's refusal, built with 2.6
(above): `src/episode.mjs`, the formats, the paper sets, the commands'
episode branches and the `yaml` dependency are as they were. No test pins
`package-lock.json` to `package.json` (`tests/test_command.py` copies it,
the memo keys on its bytes), so 2.9 need put nothing on the list for the
lock.

The reds of 2.6 and 2.7 that only 2.9's build turns green are on the list,
in a new group for 2.9, each by its full name: in Node, "a project set may
take the kind paper ..." (`movie-document`), "the manual and the records
say how a film is served live (live-server)" (`repository`, the usage
line) and "every command refuses a YAML episode by name ..."
(`pipeline/movie-pipeline`); in Python,
`test_declarations.py::test_a_project_set_may_take_a_kind_the_tool_does_not_ship`
and `test_fixtures.py::test_a_project_set_may_take_the_kind_paper_and_paper_needs_its_module`.

### Where the suites stand at the end of this part

Python (`python -m pytest tests -q -p no:cacheprovider -rs`):

    334 passed, 3 skipped, 8 warnings in 30.83s

against `333 passed, 1 skipped`: the new 2.6 test passes; the skips are
5.2's manual example and 2.9's two reds of 2.7.

Node (`npm test`, no bundle selected), 411 s:

    Test Files  47 passed (47)
         Tests  405 passed | 21 skipped (426)

against 31 files, `290 passed | 22 skipped`. Skipped: 16 of the viewer
layer (no bundle), 2 of the player (3.3), 3 reds of 2.6 and 2.7 (2.9).
On the list as files: `test/browser/render.test.mjs` (2.8),
`transport/take.test.ts` and `test/browser/transport.test.mjs` (3.4). 16
files came off the list (`annotations`, `camera`, `graphic-overlays`,
`highlight`, `keyframes`, `review-samples`, `text-animation`,
`transitions`, `words`, `workflow`, `pipeline/incremental-rendering`,
`pictures`, `provenance`, `review-pack`, `source-scenes`,
`browser/browser-seam`) and two were deleted (`source-only-shots`,
`browser/source-only-browser`).

### For the next builder (the rest of 2.8, then 2.9)

- `test/browser/render.test.mjs`: write it again with `movieProject` and
  `writeViewer` (`test/movie-project.mjs`), as `incremental-rendering`
  was: the tour fixture's stage module copied into the project gives the
  sets `playbill` and `playbill-split`. Its pixel positions are the paper
  sets' boxes (`PAPER_STAGE`) and will be the measured slot's; its
  "below API 28 the page calls setView exactly as before" and the API 27
  half of "eased camera moves and model time reach the viewer ... on API
  28 and API 27" are the episode's viewers (a movie on a take needs API
  29); its label "rides a world point" is the known thing a movie cannot
  say (a label takes a part). Then delete `test/support/yaml-project.mjs`
  and take the file off the list.
- 2.9 then: the Node refusal in `bin/videomaker.mjs` and `checkSource`
  in the words of `yamlRefusal` (`pipeline/movie-pipeline.test.mjs`), the
  usage lines, `EPISODE_SETS` in both runtimes and the three kinds of
  `SHIPPED_SETS` (`stage.py`); `confirmViewerApi`, `viewerApiRefusal` and
  `viewerApiFromBanner` move out of `episode.mjs` (`annotations.test.mjs`
  imports them from there today, passing `'movie'`); `contained` and
  `assemblyPaths` move to the modules that use them. Take the 2.9 group
  off the list as it turns green.
- Findings of this part for the warts (task 5.2a's list grows): a movie
  accepts two emphasis cues of one panel overlapping in time, and a typing
  action starting before the one before it ends, both refused for an
  episode; a ring given a point, and an arrow given `padding`, are refused
  by the schema saying `Missing field: camera` rather than naming the
  field.

## Review of the YAML form's removal, as far as it went (21 December 2026)

Read and run again before the commit, by the session that assigned it.
The builder stopped at a file boundary of task 2.8, as told.

- **The Python suite, run again**: 334 passed, 3 skipped, none failed
  (30 s). **The Node suite, run again**: 47 files, 405 tests passed, 21
  skipped. Both are the builder's numbers.
- **Done**: 2.6 (a YAML film refused by name from the Python command,
  before Node is sought); 2.7's reds, written and waiting on the list for
  2.9's build; 23 of the 24 files of 2.8's list written again on movie
  documents or deleted.
- **Left**: `test/browser/render.test.mjs` (17 pixel tests of episodes in
  the paper sets), then all of 2.9: the Node refusal, the loader and what
  only it used deleted, the `yaml` dependency out of `package.json`.
- **Found, and recorded for the package's warts (task 5.2a)**: a movie
  accepts overlapping emphasis cues on one panel and a typing action that
  starts before the one before it ends, both of which an episode refused;
  a ring given a point and an arrow given a padding are refused naming the
  action but saying a camera is missing.

## The YAML form removed, its end (the last file of 2.8, and 2.9)

Built on the same bench, branch `unified-model`, from `eea2b81b` with the
films' tree clean. Nothing was committed, pushed, published or installed; no
git command that changes anything was run in the bench's repository. Python
on the bench's venv, Node with the bench's own `node_modules`, one test
process at a time.

### Where the suites stood before anything was changed

Python (`python -m pytest tests -q -p no:cacheprovider -rs`, from
`packages/machinome-movie`):

    334 passed, 3 skipped, 8 warnings in 28.95s

the skips 5.2's manual example and 2.9's two Python reds of 2.7. Node
(`npm test`, no bundle selected; the memo warm, 15.7 s):

    Test Files  47 passed (47)
         Tests  405 passed | 21 skipped (426)

the review's numbers: 16 skipped of the viewer layer, 2 of the player (3.3),
3 of 2.9; on the list as files `test/browser/render.test.mjs` (2.8),
`transport/take.test.ts` and `test/browser/transport.test.mjs` (3.4).

### 2.8, the last file: `test/browser/render.test.mjs`

16 tests, green with the loader still in place (`Tests 16 passed`, 138 s),
in place of the episode's 17. Each film is a movie document written into a
throwaway project by `movieProject` and loaded by `loadMovie`, drawn by the
viewer double of its take (`writeViewer`, API 29, the part rects following
`crank` over the take). The paper sets' boxes are the test's own sets,
`sheet` (slots `stage`, `plate`, `full`, `top`, `lower`, `middle`) and
`sheet-split` (`left`, `right` and the three bands), a `.jsx` stage module
and stylesheet written into the project with the paper sets' geometry and
masthead, so every pixel position of the episode's assertions holds as it
was. A YAML shot is a chapter of one shot of the same id, an overlay a
title, a picture cue a `picture` element shown by a `show` action, an
annotation or highlight a view action; mark ids are `cues[i].actions[j]`
where the episode's were `#i`.

- "short mixed-layout film ...": every assertion but one kept (7 samples,
  the sidecar, 4 frames, no burned subtitles, the thumbnail), drawn by the
  take's double where the episode's was a hand-written API 27 viewer. Not
  kept: the sets an episode's loader chose by a shot's code (`paper-split`,
  `paper`); a movie's set is what its shot names.
- "text animation preview ...": every pixel and report assertion kept (two
  reveal checks, `[1,2,3]`, five fade checks, the emphasis's `word-0`, 14
  samples, the word-count refusal naming `pawls.spoken` where the episode
  named `pawls.overlay-0`, "Title leaves the frame"). The episode's
  refusal of preview and render with no cached speech is a movie's refusal
  at the load (`Chapter pawls has spoken anchors and no cached narration
  take; run the speech command first`); the render's own, a take removed
  after the load, is `incremental-rendering`'s.
- "a still and clip reach real browser pixels ...": every assertion kept
  but "Film stage layout differs from the picture geometry" (`knownSlotBox`
  of `src/render.mjs`, which held the paper sets alone to `PAPER_STAGE`; it
  goes in 2.9). **Finding**: the masthead's pixels over the full-frame
  still differed from those without it by 9 levels at the edge of its first
  letter (`masthead at 38,15`, 238 against 229) with the test's set drawn
  like the paper set; with the masthead on a compositing layer of its own
  (`will-change: transform` in the test's stylesheet) they are identical.
  The episode's viewer never drew into its canvas; the take's double paints
  its bank into it, which is the one difference found; not pursued further.
- "an arrow follows a moving part and a label rides a world point,
  reproducibly", written again as "... and a label sits above its part,
  ...": the arrow's assertions all kept (the tip on the moving part, the
  accent at the tip, the vanishing part refused naming the arrow, on the
  arrow alone); the label is on the part `Feed` where the episode's was on
  the world point `[0,0,0]` (a movie's label takes a part only, design
  Risks, task 5.2a), and still sits above its anchor. Dropped: the API 27
  refusal (the episode's Viewer API 28).
- "a highlight is applied and restored ...": every assertion kept; the
  check named by its cue (`cues[0].actions[0]`, the stem
  `pawls-cue0-action0-pawl`) where the episode's carried its index 0; the
  viewer's calls read without the take double's bank restores (recorded
  `['restore', bank]`, a highlight's own `['restore']`). Dropped: the API
  27 refusal.
- "field of view and up reach the viewer at API 28 ...", written again as
  "... reach the viewer and the picture proves the lens": every assertion
  kept on a view's `move` (the two lens checks, 28.5 at 0.75 s, the rolled
  up above, the ignored field of view refused); the last `setView` read by
  name. Dropped: the API 27 refusal.
- "below API 28 the page calls setView exactly as before ...": deleted,
  nothing replaces it (the episode's viewers; a movie on a take needs API
  29).
- "eased camera moves and model time reach the viewer as frameAt poses
  them, on API 28 and API 27", written again without the last four words:
  every `setView` against the frame's, the bank restored at each instant
  against the frame's bank (where the episode compared `setTime` with the
  frame's time), out at half the move `[3.5,-10,1.75]`, and the clock at
  1.25 s 0.25 s within 1e-9 (the episode's normalized 0.125 of a 2 s loop),
  0 in the hold. Dropped: the API 27 half.
- "a dissolve from a continued clip into a fading title ...": both
  assertions kept, the clip in the plate of the outgoing chapter, then of
  the incoming.
- "shots joined by every kind ...": every assertion kept. Where the
  episode's double painted its canvas a colour of the model time, the
  take's paints a band of its bank: the outgoing view's bank at the
  dissolve's midpoint holds the clock 2.5 (the episode's time 2.5/20), the
  page restores the outgoing bank then the incoming one (the episode's
  `setTime` calls), and the composed pixel in the outgoing view's band is
  the blend of that bank's band colour with the incoming picture's pixel
  there, within 2.
- "an arrow that runs to the cut ...", "a ring encloses its moving part
  ...", "an arrow fading in and a label fading out ..." (the label on
  `Feed`, as above), "a drawn arrow ...", "a ring whose part is not wholly
  on the stage ...", "an entrance lasting the whole cue ..." and "a
  fractional cue at a nonzero shot start ...": every assertion kept, a mark
  named by its cue where the episode's was `#0`, and `index` undefined in
  the entrance check a movie's mark has (the episode's 0). The ring's
  padding is 0.01 of the view's box width (the stage, 576 pixels), where
  the episode's was 0.01 of the safe area's.

`test/viewer-double.mjs`: `vanishAfter` is compared with the point along
the part's row (the followed input's fraction of its range for a machine,
the loop's time without one, as before), so a take's double can lose its
parts part way through the take as the episode's lost them part way
through the loop.

Then `test/support/yaml-project.mjs` deleted: nothing imports it. The file
is off the waiting list, and the list's group for 2.8 is gone. 2.8 ticked.

### 2.9, decision 11 built

Its reds are 2.6's and 2.7's, written by the builder before (above): the
Python half of 2.6 was built with it; the five reds of 2.7 waited on the
list for this build. One red more, for the viewer-API refusals losing the
subject the episode needed: `test/annotations.test.mjs` "the viewer refusal
calls a movie a movie" with its calls written without the `'movie'` they
passed, run against the loader's functions still in `src/episode.mjs`:

    AssertionError: Expected values to be strictly equal:
    + 'This episode needs Viewer API 29 for clocked take, marks (shot push); ...'
    - 'This movie needs Viewer API 29 for clocked take, marks (shot push); ...'
    Tests  1 failed | 2 passed (3)

and green (`Tests 3 passed`) importing `confirmViewerApi` and
`viewerApiFromBanner` from `src/check.mjs` and `viewerApiRefusal` from
`src/render.mjs`, where they now live. (The functions had been moved before
this red was run; the red was run on the old module, which still stood.)

Built, by file:

- `bin/videomaker.mjs`: every command that takes a source refuses a YAML
  episode by its name first (`refuseYamlEpisode`), the usage lines name
  `MOVIE.json` alone, the load is `loadMovie`, and the takes of `speech` and
  of a narrated `build` are generated for every source (the `.json` test
  gone).
- `src/check.mjs`: `refuseYamlEpisode` (the Python command's words, a
  directory whose name ends `.yaml` not refused, as there), called first in
  `checkSource`, which `live` loads through; the movie's branch the only
  one; `confirmViewerApi` and `viewerApiFromBanner` moved here without the
  subject; the paper boxes a YAML picture was judged in gone (a picture's
  line is its measured enlargement, a vector's, or the allowance checked at
  preview and render).
- `src/render.mjs`: `viewerApiRefusal` moved here without the subject,
  `stageConfig` naming no subject; `knownSlotBox` and its check against
  `PAPER_STAGE` gone; a mark, a highlight's stem, a check's label and
  `highlightLine` name the cue (`cues[i].actions[j]`) alone, and the checks'
  `index` fields (always undefined for a movie) are gone; `preview` no longer
  resolves an episode's word timing; `refreshWordTiming` compares the takes
  with the ones the movie was resolved from, its only branch.
- `src/movie.mjs`: `EPISODE_SETS` gone (a project set may take `paper`,
  `paper-split` or `source-only`); `assemblyPaths` moved here; `contained`
  from `src/util.mjs`.
- `src/util.mjs`: `sourceBase` is the movie's root alone; `contained` moved
  here (used by `movie.mjs`, `code.mjs` and `export.mjs`; one definition
  where all three already import from, rather than three copies).
- `src/code.mjs`: `validateCode` and `validateCodeSource` gone.
- `src/timeline.mjs`: `FORMATS`, `formatAtLeast` and `cameraAt` gone.
- `src/pictures.mjs`: `modern`, `STAGE_AREAS`, the YAML picture fields,
  `clipCadenceForCue`, `validatePictureCues`, `areaPixels`, `enlargement`,
  `validatePictureSizing`, `pictureReports`, `validateLoadedPictures`,
  `pictureAt` and `episodeClipUses` gone; `loadPictures` probes a movie's
  media, its one branch; `extractClips` takes its uses from the caller.
- `src/speech.mjs`: the overflow refusal in the movie's words alone; the
  provider refusal names the movie's `audio` where it named
  `production.yaml`.
- `src/words.mjs`: `resolveWordTiming` records the take each measured shot
  reads, and measures nothing (an episode's reveals and emphases were
  measured there); a refusal of `validateWordFramesAtFps` names the cue
  alone.
- `src/review-samples.mjs`: a sample's `authoredIndex` is its cue's index
  in the shot, the only one a movie has.
- `src/episode.mjs` deleted, and with it `parseSource`, `validateEpisode`
  and its helpers, `loadEpisode`, `episodeFilm`, `PAPER_BRAND`,
  `PAPER_SLOT_COUNT`, `PAPER_SETS`, `PAPER_STAGE`, its `COLOR` (a movie's
  is `src/style.mjs`'s), `requiredViewerApi` and `filmSubject`.
- `stage/shipped.tsx` and `stage/stage.css`: the sets `paper`,
  `paper-split` and `source-only`, their slots, `PaperMasthead`, `PaperSet`,
  `PaperSplitSet`, `SourceOnlySet`, their registration and every
  `vm-paper-*` rule gone; `frame` and `split` stay.
- `machinome/movie/document.py`: `EPISODE_SETS` gone;
  `machinome/movie/stage.py`: `SHIPPED_SETS` is `frame` and `split`.
- Comments that named an episode beside a movie: `src/chapters.mjs`,
  `src/easing.mjs`, `src/layout.mjs`, `src/stage-build.mjs` (with
  `buildFilmStage`'s root the movie's alone), `src/timeline.mjs`,
  `src/review-pack.mjs`; `machinome/movie/stage.py`'s and `document.py`'s.
- `js/package.json`: the line `"yaml": "2.8.1"` gone. **The lock still
  names it**: `package-lock.json` lists it among the root's dependencies
  (line 20) and as `node_modules/yaml` (line 2523), and `vite` names it as an
  optional peer (line 2306); neither the lock nor `node_modules` was touched.
  No test pins the lock to `package.json` (`tests/test_command.py` copies
  it; the test memo keys on its bytes).
- `waiting.json`: the 2.9 group gone; it holds 3.3, 3.4 and 5.2 only.

The reds of 2.6 and 2.7 now pass, off the list: in Node "every command
refuses a YAML episode by name, reading nothing of it, and live serves
nothing", "the manual and the records say how a film is served live
(live-server)" and "a project set may take the kind paper, which the tool
does not ship; paper without a module is refused naming the shipped sets";
in Python `test_declarations.py::test_a_project_set_may_take_a_kind_the_tool_does_not_ship`
and `test_fixtures.py::test_a_project_set_may_take_the_kind_paper_and_paper_needs_its_module`.
Every test written again in 2.8 passes (the whole suite, below).

### What is left of `episode`, `yaml`, `machinome-video-draft` and `paper`

Counted case-insensitively (`grep -rnoiI`) under `machinome/movie/` and
`tests/`, `node_modules` left out, after the build:

- **`episode`, 74**, in source 23: the refusal of a YAML episode, its name
  and its words (`cli.py` 4, `bin/videomaker.mjs` 3, `src/check.mjs` 5); the
  internal `paths.episode`, the path of the movie document (`src/check.mjs`
  1, `src/movie.mjs` 3, `src/live.mjs` 1, `src/render.mjs` 2); and the render
  manifest's record fields `episode` and `episodeSha256` (`src/render.mjs` 3,
  the manifest's field names, which the review pack reads; renaming them
  would change the manifest). In tests 51: the refusal's tests
  (`movie-pipeline` 5, `tests/test_command.py` 2), assertions that a refusal
  does not say "episode" (`annotations`, `movie-document`), `paths.episode`
  (`movie-pipeline` 1, `review-pack`'s fixtures and its manifest's
  `episode` field, 21), local variables naming a loaded movie
  (`pipeline/speech` 9), the shot cache's history in two messages
  (`incremental-rendering` 2), and the framework manual's episode page
  (`repository.test.mjs` 9, `tests/test_repository.py` 1), which task 5.2
  removes with the manual's pages.
- **`yaml`, 38**: the refusal (`cli.py` 5, `bin/videomaker.mjs` 3,
  `src/check.mjs` 7) and its tests (`movie-pipeline` 8, `test_command.py` 4,
  `repository` 1, the usage holding no `.yaml|`); `review-pack` 2 (a manifest
  naming a missing `.yaml` path, proving review reads no author file); a
  comment of `movie-document.test.mjs` on the rules of the YAML formats a
  document does not follow; and `package-lock.json` 7, which still names the
  dependency (above).
- **`machinome-video-draft`, 1**: the first line of the episode the refusal
  test writes (`movie-pipeline`), which the refusal never reads.
- **`paper`, 38**: the kind a project set may now take, in its tests
  (`test_declarations.py` 7, `test_fixtures.py` 6, `movie-document` 6) and
  the shared fixture `invalid/set-without-module.json` 2, which lists
  `paper` without a module and keeps its words; and the colour of a drawing's
  background (`scripts/draw-fixture-still.mjs` 2, `fixture-still` 1,
  `graphic-overlays` 14, its synthetic images' `PAPER`), which names no set.

Also left, not in the count's words: `spokenOnsets` and
`validateSpokenPair` of `src/words.mjs` keep a default `where` reading
`overlay #<index> in shot <id>` for a caller that names none (every movie
caller names its cue); `resolveEmphasis` stays, exported and tested by
`words.test.mjs`, though only that test calls it now.

### Where the suites stand at the end

Python (`python -m pytest tests -q -p no:cacheprovider -rs`):

    336 passed, 1 skipped, 8 warnings in 28.31s

against `334 passed, 3 skipped`: 2.7's two Python reds pass; the one skip
is 5.2's manual example. Node (`npm test`, no bundle selected; the memo
cold for every file a changed module reaches), 765 s:

    Test Files  48 passed (48)
         Tests  424 passed | 18 skipped (442)

against 47 files, `405 passed | 21 skipped`: `test/browser/render.test.mjs`
runs (16 tests), 2.7's three Node reds pass. Skipped: 16 of the viewer
layer (no bundle), 2 of the player (3.3). On the list as files:
`transport/take.test.ts` and `test/browser/transport.test.mjs` (3.4). The
list holds 3.3, 3.4 and 5.2 alone. 2.9 ticked (2.7 was).

## Review of the YAML form's removal, its end (22 December 2026)

Read and run again before the commit, by the session that assigned it.

- **The Python suite, run again**: 336 passed, 1 skipped (the manual's
  example, task 5.2), none failed (29 s). **The Node suite, run again**:
  48 files, 424 tests passed, 18 skipped (16 of the viewer layer with no
  bundle selected, 2 of the player for 3.3), its slow tests taken from
  the memo of the builder's own cold run of 765 s. Both are the builder's
  numbers.
- **Tasks 2.8 and 2.9 stand ticked.** The loader is gone, the commands
  refuse a YAML film by name in both runtimes, the paper sets are gone
  and a project's set may take their kinds.
- **`package.json` no longer names `yaml`; `package-lock.json` still
  does.** The lock is brought in step by this session, outside the bench.
- **Accepted as the builder left them**: `contained` placed in
  `util.mjs` (the design named the three modules that import it, not
  where it lives); the render manifest's field names `episode` and
  `episodeSha256`, which are a written record's fields and not the YAML
  form; the masthead's compositing layer in the test's own stylesheet.
  The masthead's nine levels of difference over a full-frame still, seen
  once the take's double paints its bank, is recorded for the builder of
  the page (group 3), who works on that double.
