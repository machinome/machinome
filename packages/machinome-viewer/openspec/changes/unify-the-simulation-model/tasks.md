How to read these tasks:

- Every behaviour is proved failing before it is implemented: write the
  test named in the task, run it, see it fail for the reason stated, then
  implement until it passes. Widget tests run with the widget's vitest from
  `machinome/viewer/web/widget`; the package's Python and browser tests run
  on the framework bench's venv from `packages/machinome-viewer`. One heavy
  process at a time.
- Each group says which task of the framework's change
  (`packages/machinome/openspec/changes/unify-the-simulation-model/tasks.md`)
  it waits on. The framework's tasks place the whole of this change at its
  task 4.6; groups 1 to 3 may start as soon as the framework task they wait
  on is done, since the corpus is handed over at framework tasks 1.19 and
  2.8.
- "The runtime" is `machinome/viewer/web/widget/src/clocked` until task
  4.16 renames it. New test files get names that say no sort of machine
  from the start.
- Nothing merges to `main` before the framework's change does. Nothing is
  pushed or published.

## 0. Before anything is applied

- [ ] 0.1 The pilot reads this change beside the framework's.
- [x] 0.2 Bring him the four items of the proposal's "Not stated by the
  plan: for the pilot". Ruled on 21 December 2026; his answers are recorded
  in the proposal, that section, items 1 to 4.
- [x] 0.3 Bring him the standing of the three open changes of this package.
  Ruled on 21 December 2026; recorded in the proposal, "The other changes
  open in this package": all three archived as they stood, before this
  change.
- [ ] 0.4 `openspec validate unify-the-simulation-model --strict` from
  `packages/machinome-viewer` passes.
- [ ] 0.5 With the pilot's authority only: the planning commit on branch
  `unified-model`, with the framework's.

## 1. Signals and time in the runtime

Waits on framework task 1.19 (the corpus regenerated with signal and run
steps, still in the event-driven block of version 8). Task 1.1 waits on
nothing but 0.5.

- [x] 1.1 Red: new `src/clocked/counters.test.ts` asks a counting context
  of the runtime for relations examined, `nextEvent` calls, level
  evaluations, bound evaluations, quadratic solves and poses over one
  request; fails, there is no seam. Add the counters, private, off unless
  a test turns them on, imported by no public module. Run a fixed script of
  today's `move` requests over the documents of today's
  `src/clocked-corpus.json` and write the numbers and the script into the
  test as literals and into the change's `evidence.md`: "today's numbers"
  for every later cost task.
- [x] 1.2 Red: copy the framework's regenerated corpus byte for byte over
  `src/clocked-corpus.json`; `src/clocked/clocked-corpus.test.ts` pins its
  bytes and replays it, and fails on its `signal`, `run`, `restore` and
  `reset` steps.
- [x] 1.3 Red: the corpus's two corrected cases fail on today's runtime
  (the `floor(crank / 36)` fixture counts 6 teeth where it must count 7;
  two relations whose landings come in the opposite order to their solved
  fractions fire in fraction order). Read the branch before a crossing
  where the path resumes (`src/clocked/events.ts`, line 228), and choose
  the next event by its landing instant (`src/clocked/machine.ts`, line
  213). Both cases pass; 1.1's numbers are unchanged.
- [x] 1.4 Red, new `src/clocked/time.test.ts`: on a document whose machine
  declares no clock, `state()` holds `time` at `0.0`, `clock()` answers
  `'time'`, and `snapshot`, `restore` and `reset` carry it. Implement the
  clock in every bank.
- [x] 1.5 Red, new `src/clocked/signals.test.ts` and the corpus: a signal
  moves nothing until a run; no duration means one second; a run of the
  signal's duration lands exactly on its target; two signals sent before a
  run start together; a new signal replaces the one on its way, which
  reports `cancelled`; `admitted` across two runs; `run(0)`; a negative or
  non-finite run refused naming the instant; the refusals when sent (both
  or neither of `to` and `by`, a bad duration, a state, `time`, an unknown
  name listing inputs and instructions, `to`, `by` or `duration` on a named
  signal). Implement signals, their exact end instants and the run as one
  request over a piecewise path.
- [x] 1.5a Red, `src/clocked/signals.test.ts` (ruling 19): a signal on an
  input declared `dtype: "int"` from 0 to 10 over one second, run for
  0.25 s, leaves the bank at 2.5, a part it places where 2.5 puts it and a
  committing relation reading it reading 2.5; run on, the input stands at
  exactly 10; a scaled whole-number input ends on its rounded native
  target. Implement: the target converted once, no rounding of a driver's
  banked value at a run's end while its signal is on its way.
- [x] 1.5b Red, `src/clocked/signals.test.ts` and the corpus as
  regenerated at framework task 3.16 (its Counter's last step lists no
  entry for the zero-duration signal no run listed): a signal listed by a run and then replaced a thousand times
  with no run between is listed by the next run as two entries, the first
  `cancelled` with its travel and the last on its way, and the machine
  keeps no more than one replaced signal per input between the two runs; a
  signal sent and replaced with no run between, or ended by `restore`
  before any run, is listed by no run; a run of zero seconds lists a signal
  `active` at 0, and the next lists it `cancelled`; a refused run puts back
  what it took. Implement the bounded keeping of replaced signals.
- [x] 1.6 Red, the corpus's joint cases: one moving name lands in it; two
  land in the clock; two crossings at one instant in different names are
  two events in bank order. Implement the classification of a level per
  set of moving names, derived at load from the per-input shapes and kept
  per set, and the landing rule.
- [x] 1.7 Red, the corpus's second-degree cases: `floor(a * time)` with `a`
  gliding; a bound `50 - a*b/10` with both gliding halts at the last instant
  it holds; a level of degree three refused when the signal that makes it
  so is sent, nothing changed. Implement the square root per monotone
  stretch, split at the vertex, landed by the far-side walk.
- [x] 1.8 Red, `src/clocked/signals.test.ts`: a zero-duration signal on an
  input a part's placement reads is refused naming the input and the part;
  on an input only a committing relation reads it is admitted, moves first
  in the next run at the standing clock and fires its event. Implement the
  set of inputs a part's position reads, derived once at load from the
  pose expressions, colours excluded.
- [x] 1.9 Red, `src/clocked/split.test.ts` and the corpus's halt cases: a
  halt stops only the signals its level reads, the clock goes on, a later
  bound halts another signal in the same run, a halted signal does not
  resume, a signal halted at zero travel ends at once `blocked`; strict and
  non-strict surfaces at a signal's target and at a run's end. Implement
  the halt piece by piece.
- [x] 1.9a Red, `src/clocked/events.test.ts`, `src/clocked/split.test.ts`
  and the corpus (ruling 20, framework task 3.15): a relation counting the
  turns of a crank signalled 1001 turns over one second commits 1001
  events; a signal of one second asking a crank across more surfaces of a
  bound's level than `limits.max_crossings` is halted at the bound, not
  refused; a relation whose level is `crank > mark` writing `mark = crank`
  is refused naming it and the maximum, saying what the machine does and
  not to split the run, nothing committed; a signal of zero duration across
  more surfaces of one relation than the maximum is refused naming the
  input and saying to give it a duration; the Counter step of the corpus
  as regenerated at framework task 3.15 is replayed as that refusal,
  naming `crank`. Each fails on today's runtime,
  which refuses the first two by count (`clocked/events.ts`,
  `found.length > limits.maxCrossings`; `run/jumps.ts`, `span >
  limits.maxCrossings`). Implement the row of events with no time passing
  between them per relation, started afresh by each run; drop the count
  over a run and the caps of a location over a piece with duration; cap a
  bound's partition only on a piece of no duration.
- [x] 1.10 Red, `src/clocked/machine.test.ts`: a snapshot carries the bank
  and not the signals; `restore` and `reset` end every signal on its way
  `cancelled`. Implement.
- [x] 1.11 Red then green, `src/clocked/counters.test.ts`: 1.1's script as
  signals of the same travel, each followed by a run of its duration, gives
  the recorded events, landings, values and banks and the recorded counts
  of relations examined, `nextEvent` calls and level evaluations, with one
  pose a run; a run with nothing on its way on a machine where nothing
  reads the clock examines no relation and evaluates no level.
- [x] 1.12 Group end: the widget's suite green, the corpus replayed byte
  for byte, the counters equal to their recorded values.

## 2. `rate=` and `Play` in the runtime

Waits on framework task 2.8 (the corpus gaining a motor read and unread, a
rate gliding through zero, a position and a rate on one relation, a play
chain) and, as the review of group 1 found, on framework tasks 4.1 to 4.3:
until the one form the document publishes neither `rates` nor `plays`, so
this group is built with task 4.1 of this change (the loader of the one
form) on the corpus regenerated as version 17.

- [x] 2.1 Red: the regenerated corpus copied byte for byte; its new cases
  fail on the runtime.
- [x] 2.2 Red, new `src/clocked/rate.test.ts` and the corpus: a motor's part
  stands where the closed form says at scripted instants, through a glide,
  split across runs, through zero rate, with a position law and a rate on
  one relation; a gear and a part placed by a law of the motor's part
  follow it; the memory ids are not in what a page reads as an input, and a
  snapshot carries them. Implement the memory per `rate=` relation in the
  bank under the ids the document declares, its captures, and the pose
  through the published expression.
- [x] 2.3 Red, new `src/clocked/play.test.ts` and the corpus: the follower is
  `max(source - high, min(held, source - low))` between captures, as the
  framework's engine has it (its task 2.7, where the formula first written
  here was found wrong); collected
  at a flank and released on reversal; a chain of three plays; a stop
  through the chain halts the originating signal. Implement the held memory
  and its captures.
- [x] 2.4 Red then green, `src/clocked/counters.test.ts`: a motor nothing
  reads does no `nextEvent` call, no level evaluation and no solve over one
  run of 10 s or 1000 s and over 60 or 6000 runs, its final position
  bit-exact; a frame at rest with such a motor adds to `time` and nothing
  else.
- [x] 2.5 Red: the refusals by name when the signal that would cause them is
  sent, nothing changed (a rate curved in a source when an event reads the
  part; a cam over a part whose rate glides; a rate multiplying two sources
  gliding together; a rate curved in a gliding source). A range on a part
  a `rate=` relation moves is not refused at load: by the framework's
  ruling 18 it is judged where a run ends and at scheduled instants, as a
  range the engine cannot follow is.
- [x] 2.5a Red, `src/clocked/rate.test.ts` (ruling 20, framework task
  3.15): a motor whose rate switches at every turn of its own part, run for
  ten seconds in one run, switches some two thousand times and is admitted,
  its part where the closed form puts it; the astrarium's motor wound
  slowly, its switch changing branch at one representable instant after
  another, is refused naming the rate relation and the level, nothing
  changed, the message saying what the machine does and not to split the
  run. Implement the row for each switch of a rate law.
- [x] 2.6 Group end, as 1.12.

## 3. Instructions of several drivers

Waits on framework task 3.5 (an instruction naming two drivers sends two
signals) and the corpus regenerated after it.

- [x] 3.1 Red, `src/clocked/signals.test.ts`: a named signal whose
  instruction names two drivers sends two signals together over its
  duration and answers a list of two entries; the refusal of an instruction
  naming several drivers goes, the refusal of one targeting a state stays.
  Implement.
- [x] 3.2 Group end, as 1.12.

## 4. The one form, the page, the app, the panel

Waits on framework tasks 4.1 to 4.3 (version 17, the `machine` block on
every machine, controls on every machine, the corpus regenerated as
version 17). This is the framework's task 4.6.

- [x] 4.1 Red, `src/version.test.ts`, `src/clocked/document.test.ts`,
  `tests/test_version.py` and `tests/test_bundle.py`: a version 17 document
  with its `machine` block (`rates`, `plays`) loads on a machine with and
  without a `State`; every version from 1 to 16 is refused by name, saying
  to export again; a document reading `$t`, or a version 17 document
  carrying `program` or `animation`, is refused by name; `package.json`
  declares document versions `[17]`, and the bundle, `describe` and the
  handle report it. Implement the loader of the one form.
- [x] 4.2 The corpus regenerated as version 17 copied byte for byte; its
  test pins the bytes and replays it green.
- [x] 4.3 Move what the runtime imports from `widget/src/run` (`nextAfter`,
  the jump walk, `evaluateExpression`, `JUMP_PRIMITIVES`, `PathHost`,
  `ProgramJump`) into a module the runtime owns, confirmed against the
  import graph, with no behaviour changed; then delete `widget/src/run`, its
  worker, `src/running-corpus.json`, `src/time-drive-corpus.json`, the
  Follow and profile fixtures, and the tests of the removed capabilities
  (among them `tests/test_running_document.py`,
  `tests/test_time_drive_document.py`,
  `tests/test_source_timing_browser.py`,
  `tests/test_profile_document.py`). Name each deleted test file in
  `evidence.md` with the requirement it proved and what replaces it. The
  suite passes.
- [x] 4.4 Red, `src/draw-on-change.test.ts` and
  `src/machine-change.test.ts`: on a continuous mount every frame runs the
  machine by the frame's wall seconds times `speed()`, capped as
  `clockAdvance` caps it; a frame at rest adds to `time`, examines nothing
  (the counters), poses nothing and draws nothing; a frame a signal or a
  motor moved poses and draws once; the page is told of a frame in which a
  bank value other than `time` moved and of no frame in which only `time`
  moved. Implement the frame on every machine; delete the clock transport.
- [x] 4.5 Red, new `src/machine-handle.test.ts`: `viewer.machine()` exists
  on a document whose machine declares no `State`; `signal(name, {to, by,
  duration})` and `signal(name)` answer a promise of a list of `{input,
  status, admitted}`, a list of one for a single input, resolved when every
  signal it sent has ended; a refused signal throws when it is sent and
  changes nothing; `stop()` stops time and the signals stand, `run()`
  starts it again; `run(seconds)` on a stopped machine lets exactly that
  many seconds pass and draws once, and returns at once, not a promise, the
  run's record as plain data under the producer's names (`origin`, `end`,
  `commits`, `stops`, `signals`), equal field for field to what the corpus
  records for the same run; `run(seconds)` on a machine whose time is
  running is refused naming `machine().stop()`, nothing changed; a page
  that calls `stop()` as soon as the mount answers gets the machine at rest
  at time zero, no frame having moved it; `state()` holds `time`.
  Implement the handle.
- [x] 4.5a Red, `src/machine-handle.test.ts` (framework task 3.16): on a
  stopped machine, a signal replaced by another before time runs has its
  promise answered `cancelled` when it is replaced; on a running machine,
  two signals sent on one input between two frames leave the first
  answered `cancelled` at once; a signal a frame's run listed and that is
  replaced is answered `cancelled`, the next run listing it once. Fails:
  today's runtime has no signals, and a promise no run lists would never
  settle. Implement.
- [x] 4.6 Red, new `src/refusals.test.ts`: one test per row of the
  proposal's table "What is removed", asserting that the member throws and
  that the message names what was called and what to write;
  `setSpeed(0)` refused naming `machine().stop()`, a positive speed
  accepted; `machine().clockPlaying()` refused saying nothing replaces it.
  With `src/options.test.ts`: the mount options `animation`, `autoplay`,
  `time` and `run` carrying `dt`, `record`, `autostart`, `nudge` or `jog`
  each refused at mount, before anything is loaded, naming the option and
  what to write (design, decision 4); `speed` accepted; an on-demand mount
  given no `animation` and no `autoplay` accepted. Implement the refusals in
  one module.
- [x] 4.7 Red, `widget/app/app.test.tsx` and `tests/test_model_app.py`:
  `useMachine()` answers `{bank}` with no `drawing` on a machine with and
  without a `State`, re-renders once per frame in which the bank moved and
  not for a frame in which only `time` moved, and loses no change made
  before its subscription; `usePlayer()` plays an instruction as a named
  signal on every machine, its promise resolving `'ended'` when every
  signal ended and `'stopped'` when the player stopped it, its `stop()`
  ending the signals where they stand `cancelled`; `useLayers()` on every
  machine; an app calling `usePose()` or `usePlay()` is refused in its
  place, the notice naming `useMachine()` or `usePlayer()`. Implement the
  helper and the runtime's end of a signal where it stands.
- [x] 4.8 Red, `src/partControls.test.ts` and `src/selectedControls.test.ts`
  on the framework's control fixtures exported at version 17: a `Button`, a
  `Turn` and a `Slide` on a machine with no `State` are touchable; a press
  sends the button's named signal; a turn sends signals on its input,
  measured through the published `per_unit`; the part follows the bank and
  never the pointer. Implement controls on every machine.
- [x] 4.9 Red, the panel's tests (`src/clockedControls.test.ts`,
  `src/runControls.test.ts`, `src/drivers.test.ts`, `src/playback.test.ts`,
  rewritten as the panel of one machine): the panel's instruction buttons,
  typed values and nudges send signals; a nudge sends one signal `by` the
  amount shown over the pace the model's own instruction states for that
  input (the Curta's `Turn crank`, `by` 360 over 2 s: a nudge of 90 over
  0.5 s of machine time), or over 0.2 s where none states one, the amount
  editable and moving nothing when edited; a held jog sends a signal toward
  the end of the input's range at the nudge's pace, keeps going on an input
  with no range, and its release (or a lost pointer, focus or page) ends
  the signal where the input stands; the speed ladder is offered on a
  machine with no `State`; no timeline bar, play or pause, step, clock
  transport or readout of elapsed time is built, and nothing on the panel
  stops time; the drawn transitions are gone. Implement, and delete
  `clocked/drawing.ts` and its tests.
- [x] 4.10 **Show the pilot the slider.** On the floor's port, on a scratch
  copy of a real model with a ranged input (the Enigma's case, or the
  Curta's selectors), a working page in which dragging the slider sends a
  signal by his idea of 20 December 2026: "The slider issue, I have an
  idea: the slider moves the input following the time scale. onslide on one
  side measures the percent, calculate the timescale, and signal for it to
  follow. should work." The note's reading, to be checked with him on the
  page: each move of the hand sends a signal to where the thumb is, over
  the time the hand took, converted to machine seconds by the timescale.
  Record what he says here. Nothing of the panel's drag is built before.
  Shown on 21 December 2026 on the floor's port, on a scratch copy of the
  OpenMANIPULATOR-X (five ranged inputs; the Curta and the Enigma are not
  yet on the one model), the drag built as a proposal outside the branch
  to the note's reading: each move of the hand one signal to where the
  thumb is, over the time the hand took, in the machine's seconds; the
  thumb the hand's while held; a thumb that jumped (a click on the track,
  a key) one signal over the input's own pace. His answer: "slider is
  great".
- [x] 4.11 On his answer to 4.10 only: red, `src/follow-the-slider.test.ts`
  and `tests/test_follow_the_slider.py` rewritten to what he approved, then
  the panel's drag built.
- [x] 4.12 Red, `src/widget.test.ts` and `src/options.test.ts`: the export
  page's `?t=2.5` runs the machine from rest to 2.5 s, with the signals on
  by default and nothing sent, before the first drawing, then time runs on;
  `?autoplay=` is refused naming that a machine runs from the moment it is
  loaded and `?t=` for an instant. Implement.
- [x] 4.13 Red, `tests/test_capture.py`: `machinome viewer capture --time
  2.5` photographs a default-on motor's part where 2.5 s carry it; no
  `--time` photographs the machine at rest; a negative or non-finite
  `--time` is refused before any browser starts; a staged document of a
  version before 17 is refused naming the version; every staged document,
  instructions included, is captured on demand, the machine run with
  `machine().run(seconds)`. Implement in `capture.py` and `stage.py`.
- [x] 4.14 Red, `src/develop.test.ts`, `src/reloader.test.ts` and
  `tests/test_server.py`: the development page mounts with no animation
  controls and its machine running; a republish of the same machine
  identity keeps the bank, the clock and a signal on its way; a different
  identity loads the new machine at rest and the page says it was reset.
  Implement.
- [x] 4.15 Red, `src/inspector.test.ts`: the inspector's machine chrome has
  no descendant-focus buttons and no Reset button on every machine; a plain
  viewer keeps both. Implement.
- [x] 4.16 Rename (design, decision 12): the runtime's directory,
  `clockedControls.ts`, the `Clocked…` error classes and interfaces, the
  test files. Red first: new `src/names.test.ts` greps the widget's source
  and the package's Python for the identifiers of the framework's design
  section 21 outside the table of refusals, and fails on every hit; it
  passes when the renames are done.
- [x] 4.17 The API version raised once in `package.json`, as the
  viewer-package delta states; `describe`, the bundle and the handle agree
  (`tests/test_version.py`). `README.md`: the one sentence that names a
  posed, running or clocked machine changed in place, adding nothing.
  `CHANGELOG.md` under "Unreleased": one entry, naming the API. 
  `workflow/warts.md`: the event lost a few ulps past a request's start,
  and the slider held while the transport plays, recorded as taken up.
- [ ] 4.18 On scratch copies, never under `projects/`: the Curta's crank
  signal, the car's frame with its motor as `rate=`, the Enigma's key press
  in a real page; milliseconds and counters recorded in `evidence.md` (the
  framework's task 4.7). A difference in events is a finding, never a
  tolerance.
- [x] 4.20 A slow host keeps the wall's pace. Red, `src/runtime/clock.test.ts`
  and a mount test with a clock the test controls: at four frames a second
  a signal of six seconds ends six seconds of wall time after it was sent,
  each frame running a quarter second; a stall of ten seconds advances the
  clock by half a second at speed 1 and by five at speed 10, the rest
  lost. Fails: the cap is four sixtieths of a second. Then `clockCap` is
  half a wall second at the current speed, the comments of `clock.ts`
  say why, and every test that pinned four frames' worth is brought to
  it, each named. The corpus replay and the counters do not move.
- [x] 4.21 A blocked signal says what stopped it (the framework's ruling
  21). Red, `src/machine-change.test.ts` or the handle's own test file,
  `app/app.test.tsx` and `src/panel.test.ts`: a page's signal blocked by a
  declared stop answers an entry whose `stops` holds that stop as
  `run(seconds)` reports it for the same signal on a stopped machine;
  completed and cancelled entries answer an empty list; a signal of
  several inputs lists each input's own stops; the panel's report of a blocked gesture names the
  coordinate that stopped it. Fails: an entry has no `stops`. Then the
  entries carry them, the panel reports the coordinate, the manual's test
  gets its entry, the API version is raised once more, and the Python
  tests that read a blocked report are brought to it, each named.
  `usePlayer()` is not changed: its promise answers `'ended'` or
  `'stopped'` as ratified, a halt and a landing not told apart; an app
  that wants the stop sends its signal through `useViewer().machine()`.
  The task's first wording asked for it by the ordering session's
  mistake, corrected in review on 22 December 2026.
- [x] 4.19 Group end: the widget's suite and the package's Python and
  browser suites green, the counters equal to their recorded values (the
  framework's task 4.8).

- [x] 4.22 The runtime stops a path where the framework's engine does
      (framework tasks 3.17 to 3.19 and 3.21). Red: the framework's
      regenerated corpus copied byte for byte, its replay failing on the
      new machines and only on them (a bound one unit in the last place
      short of the target taken for no stop and the run refused; a bound
      flat at its limit up to a kink stopping the path at its start, for
      one signal and for two together; a landing a rounding short of the
      end of a joint piece; two inputs stopped at one instant by bounds
      of their own, at the end of a path, by signals of no duration, and
      beside a level both move). Then `src/runtime/bounds.ts` lands each
      as `Bounded.clip`, `_crossed`, `clip_joint` and `_crossed_joint`
      now do, and `src/runtime/machine.ts` with `path.ts` halts a piece
      as `Machine._clip_piece` now does with `_halted`, `_exceeded` and
      `_drawn_back`: two stops in one input told apart by their
      landings; no other name carried past its end when the fraction is
      1; no input past a landing found for it; a stop met when the
      inputs it reads stand at its landing; no level above its limit at
      the halted point. The corpus replayed byte for byte, the counters
      equal to the framework's.

## 5. The manual and the records

Waits on framework phase 6 (task 6.1, the manual).

- [ ] 5.1 The viewer's pages of the Machinome manual, under the workspace's
  `skills/write-the-manual/SKILL.md`: the operating guide of one machine;
  the host reference with `machine()`, its signals and what they answer,
  the speed, and every removed member with what its refusal says to write;
  the app's hooks, `usePlace` among them, and `machine().place(name)`; the
  capture's `--time`; the export page's `?t=`. The
  manual's own tests and a strict build.
- [ ] 5.2 The decision records of design decision 13, their index entries,
  the superseded and amended records marked.
- [x] 5.3 What the pilot decided at 0.3 for the three open changes is done:
  all three were archived on this branch on 21 December 2026, before this
  change.
- [ ] 5.4 `openspec validate unify-the-simulation-model --strict`; sync and
  archive with the framework's task 6.6, as the framework-change procedure
  says.
