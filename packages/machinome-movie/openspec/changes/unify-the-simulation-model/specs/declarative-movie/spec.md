## MODIFIED Requirements

### Requirement: A movie evaluates to one deterministic document

Evaluating a movie SHALL produce a `machinome-movie/0.2` document with the
fields of the contract page, written as canonical JSON: a `stage` block
listing the stage modules, every set kind a shot uses (with the project sets
they derive from) and every project element kind a chapter declares;
chapters declaring their elements; shots naming their set, their placements,
their end, their model time and their cues of actions. Evaluation MUST open
only the export's manifest and the source files of the excerpts an emphasis
lights (and, from the command line, the project's `pyproject.toml`), and
SHALL run the framework's simulation of the declared model once, sending
each step of the movie's take and letting its duration pass, which reads
only the model's own project files. The
document's `model.sourceRevision` SHALL be the export
manifest's `source.revision`, the revision the framework recorded when it
exported the model; an export whose manifest has no `source` MUST be
refused, naming the manifest, `source.revision` and that the model must be
exported again from the project's Git repository with a commit, and no
other file beside the manifest is read for it. Evaluation MUST NOT read a
clock, draw randomness, reach the network or build CAD, and two evaluations
of the same sources MUST be byte-identical. Anchors SHALL stay symbolic: a
phrase, the end of a phrase, the end of the narration, or a mark, with an
optional offset; the tool evaluating the movie never reads speech.
`lines.end()` SHALL evaluate to `{"narrationEnd": true}`, with its `plus`
when one is given, and never to a phrase the author did not write. Nothing
of `machinome-movie/0.1` is emitted.

#### Scenario: Evaluate twice
- **WHEN** a movie is evaluated twice
- **THEN** both documents are identical byte for byte.

#### Scenario: Evaluate a take twice
- **WHEN** the fixture movie `count`, which films the counter's take
  `Turns`, is evaluated twice
- **THEN** both documents are identical byte for byte, and neither
  evaluation read a clock, drew randomness, reached the network or made a
  CAD workplane.

#### Scenario: Timing on a phrase
- **WHEN** a shot lasts until `lines.spoken("In the model")`
- **THEN** its `until` in the document is `{"spoken": "In the model"}`, and
  no seconds are written for it.

#### Scenario: Timing on the end of the narration
- **WHEN** a shot lasts until `lines.end(plus=0.9)` in a chapter whose
  narration ends "Up. Down. Up."
- **THEN** its `until` in the document is `{"narrationEnd": true, "plus":
  0.9}`, and no phrase of the narration is written for it.

#### Scenario: The document is valid
- **WHEN** any movie evaluates
- **THEN** its document validates against `schema/machinome-movie-0.2.json`.

#### Scenario: The stage block lists what the movie uses
- **WHEN** a movie's shots use the project set `LeonardoSplit`, derived from
  `Leonardo`, and the shipped `Frame`, and a chapter declares a `Jobs`
  element, all drawn by `stage.tsx` beside the movie
- **THEN** `stage.modules` is `["stage.tsx"]`, `stage.sets` holds
  `leonardo-split` with `base` `leonardo`, `leonardo` itself and `frame`
  with its slots only, and `stage.elements` holds `jobs` with its props'
  kinds and its actions' parameter kinds.

#### Scenario: The revision comes from the manifest
- **WHEN** the fixture movie `tour` is evaluated from the seesaw's export,
  whose manifest records `source.revision`
- **THEN** the document's `model.sourceRevision` is that revision, and the
  files evaluation opened, beside those the framework's simulation of the
  seesaw read, are the manifest and the emphasised excerpt.

#### Scenario: An export without a source
- **WHEN** a movie is evaluated from an export whose manifest has no
  `source`
- **THEN** evaluation refuses, naming the movie, the manifest and
  `source.revision`, and saying to export the model again.

### Requirement: A machine is filmed through a declared take

A movie SHALL film its machine through one `Take`, declared once beside the
model, which its shots cut from. A `Take` SHALL carry `model`, `export`,
`readiness`, cameras, layers, source excerpts and stills, and `steps`: a
list of `Move(input, to=|by=, over=seconds)`, `Trigger(instruction)` and
`Mark(name)`. An input SHALL be named by the model's own `Driver`
declaration or by the qualified id the framework's simulation takes; an
instruction by its key in the model's `instructions` table or by the
`Instruction` that table holds. A move SHALL be a signal on
its input over its `over`, a trigger the named signal of its instruction
over the instruction's declared duration; take time SHALL be the sum of the
durations, each step starting where the one before ended, and a mark SHALL
name the instant after the step before it, or 0 when no step is before it.
The sum SHALL be exact: each duration is the decimal its shortest form
writes, the durations are added without rounding, and a step's start, a
mark and the take's length are the number nearest that exact sum (an
integer when it is whole), never a running sum of floats. A `View`, a
source panel, a `Picture` and a shot's model time (`run`, `keys`) SHALL
work on the take, with model time in take seconds or marks. A take makes at
least one `Move` or `Trigger`: a film of a machine that only runs SHALL
write a `Move` of one of its inputs to where it stands, over the seconds
the film shows.

A class declared on `Loop` MUST be refused at class creation, naming the
class, `Loop` and `Take`: a machine's performance in a movie is written as
a `Take`. The tool MUST refuse at class creation, naming the take, the
step's place in `steps` and the step as written: a step that is neither a `Move`, a
`Trigger` nor a `Mark`; a `Move` with both `to` and `by` or neither, or
whose `over` is not a positive number; an input that is not a driver the
model declares; an instruction the model's table does not hold, or one
with no duration; a mark that is not a name, a mark named twice, and two
marks at one instant; a take with no `Move` or `Trigger`; and a take that
writes `marks`. A movie whose shots cut from more than one take MUST be
refused at evaluation, naming each take and where it is used. A shot whose
model time lies outside the take, before 0 or past its length, MUST be
refused naming the chapter, the shot and the take.

#### Scenario: A loop declared
- **WHEN** a project declares `class Playground(Loop)` with a model, an
  export, marks and cameras
- **THEN** its class is refused naming `Playground`, `Loop` and `Take`.

#### Scenario: A machine that only runs
- **WHEN** a take on the counter at rest declares only
  `Move(Counter.crank, to=0, over=3)`, the crank standing at 0
- **THEN** its class is accepted with a length of 3 s, and evaluation
  records its one step with `origin` 0, `end` 0 and `admitted` 0 and
  refuses nothing.

#### Scenario: Two takes in one movie
- **WHEN** one chapter's shots cut from `Turns` and another's from a second
  take on the counter
- **THEN** evaluation is refused naming both takes.

#### Scenario: The counter's take
- **WHEN** `Turns` declares `Trigger("Turn once")`, `Mark("one")`,
  `Move(Counter.crank, to=3240, over=4)`, `Mark("nine")`,
  `Trigger("Turn once")` and `Mark("ten")`, and the counter's instruction
  `Turn once` declares a duration of 2 s
- **THEN** its steps start at 0, 2 and 6 s, its length is 8 s, its marks
  are `one` at 2, `nine` at 6 and `ten` at 8, and the move's input is
  `crank`.

#### Scenario: Durations that are not binary fractions
- **WHEN** a take on the counter declares three moves of the crank, each
  `over=1.2`, with a mark after each
- **THEN** its steps start at exactly 0, 1.2 and 2.4 s, its marks are
  exactly 1.2, 2.4 and 3.6 and its length is exactly 3.6 s, on the class
  and in the evaluated document, never `3.5999999999999996`.

#### Scenario: A move told both where and how far
- **WHEN** a take declares `Move(Counter.crank, to=3, by=4, over=1)`
- **THEN** its class is refused naming the take, the step's place in
  `steps`, `to` and `by`.

#### Scenario: A mark named twice
- **WHEN** a take marks `one` after two different steps
- **THEN** its class is refused naming the take and `one`.

#### Scenario: Model time past the take
- **WHEN** a shot on `Turns` runs `Turns.run("nine", 9)` and the take lasts
  8 s
- **THEN** the chapter is refused naming the shot and `outside the take`.

### Requirement: Evaluation records a take through the framework's simulation

Evaluating a movie SHALL record its take once: it SHALL construct the
framework's simulation of the declared model, `Sim(model)`, and make each
step in order by sending its signal and letting its duration pass: a
`Move` as `sim.signal(input, to=|by=, duration=over)` and a `Trigger` as
`sim.signal(instruction)`, each followed by `sim.run(seconds)` of the
step's duration, so that take time and the machine's clock advance
together. It SHALL write the document's `take` block from what the
framework returned: the bank before the first step, each step's record,
and the bank at every mark; with `model.expectedDurationSeconds` the take's
length, `marks` in take seconds, and the machine identity the framework's
simulation of the model reports (`Sim(model).identity`). The document SHALL
name no time mode and the take block no kind: evaluation writes neither
`model.timeMode` nor `take.kind`. A step's record SHALL keep the meaning
each of its fields has: `origin` and `end`, where the step's input stood
when its signal was sent and where it stood when the step's duration had
passed; `admitted`, the travel the run's `signals` report for the step's
signal; each commit's `value`, where the step's input stood at that event,
read from the commit's `signals`, and its `fraction`, the part of the
step's duration that had passed at the commit's `time`; and each stop's
`input`, where the step's input stood when it was halted, read from the
stop's `signals`.

The tool MUST refuse, naming the take: an export that publishes no
`machine` block, naming the export and that the model must be exported
again; a model the framework's simulation refuses, in the framework's own
words; a model whose simulation's identity differs from the export's
`machine.identity`, before any step is made, naming the model as
`module:Class`, the export, both identities and what to do (export the
model again, or declare the model the export was made from); and, naming
the step and the framework's own words, a signal the framework refuses, a
`Trigger` whose instruction moves more than one input, naming the inputs,
and a step that admits no travel because the machine halted its signal.

#### Scenario: The steps recorded
- **WHEN** the fixture movie `count` is evaluated
- **THEN** its `take` block carries the identity the framework's
  simulation of the counter reports, which is the export's, `initial`
  `{"crank": 0, "tens": 0, "time": 0, "units": 0}`, the move's step with
  `origin` 360, `end` 3240, `admitted` 2880 and eight commits, the last
  writing `units` 9, and the bank at `ten` `{"crank": 3600, "tens": 1,
  "time": 8, "units": 0}`; the document's `model` has no `timeMode` and
  its `take` block no `kind`.

#### Scenario: A model changed since its export
- **WHEN** a copy of the fixture project whose counter advances its units
  by two at each stroke, with the same drivers and states, or whose state
  `tens` is renamed `decades`, is evaluated against the counter export made
  before the change
- **THEN** evaluation is refused naming `Take Turns`,
  `models.counter:Counter`, the export, the export's `machine.identity`,
  the identity the copy's simulation reports and `export the model again`,
  and no step is made.

#### Scenario: An export made before the one form
- **WHEN** a take is evaluated against an export whose manifest carries no
  `machine` block
- **THEN** evaluation is refused naming the take, the export and
  `machine`, and saying to export the model again, and no step is made.

#### Scenario: An input the machine does not have
- **WHEN** a take moves `"cranky"` and the counter declares only `crank`
- **THEN** evaluation is refused naming the take, the step and the
  framework's words, which name `cranky` and `crank`.

#### Scenario: A step the machine stops
- **WHEN** a take, after a turn, moves the crank back by 100, against its
  ratchet
- **THEN** evaluation is refused naming the step and the stop the
  framework reports.

#### Scenario: An instruction that moves two inputs
- **WHEN** a take triggers an instruction whose targets name two drivers
- **THEN** evaluation is refused naming the take, the step and both
  inputs, and no step after it is made.

### Requirement: Mistakes are refused by name before speech

The tool MUST refuse, naming the chapter or movie, the shot, and the thing at
fault (the slot, the element, the action, the parameter, the token, the
field), at class creation where every class involved is known and at
evaluation otherwise: a slot the shot's set does not declare, a slot filled
twice, an element the chapter does not declare, an element placed in two
slots of one shot, a phrase absent from or repeated in the chapter's
narration, an unknown mark, model keys that do not start at the shot's start
and end at its end, a camera not declared on the view's take, an action on an
element the shot does not place, a spanning action without the cue's
`until`, a project action's parameter missing, unknown or of the wrong type,
a project set or element without a stage module or with a prop that is not a
JSON value, an emphasis whose anchor is not a spoken phrase without offset, a
spoken word absent from or repeated in that phrase, a token absent from or
repeated in its excerpt, and a placed source panel whose typing does not
complete the excerpt when no earlier shot of the chapter completed it.

#### Scenario: A misspelled phrase
- **WHEN** a shot lasts until `lines.spoken("Buut")` and the narration says "But"
- **THEN** the chapter's class is refused, naming the chapter, the shot,
  `until` and `Buut`.

#### Scenario: A camera of another take
- **WHEN** a view on one take moves to a camera declared on another
- **THEN** the chapter is refused, naming the shot and the camera.

#### Scenario: A project set
- **WHEN** a project declares its own `Set` subclass without a `module`
- **THEN** it is refused at class creation, naming the class and `module`,
  because a project's set is drawn by the stage module it names.

#### Scenario: A slot the set does not declare
- **WHEN** a shot on `LeonardoSplit` places an element in `LeonardoSplit.stage`
- **THEN** the chapter is refused, naming the shot, `stage`, `LeonardoSplit`
  and the slots it declares.

#### Scenario: A project action with a wrong parameter
- **WHEN** a cue calls `jobs.light(job=2)` and `light` declares `job=str`
- **THEN** it is refused naming `Jobs`, `light`, `job` and `string`.

#### Scenario: A token repeated in its excerpt
- **WHEN** an emphasis lights `drives` and the excerpt holds it twice
- **THEN** evaluation refuses naming the chapter, the shot, `drives` and the
  excerpt.

## RENAMED Requirements

- FROM: `### Requirement: A clocked machine is filmed through a declared take`
- TO: `### Requirement: A machine is filmed through a declared take`
