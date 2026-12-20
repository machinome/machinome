# Evidence: read-a-conditional

The viewer's companion of the framework's `choose-by-a-condition`, applied
on the bench `machinome/WTs/materials` (branch `materials`, head
`62ed21dc`), on top of the framework change's uncommitted, reviewed work.
Every timing below was taken in this machine's headless Chromium with
software rendering (SwiftShader); none says how fast a graphics card draws.
Nothing was committed.

## The bundle

| | SHA-256 of `dist/machinome-viewer.js` |
| --- | --- |
| base (task 2.1), built before any source change | `1f9d8aac85534dbcb0db5023ee3e9250020b1a0eda48268bab134f8a442cef26` |
| final (tasks 4.3 and 5.1), built twice, identical | `d200b9999812759a30f2d86300dd71172dd3d19193f3716cef9e595a83bbb875` |
| red proof of 4.3 only: the final source with `15` taken out of `machinomeDocumentVersions` | `249b0632f55cbcb395cf24363b2b53d0c455da0b6b23b05d869e22bde717ad1b` |

The base build reproduced the bundle already in `dist/` byte for byte.

## Red first

**`src/conditional.test.ts`**, written before any source change (18
tests then; the 19th is below): 8 failed, 10 passed.

- The four reader cases of design Decision 1 (`a standard-produced posed /
  clocked / running document, declared 15, runs as its own kind`, `the
  producer's own version 15 machines load as their kinds`):
  `/fifteen.json declares document version 15, which this viewer does not
  render; it renders versions 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14.`
  (`/Feed.json` for the last).
- The four refusals of design Decision 2 (in an operation, in a `bindings`
  entry, in a colour condition, in a running program's and a clocked
  machine's expressions): `expected [Function] to throw an error`
  (`Feed: expected [Function] to throw an error` for the last).
- The eight evaluator cases of design Decision 4 passed at once: the
  evaluators are unchanged and already honour the conditional. They were
  proved able to fail by planting the multiplication idiom in the walk's
  ternary (`chosen * A + (1 - chosen) * B` in `expressions.ts`'s `compute`),
  with the editor: all eight failed, the walk's with `expected NaN to be 7`,
  `expected NaN to be +0`, `expected NaN to be 90`, `expected NaN to be
  -0.5`, `expected NaN to be 10`, the flat-pass poses with `Cannot pose seat
  operation 0 (t, [...]): expression "((x != 0) ? _d : 7)" evaluated to
  NaN` (and the same for `_r`, `_a`). The source was restored with the
  editor; `git diff` of `expressions.ts` is empty.
- After `package.json` read 15 and before design Decision 1, the reader
  cases passed (the loader already took the kind from the payload for every
  version 14 or later: `(version >= 5 && version < 14) || program`), and the
  four refusals still failed as above.

**The 19th case**, added when reading the running engine's loader for other
version 14 equalities (see "Departures"): `admits profile, Follow and
time-drive programs in version fifteen, as in fourteen`, red three times in
turn, one gate opened each time:

- `/v15.json declares document version 15 and its finite profile table
  requires document version 13 or 14.`
- `... its edge 0 ((low, high, ball.slide) drives ball.slide) declares
  Follow before document version 12.`
- `... its time_drives require document version 10, 11, 12, 13 or 14.`

**`src/machine-change.test.ts`**, the new case `M5: a republish at version
15 rebuilds the machine as one at 14 does`: red first with the version-list
refusal (`clocked-15.json declares document version 15, which this viewer
does not render`), then, with 15 in the list and before design Decision 1,
for its own reason: `expected 'machine-change' to be
'machine-change-rebuilt'` (the republish kept the old machine).

**`tests/test_conditional_document.py::VersionFifteenKindTest`** (`capture.py`):
2 failed, 2 passed:
`test_a_posed_version_fifteen_document_is_neither_clocked_nor_running`
(`AssertionError: True is not false`, line 21: `carries_clocked({'version':
15})`) and `test_a_running_version_fifteen_document_carries_its_program`
(`AssertionError: True is not false`, line 32).

**After `package.json` moved to API 33 and versions 1 to 15**, before their
pins were updated:

- `src/version.test.ts`: `declares a model's layers as API 32` (`expected 33
  to be 32`) and `is declared in package.json` (`expected [ 1, ..., (5) ] to
  deeply equal [ 1, ..., (4) ]`).
- `src/document.test.ts`: `refuses a version it does not render`
  (`expected [Function] to throw an error`: it used version 15) and
  `renders versions 1 through 14 and says so in its list`.
- `tests/test_documentation.py`: `test_model_color_is_an_unreleased_source_capability`
  and `test_layers_are_an_unreleased_source_capability` (`assert 33 ==
  32`), `test_release_facts_stay_separate_from_current_source_capability`
  (`AssertionError: assert '32' == '33'`: the framework's `docs/conf.py`).

**The browser tests of task 4.3** were written after the source change, as
the tasks order them. Their red was shown on a bundle built from the final
source with `15` taken out of the version list (SHA-256 above), then put
back and rebuilt: both browser tests and both capture subtests failed with
`fixture/bench/manifest.json declares document version 15, which this
viewer does not render ...` (`fixture/lamp/...`, and `CaptureError: Browser
viewer failed to mount: Error: viewer.json declares document version 15
...` for the captures).

**Found by the whole widget suite after the change**, kept red, then
corrected: `src/validation-pressure.test.ts`, six cases of `refuses %s after
a shared clear prefix, including a dead branch and flexible parameter`:
`expected [Function] to throw error matching /must be called directly/ but
got '/reserved.json declares document vers…'` (and the same for
`/exactly eight arguments/`, `/literal nonnegative integers/`, `/outside a
numeric Bound/`). Their hand-written version 4 document puts
`false ? _bad : _b79` in an operation to reach a dead branch; design
Decision 2 now refuses that conditional first. The test's document now
declares version 15, so it reaches the refusal it is about; its intent is
unchanged.

## The regenerated fixtures: pins moved

Each count was checked against the files with a separate reading in Python
(numbers counted as the tests count them) before the pin moved.

| test | pin | old | new | what the difference is |
| --- | --- | --- | --- | --- |
| `parity-fixture.test.ts` | cases | 451 | 531 | 80 conditional cases (16 slots of the framework's `ConditionalTree` at 5 snapshots, keys `conditional0` to `conditional4`) |
| `parity-fixture.test.ts` | `bindings` entries | 4 | 179 | the generator's own table (145 predate the change, as the framework's evidence records; 34 come with the conditional tree, 11 of them conditionals) |
| `clocked/clocked-corpus.test.ts` | bytes, md5 | 145643, `720735fa…` | 153358, `823ddefd8c5061fa074efbdbc7e6934e` | the copy with `Bench` appended; it still lacks `EndpointRelease` |
| `clocked/clocked-corpus.test.ts` | machines | 30 | 31 | `Bench` |
| `clocked/clocked-corpus.test.ts` | version | every one 8 | 8, and 15 for the one machine whose document holds ` ? ` (`Bench`) | the conditional |
| `clocked/clocked-corpus.test.ts` | steps | 81 | 88 | `Bench`'s 7 |
| `clocked/clocked-corpus.test.ts` | recorded numbers | 917 | 978 | `Bench`'s 61 |
| `clocked/clocked-corpus.test.ts` | machines with bounds, their steps | 13, 41 | 14, 48 | `Bench` (2 bounds, 7 steps) |
| `clocked/clocked-corpus.test.ts` | the widened copy | 31, 81 + n | 32, 88 + n | as above |
| `clocked/clocked-corpus.test.ts` | the census closed | 30, 81, 917 | 31, 88, 978 | as above, read off the replay |
| `clocked/cost.test.ts` | steps | 81 | 88 | `Bench`'s 7 (the test's title still says 76, as before) |
| `run/running-corpus.test.ts` | scenarios, names, ticks | 28, 25, 401 | 30, 27, 429 | `Feed` (8 ticks) and `LatchedSeat` (20) |
| `run/program.test.ts` | `[ends, levels]` | `[49, 39]` | `[52, 40]` | `Feed`: one law end, published not affine (its chosen side may be the root), and its condition's level `(feed - 0.05)`, published affine; `LatchedSeat`: two law ends, affine |

**API and version-list pins in the Python suite**, not named by the design,
found red by the first whole-suite run and moved 32 → 33 and 1–14 → 1–15
after keeping their red line (`AssertionError: 33 != 32`; `Lists differ:
[1, ..., 14, 15] != [1, ..., 14]`): `tests/test_bundle.py` (the API, the
version list, `describe()`), `tests/test_cli.py` (the module entry's
`documentVersions`), and the mounted handle's `apiVersion` in
`tests/test_asset_load_order.py`, `test_calculator_document.py` (three),
`test_carriage_document.py`, `test_clearing_document.py`,
`test_curta_drawing.py` (two, both skipped here), `test_lock_document.py`,
`test_profile_document.py`, `test_regulator_document.py`,
`test_running_document.py` and `test_source_timing_browser.py` (two
subtests). `tests/test_widget_e2e.py`'s pin of API 31 was not moved (see
the gate).

In `run/program.test.ts` the list of disagreements stayed empty: the
viewer's classification agrees with every flag the new machines publish.

Red output kept for each before it moved: `expected 531 to be 451`;
`expected 153358 to be 145643`; `expected 31 to be 30` (machines, census,
closed census); `expected 978 to be 917`; `expected 14 to be 13`;
`expected 32 to be 31`; `expected 88 to be 81` (cost); `expected [ { …(6)
}, …(29) ] to have a length of 28 but got 30`; `expected [ 52, 40 ] to
deeply equal [ 49, 39 ]`.

The replays: `replays Bench` (clocked, exact), `replays Feed at dt=0.05
(scenario 29)` and `replays LatchedSeat at dt=0.05 (scenario 30)` (running,
within the corpus's tolerance) passed with no source change. No replay of
the new machines disagreed with the producer's recorded numbers.

## The four tests that select by text

They now select by the case's text with its `bindings` names followed (a
helper in the test file replaces each entry name, recursively, by the
entry's text). Each red line before: `expected 0 to be greater than 0`.

| test | selection | cases now | against the committed fixture (`git show HEAD:`) |
| --- | --- | --- | --- |
| `agrees on every ^ term` | `^` | 14 | the same 14 keys the committed file's own texts picked |
| `agrees on every leading negative term` | `(-25.0 +` | 14 | the same 14 keys |
| `agrees on the mixed $t-and-driver formula` | `$t` and `.motor` | 14 | the same 14 keys |
| `carries the spike corpus` | `^` / `$t` / `asin` / `.motor` | 14 / 94 / 19 / 98 | `^`, `asin`, `.motor`: the same keys (14, 19, 98). `$t`: the committed texts picked 49; followed through the committed file's own four entries, 64; the new selection is those 64 keys plus 30 conditional cases over `$t` |

Followed through the new table, each of the 451 old cases' text is its
committed text exactly (0 of 451 differ), which is why the selections
coincide. A case was added beside them, `carries the conditional tree,
nested conditionals and shared sides included`: 80 conditional cases, a
nested conditional, a conditional whose side is an entry, and each of the
80 within the fixture's tolerance.

## The fixtures of task 4.2

`packages/machinome/tests/when_project/export_fixtures.py`, run from
`packages/machinome` as `python -m tests.when_project.export_fixtures` with
`TMPDIR` and `SOLID_BUILD_DIR` under the ignored
`tests/_build_conditional_export/`, wrote `tests/fixtures/conditional/`:
`bench` (event-driven, `clocked` payload, identity `638f47cd…`) and `lamp`
(posed), both version 15, with their STL files, `receipt.json` and a
README. The STL builds went to the ignored `packages/machinome/tests/_build/`
(the project build root the test tree anchors), not to `SOLID_BUILD_DIR`.
The receipt carries each document's and model's SHA-256 and the producer's
own values: the bench's bank, admitted travel, commits and stops for the
nine requests of `tests/test_when_engines.py`'s `SEAT_SCRIPT`, from the
framework's `Sim` through `seat_record`, and the lamp's two colours. No
delivered document was edited.

## The browser tests

`tests/test_conditional_document.py`, with the final bundle: 10 passed (13
subtests), in 6.4 s of software rendering.

- `ConditionalBrowserTest::test_the_bench_stops_where_the_producer_stops`:
  the nine requests made through the mounted viewer's machine handle give
  the receipt's banks, admitted travel, commits and stops exactly (held at
  0 while the lever is down, stopped at +20 and −20 once it is lifted,
  held at 4 after it is let down); after each, the seat's on-screen box
  (`partOnScreen(['seat'])`) equals, to 1e-6 px, the projection of the
  seat's 40 × 20 × 6 box at the bank's travel; the seat lifted and slid to
  the high stop is drawn elsewhere.
- `ConditionalBrowserTest::test_the_lamp_chooses_its_colour`: through the
  ordinary `switch` slider, off, on and off, `assembly().color` reads
  `#b4b1a4`, `#ffe684`, `#b4b1a4`; the third picture equals the first
  exactly and differs from the second; the glass pixel at
  `partOnScreen(['glass']).point` has the hue of the chosen colour and not
  of the other (compared by each channel over the brightest, since lighting
  shades it). Pictures inspected:
  `tests/_shots/conditional/lamp-dark.png`, `lamp-lit.png` (the glass grey,
  then yellow), `bench-held.png`, `bench-at-the-high-stop.png`.
- `ConditionalCaptureTest`: `Capture` renders both exports (`capture.py`
  classifies them by payload).
- `ConditionalFixtureTest` and `VersionFifteenKindTest`: the receipt's
  hashes, version 15, a conditional in each, the kind by payload.

## The gate (task 5.1)

Run one at a time, in this order, after the last source change.

- **Widget suite**, `npx vitest run`: 85 files (84 passed, 1 skipped),
  **2308 passed, 2 skipped, 0 failed**, 71 s. The two skips are opt-in
  benchmarks of external Curta documents whose variables are unset:
  `run/profile-contact.test.ts` ("loads the pinned actual-cover v13
  Bound", `CURTA_PROFILE_V13_DOCUMENT`) and
  `run/profile-installed-benchmark.test.ts` (`CURTA_INSTALLED_PROFILE_DOCUMENT`).
  The run also printed `Error: [vitest-worker]: Timeout calling
  "onTaskUpdate"`, the error `workflow/warts.md` records for case G1 of
  `src/follow-the-slider.test.ts` at the runner's 60-second limit; every
  test passed. (The first whole run had found the six
  `validation-pressure.test.ts` cases above: 6 failed, 2302 passed, 2
  skipped.)
- **Typecheck**, `npx tsc --noEmit`: exit 0.
- **Build**, `npm run build`: `d200b999…`, as recorded above.
- **Python suite**, `pytest tests -rfs`, with the final bundle: **4
  failed, 340 passed, 4 skipped, 304 subtests passed**, 416 s.
  - `tests/test_documentation.py::test_release_facts_stay_separate_from_current_source_capability`:
    `AssertionError: assert '32' == '33'`. It reads the framework's
    `docs/conf.py` (`source_viewer_api`, `source_document_versions`), which
    the framework change writes in its task 8.1, not done yet; this change
    may not edit `packages/machinome`.
  - `tests/test_widget_e2e.py`, the three `workflow/warts.md` records
    ("Three browser tests of the mount still pin the handle as it was
    before layers"): `test_navigation_reads_focus_and_hidden_and_notifies_once_per_source`
    and `test_a_targeted_update_notifies_once_with_reconciled_state`
    (`{'root': None, 'hidden': [], 'layer': None} != {'root': None,
    'hidden': []}`), and `test_the_bundle_and_mount_handle_report_one_api_version`,
    which asserted API 31 before this change and still does; it read 32
    before and reads 33 now (`AssertionError: 33 != 31`). Not moved: the
    wart is with the pilot.
  - Skips: `tests/test_curta_drawing.py` 375 and 469 (the Curta's own
    builds are not at `WTs/projects/Calculators/Curta-Type-I-3x/_build`),
    `tests/test_follow_the_slider.py` 380 (Playwright's Firefox is not
    installed at the revision it expects), `tests/test_one_lighting.py` 519
    (`MACHINOME_LIGHTING_BUILDS` names no export directory).
- **An earlier whole Python run** was made with `TMPDIR` under the
  package's ignored `_build/tmp/` and gave 22 failed, 324 passed, 4
  skipped. Besides the pins listed above, two failures were that choice's
  own: `tests/test_app_bundle.py::ToolchainRefusalTest::test_u6_a_checkout_without_its_dependencies_names_them_and_npm_ci`
  and `tests/test_currency.py::RefusalTest::test_a_stale_bundle_without_dependencies_is_refused`
  build a checkout without dependencies in the temporary directory, and
  inside the bench Node found the repository root's `node_modules`. Both
  pass with the default temporary directory (7 passed), and the gate run
  above used it.

## Departures from the design, and why

- **Three more version 14 gates were opened**, in `run/program.ts`: a finite
  profile table required version "13 or 14", a `Follow` and time drives
  refused any version above 14. A running machine with a profile, a Follow
  or a time drive that also chooses with `when` is published at 15 (the
  framework's Decision 8 puts 15 before the execution ladder), and this
  viewer would have refused it by a sentence that is not true. They now
  read "13 or later", "12 or later", "10 or later", as design Decision 1
  reasons ("every gate from 14 on adds content to every kind"); version
  16 and above are still refused by the version list. The design named
  only `viewer.ts` and `capture.py`; this is an addition to it, red first
  above. No project needs a running machine of these kinds with `when`
  today; the reviewer may strike it, which would leave those three
  refusals at 15.
- **The refusal below 15 is placed right after the version-list check**,
  before the app record, the bindings table and the loaders, not inside
  the later `freeVariables` pass. It walks the tree's operations, flexible
  parameters and colour conditions, every `bindings` entry, and every text
  of `program` and `clocked` (whose expression fields are many; the walk
  takes every string there). Only a text holding `?` is parsed, and the
  decision is the interned node kind `ternary`. It runs only for documents
  below 15.
- **Tests outside the files the proposal names**: the version 15 republish
  case is in `src/machine-change.test.ts` (it needs that file's mount
  bench); `src/document.test.ts` pinned the rendered list (1 to 14) and
  used 15 as its refused version (now 16);
  `src/validation-pressure.test.ts`'s dead-branch document now declares 15
  (above); `capture.py`'s cases are in `tests/test_conditional_document.py`
  rather than `tests/test_capture.py`.
- **The bench is driven through the machine handle's public requests**, as
  `tests/test_state_color.py` drives its clocked lamp, so every request of
  the producer's script, `by` and `to`, is made exactly; the lamp through
  its slider.
- **The glass pixel is compared by hue**, not by value: the one lighting
  shades every coloured face, so no pixel equals `#ffe684`.
- `src/types.ts`: `ManifestVersion` gains 15.
- Copies of the three committed fixtures were taken with `git show
  HEAD:<path>` into the session's scratchpad to compare the selections and
  counts; nothing was written into the bench from the shell.

## Part B: the two faults the review found uncaught, and the records

Written by the records applier after the orchestrating agent's review of
the implementation, which planted eleven faults and found nine caught.
The two others each have a test now, in `src/conditional.test.ts`, under
"a conditional in a document declaring less than 15 is refused". Each
fault was planted with the editor, alone, the file run with `npx vitest
run src/conditional.test.ts`, the failing line kept, and the source
restored with the editor and run green. No source file's final content
changed, so the bundle was not rebuilt: `dist/machinome-viewer.js` is
still `d200b9999812759a30f2d86300dd71172dd3d19193f3716cef9e595a83bbb875`
(checked with `sha256sum` after the restorations).

| Test | Fault planted in `src/viewer.ts` | Failing line with the fault |
| --- | --- | --- |
| `in a flexible part's parameter`: a version 14 document whose spring's `height` is `((x > 0) ? 46.8 : 40.0)` is refused naming the version and the expression; the same at 15, and a version 14 spring with no conditional, are read | the line `if (node.flexible) everyText(node.flexible.params);` in `assertNoConditional` removed | `expected [Function] to throw an error` |
| `a text holding ? that does not parse is refused by its own reading, not as a conditional`: a version 14 document whose operation is `((x > 0) ? 1)` is refused by the parser's own words, `Expected : at index 12, found )`, and not as a conditional | `holdsConditional` made to return `true` for any text holding `?` | `expected '/fourteen.json declares document vers…' not to match /holds the conditional/` |

The second fault is observable: with it, the document is refused by the
conditional's refusal (`/fourteen.json declares document version 14, but
its expression "((x > 0) ? 1)" holds the conditional ...`); without it, by
the reading of the operation, whose message is jokenizer's and does not
name the expression. Both tests pass on the restored source: 21 passed.

`workflow/warts.md`'s record of the stale browser pins now says that
`test_the_bundle_and_mount_handle_report_one_api_version` reads 33.
