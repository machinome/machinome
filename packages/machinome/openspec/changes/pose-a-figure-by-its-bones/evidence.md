# Evidence

Paths are relative to `packages/machinome/` unless they name a package. Blender is 4.0.2, Python 3.12.3, no graphics card.

## 1. The bench

`git status` clean at `e9472c3b` on the branch `figures`; `.venv/bin/python` present; `blender --version` 4.0.2.

## 2. The base, before any source change

### 2.1 What the unchanged source builds

A script kept outside the repository built and exported, with the source of `e9472c3b` unpacked from `git archive`, over copies of the fixture projects whose modification times are fixed: parts of `tests/blend_project` (`Shelf`, `Wing`, `MirroredWing`, `Skin` of `handed.py`, `Painted`), the flexible `Engine` of `tests/flexible_project`, `Car` of `tests/layer_export_project` whole and its layer `brakes`, and the tutorial's fifth counter, which `docs/_exports/counter-05` holds. `hung` is an assembly of five rigid `BlenderNode` parts over objects of `figure.blend` and `figure_refused.blend` that hang on a skeleton: `Body`, `Shirt`, `Subdivided after`, `Preserving volume` and `Unweighted`. SHA-256, model by model (an export's STL files are the build's):

```text
d7c7c8ef429cfb0ad86f39e80a1f89b3057f951ac0452ae773be5f5d44639c50  shelf/build/blend_project/trio-__Front_,_blend_project_parts.py__-4203253b3aa0.stl
b370cb50f634ba38c0f341362602f895d4f61bc88aa7da3ded2803249345597b  shelf/build/blend_project/trio-__Front_,_blend_project_parts.py__-4203253b3aa0.surface.json
087eda5d779593106916c28062b4141c5fc62466ceda0e92515086bf6ba44543  shelf/build/blend_project/trio-__Rear_,_blend_project_parts.py__-908bd4f0e005.stl
485e208e288a8b70eba3fefa7f0efe67c089787555642c97f6fdcceb4b6946e4  shelf/build/blend_project/trio-__Rear_,_blend_project_parts.py__-908bd4f0e005.surface.json
8f84c0134994e52a82675c807081d592a8277ae8630e636ce96fa6f1d19209e4  shelf/export/manifest.json
8d705ed347c346462c51f06b274a4325c7a0b0cd4f10b67f96288ed56ee98e4d  wing/build/blend_project/single-__Wing_,_blend_project_parts.py__-defac0566427.stl
c2b92b8156c351e7f63f51d258d4c8826dffd62f27e0dad70be26c8cb1fdb39c  wing/build/blend_project/single-__Wing_,_blend_project_parts.py__-defac0566427.surface.json
7eda07757619ba744c193ae41d938486150015b9fa96731ce282d41334e672fa  wing/export/manifest.json
7bac05a65c51558028435a2759051638a54504922c2028df354c9e8cdb771b24  mirrored_wing/build/blend_project/single-__MirroredWing_,_blend_project_parts.py__-658bb4d21235.stl
c2b92b8156c351e7f63f51d258d4c8826dffd62f27e0dad70be26c8cb1fdb39c  mirrored_wing/build/blend_project/single-__MirroredWing_,_blend_project_parts.py__-658bb4d21235.surface.json
74f0c17fc2554dd11864da673fa175a593de92c257bfae46f0419de58755cb98  mirrored_wing/export/manifest.json
8d705ed347c346462c51f06b274a4325c7a0b0cd4f10b67f96288ed56ee98e4d  handed/build/blend_project/single-__Skin_,_blend_project_handed.py__,left=False-23ce7f423945.stl
c2b92b8156c351e7f63f51d258d4c8826dffd62f27e0dad70be26c8cb1fdb39c  handed/build/blend_project/single-__Skin_,_blend_project_handed.py__,left=False-23ce7f423945.surface.json
d66600b99d2c4783ec02e19fc8a59b39982173c1cdfc185b611e92f1a6ebd12f  handed/export/manifest.json
47db585433284a9a0299c9f49af283402a1482d93912dd69284f116d5229aad4  painted/build/blend_project/surfaces-__Painted_,_blend_project_surfaces.py__-9cafbb6ffd79.stl
8ad78b3f012e0909110b922c5d311f1e951ce84680ce82b8638c4c700ce748f5  painted/build/blend_project/surfaces-__Painted_,_blend_project_surfaces.py__-9cafbb6ffd79.surface.json
11b8e1809347bee6e00ea1b0c42bdef0d75c995b978da3cc5be03b63b80e8c42  painted/export/manifest.json
f6627f446e684e4d26e029a7de3ae22041e8b15771aec9b11b05687bf461ebdf  engine/build/flexible_project/spring-Retainer-4d4beb05cb06.brep
77104c4db73f5f23cac228016342dc4308b1b04058293be8c8b9471709e31321  engine/build/flexible_project/spring-Retainer-4d4beb05cb06.stl
0bd510f4ab20ad804e8c5a1e6c73bfbc6fb6f5dd10b4d48a65bcf0eebbaefa48  engine/export/manifest.json
8128097620c35b8fea9947c87c18367582d37b480a23498d68b56fd47f23a8ad  car/build/layer_export_project/car-Bumper-4abb51afe704.scad
ef46f1034ae68530cbc62d1d1aebdb2c2514a88c6c52c49ac46867fbe917bc78  car/build/layer_export_project/car-Bumper-4abb51afe704.stl
3ca788031fe0c0958ced47e98e65daeb22abfce1a849e6439c40593f34f6aba9  car/build/layer_export_project/car-Drum-1d506926a257.scad
a62961146454fc352c1124b38f5dd4c3bf43704a91bb1dd00f6884151562417b  car/build/layer_export_project/car-Drum-1d506926a257.stl
e9fe3b36d255260021efb34bf33fe9ec37c2b3afdd89758c14397b790d10cfbf  car/build/layer_export_project/car-Glass-82c268188cd6.scad
61bae24cd173ff728c88006560a537dfbb7c950c58003ea4370a3608c4b26e3b  car/build/layer_export_project/car-Glass-82c268188cd6.stl
b7a887b900f38a9eedcb4ec0b60ee4d89b6172a9ac7c85fd2104430cff419aba  car/build/layer_export_project/car-Hose-5ffdfd6dc15c.scad
a22a60f2a7f774a2a0fb3dbc60b92264d3a2a844a0f0eda5043912546d50341f  car/build/layer_export_project/car-Hose-5ffdfd6dc15c.stl
8737d908bb75b3a3ef23cd1bdfa85ac9acdfede94ee7f5ad68fecc335312575a  car/build/layer_export_project/car-MarkedDrum-1ba4d80b6b2b.brep
bd67e7356b24d334cb4b73bb766fda2a7e62cdf0ef874105f857d6edfdd29d43  car/build/layer_export_project/car-MarkedDrum-1ba4d80b6b2b.marking-mark.stl
21ad422a04db5e5f4bc21d5a57f04143fcd629a35bec4dc94ad20d9d999902dc  car/build/layer_export_project/car-MarkedDrum-1ba4d80b6b2b.stl
1d98f8f2c7e056eeca64de138fc543db2d7af6254488f7d2b2e4303585ac1ce0  car/build/layer_export_project/car-PedalArm-7aebf10e9627.scad
c10a196cf50465b44d3a94b72330eeab6eea9b11d5878c12bedd49abe9d67e6b  car/build/layer_export_project/car-PedalArm-7aebf10e9627.stl
d7e1732531824b552aa8830725708e197088aeda7d2d668b4ccb3e947a736d56  car/build/layer_export_project/car-Pipe-3725dbfedcd5.scad
981323b7f81ca1da13f3852569f871e31baa6939247739771a0b81e458cbb5f8  car/build/layer_export_project/car-Pipe-3725dbfedcd5.stl
2f9780d7e80a2bbae2ec70fddbeab804a29e85835ebce77f0b68394146215840  car/build/layer_export_project/car-Shell-a733285486d5.scad
1a764daa9842fa805b82b7bb41e0c42ba7ae7a0b74477f77e495b13fa4a5cb85  car/build/layer_export_project/car-Shell-a733285486d5.stl
3616bcf5e7b89167dd74a041620e387277b6d513c03ea331bfe552874dc69896  car/build/layer_export_project/car-Shoe-c7b74ef28d7f.scad
f374242dfd4524e4d8498a463bb6965b215f089ddd799f1d1fafa76bf503895e  car/build/layer_export_project/car-Shoe-c7b74ef28d7f.stl
e2d8d332a543ad96f6ec841cc568f36fe16886e0550a96722988c7570d428eb4  car/build/layer_export_project/car-Spoiler-8e500998ea39.brep
3d5b59a03456c2f3930b59915a06b042215c43ff51f41d438310a36cb1a5f234  car/build/layer_export_project/car-Spoiler-8e500998ea39.marking-badge.stl
168d9858ecb210fb673a465ed12a787ff8e474437af361428c7dcd886865c70d  car/build/layer_export_project/car-Spoiler-8e500998ea39.stl
66f915181599cb6e7e1155ff4030dbb54f2263c52dca3be24fdc4716652ea6d4  car/build/layer_export_project/car-Tyre-48102cae8af2.scad
65969cd220ba6a8903739d0f207e8b9e166b54def1a175bdcbb7197f074c575d  car/build/layer_export_project/car-Tyre-48102cae8af2.stl
5c834885343e02414cfc7f18b86db33a6d470aefeed84dcb878e4b05e082d390  car/export/manifest.json
ceca6dc416b24878005f0c16aab3257d47a7c61c56fe07ce14716f837b37d3a6  car/layer/manifest.json
f8f8738c03b192020bd93e9fcd8a2d84df6be83b2d51a929c57ee33607b68a72  counter05/build/counter/c03_dimensions-Base,bore=8.2,post_height=36.0,post_offset=28.0-8ba03b76c773.brep
de92ce1ca97da411031af9c0417efa036b5813d70f74a76c24bf7a9227a2d53f  counter05/build/counter/c03_dimensions-Base,bore=8.2,post_height=36.0,post_offset=28.0-8ba03b76c773.stl
6a90796e2aaeebdc0e8d17559911e4e0ec11a0ed3b2585851ebcf90b47596199  counter05/build/counter/c03_dimensions-Crank,arm_height=40.0,arm_length=40.0,diameter=8.0-3f5fc2f38c14.brep
fa2986f196c269dd241a1c214ffc1ffc70b7fc8ef934167874b50f68857852a3  counter05/build/counter/c03_dimensions-Crank,arm_height=40.0,arm_length=40.0,diameter=8.0-3f5fc2f38c14.stl
551555a4bafd6c942e7464bb8b58446d0173e6f5925d8aa7192bc6038c54058f  counter05/build/counter/c04_relations-Drum,bore=8.2-ed1a79eec5ec.brep
3f5b6fa70b86a37a53e6215010ebc360a798db8b5af204403ab6748f1d173ccb  counter05/build/counter/c04_relations-Drum,bore=8.2-ed1a79eec5ec.marking-digits.stl
be75e61ae78d8f750be42f72c8a3ecc6d40559bfae72081ac3dd2052f0af03ac  counter05/build/counter/c04_relations-Drum,bore=8.2-ed1a79eec5ec.stl
3432517700595b193a078b1b8281158599c33133e3fb1b15d73102ca4e6b2357  counter05/export/manifest.json
352b6732fc06c7d45dcd77e7a87f14c8d7ccacb0a91bc1f5fcccd18d649bc645  hung/build/blend_project/figure-__Body_,_blend_project_hung.py__-9429fc3a7266.stl
db29c308b7d80cdbc0781bbe9aa30edb0690e5b6d62bb198601c565c72fd7d98  hung/build/blend_project/figure-__Body_,_blend_project_hung.py__-9429fc3a7266.surface.json
f1182eeaffea9919ded1afb85ae8eb52e3c4de1d853f03a24801e09728f6ded8  hung/build/blend_project/figure-__Shirt_,_blend_project_hung.py__-d8a364193f33.stl
143a5c7f15a199a62fff05f62fd0fab9190ef43bba704d3166529b4e5fa8b25a  hung/build/blend_project/figure-__Shirt_,_blend_project_hung.py__-d8a364193f33.surface.json
9c7977ce6b58616de5f56249d32be4f3b9cf019228ca11dc24802149a5ecbb34  hung/build/blend_project/figure_refused-__After_,_blend_project_hung.py__-ae4d3288c79d.stl
1914a3a0ee0e5587bb114c72f6282747f9e47f8ec36c87f121ab72db26b1b138  hung/build/blend_project/figure_refused-__After_,_blend_project_hung.py__-ae4d3288c79d.surface.json
09f72cecbd9f1e5bc630833d955f7983b527077c7b03a43aaf19506f4254b81b  hung/build/blend_project/figure_refused-__Unweighted_,_blend_project_hung.py__-68c8834c2d09.stl
69b6828ee21cc6f4f4594d592b0494cee840e308617963811d3a83e2dd5f17f4  hung/build/blend_project/figure_refused-__Unweighted_,_blend_project_hung.py__-68c8834c2d09.surface.json
09f72cecbd9f1e5bc630833d955f7983b527077c7b03a43aaf19506f4254b81b  hung/build/blend_project/figure_refused-__Volume_,_blend_project_hung.py__-9e0ea9e4ddbe.stl
6c5a5d4a563b5e165a72afddfc0bcccab4a40817c6f7bbd3c8df3f0384f49c26  hung/build/blend_project/figure_refused-__Volume_,_blend_project_hung.py__-9e0ea9e4ddbe.surface.json
694acb586120606dbf2cc835a70c91fdb700a35adfb83aacc38c23e7c6ca56c6  hung/export/manifest.json
```

### 2.2 The committed documents of version 17 and what writes each

| Document | Written by |
|---|---|
| `docs/_exports/counter-{01,02,04,05}/manifest.json` | `machinome export` of the tutorial's models, `docs/tutorial/counter/`, no widget, no `source` record |
| `docs/_exports/spinner/manifest.json` | the same, `tests/spinner_project/spinner.py` |
| `docs/_exports/counter-08`, `counter-09` | the same, `c08_running`, `c09_clocked`; still at versions 5 and 8, the open task 4.5 of `unify-the-simulation-model` |
| `tests/base_documents/{mate_free_arm,mated_elbow_machine,mated_shoulder_machine}.json` | `published` of `tests/test_mates.py` |
| `tests/machine_documents/{calculator,counter,pawl,pendulum,register}.json` | `published` and `normalized` of `tests/test_machine_document.py` |
| `tests/machine-corpus.json` | `tools/generate_machine_corpus.py` |
| `tests/data/expression_type_golden.json` | `tests/expression_type_golden.py` |
| `tests/fixtures/export_outside_a_repository.json` | `export` of `tests/test_export_source.py` |
| `openspec/changes/archive/2026-12-21-read-a-blend-parts-surface/evidence/car-copy.json` | an archived record; left as it is |
| `packages/machinome-movie`: `machinome/movie/js/fixtures/exports/with-a-program/`, `tests/fixtures/project/export/{counter,seesaw,two_cranks}/` | the movie's own fixture project; the companion change's |
| `packages/machinome-viewer`: `machinome/viewer/web/widget/src/machine-corpus.json`, `src/runtime/` fixtures, `tests/fixtures/` | the framework's export scripts; the viewer change's |

Digests of documents held in tests: `test_model_app.P4_SHA256`, `test_export_one_layer.WHOLE_SHA256`, `test_layers.UNTAGGED_SHA256`.

## 3. The reds

Before any source change, `.venv/bin/python -m pytest` on each file:

| File | The failing line |
|---|---|
| `tests/test_figure_declaration.py` | `ImportError: cannot import name 'Bone' from 'machinome.node.blender'` |
| `tests/test_figure_pose.py` | `ModuleNotFoundError: No module named 'machinome.node.figure'` |
| `tests/test_figure_blender.py` | `ImportError: cannot import name 'FigureNode' from 'machinome.node.blender'` |
| `tests/test_figure_scene.py`, `tests/test_figure_document.py` | `ImportError: cannot import name 'Bone' from 'machinome.node.blender'` |

A name that is not there fails every test of a file at once, so what each rule is caught by is shown by the faults of section 7.

With the figure, its bones and the `.skin` file written and no reader of the document or of the tests changed yet:

| File | The failing lines |
|---|---|
| `tests/test_figure_scene.py`, 4 failed | `FileNotFoundError: … placeholder-__Trunk…stl` in the two tests of `assertNoPairwiseIntersections` and in `assertIntersecting`; `AssertionError: bar should not intersect worker.sleeve (intersection volume 1000.0000000000001)` with a rigid STL lying at the part's name |
| `tests/test_figure_document.py`, 11 failed, 2 passed | `KeyError: 'bones'`; `KeyError: 'skin'`; `KeyError: 'bindings'`; `{'bow': 'wheel'} != {'bow': 'wheel', 'lift': 'first'}` for the input only a bone reads; `0 != 2` for the skins an export copies and a sweep keeps; `IndexError` for the lost file; `ExportLayerRefused: the layer 'coats' (Coats) of House/Shop holds no part`; `17 != 18` |

The pins of the present suite, seen red before they were corrected: `('BlenderNode', 'FigureNode', 'Bone') != ('BlenderNode',)` in `test_supported_node_types` and `test_node_root_exports_nothing`; "the blender node type (BlenderNode, FigureNode, Bone) needs …" for the absent package; two names more in `test_leaf_addresses`; seven imports of `machinome.node.figure` refused by `test_leaf_contract_reach`; `18 != 17` wherever a test names the version; the three digests of 2.2.

The manual's tests before the pages were written: `IndexError` for the section `blend-figure`, `0 != 1` for the two entries of the API reference, no row `18` in the two tables, `'FigureNode' not found` on the status page, `'37' != '38'` for the viewer's API. The studio's: none of the seven phrases of `test_a_figure_bent_by_a_blender_file_s_bones` in the skill.

## 4. The figure, its file and Blender

`tests/test_figure_declaration.py`, `test_figure_pose.py`, `test_figure_scene.py` and `test_figure_document.py` need no Blender. `tests/test_figure_blender.py` compares with what Blender gives for the same turns: `Body` (a tube with a Subdivision before its Armature) and `Shirt` (a mirrored box) at every state of `figure_posed.json`, each vertex within 0.01 mm, and the directions of their corners at rest within a thousandth.

## 5. Beside the base

The script of 2.1 on the finished source, the same fixed copies: the same file names in all nine models, every STL, `.brep`, `.scad`, marking and `.surface.json` the same bytes, and the ten documents (nine exports and the layer) the same bytes with `"version": 18` put back to `17`. The one other difference is in the `.piece-facts.json` files kept beside each STL, whose record of the STL's own inode, change time and path is of the build directory: `artifact.inode`, `artifact.ctime_ns` and `artifact.realpath` alone. Run again after 7.1.1, on the source as it is left: the same, 90 files identical, 10 documents equal but for `version`, 26 `.piece-facts.json` with those three fields.

## 6. A static picture

`machinome snapshot --viewer openscad` of the machine of `tests/blend_project/workshop.py`, at `raised=0, bow=0` and at `raised=80, bow=30`, looked at. In the first both people stand upright with the arm level. In the second both arms are raised, the trunks lean from the chest, and each shirt is stretched round the shoulder in one piece with no gap, with the hips and the grindstone where they were. OpenSCAD draws facet by facet, so the smooth body shows its facets there.

## 7. Faults, documents and measurements

### 7.1 Faults planted

Each was planted alone in a scratch copy of the two packages, the figure tests run, and the source put back. The copy unchanged: 85 passed, 49 subtests.

| Fault | Failed | Caught by, first of them |
|---|---|---|
| The turns of the bone above left out | 11 | `test_figure_pose` `test_a_turned_bone_carries_the_bones_attached_to_it`; `test_figure_blender` `test_every_vertex_stands_where_blender_puts_it`, 1203.9 mm away |
| Two turns of a bone in the other order | 5 | `test_figure_pose` `test_two_turns_of_one_bone_are_a_parts_two_turns`; the same Blender test, 216 to 276 mm |
| The weights not made to sum to one | 2 | `test_figure_pose` `test_the_four_largest_weights_share_one` |
| A modifier after the Armature accepted | 1 | `test_figure_blender` `test_each_setting_by_its_name`, `Subdivided after` |
| The saved pose read and not the rest position | 13 | `test_figure_blender` `test_a_saved_pose_and_an_action_are_not_read`; every state against Blender, 374 to 376 mm |
| A normal carried by the matrix and not its inverse transpose | 3 | `test_figure_pose` `test_a_normal_turns_by_the_inverse_transpose`; the two tests of directions against Blender |
| `_fast_geometry` reading the STL at a part's name | 2 | `test_figure_scene` `test_a_rigid_mesh_left_at_its_name_is_not_measured` |
| The skin's name taking the class | 1 | `test_figure_blender` `test_it_is_not_the_classs` |
| The turns missing from `_position_reads` | 1 | `test_figure_document` `test_an_input_only_bones_read_places_the_figure` |
| The skin not spared by the sweep | 3 | `test_figure_document` `test_the_build_names_and_spares_the_files` |
| A part known as a figure's only when it is linked | 20 | `test_figure_scene` `ReadFirstTest`, all twelve of its tests; `test_its_mesh` among them, with and without a rigid mesh at the part's name |
| A part read first and its figure not rendered | 6 | `test_figure_scene` `test_where_the_figure_places_it` |
| The figure rendered again at each reading | 2 | `test_figure_scene` `test_a_reading_places_nothing`, 1055 for 555 at the second reading |

The last three were planted after the tests of a part read first were written (7.1.1), when the four files of tests that need no Blender passed whole: 79 passed, 34 subtests.

### 7.1.1 A part read before its figure is linked

Found by a test of a project that uses this tree: `Pessoa(name="Pessoa").corpo.mesh`, on a figure nothing had been asked of, took the rigid path. The part became a figure's only in `_link_children`, which nothing had called; `bone.mesh` links, so a bone read first had hidden it. `ReadFirstTest` in `tests/test_figure_scene.py` asks each thing of a fresh figure first, once with nothing at the part's rigid name and once with a mesh of 400 mm there. Red, before the source changed, 21 failed:

- the mesh, with nothing there: `FileNotFoundError: … 'placeholder-__Sleeve_,_blend_project_figures.py__-14959f95f8a9.stl'`; with the rigid mesh there, silent and wrong: `-200.0 != -12 within 4 places`;
- `rigid`: `True is not false`; `stl` gave the file and was not refused;
- `present()`: `0 != 1 : []`, no posed mesh published;
- `assertNotIntersecting` with a bar clear of the garment: `Bar should not intersect sleeve (intersection volume 1000.0000000000002)`, and the same missing file with nothing there;
- `build_stls()` of the part alone wrote the rigid STL.

The same tests found two faults beside it. A figure whose `render()` reads a port was rendered again at each `bone.mesh`, and every reading moved its parts once more: `1055.0 != 555`. A bone's mesh asked in the figure's own `render()` ended in `RecursionError`.

Now `Figure.__init__` gives each declared `BlenderNode` part its figure and `rigid = False`, on the instance. It judges nothing: every refusal is still made when the parts are linked, `test_a_figure_is_refused_when_read_and_not_when_constructed`, and no file is opened and no process started. Measuring a part renders its figure at rest when nothing has, as `bone.mesh` does, so both stand where the figure's `render()` places them. The parts are kept as last linked, and a reading renders nothing twice. A bone's mesh in the figure's own `render()` is refused with a `StructureError` that says where to ask it; a part's mesh is given there, at rest and as far as it is placed. A `BlenderNode` standing by itself is rigid as before.

A part that a figure's `__init__` makes by hand, and does not declare, is known as the figure's only when the figure is first rendered: before that nothing tells it from a rigid part of something else kept in an attribute.

### 7.2 The documents made again

Everything of the table of 2.2 that is this package's, with what the table names, but for two things. `docs/_exports/counter-08` and `counter-09` stay at versions 5 and 8: `c08_running` and `c09_clocked` declare `Time.running()`, which the source refuses, so nothing can export them until the open task 6.1 of `unify-the-simulation-model` writes the tutorial again; the task 4.5 there says so. The archived `car-copy.json` stays as it was recorded.

Of every document made again only `version` moved: nine lines in `tests/base_documents`, `tests/machine_documents` and `tests/data`, 62 in `tests/machine-corpus.json`, five in `docs/_exports`. In `tests/data/expression_type_golden.json` the digest of the document moved with it and the bench's commit. `tests/fixtures/export_outside_a_repository.json` with `18` put back to `17` is the committed file. The three digests held in tests: with the version put back in the bytes hashed, each test passed on the old digest; then the new ones were written. `test_material_document`'s twelve recorded digests of version-17 documents stay, compared with the version put back.

### 7.4 Measured

On this machine, an AMD Ryzen 9 5900X seen as 16 processors, shared, its load average 24 during the runs. One figure of 20 declared bones, 19 of them turned, over one body of 13,002 vertices and 26,000 triangles, each vertex on two bones; a file of 2.5 MB made by a script for the purpose.

| | |
|---|---|
| One bending in Python, the motions of the bones included | 2.8 ms, the median of 20; 5.2 ms in a second run on the source as it is left, the load average 28 |
| `bone.mesh` for the twenty bones, the first time in a process | 144 ms, 143 ms the second run; the twenty pieces all closed |
| The same at another state | 24 ms, the median of 10; 23 ms the second run |
| `machinome build` from nothing, Blender's run included | 4.2 to 4.7 s, three runs |
| `machinome build` with nothing to do | 2.9 to 3.0 s, three runs, most of it the start of the command |
| The `.skin` file | 989,448 bytes |

## 8. The manual

`sphinx -b html -n -W --keep-going`, with the theme read from the workspace's own environment, for the bench has none: the pages build, and the strict run ends on 41 warnings, none of a page or a docstring of this change. They are of names the source no longer has and the manual's pages still print (`machinome.simulation.clocked.Clocked`, `Sim.move`, `RampProgram` and the like), of the two documents left at versions 5 and 8, of the docstrings of `LeafNode.time` and of `Sim`, and of two links to a page `clocked`; the first group is the open task 6.1 of `unify-the-simulation-model`. The section "A figure that bends", the two entries of the API reference and the version table were read as built. The page's example was run on the fixture's file, with a lever added and the bone's name changed to the file's: the test passes.

## 9. Departures from the design

- **A declared part is the figure's from the figure's construction** and not from its linking, where Decision 4 puts it; the judging and the refusals stay in the linking (7.1.1).
- **A bone's mesh asked in the figure's own `render()`** is refused; the design did not say what it does there.
- **The currency of a `.skin` file** is asked through a small private object, `_SkinSource`, that borrows the node base's own functions, and not through the part: `_tracked_digest` folds in the class's `source_recipe`, which Decision 9 keeps out of this file.
- **`holds` takes a third argument,** the function that says which object a part declares: the core names the file by it and must not read `blend_object`.
- **Vertices that stand in one place with the same bones and weights are welded.** The rigid part of the same object is welded when it is admitted as closed, so an object it admits would otherwise be refused in a figure.
- **`open_edges` counts every edge that does not join exactly two triangles,** not only those of one.
- **The message for an open mesh** moved to a function both paths call, `_not_watertight`; its text and the rigid path's behaviour are as they were.
- **`present()` gives no geometry for a turn that follows animation time,** as `FlexibleNode.present` does.
- **The mapper of skin paths is `skin_path(node, artifact)`,** the artifact being the core's to name.
- **The fixture's machine and script** are in `tests/blend_project/`, beside the files they read, and the posed vertices are computed where the export is, in one run.
- **The manual says of older versions what it said:** its pages still describe the documents of 1 to 17 as produced by their content, which is the open task 6.1 of `unify-the-simulation-model`; this change adds that the current source publishes 18 for every model, and corrects the sentences it touches.

## 10. Tests run

On the source as it is left, in this package unless named. None is a complete suite: those are task 9.1.

| | |
|---|---|
| `test_figure_declaration`, `test_figure_pose`, `test_figure_scene`, `test_figure_document` | 79 passed, 34 subtests |
| Those with `test_figure_blender`, `test_blender_node`, `test_blender_surface` and `test_supported_node_types`, Blender 4.0.2 run | 244 passed, 4553 subtests |
| Every test file this change touches, with the files of tests of documents, exports, leaves, builders, materials, layers, the viewer's seam, assertions, flexible parts and declarations | 1701 passed, 1 skipped, 14592 subtests, 4 failed |
| The viewer's `test_figure_drawing` and `test_figure_capture`, in the browser over the fixture made last | 10 passed, 14 subtests; its `src/figure.test.ts` 64 passed |
| The studio's `test_state_color_contract`, `test_frame_precision_contract`, `test_documentation`, `test_runtime_profiles` | 45 passed, 273 subtests |
| The movie's `test_repository` and `test_fixtures`; `export.test.mjs` and `take.test.mjs` | 101 passed, 1 skipped; 35 passed |

Of the four failures one was this change's: `test_flexible_document` still held the version to 17. It holds it to 18 now, and passes with `test_document_drivers`, 42. The other three are `StepTest` in `test_material_declaration`, `MissingSourceFile: … 'step_project/two_products.step'`: git ignores that file, and `test_step_node` writes it, which runs after `test_material_declaration` in the order of the names. With `test_step_node` first both files pass, 95. This change touches neither, and the files `test_step_node` wrote here were removed after.

The skip is `test_web_viewer_capture`'s photograph through the installed viewer, which wants `MACHINOME_WEB_SNAPSHOT_E2E=1`; with it that file passes whole, 23.

The fixtures of the viewer that name `serializer.py` or `figure.py` in a receipt, `state-color`, `conditional`, `materials`, `coat` and `figure`, were made again by their own producers after the last change of a source: in the first four only the receipt's digest of `serializer.py` moved. No test waits for the viewer's half any more.

## 11. The review

Eight more faults were planted one at a time, other than the thirteen of the tasks, with the five `test_figure_*` files run on each. Seven were caught: the skins taken for leftovers by the build's cleaning, a figure's bones lost where one layer joins two groups, an input only bones read not seen as read, normals turned without the inverse transpose, the turns left out of the shared bindings, a figure's parts counted among the machine's leaves, and an export that does not copy the skins.

One was missed: the fourth weight of a vertex ignored when it is bent. No body of the tests had a vertex on more than two bones. `test_all_four_bones_of_a_vertex_move_it` holds it now, and fails with the fault. The viewer had the same gap; its record says how it was closed.

## 12. The suites

Each suite was run once on 24 December 2026. The framework's ran in one process. The others ran at the same time as one another, their files split between processes, which the task did not foresee: it asked for one at a time.

| Suite | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| framework | 5368 | 6 | 35 |
| studio | 497 | 1 | 24 |
| mechanics | 204 | 0 | 0 |
| skills | 47 | 0 | 0 |

The viewer's and the movie's are in their own records. The seven failures were run again on this branch and on `unified-model` at `06979b1d`:

- `test_cli_lazy_imports`, `test_a_build_dispatch_loads_no_store_module`: this change's. `node/figure.py` imported `Rotation` at its head, and `node/operations.py` imports trimesh, so `machinome build -h` loaded the mesh library. `Bone.rotate` imports it when it is called now, as `base.py` does. The file passes, and so do the five `test_figure_*` files and the viewer's two, run again after it. The whole suite was not run again.
- `test_material_declaration`, three of `StepTest`: they read `two_products.step`, which `test_step_node` writes later in the same run. With the file there they pass on both.
- `test_tutorial_counter`, two: the tutorial still writes `Time.running()` and `dt`, which `unify-the-simulation-model` removed. They fail on both.
- the studio's `test_first_delivery_reports_last_pending_status_on_readiness_timeout`: it waits 0.05 s for a process to answer. It failed three times of three on both.

The skips are those of an absent runtime or tool: FreeCAD, build123d 0.14, networkx, JSCAD, a vendor's STEP file, and the browser tests that a variable turns on.

`test_figure_blender` and `test_figure_declaration` write the same Blender fixtures, and fail when they run at the same instant in two processes. One after the other they pass.
