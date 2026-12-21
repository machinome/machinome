## MODIFIED Requirements

### Requirement: The outline of the film

`GET /film.json` SHALL answer the outline of the film the session serves:
its `id` and `title`; `output` with the `width` given by `--width`, the
`height` the renderer's rule gives for it, the film's `fps` and its
resolved `duration`; its chapters with `start` and `end`; its shots with
`chapter`, `start`, `end`, `set`, the incoming `join` as `{kind, duration}`
or `null`, and `model`, the shot's resolved model time as the resolved
document records it; its cues with `shot`, `id` (`cues[<i>]`), `at` and
`until` (null when the cue has none); its take, `take` for a document
whose `model.timeMode` is `take`, with its length, its marks in take
seconds and the `url` of its take document, or `loop` for a
`normalized-loop` document with its period and its marks in model seconds,
the marks sorted by time; `speech` saying whether the mix and the captions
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

#### Scenario: A loop's outline

- **WHEN** `/film.json` is read from a session on the fixture `tour`
- **THEN** its take is `loop`, 20 s long, with the marks `rise` 5, `top` 10
  and `fall` 15, and its joins include the reframe into `question` and the
  wipe into `push`.

### Requirement: The take document of a film on a take

`GET /take.json` SHALL answer, for a film whose `model.timeMode` is `take`,
the JSON object `{model: {expectedDurationSeconds}, marks, take}`, each
taken verbatim from the served film: the take's length in take seconds, the
document's marks in take seconds, and its take block as the document
records it, banks with their `time` included, which is what the pose rule
reads. The outline's `takes.take` SHALL name it with `url` `/take.json`.
For a `normalized-loop` document or a YAML episode it SHALL answer 404
`No take document`.

#### Scenario: The counter's take

- **WHEN** `/take.json` is read from a session on the fixture `count`
- **THEN** it is the length 8, the marks `one`, `nine` and `ten` and the
  take block of the served film, byte for byte as JSON, and the outline's
  `takes.take.url` is `/take.json`.

#### Scenario: A loop has no take document

- **WHEN** `/take.json` is read from a session on the fixture `tour`
- **THEN** it answers 404 `No take document`.

### Requirement: The player shows a film or a take, by the address

The player SHALL show the movie surface at `#movie` and the take surface at
`#take/<key>` for each take the outline lists (`take` for a document whose
`model.timeMode` is `take`, `loop` for a `normalized-loop` document); with
no hash, or one that names no surface, it SHALL show the movie surface and
say so in the address. A control SHALL switch between the surfaces.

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
navigator's, with no stage loaded. For a take, it SHALL stop the machine's
time with `machine().stop()` once the viewer is mounted and before its
first pose, so the viewer's time never advances on its own and every pose
is the bank the take gives; SHALL attach the take transport to the take
document `/take.json`; and SHALL drive it by a timer of the take's length.
For a `normalized-loop` document it SHALL attach the take transport to the
loop and drive it by a timer of the loop's period in seconds, the loop
sought at the time over the period. Times SHALL snap to the film's frames,
the take's end included, and a mark SHALL be a stop: seeking to a mark
poses its own time.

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

#### Scenario: The tour's loop

- **WHEN** the take surface of `tour` (`#take/loop`) is sought to 5 s
- **THEN** the loop is posed at 0.25 of its 20 s period, and the mark
  `rise` is at the playhead.

## RENAMED Requirements

- FROM: `### Requirement: The take document of a film on a clocked take`
- TO: `### Requirement: The take document of a film on a take`
