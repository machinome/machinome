# Evidence: read-a-blend-parts-surface

On the bench `machinome/WTs/materials`, branch `materials`, above the planning
commit `88f7958d`. Part A (the first applier: task 1.2 and groups 2 to 6, the
framework and the Blender node type) wrote the section "Part A"; later parts
append their own sections below it. Logs and exports named
`tests/_build_materials_evidence/c5/…` are in the bench's ignored build
directory and are not committed; the scripts and records under `evidence/`
are. Every Python test run below is
`env -C <bench>/packages/machinome <bench>/.venv/bin/python -m pytest <files> -q -p no:randomly --ignore=tests/_build_materials_evidence`,
one process at a time.

## Part A

### 1.2 The bench

Clean at `88f7958d`, one planning commit above `2f426ae3`.
`openspec validate read-a-blend-parts-surface --strict` (from
`packages/machinome`) and `openspec validate draw-a-coat-and-a-sheen --strict`
(from `packages/machinome-viewer`): both valid. `blender --version`:
`Blender 4.0.2`.

`main` is no longer `2f426ae3`: it is `b5160aab`, two commits above it
(`b3822581`, `b5160aab`), which change only
`packages/machinome/workflow/ongoing/materials.md` (the review's record and
the cycle's progress). No source differs; `2f426ae3` stays the base of the
source.

### 2.1 The colour, conditional and materials fixtures on the base

`evidence/fixture_bytes.py base` (adapted from the last cycle's, with
`tests/materials_project` added), record `evidence/fixtures-base.json`,
exports under `tests/_build_materials_evidence/c5/base/`. Every manifest
carries `source: {revision: 88f7958d…, dirty: true}` (the script itself was
already written in the tree when it ran) and `mtime`; with those two
neutralised, all fourteen manifests equal the committed viewer fixtures
(`tests/fixtures/state-color/`, `conditional/` and `materials/`), and the
colour and conditional ones have the neutral SHA-256 the last two cycles
recorded.

| document | version | manifest SHA-256 (raw) | neutralised SHA-256 | equal to committed, neutralised | models |
| --- | --- | --- | --- | --- | --- |
| color_project/posed | 14 | `5957f96722b4…` | `dc61b17192fb…` | yes | 1 |
| color_project/powered | 14 | `d4c20b4e75fb…` | `e8f68c20429b…` | yes | 1 |
| color_project/clocked | 14 | `9353e3a2fe58…` | `61f049b0cf01…` | yes | 1 |
| color_project/running | 14 | `d76de554823f…` | `48a606f9152c…` | yes | 1 |
| color_project/invalid-clocked | 14 | `bd97975cbfcf…` | `6a5a851f19af…` | yes | 1 |
| color_project/relation-property | 14 | `530787776d40…` | `78480e1b852c…` | yes | 1 |
| color_project/clocked-state | 14 | `5304effddb15…` | `925a95b1ae6b…` | yes | 1 |
| color_project/publication-safe | 14 | `626f20a28d8a…` | `4534bfe92b1e…` | yes | 1 |
| color_project/publication-unsafe | 14 | `43b9e91c4d0b…` | `72821cbf4084…` | yes | 1 |
| when_project/bench | 15 | `294f5199e05e…` | `2799a09148f7…` | yes | 2 |
| when_project/lamp | 15 | `332e4db4be8d…` | `dc0742ae97d9…` | yes | 2 |
| materials_project/posed | 16 | `72ddb4d1984a…` | `d0a22fb4d621…` | yes | 10 |
| materials_project/running | 16 | `cdd8f2b7b82c…` | `dbb4d6014b12…` | yes | 10 |
| materials_project/clocked | 16 | `714ca17c32d2…` | `e86bd3d9b862…` | yes | 10 |

Full hashes, every model's SHA-256 and each export's warnings are in the
record.

### 2.2 The catalogue bodies on the base

`evidence/catalogue_bodies.py base`, copied from the last cycle's with only
its paths changed (it writes under
`tests/_build_materials_evidence/c5/catalogue-base/`), record
`evidence/catalogue-base.json`, log
`tests/_build_materials_evidence/c5/catalogue-base.log`. Every model root of
the three repositories' root manifests, published without a build, one at a
time, 15 minutes each; none came near it. Heads: `engines-reconstruction`
`1fb509f`, `printing-presses-reconstruction` `5bffa79`, `enigma-i`
`4f8b6b7e`. `git status --short` of each repository was the same before and
after (six untracked entries in `engines-reconstruction`, one in
`printing-presses-reconstruction`, ` M screenshot.png` in `enigma-i`, none
of them this work's), and `find -newer` the start marker found no file
modified under any of the three (`.git` excluded).

| repository | model | version | kind | bindings | colour objects | body SHA-256 (base) | seconds | warnings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| engines-reconstruction | pobeda | 4 | posed | 1166 | 0 | `60795934bacd…` | 3.74 | 81 |
| engines-reconstruction | pobeda_car | 14 | clocked | 2696 | 24 | `05c545d1713c…` | 12.75 | 901 |
| engines-reconstruction | r51 | 4 | posed | 179 | 0 | `85d83191b769…` | 3.71 | 82 |
| engines-reconstruction | dd671 | 4 | posed | 253 | 0 | `58a1e35752e9…` | 4.29 | 90 |
| engines-reconstruction | rx7 | 4 | posed | 4 | 0 | `7ca0c9168019…` | 3.86 | 58 |
| engines-reconstruction | otto | 4 | posed | 174 | 0 | `edc53782b816…` | 2.95 | 45 |
| engines-reconstruction | antoinette | 14 | posed | 289 | 8 | `66f37a4c0498…` | 4.10 | 115 |
| engines-reconstruction | bis | 14 | posed | 361 | 8 | `456efbab770c…` | 6.87 | 211 |
| printing-presses-reconstruction | gutenberg-1450 | 14 | clocked | 2447 | 84 | `32d0c637ad42…` | 4.11 | 125 |
| printing-presses-reconstruction | moxon-1683 | 14 | clocked | 757 | 24 | `44589a9a90d9…` | 3.17 | 27 |
| printing-presses-reconstruction | adams-1830 | 14 | clocked | 400 | 9 | `b66e61f23b34…` | 3.38 | 12 |
| printing-presses-reconstruction | chandler-price-1923 | 14 | clocked | 1059 | 29 | `38253e32fe4e…` | 3.81 | 30 |
| printing-presses-reconstruction | chandler-price-1950 | 14 | clocked | 3809 | 30 | `52804427fefd…` | 4.18 | 34 |
| printing-presses-reconstruction | vandercook-1950 | 14 | clocked | 11814 | 24 | `ed9cd3e0b3f6…` | 4.56 | 30 |
| enigma-i | (its one model) | — | — | — | — | — | — | 253 |

Every body's SHA-256 is the one the last cycle recorded after its change
(`archive/2026-12-20-make-a-part-of-a-material/evidence/catalogue-after.json`).
`enigma-i` does not load on this bench: `AttributeError: module 'build123d'
has no attribute 'SheetMetalParameters'`, the base's, unrelated to this
change. The warnings are the projects' colour-string `FutureWarning`s, their
`color_when` warnings and build123d's own; each is in the record with its
file, line and count.

### 2.3 Blender's seconds on the car's master, base worker

`evidence/blender_seconds.py base`, record `evidence/blender-seconds-base.json`.
The car's master `pobeda-car-1955/coachwork/pobeda-body.blend` (72 796 515
bytes, SHA-256 `d9cbea57c8d8…`, the copy's the same) is copied, read only, into
`tests/_build_materials_evidence/c5/master/`; the base worker is written
there from `git show 2f426ae3:…/worker.py`; each run is the node's own
`_command` with that worker in place of the installed one, its request
naming no object, so each reads all 227 mesh objects that render. Timed
from outside, Blender 4.0.2, this machine's CPU:

| run | 1 | 2 | 3 | 4 | 5 | mean |
| --- | --- | --- | --- | --- | --- | --- |
| base worker (s) | 9.732 | 9.236 | 8.915 | 8.930 | 9.658 | 9.294 |

`git status --short` of `engines-reconstruction` was the same before and
after. The new worker's runs, alternating with the base's, are 6.4's.

### 3.1 `tests/test_material.py`, red on the unchanged source

`ClassesTest::test_the_fields_and_their_order` now lists the five fields
after `transmission_weight` (an existing pin of what this change changes),
and a new `CoatAndSheenTest` holds design Decision 5's class: the five
defaults and their types, the lacquered paint, each value kept and the
numbers floats, the refusals of each number (1.5, -0.1, 1.0000001, NaN,
infinity, `True`, `False`, `'0.5'`, `None`) and of the tint (`'white'`,
`'#fff'`, `'#ffffff80'`, `'ffffff'`, `'#fffffz'`, 5, `None`) naming
`SurfaceMaterial.<parameter>` and the value, the ends of each range, the
tint lower-cased, `Color`'s five, `Material` refusing each of the five with
`TypeError` and having none, inequality by each layer alone, equal surfaces
hashing alike, and the repr.

Run on `88f7958d` with no source changed: **76 failed, 41 passed, 145
subtests passed** (the subtests plugin counts each failed subtest). Every
new failure is `TypeError: SurfaceMaterial.__init__() got an unexpected
keyword argument 'coat_weight'` (and the same for `coat_roughness`,
`sheen_weight`, `sheen_roughness`, `sheen_tint`), except
`test_the_fields_and_their_order` (`Lists differ: […,
'transmission_weight'] != […, 'transmission_weight', 'coat_weight', …]`),
`test_blenders_defaults` (`AttributeError: 'SurfaceMaterial' object has no
attribute 'coat_weight'` and its like, one per subtest) and
`test_a_colour_has_the_defaults` (`AttributeError: 'Color' object has no
attribute 'coat_weight'`). `test_a_material_has_no_coat_and_no_sheen` passed, as it
must on the base: it is a guard that holds before and after.

### 3.2 `tests/coat_project/` and `tests/test_material_document.py`, red

`tests/coat_project/model.py` (new): `Showroom`, `RunningShowroom`
(`Time.running()` and one instruction) and `ClockedShowroom` (a count of
switchings on, as `ClockedCabin`), each with the lacquered panel and its
twin, the enamel and the ivory panels **each beside an uncoated twin** (the
design names a twin for the lacquer only; the viewer's design, 6 (a),
measures "each coated panel against its twin", so the fixtures carry all
three), the velvet and its felt twin, a surface with both layers and every
layer parameter away from its default (`SATIN`), a coated glass, a plain
`Color`, a `Bonnet` assembly lacquered over an undeclared part, and the
`Lamp` whose shade chooses `when(live > 0.5, LACQUER, MATT)` and whose
cushion `when(live > 0.5, VELVET, FELT)`, both ports driven by the one
`switch`. The panels are rounded (a sphere of radius 10 scaled
`[1.2, 0.5, 1]`), so a coat's highlight shows from any side.

`tests/test_material_document.py` gains `CoatAndSheenTableTest` (every part
of the showroom, the key sets and their order, version 17 posed),
`CoatAndSheenRowsTest` (a lacquer over steel, a material alone with no
layer key, a coated film over steel, a sheen over glass, a coat and a sheen
on a plain colour's finish not published as the string, a roughness or tint
without a weight publishing four keys, a plain colour's finish with layers
at 0 published as the string), `CoatVersionTest` (17 for each kind, for a
coat, a sheen and both, beside a conditional, for a choice whose `on` or
`off` side alone is coated; 16 for a look without a layer and for a
roughness without a coat; the gate read off a published document; a numeric
snapshot), and `FixtureIdentityTest` now also exports the three
`materials_project` roots and holds every one of the fourteen neutralised
manifests to the SHA-256 recorded in 2.1 (`RECORDED`).

Run on the unchanged source: **18 failed, 39 passed, 10 errors, 22
subtests passed**, log `tests/_build_materials_evidence/c5/red-3.2.log`.
The ten errors are `CoatAndSheenTableTest`'s `setUpClass` and every other
failure but one is `TypeError: SurfaceMaterial.__init__() got an unexpected
keyword argument 'coat_weight'` (or `'coat_roughness'`, `'sheen_weight'`);
`CoatVersionTest::test_the_gate_reads_the_document` fails `AssertionError:
16 != 17` in each of its four subtests (a look object with a coat or a
sheen, alone and as a side, gated at 16). The three fixture identity tests
passed, as they must on the base.

### 3.3 `tests/test_material_openscad.py`, red

A new `CoatAndSheenTest`: the SCAD text of each of the lacquer, the velvet,
`SATIN`, the coated glass and a plain colour's finish with a coat and a
sheen, assigned to a glass lens, against the same surface with its layers
taken off; a lacquer over steel against the matt paint over steel; a choice
between two coated plain-finish colours against the text a choice of the two
colours wrote before this change (`BEFORE['choice']`); a choice between two
coated looks against the choice without their layers. `openscad` is
installed (`/usr/bin/openscad`, with `xvfb-run`), so nothing is skipped.

Run on the unchanged source: **4 failed, 8 passed, 4 subtests passed**; each
of the four new tests fails `TypeError: SurfaceMaterial.__init__() got an
unexpected keyword argument 'coat_weight'`. The picture test passed.

### 3.4 The Blender fixtures

`tests/blend_fixtures.py` writes `surfaces.blend` (the 26 cases of design
Decision 8, each a closed 10 mm cube in a row, every one documented in the
module docstring) and `painted.blend` in the session's one run, and
`… -- DIR painted RRGGBB` rewrites `painted.blend` alone, as `edited SIZE`
rewrites `edited.blend`; `tests/blender_support.py` gains
`write_painted(colour)`. Blender's `inputs[key]` does not find a disabled
input (`KeyError: 'bpy_prop_collection[key]: key "Subsurface IOR" not
found'` on the first run of the generator), so inputs are set by name over
the whole list. A read-only probe of the written file (Blender 4.0.2,
`tests/_build_materials_evidence/c5/fixtures-probe/probe.py`) confirmed
every case as designed, among them: `Past the slot` evaluates with one slot
and face index 3; `Object slot` evaluates to the slot `Painted twin`;
`Unused slot` has slots `Painted twin`, `Another` and faces on index 0
only; `Half empty` `Painted twin`, `None`; `Cut` evaluates to `Painted
twin`, `Cutter paint` with faces on both, from one slot in the file; `Two
outputs` gives its EEVEE output (target `EEVEE`, not active); `Cycles only`
gives none; `Muted link` reports its link muted; `Rerouted` a `NodeReroute`
on the Surface.

`tests/blend_project/surfaces.py` (new): one class per object
(`Surface` naming `surfaces.blend`), the `Painted` subclasses of design
Decision 8 (`BodyColoured`, `BodyString`, `AssignedColour` assigning before
`__init__` as the car's panels do, `NoneAssigned`, `Chosen` with a `when`
property on a port, `Uncoloured`, `Chromed` declaring `finish = CHROME`,
`PaintedOnSteel`, `PaintedOnGlass`), `GlassOnSteel`, `OutsideColoured`,
`Lamp`, `Showcase` (an assembly's paint over `Painted` and `Bare`),
`Repainted` over `painted.blend`, and, for the stand-in, the parts of
`placeholder.blend` (`PlaceholderLacquered`, `PlaceholderPlain`,
`PlaceholderPair`, `PlaceholderOne`).

### 3.5 `tests/test_blender_surface.py`, red

The new file holds Decisions 1 to 4 and 9, one rule per test, every report
by its exact words through `assertLogs('node.blender', 'WARNING')`, every
silence through `assertNoLogs`. The tests that read `surfaces.blend` or
`painted.blend` need Blender and carry `requires_blender`; the keeping,
currency and several wording tests run without it on a stand-in `blender`
(`SURFACE_STAND_IN`) answering in the new worker's format over
`placeholder.blend` and counting its starts, among them step 5 (a
Principled BSDF of "Blender 3.6.5" without `Coat Weight`), both "outside"
words with the fed one first, and two of the nine fed by nodes. A child
interpreter with no `blender` on `PATH` and every process refused imports,
declares, constructs and serializes a model of two Blender parts and
imports no `machinome.material` (`LazyTest`).

Run on the unchanged source (after the fixtures), log
`tests/_build_materials_evidence/c5/red-3.5.log`: **4412 failed, 13 passed,
3 subtests passed** (4361 of the failures are the sRGB test's subtests,
`AttributeError: module 'machinome.node.blender' has no attribute
'_srgb'`). The first run stopped every test at `setUp` on
`AttributeError: module 'machinome.node.blender' has no attribute
'_kept'` (the helper emptying the module's cache of kept files), which is
not a stated reason; the helper now empties it only where it exists, and
the run above shows each test's own reason:

- no `.surface.json`: `FileNotFoundError` reading it (five stand-in tests),
  `AssertionError: False is not true` on its existence (the kept file
  before the STL, the sweep, the Python colours and the chosen colour);
  `kept_artifacts()` `Tuples differ: () != ('…surface.json',)`;
- a part showing no file surface: `None != {'base_color': '#5288a4', …}`,
  `None != SurfaceMaterial(name='No nodes', …)` and `…'Glass'…`,
  `'NoneType' object has no attribute 'base_color'` (`Bright`) and
  `… 'metallic'` (rounding), `'NoneType' object is not subscriptable`
  (beneath a material);
- no warning: `no logs of level WARNING or higher triggered on
  node.blender` (eight tests, and five subtests of the shader words, four
  of the slots);
- the recipe: `None is not an instance of <class 'str'>`;
- the tests whose expected surface carries a coat fail first on
  `TypeError: SurfaceMaterial.__init__() got an unexpected keyword argument
  'coat_weight'`, the five parameters not existing yet (group 4 adds them
  before group 5 runs these again);
- the sRGB tests: no `_srgb` in the package.

The chosen colour first failed `AttributeError: driver 'switch' of Lamp is
not bound` (the test bound its driver after building); corrected to bind
first, it passed on the base, since nothing was kept to be overridden, and
now also requires the kept file beside the shade: `AssertionError: False is
not true`.

Seven tests pass on the base, guards that must hold before and after: a
declared surface accepted beside the node's own `color`, `color = None` in
the body showing nothing, a part never built showing nothing and starting
nothing, a mesh refused by the gate publishing neither artifact, the lazy
import, no material or an empty slot saying nothing, and a Python colour
saying nothing.

### 3.6 `tests/test_leaf_contract_reach.py`, red

The Blender module and its worker (`OUTSIDE = [*LEAVING, BLENDER,
BLENDER_WORKER]`) join the three rules the four leaving modules are held
to; `ALLOWED` gains `('__init__.py', 'machinome.material',
'SurfaceMaterial')` with its reason; a new test holds the worker to no
import from `machinome`. Run on the unchanged source: **1 failed, 6
passed, 22 subtests passed**: `test_every_allowed_exception_is_real_and_has_a_reason`,
subtest `('__init__.py', 'machinome.material', 'SurfaceMaterial')`,
`AssertionError: ('__init__.py', 'machinome.material', 'SurfaceMaterial')
not found in {…}`, the import not existing yet. The scan of the Blender
module and its worker is green on the base, and catches each of three
reaches planted one at a time in the unchanged module (restored after each;
`cmp` with the saved copy equal at the end):

| planted in `machinome/node/blender/__init__.py` | caught by `test_no_stand_in_or_leaving_adapter_reaches_a_private` |
| --- | --- |
| `from machinome.material import _to_srgb` | `[(53, 'imports private machinome.material._to_srgb')] != []` |
| `self._up_to_date(self.stl_file)` in `render` | `[(246, 'reads private base member self._up_to_date')] != []` |
| a `_prepare_can_be_skipped` method | `[(248, 'defines private base member _prepare_can_be_skipped')] != []` |

### 4.1 and 4.2 The five parameters, the look and version 17

- `machinome/material.py`: the five parameters of `SurfaceMaterial`
  (checked by `_factor` and `_colour` in a new `_set_layers`, so a refusal
  names `SurfaceMaterial.<parameter>`), their defaults as module constants,
  `Color`'s five at those defaults, the module's and the class's docstrings
  (Blender 4.0's names, ranges and defaults, and Blender 4.0.2's fresh
  node's Coat Roughness 0.029999999329447746 written 0.03); `_Look`'s five
  fields after `written`; `_Look.plain_finish` (metallic 0.1, roughness
  0.6, transmission 0) and `plain` (that, and both weights 0); `_layers`,
  taken from the surface by `_look_over` whenever there is one;
  `_published_side`'s key sets; `_described_colour` asking `plain_finish`
  of each side of a choice.
- `machinome/core/serializer.py`: `COAT_AND_SHEEN_DOCUMENT_VERSION = 17`,
  `_publishes_a_layer` (a look object alone or as either side of a choice
  carrying `coat_weight` or `sheen_weight`), first in `document_version`.

After 4.1, `tests/test_material.py` and `tests/test_material_openscad.py`:
**60 passed, 227 subtests passed**. After 4.2, those two with
`tests/test_material_document.py`, `tests/test_material_declaration.py`,
`tests/test_state_color.py` and `tests/test_when.py`: **228 passed, 429
subtests passed** (log `c5/green-4.2.log`).

`tests/test_core_names_no_scad.py` went red once after 4.1: the docstring
of `_Look.plain_finish` named the OpenSCAD tool (`{'machinome/material.py':
(1, [(452, '"""Whether its finish is a plain colour…')])} != {}`); reworded
to "what a description, which draws neither, asks". Then it and
`tests/test_no_class_name_recognition.py`: **11 passed, 31 subtests
passed**.

### 5.1 and 5.2 The worker and the node

- `machinome/node/blender/worker.py`: each read object's record carries
  `materials`, its evaluated object's slots in slot order (a name, `null`
  for an empty slot, `[]` for none); the faces' indices are not read.
  `result.json` gains `materials`, every material of the file by name
  (`use_nodes`, `diffuse_color`, `metallic`, `roughness`, and `surface`:
  what feeds the Surface of `get_output_node('EEVEE')`, followed through
  reroutes, as `node`, `label` (`bl_label`), `muted`, and `inputs` for an
  unmuted Principled BSDF, each `name`, `type`, `enabled`, `value` and
  `linked`, the label of the node feeding it; or `nothing`: `no_output`,
  `unlinked`, `muted_link`), and `principled`, every input of a Principled
  BSDF made in a new shader node group after the objects are read and then
  removed. The module docstring says what `result.json` now carries.
- `machinome/node/blender/__init__.py`: the logger `node.blender`; the
  module cache `_kept` of kept files keyed on path, size, inode and
  modification time, a miss for a path dropping that path's entries;
  `_srgb`, the package's own IEC 61966-2-1 curve; `_hex` and `_number`
  (six significant digits); `_surface_of`, the judgement of Decision 3 in
  its order with the words of Decision 4; `_made`, which imports
  `SurfaceMaterial` where it is used and turns its refusal into the
  "gives" report; `_kept_surface`, which reads a kept file whenever it is
  there, asking no currency question. On `BlenderNode`: `source_recipe =
  'machinome.node.blender: the mesh and the surface, 1'`;
  `_declared_color`; `kept_artifacts()` returning the one kept path;
  `materialize` taking the reading once (`_materialized_mesh` now returns
  the reading with the admitted mesh), judging the surface, then
  publishing `<basepath>.surface.json` and then the STL, each through
  `publish_artifact`; the `color` property, which returns an assigned
  colour first, nothing before the node base's constructor has set
  `basepath` (read with `vars(self).get`), and otherwise the kept surface,
  saying its reports once when its entry is made, and the setter keeping a
  non-None value. `_read` carries `materials` and `principled` in its
  facts, and `_evaluated` the object's slots. Nothing private of the core
  is overridden, read or imported; the module docstring says what is kept,
  that the recipe makes a part built before this change read once more,
  and that a kept surface lost alone comes back only when the part is next
  stale.
- `tests/test_blender_node.py`'s `STAND_IN` (design Decision 11), red
  first after the node changed and before it was corrected: **10 failed, 68
  passed** (eight tests, two of them by subtests), nine `KeyError:
  'materials'` and one `AssertionError: 2 != 1 : ['Front  •  block',
  'Centre  •  block']` following from a failed start (log
  `c5/red-5.2-blender-node.log`). It now gives each object `materials: []`
  and the reading `materials: {}` and `principled: {'inputs': []}`.

The first run of `tests/test_blender_surface.py` on the implementation
gave **19 failed, 44 passed** (log `c5/green-5.2a.log`): 18 `no logs of
level WARNING or higher triggered on node.blender` and one `3 != 2`. Both
were the tests', not the node's:

- the build itself reads the part's look first (`assemble()` colours its
  presentation through `import_optimized` → `_colorize` →
  `_node_look`), so the reports are said there, as Decision 4's "when the
  part's kept reading is first used" has it, and the tests' log capture,
  which listened only around the publication after the build, heard
  nothing. The helpers `said` and `silent` now build inside the capture;
- `write_painted` runs Blender through `subprocess.run`, which the spy
  counted as a start: the test now counts the starts of the rebuild alone.

Then, 5.2's runs: `tests/test_blender_node.py`,
`tests/test_blender_surface.py` and `tests/test_leaf_contract_reach.py`:
**130 passed, 4435 subtests passed** (log `c5/green-5.2-blender-node.log`).

### 5.3

`tests/test_material_declaration.py`, `tests/test_no_class_name_recognition.py`,
`tests/test_kept_artifact_currency.py`, `tests/test_leaf_contract_reach.py`
and `tests/test_core_names_no_scad.py`: **71 passed, 59 subtests passed**.
No red.

### Decisions taken where the design left room (Part A)

- `materialize` reads, makes and admits, judges, then publishes the kept
  file and the STL, as the design writes it. Before this change Blender ran
  inside the STL's write, so a call of `materialize` with the STL current
  ran nothing; now a call runs Blender (or takes the process's reading)
  whatever the STL's currency. The core calls `materialize` only when the
  STL is stale (`LeafNode.present`, `_prepare` and the production path in
  `machinome/model.py` each guard it on `_prepare_can_be_skipped()` or
  `_up_to_date`), so no build runs Blender more often than before; the
  tests of a current artifact running no Blender stay green.
- A Surface fed by a muted node that is not a Principled BSDF is said as
  "has a {label} on its Surface output", the node's kind deciding before
  its muting.
- An enabled input outside the nine that the fresh node does not have (no
  such input in one Blender) is named as set away from its default, since
  its default cannot be read.
- The words "several" quote each material's name with `repr` and write an
  empty slot as `no material` unquoted.
- The report's prefix names the object the kept file records.
- `_Look` gains a `plain_finish` property beside `plain`, the finish alone
  that `_described_colour` asks.
- The coat fixtures give the enamel and the ivory twins of their own (see
  3.2).

### 6.1 Faults planted

Each fault is one exact replacement in one source file, applied alone by a
harness (`tests/_build_materials_evidence/c5/plant/plant.py`, with the
fault lists `faults_material.py` and `faults_blender.py` beside it and each
run's log), the named test files run, the failing tests listed, and the
file written back byte for byte and checked by its SHA-256 before the next.
The faults of `material.py` ran against `tests/test_material.py`,
`tests/test_material_document.py` and `tests/test_material_openscad.py`;
those of `serializer.py` against `tests/test_material_document.py`; those of
`worker.py` and the node against `tests/test_blender_surface.py`. The
"caught by" column names the tests that failed (a long list is cut to the
ones that hold the rule; the full lists are in `results.json` there).

| # | rule taken out | caught by |
| - | --- | --- |
| M1 | coat weight's default 0 (planted 0.1) | 63 failures: `CoatAndSheenTest::test_blenders_defaults`, `test_a_colour_has_the_defaults`, every look of a surface now carrying a coat (`CoatAndSheenRowsTest`, `CoatAndSheenTableTest`) |
| M2 | coat roughness's default 0.03 (planted 0) | 11: `test_blenders_defaults`, `test_a_lacquered_paint`, the lacquered looks of `CoatAndSheenTableTest` and `CoatAndSheenRowsTest` |
| M3 | sheen weight's default 0 (planted 0.2) | 67, as M1 for the sheen |
| M4 | sheen roughness's default 0.5 (planted 1) | 7: `test_blenders_defaults`, `test_a_colour_has_the_defaults`, `test_a_cloth_with_a_sheen_and_its_twin`, `test_the_lamp_chooses_a_coat_and_a_sheen`, `test_a_sheen_over_glass_lets_through_the_product`, … |
| M5 | sheen tint's default white (planted black) | 7, the same tests as M4 |
| M6 | a layer number checked from 0 to 1 | `CoatAndSheenTest::test_a_number_out_of_its_range` (36 subtests) |
| M7 | the tint checked as `#rrggbb` | `CoatAndSheenTest::test_a_malformed_tint` |
| M8 | the tint kept in lower case | `test_the_tint_is_kept_in_lower_case`, `test_each_is_kept_and_numbers_are_floats`, `test_equal_surfaces_hash_alike` |
| M9 | `Color` sets its five layers | **nothing, and nothing can**: a frozen dataclass's field reads its class default when the instance holds none, and the class defaults are the same five values, as for `Color`'s explicit `transmission_weight = 0.0`. Kept, in the class's style |
| M10 | `plain` requires a coat weight of 0 | `CoatAndSheenRowsTest::test_a_coat_on_a_plain_colours_finish_is_not_the_string` |
| M11 | `plain` requires a sheen weight of 0 | `CoatAndSheenRowsTest::test_a_sheen_on_a_plain_colours_finish_is_not_the_string` |
| M12 | a surface alone carries its layers | 25: the showroom's table, the lamp, the plain-finish rows |
| M13 | a surface over a material carries its layers | `test_a_lacquer_over_steel_keeps_its_coat`, `test_a_coated_film_over_steel_keeps_its_coat_and_lets_nothing_through`, `test_a_sheen_over_glass_lets_through_the_product` |
| M14 | no coat key at a coat weight of 0 | 41: `test_a_roughness_without_a_coat_publishes_four_keys`, `test_a_material_alone_has_no_coat_and_no_sheen`, `test_the_keys_and_their_order`, … |
| M15 | no sheen key at a sheen weight of 0 | 44, as M14 for the sheen |
| M16 | `coat_roughness` published with the coat | 12: every coated look |
| M17 | the coat's keys before the sheen's | `test_the_keys_and_their_order`, `test_a_coat_and_a_sheen_together` |
| M18 | OpenSCAD's choice asks the finish alone | `test_material_openscad.py::CoatAndSheenTest::test_a_choice_between_two_coated_colours` |
| S1 | version 17 at all | 16: `test_each_execution_kind`, `test_a_coat_alone_and_a_sheen_alone`, `test_a_coat_beside_a_conditional`, `test_a_choice_with_one_coated_side`, `test_the_gate_reads_the_document`, `test_the_document_is_version_17_and_posed` |
| S2 | a choice's sides looked into | `test_a_choice_with_one_coated_side`, `test_the_gate_reads_the_document` |
| S3 | the `off` side looked at | the same two (their `off`-only subtests) |
| S4 | a sheen alone gates 17 | `test_a_coat_alone_and_a_sheen_alone`, `test_a_choice_with_one_coated_side`, `test_the_gate_reads_the_document` |
| S5 | the children looked at | 16, as S1 |
| S6 | 17 above the look gate | 16, as S1 |
| W1 | the worker reads the slots, not the faces' indices (planted: the slots the evaluated faces' indices name, an index past the last slot taken as the last) | `ReadingTest::test_slots_holding_several_materials_give_no_surface`, subtest `UnusedSlot`: the `Unused slot` part read as `Painted twin` instead of refused |
| W2 | reroutes followed to the Surface's node | `ReadingTest::test_a_reroute_is_followed` |
| W3 | a muted link seen | `WordsTest::test_what_is_not_a_principled_bsdf_on_the_surface` (`MutedLink`) |
| W4 | a muted node reported | the same test (`MutedNode`) |
| W5 | the EEVEE output (planted: Cycles') | `ReadingTest::test_the_real_time_renderers_output`, `WordsTest::test_what_is_not_a_principled_bsdf_on_the_surface` |
| W6 | the label of the node feeding an input | `WordsTest::test_one_of_the_nine_fed_by_a_node`, `test_an_input_outside_the_nine_fed_by_a_node` |
| W7 | the fresh node's defaults | 14: every part whose material is read now says its inputs outside the nine (`test_a_part_declaring_nothing_shows_its_objects_surface`, `test_a_disabled_input_is_not_named`, …) |
| W8 | an input's `enabled` | `ReadingTest::test_a_disabled_input_is_not_named` |
| W9 | `use_nodes`, not the presence of a tree | **at first nothing**: the `No nodes` fixture's material had no node tree, so a worker judging by the tree read it the same. The design says a material not using nodes gives its display values "with or without a node tree"; the fixture now holds the tree Blender makes when nodes are switched on and then off (docstring updated), and the fault planted again is caught by `ReadingTest::test_a_material_without_nodes` |
| N1 | the kept file published before the STL | `KeptSurfaceTest::test_the_kept_file_is_published_before_the_stl` |
| N2 | the getter asks no currency question (planted: `None` unless `self._up_to_date(kept)`) | `KeptSurfaceTest::test_the_kept_file_is_read_whenever_it_is_there`, `KeptSurfaceWithBlenderTest::test_a_part_changed_since_its_build_shows_what_it_kept` (the private read is also the reach test's) |
| N3 | `source_recipe` | `test_a_part_built_before_this_change_is_prepared_once`, `test_a_part_built_before_this_change_needs_blender_once`, `test_the_recipe_moves_no_name` |
| N4 | one of the nine fed by a node gives no surface | `WordsTest::test_one_of_the_nine_fed_by_a_node`, `StandInWordsTest::test_several_inputs_of_the_nine_fed_by_nodes` |
| N5 | an input outside the nine fed by a node does not stop the reading | `WordsTest::test_an_input_outside_the_nine_fed_by_a_node`, `StandInWordsTest::test_both_outside_words_the_fed_one_first` |
| N6 | the package's sRGB curve (planted: one level up at 188) | `SrgbTest::test_the_package_curve_is_the_cores` (25 subtests), `test_each_level_comes_back_as_itself`, `ReadingTest::test_every_input_read`, `test_a_colour_above_one_is_clamped` |
| N7 | the curve clamped to 0 to 255 | `SrgbTest::test_the_package_curve_is_the_cores` (the values outside 0 to 1), `ReadingTest::test_a_colour_above_one_is_clamped` |
| N8 | an empty slot beside a material counts as one | `ReadingTest::test_slots_holding_several_materials_give_no_surface` (`HalfEmpty`) |
| N9 | a value the surface refuses gives no surface, said | `WordsTest::test_a_value_the_surface_refuses` |
| N10 | `kept_artifacts()` | `KeptSurfaceTest::test_the_kept_file_is_written_beside_the_stl`, `test_the_sweep_keeps_it_while_the_part_is_in_the_tree` |
| N11 | an assigned colour returned first | `FileSurfaceTest::test_what_python_writes_takes_the_files_place`, `test_nothing_held_on_a_part_showing_its_surface_is_refused` |
| N12 | nothing read before `basepath` is set | `FileSurfaceTest::test_before_the_node_is_made_its_colour_reads_nothing`, added after the implementation for this rule (not seen red on the unchanged source; this plant is its red: `AttributeError` on `basepath` at construction) |
| N13 | reports said once per entry | 18, among them `WordsTest::test_said_once_for_two_instances`, `test_said_again_by_a_build_that_runs_nothing` and every exact-list wording test |
| N14 | reports kept in the file, said on a build that runs no Blender (planted: said at reading, kept empty) | `WordsTest::test_said_again_by_a_build_that_runs_nothing`, `test_nothing_is_said_when_python_takes_its_place` |
| N15 | numbers rounded to six digits | 23: every surface read |
| N16 | a missing input refused | `StandInWordsTest::test_a_principled_bsdf_lacking_one_of_the_nine` |
| N17 | a kept file written for a part without a surface | 15: `test_a_part_without_a_material_keeps_a_file_too`, the sweep, every wording test of a part showing nothing |
| N18 | kept files cached by observation, not path | `KeptSurfaceWithBlenderTest::test_only_the_material_changed_runs_blender_again` |
| N19 | a disabled input never named | `ReadingTest::test_a_disabled_input_is_not_named`, `StandInWordsTest::test_both_outside_words_the_fed_one_first` |
| N20 | the fed word before the set word | `StandInWordsTest::test_both_outside_words_the_fed_one_first` |
| N21 | `is` or `are` | `StandInWordsTest::test_several_inputs_of_the_nine_fed_by_nodes` |
| N22 | a material without nodes read from its display values | `ReadingTest::test_a_material_without_nodes` |
| N23 | a muted Principled BSDF gives no surface | `WordsTest::test_what_is_not_a_principled_bsdf_on_the_surface` (`MutedNode`) |
| N24 | `machinome.material` imported where it is used | `LazyTest::test_a_model_constructs_and_serializes_without_either` |
| N25 | `None` assigned is no declaration | `FileSurfaceTest::test_none_assigned_keeps_the_files_surface` |

Earlier, three reaches were planted in the Blender module for 3.6 (above).
Every source file was found byte-identical to its saved copy after each
fault.

### 6.2 The viewer's coat fixtures

`tests/coat_project/export_fixtures.py` (new), run as `python -m
tests.coat_project.export_fixtures` from `packages/machinome`, exported
`Showroom`, `RunningShowroom` and `ClockedShowroom` with
`export_node(widget=False)` into
`packages/machinome-viewer/tests/fixtures/coat/` (`posed`, `running`,
`clocked`, 14 models each), and wrote `receipt.json`: each document's
version, payload, SHA-256 and models' SHA-256, every part's published
`color` by its path of names, the lamp's shade and cushion published
numerically with the switch off, on and off (matt and felt, lacquer and
velvet, matt and felt), the source files' SHA-256 and the runtime.
`README.md` there was written by hand, as the other fixture directories'
are. Identity:

| document | version | payload | manifest SHA-256 |
| --- | --- | --- | --- |
| posed | 17 | none | `6bb6ba81b971…` |
| running | 17 | `program` | `dc9464a6c854…` |
| clocked | 17 | `clocked` | `026c41e5b8e9…` |

The export warns, once per document, that the installed web viewer renders
versions 1 to 16 (machinome-viewer 0.9.0), as it must until the companion
change. Each manifest's `source` records `88f7958d` and a dirty tree.

### 6.3 The documents without a coat or a sheen keep their bytes

`evidence/fixture_bytes.py after`, record `evidence/fixtures-after.json`,
exports under `tests/_build_materials_evidence/c5/after/`: all fourteen
documents have the base's version, raw manifest SHA-256, neutralised
SHA-256 and every model's SHA-256, and the same warnings (2.1's table
holds for both). The raw hashes are equal because both runs recorded the
same `source` (`88f7958d`, dirty). No difference, no stop.

### 6.4 Blender's seconds, base worker against the new one

`evidence/blender_seconds.py both`, record
`evidence/blender-seconds-both.json`: the same copy of the master
(`d9cbea57c8d8…`, equal to the master's), the base worker and the new one
(`7b51535e6d8e…`) alternating, base first, each run reading all 227
rendered objects, timed from outside, this machine's CPU:

| run | 1 | 2 | 3 | 4 | 5 | mean |
| --- | --- | --- | --- | --- | --- | --- |
| base worker (s) | 8.608 | 9.133 | 8.856 | 9.092 | 8.967 | 8.931 |
| new worker (s) | 8.762 | 8.789 | 8.724 | 8.912 | 9.106 | 8.859 |

The new worker's mean is 0.07 s below the base's, within the runs'
spread (2.3's five base runs gave 8.915 to 9.732 s, mean 9.294); reading
the materials, the slots and a fresh node costs nothing measurable beside
the meshes. `git status --short` of `engines-reconstruction` was the same
before and after.

The last new-worker run's `result.json`, judged by the node's
`_surface_of` (read only, no build): all 227 objects give a surface and no
report; by surface, Baltic blue `#5288a4` coat 0.5 (25), Binding (8),
Chrome `#e0e5e6` (84), Enamel `#be221b` coat 0.5 (9), Floor felt (8), Glass
`#a3c4cc` (11), Ivory plastic `#e9ce92` coat 0.18 (7), Return `#3c5963`
(16, a material without nodes), Rubber (8), Shadow (3), Silvered mirror
(1), Textovinite (34), Woven cloth (13): the plan's table, colour for
colour and part for part.

### The gate of Part A

1. The named files and every file whose name speaks of materials, state
   colour, `when`, export, the STEP node or the Blender node:
   `test_core_names_no_scad.py`, `test_no_class_name_recognition.py`, the
   six `test_leaf_contract_*.py` (`brep`, `members`, `mesh`, `recipe`,
   `reach`, `version`; there is no `test_leaf_contract.py`),
   `test_kept_artifact_currency.py`, the four `test_material*.py`,
   `test_backend_neutral_materialization.py`, `test_state_color.py`, the
   three `test_when*.py`, `test_export.py`, `test_export_one_layer.py`,
   `test_export_source.py`, `test_docs_exports.py`,
   `test_node_root_exports_nothing.py`, `test_step_node.py`,
   `test_import_step.py`, `test_step_assembly.py`, `test_blender_node.py`
   and `test_blender_surface.py` (no file's name speaks of the serializer):
   **669 passed, 2 skipped, 5322 subtests passed** in 168 s (log
   `c5/gate-a1.log`). The two skips are the base's:
   `test_step_assembly.py:426` and `:546`, "Internal-Cycloidal-Actuator
   vendor STEP not present".
2. The framework's whole suite, once, in the background, started 12:18:33
   UTC with a deadline of 40 minutes (log `c5/suite-a.log`): **2 failed,
   5661 passed, 35 skipped, 19133 subtests passed in 1100 s (18 min 20 s)**.
   Against the base's 2 failed, 5568 passed, 35 skipped: 93 more passed,
   the new tests, and nothing else moved.
   - The two failures are the base's:
     `test_layers.py::PageTest::test_x1_the_exported_page_shows_one_layer_through_its_own_app`
     (`playwright … TimeoutError: Page.wait_for_selector: Timeout 90000ms
     exceeded.`) and
     `test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`
     (`AssertionError: 'current source' unexpectedly found in ".. _status:
     …"`).
   - The 35 skips are the base's reasons: 26 `test_bent_sheet.py`
     (build123d 0.10.0 on OCP 7.8.1.1 lacks the sheet-metal operations), 4
     FreeCAD (`MACHINOME_FREECAD_ROOT` is not set), 2
     `test_step_assembly.py` (vendor STEP not present), 1
     `test_connectivity.py` (networkx not installed), 1
     `test_jscad_integration.py` (jscad CLI not installed), 1
     `test_web_viewer_capture.py` (`MACHINOME_WEB_SNAPSHOT_E2E` not set).
     No Blender test was skipped: Blender 4.0.2 is on `PATH`.
   - The docs tests pinning `source_viewer_api` and the versions and the
     studio's contract test, which design Decision 11 expects red once the
     records are written, are green: the records (group 7) are Part B's.

### Not done in Part A

Groups 7 to 9 (the manual, the studio's skill and test, the changelogs,
`docs/conf.py`, the gate of 8.1 with the studio's suite, the catalogue's
"after", `scripts/load-projects`, the car's copy, the ADR, the spec sync
and the archive) and every task of the viewer's change, as the brief
assigns them. Nothing was committed, installed or written under
`projects/`.

## Review of Part A (the orchestrating agent, 21 December 2026)

Read: the whole diff of `material.py`, `core/serializer.py` and the Blender
package's two modules, and the new test file's structure.

**Two changes made at the review, each red first.**

1. *Blender ran on every build of a part declaring `optimize = False`.* The
   implementation took the file's reading at the head of `materialize`,
   before asking whether either artifact was stale. The core's callers
   guard `materialize` with `_prepare_can_be_skipped`, which is false for
   `optimize = False` whatever is current. New test
   `KeptSurfaceTest::test_a_part_prepared_on_every_build_runs_blender_only_when_stale`,
   red with `AssertionError: 2 != 1` (two starts of the stand-in Blender).
   `materialize` now takes the reading in the first artifact's write, so
   nothing is read when nothing is written. Design Decision 2 and the spec
   say so.
2. *One unreadable material would have failed every part of its file.* The
   worker reads every material of the file on every run. New tests
   `StandInWordsTest::test_a_material_blender_could_not_read` (red with
   `KeyError: 'use_nodes'`, a failed build),
   `StandInWordsTest::test_a_material_the_reading_does_not_hold` and
   `WorkerMaterialsTest::test_a_material_whose_reading_raises_is_recorded`
   (red with `AttributeError: module 'blend_worker' has no attribute
   '_materials'`). The worker records such a material with its error and
   reads the others; the node says it and builds. Design Decision 4 and
   the spec gain the row, the words and a scenario.

**Faults planted by the reviewer**, its own and not the applier's list, one
at a time by `tests/_build_materials_evidence/c5-review/plant.py`, each file
restored and its SHA-256 checked. A control (a comment) survived, as it
must. All seventeen were caught:

| Fault | First failing line |
| --- | --- |
| the `off` side of a choice is not looked at for a layer | `16 != 17` |
| a coat roughness without a coat is published | the look's keys |
| a surface over a material loses its coat | the look's keys |
| the look gate is asked before the layer gate | `16 != 17` |
| a sheened plain colour is still plain | `'#123456' != {…}` |
| a description asks `plain`, not the finish alone | the SCAD text |
| the file takes the place of an assigned colour | `TypeError: AssignedColour … holds _declared_color` |
| the STL is published before the kept surface | `False is not true` |
| the kept surface is cached by path alone | `'#5288a4' != '#b0453a'` |
| a disabled input outside the nine is named | unexpected log |
| the slots are the saved object's, not the evaluated one's | no log for `Cut` |
| a number is not rounded | `0.9100000262260437 != 0.91` |
| no recipe | `True is not false` |
| the reports are said at every reading | two messages where one is due |
| a refused mesh still keeps its surface | `TypeError` in the refusal test |
| the worker lets one unreadable material fail the run | `RuntimeError: broken` |
| the node asks for a material the reading does not hold | `KeyError: 'Lacquer'` |

**The car's master read by the reviewer** with the bench's worker and the
node's judgement (`c5-review/car_reading.py`, read only, the repository's
status the same before and after, head `1fb509f`): 227 objects, none
without a surface, no report, and the plan's table exactly: Baltic blue 25
(`#5288a4`, coat 0.5), Binding 8, Chrome 84, Enamel 9 (coat 0.5), Floor felt
8, Glass 11 (transmission 0.91), Ivory plastic 7 (coat 0.18), Return 16 (no
nodes), Rubber 8, Shadow 3, Silvered mirror 1, Textovinite 34, Woven cloth
13. One run of Blender took 9.08 s from outside.

**Not caught by any test, and left:** the applier's M9 (`Color` setting its
five itself): a frozen dataclass reads the same values from its class.

**A limit seen and not changed:** the worker keys the file's materials by
name. Two materials of one name from two linked libraries are not told
apart; a library the file links is outside what this node tracks.

**The viewer's fixtures made light, after the intermediate commit.** Part A
exported `packages/machinome-viewer/tests/fixtures/coat/` with each panel a
scaled sphere of 48 segments: 42 meshes of 115 kB, 4.9 MB in all, which the
intermediate commit `d623de96` carries. The reviewer lowered the scratch
model's panel to 16 segments (`tests/coat_project/model.py`) and exported
again: 42 meshes of 12.7 kB, 772 kB in all, committed next. Nothing else of
the model changed, and its tests are green. The documents' hashes moved
with their meshes; the receipt holds the new ones, which replace the table
of task 6.2 above:

| Root | Version | SHA-256 |
| --- | --- | --- |
| posed | 17 | `592773c61bbd…` |
| running | 17 | `816d1a7034a4…` |
| clocked | 17 | `0f06e6ef09d7…` |

The 4.9 MB of the first export stay in the bench's history unless the pilot
has that commit rewritten or the branch squashed when it is integrated;
the campaign never amends a commit on its own.


## Part B

Applier B2, 21 December 2026, on the bench clean at `2f0a1fb8`: the
framework's groups 7 to 9 and the viewer's picture (c) and group 5. Nothing
is committed, nothing installed, nothing written under `projects/`; the
car's repository's `git status --short` was read before and after every run
that opened its files.

### 8.3 The car's copy

`evidence/car_copy.py`, adapted from the last cycle's, record
`evidence/car-copy.json`, run log
`tests/_build_materials_evidence/c5/car-copy.log`. The copy is under the
ignored `tests/_build_materials_evidence/c5/car/`, the build directory under
`c5/car-build/` (made fresh by the script), the body at
`c5/car-copy/viewer.json`.

- **The car's source had not moved:** head `1fb509f`, as the design read
  it. The one edit, `Panel.__init__`'s two lines `if color is not None:` /
  `self.color = color` in `body/skins.py`, was found exactly once and
  removed in the copy; no other edit.
- **Prepared:** 227 `BlenderNode` parts over 220 distinct models, each
  `_prepare()`d, Blender running once for the copied master: **11.67 s**
  for the 227, in a fresh build directory, this machine's CPU. This is the
  first build of those parts, so it is an **upper bound** of what the one
  rebuild after this change costs the car (its STLs written again and its
  227 surfaces kept, Blender run once), not a measurement of that rebuild.
  Loading the copy took 13.47 s before it; the whole child 27.15 s, 28.15 s
  from outside.
- **Published:** version **17**, clocked, 4897 nodes, body SHA-256
  `fe10262dab1a…`. Its 4043 model references are equal, path for path, to
  the car's `_build/pobeda_car/viewer.json` (version 14, SHA-256
  `9c46a1eaa1a4…`, read only, unchanged by the run).
- **226 parts show their file's surface**, a `SurfaceMaterial` whose name is
  the kept file's, no colour assigned. The one that does not is the dome
  lamp's lens (`Diffuser`, `cabin/dome`), whose class's own `color` property
  takes the file's place; its kept surface is `Ivory plastic`. By surface,
  each with the one look every part of it publishes:

  | surface | parts | published look |
  | --- | --- | --- |
  | Baltic blue | 25 | `#5288a4`, metallic 0.15, roughness 0.27, coat 0.5 (roughness 0.03) |
  | Binding | 8 | `#7c4f35`, 0, 0.62 |
  | Chrome | 84 | `#e0e5e6`, metallic 1, roughness 0.14 |
  | Enamel | 9 | `#be221b`, 0.08, 0.25, coat 0.5 (0.03) |
  | Floor felt | 8 | `#88654d`, 0, 0.95 |
  | Glass | 11 | `#a3c4cc`, 0, 0.09, transmission 0.91 |
  | Ivory plastic | 6 | `#e9ce92`, 0, 0.32, coat 0.18 (0.03) |
  | Return | 16 | `#3c5963`, 0, 0.4 (a material without nodes) |
  | Rubber | 8 | `#26282b`, 0, 0.65 |
  | Shadow | 3 | `#2e3333`, 0.18, 0.53 |
  | Silvered mirror | 1 | `#e7edeb`, 1, 0.035 |
  | Textovinite | 34 | `#af764b`, 0, 0.49 |
  | Woven cloth | 13 | `#e1caa4`, 0, 0.88 |

  Thirteen surfaces, the plan's counts with Ivory plastic at 6 rather than
  7, the lens being the seventh. No surface carries a sheen: the car's
  woven cloth has none in its file.
- **Reports:** none. No warning was logged under `node.blender` while
  preparing or publishing, and every kept file holds an empty `reports`.
- **Other warnings** in the child: 874 `FutureWarning`s (the car's colour
  strings and `color_when`, as the last cycle counted), 15
  `ResourceWarning`s and 4 `DeprecationWarning`s; each is in the record by
  file and line.
- `git status --short` of `engines-reconstruction` was the same six
  untracked entries before and after.

Nothing departed from the design's expectation.

### 7.1 The manual

Under `skills/write-the-manual/SKILL.md`, each change folded into the page
that owns its subject; no page added, no section named after the change.

- `docs/howto/materials.rst`: the introduction names the coat and the sheen
  and the Blender part; "Make the materials" gains the five parameters with
  the car's lacquer (`LACQUERED`, coat 0.5) and a velvet (sheen 1) as the
  examples, their table of meanings and defaults, and that a `Material`
  takes none of them; "What a part shows" says a surface's coat and sheen
  are its finish and a material alone has neither; "What the viewer and
  OpenSCAD draw" says what the browser viewer draws of them in the words
  the pictures support, formats 16 and 17 through `|source_viewer_api|`,
  that a document without them is published as before, and that OpenSCAD
  writes neither; a new section, "A Blender part's surface" (label
  `blend-surface`), with "What is read", "What is not read, and is said"
  and "What takes the file's place".
- `docs/howto/imported-parts.rst`: the Blender section's last paragraph no
  longer says the node does not read materials (that sentence became
  false), and one paragraph points to `blend-surface`.
- `docs/concepts/publishing.rst`: the row of version 17, the keys of a
  coat and a sheen, 17 above 16 in the gates, "Reading 14 to 17".
- `docs/reference/viewer/compatibility.rst`: API 36 reads format 17, and
  the row of 17.
- `docs/reference/api.rst`: unchanged; the three classes are `autoclass`
  entries, and the built page carries the five parameters from
  `SurfaceMaterial`'s docstring.
- `docs/conf.py`: `source_viewer_api = '36'`, `source_document_versions =
  '1 to 17'`.
- `docs/project/status.rst`: the coat, the sheen and the Blender part's
  surface are unreleased; format 17; "All four formats".
- `docs/project/upgrading.rst`, its part for the current source: a Blender
  part with no colour written in Python now shows its file's material, and
  `color = None` in its class body keeps it as it was; every Blender part
  built before is read by Blender once more on its next build, which needs
  Blender; nothing is deprecated by this change.
- `docs/project/changelog.rst` and `HISTORY.rst`: one bullet each under
  `Unreleased`, above the materials bullet. They name the changes and
  ADR-211 as the earlier bullets do; neither file links an archived path.
- No README touched: the framework's and the Blender node package's
  README say nothing this change made false (the node package's README
  was read: it says what the package is and installs).

Run: `tests/test_docs_structure.py tests/test_docs_exports.py
tests/test_release_records.py`: **92 passed, 7016 subtests passed**. The
strict build, `python -m sphinx -b html -n -W --keep-going -E docs
docs/_build/html`, on the workspace's `.venv/bin/python` (the bench's venv
has no `sphinx_rtd_theme`, as the last cycle recorded), log
`tests/_build_materials_evidence/c5/docs-build.log`: **build succeeded**,
no warning. In the built HTML the imported-parts page links
`materials.html#blend-surface`, the materials, compatibility and status
pages read "API 36", and the API page carries `coat_weight`.

### 7.2 The studio

`tests/test_state_color_contract.py` gains
`test_a_coat_a_sheen_and_a_blender_part_s_surface`: the phrases
`coat_weight`, `coat_roughness`, `sheen_weight`, `sheen_roughness`,
`sheen_tint`, `document 17`, `API 36`, `shows the material its object
has`, `takes the file's place` and ``logger `node.blender` ``. Red on the
unchanged skill (log `c5/studio/contract-red.log`): **10 failed, 6 passed,
11 subtests passed**, each `AssertionError: '<phrase>' not found in
'---\nname: machinome-api…'`. The first draft's last phrase was
`node.blender`, which passed on the unchanged skill (its import line
`machinome.node.blender` holds it); it became ``logger `node.blender` ``
and the run above is the second, every phrase red.

The skill (`shop-skills/machinome-api/SKILL.md`): `SurfaceMaterial`'s
signature with the five; their meaning, ranges and defaults, the lacquer
as the example, and `Material` taking none; the finish the surface's,
coat and sheen included; the keys of a coat and a sheen in document 17,
which viewer API 36 reads, what the viewer draws, OpenSCAD drawing
neither; a paragraph on a `BlenderNode` part's surface (what is read,
what is kept, what takes the file's place, what is said on the logger
`node.blender`, the one rebuild); the `BlenderNode` bullet no longer lists
materials as not read. Green (log `c5/studio/contract-green.log`): **6
passed, 21 subtests passed**. One bullet in the studio's `CHANGELOG.md`.

The viewer's records written with them: one bullet in its `CHANGELOG.md`
under `Unreleased` (viewer API 36, versions 1 through 17); its
`workflow/warts.md` sentence on the three red cases of
`tests/test_widget_e2e.py` now reads "expects API 31 and reads 36". Its
documentation and version-pin tests, `tests/test_documentation.py
tests/test_bundle.py tests/test_cli.py`, `TMPDIR` at its default: **33
passed, 3 subtests passed**;
`test_release_facts_stay_separate_from_current_source_capability`, red at
`'35' == '36'` in Applier B1's gate, **passes** now that `docs/conf.py`
says API 36 and versions 1 to 17.

### 8.1 The gate

- **The framework's whole suite**, once, in the background, 13:52:54 to
  14:11:51 UTC against a deadline of 40 minutes, `pytest tests -q -p
  no:randomly -rfs --ignore=tests/_build_materials_evidence`, log
  `tests/_build_materials_evidence/c5/suite.log`: **2 failed, 5665 passed,
  35 skipped, 19133 subtests passed in 1133.71 s (18 min 54 s)**. No run
  died of "Too many open files"; nothing was rerun.
  - Against Part A's 2 failed, 5661 passed, 35 skipped: + 4 passed, the
    reviewer's four tests; nothing else moved. Against the base on `main`
    (2 failed, 5568 passed, 35 skipped): + 97 passed, the change's tests.
  - The two failures are the base's:
    `test_layers.py::PageTest::test_x1_the_exported_page_shows_one_layer_through_its_own_app`
    (`playwright._impl._errors.TimeoutError: Page.wait_for_selector:
    Timeout 90000ms exceeded.`) and
    `test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`
    (`AssertionError: 'current source' unexpectedly found in ".. _status:
    …"`). The second reads the status page's "Current source after this
    release" section, which was there before this change.
  - The 35 skips, each the base's reason: 26 `test_bent_sheet.py`
    (build123d 0.10.0 on OCP 7.8.1.1 lacks the sheet-metal operations), 4
    FreeCAD (`MACHINOME_FREECAD_ROOT is not set`), 2 `test_step_assembly.py`
    (`Internal-Cycloidal-Actuator vendor STEP not present`), 1
    `test_connectivity.py` (networkx not installed), 1
    `test_jscad_integration.py` (jscad CLI not installed), 1
    `test_web_viewer_capture.py` (`MACHINOME_WEB_SNAPSHOT_E2E` not set). No
    Blender test was skipped.
  - The docs tests pinning `source_viewer_api` and the document versions,
    which design Decision 11 expected red once the records were written,
    were moved with the records and are green in this run.
- **The studio's suite**, `pytest tests -q -p no:randomly -rfs` from
  `packages/machinome-studio`, log `c5/studio/suite.log`: **21 failed, 471
  passed, 29 skipped, 441 subtests passed in 239 s**. The 21 are the 21
  this bench gives, its frontend not built and never built here:
  - 18 of `tests/test_floor_api.py::FloorAPITest`, each `AssertionError:
    condition did not become true: <urlopen error [Errno 111] Connection
    refused>`: the floor server does not start;
  - 2 of `tests/test_model_watcher.py::ArtifactRouteTest`
    (`test_republished_artifacts_must_revalidate`,
    `test_route_serves_a_stable_artifact_during_another_republication`),
    `RuntimeError: Directory '…/machinome/studio/static/assets' does not
    exist`;
  - 1 `tests/test_orchestrator.py::OrchestratorShutdownAcceptanceTest::test_one_sigint_closes_with_a_live_sse_client`,
    `AssertionError: orchestrator did not open`.

  The skips: 23 of `tests/test_shop_lifecycle_e2e.py`
  (`MACHINOME_STUDIO_E2E=1` not set), 5 of
  `tests/test_third_party_notices.py` ("the surface is not built: npm run
  build in the frontend"), 1 of `tests/test_project_preparation.py`
  ("development workspace machinome installation is unavailable").
  `tests/test_state_color_contract.py` passed with its new test.
- **The viewer**: only what these edits touch, `tests/test_documentation.py
  tests/test_bundle.py tests/test_cli.py`, 33 passed (7.2 above).

### 8.2 The catalogue

`evidence/catalogue_bodies.py after`, record `evidence/catalogue-after.json`,
log `tests/_build_materials_evidence/c5/catalogue-after.log`, outputs under
`c5/catalogue-after/`; 15 minutes per model, the longest 13.08 s of wall
time. Read only on the projects: `git status --short` of each of the three
repositories the same before and after, and no file under any of them
modified during the run (the record's `modified_during_run`, empty).

| repository | model | version | body SHA-256, base | after | seconds, base / after | warnings, base / after |
| --- | --- | --- | --- | --- | --- | --- |
| engines-reconstruction | pobeda | 4 | `60795934bacd…` | equal | 3.74 / 4.01 | 81 / 81 |
| engines-reconstruction | pobeda_car | 14 | `05c545d1713c…` | equal | 12.75 / 12.36 | 901 / 901 |
| engines-reconstruction | r51 | 4 | `85d83191b769…` | equal | 3.71 / 3.51 | 82 / 82 |
| engines-reconstruction | dd671 | 4 | `58a1e35752e9…` | equal | 4.29 / 3.88 | 90 / 90 |
| engines-reconstruction | rx7 | 4 | `7ca0c9168019…` | equal | 3.86 / 3.68 | 58 / 58 |
| engines-reconstruction | otto | 4 | `edc53782b816…` | equal | 2.95 / 2.60 | 45 / 45 |
| engines-reconstruction | antoinette | 14 | `66f37a4c0498…` | equal | 4.10 / 4.13 | 115 / 115 |
| engines-reconstruction | bis | 14 | `456efbab770c…` | equal | 6.87 / 6.68 | 211 / 211 |
| printing-presses-reconstruction | gutenberg-1450 | 14 | `32d0c637ad42…` | equal | 4.11 / 3.55 | 125 / 125 |
| printing-presses-reconstruction | moxon-1683 | 14 | `44589a9a90d9…` | equal | 3.17 / 3.11 | 27 / 27 |
| printing-presses-reconstruction | adams-1830 | 14 | `b66e61f23b34…` | equal | 3.38 / 3.24 | 12 / 12 |
| printing-presses-reconstruction | chandler-price-1923 | 14 | `38253e32fe4e…` | equal | 3.81 / 3.14 | 30 / 30 |
| printing-presses-reconstruction | chandler-price-1950 | 14 | `52804427fefd…` | equal | 4.18 / 4.17 | 34 / 34 |
| printing-presses-reconstruction | vandercook-1950 | 14 | `ed9cd3e0b3f6…` | equal | 4.56 / 4.50 | 30 / 30 |
| enigma-i | (its one model) | — | does not load | does not load | — | 253 / 253 |

Every body is byte-identical to `evidence/catalogue-base.json`, version
for version, and every model's warnings are the base's, message for
message and count for count. The car's repository did not move between
the two runs (head `1fb509f`, the same six untracked entries), so its
body is compared directly and `serializer_identity.py` was not needed.
`enigma-i` fails as on the base: `AttributeError: module 'build123d' has no
attribute 'SheetMetalParameters'`. The seconds are single runs on a shared
machine, not a timing comparison.

**`scripts/load-projects`** (the workspace's, run, not edited), once over
the whole catalogue against the bench (`2f0a1fb8` with this part's
uncommitted records): `load-projects --bench <bench>/packages/machinome
--python <bench>/.venv/bin/python --json
tests/_build_materials_evidence/c5/load-after.json`, `TMPDIR` under
`c5/load-after-tmp/`, the script's deadline of 120 s a model; log
`c5/load-after.log`; 14:18:10 to 14:44:53 UTC against a deadline of 60
minutes. **75 repositories, 191 rows: 162 ok, 0 expected, 23 unexpected,
1 timeout, 5 no-model; 5 skipped** by the script's own rules.

Compared row by row with the last cycle's "after"
(`tests/_build_materials_evidence/load-after.json` on this bench: 161 ok,
23 unexpected, 2 timeout, 5 no-model), the same 191 rows by repository
and model: every row has the same outcome and, where it failed, the same
failing line, except **one row that moved**:

| repository | model | last cycle's after | now | on the base | failing line |
| --- | --- | --- | --- | --- | --- |
| 3DPrintedClocks | wall_clock_42 | timeout (120.17 s) | ok (107.95 s) | ok (108.73 s) | none: same on the base |

It was loaded again against the clean base worktree
`machinome/WTs/materials-base` (`2f426ae3`, nothing changed in it, `git
status --short` empty after): `load-projects --bench
<materials-base>/packages/machinome --python <bench>/.venv/bin/python
--only '^3DPrintedClocks$' --json c5/load-base-rows.json`, `TMPDIR` under
`c5/load-base-rows-tmp/`, log `c5/load-base-rows.log`; 14:45:26 to
15:02:38 UTC. **49 rows: 47 ok, 1 unexpected, 1 timeout**, every one of
the 49 with the same outcome and failing line as on the bench: the clock
loads in about 108 s on both, against the script's 120 s deadline, so the
row moved with the machine's load, not with this change. The other
timeout, `mantel_clock_46_moon_mini`, timed out in both cycles and on the
base.

`git status --short` of all 96 repositories under `projects/` (a script,
`c5/load-status.sh`, read only) was the same before and after each of
the two loads (`c5/load-status-before.txt`, `-after.txt`,
`c5/load-base-status-before.txt`, `-after.txt`). Repositories already dirty
before the runs were found so and are not this work's.

### 9.1 The records of the decision

- `docs/adrs/NODE/ADR-211-a-blender-part-shows-the-surface-its-object-has-in-the-file-and-a-surface-may-have-a-coat-and-a-sheen.md`,
  as design Decision 10 describes, covering Decisions 1 to 6 and 9: the
  status says accepted at the implementation's review by the orchestrating
  agent under the pilot's order of the campaign, an agent's review, the
  pilot's three sentences of 21 December 2026 quoted as his and everything
  else as agents' decisions; what was measured (the planted faults and
  what caught them, the fixtures' and the catalogue's byte identity, the
  load, the pixel identity of the car's build and of the last cycle's
  fixture, the car's master read in full, the stray face indices, the
  seconds, the car's copy); the limits as consequences; the alternatives
  the design rejected. Its line in `docs/adrs/README.md` after ADR-210. It
  cites ADR-207, ADR-210, ADR-163, ADR-166 and the viewer's ADR-076; its
  links point at the archived paths, and every relative link of it was
  checked to resolve.
- `docs/architecture.md`: the paragraph on the look gains the five
  parameters; the leaf adapters' paragraph gains the Blender part's kept
  surface, its `color` and its `source_recipe`; a paragraph after the look
  gate gives version 17; the Blender node type's row of the package table
  names `materials` and ADR-211.
- The viewer's ADR-094 (its task 5.2) is in that package's record.

### 9.2 Sync and archive

`openspec validate read-a-blend-parts-surface --strict` (from
`packages/machinome`) and `openspec validate draw-a-coat-and-a-sheen
--strict` (from `packages/machinome-viewer`): both valid. Then
`openspec archive read-a-blend-parts-surface -y`: it warned of one
incomplete task, 8.5, the reviewer's, which this part does not tick, and
applied the deltas: `blend-import` + 4 added, ~ 1 modified; `export` + 1,
~ 1; `materials` ~ 3; `user-documentation` ~ 1; archived as
`2026-12-21-read-a-blend-parts-surface`. `openspec archive
draw-a-coat-and-a-sheen -y`: `viewer-package` + 2 added, ~ 1 modified;
archived as `2026-12-21-draw-a-coat-and-a-sheen`. Then `openspec validate
--all --strict` in each package: **59 passed, 0 failed** (the framework's
specs, no change left open) and **21 passed, 0 failed** (the viewer's 18
specs and three changes of other work left open there). The ADRs' links
point at the archived paths.

### Departures and decisions in Part B

- `evidence/car_copy.py` finds the Blender parts by a first serialization
  whose document is discarded, then prepares each part with `_prepare()`
  (a private member of the core, used by an evidence script, as the design
  says); its record gives each part's kept file as well as what the
  published document shows. Its build directory is made fresh on every run.
- The studio contract test's last phrase was first `node.blender`, which
  passed on the unchanged skill; it was tightened to ``logger
  `node.blender` `` and shown red before the skill was written (7.2).
- The manual's page on imported parts said the node reads "not its
  materials or colour", which this change made false; the clause was
  removed beside the pointer the design asked for. The studio skill's
  `BlenderNode` bullet said the same and was corrected the same way.
- The upgrading note says how to keep a Blender part as it was: `color =
  None` in its class body, which gives it no look of its own, so it shows
  its assembly's look or none, as before.
- The changelog bullets (the framework's `HISTORY.rst` and
  `docs/project/changelog.rst`, the viewer's and the studio's
  `CHANGELOG.md`) name the changes by name as the bullets before them do;
  none of the four files links an archived path, so none was added.
- The evidence scripts locate the package by `parents[4]`, true at
  `openspec/changes/<change>/evidence/` and one level short once archived;
  rerun from the archive, they need the path corrected.
- Not done: task 8.5, the reviewer's. Nothing was committed, installed or
  written under `projects/`; nothing was changed in
  `machinome/WTs/materials-base`.

## After the merge of the one simulation model (the orchestrating agent, 21 December 2026)

At the pilot's request the bench took in `unified-model` at `6d5e467a`
(merge `3610eac5`): one model of signals and time, every document of one
form declaring one version, 17. Both lines had taken version 17. The merge
has them share it, a coat and a sheen being keys a look of the one form
may carry; the version read off a coat or a sheen is gone with the ladder
it stood on. That is the orchestrating agent's resolution, not a ruling.
An Opus agent ported this change's tests to the one form; the
orchestrating agent reviewed the port, ran the counts again and made the
commit.

- **The test project.** `tests/coat_project` declares `Showroom` and
  `CountingShowroom`; the twin that declared `Time.running()` is removed.
- **`tests/test_material_document.py`.** The hashes of the documents that
  publish no coat and no sheen are recorded again from `6d5e467a` (the
  script and its output are kept in the bench's ignored
  `tests/_build_materials_evidence/c6/`): the eight colour fixtures, the
  conditional bench and the three materials fixtures are, on this bench,
  the bytes the one model alone publishes. Three tests whose subject was
  the version a coat raised a document to are deleted
  (`test_a_look_without_a_coat_or_a_sheen_is_16`,
  `test_a_roughness_without_a_coat_is_not_17`,
  `test_the_gate_reads_the_document`); that a `coat_roughness` under a
  weight of 0 publishes no coat key is still held by
  `test_a_roughness_without_a_coat_publishes_four_keys`.
- **Nothing else moved.** The Blender node, `machinome/material.py` and
  their tests are unchanged by the merge and the port:
  `test_material.py`, `test_material_document.py`,
  `test_material_openscad.py`, `test_blender_node.py`,
  `test_blender_surface.py` and `test_leaf_contract_reach.py` give 255
  passed with 4,692 subtests, and the studio's contract test 6 passed.
- **The car.** Part B's copy was built and measured before the merge.
  The car declares a running time base, which the one model removes, so
  it is published again only once it is migrated, by that change's
  campaign; nothing of it was run on the merged bench.
- **The spec text** this change synced into `export` is carried, for the
  one form, in the open change `unify-the-simulation-model`: its delta
  renames "A document that publishes a coat or a sheen declares version
  17" to "A look with a coat or a sheen publishes its keys", and its
  inventory lists the three requirements of this cycle it touches
  (item 8 there).
