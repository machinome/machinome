## Context

The authority is the framework's change of the same name: its
`proposal.md` ("What a developer writes", "Ruled on 20 December 2026",
rulings 1 to 20, and "Known and not solved", point 3), its `design.md`
section 25 (the `machinome-movie` entry) and its `tasks.md` phase 5; and
this change's own `proposal.md`, "Ruled on 21 December 2026", rulings 1
and 2. Nothing here adds a word a film's author writes: `Take`, `Move`,
`Trigger`, `Mark`, `marks`, `run`, `keys` and the document's other fields
stay as they are; `Loop` and `normalized-loop` are refused by name
(decisions 9 and 10), and two document fields go, `take.kind` and
`model.timeMode` (decisions 3 and 10).

What the movie does today:

- **Recording** (`machinome/movie/evaluate.py`, `_record`). For a `Take` it
  constructs `Sim(model)`, refuses unless `sim.clocked`, compares
  `sim.identity` with the export's `clocked.identity`, then makes each step
  with `sim.move(input, to=|by=)` or `sim.trigger(instruction)`. Those
  requests take no machine time: a step's `over` (or its instruction's
  duration) is how long the film draws it, not how long the machine took.
  It writes each `Request` verbatim (`origin`, `end`, `admitted`, `commits`
  with `fraction`, `value`, `targets`, `relations`; `stops` with
  `coordinate`, `side`, `bound`, `value`, `input`, `fraction`) and the bank
  (`sim.snapshot().values`) at every mark, under a block `{kind: "clocked",
  identity, initial, steps, banks}` (line 378).
- **The loop.** `Loop` (`machinome/movie/take.py`, lines 300-314, exported
  by `machinome/movie/__init__.py`) is the other form a movie's take takes
  today: its `marks` are model seconds, and evaluation (`evaluate.py`,
  lines 52-59) reads its length from the export's `animation.loop` and
  writes `model.timeMode: "normalized-loop"` and no `take` block. The
  schema requires `model.timeMode` of every document
  (`js/schema/machinome-movie-0.2.json` and its copy
  `machinome/movie/machinome-movie-0.2.json`, `model.required`), and both
  runtimes accept its two values (`document.py`, `TIME_MODES` at line 57
  and `check_take` at lines 213-220; `js/src/movie.mjs`, `TIME_MODES` at
  line 30, `checkTake` at lines 177-183, and `checkProject` at lines
  757-763, which holds `expectedDurationSeconds` to `animation.loop`). A
  frame poses a view on a loop by a time over its length
  (`js/src/timeline.mjs`, line 132); the outline lists the loop under
  `takes.loop` (`js/src/live.mjs`, `takesOf`, lines 38-41) and
  `takeDocument` answers `null` for it (line 91); the stage poses it with
  `viewer.setTime` (`js/stage/runtime.tsx`, `poseView`, line 141) and
  mounts it at its time (lines 286-289); the take transport seeks it by
  `attachLoop` (`js/transport/take.ts`, lines 104-116, through
  `setTime` of `js/transport/viewer-handle.ts`, line 28); the player's take
  surface chooses between `attachTake` and `attachLoop` by the outline
  entry's `kind` (`js/player/index.ts`, lines 277 and 288;
  `js/player/model.ts`, lines 18 and 122). A YAML episode accepts only
  `normalized-loop` (`js/src/episode.mjs`, `validateEpisode`, line 309,
  after comparing its length with `animation.loop` at line 308).
- **The kind.** `take.kind` is written `clocked` by evaluation, listed and
  required by the schema's `take`, and required by `attachTake`
  (`js/transport/take.ts`, line 82); the outline's take entry carries
  `kind: 'clocked'` (`js/src/live.mjs`, line 40), and the transport has a
  `kind` of its own, `'clocked' | 'loop'` (`js/transport/take.ts`, line 26).
- **The pose rule** (`js/src/take.mjs`, `bankAt`; Python's
  `machinome/movie/document.py`). The bank at take time `t` is the bank
  before the step with the input interpolated and the commits whose
  `fraction ≤ f` written; the replay at the marks writes `end` and the
  targets and must equal the recorded banks id by id.
- **The page.** The stage (`js/stage/runtime.tsx`) mounts the viewer
  on demand (`renderMode: 'on-demand'`, `animation: 'external'`,
  `autoplay: false`) and poses a view on a take by `machine().restore`.
  The player's take surface (`js/player/index.ts`) mounts continuously and
  poses through the take transport (`js/transport/take.ts`:
  `attachMachine`, `attachTake`).
- **The check of the viewer** (`js/src/render.mjs`, `replayTakeOnViewer`):
  for each step, `machine.restore` the bank before it, `machine.move(input,
  {to|by})`, and compare `origin`, `end`, the commits' `fraction`, `value`
  and `targets` exactly.

What the framework's change makes of those calls: `sim.move`, `sim.trigger`
and `sim.clocked` are refused by name (its phases 1 and 3); every bank
holds `time` and, for a `rate=` relation or a `Play`, ids the engine mints
(its section 8, ruling 8: not in `sim.state`, carried by snapshots and "a
film's record"); `sim.run(seconds)` returns a `Run` whose commits give
`time` and `signals` where a `Commit` gave `fraction` and `value`, whose
stops give `time` and `signals`, and whose `signals` give `admitted` and
`status` (its section 3, rulings 3 and 4); the export's block is `machine`
(ruling 9), and the export carries no `animation` object; `Time(loop=...)`
and `self.time` are refused (ruling 14). The viewer's companion removes
`machine().move`, `setTime`, `setDriver` and `driver`, opens only version
17, and gives every machine `signal`, `run()`, `stop()` and `run(seconds)`
on a stopped machine.

## Goals / Non-Goals

**Goals:**

- The three `Take` films of the catalogue and the fixture `count` record
  and check on the one model with their steps as written; the fixtures
  `tour` and `minimal` film the seesaw through a take of their own
  (decision 9).
- A movie films its machine only through a `Take`: `Loop` and
  `normalized-loop` are refused naming `Take`, and the loop's code and
  tests go.
- A recorded document keeps every field and its meaning except `take.kind`
  and `model.timeMode`, which it no longer writes; banks gain the clock. A
  document written before this change is refused, a loop's by name.
- A film's page poses what the record says and never lets the viewer's
  clock run.
- The suite's film tests are kept, none skipped, but for those that prove
  only the loop, which go with it.

**Non-Goals:**

- Rewriting the seventeen films that declare a `Loop` or say
  `normalized-loop`; each is its project's, on its `unified-model`
  worktree (Migration Plan).
- What becomes of the YAML form beyond its refusal (Open Questions,
  item 3).
- New film features, or a new step word (a step that sends a signal on
  several inputs, a step of a `rate=` motor, a step of a machine that only
  runs). A need for one is brought to the pilot from a film that has it.
- Migrating any film of the catalogue; that is each project's, on its
  `unified-model` worktree.

## Decisions

### 1. A step is a signal and a run of its duration

A `Move(input, to=|by=, over=s)` is `sim.signal(input, to=|by=,
duration=s)` then `sim.run(s)`; a `Trigger(name)` is `sim.signal(name)`
then `sim.run(d)`, `d` the instruction's declared duration, which the class
already requires to be positive. Take time and the machine's clock then
advance together, from `0.0` at the take's start: the take is what the
machine did in those seconds, a default-on motor included. A step's signal
ends exactly at the run's end (framework section 8: "`sim.signal(x, ...,
duration=d)` then `sim.run(d)` always arrives exactly"), so a step never
leaves a signal on its way into the next.

*Not taken:* sending all signals first and one run of the take's length.
Steps would overlap, and a `by=` would be measured from where the input
stood when the take began.

### 2. What a step records, field by field

The record keeps its fields and their meaning, read from the run:

| Field | Today, from the `Request` | From the `Run` |
| --- | --- | --- |
| `origin`, `end` | where the input stood at the request's two ends | where the input stood in the bank before the run and after it |
| `admitted` | `Request.admitted` | the step's signal's `admitted` in `Run.signals` |
| `commits[].value` | `Commit.value` | where the step's input stood at that event, from the commit's `signals` |
| `commits[].fraction` | the share of the requested travel | `(time − start) / duration`, the share of the step's duration |
| `commits[].targets`, `relations` | as given | as given |
| `stops[].coordinate`, `side`, `bound` | as given | as given |
| `stops[].input` | where the input landed | where the step's input stood when halted, from the stop's `signals` |
| `stops[].fraction` | the share of the requested travel | the share of the step's duration at the stop's `time` |
| `stops[].value` | the coordinate's value at the landing | not given by the framework's `Stop` (section 3 names `coordinate`, `side`, `bound`, `time`, `signals`); see Risks |

For a signal that is not halted, the share of its travel and the share of
its duration are the same number, since a signal carries its input
straight over its duration; the recorded documents of the three films keep
their fractions. A halted step is drawn as today: the frame interpolates
the input from `origin` to `end` over the whole step, where the machine
reached `end` at the halt and then stood; a film of a halted step is
already the rare case (`count` refuses one that admits nothing).

### 3. The take block names no kind

`take.kind` has one value, `clocked`, the name of a kind of machine. The
pilot, 20 December 2026: "I want to remove the property 'kind' from
everywhere and not see this word anymore as an entity in code." The block
is written without it, and the schema no longer lists it. A document that
carries it was written before this change, and also writes
`model.timeMode`, which the schema required: it is refused as older by
decision 10 before its schema is read. A document written without
`model.timeMode` that carries it is refused by the schema's closed field
list, naming `kind`. The outline's take entry loses its `kind`
(`js/src/live.mjs`, `takesOf`), and the take transport's own `kind`
(`'clocked' | 'loop'`, `js/transport/take.ts`) goes with the loop
transport (decision 9): every transport `attachTake` gives has a machine,
and `attachTake` reads no `take.kind`.

*Not taken:* keeping `kind: "clocked"`, which names a kind; a new value,
which would be a word the plan does not state.

### 4. Banks hold the clock and the minted ids

`initial` and every bank at a mark are `sim.snapshot().values`, as today,
so they gain `time` and the ids the engine mints for `rate=` and `Play`.
The document check holds `initial`'s ids to the ids the export's `machine`
block banks: its drivers, its states, its clock (`clock`, always `"time"`)
and the memory ids its `rates` and `plays` publish (framework section 19).
The replay at the marks sets the clock to the `time` the step started with
plus its `duration`, one floating-point addition, which is the machine's
(framework section 8: "A run's end is computed by the same addition as a
signal's end instant"), so three steps of 1.2 s leave `3.5999999999999996`
in the bank at the mark the take writes `3.6`; marks and lengths stay exact
decimals, the clock in a bank stays the machine's float. The frame's bank
inside a step moves the clock by `t − at` from the bank before the step,
and is exactly the replay's at the step's end. The minted ids are carried
from the bank before the step (Open Questions, item 2).

### 5. A step moves one input

A take step records one `input`. In the one model an instruction may name
several drivers and is sent as several signals together (framework section
14). A `Trigger` of such an instruction is refused at evaluation, naming
the step and the inputs. No film in the catalogue triggers one today (on
the machines films record today, the framework refuses such an instruction
until its phase 3).

### 6. The export's block, and what is refused

`take.identity` is held to `machine.identity`. An export without a
`machine` block was made before the one form; a take on it is refused
naming the export and `machine`, saying to export the model again. An
export with a `program` block is refused with the same advice, in place of
today's words. Nothing reads the export's `animation` object any more: the
one length a document holds to anything is the take's, held to its steps.

### 7. The page restores, the check runs, the take surface stops

- The stage restores each frame's whole bank, `time` included, through the
  machine transport, and never advances the viewer's time: the clock the
  machine shows is the frame's. A view has no other pose: `poseView`'s
  `setTime` and the mount's `time` go.
- The check of the viewer, before the first frame, restores the bank
  before each step on the stage's on-demand mount, sends the step's signal
  with `machine().signal(...)` and lets its duration pass with
  `machine().run(seconds)`, then compares the viewer's run with the record
  in the record's terms (decision 2). It needs the viewer's machine
  stopped for `run(seconds)` (framework section 25: "`run(seconds)` on a
  stopped machine"); whether the on-demand mount's machine is stopped, or
  the check stops it first with `machine().stop()`, is read from the
  viewer's companion when it lands.
- The player's take surface mounts continuously; once mounted, and before
  its first pose, it stops the machine with `machine().stop()`, so a
  machine that "runs from the moment it is loaded" stands at the bank each
  seek restores.

### 8. The API a take requires

Every film requires the Viewer API at which `viewer.machine()` answers
`signal`, `run(seconds)` and `stop()` on every machine; its number is the
viewer's companion's, and the stage's refusal names the reason `take`
(today `clocked take`).

### 9. Every film of a machine is a `Take`

Ruling 1 of 21 December 2026. A movie has a take, declared once, which its
shots cut from; `Take` is the one form it is declared in.

- `Loop` stays a name of `machinome.movie` only to be refused: a class
  declared on it is refused at class creation, naming the class, `Loop` and
  `Take`. A movie whose shots cut from two takes is refused at evaluation
  as today (`evaluate.py`, `_one_loop`), its other refusal naming only
  `Take`.
- Evaluation records every movie through `_record`; it reads no
  `animation.loop`.
- A YAML episode is refused when it is loaded (`js/src/episode.mjs`,
  `validateEpisode`), before its length is compared with the export's,
  naming `model.timeMode`, `normalized-loop` and `Take`. An episode can say
  nothing but `normalized-loop` today, so every episode is refused; what
  becomes of the rest of the YAML form is Open Questions, item 3.
- A film of a machine that only runs writes a `Move` of one of its inputs
  to where it stands, over the seconds the film shows; no word is added.
  Its step records `origin` equal to `end` and nothing admitted, with no
  stop. Evaluation refuses a step that admits nothing only when the machine
  halted it (`evaluate.py`, line 352, `request.stops and request.admitted
  == 0`, kept in decision 2's terms), so such a step is recorded, the
  machine's motors running through it.

What goes, by file:

- The loop's declaration and evaluation: `machinome/movie/take.py`,
  `Loop` (lines 300-314), whose name stays only to refuse, and the
  docstrings that name a loop (lines 1-11, 59-61, 212-215, 268-271);
  `machinome/movie/evaluate.py`, the loop branch (lines 49-59), the import
  of `Loop` (line 23) and the comment that names a loop (line 316);
  `machinome/movie/__init__.py`, its docstring (lines 7-9).
- Its document form: `machinome/movie/document.py`, `TIME_MODES` (lines
  56-57) and the mode branch of `check_take` (lines 213-220);
  `js/src/movie.mjs`, `TIME_MODES` (lines 29-30), the mode branch of
  `checkTake` (lines 177-183), the loop branch of `checkProject` (lines
  757-763), and the tests of the mode in `recordCrossings` (line 527) and
  `movieViewerApi` (line 671); `js/src/timeline.mjs`, the loop's pose (lines
  130-132); `js/src/live.mjs`, the loop of `takesOf` (lines 34-41) and the
  `null` of `takeDocument` (lines 88-91); `js/src/check.mjs`, the test of
  the mode (line 77); `js/src/render.mjs`, the tests of the mode (lines 126
  and 400); `model.timeMode` and `take.kind` in both copies of the schema,
  where `take` becomes a required field of the document.
- Its page: `js/stage/runtime.tsx`, `poseView`'s `setTime` (line 141), the
  mount's `time` (lines 286-289) and the `null` of `transport` (line 34);
  `js/transport/take.ts`, `attachLoop` (lines 104-116), `TakeTransport`'s
  `kind` (line 26) and the check of `take.kind` (line 82), its `machine`
  never `null`; `js/transport/viewer-handle.ts`, `setTime` (line 28);
  `js/player/index.ts`, the loop's branches (lines 277 and 288);
  `js/player/model.ts`, the take entry's `kind` (line 18) and the label
  `Loop` (line 122).
- Its tests, those that prove only the loop: `tests/test_take.py`,
  `test_a_loop_on_a_clocked_export_is_refused` (line 408) and
  `test_a_take_block_on_a_loop_document` (line 536);
  `tests/test_evaluation.py`, `test_export_that_is_not_a_posed_loop` (line
  393) and the case without `animation.loop` (line 321);
  `js/transport/take.test.ts`, "a loop transport" (lines 146-158);
  `js/stage/take.test.tsx`, the view on a loop (lines 63-72);
  `js/player/model.test.ts`, the loop's surface (lines 107-109);
  `js/test/take.test.mjs`, the loop refused on a clocked export (lines
  197-204); `js/test/viewer/transport.test.mjs`, the loop transport on the
  real viewer (line 76); `js/test/repository.test.mjs`, the words
  `#take/loop` (line 228).
- Tests that film the loop to prove something else are written again on a
  take, their assertions kept: `tests/test_declarations.py` (`Elsewhere`,
  line 339, and `Marked`, line 366, whose mark is written as a `Mark`),
  `tests/test_evaluation.py` (the expected document, line 69;
  `Elsewhere`, line 398); `js/test/live.test.mjs` (the tour's outline and
  take document, lines 106 and 116); `js/test/browser/player.test.mjs` (the
  tour's take surface, lines 323-355); `js/test/browser/take.test.mjs` (the
  tour's transport, line 59); and every Node test whose movie document says
  `normalized-loop` or whose viewer double answers `setTime`
  (`js/test/viewer-double.mjs`, `js/test/browser/render.test.mjs`,
  `js/test/browser/source-only-browser.test.mjs`,
  `js/test/pipeline/incremental-rendering.test.mjs`,
  `js/test/pipeline/review-pack.test.mjs`, `js/test/movie-document.test.mjs`
  and the documents of `js/test/frame-fixtures.mjs`). Those of them that
  load a YAML episode (`js/test/support/yaml-project.mjs`,
  `js/test/project-fixture.mjs`, and the episodes of `keyframes`,
  `camera`, `transitions`, `graphic-overlays`, `annotations`, `highlight`
  and `workflow`) wait on Open Questions, item 3.
- Its fixtures: `tests/fixtures/project/videos/takes.py`, `Playground`
  becomes a `Take` of the seesaw whose steps carry the beam through the
  tilts the loop gave it at the same seconds, with `Mark("rise")`,
  `Mark("top")` and `Mark("fall")` at 5, 10 and 15 s and a length of 20 s,
  so the shots of `tour` and `minimal` stay as written; the seesaw's model
  and export (Risks); `js/fixtures/documents/minimal.json` and `tour.json`,
  `js/fixtures/resolved/minimal.json` and `tour.json`, and every document
  of `js/fixtures/invalid/`, written again without `model.timeMode` and
  with a take block; `js/fixtures/README.md`.

*Not taken:* keeping `Loop` for a machine that only runs. The ruling gives
that film a `Move` to where its input stands.

### 10. The document names no time mode

Ruling 2 of 21 December 2026. Evaluation writes no `model.timeMode`, and
the schema no longer lists it. Every document of `machinome-movie/0.2`
written before this change carries it, since the schema required it, and
none written after does; so both runtimes read it after the format
(`document.py`, lines 71-74; `js/src/movie.mjs`, line 97) and before the
schema (`document.py`, line 75; `js/src/movie.mjs`, line 98), and refuse a
document that writes it: one that says `normalized-loop` naming
`model.timeMode`, `normalized-loop` and `Take`; any other naming
`model.timeMode`, saying the document was written before this build and
the movie must be evaluated again. A recorded take would be refused anyway,
its identity having changed (framework section 19); this refusal says why
in the author's terms before anything else is read. The format stays
`machinome-movie/0.2`: the rulings name no other, and `model.timeMode` is
what tells the two writings apart.

Every reader that asked the mode now reads the take every document has:
`recordCrossings`, `movieViewerApi`, `check.mjs`, `render.mjs`,
`takeDocument` and the frame. A document without a `take` block is refused
by the schema, naming `take`.

*Not taken:* a new format string, which would be a value the rulings do not
state; leaving an older document to the schema's closed field list, which
would name `timeMode` as an unknown field and not say to evaluate the movie
again.

## Risks / Trade-offs

- [The page's answer to `run(seconds)`] → The framework's section 25 states
  that a page's `signal` answers a list of `{input, status, admitted}`, and
  that `run(seconds)` exists on a stopped machine, but not what
  `run(seconds)` answers. The check needs the run's commits with their
  `time`, `signals` and `targets`, as the Python `Run` gives them. Read from
  the viewer's companion before task 3.1 is written; if it does not give
  them, brought back to the lead before the check is changed.
- [`stops[].value`] → The framework's `Stop` gives no value of the stopped
  coordinate. The movie keeps the field only if the run gives it; otherwise
  the field's fate is brought back with the evidence (no reader of the
  movie uses it: the pose rule reads `commits` only).
- [A step to where its input stands] → What the framework's run gives for a
  signal of no travel is not yet shown. It is proved red first on the
  counter (task 1.3); if the framework halts or refuses it, the film of a
  machine that only runs has no step to write, and that is brought to the
  pilot, since the ruling adds no word for it.
- [The fixture seesaw is refused at class creation after the framework's
  phase 3, and its export has no `machine` block] →
  `tests/fixtures/project/models/seesaw.py` declares `Time(loop=20)` and
  reads `self.time`; every test that evaluates `tour` or `minimal` would
  fail at import, and a take of it needs an export of the one form. Its
  model is rewritten with a driver and a law of it in place of the time,
  the tree and its names unchanged, its export made again with the
  framework's `machinome export`, and `Playground` becomes a take of it
  (decision 9, task 4.1).
- [Every fixture document and most Node test documents say
  `normalized-loop`] → Each would be refused as older before reaching the
  rule it tests. They are written again with a take block and no
  `model.timeMode`, the words each refusal must contain unchanged, so the
  shared fixtures still pin the same rules (task 2.1).
- [Viewer mount options] → The stage and the player mount the viewer with
  `animation: 'external'` and `autoplay: false`; the page's `?autoplay=` is
  removed by ruling 10. Whatever the viewer's companion makes of the mount
  options is followed; no film option depends on them.
- [Every take is recorded again, and every loop film is refused] →
  Intended: a bank taken against one machine means nothing against another
  (framework section 19), and a movie's machine is a `Take` (ruling 1). The
  three take films are re-evaluated in their projects' migrations; the
  seventeen loop films are refused until their projects rewrite them.

## Migration Plan

Outside this change, as context. Counted in the catalogue's main checkouts
on 21 December 2026 (`rg` under `projects/`, project worktrees,
`enigma-i-worktrees/` and `engines-reconstruction` excluded):

- 3 Python movies declare a `Take`: `Calculators/Curta-Type-I-3x`
  `videos/addition` (`takes.py`, `Addition`) and `enigma-i`
  `videos/first_keypress` (`TwoStrokes`) and `videos/teaching_cycle`
  (`TwoPresses`). Each is re-evaluated, its steps unchanged, after its
  model migrates.
- 13 Python movies declare a `Loop` and 4 YAML episodes say
  `normalized-loop`. Each is rewritten when its project migrates (ruling
  1): a Python movie's `Loop` as a `Take` whose steps are `Move`s of the
  drivers the migrated model declares, or `Trigger`s of its instructions,
  with a `Mark` after the step that ends at each mark and the shots' model
  times in take seconds; a YAML episode as a Python movie with a `Take`. A
  machine that only runs gets one `Move` of an input to where it stands.

| Film | Form | Model and what positions it |
| --- | --- | --- |
| Leonardo `machinome-release-1` to `-6`, with `-4-pt-br` and `-5-pt-br`, and `study-1-pt-br` (9) | Python `Loop` (`Sawmill`) | `LeonardoHydraulicSawmill`, `Time(loop=PASS_SECONDS)`, `self.cycle = PASS_ANGLE * clip01(self.time / PASS_SECONDS)`, a one-pass ramp |
| kossel `project-portrait`, `project-portrait-v2`; Metamaquina2 `project-portrait` (3) | Python `Loop` (`PrinterTake`) | a film wrapper `PortraitPrinter(Kossel)` declaring only `Time(loop=60)` and `instructions = {}`; the printer's drivers set per frame by the project's `prepare.mjs` through `viewer.setTime`, `viewer.driver` and `viewer.setDriver` |
| enigma-i `movie_ready_proof` (1) | Python `Loop` (`InspectionAssembly`) | `CandidateMachineInspection`, `Time(loop=2.)`, "held at model time zero" |
| the Lumière 1896 `short-ptbr-loop-v1`, `-v2`, `short-ptbr-flow-v3` (3) | YAML `normalized-loop` | a wrapper `FilmReference(Cinematographe)` with `Time(loop=12)`; the stage poses with the project's own JS kinematics |
| Leonardo `machinome-revolutions-v2` (1) | YAML `normalized-loop` | `expectedDurationSeconds: 1460` |

## Open Questions

1. **Films of machines positioned from the old timeline** (the framework's
   known point 3; its task 5.2). **Settled on 21 December 2026** by the
   pilot's rulings 1 and 2 (proposal, "Ruled on 21 December 2026"): the
   machine's performance in a movie is always written as a `Take`, `Loop`
   and `normalized-loop` are refused naming `Take`, the loop's code and
   tests go, and the document names no kind and no time mode. Decisions 9
   and 10 carry them out; the films to rewrite are in the Migration Plan.

2. **What the engine remembers, captured inside a step.** The frame's bank
   inside a step, and the replay at a mark, carry the ids the framework
   mints for a `rate=` relation or a `Play` from the bank before the step.
   When the framework captures them inside a step (a signal on a rate's
   source starting or ending, an event writing a state a rate reads, a
   `Play` collected at a flank; framework section 8), the frames inside
   that step pose the part from the memory before the capture, and at the
   next mark the replay differs from the record, so both runtimes refuse
   the document naming the first differing id. That refusal is what this
   change specifies, and it refuses only films of such machines; none
   exists in the catalogue (no `Take` film's machine has a `rate=` or a
   `Play`). Carrying them would need the record to hold the memory at each
   capture, a document field the plan does not state; it is brought to the
   pilot when a film needs it.

3. **The YAML form after ruling 1.** Settled on 21 December 2026 by
   ruling 3 of the proposal: the form is removed in this change. As it
   was asked: a YAML
   episode can say only `normalized-loop` (`js/src/episode.mjs`, line 309),
   so ruling 1 refuses every episode at load, and the four of the
   catalogue are rewritten as Python movies. The ruling does not say
   whether the rest of the YAML form goes in this change: the episode
   loader beyond its refusal (`js/src/episode.mjs`), the three sets the
   tool ships for episodes (`paper`, `paper-split`, `source-only`), the
   formats `machinome-video-draft/0.2` to `0.4`, the Node tests that load
   an episode, and the requirements that describe episodes: 62 baseline
   requirements in 15 capabilities name an episode or the YAML form, some
   only in passing. Of this change's capabilities, `movie-document` "A YAML
   episode loads into the same resolved shape" is contradicted outright by
   the refusal; the others are the episode sentences and scenarios of
   `educational-video-production` (six requirements), `live-preview` (two),
   `react-stage` (two) and `movie-document` ("`check` measures a document's
   set layouts"). The deltas here state the refusal only. Either the form is
   removed in this change, its requirements removed or rewritten for movies
   alone and its code and tests deleted, or its code stays behind the
   refusal and a later change removes it; the contradicted requirement is
   settled in this change either way (tasks 0.3 and 5.4).
