# materials Specification

## Purpose
A part's material and surface: what a part is made of and what covers it,
declared on its class, the look it shows, a look chosen by state, and what
the document and OpenSCAD carry of it. Created by the change
`make-a-part-of-a-material`, whose originating project is the Pobeda car's
glazing.
## Requirements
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

### Requirement: The old import path keeps working and warns

`machinome.production.material.Material` SHALL be the same class as
`machinome.material.Material`. Reading it there SHALL warn with a
`FutureWarning`, at the line that reads it, saying that the path is deprecated
and will be removed and to import `Material` from `machinome.material`. It
SHALL warn once for each line that reads it, however often that line runs. The
framework itself SHALL NOT read the old path.

#### Scenario: A production profile written before the move

- **WHEN** a module writes `from machinome.production.material import Material`
  and declares `Printed(Material('polymer', density_kg_m3=1000))`
- **THEN** one `FutureWarning` names that import line, the material is an
  instance of `machinome.material.Material`, and the production gives the bill
  of materials and the mass it gave before the move

### Requirement: A node declares its material and its surface by their type

A node class SHALL have as its material the one `Material` and as its surface
the one `SurfaceMaterial` that ordinary attribute lookup on the class finds,
under whatever names the project gives them: in its own body, in its bases'
and in a plain mixin's, each attribute name counted at the first class of the
method resolution order that holds it. A subclass assigning another material
or surface to the name its base declared it under SHALL replace it, and one
assigning `None` or any other value SHALL remove it. The same object MAY be
declared by any number of classes. A `SurfaceMaterial` under `color` SHALL be
the node's surface. A material held inside another value is not a declaration.

A node's material and surface SHALL be no part of its identity: declaring,
changing or removing one SHALL NOT change a part's artifact key, its model
path or its geometry.

A `Material` or a `SurfaceMaterial` assigned on a node instance under any name
but `color` SHALL be refused by name when the node is presented or published,
saying that a material is declared in the class body.

#### Scenario: A pane of glass

- **WHEN** a part class writes `material = GLASS` with `GLASS` a `Material`
- **THEN** the part's material is `GLASS`

#### Scenario: A subclass replaces its base's material

- **WHEN** `Panel` writes `material = STEEL` and `Pane(Panel)` writes
  `material = GLASS`
- **THEN** a `Pane`'s material is `GLASS` and a `Panel`'s is `STEEL`

#### Scenario: A mixin's surface

- **WHEN** a plain mixin that is not a node writes `finish = CHROME` and a part
  class inherits it
- **THEN** the part's surface is `CHROME`

#### Scenario: One constant on many classes

- **WHEN** two unrelated part classes each write `material = GLASS` with one
  `GLASS`
- **THEN** both are glass and neither is refused

#### Scenario: A material changes no geometry

- **WHEN** a leaf is published before and after its class gains
  `material = GLASS`
- **THEN** its model path and its artifact are the same

#### Scenario: A material on an instance

- **WHEN** a part's `__init__` writes `self.material = GLASS`
- **THEN** publishing it is refused, naming the attribute and saying a material
  is declared in the class body

### Requirement: Two of one kind, and a colour beside a surface, are refused

A node class that sees two `Material`s under different names, or two
`SurfaceMaterial`s under different names, `color` included, SHALL be refused
with `TypeError` when the class is defined, naming both where they are
declared and saying that a node has one of each, and that an inherited one is
replaced by assigning to the name it is inherited under. A `Material` under
`color` SHALL be refused with `TypeError`, when the class that writes it is
defined or at the line that assigns it to an instance, saying that `color`
names the surface and the material is declared under another name.

A node class that declares a `SurfaceMaterial` under a name other than `color`
and sees under `color` anything but `None` — a string, a property, a choice —
SHALL be refused with `TypeError` when the class is defined, naming both: two
surfaces on one part are a conflict. A non-`None` value assigned to `color` on
an instance of such a class SHALL be refused with `TypeError` at the
assignment. A colour that a framework node type supplies by itself, as the STEP
node's colour read from its file, SHALL NOT count: a declared surface replaces
it.

#### Scenario: Two materials

- **WHEN** a part class inherits `material = STEEL` and writes
  `glass = GLASS`
- **THEN** defining it raises `TypeError` naming both and saying to assign the
  new material to `material`

#### Scenario: A colour and a surface

- **WHEN** a part class writes `surface = PAINT` and inherits
  `color = '#5288a4'`, or has a `color` property
- **THEN** defining it raises `TypeError` naming both

#### Scenario: A colour assigned beside a declared surface

- **WHEN** a part class writes `surface = PAINT` and its `__init__` writes
  `self.color = Color('#ff0000')`
- **THEN** the assignment raises `TypeError`

#### Scenario: A material under color

- **WHEN** a part class writes `color = GLASS` with `GLASS` a `Material`
- **THEN** defining it raises `TypeError` saying to declare it under another
  name

#### Scenario: A STEP part takes a surface

- **WHEN** a `StepNode` subclass whose file gives its product a colour writes
  `surface = PAINT`
- **THEN** it is accepted and its surface is `PAINT`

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

### Requirement: A colour written as a string is deprecated

A string under a node's `color` SHALL keep working and SHALL mean
`Color(string)`: the same look and the same published bytes as before this
change. A string that is not six hexadecimal digits after `#` SHALL be refused
with `ValueError` where it is written: when the class that writes it is
defined, when it is assigned to an instance, or when a computed `color` returns
it.

A colour string SHALL warn with a `FutureWarning`, saying that it is
deprecated and will be removed and to write `Color('<value>')` from
`machinome.material`, once for each place it is written and never once for
each node built: once for each node class whose body, or a plain mixin's body
it takes, writes it, at its class statement; once for each line that assigns
it to a node; once for each line that calls `when` over two strings; and once
for each getter of a computed `color` that returns one. A colour a framework
node type supplies by itself SHALL NOT warn. `color_when` SHALL give its own
warning and none for the strings given to it; a string it returns, under a
condition that is a plain number, is a colour string like any other where it
is then assigned to a node or returned by a getter. A marking's colour SHALL stay a `#RRGGBB` string and
SHALL NOT warn.

#### Scenario: Fifty panels built through one line

- **WHEN** fifty part instances are built through an `__init__` whose line
  writes `self.color = color` with a colour string
- **THEN** one `FutureWarning` names that line, under any warning filter

#### Scenario: A class body

- **WHEN** a part class writes `color = '#5b6770'`
- **THEN** one `FutureWarning` names its class statement, and its published
  colour is `#5b6770` as before

#### Scenario: A malformed string

- **WHEN** a part class writes `color = '#5c7b8940'`
- **THEN** defining it raises `ValueError` naming the colour

#### Scenario: A STEP part's own colour

- **WHEN** a `StepNode` takes its colour from its file
- **THEN** nothing warns

### Requirement: A part's look is chosen by state with when

`machinome.math.when(condition, something, otherwise)` over two
`SurfaceMaterial`s, `Color` included, SHALL return the chosen one for a
plain-number condition, and for a symbolic one a choice that a node's `color`
accepts and that follows the standing state as a colour choice does, the same
body and the same identity. A choice whose side is itself a choice by a
symbolic condition SHALL be refused with `TypeError`. Over two `Material`s it
SHALL return the chosen one for a plain-number condition and SHALL refuse a
symbolic one with `TypeError`, saying that a part's material does not change
with its state and its surface is chosen under `color`. A `Material` with a
`SurfaceMaterial`, and a string with a `SurfaceMaterial`, SHALL be refused with
`TypeError` whatever the condition.

#### Scenario: A lamp's lens

- **WHEN** a lens with `material = GLASS` has a `color` property returning
  `when(self.switch > 0.5, Color('#ffe684'), CLEAR)`, `CLEAR` a
  `SurfaceMaterial` with transmission 1, and is posed off, on and off
- **THEN** it is see-through, opaque `#ffe684`, and see-through, with the same
  body

#### Scenario: A material is not chosen by state

- **WHEN** `when(lever > 0.5, GLASS, STEEL)` is called with a symbolic `lever`
- **THEN** it raises `TypeError`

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

