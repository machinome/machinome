How to read these tasks:

- Every behaviour is proved failing before it is implemented: write the
  test, run it on the framework worktree's venv, see it fail for the reason
  stated, then implement until it passes. A deletion is proved the same
  way: the test of what takes its place fails first.
- Each group names the framework phase (the framework change's `tasks.md`)
  it waits on. Nothing here starts before that phase has ended green on the
  branch `unified-model`.
- The Python tests run from `packages/machinome-movie` (`tests/`), the Node
  proofs with the movie's one runner (`js/`, `npm test`); the viewer layer
  with `VIDEOMAKER_VIEWER_BUNDLE` naming a bundle built from the viewer's
  companion. One heavy process at a time.
- Nothing is pushed or published; nothing under `projects/` is touched.

## 0. Before anything is applied

- [x] 0.1 The spec text, the design and these tasks rewritten to the
  pilot's rulings of 21 December 2026 (proposal, "Ruled on 21 December
  2026"), which answer the framework's task 5.2 (design, Open Questions,
  item 1).
- [ ] 0.2 The pilot reads this change with the framework's. This change is
  carried out as the framework's task 5.1.
- [x] 0.3 Open Questions, item 3 of `design.md` (the YAML form after ruling
  1) goes to the pilot; his answer is recorded here. Nothing of the YAML
  form but its refusal (task 2.3) changes before it. Answered on
  21 December 2026 (proposal, ruling 3): "yaml can be removed, it's was an
  initial prototype that ended up coded in framework...". The form is
  removed in this change.
- [x] 0.4 Read what the viewer's companion makes `machine().run(seconds)`
  answer on a page and whether the on-demand mount's machine is stopped
  (design, decision 7 and Risks); record it here before group 3 is
  written. Read on 21 December 2026, from the viewer's companion as
  rewritten to the pilot's page rulings of that day: `run(seconds)`
  answers at once, as plain data, what `sim.run(seconds)` answers a test
  (`origin`, `end`, `commits`, `stops`, `signals`), and is refused while
  the machine's time is running, naming `machine().stop()`; a page that
  calls `machine().stop()` as soon as the document is loaded gets the
  machine at rest at time zero, no frame having moved it; the mount
  options `animation`, `autoplay`, `time` and `run` are each refused at
  mount by name, so the stage and the player mount with none of them
  (task 3.5).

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
- [ ] 1.3 Red, `tests/test_take.py`: a take whose one step is
  `Move(Counter.crank, to=0, over=3)` from rest is recorded with `origin`
  0, `end` 0, `admitted` 0 and no stop, and is not refused. Fails: today's
  `sim.move`; if it then fails in the framework's run, the design's Risks
  say what follows.
- [ ] 1.4 Red, `tests/test_take.py`: a step that moves the crank back
  against the ratchet is refused naming the step and the stop (its signal
  `blocked`, nothing admitted); a `Trigger` of an instruction naming two
  drivers (a new fixture model beside the counter) is refused naming the
  step and both inputs. Fails: today's words, and the second is refused by
  the framework, not by the movie, until framework task 3.5.
- [ ] 1.5 Red, `tests/test_take.py`: an export manifest with no `machine`
  block is refused naming the take, the export and `machine` and saying to
  export the model again; the evaluated document's `model` has no
  `timeMode` and its `take` block no `kind`. Fails: today's `clocked`
  words, `timeMode` and `kind`.
- [ ] 1.6 Red, `tests/test_declarations.py`: a class declared on `Loop` is
  refused at class creation naming the class, `Loop` and `Take`. Fails:
  `Loop` declares a take today.
- [ ] 1.7 Implement `_record` in `machinome/movie/evaluate.py`: no
  `sim.clocked`; `sim.signal(input, to=|by=, duration=over)` or
  `sim.signal(instruction)` then `sim.run(duration)`; `origin` and `end`
  from the banks around the run, `admitted` from the run's `signals`,
  `commits[].value` and `stops[].input` from their `signals`, `fraction`
  from `time` (design, decision 2); the identity against
  `machine.identity`; no `kind`. Every movie is recorded through it: the
  loop branch of `evaluate` goes, and the document writes no
  `model.timeMode`. `Loop` in `machinome/movie/take.py` becomes the
  refusal of 1.6. Docstrings of `take.py`, `evaluate.py` and `__init__.py`
  name no kind and no loop (design, decision 9). 1.1 to 1.6 pass.
- [ ] 1.8 Delete the Python tests that prove only the loop and write again
  on a take those that film it for another rule (design, decision 9, "What
  goes"); the suite passes with every other test kept.

## 2. The document, both runtimes (waits on framework phase 4)

- [ ] 2.1 Regenerate the counter's committed export
  (`tests/fixtures/project/export/counter`) with the framework's
  `machinome export` of phase 4 (version 17, its `machine` block), and the
  `count` document and `js/fixtures/takes` from it. Write every document
  of `js/fixtures/invalid/` again without `model.timeMode` and with a take
  block, each keeping the words its refusal must contain.
- [ ] 2.2 Red, both runtimes, new fixtures under `js/fixtures/invalid/`: a
  take document whose `initial` lacks `time` (refused naming
  `take.initial` and `time`); whose bank at `ten` says `time` 9 (refused
  naming `take.banks.ten`, `ten`, `time`); whose export has no `machine`
  block; whose export has a `program` block (refused naming `program` and
  to export again); a document with no `take` block (refused naming
  `take`); a take block carrying `kind` and no `model.timeMode` (refused by
  the schema naming `kind`). Fails: today's checks read `clocked` and
  ignore the clock.
- [ ] 2.3 Red, both runtimes, new fixtures under `js/fixtures/invalid/`: a
  document saying `model.timeMode: "normalized-loop"` (refused naming
  `model.timeMode`, `normalized-loop` and `Take`, its schema not checked);
  a document saying `model.timeMode: "take"` with a take block carrying
  `kind` (refused naming `model.timeMode` and saying to evaluate the movie
  again, its schema not checked). Red, Node: a YAML episode is refused at
  load naming `model.timeMode`, `normalized-loop` and `Take`, before its
  export is read. Fails: today both documents load, and the episode is
  accepted.
- [ ] 2.4 Red, `js/test/take.test.mjs` and the Python twin: the bank at take
  time 4 of `count` has `time` 4; at the last mark of three 1.2 s steps the
  replay gives `3.5999999999999996` and accepts the document. Fails: no
  clock in the rule.
- [ ] 2.5 Implement the pose rule and the replay with the clock
  (`js/src/take.mjs`, `machinome/movie/document.py`), the refusal of a
  document that writes `model.timeMode` between the format and the schema
  (`document.py`, `check_document`; `js/src/movie.mjs`), the load's
  refusals (`js/src/movie.mjs`), the episode's refusal
  (`js/src/episode.mjs`, `validateEpisode`), the outline (`js/src/live.mjs`,
  one take with no `kind`), and both copies of the schema without
  `model.timeMode` and `take.kind` and with `take` required. Delete the
  time modes and every test of them (design, decision 9, "Its document
  form"). 2.1 to 2.4 pass in both runtimes.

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
  naming `signal`, and has no `setTime`; a pose restores the bank with its
  `time`; after several animation frames the view's report holds the same
  bank (the stage never advances time); `window.film.transport` of a view
  of `tour` reports the seesaw's bank and identity. Fails: the double and
  the stage speak `move`, and the tour is posed by `setTime`.
- [ ] 3.3 Red, `js/test/browser/player.test.mjs`: the take surface of
  `count` calls `machine().stop()` once, after mounting and before its
  first pose; sought to `nine` and left for several frames, the machine
  holds `take.banks.nine`; the take surface of `tour` is `#take/take`, and
  sought to 5 s holds the bank recorded at `rise`. Fails: no stop, and the
  tour's surface is `#take/loop`.
- [ ] 3.4 Red, `js/test/transport-boundary.test.mjs` and
  `js/transport/take.test.ts`: `attachTake` refuses a document with no
  `take` block naming `take`, no longer reads `take.kind`, and gives a
  transport whose `machine` is the machine transport; the transport module
  exports no `attachLoop`. Fails: today's `kind` check and `attachLoop`.
- [ ] 3.5 Implement: `js/src/render.mjs` (`replayTakeOnViewer`),
  `js/stage/runtime.tsx` (the required API and its reason `take`; no
  `setTime` pose and no mount at a time), `js/transport/take.ts` (no
  `attachLoop`, no `kind`) and `js/transport/viewer-handle.ts` (the
  handle's `signal`, `run`, `stop`; no `setTime`), `js/player/index.ts`
  (the stop; one take surface) and `js/player/model.ts` (no `kind`, no
  `Loop` label), the viewer double. The stage and the player mount the
  viewer with neither `animation: 'external'` nor `autoplay: false`, each
  refused at mount by the viewer's companion (task 0.4), red first in
  3.2's and 3.3's tests with the double refusing them as the bundle
  does. Delete the Node tests of the loop
  transport, the loop's pose and the loop's surface, and write again on a
  take those that filmed a loop to prove something else (design, decision
  9). 3.1 to 3.4 pass.

## 4. The seesaw's take (waits on framework phases 3 and 4)

- [ ] 4.1 Red: with the framework of phase 3, every test that evaluates
  `tour` or `minimal` fails at import, `models/seesaw.py` declaring
  `Time(loop=20)` and reading `self.time`; and a test that `tour`'s
  document carries a take block with marks `rise` 5, `top` 10 and `fall`
  15 and a length of 20 fails, `Playground` being a `Loop`. Rewrite the
  seesaw's model in the fixture project with a driver and a law of it in
  place of the time, the tree and its names unchanged; export it again
  with the framework's `machinome export` of phase 4; declare `Playground`
  a `Take` whose steps carry the beam through the same tilts at the same
  seconds (design, decision 9); regenerate `js/fixtures/documents/tour.json`
  and `minimal.json` and their resolutions. Both tests pass, and every
  test of `tour` and `minimal` passes with its shots unchanged.

## 5. The end (after groups 1 to 4)

- [ ] 5.1 The movie's whole suite, Python and Node, with and without a
  selected bundle: every film test kept but those of the loop, none
  skipped but the viewer layer without a bundle.
- [ ] 5.2 `CHANGELOG.md` under "Unreleased": the recorder's signals and
  runs, banks with the clock, the `machine` block, the API a take
  requires, `Loop` and `normalized-loop` refused naming `Take`, a YAML
  episode refused, `take.kind` and `model.timeMode` gone and an older
  document refused. The movie's pages of the framework's manual that name
  the loop or the time mode (`packages/machinome/docs/howto/declare-a-movie.rst`,
  `docs/reference/movie/document.rst`, `docs/reference/movie/episode.rst`)
  revised with the framework's manual (its task of the manual), under
  `skills/write-the-manual/SKILL.md`.
- [ ] 5.3 `openspec validate unify-the-simulation-model --strict` from
  `packages/machinome-movie`; sync and archive with the framework's change
  (its task 6.6).
- [ ] 5.4 After the answer of task 0.3: the requirements of design "Open
  Questions", item 3, revised in a follow-up delta of this change before it
  is archived, red first as above; `movie-document` "A YAML episode loads
  into the same resolved shape" is among them whatever the answer.
