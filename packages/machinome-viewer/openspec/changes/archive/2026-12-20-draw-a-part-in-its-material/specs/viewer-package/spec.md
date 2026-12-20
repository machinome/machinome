## ADDED Requirements

### Requirement: A part is drawn in its published look

The viewer SHALL draw each part in the look its document publishes in `color`,
or its nearest ancestor's: the base colour, as an sRGB `#rrggbb`, the
metalness and the roughness of the look, under the one lighting of the
surroundings and the sun. A `#rrggbb` string SHALL be drawn exactly as before
this change, at metalness 0.1 and roughness 0.6, so that a document publishing
no look object draws the picture it drew before.

A part whose look lets light through (`transmission_weight` T above 0) SHALL be
drawn as plain see-through: at an opacity of `1 − 0.9 × T`, a tenth of its own
colour where it lets everything through; after every opaque part, farther
see-through parts before nearer ones; without hiding a see-through part behind
it; showing its front faces only, as every part does; with nothing behind it
tinted. Hovering, highlighting and dimming SHALL act on it as on any part, at
its own opacity, and ghosting SHALL draw it at the lesser of its opacity and
the ghost's. Flexible parts SHALL be drawn by the same rules; a marking SHALL
keep its own opaque colour.

Picking SHALL stay as it was: a press or a hover SHALL name the nearest visible
part under the pointer whatever its look, so a control seen through a pane is
not pressed through it; locating a part on screen SHALL see through ghosted
parts only.

#### Scenario: A seat seen through the windscreen

- **WHEN** the framework's scratch model, a seat behind a pane of glass that
  lets everything through, is drawn from the front
- **THEN** the seat is seen through the pane, its colour faintly veiled by the
  pane's, and a second pane behind the seat is seen through the first

#### Scenario: Chrome and paint

- **WHEN** the scratch model's chromed knob (metallic 1, roughness 0.05) and
  painted seat are drawn
- **THEN** the knob reflects the surroundings as a metal and the seat is drawn
  in its paint's colour and finish

#### Scenario: A document without a material is unchanged

- **WHEN** the Pobeda car's existing build, a version 14 document, is drawn by
  this viewer and by the viewer before this change from the same views
- **THEN** the two pictures are equal pixel for pixel

#### Scenario: A ghosted pane

- **WHEN** a host highlights a part with the others ghosted and one of the
  others is a clear pane
- **THEN** the pane is drawn at an opacity of 0.1 and the highlighted part is
  seen through it

#### Scenario: A control behind glass

- **WHEN** a maker presses where a declared control is seen through a pane
- **THEN** the press names no control, as it names none through any part in
  front; with the pane hidden the same press names the control

### Requirement: A look chosen by state follows the standing pose

The viewer SHALL accept, from version 16 on, a node colour choice `{when, on,
off}` whose `on` and `off` are each a `#rrggbb` string or a look object, select
`off` for a finite zero and `on` for a finite non-zero, and show the chosen look
on the same body at every pose, from the same standing scope as placement,
through ordinary controls, reset, restore and replay, with the admission and
overlay rules a colour choice has. A look switched between see-through and
opaque SHALL be drawn as each look is. The public assembly colour SHALL remain a
string or `null`: the base colour of the look the part shows.

#### Scenario: A lamp's lens lit and dark

- **WHEN** the scratch model's lamp is switched off, on and off
- **THEN** its lens is see-through, opaque in its lit colour and see-through,
  on the same body, and `assembly().color` reads the base colour of each look

### Requirement: A document of version 16 is read

The viewer SHALL advertise API 34 and document versions 1 to 16. A look object
SHALL have exactly the keys `base_color`, `metallic`, `roughness` and
`transmission_weight`, a six-digit hex colour and numbers from 0 to 1, and any
other SHALL be refused by name before rendering. A look object, or a choice with
a look-object side, in a document declaring a version below 16 SHALL be refused
by name before rendering. From version 14 on, the `clocked` payload SHALL
identify an event-driven machine, the `program` payload a mechanistic one, the
absence of both a posed one, and both together SHALL refuse the document. A
reader supporting only versions 1 to 15 refuses version 16 by its version list.

#### Scenario: Version 16 keeps each execution kind

- **WHEN** standard-produced posed, mechanistic and event-driven documents of
  version 16 are mounted
- **THEN** each runs as its own kind

#### Scenario: A look below version 16 is refused

- **WHEN** a document declaring version 15 carries a look object
- **THEN** the viewer refuses it before rendering, naming the version and the
  node

#### Scenario: A malformed look is refused

- **WHEN** a version 16 document carries a look with `metallic` 2, a colour
  `#5c7b8940` or a fifth key
- **THEN** the viewer refuses it before rendering, naming the node

## MODIFIED Requirements

### Requirement: Colour is inherited and falls back to a normal material

The viewer SHALL draw a node in its own look or, when it publishes none, in
its nearest ancestor's look, whole — colour, finish and what it lets through —
and SHALL use the framework's normal-based material when no look is
available.

#### Scenario: A part inherits its assembly's colour

- **WHEN** a node has no colour and an ancestor does
- **THEN** the part renders in the ancestor's colour

#### Scenario: A part inherits its assembly's look

- **WHEN** a node publishes no look and an ancestor publishes a look object
- **THEN** the part renders in that look, see-through if it lets light through

#### Scenario: A colourless assembly

- **WHEN** no node declares a colour
- **THEN** every model renders with the normal-based material

#### Scenario: A marking keeps its own colour on a colourless part

- **WHEN** a node that inherits no colour carries a marking that declares one
- **THEN** the part renders with the normal-based material and the marking
  renders in its own declared colour, and no colour of the part's is applied
  to it
