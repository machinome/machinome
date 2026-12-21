## MODIFIED Requirements

### Requirement: The outline of the film

`GET /film.json` SHALL answer the outline of the film the session serves:
its `id` and `title`; `output` with the `width` given by `--width`, the
`height` the renderer's rule gives for it, the film's `fps` and its
resolved `duration`; its chapters with `start` and `end`; its shots with
`chapter`, `start`, `end`, `set`, the incoming `join` as `{kind, duration}`
or `null`, and `model`, the shot's resolved model time as the resolved
document records it; its cues with `shot`, `id` (`cues[<i>]`), `at` and
`until` (null when the cue has none); its take under `takes`, keyed
`take`, with its length, its marks in take seconds sorted by time and the
`url` of its take document, and no `kind`; `speech` saying whether the mix
and the captions
exist; `stage.sha256`, the hash of what the stage page boots from;
`viewer.api`, the API the film requires; `generation` with its `number` and
`loadedAt`; and `refusal`, `null` or the standing refusal's `{message,
at}`. Times SHALL be seconds of video time except under `takes`.

#### Scenario: The counter's outline

- **WHEN** `/film.json` is read from a session on the fixture `count` at
  `--width 640`
- **THEN** it gives `output` 640 × 360 at 10 fps for 11.4 s, one chapter
  `counting`, the shots `once`, `nine` and `carry` with `carry`'s 0.5 s
  dissolve and each shot's resolved `model` (`nine`'s with its `crossing`),
  `carry`'s cues in video time, the take `take` of 8 s with the marks `one`
  at 2, `nine` at 6 and `ten` at 8, `viewer.api` the API a film on a take
  requires, generation 1 and no refusal.

#### Scenario: The tour's outline

- **WHEN** `/film.json` is read from a session on the fixture `tour`
- **THEN** its take is `take`, 20 s long, with the marks `rise` 5, `top` 10
  and `fall` 15 and the `url` `/take.json`, and its joins include the
  reframe into `question` and the wipe into `push`.

### Requirement: The take document of a film on a take

`GET /take.json` SHALL answer, for the film the session serves, the JSON
object `{model: {expectedDurationSeconds}, marks, take}`, each taken
verbatim from the served film: the take's length in take seconds, the
document's marks in take seconds, and its take block as the document
records it, banks with their `time` included, which is what the pose rule
reads. The outline's `takes.take` SHALL name it with `url` `/take.json`.

#### Scenario: The counter's take

- **WHEN** `/take.json` is read from a session on the fixture `count`
- **THEN** it is the length 8, the marks `one`, `nine` and `ten` and the
  take block of the served film, byte for byte as JSON, and the outline's
  `takes.take.url` is `/take.json`.

#### Scenario: The tour's take

- **WHEN** `/take.json` is read from a session on the fixture `tour`
- **THEN** it is the length 20, the marks `rise`, `top` and `fall` and the
  take block of the served film, its banks holding `time`.

### Requirement: The player shows a film or a take, by the address

The player SHALL show the movie surface at `#movie` and the take surface at
`#take/take`, the take the outline lists; with no hash, or one that names
no surface, it SHALL show the movie surface and say so in the address. A
control SHALL switch between the surfaces.

#### Scenario: The default surface

- **WHEN** the player of a session on `count` is opened without a hash
- **THEN** it shows the movie surface and its address ends `#movie`.

#### Scenario: Switching to the take

- **WHEN** the take's link is followed on the player of `count`
- **THEN** the address ends `#take/take`, the stage page is gone, and the
  viewer is mounted on the export.

### Requirement: The take surface poses a take on the viewer alone

The take surface SHALL mount the viewer on the export (`/viewer.js`,
`/model/manifest.json`), rendering continuously, its camera its own
navigator's, with no stage loaded. It SHALL stop the machine's time with
`machine().stop()` once the viewer is mounted and before its first pose,
so the viewer's time never advances on its own and every pose is the bank
the take gives; SHALL attach the take transport to the take document
`/take.json`; and SHALL drive it by a timer of the take's length. Times
SHALL snap to the film's frames, the take's end included, and a mark SHALL
be a stop: seeking to a mark poses its own time.

#### Scenario: Every mark of the counter on the double

- **WHEN** the take surface of `count` is shown and each mark on its ruler
  is clicked
- **THEN** the viewer's machine was stopped once before the first pose,
  and it holds, after each click, exactly the bank the take records at
  that mark.

#### Scenario: Every mark of the counter on the real viewer

- **WHEN** the viewer layer runs with a bundle of the Viewer API a film on
  a take requires, and the take surface of `count` is shown over the
  counter's export
- **THEN** after each mark is clicked the bank the viewer's machine holds
  equals the recorded one.

#### Scenario: Time stands still between seeks

- **WHEN** the take surface of `count` is sought to the mark `nine` and
  left there for several animation frames
- **THEN** the bank the viewer's machine holds, its `time` included, is
  still the bank recorded at `nine`.

#### Scenario: The tour's take

- **WHEN** the take surface of `tour` (`#take/take`) is sought to 5 s
- **THEN** the viewer's machine holds the bank the take records at the mark
  `rise`, and `rise` is at the playhead.

### Requirement: `live` loads a film as `check` does and serves it at one loopback address

`videomaker live SOURCE [--viewer BUNDLE.js] [--width 960] [--port 0]
[--poll MS] [--open]` SHALL load the movie document as `check` does and
print exactly the lines `check` prints for it, in the same order, then one
line `Live: http://127.0.0.1:<port>/`, and SHALL answer at that address on
the loopback interface only until it is interrupted. A source `check`
refuses, a YAML episode among them, SHALL be refused with `check`'s message
and exit status, and nothing SHALL be served. `--port` SHALL fix the port
(0, the default, takes any free one) and a port in use SHALL be refused
naming it; `--width` SHALL set the width the stage page is drawn at and be
refused as `check` refuses it; `--viewer` SHALL default as the other
commands' does. On SIGINT the command SHALL end every event stream, release
the port and exit 0. `--open` SHALL run `xdg-open` on the address, and
SHALL NOT fail the command when it is missing or fails. `live` MUST NOT
generate speech or open a browser to draw; a movie with spoken anchors
loads only with its cached takes, as `check` does.

#### Scenario: The fixture counter is served

- **WHEN** `videomaker live <project>/videos/count/_build/movie.json
  --viewer <double>` is run on the fixture movie `count`
- **THEN** it prints the lines `check` prints for it (the summary, the
  take, the continuation, the viewer API, the Stage line, the trees and the
  export), then `Live: http://127.0.0.1:<port>/`, and answers there.

#### Scenario: A document check refuses

- **WHEN** `live` is run on a document that is not valid JSON
- **THEN** it exits 1 with the message `check` gives, and no address is
  printed.

#### Scenario: A YAML episode

- **WHEN** `live` is run on `episode.yaml`
- **THEN** it exits 1 with the message `check` gives, naming the file and
  saying that a film is written as a Python movie, and no address is
  printed.

#### Scenario: A fixed port and an interrupt

- **WHEN** `live` is run with `--port <n>` on a free port, then sent
  SIGINT
- **THEN** its address uses port `<n>`, it exits 0, and the port can be
  listened on again.

#### Scenario: Opening the address

- **WHEN** `live` is run with `--open` and the `xdg-open` it finds records
  its arguments, or exits with an error
- **THEN** `xdg-open` was given the address, and in both cases the command
  serves as without `--open`.

### Requirement: A change to a film's inputs reloads it, and a refused change keeps the last accepted film

The session SHALL watch the film's inputs, the document, the project files
the stage bundle read, the excerpt sources, the stills and clips, the
export's manifest, the cached takes and the mix and captions, and SHALL
settle the changes within 200 ms into one reload, which loads the film as
`check` does and prints `check`'s lines again. An accepted reload SHALL
replace the served film whole and emit `generation` with the next number; a
refused one SHALL print its message, emit `refused`, set the outline's
`refusal`, and keep the previous film served, routes and frames included,
until a later load is accepted. The tool's own products under `_build/`
(the resolved document, the stage bundle, the player, the preview, the shot
cache and extracted frames) MUST NOT reload the film, and `_build/stage/`,
`_build/player/`, `_build/preview/` and captured frames MUST NOT be
watched. The watched inputs SHALL be recomputed from each accepted
generation, so a file the stage bundle reads for the first time is watched
from the generation that read it on. With `--poll <ms>` the inputs SHALL be
compared by their file status every `ms` milliseconds instead of watched.

#### Scenario: Saving the document

- **WHEN** the counter's document is written again
- **THEN** a `generation` event with number 2 follows, and the check lines
  are printed again.

#### Scenario: A broken document, then a repaired one

- **WHEN** the document is replaced by text that is not JSON, then
  restored
- **THEN** a `refused` event follows with `check`'s message, `/film.json`
  carries the refusal with generation still 2 and `/frame` still answers;
  after the restore a `generation` event with number 3 follows and the
  refusal is gone.

#### Scenario: A stage module imports a new file

- **WHEN** the stage module of a served movie is changed to import a second
  module, and that second module is then changed
- **THEN** the first change reloads the film, and the change to the second
  module reloads it again.

#### Scenario: The tool writes its own products

- **WHEN** files are written under `_build/stage/`, `_build/preview/` and
  as `_build/movie-resolved.json` of a served film
- **THEN** no reload starts.

#### Scenario: Polling

- **WHEN** `live --poll 100` serves the fixture `tour` and its document is
  changed
- **THEN** the change is found by polling and a `generation` event follows.

## RENAMED Requirements

- FROM: `### Requirement: The take document of a film on a clocked take`
- TO: `### Requirement: The take document of a film on a take`
