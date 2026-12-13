`<bench>`, `<scratch>`, `<pinned>` and `<ocp8>` are design.md's. Every
suite runs from `<bench>/packages/machinome` as `env -u SOLID_BUILD_DIR
<interpreter> -m pytest -q -rs -p no:cacheprovider`, with
`--junitxml=<scratch>/<name>.xml` for a whole suite, one pytest process or
build at a time, logs under `<scratch>`, never in the bench.

## 1. Evidence baseline

- [x] 1.1 Start `evidence.md`: the base (`git -C <bench> log --oneline -3`, the planning commit one ahead of `a9a93551`, the worktree clean but this change), both environments' versions, and the proposal-phase reproductions of design.md (the hand build and the `strandbeest` copy), not rerun.
- [x] 1.2 The golden scripts on `<pinned>` at the base: `tests/brep_engine_golden.py --check` and `tests/leaf_contract_golden.py --check`; expected exit 0, `7 fixtures, 0 differences` and `7 fixtures, 77 values, 0 differences, 26 expected`. Record.
- [x] 1.3 The lint base: `<bench>/.venv/bin/flake8 --max-line-length=89 machinome/node/sheet_leaf.py tests`; record the count.
- [x] 1.4 The whole core suite on `<pinned>` at the base, before any test or source edit (`<scratch>/base-pinned.xml`); expected `test_profile_documentation.py`'s released-status test the one failure (out of scope).
- [x] 1.5 The fused sheet part at the base (design.md, "Review before the planning commit"): `<scratch>/fusion_build.sh` builds a fresh project whose model is a `FusionNode` of a `Build123dSheetNode` and a `Build123dNode` through the hand build's sequence on `<pinned>`, recording after each build whether the sheet part's `.dxf` is in the build directory. Record.

## 2. Red first

- [x] 2.1 `tests/test_sheet_leaf.py`: a new class running a real `machinome build` in a subprocess (design.md Decision 6) of a one-part sheet project written into a temporary directory, through first build, unchanged build, the source's modification time advanced, unchanged build, the `.dxf` deleted, build; asserting the `.dxf` and its record present after every build, as one comparison of the whole sequence, and the `.stl` and `.brep` not rewritten by the last; its docstring saying that the tests calling `assemble()` hid the bug. Run on `<pinned>` with no source edit. Expected: red, the `.dxf` absent after builds 1 and 3. Record.

## 3. The fix

- [x] 3.1 `machinome/node/sheet_leaf.py`: `kept_artifacts()` returning `(self.dxf_file,)`; the private `_prepare_can_be_skipped` override removed; the class and method docstrings say the cut file is the leaf's kept artifact, kept by a build and in its currency under the B-rep base's rule. No other source file.
- [x] 3.2 The new test green on `<pinned>`; then `tests/test_sheet_leaf.py`, `tests/test_kept_artifact_currency.py`, `tests/test_bent_sheet.py`, `tests/test_leaf_contract_reach.py` green on `<pinned>`. Record counts.

## 4. The proof

- [x] 4.1 The golden checks on `<pinned>` after the fix; every line compared with 1.2, every difference explained.
- [x] 4.2 The hand build (`<scratch>/hand_build.sh`), the fused sheet part (`<scratch>/fusion_build.sh`) and the `strandbeest` copy (`<scratch>/project_build.sh`) repeated on `<pinned>`; record the tables and the hand build's listing. If the fused sheet part's `.dxf` is missing after any build, stop and report rather than widen the fix.
- [x] 4.3 The whole core suite on `<pinned>` after (`<scratch>/after-pinned.xml`), compared test by test with 1.4 (`<scratch>/../junit_compare.py`): the base's outcomes plus the new test passing. Any other difference investigated and reported.
- [x] 4.4 On `<ocp8>`: `tests/test_sheet_leaf.py tests/test_bent_sheet.py tests/test_kept_artifact_currency.py tests/test_kernel_spellings.py` (the new test is in the first). Record counts.
- [x] 4.5 Lint as 1.3 after; equal to the base once line numbers are stripped, or each new line explained.

## 5. Records

- [x] 5.1 `docs/architecture.md`: the sheet leaf's DXF clause (design.md Decision 5).
- [x] 5.2 ADR-053: a note on its status line; ADR-204: its "Neutral" consequence on the flat sheet's DXF gains that this change fixed it.
- [x] 5.3 `HISTORY.rst` and `docs/project/changelog.rst`: one `Unreleased` bullet each, for a user.
- [x] 5.4 The warts entry leaves `workflow/warts.md` for `workflow/archive/keep-the-cut-file-<date>/resolved.md` with what closed it (design.md Decision 5).
- [x] 5.5 Confirm the manual and the shop skill hold no sentence made false (design.md Decision 5); `docs/project/status.rst` untouched. Complete `evidence.md` with every run, exact counts and file names.

## 6. Close

- [x] 6.1 Stop for the orchestrator's review before archiving and before the implementation commit: red and green counts, the whole-suite comparison, golden differences, the build listings, every file changed, every departure from the design. Apply its rulings.
- [x] 6.2 `openspec archive keep-the-cut-file -y`, then `openspec validate --specs --strict`; record both in `evidence.md`, which is then complete.
- [x] 6.3 One implementation commit on the bench (`git rev-parse --show-toplevel` confirmed), two commits ahead of `a9a93551`, the worktree clean; nothing pushed, tagged or opened as a PR.
