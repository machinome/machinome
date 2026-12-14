# bent-tube-parts Specification

## Purpose
A part bent from one length of round tube, authored as its centreline and its stock: the solid build123d sweeps from them and the project trims and drills, the refusals of a tube no bender can make, and the plain-text bend file — stock, cut length, and feed, rotation, bend and radius per bend — read from the centreline and kept by a build.
## Requirements
### Requirement: A bent tube is authored as its centreline and its stock

The system SHALL provide `Build123dBentTubeNode` and `RoundTube`, both
defined in `machinome.node.build123d`. A bent tube is a leaf whose part is
bent from one length of round tube. Its author SHALL write `render()`,
returning one `RoundTube(centreline, outside_diameter=..., wall=...)`: the
tube's centreline, drawn with build123d as straight runs joined by tangent
circular arcs, together with the stock's outside diameter and wall
thickness in millimetres. A `RoundTube` SHALL be a plain value holding those
three as given; importing `machinome.node.build123d` and making a
`RoundTube` SHALL NOT import build123d. The centreline SHALL be accepted as
a build123d `Wire`, `Edge` or `Curve`, or as the `BuildLine` builder it was
drawn in.

From what `render()` returns the node SHALL derive:

- the bent stock, the annular section of the tube swept along the
  centreline by build123d's `sweep`;
- the bend table, read off the centreline's straight runs and arcs.

The system SHALL bend no tube by any method of its own beyond those two:
build123d sweeps, and the table is the centreline's own lines and arcs.

The node SHALL be a B-rep leaf, its `brep` true without rendering, and a
type of its own: it SHALL NOT be an instance of `Build123dNode`,
`Build123dSheetNode` or `Build123dBentSheetNode`, nor they of it. It SHALL
need nothing beyond the kernel Machinome declares and the `build123d` extra
installs, SHALL need no OpenSCAD, and SHALL fuse on the B-rep engine with the
other B-rep leaves. It SHALL build the same where build123d 0.14 runs on
OCP 8.0, the environment a bent sheet needs, so that one project may hold
bent sheets and bent tubes.

#### Scenario: The stand hoop

- **WHEN** a bent tube's `render()` draws, on the YZ plane, two straight legs
  each 22.5° from vertical joined by one arc of centreline radius 80 mm, the
  feet at z = 10 mm and the arc's centre at z = 1020 mm, and returns it as a
  `RoundTube` of outside diameter 28 mm and wall 2 mm
- **THEN** its bent stock is one valid solid whose volume is the section's
  area times the centreline's length, its bend table holds one bend of 135°
  at radius 80 mm between two straight runs of 1126.35 mm, and the
  centreline is 2441.20 mm long with its two ends 1009.89 mm apart

#### Scenario: The stand hoop where a bent sheet folds

- **WHEN** the stand hoop is built in an environment of build123d 0.14 on
  OCP 8.0
- **THEN** its solid, its bend table and its bend file are those of the
  declared kernel

#### Scenario: A straight tube

- **WHEN** a bent tube's centreline is one straight line 1278 mm long
- **THEN** its bent stock is one straight tube of that length and its bend
  table holds no bend

#### Scenario: Making a RoundTube imports no build123d

- **WHEN** `machinome.node.build123d` is imported and a `RoundTube` is made
  from a placeholder centreline in a fresh interpreter
- **THEN** no build123d module is imported, and the `RoundTube` holds the
  three values as given

#### Scenario: A bent tube is its own type

- **WHEN** `Build123dBentTubeNode`, `Build123dNode`, `Build123dSheetNode` and
  `Build123dBentSheetNode` are tested against each other with `isinstance`
  and `issubclass`
- **THEN** none is an instance or a subclass of another

### Requirement: The bent stock is trimmed and drilled in adjust()

A bent tube MAY implement `adjust(self, tube)`. When it does, the node SHALL
call it once per render with the bent stock as a build123d solid, and the
result SHALL be the node's B-rep geometry, written as its `.brep` and `.stl`
like every B-rep leaf's. When it does not, the bent stock SHALL be the
node's geometry. `adjust` SHALL be read on the bent tube only, as the STEP
and STL leaves read theirs; the node base SHALL NOT gain it.

What `adjust()` returns SHALL be one solid: a build123d `Part`, `Solid` or
`Compound`, or a `BuildPart` builder whose part is one, holding exactly one
solid. Anything else SHALL be refused naming the node and what it returned,
before any artifact of the node is written.

#### Scenario: The hoop's feet cut horizontal and its legs bored

- **WHEN** the stand hoop's `adjust()` subtracts everything below the feet'
  plane and two cross bores of 10 mm diameter through the legs, parallel to
  X, at z = 60 mm, from a centreline drawn past the feet by
  14 · tan 22.5° mm at each end
- **THEN** the node's geometry is one valid solid whose lowest point is at
  z = 10 mm, whose faces are cylinders, tori and planes only, and whose
  bend file is the one derived from the centreline

#### Scenario: adjust() returning two solids is refused

- **WHEN** a bent tube's `adjust()` cuts the stock into separate pieces and
  returns them
- **THEN** building it raises naming the node and the number of solids,
  saying that one bent tube is one piece, and no artifact is written

#### Scenario: adjust() returning no solid is refused

- **WHEN** a bent tube's `adjust()` returns a build123d curve, or `None`
- **THEN** building it raises naming the node and the returned type, and no
  artifact is written

### Requirement: A tube no bender can make is refused

The system SHALL refuse a bent tube, naming the node and saying what to
write instead, before any artifact of the node is written, when:

- `render()` returns anything but a `RoundTube`, a build123d solid included;
- the outside diameter or the wall is not a positive number, or the wall is
  not thinner than the outside radius;
- the centreline is not a build123d curve or `BuildLine` builder;
- the centreline is not one connected path, or is closed;
- an edge of the centreline is neither a straight line nor a circular arc;
- two consecutive edges of the centreline meet at an angle, not tangent;
- an arc's radius is not larger than the tube's outside radius, so the
  inside of the bend would cut through itself;
- build123d's sweep raises, or does not make one valid solid.

The system SHALL check nothing a fabricator decides: no minimum straight
length, no thinning or flattening, no tooling, no springback. A tube whose
runs cross each other away from a bend is not refused, build123d sweeping it
into one valid solid; crossing, like clearance, is the project's to test.

#### Scenario: A solid is refused saying what to return

- **WHEN** a bent tube's `render()` returns a build123d `Part`
- **THEN** building it raises naming the node and the type, and saying to
  return a `RoundTube` of the centreline and its stock

#### Scenario: A kink is refused

- **WHEN** a bent tube's centreline is two straight lines meeting at an angle
  with no arc between them
- **THEN** building it raises naming the node and the angle at the joint,
  and saying to join the runs with a tangent arc

#### Scenario: A spline is refused

- **WHEN** a bent tube's centreline is a spline
- **THEN** building it raises naming the node and the kind of edge, and
  saying that a bender makes straight runs and circular bends only

#### Scenario: A closed or broken centreline is refused

- **WHEN** a bent tube's centreline is a closed loop, or two separate paths
- **THEN** building it raises naming the node and saying that a bent tube is
  one length of stock along one open path

#### Scenario: A bend tighter than the tube is refused

- **WHEN** a bent tube of outside diameter 28 mm bends at a centreline radius
  of 14 mm or less
- **THEN** building it raises naming the node, the radius and the outside
  radius, and no artifact is written

#### Scenario: A wall as thick as the radius is refused

- **WHEN** a `RoundTube` of outside diameter 28 mm has a wall of 14 mm, or a
  wall or diameter of zero or less
- **THEN** building it raises naming the node and the sizes

### Requirement: The bend file is plain text the bender reads

A bent tube's bend file SHALL be one plain text file beside its `.stl` under
the same name with the suffix `.bend.txt`, derived from the centreline
`render()` returned and never from what `adjust()` returns. It is nominal:
it SHALL state the centreline as drawn, with no springback and no
elongation. Its lines SHALL be, in order from the centreline's start:

- `Round tube <outside diameter> x <wall> mm, cut length <length> mm`, the
  cut length being the centreline's whole length;
- for each bend, `feed <straight>, rotation <rotation>, bend <angle>,
  radius <radius>`: the length of the straight run before it (the sum of
  consecutive straight lines, 0 when there is none), the rotation of its
  plane from the plane of the bend before it, how far the tube turns from
  straight in degrees, and its centreline radius;
- `feed <straight>`, the straight run after the last bend (0 when the
  centreline ends in an arc).

The rotation of the first bend SHALL be 0. The rotation of each later bend
SHALL be the angle, in degrees in (−180, 180], from the plane of the bend
before it to its own plane, right-handed about the direction of feed: the
direction in which the tube runs from the centreline's start toward its end
at that bend. Bends in one plane turning the same way SHALL have rotation 0,
and turning opposite ways 180.

A number SHALL be written in decimal notation, never with an exponent,
an angle in degrees rounded to at most two decimals and a length in
millimetres to at most three, with trailing zeros and a trailing decimal point removed
and a negative zero written `0`. The file SHALL be ASCII with one line per
row, each ending in a line feed.

#### Scenario: The hoop's bend file

- **WHEN** the stand hoop, drawn past its feet by 14 · tan 22.5° mm at each
  end, is built
- **THEN** its bend file is exactly

  ```
  Round tube 28 x 2 mm, cut length 2452.8 mm
  feed 1132.152, rotation 0, bend 135, radius 80
  feed 1132.152
  ```

#### Scenario: The bend file of a straight tube

- **WHEN** a bent tube's centreline is one straight line 1278 mm long, of
  stock 28 mm by 2 mm
- **THEN** its bend file is the stock line with cut length 1278 mm and one
  line, `feed 1278`

#### Scenario: Two bends out of plane state their rotation

- **WHEN** a centreline runs along +X, bends to +Y, then bends to +Z, with
  tangent arcs of one radius
- **THEN** the second bend's rotation is 90, and when it bends to −Z instead
  it is −90

#### Scenario: Bends in one plane turning opposite ways

- **WHEN** a centreline in one plane bends left and then right
- **THEN** the second bend's rotation is 180

#### Scenario: adjust() does not change the bend file

- **WHEN** the same centreline and stock are built with and without an
  `adjust()` that cuts the ends and bores the legs
- **THEN** both bend files are byte for byte the same

### Requirement: The bend file joins the artifact lifecycle

A bent tube SHALL declare its bend file in `kept_artifacts()`, its one kept
artifact, and SHALL publish it through `publish_artifact` in `materialize`,
so that, under the `leaf-contract` capability's guarantees for a B-rep
leaf's kept artifacts, it is written only when it is not current, stamped
and recorded like the `.stl` and `.brep`, kept by a build's sweep while the
part is in the published tree, and written again when it alone is missing or
stale, and a build does not take its published model as current while it is
not.

#### Scenario: A current bend file is not rewritten

- **WHEN** a bent tube whose artifacts are all current is assembled again
- **THEN** no artifact is rewritten

#### Scenario: A lost bend file alone comes back

- **WHEN** a bent tube's `.stl` and `.brep` are current and its bend file is
  missing
- **THEN** the next build writes the bend file, and the `.stl` and `.brep`
  are not rewritten

#### Scenario: A build keeps the bend file

- **WHEN** a project whose model holds a bent tube is built with `machinome
  build`, and built again after its module is touched
- **THEN** the bend file is in the build directory after each build has
  published and swept, and a build with the bend file removed writes it
  again

