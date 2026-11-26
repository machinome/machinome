# Evidence: declare-an-app-object

Bench: `machinome/WTs/declare-an-app-object`, branch `declare-an-app-object`,
planning commit `e0cc0dee` above base `a3e1be8f`, clean before the work
(task 1.2). Every Python run is one file, from its package directory, on the
bench's venv (`.venv/bin/python -m pytest <file> -p no:cacheprovider`),
never two at once. Python 3.12.3. Nothing is committed.

## Red, step 1: fixture and tests changed, source at the base (task 2.3)

`tests/test_model_app.py`: `41 failed, 4 passed in 815.78s (0:13:35)`
(39 failing tests and 2 failing subtests; 43 tests). Every test that reaches
`machinome.app` or a fixture module fails through it, e.g.:

```
tests/test_model_app.py:211: ModuleNotFoundError: No module named 'machinome.app'
tests/app_project/calculator_app.py:7: ModuleNotFoundError: No module named 'machinome.app'
tests/app_project/missing.py:7: ModuleNotFoundError: No module named 'machinome.app'
ERROR    core.builder:builder.py:578 The model /tmp/model-app-_he3m4zw/proj/app_project/calculator_app.py:CalculatorApp could not be loaded: No module named 'machinome.app'
AssertionError: "Error: machinome export --no-widget ... declares app = App('app/index.tsx'); export it with its widget\n" not found in "Error loading node: No module named 'machinome.app'\n"
E       ERROR -    core.builder - The model app_project.calculator_app:CalculatorApp could not be loaded: No module named 'machinome.app'
```

Passed: D4 as a test, P4, W5, E4. D4 imports neither `machinome.app` nor a
fixture module, and its two subtests are red on the base for the reason the
design gives in step 2, not through the missing module:

```
AssertionError: '.../packages/machinome/tests/app/index.tsx' is not None
TypeError: Plain.app is 42. On a node class `app` names the model's app: a TypeScript or JavaScript file relative to this file, such as 'app/index.tsx'; the name is reserved
```

`tests/test_layers.py`: `10 failed, 21 passed, 18 subtests passed in 1.85s`.
The ten are the tests that import `tests/layers_project/machine.py`, each
`tests/layers_project/machine.py:16: ModuleNotFoundError: No module named 'machinome.app'`
(P7's build and capture fail through the model's load:
`<BuildOutcome.FAILED: 1> != <BuildOutcome.CURRENT: 0>`,
`FileNotFoundError: ... _build/viewer.json`).

## Red, step 2: `machinome/app.py` alone added (task 2.4)

`tests/test_model_app.py`: `37 failed, 8 passed, 10 subtests passed in 816.20s (0:13:36)`
(35 failing tests, 2 failing subtests of D4). No test skipped.

Passed: `test_d1_a_value_that_is_not_an_app_is_refused_where_it_is_made`,
`test_d1_the_forms_of_an_app_are_accepted`, `test_d6_an_unplaced_app_has_no_entry`,
`test_d8_importing_the_app_module_imports_nothing_else`, P4, W5, E4, and D4
as a test with both its subtests red.

Red, each for its reason:

- The fixture refused at its class statement by the old `TypeError` (D2's
  first test, D5b, D5c, D5d, D5e, D6 `B(CalculatorApp)`, D9, R6, E3's second
  test, in process; P1-P3, R1-R4, W1-W3, E1, E2 through the build or the load):
  ```
  TypeError: CalculatorApp.app is App('app/index.tsx'). On a node class `app` names the model's app: a TypeScript or JavaScript file relative to this file, such as 'app/index.tsx'; the name is reserved
  TypeError: Missing.app is App('app/absent.tsx'). On a node class `app` names ...; the name is reserved
  TypeError: Broken.app is App('app/broken.tsx'). On a node class `app` names ...; the name is reserved
  TypeError: AppDial.app is App('dial/index.tsx'). On a node class `app` names ...; the name is reserved
  AssertionError: 1 != 0 : Error loading node: CalculatorApp.app is App('app/index.tsx'). On a node class `app` names ...
  ```
  (D2's `Holder`/`AppDial` test fails on `AppDial`.)
- D3: `AssertionError: None is not App('app/index.tsx')` (`ui` is not looked up).
- D4: `'.../tests/app/index.tsx' is not None` and
  `TypeError: Plain.app is 42. ...; the name is reserved`.
- D5a and D6 `app = ui = App(...)`: refused, but by the old reserved-name
  sentence, not by the new ones:
  `"Two.app is App('app/index.tsx'). On a node c[130 chars]rved" != "Two has two apps, ..."`,
  `"Both.app is App('app/index.tsx'). On a node cl[129 chars]rved" != "Both.ui is the App of ..."`.
  The design said "nothing refuses two Apps"; on the base the old check
  refuses the `App` itself under `app`. Red either way.
- D6 an `App` assigned after the class statement: `AssertionError: TypeError not raised`.
- D7: `AssertionError: None is not App('app/index.tsx')` (a mixin's `App` is
  not a string).
- R5: `TypeError: stat: path should be string, bytes, os.PathLike or integer, not NoneType`
  (no `App` is read, `declared_app` is None).
- W4 is RED here, not green as design Decision 12 expected:
  `AssertionError: False is not true : nothing published` -- the watching
  builder loads `CalculatorApp`, which the old check refuses, so nothing is
  published and the source edit is never reached. W4 runs through the
  fixture, so it cannot be green while the fixture is refused.
- X1: `AssertionError: 1 != 0 : Error loading node: CalculatorApp.app is App(...)...`;
  X2 (both): `manager.develop - Initial build failed, exiting`.

## Green, step 3: Decisions 4-8 applied (task 3.5)

- `tests/test_model_app.py`: `43 passed, 18 subtests passed in 40.21s`. No skip
  (OpenSCAD, the viewer's toolchain and Chromium are present on the bench).
- `tests/test_layers.py`: `31 passed, 18 subtests passed in 4.18s`.

## The tests bite (task 4.1)

Each mutation applied alone; the named tests run as
`tests/test_model_app.py::DeclarationTest tests/test_model_app.py::DeclarationQuotedTest`
(every test of the table is in those two classes); the file restored with
Edit and checked byte-equal by SHA-256 against the implementation
(`app.py` `f4e04bd5…`, `node/declarative.py` `aee9bfff…`, `core/app.py`
`168b15f7…`) after each.

| Mutation | Applied as | Red | Design expected |
| --- | --- | --- | --- |
| form check removed | `return` first in `App.__post_init__` | D1 (6 subtests of the refusal test: `TypeError not raised`) | D1 |
| entry against `type(root)`'s file | `checked_entry` recomputes the entry from `inspect.getfile(type(root))` | R6 only | D2 (`InheritedApp`), D7, R6 -- **D2 and D7 stay green**: they read `App.entry`, which knows only its `owner`; the root's class exists only in `core/app.py`, so the mutation can only live on the publication path, which D2 and D7 do not take |
| only the attribute `app` | `isinstance(value, App) and attribute == 'app'` | D3, D5a, D5b, D6 (two names), D7, R5 | D3, R5 |
| every `App` in every `__dict__` | the `attribute in seen` test removed | D5c, D5d, D5e (`ReplacedApp has two apps, ...` at the fixture's import; `App('app/index.tsx') is not None`) | D5c, D5e |
| only the class's own body | `cls.__mro__[:1]` | D2, D5b, D5d, D6 (late), D7 (first half: `None is not App(...)`), R6 | D5b, D7's second half |
| ownership check removed | the ownership loop over `[]` | D6 (all three placement tests) | D6 |
| `_declared_app` not skipped | `if attribute in seen:` | D2, D5b, D5c, D5d, D5e, R6 (`CalculatorApp._declared_app is the App of CalculatorApp.app = ...`) | D2 (`InheritedApp`), D5d |
| `_declared` quoting the owner's class | `declared_on(declared_app(root).owner)` | R6 (`"Missing.app = ..." != "Later.app = ..."`) | R6 |

Every mutation turns at least one named test red. One expectation of the
table is not met: the second mutation turns R6 red but not D2 or D7.

## Nothing else moved (task 4.2)

Each from `packages/machinome`, alone:

| File | Result |
| --- | --- |
| `tests/test_viewer_seam.py` | 41 passed, 50 subtests passed |
| `tests/test_declarative_nodes.py` | 94 passed, 4 warnings, 58 subtests passed |
| `tests/test_controls.py` | 86 passed, 40 subtests passed |
| `tests/test_markings.py` | 109 passed, 4 warnings, 56 subtests passed |
| `tests/test_frames.py` | 50 passed, 95 subtests passed |
| `tests/test_mates.py` | 137 passed, 413 subtests passed |
| `tests/test_node_root.py` | 38 passed, 133 subtests passed |
| `tests/test_vet_universe.py` | 18 passed, 7 subtests passed |
| `tests/test_vet_assertions.py` | 29 passed, 62 subtests passed |

No failure and no skip, so no comparison with the base was needed.

## The viewer's hand-written sentence (task 4.3)

`packages/machinome-viewer/tests/test_model_app.py` test b4: the record and
the expected notice now read `CalculatorApp.app = App('app/index.tsx') names
a file that does not exist`. The bundle under
`machinome/viewer/web/widget/dist` was present and no source under `src/` was
newer, so nothing was built. Run alone from `packages/machinome-viewer`
(`-k test_b4`): `1 passed, 6 deselected in 1.92s`.

## The removal counted (task 4.4)

`X='/openspec/changes/archive/|/docs/adrs/|/workflow/'`, from the bench root:

| Pattern | Command | Count |
| --- | --- | --- |
| `_validate_app`, `declaring_class` | `grep -rnE "_validate_app\|declaring_class" packages/machinome/machinome \| grep -vE "$X" \| wc -l` | 0 |
| `APP_SUFFIXES` | `grep -rn APP_SUFFIXES packages/machinome/machinome/node \| grep -vE "$X" \| wc -l` | 0 |
| `the name is reserved` with `app` | `grep -rhn "the name is reserved" packages/machinome/machinome \| grep -vE "$X" \| grep -cw app` | 0 (the one line left is the layers sentence) |
| `app = '` | `grep -rn "app = '" packages --exclude-dir=node_modules --exclude-dir=dist \| grep -vE "$X" \| wc -l` | 18 |
| `app = "` | `grep -rn 'app = "' packages --exclude-dir=node_modules --exclude-dir=dist \| grep -vE "$X" \| wc -l` | 1 |

The 18 and the 1 are all OpenSpec records that section 6 moves: 4 in the
baseline `openspec/specs/model-app/spec.md` (replaced when the delta is
synced) and the rest in this change's own `proposal.md`, `design.md` and
`specs/model-app/spec.md` (excluded once archived). No source, test, fixture,
manual page or skill shows the string form.

## The manual, the changelog and the contract (tasks 5.1-5.3)

| File | Result |
| --- | --- |
| `packages/machinome` `tests/test_docs_structure.py` | 39 passed, 6597 subtests passed |
| `packages/machinome` `tests/test_manual_extras.py` | 16 passed, 41 subtests passed |
| `packages/machinome` `tests/test_sphinx_ext.py` | 14 passed |
| `packages/machinome-viewer` `tests/test_documentation.py` | 15 passed |
| `packages/machinome-studio` `tests/test_runtime_profiles.py` (reads the API skill) | 14 passed, 11 subtests passed |

No test of the suite builds the manual. A strict build was attempted
(`python -m sphinx -b html -n -W --keep-going -q docs docs/_build/html`) and
did not run: `sphinx.errors.ThemeError: no theme named 'sphinx_rtd_theme'
found` -- the bench's venv lacks the theme of `docs/requirements.txt`, and
nothing was installed. The `autoclass` of `machinome.app.App` is therefore
not verified by a build.

## Departures

- **E2 and E3's second test.** The design lists E2 among the tests "unchanged
  in what they assert", but both E2 tests quote the declaration in their
  expected sentence, so they now quote it as Decision 9's table writes it
  (`Broken.app = App('app/broken.tsx') cannot be bundled: …`,
  `Missing.app = App('app/absent.tsx') names …`). E3's second test
  (`export_node` refuses) asserted only the exception's type; it now also
  asserts Decision 9's sentence, as Decision 12's "and `export_node` raises it"
  reads.
- **R5 and R6 patch `machinome.manifest.project_root`** to answer the suite's
  `tests/` directory: `checked_entry` resolves the project's root before it
  checks the file, and no `pyproject.toml` above `tests/` has
  `[tool.machinome]`, so without it both raise `ProjectManifestError`.
- **D5d calls `_specialize(CalculatorApp, {})` directly**, the one place the
  framework makes a node class from code, rather than through a child
  declaration with site joints.
- **The how-to's fragment sentence** now reads "The fragment omits the
  machine's other imports, its parts and its relations": the code block
  gained one import and still uses names it does not import.
- **The viewer's expected notice** is wrapped so that `CalculatorApp.app = `
  and `App(` sit on one source line; the string is the same, and the
  `app = "` count would otherwise have hit the line break.
- **`declared_app(root)`** reads `type(root)._declared_app` as written, with
  no `getattr` default: every caller passes a node.
- The step-2 expectations that did not hold (W4 red, D5a and D6's two-names
  test refused by the old sentence rather than not refused) and the second
  mutation's D2/D7 gap are recorded above, not worked around.

Sphinx's failed build wrote its own traceback log to `/tmp/sphinx-err-*.log`
and created the ignored `docs/_build/` directory; nothing else was written
outside the bench's tracked tree.

## Review, 26 November 2026

- The reviewer read the source diff and planted eight faults of its own,
  each alone, restored byte-equal, running `tests/test_model_app.py` (a
  comment-only control first, which passed: 43 passed, 18 subtests). Caught:
  `__set_name__` recording the last placement instead of the first (D6,
  another class's body); a non-`App` value no longer shadowing an inherited
  app (D5e); the drive form accepted (D1); the ownership check comparing the
  class only (D6, two names); the two-apps threshold raised to three (D5a);
  `publish_app` taking the refusal's directory from `path` instead of
  `entry` (W2). Survived: `widgetless_refusal` writing the literal name
  `app` whatever the attribute. The reviewer added test R7
  (`DeclarationQuotedTest.test_r7_a_widget_less_refusal_quotes_the_name_that_holds_the_app`),
  which fails under that fault and passes without it. The file now gives
  44 passed.
- A hazard of mutation runs met in the review: a mutation that keeps the
  file's size, restored within the same second, leaves a stale bytecode
  cache that the next run executes. The reviewer's runs after the first such
  case used `python -B`, and the sources were touched and the file re-run
  green (43 passed) before continuing.
- The mutation table's second row in design Decision 12 ("`entry` resolved
  against `type(root)`'s file") cannot sit in `App.entry`, which knows only
  its owner; on the publication path it turns R6 red and not D2 or D7.
  Accepted as a correction to the table, not a gap in the tests: D2 and D7
  read `App.entry` directly.
- Not verified: the manual's HTML build (the bench's venv lacks the theme);
  Python 3.11 (only 3.12.3 ran).

## The full suite, after the implementation commit (26 November 2026)

The whole suite, run from `packages/machinome` on the bench at `2b7c8fc9`,
gave 25 failed, 5128 passed, 9 skipped in 752 s. Twenty-four of the failures
had one cause: `declared_app(root)` read `type(root)._declared_app` with no
default (recorded above as a departure), and the builder, export and
generation tests give the builder objects that stand for a node and are not
node classes (`NodeDouble`, `FakeNode`, `CurrentNode`, a `Mock`, a bare
`object`): `AttributeError: type object 'NodeDouble' has no attribute
'_declared_app'`. The function it replaced answered None for such a root.
`declared_app` now reads `getattr(type(root), '_declared_app', None)`.
`tests/test_builder_lifecycle.py`, `tests/test_export.py`,
`tests/test_expression_bindings.py`, `tests/test_persistent_piece_facts.py`,
`tests/test_source_generation.py` and `tests/test_model_app.py`, run together
afterwards: 162 passed. The twenty-fifth failure,
`tests/test_profile_documentation.py::ProfileDocumentationTest::test_released_status_changelog_and_history`,
was red on `main` before this change and is not touched by it. The review
before the implementation commit ran the files the plan named and not the
whole suite, which is why this was found after that commit and is a commit
of its own.
