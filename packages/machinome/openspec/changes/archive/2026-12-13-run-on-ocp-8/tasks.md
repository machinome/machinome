`<bench>` is `/home/asa/devel/machinome/machinome/WTs/bent-sheet`; `<pinned>`
is `<bench>/.venv/bin/python` (OCP 7.8.1.1, cadquery 2.7.0, build123d
0.10.0); `<ocp8>` is
`/home/asa/devel/machinome/machinome/WTs/ocp8-local/.venv/bin/python` (OCP
8.0.1.1, cadquery 2.9.0.dev0, build123d 0.14.0), a local environment whose
recipe is not committed. Every suite runs from `<bench>/packages/machinome`
with its interpreter's `bin/` first on `PATH`, `-q -rs -p no:cacheprovider
--junitxml=<scratch>/<name>.xml`, one pytest process at a time, logs under
the scratch directory, never in the bench.

## 1. Evidence baseline

- [x] 1.1 Record the base: `git -C <bench> log --oneline -2` is the planning commit on 403b6854; the worktree clean but this change; start `evidence.md` with it and with both environments' versions (`uv pip list` of `cadquery`, `cadquery-ocp`, `build123d`, `ocp-gordon`, `ocpsvg`, `manifold3d`, `molejo`, `numpy`) and the editable `machinome*` locations of each (every one under `<bench>/packages/`).
- [x] 1.2 Carry into `evidence.md` the proposal-phase runs of design.md (Context, probes 1 to 4): the whole suite on `<pinned>`, and on `<ocp8>` both stopping at collection and with `--continue-on-collection-errors`, at 403b6854, with their junit files and the classification, and the probes. Do not rerun them.
- [x] 1.3 The golden script on `<pinned>` at the base: `env -C <bench>/packages/machinome <pinned> tests/brep_engine_golden.py --check`. Expected: exit 0. Record its output.
- [x] 1.4 The lint base: `env -C <bench>/packages/machinome <bench>/.venv/bin/flake8 --max-line-length=89 ../machinome-engine-brep/machinome ../machinome-node-step/machinome tests | wc -l`; record the count.

## 2. Red first

- [x] 2.1 `tests/test_kernel_spellings.py` (design.md Decision 4): for `machinome/engine/brep.py` of `machinome-engine-brep` and `machinome/node/step.py` of `machinome-node-step`, read through `importlib.util.find_spec(...).origin`, (a) every moved spelling of that module's table is named only between the markers of its block; (b) no `.Get()` is called on a name bound to `Bnd_Box()` in the same function; (c) on the running kernel, each name the block binds is the very object the running OCP spells it by (on OCP 7.8, `TopTools_ListOfShape` and the rest, and `TopoDS.Face_s` and the rest). Run it on `<pinned>`. Expected red: (a) for both modules, naming each line outside a block (there is no block yet); (b) for both modules, naming `bounds`, `face_bounds`, `_boundary` and `_bounding_box`; (c) an error that the module has no block names. Record each.
- [x] 2.2 The real red on `<ocp8>`: `tests/test_brep_engine.py tests/test_step_node.py tests/test_step_assembly.py` on `<ocp8>`; expected collection errors, `ImportError: cannot import name 'TopTools_IndexedDataMapOfShapeListOfShape' from 'OCP.TopTools'` and, once the engine imports, `cannot import name 'TDF_LabelSequence' from 'OCP.TDF'`. Record them (the whole-suite red is 1.2's).

## 3. The blocks

- [x] 3.1 `machinome/engine/brep.py`: the block of design.md Decision 1 after the OCP imports, in place of the `OCP.TopTools` import; every call site of the three collections and four downcasts renamed to the block's names; no other line changed.
- [x] 3.2 `machinome/engine/brep.py`: `bounds`, `face_bounds` and `_boundary` read each box through `_box_limits`, bound in the block (Decision 2: `Bnd_Box.Get` on OCP 7.8, the six getters on OCP 8; first written as the corner reading, replaced after 4.2, evidence.md departure 1).
- [x] 3.3 `machinome/node/step.py`: the label sequence's block of Decision 1 in place of `TDF_LabelSequence` in the `OCP.TDF` import; its three call sites renamed; `_bounding_box` reads through the block's `_box_limits`.
- [x] 3.4 `git -C <bench> diff --stat` names those two files only (and this change's records); `flake8` of the two files adds no line to 1.4's count.
- [x] 3.5 `tests/test_kernel_spellings.py` on `<pinned>` and on `<ocp8>`: green on both.

## 4. The proof on the pinned kernel

- [x] 4.1 The golden script, as 1.3: exit 0, every digest and measurement equal.
- [x] 4.2 By hand on `<pinned>` (a scratch script): for every face of the golden fixtures and of a box, a cylinder, a sphere, a torus and a translated and rotated copy of each, compare `Get()` with `(CornerMin(), CornerMax())` bit for bit (`float.hex`) for: `BRepBndLib.Add_s(face, box, False)` as the engine calls it; `Add_s(face, box, True)` on a meshed face; `AddOptimal_s(shape, box)` per shape; each of those enlarged by a gap; and an open box (`OpenXmax()` and the like) and a whole box (`SetWhole()`). The empty compound's box raises `Standard_ConstructionError` "Bnd_Box is void" both ways. Record the counts per kind.
- [x] 4.3 The box readers' cost on `<pinned>` (design.md Decision 2): a scratch timing script calling `face_bounds`, `bounds` and `_boundary` of `machinome.engine.brep` on one fixture with many faces (at least a few hundred), enough repetitions per sample and enough samples to see past noise, run at the base (`git show 403b6854:<path>` of `brep.py` written under the scratch directory and loaded by path) and after; report medians and spread. If the readers are measurably slower in a way that would show in a build or a contact sweep, switch to the per-kernel reader `_box_limits` in the block (`Get()` on OCP 7.8), rerun 3.5's gate, 4.1, 4.2 and this timing, and record the switch as a departure.
- [x] 4.4 The whole suite on `<pinned>`. Compare its junit file with 1.2's pinned base test by test (a scratch script: node id → outcome). Expected: the base's counts plus the new gate's tests, and no test whose outcome differs. Any difference is investigated and reported, never worked around.

## 5. The proof on OCP 8

- [x] 5.1 The whole suite on `<ocp8>`, in the rebuilt environment only (design.md, "OCP 8, rebuilt"). Compare its junit file test by test with 4.4's (`<scratch>/junit_compare.py`, `<scratch>/junit_classify.py`). Classify every test that does not pass on `<ocp8>` but passes on `<pinned>` by its failure text, under design.md Decision 3: (a) molejo's; (b) another kernel or front-end version's (bytes, digests, counts, an API of cadquery 2.9 or build123d 0.14); (c) this change's: a moved spelling in the engine or the STEP module, or an OCP 8 name either module still misses; (d) the environment's. (c) must be empty; each (a), (b) and (d) is listed with its evidence, and nothing is fixed for it here. Say what became of the 13 base failures design.md infers to be the engine's import.
- [x] 5.2 The golden script on `<ocp8>` with `--check`: record which digests differ; a difference is a (b) finding, not a failure of this change.

## 6. Records

- [x] 6.1 `HISTORY.rst`, under `Unreleased`: the bullet of design.md Decision 6, verbatim.
- [x] 6.2 `docs/project/changelog.rst`, under `Unreleased`: the bullet of Decision 6, verbatim. `tests/test_release_records.py` and `tests/test_docs_structure.py` green on `<pinned>`.
- [x] 6.3 `workflow/ongoing/bent-sheet.md`: in "The changes", item 1 gains "implemented on the bench, not integrated" with this change's name; nothing else in the note changes.

## 7. Validation

- [x] 7.1 `env -C <bench>/packages/machinome openspec validate run-on-ocp-8 --strict`.
- [x] 7.2 `git -C <bench> status --short`: the two modules, the gate, the two changelogs, the plan note and this change's files; no `pyproject.toml`, no `uv.lock`, nothing describing how to install OCP 8.
- [x] 7.3 Stop before archive and before the implementation commit; report to the orchestrator the reds of 2.1 and 2.2, the counts of 4.1, 4.2 and 4.4, the timing of 4.3 (medians and spread, and the reader chosen), 5.1 and 5.2 with the classification, and every departure from the design. Resume only on the orchestrator's message.

## 8. Records closing (after the orchestrator's review)

- [x] 8.1 `openspec archive run-on-ocp-8 -y` from `<bench>/packages/machinome` (the two ADDED requirements synced), then `openspec validate --specs --strict`.
- [x] 8.2 `evidence.md` complete; the implementation commit is the orchestrator's, never amending the planning commit; nothing pushed.
