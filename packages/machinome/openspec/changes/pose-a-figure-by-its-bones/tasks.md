Three changes make one cycle: this one, the viewer's `draw-a-figure` and the movie's `serve-a-figures-parts`. They are planned, committed, merged and archived together.

Paths are relative to `packages/machinome/` unless they name a package. `<bench>` is `machinome/WTs/figures`. Tests run from `packages/machinome` with `<bench>/.venv/bin/python -m pytest`, one heavy job at a time. Nothing is installed. No project's test suite is run: the mill is the coordinating agent's.

Each red (the test, the command, the failing line) and each number goes into `evidence.md` as its task ends. For each rule, a test fails when that rule alone is taken out; where that is not certain the removal is planted, run and put back, and listed with the test that caught it.

## 1. Establish the cycle

- [x] 1.1 (Reviewer) Review the three changes. Run `openspec validate <change> --strict` in `packages/machinome`, `packages/machinome-viewer` and `packages/machinome-movie`. Commit the planning artifacts alone.
- [ ] 1.2 Check the bench: clean, the branch `figures`, `.venv/bin/python` present, `blender --version` 4.0.2.

## 2. Record the base before any source change

- [ ] 2.1 Build and export, on the unchanged source, a model of rigid `BlenderNode` parts (`tests/blend_project/`), one of flexible parts, one with layers and the counter of `docs/_exports`. Keep the SHA-256 of every STL, surface file and document, and the names of the files.
- [ ] 2.2 List every committed document of version 17 with what writes it: `docs/_exports/`, `tests/base_documents/`, `tests/machine_documents/`, `tests/machine-corpus.json`, `tests/data/expression_type_golden.json`, `tests/fixtures/export_outside_a_repository.json`, the viewer's `tests/fixtures/` and the movie's fixtures. Task 7.2 works from this list.

## 3. Tests first, seen red

- [ ] 3.1 `tests/blend_fixtures.py`: `figure.blend`, its `figure_posed.json` and the refusal objects (design, Decision 11), described in the module's docstring. `tests/blend_project/figures.py`: the figure and part classes that read them. Extend the stand-in for Blender of `tests/test_blender_node.py` with the second reading, so what needs no Blender is tested without it.
- [ ] 3.2 `tests/test_figure_declaration.py`, no Blender: the two names and where they are imported from; a bone under any attribute, inherited, replaced, from a mixin; every `TypeError` of the spec; a turn refused in `render()`, from a parent's `simulate()` and outside a simulation; the children refused; constructing with no `blender` on `PATH`; no new public attribute on `FigureNode` or on the node base.
- [ ] 3.3 `tests/test_figure_pose.py`, no Blender, on hand-made arrays: the motion of a chain of bones, two turns of one bone against a part's same two calls, the four largest weights, a turn that is gone at the next instant, `bone.mesh` (closed, no triangle shared, all present, the tie, the empty bone), a part's own placement after its bending.
- [ ] 3.4 `tests/test_figure_blender.py`, with Blender: the posed `Body` and `Shirt` against `figure_posed.json` within 0.01 mm; the saved pose and action not read; units, scale and mirrored winding; the corners' normals of the smooth `Body` and the flat, mirrored `Shirt` against Blender's; each refusal of the file by its message; a misspelt bone with the list; one run for a file's rigid and figure parts; two figures sharing one file; the lost, the stale and the unused `.skin`; a class that asks for a closed mesh beside one that does not, over one object.
- [ ] 3.5 `tests/test_figure_scene.py`: no piece; a complete production profile; the three whole-machine checks with a figure through a part, and still failing for two parts that overlap; `assertIntersecting` with a figure's part posed, a rigid STL of the same name lying in the build directory.
- [ ] 3.6 `tests/test_figure_document.py`: `bones`, `turns`, `skin`; `bindings` shared with an operation; an input read only by a bone; the export's files, once each; one layer; the sweep; version 18; a model without a figure equal to the record of 2.1 but for `version`.
- [ ] 3.7 Run 3.2 to 3.6 and keep the red output.

## 4. The figure and its bones

- [ ] 4.1 `machinome/node/figure.py`: `Figure`, `FigureBone`, a figure's own bone and its turns (Decisions 1 to 3).
- [ ] 4.2 `machinome/node/declarative.py`: collect bones and refuse them outside a figure (Decision 2).
- [ ] 4.3 The adoption of the parts and its refusals (Decision 4).
- [ ] 4.4 The posed vertices, `bone.mesh` and a part's posed mesh (Decisions 3 and 8).
- [ ] 4.5 `machinome/node/supported.py`, and the entries with their reasons in `tests/test_leaf_contract_reach.py`; correct the pins of `tests/test_supported_node_types.py`, `tests/test_node_root_exports_nothing.py` and `tests/test_leaf_addresses.py` after keeping their red.

## 5. The file

- [ ] 5.1 `worker.py`: the second reading, after everything the first one does (Decision 5).
- [ ] 5.2 `machinome/node/blender/__init__.py`: `FigureNode`, `Bone` and their docstrings, which the API reference prints; `BlenderNode`'s branch for a part that is not rigid; the refusals of Decision 6 in the node's voice.
- [ ] 5.3 The `.skin` file, its record and its currency (Decision 9). Run 3.2 to 3.4 green.

## 6. The readers

- [ ] 6.1 `test.py`: `_leaves` and `_fast_geometry` (Decision 7).
- [ ] 6.2 `core/serializer.py`: `bones`, `skin`, the slots of the turns, `DOCUMENT_VERSION = 18`, the module's docstring.
- [ ] 6.3 `core/builder.py` (paths, currency, sweep), `core/export.py`, `core/one_layer.py`, `simulation/executor.py` `_position_reads`. The capture stage is the viewer change's.
- [ ] 6.4 `present()` of a figure's part (Decision 10), and an OpenSCAD snapshot of a posed figure looked at.
- [ ] 6.5 Run 3.5 and 3.6 green. Compare with 2.1: every STL and surface file the same bytes under the same name, every document the same but for `version`.

## 7. Faults, fixtures and measurements

- [ ] 7.1 Plant and catch: the parent's turn left out; two turns in the other order; the weights not normalised; a modifier after the Armature accepted; the saved pose read; a normal carried by the matrix and not its inverse transpose; `_fast_geometry` reading a rigid STL; the skin's name taking the class; a turn missing from `_position_reads`; the skin not spared by the sweep.
- [ ] 7.2 Make every document of 2.2 again with what writes it. A document kept as a record of an older source is changed in its `version` alone, and its note says so. `docs/_exports` is the open task 4.5 of `unify-the-simulation-model` as well: do it once, and say so in both.
- [ ] 7.3 Write `packages/machinome-viewer/tests/fixtures/figure/` by a script of `tests/`, as `tests/coat_project/export_fixtures.py` writes its own: a machine of two figures over one file in two colours, an input that turns a bone, a motor, a rigid part, one figure's `Shirt` on a layer; `posed.json` with Python's vertices at three states; `receipt.json`; `README.md`.
- [ ] 7.4 Measure, on this machine, labelled: one figure of a body of some 13,000 vertices, the time of one bending in Python, of `bone.mesh` for twenty bones, of a build from nothing and of one with nothing to do.

## 8. Records

- [ ] 8.1 The manual, under `skills/write-the-manual/SKILL.md` of the workspace: a section on figures after "A part from a Blender file" in `docs/howto/imported-parts.rst` (declaring, turning from a port, testing a hand, preparing the file, what is refused, what a figure does not do); `FigureNode` and `Bone` in `docs/reference/api.rst`; the row of `docs/howto/backends.rst`; `docs/_ext/manual_extras.toml`; version 18 in `docs/concepts/publishing.rst`, `docs/reference/viewer/compatibility.rst`, `docs/project/status.rst`, `docs/project/upgrading.rst` and `docs/conf.py` 47-48. Build the manual and run its tests.
- [ ] 8.2 `HISTORY.rst`, one bullet under `Unreleased`, in the commit that lands the work, and the manual's changelog if it is not made from it.
- [ ] 8.3 The studio's `shop-skills/machinome-api/SKILL.md` (the Blender part, the document's version), its test and one bullet in the studio's `CHANGELOG.md`.
- [ ] 8.4 `packages/machinome-node-blender/README.md`: the fact of what the package gives, in place, no longer than it was.
- [ ] 8.5 The ADR in `docs/adrs/NODE/` at the next free number, "A figure is an assembly that bends and is no part of the machine", with its line in `docs/adrs/README.md`; the paragraph on Blender in `docs/architecture.md`.

## 9. Gate, record and archive

- [ ] 9.1 Run once each, one at a time: the framework's suite, the viewer's widget and Python suites, the movie's and the studio's. Report every failure and skip with its reason, beside the base's own.
- [ ] 9.2 Finish `evidence.md`: the reds, the faults, the comparison with 2.1, the measurements, the pictures looked at, every departure from the design with its reason.
- [ ] 9.3 (Reviewer) After `unify-the-simulation-model` is archived: restate 17 as 18 in the baseline requirements that name it. In the framework, those of `export`, `build-viewer-artifacts`, `cli`, `sphinx-embedding`, `state-color`, `viewer-distribution`, `viewer-seam` and `web-snapshot`; in the viewer, those of `viewer-package`, `viewer-distribution`, `layers`, `model-app` and `snapshot-capture`. Copy each from the baseline as it then is, as a MODIFIED requirement of the change it belongs to, and validate `--strict`.
- [ ] 9.4 (Reviewer) Review the work, sync, archive the three changes, validate, and commit.
