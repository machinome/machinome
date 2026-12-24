# Evidence: draw-a-figure

Applied on the bench `machinome/WTs/figures`, branch `figures`, whose tree
was clean at `e9472c3b` when this work began, 24 December 2026. This machine has no graphics card: every timing and every picture
below was taken in headless Chromium under SwiftShader, software drawing, and
says nothing of a maker's machine.

## The commands

- Widget: `packages/machinome-viewer/machinome/viewer/web/widget`. One test
  file: `env -C <widget> npx vitest run src/<file>.test.ts`; the types:
  `env -C <widget> npx tsc --noEmit`; the bundle: `env -C <widget> npm run
  build`.
- The Python tests run from `packages/machinome-viewer` on
  `<bench>/.venv/bin/python -m pytest`.

## Bundles (task 1.2)

| | SHA-256 | bytes |
|---|---|---|
| base (`e9472c3b`, before any source change) | `b90175cf14d80eabd6b7a5d033d206ae05a979a589ab59a0d96e4fa8c3dee018` | 719986 |

Built from the unchanged source with `npm run build`; it reproduced the
bundle that stood in the ignored `dist/`.

## Red first (tasks 2.1, 2.2)

`src/figure.test.ts`, 63 tests, was written before any source change. On the
base its import of `./figure` does not resolve, so no test runs. With an
empty `src/figure.ts` in its place: **63 failed (63)**, each at the version
(`Error: http://view.test/1/doc.json declares document version 18, which this
viewer does not render; it renders version 17, the one form every machine is
published in`). With only the two numbers of `package.json` changed, so that
the documents are admitted and the figures are not yet known: **63 failed
(63)**, each for its own reason:

- **The drawing.** No mesh stands under a part with a `skin`: `Cannot read
  properties of undefined (reading 'geometry')`, `(reading
  'updateMatrixWorld')`, `(reading 'material')`; the assembly tree says it
  has no model (`expected [ { name: 'body', …(2) }, …(2) ] to deeply equal
  …`).
- **The pose.** A turn that is not finite, and an input only turns read, are
  not refused: `expected [Function] to throw an error`, twice.
- **Sharing.** No file is asked for: `expected [] to deeply equal
  [ Array(3) ]`, `expected [] to deeply equal [ 'body.skin' ]`; a republish
  with a file of other bones is taken: `promise resolved "undefined" instead
  of rejecting`.
- **Finding it.** `Cannot destructure property 'boundingBox' of 'mesh' as it
  is undefined`; the press on the raised hand reaches nothing: `expected
  false to be true`.
- **The refusals of a document** (21) and **of a file** (15): nothing is
  refused, `expected [Function] to throw an error`, `promise resolved
  "{ apiVersion: 38, …(31) }" instead of rejecting`; two were refused for
  something else (`got '/works.json declares the control "pre…'`, `got
  '/works.json carries the flexible node…'`).

The version, with the numbers changed and no test corrected: the whole widget
suite gave **384 failed, 1772 passed (2156)** in 21 files. Every one of the 21
reads a document of version 17 or pins 17 or 37. Reading 17 beside 18 for one
run, the pins of the tests' own documents corrected, left 18 red: the
committed exports of version 17 and the tests of the refusal of 17. So
nothing but the numbers was red. In Python, `tests/test_bundle.py`,
`tests/test_cli.py` and `tests/test_documentation.py`: 6 failed (`38 != 37`,
`[18] != [17]`, `assert '37' == '38'` for the manual's `source_viewer_api`,
which the framework's half writes).

**The still** (`tests/test_figure_capture.py`, 3 tests, once the framework's
`serialize_node` took a `skin_path`), before `stage.py` was touched, 3
failed: `KeyError: 'skin'`; `AssertionError: ViewerError not raised` for the
file that is missing; and the picture, refused by the viewer itself:
`CaptureError: Browser viewer failed to mount: Error: viewer.json carries the
node "first", whose bone "high" has the head undefined, which is not three
finite numbers.`

**The export.** `tests/fixtures/figure/` came from the framework's half after
the drawing was built, so its test in `src/figure.test.ts` (the 64th) and
`tests/test_figure_drawing.py` were seen red on planted faults instead: see
below. The browser test was written, and first run green, on a stand-in
export made by hand in the scratch directory, before the fixture existed.

## Green, and the planted faults (task 4.6)

`src/figure.test.ts`: 64 passed (64). At the three states of `posed.json`,
over the 7,896 vertices of the four parts, picking finds every vertex within
0.00000085 mm of Python's, which is the rounding of `posed.json`; the
shader's arithmetic on the single-precision matrices the card is given,
within 0.000074 mm.

Each fault was planted alone in the
source, `src/figure.test.ts` run, and the source put back:

| Fault | Red |
|---|---|
| a parent's motion left out | 3 (`body at {"bow":50,…}: expected 70.04… to be less than 0.0001`) |
| `'attached'` in place of `'detached'` | 1 (`body shaded: expected 182.25… to be less than 0.001`) |
| the bounds left from the pose before | 3 (`body: expected 0.564… to be less than 0.001`; the press; the arm in view) |
| the box at rest | 2 (the bounds; the press on the raised hand) |
| the box in the world kept after a pose | 1 (`body in the world: expected 0.564…`) |
| the vertices not bent again after a pose | 4 (`body at {"raise":80}: expected 103.04…`; `expected 2 to be 4`) |
| the skeleton's texture not freed | 2 (`expected [] to have a length of 10 but got +0`) |
| the skeleton a republish replaces not freed | 1 (`expected "spy" to be called 1 times, but got 0 times`) |
| the file's normals not used | 1 (`body: expected 1.000… to be less than 0.00001`) |
| a turn missing from the names read | 12 |
| the turns missing from the names that place something | 1 (`expected [Function] to throw an error`) |
| the head left out of the formula | 13 |
| the kind shaded flat | 2 |
| a pose that moves no bone written all the same | 1 (`expected 14 to be 1`) |

The parent's motion left out, against the export: `smith/body at
{"raised":35,"bow":30}: expected 542.89… to be less than 0.0001`.

Planted in a copy of the bundle and read by `tests/test_figure_drawing.py`:

| Fault | Red |
|---|---|
| the normals left at rest by the shader | 3 (`45.03… not less than 4 : the arm turned over is lit from another side`; the body's directions off by 24.0 degrees on average, the shirt's by 13.8) |
| `'attached'` in place of `'detached'` | the outline of the placed figure's parts, at each state |

## The still (tasks 2.2, 4.5)

`tests/test_figure_capture.py`: 3 passed. `machinome snapshot
tests/blend_project/workshop.py:Workshop --viewer web --drive raised=70`, the
framework's command on its own project, wrote a picture with both arms
raised, the apprentice's half as far, each figure in its colours.

## The exports at version 18 (tasks 3.3, 5.1)

Each was made again by what made it, on this bench, after the framework's
half published 18, and compared with the one at `e9472c3b`: the same names
and bytes of every model file, and the same document but for `version`, the
`mtime` stamps and, where the export records one, `source`.

- `machinome export … --no-widget`: `spinner`, `marked`, `calculator`,
  `regulator`, and `Valvetrain`, whose text `src/draw-on-change.test.ts`
  holds.
- `tools/generate_control_fixtures.py`: the five of `direct-motion`.
- `pose-admission/regenerate.py`, with its receipt.
- `python -m tests.{coat,when,materials,color}_project.export_fixtures`:
  `coat`, `conditional`, `materials` and `state-color`, with their receipts.
- `tools/generate_machine_corpus.py`'s `build()`: `src/machine-corpus.json`,
  433,613 bytes, MD5 `5de3093aa2df26b16dc0232ccc8b8634`; every recorded
  number is as it was, and it is byte for byte the framework's own.
- The generator's `document_of`: `ENDLESS`, `REFIRING` and `CHATTERING`, in
  `src/runtime/{events,split}.test.ts`.
- `tests/base.py`'s `published_document`: the 20 documents of
  `src/runtime/rate-fixtures.json` and the 5 of `play-fixtures.json`, equal
  but for `version`. The numbers recorded beside them were not made again.

Left as they were: `src/runtime/rack-fixture.json`, version 17, whose machine
was written in a scratch script that was not kept, and which only the
machine's own reader opens; `pascaline`, `touched` and `lock`, version 5,
other projects' builds.

## Pictures (task 5.2)

`tests/test_figure_drawing.py`, 7 passed, on the built bundle in headless
Chromium. What it measured:

- At each of the three states, each part of each figure drawn alone fills the
  outline of Python's vertices: no pixel beyond it and none missing inside
  it, but for the one pixel of the outline itself.
- In no colour a part shows its directions. At the middle of 880 facets of
  the body, bent at the chest and turned at the shoulder, they are the file's
  turned with the bones within 0.80 degrees on average and 4.09 at most, and
  4.23 on average from the facets' own: it shows no facets. The shirt's 48
  are within 0.25 on average and 1.46 at most.
- The arm turned half round about its own line: the upper half's mean level
  126.2 and the lower's 67.0, before and after.
- The highlighted body pure in green (124.6, 255.0, 69.0); the ghosted one
  (227.1, 224.0, 222.5) where the page is white; the picture put back is the
  same, pixel for pixel.

Looked at, each one:

- **At rest.** Two people made of a tube and a box beside a grey six-sided
  grindstone: the smith in a brown shirt with a light brown body, the
  apprentice, turned a little, in a blue shirt with a dark brown body. Each
  has an arm straight out to the right.
- **The arms raised.** The smith's arm stands 70 degrees up and the
  apprentice's 35. The shirt follows at the shoulder, its edges sharp, with
  no gap to the body.
- **Both bowed.** The smith leans toward the eye and the apprentice away from
  it, so the underside of the blue shirt shows; their arms have swung; the
  grindstone has not moved.
- **Highlighted and ghosted.** The smith's body whole in green through its
  own shirt, faint: one unbroken tube from foot to hand, bent smoothly at the
  shoulder. Everything else is a faint grey.
- **By its directions.** The body's colours run round the bend without a
  step. The shirt's flat faces are each of one colour, the long ones blending
  only where the bones share them, and its edges are sharp.
- **The arm turned over.** Light above and dark below, as before the turn.
  Where the shoulder takes a half turn the tube is pinched to a point: that
  is what the weighted mean of two bones gives, in Blender too without its
  Preserve Volume, and it is what the framework's vertices say.
- **The layer.** The apprentice's blue shirt alone, bent as the figure stands.
- **The raised hand under the pointer.** The smith's body lighter, as a part
  that can be pressed is drawn, the arm up.

**What has no figure is drawn as before.** The present exports, 26
documents with `Valvetrain` among them, each mounted in the bundle of 1.2 at
version 17 and in the new one at 18, at rest and after each of two carries of
its inputs: **78 of 78 pictures the same, pixel for pixel**, and the machine's
state and the view the same. In three of the 78 the parts had left the view
and the picture is empty.

## Departures from the design

- **A part's box in the world** (Decision 4) is the union of its bones' boxes
  each carried there in one motion, `matrixWorld` times the bone's, not the
  part's own box boxed a second time by `matrixWorld`. Boxed twice, a turned
  figure with a turned bone gets a larger box than a rigid part in the same
  place, and the spec asks for the same. The mesh's own box and sphere, which
  three.js culls and picks by, are as the design has them.
- **`src/operations.ts`** is new: the functions that compose a part's
  operations left `src/tree.ts` for it, unchanged, so that a bone's turns are
  composed by the same ones without `tree.ts` and `figure.ts` importing each
  other.
- **A pose that leaves every bone where it stands** is not written, so it
  draws nothing and bends nothing.
- **A document's figures are refused** (Decision 7) before its machine is
  read, beside the check of its markings, not on the walk of the names; the
  names its turns read are checked on that walk.

The viewer casts no shadow anywhere (`castShadow` and `shadowMap` are in no
source), so there is none of a figure's to check.

## Ten people (task 5.3)

Software drawing, on a busy machine (load 14 to 20 on 16 processors). A
document made for the measurement and not kept: ten figures over one body of
13,248 vertices and 25,920 triangles (a file of 1,001,120 bytes) and one hat,
19 bones each, ten of them turned by an expression of one input, each figure
in its own phase; beside them a box another input turns. The page is 960 by
600 pixels. Smallest, median and largest of 40 poses, in milliseconds:

| | every figure moving | only the box moving |
|---|---|---|
| the pose: `machine().run(0.016)`, the machine solved, the ten figures' motions and bounds found | 0.7 / 1.3 / 75.3 | 0.5 / 0.7 / 1.3 |
| `partOnScreen` on each of the ten hats after the pose, the ten together | 18.2 / 19.8 / 43.0 | 16.7 / 18.0 / 45.2 |
| the same ten asked again, nothing moved | 16.1 / 17.3 / 27.0 | 16.3 / 17.4 / 37.8 |
| one hat | 1.1 / 1.7 / 12.3 | 1.0 / 1.7 / 11.0 |
| one drawing, waited for | 321 / 374 / 516 | 321 / 362 / 396 |

Every one of the ten hats was found in every pose. The largest pose is the
first. Bending the bodies the rays pass through is the 2.5 ms between the
second row and the third; the rest is three.js asking every triangle of a
body whose box the ray enters, as it asks a rigid part's.

A viewer with its loop running, 20 frames each after 1.5 s, waited for: every
figure moving, median 179 ms a frame; only the box moving, 192 ms; nothing
moving, 16.7 ms, and nothing is drawn. Drawing 260,000 triangles in software
is the whole of it.

## The last runs (task 5.4)

- The widget's whole suite, `npx vitest run`: 81 files, **2159 passed**, none
  failed or skipped.
- `npx tsc --noEmit`: clean.
- `npm run build`: SHA-256
  `c81673d36ccbe2978126b5d83bb6d30ea6e4677fd53f400e53857abda027a20b`,
  734,447 bytes, 14,461 more than the base.
- The 17 Python test files this change corrects and its two new ones, in one
  run: **211 passed, 7 skipped**, 83 subtests passed, in 366 s. The seven ask
  for an environment variable: the coat's and the materials' pictures kept
  for a person, and the comparisons with a build of the car.

The package's whole Python suite was not run here: it is the reviewer's.

## The review

The fourth weight of a vertex, set to 0 in the attribute the shader reads and
then in the bending that picking and the bounds use, was not noticed: no body
of the tests had a vertex on more than two bones. A ring of the coat now hangs
on four. With the first fault three tests of `figure.test.ts` fail and with the
second one; without them the 64 pass.

## The suites

Run once on 24 December 2026, at the same time as one another. The widget's:
81 files, 2159 tests, all passed; the types are clean. The Python suite, in
three parts and `test_real_time_playback.py` by itself after them: 315 passed,
14 skipped, none failed. The skips wait for a variable that names a folder of pictures, for Firefox, or for
the lock project's move to the one model.
