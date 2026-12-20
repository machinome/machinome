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
