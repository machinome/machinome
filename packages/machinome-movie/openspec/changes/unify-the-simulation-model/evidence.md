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
