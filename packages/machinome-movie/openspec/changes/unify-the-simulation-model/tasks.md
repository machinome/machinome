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

- [x] 1.1 Red, `tests/test_take.py`: evaluating `count` records `initial`
  `{"crank": 0, "tens": 0, "time": 0, "units": 0}`, the move's step with
  `origin` 360, `end` 3240, `admitted` 2880 and eight commits with today's
  fractions and values, and the bank at `ten` with `time` 8. Fails: no
  `time` in the bank (before phase 1), then `sim.move` refused on the
  engine's machines (framework task 1.17).
- [x] 1.2 Red, `tests/test_take.py`: a take of three crank moves of 1.2 s
  with a mark after each records marks 1.2, 2.4 and 3.6 and, in the bank at
  the last, the clock `3.5999999999999996`. Fails: no clock.
- [x] 1.3 Red, `tests/test_take.py`: a take whose one step is
  `Move(Counter.crank, to=0, over=3)` from rest is recorded with `origin`
  0, `end` 0, `admitted` 0 and no stop, and is not refused. Fails: today's
  `sim.move`; if it then fails in the framework's run, the design's Risks
  say what follows.
- [x] 1.4 Red, `tests/test_take.py`: a step that moves the crank back
  against the ratchet is refused naming the step and the stop (its signal
  `blocked`, nothing admitted); a `Trigger` of an instruction naming two
  drivers (a new fixture model beside the counter) is refused naming the
  step and both inputs. Fails: today's words, and the second is refused by
  the framework, not by the movie, until framework task 3.5.
- [x] 1.5 Red, `tests/test_take.py`: an export manifest with no `machine`
  block is refused naming the take, the export and `machine` and saying to
  export the model again; the evaluated document's `model` has no
  `timeMode` and its `take` block no `kind`. Fails: today's `clocked`
  words, `timeMode` and `kind`.
- [x] 1.6 Red, `tests/test_declarations.py`: a class declared on `Loop` is
  refused at class creation naming the class, `Loop` and `Take`. Fails:
  `Loop` declares a take today.
- [x] 1.7 Implement `_record` in `machinome/movie/evaluate.py`: no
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
- [x] 1.8 Delete the Python tests that prove only the loop and write again
  on a take those that film it for another rule (design, decision 9, "What
  goes"); the suite passes with every other test kept.

## 2. The document, both runtimes (waits on framework phase 4)

- [x] 2.1 Regenerate the counter's committed export
  (`tests/fixtures/project/export/counter`) with the framework's
  `machinome export` of phase 4 (version 17, its `machine` block), and the
  `count` document and `js/fixtures/takes` from it. Write every document
  of `js/fixtures/invalid/` again without `model.timeMode` and with a take
  block, each keeping the words its refusal must contain.
- [x] 2.2 Red, both runtimes, new fixtures under `js/fixtures/invalid/`: a
  take document whose `initial` lacks `time` (refused naming
  `take.initial` and `time`); whose bank at `ten` says `time` 9 (refused
  naming `take.banks.ten`, `ten`, `time`); whose export has no `machine`
  block; whose export has a `program` block (refused naming `program` and
  to export again); a document with no `take` block (refused naming
  `take`); a take block carrying `kind` and no `model.timeMode` (refused by
  the schema naming `kind`). Fails: today's checks read `clocked` and
  ignore the clock.
- [x] 2.3 Red, both runtimes, new fixtures under `js/fixtures/invalid/`: a
  document saying `model.timeMode: "normalized-loop"` (refused naming
  `model.timeMode`, `normalized-loop` and `Take`, its schema not checked);
  a document saying `model.timeMode: "take"` with a take block carrying
  `kind` (refused naming `model.timeMode` and saying to evaluate the movie
  again, its schema not checked). Fails: today both documents load.
- [x] 2.4 Red, `js/test/take.test.mjs` and the Python twin: the bank at take
  time 4 of `count` has `time` 4; at the last mark of three 1.2 s steps the
  replay gives `3.5999999999999996` and accepts the document. Fails: no
  clock in the rule.
- [x] 2.5 Implement the pose rule and the replay with the clock
  (`js/src/take.mjs`, `machinome/movie/document.py`), the refusal of a
  document that writes `model.timeMode` between the format and the schema
  (`document.py`, `check_document`; `js/src/movie.mjs`), the load's
  refusals (`js/src/movie.mjs`), the outline (`js/src/live.mjs`,
  one take with no `kind`), and both copies of the schema without
  `model.timeMode` and `take.kind` and with `take` required. Delete the
  time modes and every test of them (design, decision 9, "Its document
  form"). 2.1 to 2.4 pass in both runtimes.

The YAML form goes (ruling 3; design, decision 11). Tasks 2.6 to 2.9 need
no framework phase and may be done before the others of this group.

- [x] 2.6 Red, `tests/test_command.py`: `machinome movie check`, `speech`,
  `preview`, `render`, `build` and `live` given `film.yaml`, and `check`
  given `film.yml`, each exit 1 with one line naming the file and saying
  that a film is written as a Python movie, given as its project directory
  and the movie's name or as the document `machinome movie evaluate`
  writes, with no Node on the PATH and nothing of the file read (it does
  not exist). The tests that give `film.yaml` to a fake Node to prove the
  arguments the command passes (lines 168 to 369) give `film.json`, their
  assertions kept. Fails: the command passes the file to Node, or says
  Node is missing.
- [x] 2.7 Red, Node, with `js/bin/videomaker.mjs` as the command line
  runs it: `check`, `speech`, `preview`, `render` and `build` on an
  `episode.yaml` whose `production` names no file, and `live` on it, each
  exit 1 with the words of 2.6, and `live` prints no address; the usage
  line names `MOVIE.json` alone (`js/test/repository.test.mjs`, line 217).
  Red, both runtimes: a project set of kind `paper` with its module is
  accepted (a Python `Set` whose `kind` is `paper` at class creation, and a
  document listing `stage.sets.paper` with a module), and a document
  listing `paper` without a module is still refused naming
  `stage.sets.paper`, `frame` and `split`. Fails: today the episode's
  production file is read, the usage names `EPISODE.yaml`, and both
  runtimes refuse `paper` as a shipped kind.
- [x] 2.8 Before anything of the loader is deleted, write again on a movie
  document (a resolved document built in the test, a document of
  `js/fixtures/documents/`, or a movie document in a throwaway project
  made by `fixtureProject` of `js/test/project-fixture.mjs`) every
  assertion an episode test makes about a rule a movie shares, each green
  on today's code; then delete the episode tests. The evidence names each
  file, the requirement its episode tests proved and what replaces them:
  - `js/test/workflow.test.mjs`: YAML parsing, the stale loop length, the
    0.2 and 0.3 frames and the converted 0.2 frame ("A YAML episode loads
    into the same resolved shape", keyframe-easing "Format 0.4, and older
    episodes unchanged", camera-up-and-field-of-view "Constant up and field
    of view render exactly as before", all removed): nothing replaces them.
    Its tests of the clock's mapping, the camera between keys, visibility
    restored at a cut, captions from speech timestamps and model keys on
    spoken cues (educational-video-production "Presentation follows the
    authored model state", "Captions and teaching cues follow the lesson")
    are written again on a movie document.
  - `js/test/text-animation.test.mjs`: format gates, closed 0.4 fields and
    the literal 0.3 frame (text-animation "Older episodes are handled
    explicitly", removed): nothing replaces them. Its frames of spoken,
    even and title reveals ("Animated text is reproducible and proven in
    preview") are written again on titles of a movie.
  - `js/test/keyframes.test.mjs`: 0.4 against 0.3, `ease` outside 0.4,
    closed fields and the viewer of easing ("Format 0.4, and older episodes
    unchanged", removed): nothing replaces them. Its eased camera and model
    keys ("A camera move eases as its key says", "A mechanism can start
    gently or settle into a beat") are written again on a view's `move`
    and a shot's model keys.
  - `js/test/camera.test.mjs`: the up reversed between keys and Viewer API
    28 (the episode's only, design Risks; `react-stage` states the API):
    nothing replaces them. Field of view and up between cameras ("A camera
    move can change field of view and up") and the up along the view
    ("Impossible or unsupported camera moves are refused") are written
    again on a view's `move`.
  - `js/test/transitions.test.mjs`: written again on a movie's joins, its
    refusals in the movie's terms ("Invalid transitions are refused before
    rendering": a join longer than its own shot refused, longer than the
    shot before it accepted); its test that transitions raise no viewer
    requirement ("Older episodes are unchanged", removed) goes.
  - `js/test/highlight.test.mjs` and `js/test/annotations.test.mjs`: their
    frames of highlights, arrows and labels are written again on a view's
    actions (part-highlighting "A named part stands out…", part-annotations
    "An arrow or label follows its target"); their YAML refusals go, the
    movie's being proved by `js/fixtures/invalid/` (`arrow-part-and-point`,
    `unknown-part`, `label-draws-in`); Viewer API 28 and "an episode called
    an episode" ("Older episodes and older viewers are handled explicitly",
    removed) go; `confirmViewerApi` and `viewerApiFromBanner` keep their
    tests on the take's API.
  - `js/test/graphic-overlays.test.mjs`: rings, entrances and exits on the
    frame are written again on mark actions ("Marks arrive and leave on the
    campaign's curves"); format gates, the 0.3 frames and "rings need no
    newer viewer" ("Older episodes and plain 0.4 marks are unchanged",
    removed) go; its proofs on synthetic images stay as they are.
  - `js/test/source-only-shots.test.mjs` and
    `js/test/browser/source-only-browser.test.mjs`, whole
    (`source-only-shots`, removed): nothing replaces them; a movie's source
    panel alone in a slot is proved by narrated-source-scenes' tests.
  - `js/test/words.test.mjs` and `js/test/review-samples.test.mjs`: built
    their films with `episodeFilm`; written again on resolved movie
    documents (text-animation, visual-review-packs "Render records resolved
    review events"), the two identical even reveals on two titles.
  - `js/test/movie-document.test.mjs`, the converted episode (line 319;
    "A YAML episode loads into the same resolved shape", removed): nothing
    replaces it.
  - `js/test/pipeline/pictures.test.mjs`: a YAML shot's picture cues,
    format and areas ("Format 0.4 only; older episodes unchanged",
    removed) go; what it proves of probing, clips and enlargement is written
    again on a movie's `picture` elements.
  - `js/test/pipeline/incremental-rendering.test.mjs`,
    `js/test/pipeline/provenance.test.mjs`,
    `js/test/pipeline/speech.test.mjs`,
    `js/test/pipeline/review-pack.test.mjs`,
    `js/test/pipeline/source-scenes.test.mjs`,
    `js/test/browser/render.test.mjs` and
    `js/test/browser/browser-seam.test.mjs`: loaded through
    `js/test/support/yaml-project.mjs`; written again on a movie document
    in a throwaway project, assertions kept (shot-level-incremental-rendering,
    educational-video-production "The model's revision is the one its
    export records", narrated-source-scenes, part-highlighting "Preview
    lays out each highlight for a reviewer", shot-transitions "Preview
    proves each transition in pixels").
  - `js/test/pipeline/movie-pipeline.test.mjs` (lines 73 and 100) and
    `js/test/pipeline/live.test.mjs` (lines 331 to 346): the YAML
    episode's pipeline and its `production.yaml` reloading (live-preview
    "A change to a film's inputs reloads it…") go; 2.7 proves the refusal
    in their place.
  - `js/stage/stage.test.tsx`: the paper sets' masthead and indexed slots
    ("The tool ships two sets and four elements") go; its tests that drew
    titles and pictures in `paper` draw them in `frame` or the test's own
    set.
  - `js/test/support/yaml-project.mjs`, `yamlEpisode` of
    `js/test/project-fixture.mjs` and the episodes of
    `js/test/frame-fixtures.mjs`: helpers, deleted when nothing imports
    them.
  - `js/test/browser/layout.test.mjs`, `player.test.mjs`,
    `reframe.test.mjs`, `stage.test.mjs`, `take.test.mjs`,
    `js/test/viewer/real-viewer.test.mjs` and `take.test.mjs`: import
    `loadEpisode` only to load a `.json` document, and import `loadMovie`.
- [x] 2.9 Implement decision 11 by file: the refusal in
  `machinome/movie/cli.py` and on the Node side; `js/src/episode.mjs` and
  the `yaml` dependency deleted, what movies use of it moved; the formats,
  the paper sets, `EPISODE_SETS` and the three kinds of `SHIPPED_SETS`, the
  commands' episode branches and the comments that name an episode. 2.6
  and 2.7 pass, every test written again in 2.8 passes, and the evidence
  gives the count of what is left of `episode`, `yaml`,
  `machinome-video-draft` and `paper` under `machinome/movie/` and
  `tests/`, each named with why it stays (for example the internal
  `paths.episode`, the path of the movie document).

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

- [x] 4.1 Red: with the framework of phase 3, every test that evaluates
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
  requires, `Loop` and `normalized-loop` refused naming `Take`,
  `take.kind` and `model.timeMode` gone and an older document refused; and
  the YAML form of a film removed, its formats `machinome-video-draft/0.2`
  to `0.4` and the sets `paper`, `paper-split` and `source-only` with it, a
  YAML source refused by name, a project set free to take those kinds.
  `README.md`: its one sentence offering the YAML form changed in place,
  nothing added ("A project declares a movie of its machine in Python, or
  writes an episode in YAML; the command evaluates it" becomes "A project
  declares a movie of its machine in Python; the command evaluates it").
  The movie's pages of the framework's manual that name the loop, the time
  mode or the YAML form (`packages/machinome/docs/howto/declare-a-movie.rst`,
  `docs/reference/movie/document.rst`, `reference/movie/command.rst`,
  `reference/movie/index.rst`, `reference/cli.rst`, the movie's paragraph
  of `docs/architecture.md`, and `reference/movie/episode.rst`, which goes)
  revised with the framework's manual (its task of the manual), under
  `skills/write-the-manual/SKILL.md`, with the tests that read them
  (`js/test/repository.test.mjs`, `EPISODE`; `tests/test_repository.py`,
  `PAGES`).
- [ ] 5.2a `workflow/warts.md` of this package: what the rewrite of the
  spec text for the YAML form's removal found and did not change, the
  baseline promising for movies what neither runtime does: a mark or a
  highlight on a part the view hides is not refused; a ring's padding is
  not held to 0 to 0.25; overlapping titles in one shot are refused only
  when they are the same element. And the two things only the YAML form
  could say, which no film of the catalogue used: a label aimed at a point
  of the world, and a spoken reveal shown in another case or punctuation
  than the narration.
- [ ] 5.3 `openspec validate unify-the-simulation-model --strict` from
  `packages/machinome-movie`; sync and archive with the framework's change
  (its task 6.6). At sync, `source-only-shots`, every requirement of which
  is removed, leaves `openspec/specs/`, and the Purpose of each capability
  that names episodes (`camera-up-and-field-of-view`, `keyframe-easing`,
  `movie-document`, `shot-transitions`, `stills-and-clips`,
  `text-animation`) is written for movies, which no delta can state.
- [x] 5.4 After the answer of task 0.3: the requirements of design "Open
  Questions", item 3, revised in this change's deltas before it is
  archived. Done when the spec text was rewritten to ruling 3: every
  baseline requirement that names a YAML episode or its form is removed or
  written for movies alone, `movie-document` "A YAML episode loads into the
  same resolved shape" removed, and the capabilities written only in the
  episode's words given deltas of their own; built by tasks 2.6 to 2.9.
