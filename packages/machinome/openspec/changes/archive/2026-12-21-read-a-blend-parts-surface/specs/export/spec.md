## ADDED Requirements

### Requirement: A document that publishes a coat or a sheen declares version 17

A look object (`materials` capability) whose look has a coat, a coat weight
above 0, SHALL carry `coat_weight` and `coat_roughness` beside its four keys,
and one whose look has a sheen, a sheen weight above 0, SHALL carry
`sheen_weight`, `sheen_roughness` and `sheen_tint`, each number from 0 to 1 and
the tint a `#rrggbb` string. A look with a coat weight of 0 SHALL carry no coat
key, and one with a sheen weight of 0 no sheen key, whatever its other coat or
sheen parameters. A look with a coat or a sheen SHALL NOT be published as a
`#rrggbb` string. The keys SHALL be written in the order `base_color`,
`metallic`, `roughness`, `transmission_weight`, `coat_weight`,
`coat_roughness`, `sheen_weight`, `sheen_roughness`, `sheen_tint`.

A document SHALL declare version 17 when any node's `color` is a look object
carrying `coat_weight` or `sheen_weight`, or a choice with such a side, read off
the document as the other content gates are. This gate SHALL dominate the look
gate (16), the conditional gate (15), the colour gate (14) and every earlier
step of the ladder; the execution kind SHALL still be identified by the
`clocked` or `program` payload, the absence of both identifying a posed
document and both together forbidden. A document with no coat and no sheen
SHALL keep the version and the bytes it had before this change. A consumer
unable to read version 17 SHALL refuse it before rendering. Every producer —
build, export and snapshot — SHALL publish the same forms.

#### Scenario: A lacquered panel

- **WHEN** a posed model with a part whose surface is
  `SurfaceMaterial('lacquered paint', base_color='#5288a4', metallic=0.15,
  roughness=0.27, coat_weight=0.5)` is built
- **THEN** that part's `color` is `{"base_color": "#5288a4", "metallic": 0.15,
  "roughness": 0.27, "transmission_weight": 0.0, "coat_weight": 0.5,
  "coat_roughness": 0.03}` and the document declares version 17

#### Scenario: A cloth with a sheen

- **WHEN** a part's surface has sheen weight 1 and nothing else beyond the four
- **THEN** its look object carries `sheen_weight`, `sheen_roughness` and
  `sheen_tint` and no coat key, and the document declares 17

#### Scenario: A roughness without a coat is not published

- **WHEN** a part's surface sets `coat_roughness=0.2` and leaves `coat_weight`
  at 0
- **THEN** its look is published as it would be without the coat roughness,
  and the document does not declare 17

#### Scenario: A coat on one side of a choice

- **WHEN** a part's `color` is `when(switch > 0.5, LACQUER, MATT)`, only
  `LACQUER` coated
- **THEN** the document declares 17

#### Scenario: Version 17 keeps each execution kind

- **WHEN** posed, running and clocked roots each publish a coated look, one of
  them also a conditional
- **THEN** each declares version 17 and carries exactly its own payload

#### Scenario: Documents without a coat or a sheen do not move

- **WHEN** the producer fixtures of `tests/color_project`, `tests/when_project`
  and `tests/materials_project`, and the catalogue models of
  `engines-reconstruction`, `printing-presses-reconstruction` and `enigma-i`,
  are published
- **THEN** their versions and bytes are those published before this change

## MODIFIED Requirements

### Requirement: A document that publishes a look declares version 16

A node's `color` SHALL carry the node's own look (`materials` capability) in
one of four forms:

- `null`, when it has none;
- a `#rrggbb` string, when its look equals a plain colour — metallic 0.1,
  roughness 0.6, transmission 0, and neither a coat nor a sheen — however it
  was declared: a colour string is published as written, as before this
  change, and any other look as its lower-case hex;
- the look object `{"base_color": "#rrggbb", "metallic": m, "roughness": r,
  "transmission_weight": t}`, each number from 0 to 1, for every other look,
  carrying exactly these four keys when the look has neither a coat nor a
  sheen, and otherwise the keys of a coat or a sheen as well, under the version
  17 requirement;
- the choice `{"when": C, "on": A, "off": B}`, for a look chosen by state, `C`
  published as the two-colour choice publishes its condition, in the same scope
  and through the same shared bindings as placement, and `A`, chosen where `C`
  is not zero, and `B` each a `#rrggbb` string or a look object.

A document SHALL declare version 16 when any node's `color` is a look object or
a choice with a look-object side and no look object carries a coat or a sheen,
read off the document as the other content gates are. This gate SHALL dominate
the conditional gate (15), the colour gate (14) and every earlier step of the
ladder, and SHALL be dominated by the coat and sheen gate (17); the execution
kind SHALL still be identified by the `clocked` or `program` payload, the
absence of both identifying a posed document and both together forbidden. A
document whose looks are all plain colours, chosen or not, SHALL keep the
version and the bytes it had before looks existed. A consumer unable to read
version 16 SHALL refuse it before rendering. Every producer — build, export and
snapshot — SHALL publish the same forms; a numeric snapshot SHALL publish the
look its state chose.

#### Scenario: A pane of glass

- **WHEN** a posed model with a part declaring only `material = GLASS` is built
- **THEN** that part's `color` is the look object of the glass, with exactly its
  four keys, and the document declares version 16 with neither `program` nor
  `clocked`

#### Scenario: Paint over steel stays a colour

- **WHEN** a part declares `material = STEEL` and `color = Color('#5288a4')`
- **THEN** its `color` is the string `#5288a4`

#### Scenario: A lens chosen between lit and clear

- **WHEN** a lens's `color` is `when(switch > 0.5, Color('#ffe684'), CLEAR)` over
  `material = GLASS`, `CLEAR` letting everything through
- **THEN** its `color` is `{when, on, off}` with `on` the string `#ffe684` and
  `off` a look object whose transmission is 1, and the document declares 16

#### Scenario: Version 16 keeps each execution kind

- **WHEN** posed, running and clocked roots each publish a look object without
  a coat or a sheen, one of them also a conditional
- **THEN** each declares version 16 and carries exactly its own payload

#### Scenario: Documents without a material do not move

- **WHEN** the producer fixtures of `tests/color_project` and
  `tests/when_project`, and the catalogue models of `engines-reconstruction`,
  `printing-presses-reconstruction` and `enigma-i`, are published
- **THEN** their versions and bytes are those published before looks existed
