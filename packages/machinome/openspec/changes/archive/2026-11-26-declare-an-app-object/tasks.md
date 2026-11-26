## 1. Establish the cycle

- [x] 1.1 (Reviewer) Review this change adversarially, record the outcome in `proposal.md`, validate it (`openspec validate declare-an-app-object --strict` from `packages/machinome`), and make the one planning-only commit on `declare-an-app-object` above `a3e1be8f`.
- [x] 1.2 (Applier) Verify that the worktree `/home/asa/devel/machinome/machinome/WTs/declare-an-app-object` is clean and one commit above the base, and that `git rev-parse --show-toplevel` names it.
  - Run Python tests on the bench's venv, one file at a time, from `packages/machinome`: `/home/asa/devel/machinome/machinome/WTs/declare-an-app-object/.venv/bin/python -m pytest <file> -rs`.
  - Never run `npm ci`, `npm install` or `scripts/check-dist`. Open nothing under `projects/`. Use no port 9010. Run no two CAD builds in parallel (the bench is on virtiofs).

## 2. Prove the work red

- [x] 2.1 Change the fixture of design Decision 12:
  - `tests/app_project/calculator_app.py`, `missing.py`, `broken.py` and `outside.py` import `App` from `machinome.app` and declare `app = App('<their current path>')`.
  - The docstrings of `tests/app_project/__init__.py` and of those modules say `App(...)`.
  - New `tests/app_project/derived/replaced.py` (`ReplacedApp(CalculatorApp)`, `app = App('panel/index.tsx')`) and `tests/app_project/derived/mixin.py` (plain `AppMixin`, `app = App('app/index.tsx')`), each with the package's licence header.
  - `tests/layers_project/machine.py` `Layered`: `app = App('app/index.tsx')` and its import.
  - Nothing else under `tests/` changes in this task.
- [x] 2.2 In `tests/test_model_app.py`:
  - Rewrite D1, D2 and the module docstring.
  - Add D3-D9, R5 and R6 of design Decision 12.
  - Change R1-R4's and E3's expected sentences to design Decision 9's.
  - Change X2's edited text to `"    app = App('app/index.tsx')\n"`.
  - Leave P1-P4, W1-W5, E1, E2, E4 and X1 asserting what they assert.
- [x] 2.3 Red, step 1 (design Decision 12): run `tests/test_model_app.py` and `tests/test_layers.py` alone on the base source, and record that every test reaching `machinome.app` fails with `ModuleNotFoundError: No module named 'machinome.app'`.
- [x] 2.4 Red, step 2: create `machinome/app.py` (design Decisions 1-3: `APP_SUFFIXES`, the frozen `App` with `path`, `owner`, `attribute`, `__post_init__`'s form check and sentence, `__set_name__` recording once and never raising, `entry`, `declared_on`, `__repr__`, the module docstring), and change nothing else.
  - Run `tests/test_model_app.py` alone.
  - Record D1, D6's unplaced-`entry` half and D8 green.
  - Record red, each for the reason the design gives: D2, D3, D4, D5a-c, D6's placement cases, D7, R1-R6, P1-P3, W1-W3, W5, E1-E3, X1 and X2. Where the fixture is refused at its class statement by the old `TypeError` naming the reserved name, quote that sentence.
  - Record P4, W4 and E4 green.
  - Record which tests skipped, with their reasons.

## 3. The declaration

- [x] 3.1 In `machinome/node/declarative.py`:
  - Import `App` from `machinome.app` beside `Layer`.
  - Remove `APP_SUFFIXES`, `_validate_app` and its call at 1081-1082.
  - Add `_collect_app(cls, name)` (design Decisions 4-7): what the class sees, the ownership refusals and the two-apps refusal with their exact sentences.
  - Set `cls._declared_app` beside `_declared_layers`.
  - Leave `_DeclaringNamespace` unchanged (design Decision 5).
  - Change `_collect_layers`'s docstring, which says "`layers` is a reserved class-body name as `app` is", so that it no longer cites `app`.
- [x] 3.2 In `machinome/node/base.py`, add `_declared_app = None` beside `_declared_layers = ()` with its comment.
- [x] 3.3 In `machinome/core/app.py` (design Decision 8):
  - Import `APP_SUFFIXES` from `machinome.app`, and stop importing `machinome.node.declarative`.
  - Remove `declaring_class`.
  - `declared_app(root)` returns `type(root)._declared_app`.
  - `_declared` uses `declared_on(type(root))`.
  - `checked_entry` and `publish_app` read `.entry`.
  - `widgetless_refusal` builds Decision 8's sentence.
  - Rewrite the module docstring.
- [x] 3.4 Confirm, by reading, that `machinome/core/builder.py`, `machinome/core/export.py` and `machinome/manager/export.py` need no change (design Decision 8). Report any that does.
- [x] 3.5 Run `tests/test_model_app.py` and `tests/test_layers.py` alone: all green, or skipped with their reasons (CAD backend, Chromium, the viewer's JavaScript dependencies).

## 4. Prove the tests bite, and nothing else moved

- [x] 4.1 Apply the mutations of design Decision 12's table one at a time, restore a byte-equal copy after each, run the named tests, and record which turned red. A mutation that turns nothing red is reported, not worked around.
- [x] 4.2 Run alone, from `packages/machinome`, each of: `tests/test_viewer_seam.py`, `tests/test_declarative_nodes.py`, `tests/test_controls.py`, `tests/test_markings.py`, `tests/test_frames.py`, `tests/test_mates.py`, `tests/test_node_root.py`, `tests/test_vet_universe.py` and `tests/test_vet_assertions.py`. Report every failure, and its cause, against the base's result for the same file.
- [x] 4.3 In `packages/machinome-viewer/tests/test_model_app.py`, test b4, restate the hand-written refusal sentence in both places as design "The viewer's hand-written sentence" says, and change nothing else in the viewer's package. Run that one test alone from `packages/machinome-viewer` on the bench's venv, and report its result or its skip with the reason.
- [x] 4.4 Count the removal with grep (design Decision 12, "Validation"): zero hits for each pattern outside `openspec/changes/archive/`, `docs/adrs/` and `workflow/`. Report the commands and their counts.

## 5. The manual, the changelog and the contract

- [x] 5.1 Read `/home/asa/devel/machinome/skills/write-the-manual/SKILL.md`. Change `docs/howto/give-a-model-its-app.rst` ("Declare the app": the import, the declaration, the paragraph at 53-61) and `docs/reference/api.rst` (the "Apps" section after "Layers", and the removal of `.. attribute:: app` under `AbstractBaseNode`), only by the facts of design Decision 13.
  - Run alone `tests/test_docs_structure.py`, `tests/test_manual_extras.py` and `tests/test_sphinx_ext.py` from `packages/machinome`, and `tests/test_documentation.py` from `packages/machinome-viewer`.
  - Run the manual's build if the suite has one for it, and report.
- [x] 5.2 Rewrite the existing "**A model can carry its own app.**" bullet under "Unreleased" in the root `HISTORY.rst` in place, as design Decision 13 says. Add no second bullet. Name this change beside `declare-a-models-app` and `show-a-models-own-app` in its closing parenthesis.
- [x] 5.3 In `packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md`, "**An app**", state the `App` declaration as design Decision 13 says. Change no Studio UI, profile, orchestration or other section.
- [x] 5.4 (Applier) Write `evidence.md`:
  - the outputs of 2.3, 2.4 and 3.5;
  - the mutation table of 4.1 with its results;
  - the runs of 4.2 and 5.1;
  - the result of 4.3 and the grep counts of 4.4;
  - every skip with its reason;
  - every departure from the design with its reason.

## 6. The record

- [x] 6.1 (Reviewer decides, applier writes) If the implementation confirms the design, add the ADR of design "Decision record" under `docs/adrs/BUILD/`, the dated pointers on ADR-198 and ADR-199, and their lines in `docs/adrs/README.md`. Otherwise record in `evidence.md` why not.
- [x] 6.2 Sync the deltas into `openspec/specs/` (`model-app`, `user-documentation`), archive the change with the supported OpenSpec command, and validate.
  - Make the implementation commit with source, tests, fixture, manual pages, `HISTORY.rst`, the Studio's `SKILL.md`, evidence, the ADR and the archived record.
  - Verify the ancestry above the planning commit.
  - Integration into `main`, pushing and publication remain the pilot's.
- [x] 6.3 (Reviewer) The originating projects' refactor follows this cycle as project work the pilot has ordered; it is not the applier's. The three declarations to rewrite: `projects/enigma-i/simulation/machine.py` (`Enigma`), and `projects/Calculators/Curta-Type-I-3x/simulation/mechanistic.py` (`MechanisticCurta`) and `simulation/event_driven.py` (`EventDrivenCurta`). None of them is edited in this cycle.
