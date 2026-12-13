# Keep the cut file: the entry it resolved

The entry below left `../../warts.md` in the change that closed it,
`keep-the-cut-file`, with its text as it stood there and a paragraph saying
what shipped. The archived OpenSpec change
(`openspec/changes/archive/2026-12-13-keep-the-cut-file/`) is the authority
for what it did; its `evidence.md` holds the runs.

## Finding from the framework cycle `bend-a-sheet` (13 December 2026)

Found while designing the bent sheet's flat file, which joins the same
artifact lifecycle as the flat sheet node's cut file; measured on the bench
`machinome/WTs/bent-sheet` at `7a42c0d3`, on the declared kernel (OCP
7.8.1.1, build123d 0.10.0). Reproduced by the orchestrator in the same
scratch project. Recorded, not fixed: the change `bend-a-sheet` leaves the
flat sheet node alone, by the orchestrator's ruling, which is being brought
to the pilot.

- **`machinome build` removes a `Build123dSheetNode`'s DXF after a build
  that publishes a new document.** A one-part project whose model is one
  `Build123dSheetNode` (a 60 × 40 panel with a round hole, 3 mm), built
  eight times with `machinome build` from an empty build directory. "ezdxf"
  marks ezdxf's 13 log lines, written when the DXF is written:

  | build | before it | the log | `.dxf` after |
  |---|---|---|---|
  | 1 | empty build directory | the profile rendered, ezdxf | absent |
  | 2 | nothing changed | rendered, ezdxf, "Published artifacts are already current" | present |
  | 3 | `touch panel.py` | "already current" only | absent |
  | 4 | nothing changed | rendered, ezdxf, "already current" | present |
  | 5 | nothing changed | "already current" only | present |
  | 6 | `touch panel.py` | "already current" only | absent |
  | 7 | nothing changed | rendered, ezdxf, "already current" | present |
  | 8 | `touch panel.py` | "already current" only | absent |

  What writes and what removes, read from the code and these runs: the
  node's preparation writes the DXF whenever it is not current
  (`SheetLeafNode._prepare_can_be_skipped` requires it), in builds 1, 2, 4
  and 7. The builder's check (`Builder._artifacts_are_current`) reads the
  STL, the BREP and the markings and not the DXF, so it reports the model
  current. The builder then republishes the document; when its bytes
  changed, it sweeps every file the document does not reference and no
  node keeps in `kept_artifacts()`, and `SheetLeafNode` keeps nothing, so
  the DXF and its record go (builds 1, 3, 6, 8); when they are equal only
  transient files are swept and the DXF stays (2, 4, 5, 7). A `touch`
  alone changes the document: before and after build 8 it differs in
  `root.mtime` only. So after a build that published a new document the
  cut file is gone, and the next unchanged build writes it again. Nothing
  is claimed beyond this one-part project and these runs. The
  `sheet-parts` scenarios hold for `assemble()`, which its tests call.

  Reproduction: a directory with `pyproject.toml` holding `[tool.machinome]`
  and `model = "panel:Panel"`, and `panel.py` defining
  `Panel(Build123dSheetNode)` with `thickness = 3` and a `profile()`
  returning `Rectangle(60, 40) - Circle(5)`; then `machinome build`
  repeatedly, with `touch panel.py` before builds 3, 6 and 8, listing
  `_build/` after each. The logs and the project are in the change's
  scratch directory, recorded in its `evidence.md`.

  The shape of a fix, not made: `SheetLeafNode.kept_artifacts()` returning
  its `dxf_file`; with the `bend-a-sheet` rule that a B-rep leaf's kept
  artifacts join its currency, the private override of
  `_prepare_can_be_skipped` would then go too. Untriaged.

**What shipped (13 December 2026).** The pilot ordered it fixed on
13 December 2026 ("merge to main, then fix it"), and `keep-the-cut-file`
made the fix this entry names: `SheetLeafNode.kept_artifacts()` returns
`(dxf_file,)`, so a build's sweep keeps the cut file and its record while
the part is in the published tree, and the private override of
`_prepare_can_be_skipped` is gone, the B-rep base's kept-artifact rule
computing the same. Reproduced first on the change's base, by hand and on a
scratch copy of `strandbeest` (its seven cut files gone after its first
build and after a touch), and pinned by a test that runs `machinome build`
in a subprocess (`tests/test_sheet_leaf.py`, `SheetCutFileBuildTest`), red
at the base and green after. One reading of the entry was corrected by the
change's runs: the build reports "already current" when a cut file was
missing because the model's assembly, which runs before that check, has
already written it again, not because the check does not read it; the
check reads it since the fix and finds it current all the same.
