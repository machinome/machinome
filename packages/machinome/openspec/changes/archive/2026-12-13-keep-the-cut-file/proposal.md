## Why

`machinome build` does not leave a flat sheet part's cut file in the build
directory after a build that publishes a new document. The baseline spec
`sheet-parts` promises that "each sheet leaf SHALL produce a DXF artifact of
its profile during the build"; after a first build, or after any build that
follows an edit (a `touch` of the source is enough), the `.dxf` of a
`Build123dSheetNode` is gone, and it comes back only on the next unchanged
build. The finding is the last entry of `workflow/warts.md` ("Finding from
the framework cycle `bend-a-sheet`", 13 December 2026), measured on the bench
`machinome/WTs/bent-sheet` at `7a42c0d3` on the declared kernel; it is
reproduced on this change's base, by hand on a one-part project and on a
scratch copy of the catalogue project `strandbeest`, whose seven sheet parts
lose all seven cut files after its first build and after a touch (design.md,
"The bug, reproduced on this base"). The node was born of the project
`metamaquina-rebuild` (ADR-053), whose laser-cut panels are what a cutter is
sent. The tests that pin the promise call `assemble()`, which never
publishes or sweeps, and so never saw it.

The pilot ordered it fixed on 13 December 2026 ("merge to main, then fix
it"). It is a conformance bug in an existing promise, not a new feature.

## What Changes

- A sheet leaf declares its cut file as the one artifact it keeps
  (`kept_artifacts()` returns `(dxf_file,)`), so a build's sweep keeps the
  `.dxf` and its record while the part is in the published tree, as it
  already keeps a bent sheet's flat.
- With that declaration, the B-rep leaf's rule that `bend-a-sheet`
  introduced (a kept artifact joins the leaf's currency, both where the leaf
  is prepared and in the build's "already current" check) covers the cut
  file, so the sheet base's own private override of the preparation check,
  which said the same for the DXF alone, is removed.
- A build that finds the cut file missing while the `.stl` and `.brep` are
  current writes it again without rewriting them, as it did before
  (corrected at implementation: an earlier wording said the build would no
  longer log "already current"; it still does, because the model's
  assembly writes the file before that check; design.md Decision 2).
- Records: the warts entry closed, an `Unreleased` bullet in both
  changelogs, a note on ADR-053 and on ADR-204's consequence that recorded
  the bug.

No public name is added or removed: `dxf_file` stays, `kept_artifacts` is
an existing declared member of the leaf contract. No reserved name on a
node class, no dependency or lock change, no document version change; the
leaf contract stays at version 3.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sheet-parts`: the requirement "A nominal DXF artifact is built beside the
  solid" states that the cut file is in the build directory after every
  successful build of a model holding the part, whether or not the build
  published a new document, and that a build that finds the cut file
  missing or stale writes it again without rewriting a current STL or BREP
  (reworded at the implementation checkpoint; design.md, "Review at the
  implementation checkpoint").

## Impact

- `machinome/node/sheet_leaf.py`: `kept_artifacts()` added (a declared
  member of `LeafNode`), the private `_prepare_can_be_skipped` override
  removed, docstrings.
- No change to `machinome/node/brep_leaf.py` or `machinome/core/builder.py`
  is expected; design.md says why.
- Tests: a new subprocess `machinome build` test of a one-part sheet project;
  the existing sheet, kept-artifact, bent-sheet and reach tests unchanged.
- Production export (`machinome.model`, `machinome.production`), which reads
  `dxf_file`, is unaffected (design.md Decision 3).
- Docs: `docs/project/changelog.rst`, `HISTORY.rst`, ADR-053 and ADR-204
  notes, `docs/architecture.md` one clause; the manual and the shop skill
  hold no sentence this makes false (design.md Decision 5).
- `docs/project/status.rst` is not edited.
