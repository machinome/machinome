## Why

The framework's change of the same name (`packages/machinome/openspec/changes/unify-the-simulation-model/`)
replaces its three ways of simulating a machine with one model: a machine's
inputs are changed by signals, a run lets machine time pass, every bank
holds the clock `time`, and `sim.move`, `sim.trigger`, `sim.clocked`, the
export's `clocked` block (now `machine`), the `animation` object, `$t`,
`Time(loop=...)`, `self.time` and every document version before 17 are
refused by name. Its companion of the viewer removes `machine().move` and
`setTime`, gives every machine a `viewer.machine()` that answers
`signal`, `run()`, `stop()` and `run(seconds)`, and runs a machine from the
moment it is loaded.

Videomaker records a take through the framework's simulation and holds the
viewer to it, so every one of those words reaches it. The films that need
it now are the three that film a `Take` in the catalogue: the Curta's
*Addition* (`Calculators/Curta-Type-I-3x`, `videos/addition`) and the
Enigma's `first_keypress` and `teaching_cycle` (`enigma-i`). Their machines
are the first the pilot ordered migrated to the one model (the Curta and
the Enigma, framework design "Migration Plan"); on the migrated models
their takes cannot be recorded or checked with today's recorder, because
`sim.move` and `sim.trigger` are refused and the export no longer carries a
`clocked` block.

The framework's design states the contract (section 25, the `machinome-movie`
entry) and its tasks phase 5: the recorder sends a step's signal and runs
its duration; a recorded step keeps the meaning of `admitted`,
`commits[].value` and `stops[].input`, read from the run's `signals`; banks
hold `time`; a film's page restores a bank per frame and never advances the
viewer's time; the films' check of the viewer uses `machine().run(seconds)`
on the on-demand mount ("keep it", the pilot, 20 December 2026); the take
surface of the player stops time with `machine().stop()`.


## Ruled on 21 December 2026

Given by the pilot after this proposal and its spec text were written; the
spec text is rewritten to them before anything of this change is built
(task 0.1 of this change).

1. **The machine's performance in a movie is always written as a `Take`.**
   The `Loop` form and the YAML form's `normalized-loop` are refused,
   naming `Take` (option C of the design's "Open Questions", item 1). The
   seventeen loop films are rewritten when their projects migrate, the
   four YAML episodes as Python movies; the loop's code and tests go. A
   take needs at least one step, so a film of a machine that only runs
   writes a `Move` of an input to where it stands; no word is added for it.
   He first objected to "every film is a take" ("isn't a take something
   specific inside a movie?"): a movie has a take, declared once, which its
   shots cut from. "accept".
2. **The film's document names no kind and no time mode.** It writes
   neither `take.kind` nor `model.timeMode`. A document that says
   `model.timeMode: "normalized-loop"` is refused by name, naming `Take`;
   any other document written before this change is refused as old, saying
   to evaluate the movie again. "accept".
3. **The YAML form of a film is removed.** Found when the spec text was
   rewritten to ruling 1: a YAML episode can say nothing but
   `normalized-loop`, so that ruling refuses every episode. Asked whether
   the form goes with the loop or stays behind its refusal, the pilot:
   "yaml can be removed, it's was an initial prototype that ended up coded
   in framework...". The episode loader, what the tool ships for episodes
   alone, the episode formats and their tests go in this change, and a
   film is written as a Python movie; a YAML episode given to a command is
   refused by name, saying so. The four episodes of the catalogue are
   rewritten as Python movies when their projects migrate.

## What the films do with the result

The Curta's and the Enigma's takes are recorded again from their migrated
models, with the same steps as written: a `Move` and a `Trigger` keep their
words, and the recorded document keeps its fields and their meaning, so the
films' shots, marks, cues and crossings are unchanged and only the take
block is regenerated. Take time and the machine's clock now advance
together, so a take is what the machine did in those seconds, motors
included.

## What Changes

- **The recorder sends signals and runs time.** A `Move(input, to|by,
  over)` is `sim.signal(input, to=|by=, duration=over)`, a
  `Trigger(instruction)` is `sim.signal(instruction)`, each followed by
  `sim.run` of the step's duration. A `Trigger` whose instruction moves
  more than one input is refused by name, since a recorded step moves one
  input.
- **A step's record keeps its meaning.** `origin` and `end` stay where the
  step's input stood; `admitted`, `commits[].value` and `stops[].input` are
  read from the run's `signals`; a commit's or a stop's `fraction` is the
  part of the step's duration passed at its `time`.
- **Banks hold `time`**, and the ids the framework mints for a `rate=` or a
  `Play`. The replay at the marks and the bank at a frame carry the clock;
  the replay adds a step's duration to the clock as the machine adds it.
- **The document names no kind and no time mode.** Neither `take.kind`,
  whose one value named a kind of machine, nor `model.timeMode` is written
  or read; every document carries a `take` block. A document that writes
  `model.timeMode` was written before this change and is refused before
  its schema is checked: `normalized-loop` naming `Take`, any other saying
  to evaluate the movie again (ruling 2).
- **The export's block is `machine`.** `take.identity` is held to
  `machine.identity`; an export without a `machine` block is refused,
  saying to export the model again; an export with a `program` block is
  refused with the same advice.
- **The page never advances the viewer's time.** The stage restores a bank,
  its `time` included, per frame; the take surface stops the machine with
  `machine().stop()` before its first pose.
- **The check of the viewer runs the step.** `preview` and `render` restore
  the bank before each step, send its signal on the viewer's machine, let
  its duration pass with `machine().run(seconds)` and compare the result
  with the record; the viewer layer of the suite proves the same.
- **The Viewer API a film on a take requires** becomes the one at which
  `viewer.machine()` answers `signal`, `run(seconds)` and `stop()` on every
  machine (its number is the viewer companion's).
- **A movie films its machine only through a `Take`** (ruling 1). A class
  declared on `Loop`, a document saying `normalized-loop` and a YAML
  episode, which can say nothing else, are refused naming `Take`; the
  loop's evaluation, its time mode, the outline's `loop`, `#take/loop`, the
  loop transport and their tests are deleted, and the fixtures `tour` and
  `minimal` film the seesaw through a take. What becomes of the rest of the
  YAML form is brought to the pilot (`design.md`, "Open Questions",
  item 3).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `declarative-movie`: evaluation records a take with signals and runs; a
  take of any machine, the one form a movie's machine is declared in, and
  `Loop` refused (`A machine is filmed through a declared take`).
- `educational-video-production`: presentation of the machine as its take
  records it, and production's checks of the take against its export.
- `live-preview`: the outline, the take document and the player's surfaces
  are the take's and name no kind; the take surface stops time.
- `movie-document`: a document with no time mode, an older one refused,
  a YAML episode refused; the take block with banks holding `time` and no
  `kind`; the replay and the frame's bank carry the clock; the export's
  `machine` block; the check of the viewer by `machine().run(seconds)`.
- `react-stage`: every view restores its bank and never advances the
  viewer's time; the API a take requires.
- `take-transport`: a machine transport and a take transport of any
  machine; the loop transport removed.
- `test-suite`: the viewer layer replays steps with `machine().run(seconds)`.

### Removed Capabilities

None.

## Impact

- Python: `machinome/movie/evaluate.py` (`_record`, the loop's branch gone),
  `machinome/movie/document.py` (the take block, the replay, the `machine`
  block, the time modes gone), `machinome/movie/take.py` (`Loop` refused;
  the steps' words stay).
- Node: `js/src/take.mjs` (the pose rule and the replay with `time`),
  `js/src/movie.mjs` (the load's refusals), `js/src/render.mjs`
  (`replayTakeOnViewer`), `js/src/live.mjs` (the outline), `js/stage/runtime.tsx`,
  `js/transport/take.ts` and `js/transport/viewer-handle.ts`,
  `js/player/index.ts` and `js/player/model.ts` (the take surface),
  `js/src/episode.mjs` (the episode's refusal), the loop's code in
  `js/src/timeline.mjs` and `js/transport/take.ts`, both copies of the
  schema (no `take.kind`, no `model.timeMode`).
- Fixtures: the counter's and the seesaw's committed exports regenerated in
  the one form; the seesaw's model rewritten with a driver (it declares
  `Time(loop=20)` and reads `self.time` today) and `Playground` a take; the
  `count`, `tour` and `minimal` documents and `fixtures/takes` regenerated;
  every document of `fixtures/invalid` written without `model.timeMode`,
  gaining the clock's and the older documents' refusals.
- `CHANGELOG.md` under "Unreleased"; the movie's pages of the framework's
  manual that name the loop or the time mode.
- The catalogue (outside this change): the three `Take` films re-evaluated
  on their projects' `unified-model` worktrees after their models migrate,
  and the seventeen loop films rewritten as takes there.
- Depends on the framework's phases 1, 3 and 4 and on the viewer's
  companion change; carried out as the framework's task 5.1; the
  framework's task 5.2, its known point 3, is answered by the rulings of
  21 December 2026.
