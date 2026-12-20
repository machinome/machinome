## ADDED Requirements

### Requirement: Every lit part is lit by one lighting: the viewer's surroundings and the sun

The viewer SHALL light every part drawn in a colour by one lighting and no other: plain surroundings the viewer makes itself, and one sun. The surroundings SHALL be a radiance over every direction, with the model's up direction (+Z) above: the sky above the horizon, darker ground below it, both brighter behind the model (+Y) than in front of it (−Y), the side its default view looks from. The sun SHALL shine from above, in front and to the right, along (1, −1, 2). The lighting SHALL be the same for rigid parts, flexible parts and markings, in every look a part takes: plain, hovered, highlighted with the others kept, dimmed or ghosted, hidden and shown again. It SHALL stay fixed to the model's coordinates whatever view, up direction or field of view a host sets.

A part with no colour SHALL be drawn with the normal-based material, which no light affects, exactly as it would be drawn with no lighting at all.

The surroundings SHALL light the parts and SHALL NOT be drawn: every pixel no part covers SHALL stay as transparent as the host's page lets it be, in the page and in a photograph.

The lighting SHALL be in place before the first picture a mount draws, in every way the viewer draws: a continuous viewer, an on-demand viewer, the export page, the development page and a photograph taken by `machinome snapshot --viewer web` or `machinome viewer capture`. After a lost graphics context is restored, the parts SHALL be lit as before it was lost. Each viewer of a page SHALL have its own surroundings, released when that viewer is disposed or its mount is refused, and disposing one viewer SHALL NOT change what another draws.

#### Scenario: A box seen from the default view

- **WHEN** a box-shaped part in a colour is drawn from the default view, which looks from the front, the right and above
- **THEN** its three faces are lit in three distinct strengths, the top the brightest and the right face brighter than the front face, and none is black

#### Scenario: A box seen from below and behind

- **WHEN** the same part is seen from the left, behind and below
- **THEN** the face that looks down is darker than the faces that look sideways, which see the sky

#### Scenario: Every look and every kind of part

- **WHEN** a document with coloured rigid parts, a coloured flexible part and markings is drawn, and a part is hovered, highlighted with the others kept, dimmed or ghosted, and hidden and shown again
- **THEN** every coloured part and marking, in every look, is lit by the same surroundings and sun, and a part with no colour shows the normal-based material unchanged by any light

#### Scenario: The lighting does not follow the camera

- **WHEN** a host sets another view, another up direction or another field of view
- **THEN** each face of a part keeps the lighting it has from the same side, and only the camera moves

#### Scenario: The first picture is lit

- **WHEN** a document is mounted continuously, mounted on demand and drawn by the host, shown by the export page or the development page, or photographed
- **THEN** the first picture drawn shows its parts lit by the surroundings and the sun, never by the sun alone

#### Scenario: A lost graphics context is restored

- **WHEN** a viewer's graphics context is lost and restored and the viewer draws again
- **THEN** the picture equals the one drawn before the context was lost

#### Scenario: The background stays transparent

- **WHEN** a model is photographed, or drawn by a host whose page shows through the canvas
- **THEN** every pixel no part covers is fully transparent and the surroundings appear nowhere but in how the parts are lit

#### Scenario: Two viewers on one page

- **WHEN** two viewers are mounted on one page and one of them is disposed
- **THEN** each was lit by its own surroundings, the disposed one releases its surroundings with the rest of its graphics resources, and the other's picture is unchanged
