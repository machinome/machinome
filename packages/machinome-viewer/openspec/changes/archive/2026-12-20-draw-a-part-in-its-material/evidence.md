# Evidence: draw-a-part-in-its-material

Applied on the bench `machinome/WTs/materials`, branch `materials`, above
the planning commit `e9edff39`, 20 December 2026, by the applying agent,
groups 1.2 to 5. Nothing is committed. The bench carried, uncommitted and
untouched by this work, the reviewed implementation of the framework's
`make-a-part-of-a-material` and the fixtures `tests/fixtures/materials/` it
exported. Every timing below was taken in this machine's headless Chromium
under SwiftShader, which is software rendering, and says nothing of a
graphics card.

## Bundles

| | SHA-256 |
|---|---|
| base (`e9edff39`, before any source change; cycle 2's) | `d200b9999812759a30f2d86300dd71172dd3d19193f3716cef9e595a83bbb875` |
| the change (task 4.2, and again after the faults were restored) | `d5741924a0852a518b67b3c1cfecfad799a7b1140c32813d43c05ed4fcc7669c` |

The base bundle was built from the unchanged source with `npm run build`
and reproduced `d200b999…`. A copy of each is kept by `PicturesTest` under
the ignored `tests/_build_materials_evidence/bundles/<SHA-256>.js`; the
copy of the base was made by that class's first run, on the base bundle,
before any source change.

## The fixtures (task 4.1)

`tests/fixtures/materials/` as the framework's task 6.3 exported it,
neither patched nor regenerated. `MaterialFixtureTest` checks it against
its receipt: each document's SHA-256 (`posed` `5d6830f7…`, `running`
`8847cdfe…`, `clocked` `66a43dde…`), version 16, its payload, every
model's SHA-256, and every node's published `color` equal to the
receipt's `looks`. All three manifests were read again with `sha256sum`
and equal the receipt.

## Red first

- **`src/look.test.ts` on the base source** (Decisions 1, 2, 5): 37
  failed, 1 passed. Each red for its reason: `C.initialLook is not a
  function`, `T.materialForLook is not a function`, `expected undefined
  to be 0.1` (no `CLEAR_OPACITY`); the version 16 documents refused by
  the version list (`/cabin.json declares document version 16, which this
  viewer does not render; it renders versions 1, …, 15`); the refusals at
  15 red with the base's own message (`got '/cabin.json node floor: color
  must be…'`, `got '/cabin.json node lens: color requires…'`); and every
  test that builds a tree over a look object red at `Cannot read
  properties of undefined (reading 'replace')`, the base reading `when`
  from a look object. The one green test is the marking's material,
  which must not change. The five tests added later from the faults
  (the four `switches between two looks that differ only in …`, `keeps
  the whole inherited look through a republish`) and the republish
  assertions added to the flexible test were proved red by their planted
  faults (6, 33 and 36 below), not on the base source.
- **`src/presentation.test.ts`, the new block on the base source**
  (Decision 3): 11 failed, 18 passed, each new test red at
  `looks.initialLook is not a function`; the 18 existing tests green.
- **After the source change, before their own update:**
  - `src/shared-materials.test.ts`: 4 failed, 21 passed — P1 and three
    P2 cases, `expected 'MeshStandardMaterial{…' to be
    'MeshStandardMaterial{…'`: the test's own kinds were handed a look
    and read it as a colour. The three test kinds now take a look and
    read its colour, and the oracle hands them the look of its colour.
  - `src/presentation.test.ts`: did **not** go red. Its test kinds
    `glowing` and `GLASS` were silently given a look where they read a
    colour (their colours went white, which no assertion looked at); they
    were corrected to read `look.color` all the same.
  - `src/color.test.ts`: did **not** go red; its messages are kept
    (`color`, `requires document version 14`).
- **Task 3.4, after `package.json` moved to API 34 and versions 1 to
  16:** `src/version.test.ts` 2 failed (`expected 34 to be 33`; the list
  of 16 against 15); `tests/test_documentation.py` 3 failed (`assert 34
  == 33` twice, `assert '33' == '34'`).
- **`tests/test_material_drawing.py` on the base bundle**: 11 failed, 2
  passed (the fixture test's two), every browser test red at
  `fixture/<kind>/manifest.json declares document version 16, which this
  viewer does not render` (9 posed, 1 running, 1 clocked).

## Pins that move with the API

Found by a search for `33` and the list ending at 15 before the gate:
`tests/test_bundle.py` (API and two lists), `tests/test_cli.py`,
`tests/test_documentation.py` (three), the mounted handle's `apiVersion`
in `test_carriage_document.py`, `test_clearing_document.py`,
`test_calculator_document.py` (three), `test_lock_document.py`,
`test_curta_drawing.py` (two), `test_profile_document.py`,
`test_regulator_document.py`, `test_source_timing_browser.py`,
`test_running_document.py`, `test_asset_load_order.py`, and
`src/version.test.ts`. Missed by that search, which covered the Python
tests, and found red by the first whole widget run: two pins of
`src/document.test.ts` (the refused version moves to 17; the rendered
list to 16). `test_widget_e2e.py`'s API pin, which expects 31 and is one
of the three red cases `workflow/warts.md` records, was not touched.

## The browser (task 4.2), with the change's bundle

`tests/test_material_drawing.py`: 10 passed, 3 skipped (the picture
class, unset). What each measures, from its printed values:

| test | values (sRGB, 0 to 255) |
|---|---|
| the seat through the front pane | with the pane (53, 81, 98), without (44, 75, 93): step 9, within the 26 a pane at 0.1 can move |
| the rear pane through the front | both (232, 233, 233), front only (243, 243, 243), rear only (243, 243, 243), neither (255, 255, 255) |
| the film | seat through the film (28, 36, 42), without the film (41, 67, 83), the film over nothing (86, 87, 89) |
| the front pane highlighted green | plain (53, 81, 98), highlighted (53, 93, 98): faint, as a highlight on clear glass is |
| the seat lit, the others kept or ghosted | kept (243, 183, 98), ghosted (243, 183, 98), no pane (255, 188, 93): the ghosted clear pane stays at 0.1 |
| the lens off, on, off | (94, 133, 155), (223, 202, 120), (94, 133, 155); without the lens (81, 124, 148) |

and `partOnScreen(['seat'])` behind the front pane: a rectangle and no
point; a point with the pane ghosted; a point with the pane hidden.

Two corrections to the test while it was first run, neither to the
source: Playwright calls a string expression whose value is a function,
so `window.putBack = viewer.highlight(…)` put the highlight back at once
(the test now assigns inside a function); and the painted trim stands
behind the seat on the film's line of sight in the seat's own paint, so
the film is measured over nothing with both hidden.

## Faults planted

After group 3, each rule taken out alone with the editor, the named
widget test files run, the source restored. The five source files'
SHA-256 were recorded before the first fault and read again after the
last, all equal (`color.ts` `234e9bba…`, `presentation.ts` `1abf0cfc…`,
`tree.ts` `3bd23fac…`, `flexible.ts` `b40157c9…`, `viewer.ts`
`af18bfc5…`); the bundle rebuilt afterwards is `d5741924…` again. The
runner is `tests/_build_materials_evidence/faults.sh` (ignored).

| # | rule taken out | caught by |
|---|---|---|
| 1 | a clear part at 0.1 (`CLEAR_OPACITY` 0.2) | `look`: the opacity table, the scratch model's looks; `presentation`: three see-through overlay tests |
| 2 | a see-through part is transparent | `look` 6 (the values, the transparent list, the looks, inheritance, the lens, the flexible part); `presentation` 5 |
| 3 | a see-through part writes no depth | `look` 5; `presentation` 5 |
| 4 | only T above 0 is see-through (`>= 0`) | `look` 10, the string's very material and the marking's first; `presentation` 1 |
| 5 | one face (both sides drawn) | `look`: `does not write depth, is transparent, and shows its front faces only` |
| 6 | an unchanged look compares all four fields (colour only) | **survived**; the test `switches between two looks that differ only in %s` was added and catches it (metalness, roughness, transmission) |
| 7 | only a choice carries `when` (`isChoice` true for any object) | `look` 36 |
| 8 | the document walk notes `when` of a choice only | `look` 19, the three version 16 kinds first |
| 9 | the tree reads `when` of a choice only | `look` 10, the transparent list first |
| 10 | the conditional walk below 15 reads `when` of a choice only | **survived, and cannot be caught**: that walk runs only below 15, `check` acts on a string alone, and a look object has no `when`; any object holding a `when` is a choice to both walks |
| 11 | a look below 16 is refused (gate removed) | `look`: the refusal at 15, the choice with a look side at 14 and 15 |
| 12 | the gate at 16, not 15 | the same two tests |
| 13 | exactly the four keys | `look`: `a fifth key` |
| 14 | a six-digit hex base colour | `look`: eight digits, three digits, not hex |
| 15 | numbers from 0 to 1 | `look`: metallic 2, roughness below 0, transmission above 1, a malformed look side |
| 16 | numbers are numbers | `look`: a number written as text, a boolean |
| 17 | a choice's string side is six-digit hex | `look`: a side of three digits; `color` 2 |
| 18 | the initial look is `off` | `look`: `chooses the off look…` |
| 19 | a zero chooses `off` | `look` 10; `color` 8 |
| 20 | metallic is metalness, roughness roughness (swapped) | `look` 12; `presentation` 1 |
| 21 to 24 | the appearance key's metalness, roughness, transmission, colour, each dropped | `presentation`: `gives two looks that differ only in <that field> two materials`, and `look`'s switch of that field; the colour also `dims the others' colour` and the lens |
| 25 | the ghost keeps the lesser opacity (`min` dropped) | `presentation`: `ghosts a see-through part at the lesser…`; `shared-materials` P2 `a part fainter than a ghost`; and in the browser, with a bundle built with the fault, `test_a_ghosted_clear_pane_keeps_its_opacity…` (`(237, 181, 100) != (243, 183, 98)`) |
| 26 | a rebase reads its colour over the present one | `shared-materials` P1 and P2 `a rebase onto an unreadable colour` |
| 27 | a colour handed to the holder is the plain look (metalness 0) | `shared-materials` 12; `color` 1 |
| 28 | the rigid kind made from the look (plain values instead) | `look` 13; `presentation` 5 |
| 29 | the flexible kind made from the look | `look` 4, the flexible switch among them |
| 30 | a marking keeps its own material (built from the look instead) | `look`: the marking's material; `tree` 3; `shared-materials` 3 |
| 31 | between two looks the mesh keeps its place (`recolor` instead) | `look`: the lens, the flexible switch; `color` 2 |
| 32 | the whole look is inherited (a look object not handed down) | `look`: the scratch model's looks, inheritance |
| 33 | the same, in a republish only | **survived**; the test `keeps the whole inherited look through a republish` was added and catches it |
| 34 | the assembly colour follows the look | `look`: the lens; `color` 2 |
| 35 | an unchanged look returns early | `shared-materials` O1 and O3 (the part was given a new place) |
| 36 | a flexible part's look to or from none replaces its material | **survived** (the base had the same gap under `setColor`); the flexible test now republishes the spring with no look and with glass, and catches it |
| 37 | the document walk admits each node's look | `look` 17; `color` 7 |

A search afterwards for the planted forms found none in the sources.

## Pictures (task 4.3)

Under `/home/asa/devel/machinome/machinome/WTs/materials/packages/machinome-viewer/tests/_build_materials_evidence/pictures/`,
ignored by git, 960 by 540, taken by `PicturesTest` with
`MACHINOME_MATERIALS_PICTURES=1` and
`MACHINOME_MATERIALS_CAR=/home/asa/devel/machinome/projects/engines-reconstruction/_build/pobeda_car`.

### (a) The scratch model, the change's bundle (`d5741924a085/`)

- `cabin-default.png` (the mount's own framing): the seat and floor in
  the body paint; through the front pane the seat and floor are seen,
  under a veil faint enough that the pane shows only as a lighter
  rectangle over the floor; the rear pane and the trim's own glass are
  faint white sheets; the pane under film is a dark grey pane through
  which the floor behind it shows faintly; the lens is a faint pale slab
  above the seat. The colourless part is drawn in the normal material,
  the legacy part in its grey.
- `cabin-front.png`: from before the front pane. The whole scene is
  behind it, and reads through it: the seat in its blue, the knob, the
  legacy part. The pane over the white background is a light grey sheet,
  and the rear pane is seen through it as a slightly darker inner
  rectangle.
- `cabin-left.png`: through the film. A dark tinted pane, mostly its own
  colour, with the seat, the knob and the floor seen darkly through it.
- `cabin-above.png` and `cabin-lamp-on-above.png`, `cabin-lamp-on-default.png`:
  the lens off is a faint pale square over the seat, lit it is an opaque
  yellow `#ffe684` slab.
- The knob (metallic 1, roughness 0.05): a small cube, its top bright
  and its sides dark, the surroundings reflected as by a metal; at this
  size it reads as a polished dark metal rather than unmistakably as
  chrome. Said as seen.
- `cabin-front-pane-highlighted-keep-front.png`: the front pane
  highlighted in amber: a faint warm veil over the scene, the seat clear
  behind it — the faint highlight on clear glass the design states.
  `…-dim-front.png`: the others dimmed, the pane's veil still faint.
  `…-ghost-front.png`: the others ghosted.
- `cabin-seat-highlighted-others-ghost-front.png`: the seat lit in amber,
  clearly seen through the ghosted panes. `…-others-dim-front.png`: the
  others dimmed.

Frame times (median of five, software rendering): 28.7 to 31.7 ms; mount
84.6 to 110.3 ms.

### (b) The Pobeda car's existing build, drawn unchanged

`_build/pobeda_car/viewer.json`, version 14, SHA-256 `9c46a1ea…6307` at
both runs, mounted from a temporary directory of links to the build's
entries. Drawn by the base bundle (from its kept copy) and by the
change's, in one run, from the mount's default view and from
`THROUGH_THE_WINDSCREEN` (camera `[-600, -250, 1500]`, target
`[1300, 0, 650]`, before and above the bonnet, through the left pane of
the divided windscreen toward the front bench).

| view | pixels that differ (of 518,400) | largest difference |
|---|---|---|
| default | 0 | 0 |
| through the windscreen | 0 | 0 |

Pictures: `d200b9999812/car-default.png`, `d200b9999812/car-windscreen.png`
(base), `d5741924a085/car-default.png`, `d5741924a085/car-windscreen.png`
(the change). The windscreen is opaque tinted glass in both, as the
build's colour strings publish it. Mount 5.3 s (base) and 5.5 s (change);
median frame 34.6 and 29.9 ms (base), 27.7 and 29.1 ms (change), software
rendering.

### (c) The car's copy with materials: owed

The framework's task 8.3 had not made the copy when this was reached
(no published body of it under `packages/machinome/tests/_build_materials_evidence/`).
`PicturesTest.test_c_the_car_in_its_materials` draws it when
`MACHINOME_MATERIALS_CAR_COPY` names its published body; it was skipped.

## The project

`git -C /home/asa/devel/machinome/projects/engines-reconstruction status
--short` before this work: five untracked entries (`.jpg` and four files
under `pobeda-car-1955/sources/`). During the work, someone else's
changes appeared (six modified files under `pobeda-car-1955/simulation/app/`,
an untracked OpenSpec change `show-pobeda-exhibit-panels`, `checks/exhibit_panels.py`
and `simulation/app/exhibits/`), as the briefing said the repository was
being edited. Nothing of this work wrote there: the build was read
through links, served read-only, and its `viewer.json` kept its SHA-256.

## Gate (task 5.1)

- Widget suite, `npx vitest run`: first run 2 failed (the two pins of
  `src/document.test.ts`, above), 2363 passed, 2 skipped. After their
  update: **86 files, 85 passed, 1 skipped; 2367 tests, 2365 passed, 2
  skipped**, and one `Error: [vitest-worker]: Timeout calling
  "onTaskUpdate"`, the error `workflow/warts.md` records. The skips are
  the Curta's own document, absent from the bench
  (`src/run/profile-contact.test.ts`, `src/run/profile-installed-benchmark.test.ts`).
- `npx tsc --noEmit`: exit 0. `npm run build`: `d5741924…`.
- Viewer Python suite, `pytest tests -rfs`, with the bundle `d5741924…`
  and `TMPDIR` at its default: **4 failed, 350 passed, 7 skipped, 312
  subtests passed, in 8 min 5 s**. No run died of "Too many open files".
  - The three red cases `workflow/warts.md` records, not adjusted:
    `test_widget_e2e.py::ViewerMountApiTest::test_a_targeted_update_notifies_once_with_reconciled_state`
    and `::test_navigation_reads_focus_and_hidden_and_notifies_once_per_source`
    (`{'root': None, 'hidden': [], 'layer': None} != {'root': None, 'hidden': []}`),
    `::test_the_bundle_and_mount_handle_report_one_api_version`
    (`34 != 31`; it read 33 before this change).
  - `test_documentation.py::test_release_facts_stay_separate_from_current_source_capability`:
    `assert '33' == '34'`, the framework's `docs/conf.py`, owed by the
    framework's task 7.1 (see Departures).
  - Skips: `test_curta_drawing.py` twice (the Curta's own builds are not
    under the bench), `test_follow_the_slider.py:380` (Playwright's
    Firefox absent), `test_material_drawing.py` `PicturesTest` three times
    (`MACHINOME_MATERIALS_PICTURES` unset in the gate; run separately
    above), `test_one_lighting.py` class P (`MACHINOME_LIGHTING_BUILDS`
    unset).
- `openspec validate draw-a-part-in-its-material --strict`: valid.

While this ran, the orchestrating agent committed the framework's half
(`f3e783b4`, the fixtures included); this work stands uncommitted above
it, and `MaterialFixtureTest` passed in the gate against the committed
fixtures.

## Departures from the design

- **The look's helpers are in `src/color.ts`, not `CLEAR_OPACITY` in
  `src/tree.ts`.** `flexible.ts` cannot import `tree.ts` (which imports
  it), and the rule is one: `CLEAR_OPACITY`, `lookOpacity` and
  `lookParameters` live with the look in `color.ts`, and both kinds call
  `lookParameters`.
- **The holder takes a look or a colour.** `MaterialPresentation.mesh`,
  `recolor` and `setBaseColor` take a `Look` or, as before, a colour,
  which means the plain look of that colour; the name `setBaseColor` is
  kept, generalised to a look, as the design words it. A marking still
  hands its own colour. Every test that hands the holder a colour stands.
- **`materialForColor` is kept** beside `materialForLook`, as the plain
  look of a colour; a marking's material is built on it, unchanged.
- **Decision 4's press through a pane, and (a)'s hovered pane, were not
  done.** The scratch model's documents declare no `controls`, and a
  hover lift and a press both need a declared control. The fixture is
  not what that part of the design expects, so that line was stopped:
  no document was patched or derived. Picking is pinned by
  `partOnScreen` (through the pane, ghosted, hidden) instead, and the
  picking code is unchanged.
- **`src/color.test.ts` and `src/presentation.test.ts` did not go red** as
  the design's "Tests that go red" expected; said above.
- **`tests/test_documentation.py::test_release_facts_stay_separate_from_current_source_capability`
  is red** (`assert '33' == '34'`): it reads the framework's
  `docs/conf.py`, which the framework's task 7.1 moves to `34` and
  `1 to 16`; this cycle changes nothing in `packages/machinome`.

## Part B: the press through a pane, picture (c), the records

Written by the applying agent of the records and the archive, 20 December
2026, after the implementation's review. Nothing is committed.

### The press through a pane (design Decision 4)

Owed by the review of the implementation. The scratch model declared no
control; `packages/machinome/tests/materials_project/model.py` now gives
the running cabin one, as the framework's test models declare a press
(`tests/running_project/machine.py`, `Columns`): a control needs a
running root and a part a coordinate of the run poses, so the running
cabin's knob is a `PushKnob` assembly, a `Prismatic(axis=(0, 1, 0))` named
`push` holding the chromed `Knob` as `cap`, `Cabin.switch.drives(knob.push,
ratio=2.0)`, the instruction `'Switch on': Instruction({'switch': 1.0},
duration=0.5)` and the control `'press knob': Button(knob.cap, 'Switch
on')`. No interface was added. The posed and clocked cabins are unchanged.

- The framework's four `tests/test_material*.py` files and
  `tests/test_production.py` after the change: **204 passed, 161 subtests
  passed**; nothing went red.
- `python -m tests.materials_project.export_fixtures`, run again: the
  running document gains its `instructions`, its `controls` table, the
  coordinate `knob.push` and its law, and its knob becomes the assembly
  `knob` (no look) over the leaf `knob/cap` (the chrome look), the knob's
  model file unchanged; the posed and clocked documents differ from the
  committed ones only in their `mtime` fields. Manifests now `posed`
  `663eff7f…`, `running` `d85ff485…`, `clocked` `c89aa59f…`; receipt
  `0476d39e…`. The fixtures' `README.md` sentence on `running` says so.
- Against the new receipt, with the bundle `d5741924…`:
  `tests/test_material_drawing.py` 10 passed, 3 skipped (before the new
  test), `src/look.test.ts` 43 passed.
- **The test**,
  `MaterialDrawingTest::test_a_press_on_a_control_seen_through_a_pane_names_no_control`:
  the running cabin mounted with part controls presented, from `FRONT`.
  `controls()` lists `press knob`, its rectangle on screen and its point
  `null`; a real mouse click at the knob's centre, projected, gives no
  outcome and `switch` stays 0 after 1.5 s; with the front pane hidden the
  control's point is found and the same click completes `Switch on`
  (`[{'handle': 0, 'input': 'switch', 'status': 'completed', 'admitted':
  1}]`) and `switch` reaches 1. Green as written (it pins behaviour that
  exists).
- **Proved by a planted fault.** In `src/viewer.ts` `pickAt`, the nearest
  visible mesh was made to skip any mesh whose material is transparent
  (`nearestVisibleMesh(x, y, (one) => (one.material as
  THREE.Material).transparent)`), the bundle rebuilt (`e85ec029…`), and
  the test failed at `tests/test_material_drawing.py:361`:
  `AssertionError: {'x': 527.1564150502045, 'y': 370.19451374155835} is
  not None : a press reaches the knob through the pane`. The source was
  restored with the editor, the five sources hashing again as recorded
  above (`viewer.ts` `af18bfc5…`), and the bundle rebuilt to
  **`d5741924…`**, the hash
  recorded above. The whole file then: **11 passed, 3 skipped, 6 subtests
  passed**.

### (c) The car's copy with materials

The framework's task 8.3 made the copy (its `evidence/car_copy.py` and
`car-copy.json`): `forms.py`'s `PAINT`, `BRIGHT` and `GASKET` as
`SurfaceMaterial`s of their own colours (paint at roughness 0.3, chrome at
metallic 1 and roughness 0.05, rubber at roughness 0.9), `GLASS` as
`Material('glass', base_color='#5c7b89', transmission_weight=1)` declared on
`FixedGlass` and `MovingGlass`, and the five panes given `color=GLASS`
given `color=None`. Its body declares version 16; its 4043 model
references are the build's.

`PicturesTest.test_c_the_car_in_its_materials`, with
`MACHINOME_MATERIALS_PICTURES=1`,
`MACHINOME_MATERIALS_CAR=/home/asa/devel/machinome/projects/engines-reconstruction/_build/pobeda_car`
(its `viewer.json` `9c46a1ea…6307` before and after) and
`MACHINOME_MATERIALS_CAR_COPY` naming
`packages/machinome/tests/_build_materials_evidence/car-copy/viewer.json`:
1 passed in 209.7 s. Pictures under
`/home/asa/devel/machinome/machinome/WTs/materials/packages/machinome-viewer/tests/_build_materials_evidence/pictures/d5741924a085/`:
`car-copy-default.png` and `car-copy-windscreen.png`, beside
`car-default.png` and `car-windscreen.png`, the existing build drawn again
by the same bundle in the same run (they replace (b)'s pictures of the
change's bundle, taken by the same bundle).

What they show, looked at:

- **Through the windscreen** (`car-copy-windscreen.png` against
  `car-windscreen.png`): the cabin is seen through both halves of the
  divided windscreen, where the existing build shows two opaque blue-grey
  panes. The front bench in its cream upholstery, the steering wheel and
  column, the gear lever, the door trims and handles, and through the side
  windows the white background beyond are all clearly drawn; the glass
  itself is not seen as a surface at all beyond a very faint veil. The
  divider between the panes, chrome over glass in the copy, reads as a
  mid-grey rod where the build draws it pale. The rubber seal is black in
  both. The roof's paint, at roughness 0.3, shows a light sheen along its
  edge that the build's paint does not.
- **The default view** (`car-copy-default.png` against `car-default.png`):
  the interior is seen through the side windows and the backlight, where
  the build shows dark panes. The bumpers and the brightwork, chrome in
  the copy, read darker than the build's pale opaque colour, as the
  chromed knob of (a) does: polished metal reflecting the surroundings,
  dark at the sides.
- Times, software rendering: the copy mounted in 5350.8 ms, median frame
  30.2 ms (default) and 30.0 ms (windscreen); the build in the same run
  5151.3 ms, 47.8 ms and 36.0 ms.

What this does not show: that the car's own cycle will write its
materials this way (its `FixedGlass` and `MovingGlass` classes also hold
the divider, the door frames and caps, which in the copy are chrome over
glass); that the car rebuilds; any graphics card's cost.

`git -C /home/asa/devel/machinome/projects/engines-reconstruction status
--short` was the same before and after this run, taken in the same
session minutes apart: six modified files under
`pobeda-car-1955/simulation/app/` and eight untracked entries, someone
else's edits, as found.

### Records

- `CHANGELOG.md`: one bullet under `Unreleased`.
- `workflow/warts.md`: the sentence of the `test_widget_e2e.py` wart on
  the API pin now reads 34 against 31.
- ADR-092 and its line in `workflow/adrs/README.md`.
- `test_documentation.py::test_release_facts_stay_separate_from_current_source_capability`
  is green once the framework's `docs/conf.py` says API 34 and versions 1
  to 16 (the framework's evidence, Part B, has the run).
