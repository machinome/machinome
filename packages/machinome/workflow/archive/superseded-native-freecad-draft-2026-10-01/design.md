## Context

The originating requirement, source hashes, native inventory and pilot ratification are in `workflow/ongoing/dume-native-freecad.md`. Dum-E has one native `Assembly::AssemblyObject`, nine linked occurrences, grounded `Feet`, eight unsuppressed connections and four revolute coordinates. Only `Joint001` enables angular limits, 0–180 degrees. The FCStd metadata reports FreeCAD `1.1R20260414`; this is not runtime compatibility proof. A native runtime is being provisioned independently, initially official FreeCAD 1.1.4. Record the actual executable, version/build and binary digest used during implementation and validation.

The framework already owns exact rigid leaves, absolute placement operations, scalar `Revolute` coordinates and physical-stop admission under `Time.running()`. `StepAssembly` consumes occurrence placements but does not load this native graph. ADR-079 preserves STEP's one-shot scaffold. ADR-147 and its accepted amendments describe frame-derived placement and joint compilation. ADR-154 demonstrates that a reference handle can resolve to an existing physical endpoint without adding a bank coordinate. ADR-097 requires joint arguments in the moving body's rest frame; ADR-155 preserves external wrapper origin identity.

Source inspection establishes two relevant lifecycle facts. `NodeMeta.__new__` checks relations when the Python class is created, while `resolve_declared_relations` resolves their ends at the end of instance construction after declared children. `Sim` then enumerates the complete tree and requires a rest value for every running joint. Native I/O must precede instance reference resolution and first enumeration, but it need not occur during Python class definition.

## Goals / Non-Goals

**Goals:** load the native assembly through FreeCAD; preserve its full occurrence and connection inventory; expose selected revolute coordinates through the ratified API; carry downstream geometry; preserve native zero, sign and enabled bounds; prove fresh-build invalidation and the real project's limits-only experiment.

**Non-Goals:** closed-loop solving in machinome, Assembly3/A2plus, generalized FreeCAD backends, unsupported joint types, actuator inference, inverse kinematics, dynamics, live editing/synchronization, topology editing, browser FreeCAD, a second viewer motion engine, or a new export schema. No project-local replacement joints or importer-private API may substitute for the empirical test.

## Decisions

### 1. Keep the exact ratified public surface

```python
from machinome.freecad import FreeCADAssemblyNode, FreeCADJoint
from machinome.motion.ports import Time
from machinome.simulation import Driver, Sim

class DumE(FreeCADAssemblyNode):
    freecad_source = "cad/MA_Dum_E_v2_Assembly.FCStd"
    time = Time.running()
    turntable = FreeCADJoint("Joint001")
    turn = Driver(default=0, unit="deg")
    turn.drives(turntable)

sim = Sim(DumE(), dt=0.02)
command = sim.move("turn", to=150, duration=1.0)
sim.run(1.0)
```

Resolve `freecad_source` against the Python module declaring it, retaining that origin under inheritance, rather than process cwd. Select the sole native assembly; ambiguous selection fails because this requirement supplies no assembly-selection API. `FreeCADJoint` accepts only a native internal Name, never a Label, axis, anchor, type, zero offset or range override. Import all connections whether they have an alias or not. The class declaration remains importable without opening CAD or importing FreeCAD.

Use a specialized declaration reference resolving to the original imported child's `ResolvedEnd`/`BoundPort`; the alias is not a `Revolute`, an assembly port or another independently banked coordinate. Class-time checks establish declaration ownership, names and reference shape. Native existence/type, effective coordinate domain and unit checks happen after resolution and before graph compilation. Inheritance must preserve written ownership without leaking per-instance joints into class metadata. Two aliases of one native Name must resolve to one canonical endpoint; duplicate-writer checks must still recognize it. A selector of a fixed joint fails naming its type and the available moving Names.

Alternative rejected: a proxy assembly port wired to each imported joint would duplicate addressing/state and make native limit ownership harder to preserve. Resolving native Names at Python class creation would impose system-runtime side effects on an import and freeze mechanics into shared metadata.

### 2. Resolve authoring semantics in FreeCAD at a lazy native boundary

Use an optional native worker in a FreeCAD-capable process as the initial implementation approach. This confines FreeCAD's interpreter/module and OCCT versions to their runtime and returns a bounded resolved snapshot plus exact geometry files to ordinary machinome Python. Verify the packaged runtime can load its native Assembly Python proxies and linked files headlessly; if native resolution needs a minimal GUI initialization, record and test that requirement without silently falling back to XML or stale shapes. Keep worker invocation narrowly specific to this assembly importer, not a universal CAD-adapter protocol.

Open the source and external linked documents through FreeCAD, establish each link/subelement using native APIs, recompute the documents/assembly and inspect native error states and solver results as appropriate. Native connector Placements and Offsets must be interpreted through the runtime's own joint/reference facilities. Do not scrape the ZIP's XML as the production interpreter. Capture saved placements before resolution and compare resolved placements against them; record any difference and fail on unexplained drift instead of treating recomputation as permission to change the machine.

Return native runtime identity, dependency filenames, occurrence Names/Labels and product identities, grounding, joint Names/Labels/types/endpoints, resolved connector frames, enabled bounds, source-coordinate values and proper placement matrices. Preserve external document identity as well as object Name. Extract only the nine assembly occurrences; unused bodies in the linked source are not members.

Export each resolved rigid product's own-frame exact shape at the worker boundary, initially BREP, checking compatibility with the framework's OCCT reader. An internal STEP transfer of the same own-frame exact geometry is acceptable if BREP versions prove incompatible: the worker's resolved native graph remains the mechanical authority. Geometry export must remove link/world placement exactly once, reject empty/non-solid or improper transformed data, and never fuse fixed-connected occurrences. The exact-leaf/materialization path supplies existing tessellation and consumers. No FreeCAD object leaks into serialized documents or ordinary framework imports.

Alternative rejected: XML-plus-cached-shape import cannot establish successful link/reference recomputation and would bake the research script's assumptions into the product. In-process FreeCAD loading risks interpreter and OCCT ABI conflicts; a worker has setup/startup costs but an independently testable boundary. Deployment may be simplified after the runtime probe if the same behavioral contract is preserved; materially changing the API or semantics returns to the pilot.

### 3. Realize native structure before declared relations resolve

Add the smallest adapter-scoped realization seam after ordinary node source/path setup and before `resolve_declared_relations`. Realize a fresh imported carrying tree and immutable per-instance native joint index there. Normal nodes retain their existing construction order and cost. The adapter's `render()` exposes this stable tree and applies rest placements once through the normal assembly lifecycle.

`FreeCADJoint.resolve(instance)` then validates its selector against the resolved index and returns the physical imported endpoint. The same index backs instance alias reads and diagnostics; it never owns another value. Native-driven metadata must be validated before a relation law receives endpoints or a running program banks them. Verify this sequence with the literal ratified class, inheritance, two instances, missing Names and an invalid initial driver command before expanding tests. If no small lifecycle seam satisfies it, return the contradiction and choice instead of requiring the project to bind private APIs after construction.

Each uncommanded imported revolute has a guarded native-saved default in the usual rest enumeration: bind its resolved coordinate only while unbound, and never overwrite a relation or a running-owned binding. All four revolutes therefore enter the existing running bank with one rest value apiece. Clearing/re-enumerating and a fresh `Sim` recover the source pose through the normal ownership rules. Only selected coordinates related to operating inputs respond to those inputs.

Alternative rejected: creating the structure lazily on first `render()` is too late for constructor relation resolution; manually patching `Sim` after its first enumeration risks a partly compiled graph. Seeding every revolute unconditionally at render time would create second writers and erase admitted motion.

### 4. Compile the grounded native tree to existing kinematics

Validate one grounded, connected, acyclic component graph whose edges are fixed or revolute, all references resolved and unsuppressed. Root it at `Feet` using connectivity, not the flat App::Link list or the order of `Reference1/2`. Refuse loops, disconnected occurrences, competing grounding, unsupported joint objects/types, suppressed connections that break this supported graph and non-rigid placements. An edge traversed opposite its authored endpoint order needs the native sign/frame transformation, not an arbitrary axis flip.

Represent each occurrence by an assembly carrier containing its own exact geometry and its downstream carriers; fixed edges add only rest placement, revolute edges add one ordinary imported `Revolute` with its native enabled range and unit `deg`. Preserve occurrence Names in node identity/reporting despite internal reparenting, and preserve all eight connection records. Qualified tree addresses derive deterministically from native occurrence Names and the carrying hierarchy; labels do not choose or merge them. Generated classes and artifacts must distinguish product/source origins without mutable source contents entering structural identity. Source currency, including mechanics, remains separate from geometry identity.

For a parent and child saved world placement `Pp`, `Pc`, the saved relative placement is `inv(Pp) @ Pc`. It is not automatically the zero-coordinate rest placement. Let `qs` be the native saved revolute value and `M(q)` the correctly signed own-rest-frame rotation about the resolved native line. Derive a rest placement `Z` satisfying `inv(Pp) @ Pc = Z @ M(qs)` and verify this relation through the framework's operation composition. Parent/child connector frames, native offsets and the FreeCAD revolute convention determine `qs`, line and sign; do not read the generic joint `Angle` property as a revolute value. Disabled bounds are absent (`None`), including stored zero/zero. Validate angular units and both one-sided bound combinations before constructing the imported joint.

Prove source zero and positive motion with the native runtime before trusting the mapping. Use multiple turntable poses and one nonzero pose per other revolute, including nonzero saved coordinates and reversed/oblique synthetic frames. The framework's actual world matrices for every occurrence must match native results. The grounded carrier is invariant; every downstream occurrence follows its ancestors; each fixed connection keeps its relative transform.

No kinematics or running solver is added. Imported limits become ordinary joint ranges consumed by the existing physical-stop compiler. Initial commanded defaults and `state=` obey existing numeric range refusal; running commands obey existing inclusive bounds, partial admission and `blocked` status. Driver ranges retain their existing presentation-only meaning.

### 5. Track native source generations and semantic freshness

Track the root FCStd and the complete external-document closure consumed by native resolution alongside the wrapper's ordinary source closure. Use canonical paths and strong file observations, content digests when a changed observation requires re-resolution, and bracket the worker read against the active source generation. A dependency discovered through native links must be admitted and checked before accepting the snapshot. An edit, removal or relink of a contributing document invalidates the cached native snapshot even if tessellation/solid geometry is identical or mtime is restored. Worker/runtime identity and importer recipe also govern resolved-snapshot compatibility.

Cache immutable resolved native data only; instantiate fresh carriers, joint declarations/arguments and bound slots per model. A failed or interrupted resolution publishes no snapshot/artifacts. Recheck dependencies at the producing/publication boundaries; do not let pre-export metadata hide a replacement during native loading. Rebuild a fresh node/simulation after source changes; live reinterpretation of an existing run is outside scope.

Alternative rejected: caching solely by tessellation, shape hash, root FCStd mtime, or the maximum dependency mtime can serve the original 180° mechanics after the native 120° edit. A semantic-only change need not mint new piece geometry, but it must replace the mechanics used by a fresh run.

### 6. Diagnostics and empirical closure

Native failures and bad selectors must include source path, runtime where relevant, object/joint Name, Label where useful, type, occurrence endpoints and actionable cause. Preserve a readable resolved inventory with frames, units, enabled flags/values and unsupported objects in validation records and selector refusals. This cycle does not ratify a separate inspection-command/API spelling; choose an existing diagnostic/report channel or retain the resolved report as evidence without expanding the public API.

Framework fixtures are authored synthetic FCStd assemblies with known licensing, including external links, tilted frames, nonzero saved pose, fixed descendants and limit variants. Mocked worker results can test refusal/invalidations quickly, but native fixture execution and the real Dum-E experiment are required acceptance evidence. Record native/compiled translation error in mm and orientation error in degrees; use acceptance limits of 0.01 mm and 0.001 degree for every occurrence at each compared pose, tighter synthetic tolerances where independently justified. Report maximum errors rather than only pass/fail.

The separate project simulation agent must use the literal public API and pinned upstream source. Create source variants through FreeCAD at a common valid saved pose: 0–180° and 0–120°, differing only in the enabled maximum. Compare own-frame solids and resolved placements within recorded tolerances. With unchanged simulation source, command 150° in one second from zero; require completed/150° for the original and blocked/120° for the variant after rebuild. Test disabled-bound joints and all downstream/fixed poses. Preserve failures, setup effort, manual mappings, refresh timings and a geometry-only STEP control documenting duplicated declarations. Screenshots support numerical evidence.

## Risks / Trade-offs

- [Native runtime/proxy availability and headless loading] → Probe the actual official runtime before importer completion, pin/report it, and give explicit point-of-use installation errors. Optional absence must not break existing models.
- [Saved pose mistaken for mechanical zero or endpoint direction reversed] → Native pose references, oblique/reversed fixtures and nonzero saved-pose tests precede admission claims; generic `Angle` is not trusted.
- [Worker/native OCCT representation differs from framework OCCT] → Test exact own-frame transfer and volumes; use a tested geometry-only transfer representation while preserving the native graph.
- [Alias appears to work but creates another bank slot] → Assert one physical endpoint identity, canonical duplicate-writer refusal and exactly four imported joint coordinates in the Dum-E bank.
- [Dependency edit is invisible to geometry cache] → Exercise limits-only root edits, linked-file replacements and source-generation races; failed resolution cannot reuse old mechanics.
- [Upstream CAD licence ambiguity] → Keep the pinned upstream submodule and recorded discrepancy in the project; use original synthetic framework fixtures and do not copy upstream CAD into framework tests.

## Migration Plan

This is additive and preserves existing model behavior. Commit the ratified planning record alone on `native-freecad-assembly`, based on `8a8a26711bcd7fd33c6daf7f8866d10004574f8c`; apply separately only after planning validation and the primary's review. Run red-first framework and native tests, then the separate real-project simulation and primary adversarial review. Read `write-the-manual` before framework manual edits. Update the studio's public contract in its own repository under its own process; do not stage it here. Promote an ADR and architecture changes only after implementation confirms the boundary. Synchronization/archive and the completed implementation commit follow the framework workflow after all evidence is green; integration and publication require separate pilot authority.

## Open Questions

- Which provisioned FreeCAD executable and minimal initialization reliably resolve the pinned documents? Answer with native execution evidence, not file metadata.
- Does BREP transfer remain compatible across the recorded OCCT versions? Verify before selecting the worker geometry format.
- Do native recomputation, revolute zero/sign and saved placements agree for this exact source? An unexplained mismatch blocks empirical closure.
- Does the scoped realization/reference probe preserve declaration ownership, per-instance isolation and existing law/unit checks? Material contradictions return to the pilot; they do not justify changing the ratified interface.
