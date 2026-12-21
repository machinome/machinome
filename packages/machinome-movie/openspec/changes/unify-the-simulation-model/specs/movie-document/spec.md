## MODIFIED Requirements

### Requirement: A movie document is a source the tool produces from

`check`, `speech`, `preview`, `render` and `build` SHALL accept a
`machinome-movie/0.2` JSON document, and SHALL produce from it with the
checks of the export, the pinned revision, the source excerpts, the
pictures and the evidence files, the proofs and the outputs. The document
SHALL be data: its relative paths resolve against its `root`, and the
tool's outputs go to `<root>/_build/`. A document in any other format,
`machinome-movie/0.1` included, MUST be refused naming its format and the
format this build reads, before anything else is read.

A document names no time mode. A document of this format that writes
`model.timeMode` was written before this build, and both runtimes MUST
refuse it after its format and before its schema is checked: when it says
`normalized-loop`, naming `model.timeMode`, `normalized-loop` and `Take`,
and saying that a film of a machine is a Python movie declaring a `Take`;
otherwise naming `model.timeMode`, saying that the document was written
before this build and that the movie must be evaluated again.

A film is written as a Python movie; the tool reads no other form of it.
`check`, `speech`, `preview`, `render`, `build` and `live` MUST refuse a
source that is a YAML episode, a file whose name ends `.yaml` or `.yml`,
before anything of it is read, naming the file and saying that a film is
written as a Python movie, given to the command as its project directory
and the movie's name or as the document `machinome movie evaluate` writes;
no production settings, export or excerpt of the episode is read.

#### Scenario: A film from its document
- **WHEN** the author runs `check` on the fixture movie `tour`'s
  `_build/movie.json` after `speech`
- **THEN** the document is checked against the export, the pinned revision,
  the source excerpts and the pictures, its stage is bundled, and `preview`
  and `render` produce the film from it.

#### Scenario: A document of the previous format
- **WHEN** a document says `"format": "machinome-movie/0.1"`
- **THEN** it is refused naming `machinome-movie/0.1` and
  `machinome-movie/0.2`, and nothing else is checked.

#### Scenario: A document of a later format
- **WHEN** a document says `"format": "machinome-movie/9.9"`
- **THEN** it is refused naming `machinome-movie/9.9` and the format this
  build reads, and nothing else is checked.

#### Scenario: A loop's document
- **WHEN** a `machinome-movie/0.2` document says `"timeMode":
  "normalized-loop"`
- **THEN** both runtimes refuse it naming `model.timeMode`,
  `normalized-loop` and `Take`, and its schema is not checked.

#### Scenario: A document written before this build
- **WHEN** a `machinome-movie/0.2` document says `"timeMode": "take"` and
  its take block carries `kind`
- **THEN** both runtimes refuse it naming `model.timeMode` and saying to
  evaluate the movie again, and its schema is not checked.

#### Scenario: A YAML episode
- **WHEN** `check`, `speech`, `preview`, `render`, `build` or `live` is
  given `videos/the-carry/episode.yaml`
- **THEN** it refuses naming `episode.yaml` and saying that a film is
  written as a Python movie, and reads neither the episode, its production
  settings nor its export.

### Requirement: A chapter's narration is one take

A document SHALL group shots into chapters, each with its own narration,
optional speech offset (default 0.2 s), optional direction and its own
elements. `speech` SHALL generate one take per chapter from the narration
alone, before anything in the document is resolved, and place it at the
chapter's start plus its speech offset. Before it requests or reads any
take, `speech` on a document, and `build` without `--silent`, MUST make
every check of the film's load that needs no take, and refuse what it
refuses in the load's words and order: the document's format, the
`model.timeMode` a document written before this build carries, its schema
and rules; the export's manifest, the source it records and the pinned
revision; the layers and parts the document names against the export, the
emphasised tokens against their excerpts, and the take's identity, inputs
and initial bank against the export; the project repository and the stage
modules; an export that publishes a `program` block, the output and the
cameras; the evidence files; the source excerpts against the
pinned revision; and the stills and clips. Only the refusals made on the
resolved film, whose times come from the takes, MAY follow generation. The
take MUST fit its chapter, ending at least 0.1 s before the chapter's last
shot does; a take that does not is refused after caching, naming the
chapter and its measurement. Captions SHALL follow the chapter's recorded
alignment. A spoken reveal or source emphasis in a shot SHALL read its
chapter's narration and take, at the instant the take starts relative to
that shot.

#### Scenario: A paragraph across a cut
- **WHEN** the `drive` chapter's narration spans the shots `wheel`, `coupling`
  and `stroke`
- **THEN** it is synthesized once, heard without a restart at either cut, and
  its captions follow the one take.

#### Scenario: Emphasis in a later shot of the chapter
- **WHEN** `coupling`, the second shot of `drive`, emphasizes `waterwheel`,
  `drives` and `crankshaft` on the source panel as they are spoken
- **THEN** each token lights at its word's measured onset in the chapter's
  take, counted from the shot's own start.

#### Scenario: An export made from another revision, before any take is bought
- **WHEN** the author runs `speech` on a document none of whose takes is
  cached, and its export's manifest records a `source.revision` other than
  the document's `model.sourceRevision`
- **THEN** `speech` refuses naming `model.sourceRevision` and both
  revisions, in the words `check` uses, and nothing is requested from the
  provider.

#### Scenario: A take recorded on another machine, before any take is bought
- **WHEN** the author runs `speech` on a document whose `take.identity`
  differs from the `machine.identity` its export publishes
- **THEN** `speech` refuses naming `take.identity` and `machine.identity`,
  and nothing is requested from the provider.

#### Scenario: Source that no longer matches its revision, before any take is bought
- **WHEN** a source excerpt's file in the project differs from the file at
  the document's pinned revision, and the author runs `speech` or `build`
- **THEN** the command refuses naming the file, and nothing is requested
  from the provider.

#### Scenario: A document its load accepts
- **WHEN** the document and its project pass every check that needs no take,
  and no chapter's take is cached
- **THEN** `speech` requests one take per chapter, loads the film against
  the takes it cached, and fits, captions and mixes them.

### Requirement: A take is recorded in the document

A document SHALL carry a `take` block, which names no kind: the machine
`identity` its export publishes;
`initial`, the bank before the first step, every id the machine's bank
holds (every driver and state by qualified id, the clock `time`, and the
ids the framework mints for what it keeps of a `rate=` relation or a
`Play`); `steps` in play order, each with a slug `id`, its `at` in take
seconds (the sum of the durations before it), its `duration`, the `input`
it moves, exactly one of `to` and `by`, and what the framework's run of the
step gave (`origin`, `end`, `admitted`, `commits` with `fraction`, `value`,
`targets` and `relations`, and `stops`); and `banks`, the recorded bank at
every mark, each holding the clock `time` the machine stood at there. Its
`expectedDurationSeconds` SHALL be the take's length, the last step's `at`
plus its `duration`; its `marks` SHALL name take seconds, each 0 or the end
of a step; a shot's model time (`from`, `to`, a key's `seconds`, a mark
with its `plus`) SHALL be take seconds within the take. Every one of these
sums SHALL be exact: each duration is the decimal its shortest form writes,
and a step's `at`, the length and a mark are the number nearest the exact
sum of the durations before it (an integer when the sum is whole), so three
steps of 1.2 s end at 3.6. The clock a bank holds SHALL be the machine's
own, added as the machine adds it, and is not held to the exact sum.

Before any take of speech is read, both runtimes MUST refuse, naming what
is at fault: a document without a `take` block, naming `take`; a take
block that carries `kind`, by the schema, naming `kind`; given the
export's manifest, an export that publishes no
`machine` block, naming the export and that the model must be exported
again, an `identity` that differs from the export's (naming `take.identity`
and `machine.identity`), a step whose `input` the export does not declare
(naming `take.steps[i]`, the step's id, `input` and the name), and an
`initial` bank whose ids are not the ids the export's `machine` block
banks; steps that do not play end to end from 0, a step with both or
neither of `to` and `by`, a step id used twice; a length that is not the
take's; a mark that is not 0 or the end of a step, or that has no bank; and
a shot whose model time is outside the take, naming the chapter, the shot,
the field and `outside the take`. A step's `at`, the length and a mark
MUST equal the exact sum they stand for, with no tolerance: a document
whose sums were made in floats is refused naming the field.

#### Scenario: The counter's document
- **WHEN** the fixture movie `count` evaluates
- **THEN** its document says `"expectedDurationSeconds": 8` and no
  `timeMode`, marks `one` 2, `nine` 6 and `ten` 8, and a `take` block with
  no `kind`, whose identity is the counter export's `machine.identity` and
  whose banks hold `time` 0 at the start and 2, 6 and 8 at the marks.

#### Scenario: A step naming an input the export lacks
- **WHEN** a take document's first step moves `cranky`
- **THEN** both runtimes refuse it naming `take.steps[0]`, `step-1`,
  `input` and `cranky`.

#### Scenario: Model time past the take
- **WHEN** a shot of a take document runs model time to 9 and the take
  lasts 8 s
- **THEN** both runtimes refuse it naming the chapter, the shot, `model.to`
  and `outside the take`.

#### Scenario: A document without its take
- **WHEN** a document has no `take` block
- **THEN** both runtimes refuse it naming `take`.

#### Scenario: A take block that names a kind
- **WHEN** a document that writes no `model.timeMode` carries a take block
  with a `kind`
- **THEN** both runtimes refuse it by the schema, naming `kind` and
  `take`.

#### Scenario: Another machine's identity
- **WHEN** a take document's identity differs from the one its export's
  `machine` block publishes
- **THEN** both runtimes refuse it naming `take.identity` and
  `machine.identity`.

#### Scenario: A take on an export made before the one form
- **WHEN** a take document's export carries no `machine` block
- **THEN** both runtimes refuse it naming the export and `machine`, and
  saying to export the model again.

#### Scenario: An initial bank without the clock
- **WHEN** a take document's `take.initial` holds every driver and state of
  the counter and no `time`
- **THEN** both runtimes refuse it naming `take.initial` and `time`.

#### Scenario: A mark summed in floats
- **WHEN** a take document's three steps last 1.2 s each, start at 0, 1.2
  and 2.4, its length is 3.6, and its last mark `ten` is written
  `3.5999999999999996`, the float sum
- **THEN** both runtimes refuse it naming `marks.ten` and `end of a step`.

### Requirement: Both runtimes replay a take and hold its banks to the record

Both runtimes SHALL replay a take document's steps from `initial`: before a
step the bank is the one the step before it ended with; a step ends with
its input at `end`, the `targets` of every commit written, and the clock
`time` at the `time` it started with plus the step's `duration`, added in
floating point as the machine adds it. At every mark, the bank the replay
gives (the initial bank at 0, otherwise the bank the step ending there
ended with) MUST equal the recorded bank in `banks` exactly, id by id, or
the document MUST be refused naming `take.banks.<mark>`, the mark and the
first differing id. The Python side makes this check on every document it
evaluates or checks; the Node side makes it among the static checks, so
`check` refuses such a document before any take of speech is read and no
frame of it is resolved.

#### Scenario: A bank that differs from the replay
- **WHEN** the bank recorded at `ten` says `units` 1 and the steps replayed
  from `initial` leave `units` at 0
- **THEN** both runtimes refuse the document naming `take.banks.ten`, `ten`
  and `units`.

#### Scenario: A clock that differs from the replay
- **WHEN** the bank recorded at `ten` says `time` 9 and the steps replayed
  from `initial` leave it at 8
- **THEN** both runtimes refuse the document naming `take.banks.ten`, `ten`
  and `time`.

#### Scenario: Three steps of 1.2 s
- **WHEN** a take of three moves of 1.2 s each is evaluated and checked
- **THEN** the bank at its last mark, 3.6, holds the clock the machine
  added to, `3.5999999999999996`, the replay gives the same float, and the
  document is accepted.

#### Scenario: The evaluated take replays to its record
- **WHEN** the fixture movie `count` is evaluated, and its document is
  checked by Node
- **THEN** the replay of its steps gives exactly the bank recorded at
  `one`, `nine` and `ten`, so the document is accepted.

### Requirement: The commands film a take, and refuse an export they cannot film

`check`, `preview`, `render` and `build` SHALL load a document whose
export publishes the `machine` block its `take` block was recorded on,
resolve it against its cached takes of speech as any document, and film
it. An export that publishes a `program` block MUST be refused, naming
`program` and saying to export the model again.

#### Scenario: The counter on the commands
- **WHEN** `check` runs on the fixture movie `count`
- **THEN** it passes, and `preview` and `render` film it.

#### Scenario: The seesaw on the commands
- **WHEN** `check` runs on the fixture movie `tour`, whose take moves the
  seesaw's beam
- **THEN** it passes, and `preview` and `render` film it.

#### Scenario: An export with a program
- **WHEN** a document's export has a `program` block
- **THEN** the load refuses it naming `program` and saying to export the
  model again.

### Requirement: A view on a take is posed by the bank of its take time

The frame SHALL give each placed view element `bank`, the machine's whole
bank at the view's take time. The
take time is the shot's model time at that instant, its marks and keys
resolved in take seconds. The bank at a take time `t` SHALL be: `initial`
for `t` at or before 0; otherwise, for the step with `at < t ≤ at +
duration` and `f = (t − at) / duration`, the bank before that step with its
input at `origin + f · (end − origin)` (exactly `end` at `f = 1`), its
clock `time` at the bank's `time` before the step plus `t − at` (exactly
the `time` the step ends with, by the replay's addition, at `f = 1`), and
the `targets` of every commit whose `fraction ≤ f` written; past the last
step, the bank it ended with. A step's end, `at + duration`, SHALL be read
as the document writes it, the next step's `at` or, for the last step, the
take's length, never added again in floats. The bank SHALL be computed from
the document alone, the same instant twice giving the same bank.

#### Scenario: Inside a step
- **WHEN** the counter's frame is resolved at take time 4, half-way through
  `step-2` (crank 360 to 3240 over 4 s, a commit every eighth)
- **THEN** its view's bank has crank 1800, units 5 and `time` 4, the commit
  at fraction 0.5 written and the one at 0.625 not.

#### Scenario: At a mark
- **WHEN** the counter's frame is resolved at take time 6, the mark `nine`
- **THEN** its view's bank is exactly `take.banks.nine`.

#### Scenario: A commit at the very end of a step
- **WHEN** a step's only commit is at fraction 1, as each of the Curta's
  strokes is
- **THEN** no target of it is written before the step's end, and at its end
  every one is.

#### Scenario: A mark the float sum would miss
- **WHEN** a take's third step of 1.2 s starts at 2.4 and ends at the mark
  3.6, and its fourth step has a commit at fraction 0
- **THEN** the bank at take time 3.6 is the one the third step ended with,
  and the fourth step's commit is not written until the instant after.

### Requirement: Preview and render hold the viewer to the take

Before the first frame of a session, `preview` and `render` SHALL replay
each step of the document's take on the viewer: restore the bank before the
step on the viewer's machine with the take's identity, send the step's
signal on that machine (`machine().signal(input, {to|by, duration})` for a
move, `machine().signal(instruction)` for a trigger), let the step's
duration pass with `machine().run(seconds)` on the stage's on-demand mount,
and compare what the viewer's run gives with the record exactly, in the
record's own terms: `origin`, `end`, the number of commits and each
commit's `fraction`, `value` and `targets`. On any difference they MUST
stop before capturing, naming the step (its id and `take.steps[i]`) and the
field. At every posed frame, the bank the stage reports for a view MUST be
exactly the frame's, and at a frame whose take time is a mark
exactly the recorded bank at that mark, or the session MUST stop naming the
view, the shot, the time, the mark when there is one, and the first
differing id.

#### Scenario: A viewer that writes another digit
- **WHEN** the viewer's run of `step-2` writes units 7 at its first commit
  where the take records 2
- **THEN** `preview` stops before capturing, naming `step-2`,
  `take.steps[1]` and `commits[0].targets.units`.

#### Scenario: The fixture counter on the real viewer
- **WHEN** the fixture movie `count` is previewed with a bundle of the
  Viewer API a film on a take requires
- **THEN** every step's run on the viewer equals the record, and the bank
  at the marks `one` and `nine`, where shots begin, equals the record.

### Requirement: `check` reports a continuation that crosses a mark

A shot that a dissolve, a wipe, a slide or the first
half of a fade still shows past its end keeps running its take time at the
rate it ended with. Resolution SHALL follow each such shot through the
output frames on which its outgoing join shows it, by the frame's own
model-time rule, and SHALL record a **crossing** when the take time posed
on the last of those frames lies past a mark that the shot's take time at
its end reached or had not yet reached (a mark `m` with `end ≤ m <
reached`). The crossing SHALL name the first such mark and the step the
take runs into there, the step whose `at` is the mark. A step boundary
that is not a mark MUST NOT be reported, nor a continuation that only
reaches a mark, nor a shot whose model stands still at its end (held, or
eased to rest). A reframe shows no outgoing shot and crosses nothing.

The resolved document SHALL carry each crossing on the outgoing shot's
`model` as `crossing`: the join's `kind` as `join` and its `duration`, the
incoming shot's id as `into`, the `mark`, the `step`'s id, the take time
`reaches` posed on the join's last frame of the shot, how far `past` the
mark it is, and the `report`, the sentence `check` prints; a shot that
crosses no mark SHALL be resolved as before. For each crossing, in film
order, `check` SHALL print the report after the take's line: the shot, the
join and its length, the incoming shot, the mark, the take time reached
and how far past the mark, the step with its input and its `to` or `by`,
and what to do: hold the shot at the mark before it ends, or ease its
model to rest there. A crossing is a report: `check` MUST still pass. A
continuation that would pass the take's last second MUST still be refused
as before, naming the outgoing shot, the take time it would reach and the
export's length.

#### Scenario: The counter's nine dissolves past its mark
- **WHEN** `check` passes on the fixture movie `count`, whose shot `nine`
  ends on the mark `nine` at 6 s still moving and dissolves for 0.5 s into
  `carry` at 10 fps
- **THEN** it prints, after the take's line, `Continuation: shot nine runs
  on through the 0.5 s dissolve into shot carry and crosses the mark nine:
  its last frame there poses take time 6.76 s, 0.76 s past the mark, inside
  step-3, which moves crank by 360; hold the shot at the mark before it
  ends, or ease its model to rest there`, and the resolved `nine` carries
  the same crossing on its `model`, with `mark` `nine` and `step`
  `step-3`.

#### Scenario: The Curta's read-23 before its hold
- **WHEN** the Curta film's `read-23` runs its take time from 5.2 s to the
  mark `added_23` and dissolves into `set-145`
- **THEN** `check` names `read-23`, the dissolve into `set-145`, the mark
  `added_23` and the step after it, which moves the units slide to 5.

#### Scenario: Held at the mark
- **WHEN** a shot's model keys reach the mark before its end and hold it
  there, as the Curta's `read-23` does since its hold
- **THEN** nothing is reported for it, and its resolved model carries no
  crossing.

#### Scenario: A step boundary that is not a mark
- **WHEN** a continuation runs past the end of a step at which no mark is
  declared
- **THEN** nothing is reported.

#### Scenario: Ending before a mark and running past it
- **WHEN** a shot ends its take time before a mark, still moving, and the
  frames of its join pose take times past the mark
- **THEN** `check` reports the crossing of that mark.

#### Scenario: A fade shows the outgoing shot for half its length
- **WHEN** the join is a fade
- **THEN** only the frames of its first half are followed, and a mark the
  shot would pass only in the second half is not reported.

#### Scenario: Past the take's end
- **WHEN** a continuation would run past the take's last second
- **THEN** the document is refused with the words of the existing refusal,
  and no crossing is reported.

### Requirement: `check` reports the measured text of each shot

When `check` measures a movie document's set layouts, it SHALL, on the same
page, at the output size and before any take is read, also measure the
text each shot shows: for every shot that places a source panel, the font
size its code is drawn at; for every shot that places a title one of its
cues shows, the number of lines the title's text wraps to and, with a
subtitle, the number of lines of the subtitle. Each element SHALL be
measured wholly shown (a title with all its words, a source panel with its
whole excerpt typed), in its slot of the shot's set. `check` SHALL print one
line per such shot naming the shot and, for each element, its kind, its
key and its slot, with a source panel's size in CSS pixels and in vw of the
output width and a title's lines. It SHALL NOT apply a threshold and SHALL
NOT refuse on what it measured. A movie document that places a source panel
or shows a title, and whose layout `check` does not measure, SHALL be
reported in one line as not measured, saying why; no browser is opened for
it.

#### Scenario: The tour's text
- **WHEN** `check` runs on the fixture tour at 1280×720
- **THEN** it prints `Shot question: title opening.title in headline on 1
  line, its subtitle on 1 line`, a line for `rise` and `rhythm` giving their
  titles' lines, and for `source` and `push` the code panel
  `balance.code` at `13.1 px (1.02 vw)`.

#### Scenario: A headline that wraps
- **WHEN** the tour's headline slot is narrowed by its stylesheet so that no
  two words fit beside each other
- **THEN** `check` prints that `tip.heading` (*Rise and fall*) is on 3 lines
  in `rise` and `tip.beat` (*Up. Down.*) on 2 lines in `rhythm`, and refuses
  nothing.

#### Scenario: Addition's code size
- **WHEN** `check` runs on *Addition*, whose split set draws its source
  panels at `--vm-source-size: .9vw` in a 1920-pixel film
- **THEN** it prints for each of `inputs`, `turn` and `commit` its panel at
  `17.3 px (0.90 vw)`.

#### Scenario: A document check opens no browser for
- **WHEN** `check` runs on the take fixture `count`, which shows no
  picture, has no reframe and places a source panel
- **THEN** it launches no browser and prints that the text was not measured
  and why.

### Requirement: `check` measures a document's set layouts

When a movie document shows a picture or comes in by a reframe, `check`
SHALL, after bundling the stage and before reading any take, measure the
layout of every set kind its shots use, once per kind, at the output size,
on the page the renderer serves, with the movie's bundle and no viewer
mounted: for each slot, its box, the box a picture element placed there
gets, and whether its box changes when the set's slots hold content. It
SHALL print one line per measured set giving each slot's box, or that the
slot is sized by what it holds. For each picture shown in a slot whose box
does not change with content, `check` SHALL print its peak enlargement and
its allowance, and MUST refuse, before any take is read, a raster picture
whose peak enlargement (the fit's scale in the measured box times the
largest zoom of its view keys) exceeds its allowance, naming the picture,
the shot, the enlargement, the source size, the slot's box and set, and the
allowance. For each reframe, `check` SHALL print the views it moves with
their outgoing and incoming slots' boxes, and MUST refuse, before any take
is read, a reframe whose outgoing or incoming slot is sized by what it
holds, naming the shot, the view, the set and the slot. Once the takes
resolve the times, `check` MUST refuse a still's view that, at any output
frame of its cue, shows the background beside a picture that overfills the
measured box or cuts off one that underfills it, naming the shot, the video
time, the element and the picture. A picture in a slot sized by what it
holds SHALL be reported as checked at preview and render, which judge it
against the box the stage reports. `check` MUST NOT open a browser for a
movie document that shows no picture and has no reframe, and MUST NOT need
a viewer bundle to measure. Every browser session of `preview` and `render`
SHALL measure, on its own page before its first frame, the slot boxes its
reframes move views between.

#### Scenario: The tour's plate
- **WHEN** `check` runs on the fixture tour, whose still of 864×576 pixels
  is shown with `contain` in the `plate` slot of `Playbill` and keyed to a
  zoom of 1.4, in a 1280×720 film
- **THEN** it prints `Playbill`'s layout, with `plate` 870.4×576 and
  `headline` sized by what it holds, and `peak 1.40×; allowance 1.5×` for the
  still.

#### Scenario: The tour's reframe
- **WHEN** `check` runs on the fixture tour, whose `question` comes in by a
  reframe moving `opening.wide` from `Playbill`'s `stage` to
  `PlaybillSplit`'s `right`
- **THEN** it prints one `Reframe` line naming `question`, `opening.wide`
  and both slots with their measured boxes.

#### Scenario: A lowered allowance, before speech
- **WHEN** the tour's still is given an allowance of 1.2 and no take has
  been cached
- **THEN** `check` refuses it as enlarged 1.40× in shot `still`, naming the
  870.4×576 box of slot `plate` of set `playbill` and the allowance 1.2, and
  does not ask for the takes.

#### Scenario: A view that leaves the picture
- **WHEN** the tour's still's first view key is centred at (0.1, 0.5) at
  zoom 1
- **THEN** `check` refuses it naming the shot `still`, the time 16.67 s,
  the element `tip.plate` and the still `plate`.

#### Scenario: No picture, no browser
- **WHEN** `check` runs on a movie document whose shots show no picture and
  have no reframe
- **THEN** it launches no browser and prints no layout.

## REMOVED Requirements

### Requirement: A YAML episode loads into the same resolved shape

**Reason**: The YAML form of a film is removed (ruling 3 of 21 December
2026): a film is written as a Python movie, and a YAML episode given to a
command is refused by name ("A movie document is a source the tool produces
from"). Nothing loads an episode, so nothing converts one into the resolved
shape, and the sets `paper`, `paper-split` and `source-only` that drew the
converted episode go with it.

**Migration**: Write the film as a Python movie declaring a `Take` of the
machine: one `Chapter` per shot of the episode with the shot's narration,
its view, source panel, titles, pictures, marks and highlights as the
chapter's elements and the shot's cues, drawn in a set the project declares
with the slots and look the paper sets gave it, or in the shipped `frame`
and `split`.

## RENAMED Requirements

- FROM: `### Requirement: A clocked take is recorded in the document`
- TO: `### Requirement: A take is recorded in the document`
- FROM: `### Requirement: The commands film a clocked take, and refuse a running machine`
- TO: `### Requirement: The commands film a take, and refuse an export they cannot film`
