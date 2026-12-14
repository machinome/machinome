`<bench>` is `/home/asa/devel/machinome/machinome/WTs/bend-a-tube`;
`<pinned>` is `<bench>/.venv/bin/python` (build123d 0.10.0, cadquery-ocp
7.8.1.1.post1, cadquery 2.7.0, ezdxf 1.4.4). Every suite runs from
`<bench>/packages/machinome` with `<bench>/.venv/bin` first on `PATH`,
`-q -rs -p no:cacheprovider --junitxml=<log>/<name>.xml`, one pytest process
at a time; `<log>` is a directory outside the bench, never in it.

## 1. Evidence baseline

- [ ] 1.1 Record the base: `git -C <bench> log --oneline -2` is the planning commit on `8baedf91`, the worktree clean; start `evidence.md` with it, the environment's versions (`build123d`, `cadquery-ocp`, `cadquery`, `ezdxf`) and design.md's proposal-phase measurements (the need, the hoop, the further measurements, the catalogue count for `adjust`), not rerun.
- [ ] 1.2 The golden scripts at the base: `tests/brep_engine_golden.py --check` and `tests/leaf_contract_golden.py --check`; expected exit 0 each. Record.
- [ ] 1.3 The lint base: `<bench>/.venv/bin/flake8 --max-line-length=89` of `../machinome-node-build123d/machinome`, `machinome/node/supported.py` and `tests`; record the count.
- [ ] 1.4 The whole core suite at the base (`<log>/base.xml`); record its counts and every failing test by name.

## 2. Red first

- [ ] 2.1 The manual's project `docs/howto/bent_tube/` (`pyproject.toml` with a `[tool.machinome]` model; `hoop.py`, the stand hoop of design.md "The composter's hoop", its centreline drawn past the feet by `r_t tan 22.5°`, its `adjust()` cutting the feet horizontal and boring the two legs; `spreader.py`, a straight tube of 28 × 2 stock 1278 mm long), every name imported from its place and every value a named module constant, describing machines by kind and naming no project.
- [ ] 2.2 The fixture project `tests/bent_tube_project/` (`pyproject.toml`; the test-only shapes of design.md Decision 9: the two out-of-plane pairs, the planar S, a 180° bend, the number rule's values, and each refused render, centreline and `adjust()`).
- [ ] 2.3 `tests/test_bent_tube.py`, the tests of design.md Decision 9, building both projects. Run on `<pinned>`; expected red: `ImportError: cannot import name 'Build123dBentTubeNode'` (or `RoundTube`) for every test that names them. Record.
- [ ] 2.4 The three roster tests, `tests/test_supported_node_types.py` (`NODE_TYPES`), `tests/test_leaf_addresses.py` (`LEAF_MODULES`) and `tests/test_node_root_exports_nothing.py` (the table's classes that were never the root's names), each gain `Build123dBentTubeNode` and `RoundTube` in the `build123d` row and nothing else; `tests/test_kernel_extras.py`'s `build123d` description gains `Build123dBentTubeNode`. Run on `<pinned>`; expected red against the unchanged table and description. Record, and say in `evidence.md` what changed in each and why it is the roster moving.

## 3. The node (design.md Decisions 1 to 7)

- [ ] 3.1 `machinome/node/supported.py`: `Build123dBentTubeNode` and `RoundTube` in the `build123d` row; the roster tests of 2.4 green.
- [ ] 3.2 `packages/machinome-node-build123d/machinome/node/build123d.py`: the module docstring names the fourth class and `RoundTube`; the `require_extra` description names `Build123dBentTubeNode`; `RoundTube(centreline, *, outside_diameter, wall)` with read-only attributes, importing nothing; `Build123dBentTubeNode(BrepLeafNode)` with no `namespace`, its docstring (what `render()` returns, `adjust()`, the bend file, the refusals, no project or workspace named), and `render()` raising `NotImplementedError` saying what to return. 2.4's extras test green.
- [ ] 3.3 The development (Decision 3): the `RoundTube`, size and centreline checks with the wordings verbatim, the tangency tolerance of 1 × 10⁻⁶ rad, the sweep and its one-valid-solid check, `adjust()` read with `getattr` and its result admitted and counted as Decision 4 states; kept per instance with its render result; `validate`, `shape_from_rendered`, `materialize` and `kept_artifacts` as Decisions 3 and 7 state. Every helper private; build123d imported inside functions only.
- [ ] 3.4 The bend table and file (Decisions 5 and 6): straights summed, each arc a bend, the bend plane from the tangent and the direction to the centre, the rotation right-handed about the feed in (−180, 180], the cut length the centreline's length; the lines, the number rule (the bent sheet flat's `_note_number` with `_ANGLE_PLACES` and `_LENGTH_PLACES`), ASCII with line feeds; published through `publish_artifact` to `<basepath>.bend.txt`.
- [ ] 3.5 2.3 green on `<pinned>`; `tests/test_bent_sheet.py`, `tests/test_leaf_contract_reach.py`, `tests/test_node_root.py`, `tests/test_node_root_exports_nothing.py`, `tests/test_sheet_leaf.py`, `tests/test_kernel_extras.py` and `tests/test_build123d_adapter.py` green.
- [ ] 3.6 `flake8` adds no line to 1.3's count.

## 4. The proof on the declared kernel

- [ ] 4.1 The golden scripts of 1.2: exit 0, no difference.
- [ ] 4.2 The whole core suite on `<pinned>`, compared test by test with 1.4: the base's outcomes plus the new tests, all passing. Any other difference is investigated and reported, never worked around.
- [ ] 4.3 `tests/test_bent_tube.py` and `tests/test_bent_sheet.py` on `<ocp8>` (`/home/asa/devel/machinome/machinome/WTs/ocp8-bend-a-tube/.venv/bin/python`, build123d 0.14.0 on OCP 8.0.1.1, this bench's packages editable; local, never modified): green, the hoop's bend file the same bytes as on `<pinned>`. Record the versions and the counts.
- [ ] 4.4 By hand: `machinome build` of a copy of `docs/howto/bent_tube/` outside the bench; list the build directory after the build, after a second unchanged build, after `touch` of `hoop.py` and a build, and after removing the bend file and building again; record the listings and the hoop's and the spreader's bend files as written.

## 5. Manual, skill and records (design.md Decision 10)

- [ ] 5.1 `docs/howto/tube-parts.rst`, "Bend a part from tube", `.. needs:: build123d`, in Decision 10's order, the two modules of `docs/howto/bent_tube/` by `.. literalinclude::`; `docs/index.rst` lists it after `howto/sheet-parts`. `docs/howto/backends.rst`: the row and "four classes". `docs/reference/api.rst`: the two autoclasses. `docs/_ext/manual_extras.toml`: the `build123d` line. `docs/project/status.rst` is not edited.
- [ ] 5.2 `docs/project/changelog.rst` and `HISTORY.rst`, `Unreleased`: one bullet each.
- [ ] 5.3 `packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md`: the import line, the node kinds row, the bullet, the instance surface and the build directory lines.
- [ ] 5.4 The docs build `python -m sphinx -b html -n -W --keep-going docs <log>/html` on `<pinned>`; `tests/test_docs_structure.py`, `tests/test_release_records.py`, `tests/test_manual_extras.py` and the studio package's tests of the skill (`packages/machinome-studio/tests/test_runtime_profiles.py` and the contract tests that read it) on `<pinned>`: green but what 1.4 found red. Read the new page in the built HTML once as a reader.

## 6. Validation and the implementation checkpoint

- [ ] 6.1 `env -C <bench>/packages/machinome openspec validate bend-a-tube --strict`.
- [ ] 6.2 `git -C <bench> status --short`: the files of tasks 2, 3 and 5 and this change's; no `pyproject.toml` of a package, no `uv.lock`.
- [ ] 6.3 Stop before the validation in the originating project, the ADR, the archive and the implementation commit; report to the orchestrator the reds of 2.3 and 2.4, 4.1, 4.2, 4.3 and 4.4 with exact counts, every name added to the public surface, the two bend files, and every departure from the design. Resume only on the orchestrator's message.

## 7. Validation in the originating project

- [ ] 7.1 The composter's stand hoop and its straight tubes (axle, rear spreader, rotor centre tube, thrust spacers, crush sleeves, as its §4, §7 and §8 give them and its §11 dimensions them) are built against this bench by a separate agent the orchestrator launches; the hoop's bend file and the measurements against §11 are its evidence. Fold that agent's evidence, with what it found the node could not say, into `evidence.md` before the implementation commit; a finding that needs a change outside this design goes to the orchestrator, not into this change.

## 8. The ADR and the architecture

- [ ] 8.1 An ADR under `docs/adrs/NODE/` with the next free number (design.md Decision 10's content, the rejected recogniser included), indexed in `docs/adrs/README.md`; `docs/architecture.md`'s paragraph on parts from stock names the bent tube and the ADR.

## 9. Records closing (after the orchestrator's review)

- [ ] 9.1 `openspec archive bend-a-tube -y` from `<bench>/packages/machinome`, then `openspec validate --specs --strict`.
- [ ] 9.2 `evidence.md` complete; the implementation commit is the orchestrator's instruction, never amending the planning commit; nothing pushed.
