## Context

The second of the two changes of `workflow/ongoing/bent-sheet.md`, cut from
commit 7a42c0d3 ("plan: what the first bent-sheet change found") on the
bench `machinome/WTs/bent-sheet`, branch `bent-sheet`. The plan note is the
authority for the interface: the pilot settled it on 13 December 2026, and
this design does not reopen what it settles. Its "Working assumptions" are
the orchestrator's; this design keeps all four (Decisions 2 and 3) and says
where evidence bears on them.

Paths are the repository's when they start with `packages/`, the framework
directory's (`packages/machinome/`) otherwise. `<scratch>` is
`/tmp/claude-1000/-home-asa-devel-machinome/825e689c-ad1d-476e-9bdc-b7df95719fc5/scratchpad/bend-a-sheet/`,
where every probe named below and its output is kept. `<pinned>` is the
bench venv (OCP 7.8.1.1, cadquery 2.7.0, build123d 0.10.0, ezdxf 1.4.4);
`<ocp8>` is `/home/asa/devel/machinome/machinome/WTs/ocp8-local/.venv`
(OCP 8.0.1.1, cadquery 2.9.0.dev0, build123d 0.14.0, ezdxf 1.4.5), local, its
recipe not committed, as `run-on-ocp-8` recorded it. Facts were measured on
13 December 2026 at 7a42c0d3 unless marked *inferred*.

### The need, reproduced

`<scratch>/project/red_today.py`, inside a scratch project with a
`[tool.machinome]` manifest, defines the Enigma hood exactly as the plan
writes it, once in each mode, as a `Build123dNode`, and assembles it:

- **`<ocp8>`** (`red-today-ocp8.txt`): `render()` returns
  `build123d.build_sheet.BuildSheet` and `build123d.topology.two_d.Shell`;
  `assemble()` raises, before any artifact is written,
  `Exception: HoodBuilder is a Build123dNode and should render a build123d
  solid -- a Part, Solid or Compound, or a builder whose .part is one -- not
  BuildSheet`, and the same ending `not Shell` for the Algebra mode.
- **`<pinned>`** (`red-today-pinned.txt`): the project module itself fails
  at its own import line, before any Machinome code runs: `ImportError:
  cannot import name 'BuildSheet' from 'build123d'
  (.../site-packages/build123d/__init__.py). Did you mean: 'BuildSketch'?`.
  build123d 0.10.0 has `thicken` and none of `BuildSheet`,
  `SheetMetalParameters`, `unfold`, `flange`, `bend`, `SheetSurface`.

### build123d 0.14.0, measured

`probe_sheet.py`, `probe_surface.py`, `proto_flat.py`, `probe_edges.py` on
`<ocp8>`; their outputs are the files of the same stem ending `-ocp8.txt`.

- Signatures: `BuildSheet(*placements, thickness, bend_radius=None,
  k_factor=0.5, sheet_surface=SheetSurface.INSIDE, mode=Mode.ADD)`;
  `SheetMetalParameters(thickness, bend_radius=None, k_factor=0.5,
  sheet_surface=SheetSurface.INSIDE)`, a frozen dataclass compared by value;
  `flange(..., radius=None, ..., sheet_parameters=None) -> Shell`;
  `bend(..., radius=None, ..., sheet_parameters=None) -> Shell`;
  `thicken(to_thicken, amount=None, ..., sheet_parameters=None) -> Part`;
  `unfold(sheet, sheet_parameters, align=Align.NONE) -> UnfoldOutput`.
  `SheetSurface` is `INSIDE`, `OUTSIDE`, `MID`, `NEUTRAL`.
- A `BuildSheet` builder has `sheet` (a `Shell`), `sheet_parameters` (a
  `SheetMetalParameters`), `thickness` and `k_factor`, and no `part`. A
  builder with nothing in it still answers `sheet` with an empty `Shell`.
- **The hood, both modes**: the sheet is a `Shell` of 9 faces; thickened, one
  valid solid of 253.00 × 201.00 × 12.50 mm, volume 54080.376 mm³; unfolded,
  a `Shell` of 9 faces (one roof, four bend strips, four flanges) of
  274.71 × 222.71 mm on the XY plane; four bends, each `angle` 90.0,
  `inside_radius` 1.0, `neutral_radius` 1.5, `up` false (the flanges fold to
  −Z). With K-factor 0.3, the same solid and a flat of 274.08 × 222.08 mm,
  in both modes.
- **Per-fold radii**: a 100 × 40 plate flanged at one end with radius 1.0 up
  and at the other with radius 4.0 down at 60° unfolds with bends
  `(90.0, 1.0, up)` and `(60.0, 4.0, down)`.
- **The reference surface**: on a flange of 2 mm stock, across every
  `BendPosition` and both `LengthFrom`, `INSIDE`, `OUTSIDE`, `MID` and
  `NEUTRAL` give the same solid volume and the same flat, and place the
  solid differently about the drawn sheet: from z = −2 (`INSIDE`), −1 (`MID`,
  `NEUTRAL`) or 0 (`OUTSIDE`) for a plate drawn at z = 0. So the reference
  surface decides where the solid stands relative to the sheet the author
  drew, and it must reach `thicken`; on these parts it did not change the
  flat. (This corrects the plan's "both the thickening and the unfolding
  depend on it" to what was measured; build123d's `unfold` still takes it.)
- **The flat**: `unfold` lays the flat on the XY plane, normal +Z, whatever
  plane the sheet was folded on (the hood built on `Plane.XZ` unfolds to the
  same 274.71 × 222.71 flat at z = 0). Fusing the flat's faces and cleaning
  the result gives one face: for the hood an outline of 20 edges (the
  corner reliefs of `gaps=2` included) and one hole of 4, and no edge where a
  bend strip meets a flat (the strip of the bend at x = −125.678 is 1.57 wide
  and no `CUT` line lies at its sides).
- **Refusals of build123d**: `unfold` of a solid raises `ValueError: unfold
  takes a sheet Shell`; of a sphere's shell, `ValueError: unfold only
  supports planes and cylinders`; of a box's shell, `ValueError: unfold
  develops bends, and the edge at (-5.0, -5.0, 0.0) joins two flats at 90°
  with no bend between them: give the fold a bend radius`. `thicken` accepts
  both shells.
- **Cost** on the hood: `thicken` 0.014 s, `unfold` 0.077 s, fusing and
  cleaning the flat 0.033 s.
- `ExportDXF(version='AC1027', unit=Unit.MM)` (AC1027 is DXF 2013, its
  default on both builds) has `add_layer(name, color=, line_type=)` and
  `add_shape(shape, layer=)` and no method for text; `ColorIndex` has `RED`
  1, `BLUE` 5, `BLACK` 7, `GRAY` 8. ezdxf reads back what it writes and
  saves text on a layer with `add_text(...).set_placement(...)`.

### A finding about the flat sheet node, measured on `<pinned>`

A scratch project whose model is one `Build123dSheetNode`
(`<scratch>/flatproj/`), built eight times with `machinome build` from an
empty build directory (`<scratch>/flat-<n>.log`); "ezdxf" means ezdxf's 13
log lines, written when the DXF is written:

| build | before it | what the log shows | `.dxf` after |
|---|---|---|---|
| 1 | empty build directory | the profile rendered, ezdxf, no "already current" | absent |
| 2 | nothing changed | rendered, ezdxf, "Published artifacts are already current" | present |
| 3 | `touch panel.py` | "already current" only | absent |
| 4 | nothing changed | rendered, ezdxf, "already current" | present |
| 5 | nothing changed | "already current" only | present |
| 6 | `touch panel.py` | "already current" only | absent |
| 7 | nothing changed | rendered, ezdxf, "already current" | present |
| 8 | `touch panel.py` | "already current" only | absent |

What writes and what removes, read from the code and these runs:

- the node's preparation writes the DXF whenever it is not current, since
  `SheetLeafNode` is not skipped then (builds 1, 2, 4, 7);
- the builder's "already current" check (`_artifacts_are_current`) reads the
  STL, the BREP and the markings and not the DXF, so a build that has just
  written it still reports the model current;
- the builder then republishes the document; when the document's bytes
  changed, it sweeps every file the document does not reference and no node
  keeps (`kept_artifacts()`), and `SheetLeafNode` keeps nothing, so the DXF
  and its record are removed (builds 1, 3, 6, 8); when the bytes are equal
  only transient files are swept and the DXF stays (2, 4, 5, 7);
- the document changes on a `touch` alone: before and after build 8 it
  differs in `root.mtime` only (`1797162153.93…` → `1797162186.47…`).

So after a build that published a new document the cut file is gone, and
the next unchanged build writes it again. Measured on this one-part project
on `<pinned>`; nothing is claimed beyond these runs. The `sheet-parts`
scenarios hold for `assemble()`, which is what its tests call. This change
does not fix it (the orchestrator's ruling, below).

### Constraints from the contract

- `tests/test_leaf_contract_reach.py` holds `machinome.node.build123d` to
  the declared leaf contract: it may import from the core only the declared
  modules (`machinome.node.leaf`, `.brep_leaf`, `.sheet_leaf`, `.flexible`,
  `.sources`, `machinome.source_generation`, `machinome.engine`, plus
  `machinome.extras.require_extra`), and may not define or read through
  `self` a private member of a leaf base. So the node cannot override
  `_prepare_can_be_skipped`, as `SheetLeafNode` does in the core.
- `brep-geometry` holds the conversion hook to a rewrap, never a
  translation; thickening a sheet is neither tessellation nor healing but it
  is not a rewrap either (Decision 4).
- The names a node class reserves do not grow (the workspace rule and
  `workflow/ongoing/node-declarations-by-type.md`); a new declaration is an
  object recognised by its type.

## Goals / Non-Goals

**Goals:**

- The interface the plan settles, on an environment with build123d's
  sheet-metal operations: `render()` returning the builder or the folded
  `Shell`, the parameters found by type, the solid and the flat derived from
  one folded part.
- The flat file of the plan's convention, produced only when stale and
  skipped only when current, kept by a build.
- On an environment without the operations, a refusal as early and plain as
  Machinome can make it, and nothing else changed: importing
  `machinome.node.build123d` and every existing class work as before, and
  every artifact on the pinned kernel is unchanged.

**Non-Goals:**

- Any dependency, extra, lock or manifest change; declaring, documenting
  the recipe of, or testing in CI an OCP 8 environment.
- A folding of Machinome's own; a bent sheet on another backend; a core
  base class for bent sheets.
- The flat sheet node: its `profile()`, its DXF layer, its sweep finding.
- Kerf, bend deduction tables, a K-factor per material, nesting, tooling,
  R12 output.
- The production export (`machinome.model`, `machinome.production`), which
  recognises a sheet part by `SheetLeafNode` and so treats a bent sheet as an
  ordinary rigid piece with an STL.
- Rewriting any Enigma part.

## Decisions

### 1. Where the class lives and what it derives from

`Build123dBentSheetNode(BrepLeafNode)` in
`packages/machinome-node-build123d/machinome/node/build123d.py`, beside
`Build123dNode` and `Build123dSheetNode`, sharing the module and the
`build123d` extra (`node-model`: one module per technology). It subclasses
neither: a `Build123dNode` renders a solid, a `Build123dSheetNode` a profile,
and the three stay distinct types to `isinstance`. It declares
`namespace = 'build123d'`, so `None`, a list and a foreign object meet the
inherited refusals (`... render() returned None instead of a build123d
object`, `... should render as build123d child, not <type>`) before its own.

No new base in the core (the first working assumption): one backend can
fold, so there is no second implementation to share rules with, and the
leaf contract does not grow. The table of supported node types
(`machinome/node/supported.py`) gains the class in the `build123d` row, so
the node root refuses `from machinome.node import Build123dBentSheetNode`
naming `machinome.node.build123d`, as for every class of the table.

The module still imports no build123d at import: every use is inside a
function, as today.

### 2. When it refuses an environment without the operations

The node needs `BuildSheet`, `SheetMetalParameters` and `unfold` from
build123d. It checks for those names, not for a version number, and
refuses **when a project class that subclasses it is created**
(`__init_subclass__`, after `LeafNode`'s), which is the earliest point that
is still Machinome's: importing `machinome.node.build123d` and naming the
class succeed everywhere, and defining a bent sheet in a project module
fails at that class statement. The check imports build123d, which the
project module defining a bent sheet has already imported to fold it.

What a user on the pinned kernel sees, in the two cases:

- **The project module imports a sheet-metal name at its top**, as both of
  the plan's examples do (`from build123d import BuildSheet, ...` or `...,
  SheetMetalParameters, flange`): Python fails at that line with
  build123d's own `ImportError: cannot import name 'BuildSheet' from
  'build123d' (...)`, before any Machinome code runs. Machinome cannot
  intercept it; the manual says what it means.
- **Otherwise** (the names imported inside `render()`, or a module that
  defines the class before any such import): the class statement raises

  ```
  ImportError: <module>.<Class> cannot be defined: a Build123dBentSheetNode
  folds and unfolds its sheet with build123d's sheet-metal operations
  (BuildSheet, SheetMetalParameters, unfold), first released in build123d
  0.14.0, which needs OCP 8.0. This environment has build123d <found> on OCP
  <found>, which lack them. Machinome declares build123d 0.10 and OCP 7.8
  and installs neither version a bent sheet needs; a bent sheet folds in an
  environment its owner has moved to build123d 0.14 and OCP 8.0.
  ```

  (one line in the code; broken here for reading). `<found>` is
  `importlib.metadata.version('build123d')` and `OCP.__version__`, so on the
  pinned kernel it reads `build123d 0.10.0 on OCP 7.8.1.1`.

`ImportError` because the environment lacks names a module needs, and
because it is what the project's own import raises on the same
environment, so one `except ImportError` covers both cases. Not
`ExtraUnavailable`: the extra is installed, and its install line would not
help.

Considered:

- **At construction.** Later than the class statement, and a class body
  declaring the part as a child constructs nothing, so a model would load
  and fail only when realized. Refused for being later.
- **At render or validation.** Never reached in Builder mode, whose
  `render()` fails on its own import first. Refused.
- **A version test** (`build123d >= 0.14`). Names a number where the
  question is whether the operations exist, the reason `run-on-ocp-8`
  refused one for OCP's spellings. The refusal still reports the versions
  it found.

### 3. The parameters, found by type

`SheetMetalParameters` holds the three sheet-wide values build123d's
operations take: thickness, K-factor and reference surface (`bend_radius`,
a default radius, is unused by the node; each fold states its own).

- **Builder mode**: `render()` returns the `BuildSheet` builder; the node
  takes its `sheet` and its `sheet_parameters`.
- **Algebra mode**: `render()` returns the folded `Shell`; the node takes
  the one `SheetMetalParameters` the class declares, under any name, the
  same object the author passed to its own `flange` and `bend` calls.

**How the declaration is found** follows `_collect_app`
(`machinome/node/declarative.py`, ADR-203), the pattern for an object found
by its type: walk the class's method resolution order, take each attribute
of each class's own `__dict__` not already seen (so a plain mixin counts, a
subclass's name shadows its base's, and a subclass assigning `None`, or
anything else, to the name removes it), and keep the values that are
`SheetMetalParameters` instances. Distinct objects are counted by identity,
so one object bound to two names is one declaration. `SheetMetalParameters`
cannot learn its own placement (`__set_name__`), being build123d's frozen
dataclass, so nothing is refused about where it was written. The walk is a
private function of `machinome.node.build123d`, run at class creation after
Decision 2's check (it needs `SheetMetalParameters` to test against).

**The rules** (the second and third working assumptions, kept):

| `render()` returns | class declares | result |
|---|---|---|
| a `BuildSheet` builder holding one `Shell` | none | the builder's sheet and parameters |
| a `BuildSheet` builder holding no sheet, or not one `Shell` | none | refused |
| a `BuildSheet` builder | one | refused: they could disagree |
| a `Shell` | one | the shell and the declared parameters |
| a `Shell` | none | refused: a shell carries no parameters |
| anything, at class creation | two or more | refused |
| anything else | either | refused, saying what to return |

The wordings (`<name>` is the node's name, `<Class>` its class's
`__qualname__`, `<declaration>` `<Owner>.<attribute> = SheetMetalParameters(...)`
as build123d's `repr` writes the value):

- two: `TypeError: <Class> declares two SheetMetalParameters,
  <declaration> and <declaration>: a bent sheet declares at most one, which
  its folded Shell is thickened and unfolded with.`
- builder and declared: `TypeError: <name> (<Class>) returned a BuildSheet
  builder and also declares <declaration>: a builder carries its own
  thickness, K-factor and reference surface, so a class whose render()
  returns one declares no SheetMetalParameters. Remove the declaration, or
  return the folded Shell.`
- shell and none: `TypeError: <name> (<Class>) returned a folded Shell and
  declares no SheetMetalParameters: a Shell carries no thickness, K-factor
  or reference surface, so declare one SheetMetalParameters on the class,
  under any name, and pass it to your sheet-metal calls; or return the
  BuildSheet builder.`
- anything else: `TypeError: <name> (<Class>) is a bent sheet and its
  render() returned <module>.<qualname>: return the BuildSheet builder the
  sheet was folded in, or the folded sheet as a build123d Shell. The node
  makes the solid from the sheet; render() never returns one.`
- an empty builder (its `sheet` has no face): `ValueError: <name> (<Class>)
  returned a BuildSheet builder that holds no sheet.`
- a builder whose `sheet` is not one `Shell`: build123d types the property
  `Shell | Compound`, and a builder given several placements answers a
  `Compound` of one `Shell` per placement (`probe-two-sheets-ocp8.txt`: two
  placements, a `Compound` of 2 shells; a sketch of two disjoint faces is
  refused by build123d itself, "Sheet faces must sew into one connected
  shell"): `ValueError: <name> (<Class>) returned a BuildSheet builder that
  holds <n> sheets, one per placement: one bent sheet is one piece, so build
  each as its own node.` (`<n>` is the count of its shells; anything else
  that is not a `Shell` is named by its type in the same sentence.)

The evidence weighs for the third assumption: a builder's parameters and a
declared object are two statements of one sheet's thickness, and the probe
shows the reference surface alone moves the solid by the full thickness,
so a silent preference for either would build a part that looks right and
is displaced. No evidence argued against any of the four assumptions.

The known limit stays the plan's: in Algebra mode the parameters are fixed
when the class is written, so a part whose thickness is one of its build
parameters is written in Builder mode.

### 4. The solid and the flat are derived once per render, before anything is written

A private, per-instance development of one render result:

1. the mode rules of Decision 3 give the sheet and its parameters;
2. `thicken(sheet, sheet_parameters=parameters)`, which must hold exactly
   one solid (`one bent sheet is one piece`, as one flat sheet leaf is one
   part);
3. `unfold(sheet, sheet_parameters=parameters)` with build123d's default
   alignment, so the flat lies where `unfold` lays it on the XY plane;
4. the flat's faces fused and cleaned into the one cut face, which must be
   one face; and the bends, from `face_map`, each with its `bend_line`,
   `angle`, `inside_radius` and `up`.

An error raised by build123d in 2 or 3, or a result holding more than one
piece, is re-raised as `ValueError: <name> (<Class>): build123d could not
<thicken|unfold> its sheet: <build123d's message>` (from the original), or
`... its sheet thickens into <n> solids: one bent sheet is one piece` and
`... its flat is <n> separate pieces: one bent sheet is one piece`.

The development is kept on the instance with the render result it came
from (compared by identity) and computed on first need, so each path asks
for it and none computes it twice:

- `validate(rendered)` calls the inherited validation first and then
  develops, so every refusal above is raised before `materialize` and
  before `shape()` converts: nothing is written for a sheet that cannot be
  folded and unfolded.
- `shape_from_rendered(rendered)`, the conversion hook, returns the kernel
  object the developed solid holds (`.wrapped`): a rewrap of the solid the
  node derived, never a translation of its own.
- `materialize(rendered)` develops first, then calls the base's
  `materialize` (the `.brep` and `.stl`, each only when stale), then
  `publish_artifact(<basepath>.dxf, write)` with the flat writer
  (Decision 6), which the core calls only when the flat is stale.

On the hood the development costs about 0.12 s, paid only on a path that
renders, which a current part never takes. `render()` itself is the
author's; the class defines one that raises `NotImplementedError` saying
what to return, as `Build123dSheetNode.profile` does.

Considered:

- **Thicken in the conversion hook.** Makes the hook a construction,
  against `brep-geometry`'s rewrap rule, and an unfoldable sheet would be
  found only after the `.brep` and `.stl` were written. Refused; the
  `brep-geometry` requirement is modified instead to name the bent sheet's
  case (its render is the folded sheet; its geometry the derived solid).
- **Unfold lazily, inside the flat's writer.** Saves 0.08 s when only the
  `.brep` is stale, and lets a sheet that thickens but does not unfold
  publish a solid and no flat. Refused.

### 5. The flat joins the artifact lifecycle: a B-rep leaf's kept artifacts join its currency

The flat is published through `publish_artifact`, which writes it only when
stale, and declared in `kept_artifacts()`, so a build's sweep keeps it while
the part is in the tree (the finding above is what happens without it).
That leaves the skip: a part whose `.stl` and `.brep` are current is not
prepared at all (`LeafNode._prepare_can_be_skipped`), and a build whose
document and rigid artifacts are current publishes nothing
(`Builder._artifacts_are_current`); neither looks at a kept artifact, so a
lost flat alone would never come back. `SheetLeafNode` answers the first in
the core by overriding the private `_prepare_can_be_skipped`, which a node
package may not do (Context, "Constraints").

The change makes it the core's rule, for B-rep leaves:

- `BrepLeafNode._prepare_can_be_skipped` also requires each path of
  `kept_artifacts()` to be current;
- `Builder._artifacts_are_current`, for a rigid node whose `brep` is true,
  also requires each path of its `kept_artifacts()` to be current.

No B-rep leaf declares a kept artifact today (the core's, the node
packages', the FreeCAD node's; `grep` for `def kept_artifacts`: only the
node base's default, the OpenSCAD family's leaf base and the suite's
`tests/stand_in.py`, whose `brep` is false), and
`SheetLeafNode` extends the first through `super()`, adding nothing it
keeps; so no existing node is skipped or rebuilt differently, and every
artifact byte is unchanged. The bent sheet declares its flat, and is then
prepared again, and a build is not current, while its flat is stale or
missing; `publish_artifact` then writes the flat alone, the `.brep` and
`.stl` staying as they are.

Only B-rep leaves: a mesh leaf that keeps an artifact, the OpenSCAD family's
`.scad`, is prepared and judged as today. Extending the rule to every leaf
would change when an OpenSCAD part is prepared, which nothing here needs.

The leaf contract's version stays 3: no declared member is removed or
renamed, and what `kept_artifacts()` asks of a leaf is unchanged; what the
core guarantees a B-rep leaf that declares one grows, and a leaf written
against 3 that declares none sees nothing new. The orchestrator accepted
that reading (review ruling 3); ADR-204 states it so the pilot can
overrule it in one place.

Considered:

- **An allowed exception in the reach test** letting the node override
  `_prepare_can_be_skipped`. Breaks the contract the test exists for, and
  leaves the builder's check blind. Refused.
- **A core base for bent sheets**, overriding the private method as
  `SheetLeafNode` does. Against the first working assumption, adds a
  declared extension point for one class, and still leaves the builder's
  check blind. Refused.
- **`optimize = False`**, preparing the part on every build. Renders and
  imports build123d on every build, changes the part's presentation, and
  still leaves the builder's check blind. Refused.
- **Generalising to every leaf.** Changes the OpenSCAD family. Refused.

### 6. The flat file

The plan's convention, made exact. One file, `<basepath>.dxf`, written by a
private function of `machinome.node.build123d` from the development of
Decision 4, to the temporary path `publish_artifact` gives it:

- **Writer.** build123d's `ExportDXF(version='AC1027', unit=Unit.MM)` (DXF
  2013 in millimetres, as the flat sheet node writes), the four layers added
  in this order with a continuous line type. The cut face is added on
  `CUT`, each bend line on `BEND_UP` (`up` true) or `BEND_DOWN`; `write`
  writes the file. Then ezdxf reads that file back, sets each layer's
  viewing colour index, which means nothing (`CUT` 7, `BEND_UP` 5,
  `BEND_DOWN` 1, `NOTES` 8), adds the texts on `NOTES` and saves it in
  place, its version unchanged. (Revised on implementation evidence: the
  colours were first given to `add_layer` as `ColorIndex` values, which
  build123d 0.14 deprecates with a `DeprecationWarning` for true colours;
  set by ezdxf, the layers keep a colour index, which any DXF reader
  shows. evidence.md, departure 1.) build123d writes
  lines, circles and arcs as such, so a round hole is a `CIRCLE` at its
  modelled radius.
- **`CUT`**: the one cut face's outer wire and its holes, from the fused
  and cleaned flat (Decision 4, step 4): every line the cutter follows and
  no line where a bend strip meets a flat. No split between outer and
  inner cuts; no bend extent lines.
- **`BEND_UP`, `BEND_DOWN`**: each bend's `bend_line`, the centre line of
  its strip on the flat, one `LINE` per bend; "up" is toward +Z with the
  flat on the XY plane seen from above, as `unfold` reports it.
- **`NOTES`**, text only, `TEXT` entities of height 2.5 mm:
  - per bend, `<angle>° R<radius>`; centred (`MIDDLE_CENTER`) one text
    height to the left of the bend line's midpoint as the line is read, and
    rotated with the line, the reading direction chosen so the rotation lies
    in (−90°, 90°];
  - once, `Thickness <t> mm, K-factor <k>`, its top left corner
    (`TOP_LEFT`) one text height below the flat's lowest point at the flat's
    leftmost x.
- **How a number is written** in a note: in decimal notation, never an
  exponent, rounded half-even to at most two decimals for an angle (in
  degrees) and at most three for a length (radius and thickness, in
  millimetres) and for the K-factor, then with trailing zeros and a trailing
  point removed, and a negative zero written `0`. So `90° R1`, `22.5° R12.5`,
  `Thickness 0.8 mm, K-factor 0.44`, `Thickness 1.25 mm, K-factor 0.333`.
  Why these: the notes are settings a press brake operator keys in, whose
  controls and tooling are specified in tenths of a degree and hundredths of
  a millimetre at their finest (*inferred* from common practice, not from a
  machine's manual); writing a hundredth of a degree and a micrometre is ten
  times finer than either, so no value an author can state for a press brake
  is rounded into a different one, while the kernel's own noise
  (`89.99999999999` from a development) is removed. A value authored finer
  than that (a radius of `1.0004`) is written to the micrometre (`1`), which
  is below anything a shop sets; the flat's geometry, on `CUT` and the bend
  lines, is never rounded.
- The degree sign is written as the character `°`; DXF 2013 is UTF-8.
- Every layer is in every file's layer table, a part with no bends
  included, which then holds `CUT` and the sheet line only. ezdxf's default
  layers `0` and `Defpoints` are in the table and hold nothing.
- Nominal, 1:1, no kerf.

`ExportDXF` has no text, hence the second pass; the alternative, writing
every entity with ezdxf, would re-implement build123d's conversion of
edges to DXF entities. ezdxf is build123d's dependency on both kernels and
is not declared by this package (Risks).

The prototype `proto_flat.py` wrote this file for the hood, the hood on
`Plane.XZ`, the hood at K-factor 0.3, a plate with no bends and the plate
with two radii, and read each back with ezdxf: version `AC1027`,
`$INSUNITS` 4, layers `0`, `BEND_DOWN`, `BEND_UP`, `CUT`, `Defpoints`,
`NOTES`; for the hood 24 `LINE` on `CUT`, 4 `LINE` on `BEND_DOWN` and 5
`TEXT` on `NOTES` (`90° R1` four times, `Thickness 1 mm, K-factor 0.5`).
(The prototype normalised rotations into [−90°, 90°); the design states
(−90°, 90°], which reads a vertical bend's note bottom to top.)

### 7. The proof

Every pytest run from `packages/machinome` with its interpreter's `bin/`
first on `PATH`, `-q -rs -p no:cacheprovider --junitxml=<scratch>/...`, one
process at a time.

New tests, red first:

- `tests/test_bent_sheet.py`, with the manual's project
  `docs/howto/bent_sheet/` (the hood in both modes, Decision 8) and the
  fixture project `tests/bent_sheet_project/` (the hood at K-factor 0.3,
  the plate with two radii, the non-integer plate, a plate with a round
  hole, the reference-surface pair, the two-placement builder and the
  refused shapes), both imported only inside the tests that need the
  operations, so the module collects on the pinned kernel.
  - **On every kernel**: importing `machinome.node.build123d` imports no
    build123d (subprocess); `Build123dBentSheetNode` is distinct from
    `Build123dNode` and `Build123dSheetNode` both ways; it is in the
    `build123d` row of the table and refused by the node root naming its
    module.
  - **Only without the operations** (`skipUnless`, reason "this environment
    has build123d's sheet-metal operations; the refusal is tested where they
    are absent"): defining a subclass raises `ImportError` whose message
    names the class, `build123d 0.14.0`, `OCP 8.0`, the build123d and OCP
    versions found, and that Machinome declares neither; defining a
    `Build123dNode` and a `Build123dSheetNode` subclass in the same process
    succeeds.
  - **Only with the operations** (`skipUnless`, reason naming what is
    needed and what was found, e.g. "needs build123d's sheet-metal
    operations, released in build123d 0.14.0 on OCP 8.0, which this
    environment's build123d 0.10.0 on OCP 7.8.1.1 lacks; Machinome declares
    neither"): the hood in both modes, one valid solid of 253 × 201 × 12.5
    (to 0.01) with equal volumes, a flat of 274.71 × 222.71 (to 0.01), four
    bends of 90° and R1 on `BEND_DOWN`; K-factor 0.3 gives the same solid
    and a flat of 274.08 × 222.08 in both modes; the two-radius plate's
    notes say `90° R1` and `60° R4` on one up and one down line; `INSIDE`
    and `OUTSIDE` place the solid at z from −t and from 0 about a plate
    drawn at 0, in both modes; the DXF read back with ezdxf (version,
    units, the four layers, entity types and counts per layer, no entity
    on `0` or `Defpoints`, no `CUT` line at a bend strip's side, a round hole
    as one `CIRCLE` at its radius, the exact texts and their placement
    rules); a plate of 0.8 mm stock at K-factor 0.44 flanged 22.5° with
    inside radius 12.5, whose notes read `22.5° R12.5` and `Thickness 0.8
    mm, K-factor 0.44`, and the number rule itself on the kernel's noise
    and on values finer than its precision; a plate with no bends; each
    refusal of Decision 3 (a builder of two placements among them) and of
    Decision 4 (a box's shell, which `unfold` refuses), each before any
    artifact exists; the parameters found under any name, through a plain
    mixin, and removed by a subclass's `None`; currency: a second assemble
    rewrites nothing, a lost flat alone makes the part unskippable and is
    written again with the `.brep` and `.stl` untouched, a `machinome build`
    of the fixture project keeps the flat after its publication and sweep
    and is not current while the flat is missing; a fusion of the hood
    with a CadQuery part is B-rep and one solid.
- `tests/test_kept_artifact_currency.py`, on every kernel: a stand-in
  B-rep leaf (a `Build123dNode` subclass that extends `materialize` to
  publish one more file through `publish_artifact` and declares it in
  `kept_artifacts()`) is not skippable, is prepared again and has the file
  rewritten while that file alone is missing, and the builder does not
  report its published model current; a B-rep leaf keeping nothing, and an
  OpenSCAD-family leaf keeping its `.scad`, are skipped as before. Red
  before Decision 5's two edits on both kernels, for the reason the rule
  exists: the stand-in reported skippable, and the builder reported
  current, with its kept file missing; the two "as before" tests green at
  the base and after. That no existing node is prepared, skipped or judged
  differently is shown by those two tests, by the two golden checks (every
  artifact's bytes and records), and by the whole suite on each kernel
  compared test by test with `run-on-ocp-8`'s after-runs.

Two existing roster tests are edited, because the roster they spell moves:
`tests/test_supported_node_types.py` (`NODE_TYPES`, the table's rows) and
`tests/test_leaf_addresses.py` (`LEAF_MODULES`, the `node-model` table),
each gaining `Build123dBentSheetNode` in its `build123d` row and nothing
else; each is run red against the unchanged table first, and `evidence.md`
says what changed in each and why it is the roster moving. A docs test
pinning the class count of `backends.rst`, if one is found, is treated the
same way and named there. (Found at implementation: a third roster,
`tests/test_node_root_exports_nothing.py`'s list of the table's classes
that were never names of the node root, which gains the bent sheet beside
the FreeCAD classes; evidence.md, departure 2. No docs test pins the class
count of `backends.rst`.)

The runs:

| Run | Kernel | Expected | Time |
|---|---|---|---|
| the reds: the two new modules before any source edit | both | the "every kernel" and refusal and currency tests fail for want of the class and the rule; the OCP 8 tests fail for want of the class | seconds |
| the two new modules, after | pinned | refusal and currency tests pass; every folding test skipped with the reason naming the versions | seconds |
| the two new modules, after | OCP 8 | all pass but the refusal tests, skipped | under a minute (*inferred*: build123d's import 2.4 s, each hood about 0.2 s, one `machinome build` subprocess) |
| `tests/brep_engine_golden.py --check` and `tests/leaf_contract_golden.py --check`, before and after | pinned | 0 differences both: no artifact byte moves | about a minute |
| the whole core suite, compared test by test with the base's | pinned | the base's outcomes (`1 failed`, the docs test, unchanged) plus the new tests | about 13 minutes |
| the whole core suite, compared test by test with the pinned run | OCP 8 | the base's 17 failures (the docs test, molejo 0.2.0's sixteen) and nothing else failing; the new folding tests passing | about 10 to 11 minutes |
| `tests/test_docs_structure.py`, `test_release_records.py`, `test_profile_documentation.py`, the docs build `python -m sphinx -b html -n -W --keep-going docs <scratch>/html` | pinned | green but the base's docs test | a few minutes |
| `flake8 --max-line-length=89` of the touched modules and tests, against its count at the base | pinned | no new line | seconds |

CI runs the pinned kernel only: it runs the refusal, the core currency rule,
the table, the docs and the unchanged suite, and it skips every folding
test. Nothing in CI bends a sheet; the OCP 8 runs above are this change's
recorded evidence, and the records say so.

### 8. Records, manual and the public contract

- `docs/howto/sheet-parts.rst` (the page that owns sheet parts; its title
  "Cut parts from sheet" kept): a new section, "Fold a part from sheet",
  after "The cut file", stating in this order: the status (experimental;
  needs build123d 0.14 on OCP 8.0, which Machinome does not declare or
  install; no part has been produced from it; no cutting or bending
  software has read the flat; CI does not exercise it); what a user on the
  declared kernel sees, in both cases of Decision 2, build123d's own message
  quoted for the first; then how to write the part: the two modes, the
  parameters found by type and the rules of Decision 3, passing the
  declared object to every call, the per-fold radius, the flat file's
  layers, notes and number rule, cutting from `CUT` alone, the flat's path
  as `kept_artifacts()` gives it (one line, `flat_file, =
  hood.kept_artifacts()`), and what is deliberately not covered. No new
  page.
- **The page's examples are files the OCP 8 tests build.** The two modes
  are two modules of a project beside the page, `docs/howto/bent_sheet/`
  (`pyproject.toml` with a `[tool.machinome]` model, `hood_builder.py`,
  `hood_algebra.py`), included whole by `.. literalinclude::`, as the
  tutorial includes its chapters' modules. Each imports every name from its
  place and names every value as a module constant (the hood's roof,
  opening, flange, radius and stock). `tests/test_bent_sheet.py` imports
  both modules for the hood's measurements and runs `machinome build` on a
  copy of that project; the test-only shapes (the two radii, the
  non-integer notes, the round hole, the reference surfaces, the refused
  results) are in `tests/bent_sheet_project/`.
- `docs/howto/backends.rst`: a row for `Build123dBentSheetNode`, "Needs"
  `machinome[build123d]` and "build123d 0.14 on OCP 8.0, which no extra
  installs" (:doc:`sheet-parts`); "defines two classes" becomes three.
- `docs/reference/api.rst`: `.. autoclass::
  machinome.node.build123d.Build123dBentSheetNode` with `render` after
  `Build123dSheetNode`; the class docstring states what `render()` returns,
  the parameters and the flat, and names no workspace or project.
- `docs/project/status.rst` is not edited: its "Current source after this
  release" section is the one the base's red docs test objects to, and no
  requirement asks the status page to name a capability (the orchestrator's
  correction a).
- `docs/project/changelog.rst` and `HISTORY.rst`, `Unreleased`: one bullet
  each, saying what a project gets, what it needs, and that no part has been
  produced and no shop software has read the flat; the history bullet names
  the change and the kept-artifact rule.
- `packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md`:
  the import line, a row of the node kinds table, a bullet with the modes,
  the parameters, the refusals, the flat and the environment; the instance
  surface and the build directory lines mention the flat. Same commit as
  the code.
- Not changed: the `build123d` extra's line in `docs/_ext/manual_extras.toml`
  and `require_extra`'s message (the extra does not install what the node
  needs, so naming it there would say it does); the package README
  (review ruling 4).
- `workflow/ongoing/bent-sheet.md`: item 2 of "The changes" gains
  "Implemented on the bench, not integrated (change `bend-a-sheet`)", and
  its sentence that both the thickening and the unfolding depend on the
  reference surface is corrected to what was measured (it places the solid
  about the drawn sheet; in the cases measured it did not change the flat);
  nothing else in the note changes. `workflow/warts.md`: the flat sheet's
  DXF removed by a build's sweep, with the table of builds above, what
  writes and what removes, and the reproduction.
- **ADR-204**, extracted after implementation under `docs/adrs/NODE/`: a bent
  sheet is authored as the folded part, its solid and flat derived;
  `render()` returns the builder or the folded `Shell`; the parameters
  found by type; a B-rep leaf's kept artifacts join its currency, with the
  reasoning that keeps the leaf contract at version 3, so the pilot can
  overrule it in one place; the flat file's convention and its number rule;
  the Algebra-mode limit with the mismatch measurement. Cites ADR-053,
  ADR-163, ADR-203, ADR-047/160.

## Risks / Trade-offs

- [CI never bends a sheet] → The folding tests skip on the pinned kernel
  with a reason naming the versions; this change's OCP 8 runs are recorded
  in `evidence.md`; the records and the manual say no part has been made and
  no shop software has read the flat. A later edit can break bending
  silently until the next OCP 8 run.
- [The node imports `ezdxf`, which its package does not declare] →
  build123d depends on ezdxf in 0.10 and 0.14 (its `ExportDXF` is written on
  it), so it is present wherever the node can run; declaring it would be a
  dependency change the pilot ruled out for this work. Recorded.
- [The text on `NOTES` lies on the part] → A cutter that does not filter by
  layer would engrave it. The convention gives meaning to layers only, and
  the manual says to cut from `CUT` alone. Unverified with any machine.
- [build123d 0.14's `unfold` is new] → Its numbers are taken as reported;
  the hood's were compared with the plan's spike and agree. A flat is only as
  right as build123d's development; the K-factor and thickness on the file
  let a shop check it.
- [Algebra mode trusts the author to pass the declared object] → Measured
  (`probe_mismatch.py`, `probe-mismatch-ocp8.txt`, a 100 × 40 plate
  flanged 20 mm at 90° with radius 3):
  - folded with thickness 2 and developed with 1, or the reverse, with the
    `INSIDE` surface: the folded sheet is the same surface either way (its
    bend face a cylinder of radius 3), and the part developed is exactly the
    one folded and developed with the declared thickness (volume 5019.911
    or 10102.655, flat 125.498 or 126.283 long); nothing is wrong to see;
  - with the `OUTSIDE` surface the drawn sheet depends on the thickness (its
    bend face of radius 5 for thickness 2): developed with thickness 1, a
    valid part of inside radius 4, not 3;
  - folded `OUTSIDE` and developed `INSIDE`: a valid part of inside radius 5,
    flat 129.425 long, against 126.283; folded `INSIDE` and developed
    `OUTSIDE`: inside radius 1, flat 123.142 long.
  build123d raises nothing in any case and every solid is valid: the wrong
  part is silent. Nothing in the `Shell` tells the cases apart: a sheet
  folded `OUTSIDE` at radius 3 in 2 mm stock is the same surface as one
  folded `INSIDE` at radius 5 (both a bend face of radius 5), so a check on
  the bend faces' radius cannot say which was meant. No check is built; the
  manual says to pass the declared object to every sheet-metal call, and
  ADR-204 records the limit with this measurement.
- [The kept-artifact rule touches the core] → Limited to B-rep leaves, of
  which none keeps an artifact today; the whole suite and the golden
  fixtures on the pinned kernel prove nothing else moved.
- [Class creation imports build123d] → Only for a subclass of the bent
  sheet, whose module has already imported build123d to fold it.

## Migration Plan

Tasks in order: the baseline; the reds; the core rule; the class, its
refusals and the flat; the table; the proof on each kernel; the manual, the
skill and the records; the ADR. Rollback is a revert of the implementation
commit; nothing is installed or locked.

## Review before the planning commit

Reviewed on 13 December 2026 by the repository agent (the orchestrator)
under the pilot's standing delegation; these are the orchestrator's rulings,
not the pilot's own reading of the text. Accepted with the rulings and
corrections below, made before the planning commit.

Rulings on the questions this design had left open:

1. **No attribute for the flat's path.** `kept_artifacts()` is how it is
   reached; the manual says so with the one line a project writes
   (Decision 8).
2. **The flat sheet node's DXF is not fixed here.** The finding is recorded
   in `workflow/warts.md` in this change, with the reproduction. The
   orchestrator reproduced it in `<scratch>/flatproj` and saw the
   alternation; the Context's table of eight builds now states it as
   measured, with which step writes and which removes. The orchestrator is
   bringing it to the pilot.
3. **The leaf contract's version stays 3**, for Decision 5's reason, which
   ADR-204 states so the pilot can overrule it in one place.
4. **The build123d package README stays unchanged.**
5. **Decision 5 is accepted** as the core change this node needs; its red
   test fails at the base for the right reason on both kernels, and the
   proof shows no existing node prepared, skipped or judged differently
   (Decision 7).

Corrections:

- (a) `docs/project/status.rst` is not edited (Decision 8). No test or spec
  found requires the status page to name a new capability; the
  `user-documentation` delta no longer asks it.
- (b) The notes' numbers have a stated rule, with the reason for its
  precision (Decision 6), a spec scenario and a test with non-integer
  values (Decision 7).
- (c) The manual's examples are the files the OCP 8 tests build, and the
  section states status, then what a user on the declared kernel sees, then
  how to write the part (Decision 8).
- (d) Algebra mode with another parameters object was measured; the wrong
  part is silent and nothing in the `Shell` distinguishes the cases, so no
  check is built (Risks).
- (e) A builder whose sheet is not one `Shell` is refused (Decision 3), with
  a spec scenario and a test.
- (f) The plan note: item 2 marked, and the reference-surface sentence
  corrected, nothing else (Decision 8).
- (g) The two roster tests edited are named, and `evidence.md` says what
  changed in each (Decision 7).

The docs test red at the base (`test_released_status_changelog_and_history`)
stays red and is not touched.

## Review at the implementation checkpoint

Reviewed on 13 December 2026 by the repository agent (the orchestrator)
under the pilot's standing delegation; its finding and rulings, not the
pilot's. Accepted with five fixes, made before the implementation commit:

1. **A build that never ends** (the orchestrator's finding). With
   Decision 5, a B-rep leaf that names in `kept_artifacts()` a path its
   `materialize` does not make current stays unskippable and its build never
   current, and `machinome build` retried without end (observed past 8
   minutes with a planted fault). Ruling: refuse it loudly. The core now
   calls a private hook, `_materialized()`, once a node's own
   `materialize`, a subclass's extension included, has returned in its
   preparation; it does nothing on the node base, and on `BrepLeafNode`
   raises `RuntimeError: <name> (<Class>) declares <path> in
   kept_artifacts(), and its materialize left it not current: a kept
   artifact is published in materialize through publish_artifact`. A mesh
   leaf's kept `.scad` still decides nothing. The `leaf-contract` delta
   gains the guarantee and a scenario; the build of such a leaf ends with a
   failed exit carrying the sentence (evidence.md, section 9).
2. `HISTORY.rst`: "no other B-rep leaf keeps one", not "no other leaf"
   (the OpenSCAD family keeps its `.scad`).
3. The two-radius test asserts which fold is on which layer, by its side of
   the plate, and which note is beside it.
4. A hood test asserts the opening is cut centred on (−31, 23) in both
   modes: the flat is the part seen from above, not mirrored.
5. The module and class docstrings of `machinome.node.build123d` say that
   defining a bent sheet subclass imports build123d at the class statement.
