# Evidence: light-every-part-from-its-surroundings

Applied on the bench `machinome/WTs/materials`, branch `materials`, above
the planning commit `13d53534`, 19 December 2026, by the applying agent.
Nothing is committed. Every timing below was taken in this machine's
headless Chromium under SwiftShader, which is software rendering, and says
nothing of a graphics card.

The first applying agent stopped at two measurements that missed the
design's criteria, L1 (the mean light a part receives, beyond 5 %) and R3
(a face's flatness), changing no constant, threshold or recorded base
figure. The reviewer, the orchestrating agent, decided both
(`proposal.md`, "Review of the implementation"): the excess is the
surroundings' reflection on a 0.1 / 0.6 part and is accepted; L1 now holds
the light that follows a part's colour and the reflection's amount as two
facts, and R3's spreads over a coloured face are recorded again from this
change's bundle. A second applying agent carried that out in the tests
and the records, with no source change, and finished the change; its
results are under "Decided" below. Everything the first agent recorded is
kept as it was.

## Bundles

| | SHA-256 |
|---|---|
| base (`13d53534`, before any source change) | `35726f428504531aabbe55637f1026cf3868267f80b24ceccd0648c0f617f403` |
| the change (tasks 4.3 to 7.1, and again after the mutations) | `1f9d8aac85534dbcb0db5023ee3e9250020b1a0eda48268bab134f8a442cef26` |
| task 4.2 only (no regeneration on restore yet) | `fc3d30b794a6ebfc30e0705e5c2f4a06f6187f5df8e13277e97410cb44d5b8e6` |

## Red first

- **2.2, `tests/test_one_lighting.py` on the base bundle.** L1 printed the
  base figures (recorded into the test, below) and failed only for want of
  them. L2 red for its stated reason: `L2 -x 173.0 -z 173.0`,
  `AssertionError: 0.0 not greater than or equal to 50`. L3 green on both
  modes (`widest difference after the restore 0`). L4 green once corrected
  (see Departures). L5: `[24.4, 25.1, 28.9, 30.1, 31.7] median 28.9` ms.
- **3.1, on the base source.** `src/surroundings.test.ts`: `Error: Cannot
  find module './surroundings'`. `src/surroundings-viewer.test.ts`: 11 of 12
  red, each first at the absent generation (`expected [] to have a length
  of 1 but got +0`, `no generation: expected -1 to be greater than or equal
  to 0`, `the picture was not lit by a generation`); V7 green on the base,
  as a guard against a map set on a material can only be.
- **4.2.** `src/surroundings-viewer.test.ts` 10 of 12 green, V5 red in both
  modes: `expected [ { …(3) } ] to have a length of 2 but got 1`.
- **4.3.** L3 with the bundle of 4.2: `L3 continuous widest difference
  after the restore 50`, `L3 on-demand ... 50`, `AssertionError: 50 not less
  than or equal to 1 : the picture changed through a restore`. With the
  restore listener: V5 green, L3 `0` on both modes.
- **4.4.** Before the stand-in, each file red at the real generator's
  constructor, `TypeError: this._renderer.compile is not a function`:
  `app` 27 of 27 failed, `draw-on-change` 62 of 62, `follow-the-slider` 55 of
  55, `machine-change` 11 of 11, `layers` 40 of 40,
  `share-one-geometry-viewer` 4 of 5. After: 27, 62, 55, 11, 40 and 5 passed.
- **5.1.** With the change's bundle, before the change to the tests:
  `R1 mount {'created': 42, 'deleted': 39, 'bytes': 344676}`,
  `AssertionError: 42 != 3`; `B1 mount {'created': 41, 'deleted': 39, ...}`,
  `AssertionError: 41 != 2`. After: R1 and B1 green; an empty mount
  `{'created': 39, 'deleted': 39, 'bytes': 127668}` leaves no buffer.

## L1: the light a part receives, averaged over six faces

Linear light, the mean over the six faces (`NEAR_FACES` from `CUBE_VIEW`,
`FAR_FACES` from `(-95, 70, -60)`), per channel r, g, b.

| colour | base | after | after − base | ratio |
|---|---|---|---|---|
| `#c08040` | 0.16321, 0.06883, 0.01752 | 0.17486, 0.08190, 0.03142 | +0.0116, +0.0131, +0.0139 | 1.071, 1.190, 1.793 |
| `#808080` | 0.06749, 0.06883, 0.07089 | 0.08085, 0.08278, 0.08510 | +0.0134, +0.0139, +0.0142 | 1.198, 1.203, 1.200 |
| `#202020` (printed only) | 0.005366, 0.005415, 0.005648 | 0.01872, 0.01917, 0.01979 | +0.0134, +0.0138, +0.0141 | 3.49, 3.54, 3.50 |

**Red: every asserted channel misses 5 %.** What the figures show: the
excess is nearly the same amount, about 0.012 to 0.014 of linear light, in
every channel of every colour, dark grey included; a fault in the 1.2/π
scale would scale with the colour instead. C1 to C3 confirm the scale by
arithmetic (green), and MU7 shows what a wrong scale does (×2.2 to ×8.4).
The excess has the shape of the surroundings' reflection, which a 0.1 / 0.6
part takes on top of its diffuse light and which the hemisphere light never
gave; the design expected it within 5 % ("Risks"), and on a mid grey it is
about 20 %. That is a reading of the numbers, not a proof: no test here
separates the reflection from the diffuse part.

## R3: the faces of a box

Sums of sRGB channel means, faces +x, −y, +z (`NEAR_FACES`), from
`CUBE_VIEW`, after the change; the recorded base figures are untouched.

| look | +x | −y | +z | gaps | at least | spreads (recorded) |
|---|---|---|---|---|---|---|
| plain | 250.36 | 210.04 | 368.20 | 117.84, 40.32 | 26, 27.5 | 2, 2, 7 (0, 0, 0) |
| lit, any others | 491.00 | 478.44 | 539.40 | 48.40, 12.56 | 8.5, 7 | 2, 2, 7 (0, 0, 0) |
| among the others, dimmed | 159.56 | 131.76 | 264.64 | 105.08, 27.80 | 18.5, 16.12 | 2, 2, 9 (0, 1, 0) |
| among the others, ghosted | 688.04 | 682.52 | 706.48 | 18.44, 5.52 | 4.04, 3.98 | 1, 1, 1 (0, 1, 1) |
| inside out (−x, +y, −z inner sides) | 250.88 | 208.00 | 349.92 | 99.04, 42.88 | 26, 27.5 | 2, 0, 2 (0, 0, 0) |

The order (top, right, front) and the gaps hold in every look, as the
design predicted (it predicted gaps of 89 and 38; measured 118 and 40).
**Red is the flatness check**, `a face not flat`: a face's 25 samples now
spread by 2 steps (the top face by 7, 9 when dimmed) where the base
recorded 0 and the test allows 1; only the ghosted look passes. The
surroundings' reflection depends on the direction from which each pixel is
seen, so a flat face is no longer one colour. Seven coloured looks and the
inside-out cube are red; the colourless looks and the marked check are
green (`R3 marked {'changed': 1315, 'coloured': 1170}`, against 1309 and
0.89 on the base).

## The other measurements, after

- L2: `-x 191.6 -z 91.4` (predicted about 107 apart): green.
- L3: `widest difference after the restore 0` on both modes: green.
- L4: at mount 6 textures created, 1 deleted, 2 framebuffers created, 1
  deleted, 1 renderbuffer; after disposal 6 and 2 textures, 2 and 2
  framebuffers, 1 and 1 renderbuffers: 4 textures left, as on the base;
  green.
- L5: `[83.6, 94.9, 96, 97.6, 134.9] median 96` ms to a resolved mount,
  against a median of 28.9 on the base: about 67 ms more, software
  rendering.

## Mutations

Each applied alone, its named tests run (the bundle rebuilt for the
browser ones), and the source put back. Restoration is proven by the
SHA-256 of the two source files, recorded before the first mutation and
read again after (`viewer.ts` `5f45a319…43e3`, `surroundings.ts`
`c87e885d…9944`), and by the final rebuild's `1f9d8aac…cef26`.

| | mutation | named tests | result |
|---|---|---|---|
| MU1 | fill light added back, no environment | V1, L2 | V1 red in both modes (also V3, V6); L2 `-x 173.0 -z 173.0`, red |
| MU2 | made lazily at the first draw | V2 | V2 red in both modes (also V4, V6) |
| MU3 | no regeneration on restore | V5, L3 | V5 red in both modes; L3 `50`, red |
| MU4 | target not disposed | V3, V4, L4 | V3 (both modes and the scene test), V4 red (also V6); L4 `5 != 4 : textures left behind` |
| MU5 | source Y up | S1, S2, L2 | S1 red, S2's rings red, C1 to C3 red; L2 `-x 195.8 -z 200.36`, red |
| MU6 | `b = 0` | C3, R3 | C3 red (also S1's grading); R3 red, but first at flatness, which is red unmutated; its plain gaps fall to about 4 (+x 247.84, −y 252.12), below 27.5, and one look's order turns |
| MU7 | scale 1.0 | C1, L1 | S1, C1 to C3 red; L1 about ×2.5 on a mid grey |
| MU8 | `scene.background` the environment | V1, `test_capture.py` | V1 red in both modes; `test_capture.py` 3 red (`255 != 0` at the transparent border and corner, the marked capture) |

The source of MU3 and MU4 was checked by hash once, after both restores.

## Gate

- Widget suite, `npx vitest run`: 84 files, 83 passed, 1 skipped; 2,282
  tests, 2,280 passed, 2 skipped. The skips are the Curta's own document,
  absent from the bench (`src/run/profile-contact.test.ts`,
  `src/run/profile-installed-benchmark.test.ts`), as on the base. One
  `Error: [vitest-worker]: Timeout calling "onTaskUpdate"`, and the process
  slow to exit; the base run had the same error (2,257 passed, 2 skipped).
- `npx tsc --noEmit`: exit 0. `npm run build`: `1f9d8aac…cef26`.
- Viewer Python suite, `pytest tests -rfs`: 17 failed, 330 passed, 4
  skipped, in 6 min 47 s.
  - 3 red **on the base before any change** (proved by a base run of the
    whole suite: 3 failed, 325 passed, 3 skipped):
    `test_widget_e2e.py::ViewerMountApiTest::test_a_targeted_update_notifies_once_with_reconciled_state`
    and `::test_navigation_reads_focus_and_hidden_and_notifies_once_per_source`
    (`{'root': None, 'hidden': [], 'layer': None} != {'root': None, 'hidden': []}`),
    `::test_the_bundle_and_mount_handle_report_one_api_version`
    (`32 != 31`): expectations older than the layers change. Not touched.
  - 8 R3 (seven looks of the coloured cube, the inside-out cube) and 6 L1
    (two colours, three channels): the stopped lines above.
  - Skips: `test_curta_drawing.py` twice (the Curta's builds are not under
    the bench), `test_follow_the_slider.py:380` (Playwright's Firefox
    absent), `test_one_lighting.py` class P (`MACHINOME_LIGHTING_BUILDS`
    unset).
  - Green among those the design expected to stay green: R1, R2, B1 to B3,
    `test_capture.py` (transparent border and corner), the marked-document
    probes of `test_widget_e2e.py`, `test_draw_on_change.py`,
    `test_state_color.py`, `test_asset_load_order.py`,
    `src/shared-materials.test.ts`.

## Pictures

Class P, 960 by 540, from the default framing and its mirror (the camera
reflected about the target in x and y). Before:
`/home/asa/devel/machinome/machinome/WTs/materials/packages/machinome-viewer/tests/_shots/one-lighting/35726f428504/`.
After:
`/home/asa/devel/machinome/machinome/WTs/materials/packages/machinome-viewer/tests/_shots/one-lighting/1f9d8aac8553/`.
Ignored by git. The builds' documents were read only and were the same
bytes at both runs: `pobeda_car/viewer.json` `9c46a1ea…6307` (version 14),
`otto/viewer.json` `5a8cd759…8277` (version 4); the project's `git status`
was the same before and after.

| picture | pixels that differ (of 518,400) | largest difference (of 255) |
|---|---|---|
| astrarium, both views | 0 | 0 |
| calculator, both views | 0 | 0 |
| carriage, both views | 0 | 0 |
| clearing, both views | 0 | 0 |
| regulator, both views | 0 | 0 |
| marked-unmarked (the twin), both views | 0 | 0 |
| lock default / mirror | 12,253 / 10,117 | 36 / 48 |
| marked default / mirror | 3,883 / 8,412 | 24 / 20 |
| otto default / mirror | 21,126 / 22,815 | 36 / 37 |
| pascaline default / mirror | 1,694 / 2,427 | 34 / 20 |
| pobeda_car default / mirror | 52,439 / 50,972 | 37 / 59 |
| touched default / mirror | 1,825 / 2,570 | 34 / 20 |

The colourless controls are identical. In `marked`, of the changed pixels
3,533 (default) and 7,950 (mirror) were neutral in the base picture, as the
markings' `#FFFFFF` and `#C0C0C0` are; of the rest, 328 and 459 touch a
changed neutral pixel (a marking's antialiased edge), and 22 and 3 stand
apart, by at most 9 and 6 steps, unexplained by this check. Times to a
resolved mount (software rendering): the car 4,056 ms before and 4,167
after; the Otto 241 and 292; the fixtures 33 to 99 before, 63 to 133 after.

## Departures from the design

- **L4's criterion.** "After `dispose()`, deleted equals created" cannot
  hold on any bundle: three.js 0.156.1 makes four placeholder textures
  with every context (`WebGLState.js` 393-399) and never deletes them; the
  base measured 4 created, 0 deleted. The test asserts instead that what a
  disposed viewer leaves equals what the base left, 4 textures and no
  framebuffer, recorded once from the base bundle before any source
  change.
- **L3 waits three frames between the loss and the restore**, as
  `test_draw_on_change.py` does: Chromium sends no `webglcontextrestored`
  when the restore is asked within the loss's dispatch. A first run without
  the wait hung for hours; the script now fails by name after 30 s.
- **C3 is checked in irradiance**: the design's
  `b·1.2·(sky + ground)/(3π)` is the same share divided by π, as a matt
  surface returns it. Decision 1's "`b·(sky + ground)/3` less" omits the
  1.2 scale.
- **Class P also photographs `marked`'s unmarked twin**, to tell where the
  markings are; and the whole class skips when `MACHINOME_LIGHTING_BUILDS`
  is unset.
- **B1's empty mount draws nothing**: `setView(view())` on a document with
  no part is refused ("camera and target must be distinct"); the buffers
  are made at mount.
- **No byte-equal copy of the source was saved** for the mutations: the
  campaign forbids writing files from the shell and `viewer.ts` is too
  large to rewrite whole; restoration is proven by hash instead.

## Decided

The first agent stopped at L1 (5 %) and R3 (flatness), as the design
ordered ("If the mean misses by more, the applier stops and reports the
figures; a correction of the scale is the reviewer's to decide, not the
applier's to tune", and "if R3 fails, stop and report the faces'
figures"), and left the changelog, ADR-091, the sync and the archive
undone. The reviewer, the orchestrating agent, decided both on
19 December 2026 (`proposal.md`, "Review of the implementation") and
judged the pictures (task 7.3). A second applying agent, with no change
to the source and with the change's bundle `1f9d8aac…cef26` confirmed by
hash before it began and when it finished, did the rest, below.

### The new L1

`test_l1_a_parts_own_light_is_the_bases_and_it_reflects_one_small_amount`
keeps the measurement and the recorded base figures and asserts two
facts:

- **(a) the light that follows the colour is the base's**: for every pair
  of the three colours and every channel in which the base six-face means
  differ by more than 0.02 (seven of the nine: orange against mid grey in
  red and blue; orange against dark grey in red and green; mid grey
  against dark grey in all three), the difference after the change is
  within 5 % of the base's. Measured, after over base: 0.982, 1.006;
  0.989, 0.989; 1.000, 1.003, 1.001. Worst 1.8 %.
- **(b) the reflection is one amount**: for every colour and channel,
  after less base lies between 0.009 and 0.017 of linear light, the
  measured range 0.0116 to 0.0142 with a fifth of allowance each side.
  Measured: `#c08040` 0.01165, 0.01308, 0.01390; `#808080` 0.01335,
  0.01395, 0.01421; `#202020` 0.01336, 0.01375, 0.01415. Lowest 0.01165,
  highest 0.01421.

Run alone with the change's bundle: 1 passed, 16 subtests passed.

### The new L1 bites

Each mutation applied alone with Edit, the bundle rebuilt, L1 run alone,
and the source put back with the reverse Edit.

| mutation | file SHA-256 mutated → restored | bundle | (a) | (b) |
|---|---|---|---|---|
| MU7 again: scale 1.0 in `surroundings.ts` | `8d4631e4…ddf4` → `c87e885d…9944` | `9e51cd0b…dcf4` | red, 7 of 7: ratios 1.94 to 2.04 (`0.0640… not less than or equal to 0.0031… : the light that follows a colour moved`) | red, 9 of 9: 0.039 to 0.191 (`0.1909… not less than or equal to 0.017 : the reflection is too strong`) |
| roughness 0.6 made 0.2 in `tree.ts`'s `materialForColor` | `1aa894fd…b625` → `a5832075…ec9a` | `b39ff379…8de1` | green, 7 of 7: ratios 0.957 to 0.983 | red, 9 of 9: 0.0171 to 0.0240 (`0.01714… not less than or equal to 0.017 : the reflection is too strong` for `#c08040` red, the closest) |

The roughness mutation leaves (a) green, as intended, but its worst ratio,
0.957, is within 0.7 % of (a)'s bound: a sharper reflection does move the
difference between two colours a little. After both, the three source
files read `viewer.ts` `5f45a319…43e3`, `surroundings.ts` `c87e885d…9944`
and `tree.ts` `a5832075…ec9a` (its digest before the mutation), `git diff`
shows nothing on `tree.ts`, and the rebuilt bundle is `1f9d8aac…cef26`.

### R3's spreads, recorded again

R3 run with the change's bundle, each face's spread (the widest range of
one channel over its 25 samples) read from its printed lines, faces +x,
−y, +z:

| look | measured | first agent's table |
|---|---|---|
| plain | 2, 2, 7 | 2, 2, 7 |
| lit, the others kept | 2, 2, 7 | 2, 2, 7 ("lit, any others") |
| lit, the others dimmed | 2, 2, 7 | 2, 2, 7 ("lit, any others") |
| lit, the others ghosted | 2, 2, 7 | 2, 2, 7 ("lit, any others") |
| among the others, kept | 2, 2, 7 | 2, 2, 7 (with plain) |
| among the others, dimmed | 2, 2, 9 | 2, 2, 9 |
| among the others, ghosted | 1, 1, 1 | 1, 1, 1 |
| hidden and shown | 2, 2, 7 | 2, 2, 7 (with plain) |
| inside out (−x, +y, −z) | 2, 0, 2 | 2, 0, 2 |

No figure differs from the first agent's. These are written into
`tests/test_rigid_part_normals.py` as `SPREADS` and `INSIDE_OUT_SPREAD`,
with the bundle and date beside them; the order, gaps and colourless
figures are the older base's, untouched, and the allowance of one step
more stays. The file run alone: 6 passed, 16 subtests passed.

### The final gate

No widget file was changed by the second agent, so neither the widget
suite nor `tsc --noEmit` was run again; the bundle was rebuilt only for
the two mutations and their restoration. The viewer's whole Python suite,
`pytest tests -rfs` from `packages/machinome-viewer` with the change's
bundle `1f9d8aac…cef26`: **3 failed, 331 passed, 4 skipped, 287 subtests
passed, in 6 min 46 s.** The three failures are the three red on the base
before any change, untouched (`test_widget_e2e.py`'s two `'layer': None`
tests and its `32 != 31` API-version test). The skips are the four
listed above: `test_curta_drawing.py` twice, `test_follow_the_slider.py:380`
(Playwright's Firefox absent) and `test_one_lighting.py` class P
(`MACHINOME_LIGHTING_BUILDS` unset). After the changelog bullet,
`tests/test_documentation.py` and `tests/test_version.py` were run again:
19 passed.

## The reviewer's own checks (the orchestrating agent, 20 December 2026)

Made after both applying agents had reported, on the uncommitted tree:

- The bundle on the bench is `1f9d8aac…cef26`; `viewer.ts` and
  `surroundings.ts` have the hashes recorded above before and after the
  faults below.
- `src/surroundings.test.ts` and `src/surroundings-viewer.test.ts`: 23
  passed. `tsc --noEmit`: exit 0. `tests/test_one_lighting.py`,
  `tests/test_rigid_part_normals.py` and `tests/test_share_one_geometry.py`
  together: 15 passed, 1 skipped (class P, the variable unset), 34
  subtests passed.
- Four faults neither agent had planted, each alone, the source put back
  from a copy kept outside the bench:
  the grading reversed (`GRADING = -0.8`): S1's grading test and C3 red;
  the sky and the ground exchanged: S1 (two tests) and C2 red;
  the restore listener making new surroundings without setting them on
  the scene: V5 red in both modes;
  `dispose()` no longer releasing the surroundings: V3 (three tests) and
  V6 red, V4 green, as it should be, since the refused mount still
  releases them.
- The before-and-after pictures were read as the proposal's "Review of the
  implementation" says.
