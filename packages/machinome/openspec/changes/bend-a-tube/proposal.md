## Why

The project `composter` (`projects/composter/composter-specs.md`), a
hand-turned twin-chamber compost tumbler on a freestanding stand, stands on
two hoops, each one continuous round steel tube bent once through 135° at a
centreline radius, both feet then cut horizontal and each leg bored for a
crush sleeve (its §2 "Bent tube", §4 "Stand", §8 "One hoop sketch, used
twice", §11 the regression case); its other stand and rotor tubes are
straight and cut square. The framework has no way to say that a part is bent
from tube. Today a project writes the hoop as a swept solid in a
`Build123dNode`, which that node admits (design.md, "The need,
reproduced"), but the solid carries no bend data, nothing says it can be
bent from one length of stock, and the build writes nothing a tube bender
can use. The node this change adds does not exist:

```
ImportError: cannot import name 'Build123dBentTubeNode' from 'machinome.node.build123d'
```

That is the gap the bent sheet (`bend-a-sheet`, ADR-204) closed for folded
sheet. The pilot accepted the interface below on 14 December 2026.

## What Changes

- **`Build123dBentTubeNode`**, a new leaf in `machinome.node.build123d`
  (the pilot's decision). Its `render()` returns the tube as the bender makes
  it: its centreline, straight runs joined by tangent arcs, drawn with
  build123d, together with its stock, as one object
  `RoundTube(centreline, outside_diameter=..., wall=...)`. The node sweeps
  the annular section along the centreline into the bent stock with
  build123d's `sweep`, and reads the bend table off the centreline's lines
  and arcs.
- **`RoundTube`**, the one new public name beside the node (the pilot's
  decision): a plain value object carrying the centreline and the stock
  together, so nothing is declared on the class and the diameter can be one
  of the node's build parameters.
- **`adjust(self, tube)`**, the optional hook the STEP and STL leaves already
  have (the pilot's decision): it receives the bent stock as a build123d
  solid and returns it trimmed and drilled, one solid, which is the node's
  B-rep geometry, written as the `.brep` and `.stl` every B-rep leaf writes.
  It is read on this leaf only and is not added to the node base.
- **The bend file** (`<basepath>.bend.txt`): plain text, nominal (no
  springback), written beside the `.brep` and `.stl` and kept like the bent
  sheet's flat (the pilot's decision). Its first line names the stock and the
  cut length, then one row per bend, `feed`, `rotation`, `bend` (the turn
  from straight) and `radius`, and a last `feed`. For the composter's hoop
  (design.md Decision 6):

  ```
  Round tube 28 x 2 mm, cut length 2452.8 mm
  feed 1132.152, rotation 0, bend 135, radius 80
  feed 1132.152
  ```

  It is derived from the centreline `render()` returned, never from what
  `adjust()` returns: it is what the bender makes, before the saw and the
  drill. A straight tube is the same node with no bend row.
- **Refusals**, each naming the node, before any artifact is written: a
  render result that is not a `RoundTube`; a non-positive size, or a wall not
  thinner than the outside radius; a centreline that is not one open,
  connected path, or holds an edge that is not a line or an arc (a spline),
  or turns at a joint without an arc (a kink); a bend whose centreline radius
  the outside radius cannot turn without the tube cutting itself; a sweep
  that is not one valid solid; an `adjust()` that returns anything but one
  solid.
- **Records**: a new how-to page, "Bend a part from tube", whose examples are
  the files the tests build; the API reference; the backends table; the
  `build123d` extra's description; both changelogs under `Unreleased`; the
  public-contract skill; the table of supported node types and its three
  roster tests; an ADR extracted after implementation.

Only the single bend in one plane is exercised by a project: the composter's
hoop. Several bends are read, and each states its `rotation` from the plane
of the bend before it, because a table without it would be wrong for any two
bends out of plane; that convention is tested on a test-only shape and no
project has used it.

Status: experimental. No bender and no bending software has read the file.
Feed, rotation and angle is the common plain-text form of bend data, and no
single file standard was found behind it; nothing more is claimed.

Not in this change: any `pyproject.toml` or `uv.lock` edit; square or
rectangular sections; an XYZ point table; springback, elongation, minimum
straight lengths, thinning and tooling, which are the fabricator's; a
subtractive composite node; the production export; a tube on another
backend.

## Capabilities

### New Capabilities

- `bent-tube-parts`: a part bent from round tube, authored as its centreline
  with its stock (`RoundTube`), from which the node sweeps the bent stock,
  which `adjust()` trims and drills, and reads the bend file; the bend file's
  convention; the refusals.

### Modified Capabilities

- `brep-geometry`: "A B-rep render is admitted by its kernel object" — the
  bent tube's render result is its centreline and stock; its geometry is the
  solid the node sweeps from it and `adjust()` returns, which its conversion
  hook rewraps.
- `node-model`: "Each leaf type is one module under the node package" — the
  `machinome.node.build123d` row of the table of supported node types names
  `Build123dBentTubeNode` and `RoundTube`, and the four node classes of that
  module stay distinct types.
- `user-documentation`: ADDED "Bending a part from tube is documented".

`leaf-contract` is unchanged: the bend file is a kept artifact under the rule
`bend-a-sheet` made, which already puts a B-rep leaf's kept artifacts in its
currency and its build's sweep keeps them. `bent-sheet-parts`,
`sheet-parts` and `kernel-extras` are unchanged: the bent tube needs nothing
beyond the declared kernel, build123d 0.10 on OCP 7.8, which the `build123d`
extra installs.

## Impact

- **Code.** `packages/machinome-node-build123d/machinome/node/build123d.py`
  (`RoundTube`, the class and its private helpers, and the module's
  `require_extra` description); `machinome/node/supported.py` (the table
  row). No core module changes.
- **Public names added.** Two, as the pilot decided: `Build123dBentTubeNode`
  and `RoundTube`. `adjust` is an optional method read on the new leaf only,
  as `StepNode` and `StlNode` read theirs; it is not added to the node base
  and reserves no class-body name on any other node (design.md, "The name
  `adjust` in the catalogue"). The bend file's path is reached through
  `kept_artifacts()`, with no attribute.
- **Tests.** New `tests/test_bent_tube.py`, building the manual's project
  `docs/howto/bent_tube/` and the fixture project `tests/bent_tube_project/`.
  It runs on the declared kernel, so CI exercises the whole node. The three
  roster tests that spell the `build123d` row,
  `tests/test_supported_node_types.py`, `tests/test_leaf_addresses.py` and
  `tests/test_node_root_exports_nothing.py`, and the extra's description in
  `tests/test_kernel_extras.py`, gain the new names.
- **Dependencies.** None changed.
- **Records.** `HISTORY.rst`, `docs/project/changelog.rst`, the new
  `docs/howto/tube-parts.rst` and its project `docs/howto/bent_tube/`,
  `docs/index.rst`, `docs/howto/backends.rst`, `docs/reference/api.rst`,
  `docs/_ext/manual_extras.toml`, `docs/architecture.md`, the public-contract
  skill, a new ADR under `docs/adrs/NODE/`.
- **Validation in the originating project.** The composter's stand hoop and
  its straight tubes built against this bench (tasks.md section 7).

Originating evidence: the composter's specification (§2, §4, §8, §11) and the
measurements in design.md.
