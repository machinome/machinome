## Why

The Enigma I reconstruction (`enigma-i`) has parts that are bent sheet steel
in the real machine, written today as CadQuery solids drawn in their bent
shape, which carry no flat and promise nothing about being folded from one
blank. The plan `workflow/ongoing/bent-sheet.md` (settled with the pilot on
13 December 2026) gives them a node whose folding and unfolding are
build123d's sheet-metal operations, released in build123d 0.14.0, which runs
on OCP 8; the first change of that plan, `run-on-ocp-8`, made the B-rep
engine and the STEP node run there. On OCP 8 today a `Build123dNode` whose
`render()` returns the hood folded either way is refused (design.md,
"The need, reproduced"):

```
Exception: HoodBuilder is a Build123dNode and should render a build123d solid -- a Part, Solid or Compound, or a builder whose .part is one -- not BuildSheet
Exception: HoodAlgebra is a Build123dNode and should render a build123d solid -- a Part, Solid or Compound, or a builder whose .part is one -- not Shell
```

and nothing in the framework can make the solid and the flat from one
folded part.

## What Changes

- **`Build123dBentSheetNode`**, a new leaf in `machinome.node.build123d`: the
  author writes `render()` returning the `BuildSheet` builder (Builder mode),
  or the folded `Shell` with one `SheetMetalParameters` object declared on the
  class under any name and found by its type (Algebra mode). The node thickens
  the sheet into its solid, written as the `.brep` and `.stl` every B-rep leaf
  writes, and unfolds it into its flat, written as one DXF beside them. The
  bend radius stays each fold's; the node declares nothing about it.
- **The flat file** (`<basepath>.dxf`): DXF 2013, millimetres, 1:1, nominal;
  the layers `CUT` (outline and holes, no line where a bend strip meets a
  flat), `BEND_UP` and `BEND_DOWN` (each bend's centre line) and `NOTES`
  (each bend's angle and inside radius, and one line with the thickness and
  the K-factor), as design.md Decision 6 states them.
- **Refusals**, each naming the node: a class defined where build123d lacks
  the sheet-metal operations (an `ImportError` naming the versions it needs
  and the ones it found, when the class is created); two declared parameter
  objects (at class creation); a returned builder on a class that declares
  one; a returned `Shell` on a class that declares none; anything else
  returned, with what to return; a sheet build123d cannot thicken or unfold.
- **A B-rep leaf's kept artifacts join its currency** (core,
  `machinome.node.brep_leaf` and the builder): a B-rep leaf is prepared
  again, and a build does not take its published model as current, while an
  artifact it declares in `kept_artifacts()` is not current. This is how the
  flat is produced only when stale and skipped only when current without the
  node package reaching a private of the core; no B-rep leaf declares a kept
  artifact today, so nothing else changes (design.md Decision 5).
- **Records**: the manual's sheet-parts how-to, whose examples are the
  files the OCP 8 tests build, the API reference, the backends table, both
  changelogs under `Unreleased`, the public-contract skill, the warts entry
  for the flat sheet's DXF, an ADR extracted after implementation. The
  status page is not edited.

Not in this change: any `pyproject.toml` or `uv.lock` edit (build123d stays
declared `==0.10.*`, OCP `<7.9`); the OCP 8 environment's recipe; a bent
sheet on another backend; the flat sheet node's `profile()`, its DXF layer,
and its DXF being removed by a build's sweep after a build that publishes a
new document (a pre-existing finding this change measured and records in
`workflow/warts.md`, design.md Context; not fixed here, the orchestrator's
ruling); kerf, bend tables, nesting; the
production export, which recognises the flat sheet node only; rewriting any
Enigma part.

## Capabilities

### New Capabilities

- `bent-sheet-parts`: a part folded from sheet stock, authored as the folded
  part in either build123d mode, from which the solid and the flat file are
  derived; the parameters found by type; the flat file's convention; the
  refusals; the environment it needs.

### Modified Capabilities

- `brep-geometry`: "A B-rep render is admitted by its kernel object" — the
  bent sheet's render result is the folded sheet; its geometry is the solid
  the node derives from it, which its conversion hook rewraps.
- `leaf-contract`: "What the core guarantees a leaf" — a B-rep leaf's kept
  artifacts join its currency.
- `node-model`: "Each leaf type is one module under the node package" — the
  `machinome.node.build123d` row of the table of supported node types names
  `Build123dBentSheetNode`.
- `user-documentation`: ADDED "Folding a part from sheet stock is
  documented".

`sheet-parts` is unchanged: the flat sheet node keeps its contract.
`kernel-extras` is unchanged: no extra, range or manifest moves, and the
`build123d` extra does not install what a bent sheet needs.

## Impact

- **Code.** `packages/machinome-node-build123d/machinome/node/build123d.py`
  (the class and its private helpers); `machinome/node/brep_leaf.py` and
  `machinome/core/builder.py` (kept artifacts in a B-rep leaf's currency);
  `machinome/node/supported.py` (the table row).
- **Public names added.** One: `Build123dBentSheetNode`. No attribute, no
  method and no reserved class-body name beyond the declared members it
  implements (`render`, `validate`, `shape_from_rendered`, `materialize`,
  `kept_artifacts`). The flat's path is `<basepath>.dxf` and is reached
  through `kept_artifacts()`, with no attribute (the orchestrator's ruling).
- **Tests.** New `tests/test_bent_sheet.py`, building the manual's project
  `docs/howto/bent_sheet/` and the fixture project
  `tests/bent_sheet_project/`; the folding tests skip on the pinned kernel
  with a reason naming the versions. A kept-artifact currency test. The two
  roster tests that spell the `build123d` row,
  `tests/test_supported_node_types.py` and `tests/test_leaf_addresses.py`,
  gain the new class.
  CI runs the pinned kernel only, so CI exercises the refusal and the core
  change and never bends a sheet.
- **Dependencies.** None changed. The node writes the flat's text with
  `ezdxf`, which build123d installs and this package does not declare
  (design.md Risks).
- **Records.** `HISTORY.rst`, `docs/project/changelog.rst`,
  `docs/howto/sheet-parts.rst` and its project `docs/howto/bent_sheet/`,
  `docs/howto/backends.rst`, `docs/reference/api.rst`, the public-contract
  skill, `workflow/ongoing/bent-sheet.md`, `workflow/warts.md`, ADR-204.

Originating evidence: the Enigma I's hood and its three sibling parts (the
plan's "The need"), and the reds in design.md.
