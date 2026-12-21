## Context

The authority is the framework's change of the same name: its
`proposal.md` ("What a developer writes", "Ruled on 20 December 2026",
rulings 1 to 17, and "Known and not solved", point 3), its `design.md`
section 25 (the `machinome-movie` entry) and its `tasks.md` phase 5. Nothing
here adds a word a film's author writes: `Take`, `Loop`, `Move`, `Trigger`,
`Mark`, `marks`, `run`, `keys` and the document's fields stay as they are,
with the one exception of decision 3, a field removed.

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
  identity, initial, steps, banks}`.
- **The pose rule** (`js/src/take.mjs`, `bankAt`; Python's
  `machinome/movie/document.py`). The bank at take time `t` is the bank
  before the step with the input interpolated and the commits whose
  `fraction ≤ f` written; the replay at the marks writes `end` and the
  targets and must equal the recorded banks id by id.
- **The page.** The stage (`js/stage/runtime.tsx`) mounts the viewer
  on demand (`renderMode: 'on-demand'`, `animation: 'external'`,
  `autoplay: false`) and poses a take view by `machine().restore`, a loop
  view by `viewer.setTime(seconds / period)`. The player's take surface
  (`js/player/index.ts`) mounts continuously and poses through the take
  transport (`js/transport/take.ts`: `attachMachine`, `attachTake`,
  `attachLoop`).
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
(ruling 9); `Time(loop=...)` and `self.time` are refused (ruling 14). The
viewer's companion removes `machine().move`, `setTime`, `setDriver` and
`driver`, opens only version 17, and gives every machine `signal`, `run()`,
`stop()` and `run(seconds)` on a stopped machine.

## Goals / Non-Goals

**Goals:**

- The three `Take` films of the catalogue, and the fixture `count`, record
  and check on the one model with their steps as written.
- A recorded document keeps every field and its meaning except `take.kind`;
  banks gain the clock.
- A film's page poses what the record says and never lets the viewer's
  clock run.
- The suite's film tests are kept, none skipped.

**Non-Goals:**

- Deciding the films of machines positioned from the old timeline (Open
  Questions, item 1). Nothing of `Loop` or `normalized-loop` is removed.
- New film features, or a new step word (a step that sends a signal on
  several inputs, a step of a `rate=` motor). A need for one is brought to
  the pilot from a film that has it.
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
is written without it, and the schema no longer lists it, so a document
carrying it is refused by the schema's closed field list. Every recorded
take is refused anyway until it is recorded again, its identity having
changed (framework section 19), so removing the field refuses no document
that would otherwise load. The take transport's own `kind` (`'clocked' |
'loop'`, `js/transport/take.ts`) follows: the loop transport has no
machine, and that is what tells the two apart.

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
the step and the inputs. No film in the catalogue triggers one today (the
framework refuses such an instruction on an event-driven machine until its
phase 3).

### 6. The export's block, and what is refused

`take.identity` is held to `machine.identity`. An export without a
`machine` block was made before the one form; a take on it is refused
naming the export and `machine`, saying to export the model again. An
export with a `program` block is refused for either time mode with the
same advice (today it is refused as "a running machine"). A
`normalized-loop` document on an export with a `machine` block is refused,
as today's on a `clocked` block is: every export of the one form has one,
so a loop film is filmed only from an export made before it, until item 1
of the Open Questions is decided.

### 7. The page restores, the check runs, the take surface stops

- The stage restores each frame's whole bank, `time` included, through the
  machine transport, and never advances the viewer's time: the clock the
  machine shows is the frame's.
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

A film on a take requires the Viewer API at which `viewer.machine()`
answers `signal`, `run(seconds)` and `stop()` on every machine; its number
is the viewer's companion's, and the stage's refusal names the reason
`take` (today `clocked take`).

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
- [The fixture seesaw is refused at class creation after the framework's
  phase 3] → `tests/fixtures/project/models/seesaw.py` declares `Time(loop=20)`
  and reads `self.time`; every test that evaluates `tour` would fail at
  import. Its model is rewritten with a driver in place of the time
  (task 4.1), its committed export kept, so the loop tests stay green and
  nothing of `normalized-loop` changes until the pilot chooses.
- [Viewer mount options] → The stage and the player mount the viewer with
  `animation: 'external'` and `autoplay: false`; the page's `?autoplay=` is
  removed by ruling 10. Whatever the viewer's companion makes of the mount
  options is followed; no film option depends on them.
- [Every take is recorded again] → Intended: a bank taken against one
  machine means nothing against another (framework section 19). The three
  films are re-evaluated in their projects' migrations.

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
  `normalized-loop`: Open Questions, item 1.

## Open Questions

1. **Films of machines positioned from the old timeline** (the framework's
   known point 3; its task 5.2). Not decided; the pilot's.

   *What a film writes today to position such a machine.* A Python movie
   declares `class X(Loop)` with `model`, `export`, `readiness`, cameras
   and `marks = {name: model_seconds}`, and gives each shot
   `model=X.run(start, end)` or `X.keys({anchor: mark_or_seconds, ...})` in
   model seconds. A YAML episode writes `model.timeMode: normalized-loop`
   and `model.expectedDurationSeconds`. The model's own class declares a
   time base (`Time(loop=seconds)`) and positions parts from `self.time`;
   the export's `animation.loop` is the loop's period, which the movie
   holds `expectedDurationSeconds` to; each frame poses a view by
   `viewer.setTime(seconds / period)`, and the player's loop surface does
   the same through `attachLoop`. The framework's change removes every
   piece of that chain: `Time(loop=...)` and `self.time` are refused at
   class creation and read (rulings 9, 14), the export carries no
   `animation` object and no `$t` (ruling 9), and the viewer's companion
   removes `setTime`, `setDriver` and `driver` and opens only version 17.

   *Counts* (main checkouts, 21 December 2026, read with `rg`):

   | Film | Form | Model and what positions it |
   | --- | --- | --- |
   | Leonardo `machinome-release-1` to `-6`, with `-4-pt-br` and `-5-pt-br`, and `study-1-pt-br` (9) | Python `Loop` (`Sawmill`) | `LeonardoHydraulicSawmill`, `Time(loop=PASS_SECONDS)`, `self.cycle = PASS_ANGLE * clip01(self.time / PASS_SECONDS)`, a one-pass ramp |
   | kossel `project-portrait`, `project-portrait-v2`; Metamaquina2 `project-portrait` (3) | Python `Loop` (`PrinterTake`) | a film wrapper `PortraitPrinter(Kossel)` declaring only `Time(loop=60)` and `instructions = {}`; the printer's drivers set per frame by the project's `prepare.mjs` through `viewer.setTime`, `viewer.driver` and `viewer.setDriver` |
   | enigma-i `movie_ready_proof` (1) | Python `Loop` (`InspectionAssembly`) | `CandidateMachineInspection`, `Time(loop=2.)`, "held at model time zero" |
   | the Lumière 1896 `short-ptbr-loop-v1`, `-v2`, `short-ptbr-flow-v3` (3) | YAML `normalized-loop` | a wrapper `FilmReference(Cinematographe)` with `Time(loop=12)`; the stage poses with the project's own JS kinematics |
   | Leonardo `machinome-revolutions-v2` (1) | YAML `normalized-loop` | `expectedDurationSeconds: 1460` |

   The package's own fixture `tour` is a `Loop` of the seesaw
   (`Time(loop=20)`, `self.beam.rotate(20 - 4 * abs(self.time - 10), ...)`).

   *Requirements and words that depend on the choice.* The words: `Loop`,
   `normalized-loop`, the outline's `loop` and `#take/loop`, a loop's
   `marks` and model seconds, `expectedDurationSeconds` held to
   `animation.loop`, the loop time a view is set to. The requirements, each
   written in this change to what is settled and no further (their loop
   text as it stands, a kind of machine no longer named): `declarative-movie`
   "A machine is filmed through a declared take" (the `Loop` beside a
   `Take`); `educational-video-production` "Presentation follows the
   authored model state"; `live-preview` "The outline of the film", "The
   take document of a film on a take" (404 for a loop), "The player shows a
   film or a take, by the address", "The take surface poses a take on the
   viewer alone" (its loop half); `movie-document` "A chapter's narration is
   one take" (the loop refusals), "A take is recorded in the document"
   (`normalized-loop` carries no take), "The commands film a take, and
   refuse an export they cannot film" (a loop on a `machine` block),
   "`check` reports a continuation that crosses a mark" (a loop records no
   crossing); `react-stage` "A view on a take is posed by restoring its
   bank" (`null` for a loop); `take-transport` "A loop is the trivial take";
   `test-suite` "The viewer layer proves the fixture take" (the double's
   loop time). Thirteen requirements, every one among this change's
   deltas.

   *The options, smallest first*, each in words that exist or are ratified:

   - **A. A loop film stays on the export it was made from.** Nothing of
     `normalized-loop` changes: a loop film is checked, previewed and
     rendered from an export made before the one form (it has
     `animation.loop`) with a viewer bundle, given by `--viewer`, that still
     opens that export; on an export of the one form it is refused, as
     today's code already refuses an export without `animation.loop`, with a
     message naming `Take`. *Cost to an author:* nothing, as long as the
     film is rendered from its evaluated document, its old export and an
     old bundle; the film never follows its model again, and its Python can
     be evaluated again only while the `Loop`'s model class still imports,
     which a class declaring `Time(loop=...)` no longer does after the
     framework's phase 3 (all 13 Python loop films). *Cost to the movie:*
     it keeps `setTime`, `animation.loop` and the loop surface for old
     exports, and the oldest viewer bundle a film needs stays a file the
     author keeps. This is the state this change leaves until the choice.
   - **B. A `Loop` films the machine running from rest.** The words of a
     loop film stay (`Loop`, `marks`, `run`, `keys` in model seconds); its
     model seconds become elapsed seconds of the machine built at rest and
     run with the signals that are on by default and nothing sent, the
     meaning ruling 10 gives `@testing_instant`, `?t=` and `--time`. A view
     is posed by restoring the machine's rest bank, read from the viewer's
     own machine at mount, with its `time` at the frame's elapsed seconds;
     the page never advances the viewer's time. Evaluation runs the
     framework's simulation from rest to the last model second the film
     reaches and refuses the loop, naming `Take`, if anything is committed
     or halted on the way, since the rest bank with the clock moved poses
     the machine only when nothing has been remembered. With no
     `animation.loop`, a loop's length is no longer the export's:
     `model.expectedDurationSeconds` becomes the last model second the film
     reaches, and the refusal of "a loop of another length" goes.
     *Cost to an author:* none in the film script for a machine that, once
     its project migrates, moves by motors on drivers on by default. In the
     catalogue that is one film of seventeen, the Enigma's proof, held at
     rest. The sawmill's pass becomes, by the framework design's own
     classification ("Open Questions", item 2: "a one-pass ramp clipped at
     its end ... a driver one signal carries over the pass"), a signal,
     which a machine run from rest with nothing sent never makes; the
     printers are moved by their film host's `setDriver`, which goes; the
     seesaw's there-and-back is "a law of a driver one signal carries". So
     the other sixteen are rewritten as in C. *Cost to the movie:* the
     meaning of `normalized-loop` changes under its name, evaluation runs
     the simulation for a loop, and the loop transport restores banks.
   - **C. Every film of a machine is a `Take`.** `Loop`, `normalized-loop`,
     the outline's `loop`, `#take/loop` and the loop transport are removed,
     each refused by name naming `Take`; a YAML episode, which can only say
     `normalized-loop`, is refused naming the movie form. The author
     rewrites each loop film as a `Take`: the motion as `Move` steps on the
     drivers the migrated model declares (the printers' XYZ schedule, now
     in `prepare.mjs`, becomes the steps; the sawmill's pass one `Move` of
     the driver its signal carries) or `Trigger` of its instructions; each
     mark a `Mark` after the step that ends there (a mark is the end of a
     step, so the steps are cut at the marks); the shots' model times in
     take seconds. A machine that only runs still needs one step (a take
     makes at least one `Move` or `Trigger`): a `Move` of a driver to where
     it stands, over the span the film shows. *Cost to an author:* the 13
     Python loop films rewritten, the 4 YAML episodes rewritten as Python
     movies. *Cost to the movie:* the loop's code and tests go; the fixture
     `tour` becomes a take.

   The three are not exclusive in time: A is what stands until the pilot
   chooses, and a film can move from A to C when its project migrates.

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
