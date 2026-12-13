# ADR-204: A Bent Sheet Is Authored as the Folded Part, and Its Solid and Flat Are Derived

**Status:** Accepted (extracted after implementation; the interface settled by
the pilot on 13 December 2026, the remaining decisions ratified by the
repository agent under the pilot's standing delegation, not by the pilot's
own reading)
**Date:** 2026-12-13
**Change:** [`bend-a-sheet`](../../../openspec/changes/archive/2026-12-13-bend-a-sheet/)
**Related to:**
- [ADR-053: Authored profile as a sheet part's source of truth](ADR-053-authored-profile-as-the-sheet-part-source-of-truth.md) — the flat sheet, whose solid is derived from an authored profile; unchanged
- [ADR-163: The leaf bases are declared extension points](ADR-163-the-leaf-bases-are-declared-extension-points.md) — the contract the node keeps to, and whose guarantee this decision extends
- [ADR-203: A model's app is an `App` object, found by its type](../BUILD/ADR-203-a-model-s-app-is-an-app-object-found-by-its-type.md) — the walk the parameters are found by
- [ADR-047](ADR-047-shared-occt-currency-for-exact-backends.md), [OCCT/ADR-160](../OCCT/ADR-160-the-occt-engines-currency-is-the-kernels-own-shape.md) — the conversion hook, a rewrap

## Context

The Enigma I reconstruction (`enigma-i`) has parts that are bent sheet steel
in the real machine — the hood, a 1 mm roof with four 12.5 mm skirts, among
them — written as solids drawn in their bent shape, which carry no flat and
promise nothing about being folded from one blank. The flat sheet node
(ADR-053) cannot express a fold. build123d 0.14.0 released sheet-metal
operations (`BuildSheet`, `flange`, `bend`, `thicken`, `unfold`), which run
on OCP 8; the framework declares build123d 0.10 on OCP 7.8, and the change
`run-on-ocp-8` made the B-rep engine and the STEP node run on OCP 8 without
moving a pin. The pilot settled the interface in
`workflow/archive/bent-sheet-2026-12-13/plan.md`: the author writes `render()`, the folding
and unfolding are build123d's, no provisional folding of the framework's,
and the dependencies do not change.

## Considered Options

For where the authored thing is:

1. **The folded part, from which the solid is thickened and the flat
   unfolded** (chosen, the pilot's)
2. The flat with bend lines, folded by the framework: a folding of the
   framework's own, which the pilot ruled out

For where the solid is made from the sheet:

1. **When the render is validated, kept per render, the conversion hook
   rewrapping it** (chosen)
2. In the conversion hook: a construction where the B-rep contract asks
   for a rewrap, and an unfoldable sheet found only after the `.brep` and
   `.stl` were written

For how a lost flat comes back, given a node package may not override a
private of the core (`tests/test_leaf_contract_reach.py`):

1. **A B-rep leaf's kept artifacts join its currency, in the core** (chosen)
2. An allowed exception in the reach test, letting the node override
   `_prepare_can_be_skipped`; leaves the build's own check blind
3. A core base for bent sheets overriding the private method as
   `SheetLeafNode` does; a new extension point for one class, the build's
   check still blind
4. `optimize = False`: renders on every build, changes the presentation,
   the build's check still blind

## Decision Outcome

**The class.** `Build123dBentSheetNode(BrepLeafNode)` in
`machinome.node.build123d`, `namespace = 'build123d'`, a type distinct from
`Build123dNode` and `Build123dSheetNode`; no core base, since one backend
can fold. It is in the `build123d` row of the table of supported node types.
It adds one public name, the class, and implements only declared members
(`render`, `validate`, `shape_from_rendered`, `materialize`,
`kept_artifacts`). No attribute names the flat's path: it is the one path
`kept_artifacts()` returns, `<basepath>.dxf`.

**`render()` returns the folded part.** In Builder mode the `BuildSheet`
builder, which carries the thickness, K-factor and reference surface; in
Algebra mode the folded `Shell`, which carries none, so the class declares
one `SheetMetalParameters` object under any name, found by its type as
`_collect_app` finds an `App` (what the class sees in method resolution
order, a plain mixin's included, a subclass's rebinding of the name
shadowing it; one object under two names is one declaration). The bend
radius is each fold's; the node declares nothing about it.

**Refused, naming the node, before any artifact is written:** a class that
sees two parameter objects (at class creation); a builder returned by a
class that declares one, since the two could disagree; a `Shell` returned by
one that declares none; a builder holding no sheet, or one sheet per
placement; any other result, a solid included, with what to return; a sheet
build123d cannot thicken into one solid or unfold into one flat, with
build123d's message.

**The environment.** The node needs `BuildSheet`, `SheetMetalParameters`
and `unfold`; where build123d lacks them, defining a subclass raises
`ImportError` naming the class, build123d 0.14.0 on OCP 8.0, the versions
found, and that Machinome declares neither. Names are checked, not a version
number. Importing the module and every other class are unaffected. A
project that imports a sheet-metal name at the top of its module fails at
that line, with build123d's own message, before any of this runs.

**The development.** Validation, after the inherited checks, thickens the
sheet (`thicken(sheet, sheet_parameters=...)`), unfolds it (`unfold`, its
default alignment), fuses the flat's faces into one cut face and lists the
bends; it is kept with the render result it came from, by identity. The
conversion hook returns the derived solid's kernel object, a rewrap with no
tessellation, tolerance or healing of its own; `brep-geometry` names the
case. On the hood it costs about 0.12 s, only on a path that renders.

**The flat file.** One DXF 2013 file, millimetres, 1:1, nominal, written
by build123d's `ExportDXF` (layers, the cut face, the bend lines; circles
and arcs kept), then by ezdxf (each layer's colour index, the notes), saved
in place. Layers: `CUT` the outline and holes and no line where a bend
strip meets a flat; `BEND_UP`, `BEND_DOWN` each bend's centre line, by
build123d's `up` (toward +Z, the flat on XY seen from above); `NOTES` text
of height 2.5 mm, `<angle>° R<radius>` beside each bend line and
`Thickness <t> mm, K-factor <k>` below the flat. A number is written in
decimals, at most two for an angle and three for a length or the K-factor,
without trailing zeros: a hundredth of a degree and a micrometre are ten
times finer than the tenth of a degree and hundredth of a millimetre a
press brake is set to, so no value stated for one is rounded into another,
while the kernel's noise (`89.99999999999`) is. The layer name is the only
meaning; the colour (`CUT` 7, `BEND_UP` 5, `BEND_DOWN` 1, `NOTES` 8) is a
viewing aid, set as an index rather than through the exporter, which
build123d 0.14 deprecates for true colours. ezdxf is build123d's
dependency, not declared by the node package.

**A B-rep leaf's kept artifacts join its currency.** The flat is published
through `publish_artifact` (written only when stale) and declared in
`kept_artifacts()` (kept by a build's sweep). `BrepLeafNode`'s preparation
is skipped, and the builder's "already current" check passes for a rigid
B-rep node, only while every artifact it keeps is current too, so a lost
flat alone comes back. No B-rep leaf kept an artifact before; a mesh
leaf's kept artifacts (the OpenSCAD family's `.scad`) still do not decide
its preparation. A kept path a B-rep leaf's `materialize` leaves not
current is refused once that `materialize` has returned, naming the node,
its class and the path: without the refusal the leaf would stay unskippable
and its build never current, and the build would retry without end.

**The leaf contract stays at version 3.** The contract's rule is that a
change to the meaning of a declared member, or its removal or renaming,
moves the number. No member is removed or renamed, and what
`kept_artifacts()` asks of a leaf — the paths of the artifacts beyond its
STL, BREP and markings that the build keeps — is unchanged. What changes is
what the core guarantees a B-rep leaf that declares one: it is now also
prepared again, and not judged current, while one is stale. A leaf written
against version 3 that declares no kept artifact sees nothing new, and none
did. Ratified by the repository agent under the pilot's standing
delegation; if the pilot reads the new guarantee as a change of meaning,
the number moves to 4, and with it every `leaf_contract = 3` in the
repository (the FreeCAD node and three stand-ins).

### Consequences

- Good: one authored folded part, from which the part in the tree and the
  blank a cutter cuts are derived, as ADR-053 made the profile for a flat
  part; no folding of the framework's own.
- Good: no reserved name: the parameters are an object found by type, and
  the flat's path is a declared member's answer.
- Bad: the node works only where build123d 0.14 runs on OCP 8.0, which the
  framework does not declare; continuous integration runs the declared
  kernel and never folds a sheet. The folding was measured on one local
  OCP 8 environment, recorded in the change's evidence.
- Bad, the Algebra mode's limit, measured: a `flange` given another
  `SheetMetalParameters` than the declared one builds, with no error, the
  part the declared one describes, which is another part when the
  reference surface differs (a 100 × 40 plate flanged at radius 3 in 2 mm
  stock, folded `OUTSIDE` and developed `INSIDE`, came out a valid part of
  inside radius 5 with a flat 129.425 long against 126.283), or the
  thickness differs with the `OUTSIDE` surface (radius 4 for 3). Nothing in
  a `Shell` tells the cases apart — a sheet folded `OUTSIDE` at radius 3 in
  2 mm stock is the same surface as one folded `INSIDE` at radius 5 — so no
  check exists; the manual says to pass the declared object to every call.
  With the `INSIDE` surface a thickness mismatch changed nothing.
- Bad: no cutting or bending software has read the flat, no part has been
  made from it, and the notes lie on the part, so a cutter must cut from
  `CUT` alone; R12 output, kerf, bend tables and nesting are not offered.
- Neutral: the flat sheet node is unchanged; its DXF is removed by a build
  that publishes a new document (`workflow/warts.md`, recorded by this
  change, not fixed by it). Fixed on 13 December 2026 by
  `keep-the-cut-file`: the flat sheet node declares its DXF as its kept
  artifact, so this decision's rule covers it.
- Neutral: the production export recognises sheet parts by `SheetLeafNode`
  and so treats a bent sheet as an ordinary rigid piece.

## References

- `packages/machinome-node-build123d/machinome/node/build123d.py`
  (`Build123dBentSheetNode`, `_develop`, `_write_flat`, `_note_number`)
- `machinome/node/brep_leaf.py` (`_prepare_can_be_skipped`),
  `machinome/core/builder.py` (`_artifacts_are_current`),
  `machinome/node/supported.py`
- `tests/test_bent_sheet.py`, `tests/test_kept_artifact_currency.py`,
  `tests/bent_sheet_project/`, `docs/howto/bent_sheet/`
- `openspec/specs/bent-sheet-parts/spec.md`, and the change's
  `design.md` and `evidence.md`
