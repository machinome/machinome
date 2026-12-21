## MODIFIED Requirements

### Requirement: A shot can come in from the one before it

A movie document SHALL let the author give any shot but the film's first a
`transition` that joins it to the shot before it: a `fade` through a colour,
a `dissolve`, a `wipe` or a `slide`, with a duration in video seconds and an
easing name from the campaign vocabulary (default `smooth`). A wipe or slide
SHALL take a direction, `left` or `right` (default `left`), naming the way
the motion goes. A shot without `transition` SHALL begin with a hard cut.

#### Scenario: Dissolve from the machine into the source
- **WHEN** the source shot comes in by `{"kind": "dissolve", "duration": 1}`
  after the moving whole machine
- **THEN** for the first second of the source shot the machine fades away as
  the code panel and its model view fade in, and from then on the source shot
  is seen alone.

#### Scenario: Back to the machine through the background colour
- **WHEN** the shot after the source comes in by `{"kind": "fade",
  "duration": 1.2}`
- **THEN** the source picture fades to the background colour, the plain
  colour is seen at the midpoint, and the moving mechanism fades up from it;
  code and machine are never on screen together.

#### Scenario: Slide and wipe
- **WHEN** a shot comes in by `{"kind": "slide", "duration": 0.8,
  "direction": "left"}`, and a later one by `{"kind": "wipe", "duration":
  0.8, "direction": "right"}`
- **THEN** in the slide both pictures travel left, the new one entering from
  the right edge and the frame always covered; in the wipe a straight edge
  travels right, revealing the new picture from the left edge.

### Requirement: The film can fade in and fade out

The first shot SHALL accept `fadeIn` and the last shot `fadeOut`, each with a
duration, an optional easing and an optional colour. The film's first frame
SHALL be the plain colour when it fades in, and its last frame SHALL be the
plain colour when it fades out, outside the chrome its set draws. The fade
colour SHALL default to the film's `style.background` and MAY be set to any
quoted `#rrggbb`.

#### Scenario: A film fades up from its set's chrome
- **WHEN** a film whose first shot is drawn in a set that draws chrome
  declares `"fadeIn": {"duration": 1.5}`
- **THEN** its first frame shows the background colour with the chrome, and
  the moving machine appears over one and a half seconds.

#### Scenario: Fade out to black on request
- **WHEN** the last shot declares `"fadeOut": {"duration": 2, "color":
  "#000000"}`
- **THEN** the picture darkens over the last two seconds and the film's last
  frame is black outside the chrome its set draws.

#### Scenario: A set without chrome fades whole
- **WHEN** the first shot of a movie document, drawn in the shipped `frame`,
  fades in
- **THEN** its first frame is the plain colour everywhere.

### Requirement: Transitions leave the screenplay's timing alone

A transition MUST NOT change any shot's `start` or `end`. It SHALL occupy the
first seconds of the shot that declares it, whose model time, cues and
narration keep the times the author wrote. Narration audio and captions MUST
be unaffected. The chrome a set draws SHALL stay in place through every
transition. Adding a transition to one shot SHALL change only the frames of
that transition: every other frame of the film, on the same sets, keeps its
pixels.

#### Scenario: Narration starts on time through a dissolve
- **WHEN** a shot whose narration starts 0.2 s after its `start` comes in with
  a one-second dissolve
- **THEN** the narration and its captions start at the same instant as with a
  hard cut, while the picture is still dissolving.

#### Scenario: The chrome holds through a slide
- **WHEN** a shot drawn in a set that draws chrome comes in with a slide
- **THEN** both pictures travel while the chrome stays where the set draws
  it, on every frame of the slide.

#### Scenario: One transition added
- **WHEN** a shot gains a one-second dissolve and the movie is rendered
  again with the same viewer, browser and output settings
- **THEN** only the frames of that first second differ from the render
  without it.

### Requirement: Transition frames are reproducible

A frame inside a transition MUST depend only on its video time and the
resolved document. Seeking away and back, or resuming an interrupted render,
SHALL yield identical pixels.

#### Scenario: Revisit a dissolving instant
- **WHEN** preview poses the midpoint of a dissolve, poses another instant and
  returns
- **THEN** the two captures of the midpoint are identical.

### Requirement: Preview proves each transition in pixels

`preview` SHALL sample each transition at its first frame, quarters, midpoint
and last frame, and SHALL prove from the plain frames of the two shots at the
same instant that: a dissolve's midpoint is their blend at the eased progress
within 2 levels of 255; a wipe's midpoint is exactly the outgoing picture on
one side of the edge and the incoming on the other; a slide's midpoint is
exactly the two pictures at their offsets; a fade blends its colour with the
picture as its easing predicts, and is exactly the colour at its full point.
Every proof SHALL leave out of its comparison the chrome rectangles the stage
reports, and only those. A failed proof MUST stop preview and keep the images
it compared.

#### Scenario: A dissolve that does not blend
- **WHEN** the composed midpoint of a dissolve differs from the predicted blend
  by more than 2 levels anywhere outside the reported chrome
- **THEN** preview stops, naming the shot and the time, and keeps the outgoing,
  incoming and composed images for inspection.

#### Scenario: The bottom band is proved
- **WHEN** a fade to a colour reaches its full point on a set that draws
  chrome
- **THEN** every pixel outside the chrome's rectangles, the bottom edge of
  the frame included, is proved to be exactly the colour.

### Requirement: Invalid transitions are refused before rendering

`check`, `preview` and `render` MUST refuse, naming the shot: an unknown
field, kind, direction or easing; a direction on a fade or dissolve, or a
colour on a dissolve, wipe or slide; a colour that is not a quoted
`#rrggbb`, including a defaulted `style.background`; a duration shorter than
two frames; a transition, `fadeIn` or `fadeOut` longer than the shot that
declares it; `transition` on the first shot, `fadeIn` on any other shot,
`fadeOut` on any shot but the last; and an outgoing shot whose continued
model would pass the take's length. A transition MAY be longer than the
shot before it, which then continues past its end for as long as it is
seen.

#### Scenario: A dissolve longer than its own shot
- **WHEN** a five-second dissolve brings in a four-and-a-half-second shot
- **THEN** `check` refuses, naming the shot, the dissolve's length and the
  shot's.

#### Scenario: A dissolve longer than the shot before it
- **WHEN** a 0.6-second dissolve follows a 0.5-second shot
- **THEN** it is accepted, and the outgoing shot runs on past its end
  through the dissolve.

#### Scenario: The machine would run past the take
- **WHEN** the outgoing shot's model ends at the take's last second and still
  moving, and the next shot dissolves in
- **THEN** `check` refuses, naming the outgoing shot, the model second it would
  reach and the take's length, and asks for an earlier end or a shorter
  transition.

#### Scenario: A misspelled duration
- **WHEN** a transition is written `{"kind": "dissolve", "durration": 1}`
- **THEN** `check` refuses the unknown field instead of cutting hard.

## REMOVED Requirements

### Requirement: Older episodes are unchanged

**Reason**: It held YAML episodes of formats `machinome-video-draft/0.2`
and `0.3` to hard cuts, refused a transition in them, and kept them on the
paper sets. The YAML form of a film is removed (ruling 3 of 21 December
2026). Its promise that a transition changes only its own frames is kept,
for movies, in "Transitions leave the screenplay's timing alone".

**Migration**: A YAML episode is rewritten as a Python movie; its
`transition`, `fadeIn` and `fadeOut` are written on the movie's shots.
