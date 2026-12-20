# Evidence: choose-by-a-condition

On the bench `machinome/WTs/materials`, branch `materials`, above the planning
commit `62ed21dc`. Part A (the applier of groups 1.2, 2, 3, 5, 6 and 7) wrote
the sections up to "Part B"; part B appends below that heading. Logs named
`tests/_build_*` are in the bench's ignored build directories and are not
committed; the scripts and records under `evidence/` are.

## Part A

### 1.2 The bench

Clean at `62ed21dc`, one planning commit above `48df50d7`.
`openspec validate choose-by-a-condition --strict` (from `packages/machinome`)
and `openspec validate read-a-conditional --strict` (from
`packages/machinome-viewer`): both valid.

### 2.1 The nine colour exports on the base

`evidence/color_identity_export.py base`, records in
`evidence/color-identity-base.json`. Each manifest carries two fields that
record the machine and the checkout rather than the model: every node's
`mtime` (the source file's modification time) and `source` (the checkout's
revision and dirtiness). So no export made on this bench can have the raw
bytes of `machinome-viewer/tests/fixtures/state-color/receipt.json`, which
were made on another checkout: all nine raw hashes differ from the receipt's.
With `mtime` and `source` neutralised, all nine manifests are equal to the
committed fixture manifests, and all nine model files have the receipt's
SHA-256. That is the difference already present, and the only one.

| fixture | version | manifest SHA-256 (raw, base) | neutralised SHA-256 | equal to committed, neutralised | models equal to receipt |
| --- | --- | --- | --- | --- | --- |
| posed | 14 | `11fdc955dbea…` | `dc61b17192fb…` | yes | yes |
| powered | 14 | `e2f26f5e9620…` | `e8f68c20429b…` | yes | yes |
| clocked | 14 | `afa889aeae2e…` | `61f049b0cf01…` | yes | yes |
| running | 14 | `bb110aa1edd7…` | `48a606f9152c…` | yes | yes |
| invalid-clocked | 14 | `08ea75cff2c9…` | `6a5a851f19af…` | yes | yes |
| relation-property | 14 | `28833dcc5e97…` | `78480e1b852c…` | yes | yes |
| clocked-state | 14 | `4081a89f0c2f…` | `925a95b1ae6b…` | yes | yes |
| publication-safe | 14 | `745823381970…` | `4534bfe92b1e…` | yes | yes |
| publication-unsafe | 14 | `f50c0e3516d8…` | `72821cbf4084…` | yes | yes |

Full hashes in `evidence/color-identity-base.json`. `ColorWhenIdentityTest`
(in `tests/test_when.py`) therefore compares each new export with the
committed fixture manifest, both neutralised the same way, and each model
file with the receipt: a comparison that holds on any checkout.

### 2.2 The catalogue, on the base

`evidence/color_when_identity.py base`, record `evidence/catalogue-base.json`,
run three times on the base (the third after adding `.git/` to the
directories the caller search skips): the same hashes each time. Every model
root of the three repositories' root manifests, one at a time, each in a fresh
interpreter of the bench, cwd the repository, no bytecode written,
`SOLID_BUILD_DIR` and `TMPDIR` under `tests/_build_when_evidence/base/`.
15 minutes each; none came near it (the longest, the Pobeda car, 15 s).

| repository | model | reaches color_when | version | kind | bindings | colour objects | body SHA-256 (base) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| engines-reconstruction | pobeda_car | optics.py, furnishings.py | 14 | event-driven | 2696 | 24 | `d328c254e487…` |
| engines-reconstruction | antoinette | antoinette engine.py | 14 | posed | 289 | 8 | `66f37a4c0498…` |
| engines-reconstruction | bis | antoinette engine.py | 14 | posed | 361 | 8 | `456efbab770c…` |
| printing-presses-reconstruction | gutenberg-1450 | work.py | 14 | event-driven | 2447 | 84 | `32d0c637ad42…` |
| printing-presses-reconstruction | moxon-1683 | moxon.py | 14 | event-driven | 757 | 24 | `44589a9a90d9…` |
| printing-presses-reconstruction | adams-1830 | press.py | 14 | event-driven | 400 | 9 | `b66e61f23b34…` |
| printing-presses-reconstruction | chandler-price-1923 | press.py | 14 | event-driven | 1059 | 29 | `38253e32fe4e…` |
| printing-presses-reconstruction | chandler-price-1950 | press.py | 14 | event-driven | 3809 | 30 | `52804427fefd…` |
| printing-presses-reconstruction | vandercook-1950 | cuts.py | 14 | event-driven | 11814 | 24 | `ed9cd3e0b3f6…` |

`pobeda`, `r51`, `dd671`, `rx7` and `otto` load and reach no `color_when`
file, so publish nothing here. **`enigma-i` does not load on the bench**, for
a reason unrelated to this change: `AttributeError: module 'build123d' has no
attribute 'SheetMetalParameters'` (the bench's build123d is 0.10.0 on OCP
7.8; the project needs the sheet-metal operations of a later build123d), so
its four `color_when` files are not exercised. No warning of category
`FutureWarning` on the base (only build123d's own `DeprecationWarning`s).
`git status --short` of each repository was the same before and after, and no
file under any of the three was modified during the run (a `find -newer`
against a marker written in the ignored build directory). The projects'
pre-existing dirty state (untracked sources in `engines-reconstruction` and
`printing-presses-reconstruction`, a modified `screenshot.png` in `enigma-i`)
is the pilot's and was left alone.

### 2.3 The framework's whole suite, on the base

`pytest -q -rs -p no:randomly` from `packages/machinome`, log
`tests/_build_when_evidence/base-suite.log`: **2 failed, 5319 passed, 35
skipped, 14069 subtests passed in 1106 s.** Red on the base, not touched:

- `tests/test_layers.py::PageTest::test_x1_the_exported_page_shows_one_layer_through_its_own_app`:
  `playwright TimeoutError: Page.wait_for_selector: Timeout 90000ms exceeded`
  waiting for `.layers-app .layers-app-button` (a headless browser run).
- `tests/test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`:
  `'current source' unexpectedly found` in `docs/project/status.rst` (the
  status page's "current source after this release" section).

Skips, with their reasons: 27 `test_bent_sheet.py` (build123d 0.10.0 on OCP
7.8.1.1 lacks the sheet-metal operations), 4 FreeCAD (`MACHINOME_FREECAD_ROOT`
not set), 2 `test_step_assembly.py` (vendor STEP not present), 1
`test_connectivity.py` (networkx not installed), 1 `test_jscad_integration.py`
(jscad CLI not installed), 1 `test_web_viewer_capture.py`
(`MACHINOME_WEB_SNAPSHOT_E2E` not set).

### Group 3: red first

`pytest tests/test_when.py tests/test_when_engines.py tests/test_when_openscad.py`
on the base source, log `tests/_build_when_evidence/red-group3.log`: 128
failed (subtests counted), 12 passed. The failing lines, by reason:

- `when` absent: `AttributeError: module 'machinome.math' has no attribute
  'when'` (most tests), and `ImportError: cannot import name 'when' from
  'machinome.math'` at `tests/when_project/model.py:24` and
  `tests/running_project/machine.py:39`.
- `?` unparsed: `ExpressionError: expected ')' (offset 10 of '((h >= 1) ?
  -20.0 : x)')`, and `unexpected text after a complete expression (offset 6
  of 'a < b ? c + 1 : d')`.
- A published conditional not evaluated: `ValueError: Cannot numerically
  resolve <ExpressionNode raw '((x > 0) ? sqrt(x) : 0)'>`; a text holding
  `?` published verbatim with the bindings pass's warning.
- The refusal of a symbolic `if` not naming `when`:
  `AssertionError: 'machinome.math.when(condition, something, otherwise)' not
  found in "<ExpressionNode binop '<'> is symbolic: ..."`.
- `color_when` not warning: `AssertionError: 0 != 1` (one `FutureWarning`
  expected at the caller's line) and `Lists differ: [] != [<class
  'FutureWarning'>]`; the nine identity exports: `AssertionError: [] is not
  true` (no warning at a calling line).
- The import cost test: the subprocess fails on `m.when`.

Passing on the base, as they must: `a graph with no conditional raises as
before`, `the domain-limited functions are unchanged`.

The coverage guards were written and run red before their generators were
changed: `tests/test_expression_corpus.py::ConditionalCoverageTest::test_the_committed_fixture_carries_the_conditional`
(`Lists differ: ['the conditional (C ? A : B)'] != []` on the committed
fixture), `tests/test_running_corpus.py::CoverageGuardTest::test_a_corpus_with_no_conditional_is_refused`
and `tests/test_clocked_corpus.py::CoverageGuardTest::test_a_corpus_with_no_conditional_is_refused`
(`'a conditional in a planned law or bound' not found in []`).

### Groups 5 and 6: what turned each green

- `machinome/math.py`: `when(condition, something, otherwise, /)` in
  `__all__`; the private `_CHOOSERS` table and `_register_chooser`; the
  colour module imported on the first string met.
- `machinome/expression_graph.py`: the `when` node in `GraphValue.evaluate`;
  a graph whose eager walk fails is walked again holding failures only when
  it holds a conditional (`_evaluated_holding`); the `SymbolicTruthError`
  text of design Decision 11.
- `machinome/core/expressions.py`, `core/expression_parser.py`: render
  `(C ? A : B)`; parse `?` below every operator, right-associative.
- `machinome/color.py`: the colour kind registered; `color_when` warns
  (`FutureWarning`, `stacklevel=2`), checks as before, returns `when(...)`.
- `machinome/simulation/program.py`: the conditional in `_path_node_value`,
  `_PathValue` (`bind` retries holding failures for a graph with a
  conditional; `at` holds failures when the piece's standing part holds one;
  `bind_from` misses rather than raise), `_held_moving_path_value`,
  `_degree_of`, `_KinkCuts.between` (a kink level that raises cuts nothing,
  for a graph holding a conditional only), and the refusal of a jump inside
  a side (`_refuse_a_jump_in_a_side`, called by `_graph_of` before
  `_only_jumps`, so running laws and Follow envelopes).
- `machinome/simulation/clocked.py`: the same refusal for a clocked bound,
  raised as `UnsupportedLaw` with the bound's own prefix.
- `machinome/core/serializer.py`: `CONDITIONAL_DOCUMENT_VERSION = 15`, read
  off every published expression slot and `bindings` entry, above the
  colour gate.

After: `tests/test_when.py`, `tests/test_when_engines.py`,
`tests/test_when_openscad.py`: 57 passed, 1 skipped (the block test, see
"Stopped"), 176 subtests passed. Before regenerating anything, with the
committed corpora, `tests/test_expression_evaluation_order.py`,
`tests/test_running_corpus.py`, `tests/test_clocked_corpus.py`,
`tests/test_expression_corpus.py`, `tests/test_generate_parity_fixture.py`:
72 passed, 248 subtests passed; `tests/test_time_drive_corpus.py`,
`tests/test_running_time_drive.py`: 29 passed, 10 subtests passed.

### OpenSCAD

OpenSCAD 2021.01 at `/usr/bin/openscad`; `tests/test_when_openscad.py` ran,
not skipped: the parity tree's three cases over `$t` alone
(`(($t < 0.5) ? (90.0 * $t) : 45.0)`, `((((4.0 * $t) - 2.0) != 0) ? 7.0 :
8.0)`, `(($t >= 0.75) ? 5.0 : (($t > 0.2) ? (3.0 * $t) : -1.0))`), the lamp's
marker, and four published sides not chosen that cannot be computed (a root
of a negative, a division by zero, an arcsine of more than one, and a root
shared through `let`), each at `$t` = 0.1, 0.3, 0.5, 0.6, 0.9, compared
inside OpenSCAD with the framework's value to 1e-9 relative: all agree.

### Group 7: the corpora

The committed files were saved, as `62ed21dc` holds them, to
`tests/_build_corpus_save/` (`evidence/corpus_identity.py save`) before any
generator ran.

**Parity** (`tools/generate_parity_fixture.py`, which writes the viewer's
`src/parity-fixture.json`): 451 → 531 cases (80 conditional: 16 slots × 5
snapshots); every one of the 451 keeps its key, its scope and its expected
value, and `conversions` and `flexible` are unchanged. The `bindings` table
goes from 4 entries to 179 and 249 of the 451 cases' expression TEXT changes
(now naming entries): **that is drift already present**, not this change's.
The generator on this bench with the conditional tree taken out writes 145
bindings and changes the same 249 texts against the committed file, with no
expected value changed; adding the tree changes no existing case's text, and
those 145 entries are the first 145 of the 179.

**Running and clocked.** The generators on the planning commit's own source
(`evidence/base_generation.py`, log `evidence/base-generation.log`) do not
reproduce the committed running corpus: its 28 scenarios keep the documents
they were published with, versions 5 to 10, which
`tests/source_timing_compatibility.py` reads as historical controls, where
the generator now writes version 11 with a new program identity; and the
ticks of `ShiftedCarry` and `RangedBlock` differ in the last bits. The
clocked corpus is reproduced exactly. The bench's generators reproduce the
base generators' output for every base scenario exactly: this change moves
nothing they write. Since writing the generator's whole running output would
have replaced 28 committed scenarios, each corpus file was written as its
committed entries, unchanged, followed by the new scenarios exactly as the
generator wrote them (`evidence/append_new_scenarios.py`; a departure, see
below). The viewer's committed clocked copy already lacked `EndpointRelease`,
which the framework's copy carries since `c8e5e124`; it still lacks it.

| file | before | after | lost | moved |
| --- | --- | --- | --- | --- |
| viewer `src/parity-fixture.json` | 451 cases | 531 | 0 | 0 |
| `tests/running-corpus.json` | 28 scenarios | 30 (+Feed, LatchedSeat) | 0 | 0 |
| viewer `src/running-corpus.json` | 28 | 30 (+Feed, LatchedSeat) | 0 | 0 |
| `tests/clocked-corpus.json` | 31 | 32 (+Bench) | 0 | 0 |
| viewer `src/clocked-corpus.json` | 30 | 31 (+Bench) | 0 | 0 |

`evidence/corpus_identity.py check`, log `evidence/corpus-identity.log`:
"every pinned entry kept". The framework's two running and clocked copies and
the viewer's running copy are byte-identical to each other where they were
before; the viewer's clocked copy differs from the framework's by
`EndpointRelease` only, as before.

New scenarios: `Feed` (`when(feed < 0.05, sqrt(0.1 - feed), 0)`, feed 0 to
0.2 over 0.3 s at `dt` 0.05: the comparison crosses at t = 0.5 of tick 2,
the side not chosen takes the root of a negative from tick 4, no tick
refused, the follower ends at √0.05); `LatchedSeat` (a range whose bounds are
the seat line with `when`: held at zero travel while the handle is down,
stopped at +20 and −20 inside a tick once lifted); `Bench` (the clocked seat:
stops at ±20 with the lever lifted, at zero travel from 4 with it down). All
three publish version 15.

**Each generator's refusal, proved by removal**: the guard tests above, which
call the `uncovered_features` each generator calls before writing, with the
conditional machines removed (`Feed` and `LatchedSeat`; `Bench`): red before
the feature was listed, green after.

### Tests red after this part, not adjusted

- `tests/test_expression_faces.py::ThreeFacesTest::test_the_inventory_is_the_0_7_1_inventory`:
  `Items in the first set but not the second: 'when'`. The test pins
  `machinome.math.__all__` to the 0.7.1 inventory.
- `tests/test_clocked_corpus.py::CorpusDocumentTest::test_every_machine_publishes_version_eight`:
  `AssertionError: 15 != 8 : Bench`. The seat bench publishes a conditional.
- `tests/test_running_corpus.py::CorpusDocumentTest::test_each_machines_real_document_reproduces_the_fixtures`
  for `Feed` and `LatchedSeat`: `AssertionError: 15 != 11`, from
  `tests/source_timing_compatibility.without_semantic_upgrade`, which asserts
  every program document is version 11.
- `tests/test_running_corpus.py::CoverageGuardTest::test_a_corpus_with_no_bound_reading_another_coordinate_is_refused`:
  `'a bound reading another coordinate' not found in [...]`: the test removes
  `Captured`, `PeriodicStop` and `ObservedFollower`, and `LatchedSeat`'s
  bounds read the lever too.

(A fourth, the clocked guard "a stop from a coordinate at zero", went red
with the bench's first script and was avoided by reordering the bench's own
script, not by touching the guard.)

`tests/test_docs_exports.py`, which the design expected red for an exported
name with no reference entry, is green: it does not reach `machinome.math`'s
`__all__`.

The viewer's tests that read the regenerated fixtures (the 24 widget test
files that import `parity-fixture.json`, `running-corpus.json` or
`clocked-corpus.json`, run once with `npx vitest run <files>`, log
`tests/_build_when_evidence/viewer-fixture-tests.log`): 15 failed, 804
passed. No viewer source or test was changed. Count and identity pins, red
until part B updates them:

- `src/parity-fixture.test.ts`: "451 cases" (`expected 531 to be 451`).
- `src/clocked/clocked-corpus.test.ts`: "thirty machines, every one of them
  version 8", "81 steps over 30 machines", "917 recorded numbers", "13
  machines whose interlocks", "a machine added to it is counted", "replayed
  every machine, every step and every recorded number" (31/30, 88/81,
  978/917, 14/13), and "the producer's file, byte for byte" (153358 bytes
  against 145643: the copy now differs from the framework's by
  `EndpointRelease` only, as it did).
- `src/clocked/cost.test.ts`: "the whole corpus's 76 steps" (`32 to be 31`
  machines).
- `src/run/running-corpus.test.ts`: "the framework's own fixture, unedited"
  (30 scenarios, 28 pinned).
- `src/run/program.test.ts`: "finds constant or affine EXACTLY where the
  corpus publishes affine" (`[52, 40]` against `[49, 39]`: the new machines'
  published flags counted).

**Four that are not count pins**, all in `src/parity-fixture.test.ts`:
"agrees on every `^` term", "agrees on every leading negative term", "agrees
on the mixed $t-and-driver formula", "carries the spike corpus, `^` terms
included": `expected 0 to be greater than 0`. They select cases by their
expression TEXT, and the regenerated fixture names its shared subexpressions
in `bindings` (the 145 entries of the drift above), so no case's own text
holds a `^` any more. This comes with the drift, not with the conditional;
part B, or the orchestrator, has to choose between those tests reading
through `bindings` and some other remedy. The new machines' version 15
documents were not refused by any viewer replay in this run.

### Stopped

**The block's reads under a conditional (design Decision 7, `_folded_uncached`
and the block's unconditional reads).** The viewer's mirror of the producer's
fold, `foldedNames` in `widget/src/run/program.ts` (lines 528-584), reads a
`ternary` node as the union of its children's names, and `readsUnder` and the
block's `unconditional`/per-piece order are built on it (lines 590-617,
1739-1810). A framework fold choosing the side would accept at construction,
and order on a piece, a block the viewer refuses at load or at a tick. Not
built: the framework's fold and the block's unconditional reads are unchanged,
so they read a conditional, as the viewer does, as the union of its sides:
conservative, and the same in both runtimes. The spec sentence "A selection
that reads a coordinate only in one side SHALL read it only on the pieces
where that side is chosen ..." is therefore not met; the test written for it,
`tests/test_when_engines.py::BlockTest`, is kept and skipped with this reason
(run before skipping: `UnsupportedLaw: the relations (crank, shift, q.turn)
drives p.turn, (crank, shift, p.turn) drives q.turn form a cycle the run
cannot order`). Building it means changing the viewer's `foldedNames` too.

### Departures from the design, and why

- **Running range bounds are not planned.** Design Decision 7 lists range
  bounds among what `_plan_of` reaches; in the running engine a declared
  range's bound is evaluated at a point and its stop searched
  (`_compiled_bound`, `Run._searched_constraint`), never planned. So a jump
  inside a side of a running range bound is admitted, as any jump in such a
  bound already is; the refusal applies to running laws, Follow envelopes
  and clocked bounds. Clocked event levels already admit exactly one jump
  node, so a conditional in one is refused by that existing rule.
- **The clocked bound's refusal is `UnsupportedLaw`**, as the spec says,
  where that bound's other refusals raise `ClockedError`; same message
  prefix.
- **A published condition can be a binding name.** Where the condition's
  comparison is shared, the document publishes it once in `bindings` and the
  conditional reads `(_b1 ? -20.0 : _own)`; the entry is the comparison, so
  every runtime still reads a boolean.
- **The identity test compares neutralised manifests** (2.1), and does not
  count one warning per line: the default filter's once-per-line memory is
  reset by libraries that mutate the warning filters during an export (up to
  four warnings for two lines were seen in one export); it checks that each
  warning is at a line of `color_project/model.py` that calls `color_when`.
  The test of a single call (`ColorWhenTest`) asserts exactly one, at the
  caller's line.
- **The twin written with `when`** is the same nine classes with
  `color_when` patched to `when(condition, on, off)` in their module, so
  every other byte is the same by construction.
- **The corpus files were assembled** (Group 7), not written whole by the
  generators, to keep the committed scenarios; the new scenarios are the
  generators' own.
- **The clocked generator finds `Bench` outside the clocked fixtures**
  (`ELSEWHERE`), in `tests/when_project/model.py`.

### Tests run in this part

- The framework's whole suite after the change, twice (the first run found
  four defects of this change's own, fixed: `document_version` reading a
  tree or program without every key, `clocked.py`'s import line that
  `tests/test_clocked_time.py` reads, the evaluation loop that
  `tests/test_graph_value_scalar_dispatch.py` reads inside
  `GraphValue.evaluate`, and the word `tests/test_core_names_no_scad.py`
  keeps out of the core in three comments). Final run, log
  `tests/_build_when_evidence/after-suite-2.log`: **7 failed, 5378 passed,
  36 skipped, 14280 subtests passed in 1094 s.** The 7: the two red on the
  base (`test_layers.py` browser timeout, `test_profile_documentation.py`),
  and the five listed above under "Tests red after this part". The 36 skips:
  the base's 35 and `BlockTest` ("Stopped"). After that run only
  `machinome/math.py`'s docstring of `when` was edited (the range-bound
  sentence); `tests/test_when*.py`, `test_core_names_no_scad.py`,
  `test_docs_exports.py`, `test_expression_faces.py` were run again after
  it: 1 failed (the inventory pin), 89 passed, 1 skipped.
- `evidence/color_identity_export.py`, `evidence/color_when_identity.py`
  were run on the base only; their "after" runs are part B's (task 9.2).

### For the human design authority

- Whether `when` joins the 0.7.1 inventory test's helpers
  (`tests/test_expression_faces.py`), and whether the three corpus tests
  above learn version 15 and the new machines, or are answered otherwise.
- The block's reads under a conditional ("Stopped"): built only together
  with the viewer's `foldedNames`, or left as the union of both sides.
- The running corpus's 28 historical scenarios and the parity fixture's
  text drift: kept as committed here (running), regenerated with the drift
  (parity).

## Part A2

The follow-up of the review of part A, in the framework package only. No
source of `machinome/` was changed except the docstring of `when`; every
other change is a test, the compatibility helper of the tests, and
`tasks.md` 6.1.

### Six pieces that no test failed without

Each fault was planted with the editor, alone, the named tests run with
`pytest -q -p no:randomly`, the failing line kept, and the source restored
with the editor and run green. After the last restoration the source diff
of `machinome/` was the one part A left (same line counts per file).

| | Piece | Test | Failing line with the fault planted |
| --- | --- | --- | --- |
| a | `_degree_of`, the conditional's classification | `test_when_engines.py::ClassificationTest::test_both_sides_affine`, `::test_one_side_kinked` | `Tuples differ: ([False], None) != ([True], 'affine')`; `Tuples differ: ([False], None) != ([False], 'kinked')` |
| b | `_KinkCuts.conditional` | `::KinkInASideTest::test_the_stop_is_solved_past_a_kink_not_chosen` | `ZeroDivisionError: float division by zero`, from `_KinkCuts.between` |
| c | `_PathValue.bind`'s hold | `::SideNotChosenInARangeBoundTest::test_a_standing_part_that_fails`, `::test_a_moving_part_that_fails_from_a_ticks_first_point` | `ValueError: math domain error`, raised in `bind` |
| d | `_PathValue.at`'s hold | `::SideNotChosenInARangeBoundTest::test_a_moving_part_that_fails_inside_a_tick`, `::test_a_moving_part_that_fails_from_a_ticks_first_point` | `ValueError: math domain error`, raised in `at` |
| e | `standing_snapshot` refused while holding | `::SideNotChosenInARangeBoundTest::test_a_standing_part_that_fails` | `TypeError: unsupported operand type(s) for *: 'float' and '_Held'`, raised in `bind_from` |
| f | `bindings` read for the version | `test_when.py::BindingsVersionTest::test_a_conditional_only_in_bindings_declares_version_15` | `AssertionError: 4 != 15` |

`bind_from`'s new `except` was planted the same way (made to re-raise):
`::test_a_moving_part_that_fails_from_a_ticks_first_point` fails with
`ValueError: math domain error`, raised in `bind_from`. Nothing was
removed: every piece is reached by a machine and needed by it.

What each test reaches, and why c and d each have a model of their own:

- **a.** A `Feed`-like running law of three shapes: both sides affine
  (`when(feed < 0.05, 2 * feed, 0.1 - feed)`), publishes `affine: [True]`
  and is solved as `'affine'`; one side kinked (`abs(feed - 0.02)`),
  `[False]` and `'kinked'`; one side curved (`sqrt(0.1 - feed)`), `[False]`
  and searched (`None`). The published flag is the one the viewer's
  `run/program.test.ts` counts; the shape is read off the run's determiner
  edge, as `tests/test_running_stops.py` reads it.
- **b.** `KinkInASide`: `s = sign(f)`, `when(s != 0, abs(x / s), x)`, the
  sign shared by the condition and the side (so the side holds no jump of
  its own). With `f` at zero the side not chosen divides by zero, and the
  kink's level `x / $j0` cannot be computed; a stop at 4 inside a tick is
  located by the law's cuts, which cut nothing for that kink, and is
  asserted at the fraction 0.6. The stop is placed inside a tick on
  purpose: at a tick boundary (a bound of 5) the cuts are never asked.
- **c, e.** `StandingSide`: a running range bound
  `when(h > 1, 20, 10 + p * sqrt(5 - x))`. A bound searched along a tick
  reads the bounded coordinate's own value where the tick began, so `x`
  is always standing there: with the seat at 8, `sqrt(5 - x)` fails in the
  standing part on every point of every tick the push moves. It reaches
  `bind`'s hold (c) and, on the second tick, `bind_from` with the first
  tick's snapshot (e); it never reaches `at`'s `except` (d planted: green),
  because a piece whose standing part holds a failure is walked holding
  from the start.
- **d.** `MovingSide`: `when(h > 1, 20, 10 + sqrt(3 - p))`, pushed by 3.5
  over four ticks of 0.875: only the last passes 3, after its first point,
  so the failure is in the moving part only and reached by `at` only (c
  planted: green).
- **`bind_from`'s `except`, and c again.** The same machine pushed by 7
  over eight ticks: from the fifth on each tick begins past 3 with the
  standing inputs of the tick before, so `bind_from` meets the failure
  (a miss) and the full `bind` holds it.

Every machine starts where no side fails with plain numbers: a machine is
posed with plain numbers when it is built (the bounds are checked and the
laws solved numerically there), and there Python computes both sides. A
first draft of `KinkInASide` with `f` at zero and of `StandingSide` with
the lever lifted were refused at construction for exactly that reason
(`ZeroDivisionError` in `solve_relations`; `math domain error` in
`refuse_bounds`).

### The five tests left red: what each asserts now

- `tests/test_expression_faces.py::ThreeFacesTest::test_the_inventory_is_the_0_7_1_inventory`:
  a new constant `CONDITIONAL = ('when',)` names the conditional on its
  own, and the helpers of `__all__` are the compositions, the vector
  helpers and the conditional. Name and other assertions unchanged.
- `tests/test_clocked_corpus.py::CorpusDocumentTest::test_every_machine_publishes_version_eight`:
  a machine whose document holds a published conditional (` ? ` in its
  document) publishes 15, every other 8; `Bench` is among the former;
  `clocked` and `states` as before.
- `tests/source_timing_compatibility.py`: a fixture whose committed
  document declares `CONDITIONAL_DOCUMENT_VERSION` or later is not
  historical and is returned with nothing rewritten; the 28 scenarios at 5
  to 10 are read exactly as before. With that,
  `tests/test_running_corpus.py::CorpusDocumentTest::test_each_machines_real_document_reproduces_the_fixtures`
  is green for `Feed` and `LatchedSeat` with their version and identity
  compared as published.
- `tests/test_running_corpus.py::CoverageGuardTest::test_a_corpus_with_no_bound_reading_another_coordinate_is_refused`:
  removes `LatchedSeat` beside the three it removed.

`tests/test_running_corpus.py`, `tests/test_clocked_corpus.py`,
`tests/test_expression_faces.py`: 63 passed, 423 subtests passed.

### The block, the range bound, the event level

- `BlockTest::test_two_laws_reading_each_other_in_sides_never_chosen_together`
  replaces the skipped test: the same two laws are refused when the
  machine is built, `UnsupportedLaw` with "form a cycle the run cannot
  order". No `skip` remains in `tests/test_when_engines.py`.
- `JumpInASideTest::test_a_running_range_bound_admits_a_jump_inside_a_side`:
  a running seat bounded by `when(h >= 1, 20 * floor(h), x)` builds, is
  held at 0 with the lever down, and stops at 20 once it is lifted. Green:
  as the corrected spec says.
- `JumpInASideTest::test_a_clocked_event_level_holding_a_conditional_is_refused`:
  `at=` returning `when(count > 0, lift, 2 * lift) >= 1` is refused with
  `ClockedError` and the existing rule's own words, "its at= is not ONE
  jump node", over the primitives `[>, >=]`. Green: as the corrected spec
  says.

Nothing contradicted the corrected `simulation` delta.

### The docstring of `when`

"the running and event-driven engines" became "the running and clocked
engines"; the last paragraph says what is built: refused in a running law,
a `Follow` envelope or a clocked bound; a running machine's declared range
bound admits one, as it admits any jump. Nothing else in it changed.

### Runs

- The assigned set, once at the end, `pytest -q -p no:randomly` from
  `packages/machinome`: `tests/test_when.py tests/test_when_engines.py
  tests/test_when_openscad.py tests/test_expression_evaluation_order.py
  tests/test_expression_corpus.py tests/test_running_corpus.py
  tests/test_clocked_corpus.py tests/test_generate_parity_fixture.py
  tests/test_expression_faces.py tests/test_state_color.py
  tests/test_core_names_no_scad.py tests/test_graph_value_scalar_dispatch.py
  tests/test_clocked_time.py tests/test_time_drive_corpus.py
  tests/test_running_time_drive.py`: **252 passed, 681 subtests passed, 0
  failed, 0 skipped** (OpenSCAD present, `test_when_openscad.py` ran).
  `tests/test_when.py tests/test_when_engines.py tests/test_when_openscad.py`
  alone: 68 passed, 176 subtests passed.
- `tests/test_running_document.py`, the other reader of
  `tests/source_timing_compatibility.py` outside that set: 110 passed, 93
  subtests passed.
- `openspec validate choose-by-a-condition --strict`: valid.
- The framework's whole suite was not run in this part.

## Part B

The records applier: tasks 8.1, 8.2, 9.1, 9.2, 9.3, 10.1 and 10.2, the
test the review owed for the `kinematics` scenario "A machine whose
unchosen side cannot be computed at its start", and two wordings. No
source behaviour was changed: of `machinome/`, only the docstring of
`when` was edited.

### What was added or changed

- **Two tests that pin a limit**, `tests/test_when_engines.py::PlainNumbersTest`.
  `test_a_machine_whose_unchosen_side_cannot_be_computed_at_its_start`: a
  running law `when(a > 1, 1 / a, 0)` with `a` starting at 0 refuses
  building the `Sim` with `ZeroDivisionError`, as the same law written
  `(a > 1) * (1 / a)` does; started at 2, it builds and runs to `a = -1`
  through the zero. `test_a_posed_model_at_its_drivers_values`: a posed
  model translating by `when(lever > 0.5, sqrt(lever - 0.5), 0)` raises
  `ValueError: math domain error` from `bind_declared_defaults` at the
  default 0, and not at 1. They pin a limit that exists; they were green
  as written, and no red-first is claimed for them.
- **The docstring of `when`**: the line holding only "Called with plain"
  rejoined with its sentence (wrapping only), and one sentence after it:
  "That includes a model's own code wherever the framework runs it on
  numbers: a model posed at its drivers' values, and a machine's laws and
  bounds at its starting state when its simulation is built."
  `tests/test_when_engines.py`'s module docstring says "clocked" where it
  said "event-driven".
- **The manual** (task 8.1): `docs/conf.py` `source_viewer_api = '33'`,
  `source_document_versions = '1 to 15'`; `docs/reference/api.rst`: the
  opening of "Expression math" qualified for `when`, a "Choosing"
  subsection after "Compositions" with `.. autofunction::
  machinome.math.when`, a bound and a colour example and the limits the
  docstring does not state, and the state-colour section teaching `when`
  with `color_when`'s directive kept and marked deprecated;
  `docs/project/status.rst`, `docs/reference/viewer/compatibility.rst`,
  `docs/concepts/publishing.rst` (format 15 in the table and the gate's
  paragraph), `docs/howto/backends.rst` (its colour sentence names `when`
  and `color_when` as deprecated; not in the design's list, changed
  because it taught the deprecated function), `docs/project/changelog.rst`
  and `HISTORY.rst` one bullet each under `Unreleased`.
- **A docs test, red first**:
  `tests/test_docs_structure.py::StateColorReferenceTest::test_the_conditional_has_one_reference_with_its_limits`
  (one `autofunction` of `when`; `from machinome.math import when` in the
  colour section, no `import color_when` in the page, "deprecated" there;
  the Choosing section's limits; the docstring's limit and reach; the
  status page naming `machinome.math.when`). Red before the pages were
  written: `AssertionError: 0 != 1` (no `autofunction` of `when`).
  Before any edit the docs tests stood at 1 failed, 85 passed: the
  `source_viewer_api` pin, `'32' != '33'`, red until `conf.py` moved.
- **The studio** (task 8.2): `shop-skills/machinome-api/SKILL.md`: the
  import block drops `from machinome.color import color_when` and adds
  `when` to `machinome.math`'s import; the colour paragraph teaches
  `when` and names `color_when` deprecated; a paragraph "Choosing by
  state" in "One law, two readings" gives the spelling, the kinds, the
  published form and version, and the limits. `tests/test_state_color_contract.py`
  rewritten as three tests; red first on the old skill: 3 failed
  (`'import color_when' unexpectedly found`, `'from machinome.math import
  when' not found`, `'not zero' not found`), then 3 passed. One bullet in
  the studio's `CHANGELOG.md` under `Unreleased`.
- **ADR-208** (task 10.1) at `docs/adrs/MATH/`, its line in
  `docs/adrs/README.md` under MATH.
- **The viewer's records** are in its own `evidence.md`, "Part B": two
  tests for the two faults the review found uncaught, the changelog
  bullet, and the wart's number.

### 9.1 The framework's whole suite, and the studio's

`pytest -q -rfs -p no:randomly` from `packages/machinome`, after every
source, test and page edit of this part (the docstring of `when` was
rewrapped afterwards, words unchanged, and the docs and `when` tests run
again, below); log `tests/_build_when_evidence/after-suite-B.log`:
**2 failed, 5395 passed, 35 skipped, 14288 subtests passed in 1185 s.**
Against the base (2.3: 2 failed, 5319 passed, 35 skipped, 14069 subtests):

- The 2 failed are the base's two, with the base's lines:
  `tests/test_layers.py::PageTest::test_x1_the_exported_page_shows_one_layer_through_its_own_app`
  (`playwright TimeoutError: Page.wait_for_selector: Timeout 90000ms
  exceeded`, waiting for `.layers-app .layers-app-button`) and
  `tests/test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`
  (`'current source' unexpectedly found` in `docs/project/status.rst`).
  The five part A left red are green.
- The 35 skips are the base's, with the base's reasons: 27
  `test_bent_sheet.py` (build123d 0.10.0 on OCP 7.8.1.1 lacks the
  sheet-metal operations), 4 FreeCAD (`MACHINOME_FREECAD_ROOT` not set), 2
  `test_step_assembly.py` (vendor STEP not present), 1
  `test_connectivity.py` (networkx not installed), 1
  `test_jscad_integration.py` (jscad CLI not installed), 1
  `test_web_viewer_capture.py` (`MACHINOME_WEB_SNAPSHOT_E2E` not set).
- 76 more tests pass than on the base: the change's new tests.

After the docstring's last rewrap: `tests/test_docs_structure.py
tests/test_docs_exports.py tests/test_release_records.py
tests/test_viewer_documentation_links.py tests/test_tutorial_counter.py
tests/test_when.py tests/test_when_engines.py tests/test_when_openscad.py
tests/test_expression_faces.py`: 180 passed, 7302 subtests passed.

**The studio's suite**, `pytest -q -rfs -p no:randomly` from
`packages/machinome-studio`, log `tests/_build_when_evidence/studio-suite-B.log`:
**21 failed, 468 passed, 29 skipped, 421 subtests passed in 241 s.** No
studio suite was run on the base, so there is no base count to compare
with. Every failure is the floor's server not starting on this bench,
whose studio frontend is not built (`machinome/studio/static/` does not
exist): 18 in `tests/test_floor_api.py` (`condition did not become true:
<urlopen error [Errno 111] Connection refused>`), 2 in
`tests/test_model_watcher.py::ArtifactRouteTest` (`RuntimeError:
Directory '.../machinome/studio/static/assets' does not exist`), 1
`tests/test_orchestrator.py::OrchestratorShutdownAcceptanceTest::test_one_sigint_closes_with_a_live_sse_client`
(`orchestrator did not open`). This part changed only the skill's text,
its contract test and the changelog; building the frontend needs `npm`
in the studio's frontend, which the briefing does not allow, so they
were not shown green. The 29 skips: 23 `test_shop_lifecycle_e2e.py`
(`MACHINOME_STUDIO_E2E=1` not set), 5 `test_third_party_notices.py` (the
surface is not built), 1 `test_project_preparation.py` (development
workspace installation unavailable). `tests/test_state_color_contract.py`
passes: 3 passed.

**The viewer**, only what this part's edits touch, with `TMPDIR` at its
default: `tests/test_documentation.py` 16 passed, among them
`test_release_facts_stay_separate_from_current_source_capability`, red
until `conf.py` moved (`'32' == '33'`), now green;
`npx vitest run src/conditional.test.ts` 21 passed; `npx tsc --noEmit`
exit 0.

**The manual**: `python -m sphinx -E -b html -n -W --keep-going docs
docs/_build/html` from `packages/machinome`, run twice (before and after
the docstring's rewrap), log `tests/_build_when_evidence/sphinx-B.log`:
build succeeded, 0 warnings. The bench's venv has no
`sphinx_rtd_theme` (`ThemeError: no theme named 'sphinx_rtd_theme'`), so
Sphinx was run with the workspace's `.venv/bin/python`, which has Sphinx
9.1.0 and the theme; `docs/conf.py` puts the bench's packages first on
`sys.path`, so autodoc read the bench's `machinome.math`. The changed
pages were read in the built HTML: the API reference's "Choosing" and
state-colour sections, the status page, the viewer compatibility page,
publishing, the colour how-to and the changelog.

### 9.2 The catalogue after the change

`evidence/color_when_identity.py after`, record `evidence/catalogue-after.json`,
log `tests/_build_when_evidence/after.log`; same procedure as the base
(2.2), `SOLID_BUILD_DIR` and `TMPDIR` under
`tests/_build_when_evidence/after/`. 15 minutes each; the longest, the
Pobeda car, 14.9 s; the whole run 2 min 16 s.

| repository | model | version base / after | kind | bindings | colour objects | body SHA-256, base and after |
| --- | --- | --- | --- | --- | --- | --- |
| engines-reconstruction | pobeda_car | 14 / 14 | clocked | 2696 | 24 | `d328c254e487…` equal |
| engines-reconstruction | antoinette | 14 / 14 | posed | 289 | 8 | `66f37a4c0498…` equal |
| engines-reconstruction | bis | 14 / 14 | posed | 361 | 8 | `456efbab770c…` equal |
| printing-presses-reconstruction | gutenberg-1450 | 14 / 14 | clocked | 2447 | 84 | `32d0c637ad42…` equal |
| printing-presses-reconstruction | moxon-1683 | 14 / 14 | clocked | 757 | 24 | `44589a9a90d9…` equal |
| printing-presses-reconstruction | adams-1830 | 14 / 14 | clocked | 400 | 9 | `b66e61f23b34…` equal |
| printing-presses-reconstruction | chandler-price-1923 | 14 / 14 | clocked | 1059 | 29 | `38253e32fe4e…` equal |
| printing-presses-reconstruction | chandler-price-1950 | 14 / 14 | clocked | 3809 | 30 | `52804427fefd…` equal |
| printing-presses-reconstruction | vandercook-1950 | 14 / 14 | clocked | 11814 | 24 | `ed9cd3e0b3f6…` equal |

Full hashes in both records; all nine are equal in full. `pobeda`, `r51`,
`dd671`, `rx7` and `otto` load and reach no `color_when` file, as on the
base. `enigma-i` does not load, as on the base and for the same reason,
unrelated to the change (`AttributeError: module 'build123d' has no
attribute 'SheetMetalParameters'`), so its four `color_when` files are
not exercised.

The warnings: on the base no `FutureWarning`; after, each a
`FutureWarning` "color_when is deprecated and will be removed; write
when(condition, on, off) from machinome.math", recorded with the
`always` filter (so counted per call), at the project's own line, each of
which was read (through `projects/`, read only) and calls `color_when`:

| model | file and line (calls) |
| --- | --- |
| pobeda_car | `pobeda-car-1955/simulation/common/optics.py` 15 (23), `pobeda-car-1955/simulation/interior/furnishings.py` 84 (1) |
| antoinette | `antoinette-1906/simulation/engine.py` 31 (48) |
| bis | `antoinette-1906/simulation/engine.py` 31 (56) |
| gutenberg-1450 | `1450-gutenberg/gutenberg/work.py` 107 (12), 170 (48), 182 (24) |
| moxon-1683 | `1683-moxon/simulation/moxon.py` 1919 (18), 1958 (6) |
| adams-1830 | `1830-adams/adams/press.py` 88 (9) |
| chandler-price-1923 | `1923-chandler-price/series/press.py` 106 (29) |
| chandler-price-1950 | `1950-chandler-price/pilot/press.py` 524 (30) |
| vandercook-1950 | `1950-vandercook/simulation/cuts.py` 119 (24) |

The record holds the paths as Python reported them, through the
catalogue's mount; the table gives them relative to their repository.
The other warnings are build123d's own `DeprecationWarning`s, as on the
base.

**The Pobeda against its built document**: the after body and
`engines-reconstruction/_build/pobeda_car/viewer.json` (read only) have
the same `version` (14), the same 24 colour objects, the same 2696
`bindings` and the same `clocked` payload; the body holds no ` ? `.

**`scripts/load-projects`** (the workspace's, run, not edited):
`load-projects --bench <bench>/packages/machinome --python
<bench>/.venv/bin/python --only
'engines-reconstruction|printing-presses-reconstruction|enigma-i' --json
tests/_build_when_evidence/after/load-projects.json`, `TMPDIR` under
`tests/_build_when_evidence/after/tmp`, the script's per-model deadline of
120 s; log `tests/_build_when_evidence/after/load-projects.log`; 2 min
55 s. `--python` names the bench's interpreter, so the node packages are
the bench's. The regular expression also matched the four
`enigma-i-worktrees`. **7 repositories, 25 rows: 17 ok, 0 expected, 8
unexpected, 0 timeout; exit 1.** No row passed its deadline.

- `enigma-i` and `enigma-i-worktrees/metal-enclosure`: `AttributeError:
  module 'build123d' has no attribute 'SheetMetalParameters'` (at
  `simulation/enclosure/formed.py:30`), unrelated to the change, as
  above. The three other Enigma worktrees load.
- The six models of `printing-presses-reconstruction`'s root manifest:
  each root loads, and the stage that imports its companion test modules
  fails with `TypeError: expected str, bytes or os.PathLike object, not
  NoneType`, in `machinome/core/loader.py` `_within` called from
  `import_module_from_path` (`os.path.realpath` of a package module's
  path that is `None`). `loader.py` is not changed by this change (no
  diff against `HEAD`; last changed 10 October 2026). The same six models,
  loaded from each press's own manifest, load with their tests: ok. Not
  run on the base, so not shown to predate the change by a run; the
  failing function is untouched by it.
- Every model of `engines-reconstruction`, the Pobeda car among them,
  loads with its tests.

**Nothing in a project changed.** `git status --short` and `HEAD` of the
three repositories were recorded before the after-run and after
`load-projects`, and are identical (the projects' pre-existing untracked
sources and `enigma-i`'s modified `screenshot.png` are the pilot's); the
identity script recorded the same for each repository, and `find
-newer` the after-run's start marker finds no file modified under the
three repositories or `enigma-i-worktrees` (`.git` excluded). The status
of the four Enigma worktrees was not recorded before the run.

### Departures and limits of this part

- The manual's limit is stated once, split between the docstring of
  `when`, which `autofunction` renders in the API reference (the
  plain-number limit with its example and its reach, the NaN condition,
  the jump in a side, values not parts), and the "Choosing" prose
  beside it (a side that gives not-a-number does no harm when not
  chosen; only the chosen value counts in a simulation's steps, the
  viewer and OpenSCAD; a block's order reads both values; format 15).
- `docs/architecture.md` was not changed: its paragraph on state-selected
  colour still says that any symbolic choice selects document 14, and it
  does not describe the conditional. The design's "Records" did not list
  it; the ADR index's discipline asks for it when a change shifts the
  architecture. Left to the reviewer.
- Task 9.4 is the reviewer's and is not ticked.

### 10.2 Sync and archive

`openspec validate choose-by-a-condition --strict` (from
`packages/machinome`) and `openspec validate read-a-conditional --strict`
(from `packages/machinome-viewer`): both valid. Then `openspec archive
choose-by-a-condition --yes`, which synced the deltas into
`openspec/specs/` (export: 2 added, 1 modified; kinematics: 2 added;
motion-expression-sharing: 1 modified; node-model: 1 modified;
simulation: 1 added; state-color: 2 added; user-documentation: 1 added)
and archived the change as `2026-12-20-choose-by-a-condition`, warning
of two tasks then open (9.4, the reviewer's, and 10.2, ticked after);
and `openspec archive read-a-conditional --yes` from the viewer
(viewer-package: 1 added), archived as `2026-12-20-read-a-conditional`.
After: `openspec validate --specs --strict` 58 passed in the framework
and 18 in the viewer; `openspec validate --all --strict` 58 passed in the
framework and 21 in the viewer (its three other open changes
included). Nothing was committed.
