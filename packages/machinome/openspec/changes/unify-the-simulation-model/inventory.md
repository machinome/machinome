# Inventory of the baseline requirements this change touches

Every requirement of the baseline specs of the four packages that names or
depends on a kind of machine, a time declaration, the step, `move`,
`trigger` or `rate`, the mechanistic program, `Follow`, profile contact,
the loop or timeline, the document versions, the page's `setDriver`,
`run()` or `machine()`, or the app's `usePose`, `usePlay`, `usePlayer` or
`useMachine`. The writers of the spec deltas work from it (task 0.3).

Paths: `packages/<package>/openspec/specs/<capability>/spec.md` on the
worktree `machinome/WTs/unified-model` at framework main `d6814812`.
"Line" is the line of the `### Requirement:` heading.

Fates:

- **kept**: the text stays; listed because it names something this change
  touches and was checked.
- **modified**: the requirement stays; its text changes as the last column
  says.
- **removed**: the behaviour goes; the delta removes it with a reason.
- **replaced**: the behaviour goes and a new requirement states what takes
  its place (the delta removes the old one and adds the new).

"Ruling n" is the proposal's "Ruled on 20 December 2026" list, numbered as
the pilot was given it (14 is the removal of `self.time`); "open n" was the
proposal's "Not ratified: for the pilot" list, since ruled (15 to 17); "known point n" its "Known
and not solved".

## How it was searched

1. Every `spec.md` of the four packages was split into requirements by its
   `### Requirement:` headings: 1,120 in all, 583 in the framework, 183 in
   the viewer, 174 in the movie, 180 in the Studio.
2. Each requirement's whole text, scenarios included, was matched against a
   broad pattern: the kind words, `Time.`, loop, `$t`, timeline, `dt`,
   ticks, ramps, trajectory, `move(`, `trigger`, `rate`, program,
   integration, `Follow`, profile, document versions, every page and app
   word above, `State`, `commits`, instructions, `ScenarioTest`, `sim.at`,
   `sim.every`, `Play`, backlash, controls, speed, transport, player,
   stops, `Bound`. 762 requirements matched. Each match's title and
   matching lines were read and classified by hand; where they did not
   settle it, the requirement was read.
3. A second, narrow pattern of identifiers only (`clocked`,
   `Time.running`, `Time.elapsed`, `Time(loop`, `untimed`, `RUNNING`,
   `running root` and its siblings, `dt`, ticks, `RampProgram`,
   `trajectory`, `sim.move`, `.move(`, `trigger(`, `sim.rate`,
   `` `program` ``, `Follow`, `profile_overlap`, `ConvexProfile`, `$t`,
   `setDriver`, the four hooks, `machine()`, `run()`, `setSpeed`,
   `setTime`, `onDriverChange`, `clockPlaying`, `drawing()`, timeline,
   versions 5 to 14, `Play(`, `ScenarioTest`, `testing_steps`,
   `testing_instant`, `set_keyframe`, `normalized-loop`) was run over every
   requirement not yet in the table. Its hits were read; those that depend
   on this change were added (the `kept` rows and a few `modified`), and
   the rest are listed at the end as checked and not touched.
4. After the pilot removed `self.time` from a model's words (ruling 14), a
   fourth pass looked for `self.time`, `` `time` property `` and `.time` in
   every requirement of the four packages. Five requirements of the
   framework not yet in the table were added (`declarative-nodes` 722,
   `kinematics` 714 and 879, `motion-expression-sharing` 292, `node-model`
   241), and the rows already there were revised to the rulings.
5. After the materials campaign merged into main (`d6814812`, 20 December
   2026) the branch was rebased and the table brought up to it: every
   row's line was found again by its title (63 had moved, none was
   lost), and the 24 requirements the merge added and the 6 it changed
   (1,144 requirements in the four packages,
   against 1,120 at the base) were matched
   against the same words. Twelve were added, eight of the framework and
   four of the viewer: those that name a kind of machine, the running
   law, animation time or the document versions 14 to 16. The one form
   is version 17, materials having taken 15 and 16.
6. The writers of the spec text (six, each reading every requirement of
   its part whole) found 24 requirements the passes above had missed or
   read as untouched, and four rows whose fate the text did not bear:
   two of `joints` and one of `printed-pieces` listed as kept are
   modified, and `kinematics` "Qualified joint assignments affect only
   their addressed owner" is removed, not modified. Their rows say
   "found by the writer of the spec text". One more, of
   `cli-startup-cost`, was found in the review of their work. The
   deltas and this table were then compared row by row by a script:
   every row that is not `kept` has its entry, and no delta holds an
   entry the table does not list.
7. On 21 December 2026 the viewer's three changes left open were
   archived by the pilot's rulings. Two were already in the baselines and
   were moved as they stood. `scripted-camera` was not: its two
   requirements entered `viewer-package` then, one kept and one removed by
   this change, which are the two rows added to the viewer's table (116
   to 118 rows there, 316 to 318 in all).
8. On 21 December 2026 this branch was merged, on the bench `materials`,
   under the Blender surface cycle closed there the same day (the
   archived changes `read-a-blend-parts-surface` and
   `draw-a-coat-and-a-sheen`: a Blender part shows its file's surface, a
   surface may have a coat and a sheen, and the viewer draws them). The 7
   requirements that cycle added and the 7 it changed were matched against
   the same words. Three name the document versions or a kind of machine,
   one of `export` and two of `viewer-package`, and are the three rows
   added, each modified; the entries of the look's own two rows gained
   the coat's clause ("A node's colour publishes its look" of `export`,
   "A look chosen by state follows the standing pose" of
   `viewer-package`), and "The viewer reads only the one document form"
   names the coat and the sheen. Both branches had taken document version
   17 and viewer API 36: the merge has them share the two numbers, a coat
   and a sheen being keys a look of the one form may carry. That is the
   resolution of the agent that made the merge, not a ruling of the
   pilot's. The lines of the other rows were not found again on that
   bench: they are those of this branch's own baselines, and the rows of
   `export` and `viewer-package` below the cycle's additions sit lower
   there.

How sure: the framework's `simulation`, `export`, `couplings` and
`convex-profile-contact` and the viewer's `viewer-package` were read
requirement by requirement. Elsewhere the classification rests on the
matched lines; a requirement that depends on this change without using any
of the words above would be missed. Rows citing "ruling n" follow that
ruling; rows citing "open n" depend on the pilot's answer; the movie's rows
on films of machines positioned from the old timeline follow known
point 3 as the pilot answered it on 21 December 2026 (the films'
companion, its proposal, rulings 1 and 2).

## Totals

| Package | Fate | Count |
| --- | --- | --- |
| machinome | kept | 4 |
| machinome | modified | 106 |
| machinome | removed | 41 |
| machinome | replaced | 22 |
| machinome | **all** | **173** |
| machinome-viewer | kept | 1 |
| machinome-viewer | modified | 61 |
| machinome-viewer | removed | 38 |
| machinome-viewer | replaced | 20 |
| machinome-viewer | **all** | **120** |
| machinome-movie | kept | 1 |
| machinome-movie | modified | 77 |
| machinome-movie | removed | 14 |
| machinome-movie | **all** | **92** |
| machinome-studio | modified | 5 |
| machinome-studio | **all** | **5** |
| **all** | | **390** |

## `machinome`

| Capability | Requirement | Line | Fate | What changes |
| --- | --- | --- | --- | --- |
| `build-viewer-artifacts` | Complete builds publish a viewer snapshot | 7 | modified | the `animation` object goes and the version is 17 (ruling 9) |
| `build-viewer-artifacts` | New documents carry the Machinome format identity | 193 | modified | found by the writer of the spec text: a 0.6 document is refused by its version, not kept readable (ruling 9) |
| `cli` | Snapshot command | 430 | modified | `--time` is elapsed seconds, the machine run from rest to it (ruling 10); running-root clauses go |
| `cli` | Snapshot time under a declared time base | 646 | removed | no time base, no timeline; `--time` is elapsed seconds on every machine (ruling 10) |
| `cli` | Export command | 790 | modified | found by the writer of the spec text: `--fps` and `--frames` are refused (ruling 10) |
| `cli` | Viewer command | 831 | modified | reports the one document version it reads |
| `cli-startup-cost` | The test framework is imported by the paths that run tests | 120 | modified | found in review: "every name exported today stays importable" yields to the refusals of the removed names |
| `cli-startup-cost` | The running engine costs nothing to a model that declares no running time | 300 | replaced | the one engine is imported when a `Sim` is constructed; nothing else changes the import cost |
| `convex-profile-contact` | A contact profile consists only of authored finite convex polygons | 9 | removed | capability removed |
| `convex-profile-contact` | A placed-profile predicate decides pointwise contact | 29 | removed | capability removed |
| `convex-profile-contact` | A symbolic profile contact is a bounded-size expression operation | 57 | removed | capability removed |
| `convex-profile-contact` | Repeated pointwise contacts do not repeat successful preparation without bound | 69 | removed | capability removed |
| `convex-profile-contact` | Reused large placed profiles avoid exhaustive disjoint-pair scans | 89 | removed | capability removed |
| `couplings` | Existing-joint mate aliases obey physical endpoint identity | 18 | modified | found by the writer of the spec text: the handles over a law that reads its own coordinate cover `rate=` and `Play` only |
| `couplings` | A relation is stated by `drives` in a class body | 52 | modified | `drives` gains `rate=`; the clock as a source goes; a chain composes through a part a `rate=` relation moves |
| `couplings` | Relations are solved from the bound side, at the end of the owning simulate phase | 409 | modified | "running simulation" as a binder goes |
| `couplings` | Three refusals keep a wrong drive network from becoming a pose | 722 | modified | "the running simulation" as a named binder goes |
| `couplings` | A relation may name several coordinates at each end | 1247 | modified | `Time.running()` clauses go |
| `couplings` | A grouped source commits states at an event | 1421 | modified | the `Time` clauses go; events on any machine |
| `couplings` | A play law states retained clearance contact | 1643 | modified | `Play` on the one engine |
| `couplings` | A running clock is a read-only source of drives | 1669 | removed | `time.drives` goes; motors are `rate=` |
| `couplings` | Terminal retained follower | 1723 | removed | `Follow` dropped |
| `couplings` | An explicit two-envelope retained Follow relation | 1731 | removed | `Follow` dropped |
| `couplings` | Follow requires matched physical bounds | 1743 | removed | `Follow` dropped |
| `declarative-nodes` | An internal render that returns nothing | 722 | modified | its scenario's render reads `self.time`; it reads a driver (ruling 14) |
| `export` | Manifest contract | 80 | modified | one form, version 17; `loop`, `version: 5`, `program`, the `animation` object and `$t` go (ruling 9) |
| `export` | Embeddable widget behavior | 391 | modified | `?t=` is elapsed seconds, the machine run from rest to it; `?autoplay=` is refused (ruling 10) |
| `export` | A shared subexpression is published once | 451 | modified | the clock's free name `time` in place of `$t`, only in a motor's position (rulings 9, 14) |
| `export` | Binding names cannot collide with anything the consumer resolves | 556 | modified | the same, for binding names |
| `export` | What a binding name means to a consumer | 582 | modified | a time-dependent expression is one that reads the clock's name, which only a motor's position does (ruling 14) |
| `export` | Publication preserves sharing from motion construction | 629 | modified | found by the writer of the spec text: no version ladder and no "schema-4-capable viewer" |
| `export` | A running root's document publishes the compiled program | 683 | removed | no `program` block |
| `export` | The published edges say what each one reads, gives and computes | 983 | removed | no program edges |
| `export` | A committed bank poses the geometry | 1092 | replaced | the one bank (drivers, states, `time`, memory) poses the geometry |
| `export` | A running document's clock is a published name | 1184 | replaced | every document's clock is the free name `time` |
| `export` | The two runtimes share a conformance corpus | 1215 | removed | the running corpus goes; one corpus |
| `export` | A running document publishes the controls its parts carry | 1376 | replaced | every document publishes its controls |
| `export` | A clocked root's document publishes its compiled machine | 1576 | replaced | every machine publishes the `machine` block |
| `export` | A clocked document publishes its states beside its drivers | 1775 | modified | `machine` block, new version |
| `export` | A published commit says what it reads, writes and fires on | 1817 | modified | `machine` block, new version |
| `export` | A published bound says where a clocked request stops | 1927 | modified | a bound says where signals halt |
| `export` | A clocked document's clock and animation variable | 2017 | replaced | the clock always present, always `time`; no animation variable |
| `export` | The two runtimes share a clocked conformance corpus | 2066 | replaced | one corpus with signal, run, restore and reset steps |
| `export` | A play edge is explicit in a version 9 running document | 2237 | replaced | plays in the `machine` block |
| `export` | The running corpus covers play semantics | 2257 | removed | the running corpus goes |
| `export` | A time-driven program publishes its independent drives | 2265 | replaced | rates in the `machine` block |
| `export` | The producer corpus pins retained time-drive behavior | 2344 | removed | the time-drive corpus goes |
| `export` | A selected placement is complete and ordered | 2382 | modified | control spans published without a program |
| `export` | A running profile contact publishes compact immutable data behind a version gate | 2406 | removed | profile contact dropped |
| `export` | Follow has an explicit versioned running edge | 2426 | removed | `Follow` dropped |
| `export` | State-selected node colors carry an explicit format gate | 2448 | modified | the version 14 gate folds into the new version |
| `export` | A document that publishes a conditional declares version 15 | 2489 | modified | the conditional is part of the one form, version 17; the ladder and "each execution kind" go (ruling 9) |
| `export` | The engines' corpora exercise the conditional | 2540 | modified | the running corpus goes with the mechanistic program; the machine's corpus keeps its conditional bound |
| `export` | A document that publishes a look declares version 16 | 2556 | modified | the look is part of the one form, version 17; the ladder and "each execution kind" go (ruling 9) |
| `export` | A document that publishes a coat or a sheen declares version 17 | 2818 | modified | entered the baseline with the Blender surface cycle, merged with this branch on the bench `materials` (item 8); a coat and a sheen are keys a look of the one form may carry, version 17; the gate read off the content, the ladder and "each execution kind" go; renamed "A look with a coat or a sheen publishes its keys" |
| `export` | A one-layer export cuts the tree | 2682 | modified | "running document" wording; the cut keeps every control's joint |
| `export` | A one-layer export keeps the whole machine's behaviour | 2743 | modified | the whole machine's behaviour is the `machine` block |
| `export` | A one-layer document names its layer | 2785 | modified | new version |
| `joints` | Binding a joint places the body | 30 | modified | found by the writer of the spec text: a scenario bound a joint from an expression in the animation time; it reads a driver |
| `joints` | Joint arguments resolve against the instance at realization | 344 | modified | one engine's bound reads; RUNNING/CLOCKED/untimed scopes collapse |
| `joints` | A declared range refuses a binding outside it | 522 | modified | a range the engine can follow is a stop (halts signals); one it cannot follow is judged where a run ends and at each `sim.every` instant (ruling 13); the per-kind rules go |
| `joints` | A joint takes part in a relation | 685 | kept | the same |
| `joints` | A free joint places a floating body by a fixed composition | 1161 | modified | found by the writer of the spec text: a scenario bound a joint from an expression in the animation time; it reads a driver |
| `joints` | An author-bound joint is cleared with its motion | 1605 | modified | no run owns a coordinate |
| `joints` | Installed constraints narrow but never replace joint travel | 1808 | modified | one rule for installed constraints, not untimed and clocked |
| `kinematics` | World-pose mesh composition | 79 | kept | the same |
| `kinematics` | Declared time base | 126 | removed | no time base is declared; every machine has the clock, which no model reads (ruling 14) |
| `kinematics` | Normalized animation time | 334 | replaced | the `time` property and the `$t` timeline go (rulings 9, 14); `set_keyframe(t)` runs the machine from rest to `t` elapsed seconds (ruling 10); `set_state(time=t)` runs from the stated start to `t` and `clear_keyframe()` returns the tree to rest (ruling 17) |
| `kinematics` | Degree-convention dual-mode math | 408 | modified | no `$t`: the symbolic mode reads drivers, and the clock only in a motor's position (rulings 9, 14) |
| `kinematics` | The parity corpus covers every symbolic function | 603 | modified | the parity corpus binds no `$t` (ruling 9) |
| `kinematics` | Animator-tagged idempotent renders | 714 | modified | its scenario rotates a wheel by `self.time * 360`; a driver instead (ruling 14) |
| `kinematics` | Render at rest, simulate per instant | 738 | modified | no animation time: `simulate()` reads drivers, states and ports, symbolic when nothing is bound (ruling 14) |
| `kinematics` | Reading a driver in render is deprecated, not refused | 879 | modified | `self.time` leaves the reads that are deprecated: reading it is refused (ruling 14) |
| `kinematics` | Multi-driver state binding | 904 | modified | `Time.running()` joint-coordinate binding, `time` as a bound entry and the `$t` fallback go (rulings 9, 14) |
| `kinematics` | Qualified joint assignments affect only their addressed owner | 1147 | removed | found by the writer of the spec text: the whole requirement is `set_state` binding joint coordinates under a running root; `set_state` names inputs (ruling 17) |
| `kinematics` | A conditional chooses one of two values, and only the chosen one counts | 1231 | modified | one engine in place of "running and event-driven"; the running law scenario becomes a relation of the one machine |
| `kinematics` | The parity corpus pins the conditional | 1359 | modified | no conditional over animation time (ruling 14); over a driver stays |
| `mates` | A moving mate's range reads the assembly that declares it | 1439 | modified | a mate's Bound halts signals on the one engine |
| `motion-expression-sharing` | All normal consumers preserve bounded expression handling | 51 | modified | found by the writer of the spec text: animation time reaching a flexible port becomes the position of a part a motor moves; the writer's reading, to be confirmed in the build |
| `motion-expression-sharing` | Rebinding an expression path uses current piece values | 195 | removed | running searched-stop path replay |
| `motion-expression-sharing` | Running Bound reads demand their actual motion paths | 249 | removed | running Bound read demand |
| `motion-expression-sharing` | A symbolic value is the framework's own type | 292 | modified | no symbolic animation time; its scenarios on unbound `self.time` read a driver in symbolic mode (ruling 14) |
| `native-freecad-assembly` | Native assembly declaration and selected coordinate reference | 12 | modified | its ratified example uses `Time.running()`, `dt` and `sim.move`; becomes `Sim`, `signal`, `run` |
| `native-freecad-assembly` | Native coordinate conventions and enabled bounds are preserved | 126 | modified | found by the writer of the spec text: no "running bank" or "running-owned binding" |
| `native-freecad-assembly` | Imported limits govern ordinary running admission | 157 | modified | imported limits halt signals on the one engine |
| `native-freecad-assembly` | Native parity and originating-project evidence establish acceptance | 218 | modified | "running models" in its acceptance evidence |
| `native-freecad-assembly` | The FreeCAD node package and its documented public contract | 239 | modified | found by the writer of the spec text: no "running commands" |
| `node-model` | Animation-time access restrictions | 241 | modified | `time` is refused on every node, the `AssemblyNode` included (ruling 14) |
| `openscad-node` | Solid2Node is machinome.node.solid2 over the package | 111 | modified | no symbolic animation time; the clock only in a motor's position (rulings 9, 14) |
| `openscad-node` | The package writes the SCAD text of a presentation, byte for byte | 157 | modified | what the SCAD text writes for a motor's position: OpenSCAD's own `$t` is 0..1 (rulings 9, 14; design "Open Questions", item 4) |
| `ports` | A reused-joint mate handle shares the child slot | 10 | modified | "before a running simulation owns it" goes |
| `ports` | The motion package holds what moves | 325 | modified | the three `Time` bases and `RunBinder` leave the motion package; `Time` remains only as the refusal |
| `ports` | Ports and the time base are not node exports | 455 | modified | the time base is no longer an export; `time` on a node only refuses (ruling 14) |
| `ports` | A run-owned coordinate has one binder, the run | 498 | removed | no run owns a coordinate |
| `printed-pieces` | Printed piece identity is content-derived | 23 | modified | found by the writer of the spec text: it said "animated by `$t`" |
| `printed-pieces` | The inventory is additive to the published document | 128 | modified | found by the writer of the spec text: its scenario expected the `animation` object (ruling 9) |
| `simulation` | Existing-joint attachments retain dial operating history | 13 | modified | keeps the original bank id and the control selecting the original joint; the retained self-targeting dial law and its history go |
| `simulation` | An absolute move preserves its stated terminal coordinate | 42 | replaced | a signal `to=` lands exactly on its once-converted native target; `move(to=, duration=)` and ticks go |
| `simulation` | Driver declarations separate from simulation state | 70 | modified | mutable state lives in the one engine's bank; "running simulation" and "trajectory" wording goes |
| `simulation` | Programs advance driver state deterministically | 106 | removed | `RampProgram`, ramps over ticks: no step |
| `simulation` | Instructions carry design-unit targets | 128 | modified | an instruction is a named signal over its duration in machine seconds; a named signal takes no `to=`, `by=` or `duration=` (ruling 7); several drivers are several signals together; names shared with inputs |
| `simulation` | Fixed-dt stepping loop with deferred actions | 296 | replaced | `Sim(model)` takes no step; `run(seconds)`, `every`, `at` at exact instants on every machine; `sim.at(t).signal(...)` (ruling 6) |
| `simulation` | Scenario testing | 450 | modified | `ScenarioTest` with no `dt`; `sim.signal` in place of `trigger` |
| `simulation` | Qualified tree-wide driver enumeration | 468 | modified | an input and an instruction of one name refused; "clocked bank" wording goes |
| `simulation` | A driver states a relation to a coordinate | 503 | modified | `drives` gains `rate=`; "stepped simulation" wording goes |
| `simulation` | A running root's simulation owns every driver and joint coordinate | 564 | removed | no simulation owns joint coordinates |
| `simulation` | Qualified bank delivery is scoped to each coordinate's owner | 743 | removed | no joint coordinate is banked |
| `simulation` | A continuous law is integrated over a tick and increments propagate | 811 | removed | nothing is integrated |
| `simulation` | A relation's law is compiled to an expression over coordinate ids | 917 | removed | the running program's compile goes; the one engine's compile is in the new requirement |
| `simulation` | A jump is located inside the tick and subtracted | 1089 | removed | no jump is subtracted |
| `simulation` | A law that can only jump is refused as arithmetic | 1238 | removed | a law made of jumps is evaluated, never integrated |
| `simulation` | Commands have one owner per input and report their outcome | 1274 | replaced | one signal per input, replaced by a newer one; outcome in the `Run`'s `signals`: `admitted` since the signal was sent, in the input's units, and the four `status` words (rulings 3, 4) |
| `simulation` | Snapshot, restore and reset act on the run's bank | 1476 | replaced | snapshot, restore and reset of the one bank, `time` and the engine's memory included, the memory not listed in `sim.state` (ruling 8); restore ends signals |
| `simulation` | Recording is explicit and bounded under a running root | 1528 | modified | `record=` rings `commits` and `stops` stay; `trajectory` and `crossings` go |
| `simulation` | A declared range is a physical stop located inside the tick | 1593 | replaced | a range halts the signals its level reads; the clock goes on |
| `simulation` | Profile contact is a numeric term in an existing running Bound | 1957 | removed | profile contact dropped (pilot, 20 Dec 2026) |
| `simulation` | A range bound may read other coordinates | 1981 | modified | `Bound(reads=)` on the one engine; `profile_overlap` and running wording go |
| `simulation` | A control says which part a person presses or turns | 2057 | modified | controls on every machine; `per_unit` read from the position formula at rest; `Button` sends a named signal |
| `simulation` | A law may read the coordinate it drives | 2329 | removed | a position law may not read its own driven coordinate; restated with a `State` |
| `simulation` | A selection decides which sources a law reads | 2590 | removed | selection cycles go; restated with a `State` |
| `simulation` | A kink is a cut, and a piecewise-affine quantity is solved | 2959 | modified | kinks cut on a run's pieces; tick wording goes |
| `simulation` | Only what moves along a tick's path is evaluated | 3064 | replaced | only what moves along a run's path is examined; pinned by the cost requirement |
| `simulation` | A state is a value the machine writes | 3140 | modified | `State` on every machine; refusals tied to `Time` and controls go |
| `simulation` | A committing relation writes states at an event | 3268 | modified | an event lands in the one moving name it reads, else the clock; sources may include a rate part |
| `simulation` | A clocked simulation solves a request path event by event | 3381 | replaced | a run solves its path event by event with any number of signals; the two corrections; `move` refused |
| `simulation` | A bound stops a clocked request on its path | 3735 | replaced | a bound halts the signals it reads, never the clock |
| `simulation` | A clocked discipline costs a stateless model nothing | 4055 | replaced | a machine with no events does no solving: one pose per scheduled instant |
| `simulation` | An elapsed clocked root banks its clock | 4077 | replaced | every machine banks its clock, read as `sim.time` and never by the model (ruling 14) |
| `simulation` | A running play law collects and releases a retained coordinate | 4249 | replaced | `Play` carried by the held value captured at signal instants |
| `simulation` | A play source path is proved before it runs | 4269 | modified | the play source rule checked at construction of the one engine |
| `simulation` | Stops through play chains locate the originating request | 4289 | modified | a stop through a play chain halts the originating signal |
| `simulation` | Declared time drives retain motion across operating history | 4309 | replaced | motors are `rate=` |
| `simulation` | Ancestor constraints stop the existing mechanical coordinates | 4459 | modified | ancestor constraints are bounds of the one engine |
| `simulation` | Composed constraints preserve publication and replay identity | 4514 | modified | identity and replay on the one engine; running Curta diagnostic wording goes |
| `simulation` | Moving engagement thresholds preserve valid running motion | 4552 | removed | running relative-crossing admission goes |
| `simulation` | Source-timed execution is declared in exports and snapshots | 4590 | removed | source-timed running execution goes |
| `simulation` | A selected control follows a supported joint override | 4622 | kept | reads the same; controls now exist on every machine |
| `simulation` | Preserved inherited controls follow a compatible replaced child | 4645 | modified | publication through the one document, not the program |
| `simulation` | An unchanged standing constraint subgraph is not rebound on every running tick | 4671 | removed | running tick cache |
| `simulation` | A path may reuse its immediately preceding successful identical bind | 4700 | removed | running tick cache |
| `simulation` | Certified swept two-envelope following | 4724 | removed | `Follow` dropped (pilot, 20 Dec 2026) |
| `simulation` | Matched Bounds stop incompatible Follow envelopes | 4742 | removed | `Follow` dropped |
| `simulation` | Equivalent Follow Bound prefix probes may reuse a successful propagation | 4762 | removed | `Follow` dropped |
| `simulation` | Equivalent running law folds share only successful tick-local structure | 4784 | removed | running tick-local cache |
| `simulation` | A running law's non-finite evaluation refuses its tick | 4800 | modified | a non-finite law refuses the run, not the tick |
| `simulation` | Mate mechanical contracts retain existing execution and publication | 4824 | modified | one engine; running, clocked and untimed scopes collapse into one |
| `simulation` | A clocked simulation publishes its machine's identity | 4851 | modified | `sim.identity` on every machine |
| `simulation` | A conditional in a planned law or bound selects by its condition | 4935 | modified | the running law, the tick and the `Follow` envelope go; a relation and a bound of the one machine keep the conditional and its refusal |
| `sphinx-embedding` | Directive arguments and validation | 23 | modified | `:t:` is elapsed seconds; `:autoplay:` is refused (ruling 10); the version it reads |
| `sphinx-embedding` | Iframe rendering | 68 | modified | found by the writer of the spec text: `:autoplay: no` no longer maps to `autoplay=0` (ruling 10) |
| `state-color` | A model chooses a colour with when | 45 | modified | the document of version 14 it compares with becomes the one form |
| `test-framework` | Test runner lifecycle | 57 | modified | no running simulation posing a node between tests; an instant is reached by a run from rest (ruling 10) |
| `test-framework` | Explicit whole-solid connectivity assertion | 1179 | modified | no `$t` (ruling 9) |
| `test-framework` | Animation-instant decorators | 1377 | modified | the instant is elapsed seconds, the machine built at rest and run to it with the signals on by default; `@testing_steps` requires `end=` (ruling 10) |
| `test-framework` | Run-level comparison engine | 2177 | kept | `ScenarioTest` under pytest is unchanged |
| `test-framework` | A failing method reports its first failing instant, by name | 2383 | modified | instants in elapsed seconds (ruling 10) |
| `units` | A label is published and printed as its text | 263 | modified | labels published in the `machine` block; program and clocked wording goes |
| `units` | A string and the label of the same text are indistinguishable | 289 | modified | posed, running and clocked roots become one |
| `user-documentation` | Profile contact is documented as a current-source, pointwise capability | 6 | removed | profile contact dropped |
| `user-documentation` | Release-current narrative framing | 32 | modified | `$t`, `self.time`, posed, stepped and timeline framing |
| `user-documentation` | The public motion surface is documented | 61 | modified | the public motion surface is the one model |
| `user-documentation` | Viewer and embedding claims are accurate | 116 | modified | `$t` and controls claims |
| `user-documentation` | The examples page sends readers to machinome.org | 166 | modified | no longer "a posed, a running and a clocked machine" |
| `user-documentation` | The declarative authoring surface is documented | 316 | modified | found by the writer of the spec text: the manual no longer teaches importing and reading the time base |
| `user-documentation` | One tutorial machine carries the learning path | 497 | modified | the tutorial machine runs on signals |
| `user-documentation` | The browser viewer is documented in the manual | 1074 | modified | the viewer's pages name no kind |
| `user-documentation` | Giving a model its own app is documented as a how-to | 1484 | modified | the app's hooks on every machine |
| `user-documentation` | The conditional is documented with its limit | 1755 | modified | the format a conditional needs is the one form, version 17 |
| `viewer-distribution` | An installed framework reports its viewer | 8 | modified | the document versions reported |
| `viewer-seam` | Each viewer declares what it offers | 188 | modified | the document version a viewer offers |
| `web-snapshot` | A snapshot can be rendered with a transparent background | 7 | modified | found by the writer of the spec text: "animation time" becomes the instant |
| `web-snapshot` | The framework stages and the viewer photographs | 193 | modified | found by the writer of the spec text: "animation time" becomes the instant |
| `web-snapshot` | A document the installed viewer cannot read is refused before the browser starts | 220 | modified | one document version; versions 5 and 8 scenarios go |

## `machinome-viewer`

| Capability | Requirement | Line | Fate | What changes |
| --- | --- | --- | --- | --- |
| `constant-block-motion-reuse` | Repeated certified constant blocks retain exact motion | 9 | removed | running engine |
| `constant-block-motion-reuse` | Reuse cannot hide an error or event | 25 | removed | running engine |
| `constant-block-motion-reuse` | Reuse belongs to one running engine | 37 | removed | running engine |
| `development-server` | The development page renders through the viewer package | 170 | modified | no animation controls; a republished `machine` identity, not a program |
| `finite-convex-profile-contact` | A serialized finite convex profile is validated before running | 9 | removed | profile contact dropped |
| `finite-convex-profile-contact` | A pointwise rigid profile call returns inclusive contact | 25 | removed | profile contact dropped |
| `finite-convex-profile-contact` | Profile contact composes with existing numeric running bounds | 49 | removed | profile contact dropped |
| `finite-convex-profile-contact` | Repeated profile work preserves observable evaluation | 61 | removed | profile contact dropped |
| `follow-prefix-replay-cache` | Identical certified Follow prefix work may be reused within one stretch | 9 | removed | `Follow` dropped |
| `incremental-path-piece-evaluation` | Rebinding a followed quantity does no unchanged work | 9 | removed | running engine |
| `inspector-layout` | The inspector does not repeat its navigator in machine chrome | 173 | modified | machine chrome names no kind |
| `kink-probe-throughput` | Deterministic kink probes preserve the running outcome | 9 | removed | running engine |
| `layers` | A model's app shows a layer and the viewer adds no control | 172 | modified | an app shows a layer on every machine |
| `layers` | The layers capability has an explicit reader capability | 202 | modified | found by the writer of the spec text: it kept "reading document versions 1 to 14" |
| `layers` | The panels of a one-layer document list the whole machine's inputs | 253 | modified | the panels list inputs and instructions of one machine model |
| `layers` | The exported layer has an explicit reader capability | 270 | modified | found by the writer of the spec text: it kept "reading document versions 1 to 14" and fixed a stale API number |
| `minimal-path-input-retention` | A followed path retains only its named inputs | 9 | removed | running engine |
| `model-app` | A model's own app takes the place of the automatic panel | 6 | modified | one app surface on every machine |
| `model-app` | An app operates the machine through the mount's handle | 80 | modified | an app operates the machine through `machine()` |
| `model-app` | An app that cannot be shown is refused in its place | 123 | modified | `usePose` refusal goes; `usePose`, `usePlay` refused by name |
| `model-app` | The app capability has an explicit reader capability | 247 | modified | reader capability of the new version |
| `model-app` | An app reads and shows the layers on any model | 261 | modified | layers on every machine, no kind |
| `model-app` | An app reads a posed model's drivers | 308 | replaced | `useMachine` reads every machine; `usePose` goes |
| `model-app` | An app plays a posed model's instructions | 345 | modified | `usePlayer` plays named signals on every machine; `usePlay` goes |
| `running-target-endpoint` | An unobstructed absolute running request lands at its exact native target | 9 | replaced | a signal `to=` lands exactly |
| `running-target-endpoint` | Absolute targets remain exact through snapshot replay | 33 | replaced | the same through snapshot and restore |
| `running-two-envelope-follow` | A retained follower moves only when either authored envelope pushes it | 6 | removed | `Follow` dropped |
| `running-two-envelope-follow` | Incompatible envelopes stop the source before penetration | 28 | removed | `Follow` dropped |
| `running-two-envelope-follow` | Unsupported Follow paths are refused, never approximated | 44 | removed | `Follow` dropped |
| `snapshot-capture` | A staged document is photographed with a transparent background | 18 | modified | one document version; the clock's name |
| `snapshot-capture` | A photograph carries no full-screen control | 146 | modified | no timeline |
| `snapshot-capture` | Eligible stills are captured without a continuing viewer frame loop | 159 | modified | stills of the one model, no running program |
| `standing-bound-bind-cache` | A repeated constraint bound may reuse exact standing values | 9 | removed | running engine |
| `user-documentation` | Makers have a viewer manual | 9 | modified | the maker's manual names no kind |
| `user-documentation` | Hosts have a complete public interface reference | 64 | modified | the host reference: `machine()`, signals |
| `user-documentation` | The manual states profile contact as part of the release | 100 | removed | profile contact dropped |
| `user-documentation` | The manual states full-screen viewing | 135 | modified | full screen without timeline or transport |
| `user-documentation` | The manual states a model's app | 260 | modified | `useMachine` without `drawing` |
| `user-documentation` | The manual states the app's hooks for every kind of model | 315 | replaced | the hooks for every machine |
| `viewer-distribution` | A play-capable distribution advertises its capability | 307 | removed | play capability folds into the new version |
| `viewer-distribution` | Installed viewer support includes retained time drives | 323 | removed | time drives go |
| `viewer-distribution` | Installed viewer support identifies source-timed running | 348 | removed | source-timed running goes |
| `viewer-distribution` | Installed viewer support identifies two-envelope Follow | 370 | removed | `Follow` dropped |
| `viewer-distribution` | Installed viewer support identifies film annotations | 386 | modified | found by the writer of the spec text: it fixed the document versions at 1 to 13 |
| `viewer-package` | A host updates only what changed | 48 | modified | "animation clock" becomes the machine's clock |
| `viewer-package` | One loader reads either published document | 143 | replaced | the loader reads only the new form; older versions refused by name |
| `viewer-package` | The host chooses how animation is presented | 333 | replaced | no timeline and no play; the speed is a positive timescale and `setSpeed(0)` is refused naming `machine().stop()` (ruling 1); `?autoplay=` goes (ruling 10); the mount options `animation`, `autoplay` and `time` are refused at mount naming what to write, and the speed ladder stays on the panel of every machine (the viewer's companion, rulings of 21 December 2026) |
| `viewer-package` | The viewer declares its API version | 501 | modified | API version rises; Clocked/Run names go |
| `viewer-package` | A host reads and drives the document's drivers | 647 | replaced | `setDriver`, `driver`, `onDriverChange` go; `machine().signal`; a whole-number input glides through fractions (ruling 19); a signal no run will list has its promise answered `cancelled` when it is replaced (task 3.16) |
| `viewer-package` | A host triggers declared instructions | 693 | replaced | the viewer's `trigger` goes; `machine().signal(name)` |
| `viewer-package` | Client evaluation matches producer numerics | 748 | modified | `$t` and program numerics |
| `viewer-package` | A maker drives the focused layer's drivers and instructions on screen | 887 | modified | the panel sends signals |
| `viewer-package` | The host chooses how driver controls are presented | 1029 | modified | driver controls are signal controls |
| `viewer-package` | A maker drives a running machine by requesting movement | 1108 | replaced | no running panel; the nudge and the jog stay on every input as signals at the pace the model's own instruction states, and `run: {nudge, jog}` is refused at mount (the viewer's companion, 21 December 2026) |
| `viewer-package` | A maker runs, steps and resets the machine | 1186 | removed | no run, step, transport or readout of elapsed time, and nothing on the panel stops time; reset and the speed ladder stay on the panel of every machine (the viewer's companion, 21 December 2026) |
| `viewer-package` | A request reports its outcome where it was made | 1230 | modified | every signal's promise answers a list, one `{input, status, admitted}` per input it moved (rulings 4, 5) |
| `viewer-package` | The viewer evaluates flexible geometry per frame | 1269 | modified | flexible geometry reads the clock's name |
| `viewer-package` | A repeated subexpression is evaluated once per pass | 1436 | modified | `$t` |
| `viewer-package` | Expression cache pressure does not change a machine | 1507 | modified | wording |
| `viewer-package` | A named binding is resolved where it is used | 1649 | modified | `$t` in bindings |
| `viewer-package` | Dependence flows through a binding | 1718 | modified | `$t` and timeline in dependence |
| `viewer-package` | A bindings table the viewer cannot resolve is refused by name | 1778 | modified | `$t` |
| `viewer-package` | The viewer executes a document's published program | 1844 | removed | no program |
| `viewer-package` | The step reproduces the producer's own integration | 1944 | removed | no integration |
| `viewer-package` | A program the viewer cannot execute is refused by name | 2229 | replaced | an old document refused by name |
| `viewer-package` | A committed bank poses the geometry | 2397 | modified | the one bank poses the geometry |
| `viewer-package` | The two runtimes agree on a conformance corpus | 2440 | removed | the running corpus goes |
| `viewer-package` | A maker presses and turns the part itself | 2594 | modified | controls on every machine send signals; the slider by the pilot's idea |
| `viewer-package` | A host reads the controls a document's parts carry | 2720 | modified | controls of every machine |
| `viewer-package` | A controls table the viewer cannot resolve is refused by name | 2764 | modified | controls of every machine |
| `viewer-package` | A declared bound may read other coordinates | 2882 | modified | bounds read on the one runtime |
| `viewer-package` | The viewer draws the markings a part carries | 2942 | modified | found by the writer of the spec text: "animation instant" and a scenario "below the running version" |
| `viewer-package` | A markings list the viewer cannot read is refused by name | 3008 | modified | found by the writer of the spec text: it said "inexecutable program" |
| `viewer-package` | The worker executes a law that reads the coordinate it drives | 3055 | removed | no self-reading law |
| `viewer-package` | The worker orders a block per piece | 3260 | removed | no blocks |
| `viewer-package` | Only what moves along a step's path is walked | 3447 | removed | running step path |
| `viewer-package` | A piecewise-affine quantity is cut at its own kinks | 3551 | modified | kinks cut on the one runtime's pieces |
| `viewer-package` | The viewer executes a clocked machine's requests | 3692 | replaced | the runtime runs signals through time; a run is refused only for a row of one relation's events with no time passing between them, never for its length (ruling 20); a replaced signal is listed once and no more than one is kept per input (task 3.16) |
| `viewer-package` | A request may advance a clocked machine's clock | 3840 | replaced | time advances every frame; `machine().run(seconds)` on a stopped machine answers the run's record at once and is refused naming `machine().stop()` while time runs; a machine stopped as soon as it is loaded stands at rest at time zero (the viewer's companion, 21 December 2026) |
| `viewer-package` | A declared stop stops a clocked request on its path | 3930 | replaced | a stop halts signals, named by the coordinate's path of linked names (task 3.14); a range on a part a motor turns is not published and halts no signal (ruling 18); a bound's surfaces are capped only on a piece with no duration (ruling 20) |
| `viewer-package` | A clocked machine the viewer cannot execute is refused by name | 4038 | modified | refusals of the one runtime |
| `viewer-package` | The two runtimes agree on the clocked corpus | 4114 | replaced | the one corpus; its coverage census requires a run refused for a row of events with no time passing between them (ruling 20) |
| `viewer-package` | A maker operates a clocked machine on screen | 4207 | replaced | the panel signals the machine; a nudge and a jog on every input at the pace the model's own instruction states, in machine time; the speed ladder on every machine; no play, step or readout of elapsed time (the viewer's companion, 21 December 2026) |
| `viewer-package` | A maker runs an elapsed clocked machine on screen | 4557 | removed | no clock transport, no step and no readout of elapsed time; the speed ladder stays (the viewer's companion, 21 December 2026) |
| `viewer-package` | The viewer plays a clocked instruction as one drawn transition | 4630 | removed | no drawn transitions |
| `viewer-package` | On-screen machine controls leave the machine visible | 4849 | modified | on-screen controls without transport |
| `viewer-package` | The loader accepts current and legacy product formats | 4899 | modified | found by the writer of the spec text: a 0.6 document is refused by its version (ruling 9) |
| `viewer-package` | The running engine executes published play edges | 4922 | replaced | plays on the one runtime |
| `viewer-package` | A malformed play program is refused before execution | 4944 | modified | a malformed play refused by the one runtime |
| `viewer-package` | Stops replay a play chain from its original input | 4960 | modified | stops through a play chain halt the originating signal |
| `viewer-package` | The producer corpus pins play parity | 4976 | replaced | the one corpus |
| `viewer-package` | A maker operates an autonomously powered running machine | 4988 | replaced | a machine powered by a motor (`rate=`); a rate switch is refused only for a row of changes with no time passing between them (ruling 20) |
| `viewer-package` | An autonomous mechanical stop does not stop elapsed time | 5008 | replaced | a stop never stops time: the halt rule |
| `viewer-package` | Time-drive compatibility is checked before execution | 5034 | removed | time drives go |
| `viewer-package` | Producer time-drive parity includes browser acceptance | 5059 | removed | time drives go |
| `viewer-package` | Moving contacts preserve valid running requests | 5075 | removed | running moving contacts |
| `viewer-package` | Source-timed running programs are compatible by declaration | 5107 | removed | source-timed running goes |
| `viewer-package` | Curta source timing is pinned by producer evidence | 5133 | removed | Curta source timing on the running engine |
| `viewer-package` | A traced constraint search does not repeatedly resolve standing bound work | 5165 | removed | running constraint search |
| `viewer-package` | Version-12 Follow programs are accepted by content | 5189 | removed | `Follow` dropped |
| `viewer-package` | A profile-capable document is version-gated and mount-isolated | 5205 | removed | profile contact dropped |
| `viewer-package` | A non-finite running law evaluation refuses its request | 5225 | modified | a non-finite law refuses the run |
| `viewer-package` | A maker watches the model full screen | 5254 | modified | full screen without timeline or transport |
| `viewer-package` | A host reads where any part stands on screen | 5354 | modified | found by the writer of the spec text: a scenario relied on `setTime` |
| `viewer-package` | An on-demand viewer poses and draws a clocked machine | 5627 | modified | `machine().run(seconds)` on a stopped on-demand machine |
| `viewer-package` | Clocked final rendered transforms are admitted atomically | 5697 | modified | renamed; atomic transforms of the one runtime |
| `viewer-package` | Model-selected colors follow the standing pose | 5744 | modified | found by the writer of the spec text: it named the version 14 colour choice |
| `viewer-package` | Color admission preserves standing appearance | 5768 | modified | wording |
| `viewer-package` | Conditional color has an explicit reader capability | 5791 | modified | the version 14 gate folds into the new version |
| `viewer-package` | A pose evaluates a large document's formulas in one flat pass | 5810 | modified | flat pass over the one document |
| `viewer-package` | A continuous viewer draws a frame only when its picture has changed | 5932 | modified | time advances every frame; a frame at rest draws nothing |
| `viewer-package` | A page is told when a clocked machine's bank or drawing changes | 6073 | modified | `onMachineChange` without drawing; skips frames where only `time` moved |
| `viewer-package` | A conditional is read and only its chosen side counts | 6168 | modified | read in the one form; the version 15 gate, "each execution kind" and the running law go |
| `viewer-package` | A part is drawn in its published look | 6220 | modified | the scenario drawing an existing version 14 build goes: such a build is refused by name (ruling 9) |
| `viewer-package` | A look chosen by state follows the standing pose | 6277 | modified | no "from version 16 on": the one form carries it |
| `viewer-package` | A document of version 16 is read | 6294 | replaced | the viewer reads only the one form, version 17, and refuses every older version by name (ruling 9) |
| `viewer-package` | Scripted viewpoints preserve the machine | 6324 | kept | entered the baseline on 21 December 2026 with the archiving of `scripted-camera`; `setView` names no kind and changes no time |
| `viewer-package` | Offline posed capture can avoid idle rendering | 6340 | removed | entered the baseline the same way; it speaks of a posed model and of the host changing time, and refuses a machine with instructions on demand; "An on-demand viewer poses and draws a machine" covers every machine |
| `viewer-package` | A part with a coat or a sheen is drawn on three.js's physical material | 6326 | modified | entered the baseline with the Blender surface cycle (item 8); its scenario of an unchanged picture drew documents of versions 14 and 16, which the viewer no longer opens, and now draws one of the one form |
| `viewer-package` | A document of version 17 is read | 6378 | modified | entered the baseline the same way; the sets of keys a coat and a sheen come in stay; the version list, the refusal below 17 and the execution kinds go; renamed "A look's coat and sheen are read whole" |

## `machinome-movie`

| Capability | Requirement | Line | Fate | What changes |
| --- | --- | --- | --- | --- |
| `camera-up-and-field-of-view` | A camera move can change field of view and up | 7 | modified | a view's `move` between cameras, no format 0.3 (ruling 3 of 21 December) |
| `camera-up-and-field-of-view` | Constant up and field of view render exactly as before | 26 | removed | the YAML episodes' promise; every film needs the take's API (ruling 3 of 21 December) |
| `camera-up-and-field-of-view` | Impossible or unsupported camera moves are refused | 37 | modified | the up along the view and the viewer's report; the episode's checks and API 28 go (ruling 3 of 21 December) |
| `declarative-movie` | A movie evaluates to one deterministic document | 33 | modified | a take recorded with signals and runs |
| `declarative-movie` | Mistakes are refused by name before speech | 122 | modified | its scenario's camera of another take, which named a loop (the films' companion, ruling 1 of 21 December) |
| `declarative-movie` | A clocked machine is filmed through a declared take | 295 | modified | a take of any machine, the one form; `Trigger` becomes a named signal; `Loop` refused (ruling 1 of 21 December) |
| `declarative-movie` | Evaluation records a take through the framework's simulation | 356 | modified | evaluation sends signals and runs time; no `model.timeMode`, no `take.kind` (ruling 2 of 21 December) |
| `educational-video-production` | The author can inspect and edit one screenplay | 14 | modified | a film is a Python movie and its document; a YAML episode refused (ruling 3 of 21 December) |
| `educational-video-production` | Invalid production inputs are refused before capture | 46 | modified | the export's loop length is no longer checked; the take against its export (ruling 1 of 21 December) |
| `educational-video-production` | Presentation follows the authored model state | 61 | modified | the machine as its take records it (ruling 1 of 21 December) |
| `educational-video-production` | Narration is generated and reusable | 82 | modified | one take per chapter; no episode's takes (ruling 3 of 21 December) |
| `educational-video-production` | Captions and teaching cues follow the lesson | 109 | modified | its scenario on *Cut and Advance* (ruling 3 of 21 December) |
| `educational-video-production` | An author can inspect a local rehearsal | 123 | modified | its scenario names a film, not an episode (ruling 3 of 21 December) |
| `educational-video-production` | The film carries no progress indicator | 172 | modified | no paper sets, no episode scenario (ruling 3 of 21 December) |
| `educational-video-production` | The model's revision is the one its export records | 330 | modified | a movie alone; the YAML scenario goes (ruling 3 of 21 December) |
| `keyframe-easing` | One named easing vocabulary | 7 | modified | a movie's eased values; its refusal in the movie's words (ruling 3 of 21 December) |
| `keyframe-easing` | A camera move eases as its key says | 27 | modified | a view's `move` takes `ease` (ruling 3 of 21 December) |
| `keyframe-easing` | A mechanism can start gently or settle into a beat | 52 | modified | a shot's model keys take `ease` (ruling 3 of 21 December) |
| `keyframe-easing` | Eased frames are reproducible | 79 | modified | the resolved document, not the episode (ruling 3 of 21 December) |
| `keyframe-easing` | Format 0.4, and older episodes unchanged | 89 | removed | the YAML format (ruling 3 of 21 December) |
| `live-preview` | `live` loads a film as `check` does and serves it at one loopback address | 6 | modified | a movie document; a YAML episode refused as `check` refuses it (ruling 3 of 21 December) |
| `live-preview` | The outline of the film | 52 | modified | one take, `takes.take`, with no `kind` (rulings 1 and 2 of 21 December) |
| `live-preview` | The take document of a film on a clocked take | 89 | modified | the take document of every film; no 404 for a loop |
| `live-preview` | A change to a film's inputs reloads it, and a refused change keeps the last accepted film | 200 | modified | no `production.yaml` watched (ruling 3 of 21 December) |
| `live-preview` | The player shows a film or a take, by the address | 323 | modified | one take surface, `#take/take` (ruling 1 of 21 December) |
| `live-preview` | The take surface poses a take on the viewer alone | 414 | modified | the take surface stops time; no loop surface |
| `movie-document` | A movie document is a source the tool produces from | 13 | modified | a document that writes `model.timeMode` refused before its schema, `normalized-loop` naming `Take`, any other as older; a YAML episode refused naming `Take` (rulings 1 and 2 of 21 December) |
| `movie-document` | A chapter's narration is one take | 62 | modified | an export's `program` block refused; the loop's refusals gone, an older document's `model.timeMode` refused first (rulings 1 and 2 of 21 December) |
| `movie-document` | A YAML episode loads into the same resolved shape | 415 | removed | the YAML form is removed (ruling 3 of 21 December) |
| `movie-document` | `check` measures a document's set layouts | 455 | modified | no YAML episode exception (ruling 3 of 21 December) |
| `movie-document` | A clocked take is recorded in the document | 518 | modified | banks hold `time`; three fields read from `signals`; no `model.timeMode`, no `take.kind`, `take` required (ruling 2 of 21 December) |
| `movie-document` | Both runtimes replay a take and hold its banks to the record | 589 | modified | found by the writer of the spec text: banks hold `time`, so the replay advances the clock by each step's duration |
| `movie-document` | The commands film a clocked take, and refuse a running machine | 614 | modified | an export's `program` block refused; no loop to refuse on a `machine` block, the loop being refused at load (rulings 1 and 2 of 21 December) |
| `movie-document` | A view on a take is posed by the bank of its take time | 639 | modified | banks with `time`; every view, no loop time |
| `movie-document` | Preview and render hold the viewer to the take | 694 | modified | the check uses `machine().run(seconds)` |
| `movie-document` | `check` reports a continuation that crosses a mark | 720 | modified | no loop document to except (ruling 1 of 21 December) |
| `movie-document` | `check` reports the measured text of each shot | 795 | modified | "clocked fixture" wording |
| `narrated-source-scenes` | Source on screen is authentic | 14 | modified | a movie's `source` element alone (ruling 3 of 21 December) |
| `narrated-source-scenes` | Typing is reproducible and timed | 38 | modified | `type` actions alone, no typing cues of an episode (ruling 3 of 21 December) |
| `narrated-source-scenes` | A short scene is a complete review artifact | 96 | modified | short films, not episodes (ruling 3 of 21 December) |
| `part-annotations` | An arrow or label follows its target | 7 | modified | mark actions on a view alone; no safe-area units or paper sets (ruling 3 of 21 December) |
| `part-annotations` | Annotated frames are reproducible | 46 | modified | the resolved document, not the episode (ruling 3 of 21 December) |
| `part-annotations` | Invalid annotations are refused before rendering | 56 | modified | a movie's mark actions alone (ruling 3 of 21 December) |
| `part-annotations` | Older episodes and older viewers are handled explicitly | 89 | removed | the YAML formats; API 28 superseded by the take's API (ruling 3 of 21 December) |
| `part-annotations` | A ring singles out a part without words | 120 | modified | a `ring` action alone (ruling 3 of 21 December) |
| `part-annotations` | A callout is an arrow with words | 148 | modified | an action `callout` refused, not a YAML kind (ruling 3 of 21 December) |
| `part-annotations` | Marks arrive and leave on the campaign's curves | 158 | modified | entrances and exits of mark actions, not 0.4 annotations (ruling 3 of 21 December) |
| `part-annotations` | Marks with entrances are reproducible | 196 | modified | the resolved document, not the episode (ruling 3 of 21 December) |
| `part-annotations` | Invalid rings and entrances are refused | 228 | modified | a movie's actions alone, with the short-cue exception (ruling 3 of 21 December) |
| `part-annotations` | Older episodes and plain 0.4 marks are unchanged | 280 | removed | the YAML formats (ruling 3 of 21 December) |
| `part-highlighting` | A named part stands out while the rest is kept, dimmed or ghosted | 7 | modified | `highlight` actions alone (ruling 3 of 21 December) |
| `part-highlighting` | Hidden layers keep their meaning | 39 | modified | a view's `hide` alone (ruling 3 of 21 December) |
| `part-highlighting` | Highlighted frames are reproducible | 53 | modified | the resolved document, not the episode (ruling 3 of 21 December) |
| `part-highlighting` | Invalid highlights and older viewers are refused | 65 | modified | no format 0.3; the take's API, not 28 (ruling 3 of 21 December) |
| `part-highlighting` | Preview lays out each highlight for a reviewer | 86 | modified | the double's scenario on a movie, its images named by the cue's place (ruling 3 of 21 December) |
| `react-stage` | The tool ships two sets for movies, three for episodes, and four elements | 99 | modified | renamed "The tool ships two sets and four elements"; the paper sets go, their kinds freed (ruling 3 of 21 December) |
| `react-stage` | One stage bundle per movie, typed from the document and rebuilt by content | 193 | modified | no runtime-alone bundle for an episode (ruling 3 of 21 December) |
| `react-stage` | A view on a take is posed by restoring its bank | 328 | modified | banks with `time`; `machine()` on every machine; no view on a loop |
| `shot-level-incremental-rendering` | Unchanged shots reuse verified frames | 7 | modified | the movie alone; its scenario on a movie (ruling 3 of 21 December) |
| `shot-level-incremental-rendering` | Global timing and joins determine cache identity | 27 | modified | shot-local times as the document writes them, not YAML (ruling 3 of 21 December) |
| `shot-transitions` | A shot can come in from the one before it | 11 | modified | a movie document's joins, not format 0.4 (ruling 3 of 21 December) |
| `shot-transitions` | The film can fade in and fade out | 43 | modified | a set's chrome, not the paper masthead (ruling 3 of 21 December) |
| `shot-transitions` | Transitions leave the screenplay's timing alone | 67 | modified | the chrome of any set; "only its own frames" moved here (ruling 3 of 21 December) |
| `shot-transitions` | Transition frames are reproducible | 107 | modified | the resolved document, not the episode (ruling 3 of 21 December) |
| `shot-transitions` | Preview proves each transition in pixels | 118 | modified | a set's chrome, not a paper set (ruling 3 of 21 December) |
| `shot-transitions` | Invalid transitions are refused before rendering | 142 | modified | the movie's rules: a join no longer than its own shot, the take's length (ruling 3 of 21 December) |
| `shot-transitions` | Older episodes are unchanged | 170 | removed | the YAML formats (ruling 3 of 21 December) |
| `source-only-shots` | A code shot may show source without a competing model view | 7 | removed | the YAML `layout: source-only` and its set (ruling 3 of 21 December) |
| `source-only-shots` | The opt-in leaves all default layouts unchanged | 21 | removed | the paper sets of an episode (ruling 3 of 21 December) |
| `source-only-shots` | A source-only declaration cannot hide an incompatible cue | 40 | removed | the YAML layout's refusals (ruling 3 of 21 December) |
| `source-only-shots` | Source-only pictures remain visible, fitted and reproducible | 59 | removed | the `source-only` set's proofs (ruling 3 of 21 December) |
| `source-only-shots` | Each side of a join keeps its own shot layout | 94 | removed | joins of a `source-only` shot (ruling 3 of 21 December) |
| `stills-and-clips` | Show a named still or clip in a shot | 10 | modified | `picture` elements alone, no `area` or `production.yaml` (ruling 3 of 21 December) |
| `stills-and-clips` | Pixels are never enlarged beyond the author's allowance | 68 | modified | the slot's measured box alone (ruling 3 of 21 December) |
| `stills-and-clips` | The model beneath a picture keeps its timeline | 121 | modified | model time is take time; the refusal of marks or highlights overlapping a picture, the YAML form's only, goes (ruling 3 of 21 December) |
| `stills-and-clips` | Picture frames are reproducible | 177 | modified | the resolved document, not the episode (ruling 3 of 21 December) |
| `stills-and-clips` | Format 0.4 only; older episodes unchanged | 211 | removed | the YAML format (ruling 3 of 21 December) |
| `take-transport` | A machine transport poses a bank on the viewer's machine | 6 | modified | `machine()` on every machine |
| `take-transport` | A take transport seeks a clocked take by the frame's own rule | 42 | modified | seeks a take of any machine |
| `take-transport` | A posed loop is the trivial take | 81 | removed | no film has a loop (ruling 1 of 21 December) |
| `take-transport` | A clock drives a transport by a timer or by the narration | 93 | kept | the film's own clocks |
| `test-suite` | The viewer layer proves the fixture take | 361 | modified | the viewer layer replays steps with `machine().run(seconds)` |
| `text-animation` | An overlay's words appear as the narration speaks them | 9 | modified | renamed "A title's words appear as the narration speaks them"; the phrase word for word (ruling 3 of 21 December) |
| `text-animation` | Spoken timing is refused when the words cannot be matched | 46 | modified | a title's reveal in its chapter, not an overlay (ruling 3 of 21 December) |
| `text-animation` | Words can appear at an even pace | 72 | modified | a title's `show`, not an overlay (ruling 3 of 21 December) |
| `text-animation` | Measured timing never buys speech | 86 | modified | the chapter's take; movies, not episodes (ruling 3 of 21 December) |
| `text-animation` | A title with a line beneath it, fading in and out over the model | 110 | modified | a `title` element alone (ruling 3 of 21 December) |
| `text-animation` | Source words light up as the narrator says them | 147 | modified | a source panel's tokens alone (ruling 3 of 21 December) |
| `text-animation` | Animated text is reproducible and proven in preview | 196 | modified | the resolved document, not the episode (ruling 3 of 21 December) |
| `text-animation` | Older episodes are handled explicitly | 211 | removed | the YAML formats (ruling 3 of 21 December) |
| `visual-review-packs` | Render records resolved review events | 8 | modified | no episode field; two titles' identical reveals (ruling 3 of 21 December) |
| `visual-review-packs` | Review uses only the attested encoded film | 76 | modified | recomputed from no movie, not episode (ruling 3 of 21 December) |

## `machinome-studio`

| Capability | Requirement | Line | Fate | What changes |
| --- | --- | --- | --- | --- |
| `functional-model-inspection` | The shop floor presents the complete static viewer experience | 214 | modified | no `$t` autoplay or timeline toggle (rulings 9, 10) |
| `functional-model-inspection` | The build snapshot carries browser animation metadata | 272 | modified | no `$t` animation metadata (ruling 9) |
| `shop-browser-workspace` | Workspace-area changes preserve live context | 118 | modified | found by the writer of the spec text: the "timeline state" was the mounted viewer's, which goes |
| `shop-browser-workspace` | Workspace-area changes preserve Agents context | 142 | modified | found by the writer of the spec text: the "timeline state" was the mounted viewer's, which goes |
| `shop-runtime-profile` | Machining guidance requires proven transmission and measured contracts | 267 | modified | found by the writer of the spec text: "over the animation cycle" becomes a whole cycle of the machine's motion |

## Checked and not touched

Matched by the narrow pattern and read, the word meaning something else:
the framework's `flexible-parts` 208 and `test-framework` 2112
("trajectory" of a mesh working set or a placement cache) and
`user-documentation` 1024 ("follow a link"); the viewer's
`user-documentation` 112 (a record of the 0.7.0 release); the movie's
`live-preview` 445 (ticks of the film's ruler) and the film's own
timeline in `shot-transitions` 196 and `test-suite` 9. Four more were on
this list for the same reason (`narrated-source-scenes` 38,
`shot-level-incremental-rendering` 27, `stills-and-clips` 10,
`visual-review-packs` 76) and are rows of the movie's table since the
YAML form's removal (the films' companion, ruling 3 of 21 December 2026),
each for what it says of an episode.

Of the broad pattern's matches, the Studio's requirements on agents,
sessions and backends ("stop", "request", "control", "instruction",
"transport") and the framework's build, vet, leaf and CLI requirements
("kind" of a finding or a leaf, "loop" of a watch loop, "program" as a
process) were read by title and matched lines and are not touched. The
Studio's `shop-runtime-profile` 213 speaks of physical backlash in a
machinist's drawing, not of `Play`.
