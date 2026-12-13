# bent-sheet-parts Specification

## Purpose
TBD - created by archiving change bend-a-sheet. Update Purpose after archive.
## Requirements
### Requirement: A bent sheet is authored as the folded part

The system SHALL provide `Build123dBentSheetNode`, defined in
`machinome.node.build123d`, a leaf whose part is folded from sheet stock and
is authored as the folded part with build123d's sheet-metal operations. Its
author SHALL write `render()`, returning either the `BuildSheet` builder the
sheet was folded in, or the folded sheet as a build123d `Shell`.

From what `render()` returns the node SHALL derive both of the part's forms,
with one thickness, one K-factor and one reference surface:

- its solid, the sheet thickened by build123d, which is the node's B-rep
  geometry and is written as its `.brep` and `.stl` like every B-rep leaf's;
- its flat, the sheet unfolded by build123d, written as one DXF file beside
  them.

The bend radius SHALL be each fold's own, as the author states it to
build123d's folding operations; the node SHALL declare nothing about it, and
one part MAY hold folds of different radii. The system SHALL NOT fold or
unfold a sheet by any method of its own.

The node SHALL be a B-rep leaf, its `brep` true without rendering, and a
type of its own: it SHALL NOT be an instance of `Build123dNode` or
`Build123dSheetNode`, nor they of it. It SHALL need no OpenSCAD, and SHALL
fuse on the B-rep engine with the other B-rep leaves.

#### Scenario: The hood in Builder mode

- **WHEN** a bent sheet's `render()` folds a 251 × 199 mm plate of 1 mm stock
  with an 83 × 76.5 mm opening, flanging its four outer edges 12.5 mm down
  at 90° with an inside radius of 1 mm, inside a `BuildSheet` builder, and
  returns the builder
- **THEN** its solid is one valid solid of 253 × 201 × 12.5 mm, and its flat
  is 274.71 × 222.71 mm with four bends of 90° and inside radius 1 mm, all
  folding away from the viewer

#### Scenario: The hood in Algebra mode

- **WHEN** the same part is folded with build123d's algebra operations, the
  class declares one `SheetMetalParameters` of 1 mm thickness, passed to its
  `flange` call, and `render()` returns the folded `Shell`
- **THEN** the solid and the flat are those of the Builder mode, the solid's
  volume equal to it

#### Scenario: The K-factor reaches the flat and not the solid

- **WHEN** the hood is folded with a K-factor of 0.3, in either mode
- **THEN** its solid is the one folded at 0.5 and its flat is
  274.08 × 222.08 mm

#### Scenario: Each fold keeps its own radius

- **WHEN** a plate is flanged at one end with an inside radius of 1 mm and at
  the other with 4 mm
- **THEN** the flat reports one bend of each radius

#### Scenario: The reference surface places the solid

- **WHEN** one flanged plate drawn at z = 0 is folded with the reference
  surface `INSIDE` and with `OUTSIDE`, of thickness t
- **THEN** the first solid begins at z = −t and the second at z = 0, with
  equal volumes

#### Scenario: A bent sheet is its own type

- **WHEN** `Build123dBentSheetNode`, `Build123dNode` and `Build123dSheetNode`
  are tested against each other with `isinstance` and `issubclass`
- **THEN** none is an instance or a subclass of another

### Requirement: A bent sheet's parameters come from one place

A bent sheet's thickness, K-factor and reference surface SHALL come from
exactly one of two places:

- in Builder mode, the `BuildSheet` builder `render()` returns;
- in Algebra mode, the one `SheetMetalParameters` object the class declares,
  under any attribute name, found by its type among what the class sees by
  ordinary attribute lookup, a plain mixin's attributes included; a
  subclass that binds the same name to anything else does not see it.

The system SHALL refuse, naming the node or the class and saying what to
write instead:

- a class that sees two or more `SheetMetalParameters` objects, when the
  class is created, naming both declarations;
- a `BuildSheet` builder returned by a class that declares one;
- a `Shell` returned by a class that declares none;
- a builder holding no sheet, or holding anything but one `Shell` (one
  sheet per placement of a builder given several);
- any other result: a solid, a sketch, a face or any other build123d
  object, the refusal saying to return the builder or the folded `Shell`
  and that the node makes the solid.

Every refusal of a render result SHALL be raised before any artifact of the
node is written.

#### Scenario: The parameters are found under any name

- **WHEN** an Algebra-mode class declares its `SheetMetalParameters` as
  `stock`, and another inherits it from a plain mixin
- **THEN** both build, each with the declared thickness

#### Scenario: Two declarations are refused

- **WHEN** a class declares two `SheetMetalParameters` objects
- **THEN** defining the class raises naming both declarations

#### Scenario: A builder and a declaration are refused

- **WHEN** a class declaring a `SheetMetalParameters` returns a
  `BuildSheet` builder
- **THEN** building it raises naming the node and the declaration, and no
  artifact is written

#### Scenario: A shell without a declaration is refused

- **WHEN** a class declaring no `SheetMetalParameters` returns a `Shell`
- **THEN** building it raises naming the node and saying to declare one or
  to return the builder, and no artifact is written

#### Scenario: A builder holding two sheets is refused

- **WHEN** a bent sheet's `render()` returns a `BuildSheet` builder given two
  placements, whose sheet is one sheet per placement
- **THEN** building it raises naming the node and saying that one bent
  sheet is one piece, and no artifact is written

#### Scenario: A solid is refused saying what to return

- **WHEN** a bent sheet's `render()` returns a build123d `Part`
- **THEN** building it raises naming the node and the type, and saying to
  return the `BuildSheet` builder or the folded `Shell`

### Requirement: A sheet build123d cannot develop is refused

When build123d refuses to thicken or to unfold a bent sheet's sheet, or
the sheet thickens into more than one solid or unfolds into more than one
piece, the system SHALL refuse the node, naming it and carrying build123d's
own message where there is one, before any artifact of the node is written.

#### Scenario: A sharp fold is refused

- **WHEN** a bent sheet returns a closed box's shell, whose edges join flats
  with no bend between them, with a declared `SheetMetalParameters`
- **THEN** building it raises naming the node and carrying build123d's
  refusal to unfold it, and neither a `.brep`, an `.stl` nor a `.dxf` is
  written

### Requirement: The flat is one DXF file with meaning on its layers

A bent sheet's flat SHALL be one DXF file, version 2013, in millimetres, at
1:1 and nominal (no kerf), beside its `.stl` under the same name with the
suffix `.dxf`. Its layer table SHALL hold the layers `CUT`, `BEND_UP`,
`BEND_DOWN` and `NOTES`, whose names alone carry meaning:

- `CUT` SHALL hold every line the cutter follows, the flat's outline and its
  holes, and no line where a bend strip meets a flat; circles and arcs SHALL
  be circle and arc entities at their modelled radii;
- `BEND_UP` and `BEND_DOWN` SHALL hold the centre line of each bend, on
  `BEND_UP` when the bend folds toward +Z with the flat on the XY plane seen
  from above, and on `BEND_DOWN` otherwise;
- `NOTES` SHALL hold text only: for each bend, its angle (how far the sheet
  turns from flat, a square flange being 90) and its inside radius, as
  `<angle>° R<radius>`, placed by its bend line; and one line,
  `Thickness <t> mm, K-factor <k>`, below the flat.

A number in a note SHALL be written in decimal notation, never with an
exponent, rounded to at most two decimals for an angle in degrees and at
most three for a radius or thickness in millimetres and for the K-factor,
with trailing zeros and a trailing decimal point removed: a value stated to
a tenth of a degree or a hundredth of a millimetre, the finest a press brake
is set to, SHALL be written as stated. The flat's geometry SHALL NOT be
rounded.

Every line SHALL be continuous; a colour per layer is a viewing aid. No
other layer SHALL hold an entity. A part with no bends SHALL be the same
file with `CUT` and the thickness line.

#### Scenario: The hood's flat read back

- **WHEN** the hood's flat file is read with ezdxf
- **THEN** its version is 2013 and its units millimetres, `CUT` holds the
  outline with its corner reliefs and the opening and nothing at the sides
  of a bend strip, `BEND_DOWN` four lines, `BEND_UP` none, and `NOTES` the
  texts `90° R1` four times and `Thickness 1 mm, K-factor 0.5`

#### Scenario: A round hole is cut as a circle

- **WHEN** a bent sheet's flat has a round hole
- **THEN** `CUT` holds it as one circle entity at its modelled radius

#### Scenario: Bends in both directions

- **WHEN** a plate is folded up at one end with radius 1 mm and down 60° at
  the other with radius 4 mm
- **THEN** `BEND_UP` and `BEND_DOWN` hold one line each and `NOTES` the texts
  `90° R1` and `60° R4`

#### Scenario: Non-integer values are written as stated

- **WHEN** a plate of 0.8 mm stock at a K-factor of 0.44 is flanged 22.5°
  with an inside radius of 12.5 mm
- **THEN** `NOTES` holds `22.5° R12.5` and `Thickness 0.8 mm, K-factor 0.44`

#### Scenario: A plate with no bends

- **WHEN** a bent sheet's sheet has no fold
- **THEN** its flat file holds its outline on `CUT`, the thickness line on
  `NOTES`, and nothing on `BEND_UP` or `BEND_DOWN`

### Requirement: The flat joins the artifact lifecycle

A bent sheet's flat SHALL be produced through the same lifecycle as its
`.stl` and `.brep`: written only when it is not current, stamped and recorded
like them, never rewritten when current, kept by a build while the part is in
the published tree, and produced again when it alone is missing or stale. A
build SHALL NOT take its published model as current while a bent sheet's flat
is not.

#### Scenario: A current flat is not rewritten

- **WHEN** a bent sheet whose artifacts are all current is assembled again
- **THEN** no artifact is rewritten

#### Scenario: A lost flat alone comes back

- **WHEN** a bent sheet's `.stl` and `.brep` are current and its flat is
  missing
- **THEN** the next build writes the flat, and the `.stl` and `.brep` are
  not rewritten

#### Scenario: A build keeps the flat

- **WHEN** a project whose model holds a bent sheet is built with `machinome
  build`
- **THEN** the flat is in the build directory after the build has published
  and swept, and a second build with the flat removed writes it again

### Requirement: A bent sheet needs build123d's sheet-metal operations

A bent sheet SHALL need build123d's sheet-metal operations, which build123d
first released in version 0.14.0, on OCP 8.0; Machinome declares build123d
0.10 and OCP 7.8 and SHALL NOT install either version a bent sheet needs.

On an environment whose build123d lacks those operations, defining a class
that subclasses `Build123dBentSheetNode` SHALL raise `ImportError` when the
class is created, naming the class, the build123d and OCP versions a bent
sheet needs, the versions found, and that Machinome declares neither.
Importing `machinome.node.build123d`, naming `Build123dBentSheetNode`, and
every other class of that module SHALL work there as before, and importing
the module SHALL NOT import build123d.

#### Scenario: Defining a bent sheet on the declared kernel

- **WHEN** a project class subclassing `Build123dBentSheetNode` is defined
  where build123d is 0.10.0 on OCP 7.8
- **THEN** the class statement raises `ImportError` naming the class,
  build123d 0.14.0, OCP 8.0, the build123d and OCP versions found, and that
  Machinome declares neither version, and no class is created

#### Scenario: The rest of the module is unaffected

- **WHEN** `machinome.node.build123d` is imported on that environment and a
  `Build123dNode` and a `Build123dSheetNode` are defined and built
- **THEN** they build as before, and importing the module imported no
  build123d

