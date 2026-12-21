## MODIFIED Requirements

### Requirement: A material, a surface and a colour are made in machinome.material

`machinome.material` SHALL define three classes:

- `Material(name, *, density_kg_m3=None, base_color='#e7e7e7', metallic=0.0,
  roughness=0.5, transmission_weight=0.0)`, the mass of a part;
- `SurfaceMaterial(name, *, base_color='#e7e7e7', metallic=0.0, roughness=0.5,
  transmission_weight=0.0, coat_weight=0.0, coat_roughness=0.03,
  sheen_weight=0.0, sheen_roughness=0.5, sheen_tint='#ffffff')`, a coating on
  it, a different kind with no density;
- `Color(hex_code, /)`, a `SurfaceMaterial` whose name and base colour are the
  given colour, at metallic 0.1, roughness 0.6 and transmission 0, its coat and
  sheen parameters at their defaults.

The four look parameters SHALL have the names, meanings, ranges and defaults
of the base inputs of Blender's Principled BSDF: `base_color` an sRGB
`#RRGGBB` colour, as Blender writes a colour in hex, which with transmission is
the tint of the light passing through; `metallic`, `roughness` and
`transmission_weight` numbers from 0 to 1. The five further parameters of a
`SurfaceMaterial` SHALL have the names, meanings, ranges and defaults of the
Principled BSDF's coat and sheen inputs in Blender 4.0: `coat_weight` (0 to 1,
default 0) and `coat_roughness` (0 to 1, default 0.03), a clear glossy layer
over the surface; `sheen_weight` (0 to 1, default 0), `sheen_roughness` (0 to
1, default 0.5) and `sheen_tint` (an sRGB `#RRGGBB` colour, default
`#ffffff`), a soft rim of light. A `Material` SHALL NOT take them. `name` and
`density_kg_m3` SHALL keep the meaning and the checks they had in
`machinome.production.material`.

Each parameter SHALL be checked where the object is made, and a value outside
its form SHALL be refused with `ValueError` naming the class, the parameter and
the value: a name that is not non-empty text, a density that is not finite and
positive, a colour that is not six hexadecimal digits after `#`, and a number
that is a `bool`, is not finite, or lies outside 0 to 1. A colour SHALL be kept
in lower case. Two objects SHALL be equal, and hash alike, when they are of one
class and every parameter is equal. A `Material` SHALL NOT be a
`SurfaceMaterial`, nor a `SurfaceMaterial` a `Material`.

#### Scenario: Blender's defaults

- **WHEN** `Material('polymer')` and `SurfaceMaterial('primer')` are made
- **THEN** each has base colour `#e7e7e7`, metallic 0, roughness 0.5 and
  transmission 0, Blender's defaults, and the material has no density
- **AND** the surface has coat weight 0, coat roughness 0.03, sheen weight 0,
  sheen roughness 0.5 and sheen tint `#ffffff`

#### Scenario: Glass

- **WHEN** `Material('glass', base_color='#EEF3F2', transmission_weight=1)` is
  made
- **THEN** its base colour reads `#eef3f2` and it lets everything through

#### Scenario: A lacquered paint

- **WHEN** `SurfaceMaterial('lacquered paint', base_color='#5288a4',
  metallic=0.15, roughness=0.27, coat_weight=0.5)` is made
- **THEN** its coat weight is 0.5 and its coat roughness 0.03

#### Scenario: A malformed colour is refused where it is made

- **WHEN** `Material('glass', base_color='#5c7b8940')`, `Color('red')` or
  `SurfaceMaterial('cloth', sheen_tint='white')` is made
- **THEN** it raises `ValueError` naming the colour

#### Scenario: A number out of range

- **WHEN** a material is made with `metallic=2`, `roughness=float('nan')` or
  `transmission_weight=True`, or a surface with `coat_weight=1.5` or
  `sheen_roughness=-0.1`
- **THEN** it raises `ValueError` naming the parameter and the value

#### Scenario: A material has no coat

- **WHEN** `Material('steel', coat_weight=0.5)` is made
- **THEN** it raises `TypeError`

#### Scenario: A colour is a surface

- **WHEN** `Color('#5288a4')` is made
- **THEN** it is a `SurfaceMaterial` and not a `Material`, its base colour is
  `#5288a4`, its metallic 0.1 and its roughness 0.6, its coat weight and sheen
  weight 0, and it does not equal a `SurfaceMaterial` made with the same values

#### Scenario: Two materials that differ only in look

- **WHEN** `Material('steel')` and `Material('steel', metallic=1)` are compared,
  or `SurfaceMaterial('paint')` and `SurfaceMaterial('paint', coat_weight=0.5)`
- **THEN** they are not equal

### Requirement: A part shows its surface over its material

A node's own look SHALL be computed from its own material M and surface S:

- neither: no look;
- M only: M's base colour, metallic, roughness and transmission, with no coat
  and no sheen;
- S only: S's, its coat and sheen included;
- both: the base colour of S lying over M, each counted by what it shows,
  `((1 − t_S)·S + t_S·(1 − t_M)·M) / ((1 − t_S) + t_S·(1 − t_M))`, mixed in
  linear light and written back as the nearest `#rrggbb`, and M's where both
  let everything through; S's metallic, roughness, coat and sheen; and the
  transmission `t_S × t_M`, the product of what each lets through.

A string under `color` SHALL count as `Color(string)`. A node with no look of
its own SHALL show the look of the nearest node above it that has one, whole,
as a colour is inherited; a node with no look and none above it SHALL be drawn
colourless, as today. The same look SHALL be what the document carries and
what OpenSCAD draws.

#### Scenario: Paint over steel

- **WHEN** a part has `material = STEEL` and `surface = PAINT`
- **THEN** its look is `PAINT`'s, with no transmission

#### Scenario: Lacquer over steel

- **WHEN** a part has `material = STEEL` and `surface = LACQUER`, a surface with
  coat weight 0.5
- **THEN** its look has `LACQUER`'s colour and finish, its coat included

#### Scenario: Glass alone

- **WHEN** a part has only `material = GLASS`, its transmission 1
- **THEN** its look is the glass's and lets everything through, with no coat
  and no sheen

#### Scenario: Window film on glass

- **WHEN** a pane has `material = GLASS` (transmission 1) and `surface = FILM`
  (transmission 0.3)
- **THEN** it lets through 0.3, and its base colour and its finish are the
  film's

#### Scenario: Window film on steel

- **WHEN** a part has an opaque `material = STEEL` and `surface = FILM`
  (transmission 0.3)
- **THEN** it lets nothing through, and its base colour is 0.7 of the film's
  and 0.3 of the steel's in linear light

#### Scenario: Window film on a half-clear material

- **WHEN** a part has a material of transmission 0.5 and `surface = FILM`
  (transmission 0.3)
- **THEN** it lets through 0.15, and its base colour is 0.7 of the film's and
  0.15 of the material's, over their sum 0.85, in linear light

#### Scenario: A colour on glass

- **WHEN** a pane has `material = GLASS` and `color = Color('#5c7b89')`
- **THEN** its look is that colour's, opaque

#### Scenario: An assembly's look reaches an undeclared part, not a glazed one

- **WHEN** an assembly declares `surface = PAINT` over one child that declares
  nothing and one that declares `material = GLASS`
- **THEN** the first shows the paint and the second the glass

#### Scenario: A lacquered panel chosen by state

- **WHEN** a part's `color` is `when(switch > 0.5, LACQUER, MATT)`, `MATT` the
  same colour with no coat
- **THEN** its look is chosen between the two, the coat on one side only

### Requirement: OpenSCAD draws a look's colour and what passes through, and nothing else

The OpenSCAD presentation of a node SHALL colour it with its look's base colour
and an alpha of `1 − 0.9 × transmission`, the opacity the browser viewer draws.
A look's metallic, roughness, coat and sheen have no counterpart in OpenSCAD
and SHALL NOT be written: the text of a look with a coat or a sheen SHALL be
the text of the same look without them. A look chosen by state SHALL write each
channel and the alpha as the conditional over the two sides, except a choice
between two looks whose finish is a plain colour's (metallic 0.1, roughness 0.6,
transmission 0, whatever their coat and sheen), whose text SHALL be the text a
choice between those two colours had before this change. A node whose look is a
plain colour SHALL write the text it wrote before this change.

#### Scenario: A pane in OpenSCAD

- **WHEN** a pane with only `material = GLASS` (transmission 1) is written to
  SCAD
- **THEN** it is coloured with the glass's base colour at alpha 0.1, and no
  metalness or roughness appears

#### Scenario: A coloured part's SCAD is unchanged

- **WHEN** a part whose colour is a string or a `Color` is written to SCAD
- **THEN** the text is the text written before this change

#### Scenario: A coat and a sheen are not written

- **WHEN** a part with a lacquered surface, a part with a sheened one, and a
  part choosing by state between two coloured surfaces with coats are written
  to SCAD
- **THEN** each text is the text of the same part with the coats and sheens
  taken off
