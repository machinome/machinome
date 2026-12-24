# Architecture Decision Records

This directory is solid-node-viewer's decision log. Each ADR records one
architectural decision — its context, the options weighed, and its
consequences — as a delta against the architecture that existed before it.
The behavioural contracts live in [`openspec/specs/`](../../openspec/specs/).

## Provenance

The viewer was designed and built inside the solid-node framework, and its
decisions were recorded in the framework's log under the framework's
numbering. When the viewer became this package (see
`openspec/changes/archive/2026-09-05-found-standalone-viewer-package/`), the
viewer-owned records were relocated here **unchanged**, keeping their
original numbers so a citation such as "ADR-035" means the same thing in
both repositories. Consequences:

- The numbers below are not contiguous and do not start at 001; a new ADR
  in this repository continues from the highest number here.
- Code paths inside these records are the framework's at the time of the
  decision (`solid_node/viewers/widget/…`); today the same files live under
  `solid_node_viewer/`.
- Links into records that stayed with the framework — the build pipeline,
  the FastAPI stack, the shared document schema — point at solid-node's
  repository. The decision that split the two packages is itself recorded in
  solid-node's log, beside the `optional-viewer-package` change.

(12 October 2026, change `join-viewer`) The viewer joined the machinome
repository at `packages/machinome-viewer/`; this log stays its own, beside the
framework's `packages/machinome/docs/adrs/`. A number cited in the viewer's
code, specs and records names this log's ADR; the framework's are cited as
'framework ADR-nnn'.

(12 October 2026, change `viewer-seam`) Framework ADR-194 makes this package
the web provider of the framework's seam of viewers, `machinome.viewer`: the
framework finds it at its address, without the `machinome.viewer` entry point,
and serves and captures through it in its own process. The records below
stand; where one names the entry point or a separate process, framework
ADR-194 is the current account.

## Discipline

- **One decision per ADR**, numbered sequentially, filed under the subsystem
  directory it primarily affects.
- **Statuses:** `Proposed` → `Accepted`; later decisions may mark an ADR
  `Superseded` (with a *Superseded by* link) or amend it in place with a
  dated *Amendment* section. Superseded ADRs stay in the log.
- The normal flow is an OpenSpec change ratified *before* implementation,
  with the ADR written alongside and linked from the archived change.

## Index

### VIEWER-WEB — development server and app
- [ADR-012](VIEWER-WEB/ADR-012-threejs-for-3d-rendering.md) — Three.js rendering — **Accepted**
- [ADR-013](VIEWER-WEB/ADR-013-react-frontend-framework.md) — React frontend — **Superseded** by 052
- [ADR-014](VIEWER-WEB/ADR-014-recursive-nodeapi-rest-pattern.md) — Recursive NodeAPI REST pattern — **Superseded** by 036
- [ADR-027](VIEWER-WEB/ADR-027-absolute-matrix-composition-for-viewer-transforms.md) — Absolute world-matrix viewer transforms — **Superseded** by 036
- [ADR-036](VIEWER-WEB/ADR-036-snapshot-served-shared-viewer-shell.md) — Snapshot-served shared viewer shell — **Accepted**, amended by 052
- [ADR-037](VIEWER-WEB/ADR-037-targeted-in-place-viewer-updates.md) — Targeted in-place viewer updates — **Accepted**
- [ADR-052](VIEWER-WEB/ADR-052-the-development-page-is-static.md) — The development page is a static page over the bundle — **Accepted**, supersedes 013, amends 036

### EXPORT — the widget and its host API
- [ADR-020](EXPORT/ADR-020-static-export-and-embeddable-viewer-widget.md) — Static export and embeddable widget — **Accepted**
- [ADR-035](EXPORT/ADR-035-reusable-viewer-core-and-declared-api.md) — Reusable viewer core and declared API version — **Accepted**
- [ADR-042](EXPORT/ADR-042-host-controlled-viewer-assembly-navigation.md) — Host-controlled viewer assembly navigation — **Accepted**
- [ADR-043](EXPORT/ADR-043-hash-consed-expression-evaluation.md) — Hash-consed expression evaluation — **Accepted**
- [ADR-044](EXPORT/ADR-044-a-binding-name-resolves-into-the-shared-dag.md) — A binding name resolves into the shared DAG — **Accepted**
- [ADR-045](EXPORT/ADR-045-the-run-executes-in-a-worker.md) — The run executes in a worker and the main thread only poses — **Accepted**
- [ADR-046](EXPORT/ADR-046-a-committed-bank-is-a-name-in-the-same-scope.md) — A committed bank is a name in the same scope as a driver — **Accepted**
- [ADR-047](EXPORT/ADR-047-the-corpus-makes-the-two-runtimes-one-algorithm.md) — The corpus is what makes the two runtimes one algorithm — **Accepted**
- [ADR-048](EXPORT/ADR-048-running-controls-submit-requests.md) — Running controls submit requests; nothing binds back — **Accepted**
- [ADR-049](EXPORT/ADR-049-the-viewer-publishes-its-navigation-state.md) — The viewer publishes its assembly navigation state — **Accepted**, amends 042
- [ADR-050](EXPORT/ADR-050-the-navigator-is-a-component-of-the-viewer.md) — The assembly navigator is a component of the viewer package — **Accepted**, amends 042
- [ADR-051](EXPORT/ADR-051-the-bundle-ships-an-inspector-layout.md) — The bundle ships an inspector layout, and the page selects it — **Accepted**, extends 050
- [ADR-053](EXPORT/ADR-053-a-pick-is-bound-to-a-declared-control.md) — A pick is bound to a declared control, and the part follows commits — **Accepted**, amended by 076, extends 048, consumes solid-node ADR-112
- [ADR-054](EXPORT/ADR-054-a-constraint-is-derived-from-the-published-document.md) — A constraint is derived from the published document, never published — **Accepted**, amended by 069, extends 045 and 047, consumes solid-node ADR-113
- [ADR-056](EXPORT/ADR-056-a-marking-is-a-decal-in-the-parts-own-group.md) — A marking is a decal mesh in the part's own group, and the bias over the surface is the viewer's — **Accepted**, amended by 083, extends 035, consumes solid-node ADR-120
- [ADR-057](EXPORT/ADR-057-a-self-read-edge-is-executed-from-the-retained-value.md) — A self-read edge is executed from the retained value, piece by piece — **Accepted**, extends 045 and 047, builds on 054, consumes solid-node ADR-121
- [ADR-058](EXPORT/ADR-058-a-block-is-ordered-per-piece-from-the-published-edges.md) — A block is ordered per piece from the published edges — **Accepted**, extends 045 and 047, builds on 057, consumes solid-node ADR-122
- [ADR-059](EXPORT/ADR-059-the-viewer-keeps-its-own-bundle-current.md) — The viewer keeps its own bundle current, and refuses what it cannot repair — **Accepted**
- [ADR-060](EXPORT/ADR-060-only-what-moves-along-a-step-s-path-is-walked.md) — Only what moves along a step's path is walked — **Accepted**, extends 043 and 046, builds on 047, 057 and 058, consumes solid-node ADR-124
- [ADR-061](EXPORT/ADR-061-a-kink-is-a-cut-in-the-viewer-too.md) — A kink is a cut in the viewer too, and the viewer derives the shape itself — **Accepted**, extends 045 and 046, builds on 047, 057, 058 and 060, consumes solid-node ADR-123
- [ADR-062](EXPORT/ADR-062-the-viewer-executes-a-clocked-machine-in-thread.md) — The viewer executes a clocked machine in thread, and a declared stop clips the request before any event — **Accepted**, extends 045 and 047, builds on 054, 057, 058, 060 and 061, consumes solid-node ADR-125, ADR-126 and ADR-128
- [ADR-063](EXPORT/ADR-063-the-clock-is-an-input-and-a-frame-advances-it.md) — The clock is an input a request moves, and one rendered frame is one request — **Accepted**, extends 062, builds on 045, 046, 047 and 048, consumes solid-node ADR-127 and ADR-128
- [ADR-064](EXPORT/ADR-064-a-clocked-instruction-is-one-request-drawn-over-its-duration.md) — A clocked instruction is one request, drawn over its duration — **Accepted**, amends 062, extends 063, builds on 045, 047 and 048, consumes solid-node ADR-129
- [ADR-065](EXPORT/ADR-065-every-request-the-clocked-panel-makes-is-drawn.md) — Every request the clocked panel makes is drawn, over a duration of the viewer's own — **Accepted**, amended by 081, amends 064, extends 062 and 063
- [ADR-066](EXPORT/ADR-066-the-viewer-host-contract-adopts-machinome.md) — The viewer host contract adopts Machinome — **Accepted**
- [ADR-067](EXPORT/ADR-067-a-play-edge-retains-contact-history-in-the-running-bank.md) — A play edge retains contact history in the running bank — **Accepted**, extends 045 and 047, builds on 054, consumes machinome ADR-130
- [ADR-068](EXPORT/ADR-068-time-drives-admit-independent-motion-without-bank-state.md) — Time drives admit independent motion without bank state — **Accepted**, extends 045 and 047, preserves 067, consumes machinome ADR-133
- [ADR-069](EXPORT/ADR-069-moving-stops-attribute-push-at-first-contact.md) — Moving stops attribute push at first contact — **Accepted**, amends 054, preserves 047 and 068, consumes machinome ADR-135
- [ADR-070](EXPORT/ADR-070-moving-contacts-use-relative-crossings.md) — Moving contacts use relative crossings with exact following-contact certificates — **Accepted**, amends 057, preserves 047/060/069, consumes machinome ADR-136

- [ADR-071](EXPORT/ADR-071-determined-sources-retain-their-motion-path.md) — Determined sources retain timing through running dependencies — **Accepted**, amends 058/061, preserves 057/060/067/070
- [ADR-072](EXPORT/ADR-072-source-timing-is-declared-as-api24-and-v11.md) — API 24 and v11 declare corrected source timing — **Accepted**, extends 035/047
- [ADR-073](EXPORT/ADR-073-a-gesture-is-drawn-at-the-declared-tempo.md) — A gesture is drawn at the tempo its input's declared instruction states — **Accepted**, amends 065, extends 064
- [ADR-074](EXPORT/ADR-074-a-path-piece-reuses-unchanged-bound-nodes.md) — A path piece reuses unchanged bound nodes — **Accepted**, amends 060
- [ADR-075](EXPORT/ADR-075-two-moving-envelopes-retain-a-free-follower.md) — Two moving envelopes retain a free follower — **Accepted**, extends 067, builds on 054/061
- [ADR-076](EXPORT/ADR-076-a-parts-presented-look-has-one-owner.md) — A part's presented look has one owner — **Accepted**, amends 053, builds on 035
- [ADR-077](EXPORT/ADR-077-an-on-demand-viewer-poses-a-clocked-machine-by-request.md) — An on-demand viewer poses a clocked machine by request — **Accepted**, extends 062 and 064, builds on 035
- [ADR-078](EXPORT/ADR-078-geometry-admission-is-shared-and-resources-keep-their-owner.md) — Geometry admission is shared, and resources keep their owner — **Accepted**, amended by 082, builds on 035, 056 and 037
- [ADR-079](EXPORT/ADR-079-model-colors-follow-the-admitted-presentation-scope.md) — Model colors follow the admitted presentation scope — **Accepted**, amends 076, builds on 044, 046 and 078
- [ADR-080](EXPORT/ADR-080-a-continuous-viewer-draws-a-frame-only-when-its-picture-has-changed.md) — A continuous viewer draws a frame only when its picture has changed — **Accepted**, builds on 076, 077 and 043
- [ADR-081](EXPORT/ADR-081-a-dragged-clocked-slider-is-followed-one-posed-request-a-frame.md) — A dragged clocked slider is followed, one posed request a frame — **Accepted**, amends 065, extends 064 and 080, builds on 073
- [ADR-082](EXPORT/ADR-082-one-reading-of-a-model-file-is-one-geometry-held-by-count.md) — One reading of a model file is one geometry, held by count — **Accepted**, amended by 083, amends 078, builds on 076 and 056
- [ADR-083](EXPORT/ADR-083-a-part-read-from-a-file-holds-its-positions-alone.md) — A part read from a file holds its positions alone, and its facets are lit from their own planes — **Accepted**, amends 082 and 056, builds on 076
- [ADR-084](EXPORT/ADR-084-a-models-app-is-a-script-the-viewer-starts-inside-mount.md) — A model's app is a script the viewer starts inside mount(), through a framework-neutral contract — **Accepted**, builds on 076 and 080
- [ADR-085](EXPORT/ADR-085-a-clocked-machine-notifies-a-page-on-the-mount-handle.md) — A clocked machine notifies a page of a changed bank or drawing, on the mount handle — **Accepted**, extends 064, builds on 049
- [ADR-086](EXPORT/ADR-086-the-viewer-bundles-a-models-app-with-its-own-toolchain.md) — The viewer bundles a model's app with its own toolchain, and refuses where it has none — **Accepted**, builds on 059 and 084
- [ADR-087](EXPORT/ADR-087-the-viewer-shows-one-declared-layer-through-the-handle.md) — The viewer shows one declared layer through the handle's `show`, as a third input to the one visibility decision: `layers()`, `layer(key)`, `show(layer | null)`, composing by conjunction with focus and hiding, reported by `navigation()` and the navigator, no control of the viewer's own, read by an app through the helper, API 32 — **Accepted**, amended by 088, builds on 084 and 085
- [ADR-088](EXPORT/ADR-088-a-models-app-reads-the-layers-through-a-hook-of-their-own-on-every-model.md) — A model's app reads the layers through a hook of their own on every model, and `useMachine()` answers only the clocked machine: `useLayers()` answers `{layers, shown, show}`, `shown` the list's own object, the reading replaced only when the list or the shown layer changed — **Accepted**, amends 087, builds on 084 and 085
- [ADR-089](EXPORT/ADR-089-a-posed-models-app-reads-its-pose-and-plays-its-instructions-through-hooks-of-its-own.md) — A posed model's app reads its drivers through `usePose()` and plays its instructions through `usePlayer()`, and `usePlay()` stays clocked-only: values only, two subscriptions, one player per call, `play` answering `'ended' | 'stopped'` — **Accepted**, builds on 084 and 088
- [ADR-090](EXPORT/ADR-090-the-helpers-interface-is-not-counted-by-the-viewer-api-number.md) — The helper's interface is not counted by the viewer API number, because an app carries the helper it was bundled with: API stays 32 — **Accepted**, builds on 084 and 086
- [ADR-091](EXPORT/ADR-091-a-document-may-name-the-layer-it-holds-and-the-handle-answers-it.md) — A document may name the layer it holds in a top-level `layer`, refused when its `layers` does not list it; the handle's `exported()` and `useLayers().exported` answer it as the list's own object, or `null` for a whole document; the panels of a one-layer document list every input unscoped; API 33 — **Accepted**, builds on 087, 088 and 090
- [ADR-092](EXPORT/ADR-092-every-lit-part-is-lit-by-surroundings-the-viewer-makes-at-mount.md) — Every lit part is lit by surroundings the viewer makes at mount, in place of the fill light, and the sun stays: Z up, graded front to back, at the fill light's brightness, held by each viewer, made again on a restored context — **Accepted**, builds on 012, 076 and 080
- [ADR-093](EXPORT/ADR-093-a-see-through-part-is-drawn-at-a-tenth-of-its-colour-per-unit-of-transmission-after-the-opaque-parts-without-writing-depth.md) — A see-through part is drawn at a tenth of its colour per unit of transmission, after the opaque parts, without writing depth: each part in its published look, a string colour the look of metalness 0.1 and roughness 0.6; opacity `1 − 0.9 × transmission_weight`, front faces, three.js's transparent sort; overlays from the plain material's values, a ghost at the lesser opacity; a look chosen by state switched on the same body; picking unchanged; API 35, document versions 1 to 16 — **Accepted** (agent review under the pilot's order; plain see-through ruled by the pilot), builds on 076 and 091
- [ADR-094](EXPORT/ADR-094-a-coat-or-a-sheen-is-drawn-on-threejs-physical-material-and-every-other-look-on-the-standard-one.md) — A coat or a sheen is drawn on three.js's physical material, and every other look on the standard one: a look's five more fields, the framework's defaults for a string and a four-key look; one choice for the rigid and flexible kinds, `sheenColor` always the look's tint; a look object's four keys and exactly a coat's two, a sheen's three, both or none, refused below 17; overlays from the plain material's values, a dim keeping the gloss; a choice by state between a coated and an uncoated look on the same body; API 36, document versions 1 to 17 — **Accepted** (agent review under the pilot's order; the scope accepted by the pilot), builds on 076, 092 and 093, framework 211
- [ADR-095](EXPORT/ADR-095-a-figures-skeleton-holds-the-frameworks-motions-and-its-bounds-come-from-its-bones-boxes.md) — A figure's skeleton holds the framework's motions, and its bounds come from its bones' boxes: the bones stand outside the scene with identity inverses, each holding the motion the framework's formula gives it, so one formula bends the picture, the bounds and the picking; a part's box and sphere are found from one box at rest a bone, once a pose that moves the figure; its vertices are bent on the processor once a pose and only when a ray needs them; a kind of material of its own, lit by the file's normals; a republish changes a figure whole; API 38, document version 18 alone — **Proposed**, builds on 076, 080, 082 and 083
