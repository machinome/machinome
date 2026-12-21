## ADDED Requirements

### Requirement: A part with a coat or a sheen is drawn on three.js's physical material

The viewer SHALL draw a part whose look has a coat (a `coat_weight` above 0) or a
sheen (a `sheen_weight` above 0) on three.js's physical material, in the look's
base colour, metalness, roughness and transmission as any part, with three.js's
clear coat at the look's `coat_weight` and `coat_roughness`, and its sheen at
the look's `sheen_weight`, `sheen_roughness` and `sheen_tint`. The sheen's
colour SHALL always be the look's tint, white unless the look says otherwise,
and never three.js's own default. A part whose look has neither SHALL be drawn
on the standard material exactly as before this change, so that a document
publishing no coat and no sheen draws the picture it drew before.

Hovering, highlighting, dimming and ghosting SHALL act on such a part as on any
part, through its colour, emissive colour and opacity, its coat and sheen
staying as its look gives them. A look chosen by state SHALL switch a part
between a look with a coat or a sheen and one without, on the same body. Flexible
parts SHALL be drawn by the same rules; a marking SHALL keep its own plain
colour. The public assembly colour SHALL remain the base colour of the look the
part shows.

#### Scenario: A lacquered panel beside its uncoated twin

- **WHEN** the framework's scratch model's lacquered panel (coat weight 0.5) and
  its uncoated twin are drawn
- **THEN** the lacquered panel's pixels differ from its twin's, on average, by
  more than those of one look drawn at two places do, while the twin is drawn as
  a part without a coat always was

#### Scenario: A cloth's sheen is white by default

- **WHEN** a part whose look has sheen weight 1 and the default tint is drawn
- **THEN** its sheen is drawn white, not black

#### Scenario: A document without a coat or a sheen is unchanged

- **WHEN** the Pobeda car's existing build, a version 14 document, and the
  previous cycle's materials fixture, a version 16 document, are drawn by this
  viewer and by the viewer before this change from the same views
- **THEN** each pair of pictures is equal pixel for pixel

#### Scenario: A lamp switches a coat and a sheen

- **WHEN** the scratch model's lamp is switched on, off and on
- **THEN** its shade gains, loses and regains its coat, and its cushion its
  sheen, on the same bodies, and no other pixel changes

#### Scenario: A highlighted lacquered panel

- **WHEN** a host highlights a lacquered panel and ghosts the others
- **THEN** the panel is drawn in the highlight's emissive colour under its coat,
  and a ghosted coated part at the ghost's opacity

### Requirement: A document of version 17 is read

The viewer SHALL advertise API 36 and document versions 1 to 17. From version 17
on, a look object SHALL have the keys `base_color`, `metallic`, `roughness` and
`transmission_weight`, and besides them exactly one of: no other key; the coat's
`coat_weight` and `coat_roughness`; the sheen's `sheen_weight`,
`sheen_roughness` and `sheen_tint`; or both sets; each number from 0 to 1 and
each colour a six-digit hex colour. Any other set of keys, and any other value,
SHALL be refused by name before rendering. A look object carrying a key of a
coat or a sheen, alone or as a side of a choice, in a document declaring a
version below 17 SHALL be refused by name before rendering. From version 14 on,
the `clocked` payload SHALL identify an event-driven machine, the `program`
payload a mechanistic one, the absence of both a posed one, and both together
SHALL refuse the document. A reader supporting only versions 1 to 16 refuses
version 17 by its version list.

#### Scenario: Version 17 keeps each execution kind

- **WHEN** standard-produced posed, mechanistic and event-driven documents of
  version 17 are mounted
- **THEN** each runs as its own kind

#### Scenario: A coat below version 17 is refused

- **WHEN** a document declaring version 16 carries a look object with
  `coat_weight` and `coat_roughness`
- **THEN** the viewer refuses it before rendering, naming version 17 and the
  node

#### Scenario: A malformed coat or sheen is refused

- **WHEN** a version 17 document carries a look with `coat_weight` and no
  `coat_roughness`, a `sheen_tint` of `white`, or a `coat_roughness` of 2
- **THEN** the viewer refuses it before rendering, naming the node

## MODIFIED Requirements

### Requirement: A document of version 16 is read

The viewer SHALL read document version 16. A look object SHALL have the keys
`base_color`, `metallic`, `roughness` and `transmission_weight`, a six-digit
hex colour and numbers from 0 to 1, and, in a document of version 16, no other
key; a key beside them SHALL be refused by name before rendering unless the
requirement "A document of version 17 is read" admits it. A look object, or a
choice with a look-object side, in a document declaring a version below 16
SHALL be refused by name before rendering. From version 14 on, the `clocked`
payload SHALL identify an event-driven machine, the `program` payload a
mechanistic one, the absence of both a posed one, and both together SHALL
refuse the document. A reader supporting only versions 1 to 15 refuses version
16 by its version list.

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
