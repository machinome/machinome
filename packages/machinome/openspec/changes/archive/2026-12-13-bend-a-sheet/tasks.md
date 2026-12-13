`<bench>` is `/home/asa/devel/machinome/machinome/WTs/bent-sheet`; `<pinned>`
is `<bench>/.venv/bin/python` (OCP 7.8.1.1, cadquery 2.7.0, build123d
0.10.0); `<ocp8>` is
`/home/asa/devel/machinome/machinome/WTs/ocp8-local/.venv/bin/python` (OCP
8.0.1.1, cadquery 2.9.0.dev0, build123d 0.14.0), a local environment whose
recipe is not committed. `<scratch>` is design.md's. Every suite runs from
`<bench>/packages/machinome` with its interpreter's `bin/` first on `PATH`,
`-q -rs -p no:cacheprovider --junitxml=<scratch>/<name>.xml`, one pytest
process at a time, logs under the scratch directory, never in the bench.

## 1. Evidence baseline

- [x] 1.1 Record the base: `git -C <bench> log --oneline -2` is the planning commit on 7a42c0d3, the worktree clean but this change; start `evidence.md` with it, both environments' versions (`build123d`, `cadquery-ocp`, `cadquery`, `ezdxf`) and design.md's proposal-phase probes (the reds, the measurements, the two-placement builder, the parameters mismatch, the flat-sheet builds), not rerun.
- [x] 1.2 The golden scripts on `<pinned>` at the base: `tests/brep_engine_golden.py --check` and `tests/leaf_contract_golden.py --check`; expected exit 0 each. Record.
- [x] 1.3 The lint base: `<bench>/.venv/bin/flake8 --max-line-length=89` of `../machinome-node-build123d/machinome`, `machinome/node/brep_leaf.py`, `machinome/core/builder.py`, `machinome/node/supported.py` and `tests`; record the count.
- [x] 1.4 The whole-suite bases are `run-on-ocp-8`'s after-runs, `<scratch>/../after-pinned.xml` (`1 failed, 5140 passed, 24 skipped`) and `<scratch>/../after-ocp8.xml` (`17 failed, 5126 passed, 24 skipped`), both at 2f5266e2; confirm with `git diff --stat 2f5266e2 7a42c0d3` that only the plan note differs, and say so in `evidence.md`.

## 2. Red first

- [x] 2.1 `tests/test_kept_artifact_currency.py` (design.md Decision 7): a `Build123dNode` stand-in extending `materialize` to publish one more file under its `basepath` through `publish_artifact` and declaring it in `kept_artifacts()`; with that file alone removed it is not skippable, `assemble()` rewrites it and not the `.brep` or `.stl` (observations), and `Builder._artifacts_are_current` is false; a B-rep leaf keeping nothing, and a `Solid2Node` whose `.scad` is missing with a current STL, are skippable. Run on `<pinned>` and on `<ocp8>`. Expected on both: red for the stand-in for the reason the rule exists (reported skippable, and current, with its kept file missing); the two "as before" tests green. Record both.
- [x] 2.2 `tests/test_bent_sheet.py`; the manual's project `docs/howto/bent_sheet/` (`pyproject.toml` with a `[tool.machinome]` model, `hood_builder.py`, `hood_algebra.py`, every name imported from its place and every value a named constant); the fixture project `tests/bent_sheet_project/` (`pyproject.toml`, the test-only shapes of design.md Decision 7). Both imported only inside tests that need the operations. Run on `<pinned>` and on `<ocp8>`. Expected red on both: `ImportError: cannot import name 'Build123dBentSheetNode'` for every test that names the class; on `<pinned>` the folding tests skipped with the reason naming the versions. Record.
- [x] 2.3 The two roster tests, `tests/test_supported_node_types.py` (`NODE_TYPES`) and `tests/test_leaf_addresses.py` (`LEAF_MODULES`), each gain `Build123dBentSheetNode` in the `build123d` row and nothing else; run on `<pinned>`; expected red against the unchanged table. Record, and say in `evidence.md` what changed in each and why it is the roster moving. Any docs test found pinning the class count of `backends.rst` is handled the same way and named.

## 3. A B-rep leaf's kept artifacts join its currency (Decision 5)

- [x] 3.1 `machinome/node/brep_leaf.py`: `_prepare_can_be_skipped` also requires each path of `kept_artifacts()` current; the docstring's account of the contract says so.
- [x] 3.2 `machinome/core/builder.py` `_artifacts_are_current`: for a rigid node whose `brep` is true, each path of `kept_artifacts()` current.
- [x] 3.3 2.1 green on `<pinned>` and `<ocp8>`; `tests/test_sheet_leaf.py`, `tests/test_leaf_capability_set.py`, `tests/test_builder_lifecycle.py`, `tests/test_build_publication.py`, `tests/test_leaf_contract_*.py` green on `<pinned>`.

## 4. The node (Decisions 1 to 4 and 6)

- [x] 4.1 `machinome/node/supported.py`: `Build123dBentSheetNode` in the `build123d` row; 2.3 green.
- [x] 4.2 `packages/machinome-node-build123d/machinome/node/build123d.py`: the module docstring names the third class; `Build123dBentSheetNode(BrepLeafNode)`, `namespace = 'build123d'`, its docstring; `render()` raising `NotImplementedError` saying what to return; `__init_subclass__` running the operations check (Decision 2, the wording verbatim) and the declared-parameters walk (Decision 3); every helper private, build123d and ezdxf imported inside functions only.
- [x] 4.3 The development (Decision 4): the mode rules and their wordings verbatim, the builder holding not one `Shell` among them; thicken, unfold, the cut face and the bends; build123d's errors re-raised naming the node; kept per instance with its render result; `validate`, `shape_from_rendered`, `materialize` and `kept_artifacts` as Decisions 4 and 5 state.
- [x] 4.4 The flat writer (Decision 6): `ExportDXF` with the four layers in order and their colours, `CUT` and the bend lines, then ezdxf's texts on `NOTES` with the wordings, the number rule, height and placement rules, saved in place.
- [x] 4.5 2.2 green on `<ocp8>` (the refusal tests skipped) and on `<pinned>` (the folding tests skipped with the reason); `tests/test_leaf_contract_reach.py`, `tests/test_node_root.py`, `tests/test_node_root_exports_nothing.py`, `tests/test_sheet_leaf.py`, `tests/test_kernel_extras.py` and `tests/test_build123d_adapter.py` green on both.
- [x] 4.6 `flake8` adds no line to 1.3's count.

## 5. The proof on the pinned kernel

- [x] 5.1 The golden scripts of 1.2: exit 0, no difference.
- [x] 5.2 The whole suite on `<pinned>`, compared test by test with 1.4's pinned base (`<scratch>/../junit_compare.py`): the base's outcomes, plus the new tests (the folding tests skipped with the reason). Any other difference is investigated and reported, never worked around.

## 6. The proof on OCP 8

- [x] 6.1 The whole suite on `<ocp8>`, compared test by test with 5.2 and with 1.4's OCP 8 base: the base's 17 failures (the docs test and molejo 0.2.0's sixteen) and nothing else failing; every folding test passing; the refusal tests skipped. Classify any other failure as `run-on-ocp-8` Decision 3 does and report it.
- [x] 6.2 By hand on `<ocp8>`: `machinome build` of a scratch copy of `docs/howto/bent_sheet/` (never in the bench); list the build directory after the build, after a second unchanged build, after `touch` of the module and a build, and after removing the flat and building again; read the hood's flat back with ezdxf; record the listings, the layers, the entity counts and the texts.

## 7. Manual, skill and records (Decision 8)

- [x] 7.1 `docs/howto/sheet-parts.rst`: the section "Fold a part from sheet", in the order status, the declared kernel's two cases, how to write the part; the two modes by `.. literalinclude::` of `docs/howto/bent_sheet/`. `docs/howto/backends.rst`: the row and "three classes". `docs/reference/api.rst`: the autoclass. `docs/project/status.rst` is not edited.
- [x] 7.2 `docs/project/changelog.rst` and `HISTORY.rst`, `Unreleased`: one bullet each.
- [x] 7.3 `packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md`: the import line, the node kinds row, the bullet, the instance surface and the build directory lines.
- [x] 7.4 The docs build `python -m sphinx -b html -n -W --keep-going docs <scratch>/html` on `<pinned>`; `tests/test_docs_structure.py`, `tests/test_release_records.py`, `tests/test_profile_documentation.py`, `tests/test_manual_extras.py` and the studio package's skill tests on `<pinned>`: green but the base's docs test. Read the changed pages in the built HTML once as a reader.
- [x] 7.5 `workflow/ongoing/bent-sheet.md`: item 2 of "The changes" gains "Implemented on the bench, not integrated (change `bend-a-sheet`)", and the sentence on the reference surface is corrected (it places the solid about the drawn sheet; in the cases measured it did not change the flat); nothing else changes. `workflow/warts.md`: the flat sheet's DXF removed by a build's sweep, with design.md's table of builds, what writes and what removes, and the reproduction.
- [x] 7.6 ADR-204 under `docs/adrs/NODE/` (design.md Decision 8, the leaf contract's version reasoning and the Algebra-mode limit with its measurement included), indexed in `docs/adrs/README.md`; `docs/architecture.md`'s sheet paragraph names the bent sheet and the ADR.

## 8. Validation

- [x] 8.1 `env -C <bench>/packages/machinome openspec validate bend-a-sheet --strict`.
- [x] 8.2 `git -C <bench> status --short`: the files of tasks 2, 3, 4 and 7 and this change's; no `pyproject.toml` of a package, no `uv.lock`, nothing describing how to install OCP 8.
- [x] 8.3 Stop before archive and before the implementation commit; report to the orchestrator the reds of 2.1 to 2.3, 5.1, 5.2, 6.1 and 6.2 with exact counts, the run times, every name added to the public surface, the hood's DXF read back, and every departure from the design. Resume only on the orchestrator's message.

## 8b. The review at the implementation checkpoint (design.md, its section)

- [x] 8b.1 A kept artifact `materialize` leaves stale is refused: `tests/kept_artifact_project/` and two tests in `tests/test_kept_artifact_currency.py`, red on both kernels (one by its 60 s timeout), then the core hook `_materialized()` (`machinome/node/base.py`, `machinome/node/brep_leaf.py`), green on both; the `leaf-contract` delta, `BrepLeafNode`'s docstring, ADR-204, design.md and evidence.md section 9.
- [x] 8b.2 `HISTORY.rst`: "no other B-rep leaf keeps one".
- [x] 8b.3 The two-radius test asserts which fold is on which layer, and its note.
- [x] 8b.4 The hood's flat test asserts the opening centred on (-31, 23) in both modes.
- [x] 8b.5 The module and class docstrings of `machinome.node.build123d` say that defining a bent sheet subclass imports build123d.
- [x] 8b.6 The golden checks, the whole suite on each kernel compared test by test with section 8's runs, lint and the strict docs build, on the final code (evidence.md 9.6).

## 9. Records closing (after the orchestrator's review)

- [x] 9.1 `openspec archive bend-a-sheet -y` from `<bench>/packages/machinome`, then `openspec validate --specs --strict`.
- [x] 9.2 `evidence.md` complete; the implementation commit is the orchestrator's instruction, never amending the planning commit; nothing pushed.
