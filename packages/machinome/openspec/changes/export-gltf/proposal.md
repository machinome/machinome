## Why

An export is read today by one consumer, the browser viewer, which evaluates the document's expressions in JavaScript. A Blender scene, a game engine, a product page or a render farm that wants the machine has to repeat that evaluator and the assembly of the STLs. glTF 2.0 is the interchange format those tools read natively.

glTF has no expression layer, so it cannot carry the document. This change does not make a second viewer: it writes a sampled recording of the machine beside the document, and says what the recording loses.

The evidence that the format holds is in the repository: `workflow/ongoing/game-assets.md` records a spike of 4 October 2026 that wrote a GLB of the Thor arm and opened it in Blender, Godot and three.js. This change is smaller than that note's subject, and the difference is stated under "Relation to the game-assets note" below.

**No originating machine is named yet.** `CONTRIBUTING.rst` asks a feature to name the machine that needs it. Thor, the spike's machine, cannot validate this change as written (three of its parts are flexible, which v1 refuses). Naming the machine is left open (design, Open Questions).

## What Changes

- `machinome export` gains `--gltf`, which also writes `model.glb` beside `manifest.json`, from the same build and the same serialized tree.
- The GLB holds one node per tree entry, the geometry of each distinct piece once, one material per distinct look, the markings as child nodes, and, when the `$t` timeline moves something, one animation named `cycle` sampled on the `--fps`/`--frames` grid.
- **Only the `$t` timeline is recorded.** A machine moved by drivers alone, as the tutorial's counter is from chapter 2 on, is written in the pose its drivers hold, with no animation. Clips of a model's instructions are left to a later change.
- Lengths become metres and the axes Y-up, in the vertices and in every node's transform.
- What the file cannot hold is refused by name, before the output directory is created: a flexible part, a running root, a clocked root, and a look or a tree that changes along the cycle.
- `--gltf` may be combined with `--layer`, `--no-widget` and `--viewer`; it changes none of them.

An export without `--gltf` is byte for byte what it is today. The document, its versions and the viewer do not change.

## Capabilities

### New Capabilities

- `export-gltf`: what `model.glb` holds, how it is placed, coloured and animated, what is refused, and that it is deterministic.

### Modified Capabilities

- `cli`: "Export command" is restated with `--gltf`.
- `user-documentation`: a requirement is added for the manual's account of the glTF export.

## Impact

- Source: a new module `machinome/core/export_gltf.py`; `machinome/core/export.py` (`export_node` and `_write_export` take `gltf`, and a new `ExportGltfRefused`); `machinome/manager/export.py` (the option, and its refusal written as the command's error).
- Tests: a new `tests/test_export_gltf.py` and a fixture `tests/gltf_project/`. The existing byte pins of the document run again unchanged.
- Records: `HISTORY.rst` "Unreleased"; `docs/reference/cli.rst`; a new how-to page; `docs/architecture.md`; ADR-211, filed as Proposed with this change.
- Contract outside this package: the Studio's `machinome-api` skill states the export command's options.
- Dependencies: none. The writer uses the standard library, NumPy and trimesh, which the framework already requires.

## Relation to the game-assets note

`workflow/ongoing/game-assets.md` describes a rigged asset at a triangle budget: parts merged by what moves together, meshes re-tessellated and decimated, clips of the instructions, and the joint formulas in the file's extras. This change does none of that. It writes the whole tree at the build's own tessellation, which for a machine of thousands of parts is a large file and not a game asset. The container, the axis conversion, the materials and the sampling are what the two would share.

## Ratification and review

Not ratified. This is an outside contribution, planning only, and contains no implementation. The decisions to ratify are design Decisions 1 to 9 and its Open Questions.

The artifacts were drafted by AI agents under the contributor's direction. The facts about the framework were checked against the source at `d6814812`, and the exports of four of the tutorial's counters were run to check what `$t` moves (design, Context).
