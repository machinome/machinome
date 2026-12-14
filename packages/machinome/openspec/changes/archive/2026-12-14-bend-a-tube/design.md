## Context

A standalone framework change on the bench `machinome/WTs/bend-a-tube`,
branch `bend-a-tube`, from `8baedf91` ("workflow: model-app-api — what the
Fender-Bender's app showed"). The originating project is `composter`
(`projects/composter/composter-specs.md`; its directory holds that
specification and no Git repository today). Its stand is two hoops, each one
continuous round steel tube bent once through 135° at a centreline radius,
in one plane, both feet then cut horizontal, 22.5° off square, with a bore
through each leg for a crush sleeve (§2 "Bent tube", §4 "Stand", §8 "One
hoop sketch, used twice"); §11 fixes a regression case (`H` 960, `Z_f` 10,
`R_b` 80, `q_c` 60, `r_t` 14) whose expected values include "each leg to
tangent 1126.35", "ideal tube blank per hoop 2441.20" and "front-to-rear
foot centre spacing 1009.89". Its axle, rear spreader, rotor centre tube,
thrust spacers and crush sleeves are straight tubes cut square. The
specification states no wall thickness; the 2 mm wall below is the
example's.

What the pilot decided on 14 December 2026, answering "accept
recommendation" to the proposal the orchestrator brought him, and nothing
more: a leaf `Build123dBentTubeNode` in `machinome.node.build123d`;
`render()` returning `RoundTube(centreline, outside_diameter=..., wall=...)`,
the one new public name beside the node; `adjust(self, tube)`, the hook the
STEP and STL leaves have, receiving the bent stock and returning it trimmed
and drilled; a plain-text, nominal bend file kept like the bent sheet's flat,
in the form of the example he was shown (Decision 6); straight tubes as the
same node with no bend rows; refusals of a spline or a kink, of a bend
radius the section cannot turn and of anything else returned, a solid
included; square sections, a point table, springback and elongation left
out. He was told, and accepted with the recommendation, that build123d has
no tube-bending operation and that the framework would therefore sweep the
section and read the table itself. Everything else here is either the
orchestrator's working assumption, kept or challenged below, or this
design's own decision, and is labelled so.

**Authority and review.** The pilot's instruction, on 14 December 2026, after
that answer: "orchestrate it, using opus, to build the framework and the
composter validating it." That authorizes this change's proposal and its
implementation in advance, with the composter as the validating project; it
authorizes no integration into the framework's main branch, no push and no
release. These artifacts were written by an Opus agent and reviewed by the
orchestrating agent, which is not a human review of the text. The review
changed three things: the number rule (Decision 6), the run on the kernel
the composter builds on (Decision 9), and a wrong section reference in the
proposal.

Paths are the repository's when they start with `packages/`, the framework
directory's (`packages/machinome/`) otherwise. `<bench>` is
`/home/asa/devel/machinome/machinome/WTs/bend-a-tube`; `<pinned>` is
`<bench>/.venv/bin/python`: build123d 0.10.0, cadquery-ocp 7.8.1.1.post1,
cadquery 2.7.0, ezdxf 1.4.4, the framework and `machinome-node-build123d`
0.9.0 from the bench, editable. Facts were measured on 14 December 2026 at
`8baedf91` unless marked *inferred*. Every probe below was run as
`env -C <bench>/packages/machinome <pinned> -I -c '<probe>'`, writing no file.

### How this differs from the bent sheet

The bent sheet's folding and unfolding are build123d's own sheet-metal
operations, and the pilot had ruled that the framework writes no folding of
its own (ADR-204). build123d has no such operation for tube: neither 0.10
nor 0.14 has a tube or pipe bending operation, and the sheet-metal
operations of 0.14 do not cover tube (the orchestrator's survey, reported to
the pilot; on `<pinned>` no name of `build123d` contains `tube`, `pipe`,
`bend`, `sheet` or `unfold`). So here the framework does two steps itself:
it sweeps the annular section along the centreline with build123d's
`sweep`, and it reads the bend table off the centreline's lines and arcs.
Neither is a geometric construction of its own: the solid is build123d's
sweep, and the table is the centreline's own edges, each a line or a circle
whose length, radius, tangents and centre build123d reports. What is the
framework's is the arithmetic of turning those edges into rows (Decision 5)
and the refusals.

### The need, reproduced

- `from machinome.node.build123d import Build123dBentTubeNode, RoundTube`
  raises `ImportError: cannot import name 'Build123dBentTubeNode' from
  'machinome.node.build123d' (...). Did you mean: 'Build123dBentSheetNode'?`.
- A `Build123dNode` subclass whose `render()` sweeps a 28 × 2 mm section
  along a `FilletPolyline` of radius 80 drawn on `Plane.YZ` returns a
  `build123d.topology.composite.Part`, one valid solid, which
  `Build123dNode.validate` admits; the class's `kept_artifacts()` is `()`,
  and the `Part` carries no attribute naming a bend, a tube or a centreline.
  So the hoop can be written today, as a solid with no bend data, and its
  build writes nothing for a bender. (Validated on an instance made without
  a project, `object.__new__`, since constructing a node needs its source
  file; not built.)

### The composter's hoop, measured on `<pinned>`

The hoop of §11, drawn as the orchestrator's spike draws it
(`FilletPolyline(front_foot, apex, rear_foot, radius=80)` on `Plane.YZ`, the
apex where the two leg lines meet):

- The ideal centreline (feet at z = 10): one `Wire` of three edges, `LINE`
  1126.35, `CIRCLE` of radius 80 and length 188.50 through 135°, `LINE`
  1126.35; length 2441.20; ends 1009.89 apart; crown high point z = 1100.
  These are §11's own values.
- Drawn past the foot plane by `r_t tan 22.5°` = 5.799 mm at each end, so
  the horizontal cut has stock to cut: `LINE` 1132.152, the same arc, `LINE`
  1132.152; length 2452.79995 (exactly `2l + 3πR_b/4 + 2 r_t tan β`, with
  `l` = 1126.3532 and the feed 1132.1522). `BuildLine(Plane.YZ)`'s `.line` is
  a `build123d.topology.composite.Curve` holding one open wire.
- The turn between consecutive tangents at the two joints: 0.0 and
  2.1 × 10⁻⁸ rad.
- `sweep((path ^ 0) * (Circle(14) - Circle(12)), path)`: a `Part`, one valid
  solid, volume 400696.3 mm³, equal to the section's area times the
  centreline's length to the printed precision; faces four cylinders, two
  tori, two planes; 0.03 to 0.06 s.
- The bent stock minus a box below z = 10 and minus two cylinders of radius
  5 through the legs at z = 60, parallel to X: a `Compound` holding one
  valid solid, lowest point z = 10.0, volume 398160.1 mm³, faces eight
  cylinders, two tori, two planes; the booleans took 0.38 s.
- The orchestrator's spike (`tubespike/hoop.py`, run with its export line
  removed) prints the same table, length, spacing and face counts, and then
  fails on `<pinned>` at its own diagnostic line, `round(f.radius, 3)` on a
  face whose `radius` is `None`; that line reports nothing this change
  needs.

### Further measurements on `<pinned>`

- **Several bends.** With `FilletPolyline` of radius 20 through
  (0,0,0), (100,0,0), (100,100,0) and then (100,100,100): two bends of 90°,
  the second's rotation +90 by Decision 5's rule; ending at (100,100,−100)
  instead: −90; a planar S, ending at (200,100,0): 180. Each sweeps into one
  valid solid.
- **A bend of 180°.** A `JernArc` of 180° between two lines: the tangents at
  its ends are opposite, so their cross product, which the spike uses as
  the bend plane's normal, is (0, 0, 0); the arc's `arc_center` gives the
  normal as the start tangent crossed with the direction to the centre,
  (0, 0, 1). Decision 5 uses the latter.
- **Bend radius against outside radius**, a 28 × 2 tube around one arc
  between two lines: centreline radius 15 and 14.5, one valid solid with
  the volume of section times length; 14, equal to the outside radius, one
  solid the kernel calls valid, its inside wall pinched to a point on the
  bend's axis (*inferred* from the geometry: a torus whose major radius
  equals its minor radius touches itself at its centre); 10, `is_valid`
  false, volume 137708.6 against the expected 137916.8, with build123d's
  warnings "Boolean operation unable to clean".
- **Paths.** `Polyline` through three collinear points makes one `LINE`;
  through a corner, two `LINE`s whose tangents differ by 58°; a `Spline`
  makes a `BSPLINE` edge; `FilletPolyline(..., close=True)` makes a closed
  wire; two disjoint `Line`s in one `BuildLine` make a `Curve` of two
  wires; a bare `Line` is an `Edge` whose `wires()` is empty. The edges of
  the hoop's wire, in `order_edges()` order, run from the wire's start
  (`wire @ 0`) to its end.
- **A straight tube.** The section swept along one 1278 mm `Line`: one valid
  solid.
- **adjust() cutting the stock in pieces.** The bent stock minus a slab
  through both legs: a `Compound` of three solids.

### The name `adjust` in the catalogue

The workspace rule says the names a node class reserves do not grow. `adjust`
is not added to the node base: it is an optional method the new leaf reads,
as `StepNode` reads it (`getattr(self, 'adjust', None)` in
`_materialized_shape`) and `StlNode` reads it, so it reserves nothing on any
other node. The pilot decided it. Searched as the rule asks, the project
catalogue (`/home/asa/devel/machinome/projects`, Python files, excluding
virtual environments, `site-packages`, `node_modules` and `.git`) holds
1073 definitions `def adjust(` in 638 files: `enigma-i` 721, `Calculators`
184, `enigma-i-worktrees` 46 (by its name, worktrees of `enigma-i`), `KZG-Marble-machine` 31,
`3D-Printers` 23, `Robotic-Hands` 21, `Robotic-Arms` 16,
`v8-engine-printables-1494957` 8, `Actuators` 8, `Robots` 5, `dragon-r1` 3,
`Locks` 2, `Lab-Equipment` 2, `Robots-Bipedal` 1, `OpenAstroMount` 1,
`CycloidalDrive` 1. By signature: `(self, shape)` 972, `(self, mesh)` 94,
`(self, source)` 5 (one Voron-2 test module), `(node, shape)` 2 (two
Voron-2 evidence probes). None of the 638 files mentions `Build123d`: every
one is the STEP or STL leaf's hook (*inferred* from the signatures and that
absence, not from reading each class), so the bent tube's reading of the
same name meets no existing use.

### Constraints from the contract

- `tests/test_leaf_contract_reach.py` holds `machinome.node.build123d` to
  the declared leaf contract: it may import from the core only the declared
  modules and may not define or read through `self` a private member of a
  leaf base.
- `tests/test_bent_sheet.py`'s `test_importing_the_module_imports_no_build123d`
  holds the module to importing no build123d; a `RoundTube` must therefore
  be made without it.
- `brep-geometry` holds the conversion hook to a rewrap of the kernel object
  of what the node derived; the bent sheet set the precedent of a derived
  solid (ADR-204).
- `leaf-contract` (since `bend-a-sheet` and `keep-the-cut-file`): a B-rep
  leaf's kept artifacts are in its currency, kept by a build's sweep, and a
  kept artifact its `materialize` leaves stale is refused. The bend file
  needs nothing more from the core.

## Goals / Non-Goals

**Goals:**

- The interface the pilot accepted: `render()` returning a `RoundTube`,
  `adjust()` trimming and drilling, the bent stock swept and the bend table
  read by the node, on the declared kernel.
- The bend file, produced only when stale, kept by a build, derived from the
  centreline and never from what `adjust()` returns.
- The composter's hoop and its straight tubes built from it, its bend file
  in the form the pilot was shown.

**Non-Goals:**

- Any dependency, extra, lock or manifest change.
- Square or rectangular sections; an XYZ point table; springback,
  elongation, minimum straight lengths, thinning, flattening and tooling.
- A core base class for tubes; a tube on another backend; a subtractive
  composite node; the production export (`machinome.production`), which
  treats a bent tube as an ordinary rigid piece with an STL.
- Merging consecutive arcs into one bend, or any rewriting of the
  centreline the author drew.

## Decisions

### 1. Where the class lives, what it derives from, and no namespace

`Build123dBentTubeNode(BrepLeafNode)` and `RoundTube` in
`packages/machinome-node-build123d/machinome/node/build123d.py`, beside the
three build123d classes, sharing the module and the `build123d` extra (the
pilot's decision; `node-model`: one module per technology). The node
subclasses none of the three: each renders something else, and the four
stay distinct types to `isinstance`. No core base: one backend bends tube,
and the leaf contract does not grow.

**It declares no `namespace`** (this design's decision, from the code). The
three build123d classes declare `namespace = 'build123d'`, under which
`LeafNode.validate` refuses a result whose type's module does not start
with `build123d`; a `RoundTube` is Machinome's, its module
`machinome.node.build123d`, so that guard would refuse the one result the
node accepts. With none declared, the inherited validation refuses `None`
and a list as for every namespace-less B-rep leaf, and the node's own
validation refuses everything else that is not a `RoundTube` (Decision 3),
saying what to return.

The table of supported node types (`machinome/node/supported.py`) gains both
names in the `build123d` row (this design's decision): `RoundTube` is a name
the module defines for a project to import, as `FreeCADJoint` is beside
`FreeCADAssemblyNode`, so the node root refuses
`from machinome.node import RoundTube` naming `machinome.node.build123d`
rather than answering that the name does not exist.

The module's `require_extra` description, which names what the
`build123d` extra serves, gains `Build123dBentTubeNode`, and so does the
`build123d` line of `docs/_ext/manual_extras.toml` (this design's
decision): unlike the bent sheet, the bent tube runs on what the extra
installs, so the lines that say what the extra is for name it. The
description is pinned by `tests/test_kernel_extras.py`, which is edited
red first.

### 2. `RoundTube`

`RoundTube(centreline, *, outside_diameter, wall)`: a plain value object
holding the three as read-only attributes `centreline`, `outside_diameter`
and `wall`, in millimetres, and nothing else. It imports no build123d and
checks nothing when made: every check is the node's, at validation, where
the refusal can name the node (Decision 3). The sizes are keyword-only (this
design's decision), so an outside diameter and a wall, two lengths of
similar size, cannot be passed in the wrong order; the pilot's example
passes both by keyword.

The centreline is build123d's own curve, as the orchestrator assumed and
the measurements bear out: a `Wire` (what `FilletPolyline` and `Polyline`
make in algebra mode), an `Edge` (a bare `Line`, for a straight tube), a
`Curve` (`BuildLine`'s `.line`), or the `BuildLine` builder itself, whose
`.line` is taken, as `Build123dNode` takes a `BuildPart`'s `.part`. Being a
render result, the diameter and the wall may come from the node's build
parameters (`outside_diameter=self.outside_diameter`), which a declaration
on the class could not.

### 3. The development, before anything is written

A private, per-instance development of one render result, made once and kept
with the render result it came from (compared by identity), as the bent
sheet keeps its own:

1. `rendered` is a `RoundTube`;
2. its sizes are positive numbers (`int` or `float`, not `bool`) and the
   wall is less than half the outside diameter;
3. its centreline is one open, connected path of lines and circular arcs,
   consecutive edges tangent, each arc's radius larger than the outside
   radius, read into the bend table (Decision 5);
4. the bent stock, the annular section placed at the centreline's start,
   normal to it, swept along it with build123d's `sweep`, which must be one
   valid solid;
5. when the class has an `adjust`, `adjust(stock)`, whose result must be
   one solid (Decision 4).

`validate(rendered)` calls the inherited validation first and then
develops, so every refusal is raised before `materialize` and before
`shape()` converts. `shape_from_rendered(rendered)` returns the kernel
object of the developed solid (`.wrapped`), a rewrap of the solid the node
derived. `materialize(rendered)` develops first, calls the base's
`materialize` (the `.brep` and `.stl`, each only when stale), then publishes
the bend file (Decision 7). On the hoop the development costs about 0.45 s
(sweep 0.06 s, the composter's booleans in `adjust` 0.38 s), paid only on a
path that renders. `render()` is the author's; the class defines one that
raises `NotImplementedError` saying what to return, as the bent sheet does.

**Tolerance.** Two edges are tangent when the angle between the first's end
tangent and the second's start tangent is at most 1 × 10⁻⁶ rad (this
design's decision): fifty times the 2.1 × 10⁻⁸ rad measured at the hoop's
fillet joint, and 0.00006°, far below any kink a drawing means.

**The wordings** (`<label>` is `<name> (<Class>)`, `<Class>` the class's
`__qualname__`; numbers in a message as Decision 6 writes them):

- not a `RoundTube`: `TypeError: <label> is a bent tube and its render()
  returned <module>.<qualname>: return RoundTube(centreline,
  outside_diameter=..., wall=...), the tube's centreline with its stock. The
  node sweeps the solid from it; trim and drill it in adjust().`
- a size: `ValueError: <label> returned a RoundTube of outside diameter
  <d> and wall <w>: both are positive lengths in millimetres.`
- the wall: `ValueError: <label> returned a RoundTube whose wall, <w>, is
  not thinner than its outside radius, <r>: a tube's wall is less than half
  its outside diameter.`
- not a curve: `TypeError: <label> returned a RoundTube whose centreline is
  <module>.<qualname>: give a build123d Wire, Edge or Curve, or the
  BuildLine builder it was drawn in.`
- not one open path: `ValueError: <label>'s centreline is <n> separate
  paths` or `... is closed`, followed by `: a bent tube is one length of
  stock, bent along one open path.`
- an edge that is neither: `ValueError: <label>'s centreline has a <kind>
  edge, edge <k> from its start: a tube bender makes straight runs and
  circular bends only, so draw the centreline of lines and tangent arcs.`
  (`<kind>` is build123d's `GeomType` name, `BSPLINE` for a spline.)
- a kink: `ValueError: <label>'s centreline turns <angle>° between edges
  <k> and <k+1>, at <point>, with no arc: a bender turns a tube only around
  a bend radius, so join the runs with a tangent arc (FilletPolyline's
  radius).`
- too tight: `ValueError: <label>'s bend <k> has a centreline radius of
  <R>, not larger than the tube's outside radius, <r>: the inside of the
  bend would cut through itself.`
- the sweep: `ValueError: <label>: build123d could not sweep its tube:
  <build123d's message>` (from the original), or `<label>: its swept tube
  is <n> solids, not one.` / `<label>: its swept tube is not a valid
  solid.`, saying what was found and no cause. The first draft ended both
  with `: the centreline brings the tube through itself.`, marked
  *inferred*; the orchestrator's review measured otherwise (14 December
  2026, on build123d 0.10 with OCP 7.8 and on 0.14 with OCP 8.0): a 28 × 2
  tube whose planar centreline crosses its own first run sweeps into one
  solid build123d calls valid, its volume less than the section's area
  times the centreline's length (123301.8 against 128810.9 mm³). Such a
  tube is not refused, no input was found that reaches either branch once
  the earlier checks pass, and the two stay as a guard against writing
  anything but one valid solid as the part.
- `adjust()`: Decision 4.

The refusals are the geometric impossibilities only (the orchestrator's
assumption, kept). A minimum straight length, thinning, flattening and
tooling are the fabricator's and are not checked; the composter says so
itself ("Check thinning, flattening and minimum straight lengths with the
fabricator").

The refusal of a sweep that is not one valid solid is this design's
addition to the orchestrator's list: the bent sheet refuses a sheet that
thickens into more than one solid for the same reason, and without it an
invalid solid would be written as the part.

Considered:

- **Checks in `RoundTube`'s constructor.** A refusal there cannot name the
  node, and the constructor would have to import build123d to look at the
  centreline. Refused.
- **Sweeping in the conversion hook.** Makes the hook a construction,
  against `brep-geometry`, and a bad `adjust()` would be found after the
  `.brep` was written. Refused, as the bent sheet refused it.

### 4. `adjust(self, tube)`

Read as `StepNode` reads it, `getattr(self, 'adjust', None)`, and called
once per development with the bent stock, build123d's `Part` from `sweep`
(the pilot's decision; the orchestrator's assumption that it is optional,
receives a build123d object and returns one solid, kept). What it returns
is admitted as a `Build123dNode` admits a render: a build123d `Part`,
`Solid` or `Compound`, or a `BuildPart` builder whose `.part` is one (the
module's `build123d_shape`), and its solids are counted by the B-rep
engine, as `Build123dNode.validate` counts them; it must hold exactly one.
The composter's own `adjust` returns a `Compound` of one solid (measured),
which is why a `Compound` is admitted.

- anything else: `TypeError: <label>'s adjust() returned
  <module>.<qualname>: return the tube as one build123d solid, trimmed and
  drilled.`
- not one: `ValueError: <label>'s adjust() returned <n> solids: one bent
  tube is one piece.`

An exception raised inside `adjust()` propagates unchanged: it is the
project's code, as with the STEP and STL leaves.

`adjust` is not defined on the class, so `Build123dBentTubeNode` has no
member of that name and the API reference documents it in the class
docstring, as `StepNode`'s does.

### 5. Reading the bend table

The table is read from the centreline the author drew, in `order_edges()`
order, which runs from the wire's start to its end (measured):

- A run of consecutive `LINE` edges is one straight, its feed the sum of
  their lengths (collinear lines, which `Polyline` already merges, are one
  feed if an author splits them); a bend with no straight before it has
  feed 0, and so has the last `feed` when the centreline ends in an arc.
- Each `CIRCLE` edge is one bend: its angle `length / radius` in degrees,
  the turn from straight; its radius the circle's. Consecutive arcs are
  consecutive bends with feed 0 between them; nothing is merged (Non-Goals).
- **The bend plane** of an arc is the plane its normal `n = t₀ × ĉ`
  defines, `t₀` the tangent at the arc's start and `ĉ` the unit direction
  from its start point to its centre (`arc_center`). The spike's
  `t₀ × t₁` is the same normal for any angle short of 180° and is zero at
  180°, a U-bend (measured), so it is not used.
- **The rotation** of a bend after the first is
  `atan2((n_prev × n) · t₀, n_prev · n)` in degrees, in (−180, 180]: the
  angle from the previous bend's plane to this one's, right-handed about
  the direction of feed `t₀`. Two bends in one plane turning the same way
  have rotation 0, turning opposite ways 180 (the planar S, measured); a
  bend out of plane takes the sign of the right-hand rule about the feed
  (+90 and −90, measured). The first bend's rotation is 0.
- The cut length is the centreline's whole length, the feeds and the arcs'
  lengths together, as drawn (the orchestrator's assumption, kept): the
  hoop's centreline is drawn past its feet so the saw has stock to cut, and
  that stock is in the cut length.

That the file states `rotation` at all is the orchestrator's assumption, kept:
the composter's hoop has one bend, whose rotation is 0 by definition, but a
table without it is wrong for any two bends out of plane, and the rule is
fixed now so the file never changes meaning. Its sign convention is tested
on the test-only shapes above; no project has exercised it, and a bender's
own convention may be the opposite (Risks).

### 6. The bend file

`<basepath>.bend.txt` (this design's decision on the name, Decision 7), ASCII,
each line ending in a line feed:

```
Round tube <outside diameter> x <wall> mm, cut length <length> mm
feed <straight>, rotation <rotation>, bend <angle>, radius <radius>
...
feed <straight>
```

one `feed, rotation, bend, radius` line per bend in the order the tube is
fed, and the last `feed` always present. A straight tube is the first line
and `feed <length>`. Each field is named on its line, so the file reads
without a legend.

**How a number is written**: by the bent sheet flat's rule, with its helper
and its two constants (`_note_number`, `_ANGLE_PLACES`, `_LENGTH_PLACES`), so
the framework's two manufacturing files write a number one way: in decimal
notation, never an exponent, an angle in degrees rounded to at most two
decimals and a length in millimetres to at most three, then with trailing
zeros and a trailing point removed, and a negative zero written `0`. That
removes the kernel's noise (`134.99999999`) and rounds nothing a bender or a
saw is set to.

The example the pilot was shown wrote the hoop's feed as `1132.15`, rounded
by hand by the orchestrator; the feed is 1132.1522, which the rule writes
`1132.152`. The first draft of this design wrote two decimals for a length
to reproduce the example to the digit. The orchestrator ruled at review, on
14 December 2026, for the flat's rule: the pilot accepted the file's form,
not a number of decimals, and one rule for both files is less to explain
and less code. The difference of that one digit is reported to the pilot.
The cut length reads `2452.8` either way (2452.79995).

For the composter's hoop the file is:

```
Round tube 28 x 2 mm, cut length 2452.8 mm
feed 1132.152, rotation 0, bend 135, radius 80
feed 1132.152
```

Nominal: the centreline as drawn, no springback (the composter's §2: "A
bender reading the turn from straight should produce 135° after
springback"), no elongation. The file states the stock it was drawn for and
nothing about material, bender or die.

Considered:

- **Rows of numbers without names** (a bare `1132.15 0 135 80`). Shorter
  for a program and ambiguous for a person, who is the only reader the file
  has so far. Refused.
- **CSV.** Makes the stock line a special row or a second file. Refused;
  nothing reads one yet.
- **Points (XYZ).** Left out by the pilot.

### 7. The bend file joins the artifact lifecycle

The bend file is published in `materialize` through `publish_artifact`,
which writes it only when stale, stamped and recorded like the `.stl`, and
declared in `kept_artifacts()` as the node's one kept artifact. Under the
rule `bend-a-sheet` made and `keep-the-cut-file` extended to the flat
sheet, a B-rep leaf's kept artifacts are then in its currency (the leaf is
prepared again, and a build not current, while the file is stale or
missing) and a build's sweep keeps them while the node is in the published
tree. No core change is needed.

The finding `bend-a-sheet` recorded, a flat sheet's DXF removed by a
build's sweep after a build that published a new document, came from a cut
file that no `kept_artifacts()` declared, so the sweep took it for an
unreferenced file; `keep-the-cut-file` fixed it by declaring it. The bend
file is declared from the start. Its name is chosen so the sweep cannot
mistake it for anything else: it begins with `basepath`, as
`publish_artifact` requires, and ends in `.txt`, none of the endings the
sweep treats by name (`.brep`, `.lock`, `.tmp`, a currency record's
`.sources`, a piece fact's `.piece-facts.json`); `.bend` says what it
holds and `.txt` that it is text. The proof includes the build sequence that
showed the finding (Decision 8).

No attribute names the path: `kept_artifacts()` is how it is reached, as for
the bent sheet's flat (`bend_file, = hoop.kept_artifacts()`).

### 8. The rejected alternative

For the record, as the pilot was shown it: `render()` returning the
finished solid, and the framework recognising the tube from its cylinder
and torus faces. The finished hoop is recognisable in this way (its faces
are cylinders, tori and planes only, measured), but the framework would
carry a recogniser of its own, with cases to refuse that the returned
centreline never meets: a cross bore of the tube's own radius makes a
cylinder indistinguishable from a straight run's, a cut end changes a run's
length from the stock's, and the table would be inferred where a centreline
gives it exactly by construction. The pilot accepted the centreline.

### 9. The proof

Every pytest run from `packages/machinome` with `<bench>/.venv/bin` first
on `PATH`, `-q -rs -p no:cacheprovider`, one process at a time, logs outside
the bench.

New tests, red first, all on the declared kernel and so in CI:

- `tests/test_bent_tube.py`, with the manual's project
  `docs/howto/bent_tube/` (Decision 10) and the fixture project
  `tests/bent_tube_project/` (the test-only shapes):
  - importing `machinome.node.build123d` and making a `RoundTube` import no
    build123d (subprocess); the four build123d node classes are distinct
    both ways; both names are in the `build123d` row and refused by the
    node root naming the module; the node is a B-rep leaf without rendering;
  - the hoop: the ideal centreline's table (one bend of 135° at radius 80,
    straights 1126.35, length 2441.20, ends 1009.89 apart, to 0.01); the
    stock's volume equal to the section's area times the length (to 0.1
    mm³); the adjusted hoop one valid solid, lowest point z = 10 (to 0.001),
    faces cylinders, tori and planes only; its bend file byte for byte the
    example; the bend file of the same hoop without `adjust` the same bytes;
  - the straight tube's solid and bend file;
  - the rotation on the test-only shapes: +90, −90, 180, and a 180° bend's
    plane;
  - the number rule on the kernel's noise and on values finer than it
    writes;
  - each refusal of Decisions 3 and 4, each before any artifact exists: a
    `Part`, `None` (the inherited wording), a size of 0, a wall of 14 on a
    28 tube, a centreline that is not a curve, two paths, a closed path, a
    spline, a kink, a radius of 14 and of 10 on a 28 tube, `adjust()`
    returning three solids and returning a curve;
  - currency: a second assemble rewrites nothing; a lost bend file alone is
    written again with the `.brep` and `.stl` untouched; `machinome build`
    of a copy of the manual's project leaves the bend file in the build
    directory after a first build, after a `touch` of the module and a
    build, and after its removal and a build;
  - a fusion of the hoop with a CadQuery part is B-rep and one solid.

Existing tests edited because the roster they spell moves, each run red
against the unchanged table first, and named in `evidence.md`:
`tests/test_supported_node_types.py` (`NODE_TYPES`),
`tests/test_leaf_addresses.py` (`LEAF_MODULES`),
`tests/test_node_root_exports_nothing.py` (the table's classes that were
never the root's names), each gaining `Build123dBentTubeNode` and
`RoundTube`; `tests/test_kernel_extras.py` (the `build123d` description,
Decision 1).

`<ocp8>` is `/home/asa/devel/machinome/machinome/WTs/ocp8-bend-a-tube/.venv/bin/python`,
a local, uncommitted environment the orchestrator built for this bench by
the recipe of the bent sheet's (build123d 0.14.0, cadquery from its master
branch, OCP 8.0.1.1, every package of this bench editable). The composter
holds bent sheets and bent tubes in one project, so it builds there; CI does
not run that kernel, so the new tests are run on it by hand (the
orchestrator's addition at review).

The runs:

| Run | Expected |
|---|---|
| the new module and the four edited tests before any source edit | the new tests fail for want of the names; the roster and extra tests fail against the unchanged table and description |
| the same after | green |
| `tests/test_bent_sheet.py`, `tests/test_leaf_contract_reach.py`, `tests/test_node_root.py`, `tests/test_build123d_adapter.py`, `tests/test_sheet_leaf.py` | green |
| `tests/brep_engine_golden.py --check` and `tests/leaf_contract_golden.py --check`, before and after | 0 differences: no artifact byte of an existing node moves |
| the whole core suite, at the base and after, compared test by test | the base's outcomes plus the new tests |
| `tests/test_docs_structure.py`, `tests/test_release_records.py`, `tests/test_manual_extras.py` and the strict docs build `python -m sphinx -b html -n -W --keep-going docs <out>` | green but what is red at the base |
| `flake8 --max-line-length=89` of the touched modules and tests, against its count at the base | no new line |
| `tests/test_bent_tube.py` and `tests/test_bent_sheet.py` on `<ocp8>` | green: the bent tube builds the same where a bent sheet folds |

### 10. Records, manual and the public contract

- **`docs/howto/tube-parts.rst`**, "Bend a part from tube", a new page:
  no page owns tube, and the sheet page's subject is sheet stock. Listed in
  `docs/index.rst`'s how-to guides after `howto/sheet-parts`, declaring
  `.. needs:: build123d`. In this order: what a bent tube is and the
  status (experimental; no bender or bending software has read the file;
  nominal, no springback); writing the centreline and the `RoundTube`;
  `adjust()`; a straight tube; the bend file, its lines, the rotation's
  sign and the number rule, its path through `kept_artifacts()`; the
  refusals and what is not checked; what is deliberately not covered.
  Machines are described by kind ("a stand hoop", "a straight spreader"),
  never by project.
- **The page's examples are files the tests build**: the project
  `docs/howto/bent_tube/` (`pyproject.toml` with a `[tool.machinome]`
  model, `hoop.py`, the stand hoop with its feet cut and its legs bored,
  and `spreader.py`, a straight tube), included whole by
  `.. literalinclude::`, each importing every name from its place and
  naming every value as a module constant.
- `docs/howto/backends.rst`: a row for `Build123dBentTubeNode`, "You write"
  `render()` returning a `RoundTube`, B-rep yes, "Needs"
  `machinome[build123d]` (:doc:`tube-parts`); "defines three classes"
  becomes four.
- `docs/reference/api.rst`: `.. autoclass::
  machinome.node.build123d.Build123dBentTubeNode` with `render` and
  `kept_artifacts`, and `.. autoclass:: machinome.node.build123d.RoundTube`,
  after the bent sheet; the class docstring states what `render()` returns,
  `adjust()`, the bend file and the refusals, and names no workspace or
  project.
- `docs/_ext/manual_extras.toml`: the `build123d` line names the bent tube
  (Decision 1).
- `docs/project/changelog.rst` and `HISTORY.rst`, `Unreleased`: one bullet
  each, saying what a project gets, that it runs on the declared kernel,
  and that no bender has read the file; the history bullet names the
  change.
- `docs/project/status.rst` is not edited, as `bend-a-sheet` did not edit
  it: no requirement asks the status page to name a capability.
- `packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md`:
  the import line, a row of the node kinds table, a bullet with `RoundTube`,
  `adjust()`, the refusals and the bend file, and the instance surface and
  build directory lines naming the bend file. Same commit as the code.
- Not changed: the package README; the status page; `workflow/`, which
  holds no plan this change was cut from.
- **An ADR**, extracted after implementation under `docs/adrs/NODE/` with
  the next free number: a bent tube is authored as its centreline and
  stock; the framework sweeps and reads the table itself, because build123d
  has no tube operation, the difference from ADR-204 stated; `adjust()`;
  no namespace; the bend file's convention, the rotation's sign and the
  number rule; the rejected recogniser. Indexed in `docs/adrs/README.md`;
  `docs/architecture.md`'s paragraph on parts made from stock names the
  bent tube and the ADR.

## Risks / Trade-offs

- [No bender has read the file] → The status says experimental in the
  manual, the changelogs and the docstring. Feed, rotation and angle is the
  common plain-text form of bend data, and no single file standard was
  found behind it; a bender's software may want another layout, units or
  sign. The file names each field, so a person can key it in.
- [The rotation's sign may be the opposite of a given bender's] → Stated in
  the manual with the rule and tested; only the single bend, whose rotation
  is 0, is exercised by a project.
- [The framework does geometry of its own here, unlike the bent sheet] →
  Limited to reading edges build123d reports and to the arithmetic of
  Decision 5; the solid is build123d's sweep. The hoop's table and lengths
  are checked against the composter's own regression values.
- [The bent tube is proved in CI on the declared kernel only] → The
  composter holds bent sheets too, so it builds on build123d 0.14 with OCP
  8.0, which CI does not run. The new tests are run there by hand on the
  bench's local environment (Decision 9) and the composter's own build is
  on it.
- [A tube passing through itself away from a bend] → Not refused. Measured
  at review on both kernels: a centreline whose runs cross sweeps into one
  solid build123d calls valid, with a volume less than the section's area
  times the length, so the sweep's refusal does not catch it, and no input
  was found that reaches that refusal at all; it stays as a guard. A tube
  that crosses itself, like one whose legs come close without meeting, is
  the project's to test, as clearance is.
- [`adjust()` can turn the part into something no bender started from] →
  The bend file is the centreline's, so it still says what to bend; what
  `adjust()` does after is the saw and the drill, which the file does not
  describe.

## Migration Plan

Tasks in order: the baseline; the reds; the table and the class; the proof;
the manual, the skill and the records; validation in the composter; the ADR.
Rollback is a revert of the implementation commit; nothing is installed or
locked.

## Open Questions

None. The one the first draft raised, how many decimals a length is written
to, was ruled at review (Decision 6).
