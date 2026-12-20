## 1. Establish the cycle

- [x] 1.1 (Reviewer) Review proposal, design and deltas of this change and of the viewer's `read-a-conditional` adversarially; record the outcome in `proposal.md` (design Decision 6 was struck by the review, with group 4 and the `kinematics` requirement it stated); run `openspec validate choose-by-a-condition --strict` from `packages/machinome` and `openspec validate read-a-conditional --strict` from `packages/machinome-viewer`; make the planning-only commit on `materials`.
- [x] 1.2 (Applier) Verify the bench `/home/asa/devel/machinome/machinome/WTs/materials` is clean, one planning commit above `48df50d7`, and both changes validate. Framework suite: `env -C <bench>/packages/machinome <bench>/.venv/bin/python -m pytest`; viewer per its companion. Never run `npm ci`, `npm install` or `scripts/check-dist`; never write into `/home/asa/devel/machinome/projects/`; one heavy run at a time; commit nothing.

## 2. Record the base before any source change

- [x] 2.1 Export the nine `tests/color_project` fixtures with `export_node(widget=False)` into `tests/_build_color_identity/base/` and record each manifest's and model's SHA-256 in this change's `evidence/`; compare them with `machinome-viewer/tests/fixtures/state-color/receipt.json` and record any difference already present.
- [x] 2.2 Write `evidence/color_when_identity.py` (design, "Evidence") and run it on the base for every declared model root of `engines-reconstruction`, `printing-presses-reconstruction` and `enigma-i` whose source reaches a `color_when` call, one at a time, 15 minutes each, into `tests/_build_when_evidence/base/` with `TMPDIR` there. Record per model the body's SHA-256, version and warnings; report any model past its deadline by name.
- [x] 2.3 Run the framework's whole suite once on the base and keep its counts, failures and skips.

## 3. Tests first, red for their stated reasons

- [x] 3.1 Write `tests/test_when.py`: the condition rule and its refusals; the kind table of design Decision 3 with every refusal and its error type, whatever the condition; `when(True, a, b) is a`; the symbolic node, its normalized condition and its published text; parse and render round trips of `?:`, nested in sides, conditions, calls and `let`; sharing of a side's subexpression through `bindings`; `GraphValue.evaluate` choosing, with a side not chosen dividing by zero, out of domain and holding an unbound name, inside and outside `bindings`; a graph with no conditional raising exactly as before (`tests/test_expression_evaluation_order.py` stays green); the `SymbolicTruthError` text; the colour kind equal to `color_when`'s object; `ColorWhenIdentityTest` of design Decision 10; `color_when`'s warning at the caller's line and its unchanged refusals; the import of `machinome.math` importing neither `machinome.color` nor `solid2` until a string is met. Run it; keep the red output with the failing line of each.
- [x] 3.2 Write `tests/when_project/` (design, Decision 12) and `tests/test_when_engines.py`: the two benches' equal banks, stops and travel over one script; a running law and a range bound with `when`, a side not chosen leaving its domain; the `UnsupportedLaw` refusals of a jump inside a side, and acceptance of a conditional in a condition; a block whose member reads a coordinate in one side only; document versions 15 for posed, running and clocked roots, 14 for a colour choice alone, and unchanged for a model whose `when` calls all chose at once. Keep the red output.
- [x] 3.3 Write `tests/test_when_openscad.py` (design, Decision 9). Keep the red output, or the skip line if `openscad` is absent.

## 4. Struck

The domain-limited functions are not changed (design Decision 6, struck by the review). Nothing to do; the numeric faces of `sqrt`, `asin`, `acos`, `floor` and `ceil` stay exactly as they are, and a test in 3.1 holds that `sqrt(-1)` with a plain number still raises.

## 5. The function and the language

- [x] 5.1 `machinome/math.py`: `when(condition, something, otherwise, /)`, the condition rule, the kind table, the private chooser table and `_register_chooser`, the lazy import of `machinome.color` on a string; docstring per `kinematics` and the manual's needs; `__all__`.
- [x] 5.2 `machinome/expression_graph.py`: the `when` node kind; `GraphValue.evaluate` with deferred failure for graphs holding one, today's code for the others; the `SymbolicTruthError` message of design Decision 11.
- [x] 5.3 `machinome/core/expressions.py` and `core/expression_parser.py`: render and parse `(C ? A : B)`. Run 3.1 green.
- [x] 5.4 `machinome/color.py`: register the colour kind; `color_when` checks, warns and wraps `when`. Run the identity test of 3.1 against 2.1's record.

## 6. The engines and the document

- [x] 6.1 `machinome/simulation/program.py`: the `when` kind in `_path_node_value`, `_PathValue` and `_moving_path_value` with deferral; `_degree_of`, `_folded_uncached`, the block's unconditional reads, `_KinkCuts.between`, and the refusal of a jump inside a side in planning (design, Decision 7); read `clocked.py` and `contact_proof.py` for every walk over node kinds and adjust only what treats an unknown kind wrongly. Run 3.2 green. **The union is what is built, by the review's decision: `_folded_uncached` and the block's unconditional reads are unchanged**, so a conditional reads, for a block's order, what its condition and both its sides read, as the viewer's mirror reads it (`proposal.md`, the review of the first part; design Decision 7, "As built"; `evidence.md`, "Stopped").
- [x] 6.2 `machinome/core/serializer.py`: `CONDITIONAL_DOCUMENT_VERSION = 15` and the check of design Decision 8. Run 3.2 and 3.3 green.

## 7. The corpora

- [x] 7.1 Add `tests/expression_project/conditional.py`; extend `tools/generate_parity_fixture.py` and `tests/test_expression_corpus.py` to require a conditional; regenerate the viewer's `parity-fixture.json`; confirm every case the previous fixture carried keeps key and expected value, and record the new count.
- [x] 7.2 Add the running machines and the clocked bench to their projects and generators, with "a conditional in a planned law or bound" in each list of features the generator refuses to miss; prove each refusal by removing the machine once; regenerate both corpora and their viewer copies; run `tests/test_running_corpus.py` and `tests/test_clocked_corpus.py`.

## 8. Records

- [x] 8.1 The manual pages of design, "Records", under `skills/write-the-manual/SKILL.md`; `docs/conf.py`; one bullet in `HISTORY.rst` and `docs/project/changelog.rst` under `Unreleased`; run the docs structure, exports and release-record tests and the strict manual build.
- [x] 8.2 The studio's contract skill, `tests/test_state_color_contract.py` (red first with the new phrases, then green) and one bullet in the studio's `CHANGELOG.md`; run the studio's suite.

## 9. Gate and evidence

- [x] 9.1 Run the framework's whole suite and the studio's; compare with 2.3; report every failure and skip with its reason. A run that dies with "Too many open files" is rerun and the rerun said.
- [x] 9.2 Run 2.2's script after the change into `tests/_build_when_evidence/after/`; tabulate per model base and after SHA-256, version and the warnings with their file and line; compare the Pobeda's body with `_build/pobeda_car/viewer.json` for `version`, colour objects and `bindings`; run `scripts/load-projects --bench <bench> --only '<the three repositories>'` with `TMPDIR` under `tests/_build_when_evidence/`. Confirm `git -C` of each project shows nothing changed.
- [x] 9.3 (Applier) Write `evidence.md`: the red outputs of group 3, the identity tables, the corpus counts, the OpenSCAD results or skip, the gate's results, and every departure from the design with its reason.
- [x] 9.4 (Reviewer, not the applier) Judge the corpora's diffs, the identity tables and the warnings; record the outcome in `proposal.md`.

## 10. Record and archive

- [x] 10.1 (Reviewer decides, applier writes) ADR-208 as design "Records" describes, with its line in `docs/adrs/README.md`; otherwise record why not in `evidence.md`.
- [x] 10.2 Sync the deltas into `openspec/specs/`, archive the change with the OpenSpec command after the viewer's companion is ready to archive, validate, and leave the work uncommitted for the orchestrating agent's closing commit. Integration into `main`, pushing and publication remain the pilot's.
