# Bent sheet: a part folded from sheet stock, and its flat

**Status:** implemented, not released. The interface was settled by the
pilot in discussion on 2026-12-13; both changes this note plans,
`run-on-ocp-8` and `bend-a-sheet`, are archived
(`openspec/changes/archive/2026-12-13-run-on-ocp-8/`,
`openspec/changes/archive/2026-12-13-bend-a-sheet/`) and were integrated
into main by the merge commit `7f60aa35` on 13 December 2026, so the note
left `workflow/ongoing/` for this archive. The archived changes, the
baseline specs and ADR-204 are the authority; this is the pre-spec record of
that discussion and the plan the two changes were cut from, kept as it was
apart from these status lines and those of "The changes". It does *not*
claim that a bent part has been produced, that any shop has read the flat
file it describes, or that any project has been migrated. The points marked
"working assumption" are the agent's, not the pilot's.

## The need

The Enigma I reconstruction (`enigma-i`) has parts that are bent sheet
steel in the real machine. The framework has no way to say so. They are
written as CadQuery solids drawn in their bent shape:

- `FullHoodSheet` (`simulation/enclosure/enclosure_inspection.py`): the
  hood, a 1 mm roof with four 12.5 mm skirts, drawn as five boxes with
  sharp corners;
- `CoverFrontSheet` (`simulation/enclosure/cover_front_attachment.py`):
  boxes with dropped tabs;
- `SpareLampStrip` (`simulation/enclosure/lid_fittings.py`): an outline
  drawn by hand and extruded;
- `drop_finger` (`simulation/electrical/wiring/common_work_feed.py`): a
  strip with two bend arcs computed by hand.

A solid drawn that way carries no flat: nothing guarantees it can be folded
from one blank, and the build writes nothing a cutter or a press brake can
use. The flat sheet node (ADR-053) answers the same need for a part with no
bends and cannot express a fold.

Producing an Enigma part is not near, so this work will not be validated by
a manufactured part soon. The pilot accepted that on 2026-12-13. The
representative caller of the changes below is the Enigma hood, by its
dimensions. Rewriting the Enigma's parts as bent sheets is not part of this
plan.

## What was settled

**The author writes the folded part and the framework calculates the flat.**
The folding and the unfolding are build123d's, from its sheet-metal
operations (`BuildSheet`, `flange`, `bend`, `thicken`, `unfold`), first
released in build123d 0.14.0. The framework writes no folding of its own:
the pilot ruled out a provisional implementation.

**The author writes `render()`.** No new method name. Every other leaf
that builds geometry in Python is written in `render()`, which returns the
backend's own object; a node type does not add an interface of its own.
`profile()` on the flat sheet node is the one exception in the public
contract. ADR-053 never weighed the name: it takes `render()` to mean the
solid and so needed another method for the author. The pilot keeps
`profile()` for now and set that question aside.

**The class is `Build123dBentSheetNode`**, in `machinome.node.build123d`.

**What `render()` returns depends on build123d's two modes**, both of which
stay the author's choice.

Builder mode returns the `BuildSheet` builder, which holds the folded sheet
together with its thickness, K-factor and reference surface:

```python
from build123d import (BuildSheet, BuildSketch, Rectangle, Locations, Mode, Edge,
                       flange, BendPosition, LengthFrom)
from machinome.node.build123d import Build123dBentSheetNode


class Hood(Build123dBentSheetNode):

    def render(self):
        with BuildSheet(thickness=1.0) as hood:
            with BuildSketch() as plate:
                roof = Rectangle(251, 199)
                with Locations((-31, 23)):
                    opening = Rectangle(83, 76.5, mode=Mode.SUBTRACT)
            outer_edges = hood.rims().sort_by(Edge.length)[-4:]
            flange(outer_edges, length=12.5, angle=-90, radius=1.0, gaps=2,
                   position=BendPosition.MATERIAL_INSIDE,
                   length_from=LengthFrom.OUTER_SHARP)
        return hood
```

Algebra mode returns the folded sheet, a build123d `Shell`, which carries
none of those numbers: build123d itself has the author pass a
`SheetMetalParameters` value to every call. So the class declares one
`SheetMetalParameters` object, under whatever name the project gives it,
and the framework finds it by its type. The author passes the same object
to its own calls:

```python
from build123d import (Rectangle, Pos, Shell, Edge, SheetMetalParameters,
                       flange, BendPosition, LengthFrom)
from machinome.node.build123d import Build123dBentSheetNode


class Hood(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=1.0)

    def render(self):
        roof = Rectangle(251, 199)
        opening = Pos(-31, 23) * Rectangle(83, 76.5)
        plate = Shell((roof - opening).face())
        outer_edges = plate.rims().sort_by(Edge.length)[-4:]
        return flange(outer_edges, length=12.5, angle=-90, radius=1.0, gaps=2,
                      position=BendPosition.MATERIAL_INSIDE,
                      length_from=LengthFrom.OUTER_SHARP,
                      sheet_parameters=self.stock)
```

One object was chosen over separate `thickness` and `k_factor` attributes
because the parameters hold a third sheet-wide value, the reference surface
(`sheet_surface`: which surface the drawn sheet stands for), which places
the solid about the drawn sheet; in the cases `bend-a-sheet` measured it did
not change the flat. An object found by its type
reserves no name on the node, which is the rule for a new declaration.

**The bend radius belongs to each fold**, as `radius=` on `flange` and
`bend`. The node declares nothing about it. One part may hold folds of
different radii.

**From what `render()` returns the framework makes** the solid, by
thickening the sheet, with the `.brep` and `.stl` every B-rep leaf writes,
and the flat, by unfolding it, written as a DXF beside them.

### The flat file

No published neutral standard for marking cuts and bends in a flat pattern
file was found. The practice is a DXF with cut geometry and bend lines on
separate layers, named differently by each CAD vendor. The pilot accepted
this convention for Machinome:

| Layer | What it holds |
|---|---|
| `CUT` | every line the cutter follows: the outline and the holes |
| `BEND_UP` | the centre line of each bend that folds toward the viewer |
| `BEND_DOWN` | the centre line of each bend that folds away from the viewer |
| `NOTES` | text only: each bend's angle and inside radius, and one line with the thickness and the K-factor |

- One file, in millimetres, at 1:1, nominal as ADR-053's is: no kerf.
- The layer name is the only carrier of meaning. Every line is continuous;
  a colour per layer is a viewing aid and means nothing.
- "Up" is toward +Z with the flat lying on the XY plane and seen from
  above, as build123d's `unfold` reports it.
- A bend's angle is how far the sheet turns from flat, so a square flange
  is 90. Its radius is the inside radius.
- The file states the thickness and the K-factor it was developed at,
  because the size of the flat depends on them.
- No bend extent lines and no split between outer and inner cuts.
- A part with no bends is the same file with `CUT` and the thickness note.

Unverified: no cutting or bending software has read this file. Some machine
tools want the R12 DXF version; the flat sheet node writes DXF 2013 and the
bent sheet keeps that until a shop says otherwise. build123d's DXF exporter
writes layers and shapes and has no method for text.

The flat sheet node writes its outline on the default layer `0`. Whether it
moves to `CUT` belongs with the `profile()` question the pilot set aside.

### The kernel

build123d 0.14 needs OCP 8. The framework's pins are cadquery 2.7,
build123d 0.10 and OCP 7.8, and CadQuery's support for OCP 8 is on its
master branch, unreleased. The pilot's rule for this work:

- everything keeps working as it is and the dependencies do not change;
- a user may move their own environment to OCP 8, and there a bent sheet
  works;
- anywhere else, a bent sheet node refuses with an error that names the
  versions it needs.

That takes a compatibility change first: the B-rep engine and the STEP node
name things OCP 8 moved or renamed (the collection types, now in
`OCP.collections`; the `TopoDS` downcasts, which lost their `_s` suffix;
`Bnd_Box.Get()`, which no longer returns six numbers).

Consequences the pilot was told and accepted:

- bending is not exercised by the default suite or by CI, which run on the
  pinned kernel;
- the move to OCP 8 contradicts the declared pins, so it needs dependency
  overrides, one OCP distribution only, and CadQuery from its master branch
  until 2.9 is released. The pilot keeps that recipe local for now; it is
  not committed;
- molejo's exact evaluation imports names OCP 8 no longer has. That is
  molejo's own change in its own repository, made in parallel.

## Measured on 2026-12-13

On a scratch copy of framework main `a0a26b96` with about forty lines of
compatibility changes in the B-rep engine and the STEP node, seventeen
geometry test modules gave the same result on both kernels: 452 passed,
3 failed, 2 skipped on OCP 7.8 (cadquery 2.7.0, build123d 0.10.0) and on
OCP 8.0.1.1 (cadquery 2.9.0.dev0 from master, build123d 0.14.0). The three
failures were the same on both and came from `manifold3d` 4.0.0, which a
fresh resolution installs because `machinome-engine-mesh` declares it
without a bound; the repository's lock holds 3.5.4. Not measured: the rest
of the core suite, the FreeCAD node, snapshots, performance, the catalogue.

On build123d 0.14.0, the Enigma hood written both ways above gave a valid
solid of 253 × 201 × 12.5 mm and a flat of 274.71 × 222.71 mm with four 90°
bends of inside radius 1.0. One plate folded at radius 1.0 at one end and
4.0 at the other unfolded with both radii reported. The K-factor did not
change the folded sheet at all; it changed only the flat, by 0.63 mm across
the hood between 0.5 and 0.3. build123d refuses to unfold a solid.

### What the first change found

`run-on-ocp-8` (archived 2026-12-13, commits `12db0e54` and `2f5266e2` on
the bench) measured the whole core suite on each kernel and corrects this
note in three places.

- The six getters `GetXMin()` … `GetZMax()` do not exist on OCP 7.8. The
  corner methods `CornerMin()` and `CornerMax()` exist on both kernels but
  cannot stand in for `Get()`: on OCP 7.8 `CornerMax()` reads the wrong
  open flags, and 68 of 440 compared boxes, every open one, differed. So
  the pinned kernel still calls `Bnd_Box.Get` itself and OCP 8 its getters.
- The local OCP 8 environment must take build123d's own bound on `ocpsvg`
  (`>=0.7,<0.8`). An override that let 0.8.0 in brought a second OCCT
  binding whose faces build123d 0.14.0 does not take, and the markings' SVG
  reducer failed.
- On the pinned kernel nothing moved: the suite is the base's test by test
  (5140 passed, 1 failed, 24 skipped, the failure a documentation test red
  on main) and the seven golden fixtures are byte for byte the base's. On
  OCP 8.0.1.1 it is 5126 passed, 17 failed, 24 skipped: that same
  documentation test, and sixteen tests that fail inside molejo 0.2.0's
  exact evaluation. With molejo's unreleased branch `run-on-ocp-8` on the
  path those sixteen pass.

On OCP 8 three build123d fixtures write other `.brep` bytes than on the
pinned kernel, with equal volumes, boxes and STL digests. Not covered on
either kernel: the FreeCAD node, whose tests need a FreeCAD runtime.

## The changes

Two, in this order, on the bench `bent-sheet`:

1. `run-on-ocp-8`: the B-rep engine and the STEP node run on OCP 7.8 and on
   OCP 8, with the pins unchanged and every artifact on the pinned kernel
   unchanged. Implemented and archived (change `run-on-ocp-8`, commits
   `12db0e54` and `2f5266e2`), integrated into main at `7f60aa35`.
2. `bend-a-sheet`: `Build123dBentSheetNode`, its refusal on the pinned
   kernel, the flat file, the manual page and the public-contract skill.
   Implemented and archived (change `bend-a-sheet`, commits `ef955e8b` and
   `8359c007`), integrated into main at `7f60aa35`.

## Working assumptions

These are the agent's and stand until the pilot says otherwise.

- No new abstract base in the core. The flat sheet has `SheetLeafNode`
  beside its build123d class; the bent sheet adds one public name only,
  because one backend can fold and there is no second to share rules with.
  The pilot was asked and has not ruled.
- In Algebra mode the class must declare exactly one `SheetMetalParameters`
  object; none, or more than one, is refused.
- A returned builder on a class that also declares a `SheetMetalParameters`
  object is refused, since the two could disagree.
- A returned solid, or anything else that is not a `BuildSheet` builder or
  a sheet, is refused with an error that says what to return.

A known limit of Algebra mode: the declared object is fixed when the class
is written, so a part whose thickness is one of its own build parameters is
written in Builder mode, where the thickness is stated inside `render()`.

## Not in this plan

- `profile()` on the flat sheet node and the layer its DXF uses.
- A bent sheet node on any other backend.
- Kerf, bend deduction tables, a K-factor per material, nesting, tooling.
- Rewriting the Enigma's parts.
- The bound on `manifold3d`, a separate finding.
