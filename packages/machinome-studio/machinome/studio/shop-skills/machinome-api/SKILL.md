---
name: machinome-api
description: Complete public API reference for machinome 0.6. Use when designing a mechanical project against machinome capabilities, specifying nodes, parameters, drivers, ports, joints and relations without inspecting framework implementation, or implementing nodes, tests, scenarios, snapshots, and exports through supported public interfaces.
---

# machinome public API

Use this as the authoritative public contract. It is the whole of what a
project may rely on: framework source is not available to you, so a behavior
this document does not describe is a gap to report, not a thing to discover.
Never guess an interface from a symbol name.

This describes machinome 0.6 plus what followed it on the framework's
main branch: the declarative node API, the motion layer (joints,
relations, `machinome.motion`), open-run simulation through
`publish-the-mechanical-program` (ADRs 104–110), and direct part motion
(`Slide` and explicit joint selection, ADR 117). The selected-joint
conformance below includes the completed `harden-direct-part-motion`
correction (`d1108a4`), currently on its own unmerged framework branch.
The clocked machine — `State`, `commits`, the request-driven `Sim`,
`Time.elapsed()`, document version 8 and the playable instruction (ADRs
125–129) — is on the framework's main branch, and the development viewer
executes it (viewer ADRs 062–064, widget API 19).
These additions are local development capabilities, not a claim about
the published 0.6.0 package or what an installed checkout contains.

## Imports

Each module answers one question, and an import line says which:

```python
from machinome.node.assembly import AssemblyNode   # what the machine is made of
from machinome.node.fusion import FusionNode
from machinome.node.cadquery import CadQueryNode
from machinome.node.build123d import (
    Build123dNode, Build123dSheetNode, Build123dBentSheetNode,
    Build123dBentTubeNode, RoundTube)
from machinome.node.solid2 import Solid2Node
from machinome.node.openscad import OpenScadNode
from machinome.node.jscad import JScadNode
from machinome.node.stl import StlNode
from machinome.node.blender import BlenderNode, Bone, FigureNode
from machinome.node.step import StepNode
from machinome.node.molejo import MolejoNode
from machinome.node.declarative import declared_children
from machinome.node.decorators import property_as_number
from machinome.node.markings import Marking, Wrapped, Flat, Svg   # what a part CARRIES
from machinome.node.frames import Frame        # where another part ATTACHES
from machinome.parameters import (            # what is built
    Length, Angle, Count, Ratio, Scalar, Flag, Quantity,
    declared_parameters, DimensionError, ParameterError)
from machinome.motion.ports import (          # a value between nodes
    Port, RotationalPort, TranslationalPort, SignalPort, Time,
    declared_ports, declared_time, get_coordinate, set_coordinate)
from machinome.motion.joints import (         # where a body may move
    Revolute, Prismatic, Orbit, Free, JointRangeError, declared_joints)
from machinome.motion.couplings import (      # a law between two coordinates
    Affine, UnreachedCoordinate, DoublyBound, NotInvertible, PrematureRead)
from machinome.motion.mates import declared_mates   # a frame placed on a frame (the verb is .on())
from machinome.node.frames import declared_frames, resolved_frames
from machinome.simulation import (            # how it runs
    Driver, State, Instruction, Button, Turn, Slide, Sim, ScenarioTest,
    RampProgram,
    qualified_drivers, qualified_instructions,
    declared_states, qualified_states,
    RunConflict, UnsupportedLaw, TooManyCrossings, Crossing, Stop)
from machinome.simulation.clocked import ClockedError  # clocked refusals
from machinome.test import (
    TestCase, TestCaseMixin, testing_instant, testing_steps)
from machinome.math import (
    sin, cos, tan, asin, acos, atan, atan2, sqrt,   # DEGREES
    abs, min, max, floor, ceil, sign,
    clamp, clamp01, ramp, lerp, wrap, piecewise,
    when)                                # choose between two values by state
```

The parameter kinds are exported by `machinome.parameters` and by nothing
else: `machinome.node` does not provide `Length`, and importing it from
there fails.
`SheetLeafNode` and `FlexibleNode` are also exported from `machinome.node`
as the abstract bases of the sheet and flexible kinds; a project subclasses
their concrete adapters.

Ports, joints and couplings live in `machinome.motion` — three submodules,
each answering one question, and nothing importable from the package itself:
`from machinome.motion import RotationalPort` fails; only `from
machinome.motion.ports import RotationalPort` works. `machinome.node` no
longer exports `Port`, `RotationalPort`, `TranslationalPort`, `SignalPort` or
`declared_ports`; importing them from there raises `ImportError` naming
`machinome.motion.ports`.

## Node kinds

Leaves make one part each; internal nodes combine parts.

| class | extension point | returns | exact | needs |
| --- | --- | --- | --- | --- |
| `Solid2Node` | `render()` | a solid2 object | no | OpenSCAD |
| `OpenScadNode` | `scad_source` (+ `module_name`) | — | no | OpenSCAD |
| `JScadNode` | `jscad_source` | — | no | the `jscad` CLI |
| `CadQueryNode` | `render()` | a cadquery `Workplane` | yes | nothing |
| `Build123dNode` | `render()` | a build123d `Part`/`Solid`/`Compound`, or a `BuildPart` builder | yes | nothing |
| `Build123dSheetNode` | `profile()` + `thickness` | one planar build123d face (`Sketch`, `Face`, or `BuildSketch`) | yes | nothing |
| `Build123dBentSheetNode` | `render()` (+ one `SheetMetalParameters` in Algebra mode) | a `BuildSheet` builder, or the folded `Shell` | yes | build123d 0.14 on OCP 8.0, not declared (experimental) |
| `Build123dBentTubeNode` | `render()` (+ `adjust()`) | a `RoundTube(centreline, outside_diameter=..., wall=...)` | yes | nothing (experimental) |
| `StlNode` | `stl_source` (+ `body`, `adjust()`, `require_watertight`) | — | no | nothing |
| `BlenderNode` | `blend_source` (+ `blend_object`, `adjust()`, `require_watertight`) | — | no | Blender (`blender` on `PATH`) |
| `StepNode` | `step_source` (+ `part`, `adjust()`) | — | yes | nothing |
| `MolejoNode` | `render()` + one port per shape parameter | a molejo `Shape`, or a `Sheet` (cloth; molejo 0.3) | yes | nothing |
| `AssemblyNode` | `render()`, `simulate()` | child nodes | if all children are | — |
| `FigureNode` | `BlenderNode` children + `Bone`s, `simulate()` | — | no | Blender (`blender` on `PATH`) |
| `FusionNode` | `render()` | child nodes, fused into one rigid solid | if all children are | OpenSCAD when any child is faceted |

- `Solid2Node.as_number()` resolves a solid2 expression by running OpenSCAD
  once per call; keep ordinary dimensions in Python.
  `property_as_number` turns a solid2-expression-valued method into a
  numerically resolved property.
- `OpenScadNode`: `scad_source` is relative to the node's Python file; the
  module named after the file, or `module_name`, receives the constructor's
  `*args/**kwargs`.
- `Build123dNode` accepts builder or algebra mode and takes `.part` off a
  returned builder. A sketch or curve is refused naming the node.
- `Build123dSheetNode`: `thickness` is required and positive, as a class
  attribute or a `thickness=` constructor argument. `render()` is not an
  extension point: the solid is the profile extruded from XY along +Z. The
  profile must be exactly one planar face on XY with holes strictly inside;
  anything else fails naming the node. Each build writes a nominal,
  kerf-free `.dxf` (arcs kept as arcs) beside the `.stl` and `.brep`;
  `dxf_file` is its path. No kerf compensation, SVG/DXF import, engraving
  or nesting.
- `Build123dBentSheetNode` (experimental): a part folded from sheet stock,
  authored as the folded part. `render()` returns the `BuildSheet` builder
  (Builder mode), or the folded build123d `Shell` (Algebra mode), in which
  case the class declares exactly one `SheetMetalParameters`, under any
  name, found by type (a plain mixin's too), and passes that object to
  every `flange`/`bend` call: a call given another object can silently
  build another part. The bend radius is each fold's `radius=`. Refused, naming
  the node, before anything is written: two declared objects (at class
  creation), a builder plus a declaration, a `Shell` without one, a builder
  holding no sheet or one per placement, any other result (a solid
  included), a sheet build123d cannot thicken or unfold. The node thickens
  the sheet into its solid (`.brep`, `.stl`) and unfolds it into one DXF
  2013 flat, mm, 1:1, no kerf: layer `CUT` the outline and holes (no line
  at a bend strip), `BEND_UP`/`BEND_DOWN` each bend's centre line (up =
  toward +Z, flat seen from above), `NOTES` text `90° R1` per bend and
  `Thickness 1 mm, K-factor 0.5` (angles to 2 decimals, lengths and K to
  3, no trailing zeros). The flat is written only when stale and kept by a
  build; its path is `flat_file, = node.kept_artifacts()`. Needs
  build123d's sheet-metal operations (build123d 0.14 on OCP 8.0), which
  Machinome does not declare: on the declared build123d 0.10, a module
  importing `BuildSheet` fails at its own import, and defining a subclass
  raises `ImportError` naming the versions. No part has been produced from
  it, no shop software has read the flat, and CI does not fold a sheet.
- `Build123dBentTubeNode` (experimental): a part bent from round tube,
  authored as its centreline and stock. `render()` returns
  `RoundTube(centreline, outside_diameter=..., wall=...)` (sizes in mm,
  keyword-only; a plain read-only value, checked by the node): the
  centreline is straight runs joined by tangent circular arcs, a build123d
  `Wire` (`FilletPolyline`'s `radius` is the bend radius), `Edge`, `Curve`
  or the `BuildLine` builder. A straight tube is the same node with a
  straight centreline. The node sweeps the annular section along it with
  build123d's `sweep` (the bent stock, a `Part`), then calls the class's
  optional `adjust(self, tube)`, which returns it trimmed and drilled as one
  solid (`Part`, `Solid`, `Compound`, or a `BuildPart`); that is the
  `.brep`/`.stl`. Refused, naming the node, before anything is written: a
  result that is not a `RoundTube` (a solid included), a size not a
  positive number or a wall not thinner than the outside radius, a
  centreline that is not a curve, is several paths or closed, holds an edge
  that is not a line or arc (a spline), or turns between edges with no arc
  (a kink), a bend whose centreline radius is not larger than the outside
  radius, a sweep that is not one valid solid, an `adjust()` returning
  anything but one solid. Nothing a fabricator decides (minimum straights,
  thinning, tooling, springback) is checked. The bend file
  `<basepath>.bend.txt`, read from the centreline and never from what
  `adjust()` returns, nominal, ASCII: `Round tube 28 x 2 mm, cut length
  2452.8 mm`, then per bend `feed 1132.152, rotation 0, bend 135, radius
  80` (feed the straight before it, rotation the angle from the previous
  bend's plane right-handed about the feed in (-180, 180], first 0; bend
  the turn from straight in degrees; radius the centreline radius), then a
  last `feed 1132.152`; angles to 2 decimals, lengths to 3, no trailing
  zeros. Written only when stale and kept by a build; its path is
  `bend_file, = node.kept_artifacts()`. Runs on the declared kernel; no
  bender and no bending software has read the file.
- `StlNode`: `stl_source` is the path of an `.stl`, relative to the
  module's directory or absolute; a subclass that leaves it undeclared is
  refused naming the class, the attribute and the module. The
  artifact is materialized from it; nothing is repaired. A non-watertight
  body fails the build naming the defect unless `require_watertight =
  False` admits it knowingly (admission only, never geometry). A multi-body
  file is a pack: declare `body = <0-based index>` (components ordered by
  centroid x, y, z); omitting it fails with a per-body inventory of
  centroid, bounds and volume. `adjust(self, mesh)` receives the selected
  body as a trimesh mesh and returns the corrected one; what it returns is
  the artifact. The declaring module is tracked as a source. An `StlNode`
  makes any fusion holding it faceted and slow. It is never exact.
- `BlenderNode` (`machinome.node.blender`, `machinome[blender]`):
  `blend_source` is the path of a committed `.blend`, relative to the
  module's directory or absolute, inside the project; `blend_object` names
  the object that is the part, compared exactly with its Blender name, and
  may be omitted when the scene holds exactly one mesh object whose render
  switch is on. None or several such objects, an unknown name, or a named
  object that is not a mesh fail the build with the file's inventory (name,
  type, renders or not, modifiers in stack order, bounds in mm per mesh);
  an object disabled in the viewport (its own switch, its collection's, or
  its collection excluded from the view layer) and an object evaluating to
  no triangles are refused. The part is the object as Blender evaluates it
  for the viewport: viewport modifiers at viewport settings, the file's
  current frame, world placement, Z up, no axis conversion. Lengths are
  `1000 × scale_length` mm rounded to six significant digits (a mm scene,
  0.001, is unchanged; Blender's default, metres at 1.0, arrives ×1000);
  unit system `NONE` is read as mm and its scale ignored. `adjust(self,
  mesh)` and `require_watertight` are `StlNode`'s. Blender, found as
  `blender` on `PATH`, runs in the background on one thread with factory
  settings only when the part is stale, one run shared by the stale parts
  of one file built together (a part naming an object that does not
  render may need one more); importing, declaring and
  constructing need none, and a stale part without it fails naming
  `blender` and `PATH`. The `.blend` and the declaring module are tracked;
  Blender's version and linked libraries are not (remove the build
  directory to rebuild against a new Blender). The file's Python never
  runs, and a file carrying Python Blender did not run (a script run on
  load, a driver whose expression needs Python) is refused. It is a mesh,
  never exact. Not read: non-mesh objects, several objects as one part,
  other frames or shape keys. The part shows the material its object has
  in the file with nothing written (see "Materials and surfaces").
- `FigureNode` (`machinome.node.blender`): a person or another body shown
  beside the machine, bending by the bones of a Blender file. It is
  declared, placed, named, coloured, layered and given ports, parameters
  and `simulate()` as an `AssemblyNode` is, and it is no part of the
  machine: no piece, no production record, passed by in the checks over a
  whole machine (`assertNoSolidInterference` and the like). Its children
  are `BlenderNode`s of one file, each object on the same armature by one
  Armature modifier; `Bone(name)` in the class body, under any attribute,
  is the bone of that exact Blender name (a wrong one fails the build
  listing the names). In the figure's own `simulate()` and nowhere else,
  the bone's `rotate(angle, axis)` turns it in degrees by the right-hand
  rule about `axis`, a direction in the figure's frame at rest, through the
  bone's head; `angle` takes what a part's `rotate` takes, several turns
  compose as a part's do, and the bones attached to it follow. A machine
  moves a figure through the figure's ports. In a test, `bone.mesh` is the
  closed piece of the posed body, garments included, whose weight is
  largest on that bone, in world coordinates, and a part's `mesh` is the
  whole part posed. The figure stands at the armature's rest position,
  whatever pose is saved, and is lit as the file shades it. Refused naming
  the setting: a modifier shown after the Armature (put the Armature
  modifier last), Preserve Volume, Multi Modifier, the modifier's own
  Vertex Group or its Vertex Groups off, a vertex no bone with Deform on
  moves, a bone in segments or with Envelope Multiply, two files or two
  armatures, a child of another node type, a part with a marking or an
  `adjust()`. No animations, no inverse kinematics, no moving or scaling a
  bone. The document carries the figure's `bones` and its parts' `skin` in
  document 18, the one version the current source publishes for every
  model, which viewer API 38 reads. Several figures over one file keep
  its geometry once.
- `StepNode`: `step_source` is a STEP file, relative to the module (an
  absolute path resolves to itself); the file need not be committed.
  `part` names the product as the file carries it. A file with exactly
  one candidate product (one part alone, or one part wrapped in an
  assembly root) needs no `part`; a multi-component root is never
  selected by omission. A missing or wrong name fails with the document's
  inventory (name, kind, occurrences, solids, bounds, volume per
  product); two products of one name fail naming the ambiguity. The
  geometry is the product's own frame, never an occurrence's placement.
  `adjust(self, shape)` receives a cadquery `Shape` and returns the
  corrected one; a result holding no solid fails naming what it holds,
  and nothing is sewn silently: call
  `machinome.node.adapters.step.solids_from_faces(shape, tolerance)`
  from `adjust` knowingly. A subclass declaring no `color` and no surface
  takes the product's colour from the file (sRGB `#RRGGBB`). One document is read
  per file per process, however many nodes select from it. It is exact:
  `shape()`, `.brep`, exact fusion and the spatial contracts work as for
  `CadQueryNode`. `StepAssembly(path)` in the same module reads the
  document's structure without building it: `products` and
  `occurrences`, each occurrence with its placement and world matrices
  and the exact `angle_deg`/`axis`/`translation` that reproduces it as
  `rotate` then `translate`; a mirrored or scaled placement is reported
  improper, not decomposed. Vendor STEP is fillets and threads: declare
  `angular_deflection = 0.5` (one measured part: 19.9 MB at the default,
  1.76 MB at 0.5).
- `MolejoNode`: `render()` returns a molejo shape whose moving dimensions
  are molejo parameters (`P.height`); the node declares one port per
  parameter under the same name, and both name sets must match exactly or
  assembly fails naming the node and both sets. Per-instant values arrive
  only through ports; constructor arguments are structural and key the
  artifact. An unbound port fails naming the node and port. Molejo paths
  start at the node's origin: a helix winds about an axis offset by its
  radius. `Sheet(points=rows, thickness=t, span_samples=n)`, of molejo 0.3,
  is cloth: rows of `(x, y, z)` points in the node's own axes, any
  coordinate a parameter, with the surface through every one of them. `shape_tolerance` reports the approximation of the current
  solid (`0.0` when analytic). A flexible leaf is non-rigid, never a
  printed piece, never fusable, and has no `time`. In the browser it
  travels as its shape spec (document version 3); OpenSCAD gets a snapshot
  STL at the bound state.
- `AssemblyNode` children are separate parts that move relative to each
  other; `self.time`, drivers and ports are read in `simulate()`.
- `FusionNode` children fuse into one rigid printed part and one STL.
  Every child must be rigid: a fusion refuses an assembly and a flexible
  leaf, naming both nodes, at validation. It has no `self.time`; a fusion
  is animated by the assembly holding it. Children may be created in
  `render()`, since they do not need identity across renders. Exact
  children (any mix of OCCT backends) fuse exactly in process; one faceted
  child routes the fusion through OpenSCAD/CGAL.

## Declaring a node

The class body declares what a part is; the framework derives identity,
propagation and the command-line surface. This is the preferred form.

```python
from machinome.node.cadquery import CadQueryNode
from machinome.parameters import Length

class Piston(CadQueryNode):

    diameter     = Length(29.4, min=0)
    crown_height = Length(18.0, min=0)
    skirt_depth  = Length(12.0, min=0)

    total_height = crown_height + skirt_depth      # derived

    def render(self):
        return (cq.Workplane("XY")
                .circle(self.diameter / 2)
                .extrude(self.total_height))
```

Every value a node uses is one of three things:

| layer | says | lives |
| --- | --- | --- |
| parameter | what is built | a `Length(...)`-style declaration; propagates to children; enters build identity; settable by a parent or `--set` |
| constant | where it sits | bare Python in a module or class body; read in `render()`; invisible to the framework |
| port | how it runs | a port declaration; bound at runtime; never build identity |

Wrapped is a parameter, bare is a constant. Placement arithmetic, lookup
tables and naming logic are constants and ordinary code.

A fourth class-body declaration says what a rigid part *carries* rather
than what it is made of: a `Marking` (see "Markings"). It is none of the
three layers — not a parameter (never build identity), not a child, not a
port — and it adds no solid. A fifth says WHERE another part attaches: a
`Frame` (see "Frames and mates"), in the same mould, allowed on any node
kind including an assembly, and likewise never identity and never a solid.

### Kinds

`Length` (mm, signed unless `min=0`), `Angle` (degrees), `Count` (an
`int`; refuses `2.5`), `Ratio` (dimensionless), `Flag` (a boolean, outside
the algebra), `Scalar` (an unchecked number). Numeric kinds take an
optional default plus `min=` and `max=`; constraints are checked at
construction and a violation raises naming the class, parameter and rule.
Values are coerced, so `diameter=30` and `diameter=30.0` are one part.

A declaration may omit its default (`height = Length(min=0)`): the parent
must supply it, and constructing without it raises naming the class and
parameter. Loading such a node directly needs `--set height=300`.

On an instance a declared parameter reads as a plain `float`, `int` or
`bool`; on the class it is the symbolic token. Assigning to one on an
instance raises. A declaration may not shadow an attribute a base carries
(`name`, `time`, `mesh`, `children`, `color`, a sheet's `thickness`, ...):
class definition raises. `declared_parameters(cls)` enumerates them.

### Formulas and the algebra

A bare class-body expression over tokens is a **derived parameter**: read
on the instance it is the evaluated value, and it cannot be supplied by a
parent, by `--set`, or by assignment. Every quantity carries dimension
exponents: products add, quotients subtract, sums and differences need
equality, and a mismatch raises `DimensionError` on `import`.
`teeth * module` is a length, `bore / stroke` dimensionless, `bore +
pressure_angle` an error. `machinome.math` takes part: `sqrt` halves even
exponents, `sin`/`cos`/`tan` need an `Angle` and return dimensionless,
`asin`/`acos`/`atan`/`atan2` return an `Angle`. Comparisons are refused in a
declaration; they belong in `render()` or `check()`. `Count` and `Ratio`
are both dimensionless, so the algebra does not separate them. A project
needing another kind subclasses `Quantity` with its own `dimension`
exponents; `.value` on a token or formula yields the unchecked form.

### Declaring children

A node constructed in a node class body is a **declaration**, never an
instance: each parent instance realizes its own child at construction.
Tokens are passed by reference and resolved top-down from the root, so
`Engine(bore=32.0)` moves every derived value and child that reads
`bore`. A `Flag` flows the same way. Siblings never reach into each
other: `ConRod(pin_bore=piston.pin_bore)` in a class body raises, advising
that the shared parameter be declared on the parent. A child whose class
has an ordinary `__init__` is realized by calling it with the resolved
arguments, so the two styles mix in one tree. `name=` passes through and
wins. `declared_children(cls)` enumerates them.

```python
class Engine(AssemblyNode):

    count = Count(8, min=2)
    bore  = Length(30.0, min=0)

    cylinders = Cylinders(count=count, bore=bore)
    block     = BlockAssembly(count=count, bore=bore)
```

Lists and repetition:

- A literal list declares enumerated, different children named
  `<attr>-0`, `<attr>-1`, ...
- `Unit(bore=bore).repeat(count)` declares `count` identical children
  (an integer or a `Count` token): one geometry, one artifact, `count`
  placements. Per-unit variation never lives in the declaration;
  placement variation is `enumerate` plus constants in `render()`, drive
  variation is port feeding in `simulate()`.
- A list comprehension in a class body cannot see class-level names
  (Python scoping; `NameError`). One over module-level names or literals
  declares an enumerated list like a literal one.
- Indices are identity and never renumber; an omitted `units-3` leaves
  `units-4` as `units-4`.
- A driver declared on a list-held child cannot be qualified (`units-3`
  is not an identifier); drive identical units through ports instead.

A declarative class rejects positional arguments and unknown keywords
with a `TypeError` listing the declared names. A class carrying its own
metaclass derives it from `machinome.node.declarative.NodeMeta`.

### render() that returns nothing

On a class with declared children, an internal node's `render()` may
return `None`: the children are then the declared ones in declaration
order minus any it omitted, and `render()` only places and selects. A pure
grouping node needs no `render()` at all. A `render()` that returns a list
keeps that contract to the letter and the framework builds exactly that
list. Both forms work on assemblies and fusions. A leaf `render()`
returning `None` is still an error.

### omit()

`child.omit()` in `render()` removes a declared child from the machine
for that realization: not linked, built, exported, fused or serialized.
Every child is always declared; `render()` selects presence from declared
parameters only. Structure varies with parameters, never with time:
`omit()` in `simulate()` raises `StructureError` (defined in
`machinome.node.declarative`), and on the legacy
re-running render path an omitted set that differs from the first run
raises naming the node and both sets.

### check()

The framework calls `check()` on a declarative node once its parameters
are resolved and before any child is realized; whatever it raises
propagates unchanged (`ValueError` is the convention) and a refused root
realizes nothing. The base does nothing, so `super().check()` chains.
A class that declares nothing is not called.

### --set

Every command that loads a node accepts `--set NAME=VALUE`, repeatable,
on the root's declared parameters: a float for `Length`, `Angle`, `Ratio`
and `Scalar`, an integer for `Count`, `true`/`false` for `Flag`, checked by
the declared constraints. An unknown name fails listing the settable
parameters; a derived parameter cannot be set; a root that declares
nothing refuses the flag. A develop session reapplies overrides on every
rebuild. Artifacts of different parameter sets coexist in the build
directory.

## The constructor form

A class that declares nothing keeps the older form and keeps working:

```python
class Shaft(CadQueryNode):
    def __init__(self, diameter=4.8, length=30.0, name=None):
        self.diameter = diameter
        self.length = length
        super().__init__(diameter=diameter, length=length, name=name)
```

All nodes accept `__init__(self, *args, name=None, **kwargs)`. The
artifact key is hashed over the positional args and sorted kwargs that
reach `super().__init__()`, so a parameter kept on `self` but not
forwarded silently shares a stale artifact between variants. Assembly
children in this form are created in `__init__` as instance attributes
(never in `render()`, since identity must persist). Any node constructed
in a class body is a declaration, on either form.

Migrating a class that forwarded every keyword with float defaults keeps
its build identity; one that forgot a keyword, or passed an integer where
a float kind now resolves, re-keys once.

## Identity and names

Two independent things:

- **Build identity** (`uniq_id`, the artifact key): the class plus its
  parameters, derived by the framework for a declarative class from the
  resolved declared values. Identical instances, and repeated units, share
  one artifact. Driver and port values are never part of it.
- **Tree name**: `name=` when given, else the parent attribute holding the
  child (`self.input_gear` becomes `input_gear`; list members
  `<attr>-<index>`; `_`-prefixed attributes ignored; class name as the
  fallback). Names address the viewer tree, tests and driver ids and never
  touch the artifact key.

## Lifecycle: render() at rest, simulate() per instant

`assemble()` is the framework's template method and is never overridden;
its result is memoized per instance. On an assembly the framework runs
`render()` then `simulate()` on every enumeration of its children.

`render()` builds the machine **at rest**: declares presence with
`omit()` and places every part that does not move. It reads no driver, no
`self.time` and no port, and a `render()` that reads none runs **once per
instance**: the children it returns and the operations it applies are
kept for good.

`simulate()` **moves** it: run after `render()` on every instant, under
symbolic `$t` in the build and viewer and under plain numbers in tests,
snapshots and a stepped simulation. It is the one place drivers, time and
ports are read and bound. Under a running simulation the run binds the
joint coordinates; `simulate()` may compute plain ports from them but
must not overwrite them (see "Running simulations"). Each operation it
applies is motion: stated
absolutely for its instant, dropped before the next run, and composed
**inside** the part's rest placement, so a part rotated in `simulate()`
and translated in `render()` spins about its own axis and is then
carried to its seat. Two assemblies simulating one node keep their
operations apart. The base `simulate()` does nothing; `super().simulate()`
chains; a part that does not move needs none.

```python
class Block(AssemblyNode):

    caps  = MainBearingCap().repeat(5)
    crank = Crankshaft()

    angle = Driver(default=0.0, range=(0.0, 720.0),
                   unit=units.label.Label('deg'))

    def render(self):
        for cap, x in zip(self.caps, BEARING_CENTERS):
            cap.translate([x, 0, 0])
        self.crank.translate([0, 0, CRANK_HEIGHT])

    def simulate(self):
        self.crank.rotate(self.angle, [1, 0, 0])
```

The rule is enforced by what a method reads, not by its name. A
`render()` that reads a driver, `self.time` or a port, or binds a port,
keeps working as the legacy form (it re-runs per instant and its
operations are swept) and the build prints one `FutureWarning` per class
per process naming the read and `simulate()`. The decision is made on the
instance's first `render()`. Placement applied in `__init__` still works
and composes after motion; it is no longer recommended.

## Drivers, time, ports, joints, relations, instructions

**Drivers** are the machine's named inputs, declared on an assembly:

```python
from machinome import units
from machinome.simulation import Driver

class Axis(AssemblyNode):
    position = Driver(default=20.0, range=(0.0, TRAVEL),
                      unit=units.label.Label('mm'))

    def simulate(self):
        self.carriage.translate([self.position - TRAVEL / 2, 0, 11])
```

`Driver(default, range=None, unit=None, dtype=None, scale=None)`. The
value is read as an attribute in `simulate()` and used in expressions
exactly like `self.time`: symbolic in the build and viewer, numeric under
a bound snapshot. Assigning to a driver raises naming `set_state`;
reading one no snapshot bound raises naming the driver; a declaration
shadowing a node member fails at class definition. `range` is
presentation metadata in design units and never clamps. `dtype=int` marks
a discrete device and `scale` declares design units per native unit (the
value is native, `range` and instruction targets are design units). The
build, test, snapshot and export paths bind every declared default before
the first render, so a driven project needs no self-binding.

**A unit is a label.** `unit=` on `Driver`, `State`, every port kind,
`Revolute`, `Prismatic`, `Orbit` and a mate's freedom, and `angle_unit=` /
`length_unit=` on `Free`, take `units.label.Label('<text>')` after `from
machinome import units`; a module whose class body already binds the name
`units` (a `units = State(...)`) writes `from machinome.units.label import
Label` and `unit=Label('digit')`. `machinome.units` exports no name of its
own: `units.label.Label` is the one path. A label is text printed beside
the number on a readout and published beside it, never used in a
calculation: nothing is converted because of it, a `range` is in the
coordinate's own numbers, and a ratio or a law is what converts. Two labels
of the same text are equal; two terms of one derived coordinate, an
inherited constraint and a bound's read compare their units by text and
refuse a mismatch. `Label('')` is refused; to show no unit, leave `unit`
out. Left out, a driver, a state and a port show no unit, a `Revolute` and
an `Orbit` show `'deg'`, a `Prismatic` `'mm'`, and `Free`'s two read
`'deg'` and `'mm'` (`Free(angle_unit=None, length_unit=None)` means the
same); write a joint's unit only when it is not its default. A string is
the label's deprecated spelling: `unit='digit'` still works, reads back as
the string, publishes the same text, and warns once, at the declaring
line, `FutureWarning: unit='digit' is a string. Write
unit=units.label.Label('digit') to keep it as the label it is. A string
will be refused in the next version.` (`unit=''` warns to leave `unit`
out). A unit of any other type is refused with `TypeError` where it is
declared.

A driver's public identity is its **instance-qualified id**, the dotted
attribute path to the declaring node plus the local name:
`x_axis.position`, or the bare name for a root-declared driver. It is the
same string in the published document, `set_state`, instruction targets
and a simulation's state. A tree that cannot be qualified (a
driver-declaring node held in a list) fails loudly.

**State binding** on an assembly:

- `set_state(**states)` merges numeric entries into the current snapshot
  and propagates down the tree. A dotted id is passed as a mapping
  (`set_state(**{'x_axis.position': 40.0})`) and reaches only that
  subtree; a bare name is valid while exactly one driver in the tree
  bears it and fails naming both ids when two do; a name no declaration
  backs is rejected listing what is declared. Under a running root it
  also accepts qualified joint-coordinate ids, including joints on leaves;
  this is the run's binding path, not a command or a replacement for
  `sim.restore()`. `time` is global and needs no declaration.
- `clear_state(*names)` removes entries (all with no names) and
  re-simulates symbolically.
- `set_keyframe(t)` is `set_state(time=t)`; `clear_keyframe()` is
  `clear_state('time')`. Both recurse and are no-ops on leaves and
  fusions. Nothing accumulates across cycles; rest placement is untouched.
- Without a declaration, `self.time` is symbolic `$t` (0 through 1 on
  the timeline), or the bound number. A root assembly may instead declare
  one of THREE bases, imported from `machinome.motion.ports`:
  `time = Time(loop=seconds)`, `time = Time.running()` or
  `time = Time.elapsed()`. `Time()` without a base is refused. A loop
  is positive finite seconds: unbound reads become `$t * seconds`, while
  a bound value is already in seconds. Running time is elapsed seconds
  that never wrap; outside a document producer its unbound preview is
  still bare `$t`, but its version-5 document publishes the clock name
  `time`. `Time.elapsed()` is those same unwrapping seconds WITHOUT the
  running mechanics: it says what `time` MEANS and nothing about what a
  simulation owns (see "Clocked simulations"). `Sim` binds `tick * dt`
  seconds under every stepped base.
- Declare `Time` only as `time` on the root assembly, never a leaf or a
  linked descendant; descendants read their root's base. `Root.time.mode`
  is `'loop'`, `'running'` or `'elapsed'`, and `.loop` is the span or
  `None` (both unwrapping bases read `None`, and two declarations are
  equal only when they declare the same base).
  `declared_time(cls)` returns the inherited declaration or `None`.
  Leaves and fusions have no readable `time`.

**States** are the machine's own retained values — a driver the MACHINE
writes. `State(default, range=None, unit=None, dtype=None, scale=None)`
takes exactly `Driver`'s arguments with exactly their meanings, is
declared on ANY assembly exactly where a `Driver` may be (a register
wheel declares its own `digit`, addressed by path as `w0.digit`), is read
`self.units` in `simulate()` and enters a law exactly as a driver's value
does, and carries a driver's instance-qualified id. A declaration
shadowing a node member fails at class definition, as a driver's does.
`declared_states(cls)` enumerates one class's; `qualified_states(node)`
walks the linked tree.

**A tree in which anything declares a `State` is a CLOCKED model**, which
is a state discipline and not a time base (see "Clocked simulations").
Everything that distinguishes a state from a driver is about WHO WRITES
IT, and each refusal names the state by its qualified id:

- `set_state` refuses one, naming the relation that commits it; a state
  is settable only as session setup, through `Sim(model, state={...})`
  and `sim.restore(saved)`.
- `.drives` refuses one as its DRIVEN end. A state is a perfectly good
  SOURCE — `units.drives(units_dial.turn, ratio=36.0)` is how the pose is
  fed from it.
- An `Instruction` refuses one among its targets at simulation
  construction, and a `Button`/`Turn`/`Slide` refuses one as its input —
  though a control under a clocked root is already refused outright,
  because the root does not declare `Time.running()`.
- A state under `Time(loop=)` is refused (a loop replays from zero, so it
  would replay every commit) and a state under `Time.running()` is refused
  naming both and saying the combination is DEFINED and not yet
  implemented. Under `Time.elapsed()` it is admitted.
- A state no committing relation writes is refused at simulation
  construction.

**Ports** are connection points between parts, declared as class
attributes on any node: `RotationalPort(unit=None, out=False,
scale=None)`, `TranslationalPort(...)`, `SignalPort(...)`, sharing the
`Port` base. Reading a port off an instance yields the bound port;
`.value` is what was bound, or `None` when nothing has (a wiring mistake to
notice, never a zero). A parent binds ports in `simulate()`, either
`self.connect(source, sink)` or by assignment (`unit.crank = self.crank +
phase`); both apply the sink's `scale` and the source may be a port, a
number or a symbolic expression. The framework runs a parent's
`simulate()` before its children's, so a child reads in its own
`simulate()` what its parent bound. Bindings are re-evaluated absolutely
every `simulate()` and never enter build identity. Ports are kinematic
only (no torque or force). `declared_ports(cls)` enumerates them.
`get_coordinate(node, name)` / `set_coordinate(node, name, value)` read and
bind any coordinate — a port, a joint's, or one of a multi-coordinate
joint's — by the exact name the port enumerator reports it under, plain or
dotted (`pose.roll`); a name that enumerator does not report is refused
rather than answered with `None`.

**Joints** say where a body MAY move, next to the body, once: a class
attribute of the node it moves, from `machinome.motion.joints`.
`Revolute(axis, at=(0,0,0), range=None, unit=None)` (label `'deg'` when left out) turns a body about a
line (`axis` may be left out in exactly one place, as a mate's freedom —
see "Frames and mates" — and is refused at class definition anywhere else); `Prismatic(axis, at=(0,0,0), range=None, unit=None)` (`'mm'` when left out) slides it along
one (`at` does not affect a `Prismatic`'s placement — a translation along a
line is the same wherever the line is taken to pass — it is carried only
as the declared position of the slide, for a reader or an exporter);
`Orbit(axis, at=(0,0,0), carries=(0,0,0), range=None, unit=None)`
(`'deg'` when left out) carries a point of the body round a line while the
body's own attitude stays fixed; `Free(at=(0,0,0), angle_unit=None,
length_unit=None)` (`'deg'` and `'mm'` when left out) floats
a body on all six, `at` being the point the three rotations pass through
(no `axis`, no `range` — a free body turns about its own frame's three
directions and has no travel to bound). A joint owning ONE coordinate
names it after the joint (a
`Revolute` called `turn` gives a coordinate `turn`); reading the joint on
an instance yields that coordinate's port slot, assigning to it binds
through the same path `connect()` uses, and `declared_ports` reports it
under the joint's name. `Free` owns SIX — `pose.roll`, `pose.pitch`,
`pose.yaw` in `angle_unit`, `pose.x`, `pose.y`, `pose.z` in `length_unit` —
each a dotted name and NOT a Python identifier: bound by assignment or by
a relation, never by a wiring keyword; an unbound one places nothing (a
plain zero) while still reading `.value is None`, and binding any one
re-places the whole joint, so the order the six are bound in never shows.
Assigning to a `Free` AS A WHOLE (`self.chassis.pose = 12.0`) is refused
naming the joint and its six coordinates. Its composition is FIXED, not
choosable by declaration order: `R(roll, x̂)·R(pitch, ŷ)·R(yaw, ẑ)·T(x, y,
z)`, about `at`, in the body's own frame's three fixed directions — the
translation is the OUTERMOST operation, so it displaces along those fixed
directions rather than along whatever the three rotations have just
turned the body to. `declared_joints(cls)` enumerates a class's joints by
name with no instance constructed, in DECLARATION order (base before
subclass, written order within a body, a redeclared joint keeping the
position its base gave it); a name cannot be both a joint and a port on
one class.

**The frame rule (ADR-097): a joint is stated in the frame of whoever
declares it.** Written in a class body, `axis`, `at` and (`Orbit`'s)
`carries` are read in THAT BODY'S OWN rest frame — the frame its own
`render()` states its geometry in — never the parent's, and the framework
transforms nothing. `at` defaults to `(0, 0, 0)`, the body's own origin, so
a wheel turning on its own bearing needs no anchor at all; **an `at` that
restates the parent's placement is a bug (a double offset)** under this
rule, never a requirement. Because a joint's operations are placed
innermost, before the rest placement, **a body its parent rotates carries
its joint line WITH it** — one shared or catalogue class placed at several
sites, or several attitudes, states one declaration and gets the right
line everywhere; a body its parent only translates is unaffected either
way. A joint's arguments never depend on the node's rest placement, so a
joint is placeable even when that placement carries a value the framework
cannot evaluate numerically.

Each of `axis`, `at`, `range` and `Orbit`'s `carries` may be a number, a
declared-parameter token, a formula over them, or — for the whole
argument — a callable of the realized node, called once at realization;
none enters the node's build identity, so two instances differing only in
a resolved joint argument share one artifact. An unresolvable argument (an
undeclared token, a two-component or zero-length `axis`, a reversed
`range`) fails at realization naming the class, the joint and the
argument. **A `.repeat()` copy carries its `index` throughout its own
construction** (change `resolve-repeated-joints-per-copy`, ADR-096 as
amended): a callable reading `node.index` on a JOINT or frame argument,
or in `check()`, resolves per copy, seeing what a plain instance sees plus
`index`; a callable failing for another reason is still refused naming
the attribute. A per-copy difference that is only a sign or an attitude
the copies already stand at still reads best as one declaration-site
joint on the whole `.repeat()`, with no index at all.

**Composition (ADR-093): the joints of one class compose in DECLARATION
order, innermost first**, whatever order their coordinates happen to be
bound in — the first declared is applied closest to the body, the last
outermost; base-class joints come before a subclass's own, and a subclass
redeclaring an inherited joint keeps the base's position. There is no
ordering keyword: reorder the declarations to restack. Hand-written
`rotate()`/`translate()` in `simulate()` composes OUTSIDE the whole joint
block, keeping its own call order among itself.

`Orbit`'s eccentric radius and starting phase are never declared: they
derive from `carries` (the point of the body that travels, defaulting to
the body's own origin) and the line `axis`/`at` state. A `carries` that
lies ON that line derives a radius of zero and is refused by name at the
first binding — usually the sign that the body was not placed where the
class assumed it would be.

A numeric binding outside a declared `range` raises `JointRangeError`
naming the node's path, the joint, the value, the range and the unit; a
symbolic binding is not checked at bind time, because its value is not yet
known; a joint with no declared `range` accepts any binding. Either bound
may be `None` (unbounded on that side), a one-argument callable over
that joint's own coordinate, or `Bound(expression, reads=(...))`, a
callable over that coordinate AND the coordinates it names:

```python
from machinome.motion.joints import Bound, Prismatic, Revolute

turn = Revolute(axis=(1, 0, 0),
                range=(lambda turn: 36 * floor(turn / 36), None))

class Plug(AssemblyNode):
    p1 = Pin()
    p2 = Pin()
    turn = Revolute(axis=(0, 0, 1), range=(0, Bound(
        lambda turn, a, b: 90 * (abs(a) <= 0.05) * (abs(b) <= 0.05),
        reads=(p1.lift, p2.lift))))
    key = Key(insert=Prismatic(axis=(0, 0, 1), range=(
        Bound(lambda insert, turn: -60 + 60 * (abs(turn) > 0),
              reads=(turn,)), 0)))
```

The first lower bound is the last seated ratchet tooth. The plug's upper
bound lets it turn only while both pins clear a window, and the key's
lower bound captures it at full insertion while the plug is turned. A
`Bound`'s expression is applied to the joint's own coordinate FIRST and
then to each read in the order `reads` states them, and returns a number
or an expression in `machinome.math`'s vocabulary. Reads are named as a
relation's ends are — a joint or port the class body owns, a path through
child declarations, a driver of the class, or a moving mate — and are refused at class
definition by the same rules (no list-held child, no `.repeat()`, no
sideways driver read) plus one: never the bounded coordinate itself.
Reads resolve against the joint's DECLARER: the node for a class-body
joint, the declaring parent for a site joint (`key = Key(insert=...)`
above reads `Plug`'s own `turn`), or the declaring assembly for a mate's
generated joint. A moving mate read names its generated or referenced child's coordinate,
not a second retained value on the assembly; naming both that mate and
its child joint cannot evade the self-read or duplicate-read refusals.
Declare the joint in the body whose subtree holds everything it reads.
A `Bound` that returns a plain number
or never uses a read it declares is refused at simulation construction,
and so is a read of a plain port or derived coordinate — a bound reads
the state; read the joint the port follows. A callable INSIDE the pair
reads coordinates; a callable for the WHOLE `range`,
`range=lambda node: (lo, hi)`, reads the realized declarer as before.

At numeric binding, a one-argument bound is evaluated at the proposed
value. A `Bound` with reads is not judged at bind time — its reads are
bound in solver order — but when the enumeration closes, over the values
then bound: an impossible pose raises `JointRangeError` naming the joint,
the value, the evaluated bound and every read with its value, and a read
left unbound or symbolic is not judged. In a running simulation a
one-argument bound is compiled and evaluated at the committed value at
the start of each tick, then held fixed for that tick; a `Bound` with
reads is a CONSTRAINT evaluated along the tick's path (see "Running
simulations"). An invalid/reversed evaluated pair is refused by name.
Under a run, travel that would exceed a joint range stops the pushing
inputs at the bound; it does not fail as an out-of-range pose. Under a
CLOCKED root a range is a stop that clips the request's path before any
event is located (see "Clocked simulations"). The driver's
own range remains presentation metadata under every root (see "Running
simulations").

**An assembly may add a stop to an existing descendant joint:**
`child.turn.constrain(range=(lo, hi))` in its class body intersects that
joint's original range without replacing its axis, anchor, unit, order or
coordinate. Each side uses the range vocabulary above, with structural
values and `Bound.reads` scoped to the assembly stating the constraint.
Constraints are inherited additively; they are not removable overrides.
A moving mate is also a target, bare in its declaring body
(`turn.constrain(range=(0, 90))`) or by a descendant path
(`drive.turn.constrain(range=(...))`); its generated or referenced child joint receives
the stop. A rigid mate, port, driver, grouped or multi-coordinate target,
ordinary own joint, wholly unbounded range, or empty numeric intersection
is refused. Inherited paths are rechecked, never silently dropped.

**A joint may be declared where a child is placed (ADR-098):** a shared
catalogue class that carries no joint of its own — a bought bearing, a
fastener, `GearLockScrew` — is given one by the site that places it,
passed as a KEYWORD:

```python
screw = ZScrew(turn=Revolute(axis=(0, 0, 1)))
gear_screws = GearLockScrew(orbit=Revolute(axis=(0, 0, 1))).repeat(2)
```

`axis`, `at` and every further point are read in the DECLARING PARENT'S
OWN frame this time, never the child's, and `at` defaults to `(0, 0, 0)`,
the **parent's** own origin — the opposite of a class-declared joint's
default and the same sentence: the declarer's own origin. A child the
parent TRANSLATES therefore SWINGS about the parent's origin, not its
own, unless `at` names the child's own placement; that is the whole
point, not a hazard — it lets a class that knows nothing about where it
will be placed carry no anchor at all wherever the parent's own origin
already is the line (a motor shaft, a fork pivot, a drive axis). An
`Orbit`'s `carries` keeps its asymmetry here too: WRITTEN at a site it is
a point of the parent's frame, like `at`; DEFAULTED it is still the
CHILD's own origin, never the parent's, so the two defaults never
collapse onto the line and the derived radius is never forced to zero.

A joint passed this way is told apart from a wiring by the VALUE, never
by the keyword or by where the code sits: a coordinate the DECLARING
class already owns is a wiring, exactly as always (see "Passing a
coordinate down" below); a fresh `Revolute(...)`/`Orbit(...)`/`Free(...)`,
built right there in the argument list and belonging to no class yet, is
a site declaration; one declared on some THIRD class is refused. It is
NOT a parameter and NOT identity: the keyword never reaches the child's
constructor and never enters its build identity, so two children of one
class differing only in the joints their sites passed still key one
artifact. A site joint of a name the child's class already declares
REPLACES that declaration WHOLE — axis, anchor, unit, range together —
and keeps that name's slot in the composition order; a site joint of a
new name is appended after every class-declared joint, in keyword order.
The realized child is an instance of a SPECIALIZATION of the declared
class, built once per declaration site and shared by every child (and
every `.repeat()` copy) that site realizes: `isinstance` against the
written class holds, `type(x) is C` does not, and every enumerator that
reads a class — `declared_joints`, `declared_ports`, a relation's path —
sees the site's joint exactly as it would a class-declared one, under the
written class's own name, module and file.

A site joint MAY be passed to a `.repeat()` or a list-held declaration:
ONE declaration serves every copy, resolving the SAME arguments once
against the declaring parent, and each copy's own operations are carried
through ITS OWN rest placement — so one parent-frame axis, no anchor, no
sign, no index, produces opposite local axes at two opposed placements
(a mirrored roller pair, a mirrored belt-guide pair) with nothing written
per copy. A relation may still name the coordinate through the repeat
exactly as a class-declared one: `eccentric_shaft.spin.drives(
eccentric_bearings.orbit)`. A callable given for a site joint's argument
is handed the realized DECLARING PARENT (never the child, and never a
`.repeat()` copy's `index`, which does not exist yet when a site's
arguments resolve). **A site value is the line in the parent's frame
where the child FINALLY rests, after every rest operation the parent
applies to it** — so when one of those operations is conditional (a wrist
that may be pre-presented, a lid that may be flipped), a plain literal is
silently wrong for the branch it did not anticipate and the argument
needs a callable of the parent instead, reading the same condition the
parent's own `render()` does.

Refused by name at class definition: a site keyword naming a port, a
parameter, or any other attribute the child already answers to; a joint
declared on some third class; two site joints of one name; a site joint
and a wiring naming the same coordinate. The one thing a site joint costs
that a class-declared one does not: its operations are carried through
the inverse of the child's own rest placement before they are applied, so
a body whose rest placement carries a value the framework cannot evaluate
numerically refuses a SITE-declared joint by name — where a class-declared
one on the same body would not.

**Frames and mates (ADR-147, ADR-148, ADR-150, ADR-151, ADR-152, ADR-153, ADR-154):** a joint whose line does not pass through the
moving part's origin is otherwise stated twice — a rest placement the
parent's `render()` computes by hand and a joint the child restates in its
own frame, kept in agreement by shared constants. A **frame** is the part's
own statement of one connector, in its own rest frame, and a **mate** is one
sentence in the assembly that holds both parts, written from the frame that
MOVES:

```python
from machinome.node.assembly import AssemblyNode
from machinome.node.frames import Frame
from machinome.motion.joints import Revolute

class Forearm(AssemblyNode):
    hinge = Frame(at=(0, 0, 81.5), z=(0, 1, 0), x=(1, 0, 0))   # the elbow bore

class UpperArm(AssemblyNode):
    reach = Length(160)
    elbow_pin = Frame(at=(0, reach, 68), z=(0, 0, 1))        # the fork's elbow line

    forearm = Forearm()

    elbow = forearm.hinge.on(elbow_pin, Revolute(range=(-135, 135)))
```

`Frame(at=(0,0,0), z=(0,0,1), x=None)`: `z` is, by default, the line a
revolute turns about (a freedom may state its own, below), `x` fixes the
attitude about it — and therefore the ZERO of the mate's coordinate; left out, `x` is the next principal axis after a
principal `z` (`+X` for `+Z`, `+Y` for `+X`, `+Z` for `+Y`, negated for a
negated `z`), and a `z` along no principal axis must state its `x`.
Supplying both directions explicitly retains full floating-point precision:
normalize z, project/normalize x across z, then y=z×x, without component
snap. Even explicitly writing default `z=(0,0,1)` counts; `Frame(x=...)`
with z omitted keeps the snapped path, as does omitted x or `x=None`.
There each direction snaps as a whole: one whose every component is within
1e-9 of 0, 1 or -1 is that principal axis in integers, and in any other
direction only the components within 1e-9 of 0 become 0, so a direction a
few millionths off an axis stays unit (`snap-keeps-the-triad-unit`). A
joint's axis snaps by the same rule. Principal inference and zero/parallel
refusals are unchanged; the final mate angle/axis snap is unchanged; no
precision flag is added.
Arguments follow the joint argument rule (numbers, tokens, formulas, or one
callable of the realized node), resolve to numbers when the declarer is
built, and are neither identity nor geometry. `declared_frames(cls)` and
`declared_mates(cls)` enumerate them off the class. No `render()` places
`forearm`, and `Forearm` declares no `elbow` joint: the mate COMPILES, at
realization, to three things this page already describes —

- the forearm's **rest placement**, `hinge` onto `elbow_pin` whole triad onto
  whole triad (here `rotate(90, [1,0,0])` then `translate` to
  `(0, 241.5, 68)`), applied after `render()` exactly as if written there;
- a **joint on the forearm**, `Revolute(axis=hinge.z, at=hinge.at)` in the
  forearm's own frame — or about the line the freedom states, below — a
  class joint of the forearm placed after the joints its class declares
  itself; the forearm keeps its name and build identity;
- a **coordinate on the arm** under the mate's name: `arm.elbow` reads and
  binds as a joint's coordinate, `declared_ports` reports it, and a relation
  (`elbow.drives(belt.travel, ratio=...)` in the arm's body,
  `angle.drives(arm.elbow)` or `art3.drives(shoulder.art2.elbow)` from
  above) or a derived coordinate names it as any other end. The forearm's
  joint is bound through it and through nothing else: binding
  `arm.forearm.elbow` by hand or by a relation is refused naming
  `arm.elbow`. Left unbound, the forearm rests at the mate's placement.

The **fixed end** is a frame of the assembly itself, by its bare name, or
`<child>.<frame>` of another directly declared child that does not move (a
sibling does not carry a sibling, so a fixed end on a child with any joint
is refused). The **moving end** is a frame of a directly declared child.
The **freedom** is a fresh `Revolute` or a fresh `Prismatic`, a declaration
path to that moving child's existing scalar joint (below), or left out for a
part that is simply held. For a FRESH freedom, a design's connectors are attachment
frames and the line a part turns about need not be the connector's `z`, so
the freedom may state its own line, `Revolute(axis=(0,0,1), at=(0,0,0))`:
`axis` is three numbers or one function of one argument, `at` three numbers
(no tokens or formulas in either, and no function `at`), read in the
MOVING part's own frame, each left out taking the moving frame's `z` or
origin; `at=(0,0,0)` written is the part's origin, not the frame's; the
frames still fix the rest placement and the zero, the freedom only the line
(ADR-148). Its range is a pair whose sides are numbers, `None`, functions of
the coordinate's own value, or `Bound(expression, reads=(...))`, or one
function of one argument returning such a pair. A function on the freedom is called ONCE, with the realized ASSEMBLY
that states the mate — the node whose class body wrote it, never the
moving part — as the assembly builds that child, in the state a
site-declared joint's callable sees (parameters resolved, `check()` run,
earlier children built, nothing rendered); its result is taken exactly as
the numbers would be and refused, naming the assembly, the mate and the
argument, when it is not; the class reads return the function as written,
and no read gives the numbers it returned for a built assembly (ADR-150).
For a `Bound`, the implicit first argument is the generated joint's own
coordinate and its reads resolve against that ASSEMBLY, not the child.
This applies to written Bounds and Bounds returned by the whole-range
function. Read values are delayed until the complete tree exists, so a
later sibling can be read. A moving mate may itself be a read; a rigid
mate has no coordinate and is refused. Geometry remains in the moving
child's frame: assembly-scoped reads do not change its axis or anchor.
So a handed design states one mate for both sides, beside a frame that is
a function of the same node:

```python
class Mount(AssemblyNode):
    left = Flag(False)
    pin = Frame(at=lambda node: (0, 62.5 if node.left else -62.5, 0))
    link = Link()
    turn = link.origin.on(pin, Revolute(
        axis=lambda node: (0, 1, 0) if node.left else (0, -1, 0),
        range=lambda node: (-200, 80) if node.left else (-80, 200)))
```

A mated child whose freedom states a function is built by its assembly
and by nothing else: built on its own, it is refused by name.

**Reference an existing child joint** when the child already owns the motion:

```python
from machinome.node.assembly import AssemblyNode
from machinome.node.frames import Frame
from machinome.motion.joints import Revolute

class Dial(AssemblyNode):
    axle = Frame()
    turn = Revolute(axis=(0, 0, 1))

class Register(AssemblyNode):
    ones_seat = Frame(at=(10, 0, 0))
    tens_seat = Frame(at=(20, 0, 0))
    ones = Dial()
    tens = Dial()
    ones_mount = ones.axle.on(ones_seat, ones.turn)
    tens_mount = tens.axle.on(tens_seat, tens.turn)
```

The frames place each child; `ones_mount` references the SAME `ones.turn`
joint, not a new joint named after the mount. Its name, declaration order,
axis, anchor, range, unit, defaults, bindings and retained state stay intact.
A class-body joint still resolves its arguments and Bound reads against the
child; a site joint still resolves them against its declaring parent. The
mate neither reinterprets those arguments as a fresh freedom nor changes a
site joint's parent-space line. No extra assembly port, identity binding or
bank entry is created; `declared_ports(Register)` omits these handles.

On an instance, `register.ones_mount` is the original child's bound coordinate;
reads and writes use its existing binding path, including the usual refusal
of direct writes while a run owns the state. In declarations, the handle can
be used in relations, derived expressions, wiring, Bound reads, constraints
and `coordinate=` controls; it resolves to the same end as `ones.turn`.
Using both spellings cannot evade duplicate-end, writer or self-read checks.
An ordinary retained law may still read its own original joint; a Bound
may not. Existing child bindings remain valid and are not replaced by an
exclusive assembly-port binding as they are for a fresh freedom.

This form requires a declaration path to a scalar `Revolute` or `Prismatic`
on the exact directly declared moving child, including a site-declared joint.
Not a string, bare `Dial.turn`, whole child, port, driver, derived coordinate,
another child or a deeper path; not `Orbit`, `Free`, a list or a repeat.
It does not relax the fixed-end, one-mate-per-child or inheritance rules.

A **rigid mate** leaves the freedom out, `bolted = servo.ears.on(servo_seat)`,
for a bought part that is simply held: it places the child exactly as any
mate does — connector onto connector, one rotation then one translation
after `render()` — and compiles to nothing else: no joint, no
specialization of the child's class, no coordinate, no wiring. It is named
like every mate, `declared_mates` reports it with `freedom` `None`, and
reading it on a built assembly yields the declaration; binding it, naming
it as a relation's end or a wiring source, or reading it by path from above
is refused naming the mate. A held part keeps its own joints, children and
mates inside the placement, and the fixed end still does not move: a
sibling does not carry a sibling, so a bought part is declared in the class
of the printed part that holds it and rides because it is that part's
descendant (ADR-152).

A **`Prismatic` freedom** slides the child instead of turning it, under the
same rules save one: it STATES its `axis` (three numbers or one function of
the assembly, in the moving part's frame), as a `Prismatic` anywhere must —
only a `Revolute` freedom may leave its axis to the moving frame's `z`;
`at` is the `Revolute`'s (three numbers, left out the moving frame's
origin), its `range` is in its own unit (`'mm'`), the mate's coordinate is a
translational port in that unit, the frames still fix the rest placement and
the zero, and the slide publishes as the translation a class-body
`Prismatic` publishes (ADR-151). A gripper's mimic is a relation between the
two mates' coordinates on the palm:

```python
class Palm(AssemblyNode):
    left_seat = Frame(at=(81.7, 21.0, 0))
    right_seat = Frame(at=(81.7, -21.0, 0))
    left = Finger()
    right = Finger()
    left_travel = left.origin.on(left_seat, Prismatic(axis=(0, 1, 0), range=(-11, 20)))
    right_travel = right.origin.on(right_seat, Prismatic(axis=(0, -1, 0), range=(-11, 20)))
    left_travel.drives(right_travel)
```
Refused by name at class creation: a mate on a non-assembly; a moving end
that is the assembly's own frame; either end through more than one child, a
list or a `.repeat()`; a fixed end on a child that can move; a second mate
on one child (a loop); a mate never assigned a name; a freedom that is not
a fresh `Revolute` or `Prismatic` or the supported child-joint reference
(an `Orbit`, a `Free`), or a fresh `Prismatic`
freedom without an axis (its own constructor refuses it, before any mate),
or a fresh freedom whose stated `axis` is neither three numbers nor a
function, or whose stated `at` is not three numbers (a function `at`
included), or whose stated `axis` has no length, or whose range holds a
parameter; invalid Bound read scope, self reads or duplicate reads;
a bare rigid mate never assigned a
name; for a fresh freedom, a mate name the moving child already answers to.
Refused when the assembly is built: a freedom's function that raises, or
returns what the same argument written in numbers would refuse, including
invalid reads in a returned Bound. Refused
when the assembly renders: a `render()` that also places a mated child. A
mate publishes nothing new — existing operations and, for a fresh freedom,
a binding, at the version the
same machine without mates declares — and the viewer draws no connector
yet.

**Reading them back.** `resolved_frames(node)`, from `machinome.node.frames`,
reads a BUILT node's frames as numbers, `{name: ResolvedFrame}` in
declaration order — `at` (three floats), unit `x`, `y`, `z` and `rotation()`
(a 3×3 whose columns are `x`, `y`, `z`). Supplying both directions explicitly
retains normalized/projected/cross-product precision without component snap,
including explicit default z. With z omitted or x omitted/None, each
direction snaps as a whole (exactly a principal axis when every component
is within 1e-9 of 0, 1 or -1, otherwise only its near-zero components made
0), so every resolved direction is unit to 1e-12. This is the
same cached basis mates compose, not a display-only adjustment. A joint's
axis snaps by the same rule; the final mate snap stays unchanged. Read
these objects, never
assign; no second resolution, so a callable argument is not called again.
Refused by name on a class (`declared_frames(cls)` gives the declarations),
on anything that is not a realized node, and on a read before the node's
frames resolve (from `check()`, or from a joint or frame callable). A mate is
read OFF THE CLASS: `declared_mates(cls)[name]` has `name`, `moving.written`
(`'<child>.<frame>'`), `fixed` (a reference with `.written`, or the
assembly's own `Frame` with `.name`) and `freedom`. For a referenced joint,
`freedom` is the original declaration path, with `.written` such as
`'ones.turn'`; for a rigid mate it is `None`. For a fresh freedom it holds
`axis` or `None`; `at`
only together with `anchor_written`, else the anchor is the moving frame's
origin; `range`; `unit`. The line a fresh-freedom mate turns about: `freedom.axis`, else
the moving frame's resolved `z`; through `freedom.at` when `anchor_written`,
else the frame's resolved `at`. `described()` is not a contract.

**Relations** say that one coordinate's motion IS another's, stated with
`drives` in a class body — no import needed for the verb itself, imported
names come only from `machinome.motion.couplings`:

```python
power.drives(centre, law=going_train)
anchor.turn.drives(pendulum.swing)
elbow_pulley.turn.drives(elbow_belt.travel, ratio=PITCH_ARC)
tilt.drives(chassis.pose.pitch)                    # one coordinate of a Free
earth.drives(earth_beads.travel, law=earth_lift)   # broadcasts over a .repeat()
```

Either end may be a port, a joint, a child declaration (standing for its
class's ONE joint; refused by name if that class declares none or
several), a path through declared children, a derived coordinate, or — as
the SOURCE only — a `Driver`. A path through a `.repeat()`ed child is a
**broadcast**: it resolves to one relation per realized copy, permitted as
the DRIVEN end only and refused by name as a source; a path through a
list-held child, or through two repeated declarations, stays refused. A
path that stops on a multi-coordinate joint, or names a coordinate such a
joint does not own, is refused listing what it does own. Direction is
MECHANICAL (`a.drives(b)` says what turns what); which way it is SOLVED is
decided per run from whichever end is actually bound — forward through the
law, backward through its inverse — with nothing reordered by hand.

`ratio=`/`offset=` are shorthand for `Affine(ratio, offset=0)` (`driven =
ratio * driver + offset`), self-inverting unless `ratio` is numerically
zero; under a broadcast they resolve ONCE against the declaring instance
and every copy shares that one `Affine`. `law=` is a callable of two
arguments — driver first, driven second — called exactly ONCE per relation
(once per COPY under a broadcast) at realization, with the two realized
nodes that OWN the coordinates, so it may read a built library object, a
resolved parameter, or a broadcast copy's own `index`; it must return an
object with `forward(x)` and, if the relation is ever solved backwards,
`inverse(y)` — a plain function or lambda is taken forward-only. `ratio=`
or `offset=` given together with `law=` is refused at class definition.

Three refusals keep a wrong drive network from becoming a pose, each its
own error kind from `machinome.motion.couplings`, each naming the node
paths and the relation as written: `UnreachedCoordinate` (nothing bound
either end, or for a relation of several sources, exactly the sources
still unbound); `DoublyBound` (something else — the author's `simulate()`,
a wiring, or another relation, even one that would give the same value —
already bound it); `NotInvertible` (the driven end is the bound one and
the law has no inverse, or the relation is one copy of a broadcast or
names several coordinates at an end, either of which is NEVER read
backwards whatever its law offers). A **derived coordinate**
(`relative_elbow = art3.elbow - shoulder`, `left = wrist + 2 * tool`) is a
linear formula over coordinates — `+`, `-`, unary `-`, and scaling by a
number or a declared parameter, nothing else — itself a coordinate of the
class, reported by `declared_ports` under its own name; a product of two
coordinates, or any nonlinear function of one, is refused where it is
written. It solves from its terms when all are bound, and for its one
remaining term when it is bound itself.

**Resolution is a whole-tree fixpoint (ADR-099).** Every assembly's
relations are still ATTEMPTED at the end of that instance's own simulate
phase, parents before children, so a parent's relation reaching a
coordinate by path still binds before the reached descendant's own
relations run. What one instance's own attempt cannot yet reach is
DEFERRED rather than refused, and resolved once every assembly in the
tree has had its phase — which is what lets a relation be stated inside
the class that actually owns it (a going train chained inside `Train`,
only the escapement bound two levels up in `Movement`) instead of
hoisted, duplicated, or re-sourced from a driver to route around a
per-instance-only solve. An ANCESTOR may source from a coordinate a
DESCENDANT's own relations solve, and it reads fresh on every re-pose, not
the previous enumeration's stale value. `DoublyBound` is never deferred: a
contradiction is not a question of timing and is raised the instant it is
found. A subclass may REPLACE a base's NAMED relation
(`drive = free_run.drives(Actuator.rotor.spin, ratio=1.0)` on a subclass
that assigns the name `Actuator.drive` used), keeping the base's position
in the solve, by the same rule a redeclared joint already follows; a bare
relation, or one whose name no base used, stays additive.

**A read of a coordinate its own relation, a derived formula or a wiring
is going to bind is refused by name — `PrematureRead`, from
`machinome.motion.couplings` — never a silent empty slot**, because
`simulate()` runs before that class's own relations are solved and a
descendant's after that. The message names the coordinate, the reading
class and the binder. The ordinary rest-default guard is NOT refused by
this rule: `if self.coordinate.value is None: self.coordinate = default`
reads a slot the AUTHOR itself then binds, and that is a rest default, not
a mistake — the same case as always, for a joint's own coordinate or a
class's own derived coordinate alike. And it is now genuinely safe to
write on every run: a coordinate a relation, a wiring, or the AUTHOR'S OWN
`simulate()` bound is cleared, value and motion together, at the start of
that assembly's NEXT phase, so the guard finds the coordinate unbound and
rebinds and re-places the body on every enumeration rather than standing,
from the second run on, at a stale number with no operation left to show
for it. Under a running simulation the run-owned slots survive this
clear: the guard initializes the rest pose, then leaves those slots alone.

**A relation may name several coordinates at each end (ADR-100).** A
source group is written with `&`, free on every declaration that carries
`drives` and chaining flat (`x & y & z` is one group of three, never
nested); a driven group is written as a tuple, exactly as it already
reached the framework, or with `&` as well:

```python
(count & next_count).drives(sautoir.pawl.swing, law=pawl_deflection)
(x & y & z).drives((rod.spin, rod.lean, rod.swing, rod.rise), law=delta_rod)
(x & y).drives(towers.height, law=delta_carriage_law)   # several sources, one driven end
```

The law's two arguments are SHAPED by the sentence, never spread one per
end: a side naming one coordinate hands that coordinate's realized OWNER,
exactly as a one-to-one relation always has; a side naming several hands
the TUPLE of their owners, in the order written — a six-source law still
takes two arguments, never eight. `forward` is called with one positional
argument per SOURCE, in written order, and returns the driven value
itself for one driven end, or a SEQUENCE of exactly as many values, in
written order, for several; a return with no length, that is text, or of
the wrong length is refused by name at the moment it is applied, naming
the relation, the law, the driven ends as written and what came back. A
relation naming several coordinates at either end is read FORWARD ONLY,
whatever its law offers — the same reason a broadcast is: recovering
several sources from several driven values means comparing or solving
values, which the framework does not do — so `ratio=`/`offset=` and the
bare default law are refused with a group on either side; such a relation
always carries a `law=`. Guidance: write a DERIVED coordinate when the
combination is linear and keep both directions; write a multi-source
`law=` only when it is not, and accept losing the reverse.

**A committing relation writes states at an event (ADR-125).** `commits`
sits beside `drives`, on the same ends and the same `&` groups, with the
same flat chaining and the same missing-parentheses refusal:

```python
from machinome.math import floor
from machinome.units.label import Label   # the class body binds `units`

def strokes(sources, targets):
    return lambda crank, units, tens: floor(crank / 360)

def advance(sources, targets):
    return lambda crank, units, tens: ((units + 1) % 10,
                                       (tens + (units == 9)) % 10)

class Counter(AssemblyNode):
    crank = Driver(default=0, unit=Label('deg'))
    units = State(default=0, range=(0, 9), dtype=int)
    tens  = State(default=0, range=(0, 9), dtype=int)
    units_dial = Dial()                    # declares turn = Revolute(...)
    tens_dial  = Dial()

    (crank & units & tens).commits((units, tens), at=strokes, law=advance)

    units.drives(units_dial.turn, ratio=36.0)
    tens.drives(tens_dial.turn, ratio=36.0)
```

Every TARGET is a `State`, written as a tuple or with `&`; anything else
is refused at class definition naming what it is instead, and a target
named twice in ONE relation is refused on its PATH AS WRITTEN — never on
the local name, which is what lets one line write `w0.digit`, `w1.digit`
and `w2.digit` of three children of one class. Every SOURCE is a `Driver`
or a `State` (and, under `Time.elapsed()`, the clock); a port, a joint
coordinate or a derived coordinate as a source is refused at class
definition saying to name the drivers and states the port follows. A
source group MAY name a target of the same relation, which is a READ of
that target's pre-event value.

`at` and `law` are both REQUIRED and both follow the existing law-factory
protocol: each is `(sources, targets) -> callable`, called exactly ONCE at
realization with the realized owners (one owner for a side naming one
coordinate, the tuple in written order for a side naming several),
returning a callable over the sources' VALUES, one positional per source
in written order. Neither is handed an event object or any mutable
per-tick state. `ratio=`/`offset=` are refused, and a `.repeat()`
broadcast on either side is refused by name.

- **`at` is exactly ONE jump node** — `floor(x)`, `ceil(x)`, `sign(x)`, or
  a comparison. A sum of jump nodes, bare arithmetic, and `a % b` are each
  refused at simulation construction saying one event is one surface
  family and two are two committing relations. Its level must be AFFINE or
  KINKED in each moving input; a level the input CURVES is refused at
  construction naming the relation, the input and the primitive.
- **Only RISING steps fire.** A mechanism that commits on the other edge
  negates its own level, `floor(-crank / 360)`.
- **`at` may read the state it commits.** The Curta's clearing threshold
  is a function of the digit the dial stands at, so the surface MOVES with
  the value it writes — which is why the solver re-locates after each
  commit.
- **`law` is an expression over its sources**, inspected as a running law
  is (raw text and calls outside `machinome.math` refused naming the
  relation). Because a commit is evaluated at ONE POINT and never
  integrated, every jump primitive MEANS what it says and nothing is
  subtracted: `floor(crank / 360) % 10` is a digit, where a running law of
  that shape is refused as arithmetic. NOTE that `%` in a commit law is
  PYTHON's floored remainder, because the clocked executor calls the
  Python callable — and the published document desugars it to say so, as it
  does in a law that places a part, a `simulate()`, a `render()` or a
  colour's condition: `crank % 360` is 340 at −20 in the simulation and on
  the page. That joint's own `range` still compares −20.
  `law` returns one value for one target, or a sequence of exactly as many
  values as there are targets in written order; any other shape is refused
  naming the relation, the law, the targets and what came back.
- **Native in, native out.** A law reads and returns NATIVE values; a
  return is never passed through the design-unit conversion a move target
  takes. A `dtype=int` target takes the nearest whole NATIVE unit, rounded
  ONCE at the commit, HALF TO EVEN; a target with a `scale` and no `dtype`
  takes what the law returned, unrescaled.
- **SEVERAL relations may write one state** — a register digit written at
  the stroke end and again at the clearing reach is two events, two
  inputs, and one `at` each. What is refused is two answers at ONE
  landing, and that is a judgement of the REQUEST (below).
- A relation NO REQUEST can reach — every source a state, so nothing a
  request moves enters its level — is refused at simulation construction.

**Passing a coordinate down** hands a child a port or joint the parent
already owns, by naming it as a keyword the child class declares:
`wheel = Arbor(turn=turn)`. This is a WIRING, not a parameter: absent from
the child's parameters and its identity, rebound from the parent's end
after every parent `simulate()`, refused at class definition when the
child cannot receive it, and a wired coordinate has exactly one binder —
binding the child's end by hand in the declaring parent is refused. A
joint owning several coordinates cannot be wired whole, and none of its
dotted coordinate names is a wiring keyword.

**Instructions** are declared moves, in an `instructions` dict on the
assembly that owns the move, in design units:

```python
instructions = {
    'Home': Instruction({'x_axis.position': 0.0, 'y_axis.position': 0.0},
                        duration=2.0),
    'Advance': Instruction(by={'x_axis.position': 5.0}, duration=0.2),
}
```

`Instruction(targets=None, duration=None, *, by=None)` requires exactly
one mapping: `targets` states destinations, `by` states relative travel
from the current input values. Supply a finite nonnegative duration in
seconds; a simulation requires whole ticks. Names resolve relative to the
declaring assembly, so a child instruction targets its own subtree.

Under an undeclared or looping root, triggering ramps from the current
values and a new trigger replaces the ramp; only absolute instructions
publish as viewer buttons. Under a running root, both forms publish in
version 5 and `sim.trigger(name)` returns a tuple of move handles. All
target inputs are checked for ownership before issuing commands; an
already-owned input refuses the instruction rather than replacing its move.
Under a CLOCKED root an instruction is ONE REQUEST (ADR-129): `by=`
is `sim.move(id, by=travel)`, `targets=` is `sim.move(id, to=value)`,
and `sim.trigger(name)` makes it and returns the `Request`. It names
exactly ONE driver — two drivers, none, or a STATE are refused at
simulation construction, so no document ever carries an instruction a
consumer cannot play. `duration` is not read by the machine: it says how
long a consumer DRAWS the transition. The request already happened when
`trigger` returns; the viewer draws it over `duration` (see "Version 8
in the viewer").

**Controls** put a request on the PART instead of a panel button, in a
`controls` dict beside `instructions`, on a root declaring
`Time.running()`:

```python
controls = {
    'units dial': Button(units.input.dial, 'Add one'),
    'turn units': Turn(units.input.dial, units_entry),
}
```

`Button(part, instruction)` is a press submitting that named instruction;
`Turn(part, input)` is a drag about the rotational coordinate the part
rides; `Slide(part, input)` is a drag along its translational coordinate.
Both issue relative moves on `input`. A `Button` can name a sliding part
as readily as a turning one. A control MOVES NOTHING ITSELF and carries
no state: it names a request the run already accepts, so ownership,
admission, stops and outcomes are exactly what `trigger`, `move` and
`rate` state, and a blocked drag reports blocked with no hidden backlog.

`part` is a NODE, written the way a relation's path ends are —
`units.input.dial`, a declared child or a path of declared children
through one — never a coordinate and never a driver. A drag's `input` is
the `Driver` DECLARATION, not a qualified id string; a child's driver is
reached by declaring the control on that child, exactly as an instruction
over it is. Controls qualify through the declaring node's instance path
(`column.dial`), and a button's instruction qualifies with it, so it is a
key of the tree's instruction table by construction. `controls` is a
reserved name on a node class: a mistyped table is never silently inert.

All three controls accept the optional keyword `coordinate=`. Omit it
when the nearest ancestor-or-self posing the touched part has exactly
one joint owning one run-banked coordinate. When a body both lifts and
turns, explicitly select each freedom by its joint declaration, using
the same path notation as a relation's end:

```python
# crank.turn is Revolute; crank.lift is Prismatic. The declared drivers
# rotation and elevation must already drive those respective joints.
controls = {
    'turn crank': Turn(crank.handle, rotation, coordinate=crank.turn),
    'lift crank': Slide(crank.handle, elevation, coordinate=crank.lift),
    'one revolution': Button(crank.handle, 'Turn once',
                             coordinate=crank.turn),
}
```

`coordinate=` names a JOINT declaration or a moving MATE, not a
coordinate-id string or a `Free` component. A mate may be bare in the
declaring body or reached through child declarations; selection resolves
to its generated or referenced child joint and the body that joint poses.
For example, `Turn(crank.handle, rotation, coordinate=turn)` selects the
assembly's `turn = crank.spindle.on(seat, Revolute(...))` mate even when
the crank also has a lift joint. A rigid mate is refused.
It may select a joint farther up the touched part's
ancestry than inference would choose, but never one on another branch.
The selected joint must own exactly one coordinate that the run banks;
selection neither creates a joint nor changes the mechanical program.
An inherited selection follows the effective named joint after a
subclass or declaration-site override, including a replaced child along
its path. Axis, pivot, units and domain come from that effective joint.
This does not admit a foreign same-named joint, unpack a `Free`, or make
a `Slide` valid after its selected joint becomes rotational.

The geometry and ratio are not declared. The axis and the point the part
turns about are read off the tree, being the values that joint's own
placement used; and `per_unit` — the
coordinate units the part moves per design unit the input travels — is
MEASURED from the compiled program at the rest bank, with that input
displaced a little each way and nothing else moved. It is a reading AT
REST: a law whose response to that input changes with state makes a drag
looser, never wrong, because the part is posed only by what the run
commits. Declaring the ratio would repeat a relation the program already
holds.

Every mistake is refused where its facts exist. At class definition: a
part the declaring class does not hold, a misspelt path segment, a
coordinate or a driver written where a part belongs, a repeated or
list-held child, a drag over a driver that class does not declare, a
`coordinate=` that is not an owned joint or moving-mate declaration/path, and a
`controls` value that is not a table of controls. When the tree is
enumerated or the program compiled: a `Button` naming no declared
instruction, a part no run-owned coordinate poses, a posing node declaring
several joints without a selection, a joint owning several coordinates,
a selection reaching sideways, a `Turn` over a non-rotational coordinate,
a `Slide` over a non-translational one, or a drag whose input does not
reach the coordinate (naming the inputs that do). A control under a root
that does not declare `Time.running()` is refused when the simulation is
constructed and again at publication — a CLOCKED root included, so a
version 8 document never carries a `controls` key. At publication: a drag whose input
moves the part by nothing at rest, one whose two readings disagree, or a
selected placement that cannot be identified as a complete, contiguous,
ordered block. Missing, truncated, duplicated or reordered placement
operations are refused; do not repair them by hand-authoring a span.

A version 5 document publishes a `controls` table beside `instructions`,
keyed and ordered by qualified name: `kind` (`"button"`, `"turn"` or `"slide"`),
`part` and `joint` as node-name paths, `instruction` or `input` with
`per_unit`, `coordinate`, `axis` and `origin` (the axis and the point in
the joint node's own frame). A translational or explicitly selected
entry also carries `operation_span: [start, end]`, the half-open indices
of its own complete placement block in that joint node's `operations`.
A consumer uses the current ancestor transforms and the operations
after that block to frame the gesture; using the whole posed body
would incorrectly rotate an outer slide's axis with an inner turn.
Inferred single-rotation entries retain their previous shape, without a
span. It is ADDITIVE — the version does not move,
the key is absent when nothing is declared, and the compiled program's
`identity` never learns a control exists, so a model that declares one
publishes the same program as before. A control whose part THIS render
omitted is left out rather than refused; the headless browser-snapshot
capture publishes no table at all, as it publishes no instructions.

**An app** puts the model's own React application in place of the
viewer's panel, declared on the ROOT class beside `instructions` and
`controls`:

```python
from machinome.app import App

app = App('app/index.tsx')
```

The value is an `App` whose path is a `.tsx`, `.ts`, `.jsx` or `.js` file
named relative to the file whose class body writes it; any other path (an
absolute path, a `.py`) is refused where the `App` is made. The class
finds its `App` under any attribute name, one per node; a plain string
declares nothing. A subclass inherits it, still relative to the
declaring file. Only the PUBLISHED ROOT's declaration is read: a child
whose class declares an app contributes nothing. The project carries only
the app's own `.tsx`/`.ts`/`.jsx`/`.js`/`.css` files beside the model; an
app imports its own files, `react`, `react-dom` and
`@machinome/viewer/app`, and nothing else. `machinome build` (and so
`develop` and the Studio's build) bundles it through the viewer's `bundle`
operation into the build directory beside `viewer.json`, and the
document's top-level `app` record names `{script, stylesheet}`. An app
that cannot be bundled (a missing file, a file outside the project, no web
viewer, sources that do not build) is recorded as `{refusal: sentence}`,
logged as an error, and the model is still published: `machinome build`
exits 0, and every page shows the sentence over the model.
`machinome export` writes the app's files beside `manifest.json` and
refuses an app that cannot be bundled (exit 1, nothing written);
`machinome export --no-widget` refuses a root that declares an app.
`machinome develop` republishes an edited app in place, without loading
the model again. In this release an app is bundled only from a source
checkout with the viewer's JavaScript dependencies installed; elsewhere
the record is the viewer's refusal.

**Layers** name groups of a machine's parts that a model's app can show
on their own. Define each layer once, in a module of the project, and
import it where a node class declares it, so that no use site spells a
string:

```python
from machinome.layers import Layer

ELECTRICAL = Layer('electrical', label='Electrical path')
MECHANICAL = Layer('mechanical', label='Rotor stepping')
```

`Layer(key, *, label)` takes a non-empty string key, which the document
carries, and a non-empty string label, which a person reads; anything else
is refused by argument name. A layer never changes and equals only itself.
A node class declares the layers it is on with `layers`, one layer or a
non-empty tuple of them in which none repeats, as `layers = ELECTRICAL` or
`layers = (ELECTRICAL, MECHANICAL)`; `layers` is a reserved name on a node
class, and any other value (a string, a list, an empty tuple, a repeated
layer) is refused at class definition, naming the class. A node is on the
layers its class declares and on every layer of every node above it in the
published tree, so tagging an assembly puts all its parts on the layer. A
child or a subclass ADDS layers (a subclass's declaration and a plain
mixin's add to its bases') and nothing removes one. A part fused into a
rigid node and a child omitted from its parent's render are not published
and contribute nothing. A node instance that assigns `layers` is refused
when the model is published, naming the node. Two different `Layer` objects
with one key in one model are refused when the document is produced,
naming the key and both nodes; define the layer once and import it.
A layer is not part of a part's identity: it changes no geometry, artifact
name or piece. The document carries a top-level `layers` list of
`{key, label}` and each node's own declared keys, ADDITIVELY: both are
absent where nothing is declared, no document version moves, and a model
with no layer publishes the bytes it published before. A model's app shows
one layer through the viewer's handle, `show(layer)` and `show(null)`,
which needs viewer API 32; the viewer adds no layer control of its own.
`machinome export --layer KEY` exports the parts of one declared layer
only, with every driver, state and instruction of the whole machine kept,
the tree cut of what is left empty and the controls following it, and a
top-level `layer` in the document (viewer API 33); a model's app reads it
as `useLayers().exported`, the layer's own object, or `null` in a whole
export.

The viewer scopes the driving panel to the focused assembly, with a breadcrumb into
subassemblies; declare a whole-machine move on the root. Versions 1–4 use
driver sliders and absolute instruction buttons. A viewer supporting the
running controls uses nudge, hold-to-jog and instruction buttons with
committed readouts instead of position sliders, and run/pause/step/speed/
elapsed-time/reset transport instead of a seekable timeline. A viewer that
reads the original `controls` table (viewer API 12) also hovers each
declared part, presses it to submit its instruction and drags it round
its inferred rotational axis, reporting a blocked travel where the run
refuses it. Sliding or choosing between a body's explicitly selected
freedoms requires viewer API 13 or later. The framework publishes the
contract; the independent viewer owns picking and gesture affordances.
API 13 consumer work is still in progress at this update, not a released
capability. Check the installed viewer's `machinome viewer` report and test
actual pointer operation, not its package version or export alone.

## Instance surface

- `.rotate(angle, axis)` and `.translate([x, y, z])` append an operation,
  return the node, and chain. Operations apply in order; a node's own
  apply before its ancestors'. `.operations` is the ordered list.
- `.mesh` is a fresh trimesh copy in world coordinates, every ancestor
  operation composed at access time.
- `.stl_file` is the built artifact path (rigid nodes only).
- `.exact` reports whether exact geometry is available (fixed by adapter
  type; an internal node is exact when every child is, and raises before
  its children are linked). `.shape()` returns an exact node's OCCT solid
  in its local frame.
- `.name`, `.children`, `.time` (assemblies only), `.rigid` (by type:
  leaves and fusions true, assemblies and flexible leaves false; not
  settable).
- `.assemble()` then `.build_stls()` prepares an independently created
  node for mesh use. `.set_keyframe(t)`, `.clear_keyframe()`,
  `.set_state(...)`, `.clear_state(...)` as above.
- `.save_checkpoint()` and `.restore_checkpoint()` mark and roll back the
  operations list.
- `.connect(source, sink)` on internal nodes; `.omit()` and `.check()` as
  above; `.shape_tolerance` on a flexible leaf; `.dxf_file` on a sheet;
  on a bent sheet the flat's path is `flat_file, = node.kept_artifacts()`
  and on a bent tube the bend file's `bend_file, = node.kept_artifacts()`
  (no attribute).

**Materials and surfaces.** `from machinome.material import Material,
SurfaceMaterial, Color`. `Material(name, *, density_kg_m3=None,
base_color='#e7e7e7', metallic=0.0, roughness=0.5,
transmission_weight=0.0)` is a part's mass; `SurfaceMaterial(name, *,
base_color='#e7e7e7', metallic=0.0, roughness=0.5,
transmission_weight=0.0, coat_weight=0.0, coat_roughness=0.03,
sheen_weight=0.0, sheen_roughness=0.5, sheen_tint='#ffffff')` a coating on
it, a different kind with no density; `Color('#RRGGBB')` a surface with
only a colour, at metallic 0.1, roughness 0.6, opaque, no coat and no
sheen. The four look parameters are Blender's Principled
BSDF's, by name, meaning, range (0 to 1) and default; `base_color` is sRGB
hex and, where light passes, the tint of that light (clear glass is near
white: `Material('glass', base_color='#eef3f2', transmission_weight=1)`).
A surface's five further parameters are the Principled BSDF's coat and
sheen in Blender 4.0, by name, range (0 to 1, the tint sRGB hex) and
default: `coat_weight` and `coat_roughness`, a clear glossy layer, the
lacquer over a paint (`SurfaceMaterial('lacquered paint',
base_color='#5288a4', metallic=0.15, roughness=0.27, coat_weight=0.5)`);
`sheen_weight`, `sheen_roughness` and `sheen_tint`, a soft rim of light,
as on cloth. A `Material` takes none of them (`TypeError`). Every
parameter is checked where the object is made (`ValueError`). A part
class declares one `Material` and one `SurfaceMaterial` in its class body
under names you choose (`material = GLASS`, `surface = PAINT`), or its
surface as `color = Color('#5288a4')`; they are found by type through bases
and plain mixins, a subclass replaces one by assigning to the same name and
removes it with `None`, and one constant may serve many classes. Two of a
kind, a `Material` under `color`, and a `color` (string, property or
choice) beside a surface declared under another name are refused with
`TypeError` when the class is defined; a material held on an instance
(`self.material = GLASS`) is refused when the model is published, so glass
is a class's, not an instance's. A material changes no geometry and no
artifact; production does not read it, and takes the same `Material` class
in `Printed(material)` and `Sheet(material, thickness_mm=...)`. The old
path `machinome.production.material` gives the same class and is
deprecated: it warns with a `FutureWarning` at the importing line. The
look: the surface over the material, what passes through the product of
what each lets through, the material's colour showing through by what the
surface lets through and the material does not, the finish the surface's,
its coat and sheen included (a material alone has neither);
paint or a `Color` over any material looks like the paint (a `Color` on
glass makes it opaque), and a part that declares neither takes its nearest
ancestor's whole look or is colourless. A look that is not a plain colour
is published as `{base_color, metallic, roughness, transmission_weight}`
in document 16, which viewer API 35 reads; a part that lets light through
is drawn as plain see-through at an opacity of `1 − 0.9 ×
transmission_weight`: nothing behind it is tinted, a highlight on clear
glass is faint, and a press on a control seen through a pane lands on the
pane. A look with a coat (a `coat_weight` above 0) adds `coat_weight` and
`coat_roughness` to those keys, one with a sheen (a `sheen_weight` above
0) `sheen_weight`, `sheen_roughness` and `sheen_tint`, in document 17,
which viewer API 36 reads, drawing them with three.js's clear coat and
sheen: the sheen is plain to see, the coat a crisper highlight that is
faint under the viewer's plain surroundings; a document without a coat or
a sheen is published as before. OpenSCAD draws the colour and an alpha
only, no coat and no sheen.

A `BlenderNode` part shows the material its object has in the file, with
nothing written in Python, as a `SurfaceMaterial` named as in Blender: the
one material its evaluated object's slots hold (one or more slots all
holding it), when it is a Principled BSDF on the Surface of the output
Blender's real-time renderer takes (through reroutes), its Base Color,
Metallic, Roughness, Transmission Weight, Coat Weight, Coat Roughness,
Sheen Weight, Sheen Roughness and Sheen Tint each a plain value, or a
material without nodes (its display colour, metallic and roughness).
Colours are converted from Blender's linear values by the sRGB curve,
numbers rounded to six significant digits. What is read is kept beside
the mesh and shown by every later build; a part never built shows none.
A `color` written in the class body (`None` included: no surface, so the
part takes its assembly's look), a `color` property or a `when` choice, a
colour assigned to the part's `color`, or a `SurfaceMaterial` declared
under any name takes the file's place; assigning `None` does not. A
declared `Material` lies beneath the file's surface by the rule above. An
assembly's look does not reach a Blender part whose object has a
material. What a part's surface cannot carry refuses nothing and is said
as a warning on the logger `node.blender`, on every build that shows the
file's surface: another input set away from Blender's default or fed by a
node (the nine are read without it); one of the nine fed by a texture or
a node, another shader or none on the Surface, a muted link or node,
slots holding several materials or a material beside an empty slot (a
second slot no face uses included: remove it), a Principled BSDF lacking
one of the nine inputs, a value the surface refuses, or a material
Blender could not read (each: no surface from the file). Every Blender
part built before this behaviour is read by Blender once more on its next
build, which then needs Blender.

A color chosen by state is `when(condition, something, otherwise)` over two
`Color`s or other surfaces (`from machinome.math import when`, below). A
numeric condition selects the surface at once; a supported symbolic scalar
retains the condition without Python truth evaluation. `when` over two
`Material`s with a symbolic condition is refused: a part's mass does not
change with state. Assign in `simulate()` where a resolved observation is
available, for example `self.glass.color = when(self.energized > .5,
Color('#ffd978'), Color('#e5dfce'))`. `when` over two six-digit hex strings
still works, publishes the same bytes and is deprecated, warning once at
its line. The same body keeps its geometry, physical
identity and calculations; reset, restore and replay recompute its color from
standing state, with no retained appearance history. This is visual color,
not emitted light. Conditional live publication requires document 14 and a
reader supporting it, viewer API 30; this source capability is unreleased.
Numeric selections are ordinary hex strings and retain the earlier format.
`color_when(condition, *, on, off)` from `machinome.color` is deprecated: it
warns with a `FutureWarning` at its caller's line and returns what
`when(condition, on, off)` returns, refusing as before a non-finite numeric
condition. Write `when`.

A relation output is read after it settles. An authored `@property color`
may call `when` on an explicitly referenced SignalPort's `.value` when
normal presentation reads color after whole-tree solving. Pass its resolved
scalar, not the port object. Reading it early in `simulate()` is still refused;
no manual phase calls, callbacks or appearance state are needed. The wire
choice is `{when, on, off}` in the same expression/binding scope as pose.
Version 14 execution still comes from `clocked`/`program` payloads, or neither
for posed content; both together are invalid. Old readers refuse 14.

Class attributes: `color = Color('#RRGGBB')`, another surface, or the
supported two-color selection below (other values raise); a colour string,
`color = '#RRGGBB'`, means `Color` of it and is deprecated, warning once at
each place it is written, and a malformed one raises `ValueError` there;
`fn = N`
sets OpenSCAD's `$fn` and affects only `Solid2Node` and `OpenScadNode`;
`optimize` defaults true and false keeps unflattened SCAD for the
OpenSCAD viewer. On an exact leaf (`CadQueryNode`, `Build123dNode`,
`Build123dSheetNode`, `StepNode`) and on `FusionNode`,
`linear_deflection` (mm, default 0.1) and `angular_deflection` (rad,
default 0.1) set the STL tessellation of that node's own artifact: not
a constructor parameter, not artifact identity (editing it rebuilds the
same artifact through the declaring module's currency), shaping only the
mesh, never `shape()` or the `.brep`. A fusion declares its own and does
not inherit a child's. A coarser mesh moves faceted-kernel verdicts and
changes the printed-piece id; the exact kernel is unaffected. A value
that is not a positive finite number fails at export naming the node
and attribute.

There is no `bodies` declaration. Connectivity is not a build check: the
build never opens an STL to count components. It is a project test
contract (see the test surface).

## Files, references and rebuilds

A project is a package with a `pyproject.toml` whose `[tool.machinome]
model = "package.module:Class"` names the root. The project root is the
nearest ancestor manifest, discovered from a referenced path or the
working directory, so every command behaves identically from any
directory and through any symbolic link to the project: the root and
every source path measured against it are resolved paths, so a project
reached through a link builds in the same `_build` as through its real
path. A node **reference** is `package.module:Class`, `path/to/file.py`
or `path/to/file.py:Class`; a directory is not a reference. A bare path
resolves only when the file defines exactly one node class; otherwise it
raises `AmbiguousNodeError` listing the candidates, and `machinome build`,
`machinome snapshot` and `machinome develop` need the class named. `machinome test`
on a bare path to such a file runs the node classes its companion test
cases declare (each `TestCase` there must declare `node = TheClass`) and
builds no other; with no companion, every node it defines.

An artifact rebuilds when its stamp no longer equals the node's source
mtime, compared as exact integer nanoseconds. The **source set** is the
node's own file plus the transitive closure of project-local modules it
imports, resolved statically; the framework and anything outside the
project tree are not tracked. Internal nodes union their children's sets,
so a leaf's edit invalidates the assemblies above it and nothing sideways.
When stamps disagree but a digest of the tracked sources matches what
produced the artifact (a clone, branch switch or stash pop), the artifact
is restamped rather than rebuilt.

Consequences:

- Editing a module that defines no node correctly invalidates exactly the
  nodes that import it.
- The walk never follows a package's `__init__.py`. A value reached
  through the package rather than the module that defines it is **not
  tracked**; its edit serves a stale model.
- A current leaf is not rendered at all: `assemble()` may call `render()`
  zero times. Nothing may depend on a render side effect, and geometry
  that depends on something the import walk cannot see (a data file read
  at runtime, `importlib`, an environment variable) can look current when
  it is not. `StlNode`, `StepNode` and `BlenderNode` track their own file and declaring module.
- The digest is scoped to the node. Two node classes in one file share
  one stamp, but each node's digest covers the file minus the other node
  classes' bodies (any the remaining text names stay in), so editing one
  class rebuilds that node and the fusions above it and only restamps the
  other. Editing module-level code they share rebuilds both.
- A marking's artwork file is tracked by the marking, not by the part:
  editing the SVG rebuilds only the decal; editing the `Marking(...)`
  line rebuilds the part like any edit to its module (see "Markings").

## Printed solids

A **topmost rigid node** is one printed solid: a rigid node whose parent
is non-rigid, or a rigid root. Whole-model assertions work in this unit
and do not descend into it. Leaves inside a `FusionNode` are ingredients
of that solid, never compared against each other and not individually
required to be connected. A flexible leaf is never a printed solid.

Published documents carry a `pieces` inventory: one entry per distinct
built-artifact content with `id`, `name`, `sources`, `models`, `count`,
`size` (mm extents), `volume` (mm³) and `watertight`; every rigid tree
node carries its `piece` id. Identity is content-derived, so a repeated
part is one piece with a count, and handed variants are two.

## Markings: what a part carries

A **marking** is a declared, zero-volume surface feature on a rigid node —
digits on a number roll, an index mark, a scale, a label — drawn from a
file, placed in the part's own frame, in a colour of its own:

```python
from machinome.node.cadquery import CadQueryNode
from machinome.node.markings import Marking, Svg, Wrapped, Flat

class ResultsDial(CadQueryNode):
    digits = Marking(
        Svg('results_dial.svg'),                       # relative to THIS module
        Wrapped(axis=(0, 0, 1), radius=9.45, at=(0, 0, 18.45)),
        color='#FFFFFF',                               # required, #RRGGBB
    )

class LowerHousing(StepNode):
    arrows = Marking(Svg('reversing_lever_arrows.svg'),
                     Flat(at=(0, -40, 12), normal=(0, -1, 0), x_axis=(1, 0, 0)),
                     color='#222831')
```

What it is **not**, and these are enforced: not a solid (volume, bounds,
STL and BREP bytes, piece id, `assertNoSolidInterference`,
`assertNoDisconnectedSolids` and every clearance sweep are identical with
and without it, faceted and exact); not a child (`children`, the tree, the
part count and the `pieces` inventory are unchanged, and it is never
addressable as a part); not build identity (not a parameter, never in
`uniq_id`, so adding one to a built part rebuilds nothing of the solid).

Where: on any rigid node — a leaf adapter or a `FusionNode` — refused at
class creation on an `AssemblyNode` or a flexible leaf, naming the class
and attribute. It is an ordinary class attribute: inherited through the
MRO, dropped by a subclass assigning `digits = None`, and it may be written
in a **plain mixin** (`class ResultsFace: digits = Marking(...)` mixed into
a node), in which case the artwork path resolves against the mixin's
module. Its name must be free on the node: a clash with a parameter,
child, port or joint coordinate — in the same body or through the bases —
or with an attribute every node carries (`color`, `files`, `model`, ...)
is refused at class creation.

Artwork: `Svg(path, scale=None)` only. The path is relative to the
declaring module and a missing file is refused at the declaration
(`MissingSourceFile`, like `stl_source`). The drawing reduces to its
**closed regions**, each with its enclosed regions as holes (a digit's
counter needs no rule of yours); the file's origin is kept and Y is
flipped into model orientation. **Open paths are ignored and counted** in
one INFO log line per build — a sheet border is a registration mark, and
the Curta's `results_dial.svg` border is exactly its roll's unwrapped
circumference (59.376 mm = 2π × 9.45). A drawing with no closed region is
refused. Coordinates are millimetres; `scale` multiplies them. DXF, font
text and projection onto an arbitrary face are not supported.

Placement, in the part's **adjusted** frame (the frame its artifact is
written in, after `adjust()`); both land artwork point `origin=(0, 0)` on
the placement origin, and vectors need not be unit:

- `Flat(at, normal, x_axis, origin=(0, 0))` — artwork X along `x_axis`
  orthogonalized against `normal`, Y along `normal × x_axis`; `x_axis`
  parallel to `normal` is refused.
- `Wrapped(axis, radius, at, start=0, origin=(0, 0), pitch=None, zero=None)`
  — artwork X is **arc length** (angle = `start + degrees(x / radius)`,
  right-handed about `axis`), artwork Y is height along `axis` from `at`.
  The angular zero is `zero=` projected across the axis when given;
  otherwise the next principal axis in right-hand order (`+Z` from `+X`,
  `+X` from `+Y`, `+Y` from `+Z`, `-Z` from `-X`); an axis along (1, 1, 1)
  is refused naming `zero` as the remedy. `pitch` stamps the whole artwork
  every `pitch` degrees and must divide 360 exactly. A drawing that already
  carries all ten digits round one circumference needs no pitch.

The build writes one artifact per marking beside the part's STL,
`<script>-<uniq_id>.marking-<name>.stl`: an open, non-watertight surface
mesh on the **nominal** cylinder or plane with **no offset** (the
anti-z-fighting offset is the renderer's), subdivided so a wrap follows
its cylinder to the part's `linear_deflection` (0.1 mm when it declares
none), recorded with recipe `marking-svg-v1:<tolerance>`. Its currency is
its own: the tracked set is the part's plus the artwork; a stale or lost
decal is regenerated on the next build **without re-rendering the solid**
(the leaf skip predicates are untouched); a current decal is never
rewritten. Editing the artwork rebuilds only the decal; editing the
declaration line rebuilds the part.

The document: a rigid node's entry gains an optional `markings` list, one
entry per marking in declaration order, `{name, model, color, mtime}` —
`model` under the same rules as the node's `model`, `mtime` the marking's
own — absent when none is declared. **Additive, no version bump**: no
placement is published (the mesh is already in the part's frame; a consumer
applies the part's operations to it), no `piece`, and a document with no
marking is byte-identical to before. `machinome export` copies each under
`models/`; the browser snapshot stages them beside the models; the build's
sweep spares them by reference, so a deleted declaration's decal is swept.

Status (2026-09-15): framework side integrated into machinome main
(ADR-120). The browser viewer draws markings only once its own cycle
lands; until then a marked model looks as it did. The OpenSCAD path never
draws them. Real callers: the Curta Type I number rolls and the
Pascaline's digit drum are the originating projects (their digits are
the register they compute).

## Test surface

Tests for `foo.py` live in `test_foo.py` beside it; a package rooted at
`__init__.py` uses `test.py`. Subclass `machinome.test.TestCase`, or mix
`TestCaseMixin` into the node class. The runner exposes the built node as
`self.node` and as the snake-case name of the test class (`SpurGearTest`
gives `self.spur_gear`). Every `TestCase` in a companion file is loaded;
when the node file defines several node classes, each must declare
`node = TheClass` or the run fails naming the candidates.

The runner builds each node under test (load, `set_keyframe(0)`, render,
assemble, `build_stls`) holding the project build lock and releasing it
before the first test, then runs `test_`-prefixed methods once per
declared instant (default `[0]`), restoring operation checkpoints between
instants and tests. `@testing_instant(t)` pins time; `@testing_steps(n,
start=0, end=1)` sweeps it (`n >= 2`, the last instant exactly `end`).
It prints `Ran N tests in X seconds: P passed, F failed` (`, E errors`
appended when a `setUp` or `setUpClass` raised: the method is reported
`ERROR!` with its traceback and the run goes on), exits 1 on any failure
or error, and `--failfast` stops at the first. A failing method that
declares instants reports `FAIL! at instant T (K of N instants failed)`
with the FIRST failing instant's traceback. `--set` applies to the root
under test.

```python
assertNotIntersecting(node1, node2)
assertIntersecting(node1, node2)
assertInside(outer, inner)
assertClose(node1, node2, max_distance)
assertFar(node1, node2, min_distance)
assertIntersectVolumeAbove(node1, node2, min_volume)
assertIntersectVolumeBelow(node1, node2, max_volume)
assertBlockedBeyond(node, amount, against, axis=None,
                    volume_epsilon=0.0, along=None, directions='both')
assertFreeWithin(node, amount, against, axis=None,
                 volume_epsilon=0.0, along=None, directions='both')
assertJoined(node1, node2, min_weld_volume=0.0)
assertNoDisconnectedSolids(node)
assertNoSolidInterference(node)
assertAssemblySupported(node, gravity=(0, 0, -1), max_drop=1.0,
                        ground=None, supports=None, stability_margin=0.0)
```

Intersection and containment questions are answered exactly when both
nodes are exact and on meshes otherwise; `assertInside`, `assertClose`
and `assertFar` always sample mesh vertices against a mesh surface.
Standard `unittest` assertions are available. `rtree`, `scipy` and
`manifold3d` are framework dependencies; an all-exact project runs its
assertions without the faceted kernel.

`assertNoDisconnectedSolids(node)` requires every printed solid below
`node` to be exactly one body: the exact geometry's solid count for an
exact solid, a split of the node's own STL otherwise, with no operations
composed, so the verdict is the same at every instant. Watertightness is
not connectedness.

`assertNoSolidInterference(node)` requires the printed solids below
`node` to share no positive volume in world coordinates at the runner's
current instant. Exact boundary contact passes; there is no epsilon and
will be none. It passes vacuously with zero or one selected solid.

`assertJoined(node1, node2, min_weld_volume=0.0)` requires two features of
the **same** printed solid to be one body (an exact fuse yielding one
solid, or one mesh component), with a shared volume of at least
`min_weld_volume` mm³. Tangential contact is not a join. A pair from two
different solids fails naming both rather than being answered in the
wrong frame.

`assertAssemblySupported(node, ...)` proves the assembly can exist under
gravity: every printed solid, displaced by `max_drop` mm along `gravity`,
lands with positive volume on a solid that leads to ground, and
push-only normal forces over the detected contacts (drop and lift) balance
every solid's weight and torque in frictionless static equilibrium.
With `ground=None` the solids nearest the far extent along gravity are
grounded on a virtual floor; `ground` (a node or nodes) anchors an
assembly hung or bolted elsewhere; `supports=[(supported, supporter), ...]`
declares press fits and glue the geometry cannot prove; `stability_margin`
(mm) shrinks contact patches to reject knife-edge balances. `max_drop`
must exceed the vertical clearance play and stay below the thinnest
supporting feature plus its gap. Friction, adhesion, lateral wall
reactions, single-solid toppling and dynamics are out of scope.

Perturbation assertions rotate about the node's own axis by default
(`axis`, `(0, 0, 1)` when omitted); `along=(x, y, z)` selects linear
displacement in mm instead, and giving both raises. Directions are the
node's own: the perturbation is inserted before every operation of the
node, so all of its rotations, a leading one included, carry them.
`directions='forward'` checks only the positive sense. `assertFreeWithin`
accepts a list of amounts. The perturbation is always removed
afterwards. `volume_epsilon` counts an intersection
below the given volume as none; it applies only on the faceted path, is
ignored with a warning when every comparison routed exact, and is a smell
rather than a tool.

A run compares on one **kernel**, a property of the run and never of the
model: `exact` (the default; two exact nodes are decided on their solids)
or `faceted` (every question decided on the parts' meshes at tessellation
precision, about 30x cheaper on flexible parts). `machinome test --mesh`
or `--brep` selects it; without a flag `SOLID_TEST_ENGINE` in the
project's ignored `.env` does; without that the run is exact. A faceted
run prints `Comparing on the mesh engine ...` before the first build
and ends its summary line with `(mesh engine, volume epsilon E mm³)`;
an exact run's output is unchanged. `--volume-epsilon MM3` (else
`SOLID_TEST_VOLUME_EPSILON`, else 0) makes a faceted run report every
intersection of at most that volume as empty, before any assertion reads
it; the exact kernel refuses it. `node.exact` and the build do not change
with the kernel. A faceted verdict is at the precision of the 0.1 mm STL
tessellation and is not commit evidence: a project's `.env` may select
the faceted kernel for the loop, and the exact run is the one a verdict
is certified on.

Two more properties of the run. The **placement quantum** (`--placement-quantum
MM`, else `SOLID_TEST_PLACEMENT_QUANTUM`, else 1e-9 mm, both kernels) is
the grid the verdict memo rounds a pair's relative placement to, so the
float noise of composing one rigid motion by two routes does not make one
question two; `0` keys on exact bytes; a non-default quantum is named on
the summary line. The **verdict store** (`--verdict-store` /
`--no-verdict-store`, else `SOLID_TEST_VERDICT_STORE=on|off`, else on, both
kernels) keeps every verdict a run decides in the build root's `.verdicts`
directory and serves it to a later run that asks the same question of the
same state: the content of each rigid part's artifact, a flexible part's
bound values and spec, and the pair's quantised relative placement, bound
to the framework source and the installed kernels. A second run of an
unchanged project therefore computes nothing it decided before (a
22-test wall clock: 1256 s, then 28 s), and an edit costs only the pairs it
touches. No verdict changes and the output is unchanged; a run with the
store off ends its summary with `(verdict store off)`. Use
`--no-verdict-store` for a timing measurement or an experiment that
patches the framework; deleting `.verdicts` is always safe.

`machinome test --jobs N` has `assertNoSolidInterference` compare up to N
pairs at the same time, each in a process of its own, go through them all,
and name every pair that shares a place, the largest first; without it the
assertion stops at the first. It changes no verdict and no other assertion,
and a run is never shorter than its longest pair. Each job takes memory of
its own: choose N well below the computer's processors.

Deprecated: `assertNoPairwiseIntersections(root, volume_epsilon=0.0)`
walks leaf pairs quadratically and warns; `assertNoSolidInterference`
replaces it. `assertOneBody`, `assertBodyCount` and
`assertNoDisconnectedParts` do not exist.

`machinome new` scaffolds both whole-model contracts into the root test file,
because the framework enforces neither itself:

```python
class MyProjectTest(TestCase):

    def test_solid_integrity(self):
        self.assertNoDisconnectedSolids(self.node)

    def test_assembly_integrity(self):
        self.assertNoSolidInterference(self.node)
```

A node created inside a test needs `.assemble()` and `.build_stls()`
before `.mesh` is available.

### Scenario tests

A driven machine is also testable in motion.
`Sim(node, dt, meshes=False, state=None, record=None)` steps an
assembly with a fixed step whose instants are integer ticks (`sim.time`
is `tick * dt` seconds; a non-tick instant is rejected). `sim.at(t)
.trigger('Home')` or `.run(callable)` schedules an action (actions due at
the current tick fire before the first step); `sim.every(period, fn,
*args)` calls `fn` on a cadence; `sim.run(duration)` steps, binding a full
qualified snapshot plus `time` each tick. Without a running time base it
appends every tick to `sim.trajectory`; a running root records only when
requested (below). `state=` overrides initial declared drivers by qualified
id in native units, never joint coordinates. `sim.state` returns a fresh
mapping of the current bank by qualified id;
`sim.tick`, `sim.cadence_costs` and `sim.assertion_stats` report progress
and cost. A triggered `Instruction` ramps as a `RampProgram` without a
running base; under a running root it issues commands which may meet a stop.
Integer driver ramps use native steps; a physical stop can admit fractional
travel.

```python
from machinome.simulation import ScenarioTest

class AxisScenarioTest(ScenarioTest):
    node = Axis
    dt = 0.02
    meshes = True            # build STLs; only for geometric assertions

    def test_homing_stays_clear_of_the_stop(self):
        sim = self.simulation()               # fresh per scenario
        sim.at(0.0).trigger('Home')
        sim.every(0.1, self.assertNoSolidInterference, self.node)
        sim.run(3.0)
```

A `ScenarioTest` is a `TestCase`: as a companion test it runs under
`machinome test`, and imported into a pytest module it runs under `pytest`,
unmodified. `dt` is part of the scenario's meaning.

### Running simulations

Declare `time = Time.running()` on the machine root when operation must
retain history. This is the same `Sim` and the same `drives` laws, with a
different reading: a continuous law moves its driven coordinate by
`f(end) - f(start)` from where it stood. A periodic law contributes its
continuous travel with discontinuous jumps subtracted, so a register
retains each revolution's throw. There is no project-declared `State`,
event/memory protocol, second running face on a law, or state accumulated
inside `simulate()`.

The run banks every driver and every joint coordinate in the linked tree,
including joints on leaves, site-declared joints and all six coordinates
of a `Free`. Plain ports and derived coordinates are recalculated from
that bank each tick. Rest values come from the ordinary pose at time zero
and the requested driver values. Every joint coordinate must be bound at
rest, by a relation, wiring or guarded rest default:

```python
def simulate(self):
    if self.slide.travel.value is None:
        self.slide.travel = 4.0
```

An unconditional hand binding of a run-owned joint raises `DoublyBound` at
construction; express its law with `drives`. Plain ports may still be fed
in `simulate()` from owned coordinates, for example a spring's height or
a readout. But an imperatively fed port cannot source a compiled law into
a banked coordinate; express that input through a relation or a joint.
A single tree has one run owner: constructing a new `Sim` over it starts
fresh and releases the previous simulation, which then refuses to advance.

This minimal travel model shows repeatable commands and a physical stop;
replace the grouping `Carriage` with the project's actual moving assembly:

```python
from machinome.node.assembly import AssemblyNode
from machinome.motion.ports import Time
from machinome.motion.joints import Prismatic
from machinome.simulation import Driver, Instruction, Sim
from machinome import units

class Carriage(AssemblyNode):
    travel = Prismatic(axis=(1, 0, 0), range=(0, 12))

class Feed(AssemblyNode):
    time = Time.running()
    feed = Driver(default=0, range=(0, 12), unit=units.label.Label('mm'))
    carriage = Carriage()
    feed.drives(carriage.travel)
    instructions = {
        'Advance': Instruction(by={'feed': 5}, duration=0.2),
        'Home': Instruction({'feed': 0}, duration=0.2),
    }

sim = Sim(Feed(), dt=0.02, record=64)
for _ in range(2):
    sim.trigger('Advance')
    sim.run(0.2)
assert abs(sim.state['carriage.travel'] - 10) < 1e-9
command, = sim.trigger('Advance')
sim.run(0.2)
assert command.status == 'blocked'
assert abs(command.admitted - 2) < 1e-9
assert sim.state['carriage.travel'] == 12
saved = sim.snapshot()
sim.trigger('Home')
sim.run(0.2)
sim.restore(saved)
assert sim.state['carriage.travel'] == 12
sim.reset()
assert sim.state['carriage.travel'] == 0
```

**Commands and units.** `sim.move(input_id, by=travel, duration=seconds)`
or `sim.move(input_id, to=value, duration=seconds)` takes exactly one of
`by`/`to`. Only declared drivers are commandable, by qualified id; a joint
coordinate is an output. Travel and destinations are design units; the
driver bank remains native units (`scale` converts between them). Use a
nonnegative duration in whole ticks; omitted/zero duration settles at the
current tick without advancing time. `sim.rate(input_id, rate)` requests
design units per simulated second until `sim.rate(input_id, 0)` releases
that rate and marks its handle completed. A stop also terminates a rate.
There is one command owner per input: a second move/rate refuses while
that input is owned. Multiple inputs can run together.

Move/rate handles report `status` (`active`, `completed`, `blocked`,
`refused`, `cancelled`), `input`, `kind`, and travel `requested`, `admitted`
and `remaining` in design units; rates have no requested total or
remaining travel and expose `rate`. `sim.commands` is the tuple of
currently held commands. A blocked command reports only the travel
admitted before the stop and never resumes automatically; issue a new
request to retry or reverse. Read the result, not just the requested target.

`handle.cancel()` retires a command where it stands and frees its input at
once, so a replacement request is accepted the same tick; `rate(input, 0)`
releases an active rate, and restore/reset replace the run state.

**One law, two readings.** Laws are compiled once at construction by
applying them to symbolic sources, in the direction the rest pose solved
each relation. Use arithmetic and `machinome.math`, not Python `math`,
Python `if`/`and`/`or` over coordinates, or per-tick mutation. The math
helpers keep numeric and symbolic readings:
`clamp(x, lo, hi)`, `clamp01(x)`, `ramp(x, start, end)` (clamped 0–1),
`lerp(a, b, u)` (unclamped), `wrap(x, period=360)` (in `(-period/2, period/2]`),
and `piecewise(x, [(x0, y0), ...])` (continuous linear interpolation,
holding the endpoint values outside the ordered plain-number x positions).
Use the framework's `min`/`max`/`abs` for symbolic inputs too.

`floor`, `ceil`, `sign`, `%` and comparisons may appear in a law: the run
locates their crossings and integrates each continuous piece. A jump
itself moves nothing. A law made only of jumps, such as `floor(turns)`,
is refused; so is a jumping law into only plain ports/derived coordinates,
which cannot retain its history. Put the law into the joint and let a port
follow the joint. A group mixing banked and nonbanked driven ends is
refused. A constant law contributes zero; an undriven joint holds.

**Choosing by state.** `when(condition, something, otherwise)` from
`machinome.math`, three positional parameters, is `something` where the
condition is not zero and `otherwise` where it is; a NaN or infinite
condition is not zero. Write a stop that holds only while a lever is lifted
as `Bound(lambda x, lift: when(lift >= 1, TRAVEL, x), reads=(lift,))`, not
as `x + (TRAVEL - x) * (lift >= 1)`. The two values are two numbers or
symbolic values, two declared quantities of one dimension, two surfaces
such as `Color('#RRGGBB')`, two `Material`s under a plain-number condition,
or, deprecated, two `#RRGGBB` strings; any other pair is refused with
`TypeError` (`DimensionError` for two dimensions), whatever the condition. A plain-number condition returns
the chosen value itself; a symbolic one is published as `(C ? A : B)`, `C`
a comparison, in document 15, which viewer API 34 reads. In the steps of a
running or clocked simulation, in the browser viewer and in OpenSCAD only
the chosen value counts, and a value not chosen that is NaN or infinite
never reaches the result. Python computes both values first wherever it
runs your code on numbers: a model posed at its drivers' values, a
machine's laws and bounds at its starting state when its simulation is
built, a test; a value that cannot be computed there (`sqrt` of a
negative, a division by zero) raises, chosen or not, so start the machine
where both can be computed. In a running law, a `Follow` envelope or a
clocked bound a value that itself jumps (a comparison, `floor`, `ceil`,
`sign`, `%`, another `when`) is refused when the machine is built; a
running range bound admits one. A block of laws that read each other is
ordered by what the condition and both values read. `when` chooses between
values, never which parts exist or what shape they have. Python's `if` on a
symbolic value raises `SymbolicTruthError`, whose message names `when`.

Disengagement is a zero-slope region or a gate in a multi-source law:

```python
def clutch(sources, target):
    return lambda shaft, sleeve: -2 * shaft * (sleeve > 0.5)

# shaft and sleeve are declared child nodes with these joints:
(shaft.turn & sleeve.travel).drives(wheel.turn, law=clutch)
```

The wheel holds while disengaged and admits shaft travel only during
engagement, including a gate crossing within a tick. A gate does not
itself block the input command: that input may complete with its driven
coordinate unmoved. Use a joint range to express a physical stop. Multiple
contributions to one coordinate belong in one multi-source law, not two
competing bindings; inputs are never back-driven.

**A gate may read the coordinate it drives** (ADR-121). Name the driven
coordinate in the source group as well, and the law is handed its owner
like any source's; what it reads there is the value the coordinate HOLDS
at the start of each piece of the tick, never a value the same piece is
computing:

```python
from machinome import units
from machinome.math import floor

GAP = 0.5   # the gap's half-width in wheel degrees: the mechanism's clearance

def missing_tooth(sources, target):
    def law(ring, wheel):
        shifted = wheel + GAP
        engaged = shifted - 360 * floor(shifted / 360) >= 2 * GAP
        return ring * engaged
    return law

class Register(AssemblyNode):
    time = Time.running()
    ring = Driver(default=0, unit=units.label.Label('deg'))
    wheel = Dial()   # declares turn = Revolute(...)
    (ring & wheel.turn).drives(wheel.turn, law=missing_tooth)

    def simulate(self):
        if self.wheel.turn.value is None:
            self.wheel.turn = 108   # the rest value is the author's
```

The dial turns while the ring's rack reaches it and it is not standing in
its gap; a released ring keeps the partial clearing, a second sweep moves
a cleared dial by nothing, and each dial of a register is its own
relation with its own read. The rules: the read must be a SWITCH (with
every jump replaced by its branch the law must no longer name the
coordinate, so `ring * wheel` and `ring * (wheel % 360)` are refused;
pass the read through `floor`, `ceil`, `sign` or a comparison); the
relation drives exactly ONE coordinate (a driven group naming one of its
own members is refused; a `.repeat()` broadcast resolves per copy but a
repeated child's joint cannot be banked by a run yet); the driven end
must be a joint coordinate the run banks, not a plain port; the relation
binds NOTHING at rest, so give the joint its rest value in the guarded
`simulate()` idiom above or construction refuses it; and it is refused
under any time base but `Time.running()`. State the disengaged region
as a BAND with the mechanism's own width, centred on the zero and
entered from either side, as `GAP` does: after a cut the run commits the
coordinate at the nearest representable value on the far side of the
surface, so a dial standing in its gap reads the same branch on every
later tick and survives snapshot/restore bit for bit, and a sweep in
either direction stops at the band's edge. A gate whose disengaged state
is a single value (`wheel % 360 > 0`) has no width and is not promised
to hold. A crossing of such a gate is a crossing, never a stop; a joint
range on the same coordinate still stops it. A `clamp01` station window
in the same law makes the law's skeleton non-affine, so every crossing is
searched rather than solved (measured about thirty times slower per
tick). A document whose program carries such a law declares version 6;
the viewer executes it from API 15 (document versions 1-6, viewer
ADR-057) with the same walk and landing, and refuses it by name below
that.

**Stops and precision.** A joint's inclusive range is a physical stop.
Travel beyond it stops at the bound and blocks only inputs whose movement
actually pushes that coordinate; independent or disengaged inputs keep
moving for the rest of the tick. Landing exactly on a bound completes
normally. A spring's plain height port has no stop of its own: bound the
mechanical joint that compresses it and derive its height from that joint.
Driver slider ranges and clamping a displayed flexible height do not
constrain the machine. No mesh-contact detection, force equilibrium,
spring stiffness or material limits are inferred by the simulation.

Affine crossings are solved exactly. Nonlinear crossings are bracketed
over 64 subdivisions and bisected; multiple turns inside one subdivision
can be missed. More than 1000 crossings of one law in a tick is refused.
For a bound over its own coordinate alone, an excursion outside the
range that returns inside before the tick ends can escape stop detection
(impossible for an affine determiner). With nonlinear upstream laws, only
the stopped coordinate lands exactly on its bound; related travel uses
the linearized source path. Choose and test a smaller `dt` where these
limits matter.

**A bound that reads other coordinates is a constraint.** Its own
coordinate in the expression takes the tick's committed value, so a
ratchet's tooth stays the tooth it started on; every read takes the value
it has along the tick's path, computed over the edges that determine it.
Detection looks inside the tick: whenever a READ moves, the constraint
is sampled at 64 fractions of the tick, stopped at the first sample
carried outward and bisected to the crossing tolerance, and the
coordinate is left inside the bound by at most that tolerance of the
tick's travel rather than snapped onto it; when only the bounded
coordinate moves, the bound is the number its standing reads give and
the coordinate stops exactly as a self-only bound does. The stop blocks
every input whose own motion carries the constraint outward — through
the bounded coordinate OR through what it reads — so a dependency that
would invalidate a standing coordinate is stopped where the constraint
becomes active and the standing coordinate does not move: a plug bounded
by its pins' lifts stops the key's withdrawal, `sim.stops` naming the
plug's coordinate and the key's input. An input moving a read so as to
relieve the constraint runs its full tick, and a command on it completes.
A tick in which nothing the constraint depends on moves pays nothing
extra, and one in which only the bounded coordinate moves pays one
evaluation; a tick in which a read moves pays up to 64 sub-program
passes for that constraint whether or not it stops (0.36 ms quiet,
5.4 ms active, 3.3 ms blocking on a four-edge fixture; on the pin
tumbler lock, whose plug bound reads five `piecewise` lift laws, 2.9 ms
idle, 4.7 ms turning, 45 ms advancing the key). Keep the laws a bound
reads small, and declare one bound per coordinate side that needs it. A violation that begins
and ends inside one of the 64 sub-intervals is missed, and the pushing
test is net over the tick. A published document carries the bound's
expression over the ids it reads under the same version 5; a viewer from
API 12 executes it against the same committed values, and an older worker
refuses such a document by name.

**Naming under a running root.** `set_state` records every joint
coordinate under its bare name beside the drivers, so a root driver named
like any joint anywhere in the tree — a `turn` driver beside a
`plug.turn` joint — is refused as ambiguous at simulation construction:
name the input differently. A `.repeat()` child that owns a joint is
refused too, because `drivers-0` is not a legal id segment, and a
`.repeat()` child whose PORT a relation drives makes `machinome build`
refuse the document (`the program names 'PenSpring.height', which is a
FALLBACK derived from a class name`) although the run itself works:
under a running root, hold every child that owns a joint or a driven
port on a named attribute. A running root's drivers are bound by a
`Sim`, a `set_state` or the loader, never by construction: a bare
`assemble()` on one raises on the first unbound driver. And declare a
relation whose driven coordinate a ROOT relation also reads in the
root's body: a child-declared relation read by a root-declared one
publishes as a false `DoublyBound` (framework wart, 2026-09-14).
`RunConflict`, `UnsupportedLaw` and `TooManyCrossings` are exported from
`machinome.simulation`. A refused tick commits no bank, time, pose or
record change, and the commands that attempted travel retire `refused`.

**Snapshots and evidence.** `sim.snapshot()` captures the bank, tick,
active commands, `dt` and program identity; `sim.restore(saved)` restores
that value and refuses a different program or step size before mutation.
`sim.initial` is the initial snapshot and `sim.reset()` restores it.
Restore recreates command handles and cancels the old ones; reread
`sim.commands`. Scheduled Python callbacks/cadences are not part of the
snapshot, so reschedule consumed actions when replaying a scenario.
Inspecting or rendering the same bound tree advances nothing.

Running simulations keep no history by default (`record=None`);
`record=N`, a positive integer, keeps three separate bounded rings:
`sim.trajectory` with `(tick, bank)` entries, `sim.crossings` with located
jump events, and `sim.stops` with reached bounds and blocked inputs.
Restore/reset clear all three. `sim.every()` can inspect every tick
without keeping an unbounded recording. `sim.running` reports the mode;
the command/snapshot/program surface is refused on other time bases.

Use scenario tests for retained state: repeated instructions, partial
travel, both directions at each stop, disengagement/re-engagement,
snapshot replay, and interleaved independent controls. Assert geometry on
the same stepped node, with `meshes=True` and a declared cadence; changing
`--time` or rebinding a final input position does not replay that history.

### Clocked simulations

A machine with a FEW retained values, closed-form positions between them,
and a commit of those values at each event is a **clocked** model: a
calculator whose registers change only at the end of a crank stroke, and
whose interlocks hold everything else still while the crank is off rest.
It is the cheap square of a two-axis table — TIME BASE against STATE
DISCIPLINE — and the two axes are independent:

| time base | none | memory (a `State`) | integrated |
| --- | --- | --- | --- |
| undeclared | today's pose | clocked, no clock | — |
| looping, `Time(loop=)` | the looping timeline | **refused by name** | — |
| elapsed, `Time.elapsed()` | equivalent to undeclared | clocked, with a clock | `Time.running()` |

A loop refuses a state because a loop replays from zero and would replay
every commit. The integrated discipline is selected only by
`Time.running()` itself — "Running simulations" above — and a `State`
under it is refused naming both, with its meaning DEFINED (such a state
compiles to a self-read switch and becomes one retained coordinate among
the rest) and deliberately not implemented.

**It is the `State` that makes a model clocked, not the clock.** A root
declaring `Time.elapsed()` and no `State` is an ordinary stepped
simulation, publishes the document an undeclared root publishes byte for
byte, and behaves in every particular as it did before. `Time.running()`
is untouched by any of this — not its compile, not its tick, not its
document.

**`Sim(model)` takes NO `dt`**, and a `dt` over a clocked root is refused
by name; a `dt` omitted over any other root is still refused. Construction
poses the tree once and holds a BANK of every driver and every state by
qualified id — and, under `Time.elapsed()`, `time`. Joint coordinates and
ports are NOT in that bank: they are what the ordinary enumeration
recomputes from it on every pose. `state={...}` overrides declared drivers
AND declared states by qualified id, in native units; `sim.clocked` is
true and `sim.running` false. `sim.identity` is the machine's identity:
the string an export of the same model carries as `clocked.identity`,
whatever the bank holds, so a recording made through `Sim` can be
refused against an export whose machine differs; a `Sim` that is not
clocked refuses it by name (a running root's identity is
`sim.program.identity`).

**A request, not a tick.** `sim.move(input_id, by=travel)` or
`sim.move(input_id, to=value)` takes exactly one of `by`/`to` and names
exactly ONE MOVING INPUT — one declared driver in design units, or the
clock under an elapsed root. It is a straight path from where that input
stands to the requested value, with every other bank value standing. A
request naming a state, a joint coordinate, or more than one input is
refused by name.

```python
sim = Sim(Counter())
request = sim.move('crank', by=3600.0)

len(request.commits)            # 10
sim.state                       # {'crank': 3600.0, 'units': 0, 'tens': 1}
request.admitted                # 3600.0, in DESIGN units
request.stops                   # ()
```

`move` returns a `Request` carrying `input`, `by`, `to`, `admitted` (what
the machine actually made, design units), `commits` and `stops`. Each
`Commit` is ONE EVENT — `relations` (the relations as written, `relation`
joining them), `fraction` of the path, `value` the moving input stood at,
and `targets`, a mapping of qualified id to the new value.

Events are located EXACTLY, with no locator, tolerance or knob the running
executor did not already own — nothing is searched or bisected, and the
shared locator's crossing tolerance is reached only where a kinked level's
crossings are merged or a jumped level's cuts folded:

- an AFFINE level's surfaces are solved by one division, a KINKED level is
  cut at its own breakpoints and each piece solved the same way, a CURVED
  level is refused at construction;
- only RISING steps fire, the branch before read at the midpoint of the
  piece the path came from and the branch after read AT THE LANDING;
- the landing is the nearest representable value on the FAR SIDE of the
  surface, membership decided by EVALUATING the jump node's branch there
  and never by comparing a float to the surface, and that one value is
  used both for the event's reads and for resuming the path — so no event
  fires twice;
- two crossings are ONE event exactly when their landings are the SAME
  float, and otherwise two events in PATH ORDER, the later reading what
  the earlier committed. No tolerance decides it, so ten requests of one
  revolution give exactly the events one request of ten gives;
- a crossing belongs to the request whose path CONTAINS ITS LANDING. A
  request ending exactly on a NON-STRICT surface has reached it; a STRICT
  comparison reached exactly lands one representable value beyond the
  endpoint and is the NEXT request's event;
- every relation firing at one event reads the bank as it stood BEFORE it
  — including a state the same event writes — and the targets take their
  results together, so declaration order is not observable. Two relations
  writing the SAME state at ONE landing refuse the whole REQUEST, naming
  the state, both relations and the landing;
- more than 1000 located events of one relation in one request is refused
  naming the request, the relation and the maximum, and saying to split
  the request. A level driven to a non-finite value along the path is
  refused too (`UnsupportedLaw`).

**Between events nothing is retained.** A pose is the ordinary untimed
enumeration over the drivers and the states and nothing else; a request
touches the tree ONCE, at its end, so a request costs about what one pose
costs and a commit costs microseconds. Under a clocked root declaring no
time base, `time` is absent from the bank and a clocked pose leaves
`self.time` the symbolic `$t` exactly as the build path does.

**A request is ATOMIC.** A refused request — a raising law, a conflict,
too many events, a bound violated at its end, or a FINAL POSE the tree
refuses — leaves the bank, the tree and the record exactly as they stood.
`restore()` behaves the same way.

**Session surface.** `sim.state` is a fresh mapping of the whole bank;
`sim.snapshot()`, `sim.restore(saved)`, `sim.initial` and `sim.reset()`
act on it, `restore` refusing a snapshot taken over a different machine
(the snapshot carries the machine's identity, and a changed range or
commit law under the same ids is a different machine) before touching
anything. `record=N` keeps two bounded rings,
`sim.commits` and `sim.stops`; without it the request's own result is
still complete. `sim.trigger(name)` makes the one request a declared
instruction states and returns it. `run`, `at`, `every`, `tick`, `rate`,
`commands`, `program` and `crossings` are each refused by name, and so is
`time` unless the root declares `Time.elapsed()`.

A `Request` carries `input`, `by`, `to`, `origin` and `end` (the input's
value before and after, verbatim from the bank, in the input's NATIVE
units — `origin` keeps the bank's type, an `int` where an integer driver
stood at an integer), `admitted` (design units), `commits` (in path
order, each with `fraction` of the path, `value` where it fired and
`targets` written) and `stops`. Those are what a consumer needs to draw
the transition without running the machine again.

**A bound STOPS a request (ADR-126).** Under a clocked root a joint's
declared `range` is a physical stop on the request path: the travel is
clipped to the largest fraction at which every bound is still satisfied,
the driver lands there, and events are then located on the CLIPPED path
only.

```python
class Counter(AssemblyNode):
    ...                             # as above, plus a bounded lift
    lift = Driver(default=0.0, unit=Label('mm'))
    plate = Plate(lift=Prismatic(axis=(0, 0, 1), range=(0, 9)))
    lift.drives(plate.lift)

request = sim.move('lift', by=20.0)
request.admitted                    # 9.0
request.stops[0].coordinate         # 'plate.lift'
request.stops[0].side               # 'high'
request.stops[0].bound              # 9.0
```

Each `Stop` names the bounded `coordinate` by qualified id, the `side`
(`'low'`/`'high'`), the `bound` as it evaluated at the landing, the
coordinate's `value` there, the `input`'s value and the `fraction` of the
REQUESTED travel. Several constraints met at ONE landing are several
entries. `stops` is empty exactly when the whole travel was made.

- **What the bank must REACH.** At construction the simulation composes,
  for every bounded coordinate and every coordinate a `Bound` reads, ONE
  expression chain over the bank's ids, by SUBSTITUTION through the
  relations the rest render resolved — a wiring contributes its
  ratio/offset, a derived coordinate its formula, a `law=` relation the
  graph its law inspects into, and an INTERMEDIATE PORT is traversed like
  any other link. A `Bound`'s `reads` may name a declared driver, a
  declared STATE or a joint coordinate; a plain port or a derived
  coordinate is refused as it is under a run.
- **A ranged coordinate NOTHING binds is admitted as a CONSTANT** — a
  decorative range on a part that rests. It stops no request and is not a
  refusal even when that rest value lies outside the pair.
- **A ranged coordinate the author's `simulate()` binds BY HAND is
  REFUSED at construction**, naming the assembly whose `simulate()` bound
  it. The ordinary rest-default guard (`if self.slide.travel.value is
  None: self.slide.travel = 4.0`) falls on that side, because the
  framework cannot tell a guard's constant from a computed pose. The
  one-line fix is to state the relation that moves the coordinate — or to
  drop the range. Also refused at construction, each naming the joint, the
  node and the side: a chain through a law that is not an expression, a
  `Bound` whose reads no chain reaches, a level the moving driver CURVES,
  and any FREE NAME surviving a composed chain that is not a bank id. (A
  chain reading the coordinate it drives, and a cyclic one, are refused
  earlier still, by the relation layer.)
- **The level and its threshold.** For each bounded side the level is
  value minus the evaluated high bound, or the evaluated low bound minus
  the value, so OUTSIDE is positive. The bound's OWN coordinate takes the
  value it held when the REQUEST STARTED — one number for the whole
  request — while each `reads=` coordinate takes its value ALONG the path.
  The admitted fraction is the largest at which no level exceeds its own
  threshold `h = max(0, g(0))`, read per request: standing legally that is
  the ordinary bound, and standing OUTSIDE the machine may move inward and
  back but not further out. Nothing is ever clamped or snapped — a clocked
  simulation banks no joint coordinate, so the coordinate follows from the
  pose of the clipped bank. (The threshold is read afresh per request, so
  once a request has carried a coordinate back inside, the next request is
  clipped at the bound and cannot return to where it stood outside.)
- **A request stopped at ZERO travel is ADMITTED**, not refused: it moves
  nothing, fires nothing, leaves the bank as it stands and reports its
  stop. An interlock that holds is the machine working.
- **The clip is computed ONCE**, over the bank the request began from, and
  is NOT recomputed between events. One long request and two short ones
  split at an event can therefore admit different travels when a bound
  reads a state that event writes. Where a COMMIT carries a bounded
  coordinate out of range, the clocked simulation's own end-of-request
  judgement raises `JointRangeError` and refuses the whole request, which
  commits nothing and never poses.
- **One authority.** During a request the clocked simulation is the sole
  judge of the constraints it compiled; the pose that ends the request
  does not judge them again. A pose that is NOT a request — construction,
  `state=`, `restore` — is judged by the ordinary enumeration exactly as
  before: a machine cannot be PUT where it cannot BE.

**The ratchet and the freeze** are the two shapes an interlock takes. A
one-argument bound reads its own coordinate at the value it HELD when the
request started, so a ratchet's floor is the last seated tooth and gives
ONE tooth of backlash whether it is one long request or ten short ones:

```python
crank_dial = Dial(turn=Revolute(
    axis=(0, 0, 1),
    range=(lambda turn: 6.0 * floor(turn / 6.0), None)))
```

A part that may not MOVE while another one is off rest is a FREEZE, and
is stated by letting BOTH bounds read the coordinate's own committed
value:

```python
def rest(turn):
    return turn - 360 * floor(turn / 360) < 1

knob = Selector(travel=Prismatic(         # Selector is a project leaf
    axis=(1, 0, 0),
    range=(Bound(lambda travel, turn: travel * (1 - rest(turn)),
                 reads=(crank_dial.turn,)),
           Bound(lambda travel, turn: travel + (54 - travel) * rest(turn),
                 reads=(crank_dial.turn,)))))
```

At rest the pair is `(0, 54)` and the knob is free; off rest both bounds
evaluate to what the knob held when the request started, so it may not
move in either direction while the crank runs its whole stroke. Writing
`range=(0, Bound(lambda travel, turn: 54 * rest(turn), ...))` instead says
something else and something wrong: it forbids the knob to STAND anywhere
but zero off rest, so it stops the CRANK the moment it leaves rest with
the knob set.

**A clocked machine with a CLOCK.** Declare `time = Time.elapsed()` on the
root and the clock joins the bank, in seconds, starting at `0.0`:

```python
T, A = 2.0, 12.0

def release(sources, targets):
    return lambda time, engaged, count: floor((time + T / 4) / (T / 2))

def advance(sources, targets):
    return lambda time, engaged, count: count + engaged

class Regulator(AssemblyNode):
    time = Time.elapsed()
    engaged = Driver(default=1, dtype=int)
    count = State(default=0, dtype=int)
    bob = Bob()                        # declares swing = Revolute(...)

    (time & engaged & count).commits(count, at=release, law=advance)

    def simulate(self):
        self.bob.swing = A * sin(360.0 * self.time / T)

sim = Sim(Regulator())
sim.time                               # 0.0
request = sim.move('time', by=20 * T)  # the level rises TWICE per period
len(request.commits)                   # 40
sim.state['count']                     # 40
```

`sim.time`, `sim.state['time']`, `Sim(model, state={'time': 4.0})`,
`snapshot`/`restore` and `reset` all treat the clock as one more banked
value, and `sim.time` is the ONE name of the refused cadence surface an
elapsed base gives back. A request moves the clock with the same verb and
the same one-moving-input rule — seconds are both the design and the
native unit, so nothing is converted. **Elapsed seconds never reverse:** a
negative `by=`, or a `to=` behind the banked instant, is refused by name
naming both instants; zero is admitted, fires nothing and poses what
stands.

Everything about an event on the clock is what it is on a driver, and a
relation the CLOCK ALONE can move is admitted (it is a request that can
reach it that matters). `time` may be NAMED as a source only in the class
body that DECLARES the base — that is the body in which the name holds the
declaration. Named in a body declaring `Time(loop=)` or `Time.running()`
it is refused at class definition naming `Time.elapsed()`; in a body
declaring no base, Python resolves `time` as a module global, so a file
that imported the stdlib `time` is refused by name and a file that bound
nothing raises Python's own `NameError` before any framework code runs.

**Nothing stops a clock.** A time request is never CLIPPED — a declared
range is a mechanical stop and no interlock holds the next second — so a
coordinate a commit carries out of range is an impossible POSE and the
request is refused WHOLE by the end-of-request judgement. Correspondingly
a compiled chain may NOT follow the clock: the one way to write one is a
`law=` factory that reads `owner.time` at realization and closes over the
symbolic value, and such a model is refused at simulation construction
naming the joint, the side and the name that survived.

**What a clocked model publishes (ADR-128).** A tree that declares a
`State` publishes **document version 8**, carrying a top-level `clocked`
object beside `drivers`, `states`, `instructions` and `bindings`. It holds
what COMPILE TIME decided and nothing a request computes: every committing
relation with its sources in written order, its `at` as one jump node and
its level, one law expression per target and the shape of each moving
input; every compiled constraint as its chain, bound, jump plan and
shapes; the free names `clock` (`"time"` under `Time.elapsed()`, `null`
otherwise) and `own` (`"_own"`, the bound's start-of-request value); an
`identity` digest, so a bank saved against one machine is refused against
another; and `limits` (`crossing_tolerance`, `max_crossings`).

`states` is a table of its own and never merges with `drivers`: every key
of `drivers` is a handle a person may move, and no key of `states` ever
is. The version is a property of the ROOT'S DECLARATION and DOMINATES — a
clocked root publishes 8 whatever else its tree holds, a root declaring no
`State` publishes byte for byte what it published before — and the bump is
NOT additive, because a clocked pose reads its states as free names a
lower consumer resolves to nothing.

**The development viewer executes version 8** (widget API 19, documents
1..8): a request per gesture on one input, states as readouts, stops
reported at the control, an elapsed machine's clock played one request
per rendered frame, and a declared instruction as a BUTTON that makes its
one request at the press and DRAWS the returned transition over the
declared `duration` — the input interpolated from `origin` to `end`, each
commit applied at its `fraction`, one pose per frame and no machine work
in the frame loop (viewer ADR-064). That is how a clocked machine gets
the smooth stroke a posed model's instruction ramp gives: declare
`'Turn crank': Instruction(by={'crank_rotation': 360}, duration=2)` and
the crank turns over two seconds with every carry firing where the
machine located it. A slider or nudge stays an instantaneous request. Against an OLDER installed viewer `machinome build`,
`machinome develop` and `machinome export` publish the document and WARN that it
cannot read it, and `machinome snapshot --viewer web` is REFUSED before the
browser starts, writing no image, leaving no staging directory and never
falling back to OpenSCAD. `render()`, `assemble()`, `build_stls()`,
`machinome test` and `machinome snapshot --viewer openscad` are untouched, so a
clocked model is built, tested and photographed as any other — the
OpenSCAD path rendering the tree as posed, which is the INITIAL BANK, with
`--drive` posing declared DRIVERS and a state named there refused by name.

**Testing a clocked machine.** There is no `ScenarioTest` for it: a
clocked machine has no cadence, so the idiom is a plain
`machinome.test.TestCase` (or `unittest`) driving a fresh `Sim(model)`
per test and asserting the bank, the commits and the stops. Compute every
expectation BY HAND — a test that asks the law what the answer is passes
whatever the implementation did.

```python
from machinome.simulation import Sim
from machinome.test import TestCase

from counter import Counter


class CounterTest(TestCase):

    node = Counter

    def test_two_strokes_carry(self):
        sim = Sim(Counter(), state={'units': 8, 'tens': 3})
        request = sim.move('crank', by=360.0 * 2)
        self.assertEqual([c.value for c in request.commits], [360.0, 720.0])
        self.assertEqual((sim.state['units'], sim.state['tens']), (0, 4))

    def test_the_lift_stops_at_its_stroke(self):
        sim = Sim(Counter())
        request = sim.move('lift', by=20.0)
        self.assertEqual(request.admitted, 9.0)
        self.assertEqual(request.stops[0].coordinate, 'plate.lift')
        self.assertEqual(request.stops[0].side, 'high')
```

Assert an interlock from BOTH sides — the travel it admits and the zero
travel it admits when it holds — assert a refusal by the name in its
message (`ClockedError` for a construction refusal, `JointRangeError` for
the end-of-request judgement, `TypeError`/`ValueError` for the surface),
and assert that a refused request left the bank unchanged. Geometry is
asserted on the same posed node with the ordinary assertions; one long
request and several short ones over the same travel are an equivalence
worth pinning. The framework's own clocked conformance corpus is
framework-internal and is not a project surface.


## CLI

```text
machinome new <name>
machinome build   [ref] [--set NAME=VALUE ...]
machinome test    [ref] [--set ...] [--failfast] [--brep | --mesh]
      [--volume-epsilon MM3] [--placement-quantum MM]
      [--verdict-store | --no-verdict-store] [--jobs N]
machinome snapshot [ref] [--set ...] -o out.png [--time 0..1] [--autocenter]
      [--drive NAME=VALUE ...]
      [--viewall] [--camera tx,ty,tz,rx,ry,rz,dist | ex,ey,ez,cx,cy,cz]
      [--imgsize 1920x1080] [--viewer openscad|web]
      [--projection ortho|perspective] [--colorscheme Cornfield|...]
      [--render | --preview] [--view axes,crosshairs,edges,scales,wireframe]
machinome export  [ref] [--set ...] [-o export] [--fps 30] [--frames 360]
      [--viewer web] [--layer KEY] [--no-widget]
machinome develop [ref] [--set ...] [--viewer web] [--web | --openscad | --web-dev | --no-web]
      [--callback URL] [--debug-builder]
machinome viewer
machinome import-step FILE [--into PACKAGE_DIR] [--model NAME]
```

`ref` is a node reference as above; omitted, the manifest's model is used.
The command comes first. The CLI loads `./.env` at startup with the real
environment taking precedence: `MACHINOME_PORT` (viewer, default 8000),
`MACHINOME_FRONTEND_PORT` (viewer dev server, 3000), `SOLID_BUILD_DIR`
(artifact directory, `_build`, resolved against the project root).

`machinome build` renders once, publishes the complete current model, and
exits: 0 when the model built or was already current, 66
(`MODEL_NOT_FOUND`) when the reference resolves to nothing, another
nonzero status when the build failed. It is the finite form of what
`machinome develop` does on every save.

`machinome snapshot --drive NAME=VALUE` sets declared drivers by qualified id,
in native units as with `set_state`; `--set` changes build parameters
instead. Drivers not overridden use their defaults. `--time` is the 0–1
timeline fraction: it binds the fraction for an undeclared root or the
fraction times the declared loop in seconds. A running root accepts only
`--time 0` (the default); a nonzero time is refused naming `--drive`.
Its still is the untimed rest pose at those input values, not an elapsed
run or a saved state; verify accumulated motion on the stepped node.
Leave the viewer at the default `openscad` (a project may name another
with `viewer = "web"` under `[tool.machinome]`; `--renderer` is refused,
naming `--viewer`):
it is fast, needs no browser, self-wraps with `xvfb-run` when headless,
and stays the default whatever is installed. The `web` viewer exists
so a host can get a transparent background through headless Chromium; it
needs the separately installed `machinome-viewer` package with its
browser (`pip install "machinome[web-snapshot]"` plus `playwright install
chromium`), rejects the OpenSCAD-only options and an unsupported document
version by name, and never falls
back. It is not for inspecting your own work.

`machinome develop` opens a live viewer that rebuilds on save: the browser
viewer when `machinome-viewer` is installed (`pip install
"machinome[viewer]"`), the OpenSCAD GUI otherwise; a requested viewer
that cannot open is refused, never swapped. `--no-web` runs the watch
loop alone, `--callback URL` POSTs after each complete build. The shop
already watches the project and keeps the maker's view current, so you
never run it.

`machinome new <name>` scaffolds `<name>/<name>/<name>.py` with a starter
`Solid2Node`, `<name>/<name>/test_<name>.py` with the two default
contracts, an empty `__init__.py`, a `.gitignore` covering the build
path, and a `pyproject.toml` declaring the model. It refuses an existing
directory.

`machinome import-step FILE` scaffolds project-owned source from a STEP
document's assembly structure: `parts.py` with one `StepNode` subclass
per part product (exact `part` name, `angular_deflection = 0.5`) and
`assembly.py` with one `AssemblyNode` per assembly product, one declared
child per occurrence and a `render()` placing each by the document's own
`rotate`/`translate` pair, at rest, with no driver. It loads no node,
never overwrites (either file present stops it), refuses a document with
a mirrored or scaled placement, and prints the manifest line to add
instead of editing `pyproject.toml`. Edit the generated files as your
own; regenerate only by removing them.

`machinome export` writes `manifest.json`, deduplicated `models/`, and unless
`--no-widget` a self-contained viewer copied from the installed
`machinome-viewer` package; without that package, export with
`--no-widget` or the command fails naming the `viewer` extra. Exports
carry drivers, instructions and animation and never freeze a pose.
`--layer KEY` exports one layer's parts: a key the model does not declare, a
model with no layer and a layer holding no part are refused (exit 1,
nothing written), and the manifest gains a top-level `layer`.
When the project root is inside a Git work tree with a commit checked
out, `manifest.json` also carries a top-level `source: {revision,
dirty}`: the full commit hash and whether `git status --porcelain`
listed anything when the export started (a changed tracked file or an
untracked file the project does not ignore). It is absent outside a
work tree, without a commit or without `git`; it is additive, moves no
document version, and a dirty tree is exported all the same.

## Build directory

`SOLID_BUILD_DIR` (default `_build`) is an ordinary directory under the
project root, written directly. Per node it holds `<script>-<uniq_id>.scad`
and `.stl`, plus `.brep` for an exact node, `.dxf` for a sheet part (the
cut file) and for a bent sheet (the flat), `.bend.txt` for a bent tube
(the bend file), and
`.marking-<name>.stl` per declared marking;
artifacts of different parameter sets coexist. Each artifact is written
whole or not at all (temporary file plus atomic replace), every artifact
a snapshot names is in place before the snapshot, and a successful
publication sweeps files the snapshot no longer references. Builds of
one project serialize on an advisory lock file beside the build directory
and are never held while watching or testing.

Inside a publication:

- `viewer.json` — `{format: "machinome-export", version, animation:
  {fps, frames, loop?}, drivers, instructions, bindings?, program?, root, pieces}`.
  `version` is 2; 3 when the tree holds a flexible part; 4 when the
  document carries a `bindings` table, which the serializer publishes
  whenever a subexpression repeats across the document (a shared value
  reaching two nodes is enough, so nearly every animated model is version
  4). A root declaring `Time.running()` always publishes version **5**,
  with `program`, even if it has no flexible or shared expressions.
  `bindings` is an ordered array of `{name, expression}` entries,
  names `_b0`, `_b1`, ..., each expression under versions 2–4 naming only
  `$t`, declared driver ids and earlier entries; an operation or flexible `params`
  expression references an entry by its bare name, and an expression the
  serializer cannot read is published verbatim with a warning. A viewer
  older than API 7 refuses version 4. `drivers` and `instructions` are
  tables keyed by qualified id (empty for a driverless model). Each tree
  node carries `name`, `type`, `color`, `mtime`, `operations`, and either
  `children`, a rigid node's `model` path relative to the build directory
  with its `piece` id (plus an optional additive `markings` list of
  `{name, model, color, mtime}` when it declares markings), or a flexible
  leaf's `flexible` spec. Operations
  serialize as `['r', angle, axis]` / `['t', vector]` with raw
  expressions; animated values keep symbolic `$t` and qualified driver
  ids under non-running roots. Under version 5, joint placements name
  their banked coordinate ids; ports and flexible parameters read the
  committed bank, and the clock is `program.clock` (`time`), not `$t`.
- In version 5, `program` carries the coordinate table and rest values,
  intermediates, ordered compiled edges and jump plans, spans, candidate
  input sources, identity, clock name and integration constants. It is
  the program Python `Sim` runs, not a second project-authored format.
  Both absolute and relative instructions publish. A running root that
  cannot construct a run cannot build/export a program either. Shared
  expressions may additionally name bank coordinates, the clock and
  compiler-minted branch placeholders. Do not hand-author those tables.
- In version 8, a CLOCKED root publishes `states` beside `drivers` and a
  top-level `clocked` object instead of `program` (the two never appear
  together), whose pose expressions read the declared states as free
  names. See "Clocked simulations".
- the rendered STLs at the `model` paths.
- `errors.json` — `{error, tstamp}`, written atomically on a failed build
  and removed after the next successful one. A failed build after a
  success may leave a **partially updated** model beside it; the snapshot
  still names files that are present and complete, but do not read it as
  the previous model.

`machinome viewer` prints one JSON object naming the installed bundle
(`path`), the standalone export page (`index`), its integer `apiVersion`,
supported `documentVersions`, and the viewer package `version`; without
the package it prints nothing
on stdout, names `pip install "machinome[viewer]"` on stderr and exits 1.
A consumer must reject a missing or too-old bundle before opening.
An older report without `documentVersions` means support for `[1, 2, 3, 4]`,
not 5. Build/develop/export still publish whatever version the model needs
and warn if the installed viewer cannot render it; a web snapshot refuses
before opening the browser. The development viewer reports versions
1..8 at API 19, so a clocked model (version 8) renders there; an older
installed viewer takes the warn/refuse path.
Viewer API 12 supports version 5, the running controls,
the original `controls` table and bounds that read other coordinates, in
the development checkout; sliding and explicit joint selection require
API 13 or later. Neither capability number implies a published release.

## Viewer HTTP surface

`machinome develop` runs the viewer package's own server as a separate
process on the build directory; a build publication serves nothing. With
it running on `MACHINOME_PORT`:

- `GET /build/viewer.json` and `GET /build/<model path>` — the published
  document and the STLs it names.
- `GET /_viewer` — `{available, apiVersion, remedy}`; `GET
  /_viewer/bundle.js` — the bundle.
- `GET /_build_error` — `{}` when clean, otherwise the active error.
- `WS /ws/reload` — reload signal.
