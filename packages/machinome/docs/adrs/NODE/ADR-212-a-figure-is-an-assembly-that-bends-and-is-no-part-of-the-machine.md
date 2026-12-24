# ADR-212: A Figure Is an Assembly That Bends and Is No Part of the Machine

**Status:** Accepted (extracted after implementation; the two names, their
members and what is left out ratified by the pilot on 24 December 2026; the
remaining decisions this change's own, reviewed by the coordinating agent
under the pilot's standing delegation)
**Date:** 2026-12-24
**Change:** `pose-a-figure-by-its-bones`, with its companions `draw-a-figure` (viewer) and `serve-a-figures-parts` (movie)
**Related to:**
- [ADR-207: A part may be one mesh object of a committed Blender file, evaluated by Blender](ADR-207-a-part-may-be-one-mesh-object-of-a-blender-file.md): a figure's parts are these, unchanged outside a figure, and share its one run of Blender
- [ADR-211: A Blender part shows the surface its object has in the file, and a surface may have a coat and a sheen](ADR-211-a-blender-part-shows-the-surface-its-object-has-in-the-file-and-a-surface-may-have-a-coat-and-a-sheen.md): the same run, the same surface, and the version before this one's
- [ADR-166: The Core Recognises No Node Type by the Spelling of Its Class Name](ADR-166-the-core-recognises-no-node-type-by-the-spelling-of-its-class-name.md): why the core recognises a figure by a type of its own

## Context and Problem Statement

A reconstruction of a sugar mill shows the people who worked it. Each was an
assembly of 14 to 17 parts turned at the joints: skin and clothes cannot bend
across a joint, and every check over the machine took a person for solids of
the machine. A body modelled in Blender with a skeleton bends as one surface,
and `BlenderNode` could read it only as one rigid part.

## Considered Options

1. **An internal core type, `Figure`, that the Blender package derives**
   (chosen)
2. Everything in the Blender package; rejected: the serializer, the builder
   and the metaclass would recognise a class by its name, which ADR-166
   forbids
3. `flexible = True` on a figure's parts; rejected: a flexible part is a
   piece of the machine and owes an owner in a production profile
4. A new setting, or a second class, for a part that bends; rejected by the
   pilot's rule: a part's place decides
5. **One geometry file for each object of a file** (chosen), against one a
   part, as an STL is, which holds ten bodies for ten people in ten colours,
   and against the weights in the document, eight numbers a vertex
6. Accepting with a warning a file Blender bends by another rule; rejected:
   10.8 mm from Blender's vertex at 70° on a tube 120 mm thick, with a
   Subdivision after the Armature or with Preserve Volume

## Decision Outcome

**A figure is an assembly, in `machinome/node/figure.py`, internal and
undocumented.** `Figure(AssemblyNode)` and the declaration `FigureBone` are
what the core recognises; `machinome.node.blender` derives `FigureNode` and
`Bone` from them and says, by `holds`, which parts a figure takes and which
object of its source each declares. Every walker, name, layer, port and
inherited colour is an assembly's. Constructing a figure gives each declared
part of the part class its figure as its parent and `rigid = False`, on that
instance alone, so a part read before anything renders the figure takes no
rigid path. `_link_children` judges each child before any walker reads it:
refused unless it is of the part class, over the file of the others, without a
marking or an `adjust`. Measuring a part renders its figure at rest when
nothing has, so the part stands where the figure places it. A part neither rigid nor flexible is no piece, owes no owner
and is skipped by the checks that take the topmost rigid nodes; two readers
that walked every leaf, `_leaves` and `_fast_geometry` in `machinome/test.py`,
ask `figure.bends`.

**A bone is collected by its type.** `NodeMeta` gathers the declarations as
it gathers an `App`, and the class statement refuses one outside a figure,
outside a class body, or named twice. On an instance the attribute is that
figure's own bone. A bone the armature lacks is refused when the file has been
read; declaring, turning and compiling need no file.

**A turn is a part's rotation whose holder is the bone.** `rotate` is refused
outside the figure's own `simulate()` and otherwise goes through
`_place_operation`, so the sweep, the order of several turns, symbolic angles
and the serialized form are a part's by the same code. With `h` the bone's
head at rest and `R` its turns, `G(bone) = G(parent) · T(h) · R · T(−h)`, and
a vertex stands at the mean of `G(bone) · v` by its weights, the four largest,
normalised.

**One run of Blender reads both, the rest position last.** The worker's
present reading is first and unchanged; then, for each mesh object with an
Armature modifier, it sets the armatures to their rest position in memory and
writes the vertices, the weights, the directions Blender lights each corner
by, the bones and the settings to judge. The node judges: what Blender bends
by another rule is refused naming the setting to change. A `BlenderNode`
outside a figure keeps its artifact and its document to the byte, and its
`source_recipe`.

**One `.skin` file for each object.** `<stem>-<digest of blend_object>.skin`
holds the mesh at rest, four bones and weights a vertex, the drawn corners
with their directions and the triangles, little-endian, with a JSON header
that lists the bones. Its currency is the node base's own rule over the
`.blend` alone: no class, module or class recipe enters it, so the parts of
every figure over one object share one file. Each part judges the open edges
the header states on every build, since two classes may differ in
`require_watertight`.

**The document is version 18.** A figure's entry lists its armature's bones
once, each with its `head`, `parent` and `turns`; a part carries `skin` in
place of `model` and `piece`. The turns share `bindings` and are read when the
framework asks what an input moves. The one form allows no lower number for a
model without a figure, which is otherwise the document it was.

**A bone's mesh is the triangles it carries most,** over all the figure's
present parts, each rim closed to its mean point, in world coordinates; what
does not close is refused by the part's name.

### Consequences

- A figure's `.skin` layout is read by a second runtime, the browser viewer's:
  a change of it is a new format number and a new viewer.
- Every committed document and every project's export is made again at
  version 18.
- An author whose file has a Subdivision after the Armature, or Preserve
  Volume on, changes the file once.
- Blender's inheritance switches and constraints are not read: attached bones
  always follow.
