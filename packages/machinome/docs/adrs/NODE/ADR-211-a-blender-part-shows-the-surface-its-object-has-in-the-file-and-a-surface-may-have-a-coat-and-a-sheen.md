# ADR-211: A Blender Part Shows the Surface Its Object Has in the File, and a Surface May Have a Coat and a Sheen

**Status:** Accepted (at the review of the implementation on 21 December
2026 by the orchestrating agent of the materials campaign, under the
pilot's order of the campaign; an agent's review, not a human reading of
the finished text. The pilot ruled on 21 December 2026 that a Blender part
shows its material with nothing written and that writing something can
override it, that what is read is the part's `SurfaceMaterial`, and, by
accepting the scope drawn for him, the five parameters `coat_weight`,
`coat_roughness`, `sheen_weight`, `sheen_roughness` and `sheen_tint`;
every other decision below was made by agents under that delegated review)
**Date:** 2026-12-21
**Change:** [`read-a-blend-parts-surface`](../../../openspec/changes/archive/2026-12-21-read-a-blend-parts-surface/), with the viewer's companion [`draw-a-coat-and-a-sheen`](../../../../machinome-viewer/openspec/changes/archive/2026-12-21-draw-a-coat-and-a-sheen/) (viewer ADR-094)
**Related to:**
- [ADR-207: A part may be one mesh object of a Blender file](ADR-207-a-part-may-be-one-mesh-object-of-a-blender-file.md) — the node, its worker, its one run of Blender per file and per process, and its one thread, which this change extends to the object's material
- [ADR-210: A part's material and surface are objects found by their type](ADR-210-a-parts-material-and-surface-are-objects-found-by-their-type-and-the-look-is-the-surface-over-the-material.md) — the look, the surface over the material, the STEP node's own `color` route this change takes, and the published forms this change extends
- [ADR-163: The leaf bases are declared extension points](ADR-163-the-leaf-bases-are-declared-extension-points.md) — `publish_artifact`, `source_recipe` and the members a leaf written outside the core may use, and nothing else
- [ADR-166: The core recognises no node type by the spelling of its class name](ADR-166-the-core-recognises-no-node-type-by-the-spelling-of-its-class-name.md) — the core learns nothing of the Blender node
- Viewer [ADR-076: A part's presented look has one owner](../../../../machinome-viewer/workflow/adrs/EXPORT/ADR-076-a-parts-presented-look-has-one-owner.md) — the overlays computed from the plain material's values, which a coat and a sheen keep

## Context and Problem Statement

The Pobeda car (`pobeda-car-1955` in the catalogue's
`engines-reconstruction` repository), the originating project of the
materials campaign, keeps its coachwork in one Blender master whose 227
rendered objects each carry one material: Baltic blue paint, chrome, glass,
rubber, cloth and eight more. Its model says them again in Python, one
colour string per panel, because `BlenderNode` read the mesh and nothing
else; one of those strings is not the file's glass. The file's materials
use the four look parameters the framework carries and one it did not: a
clear lacquer, the Principled BSDF's coat, at 0.5 on the two paints and
0.18 on the ivory plastic. What the car does with the result is its own
later cycle: its panels drop their Python colours and show the file's
materials.

The pilot ruled on 21 December 2026: "nothing is written, but writing
something can override the material"; asked "Surface material, that's how
blender deals, right?", he was told that what is read is the part's
`SurfaceMaterial`; and of a scope drawn by his two criteria, "only what has
counterpart in three makes sense. only what is simple to implement beyond
the empirical evidence makes sense", he said "accept". That scope ratifies
five new parameters of `SurfaceMaterial`, by Blender's names, ranges and
defaults, and nothing else a developer writes.

## Decision Drivers

- The five ratified words and nothing beside them: no class, keyword, node
  attribute, leaf-contract member, setting or command option.
- No reach of the Blender package into a private member of the core, and
  no recognition of the Blender node by the core.
- A file read the same way on every run of Blender (ADR-207's one thread).
- No model that builds today refused; what a part cannot show said, once
  per part, on every build that shows the file's surface.
- No document without a coat or a sheen moved by a byte.

## Considered Options

1. **The file's surface as the node's own `color`, kept beside the mesh by
   declared members of the leaf contract, read from the evaluated object's
   material slots** (chosen)
2. A private hook the core's look consults, ranked below `color`
3. A public leaf-contract member, such as a `file_surface()` a leaf
   implements
4. Overriding the core's private preparation skip and currency question
   so the kept file decides when a part is prepared
5. Reading the material from the faces' material indices
6. Reading the surface from Cycles' output, or converting colours with
   Blender's own `from_scene_linear_to_srgb`
7. Refusing a part whose file holds what a surface cannot carry
8. All nine look keys published whenever any is

## Decision Outcome

**Five parameters of `SurfaceMaterial`.** `coat_weight` (0 to 1, default
0), `coat_roughness` (0 to 1, default 0.03), `sheen_weight` (0 to 1,
default 0), `sheen_roughness` (0 to 1, default 0.5) and `sheen_tint`
(`#rrggbb`, default `#ffffff`), the Principled BSDF's inputs in Blender
4.0, their defaults read from the node Blender 4.0.2 makes (Coat Roughness
0.029999999329447746, written 0.03). Each is checked where the surface is
made; `Color` leaves them at their defaults; `Material` does not take
them. `_Look` gains them after `written`: a surface's coat and sheen are
the finish of the part it covers, taken from the surface whenever there is
one, and a material alone has none. A look with a coat or a sheen is never
`plain`.

**Version 17.** A look whose `coat_weight` is above 0 publishes
`coat_weight` and `coat_roughness` after its four keys; one whose
`sheen_weight` is above 0 publishes `sheen_weight`, `sheen_roughness` and
`sheen_tint`; a weight of 0 publishes none of its layer's keys, since
three.js draws no coat or sheen at 0. `COAT_AND_SHEEN_DOCUMENT_VERSION =
17` is asked first by `document_version`, over a look object alone or as
either side of a choice, ahead of 16, 15 and 14, the execution kind still
its payload's. **OpenSCAD** writes neither: `_described_colour` asks
whether a side is a plain colour by its finish alone (metallic 0.1,
roughness 0.6, transmission 0), so the SCAD of a coated or sheened look is
the SCAD of the same look without them.

**The seam: the node's own `color`.** `BlenderNode` gains a `color`
property and setter, the STEP node's shape (ADR-210 kept that route open):
the setter keeps a non-None value as the package's `_declared_color`, the
getter returns it, or else the surface kept for the part, or `None`, and
reads nothing before the node base's constructor has set `basepath`. Every
rule then holds by code that exists: a `color` written in a class body
(`None` included), a `color` property or a `when` choice, a colour
assigned, and a `SurfaceMaterial` declared under any name each take the
file's place; a `None` assigned is no declaration; a declared `Material`
lies beneath the file's surface by `_look_over`; an assembly's look no
longer reaches a Blender part whose object has a material, as it does not
reach a STEP part with its file's colour.

**Kept beside the mesh, by declared members only.** `materialize` takes
the file's reading in the first artifact's write, makes and admits the
mesh, judges the surface, then publishes `<basepath>.surface.json` (the
object's name, the surface's ten fields or `null`, and the reports) and
then the STL, each through `publish_artifact`; nothing is read when
neither is stale. `kept_artifacts()` returns the kept file. The part is
prepared by the mesh leaf's own rule, when its STL is stale; a kept file
lost alone is not written again until the part is next stale. The node
type declares `source_recipe = 'machinome.node.blender: the mesh and the
surface, 1'`, which the core folds into both artifacts' records and which
moves no artifact name: every Blender part built before this change is
prepared once more on its next build, Blender reading its file once, the
STL written again with the same bytes and stamp. The getter reads the kept
file whenever it is there, asking no currency question, through a module
cache keyed on the file's path, size, inode and modification time; asking
for a look never starts Blender. The package imports `SurfaceMaterial`
where it is used, and converts colours by its own IEC 61966-2-1 sRGB
function, held to the core's by a test; `tests/test_leaf_contract_reach.py`
holds the module and its worker to no private reach, the worker to no
import from `machinome`.

**The reading.** The worker reports, the node judges. The worker reads
each object's evaluated material slots in slot order (never the faces'
indices), every material of the file (`use_nodes`, its display values, and
what feeds the Surface of `get_output_node('EEVEE')` through reroutes,
with every input of an unmuted Principled BSDF), records a material whose
reading raised with its error and reads the others, and reads Blender's
defaults from a Principled BSDF it makes and removes. The node's judgement,
first rule that applies: no material (no slot, or only empty ones);
several (two materials, or a material and an empty slot, in the evaluated
slots); no nodes (the display colour, metallic and roughness); not a
Principled BSDF on that Surface, or muted, or a muted link; one of the nine
inputs missing; one of the nine fed by a node; a value the surface
refuses; otherwise the nine read, colours through the sRGB curve, numbers
to six significant digits, the surface named as the material, and every
enabled input outside the nine that is fed by a node or set away from the
fresh node's value named as not carried.

**What is said.** A `logging` warning on `node.blender`, the voice of the
builder's other notices, prefixed `{node}: {object!r} in {source}: `,
once per kept file per process, when the part's kept reading is first
used: every build that shows the file's surface, Blender run or not.
Nothing is said for no material, nor when Python takes the file's place.
Nothing is refused.

### Why not the others

- **A private hook in the core's look** would give the core an internal
  protocol whose rank among `color`, a declared surface and inheritance it
  must restate; the STEP node's route already gives every rule.
- **A public leaf-contract member** is a new word the pilot did not ratify.
- **Overriding the preparation skip and reading the core's currency
  question** (the first text of the design) is forbidden by the
  `leaf-contract` baseline to a leaf written outside the core; the declared
  `source_recipe` gives the one rebuild the change needs.
- **The faces' indices** are not a fact of the car's file: three runs of
  Blender with one command on its unchanged master found faces with an
  index past their slots on 11, 4 and 10 objects, every one with a boolean
  modifier, the indices differing from run to run. A rule reading them
  would read one file two ways. The price of reading the slots: an object
  with a second slot no face uses is refused its surface, and the build
  says to remove the slot.
- **Cycles' output** is not the one Blender's real-time renderer, and
  three.js's counterpart, take; the car's twelve node materials have one
  output for every renderer, read the same either way. **Blender's own
  sRGB conversion** differs from the IEC curve, and from the core's, by one
  level at 25 of 1001 values (linear 0.5 gives `0xbb` where the curve gives
  `0xbc`).
- **Refusing a part** would refuse models that build today; the scope says
  the build says why.
- **All nine keys whenever any is published** would give a sheened part a
  coat it does not have; **keys whenever a value differs from its
  default** would move a document to 17 for a coat roughness nothing draws.

## What Was Measured

- **Planted faults.** The applier took 58 rules out one at a time in
  `material.py`, `serializer.py`, the worker and the node, among them the
  worker reading the faces' indices (caught: the `Unused slot` part read
  as its first material), the STL published before the kept file, the
  getter asking whether the kept file is current, the recipe removed, one
  of the nine fed by a node read anyway, an input outside the nine fed by
  a node stopping the reading, and the package's sRGB curve one level off
  at one value. 57 were caught, one of them only after its fixture was
  corrected (a material not using nodes judged by the presence of a node
  tree: the fixture now holds the tree Blender keeps when nodes are
  switched off). One cannot be: `Color` setting its five layers itself,
  since a frozen dataclass reads the same values from its class. Three private
  reaches planted in the Blender module (an import of the core's
  `_to_srgb`, a read of `_up_to_date`, a `_prepare_can_be_skipped`
  method) were each caught by the reach test. The reviewer planted
  seventeen more of its own: all were caught.
- **Two defects found at the implementation's review**, each red first: a
  part declaring `optimize = False` ran Blender on every build (two starts
  of the stand-in where one was due), and one material whose reading raised
  in Blender would have failed every part of its file. Both corrected.
- **Documents without a coat or a sheen keep their bytes.** The fourteen
  exports of `tests/color_project`, `tests/when_project` and
  `tests/materials_project` keep their versions and their manifest and
  model SHA-256. The fourteen model roots of the catalogue's engines and
  printing presses that load publish bodies with the same SHA-256, version
  and warnings before and after, the car's included at its unchanged head;
  `enigma-i` does not load on this bench, before or after, for a reason of
  its own. Every project model of the catalogue loaded against the change
  (191 rows) with the outcome and failing line of the last cycle, but for
  one clock that loads in about 108 s against a deadline of 120 s, ok now
  and timed out then, ok on the base too.
- **The car's existing build, drawn.** Its `viewer.json`, version 14, and
  the last cycle's materials fixture, version 16, are drawn by the viewer
  before and after the companion change pixel for pixel alike from two
  views each.
- **The car's master, read in full** by the reviewer with the change's
  worker and the node's judgement: 227 objects, every one with a surface
  and no report, thirteen surfaces, the plan's counts. Reading the
  materials, the slots and a fresh node costs nothing measurable beside
  the meshes: five runs each of the base worker and the new one,
  alternating, gave means of 8.93 s and 8.86 s.
- **The faces' indices.** Three runs of one command on the unchanged
  master found faces past their slots on 11, 4 and 10 objects, with
  indices differing from run to run; the slots were the same on every run.
- **The car's copy.** With the two lines of its panels' constructor that
  give each panel a Python colour removed, in a copy: 226 of its 227
  Blender parts show their file's surface (the dome lamp's lens keeps its
  class's own `color` property), thirteen surfaces, no report, version 17,
  its 4043 model references equal to the build's. Preparing the 227 parts
  in a fresh build directory, Blender run once, took 11.67 s: an upper
  bound of what the one rebuild after this change costs the car.

## Consequences

- With nothing written in Python, a Blender part shows its object's
  material: colour, metal, roughness, glass, coat and sheen. A part never
  built shows none, and a part changed since its last build shows what
  that build kept, with the mesh it kept.
- Every Blender part built before this change is read by Blender once more
  on its next build, which writes its STL again with the same bytes and
  stamp and rebuilds nothing from it; on a machine without Blender that
  build fails naming `blender`, as any stale Blender part's does.
- A kept surface lost alone, its STL current, is not written again until
  the part is next stale, and the part shows no file surface meanwhile. A
  project subclass declaring its own `source_recipe` replaces the node
  type's; none in the catalogue does.
- An object whose slots hold two materials is refused its surface even when
  its faces use one; a boolean modifier transferring its cutter's material
  adds a slot.
- An input outside the nine, an emission, an IOR, a bump on the normal, is
  not carried and is named on every build that shows the surface; one of
  the nine fed by a texture or a node gives no surface.
- An assembly's look no longer reaches a Blender part whose object has a
  material; `color = None` in the class body gives it none again.
- The worker keys the file's materials by name, so two materials of one
  name from two linked libraries are not told apart.
- Blender's sliders stop at 1 and Python can set more: a factor above 1 is
  said and not read, a colour channel above 1 is clamped by the curve.
- A coated part is never published as a colour string, and a document with
  a coat or a sheen is refused by every viewer before API 36; OpenSCAD
  shows neither.
- In the browser viewer (its ADR-094) the sheen is plain to see; the coat
  is faint under the viewer's plain surroundings.

## Review

The pilot ruled the three sentences quoted above. Everything else, among
it the seam through `color`, the kept file and its order, the recipe and
the one rebuild it costs, the reading from the slots and the EEVEE output,
the narrowing of "an input fed by a texture or a node" to the nine at the
proposal's review, the warnings and when they are said, the keys published
only at a weight above 0, and an assembly's look no longer reaching a
Blender part with a material, was decided by agents: an Opus agent
proposed it, another revised it, the orchestrating agent reviewed the
proposal and the implementation, changing two things at the latter (a part
declaring `optimize = False` ran Blender on every build; one unreadable
material would have failed every part of its file), and an applier wrote
these records after that review, at the reviewer's decision. Reading them,
the reviewer made the warning for several materials name the boolean
modifier's Transfer setting, measured in Blender 4.0.2 as the only one that
adds the cutter's slot. The pilot has not reviewed this record.

## After the Merge of the One Simulation Model

On 21 December 2026, at the pilot's request, the bench that holds this
decision took in the branch `unified-model` (at `6d5e467a`), the change
`unify-the-simulation-model`: every machine is published in one document
form declaring one version, 17, read off no content, and the viewer reads
that version alone. Both lines had taken document version 17 and viewer
API 36. The merge has them share the two numbers: a coat and a sheen are
keys a look of the one form may carry. That is the resolution of the
orchestrating agent that made the merge, not a ruling of the pilot's, who
may give the coat and the sheen numbers of their own.

Of this record, on that line: a document declares 17 because it is of the
one form, not because a look carries a coat or a sheen; the gate read off
the content, the ladder above 16, 15 and 14, and the kinds of machine are
gone; "a document without a coat or a sheen keeps its version and its
bytes" is held against the one model's own documents, recorded at
`6d5e467a` (`tests/test_material_document.py`, `RECORDED`). What a Blender
part shows, what is read and said of its file, the kept reading, the five
parameters, the keys of a look and their order, and OpenSCAD stand as
decided. The spec text is carried in the open change's deltas (`export`:
"A look with a coat or a sheen publishes its keys") until that change is
archived. The car's copy was measured before the merge; the car is
published in the one form only once it is migrated, which is that
change's campaign.

## References

- Change records: [proposal](../../../openspec/changes/archive/2026-12-21-read-a-blend-parts-surface/proposal.md),
  [design](../../../openspec/changes/archive/2026-12-21-read-a-blend-parts-surface/design.md),
  [evidence](../../../openspec/changes/archive/2026-12-21-read-a-blend-parts-surface/evidence.md)
- Tests: `tests/test_material.py`, `tests/test_material_document.py`,
  `tests/test_material_openscad.py`, `tests/coat_project/`,
  `tests/test_blender_surface.py`, `tests/blend_fixtures.py`,
  `tests/blend_project/surfaces.py`, `tests/test_blender_node.py`,
  `tests/test_leaf_contract_reach.py`
