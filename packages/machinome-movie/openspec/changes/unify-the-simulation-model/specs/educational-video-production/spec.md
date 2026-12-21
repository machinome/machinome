## MODIFIED Requirements

### Requirement: Invalid production inputs are refused before capture

Production SHALL check the film's timing, its take against the export it
was recorded on and the pinned source revision, named camera/layer
references and evidence file existence before rendering.

#### Scenario: Detect a stale export

- **WHEN** the machine identity the export publishes, or its recorded model revision, differs from what the film records
- **THEN** production fails before rendering frames from that export.

#### Scenario: Detect incomplete direction

- **WHEN** shots overlap or leave a gap, or reference an unknown layer or camera
- **THEN** production identifies the invalid input rather than silently omitting it.

### Requirement: Presentation follows the authored model state

The film SHALL present the machine as its take records it, at the authored
times, viewpoints and visibility states, independently of capture speed.
The tool MUST NOT create replacement mechanical behavior or imply support
for stateful replay.

#### Scenario: Explain a stroke slowly

- **WHEN** a shot maps its video interval to a shorter interval of take time or explicit take-time keys
- **THEN** frames follow that mapping without advancing by wall-clock time.

#### Scenario: Restore the whole assembly

- **WHEN** a reveal shot is followed by a shot with no hidden layers
- **THEN** the previously hidden parts are visible again.

#### Scenario: Revisit a pose

- **WHEN** the tested renderer returns to an identical time and presentation after another shot
- **THEN** it restores identical pixels in that same rendering environment.

### Requirement: The author can inspect and edit one screenplay

A film SHALL be written as a Python movie: the project's declarations keep
narration, visual intent and timed presentation cues in human-readable
project-owned source, with technical presets separately readable, and
evaluate to a movie document (`machinome-movie/0.2`), the source the tool
produces from. The document is data, holding each chapter's narration beside
the shots it spans, and the tool MUST NOT execute anything to read it; the
project's stage modules it names are bundled to draw the film, never run to
read it. It SHALL be drawn through the sets its stage block lists. A YAML
episode is not a source the tool reads, and MUST be refused by name
(`movie-document`, "A movie document is a source the tool produces from").

#### Scenario: Revise a lesson written as a movie

- **WHEN** the author reads a movie document
- **THEN** each chapter shows its narration beside the shots it spans, the
  elements they place in which slots of which sets, their directions and cues
- **AND** that same document is consumed by production without a second script.

#### Scenario: A screenplay in YAML

- **WHEN** the author gives `check` an `episode.yaml`
- **THEN** it is refused, naming the file and saying that a film is written
  as a Python movie, rather than read in a form the tool no longer has.

### Requirement: Narration is generated and reusable

The author SHALL be able to generate synthetic narration using the configured
ElevenLabs voice and reuse unchanged generated speech without another paid request.
Credentials MUST remain outside project sources, browser content and build records.
Narration SHALL be generated as one take per chapter.

#### Scenario: Change camera timing only

- **WHEN** presentation is revised but cached speech inputs are unchanged
- **THEN** production reuses the verified cached segments and their alignment.

#### Scenario: A sentence is too long

- **WHEN** measured speech exceeds its chapter's interval
- **THEN** production reports the required duration and retains the generated segment
- **AND** it does not truncate or silently stretch the narration.

### Requirement: Captions and teaching cues follow the lesson

The film SHALL show authored explanatory labels with the posed 3D animation.
A narrated render SHALL provide a same-basename UTF-8 SRT beside the MP4,
timed from verified speech alignment and retaining the written project name
when a pronunciation alias is spoken. The narration transcript MUST NOT be
burned into film frames or embedded in the MP4.

#### Scenario: Explain cut and advance

- **WHEN** *Cut and Advance* marks the sawmill's cut and advance around measured spoken words
- **THEN** corresponding model poses and explanatory labels follow the authored phase mapping
- **AND** the external SRT follows generated speech alignment rather than reading-speed estimates.

### Requirement: An author can inspect a local rehearsal

The workflow SHALL produce still previews and a narrated local MP4 at the
requested dimensions, duration and render frame rate, with reusable caption
sidecars. The global output grid requires an integral frame count
`N = durationSeconds × render FPS`; its frames are indexed `0..N-1` at times
`index / render FPS`. Shot boundaries may fall between these frame instants.

#### Scenario: Render a valid film

- **WHEN** a valid screenplay authored without in-film credits and its cached narration are rendered
- **THEN** the local MP4 has `N` frames at the requested dimensions and render FPS, with narration audio
- **AND** a same-basename SRT sits beside it, while no narration transcript or authored credit appears in its picture.

#### Scenario: Inspect before a full render

- **WHEN** the author requests a still preview or reduced silent render
- **THEN** the workflow produces review media without generating speech.

### Requirement: The film carries no progress indicator

A rendered film SHALL NOT draw any indicator of how far through the film a
frame is: no progress bar, track, fill, counter or other film-wide position
mark, on any set and on any frame. Showing position is the job of the
player. A masthead and a series label are not position indicators and
remain wherever a set draws them. No document field SHALL turn a progress
indicator on. Earlier requirements that promise unchanged frames compare the
presence and absence of their own feature on the same sets; they do not
compare against frames rendered before this removal.

#### Scenario: A movie on its own template

- **WHEN** Leonardo's *Cut and Advance* is rendered from its movie document
- **THEN** no frame shows any mark of the film's position, and the only
  chrome is what the sets `Leonardo` and `LeonardoSplit` draw

#### Scenario: Asking for the rule back

- **WHEN** a movie document's `style` carries a `progress` field
- **THEN** it is refused as a field the schema does not know, naming `style`
  and `progress`

### Requirement: The model's revision is the one its export records

Production SHALL read the revision a model was exported from in the export
manifest's `source` record (`source.revision`, the full commit hash, and
`source.dirty`, whether the project's tree held changes when the export
started), as the framework writes it, and SHALL read no other file for it:
no `source-revision.txt` beside the manifest is read, and nothing falls
back to one. `check`, `speech`, `preview`, `render` and `build` SHALL
refuse, when they load the film and before any frame is posed:

- an export whose manifest has no `source`, naming the manifest, the
  missing field `source.revision`, and the remedy: export the model again
  with a framework that records its source, from the project's Git
  repository with a commit, since a project outside Git cannot be filmed
  with a pinned revision;
- a `source` whose `revision` is not a full commit hash, or whose `dirty`
  is not a boolean, naming the field and the value;
- a movie whose `model.sourceRevision` differs from `source.revision`,
  naming both values in full.

An export made from a dirty tree MUST NOT be refused.

#### Scenario: An export made before the framework recorded its source
- **WHEN** the author runs `check` on a movie whose export manifest has no
  `source` key, with a `source-revision.txt` beside it naming the movie's
  revision
- **THEN** `check` refuses, naming the manifest, `source.revision` and that
  the model must be exported again, and the sidecar is not read.

#### Scenario: A pin that differs from the export
- **WHEN** the export manifest records `source.revision` R and the movie's
  `model.sourceRevision` is another revision P
- **THEN** `check` refuses, naming `model.sourceRevision`, P and R.
