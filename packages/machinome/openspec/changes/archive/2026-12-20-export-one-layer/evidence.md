# Evidence: export-one-layer (framework)

Applier's record. Bench `/home/asa/devel/machinome/machinome/WTs/export-one-layer`, base `378eda83`. Tests ran on `.venv/bin/python -m pytest <file> -q -p no:warnings` from `packages/machinome`, one file at a time.

## 2.2 W1 on the base

`car.py:Car` exported whole with `export_node(widget=False)` into a temporary directory outside any Git work tree, before any source change. `manifest.json` with each `"mtime": <seconds>` written `"mtime": 0`: SHA-256 `cb0f7042dca349cbfca10442dbf808b8634571b83bab1360f675c840c4dec93f` (the same in two runs in different temporary directories). Thirteen files under `models/`, listed in `WHOLE_MODELS` of the test (eleven part meshes, two marking meshes). The manifest declares version 14, 11 pieces, no `source`, no `layer`.

## 2.3 Red on the base (`tests/test_export_one_layer.py`, 36 cases)

Run before any source change: 34 failed, 2 passed. The two that pass on the base: W1, and `test_e1_without_the_option_the_export_is_asked_for_no_layer` (a guard that the command passes no layer by default).

| Case | Failure on the base |
| --- | --- |
| E1 (3 cases) | `SystemExit: 2` (unrecognized `--layer`) / `no --layer option` |
| E2, E3, E4 | `AssertionError: machinome.core.export has no ExportLayerRefused` |
| E5 (both), E6 | `TypeError: export_node() got an unexpected keyword argument 'layer'` |
| C1-C6, D1-D5, D6 (Rig), C5 command line | `TypeError: export_node() got an unexpected keyword argument 'layer'` (the cut export does not exist) |
| C3 / C4 / D6 pure cases, `PureTest` | `ModuleNotFoundError: No module named 'machinome.core.one_layer'` |
| X1, X2 | `TypeError: export_node() got an unexpected keyword argument 'layer'` |

## 3 to 4 Green

- `tests/test_export_one_layer.py`: 36 passed, 24 subtests passed (X1 and X2 ran in Chromium, not skipped: openscad, the web viewer toolchain and Playwright's Chromium are present).
- `tests/test_layers.py` 30 passed, 1 failed (X1, see below); `test_export.py` 30 passed (after `getattr(args, 'layer', None)` in the command: a test builds the arguments by hand without it); `test_export_source` 8; `test_model_app` 44; `test_markings` 109; `test_running_document` 110; `test_clocked_document` 72; `test_state_color` 16; `test_document_drivers` 22; `test_flexible_document` 20; `test_pieces` 17; `test_persistent_piece_facts` 17; `test_clocked_publication` 12; `test_build_lock` 16; `test_clocked_identity` 9; `test_expression_graphs` 15; `test_expression_bindings` 22; `test_backend_neutral_materialization` 12; `test_builder_lifecycle` 35; `test_clocked_time` 46; `test_couplings` 184; `test_declarative_render` 20; `test_expression_corpus` 4; `test_joints` 181; `test_keyframe_reversal` 7; `test_kinematics` 6; `test_retained_coordinate_delivery` 11; `test_traversal_naming` 11; `test_time_base` 51; `test_cli` 18; `test_cli_lazy_imports` 25; `test_leaf_contract_version` 6; `test_mates` 137: all passed.
- `tests/test_layers.py::PageTest::test_x1...` fails with a timeout waiting for `.layers-app .layers-app-button`. Not this change: that fixture's app destructures `layers` from `useMachine()`, which answers `{bank, drawing}` only since the app-hooks change (the viewer's `H7` pins it), so the app throws as it renders. The test predates and ignores `exported`.
- Documentation: `test_docs_structure` 43, `test_docs_exports` 22, `test_manual_extras` 16, `test_viewer_documentation_links` 15, `test_release_records` 21 passed; the manual builds with `-b html -n -W --keep-going` and no warning, using `-D html_theme=alabaster` because the bench venv lacks `sphinx_rtd_theme`. Studio: `test_scoped_tools`, `test_runtime_profiles`, `test_state_color_contract`, `test_frame_precision_contract` pass (no test pins the `machinome-api` text I edited).

## 5.1 Mutations

Each made with Edit, run on `test_export_one_layer.py`, and undone with Edit.

| Mutation | Red |
| --- | --- |
| joined operations outer then inner | C2 (both sides), C5, D6 pure joined case |
| joined colour from the outer group | C3 (entry and pure colour case) |
| root keeps its class name | C1, C3 x2, C4 pure x2, D6 x3, `PureTest` first case |
| a group with one part joined to it | C1, C3 layers, C4 x3, C5 x3, C6 x2, D4, D6, `PureTest` |
| pieces registered during the walk for every part | D4 |
| every model copied | everything (the inventory refuses to copy an unregistered artifact, so the export raises) |
| every marking copied | D4 only (a cleaner form of the previous mutation) |
| controls left with whole paths | D6 (Rig), X2 |
| joints ignored by the cut (a joint joined below) | D6 (Rig), X2 (the pure D6 cases pass the joints in by hand, so they do not see it) |
| `layers` table read off the whole tree | C6, D2 |
| `layer` written on every export | D1, W1, X1 |
| key checked against the cut tree's table | E2, E4, E6 |

Every mutation turned something red. Afterwards `git diff` showed only the intended work and the file was green (36 passed).

## Departures

- E6 as designed cannot exist: a part that declares a layer of the key `brakes` is on the layer `brakes`, so it is not dropped by an export of `brakes`. `conflict.py` instead has `glass` declare a second `Layer('trim', ...)` against `shell`'s, both dropped for `brakes`, which is the case the design's sentence ("even when one of the two is on a dropped part") protects.
- The cut functions are `cut_tree`, `kept_parts`, `joint_groups` and `rewrite_controls` in `core/one_layer.py`, and `layer_table` in `core/serializer.py` (the read-only half of `_publish_layers`): internal names, none documented.
- A control is kept for the purpose of protecting its joint when its part is a kept part or a group holding one.
- The fixture's `Car` drivers, `pedal` (2 by default, range 0 to 10) and `steer`, are declared on the root and the root's `simulate()` places the nested nodes.
- The installed `HISTORY.rst` of the package is a symbolic link to the bench root's; the bullet is written at its target.
- Exploration: a single `python -` run (heredoc on stdin, writing nothing but a temporary directory) printed the whole export's tree before the fixture was pinned.
- Tasks 4.4, 4.5, 6.6 and 6.7 are not done: the reviewer's.

## C5 comparison

`env -C <bench>/packages/machinome <bench>/.venv/bin/python -m tests.test_export_one_layer WHOLE_DIR CUT_DIR CORRESPONDENCE.json [--drivers '{"id": value}']... [--states '{"id": value}']...`, where `CORRESPONDENCE.json` is a list of `[whole path, cut path]` name lists with the root's name left out. It prints the largest difference per assignment and overall; the defaults are always included. `compare_exports`, `world_difference` and `main` are in `tests/test_export_one_layer.py`.

## The reviewer's pass (workspace agent, 20 December 2026)

The applier was cut off once by a usage limit during the mutations of task 5.1 and resumed; its first act on resuming was to confirm no mutation was left in the source.

Read: `core/one_layer.py` whole, and the diffs of `core/export.py`, `core/serializer.py` and `manager/export.py`. Ran `tests/test_export_one_layer.py` alone: 36 passed, 24 subtests, X1 and X2 in Chromium.

Faults planted by the reviewer, one at a time, each restored:

| Fault | Result |
| --- | --- |
| a joined entry drops the inner group's layers | red: `test_c3_joined_layers_are_the_outer_union_first` |
| a joined entry takes the inner group's `mtime` only | **nothing red**: the fixture's groups share one source time, so C3 on the export could not tell the larger from either |
| the kept pieces registered in reverse child order | red: D4 |
| `kept_parts` ignoring membership inherited from a group above | red: D6 (three cases), X2 and `PureTest`'s kept-parts case |

What the reviewer changed as a result:

- Added `test_c3_the_joined_time_is_the_later_of_the_two` (hand-written times, both orders); red under the surviving fault, green on the restored source.
- Added `test_c2_pure_a_root_with_operations_keeps_them_after_its_child_s`: the fixture's root has no operations of its own, so the order at the root was untested. Green.
- Found by reading: `cut_tree` raised `TypeError` for a model whose root is itself a part on the layer (it renamed `fields`, which a part does not have). Added `test_c1_pure_a_root_that_is_a_part_is_named_by_the_label`, red with that error, and fixed `cut_tree` to name the part's entry by the label.
- The comparison's scope (`document_scope`) now holds a clocked document's `own` name at zero: the car's bindings shared with its bounds read `_own`, and resolving the bindings in order raised `KeyError` on the real document where the fixture's had none. No operation reads the name.

The file after the review: 39 passed, 26 subtests.

Pre-existing failures, confirmed on the primary checkout at `9b116991` with the workspace venv, so not this change's: `tests/test_layers.py` X1 (1 failed, 30 passed; its fixture app reads `layers` from `useMachine()`, which answers only the bank and the drawing flag since the app hooks), recorded in `workflow/warts.md`; and the viewer's `tests/test_widget_e2e.py` (3 failed, 63 passed), already in the viewer's `workflow/warts.md`.

## Tasks 4.4 and 4.5: the Pobeda car (reviewer)

From `/home/asa/devel/machinome/projects/engines-reconstruction` at `03d8ce3`, with the bench's venv, the parts current, into a temporary directory outside the project. The project's `git status --porcelain` was the same before and after both exports.

| | `machinome export pobeda_car --layer braking` | `machinome export pobeda_car` |
| --- | --- | --- |
| wall time | 21.9 s | 28.5 s |
| directory | 25 MB | 424 MB |
| parts | 144 | 4,201 |
| pieces | 55 | 1,291 |
| model files | 56, exactly those the document names | 1,297 |
| layers | 26 | 142 |
| drivers | 95 | 95 |
| version | 8 | 14 |

The cut root is named `Brake system`, holds `Axle`, `Front` and `Brakes`, and carries the four operations of `Chassis` (`t [108, 0, 95]`, `r bank`, `r trim`, `t [-108, 0, -95 + heave]`). Four joined entries: `Axle/Left · Brake`, `Axle/Right · Brake`, `Front/Left · Upright · Knuckle · Brake`, `Front/Right · Upright · Knuckle · Brake`. `drivers`, `states`, `instructions` and `animation` equal the whole export's.

The C5 property on the two documents, all 144 kept parts, the correspondence made by the reviewer's own script (the whole document's parts on the layer and the cut document's parts paired in document order, each pair ending in the same name), the states at their defaults:

| Drivers | Largest difference |
| --- | --- |
| defaults | 0 |
| `brake` 60, `hand` 24, `trigger` 1 | 0 |
| `brake` 30, `steer` 400, `front_left` 30, `left_bump` 35, `heave` 20, `bank` 2, `trim` -1.5 | 4.547e-13 |
| `hand` 12, `steer` -720, `front_right` -15, `right_bump` 40, `drop` 200, `incline` 4, `difference` 60, `front_roll` 45 | 4.547e-13 |

Opened in headless Chromium (the harness of X1, a 1400 by 900 host): the document is not refused; the handle reports API 33; `exported()` answers `{key: 'braking', label: 'Brake system'}` and is the object `layer('braking')` holds; `layers()` has 26; the assembly's root is `Brake system` with `Axle`, `Front` and `Brakes`; the car's app mounts (its heading reads "Pobeda M-20"); no page error and no console error. The picture shows the four back plates with their shoes and cylinders, the pedal, the master cylinder, the hand lever, the cables and the pipes, the flexible lines included, in place. The car's app does not read `exported` yet, so it presents its whole panel; that is the project's work, after this change.
