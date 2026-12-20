## Why

The GAZ M-20 Pobeda reconstruction (`projects/engines-reconstruction`, the model `pobeda_car`, `pobeda-car-1955/simulation/car.py`, an event-driven root with its own app) is one machine in the museum the pilot is building, and it is too complex to be read as one: its export holds 4,201 leaves (4,043 with a mesh), 696 groups, 95 drivers, 12 states and 142 layers in 424 MB (measured 20 December 2026, `workflow/ongoing/export-one-layer.md`). The pilot: "I want to make Pobeda a collection. Make simpler models of subsystems of the car, focusing on the functionalities of things", with an architecture "to avoid redundancy". A subsystem given a root of its own would need the car's behaviour written a second time: every relation and every `commits` of the car is declared in the root's class body, and an event reads only drivers and states, so the gearbox's events name the starter's drivers. The finding: the behaviour must stay written once, and what a visitor pays for is the download and the interface, not the solver (about 0.2 ms of a frame on the car). So one exhibit is the same model exported with only the parts of one layer. Today `machinome export` has no way to say that: it writes every part of the tree (`machinome/core/export.py` `export_node` 122-208, `_write_export` 211-299).

## What Changes

- `machinome export <model> --layer <key>`: the layer's key as declared with `Layer(key, label=...)`. Only the parts on that layer, by their own class or by a node above them, are written, with their meshes; the tree is cut by the rule below. Every driver, state, relation, event (`commits`) and instruction of the model stays, so the export behaves exactly as the whole model; a driver that moves nothing kept stays too. Every other layer that still has a part among those kept stays, on those parts. A key the model does not declare is refused, listing the keys it declares; a model that declares no layer is refused; a layer with no part is refused.
- The tree rule, agreed with the pilot: a part stays when it is on the layer; a group left with no part goes; a group whose only child is a group is joined to it, the names joined as `Left · Upright · Knuckle` (a space, U+00B7, a space), the operations composed in order (the node's own before its ancestors'), the layers of both kept; the root is always kept, takes the layer's label as its name, and absorbs an only-child group the same way without joining names; a group with exactly one part is left alone.
- The document of such an export carries a top-level `layer`, the key. It is absent from a whole export, which stays byte for byte what it is today. The key moves no document version.
- A `controls` entry of a running document whose part is kept names that part and its joint by their paths in the cut tree, with its operation span unchanged: a group a kept entry names as its joint is not joined to the group below it, the one exception to the tree rule. An entry whose part is not kept is left out, as an entry whose part a render omitted already is.
- The pieces inventory, the copied `models/` and the copied markings hold only what the kept parts name.
- Nothing is added to `machinome develop` or `machinome snapshot`, and no name a model writes changes: no new reserved attribute, no new public Python name. The companion viewer change gives a model's app the layer an export holds.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `export`: requirements are added for an export that holds the parts of one layer: what is kept and written, the cut of the tree, what stays whole, the controls of a running document, the top-level `layer`, the version, and the refusals.
- `layers`: "Every producer publishes the same layers" is restated so a one-layer export is the exception it is; a requirement is added for the layers a one-layer export carries.
- `cli`: "Export command" is restated with `--layer`.
- `user-documentation`: a requirement is added for the manual's account of exporting one layer.

## Impact

- Source: `machinome/manager/export.py` (the option and its refusal written as the command's error); `machinome/core/export.py` (`export_node` takes the key and passes it to `_write_export`, which serializes the whole tree, checks the key, cuts, registers only the kept pieces, copies only the kept models and markings, rewrites the controls and writes `layer`); a new module `machinome/core/one_layer.py` holding the cut and the controls rewrite as functions over the serialized document, testable without CAD; `machinome/core/serializer.py` (the walk that gathers the layer table split from the one that replaces objects by keys, so the whole tree's table is read before the cut; `serialize_node`, `document_body` and every whole document unchanged).
- Tests: a new `tests/test_export_one_layer.py` and a fixture `tests/layer_export_project/`; the existing byte pins (`tests/base_documents/`, the markings golden documents, `tests/test_layers.py` P5, `tests/test_model_app.py`) run again unchanged.
- Records: `HISTORY.rst` "Unreleased" (the framework keeps its changelog there, not in a `CHANGELOG.md`); `docs/reference/cli.rst`; `docs/howto/show-a-layer.rst`; `docs/architecture.md`; ADRs after the implementation (design "Decision record").
- Contract outside this package: `packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md` states `--layer` and `layer` under the Studio's own process (tasks 6.4).
- Dependencies: none.
- Companion: `packages/machinome-viewer/openspec/changes/export-one-layer/` (the viewer reads `layer`, answers `exported()` on the handle and `exported` from `useLayers()`, and moves to viewer API 33). Each change is tested on its own side of the document; the end-to-end proof, the car's app reading `exported`, is this change's X1 and the validation on the car.
- What the originating project does with the result: the car declares six layers, one per exhibit (Acceleration, Gears, Steering, Braking, Traction, The experience), each exported as its own document for the museum's Pobeda hall, its one app showing the exhibit's panel when `exported` names it (`machinome.org/workflow/ongoing/engineering-museum.md`). That project work is done later and is not part of this change. The validation at apply time is `machinome export pobeda_car --layer braking` run from the project with the bench's venv, changing nothing in the project.

## Ratification and review

The three interface items above (`--layer <key>` on `machinome export`; the top-level `layer`, absent from a whole export and moving no version; `exported` from `useLayers()` and `exported()` on the handle) were put to the pilot in prose by the workspace agent on 20 December 2026, with the tree rule, and ratified by him in that conversation: "ratified, proceed". He was told that nothing is added to `develop` or `snapshot` and that a driver moving nothing kept stays in the document.

These artifacts were written afterwards by a delegated agent from the plan note `workflow/ongoing/export-one-layer.md` and the source, for review by the workspace agent. The pilot has not read them.

The workspace agent reviewed both changes on 20 December 2026, under the pilot's standing delegation of that review, and settled the three points where the ratified rule met a fact of the source (design "Open Questions"): a one-layer document declares the version its own content needs, `layer` itself moving none; an unknown key is refused once the model is built; and a group that a kept control names as its joint is not joined to the group below it, which replaced the first draft's rewriting of operation spans and the refusal it needed. In the companion, the panels of a one-layer document of a model without an app list the machine's inputs unscoped (its design Decision 5), accepted as the smallest behaviour that offers no path the document lacks. The pilot is told of each in the cycle's report. The validation on the car (tasks 4.4 and 4.5) is run by the reviewer.

Standalone framework cycle in the worktree `machinome/WTs/export-one-layer`, branch `export-one-layer`, based on `main` at `9b116991`, paired with the viewer change in the same worktree. This proposal does not authorise integration into `main`, a push, publication or contact.
