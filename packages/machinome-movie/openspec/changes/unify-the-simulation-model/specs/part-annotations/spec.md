## MODIFIED Requirements

### Requirement: An arrow or label follows its target

The author SHALL add timed `arrow` and `label` marks to a view: `arrow` and
`label` actions on a view element the shot places, lasting from their cue's
`at` to its `until`. An arrow is aimed at one part (a production layer name
or one assembly path) or one world point, a label at one part. Each mark
belongs to its view. While a mark is active, every frame SHALL draw it at
the target's on-screen position for that frame's model pose and that view's
camera: an arrow runs from text fixed at an authored `place` to a tip on the
target; a label's text sits at an authored `offset` from the target.
`place` and `offset` SHALL be fractions of the view element's box, wherever
the set puts it. Marks MUST be drawn over their view and MUST NOT change the
model, the camera or the visibility of any part.

#### Scenario: Point at a moving pawl
- **WHEN** a shot of the pawls adds an arrow from the words "Pulls one
  tooth" to the driving pawl for the downstroke
- **THEN** on every frame of that interval the arrow's tip lies on the driving
  pawl's on-screen bounds, moving as the pawl moves, and the words stay where the
  author placed them.

#### Scenario: Name a rope beside it
- **WHEN** the author labels a rope "Rope 1" with a small offset
- **THEN** the label travels with the rope's on-screen position through the cue.

#### Scenario: Annotation ends on time
- **WHEN** video time reaches its cue's `until`, or the shot cuts
- **THEN** the mark is gone from that frame.

#### Scenario: An arrow on a view in the split
- **WHEN** a shot of *Cut and Advance* places `mill` in `LeonardoSplit`'s
  `right` and an arrow on `mill` has `place: [0.1, 0.2]`
- **THEN** the arrow's words sit a tenth of the way across and a fifth of the
  way down the right-hand view's box, not the frame's.

### Requirement: Annotated frames are reproducible

An annotated frame MUST depend only on its video time and the resolved
document. Seeking away and back, or resuming an interrupted render, SHALL
yield identical pixels.

#### Scenario: Revisit an annotated instant
- **WHEN** preview poses an annotated instant, poses another instant, and
  returns
- **THEN** the arrow, its text and the model pixels match the first capture.

### Requirement: Invalid annotations are refused before rendering

`check`, `preview` and `render` MUST refuse a mark action, naming the
chapter, the shot, the view and the action: an arrow with both or neither of
a part and a point, or without a `place`; a label without text; a part the
export does not contain or the view hides; and a mark on an element that is
not a view.

#### Scenario: Misspelled part
- **WHEN** an arrow names `[Feed mechanism, Drving pawl]`
- **THEN** `check` fails and names the missing path before any frame is rendered.

#### Scenario: Arrow at a hidden part
- **WHEN** a view hides the `feed` layer and an arrow on it points at the
  driving pawl
- **THEN** `check` refuses the contradiction instead of drawing an arrow at nothing.

### Requirement: A ring singles out a part without words

The author SHALL be able to add a `ring` action on a view, aimed at a part
(a production layer name or one assembly path), with an optional `padding`
in widths of the view element's box. While it is active, every frame SHALL
draw a ring in the accent colour that encloses the part's whole on-screen
rectangle, grown by the padding, following the part as it moves and as the
camera moves. A layer holding several parts SHALL be ringed as one. A ring
MUST carry no words and MUST NOT change the model, the camera or the
visibility of any part.

#### Scenario: Ring the pawl the caption is about
- **WHEN** a shot of the pawls rings the driving pawl while the caption says
  "Pull · advance one tooth" and the holding pawl while it says "Return ·
  hold that progress"
- **THEN** on every frame of each interval a ring encloses that pawl's on-screen
  bounds, moving with it, and the audience can tell which pawl each caption
  means without an added word.

#### Scenario: Ring a rope section while the camera moves
- **WHEN** a shot rings the large-radius rope reserve and then the central
  small-radius take-up while its view moves from `rope-wide` to `reduction`
- **THEN** each ring stays around its section throughout the move.

### Requirement: A callout is an arrow with words

Words with a leader to the part they name SHALL be written as an `arrow`
with `text`; there MUST NOT be a second action for the same mark.

#### Scenario: Looking for a callout
- **WHEN** a cue's action on a view is `callout`
- **THEN** `check` refuses it as an action a view does not have, and the
  documentation shows the arrow with text as the callout.

### Requirement: Marks arrive and leave on the campaign's curves

Every mark action (`arrow`, `label` or `ring`) SHALL accept an optional
`enter`, a `fade` or a stroke `draw`-on, and an optional `leave`, a `fade`,
each with a duration and an optional easing name from the five (default
`smooth`). An entrance SHALL occupy the first part of the cue and an exit
its last part, so the mark is gone at its cue's `until`. A fade SHALL change
only the mark's opacity; a draw-on SHALL reveal a ring's stroke around the
ring from its top, clockwise, and an arrow's stroke from its words to its
tip, the words shown from the start. At the entrance's first frame nothing
of a faded mark, and none of a drawn stroke, SHALL be visible. An entrance
or exit MUST NOT change where the mark is: from the entrance's end when that
instant is inside the cue, and at the exit's start, the mark SHALL be drawn
exactly as it is without one. The mark SHALL keep following its part
throughout.

#### Scenario: One ring leaves as the next is drawn
- **WHEN** a shot of the pawls gives the driving pawl's ring
  `"enter": {"kind": "draw", "duration": 0.8}` and
  `"leave": {"kind": "fade", "duration": 0.4}`, and the holding pawl's ring
  `"enter": {"kind": "draw", "duration": 0.8}` from 5.366 s
- **THEN** the first ring draws itself round the pawl in its first 0.8 s, fades
  away in the 0.4 s before 5.366 s, and the second ring begins drawing at 5.366 s.

#### Scenario: An arrow draws itself to the pawl
- **WHEN** a shot naming the pawls gives its arrow, from 0.2 s,
  `"enter": {"kind": "draw", "duration": 0.8, "ease": "out"}` and its label,
  from 1.9 s, `"enter": {"kind": "fade", "duration": 0.5}`
- **THEN** the words "Driving pawl" are there from 0.2 s and the arrow grows from
  them to the pawl, arriving at rest at 1.0 s; the label fades in from nothing
  between 1.9 s and 2.4 s instead of appearing in one frame.

#### Scenario: A mark into a transition
- **WHEN** a cue that runs to its shot's end has a `leave` and the next shot
  enters by a transition
- **THEN** the mark has left by the shot's end and does not reappear in the
  outgoing picture during the transition; a cue without `leave` stays, as
  transitions already continue it.

### Requirement: Marks with entrances are reproducible

A frame with a mark entering or leaving MUST depend only on its video time
and the resolved document. Seeking away and back, or resuming an interrupted
render, SHALL yield identical pixels.

#### Scenario: Revisit a half-drawn ring
- **WHEN** preview poses an instant in the middle of a ring's draw-on, poses
  another instant, and returns
- **THEN** the pixels match the first capture exactly.

### Requirement: Invalid rings and entrances are refused

`check`, `preview` and `render` MUST refuse a `ring`, `label` or `arrow`
action, naming the chapter, the shot, the view and the action: a ring aimed
at a world point, or given text, a place or an offset; a padding outside
`[0, 0.25]` or on an arrow or a label; an unknown entrance or exit field or
kind; an easing name outside the five; a draw-on on a label; and an entrance
or exit shorter than two frames or longer than its cue. A ring on a part the
view hides MUST be refused as an arrow's target is. An entrance and an exit
may together exceed a short cue: the mark's opacity is then the lesser of
the two.

#### Scenario: A draw-on on a label
- **WHEN** a label's action says `"enter": {"kind": "draw", "duration": 0.5}`
- **THEN** `check` refuses it, naming the chapter, the shot, the action,
  `enter.kind`, `draw` and `label`, and saying that only a ring or an arrow
  is drawn on.

#### Scenario: Entrance and exit longer than a short cue
- **WHEN** a 1.2-second ring has an entrance of 0.8 s and an exit of 0.6 s
- **THEN** it is accepted, and on each frame where both apply the ring is
  drawn at the lesser of their two opacities.

## REMOVED Requirements

### Requirement: Older episodes and older viewers are handled explicitly

**Reason**: It held YAML episodes of format `machinome-video-draft/0.2` to
any Viewer API from 21, required format `0.3` for annotations, and required
Viewer API 28 for an episode's annotations and a movie's marks. The YAML
form of a film is removed (ruling 3 of 21 December 2026), and every film
needs the Viewer API a film on a take requires, which is later than 28; the
stage refuses an older viewer by name (`react-stage`, "A view on a take is
posed by restoring its bank").

**Migration**: A movie with marks needs nothing more. A YAML episode is
rewritten as a Python movie, its annotations becoming `arrow`, `label` and
`ring` actions on its view.

### Requirement: Older episodes and plain 0.4 marks are unchanged

**Reason**: It promised the marks of YAML episodes in formats 0.2 and 0.3
unchanged, and a 0.4 annotation without `padding`, `enter` or `leave` drawn
as in 0.3. The YAML form of a film is removed (ruling 3 of 21 December
2026).

**Migration**: A YAML episode is rewritten as a Python movie; its marks are
drawn by the rules above.
