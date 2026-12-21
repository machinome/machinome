## Context

**The need** is in the proposal's "Why". The scope is the one the pilot accepted on 21 December 2026, recorded in `workflow/ongoing/materials.md`, "The scope drawn for him". This design works it out against the code on the bench at `2f426ae3` (`main` when written) and against Blender 4.0.2, the `blender` on this machine's `PATH`.

**The car, read on 21 December 2026 at its head `1fb509f`**, read only. `git -C projects/engines-reconstruction status --short` was the same before and after every probe that opened its files.

- `simulation/body/skins.py` 13-27: `Panel(BlenderNode)`, whose `__init__(self, key, *, left=None, rear=None, color=PAINT, name=None)` writes `self.color = color` when `color` is not None, before `super().__init__`. `BlenderNode` is subclassed nowhere else in the catalogue (a search of `projects/` skipping worktrees, builds and environments finds `skins.py` alone).
- The one `Panel` made with `color=None` is `Diffuser("cabin/dome", color=None)` (`interior/furnishings.py` 90), whose class has its own `color` property, `color_when(self.live.value > 0.5, on="#ffe684", off="#b4b1a4")` (79-84).
- The master `coachwork/pobeda-body.blend`, read by `evidence/car_inputs.py` and `evidence/car_outputs.py`: 15 materials, 12 a Principled BSDF on the Surface output of their one material output (target `ALL`, active), no reroute, nothing muted, no input linked; 3 (`Machinome`, `Outgoing body`, `Return`) with no node tree. Against a Principled BSDF that Blender 4.0.2 makes fresh, the twelve set only `Base Color`, `Metallic`, `Roughness`, `Transmission Weight` and `Coat Weight` away from the default; every node's `distribution` is `MULTI_GGX` and its `subsurface_method` `RANDOM_WALK`, Blender's defaults. Each of the 227 objects that render has, as Blender evaluates it, exactly one material slot, holding a material (`evidence/car_slots.py` → `car_slots.json`, run by the reviser on 21 December 2026 at the same head, 9.3 s from outside; `git status --short` of the repository the same six lines before and after).

**What exists**, read on the bench at `2f426ae3`:

- **The look** (`machinome/material.py`). `_Look(base_color, metallic, roughness, transmission_weight, written=None)` (376-391), whose `plain` (387-391) is metallic 0.1, roughness 0.6 and transmission 0. `_look_over(surface, material, written)` (438-451) gives the material's four alone, the surface's alone, or the surface over the material with the finish the surface's. `_look(node, colour)` (535-559) reads the class's `_declared_material`, the class's `_declared_surface` when it is declared under another name than `color` (`_declared_elsewhere`, 470-476), and otherwise `node.color` through `_surface_of` (500-523). `_published_side` (562-567) writes a plain look as its string and every other as exactly four keys. `_described_colour` (598-619) gives OpenSCAD a look's colour and alpha, and keeps `_ColorChoice.rgb()`'s text when both sides of a choice are plain. `_to_srgb` (407-410) is the IEC 61966-2-1 curve, rounded to eight bits and clamped.
- **The two readers of a node's look** are the serializer (`_serialize_color`, `core/serializer.py` 1183-1196) and `_colorize` (`node/base.py` 1088-1098), both through `_node_look` (`node/base.py` 511-523). `document_version` (`core/serializer.py` 669-670) returns `LOOK_DOCUMENT_VERSION = 16` first when `_publishes_a_look` (554-563) finds a look object, alone or as a side.
- **A node type that supplies its own colour.** The STEP node reads the colour of its product through a `color` property with a setter (`machinome-node-step/.../step.py` 534-555): the setter keeps any non-None assignment as `_declared_color`, the getter returns it, or else reads the file. ADR-210 kept this working on purpose:
  - the node base's `__setattr__` (`node/base.py` 596-612) acts for `color` and then defers to `object.__setattr__`, so the property's setter is reached;
  - `_collect_materials` (`node/declarative.py` 1247-1317) does not refuse a declared surface beside a `color` whose holder is a framework class (`_framework_class`, 1209-1211, by its module), and the declared surface replaces it (`_declared_elsewhere`);
  - `_refuse_held` (`material.py` 454-467) does not refuse a surface held on the instance when it is the node's own `color`;
  - `_warn_getter` (348-369) does not warn a getter in a framework module.
- **The Blender node** (`packages/machinome-node-blender/machinome/node/blender/`).
  - `materialize` (`__init__.py` 248-254) publishes the STL through `publish_artifact`, Blender running inside the write.
  - `_evaluated` (279-326) takes the file's reading from `_readings`, the process's cache keyed on an observation of the file, or runs Blender once (`_read`, 328-392) and keeps it; it selects and judges the node's object.
  - The worker (`worker.py`) reads each mesh object that renders, and the requested one, into raw arrays and `result.json`, and applies no rule: "every refusal [is] the node's".
- **Currency of a second artifact.** `publish_artifact` (`node/leaf.py` 154-186) stamps and records any path beginning with the node's `basepath`, and does nothing when the path is already current. A build's sweep spares what `kept_artifacts()` declares (`core/builder.py` 930-942). `LeafNode._prepare_can_be_skipped` (`node/leaf.py` 131-138) looks at the STL and BREP only, and `LeafNode.present` (140-152) calls `materialize` only when the STL is not current. The `leaf-contract` baseline says a mesh leaf's kept artifacts do not decide when it is prepared, and pins that an OpenSCAD-family leaf whose kept `.scad` is missing is still skipped ("A leaf keeping nothing is skipped as before"). Only `BrepLeafNode` (`node/brep_leaf.py` 91-104) extends the skip to its kept artifacts. The same baseline says a subclass "SHALL NOT override ... any member whose name begins with an underscore".
- **`source_recipe`, a declared member of `LeafNode`** (`node/leaf.py` 49-51; `leaf-contract`, "what decides the node's artifacts beyond its tracked files, as a string ... changing the recipe alone makes those artifacts stale"). Read in the core only by `_declared_recipe` (`node/base.py` 1172-1180), which `_tracked_digest` (1140-1146), `_tracked_previous_digest` (1148-1154) and `_tracked_fingerprint` (1165-1170) fold in through `_with_recipe` (50-61). The FreeCAD node type declares one (`machinome-node-freecad/.../adapter.py` 120-125). **It moves no artifact name**, read and run:
  - `basepath` is the build directory joined with the source file's stem and `uniq_id` (`node/base.py` 731-753), and `stl_file` and `local_stl` derive from it; `uniq_id` is `_build_uniq_id(type(self), args, values, origin=...)` (729, 458-489), the SHA-256 of `_canonical_serialization` of the class, its arguments and the external origin (426-456). None of them reads `source_recipe`.
  - `evidence/recipe_names.py` → `recipe_names.json`: `Wing` of `tests/blend_project/parts.py` constructed without and then with a recipe on `BlenderNode`, and serialized with the builder's model reference. `uniq_id`, `basepath`, `stl_file`, `local_stl` and the document's `model` are equal; `source_digest` and `source_fingerprint` differ.
- **A serialization made without a build references the meshes as they lie on disk.** `serialize_node` (`core/serializer.py` 1242-1244) publishes `model_path(node)` for a rigid node and asks no currency question; the builder's `model_path` is `os.path.relpath(stl_file, build_dir)` (`core/builder.py` 800-808), the export's `_model_path` is `stl_file` under `models/` (`core/export.py` 268-271, 454-457), and the evidence scripts and `tools/` pass `lambda rigid: rigid.name`. Whatever STL the last build left at that path, current or stale, is the mesh such a document shows. A look is asked for once per node per serialization: `serialize_node` calls `_serialize_color` once (1227), which calls `_node_look` once (1183-1196), and `document_version` and the walks after it read the published document, not the node (`_publishes_a_look` 554-563, `_tree_expressions` 611, `_has_color_choice` 744, `_collect_slots` 777).
- **How the node packages reach the core today.**
  - `ScadLeafNode` overrides the node base's private `_current_artifact_presentation` (`machinome-node-openscad/.../leaf.py` 48-53), and its writer imports the private `_seconds` from `machinome.node.base` (`writer.py` 30).
  - `tests/test_leaf_contract_reach.py` holds four modules that left the core (`cadquery`, `build123d`, `step`, `molejo`) to no private reach and to the core modules the contract declares (`DECLARED_MODULES`, with each exception and its reason in `ALLOWED`). It does not read the STL, OpenSCAD or Blender node modules. The Blender module today imports only `machinome.node.leaf`, `machinome.node.sources` and `machinome.source_generation` (`__init__.py` 49-52), all declared, and reads no private member of a base.
  - `tests/test_no_class_name_recognition.py` (ADR-166) forbids the core to compare a class name with a string; recognising a framework class by its module, as `_framework_class` does, is not that.
- **Every path that asks for a look prepares the node first, or builds nothing.**
  - The builder prepares the whole tree (`core/builder.py` 420-427) before it publishes (`_write_viewer_snapshot`).
  - `export_node` builds every STL before it serializes (`core/export.py` 139-145).
  - The web snapshot runs `build_stls` (`machinome-viewer/.../web/__init__.py` 73-79) and the OpenSCAD one `assemble()` (`machinome-viewer-openscad/.../__init__.py` 97-103).
  - `machinome test` prepares (`manager/test.py` 292).
  - `machinome develop` and the studio run the builder; a saved `.blend` is a tracked source, so the watcher starts a new builder.

  A serialization made without a build (the evidence scripts of the last cycle, `tools/`) prepares nothing, and publishes the meshes as the last build left them.

## Goals / Non-Goals

**Goals:**

- The five ratified parameters, and a look that carries them.
- Version 17 for a document that publishes a coat or a sheen, and every other document unmoved.
- A `BlenderNode` part showing its object's surface with nothing written, read in the run of Blender that reads its mesh and kept beside it.
- A rule for what a file holds and a part cannot show, said in the node's voice and refusing nothing.
- Python written on the part taking the file's place.
- No new public word, no core recognition of a node type, and no reach of the node type into a private member of the core.

**Non-goals**, each out of the accepted scope:

- textures, node graphs, the Volume and Displacement sockets;
- an object whose material slots hold several materials;
- the emission, alpha, IOR, specular, anisotropy, subsurface, and the coat's IOR and tint;
- a coat or a sheen on a `Material`;
- the Principled BSDF's `distribution` and `subsurface_method`, which are node settings, not inputs;
- reading materials from a STEP or 3MF file;
- the car's own migration, in its own repository.

## Decisions

### 1. The file's surface enters the look as the node's own `color`, as the STEP node's file colour does

`BlenderNode` gains a `color` property with a setter, the STEP node's shape exactly:

- **The setter** keeps a non-None value as the private `_declared_color`. A `None` written on the instance (the framework's own initialisation, or a subclass's `self.color = None`) is no declaration and is ignored.
- **The getter** returns `_declared_color` when one was assigned. Otherwise it returns the surface kept for the part (Decision 2) when the kept file exists and holds one, and `None` otherwise. Before the node base's `__init__` has set the node's `basepath` and `files` (the car's `Panel` assigns its colour before calling it), it returns the assigned colour or `None` and reads nothing.

Every rule the pilot's first ruling and the agent's reading need then holds by the code that exists, with no change to the core's declaration or look:

- **Nothing written:** the part's look is the file's surface, over a declared `Material` if any (`_look_over`).
- **A colour written:** a `color` written in a subclass body, a string or a `SurfaceMaterial` or `None`, shadows the property. A `color` property in a subclass, with `when` or not, shadows it too. An assignment `self.color = …` is kept by the setter and returned first. Each takes the file's place. A colour string assigned still warns once at its line (`__setattr__`); the getter, in a framework module, adds no warning.
- **A surface declared** under another name: `_collect_materials` accepts it beside the framework's property, and `_look` takes it instead of `color` (`_declared_elsewhere`).
- **A `Material` declared:** it lies beneath whichever surface the part shows, by `_look_over`. The file's glass (transmission 0.91) over a declared opaque material lets nothing through. With no material declared, the file's glass keeps its own transmission.
- **An assembly's look** no longer reaches a Blender part whose object has a material, since the part now has a look of its own. This is what a STEP part's file colour already does.

**Kept off the instance.** The surface is not cached on the instance: `_refuse_held` refuses a `SurfaceMaterial` held on the instance under a name other than `color`, unless it is the node's present `color`, and an assigned colour would make a cached file surface no longer that. It is cached in the module, keyed on the kept file (Decision 2).

*Considered:*

- **A private hook the core's `_look` consults**, such as `getattr(node, '_file_surface', None)` ranked below `color`. Rejected: the core would gain an internal protocol whose rank among `color`, `_declared_surface` and inheritance it must restate, and the STEP node's route already gives every one of those rules.
- **A public member of the leaf contract**, such as a `file_surface()` a leaf implements. Rejected: a new public word, which the ruling does not ratify.
- **Writing the surface into the class.** Rejected: the car's panels are one class whose instances name different objects, so a class cannot hold an instance's material.

*Fails without it:* `tests/test_blender_surface.py`:

- a part declaring nothing shows its object's surface;
- a body `color`, an assigned `color`, a `color` property with `when`, and a declared surface each take its place;
- a body `color = None` shows no surface;
- an instance `self.color = None` still shows the file's;
- a declared `Material` lies beneath: the file's glass over an opaque material is opaque, and alone it is see-through;
- an assembly's surface does not reach a Blender part whose object has a material, and does reach one whose object has none;
- `_collect_materials` accepts a declared surface on a `BlenderNode` subclass;
- `_refuse_held` refuses nothing on a part showing its file's surface.

### 2. What was read is kept beside the mesh, published before it, and read whenever it is there

The node type keeps what it read through declared members of the leaf contract only: `source_recipe`, `materialize`, `publish_artifact`, `basepath` and `kept_artifacts()` (Decision 9).

**The kept file.** `<basepath>.surface.json`, the node's own artifact beside its STL. Its content is `json.dumps(…, sort_keys=True)` of:

- `object`: the selected object's Blender name;
- `surface`: `null`, or the read surface's ten fields by their `SurfaceMaterial` names (`name`, `base_color`, `metallic`, `roughness`, `transmission_weight`, `coat_weight`, `coat_roughness`, `sheen_weight`, `sheen_roughness`, `sheen_tint`);
- `reports`: what the build says of the reading (Decision 4), each without the node's name, object and file, which are prefixed when it is said.

It is written whether or not a surface was read, so a part with no material keeps one too.

**Published before the STL, in `materialize`.** `materialize` publishes first the kept file through `publish_artifact`, then the STL through `publish_artifact`, each written only when it is not current. The first of the two that is written takes the file's reading once (`_evaluated`, Blender running when the process holds no reading of the file as it is), makes the mesh (placed, scaled, `adjust`ed, admitted by the watertight gate) and judges the surface (Decision 3); the second uses the same. So:

- a part prepared with both artifacts current reads nothing and runs no Blender. `optimize = False`, a declared member, prepares a part on every build, and the `blend-import` baseline has Blender found "when and only when an artifact is produced". The implementation first took the reading before asking either artifact, which ran Blender on every build of such a part; the review made it lazy, with a test;

- a refusal (a file Blender cannot read, an object the selection refuses, a mesh the gate refuses, an `adjust` that raises) publishes neither;
- a current STL always has beside it the surface of the same reading;
- a preparation that dies between the two writes leaves the STL stale, so the next build prepares the part again and writes both.

**Kept by declaration.** `BlenderNode.kept_artifacts()` returns that one path, so the sweep keeps it while the part is in the published tree, and sweeps it with its record when the part leaves.

**Preparation is the mesh leaf's own: the STL decides.** `BlenderNode` overrides no private member of the core. It is prepared when its STL is not current, by `LeafNode`'s rule, and its kept file is written then. This is the contract's rule for mesh leaves ("a mesh leaf's kept artifacts do not decide when it is prepared"), and its consequence is stated, not worked around: **a kept file lost alone**, with its STL current, is not written again until the part is next stale, and the part shows no file surface meanwhile (its Python colour, an inherited look, or none). Nothing deletes a kept file but the sweep, which deletes it only with its STL.

**The recipe.** `BlenderNode` declares `source_recipe`, a class attribute naming what the node type reads of the file and in what form, for example `'machinome.node.blender: the mesh and the surface, 1'`. The core folds it into the digest and the fingerprint of both artifacts (Context, "`source_recipe`"). Read and run, it moves no artifact name (`evidence/recipe_names.json`). Its consequences:

- **A Blender part built before this change** has an STL recorded without the recipe, which is therefore not current. Its next build prepares it once: Blender reads the file once for all the stale parts of it, the kept file is written, and the STL is written again.
  - The STL's bytes are the same when Blender gives the same mesh, which one thread makes it do (ADR-207). `publish_artifact` stamps it with the node's `mtime_ns`, the latest of its tracked sources, which have not changed, so its stamp does not move; it is a new file put in place by rename, with a new record carrying the recipe.
  - Nothing built from it is rebuilt. The document's `model` is the STL's path and its `mtime` the node's (`core/serializer.py` 1228, 1243), both unchanged; its piece id is the digest of the STL's bytes (`core/pieces.py` 291-310), unchanged with them. A `FusionNode` over a Blender part folds only its own recipe (None) into its digest, and its recipe for the fused STL is its children's `geometry_recipe` (`node/fusion.py` 37-48, `node/base.py` 1695-1697), which names their class and not their `source_recipe`.
  - **On a machine with no `blender` on `PATH`** such a part fails with the node's existing `RuntimeError` naming `blender` and `PATH`, as any stale Blender part does, until Blender is installed or the part is built where it is. This follows the `blend-import` rule that Blender is found "when and only when an artifact is produced".
- **A later change to what the node type reads** changes the recipe's text, and every Blender part is read again once.
- **The limit.** `source_recipe` is a class attribute. A project subclass that declares its own `source_recipe` replaces the node type's, and its parts built before this change keep their STL current and show no file surface until they are next stale. No project of the catalogue declares one (a search of `projects/` finds none on a `BlenderNode` subclass).

**Read whenever it is there.** The getter reads the kept file when it exists, and asks no currency question: the surface kept beside a mesh is the surface read with that mesh. This rests on what a serialization made without a build publishes (Context): references to the meshes as they lie on disk, stale or not. So:

- a part never built shows no file surface;
- asking for a part's look never starts Blender: importing, declaring, constructing and serializing without a build still need no Blender (the `blend-import` baseline);
- a part whose `.blend` or wrapper changed since its last build shows what its last build kept until it is built again, as its document shows the mesh of that build. A kept file of an earlier reading is never shown with the mesh of a newer one, since the STL is published after it.

The one window in which a kept file is newer than the STL beside it is a preparation that died between the two writes, after the mesh was made and admitted. A build never publishes it, since it prepares the part again first; only a serialization made without a build in that window would show the new surface on the old mesh.

**Cached in the process.** The file's content is cached in the module, keyed on the kept file's path, size, inode and modification time, as `_readings` is keyed on the master's. A newly published file is a new inode, and so a new entry. Its reports are said when an entry is first made (Decision 4).

**The paths, traced:**

- **Build and export:** preparation writes the kept file, then the document reads it.
- **`machinome develop`** likewise. When the `.blend` is saved, the watcher starts a new builder, the STL is stale, Blender runs once, and the new document carries the new surface, whether the mesh changed or not.
- **Snapshot:** the web viewer runs `build_stls`, the OpenSCAD viewer `assemble()`; both prepare first.
- **OpenSCAD route:** `assemble()` prepares, then `_colorize` reads the look: the file's base colour and its alpha, and nothing of its coat or sheen (Decision 5).
- **The studio** runs `machinome develop`, and its previews are snapshots.
- **`machinome test`** prepares.
- **A serialization without a build** reads whatever kept file the last build left, with the mesh it left.

*Considered:*

- **Overriding `LeafNode._prepare_can_be_skipped` to require the kept file current, and reading `_up_to_date`** (the first text of this design). Rejected: the `leaf-contract` baseline forbids a subclass to override or read a member whose name begins with an underscore, and says a mesh leaf's kept artifacts do not decide its preparation. The declared `source_recipe` gives the one rebuild this change needs.
- **Publishing the kept file after the STL.** Rejected: a preparation that died between the two would leave a current STL with no surface, or with the surface of an earlier reading, and nothing would write it again until the part was next stale.
- **Reading the kept file only when it is current.** Rejected: it needs the core's private currency question, and the kept file and the mesh beside it are of one reading whether or not either is current (save in the one window named above), which is what a serialization without a build shows of the mesh too.
- **Writing the surface in the STL's own preparation with no recipe.** Rejected: every part built before this change would show no file surface until its `.blend` or its module next changes, which nothing on screen would explain.
- **Reading the file in the getter, running Blender when nothing is kept.** Rejected: a serialization made without a build would start Blender, and the getter would publish from inside a read.
- **A public member saying "my kept artifacts decide my preparation".** Rejected: a new word.

*Fails without it:* `tests/test_blender_surface.py`:

- the kept file is written beside the STL with its content;
- a second build runs no Blender and shows the same surface;
- a part whose STL was recorded without the recipe and that has no kept file (a build made before this change, reproduced by building with `source_recipe` set to None and removing the kept file) is prepared, runs Blender once, writes its STL again with the same bytes and the same stamp, and writes the kept file;
- the same with no `blender` on `PATH` fails naming `blender`;
- the recipe moves no name: a part constructed with the node type's recipe and with `source_recipe` set to None has the same `basepath`, `stl_file` and model reference, and a different source digest and fingerprint;
- the kept file is published before the STL: an STL write made to raise after the mesh is admitted leaves the kept file written and the STL stale, and the next build writes the STL;
- a part whose mesh the watertight gate refuses publishes neither artifact;
- a kept file removed alone, with its STL current: the next build runs no Blender, writes nothing, and the part shows no file surface;
- the kept file survives the sweep while the part is in the tree, and is swept with its record when the part leaves it;
- the `.blend` saved with only its material changed makes the next build run Blender and publish the new surface;
- a part that is not built shows no file surface and starts no Blender;
- a part built, then its `.blend` saved with another colour, serialized without a build: it shows the kept surface of the build and starts no Blender.

### 3. The reading: the object's material slots, read by the worker, judged by the node

The worker reports and the node judges, as for the mesh.

**Which material: the evaluated object's material slots, never its faces.** The worker reads, for each object it reads, the evaluated object's `material_slots`, in slot order: each slot's material's name, or `null` for an empty slot, and `[]` for an object with no slot. A slot linked to the object gives the object's material, and a boolean modifier transferring its cutter's material adds its slot, since the evaluated object is the one read (`evidence/slots.json`: the object-linked slot reads `green`, `OBJECT`; the boolean's evaluated object holds `red` and `blue`). The faces' `material_index` is not read. The node's rule:

- **no slot, or only empty slots:** no material, nothing said;
- **every slot holding one and the same material:** that material;
- **anything else** (two materials; a material and an empty slot; a slot a boolean modifier added from its cutter): several, said, no surface.

**Why not the faces.** Blender draws a face with the slot its index names, and a face whose index lies past the last slot with the last slot (`evidence/slots.py` → `slots.json`, planes rendered by Cycles under emission materials: one slot and faces at index 3 render that slot's red; two slots and faces at index 5 render the second slot's green). A rule counting the materials the faces are drawn with would follow Blender's drawing exactly. But on the car's master the faces' indices are not a fact of the file:

- `evidence/stray.py` was run three times by the orchestrating agent with one command on one unchanged master (`--threads 1`, factory settings), `stray-1.json`, `stray-2.json` and `stray-3.json`. Each lists the rendered objects whose evaluated faces carry an index past their slots: 11, 4 and 10 objects, every one of them with a boolean modifier, and indices that differ from run to run (`fascia/grille` carries 6 and 13056 in the first run, 6 alone in the second, 6 and 21248 in the third; `fascia/blank` 3584 to 25600, then 32128, then 3712 to 5504).
- The proposing agent's own run (`evidence/car_stray.py` → `car_stray.json`) found 5, and the plan records 11: the same variation.
- The meshes as saved use index 0 only, so the modifiers make the stray indices on evaluation.

A rule that counts faces would read one file two ways on two builds, which this node type exists not to do (ADR-207: one thread, so the same file gives the same part). The slots are the same on every run: every one of the car's 227 rendered objects has one evaluated slot holding a material (`evidence/car_slots.json`), so the car is read the same under either rule, but an object with two slots and boolean leftovers would not be.

**The cost, stated:** an object with a second slot that no face uses is refused its surface. The build's words tell its author to remove the slot (Decision 4).

**Which output, and which link** (`evidence/outputs.py`, `evidence/outputs.json`):

- **The output** is the one Blender's real-time renderer takes, `node_tree.get_output_node('EEVEE')`: the active output among those targeting EEVEE or all renderers. A material with an EEVEE output and a Cycles output gives the EEVEE one. One with only a Cycles output gives none. The car's twelve each have one output, target `ALL`, which every renderer takes.
- **The Surface input's one link**, followed through reroutes, which Cycles draws through (`reroute` renders the BSDF's red), to the node feeding it.
- **A muted link** renders black, as nothing on the Surface output does, and **a muted Principled BSDF** renders black too. Both are "not a Principled BSDF on the Surface output".

The worker reports what feeds the Surface output: the node's `bl_idname` and its label (`Principled BSDF`, `Mix Shader`, from `bl_label`, `evidence/labels.py`), or why nothing does: no EEVEE output, the Surface unlinked, the link muted, the node muted.

**A plain value**, input by input: an input of the Principled BSDF with no link into it (`is_linked` false). A linked input is fed by a node, whatever the node, a reroute included, and its value is not read. The worker reports, for every input, its name, its type (`RGBA`, `VALUE`, `VECTOR`), whether Blender enables it (`enabled`), its value, and the label of the node feeding it, if any.

**A material without nodes** (`use_nodes` false, with or without a node tree, since Blender ignores a tree it does not use) gives its display colour (`diffuse_color`), `metallic` and `roughness`. `diffuse_color` is a linear colour (its RNA subtype is `COLOR`, not `COLOR_GAMMA`; `evidence/defaults.json`). A new material in Blender 4.0.2 has no nodes and a display roughness of 0.4, as the car's three have.

**Blender's defaults, read from a node Blender makes.** In each run the worker makes a fresh `ShaderNodeBsdfPrincipled` in a new shader node group, after reading the objects, reads each input's name, type and value, and removes the group. The file is never saved. In Blender 4.0.2 the fresh node and a new material's default node agree on every input (`evidence/defaults.json`, `differ: []`). Comparing with Blender's own node, not with a table, keeps a later Blender's added inputs and changed defaults (4.0's IOR is 1.45 where every part is drawn at 1.5) out of the rule's way. Its 28 inputs, in order:

- **the nine read:** Base Color, Metallic, Roughness, Transmission Weight, Coat Weight, Coat Roughness, Sheen Weight, Sheen Roughness and Sheen Tint;
- **fifteen not read:** IOR, Alpha, the four Subsurface inputs that are enabled, Specular IOR Level, Specular Tint, Anisotropic, Anisotropic Rotation, Coat IOR, Coat Tint, Emission Color, Emission Strength, and Subsurface IOR, which `RANDOM_WALK` disables;
- **four that are not values:** Normal, Coat Normal, Tangent, and Weight, which is disabled.

**The conversion.**

- A colour input (Base Color, Sheen Tint, the display colour) is Blender's linear RGB, its alpha dropped, each channel through the sRGB curve of IEC 61966-2-1, scaled to 0 to 255, rounded by Python's `round` and clamped to 0 to 255: the core's `_to_srgb` (`machinome/material.py` 407-410), written out again in the Blender package as a function of its own, since the package reaches nothing private in the core (Decision 9). As the plan's table was made: Baltic blue `(0.08438, 0.24620, 0.37124)` is `#5288a4`, Glass `#a3c4cc`, Return `#3c5963` (checked on the bench). A test holds the package's function to the core's result on a dense set of linear values (Decision 9).
- A number is rounded to six significant digits, `float(f'{value:.6g}')`, single precision's guaranteed digits, as `_millimetres_per_unit` reads the unit scale: Blender's 0.27000001072883606 is 0.27, and its coat roughness 0.029999999329447746 is 0.03, `SurfaceMaterial`'s default.

*Considered for the conversion:* **Blender's own `mathutils.Color.from_scene_linear_to_srgb`**, run in the worker. Rejected: measured by the orchestrating agent in Blender 4.0.2 (`evidence/srgb.py` → `srgb.json`), it differs from the IEC curve by one level at 25 of 1001 grid values from 0 to 1 (linear 0.5 gives `0xbb` where the curve, and the plan's table, give `0xbc`), so the colours a file gives and the colours the core mixes would disagree.

**The name** of the surface is the material's Blender name, `material.name`, exactly.

**The judgement**, on the node's selected object, in this order, the first of steps 1 to 7 that applies deciding:

1. **No material:** no slot, or only empty slots. No surface, nothing said.
2. **Several materials:** the slots hold more than one material, an empty slot beside a material counting as one. No surface, said.
3. **No nodes:** the display colour, metallic and roughness; the other parameters at their defaults.
4. **Not a Principled BSDF on the EEVEE Surface output**, or one muted, or a muted link. No surface, said.
5. **One of the nine inputs missing**, by name and type (`RGBA` for the two colours, `VALUE` for the seven numbers). No surface, said, naming the inputs and the Blender version the run reports.
6. **One of the nine inputs fed by a node.** No surface, said, naming those inputs and the nodes feeding them: a fed Base Color has no plain value to read.
7. **The nine read** into a `SurfaceMaterial`. A value its constructor refuses gives no surface, said with the refusal's text. Blender's sliders stop at 1, but Python can set more: Blender 4.0.2 kept a Coat Weight of 1.5 written through Python, and clamped a negative colour channel to 0 while keeping 2.0 (`evidence/bright.py`, run inline: `[2.0, 0.5, 0.0, 1.0] 1.5`). A factor above 1 is not clamped here, since how Blender draws it is not measured; it is said and not read, so no build is refused. A colour channel above 1 is clamped by the curve, as the plan's table was made.
8. **The surface is read**, and what it does not carry is named, each enabled input outside the nine in the node's input order, a disabled input never, since Blender does not use it:
   - an input outside the nine fed by a node (the Normal through a Bump, say) is named with the node feeding it, its value not read;
   - an unlinked input outside the nine whose value is not the fresh node's is named.

**What a Blender lacking one of the nine by name does:** step 5, no surface, and the build says which. Blender 3.x named the coat `Clearcoat` and made `Sheen Tint` a number; only 4.0.2 is installed here, so what an older or a later Blender lacks is not measured, and the rule does not depend on it.

*Fails without it:* `tests/test_blender_surface.py`, on the fixtures of Decision 8, one per rule:

- the slots: a face index past the one slot, read; the object-linked slot, read; two slots holding one material, read; an empty slot alone and no slot, no material; two materials, a material beside an empty slot, a second slot no face uses, and the boolean's added slot, each several;
- the output: no nodes; the reroute; the muted link; the muted node; the EEVEE output beside a Cycles one; a Cycles output alone;
- the inputs: each of the nine read at a value away from its default; a number rounded; a colour above 1 clamped; a coat weight above 1 said and not read; one of the nine fed by a node, no surface; the Normal fed by a Bump node, read and named; IOR and Emission Strength named; a disabled input not named;
- a stand-in Blender reporting a Principled BSDF without `Coat Weight`, for step 5;
- a worker that read the faces' indices, planted, is caught: the `Unused slot` object is read as `Painted` instead of refused.

### 4. What the build says, and when

| The file holds | What is read | What the part shows | Said |
| --- | --- | --- | --- |
| an input outside the nine set away from its default | the nine | the read surface, without those inputs | yes |
| an input outside the nine fed by a texture or a node | the nine | the read surface, without those inputs | yes |
| one of the nine fed by a texture or a node | nothing | no file surface | yes |
| another shader on the Surface output, or none, or muted | nothing | no file surface | yes |
| slots holding several materials, or a material and an empty slot | nothing | no file surface | yes |
| a Principled BSDF lacking one of the nine | nothing | no file surface | yes |
| a material Blender could not read | nothing | no file surface | yes |
| no material | nothing | no file surface | no |

"No file surface" means what the part showed before this change: its Python colour, an inherited look, or the normal shading.

**The words**, in the node's voice, each prefixed with `{node}: {object!r} in {source}: ` as the node's refusals are, `source` being the absolute path of the `.blend`:

- outside, set: `its material {material!r} sets {inputs} away from Blender's defaults, which a part's surface does not carry; the part shows the rest of the material without them.`
- outside, fed: `its material {material!r} feeds {inputs} of the Principled BSDF from other nodes ({labels}), which a part's surface does not carry; the part shows the rest of the material without them.`
- fed: `no surface is read: in its material {material!r}, {inputs} of the Principled BSDF {is|are} fed by other nodes ({labels}), and a part's surface is read from plain values only.`
- shader: `no surface is read: its material {material!r} {what}, and a part's surface is read from a Principled BSDF on the Surface output.`, with `{what}` one of `has no material output for EEVEE`, `has nothing on its Surface output`, `has its Surface link muted`, `has its Principled BSDF muted`, `has a {label} on its Surface output`.
- several: `no surface is read: as Blender evaluates it, its material slots hold {n} materials ({names}), and a part's surface is read from an object whose slots hold one material. Remove the slots it does not draw with, or give them all the same material; a boolean modifier whose materials are set to Transfer adds its cutter's.`, an empty slot named `no material`, the names in slot order, each once.
- missing: `no surface is read: the Principled BSDF of Blender {version} has no input {inputs} of the kind this node reads, which it reads by the input names of Blender 4.0.`
- refused: `no surface is read: its material {material!r} gives {text}`, the `ValueError`'s text.
- unread: `no surface is read: Blender could not read its material {material!r} ({why}).`, `{why}` the exception's type and text in one line, or `the file reports no material of that name`. Added at the implementation's review: the worker reads every material of the file on every run, for every part, whether or not Python takes the file's place, so a material whose reading raised would have failed the build of every part of the file, the car's included. The worker now records such a material with its error and reads the others, and the node says it for a part that holds it.

`{inputs}` are the inputs' Blender names, each quoted with `repr`, joined by `, `; `{labels}` the feeding nodes' labels in the same order. When both "outside" warnings apply, each is said, the fed one first.

**How it is said:** a `logging` warning on the logger `node.blender`, the voice of the builder's other warnings (`core/builder.py` 79, `core/export.py` 439). It is never an exception and never a refusal, so no model that builds today is refused.

**When:** once per kept file per process (two instances of one model share one), when the part's kept reading is first used, which is when its look is read with no Python colour in the file's place. That is every build that publishes the part, whether or not Blender ran in it, so a developer who opens `machinome develop` tomorrow on an unchanged file still reads why the part shows what it shows. A part whose Python colour takes the file's place says nothing, since the file's surface is not shown.

*Considered:*

- **Only on the build that ran Blender.** Rejected: the part keeps showing something other than the file until the file changes, and a build that runs nothing would not say why.
- **A `warnings` warning.** Rejected: `warnings` deduplicates by code location, not by part, and a model's tests often filter it; the build's other notices use `logging`.
- **Refusing the part.** Rejected by the scope: "the build says why", and a model that builds today must keep building.
- **No surface for any of the 28 inputs fed by a node** (the first text of this design). Rejected at the review: a material of plain values with a bump on its Normal would show nothing, though every value a surface carries is plain.

*Fails without it:* `tests/test_blender_surface.py`:

- each row's words with `assertLogs('node.blender', 'WARNING')`, naming the node, the object and the file;
- no warning for no material;
- no warning when a Python colour takes the file's place;
- the warning again on a second build that runs no Blender, in a new process, through the kept file's reports;
- the build succeeds in every row.

### 5. The five parameters, in the look and in OpenSCAD

**The class.** `SurfaceMaterial(name, *, base_color, metallic, roughness, transmission_weight, coat_weight=0.0, coat_roughness=0.03, sheen_weight=0.0, sheen_roughness=0.5, sheen_tint='#ffffff')`:

- The four numbers are checked by `_factor` and the tint by `_colour`, refused with `ValueError` naming `SurfaceMaterial.<parameter>` and the value. The tint is kept in lower case.
- The defaults are Blender 4.0.2's, read from the fresh node (`evidence/defaults.json`): Coat Roughness 0.029999999329447746, written 0.03; Sheen Roughness 0.5; Sheen Tint linear white, `#ffffff`.
- `Color` sets all five to those defaults.
- `Material` keeps its signature; `Material('x', coat_weight=0.5)` is a `TypeError` for the unexpected keyword, as any other unknown keyword is.
- Equality and hash cover every field, as the dataclass already does.

**The look.** `_Look` gains the five fields with the same defaults, after `written`, so every positional construction stays valid.

- `plain` also requires `coat_weight == 0` and `sheen_weight == 0`: a coloured part with a coat is not a plain colour, or its coat would be published as a string and lost.
- `_look_over` takes the five from the surface whenever there is one, and leaves them at their defaults for a material alone: they are the finish of whatever covers the part, as metallic and roughness are, and a `Material` has none.
- `when` between two surfaces is unchanged: `_SurfaceChoice` holds the two surfaces, and `_side` makes each look by `_look_over`.

**OpenSCAD ignores both.** `_described_colour` keeps its two cases, but it asks whether a side is a plain colour by its finish alone: metallic 0.1, roughness 0.6, transmission 0, the coat and the sheen set aside. The SCAD text of a look with a coat or a sheen is then the text of the same look without them, a choice between two coated colours included. A single look's text never depended on its finish, and does not now.

*Fails without it:*

- `tests/test_material.py`: the five defaults, the refusals, lower-casing, equality, `Color`'s five, `Material` refusing the keyword;
- `tests/test_material_document.py`: the look table with a coat and a sheen, over and under a `Material`, and chosen by `when`;
- `tests/test_material_openscad.py`: the SCAD text of a coated look, a sheened one, and a choice between two coated colours, each equal to the text without them.

### 6. Version 17, and the keys a look carries there

**The keys:**

- A look with neither a coat nor a sheen is published as today: the `#rrggbb` string when plain, or exactly the four keys.
- A look whose `coat_weight` is above 0 adds `coat_weight` and `coat_roughness`.
- A look whose `sheen_weight` is above 0 adds `sheen_weight`, `sheen_roughness` and `sheen_tint`.
- The keys are written in the order `base_color`, `metallic`, `roughness`, `transmission_weight`, `coat_weight`, `coat_roughness`, `sheen_weight`, `sheen_roughness`, `sheen_tint`.

A coat roughness, a sheen roughness or a tint set on a surface whose weight is 0 is not published. The weight is the layer's amount by its Blender name, and three.js draws no coat or sheen at 0: it sets none of their uniforms (`WebGLMaterials.js` 388, 412). The document holds only what is drawn.

**The gate.** `COAT_AND_SHEEN_DOCUMENT_VERSION = 17`. `document_version` asks first whether any node's `color` is a look object carrying `coat_weight` or `sheen_weight`, alone or as a side of a choice; if so it returns 17, above 16, 15 and 14, with the execution kind the payload's. Otherwise it answers exactly as today.

The three walks that read a choice apart from a look (`_tree_expressions`, `_has_color_choice`, `_collect_slots`) need nothing new: a layered look still has `base_color` and no `when`.

**Unmoved:** every document with no coat and no sheen, which is every document published before this change. The fixtures of `tests/color_project`, `tests/when_project` and `tests/materials_project`, re-exported, keep their versions and SHA-256, and so do the catalogue's bodies.

*Considered:*

- **All nine keys whenever any is published.** Rejected: a sheened part would carry a coat it does not have, and the reader would admit one more shape for nothing.
- **The keys whenever a value differs from its default.** Rejected: a surface with a coat roughness and no coat would move its document to 17 for nothing drawn.

*Fails without it:* `tests/test_material_document.py`:

- each key set (coat, sheen, both) and its order;
- a roughness without a weight publishing four keys and 16, or the string and the earlier version for a plain colour;
- 17 for a posed, a running and a clocked root, and beside a conditional;
- 17 for a choice whose `off` side alone is coated;
- 16 for a look object without a coat or a sheen;
- the three fixtures' SHA-256 recorded on the base.

### 7. The car today: no Blender part of it changes

The car was loaded and its body serialized without a build (`evidence/car_count.py`, `evidence/car_count.json`, run from its repository with `PYTHONDONTWRITEBYTECODE=1` and `SOLID_BUILD_DIR` and `TMPDIR` under the bench's evidence directory). Its tree holds 227 `BlenderNode` parts over 220 distinct models:

- 226 are given a colour on the instance by `Panel.__init__`;
- one, the dome lamp's lens, by its class's `color` property.

**None is without a Python colour.** With no change in the car's repository, its look and its document do not move: Decision 1 puts every one of them in the file's place, and its body stays version 14. The car's colours come off in its own cycle; the evidence below shows what it would then show.

Its build does change once: the recipe (Decision 2) makes its 227 Blender parts stale, so its next build runs Blender once for the master, keeps 227 surfaces and writes the 227 STLs again with the same bytes and stamps. What that costs is bounded above by the seconds of task 8.3, which prepares the same parts in a fresh directory.

### 8. Fixtures and test models

**Blender fixtures**, written by Blender from `tests/blend_fixtures.py` into `tests/blend_project/`, never committed (ADR-054).

`surfaces.blend` holds one closed 10 mm cube per case, in a row, each with its own material:

- **`Painted`**: a Principled BSDF at the car's Baltic blue (base colour linear `(0.0843762, 0.2462013, 0.3712377)`, metallic 0.15, roughness 0.27, coat weight 0.5);
- **`Every input`**: each of the nine away from its default: base colour linear `(0.5, 0.1, 0.05)`, metallic 0.3, roughness 0.2, transmission 0.4, coat weight 0.6, coat roughness 0.1, sheen weight 0.7, sheen roughness 0.25, sheen tint linear `(0.2, 0.4, 0.8)`;
- **`Glass`**: the car's glass, transmission 0.91;
- **`No nodes`**: a material without nodes, display colour linear `(0.045, 0.1, 0.126)`, metallic 0, roughness 0.4;
- **`Past the slot`**: one slot, every face's index 3: read, its one slot's material;
- **`Object slot`**: data material red, slot linked to the object with `Painted`'s twin: read, the object's material;
- **`Rerouted`**: the BSDF through a reroute;
- **`Outside`**: IOR 1.5 and Emission Strength 2 set;
- **`Disabled input`**: Subsurface IOR set, disabled under `RANDOM_WALK`;
- **`Textured`**: Base Color fed by a Noise Texture (procedural: no image travels with the file): no surface, said;
- **`Normal mapped`**: `Painted`'s nine values, plain, and the Normal fed by a Bump node: read, and said naming `'Normal'` and `Bump`;
- **`Mixed`**: the Surface fed by a Mix Shader;
- **`Nothing on the surface`**: the Surface unlinked;
- **`Muted link`**; **`Muted node`**;
- **`Cycles only`**: one output targeting Cycles;
- **`Two outputs`**: an EEVEE output with `Painted`'s values beside an active Cycles output with others;
- **`Two materials`**: two slots holding two materials, faces on both: said;
- **`Unused slot`**: two slots, `Painted`'s twin and another material, every face on the first: said;
- **`Same twice`**: two slots both holding `Painted`'s twin, faces on both: read;
- **`Half empty`**: two slots, `Painted`'s twin and an empty one, faces on both: said, the empty one named `no material`;
- **`Cut`**: `Painted`'s twin with a boolean difference whose cutter, which does not render, carries another material, `material_mode` `TRANSFER`: its evaluated slots hold two materials though its own slots hold one: said;
- **`Empty slot`**: one empty slot, faces on it: no material, nothing said;
- **`Bare`**: no slot: no material, nothing said;
- **`Bright`**: a base colour set through Python to linear `(2.0, 0.5, -0.1)`, which Blender keeps as `(2.0, 0.5, 0.0)`, read `#ffbc00`;
- **`Over one`**: a Coat Weight set through Python to 1.5, which Blender keeps.

Plus `painted.blend`, one cube in one Principled material, which the generator rewrites with a given base colour (`… -- DIR painted RRGGBB`, as `edited SIZE` rewrites `edited.blend`), for the saved-material case.

**Parts** in a new `tests/blend_project/surfaces.py`:

- one `BlenderNode` class per object, its `blend_object` the object's name;
- `Painted` subclasses with a body `color`, an assigned `color`, a `color` property chosen by `when`, `color = None`, a declared `SurfaceMaterial`, a declared opaque `Material`, a declared glass `Material`;
- an `AssemblyNode` declaring a surface over `Painted` and `Bare`;
- a `Repainted` class over `painted.blend`.

**The Python fixture model for the viewer**, `tests/coat_project/`: a posed `Showroom` and its `RunningShowroom` and `ClockedShowroom` twins, each holding:

- a lacquered panel (`SurfaceMaterial('lacquered paint', base_color='#5288a4', metallic=0.15, roughness=0.27, coat_weight=0.5)`) and its uncoated twin beside it;
- an enamel panel (`#be221b`, coat 0.5) and an ivory panel (`#e9ce92`, coat 0.18), the car's three coated materials;
- a cloth (`#e1caa4`, roughness 0.88, sheen weight 1) and its twin without sheen;
- a part with both a coat and a sheen;
- a coated glass (transmission 0.91, coat 0.5);
- a plain `Color` part;
- an assembly with the lacquer over an undeclared child;
- a `Lamp` assembly with one switch and two parts on it: a shade whose `color` property is `when(switch > 0.5, LACQUER, MATT)`, `MATT` the lacquer's colour and finish without its coat, and a cushion whose `color` property is `when(switch > 0.5, VELVET, FELT)`, `FELT` the velvet's colour and finish without its sheen. Switching changes a coat and a sheen on unmoved bodies and nothing else, so the viewer can measure each in pixels.

`tests/coat_project/export_fixtures.py` exports the three roots with `export_node(widget=False)` into `packages/machinome-viewer/tests/fixtures/coat/`, with a `receipt.json` and a `README.md`, as `tests/materials_project/export_fixtures.py` does.

### 9. The Blender node reaches nothing private in the core

The node type is a leaf written outside the core, and keeps to the leaf contract: it uses the members `leaf-contract` declares and nothing whose name begins with an underscore. For its surface it uses:

- `source_recipe`, declared on `BlenderNode` (Decision 2);
- `materialize`, `publish_artifact`, `basepath`, `stl_file` and `kept_artifacts()` (Decision 2);
- its own `color` property and setter, holding the package's own `_declared_color`, as the STEP node does (Decision 1);
- `SurfaceMaterial`, imported from `machinome.material`, the public module a project imports it from, where the getter makes the surface (not at the module's top);
- its own sRGB function (Decision 3), so the core's `_to_srgb` is not imported.

It overrides no private member of a base and reads none through `self`.

`tests/test_leaf_contract_reach.py` holds the Blender module (`machinome/node/blender/__init__.py`) and its worker (`machinome/node/blender/worker.py`) to what it holds the four leaving modules to: no private name imported from the core, no private member of a base overridden or read through `self`, and imports from the core only from the declared modules. One entry joins `ALLOWED`, with its reason: `('__init__.py', 'machinome.material', 'SurfaceMaterial')`, the public class whose instance the node's `color` returns. The worker, run by Blender only, imports nothing from `machinome`.

A test in `tests/test_blender_surface.py` (a test may import a private name; the package may not) holds the package's sRGB function to the core's `_to_srgb` on a dense set of linear values: the exact inverse of each of the 256 levels (`machinome.material._to_linear(k)` for every `k` from 0 to 255), a grid of 4097 values from 0 to 1, and values below 0 and above 1 for the clamp. Every one must give the same level.

*Considered:*

- **Naming three private members of the core and pinning them by a test** (the first text of this design: `_prepare_can_be_skipped` extended, `_up_to_date` read, `_to_srgb` imported). Rejected: the `leaf-contract` baseline forbids it, and declared members do the job.
- **Calling the core's `_to_srgb`.** Rejected: a private reach. The curve is two lines of a published standard; the test keeps the two from drifting.
- **Blender's `from_scene_linear_to_srgb`.** Rejected: it differs from the IEC curve at 25 of 1001 values (Decision 3).

### 10. Records

- **Manual**, under `skills/write-the-manual/SKILL.md`:
  - `docs/howto/materials.rst`: the coat and the sheen, with the car's lacquer as the example, what the browser viewer and OpenSCAD draw of them, and a section "A Blender part's surface" (the rule, what takes its place, what is said);
  - `docs/howto/imported-parts.rst`: in its Blender section, one paragraph pointing to that section;
  - `docs/reference/api.rst`: `SurfaceMaterial` from its docstring;
  - `docs/concepts/publishing.rst` and `docs/reference/viewer/compatibility.rst`: format 17;
  - `docs/conf.py`: `source_viewer_api = '36'`, `source_document_versions = '1 to 17'`;
  - `docs/project/status.rst` and `docs/project/changelog.rst`;
  - one bullet in `HISTORY.rst` under `Unreleased`.
- **The studio:** the contract skill `packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md`, at its materials paragraphs (the five parameters, format 17, API 36, a Blender part's surface); `tests/test_state_color_contract.py`, red first with the new phrases `coat_weight`, `sheen_tint`, `format 17` (or the skill's spelling of the format), `API 36`; one bullet in its `CHANGELOG.md`.
- **ADR-211** (NODE), "A Blender part shows the surface its object has in the file, and a surface may have a coat and a sheen", written after the implementation's review, citing ADR-207, ADR-210, ADR-166 and ADR-076 of the viewer. It covers Decisions 1 to 6 and 9.
- **`docs/architecture.md`**: the paragraph on the look (around lines 244-264) gains the five parameters; the paragraph on the Blender node (around 345) gains the kept surface and the node type's `source_recipe`; the paragraph on the document's gates (around 3289-3299) gains 17.
- The plan's "Progress" in `workflow/ongoing/materials.md` is brought up to date on `main`, not here.

### 11. Tests that go red

**Before the change**, each new test goes red for its stated reason:

- `SurfaceMaterial` refusing `coat_weight`;
- version 16 where 17 is due;
- no `.surface.json`;
- no warning;
- a part showing no file surface;
- a Blender STL whose record carries no recipe still current;
- the reach test's `ALLOWED` entry for `machinome.material.SurfaceMaterial` naming an import that does not exist yet (`test_every_allowed_exception_is_real_and_has_a_reason`). The scan of the Blender module for private reach is green before the change, since the module reaches nothing private today; it is proved by planting a private reach (an import of `machinome.material._to_srgb`, a `self._up_to_date` read, a `_prepare_can_be_skipped` method) and seeing each red;
- the sRGB test, the package's function not existing.

**After the change**, these are expected to go red, and are corrected in this cycle:

- `tests/test_blender_node.py`'s stand-in `blender` (`STAND_IN`, 1047-1101) writes a `result.json` without `principled`, `materials` or each object's `materials` (its slots), and is given them (an empty `principled.inputs`, `{}`, `[]`);
- any test that lists what a Blender part leaves in its build directory;
- any test that pins a Blender artifact's recorded digest or fingerprint;
- the docs tests pinning `source_viewer_api` and the versions;
- the studio's `test_state_color_contract.py`.

Any other red is reported, not adjusted.

## Evidence

**What the proposing agent ran or read**, on 21 December 2026. The scripts and their outputs are in this change's `evidence/`:

- `defaults.py` → `defaults.json`: Blender 4.0.2's Principled BSDF, its 28 inputs with their types, enabled flags and defaults, a fresh node against a new material's default node (no difference), the node's two settings, a new material's display values, `diffuse_color`'s subtype `COLOR`, `ShaderNodeTree.get_output_node` present, output targets `ALL`, `EEVEE`, `CYCLES`.
- `slots.py` → `slots.json`: the slot rules of Decision 3, rendered with Cycles.
- `outputs.py` → `outputs.json`: the output and link rules of Decision 3, rendered with Cycles.
- `labels.py` (run inline, its output quoted in Decision 3): node labels.
- `bright.py` (run inline, its output quoted in Decision 3): what Blender keeps of a colour and a factor set past their sliders.
- `car_outputs.py` → `car_outputs.json`, `car_inputs.py` → `car_inputs.json`, `car_stray.py` → `car_stray.json`: the car's master, read only. Each run took under 3 s. The car's master read in full for its inputs took 2.74 s from outside.
- `car_count.py` → `car_count.json`: the car's 227 Blender parts and their Python colours (Decision 7).
- `_to_srgb` over three of the car's colours, on the bench's interpreter: `#5288a4`, `#a3c4cc`, `#3c5963`, the plan's table.

**What the orchestrating agent ran at the review**, on the bench, copied into `evidence/`:

- `stray.py` → `stray-1.json`, `stray-2.json`, `stray-3.json`: three runs of one command on the car's unchanged master, the rendered objects whose evaluated faces carry an index past their slots (Decision 3).
- `srgb.py` → `srgb.json`: Blender 4.0.2's `from_scene_linear_to_srgb` over eight colours and a grid of 1001 values (Decisions 3 and 9).

**What the revising agent ran or read**, on 21 December 2026:

- `recipe_names.py` → `recipe_names.json`: a recipe moves no artifact name (Context).
- `car_slots.py` → `car_slots.json`: the car's 227 rendered objects, one evaluated slot each, every slot holding a material (Context and Decision 3).
- `srgb.json` against the bench's `_to_srgb`, inline: 25 of the 1001 grid values differ by one level, the first at linear 0.294 (147 against 148), and linear 0.5 gives 187 against 188.
- The code paths named in the Context for the recipe, the artifact names, the model references and the number of times a look is asked for. A look is asked for once per part per serialization, so no measurement of publishing with and without kept surfaces is planned.

**What the appliers record**, in `evidence.md` and in `evidence/`, as each task finishes:

- **On the base, before any source change:**
  - the SHA-256 and version of the exports of `tests/color_project`, `tests/when_project` and `tests/materials_project` (`export_node(widget=False)`);
  - the catalogue's bodies through the last cycle's `evidence/catalogue_bodies.py`, adapted (every declared model root of `engines-reconstruction`, `printing-presses-reconstruction` and `enigma-i`, the car included, published without a build, one at a time, 15 minutes each);
  - the seconds of Blender reading the car's master with the base worker (`git show 2f426ae3:packages/machinome-node-blender/machinome/node/blender/worker.py`), five runs, on a copy of the master under the evidence directory.
- **After:**
  - the same exports and bodies, every one byte-identical;
  - the same five runs with the new worker, alternating with the base's, and the difference;
  - the car's copy (below);
  - the gate.
- **The car's copy**, adapted from the last cycle's `evidence/car_copy.py`, into the bench's ignored `tests/_build_materials_evidence/`, never into the car's repository:
  1. Copy as that script did: the root `pyproject.toml`, the two `simulation` packages and the master.
  2. Check that the one edit applies exactly once, or stop: `Panel.__init__`'s two lines `if color is not None:` / `self.color = color` are removed, so that no panel is given a Python colour. The dome lamp's own `color` property stays.
  3. In a fresh interpreter, with `SOLID_BUILD_DIR` and `TMPDIR` under the evidence directory, load the copy and prepare every `BlenderNode` part (`_prepare()` on each, Blender running once for the master), timed. This is the first build of 227 parts in a fresh directory, so its seconds are an upper bound of what the one rebuild after this change costs the car (Decision 7), and are recorded as that.
  4. Publish the body without building any other part, with the build's own model-path function, and check its model references against the car's `_build/pobeda_car/viewer.json`, read only: equal, or stop.
  5. Record its version (17, from the three coated materials), its looks counted by surface name, the 226 parts showing their file's surface, every report said (none is expected: the car's materials set only the nine), and `git status --short` of the repository before and after.

  The viewer's companion photographs it.

What this does not prove: that the car's own cycle will write it this way; the export bundle; a graphics card's cost.

## Risks / Trade-offs

- **[A part built before this change needs Blender once more.]** → It runs once per file and writes the same mesh again with its stamp unmoved; nothing built from it is rebuilt. On a machine without Blender such a build now fails, naming Blender, as any stale Blender part does.
- **[A kept surface lost alone is not written again until the part is next stale.]** → The contract's rule for mesh leaves; the part shows no file surface meanwhile. Only the sweep deletes a kept file, and only with its STL.
- **[A project subclass declaring its own `source_recipe` replaces the node type's.]** → Its parts built before this change show no file surface until next stale. No catalogue project declares one.
- **[An object with a second slot no face uses is refused its surface.]** → The price of a reading that is the same on every run of Blender (Decision 3); the build tells its author to remove the slot.
- **[An assembly's colour no longer reaches a Blender part whose object has a material.]** → This is the STEP node's behaviour already. No catalogue part is affected (Decision 7).
- **[A report on every build.]** → Once per part per process, only where the file's surface is shown. The car's file gives none.
- **[Blender versions.]** → Defaults are Blender's own; a missing input is said, not guessed. Like the mesh, the surface is not read again when only Blender's version changes.
- **[A coloured part with a coat is no longer published as a string.]** → It must not be, or the coat is lost; no document published before this change has a coat.

## For the pilot

1. With nothing written in Python, a Blender part shows its object's material from the file: colour, metal, roughness, glass, and now the coat and the sheen.
2. The car does not change until its panels stop passing a colour: every one of its 227 Blender parts is given one today.
3. A surface can now have a coat and a sheen, with Blender's names. A document that uses one says so with version 17; every other document is unchanged.
4. When a file holds something a part cannot show, the build says so and builds.
5. Every Blender part built before this change has Blender run once more on its next build, to read its material; its mesh file is written again, with the same content. A machine without Blender then cannot build it, as it cannot build any Blender part whose file changed.
6. Two sentences of the scope he accepted were changed at the proposal's review (the proposal's "Why"): one of the nine inputs fed by a node stops the reading, but an input outside them (a bump on the normal) does not; and an object is judged by its material slots, so a second slot no face uses refuses its surface.

## For the reviewer

These are choices this design made where the brief left room, each with the alternative not taken:

- **The seam is the existing `color` member**, the STEP node's route (Decision 1), not a new private hook in the core.
- **Nothing private is reached** (Decision 9): the declared `source_recipe` makes pre-change parts stale once, the kept surface is published before the STL and read whenever it is there, and the sRGB curve is the package's own, held to the core's by a test.
- **Pre-change builds run Blender once** (Decision 2) and write their STLs again, and fail without Blender, instead of showing no surface until the file changes.
- **The mesh is made and admitted before either artifact is published** (Decision 2), so a refused part publishes neither and the kept file is newer than its STL only after a preparation that died between the two writes.
- **The kept file is read whenever it is there** (Decision 2): a part changed since its last build shows that build's surface with that build's mesh.
- **The material is read from the evaluated object's slots** (Decision 3), never from its faces' indices, which vary between runs of Blender on the car's master; two slots holding one material are read as that material.
- **The output is EEVEE's** (Decision 3), not Cycles'; the car's twelve are the same either way.
- **Reroutes are followed** on the Surface link, as Blender draws through them; a reroute into an input counts as a node feeding it.
- **Disabled inputs are not named** among those set away from their defaults.
- **A normal fed by a node does not stop the reading** (Decisions 3 and 4): only one of the nine fed by a node does; an input outside the nine fed by a node is named with what feeds it, as an input set away from its default is. This narrows the scope's "an input fed by a texture or a node", at the review.
- **Both "outside" words are said when both apply**, the fed one first (Decision 4).
- **The report is logged on every build** that shows the file's surface, not only when Blender ran (Decision 4).
- **A layer's keys are published only at a weight above 0** (Decision 6).
- **The faces past the slot are 4 to 11 rendered objects of the car, varying from run to run** (Decision 3), which is why they are not read.
