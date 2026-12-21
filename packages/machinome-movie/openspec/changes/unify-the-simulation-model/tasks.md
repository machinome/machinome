How to read these tasks:

- Every behaviour is proved failing before it is implemented: write the
  test, run it on the framework worktree's venv, see it fail for the reason
  stated, then implement until it passes.
- Each group names the framework phase (the framework change's `tasks.md`)
  it waits on. Nothing here starts before that phase has ended green on the
  branch `unified-model`.
- The Python tests run from `packages/machinome-movie` (`tests/`), the Node
  proofs with the movie's one runner (`js/`, `npm test`); the viewer layer
  with `VIDEOMAKER_VIEWER_BUNDLE` naming a bundle built from the viewer's
  companion. One heavy process at a time.
- Nothing is pushed or published; nothing under `projects/` is touched.

## 0. Before anything is applied

- [ ] 0.1 The pilot reads this change with the framework's. This change is
  carried out as the framework's task 5.1.
- [ ] 0.2 The framework's task 5.2: Open Questions, item 1 of `design.md`
  (films of machines positioned from the old timeline) goes to the pilot
  with its options and counts; his answer is recorded here. No `Loop`,
  `normalized-loop` or loop surface changes before it.
- [ ] 0.3 Read what the viewer's companion makes `machine().run(seconds)`
  answer on a page and whether the on-demand mount's machine is stopped
  (design, decision 7 and Risks); record it here before group 3 is
  written.

## 1. The recorder (waits on framework phase 1; the refusals on phase 3)

- [ ] 1.1 Red, `tests/test_take.py`: evaluating `count` records `initial`
  `{"crank": 0, "tens": 0, "time": 0, "units": 0}`, the move's step with
  `origin` 360, `end` 3240, `admitted` 2880 and eight commits with today's
  fractions and values, and the bank at `ten` with `time` 8. Fails: no
  `time` in the bank (before phase 1), then `sim.move` refused on the
  engine's machines (framework task 1.17).
- [ ] 1.2 Red, `tests/test_take.py`: a take of three crank moves of 1.2 s
  with a mark after each records marks 1.2, 2.4 and 3.6 and, in the bank at
  the last, the clock `3.5999999999999996`. Fails: no clock.
- [ ] 1.3 Red, `tests/test_take.py`: a step that moves the crank back
  against the ratchet is refused naming the step and the stop (its signal
  `blocked`, nothing admitted); a `Trigger` of an instruction naming two
  drivers (a new fixture model beside the counter) is refused naming the
  step and both inputs. Fails: today's words, and the second is refused by
  the framework, not by the movie, until framework task 3.5.
- [ ] 1.4 Red, `tests/test_take.py`: an export manifest with no `machine`
  block is refused naming the take, the export and `machine` and saying to
  export the model again; the evaluated `take` block has no `kind`. Fails:
  today's `clocked` words and field.
- [ ] 1.5 Implement `_record` in `machinome/movie/evaluate.py`: no
  `sim.clocked`; `sim.signal(input, to=|by=, duration=over)` or
  `sim.signal(instruction)` then `sim.run(duration)`; `origin` and `end`
  from the banks around the run, `admitted` from the run's `signals`,
  `commits[].value` and `stops[].input` from their `signals`, `fraction`
  from `time` (design, decision 2); the identity against
  `machine.identity`; no `kind`. Docstrings of `take.py` and `evaluate.py`
  name no kind. 1.1 to 1.4 pass.

## 2. The document, both runtimes (waits on framework phase 4)

- [ ] 2.1 Regenerate the counter's committed export
  (`tests/fixtures/project/export/counter`) with the framework's
  `machinome export` of phase 4 (version 17, its `machine` block), and the
  `count` document and `js/fixtures/takes` from it.
- [ ] 2.2 Red, both runtimes, new fixtures under `js/fixtures/invalid/`: a
  take document whose `initial` lacks `time` (refused naming
  `take.initial` and `time`); whose bank at `ten` says `time` 9 (refused
  naming `take.banks.ten`, `ten`, `time`); whose export has no `machine`
  block; whose export has a `program` block (refused naming `program` and
  to export again); a `normalized-loop` document on an export with a
  `machine` block (refused naming `model.timeMode` and `machine`); a take
  block carrying `kind` (refused by the schema naming `kind`). Fails:
  today's checks read `clocked` and ignore the clock.
- [ ] 2.3 Red, `js/test/take.test.mjs` and the Python twin: the bank at take
  time 4 of `count` has `time` 4; at the last mark of three 1.2 s steps the
  replay gives `3.5999999999999996` and accepts the document. Fails: no
  clock in the rule.
- [ ] 2.4 Implement the pose rule and the replay with the clock
  (`js/src/take.mjs`, `machinome/movie/document.py`), the load's refusals
  (`js/src/movie.mjs`), the outline (`js/src/live.mjs`, no `kind`), and the
  schema `js/schema/machinome-movie-0.2.json` without `take.kind`. 2.2 and
  2.3 pass in both runtimes.

## 3. The page and the check (waits on framework phase 4, task 4.6, the viewer's companion)

- [ ] 3.1 Red, `js/test/viewer/take.test.mjs` with a bundle of the viewer's
  companion: each step of `count`, its bank restored, its signal sent and
  its duration let pass with `machine().run(seconds)`, gives the recorded
  `origin`, `end` and commits; a forged commit stops the session naming
  `step-2` and `commits[0].targets.units`; a bundle of an older API fails
  naming the declared and the required API. Fails: `replayTakeOnViewer`
  calls `machine().move`, which the bundle refuses.
- [ ] 3.2 Red, `js/test/browser/take.test.mjs` and
  `js/test/browser/stage.test.mjs` with the viewer double: the double's
  machine answers `signal`, `run(seconds)`, `stop()` and refuses `move`
  naming `signal`; a pose restores the bank with its `time`; after several
  animation frames the view's report holds the same bank (the stage never
  advances time). Fails: the double and the stage speak `move`.
- [ ] 3.3 Red, `js/test/browser/player.test.mjs`: the take surface of
  `count` calls `machine().stop()` once, after mounting and before its
  first pose; sought to `nine` and left for several frames, the machine
  holds `take.banks.nine`. Fails: no stop.
- [ ] 3.4 Red, `js/test/transport-boundary.test.mjs` and
  `js/transport/take.test.ts`: `attachTake` refuses a document with no
  `take` block naming `take`, and no longer reads `take.kind`. Fails:
  today's `kind` check.
- [ ] 3.5 Implement: `js/src/render.mjs` (`replayTakeOnViewer`),
  `js/stage/runtime.tsx` (the required API and its reason `take`),
  `js/transport/take.ts` and `js/transport/viewer-handle.ts` (the handle's
  `signal`, `run`, `stop`), `js/player/index.ts` (the stop), the viewer
  double. 3.1 to 3.4 pass.

## 4. The fixture of a loop (waits on framework phase 3)

- [ ] 4.1 Red: with the framework of phase 3, every test that evaluates
  `tour` fails at import, `models/seesaw.py` declaring `Time(loop=20)` and
  reading `self.time`. Rewrite the seesaw's model in the fixture project
  with a driver and a law of it in place of the time, the tree and its
  names unchanged, and keep its committed export as it is; the loop tests
  pass again, nothing of `normalized-loop` changed (design, Risks).

## 5. The end (after groups 1 to 4)

- [ ] 5.1 The movie's whole suite, Python and Node, with and without a
  selected bundle: every film test kept, none skipped but the viewer layer
  without a bundle.
- [ ] 5.2 `CHANGELOG.md` under "Unreleased": the recorder's signals and
  runs, banks with the clock, the `machine` block, the API a take
  requires, `take.kind` gone.
- [ ] 5.3 `openspec validate unify-the-simulation-model --strict` from
  `packages/machinome-movie`; sync and archive with the framework's change
  (its task 6.6).
- [ ] 5.4 After the choice of task 0.2: the requirements of design "Open
  Questions", item 1, revised in a follow-up delta of this change before it
  is archived, red first as above.
