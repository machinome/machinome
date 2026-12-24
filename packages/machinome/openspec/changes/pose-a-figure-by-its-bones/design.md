## Context

The need is in the proposal's "Why". Everything below was read on the bench `machinome/WTs/figures` at `06979b1d`. Paths are relative to `packages/machinome/machinome/` unless they name a package.

**The facts the decisions rest on**

- **Motion.** A `rotate` goes through `_place_operation` (`node/base.py`, near 335), which reads the current phase, inserts the operation after the motion already applied (`_insert_motion`) and registers the node in `assembly._animated_nodes`. The next `simulate()` drops them by tag: `_sweep` (`node/assembly.py` 15-36) reads nothing of a node but its `operations`. Every enumeration runs sweep, rest, `_link_children`, `simulate()` (`_run_phase`, `node/assembly.py` 88-107).
- **Linking.** `materialize` (`node/internal.py`), `_run_phase`, `_rest_children` (`node/assembly.py` 246) and the serializer all call the parent's `_link_children` (`node/base.py` 1351) before they read a child.
- **One document form.** `DOCUMENT_VERSION = 17` (`core/serializer.py` 44). The active change `unify-the-simulation-model` says every document is of one form, whose version "SHALL NOT be derived from the tree's content", that a change of the tree's shape "MUST bump `version`", and that a consumer reads that version alone (its `specs/export/spec.md`, "Manifest contract"). 17 has never been released: 0.9.0 reads 1 to 13.
- **Expressions.** `_collect_slots` (`core/serializer.py` 250) gathers what the shared `bindings` table rewrites: colours chosen by state, `operations`, flexible `params`. `_position_reads` (`simulation/executor.py` 4732) asks which input places which part from the same serialization, over a tree that may never have been built.
- **Model files.** Three producers map artifacts to document paths: the build (`core/builder.py`, `_write_viewer_snapshot_with_inventory`), the export (`core/export.py` 226, `_write_export`) and the browser capture (`packages/machinome-viewer/machinome/viewer/web/stage.py` 27-110). The development server serves any file inside the build directory (`web/server.py` 144).
- **Kinds.** `rigid` and `flexible` are read in the places Decision 7 lists.
- **The Blender node.** One run reads every mesh object that renders (`worker.py` 219-278); the reading is kept for the process (`_readings`); the node publishes `<basepath>.surface.json` and its STL. Its declared contract with the core is held by `tests/test_leaf_contract_reach.py`: imports from declared modules, each exception with a reason, and no private member of a base.

**Measured.** The coordinating agent verified on Blender 4.0.2 that `to_mesh(preserve_all_data_layers=True, depsgraph=...)` keeps the weights through a Subdivision, that a body bent outside Blender agrees with Blender's to 1.3e-7, and that ten pieces cut by the rule of Decision 8 close. `evidence/modifier_order.py` (this change, same Blender, a tube 600 mm long and 60 mm in radius) adds what the order of the modifiers and Preserve Volume do:

| Modifiers | Turn | Largest distance from Blender's vertex |
|---|---|---|
| Subdivision, Armature | 70° | 0.00016 mm |
| Armature | 70° | 0.0001 mm |
| Armature, Subdivision | 30° | 4.9 mm |
| Armature, Subdivision | 70° | 10.8 mm |
| Armature with Preserve Volume | 30° | 2.0 mm |
| Armature with Preserve Volume | 70° | 10.9 mm |

## Goals / Non-Goals

**Goals:** the two ratified names; a body that stands where Blender would put it; the same vertices in Python and in the browser; one copy of a body's geometry however many people wear it; no change for a model without a figure but the version number.

**Non-Goals:** animations or poses from the file, inverse kinematics, moving or scaling bones, a bone's own axes, rigid parts carried by a bone, other node types in a figure, joints with ranges, and the mill's own move to figures.

## Decisions

### 1. A figure is an assembly inside, in a core module of its own

A new module `node/figure.py`, internal and undocumented, holds what the core must recognise by type: `Figure`, a subclass of `AssemblyNode`; `FigureBone`, the declaration; and the functions of Decisions 4 to 8. `machinome.node.blender` defines `FigureNode(Figure)` and `Bone(FigureBone)` with their docstrings, and tells the module, in one call beside the class, that a `FigureNode` holds `BlenderNode` parts. `NODE_TYPES['blender']` (`node/supported.py` 53) gains both names, so their address and their absent-package message work as `BlenderNode`'s do.

A figure being an assembly, every walker, `omit()`, ports, layers, inherited colour, naming and `manager/test.py`'s checkpoints work as they are. No public attribute is added to it or to the node base: what the module keeps on an instance begins with an underscore. The Blender package's imports from `node/figure.py` are listed in `ALLOWED` with their reason.

*Refused:* everything in the Blender package: the serializer, the builder and the metaclass would have to recognise a class by its name, which ADR-166 forbids. A new extension point of the leaf contract: a developer-facing interface nobody asked for.

### 2. A bone is collected by its type, and refused at the class statement

`NodeMeta` gathers `FigureBone` declarations as `_collect_app` (`node/declarative.py` 1191) gathers an `App`: by the class's method resolution order, a plain mixin's included, keeping a private table on the class. It raises `TypeError` for a bone in a class that is not a figure, one assigned outside a class body, and one name under two attributes. The refusal is the metaclass's and not `__set_name__`'s, because Python 3.11 wraps what `__set_name__` raises in a `RuntimeError`.

Reading the attribute on an instance gives that figure's own bone, made once and kept: it has `rotate`, `mesh` and its `operations`. Reading it on the class gives the declaration.

Whether the armature has the bone is known only when the file has been read, so a wrong name is refused where the file is first needed: at the build, at `bone.mesh`, at a posed mesh. Turning a bone, and compiling the machine on a tree that was never built, need no file and no Blender.

### 3. A turn is a part's rotation whose holder is the bone

`bone.rotate(angle, axis)` checks that the phase is `SIMULATE` and that the assembly running is the bone's own figure, then calls `_place_operation(bone, Rotation(angle, axis, figure))` and returns the bone, as a part's returns the part. The figure is given so that it resolves the angle's number (`_as_number`, `node/operations.py`). The sweep, the order of several calls, symbolic angles and the serialized form `["r", angle, axis]` are therefore a part's, by the same code. The executor poses a machine by running the tree again over the bound bank (`simulation/executor.py` 2800), so a turn is evaluated exactly when a part's is.

With `h` the bone's head and `R` its turns composed as a part's operations are, first call innermost:

    G(bone) = G(parent) · T(h) · R · T(−h)        G(no parent) = identity

in the figure's frame, in millimetres. The heads are the heads at rest, so no roll and no rest matrix is needed.

*Refused:* turning a bone from a parent's `simulate()`. A part may be turned from there, but a figure's bones are its own, and two writers would compose in an order neither sees. The refusal says to give the figure a port.

### 4. The figure takes its parts when it links them

`Figure._link_children` adopts each child before any walker reads it. It refuses, by name, a child that is not of the registered part class, and a part with a declared marking or an `adjust` hook (a hook may change the vertices the weights belong to; a marking is lifted from a rigid surface). On the part's instance it sets `rigid = False`. The class is untouched, so the same class elsewhere is the rigid part it was.

`BlenderNode` then branches on its own `self.rigid`, a declared member, in `materialize`, `present` and `base_mesh`, and in nothing else. Its rigid path is the present code, line for line.

*Refused:* `flexible = True`. `model.py` 336-342 and `production/profile.py` 1093-1097 would then count it as a piece that owes an owner. A second class for parts of a figure: the pilot's rule is that `BlenderNode` gets no new setting and that its place decides.

### 5. One run of Blender reads both, the rest position last

The worker does what it does today, first and unchanged. Then, for the mesh objects it has read that have an Armature modifier, it sets each armature's `pose_position` to `REST` in memory, evaluates again, and writes for each object: its world matrix, vertices and triangles; for each vertex its weights by bone; for each triangle's corners the normals Blender lights them by (`calc_normals_split` and the loop triangles' `split_normals` on 4.0, the mesh's corner normals from 4.1 on, whose reading order is asserted by a test); the armature's name, world matrix and bones (`name`, parent, `head_local`, Deform, segments, Envelope Multiply), parents first; and the settings of its modifiers that Decision 6 judges. The file is never saved. Because the present arrays and records are written before the armature is touched, a rigid part's artifact cannot change. A failure in this second reading is recorded for its object and fails only a figure that uses it.

Reading always, rather than when a figure asks, keeps the present rule that the stale parts of a file share one run. A file with no Armature modifier takes today's path and nothing more.

Units, placement and winding use `_millimetres_per_unit` and `_placed` as they are, for the mesh and for the heads, each with its own object's matrix; a normal takes the inverse transpose of that matrix, is made a unit vector again, and is turned with the winding when the matrix mirrors. The mesh is judged by the present gate, `require_watertight` included (Decision 9 says when).

### 6. A file that Blender bends otherwise is refused

The figure bends by one rule: the weighted mean of the bones' motions, the weights the file's, the four largest, normalised to one. A bone's Deform switch decides whether its group counts, as in Blender. The worker applies no rule; the node refuses, naming the object and the setting:

- **A modifier shown in the viewport after the Armature.** Blender computes it on the posed mesh, the figure has only the mesh at rest: 10.8 mm apart in the table above. Moving the Armature last is one drag in Blender, and the file then shows what the machine shows.
- **Preserve Volume, Multi Modifier, the modifier's own Vertex Group, Vertex Groups off, several Armature modifiers, a bone in segments, Envelope Multiply.** Each is another arithmetic.
- **A vertex no bone moves.** Blender leaves it standing while the body leaves.

The settings that shape a pose and not the bending, such as constraints, limits and inheritance, are not read, since the pose is not.

*Refused:* accepting these files with a warning. The error reaches a centimetre on a tube 120 mm thick, and the promise "the posed body is Blender's" would hold only for some files. *Known cost:* an author whose file has a Subdivision after the Armature, or Preserve Volume on, must change the file.

### 7. What each reader of `rigid` and `flexible` does with a figure's part

| Reader | With a part of a figure |
|---|---|
| `model.py` 336 (kinds) | not a rigid piece and not a flexible one, so `assembly`; nothing in `production/profile.py` asks it for an owner; no change |
| `node/base.py` 212 `_topmost_rigid_nodes`, read by `assertNoSolidInterference`, `assertNoDisconnectedSolids`, `assertAssemblySupported` | yields nothing below a figure; no change |
| `test.py` 2678 `_leaves`, read by `assertNoPairwiseIntersections` | walks every leaf: must stop at a figure |
| `test.py` 498 `_fast_geometry` | reads `stl_file` of anything not flexible: must take a part that is not rigid by its evaluated mesh, or a rigid STL an earlier build left at the same name would be measured |
| `node/fusion.py` 65 | refuses a child that is not rigid; no change |
| `core/builder.py` 864 currency, 898 sweep | needs Decision 9's file: its currency, and the reference that spares it |
| `core/serializer.py` 597 | publishes `skin` in place of `model` and `piece` |
| `node/base.py` `generate_stl`, `stl`, `import_optimized` | "Non rigid node, no STL to generate"; the refusal of `stl`; the presentation of Decision 10; no change |
| `node/leaf.py` 117 | a part that is not rigid is prepared on every build, and its artifact's currency decides; no change |
| `node/declarative.py` 1432 | judges the class, which may carry a marking for its rigid use; the figure refuses it (Decision 4) |
| OpenSCAD `leaf.py`, `writer.py`; molejo | never meet one |

### 8. `bone.mesh` cuts the posed body by its largest weight

For each triangle of each present part the weights of its three vertices are summed by bone, and the largest sum owns it, the earlier bone on a tie. A piece is the owned triangles; each rim, followed edge to edge, is closed with a fan to its mean point, wound against the triangles beside it; the pieces of all parts are joined into one mesh and carried to the world by the figure's own chain, a part's own operations first. It is refused if it holds no triangle, and by the name of the part if a piece does not close.

The posed vertices are computed once per state of the figure and kept until a bone moves, so asking twenty bones costs one bending. `part.mesh` is the posed part through `base_mesh`, the one seam every framed view uses (`node/base.py` 1415).

### 9. One file for each object, and the document names it

**The artifact.** `<build directory of the .blend>/<stem>-<digest of blend_object>.skin`, little-endian throughout. The writer is Python's and the reader the viewer's, so its bytes are fixed here:

| Bytes | Content |
|---|---|
| 4 | `MSKN` |
| 4 | the format number, uint32, 1 |
| 4 | the length H of the header, uint32 |
| H | the header, JSON in UTF-8, filled with spaces until 12 + H is a multiple of 4 |
| 12 V | each vertex at rest, 3 × float32, millimetres in the figure's frame |
| 8 V | its bones, 4 × uint16, positions in the header's list; an unused place holds 0 |
| 16 V | its weights, 4 × float32, summing to 1; an unused place holds 0 |
| 4 C | for each drawn corner, its vertex, uint32 |
| 12 C | for each drawn corner, its normal at rest, 3 × float32, a unit vector |
| 12 T | the triangles, 3 × uint32, positions among the drawn corners |

The header is `{"object", "armature", "bones": [{"name", "head": [x, y, z], "parent"?: index}, …], "open_edges", "vertices": V, "corners": C, "triangles": T}`, every bone after its parent. Each pair of a vertex and a normal is one drawn corner: a smooth body has one a vertex, a flat box four a face. Python closes, cuts and measures the mesh over its vertices, so a sharp edge opens nothing. Its name and its record hold the file and the declared object only. Its source is the `.blend` alone, stamped and recorded by the present `_atomic_write_bytes` and `_up_to_date(path, sources)`, as a marking's is (`node/base.py` 1623-1657), with a producer recipe of its own and never the class's. The class's `source_recipe` does not change, so no built part goes stale. Two classes over one object may differ in `require_watertight`, so each part judges the open edges the header gives on every build, and not only the build that wrote the file.

The figure reads the headers of its parts' files and refuses two files or two armatures (`figures` spec); the builder asks their currency beside the rigid parts' and spares what a `skin` names.

*Refused:* one file per part, as an STL is: ten people in ten colours would hold ten copies of a body. glTF: a second loader and a scene format for four arrays. The weights in the document: a body has thousands of vertices, each with eight numbers.

*Why the normals are in the file:* a rigid part is drawn flat, facet by facet, from its STL. At that shading the mill's body of 5,400 triangles shows its facets, and the file the maker looked at in Blender does not. Averaging in the viewer would smooth what the file keeps sharp and would weigh the facets otherwise than Blender does.

**The document.** A figure's entry is an assembly's with

    "bones": [{"name", "head": [x, y, z], "parent"?: index, "turns"?: [["r", angle, axis], …]}, …]

in the order of the file's header, and its part's entry has `"skin": {"model": path, "mtime": …}`, the file's own time, as a marking's. The word is `skin` and not `bent`, which the framework uses for bent sheets and bent tubes.

- `_collect_slots` takes the turns' angles, so they share `bindings`.
- `_position_reads` reads the turns, the figure being the part that reads the input. On a tree never built it gets the declared bones and their turns, without heads: the mapper of skin paths is an optional argument of `serialize_node`, as `marking_path` is, and without it no file is opened.
- The build, the export and the capture stage each map and, where they copy, copy the skin paths as they do markings', once per path.
- `core/one_layer.py`: a `skin` makes an entry a part (`_is_part`, 42), and `_joined` (96) carries `bones`.

**The version** is 18 for every document, and the viewer's API 38. The one form allows nothing else: a document without a figure cannot keep 17, and a figure under 17 would be drawn without its body by a viewer that reads 17. *Cost:* every committed export and pinned document is made again, and every project exports again. No release has carried 17, so no published document is lost.

The requirements that name 17 are deltas of `unify-the-simulation-model`, still being worked. This change is archived after it. Copying their text into this change now would put back older words if they are edited meanwhile, so they are restated in the archiving step, in the list of task 9.3. Until then the requirement "The document's one form is version 18" of `figures` states the number.

### 10. Pictures and films

`present()` of a figure's part publishes the posed mesh as `<basepath>-<digest of the pose>.stl` and imports it, as `FlexibleNode.present` does its snapshot; the next build removes it by the present sweep. The browser capture stages the document of one instant, whose turns are then numbers.

The movie serves the stage the files a manifest names under `model` and `markings[].model`, and no other (`packages/machinome-movie/machinome/movie/js/src/export.mjs` 20): a figure's film would fail on its body. The companion `serve-a-figures-parts` adds `skin.model`. The studio reads `pieces` and passes `viewer.json` through: only its API skill changes.

### 11. The fixture is written by Blender, and the parity fixture is an export

`tests/blend_fixtures.py` writes `figure.blend`, git-ignored, once per session, because the repository commits no `.blend` (its docstring; ADR-054). Three bones: `hip`, `chest` on it, `arm.L` on `chest` and not touching it. The armature object stands off the origin, turned and scaled by one factor, and holds a saved pose and an action. `Body`: a closed tube shaded smooth, Subdivision then Armature, weights shared at both joints. `Shirt`: a closed mirrored object shaded flat. One object for each refusal. The generator also turns the pose bones as the tests will and writes `figure_posed.json`, Blender's own vertices.

What the browser must agree with is a committed export, `packages/machinome-viewer/tests/fixtures/figure/`, with a receipt and `posed.json`: the vertices Python computes at three states. It needs no Blender to be tested against.

## Risks / Trade-offs

- **A file's usual settings are refused** (Decision 6) → each message names the one change to make in Blender, and the manual says it first.
- **Every project's document must be exported again** (Decision 9) → the refusal by name exists; `unify-the-simulation-model` asks the same of them, so one export serves both if this lands first.
- **Editing the wrapper module runs Blender once,** though the skin is current: the kept surface is still the class's artifact → today's cost of any `BlenderNode`; not made worse.
- **A bone's motion ignores Blender's inheritance switches** → attached bones always follow, as ratified; a proof against Blender uses the default switches.
- **More than four bones on a vertex** → the four largest are kept and the rest shared among them; Blender uses all.
- **A person is measured by a test in triangles,** by the mesh engine → as any `BlenderNode` part is.

## Migration Plan

One framework ADR (the next free number, 212 when this was written), one viewer ADR. The change is merged with its two companions, never without them: an exporter at 18 and a viewer at 17 refuse each other. Undoing it is reverting the three together.

## Open Questions

None.
