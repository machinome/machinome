## MODIFIED Requirements

### Requirement: Show a named still or clip in a shot

The author SHALL be able to name stills (PNG, JPEG, WebP or SVG) and clips
(MP4 or WebM) held in the project repository, and show one of them as a
`picture` element a chapter declares, shown on cue in the slot a shot places
it in, fitted whole (`contain`, the default) or filling its box (`cover`). A
picture SHALL fill the box of its slot, and MUST cover its whole box on the
film's background colour; picture-in-picture and partial regions of a box
are not provided. The chrome a set draws SHALL stay above a picture as it
stays above transitions. Two shows of one picture in one shot MUST NOT
overlap in time.

#### Scenario: The museum photograph, full screen and still
- **WHEN** a shot places only the museum still, in a slot whose box is the
  whole frame, and shows it for the shot's whole length
- **THEN** every frame shows the whole photograph, uncropped, centred on the
  film's background, with no movement.

#### Scenario: Start on the photograph, then cut to the model
- **WHEN** a shot shows the photograph over its view from 0 to 6.2 s
- **THEN** the frame at 6.2 s shows the reconstruction at the take time and
  camera the shot's model time gives for 6.2 s, as if the picture had never
  been there.

#### Scenario: A drawing in a template's slot
- **WHEN** a shot of *Cut and Advance* places the picture `iso` in
  `Leonardo`'s slot `plate` and shows it on cue
- **THEN** the still is fitted whole inside the box `Leonardo` draws for
  `plate`, on the background, and the masthead stays above it.

### Requirement: Pixels are never enlarged beyond the author's allowance

A raster still or clip MUST NOT be drawn larger than one output pixel per
source pixel at the output size unless its declaration allows more with
`upscale`. `check` MUST refuse a picture whose peak enlargement over its
interval exceeds its allowance, naming the picture, the shot, the
enlargement, the source and area sizes and the ways to resolve it; `render`
at a larger width MUST refuse the same way before capturing. `upscale` on an
SVG MUST be refused. The area is the box the stage draws for the picture's
slot, which `check` measures at the output size before any take is read
(`movie-document`, "`check` measures a document's set layouts"), and a slot
whose box depends on what it holds is judged by preview and render against
the box the stage reports.

#### Scenario: The museum photograph fills the frame
- **WHEN** the 1175×781 photograph is shown in a slot whose box is the whole
  frame of a 1920×1080 film, without an allowance
- **THEN** `check` refuses it as a 1.38× enlargement; with an `upscale` of
  1.4 on the still it passes and the manifest records 1.38 and 1.4.

#### Scenario: A still too small for a project's plate
- **WHEN** a movie document shows a still in the `plate` slot of the
  project's set, and the box the set draws for `plate` at the output size
  enlarges it beyond its allowance at its view's largest zoom
- **THEN** `check` refuses it before any take is read, naming the still, the
  shot, the enlargement, the source size, the slot's measured box and set,
  and the allowance.

### Requirement: The model beneath a picture keeps its timeline

While a picture is shown, the model SHALL keep being posed at the take time,
camera and visibility its shot's model time gives for each frame. A
picture's `show` MAY fade it in and out over the model with `enter` and
`leave`, each `{kind: fade, duration, ease?}`, a duration of at least two
frames and an optional easing name (default `smooth`). Other kinds and
unknown entrance or exit fields MUST be refused.

#### Scenario: Dissolve from the model into a drawing
- **WHEN** a picture shown over a moving view has `enter: {kind: fade,
  duration: 0.8}`
- **THEN** over its first 0.8 s the drawing and its background dissolve in over
  the still-moving model, the first frame showing the model alone.

### Requirement: Picture frames are reproducible

A frame with a still or a clip MUST depend only on its video time, the
resolved document and the hashed picture files. Seeking away and back, or
resuming an interrupted render, SHALL yield identical pixels.

#### Scenario: Revisit a pan-and-zoom and a clip frame
- **WHEN** preview poses an instant inside a pan-and-zoom and one inside a clip,
  poses another instant, and returns to each
- **THEN** the pixels match the first captures exactly.

## REMOVED Requirements

### Requirement: Format 0.4 only; older episodes unchanged

**Reason**: It admitted a YAML shot's `pictures` only in format
`machinome-video-draft/0.4`, closed the fields of its picture cues and of
the `stills` and `clips` of its production file, and kept older episodes
without pictures. The YAML form of a film is removed (ruling 3 of
21 December 2026); a movie document's fields are closed by its schema
(`movie-document`, "The document is checked against its schema first").

**Migration**: A YAML episode is rewritten as a Python movie; its pictures
become `picture` elements shown on cue in a slot of a set.
