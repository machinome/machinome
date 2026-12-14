# ADR-205: A Bent Tube Is Authored as Its Centreline and Stock, and Its Solid and Bend File Are Derived

**Status:** Accepted (extracted after implementation; the interface accepted
by the pilot on 14 December 2026, who authorised the cycle in advance with
the composter as its validating project; the remaining decisions this
change's own, reviewed by the orchestrating agent in place of a reading of
the finished text by the pilot)
**Date:** 2026-12-14
**Change:** [`bend-a-tube`](../../../openspec/changes/archive/2026-12-14-bend-a-tube/)
**Related to:**
- [ADR-204: A bent sheet is authored as the folded part](ADR-204-a-bent-sheet-is-authored-as-the-folded-part.md) — the sibling: its module, its number rule, and the rule that a B-rep leaf's kept artifacts join its currency, which this decision uses unchanged
- [ADR-163: The leaf bases are declared extension points](ADR-163-the-leaf-bases-are-declared-extension-points.md) — the contract the node keeps to
- [ADR-047](ADR-047-shared-occt-currency-for-exact-backends.md), [OCCT/ADR-160](../OCCT/ADR-160-the-occt-engines-currency-is-the-kernels-own-shape.md) — the conversion hook, a rewrap

## Context

The composter's stand is two hoops, each one continuous round steel tube
bent once through 135° at a centreline radius, in one plane, both feet then
cut horizontal, 22.5° off square, with a bore through each leg for a crush
sleeve; its axle, rear spreader, thrust spacers and crush sleeves are
straight tubes cut square. Its specification fixes a regression case whose
expected values include each leg to tangent 1126.35, an ideal blank of
2441.20 and a foot spacing of 1009.89. Before this change the hoop could be
written as a `Build123dNode` sweeping its own section: one valid solid, with
no bend data and nothing written for a bender.

The bent sheet node (ADR-204) does not serve. Its subject is sheet stock,
and its folding and unfolding are build123d's own sheet-metal operations,
under the pilot's ruling that the framework writes no folding of its own.
build123d has no such operation for tube: neither 0.10 nor 0.14 has a tube
or pipe bending operation, and the sheet-metal operations of 0.14 do not
cover tube. So for a tube the framework must do two steps itself — sweep the
section, and read the bend table — and the question is what the author
writes so that both are exact.

## Considered Options

For what the author writes:

1. **The centreline and the stock, `RoundTube(centreline,
   outside_diameter=..., wall=...)`, the solid swept from them and the table
   read off the centreline's lines and arcs** (chosen; the interface the
   pilot accepted)
2. The finished solid, the framework recognising the tube from its cylinder
   and torus faces: the hoop's faces are cylinders, tori and planes only,
   but the framework would carry a recogniser of its own with cases the
   centreline never meets — a cross bore of the tube's own radius makes a
   cylinder indistinguishable from a straight run's, a cut end changes a
   run's length from the stock's — and the table would be inferred where a
   centreline gives it exactly by construction

For where the solid is made:

1. **When the render is validated, kept per render, the conversion hook
   rewrapping it** (chosen, as ADR-204)
2. In the conversion hook: a construction where the B-rep contract asks
   for a rewrap, and a bad `adjust()` found after the `.brep` was written

For where the sizes are checked:

1. **By the node, at validation, naming it** (chosen)
2. In `RoundTube`'s constructor: a refusal there cannot name the node, and
   the constructor would have to import build123d

## Decision Outcome

**The leaf and `RoundTube`.** `Build123dBentTubeNode(BrepLeafNode)` and
`RoundTube` in `machinome.node.build123d`, beside the three build123d
classes, sharing the module and the `build123d` extra; the node is a type
distinct from `Build123dNode`, `Build123dSheetNode` and
`Build123dBentSheetNode`, both ways. No core base: one backend bends tube.
Both names are in the `build123d` row of the table of supported node types,
so the node root refuses either naming the module, and the extra's
description names the node. The node declares no `namespace`: the
`build123d` namespace guard would refuse a `RoundTube`, whose module is
Machinome's; the inherited checks refuse `None` and a list, and the node's
own everything else. `RoundTube` is a plain read-only value, its sizes
keyword-only, checking and importing nothing; importing the module and
making one import no build123d. The centreline is build123d's own curve: a
`Wire`, an `Edge`, a `Curve`, or the `BuildLine` builder it was drawn in. A
straight tube is the same node with a straight centreline.

**The centreline and its refusals.** Before anything is written, naming the
node and saying what to write: a render result that is not a `RoundTube`, a
solid included; a size that is not a positive number, or a wall not thinner
than the outside radius; a centreline that is not a curve, is several paths
or closed, holds an edge that is neither a line nor a circular arc, or
turns between two edges by more than 1 × 10⁻⁶ rad with no arc; a bend whose
centreline radius is not larger than the outside radius. The refusals are
the geometric impossibilities only; nothing a fabricator decides (minimum
straights, thinning, flattening, tooling, springback) is checked.

**The sweep.** The annular section, placed at the centreline's start normal
to it, swept along it by build123d's `sweep`, is the bent stock. A sweep
build123d cannot make is refused with its message; one that is not one
valid solid is refused saying what was found
(`<label>: its swept tube is <n> solids, not one.`, `<label>: its swept
tube is not a valid solid.`). No input was found that reaches those two
once the earlier checks pass; they are a guard against writing anything but
one valid solid as the part.

**`adjust()`, read on the node only.** The class may define
`adjust(self, tube)`, read with `getattr` as the STEP and STL leaves read
theirs; the node base does not gain the name, and the catalogue's 1073
definitions of `adjust` are all those leaves' hooks. It is called once per
development with the bent stock, a build123d `Part`, and returns one solid —
a `Part`, a `Solid`, a `Compound` of exactly that type, or a `BuildPart`
whose part is one — or is refused naming the type or the count. What it
returns, or the stock, is the node's geometry; an exception inside it
propagates unchanged.

**The bend table and its rotation rule.** Read from the centreline in
`order_edges()` order, from its start: a run of lines is one feed, the sum
of their lengths; each arc is one bend, its angle `length / radius` in
degrees, the turn from straight; consecutive arcs are consecutive bends
with feed 0, nothing merged. A bend's plane is the one its normal, the
start tangent crossed with the direction from its start to its centre,
defines, which a bend of 180° has too. The first bend's rotation is 0; each
later one's is the angle from the previous bend's plane to its own,
right-handed about the direction of feed, in (−180, 180]: same plane and
same way 0, opposite ways 180. The cut length is the centreline's whole
length, the stock drawn past a cut included.

**The bend file and its number rule.** `<basepath>.bend.txt`, ASCII, a line
feed after each line, nominal (no springback, no elongation), read from the
centreline and never from what `adjust()` returns:

```
Round tube <outside diameter> x <wall> mm, cut length <length> mm
feed <straight>, rotation <rotation>, bend <angle>, radius <radius>
feed <straight>
```

one bend line per bend in the order the tube is fed, the last `feed` always
present. A number is written by the bent sheet flat's rule, with its helper
and constants: decimals, never an exponent, an angle to at most two decimals
and a length to at most three, trailing zeros and point removed, a negative
zero `0`. The composter's hoop writes `feed 1132.152` where the example the
pilot was shown had `1132.15`, rounded by hand; the orchestrator ruled for
one rule for both manufacturing files.

**The kept artifact.** The bend file is published through
`publish_artifact` in `materialize`, after the `.brep` and `.stl`, written
only when stale, and is the one path `kept_artifacts()` returns. Under
ADR-204's rule it is in the leaf's currency and a build's sweep keeps it; a
lost bend file alone comes back. No core change and no attribute naming the
path; its ending is none the sweep treats by name.

**Both kernels.** The node runs on the kernel Machinome declares (build123d
0.10 on OCP 7.8), where continuous integration proves it, and on build123d
0.14 on OCP 8.0, where a bent sheet folds, so one project holds both; the
hoop's bend file is the same bytes on each.

**Experimental.** No bender and no bending software has read the file; the
manual, the changelogs and the docstring say so.

### Consequences

- Good: one authored centreline, from which the part in the tree and the
  table a bender is set from are derived exactly; the solid is build123d's
  sweep, and the framework's own geometry is limited to the arithmetic of
  turning reported lines and arcs into rows.
- Good: no reserved name on the node base: `adjust` is read on this leaf
  only, and the bend file's path is a declared member's answer.
- Good: the composter built its stand hoops and its straight tubes (axle,
  spreader, crush sleeves, thrust spacers, a pin guide) at the first
  attempt; the hoop's bend file is byte for byte the one in the spec,
  and its values agree with the project's regression table.
- Bad: a tube whose runs cross each other away from a bend is not refused:
  build123d sweeps it into one solid it calls valid, on both kernels, with a
  volume less than the section's area times the length. Crossing, like
  clearance, is the project's to test; the manual says so.
- Bad, what the composter found the node cannot say: the cut length
  includes the stock drawn past a cut without saying how much; the file
  carries nothing `adjust()` makes, neither the end cuts' angle nor where a
  bore is along the tube; a plate fused on in `adjust()` gets no cut file of
  its own, so a welded part needing one is its own node in an assembly;
  solid bar is not tube (a wall equal to the radius is refused) and has no
  bend file; the node offers no point or
  frame of its centreline, so parts welded to it are placed from the
  formulas that drew it; the kink refusal's message holds a degree sign.
  The manual states the first four; the others are recorded in
  `workflow/warts.md`, not decided here.
- Bad: the rotation's sign may be the opposite of a given bender's, and
  only a single bend, whose rotation is 0, has been exercised by a project.
- Neutral: square and rectangular sections, an XYZ point table,
  springback and elongation are left out. The production export treats a
  bent tube as an ordinary rigid piece.

## References

- `packages/machinome-node-build123d/machinome/node/build123d.py`
  (`RoundTube`, `Build123dBentTubeNode`, `_develop_tube`, `_bend_table`,
  `_bend_lines`, `_write_bend_file`, `_note_number`)
- `machinome/node/supported.py`
- `tests/test_bent_tube.py`, `tests/bent_tube_project/`,
  `docs/howto/bent_tube/`, `docs/howto/tube-parts.rst`
- `openspec/specs/bent-tube-parts/spec.md`, and the change's `design.md`
  and `evidence.md`
