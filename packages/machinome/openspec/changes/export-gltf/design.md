## Context

`export_node` (`machinome/core/export.py`) clears any keyframe, records the Git revision, builds every STL and calls `_write_export`. There, inside one `PieceInventory`, the program and the clocked machine are compiled, the tree is serialized once in symbolic mode, cut to one layer when `--layer` is given, and `document_body` assembles the manifest. The output directory is created only after that; the models, the markings and the app's files are copied, the inventory is validated, and `manifest.json` is written last. An artifact that changes meanwhile restarts the attempt, up to three times.

Facts this design rests on, read from the source at `d6814812`:

- A published node is `{name, type, color, mtime, operations, layers?}` with a `model` (and `piece`, `markings?`), a `flexible` object, or `children`. Operations are `['r', angle in degrees, axis]` and `['t', [x, y, z]]`, applied in list order, so a node's matrix is `M_opN … M_op1`, under its parent's.
- `color` is `null`, a `#rrggbb` string, a look `{base_color, metallic, roughness, transmission_weight}`, or a choice `{when, on, off}` of those (document versions 14 and 16, ADR-197 and ADR-210). A plain string means metallic 0.1 and roughness 0.6. A node with no look shows the nearest ancestor's.
- `set_keyframe(t)` binds the `time` entry of the snapshot and nothing else. Drivers keep the values they hold.

The last fact decides what a clip can be. The tutorial counters of chapters 4, 5, 8 and 9 were exported and their documents searched: `$t` appears in none of them. Chapter 4's `Counter` publishes its handle as `['r', 'crank', [0, 0, 1]]`, and `set_keyframe` at 0, 0.25 and 0.5 gives one same pose. A clip sampled over `$t` is therefore empty for any machine moved by its drivers alone, and only a machine that reads `self.time` (`docs/howto/timeline.rst`) has one.

## Goals / Non-Goals

**Goals:**

- One command writes a file any glTF 2.0 consumer opens, with every part where the viewer puts it, in its look, at the scale of the real object.
- The `$t` timeline plays in it as one clip.
- A machine the file would misrepresent is refused with the reason.
- An export without `--gltf` is unchanged in every byte.

**Non-Goals:**

- Clips of instructions, driver controls, or recordings of a running or clocked simulation.
- Merged bodies, triangle budgets, levels of detail, textures, morph targets.
- Expressions in extras, or any extension.
- Reading a GLB in the viewer; `--gltf` on `develop`, `build` or `snapshot`.

## Decisions

### 1. A lossy recording, not an extension

The GLB holds samples. An extension carrying the expressions would need an evaluator in every consumer, and no third-party tool would have one. `manifest.json` remains what the machine is; the GLB is a sibling artifact like the STLs, written again on each export that asks for it. ADR-211 records this decision.

### 2. One clip, `cycle`, of the `$t` timeline

The clip has `frames` samples. Sample `i` is the pose at `$t = i / frames`, so one turn takes `frames / fps` seconds, as the viewer's playback does (the viewer plays continuously; its slider's positions are `i / (frames - 1)`). A keyframe is given in the root's own time: `i / frames`, or `i × loop / frames` under `Time(loop=...)`. Sample `i` is at `i / fps` seconds, or at `i × loop / frames` seconds under a declared loop, which is real time.

A node has a translation or a rotation channel only when that value differs between samples. A tree nothing moves on `$t` has no `animations` key, since glTF does not allow an empty animation. Channels are `LINEAR`, and a quaternion is negated when its dot product with the one before it is negative, so a consumer interpolates the short way.

Two limits follow and the manual states them. A part that turns 180° or more between two samples is recorded turning the wrong way; `--frames` is the remedy. The clip ends at its last sample, so a consumer that loops it goes from sample `frames - 1` to sample 0 without the interval between them.

One clip per instruction would record the driver-moved machines, and is the natural next change. It is left out to keep this one narrow (see Open Questions).

### 3. Each sample is the serialized tree at one keyframe

Python has no evaluator for the published expressions outside the tests. The framework already has the numeric route: the snapshot producer keyframes a tree and serializes numbers. So each sample is `set_keyframe`, then `serialize_node` with plain values and no piece registration, then the same `one_layer` cut when a layer was asked for. The sampled tree and the published one come from the same two functions, so their entries correspond by position. If an entry's name or number of children differs at some sample, the export is refused (Decision 7).

The samples are taken after `symbolic_document` has closed, with the driver values the tree holds, which the loader set to the declared defaults. The node is returned to symbolic time in a `finally`, as `export_node` promises its caller.

The cost is `frames` renders of the tree. It is measured at apply time on a real machine (tasks 5.4). When no published expression, following `bindings`, reads `$t`, one sample is taken instead of `frames`.

### 4. Metres and Y-up, in vertices and transforms

A point goes from `(x, y, z)` mm to `(x, z, -y) × 0.001` m. The map is a rotation `C` and a scale, so a node's matrix `[R | t]` becomes `[C R Cᵀ | 0.001 C t]`. Converting the vertices alone would leave every joint turning about the wrong axis. With both converted, no correction node is needed and each node's own frame is Y-up.

Every node, still or animated, carries its translation and rotation: a node with operations that never change is placed by them. Operations are rotations and translations only, so a node never needs a scale.

### 5. Geometry once per piece, a mesh per piece and look

The inventory's `piece` id digests the triangle content, so parts with one id share one `POSITION` accessor, read from the first model that holds it. In glTF the material belongs to the mesh's primitive and not to the node, so two instances of a piece with different looks need two meshes over the one accessor. The mesh table is keyed by piece and material.

Vertices are written unindexed and without normals. The specification makes a consumer shade such a primitive flat, which is how the viewer draws a rigid part. `POSITION` carries `min` and `max` as three-element arrays, taken from the 32-bit values written.

The models read are the copies the inventory made in the output directory, so the bytes are the ones it verified. They are read with trimesh, unprocessed, and not with a reader of our own: the JSCAD leaf leaves the STL's encoding to the external tool, so a reader of binary STL alone could refuse a valid part.

### 6. Looks

One material per distinct look, in the order first met.

| look | glTF |
|---|---|
| `#rrggbb` | the colour, `metallicFactor` 0.1, `roughnessFactor` 0.6 |
| look object | its base colour, metallic and roughness |
| `transmission_weight` T > 0 | also `alphaMode: BLEND`, alpha `1 - 0.9 T` |
| none, and none above it | `#e7e7e7`, the default `base_color` of `machinome.material`, at 0.1 and 0.6 |
| a choice | the side chosen in the sampled pose |

`baseColorFactor` is linear, so the sRGB hex is converted. The alpha is the viewer's own formula (`lookOpacity`) and OpenSCAD's. `KHR_materials_transmission` would be closer to glass, but a consumer without it would draw the part opaque; core glTF reads the same everywhere.

A marking is a child node of its part, with no transform of its own because its artifact is already in the part's frame. Its material is its colour at the plain finish and `doubleSided`, since the artwork is an open sheet.

### 7. Refusals

`ExportGltfRefused`, raised after the build and before the output directory is created, and written by the command as `Error: <sentence>` with exit status 1:

- a flexible part, by its path: its geometry is a specification evaluated by the consumer, not a mesh;
- a running root (`program`) and a clocked root (`clocked`): its pose depends on what was done to it, and no span of `$t` records that;
- a look that is chosen differently at two samples, by the part's path: core glTF cannot animate a material;
- a tree whose entries differ between samples, by path.

With `--layer`, only the kept parts are asked: a flexible part off the layer does not refuse the export.

A refused `--gltf` writes nothing, the document included. The maker asked for both, and the export without the flag remains available.

### 8. The file

`model.glb` is written after the inventory is validated and before `manifest.json`, through a temporary file and `os.replace`, inside the attempt that `ArtifactChanged` restarts. The container is a 12-byte header, a JSON chunk padded with spaces and a BIN chunk padded with zeros, each to 4 bytes.

`asset.generator` names Machinome and its version. The scene's `extras` hold `documentVersion`, `fps`, `frames`, `loop` and `layer` when the document has them, and `source`, the revision record of ADR-158, when there is one. No `asset.copyright` is written: neither the document nor the model declares a licence to the framework today, and a guessed one would be worse than none.

Meshes, materials, accessors and nodes are emitted in tree order, no modification time is included, and the JSON is written with fixed separators, so two exports of one tree at one revision are byte-identical on one machine.

An export made without `--gltf` into a directory that already holds a `model.glb` leaves it there, as an export leaves the models of an earlier one. Its `source` says which revision it is.

### 9. A flag, and no dependency

`--gltf` on `machinome export` reuses the build, the inventory, the layer cut and the revision record; a command of its own would repeat them. trimesh, already required, writes a GLB scene but not animation samplers, and the container is small enough to write with `struct` and `json`. NumPy packs the vertices.

## Test plan

`tests/test_export_gltf.py`, parsing the GLB with a reader written in the test. The fixture `tests/gltf_project/` holds small machines: one moved by `self.time`, with a nested moving group, one piece twice in two looks, a marking, a glass part and a part with no look; one with `Time(loop=...)`; one moved by a driver; and one for each refusal.

- **F1** The header, the chunk lengths and the padding are consistent; a binary and an ASCII STL of one solid give the same geometry.
- **F2** One node per tree entry in document order, plus one per marking; one `POSITION` accessor per distinct piece; one mesh per piece and look.
- **F3** Every material is the row of Decision 6's table, compared with values written by hand in the test.
- **F4** For every part and at five samples, the world position of probe points composed from the GLB's hierarchy equals `C × 0.001` of the same points composed from the document's own operations, within 1e-6 m. This is the proof of pose, on nested moving nodes and not only on the root's children.
- **F5** The input accessor holds `frames` values at the times of Decision 2, with and without `loop`; quaternions are unit and consecutive ones have a dot product of zero or more; a still node has no channel.
- **F6** The driver-moved machine has no `animations` and stands at its drivers' values.
- **F7** Each refusal names its reason and its path, and leaves no output directory. The same models export without `--gltf`.
- **F8** With `--layer`, the nodes are those of the cut document, F4 holds, and a flexible part off the layer does not refuse.
- **F9** Two exports are byte-identical.
- **F10** Without `--gltf`, the manifest and the list of files are those of the base commit; after `--gltf` the node is in symbolic time.

The Khronos glTF validator and an import into Blender are run by hand at apply time and recorded as evidence. The spike found that Blender's importer rejects accessor bounds that three.js accepts, so a file one consumer opens is not proof.

## Risks / Trade-offs

- [A maker exports a driver-moved machine and finds nothing moves] → The manual and the option's help say that only the `$t` timeline is recorded.
- [A machine of thousands of parts makes a very large GLB] → Accepted, and stated in the manual. Budgets are the game-assets note's subject.
- [A marking lies exactly on its part's surface and flickers in consumers with no depth bias] → The viewer supplies a `polygonOffset`, which glTF cannot carry. See Open Questions.
- [Sampling renders the tree `frames` times] → One sample when nothing reads `$t`; measured at apply time otherwise.

## Decision record

ADR-211 carries Decision 1 and is filed as Proposed with this change. Its status, and the number if another change takes it first, are settled when the change lands.

## Open Questions

1. **Is a `$t` clip enough for a first version?** It records timeline machines and leaves driver-moved ones still. The recommendation is to ship it alone and add one clip per instruction next. If driver-moved machines are the reason to want glTF, the instruction clips belong in this change instead, and Decision 2 is rewritten before anything is implemented.
2. **Which machine validates it?** One that reads `self.time`, has no flexible part, and is wanted in another tool.
3. **Refuse a flexible part, or leave it out and record it?** The recommendation is to refuse. The spike dropped Thor's three belts and recorded them; under this proposal Thor is refused.
4. **Should a marking be lifted off its surface?** Written in place it may flicker; lifted by a few hundredths of a millimetre it is no longer the published geometry. The recommendation is to write it in place, look at it in Blender and three.js at apply time, and lift it only if it flickers.
