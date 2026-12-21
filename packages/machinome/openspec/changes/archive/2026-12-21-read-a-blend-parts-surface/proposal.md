## Why

A part read from a Blender file shows none of the surface its object has there. The Pobeda car (`pobeda-car-1955` in the catalogue's `engines-reconstruction` repository) keeps its coachwork in one Blender master, `coachwork/pobeda-body.blend`, whose 227 rendered objects each carry one material: Baltic blue paint, chrome, glass, rubber, cloth and ten more, fifteen in all. Its model says them again in Python, one colour string per panel (`simulation/body/forms.py`: `PAINT = "#5288a4"` is the file's Baltic blue exactly; `GLASS = "#5c7b89"` is not the file's glass), because `BlenderNode` reads the mesh and nothing else. What the car does with the result, in its own later cycle and in its own repository: its panels drop their Python colours and show the file's materials, the paint's lacquer included. No project is edited in this cycle.

The finding and the measurements are in the framework's `workflow/ongoing/materials.md`, "Materials read from a Blender file". The file's materials use four inputs the look already carries and one it does not: the coat, a clear lacquer layer, at 0.5 on the two paints and 0.18 on the ivory plastic.

The pilot ruled on 21 December 2026, in these words: "nothing is written, but writing something can override the material." "Surface material, that's how blender deals, right?" (confirmed to him: what is read is the part's `SurfaceMaterial`). Asked to draw a scope by two criteria, "only what has counterpart in three makes sense. only what is simple to implement beyond the empirical evidence makes sense", he answered the drawing with "accept". The scope he accepted ratifies five new parameters of `SurfaceMaterial`, by Blender's names, ranges and defaults; `Material` keeps its four. Everything else in that scope is the orchestrating agent's drawing, accepted as drawn; in particular these are the agent's readings, told to the pilot and not ruled: a surface written in Python takes the place of the file's, and a `Material` written in Python lies beneath the file's surface by the rule that exists.

Two sentences of that drawing were changed at this proposal's review by the orchestrating agent, and both are to be told to the pilot; neither is his ruling:

- "An input fed by a texture or a node ... nothing is read for that part" is narrowed to the nine inputs a surface carries. One of the nine fed by a node still gives no surface, since it has no plain value to read. An input outside the nine fed by a node (a bump on the Normal, say) no longer stops the reading: the nine are read, and the build names that input and what feeds it as not carried, as it names an input set away from its default.
- "An object using several materials" is read from the object's material slots, not from the faces that use them, because the faces' indices on the car's master differ from one run of Blender to the next (design Decision 3). An object whose slots hold two materials is therefore refused its surface even when its faces use only one, and the build tells its author to remove the slot it does not need.

## What Changes

The interface is the one the pilot accepted, and nothing else: no class, keyword, method, node attribute, leaf-contract member, setting or command option beyond it.

- **Five parameters of `SurfaceMaterial`**, by the names, meanings, ranges and defaults of Blender 4.0's Principled BSDF:
  - `coat_weight` (0 to 1, default 0) and `coat_roughness` (0 to 1, default 0.03): a clear glossy layer over the surface;
  - `sheen_weight` (0 to 1, default 0), `sheen_roughness` (0 to 1, default 0.5) and `sheen_tint` (`'#rrggbb'`, default `'#ffffff'`): a soft rim of light, as on cloth.

  `Color` leaves all five at those defaults, and `Material` does not take them. A surface's coat and sheen are the finish of the part it covers, as its metallic and roughness are.
- **A document that publishes a coat or a sheen declares version 17.** A look with a coat (a coat weight above 0) carries `coat_weight` and `coat_roughness` beside its four keys, and one with a sheen carries `sheen_weight`, `sheen_roughness` and `sheen_tint`. A look with neither is published exactly as today, so every document without a coat or a sheen keeps its version and its bytes.
- **OpenSCAD ignores both**: the SCAD text of a look with a coat or a sheen is the text of the same look without them.
- **A `BlenderNode` part shows the surface its object has in the file, with nothing written in Python.** The run of Blender that reads the mesh also reads the object's material:
  - a Principled BSDF on the Surface output, every input a plain value, becomes a `SurfaceMaterial` named as in Blender, its colour converted from Blender's linear values to `#rrggbb`;
  - a material without nodes gives its display colour, metallic and roughness;
  - no material gives nothing.

  An input outside the nine, set away from Blender's default or fed by a node, is not carried: the nine are read and the build names what was not. One of the nine fed by a texture or another node, a Surface fed by anything but a Principled BSDF, or an object whose material slots hold more than one material (or a material and an empty slot) gives no surface, and the build says why. None of these refuses a model.
- **What was read is kept beside the part's mesh**, published just before it in the same preparation, so a build that runs no Blender still knows it, and a part shows the surface of the reading its mesh came from. The node type declares a `source_recipe`, the leaf contract's declared member, naming what it reads of the file: the mesh and the surface. A Blender part built before this change is therefore stale once: its next build runs Blender once for the file, keeps the surface and writes the STL again, with the same bytes and the same stamp. A part never built shows no surface from the file; a part changed since its last build shows what that build kept until it is built again.
- **Writing something takes the file's place.** A `color` written on the part's class or assigned to it, a `SurfaceMaterial` declared on its class, or a surface chosen by `when` is the part's surface instead of the file's. A `Material` declared on the class lies beneath the file's surface by the existing rule, so the file's glass over a declared opaque material lets nothing through.
- **Records:**
  - the manual: the materials how-to and the imported-parts how-to, the API reference, the publishing and compatibility pages, `docs/conf.py`, the status page and the changelog;
  - the studio's public contract skill and its test;
  - one bullet in each changelog touched;
  - ADR-211 and the architecture's paragraph on the look, written after the implementation's review.
- **Companion change:** the viewer's `draw-a-coat-and-a-sheen` (`packages/machinome-viewer/openspec/changes/draw-a-coat-and-a-sheen/`). It brings viewer API 36 and document versions 1 to 17, and draws a part with a coat or a sheen on three.js's physical material.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `materials`: `SurfaceMaterial` gains its five parameters; a part's coat and sheen are its surface's; OpenSCAD draws neither.
- `export`: version 17 for a document that publishes a coat or a sheen, with the look object's keys; the version 16 requirement is restated so that a look object may carry them.
- `blend-import`: a `BlenderNode` part shows its object's surface, how it is read and kept, what the build says of what it cannot read, and what Python written on the part does to it.
- `user-documentation`: the materials page documents the coat, the sheen and the surface read from a Blender file.

## Impact

- **Source:**
  - `machinome/material.py`: the five parameters, the look's layers, the published form and the OpenSCAD colour;
  - `machinome/core/serializer.py`: version 17;
  - `packages/machinome-node-blender/machinome/node/blender/worker.py`: the reading of each object's material slots, of its materials and of Blender's defaults;
  - `packages/machinome-node-blender/machinome/node/blender/__init__.py`: the judgement, the `source_recipe`, the kept surface, the `color` it supplies, its own sRGB curve, and the reports.

  No other module of the core changes: the Blender node supplies its surface through `color`, as the STEP node supplies the colour of its file (design Decision 1), and reaches the core through declared members of the leaf contract only (design Decision 9).
- **Tests:**
  - framework: `tests/test_material.py`, `tests/test_material_document.py` and `tests/test_material_openscad.py`, extended; new `tests/coat_project/`; new `tests/test_blender_surface.py`, with new fixtures written by Blender from `tests/blend_fixtures.py` and new parts in `tests/blend_project/`; `tests/test_leaf_contract_reach.py`, extended so the Blender node's module and its worker are held to no private reach into the core;
  - the tests that pin what changes, listed in design Decision 11.
- **Other packages:**
  - the studio's `shop-skills/machinome-api/SKILL.md`, its `tests/test_state_color_contract.py` and its `CHANGELOG.md`;
  - the viewer's companion change and its fixtures, `tests/fixtures/coat/`, exported by this change.
- **Projects:** none is edited.
  - All 227 Blender parts of the Pobeda car are given a colour in Python today (226 through `Panel.__init__`, one by the dome lamp's own `color` property), so the car's look and document do not change. Its next build runs Blender once for its master and writes its Blender parts' STLs again, as for every Blender part built before this change.
  - No other project of the catalogue declares a `BlenderNode`.
  - No project of the catalogue writes a coat or a sheen.

## Authority and review

This is the materials campaign's Blender cycle, on the bench `machinome/WTs/materials`, branch `materials`, at `2f426ae3`, which is `main` at the time of writing. An Opus agent wrote these planning artifacts under the orchestrating agent's brief (`workflow/ongoing/materials-build/` in the workspace). The orchestrating agent's review of that first text found four things to change: the Blender package reached private members of the core, the material was read from the faces' indices, an input outside the nine fed by a node stopped the reading, and the viewer's picture (a) was held to the probe's numbers. Another Opus agent revised the artifacts under its brief (`c5-revise.md` there). The review of this proposal before its planning commit, and of the implementation before its closing commit, is delegated to the orchestrating agent: agent review under the pilot's order of the campaign, not a human review of the finished text. Integration into `main`, a push and publication remain the pilot's.

**Review of the proposal, 21 December 2026 (the orchestrating agent; task 1.1).** Read whole, twice: the first text and its revision. Checked against the code on the bench at `2f426ae3`:

- the STEP node's `color` property and setter (`machinome-node-step/.../step.py` 530-556) and the node base's `__setattr__` (`node/base.py` 596-613), on which design Decision 1 rests;
- the builder's and the export's notices being `logging` warnings (`core/builder.py` 37 and 79, `core/export.py` 42 and 439), the voice Decision 4 takes;
- `source_recipe` among the leaf contract's declared members, and a part's `uniq_id` taking no recipe (`node/base.py` 726-730).

Measured for the review, with the scripts and outputs in `evidence/`:

- the faces' indices past the slots vary between runs of Blender on the unchanged master, three runs giving 11, 4 and 10 objects (`stray.py`, `stray-1.json` to `stray-3.json`);
- Blender's own conversion to sRGB differs from the IEC curve by one level at 25 of 1001 values (`srgb.py`, `srgb.json`).

Read and not run again by the reviewer: the proposing agent's renders of the slot and output rules, its count of the car's 227 parts (which agrees with `skins.py`, where `Panel.__init__` gives every panel a colour unless `None` is passed), and the revising agent's run showing a recipe moves no name.

Decided by agents in this proposal and its review, none of it ruled by the pilot, and to be told to him:

- the four findings named above;
- an assembly's look no longer reaches a Blender part whose object has a material;
- every Blender part built before this change is read by Blender once more on its next build, and that build fails on a machine without Blender;
- the surface is read from the output Blender's real-time renderer takes;
- an object with a second slot no face uses is refused its surface, with words that say what to do;
- a report is said on every build that shows the file's surface, not only when Blender ran;
- a dimmed part keeps its coat's reflection and its sheen (the viewer's change).

Both changes validate under `--strict`. The planning commit follows this paragraph.

**Review of the records and the gate, 21 December 2026 (the orchestrating agent; task 8.5).** The implementation's two reviews are in `evidence.md` (the framework's part) and in the viewer change's `evidence.md` (the viewer's). At this one the manual's pages, the upgrading note, the two decision records, the architecture paragraphs, the changelog bullets, the contract skill and its test were read against the code, and the tables were judged as follows. Every decision here is an agent's.

- **Changed at this review.**
  - The warning for several materials said "a boolean modifier adds its cutter's". Measured in Blender 4.0.2 on a cube cut by a cube of another material: the fast solver and the exact solver with its materials by index leave the one slot, and the exact solver with its materials set to Transfer gives two. The words now say "a boolean modifier whose materials are set to Transfer adds its cutter's", the test pinning them red first (four parts of `test_slots_holding_several_materials_give_no_surface`), and the design's quotation follows.
  - The viewer's scenario "A lacquered panel beside its uncoated twin" said the panel's highlight "is crisper", which no test holds and one picture of many shows. It now says what `test_a_lacquered_panel_differs_from_its_twin` holds: the panel differs from its twin, on average, by more than one look drawn at two places does. Changed in the viewer's baseline and in its archived delta alike.
  - The manual: a sheen's roughness matters only above a weight of 0, as its tint does; two paragraphs rewrapped.
- **The gate**, read in its logs. The framework's whole suite: 2 failed, 5665 passed, 35 skipped, the two failures and the skips the base's. After the change of words above, `tests/test_blender_surface.py`, `tests/test_blender_node.py` and `tests/test_leaf_contract_reach.py`: 135 passed; the docs structure, exports and release-record tests with the two structure tests: 103 passed. The studio's suite: 21 failed, 471 passed, 29 skipped, the 21 because its frontend is not built on this bench. The strict manual build was the applier's, on the workspace's environment, without a warning. Both packages validate under `--all --strict` (59 and 21).
- **The identity table.** Compared again at this review from `evidence/catalogue-base.json` and `evidence/catalogue-after.json`: the fourteen bodies that load keep their SHA-256, version and warnings, the car's among them at its unchanged head; `enigma-i` fails to load both ways for its own reason. Accepted.
- **The load comparison.** Compared again at this review, row by row: 191 rows, each with the outcome and last line of the last cycle's, but for `3DPrintedClocks/wall_clock_42`, timed out then and loaded now in 108 s against the loader's deadline of 120 s, and loaded in 109 s on the clean base. The row is the deadline's, as the last cycle found. Accepted.
- **The car's record.** Version 17; 226 of the 227 Blender parts show their file's surface, the dome lamp's lens keeping its class's own `color`; thirteen surfaces with the plan's counts, Ivory plastic at 6 for that lens; no report while preparing or publishing; 11.67 s to prepare the 227 in a fresh directory, an upper bound of the one rebuild; the model references the build's; the car's repository as it was found. Accepted.
- **The viewer's pictures of the car's copy**, looked at beside the build's from the same two views. The glass is clear and the cabin is seen through it: the pleated bench, the wheel, the door cards. The paint is deeper, with gradients where the body turns to the light. The chrome reads as dark polished metal, which is the first cycle's lighting, reported and not changed. The lacquer is not seen apart from the paint's lower roughness: under the viewer's plain surroundings the coat is faint, as the scratch model measured. Shown to the pilot.
- **Left as found.** The evidence scripts find the package one directory short once archived, as the last cycle's do.

To be told to the pilot beside the decisions listed above: the coat is faint and the sheen plain to see; the chrome is dark; the first export of the viewer's fixtures, 4.9 MB, stays in this branch's history at `d623de96` unless he has it rewritten or the branch squashed.
