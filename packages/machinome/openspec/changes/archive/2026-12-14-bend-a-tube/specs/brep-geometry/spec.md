## MODIFIED Requirements

### Requirement: A B-rep render is admitted by its kernel object

A B-rep leaf SHALL convert its render result to its B-rep geometry at the
adapter boundary, through its declared conversion hook
`shape_from_rendered(rendered)`, and the conversion SHALL be a rewrap of the
kernel object the result already holds, never a translation: no tessellation,
tolerance or healing SHALL occur in it. A subclass overriding the hook SHALL
keep that promise.

The hook's default SHALL accept a render result the B-rep engine admits as
its currency, by the engine's own admission rule, which the `brep-engine`
capability states. On top of that, `CadQueryNode` and `StepNode` SHALL accept
a CadQuery `Workplane`, taking its values and composing several into one
compound, and `Build123dNode` SHALL accept a build123d builder, taking its
finished part, as they do today. A result none of these describes SHALL be
refused naming the node and the result's type.

A `Build123dBentSheetNode`'s render result is not its solid but the folded
sheet, a `BuildSheet` builder or a `Shell`, under the `bent-sheet-parts`
capability: the node derives its solid from the sheet by build123d's
thickening when it validates the render, before any artifact is written,
and its conversion hook SHALL rewrap the kernel object of that derived
solid, with no tessellation, tolerance or healing of its own.

A `Build123dBentTubeNode`'s render result is not its solid either but its
centreline and stock, a `RoundTube`, under the `bent-tube-parts`
capability: the node sweeps the bent stock from it with build123d and passes
it through the node's `adjust()` when it has one, when it validates the
render, before any artifact is written, and its conversion hook SHALL
rewrap the kernel object of that derived solid, with no tessellation,
tolerance or healing of its own.

The conversion SHALL run only where a stale artifact is about to be written
or a stale node's `shape()` is read, so a leaf whose artifacts are current
never resolves the B-rep engine to convert.

Admission SHALL NOT require a `namespace`: a B-rep leaf whose render returns
the engine's currency declares none, and the `leaf-contract` capability's
namespace guard, when a leaf declares one, is only an earlier refusal by
module.

#### Scenario: A render in the engine's currency is accepted

- **WHEN** a B-rep leaf with no `namespace` whose render returns the
  engine's currency itself is built
- **THEN** its `.brep` and `.stl` are written and its `shape()` is that solid

#### Scenario: A front-end render is rewrapped

- **WHEN** a B-rep leaf whose render returns a CadQuery `Shape` or a
  build123d `Part` is built
- **THEN** its `shape()` holds the very kernel object the render held, with
  the same volume

#### Scenario: A workplane of several solids becomes one compound

- **WHEN** a `CadQueryNode` renders a `Workplane` holding two disjoint solids
- **THEN** its `shape()` is one compound holding both

#### Scenario: An unconvertible render is refused naming the node

- **WHEN** a B-rep leaf with no `namespace` renders an object the engine
  does not admit and its hook does not convert
- **THEN** building it raises naming the node and the object's type, and no
  `.brep` or `.stl` is written

#### Scenario: A bent sheet's geometry is its thickened sheet

- **WHEN** a `Build123dBentSheetNode` whose render returns a folded sheet is
  built where build123d has its sheet-metal operations
- **THEN** its `shape()` holds the solid build123d thickens that sheet into,
  with that solid's volume, and its `.brep` and `.stl` are that solid's

#### Scenario: A bent tube's geometry is its swept and adjusted stock

- **WHEN** a `Build123dBentTubeNode` whose render returns a `RoundTube` and
  whose `adjust()` cuts its ends is built
- **THEN** its `shape()` holds the solid `adjust()` returned, with that
  solid's volume, and its `.brep` and `.stl` are that solid's
