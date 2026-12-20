# Evidence: make-a-part-of-a-material

On the bench `machinome/WTs/materials`, branch `materials`, above the planning
commit `e9edff39`. Part A (the applier of groups 1.2 to 6) wrote the section
"Part A"; later parts append their own sections below it. Logs named
`tests/_build_*` are in the bench's ignored build directories and are not
committed; the scripts and records under `evidence/` are.

## Part A

### 1.2 The bench

Clean at `e9edff39`, one planning commit above `0b017ce7`.
`openspec validate make-a-part-of-a-material --strict` (from
`packages/machinome`) and `openspec validate draw-a-part-in-its-material
--strict` (from `packages/machinome-viewer`): both valid.

### 2.1 The colour and conditional fixtures on the base

`evidence/fixture_bytes.py base`, record `evidence/fixtures-base.json`,
exports under `tests/_build_materials_evidence/base/fixtures/`. Every
manifest carries `mtime` and `source`, which record the machine and the
checkout; with those neutralised, as cycle 2's `ColorWhenIdentityTest` does,
all eleven manifests equal the committed viewer fixtures
(`tests/fixtures/state-color/` and `tests/fixtures/conditional/`).

| document | version | manifest SHA-256 (raw, base) | neutralised SHA-256 | equal to committed, neutralised | models |
| --- | --- | --- | --- | --- | --- |
| color_project/posed | 14 | `8ca47e3da8d7…` | `dc61b17192fb…` | yes | 1 |
| color_project/powered | 14 | `2e91bf73521a…` | `e8f68c20429b…` | yes | 1 |
| color_project/clocked | 14 | `003b8aa4d347…` | `61f049b0cf01…` | yes | 1 |
| color_project/running | 14 | `2164a8e36efc…` | `48a606f9152c…` | yes | 1 |
| color_project/invalid-clocked | 14 | `eda5311ebdd3…` | `6a5a851f19af…` | yes | 1 |
| color_project/relation-property | 14 | `b66f4769737c…` | `78480e1b852c…` | yes | 1 |
| color_project/clocked-state | 14 | `0ae6163e449f…` | `925a95b1ae6b…` | yes | 1 |
| color_project/publication-safe | 14 | `b2056db38091…` | `4534bfe92b1e…` | yes | 1 |
| color_project/publication-unsafe | 14 | `1551228265cb…` | `72821cbf4084…` | yes | 1 |
| when_project/bench | 15 | `b67d5648960b…` | `2799a09148f7…` | yes | 2 |
| when_project/lamp | 15 | `9de3b8f1f3b3…` | `dc0742ae97d9…` | yes | 2 |

The neutralised hashes of the nine colour exports are those cycle 2 recorded
(`archive/2026-12-20-choose-by-a-condition/evidence.md`, 2.1). Full hashes,
model hashes and the warnings of each export are in the record.

### 2.2 The catalogue bodies on the base

`evidence/catalogue_bodies.py base`, record `evidence/catalogue-base.json`,
log `tests/_build_materials_evidence/catalogue-base.log`. Adapted from cycle
2's `color_when_identity.py`: every model root of the three repositories'
root manifests is published, not only those reaching `color_when`, under
`warnings.simplefilter('always')`; `seconds` runs from the child
interpreter's first statement to the written body. One model at a time,
15 minutes each; none came near it. `git status --short` of each repository
was the same before and after, and `find -newer` the start marker found no
file modified under any of the three (`.git` excluded).

| repository | model | version | kind | bindings | colour objects | body SHA-256 (base) | seconds | warnings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| engines-reconstruction | pobeda | 4 | posed | 1166 | 0 | `60795934bacd…` | 7.86 | 4 |
| engines-reconstruction | pobeda_car | 14 | event-driven | 2696 | 24 | `d328c254e487…` | 16.88 | 28 |
| engines-reconstruction | r51 | 4 | posed | 179 | 0 | `85d83191b769…` | 6.71 | 4 |
| engines-reconstruction | dd671 | 4 | posed | 253 | 0 | `58a1e35752e9…` | 5.85 | 4 |
| engines-reconstruction | rx7 | 4 | posed | 4 | 0 | `7ca0c9168019…` | 6.03 | 4 |
| engines-reconstruction | otto | 4 | posed | 174 | 0 | `edc53782b816…` | 4.14 | 0 |
| engines-reconstruction | antoinette | 14 | posed | 289 | 8 | `66f37a4c0498…` | 5.77 | 52 |
| engines-reconstruction | bis | 14 | posed | 361 | 8 | `456efbab770c…` | 8.27 | 60 |
| printing-presses-reconstruction | gutenberg-1450 | 14 | event-driven | 2447 | 84 | `32d0c637ad42…` | 5.62 | 84 |
| printing-presses-reconstruction | moxon-1683 | 14 | event-driven | 757 | 24 | `44589a9a90d9…` | 4.95 | 24 |
| printing-presses-reconstruction | adams-1830 | 14 | event-driven | 400 | 9 | `b66e61f23b34…` | 4.29 | 9 |
| printing-presses-reconstruction | chandler-price-1923 | 14 | event-driven | 1059 | 29 | `38253e32fe4e…` | 4.63 | 29 |
| printing-presses-reconstruction | chandler-price-1950 | 14 | event-driven | 3809 | 30 | `52804427fefd…` | 12.34 | 30 |
| printing-presses-reconstruction | vandercook-1950 | 14 | event-driven | 11814 | 24 | `ed9cd3e0b3f6…` | 6.39 | 24 |
| enigma-i | (its one model) | — | — | — | — | — | — | 4 |

`enigma-i` does not load on this bench: `AttributeError: module 'build123d'
has no attribute 'SheetMetalParameters'`, known and unrelated to this change.
The base warnings are the projects' `color_when` `FutureWarning`s and
build123d's own `DeprecationWarning`s; each is listed with its file, line and
count in the record.

**The car's seconds on the base** (task 5.3's base): `catalogue_bodies.py
car-base --only engines-reconstruction:pobeda_car --repeat 5`, record
`evidence/catalogue-car-base.json`: 15.60, 15.79, 15.43, 16.00 and 15.50 s
(wall 16.43, 16.64, 16.27, 16.85, 16.44 s), the same body each time
(`d328c254e487…`); the first sweep's run took 16.88 s.

The records above were made by an earlier applier, stopped before it
changed any source; they were read against their scripts by the applier
who continued, found sound, and kept.

### 2.3 The suite and the catalogue's load

Changed by the reviewer (see `tasks.md`): the suite's base is cycle 2's
closing gate, and the catalogue's load runs once, after the change, in
task 8.2. Neither was run here.

### 3. The tests, red on the unchanged source

Each new test file was first run on `e9edff39` with no source changed.
`tests/test_material.py`: 38 failed, 2 passed. Thirty-three failed on
`ModuleNotFoundError: No module named 'machinome.material'`; the old path's
four failed for their own reasons:

- `test_the_importing_line_is_named`: `AssertionError: 0 != 1 : []` (no
  warning);
- `test_one_warning_for_a_line_read_twice`: `Lists differ: [] != [(2,
  'machinome.production.material is dep…')]`;
- `test_two_lines_warn_twice`: `Lists differ: [] != [2, 3]`;
- `test_the_framework_reads_the_new_path`: `Lists differ:
  ['production/process.py', 'production/stock.py'] != []`;
- `test_machinome_math_never_imports_them`: the child process failed on
  the missing module.

Of the two counted as passed on the base, one is a guard that holds before
and after, `OldPathTest::test_other_names` (`positive` is read without a
warning, an unknown name raises `AttributeError`); the other was not
listed by name on the base run, and is a test whose every failure fell
inside a subtest, which the subtests plugin counts as passed beside its
`SUBFAILED` lines (the run before the subtests were restructured counted
36 failed and 1 passed, that one being `test_other_names`). The three new production
tests in `tests/test_production.py` (`test_two_looks_of_one_name_are_two_lines`,
`test_a_material_is_recorded_whole_from_its_new_module`,
`test_a_parts_declared_material_is_not_productions`) failed on the missing
module.

`test_material_declaration.py`, `test_material_document.py` and
`test_material_openscad.py` could not be collected on the base
(`ModuleNotFoundError` at their imports). They were therefore run again
once `machinome.material` existed (tasks 4.1 and 4.2 green) and before any
of groups 5 and 6, which is where their own reasons show:

- `test_material_declaration.py`: 36 failed, 6 passed. `TypeError not
  raised` (11 tests: the refusals), `0 != 1 : []` (5 tests: no
  deprecation warning where one was expected), `Lists differ: [] !=
  [('scratch_….py', 6)]` and two more like it (no warning at the expected
  line), `ValueError not raised` (2: a malformed string in a body and in a
  mixin), `AttributeError: type object
  'Pane' has no attribute '_declared_material'` and its like (the
  records, 12), `Color(name='#222831', …) != '#222831'` and the same for
  `#ff0000` (a `Color` published as an object), and the lazy import's
  child process. That last one was found broken in the inherited test: it
  defined a node in a `python -c` program, which a node refuses
  (`OSError: source code not available`); see "Inherited tests changed".
- `test_material_document.py`: 24 failed, 6 passed. `2 != 16`, `8 != 16`,
  `11 != 16`, `15 != 16` (the version of each root), `2 != 14` (two
  `Color`s), `None != {'base_color': '#eef3f2', …}` (no look for a
  material), `SurfaceMaterial(name='chrome', …) != {…}` (a surface
  published as an object), `KeyError: 'when'` (the bindings pass taking a
  look object for a choice). The fixture identity tests passed, as they
  must on the base.
- `test_material_openscad.py`: 7 failed, 1 passed, 1 skipped (the picture
  test: OpenSCAD could not open a display). `AttributeError:
  'Color' object has no attribute 'lstrip'` and the same for
  `SurfaceMaterial` and `_SurfaceChoice` (`_colorize` takes only a string or
  a colour choice), and the pane's SCAD carrying no `color(...)` at all.
  The picture test, run under `xvfb-run -a` since this machine has no
  display: `AssertionError: -37 not greater than -37`, the pane drawn
  opaque in front of the block.

The lazy-import test, once repaired, was not seen red on unchanged
source; its rules were proved by the two removals planted below (36, 37).

### Inherited tests changed

The earlier applier's tests were read against the design and the deltas
and kept, with these changes:

- `test_material.py`: the refusal tests and `WhenTest`'s kinds test read
  the caught exception after leaving the `subTest`, so one failing subtest
  raised an `AttributeError` outside it; their assertions now sit inside
  the `subTest`. No assertion changed.
- `test_material_declaration.py`:
  - `LazyImportTest` ran its program with `python -c`, where a node class
    cannot be defined (`OSError: source code not available`); the program
    is now a file in the ignored scratch directory, run by the same
    interpreter, and also serializes and colorizes the plain model, which
    must not import `machinome.material` either.
  - `StepTest::test_a_step_part_takes_a_surface` subclassed the STEP part
    in the test module, which resolved `two_products.step` against
    `tests/` (`MissingSourceFile`); the subclass names
    `step_project/two_products.step`.
  - Added `StepTest::test_a_colour_assigned_to_a_step_part`: the STEP node
    keeps an assigned colour in a record of its own, which must not be
    refused as a material held on the instance.
  - Added `RefusalTest::test_a_computed_material_under_color` and
    `test_anything_else_under_color`: a getter returning a `Material`, and a
    `color` that is no surface, refused at publication and presentation.
- `test_material_openscad.py`: the picture test runs OpenSCAD under
  `xvfb-run -a` when there is no display, as the snapshot renderer does,
  and treats an empty picture as none; it ran instead of being skipped.
- `test_production.py`: three tests added for design Decision 3 and the
  `production-assets` delta (two looks of one name are two lines and equal
  ones one; a `Material` recorded whole as `machinome.material:Material`; a
  part's declared material is not production's).

### 4 to 6. The implementation

- `machinome/material.py` (new): the three classes; the private look
  (`_look`, `_Look`, `_LookChoice`), the mixing in linear light, the
  published forms (`_published`), the OpenSCAD colour (`_scad_colour`); the
  surface chooser of `when` (`_SurfaceChoice`); the string deprecation's
  four places and its memory; the assignment checks.
- `machinome/production/material.py`: `positive` and a module
  `__getattr__`; `stock.py` and `process.py` import from
  `machinome.material`; the tests and the two test projects too.
- `machinome/node/declarative.py`: `_collect_materials`, `_colour_string`
  and `_two`, called from `NodeMeta.__new__` after `_collect_app`.
- `machinome/node/base.py`: the two records, `__setattr__`, `_node_look`,
  and `_colorize` from the look.
- `machinome/color.py`: the string warning at the `when` call;
  `machinome/math.py`: the refusal text and `when`'s docstring.
- `machinome/core/serializer.py`: `LOOK_DOCUMENT_VERSION = 16`,
  `_publishes_a_look` first in `document_version`, `_is_choice` in the
  three walks, and `_serialize_color` from the look.

Choices made where the design left room:

- **One memory of places for lines and getters.** A line that both calls
  `when` over two strings and assigns the chosen string to `color` warns
  once, as the inherited test requires. Class bodies are remembered by
  their class, so a mixin's string warns once however many node classes
  take it.
- **The class statement is found** as the first frame that does not hold
  the class's namespace (every metaclass `__new__` holds it), so a
  project's own metaclass derived from `NodeMeta` is passed over too. The
  warning is raised with `warnings.warn_explicit` at that line.
- **The alpha** is `round(1 - 0.9 * t, 12)`, so the table reads 1, 0.73
  and 0.1 rather than `0.09999999999999998`; 1 is written as the integer
  it always was.
- **A choice of two plain colours** writes `_ColorChoice.rgb()`'s own text
  by calling it; any other chosen look writes each channel and the alpha
  as `when` over the two sides, a channel equal on both sides as the
  number.
- **A value held on the instance that is the node's own `color`** is not
  refused: the STEP node's setter keeps an assigned colour under
  `_declared_color`.
- **Any other value under `color`** (a `Material` from a getter, a tuple)
  is refused with `TypeError` at publication and presentation, as the
  `node-model` delta's "any other non-None value SHALL be refused" asks;
  the design named the place only for strings and `Material`s.
- **A node double of the suite** (`CurrentNode`, `NodeDouble`), which is no
  node class, has no records; the look reads them with a default. The
  first run of the touched test files found this: 19 failing results
  (17 failed, 2 subtests) in `test_builder_lifecycle.py`,
  `test_persistent_piece_facts.py`, `test_expression_bindings.py` and
  `test_source_generation.py`. Run alone, those four files gave 4 failures,
  each `AttributeError: type object 'CurrentNode'` (or `'NodeDouble'`)
  `has no attribute '_declared_material'`; after the default, the four
  files passed (88 passed), and the second run of all the touched files is
  below.

### 5.2 An existing test that went red, outside design Decision 12's list

`tests/test_when.py::ColorWhenIdentityTest::test_the_same_classes_written_with_when_publish_the_same`
(subtest `fixture='posed'`): `AssertionError: Lists differ:
[('…/tests/test_when.py', 582)] != []`. Cycle 2 pinned that `when` over two
colour strings warns nothing; this change makes it warn once at its line,
as the `state-color` and `kinematics` deltas require. The design lists
`tests/test_state_color.py` "where it asserts no warning for a string",
which stayed green, and `tests/test_when.py` only for its refusal text,
whose pin is not exact and stayed green. Not adjusted; reported. The
smallest correction would expect one warning at line 582, the `m.when`
call inside the test's `with_when`, for the first fixture only.

`tests/test_state_color.py` passed whole. The refusal text of `when` now
names materials; no existing test pins it exactly.

### 5.3 The car's seconds

`catalogue_bodies.py`, label `car-5.3` (after groups 4 and 5, three runs)
and `car-after` (after group 6, five runs); records
`evidence/catalogue-car-5.3.json` and `evidence/catalogue-car-after.json`.
`seconds` is from the child interpreter's first statement to the written
body. The base is 2.2's five runs.

| source | runs (s) | wall (s) | body |
| --- | --- | --- | --- |
| base `e9edff39` | 15.60, 15.79, 15.43, 16.00, 15.50 | 16.27 to 16.85 | `d328c254e487…` |
| after groups 4 and 5 | 12.18, 12.00, 13.23 | 12.87, 12.77, 14.04 | `d328c254e487…` |
| after group 6 | 15.60, 14.57, 14.08, 14.58, 14.94 | 14.83 to 16.49 | `90ab729444ab…` |

The medians are 15.60 s on the base, 12.18 s after group 5 and 14.58 s
after group 6; one run after group 6 (15.60 s) equals the base's median.
Nothing here shows growth of the 2 % the design set as the stop. This is
not a controlled
comparison and is not offered as one: the runs were taken at different
times on a shared machine, and between the second and third rows the car's
own repository was being edited by someone else. Its `git status` before
the third row lists ten modified files under `pobeda-car-1955/simulation`
(none before the second), and a studio was writing its `_build/` and
`.cache/systems/studio.log` while the third row ran; the body differs from
the base's by new `exhibit_*` layers. Neither the script nor this applier
wrote in the project.

### The car's colour-string warnings

From the `car-5.3` run (the project as at the base): 901 warnings, of
which 24 are the base's `color_when` warnings and 4 build123d's own, as on
the base; and 873 colour-string warnings, each at its own place, each
once:

- 871 class statements (every one a line beginning `class `), 796 under
  `pobeda-car-1955/simulation` counting the two below and 77 under
  `gaz-m20-1955/simulation`;
- 2 assigning lines: `body/skins.py` 26 (`self.color = color`, the panels'
  `__init__`, warned once although hundreds of panels are built through
  it) and `electrical/wiring/hardware.py` 18 (`self.radius, self.bend,
  self.color, self.points = …`), a tuple assignment the design's text
  search for `self.color =` did not count.

No getter was warned there: the car's lamps return `color_when`'s choice
under the symbolic document.

### The documents that use no material keep their bytes

- `evidence/fixture_bytes.py after`, record `evidence/fixtures-after.json`:
  the eleven exports of `tests/color_project` and `tests/when_project` have
  the base's version, raw manifest SHA-256 and neutralised SHA-256, every
  model's SHA-256 is the base's, and each still equals the committed
  fixture, neutralised. The only difference is new warnings: the colour
  string assigned at `color_project/model.py` lines 26, 45, 103 and 112
  (the string `color_when` chose under a plain condition, assigned to
  `color`) and `when_project/model.py` 127 (`when` over two strings).
- `evidence/serializer_identity.py` (written for this, since the car's
  repository was moving): one interpreter publishes a model's tree with
  this change's `color` serialization and with the one it replaced, on the
  same source at the same moment, as text and as graph values, and
  compares. `pobeda_car` (4897 nodes, 4201 with a colour), `bis` (2778,
  2501) and `gutenberg-1450` (262, 225): equal, both ways, version 14 now
  and then.
- `git status` shows the committed corpora, `tests/fixtures/state-color/`
  and `tests/fixtures/conditional/` unmodified; no corpus was regenerated.

### 6.3 The viewer's fixtures

`python -m tests.materials_project.export_fixtures` wrote
`packages/machinome-viewer/tests/fixtures/materials/` (`posed`, `running`,
`clocked`, version 16 each, with their payloads, ten models each) and
`receipt.json`; `README.md` there was written by hand, as the other two
fixture directories' are. The export warns that the installed viewer reads
documents 1 to 15, as it must until the companion change. Exported again
on the final source (after the node doubles' default): the manifests'
SHA-256 were unchanged (`posed` `b43b116896ae…`, `running`
`6674a971e084…`, `clocked` `d61874fd7c77…`); the receipt's source hashes
follow the final `material.py`. `fixture_bytes.py after` was also run
again on the final source, with the same result as above.

### Faults planted

After group 6, each rule was taken out alone with the editor, the material
tests run (`test_material.py`, `test_material_declaration.py`,
`test_material_document.py`, `test_material_openscad.py`, the picture
test deselected except for fault 19), and the source restored before the
next. `git diff` and a search for the planted forms afterwards found
nothing left.

| # | rule taken out | caught by |
| - | --- | --- |
| 1 | a name must be non-empty text | `RefusalTest::test_a_name_that_is_not_nonempty_text` (8 subtests) |
| 2 | a density must be finite and positive | `RefusalTest::test_a_density_that_is_not_finite_and_positive` |
| 3 | a base colour is kept in lower case | `ClassesTest::test_glass`, `MoreRowsTest::test_a_surface_that_equals_a_plain_colour_is_the_string` |
| 4 | `Color` lower-cases its colour | `ColorTest::test_case_does_not_matter`, `StepTest::test_a_colour_assigned_to_a_step_part`, `MoreRowsTest::test_a_colour_on_glass_is_the_colour_opaque`, `VersionTest::test_two_colours_alone_are_version_14_with_color_whens_bytes` |
| 5 | a bool is not a number from 0 to 1 | `RefusalTest::test_a_number_out_of_its_range` |
| 6 | `Color` is at metallic 0.1 | `ColorTest::test_a_colour_is_a_surface`, two `MoreRowsTest` plain-colour tests |
| 7 | two `Material`s are not chosen by state | `WhenTest::test_a_material_does_not_change_with_state` |
| 8 | a surface chosen by state is not chosen again | `WhenTest::test_a_surface_chosen_by_state_cannot_be_chosen_again` |
| 9 | a line warns once (the memory of places) | `ColourStringTest::test_fifty_panels_through_one_line`, `test_one_line_that_assigns_what_when_chose`, `test_when_over_two_strings` |
| 10 | a class body warns once (the memory of bodies) | `ColourStringTest::test_a_plain_mixins_body` |
| 11 | the framework's own lines are not warned | `ColourStringTest::test_color_when_gives_exactly_its_own` |
| 12 | the framework's own getter is not warned | `StepTest::test_a_step_parts_own_colour_does_not_warn` |
| 13 | colours are mixed in linear light | `LookTableTest::test_window_film_over_glass`, `ScadTextTest::test_a_film_over_glass` |
| 14 | transmissions multiply | `MoreRowsTest::test_transmissions_multiply`, `test_a_surface_that_lets_everything_through_shows_the_material` |
| 15 | the finish is the surface's | 8 tests of `test_material_document.py`, `test_chrome_over_steel` among them |
| 16 | a material held on the instance is refused | `RefusalTest::test_a_material_on_an_instance`, `test_a_surface_on_an_instance` |
| 17 | the node's own colour record is not refused | `StepTest::test_a_colour_assigned_to_a_step_part` |
| 18 | a string is published as written | `ColourStringTest::test_a_string_publishes_as_written`, `MoreRowsTest::test_a_string_over_a_material_is_published_as_written` |
| 19 | OpenSCAD's alpha is `1 - 0.9 × t` | `ScadTextTest::test_a_pane_of_glass`, `test_a_film_over_glass`, `test_a_chosen_look_writes_each_channel_and_the_alpha`, `PreviewTest::test_the_block_shows_through_the_pane` |
| 20 | two plain colours keep `_ColorChoice.rgb()`'s text | `ScadTextTest::test_a_choice_of_two_colours_is_unchanged` |
| 21 | a `Material` assigned to `color` is refused | `RefusalTest::test_a_material_assigned_to_color` |
| 22 | a colour assigned beside a declared surface is refused | `RefusalTest::test_a_colour_assigned_beside_a_declared_surface` |
| 23 | a computed `Material` under `color` is refused | `RefusalTest::test_a_computed_material_under_color` |
| 24 | any other value under `color` is refused | `RefusalTest::test_anything_else_under_color` |
| 25 | a getter's string warns | `ColourStringTest::test_a_getter` |
| 26 | a getter warns once | `ColourStringTest::test_a_getter` |
| 27 | the surface kind of `when` is registered | 14 tests across the four files |
| 28 | a class body's string is validated | `ColourStringTest::test_a_malformed_string_is_refused_where_it_is_written`, `test_a_malformed_string_in_a_mixin` |
| 29 | a node base's string is skipped in its subclasses | nothing: the memory of bodies already keeps the subclass from warning, so this early return is an economy with no visible effect; kept and said so in its docstring |
| 30 | a `Material` under `color` in a body is refused | `RefusalTest::test_a_material_under_color` |
| 31 | two materials are refused | `RefusalTest::test_two_materials` |
| 32 | two surfaces are refused | `RefusalTest::test_two_surfaces`, `test_two_surfaces_one_from_a_mixin` |
| 33 | a colour beside a declared surface is refused | `RefusalTest::test_a_colour_property_beside_a_surface`, `test_a_colour_string_beside_a_surface` |
| 34 | a framework node type's own `color` is not a second surface | `StepTest::test_a_step_part_takes_a_surface` |
| 35 | one object under two names is one declaration | `RefusalTest::test_the_declared_surface_itself_under_color_is_one_surface` |
| 36 | a class imports `machinome.material` only for a string | `LazyImportTest` |
| 37 | publication imports it only when a colour needs it | `LazyImportTest` |
| 38 | an assigned string is validated | `ColourStringTest::test_a_malformed_string_is_refused_where_it_is_written` |
| 39 | an assigned string warns | `ColourStringTest::test_fifty_panels_through_one_line` |
| 40 | `when` over strings warns | `ColourStringTest::test_when_over_two_strings`, `test_when_over_two_strings_symbolic` |
| 41 | the look gate stands above the conditional gate | `VersionTest::test_a_look_beside_a_conditional` |
| 42 | a choice with a look side is gated at 16 | `VersionTest::test_a_choice_with_a_look_side_alone_is_16` |
| 43 | the bindings pass reads only a choice | `VersionTest::test_the_bindings_pass_reads_a_look_object_as_no_expression` and two more |
| 44 | the conditional walk reads only a choice | `VersionTest::test_the_bindings_pass_reads_a_look_object_as_no_expression` |
| 45 | the colour-choice gate reads only a choice | nothing, and nothing can: any document with a look object is gated at 16 first; the change keeps the three walks reading the forms apart, as the design asks |
| 46 | the old path warns once per line | `OldPathTest::test_one_warning_for_a_line_read_twice` |
| 47 | the old path warns at the reading line | the three `OldPathTest` warning tests |
| 48 | an attribute counts at its first holder only | `DeclarationTest::test_a_subclass_replaces_under_the_same_name`, `test_none_or_anything_else_removes_it` |
| 49 | the framework's records are no declaration | the same two tests |

### The test files that read what the change touches

The whole suite is the later gate's. Run here instead: every test file of
`packages/machinome/tests` whose text names `color`, `colour`,
`serialize_node`, `document_version`, `export_node`, `_colorize`,
`production`, `NodeMeta`, `_declared_app`, `_declared_layers`, `StepNode`
or `marking`: 88 of the suite's 258 files (the list is the `grep -l` of
those words; `test_cli_lazy_imports.py`, `test_docs_exports.py`,
`test_docs_structure.py`, `test_when.py`, `test_when_engines.py`,
`test_when_openscad.py`, `test_state_color.py`, `test_step_node.py`,
`test_markings.py`, `test_snapshot.py` and the four new files among them).

- First run (before the node doubles' default): 24 failed, 2684 passed,
  31 skipped, 10126 subtests passed in 483 s; the 19 failing results of
  the node doubles described above, and the three below.
- Second run, on the final source, with `-W ignore::FutureWarning` to keep
  the log short (the tests that count warnings set their own filters):
  **3 failed, 2705 passed, 31 skipped, 10239 subtests passed in 519 s.**
  - `tests/test_layers.py::PageTest::test_x1_the_exported_page_shows_one_layer_through_its_own_app`:
    `playwright TimeoutError: Page.wait_for_selector: Timeout 90000ms
    exceeded`, and
    `tests/test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`:
    `'current source' unexpectedly found`, the base's two (cycle 2's gate),
    rerun alone with the same lines.
  - `tests/test_when.py::ColorWhenIdentityTest::test_the_same_classes_written_with_when_publish_the_same`,
    reported under 5.2.
  - The 31 skips: 26 `test_bent_sheet.py` (build123d 0.10.0 on OCP 7.8.1.1
    lacks the sheet-metal operations), 2 FreeCAD (`MACHINOME_FREECAD_ROOT`
    not set), 2 `test_step_assembly.py` (vendor STEP not present), 1
    `test_web_viewer_capture.py` (`MACHINOME_WEB_SNAPSHOT_E2E` not set),
    each one of the base's reasons.
  - `test_docs_exports.py` and `test_docs_structure.py`, which design
    Decision 12 expects red once the records are written, are green: the
    records (group 7) are not written yet.

Last, on the final source: the four new files with `test_production.py`,
`test_state_color.py` and `test_vet_assertions.py`: 237 passed, 255
subtests passed, the picture test included; `openspec validate
make-a-part-of-a-material --strict`: valid.

### Open points for the reviewer

- `test_when.py`'s pin of no warning for `when` over two strings (5.2):
  correct it, or rule otherwise.
- A string that `color_when` chose under a plain condition and that is
  assigned to `color`, or returned by a getter, warns as a string at that
  place, beside `color_when`'s own warning (the colour fixtures show it at
  four lines, each the `color_when` line). The deltas say `color_when`
  "SHALL give its own warning and no other"; read strictly of
  `color_when`'s call it holds, but its user sees two warnings at one line
  when the state is numeric. Nothing distinguishes that string from one
  written by hand.
- The car warns at 873 places, not 872: its wiring's tuple assignment is
  the second assigning line.

## Review of Part A (the orchestrating agent, 20 December 2026)

Run from `packages/machinome` on the bench's interpreter. The fault
script and its outputs are the reviewer's, kept outside the repository.

### Faults planted by the reviewer

Each planted alone, the eight files `test_material.py`,
`test_material_declaration.py`, `test_material_document.py`,
`test_material_openscad.py` (the picture test deselected),
`test_production.py`, `test_state_color.py`, `test_when.py` and
`test_when_openscad.py` run, and the source restored and checked by hash.

| fault | first run | after the tests added |
| --- | --- | --- |
| a look is plain whatever its transmission | survived | `MoreRowsTest::test_a_plain_colours_finish_that_lets_light_through_is_a_look` |
| a look is plain whatever its roughness | survived | `MoreRowsTest::test_a_plain_colours_metallic_at_another_roughness_is_a_look` |
| `Color`'s roughness 0.5; the defaults' roughness, base colour, metallic and transmission, each | caught | |
| the look gate ignores the second side | caught | |
| the look gate ignores the first side | survived | `VersionTest::test_a_choice_whose_first_side_alone_is_a_look_is_16` |
| the look gate does not descend | caught | |
| the look gate ignores a look alone | survived | `VersionTest::test_one_look_chosen_by_nothing_is_16` |
| the condition always given as text | survived | nothing can: the bindings pass publishes the same from the text; `VersionTest::test_a_colours_condition_shares_the_documents_bindings` pins what is published |
| a choice's string side not as written | survived | `MoreRowsTest::test_a_choice_of_two_strings_is_published_as_written` |
| the mixing weights swapped; a clear surface keeping its colour | caught | |
| a material alone opaque; a surface alone opaque | caught | |
| a declared surface ignored for the look | caught | |
| a cached getter not read | survived | `ColourStringTest::test_a_cached_getter`, which also found the defect below |
| the getter read though the instance holds the colour | survived | an economy; the guard is gone with the defect's correction |
| a channel equal on both sides written as a choice | survived | an economy: `c ? a : a` |
| OpenSCAD's opaque alpha as 1.0; a choice's alpha dropped | caught | |
| a mixin's material not collected | caught | |
| one declaration judged by equality, not identity | survived | `RefusalTest::test_two_equal_surfaces_are_still_two` |
| a mixin's string not warned | caught | |
| an assigned surface not checked | caught | |
| OpenSCAD and the serializer ignoring a material without a colour, each | caught | |
| a material's colour not validated; a factor above 1; a zero density | caught | |
| the `when` warning attributed one frame too far | caught | |
| the old path answering any name | caught | |
| a chosen surface over a material ignoring the material | caught | |
| a chosen colour over a material ignoring the material | survived | nothing can: both sides are opaque |
| the two sides of a chosen surface swapped | caught | |
| `Color` without its own equality | survived | nothing to catch: it inherits its base's |

**The defect:** a colour string returned by a `functools.cached_property`
never warned, because the look read the value first and the getter was
then skipped as "the instance holds it". The getter is now read off the
class whatever the instance holds.

After the colour rule's correction (design Decision 5), five faults in it
(the material weighing as if opaque; the weights not divided; a clear
surface keeping its colour; the weights swapped; the getter not warned)
were all caught, by `MoreRowsTest::test_a_film_over_steel_shows_the_steel_through`,
`test_a_film_over_a_half_clear_material`,
`test_a_clear_surface_over_clear_glass_is_the_glass`,
`LookTableTest::test_window_film_over_glass`, `test_the_lens` and the
OpenSCAD film tests.

Last runs: the eight files, 266 passed; `test_step_node.py`,
`test_builder_lifecycle.py`, `test_expression_bindings.py`,
`test_source_generation.py`, `test_persistent_piece_facts.py`,
`test_cli_lazy_imports.py`, `test_markings.py` and
`test_vet_assertions.py`, 300 passed.

### The Pobeda car against the base, at one moment

Loaded and published by the applier's child script, the framework taken
from the clean base worktree `WTs/materials-base` (`e9edff39`) through
`PYTHONPATH` and from the bench, alternating, six runs each; processor
seconds of the child (user and system), since the machine was shared and
the wall seconds moved by several seconds between runs.

| source | processor seconds | mean | body | `FutureWarning`s |
| --- | --- | --- | --- | --- |
| base | 12.49, 12.85, 12.85, 12.77, 12.43, 12.77 | 12.69 | `05c545d1713c`, version 14 | 24 |
| bench | 12.76, 12.93, 12.76, 12.47, 12.91, 12.87 | 12.78 | `05c545d1713c`, version 14 | 897 |

The same body both ways. The difference of the means, 0.09 s (0.7 %), is
inside the spread of either row. `git status --short` of
`engines-reconstruction` was the same before and after.

## Part B

Written by the applying agent of the records, the gate and the archive,
20 December 2026, on the bench above `f3e783b4`, nothing committed. Run
from `packages/machinome` on the bench's interpreter unless said.

### The scratch model gains one control

Owed by the viewer's review (its design Decision 4: a press on a control
seen through a pane). `tests/materials_project/model.py`: `RunningCabin`
replaces its knob with `PushKnob`, an assembly holding the chromed `Knob`
as `cap` on `push = Prismatic(axis=(0, 1, 0))`, driven by
`Cabin.switch.drives(knob.push, ratio=2.0)`, and declares
`instructions = {'Switch on': Instruction({'switch': 1.0}, duration=0.5)}`
and `controls = {'press knob': Button(knob.cap, 'Switch on')}`, as
`tests/running_project/machine.py`'s `Columns` declares a press. A control
needs a running root and a part posed by a coordinate the run owns
(`test_controls.py`: `NotRunning`, `Unposed`), so the knob takes a joint;
no interface was added and `Cabin` and `ClockedCabin` are unchanged.

- `tests/test_material.py tests/test_material_declaration.py
  tests/test_material_document.py tests/test_material_openscad.py
  tests/test_production.py`: **204 passed, 161 subtests passed**; nothing
  went red.
- `python -m tests.materials_project.export_fixtures`: the running
  document gains the instruction, the control table, the coordinate
  `knob.push` and its law, and its knob becomes the assembly `knob` (no
  look) over the leaf `knob/cap` (the chrome look), on the same model file;
  the posed and clocked documents differ only in their `mtime` fields.
  Manifests `posed` `663eff7f…` (was `5d6830f7…`), `running` `d85ff485…`
  (was `8847cdfe…`), `clocked` `c89aa59f…` (was `66a43dde…`); the
  receipt's model hash follows. The viewer's tests against it, and the
  press test with its planted fault, are in the viewer's evidence, Part B.

### 8.3 The car's constants tried as materials, in a copy

`evidence/car_copy.py` (written for this task), record
`evidence/car-copy.json`, log `tests/_build_materials_evidence/car-copy.log`.
It copies into the ignored `tests/_build_materials_evidence/car/` the
repository's root `pyproject.toml`, `pobeda-car-1955/simulation` and
`gaz-m20-1955/simulation` with the two package roots' `__init__.py`,
leaving out `__pycache__`, and applies the design's recipe in the copy,
each edit checked to apply exactly where expected or the script stops:

- `body/forms.py`: `PAINT` `SurfaceMaterial("paint", base_color="#5288a4",
  roughness=0.3)`, `BRIGHT` `SurfaceMaterial("chrome",
  base_color="#e1e5de", metallic=1, roughness=0.05)`, `GASKET`
  `SurfaceMaterial("rubber", base_color="#252d30", roughness=0.9)`, `GLASS`
  `Material("glass", base_color="#5c7b89", transmission_weight=1)`. The
  design gave no look values: these are the applier's, the car's own
  colours with the scratch model's paint and chrome finishes and a matt
  rubber; the glass keeps the car's own hue.
- `FixedGlass` (`body/skins.py`) and `MovingGlass` (`body/doors/panes.py`)
  declare `material = GLASS`.
- The panes given `color=GLASS` are given `color=None`: **five** lines, not
  the design's four (`shell/screen.py` 12 and 13, the two halves of the
  divided windscreen; `shell/crown.py` 64; `doors/panes.py` 53 and 70). The
  design counts the screen's two halves as one entry (its "11-12").

**Departure:** the design links the car's `coachwork` directory. The link
was tried first and refused: `ValueError: Panel declares blend_source =
'…/car/pobeda-car-1955/coachwork/pobeda-body.blend', … but
/mnt/data/machinome-projects/engines-reconstruction/pobeda-car-1955/coachwork/pobeda-body.blend
lies outside the project at …/car`. A node refuses a source outside its
project, and a link resolves outside the copy. The one file the panels
read, `coachwork/pobeda-body.blend` (73 MB), is therefore copied.

The copy's `pobeda_car` was loaded in a fresh interpreter, working
directory the copy, no bytecode, `SOLID_BUILD_DIR` and `TMPDIR` under
`tests/_build_materials_evidence/car-build/`, and published without
geometry with the build's own model-path function (`os.path.relpath(
stl_file, get_build_dir())`): **version 16, clocked, SHA-256
`861d638ffad0…`, 4897 nodes, 20.1 s.** Its 4043 model references, by node
path, are **equal** to those of `_build/pobeda_car/viewer.json` (version
14, SHA-256 `9c46a1ea…`, read only). The body is
`tests/_build_materials_evidence/car-copy/viewer.json`.

Its looks: eleven see-through parts, each `{base_color: '#5c7b89',
metallic: 0, roughness: 0.5, transmission_weight: 1}`: the windscreen's
two halves, the backlight, and each of the four doors' light and quarter
glass. The chrome is 87 nodes' look object (`#e1e5de`, metallic 1,
roughness 0.05), the paint 41 nodes' (`#5288a4`, roughness 0.3), the
rubber 29 nodes' (`#252d30`, roughness 0.9); every other colour is still a
string, as the copy left the car's other constants. The divider, the door
frames and caps, held by the glass classes, are chrome over glass and
opaque.

Its warnings: 892, of which 24 `color_when` and 4 build123d's, as on the
base, and **864 colour-string places, each once**: 862 class statements
(787 under `pobeda-car-1955`, 77 under `gaz-m20-1955`, counting the two
lines below) and the two assigning lines of Part A (`body/skins.py` 26,
`electrical/wiring/hardware.py` 18). Nine class bodies fewer than the
car's 871: those whose colour is now a surface.

`git status --short` of `engines-reconstruction` was recorded by the
script before and after its run and was the same: six modified files
under `pobeda-car-1955/simulation/app/` and eight untracked entries,
someone else's edits, as found. The viewer's picture (c) of this body is
in the viewer's evidence, Part B.

### 7.1 The manual

Pages, under `skills/write-the-manual/SKILL.md`: the new how-to
`docs/howto/materials.rst` ("Give a part its material", in the How-to
toctree after markings); `reference/api.rst` (the section "Materials" with
the three `autoclass` entries, its "State-selected color" a subsection
teaching `when` over two `Color`s, the production paragraph naming
`machinome.material` and what production's records show, the "Choosing"
example with `Color`); `tutorial/01-part.rst`'s colour sentence and the
counter modules `c01_part.py`, `c02_input.py`, `c03_dimensions.py`,
`c04_relations.py` and `readme.py` (`Color(...)` and its import; the
marking's `color='#ffffff'` left a string); `README.rst`'s one colour line,
in place; `howto/backends.rst`'s "Colour"; `project/upgrading.rst` (a new
first part, "Upgrading from Machinome 0.9 to the current source": a
colour string, `color_when` and the old import path, before and after
each); `concepts/publishing.rst` and `reference/viewer/compatibility.rst`
(format 16; the compatibility table also gains the row for 15, which
cycle 2 left out); `docs/conf.py` (`source_viewer_api = '34'`,
`source_document_versions = '1 to 16'`); `project/status.rst`;
`project/changelog.rst` and `HISTORY.rst` (one bullet each under
`Unreleased`). The committed tutorial exports under `docs/_exports/` were
not regenerated: a `Color` of a lower-case string publishes the string's
bytes.

Where each limit is said, once: glass is a class's, nothing seen through
it is tinted and there is no refraction or reflection of the scene, the
faint highlight, the press that lands on the pane, and OpenSCAD's colour
and alpha in the how-to; a marking's string on the upgrading page;
production's records in the API reference.

**Red first.** `tests/test_docs_structure.py::MaterialsDocumentationTest`
(new: the how-to in the toctree with its spellings; the three
`autoclass` entries and the "Materials" heading; no reader page, counter
module or README teaching a node's colour as a string or `when` over two
strings, the upgrading page and the changelog's released part excepted;
the upgrading page's three mappings; format 16 in the two tables with the
substitution, `machinome.material` on the status page) on the unchanged
pages: **25 failed, 2 passed** (subtests counted), each for its reason
(`'howto/materials' not found`, `0 != 1` for each `autoclass`,
`howto/backends.rst teaches a colour string: "color = '#"` and its like
in the counter modules, the README and the API reference's two `when`
lines, `'machinome.production.material' not found` on the upgrading page,
`Regex didn't match: '\n   \* - 16\n'`). After the pages:
`tests/test_docs_structure.py tests/test_docs_exports.py
tests/test_release_records.py tests/test_viewer_documentation_links.py`
**107 passed, 7016 subtests passed**; `tests/test_tutorial_counter.py`
**3 passed** (every chapter builds and its companion tests pass with
`Color`). The viewer's
`tests/test_documentation.py::test_release_facts_stay_separate_from_current_source_capability`,
red at `'33' == '34'` before `conf.py` moved, **passed**;
`tests/test_documentation.py tests/test_bundle.py tests/test_cli.py`
(the viewer's version pins) 32 passed.

**The strict build**, `python -m sphinx -b html -n -W --keep-going -E
docs docs/_build/html`, log `tests/_build_materials_evidence/docs-build.log`:
build succeeded, no warning. The bench's venv has no `sphinx_rtd_theme`
(`ThemeError: no theme named 'sphinx_rtd_theme'`, tried first), so, as in
cycle 2, it ran on the workspace's `.venv/bin/python` (Sphinx 9.1.0 and
the theme), `docs/conf.py` putting the bench's packages first, so autodoc
read the bench's `machinome.material`. The how-to and the three classes'
entries were read in the built HTML.

### 7.2 The studio

`shop-skills/machinome-api/SKILL.md`: a paragraph "Materials and
surfaces" before the state colour, which now teaches `when` over two
`Color`s and names `when` over two strings as deprecated; the class
attributes line (`color = Color('#RRGGBB')`, a string deprecated); the
`when` kinds in "Choosing by state"; the STEP node's colour "no `color`
and no surface". `tests/test_state_color_contract.py` gains
`test_a_part_s_material_and_surface` and
`test_a_colour_string_and_the_old_path_are_named_only_as_deprecated`. Red
on the unchanged skill: **9 failed, 5 passed** (`'from
machinome.material import' not found` and the seven other phrases, and
the class-attributes line with no "deprecated" near it); green after:
**5 passed, 11 subtests passed**. One bullet in the studio's
`CHANGELOG.md`.

### 8.1 The gate

**The framework's whole suite**, `pytest -q -rfs -p no:randomly
--ignore=tests/_build_materials_evidence` from `packages/machinome`, log
`tests/_build_materials_evidence/suite-after.log`: **4 failed, 5527
passed, 35 skipped, 14527 subtests passed in 1168 s.** The first run,
without `--ignore`, stopped at collection (`ModuleNotFoundError: No
module named 'simulation.test_car'`): pytest collected the car's
`test_car.py` from the copy of 8.3 under the ignored evidence directory.
No other `tests/_build*` directory holds a test file, so the option
excludes only that copy.

Against the base (cycle 2's closing gate: 2 failed, 5395 passed, 35
skipped):

- The base's two, with the base's lines:
  `tests/test_layers.py::PageTest::test_x1_the_exported_page_shows_one_layer_through_its_own_app`
  (`playwright TimeoutError`) and
  `tests/test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`
  (`'current source' unexpectedly found` in `docs/project/status.rst`).
- **Two new, caused by the change's source, not adjusted** (this part
  changes no source):
  - `tests/test_core_names_no_scad.py::TheCoreNamesNoScadTest::test_no_module_outside_the_allowed_zones_holds_the_word`:
    `machinome/material.py` 598-599 (`_scad_colour` and its docstring) and
    `machinome/node/base.py` 1095-1096 (`_scad_colour`): the core may not
    name SCAD outside its allowed zones.
  - `tests/test_no_class_name_recognition.py::NoClassNameComparisonTest::test_no_core_module_compares_a_class_name_to_a_string`:
    `machinome/node/declarative.py` 1242 `noun == 'Material'` and
    `machinome/production/material.py` 28 `name != 'Material'` (the old
    path's `__getattr__`): ADR-166 forbids comparing a class name to a
    string in the core.
  Neither file was among the 88 Part A ran, nor among those the review
  ran.
- The 35 skips are the base's, with the base's reasons: 26
  `test_bent_sheet.py` (build123d 0.10.0 on OCP 7.8.1.1 lacks the
  sheet-metal operations), 4 FreeCAD (`MACHINOME_FREECAD_ROOT` not set), 2
  `test_step_assembly.py` (vendor STEP not present), 1
  `test_connectivity.py` (networkx not installed), 1
  `test_jscad_integration.py` (jscad CLI not installed), 1
  `test_web_viewer_capture.py` (`MACHINOME_WEB_SNAPSHOT_E2E` not set).
- 132 more tests pass than on the base: the change's new tests and the
  documentation test of 7.1.
- No run died of "Too many open files".

**The studio's suite**, `pytest -q -rfs -p no:randomly` from
`packages/machinome-studio`, log
`tests/_build_materials_evidence/studio-suite.log`: **21 failed, 470
passed, 29 skipped, 431 subtests passed in 248 s.** The 21 are cycle 2's,
for its reason, the studio's frontend not built on this bench so the
floor's server cannot start: 18 `tests/test_floor_api.py` (`condition did
not become true: <urlopen error [Errno 111] Connection refused>`), 2
`tests/test_model_watcher.py::ArtifactRouteTest` (`RuntimeError:
Directory '…/machinome/studio/static/assets' does not exist`), 1
`tests/test_orchestrator.py::OrchestratorShutdownAcceptanceTest::test_one_sigint_closes_with_a_live_sse_client`
(`orchestrator did not open`). The frontend was not built (`npm` there is
not allowed). The 29 skips are cycle 2's: 23 `test_shop_lifecycle_e2e.py`
(`MACHINOME_STUDIO_E2E=1` not set), 5 `test_third_party_notices.py` (the
surface is not built), 1 `test_project_preparation.py`. Two more pass
than at cycle 2's close: the contract test's two new tests.

**The viewer**: its gate was its applier's; rerun here only what these
edits touch, `TMPDIR` at its default: `tests/test_material_drawing.py`
(11 passed, 3 skipped), `src/look.test.ts` (43 passed),
`tests/test_documentation.py tests/test_bundle.py tests/test_cli.py` (32
passed).

### 8.2 The catalogue after the change

`evidence/catalogue_bodies.py after`, record `evidence/catalogue-after.json`,
log `tests/_build_materials_evidence/catalogue-after.log`, outputs and
`TMPDIR` under `tests/_build_materials_evidence/after/`; 15 minutes per
model, the longest 17.99 s of wall time.

| repository | model | version | body SHA-256, base | after | seconds, base / after | colour-string places (warnings) |
| --- | --- | --- | --- | --- | --- | --- |
| engines-reconstruction | pobeda | 4 | `60795934bacd…` | equal | 7.86 / 6.81 | 77 (77) |
| engines-reconstruction | pobeda_car | 14 | `d328c254e487…` | `05c545d1713c…` | 16.88 / 16.89 | 873 (873) |
| engines-reconstruction | r51 | 4 | `85d83191b769…` | equal | 6.71 / 5.55 | 78 (78) |
| engines-reconstruction | dd671 | 4 | `58a1e35752e9…` | equal | 5.85 / 5.69 | 86 (86) |
| engines-reconstruction | rx7 | 4 | `7ca0c9168019…` | equal | 6.03 / 4.86 | 54 (54) |
| engines-reconstruction | otto | 4 | `edc53782b816…` | equal | 4.14 / 4.12 | 45 (45) |
| engines-reconstruction | antoinette | 14 | `66f37a4c0498…` | equal | 5.77 / 5.63 | 63 (63) |
| engines-reconstruction | bis | 14 | `456efbab770c…` | equal | 8.27 / 10.45 | 151 (151) |
| printing-presses-reconstruction | gutenberg-1450 | 14 | `32d0c637ad42…` | equal | 5.62 / 4.86 | 41 (41) |
| printing-presses-reconstruction | moxon-1683 | 14 | `44589a9a90d9…` | equal | 4.95 / 4.90 | 3 (3) |
| printing-presses-reconstruction | adams-1830 | 14 | `b66e61f23b34…` | equal | 4.29 / 4.11 | 3 (3) |
| printing-presses-reconstruction | chandler-price-1923 | 14 | `38253e32fe4e…` | equal | 4.63 / 4.14 | 1 (1) |
| printing-presses-reconstruction | chandler-price-1950 | 14 | `52804427fefd…` | equal | 12.34 / 6.03 | 4 (4) |
| printing-presses-reconstruction | vandercook-1950 | 14 | `ed9cd3e0b3f6…` | equal | 6.39 / 6.40 | 6 (6) |
| enigma-i | (its one model) | — | does not load | does not load | — | 249 (249) |

- Every place warns exactly once (the most at one place is 1). Every
  other warning of each model is the base's, in number.
- `enigma-i` fails as on the base: `AttributeError: module 'build123d'
  has no attribute 'SheetMetalParameters'`; the 249 places are those its
  modules reach before the failure.
- **The car's body differs from the base record**, which was taken before
  its repository moved (Part A, 5.3). As the briefing asks, nothing is
  concluded from the two runs: `evidence/serializer_identity.py
  engines-reconstruction pobeda_car`, one interpreter, one moment, the
  change's serialization against the one it replaced: **text and graph
  equal, 4897 nodes, 4201 with a colour, version 14 now and then.** Its
  body now, `05c545d1713c…`, is the one the review published from the
  clean base worktree and from the bench at one moment (Part A's review).
- The seconds are single runs on a shared machine and are not a timing
  comparison; the car's is the review's.
- `git status --short` of each repository before and after, recorded by
  the script: unchanged for all three, and `find -newer` the start marker
  found no file modified under any of them.

**`scripts/load-projects`** (the workspace's, run, not edited), once over
the whole catalogue: `load-projects --bench <bench>/packages/machinome
--python <bench>/.venv/bin/python --json
tests/_build_materials_evidence/load-after.json`, `TMPDIR` under
`tests/_build_materials_evidence/load-after-tmp/`, the script's deadline
of 120 s a model; log `load-after.log`; 21:53 to 22:29. **75
repositories, 191 rows: 161 ok, 0 expected, 23 unexpected, 2 timeout, 5
no-model; 5 skipped** by the script's own rules. Every row that is not
`ok` was loaded again against the clean base worktree
`WTs/materials-base` (`e9edff39`): `load-projects --bench
<materials-base>/packages/machinome --python <bench>/.venv/bin/python
--only '<the 14 repositories>' --json
tests/_build_materials_evidence/load-base-rows.json` (log
`load-base-rows.log`; 18 repositories matched, 111 rows; 22:29 to 22:53).

| repository | model | after | on the base | failing line |
| --- | --- | --- | --- | --- |
| 3D-Printers/fender-bender | — | unexpected | same | `ModuleNotFoundError: No module named 'fb_library'` |
| 3DPrintedClocks | mantel_clock_46_moon_mini | timeout | same | no result after 120 s |
| 3DPrintedClocks | wall_clock_42 | timeout | ok in 114.15 s | see below |
| 3DPrintedClocks | wall_clock_41 | unexpected | same | `ParameterError: Movement.wound_weight_seat: … Workplane object must have at least one solid on the stack to union!` |
| Calculators/calculators-reconstruction | eight models of its root manifest | unexpected | same | `TypeError: expected str, bytes or os.PathLike object, not NoneType` |
| KZG-Marble-machine | — | unexpected | same | `ModuleNotFoundError: No module named 'pymeshfix'` |
| Robotic-Arms/Dum-E | — | unexpected | same | `NativeAssemblyError: Native FreeCAD runtime required` |
| composter | — | unexpected | same | `ImportError: cannot import name 'BendPosition' from 'build123d'` |
| enigma-i, enigma-i-worktrees/metal-enclosure | — | unexpected | same | `AttributeError: module 'build123d' has no attribute 'SheetMetalParameters'` |
| photography-and-cinema-reconstruction | lumiere-1896, graflex-1960 | unexpected | same | the `TypeError` above |
| printing-presses-reconstruction | its six root-manifest models | unexpected | same | the `TypeError` above (cycle 2's: the companion tests of a root manifest) |
| five repositories | — | no-model | same | no tracked `pyproject.toml` with `[tool.machinome]` |

Every failure is the base's, with the base's line, but one row:
**`3DPrintedClocks` `wall_clock_42`** timed out at 120 s on the bench and
loaded on the base in 114.15 s, just under the deadline. Loaded again,
root only, in fresh interpreters alternating bench and base, nothing
written to the project (`SOLID_BUILD_DIR` and `TMPDIR` under
`tests/_build_materials_evidence/clock42/`): bench 109.86 s and 118.68 s,
base 128.48 s and 120.36 s of wall time; 245.15, 248.58 s against 244.52,
245.91 s of user time. The model's own load sits at the script's
deadline either way on this shared machine; the row is the deadline's,
not the change's.

**Nothing in a project changed by these runs.** `git status --short` of
every one of the 79 repositories found under `projects/` (the walk's
skip rules) was recorded before the bench's load
(`load-status-before.log`) and after it (`load-status-after.log`):
identical but for `engines-reconstruction`, where
`pobeda-car-1955/docs/architecture.md` and `docs/validation.md` appeared
modified, both written at 22:16:46, while the load was in the clock and
calculator repositories (it reached `engines-reconstruction` about 22:24);
that repository is being edited by someone else, and has since gained two
commits of its own (`34e3ffe` 21:25, `1fb509f` 22:29). Fourteen
repositories were already dirty before the run, as found. Nothing is
concluded from the car's status at two moments.

### Not done, and departures, in this part

- Task 8.5 is the reviewer's and is not checked.
- The two new suite failures (8.1) are reported, not fixed: fixing them
  changes source, which this part does not.
- The evidence scripts locate the package by `parents[4]`, true at
  `openspec/changes/<change>/evidence/` and one level short once archived,
  as cycle 2's archived scripts are; rerun from the archive, they need the
  path corrected.
- The how-to's limits and the colour-string deprecation are said where a
  reader meets them, once each (7.1); the viewer's own `CHANGELOG.md`
  restates the viewer's limits for its reader.
