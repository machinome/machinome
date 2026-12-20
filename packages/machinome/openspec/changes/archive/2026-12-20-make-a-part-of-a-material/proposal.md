## Why

The Pobeda car (`pobeda-car-1955` in the catalogue's `engines-reconstruction` repository) cannot be seen into: its own record says "Glazing uses opaque, tinted solids" (`docs/body/README.md`), and its interior is seen only by hiding the Glazing layer. Its glass, brightwork, paint and rubber are four colour strings in `simulation/body/forms.py` (`GLASS = "#5c7b89"`, `BRIGHT = "#e1e5de"`, `PAINT = "#5288a4"`, `GASKET = "#252d30"`), told apart only by hue, because a node's `color` is six hexadecimal digits and the viewer draws every part at metallic 0.1 and roughness 0.6. The finding is recorded in the framework's `workflow/warts.md`, "Findings from the Pobeda car's glazing (19 December 2026)", with a second one beside it: a colour string that is not six digits is accepted by the export and the browser viewer and drawn grey, refused only on the OpenSCAD route. What the car does with the result, in a later cycle and in its own repository: its constants become materials and its interior is seen through its glass. No project is edited in this cycle.

The pilot ruled on 19 December 2026, in these words: "I think we need proper material implementation. and glass would be a material." "I think material can be one thing used in different contexts. a model for material. so Material would become machinome.material, model declares a material". "moving the class: keep supporting the old path with a deprecation warning." "The production layer says which technique you'll use for something, or if something is sourced or produced. The material has to be property of the model, and there may be a surface material." "I think SurfaceMaterial should be a different kind." On seeing through: "This is property of the mass. If we apply a paint, that reduces opacity (but this could also have its own opacity [...]). maybe the overall opacity must be a multiplication of both"; told that what multiplies is what each lets through, not the opacities, he answered "so, this is good", adding window film as a surface that lets light through. "Keep this fully compatible with blender." "ok, no removal of density", and of its spelling `density_kg_m3`, "ok, so just keep". "color will become deprecated. I think we can have a helper Color(hex_code) that's a simple material, with string generating a deprecation warning. declaring color is a declaration of material. two materials on the same seems a conflict." "Color implements metallic and roughness as today, new classes use blender's defaults." "let's have plain see-through." "It's okay to have some disruption, we don't need to preserve an experience that was not planned. Things will render differently and better. Let's go One lighting for all." Asked whether production should also read the model's material: "yes, stop at the move." Presented one at a time, he ratified the four look parameters by Blender's names ("ok, take from blender": `base_color`, `metallic`, `roughness`, `transmission_weight`), the helper `Color` in `machinome.material`, the internal `machinome.node.presentation.Color` left alone, and `Color(hex)` as a `SurfaceMaterial`, not a `Material`. He deferred alternatives written with `|` (`material = PLA | PETG`, factory colours) until a project brings the evidence, and struck any new behaviour of the pointer on a pane.

## What Changes

The interface is the one the pilot ratified, and nothing else: no parameter, class, keyword, method, node attribute or command option beyond it.

- **`machinome.material`**, a new module, holds three classes:
  - `Material(name, *, density_kg_m3=None, base_color='#e7e7e7', metallic=0.0, roughness=0.5, transmission_weight=0.0)`, the mass of a part. `name` and `density_kg_m3` are published since 0.8.0 and unchanged.
  - `SurfaceMaterial(name, *, base_color='#e7e7e7', metallic=0.0, roughness=0.5, transmission_weight=0.0)`, a coating: a different kind, with no density.
  - `Color(hex_code, /)`, a `SurfaceMaterial` with only a base colour, at today's metallic 0.1 and roughness 0.6.

  The four look parameters take the names, meanings, ranges and defaults of Blender's Principled BSDF. Every parameter is validated where the object is made, so a malformed colour is refused everywhere.
- **`machinome.production.material`** keeps working. Reading `Material` from it gives the same class and warns with a `FutureWarning` once at each line that reads it. Production code imports from the new module, and nothing production computes changes.
- **A node declares its material and its surface as objects found by their type**, under whatever name the project gives them, as `App` is found, through its class, its bases and its mixins. At most one of each kind is allowed. Two of one kind are refused when the class is defined, and so is a `color` beside a surface declared under another name, which is the conflict the pilot named. A material is no part of a part's identity: no geometry is rebuilt for it.
- **What a part shows:**
  - **Material only:** the part has the material's look.
  - **Surface only:** the part has the surface's look.
  - **Both:** the surface is over the material. What passes through is the product of what each lets through, the material's colour shows through the surface in the same proportion, and the finish is the surface's.
  - **Neither:** the part keeps today's colourless, normal-shaded look.

  A node that declares neither also takes the whole look of the nearest node above it that declares one, as a colour is inherited today.
- **A colour string under `color` is deprecated.** It warns with a `FutureWarning` once at each place it is written: a class body, an assignment line, a `when` call over two strings, or a computed `color`. It does not warn once per node built. It means `Color(string)` and draws and publishes exactly as before. A malformed one is refused with `ValueError` where it is written, which closes the wart. The name `color` stays the place where a surface is computed (a property, or an assignment in `simulate()`), and it now accepts a `SurfaceMaterial` or a choice of two.
- **`when(condition, a, b)` chooses between two surfaces** (`Color` included). For two `Material`s, a plain-number condition picks one, and a symbolic condition is refused: no declaration could carry a mass that changes with state.
- **The document.** A node's `color` key keeps its name and gains one form:
  - **Unchanged forms:** a look that equals a plain colour is still published as the `#rrggbb` string, and a choice between two such looks as the `{when, on, off}` of version 14. Documents that use no material therefore keep their version and their bytes.
  - **The new look object:** any other look is published as `{base_color, metallic, roughness, transmission_weight}`, and either side of a choice may be one. A document that publishes a look object declares **version 16**. This content gate stands above the gates of version 15 and 14, and the execution kind stays the payload's.
- **OpenSCAD** draws the base colour, and an alpha for what passes through. Metalness and roughness have no counterpart in OpenSCAD and are not written.
- **Records:**
  - the manual: a how-to page, the API reference, the tutorial's and the README's colour line, the upgrading page, the publishing and compatibility pages, the status page and the changelog;
  - the studio's public contract skill;
  - one bullet in each changelog touched;
  - ADR-209, written after the implementation's review.
- **Companion change:** the viewer's `draw-a-part-in-its-material` (`packages/machinome-viewer/openspec/changes/draw-a-part-in-its-material/`). It brings viewer API 34 and document versions 1 to 16, draws each look, shows glass as plain see-through, and switches a look by state.

## Capabilities

### New Capabilities

- `materials`: covers
  - `Material`, `SurfaceMaterial` and `Color` in `machinome.material`, and the old import path;
  - the declaration by type and its refusals;
  - the look a part shows;
  - the deprecation of colour strings;
  - a look chosen by state;
  - what OpenSCAD draws.

### Modified Capabilities

- `node-model`: the colour declaration accepts a surface. A string is deprecated and means `Color(string)`, and a malformed one is refused where it is written.
- `state-color`: a colour is chosen by state with `when` over two `Color`s. Two strings still work, warn, and publish the same bytes.
- `kinematics`: `when`'s kinds gain two materials of one kind. Two colour strings warn.
- `export`: version 16 for a document that publishes a look, with the forms of the `color` key. The version 14 and version 15 gates are restated so that a document carrying a look declares 16.
- `production-assets`: production takes the moved `Material`, and nothing it computes changes.
- `user-documentation`: materials are documented. The colour contract names `Color` and `when`.

## Impact

- **Source:**
  - new `machinome/material.py`;
  - `machinome/production/material.py`, which keeps the old path, and `stock.py` and `process.py`, which change their imports;
  - `machinome/node/declarative.py` (`NodeMeta`'s collection by type, beside `_collect_app`);
  - `machinome/node/base.py` (the `color` assignment hook, `_colorize`);
  - `machinome/color.py` (the string deprecation in the colour chooser, which `color_when`'s own call does not repeat);
  - `machinome/core/serializer.py` (the look's published form, version 16);
  - `machinome/math.py` (the refusal message names materials).

  The STEP node's file colour, a string its own property supplies, is left as it is and is not warned.
- **Tests:**
  - new `tests/test_material.py` and `tests/test_material_declaration.py`;
  - new `tests/test_material_document.py`, `tests/test_material_openscad.py` and `tests/materials_project/`;
  - the tests that read the old import path, define a malformed colour, pin `when`'s refusal text, the exports, the README and the docs.
- **Other packages:**
  - the studio's `shop-skills/machinome-api/SKILL.md`, its `tests/test_state_color_contract.py` and its `CHANGELOG.md`;
  - the viewer's companion change.
- **Projects:** none is edited.
  - Every model that writes a colour string keeps loading and publishing the same document, and warns. The Pobeda car warns at about 870 class bodies, the lines its two packages write `color =` in, and at one assignment line (design, "Evidence").
  - The only file in the catalogue's projects that imports `machinome.production.material` is in a worktree, `3DPrintedClocks/WTs/production`, which the catalogue walk skips.

## Authority and review

This is the third cycle of the materials campaign, on the bench `machinome/WTs/materials`, branch `materials`, stacked on the second cycle's closing commit `0b017ce7`. The pilot ordered the campaign on 19 December 2026: "Ok, orchestrate the campaign with Opus subagents". An Opus agent wrote these planning artifacts. The review of this proposal before its planning commit, and of the implementation before its closing commit, is delegated to the orchestrating agent. That is agent review under the pilot's order, not a human review of the finished text. It does not authorize integration into `main`, a push or publication; those remain the pilot's.

**Review of this proposal, 20 December 2026 (the orchestrating agent).** Read against the plan, the pilot's rulings and the bench's source; the counts of the car's colour lines (794 and 77), its one assigning line (`body/skins.py` 26) and the place the node's `App` is collected were checked again. Nothing in the artifacts was changed by the review. Every name a developer writes is one the pilot ratified; the rest is private or a refusal.

Accepted under the delegated review, each a choice the design made where the plan left room, and told to the pilot as facts of the design rather than questions that hold it:

- The `{when, on, off}` form of version 14 is extended so either side may be a look, rather than replaced; a choice of two colours keeps its bytes.
- Production's code changes only its imports, so its generic record of a `Material` now shows the four look fields beside the name and the density, and the class's new module. The reviewer considered recording the name and the density alone and did not order it: `profile.py` builds a line's identity from the same record, and a special case there would be production work the pilot's "stop at the move" did not ask for. No tracked project's production holds a `Material`.
- A node with no declaration of its own shows the whole look of the nearest node above it that has one, as a colour is inherited today.
- A part's `Material` is declared in its class body only. An instance attribute holding one is refused when the model is published, so the car's habit of choosing per instance (`Panel.__init__`) cannot silently draw a pane opaque. The car's own cycle declares the glass on its pane classes; its frames, which those classes also hold, are then chrome over glass and look as chrome does. No per-instance declaration is added; if the car's cycle finds it needs one, that is an interface to present to the pilot.
- A marking's `color` is left as it is and is not deprecated.

Reported to the pilot with these: a colour string warns once at each place it is written, which is 871 class bodies and one assignment when the Pobeda car loads; they come from about a dozen named constants in the car's `forms.py` and `stock` modules, and go when those become `Color`s in the car's own cycle. A highlighted or hovered pane of clear glass shows its highlight at a tenth of its strength. Nothing seen through glass is tinted by it.

**Review of the framework implementation, 20 December 2026 (the orchestrating agent).** The whole source diff was read, and the two readers of a node's colour (the serializer and `_colorize`) were confirmed to be the only ones in the monorepo. Decisions taken at this review, all an agent's:

- **The colour of a surface over a see-through material was wrong as proposed, and is changed** (design Decision 5, the `materials` delta). `(1 − t_S)·S + t_S·M` made dark window film on clear glass a pale grey, `#8d9191`, by mixing in the glass's near white. Each layer now counts by what it shows, so the material weighs `t_S·(1 − t_M)` and the weights are divided by their sum. Over an opaque material nothing changes. What passes through is still the product, as the pilot ruled. The viewer's fixtures were exported again.
- **`color_when` and the string warning.** The delta said `color_when` gives "its own warning and no other". Under a condition that is a plain number it returns a string, which then warns as any colour string where it is assigned or returned, at the same line. Nothing can tell that string from one written by hand, and both warnings are true, so the sentence was changed rather than the code.
- **A test outside design Decision 12's list went red** and was corrected: `test_when.py`'s pin that `when` over two strings gives no warning. It now requires that every warning is at the one line that calls `when`.
- **Faults planted.** Beside the applier's 49, 38 more were planted, one at a time: 26 were caught and 12 survived. Five of the twelve change nothing a reader can see (the condition given to the bindings pass as text or as a graph publishes the same; a channel equal on both sides written as itself; a choice of two opaque colours over a material; two economies). Seven were gaps, and each now has a test: the two clauses that decide a look is a plain colour; version 16 for one look alone and for a choice whose first side alone is a look; a choice of two strings published as written; two equal surfaces under two names; a cached getter. The last test found a defect: a string returned by a `functools.cached_property` never warned, because the look had already left the value on the instance; corrected. Five faults planted in the corrected colour rule were all caught.
- **The Pobeda car.** Loaded and published against the clean base worktree and against the bench, alternating, at one moment of its repository: the same body both ways (`05c545d1713c…`, version 14), and 12.69 s against 12.78 s of processor time, the means of six runs each, a difference inside the runs' own spread. The car warns at 873 places, 871 class statements and two assigning lines; the proposal counted one assigning line, and the second is a tuple assignment in its wiring. Its repository's `git status` was the same before and after.

**Review of the records and the gate, 20 December 2026 (the orchestrating agent; task 8.5).** The manual's pages, the two decision records, the changelog bullets, the contract skill, the press test and the cabin's control were read; the tables were judged as follows.

- **Two structure tests were red after the framework's part, and the review of that part had missed them**: it ran the files beside the change, not the whole suite. `test_core_names_no_scad.py` forbids the core to name OpenSCAD, and the helper that gives a look's colour and alpha to a description was named for it; it is now `_described_colour` (this record's earlier parts name it by its first name). `test_no_class_name_recognition.py` forbids a comparison with a string that spells a class: the refusal of two declarations now takes its two words from its caller, and the old import path's module `__getattr__` looks the name up in a table of the names it still answers. No behaviour changed.
- **The gate.** The framework's whole suite after those corrections: 2 failed, 5529 passed, 35 skipped. The two failures are the base's (`test_layers.py` X1, a browser timeout; `test_profile_documentation.py`'s released-status test), and the skips are the base's. The studio's suite gives the 21 failures it gave at the second cycle's close, all because the studio's frontend is not built on this bench.
- **The identity table.** Thirteen of the fourteen bodies of the catalogue's engines and presses keep their SHA-256 and version; the car's moved with its repository, which was being edited meanwhile, and its serialization compared in one interpreter at one moment is equal both ways, version 14. Accepted.
- **The warning table.** Every place that writes a colour string warns once; the car at 873. Accepted, and reported to the pilot as a consequence.
- **The load comparison.** Of 191 rows, 161 load; each of the 24 that fail and are not `wall_clock_42` fails on the clean base at the same stage with the same last line (compared row by row at this review). `wall_clock_42` takes 110 to 128 s on either tree against the loader's deadline of 120 s; the row is the deadline's.
- **The pictures.** The cabin's show the seat through the glass, the film as a dark tinted pane and the lens faint when off and yellow when on. The car's existing build is drawn pixel for pixel as before. The car's copy with its glass as a `Material` shows its bench, wheel, column and door trims through the windscreen and the side windows. The chrome reads as dark polished metal, which is the first cycle's lighting and is reported, not changed.
- **The test model's words.** Its docstrings said "mechanistic" and "event-driven" where the manual says "running" and "clocked"; aligned.

**Numbers at the merge into `main`, 20 December 2026 (the orchestrating agent).** While this campaign ran on its bench, the export of one layer was merged into `main` and took viewer API 33, the framework's ADR-208 and the viewer's ADR-091. At the merge the campaign's numbers moved up by one: its decision record, written as ADR-209, is ADR-210; the conditional's, written as ADR-208, is ADR-209; the viewer's, written as ADR-091 and ADR-092, are ADR-092 and ADR-093; and the viewer API that reads version 16, written as 34, is 35. The document versions did not move. The records of this change keep the numbers they were written with; the decision records, the manual, the changelogs, the specs and the tests carry the new ones.
