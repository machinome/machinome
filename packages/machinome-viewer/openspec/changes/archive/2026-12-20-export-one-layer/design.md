## Context

The framework companion `export-one-layer` makes `machinome export <model> --layer <key>` write a document holding only the parts on one layer, its tree cut (groups left with no part removed, a group whose only child is a group joined to it with the names joined by ` · ` and the operations composed inner first, the root named by the layer's label and joining an only-child group the same way), every driver, state, instruction, program and clocked object of the whole model kept, its `controls` rewritten to the cut tree, and a top-level `layer` naming the key (companion design Decisions 4-8). A whole export carries no `layer` and is unchanged.

What the viewer has today, read in the source:

- The document's layers are validated by `assertLayers` (`src/viewer.ts` 3851-3907), called from `assertRenderableScoped` (4031) before the tree is walked: a malformed list, a repeated key, or a node naming a key the list does not hold refuses the document with `<url>: <reason>. Refusing the document rather than showing part of a machine as one of its layers.` Nothing reads an unknown top-level key; `Manifest` (`src/types.ts` 176-) types the keys the viewer knows.
- The handle's layers: `documentLayers`, a frozen array of frozen `{key, label}`, replaced only when a document whose list differs is installed (`installLayers`, 565-575, called at the first load, 2325, and on a republish, 2889); `layers()` answers it and `layer(key)` looks a key up, refusing an unknown one by name (`requireLayer`, 584-593; handle members 2920-2921; declared 314-328).
- The helper's `useLayers()` (`app/index.tsx` 232-278): a `LayersStore` over `ReadingStore`, reading `viewer.layers()` and the shown key from `viewer.navigation().layer`, answering the list's own object as `shown`, and keeping the previous reading when the list and the shown layer are the same objects; it listens to `onAssemblyChange`, which a republish notifies once.
- The viewer API number is `machinomeViewerApi` in `widget/package.json` (32), read into `API_VERSION` (`src/version.ts` 7-10) and answered as the handle's `apiVersion`. It was raised to 31 and 32 for handle members and document fields; ADR-090 holds that the helper's own interface is not counted, because each app carries the helper it was bundled with.
- The three panels scope what they present to the focused assembly by **qualified id segments**: an id belongs to the focus when its segments are the focus path plus one (`scopedIds`, `src/controls.ts` 98-112), and the next segments of the deeper ids are offered as subassemblies to descend into (`navigableChildren`, 121-146); a descent calls `focus([...focused, name])` (`src/viewer.ts` 4264-4276), which is `setRoot` on the tree and throws for a path the tree does not hold (`focusOn`, 2409-2425). The running and clocked panels use the same two functions (`src/runControls.ts` 208-242, `src/clockedControls.ts` 373-439). In a whole document every id's qualification is a path of the tree (the drivers are qualified by the node names the serializer publishes), so every offered descent resolves. A model's own app stands in the panels' place, so a model with an app shows none of them (`rebuildDriverChrome`, 2438-2440).
- A node's matrix is its operations applied in order, `M_opN … M_op1` (`src/tree.ts` 1104-1105, 1119-1155), composed under its parent's world matrix (7-12, 890-906); the root is posed by its own operations with no parent (905). A node's colour is its own or, when `null`, its parent's (337).
- A running document's `controls` are resolved in the tree by root-relative name paths, and an `operation_span` must lie inside its joint entry's `operations` and be the joint's whole placement; an entry without one must have its joint's rotation leading its node's operations (`src/partControls.ts` 82-95, 185-302).

## Goals / Non-Goals

**Goals:**

- A model's app knows which layer its export holds, through the handle and the hook, and the viewer refuses a document that names a layer it does not declare.
- A one-layer document mounts, poses and runs as a whole one does, and no panel offers a path the document does not hold.

**Non-Goals:**

- Any control of the viewer's own that shows or names the exported layer; the viewer still presents no layer control (`layers` spec, "A model's app shows a layer and the viewer adds no control").
- Reading a layer from the URL or a mount option; cutting a whole document in the browser.
- Checking, in the viewer, that every part of a one-layer document is on its layer: the producer guarantees it (companion Decision 7), and the viewer does not re-derive the producer's cut.

## Decisions

### 1. Reading `layer`

`Manifest` gains `layer?: string`, commented as additive and gated on no version. `assertLayers` reads it after the list: when present it must be a non-empty string and a key of the list; otherwise the document is refused through the same `refuse`:

- not a string, or empty: `the document's "layer" is not a key (<value>)`;
- a key the list does not hold, or a document with no list: `the document's "layer" names "brakez", which the document's "layers" does not list`.

A document whose `layer` names a key its `layers` lacks is therefore refused before anything is drawn, as a node naming an unlisted key is (ADR-087 Decision 1), and for the same reason: an app that read the exported layer would be handed nothing for a document claiming one. The framework never produces it (companion Decision 7). A document without `layer` is validated and mounted exactly as before.

### 2. The handle's `exported()`

`ViewerHandle` gains `exported(): Layer | null`. A variable `documentExported` is set where `installLayers` runs, after it (2325 and 2889): the element of `documentLayers` whose key is the document's `layer`, or `null` when the document has none. It is the very object `layers()` holds, so `exported() === layers()[i]` and an app compares by identity, as it does `shown`; it changes object exactly when the list or the key changes. It needs no tree, so it never throws, as `layers()` does not. `show(exported())` shows every part of the document, since every part is on the exported layer. A republish installs the new document's answer before the one notification of the update, so a listener reads the new value.

Alternative rejected: a property `exported` on the handle. Every other read of the document's layers is a method (`layers()`, `layer(key)`, `navigation()`), ADR-087 Decision 1 gives the reason, and the pilot ratified `exported()`.

### 3. `useLayers().exported`

`LayersReading` gains `readonly exported: Layer | null`, read by `LayersStore.read()` from `viewer.exported()`. The reading is replaced when the list, the shown layer or the exported layer changed, each by identity, and kept otherwise; a notification about a focus or a hidden path still gives the same reading and no render. The store listens to `onAssemblyChange` as today: the exported layer changes only with a document, and every installed document notifies once.

An app bundled with the helper before this change reads no `exported` and keeps working against this viewer: its helper reads `layers()` and `navigation()`, both unchanged (ADR-090 Consequences). An app bundled with this helper reads `viewer.exported()`; it is only ever bundled by the viewer that carries both, because the export bundles the app with the viewer it embeds.

### 4. What a one-layer document needs nothing new for

- **The cut tree.** A joined entry is an ordinary group with a longer name; the viewer reads `name`, never `type`, for a group. Its operations are the inner node's then the outer's, and since a list is applied in order the world matrix of every node below it is the one the whole document gives it (the companion's Decision 4 states the arithmetic on `tree.ts` 1104-1105); the viewer composes it with no change.
- **The root's operations.** The cut root carries the operations of the groups it absorbed, where a whole export's root has usually none. The root's matrix is its own operations (905), so they are applied; nothing refuses a root with operations.
- **The controls.** The companion rewrites each kept entry's `part` and `joint` to their paths in the cut tree and changes no span: a kept entry's joint is never joined to the group below it, so its own operations still lead the entry that holds them (companion Decision 6). `readControls` validates them unchanged (`partControls.ts` 185-302). The companion's X2 proves the viewer accepts them.
- **Paths a host names.** `setRoot`, `setVisible`, `partOnScreen` and `highlight` take paths of the loaded tree, which in a one-layer document are the cut tree's; nothing changes in them. The manual says so (Decision 9).

### 5. The panels of a one-layer document

The ids a document's `drivers`, `states` and `instructions` tables publish keep the whole model's qualification, because the expressions, the program, the commits and the model's app all name them (companion Decision 5): the car's `Chassis.Brakes.Hand.turn` still begins `Chassis` in a document whose root absorbed `Chassis`, and `Chassis.Front.Left.Upright.Knuckle.Brake.…` meets a tree whose node is `Left · Upright · Knuckle · Brake`. The panels' focus scoping would then offer `Chassis` as a subassembly to descend into, and the descent would throw inside a click handler (`focusOn` → `setRoot`); the inputs below it could be reached by no gesture.

So, in a document carrying `layer`, the three panels list every declared input, instruction, state readout and clock of the machine whatever the focus, each labelled by its whole qualified id, and offer no descent of their own. The breadcrumb still shows the focused path and returns to the root, so a maker who focused a subassembly with the navigator can come back; focusing still scopes the picture. Implementation: the viewer hands the three layer builders (`controlLayer`, `runControlLayer`, `clockedControlLayer`) an `unscoped` flag set from the installed document's `layer`; with it, `scopedIds` is not applied, labels are the ids, and `children` is `[]`. A whole document passes no flag and is unchanged. A model with an app, as the car is, shows no panel, so this is the case of a model without an app.

This was not put to the pilot (Open Questions, the first). The alternatives considered: offering only the descents whose path the tree holds, which leaves every input qualified under a joined or absorbed group unreachable on screen; and matching id segments to joined names by splitting at ` · `, which guesses at names a project may write with that character and fails for the root, whose absorbed name is gone.

### 6. Viewer API 33

The handle gains a member and the document a field, the two things the number has been raised for (31 and 32: ADR-090 Context). `machinomeViewerApi` becomes 33; the document versions read stay 1 to 14, `layer` being additive. `useLayers().exported` is the helper's and is not counted (ADR-090). `src/version.test.ts` pins 33, `tests/test_documentation.py` pins the widget's and the manual's 33, and the framework's `docs/conf.py` `source_viewer_api` becomes `'33'`. The `layers` requirement "The layers capability has an explicit reader capability" is restated to hold at API 32 or later, as `show-only-a-layer` restated the app's at 31 or later, and a new requirement states 33 for `layer`. The Studio's `REQUIRED_VIEWER_API` (20) does not move.

A reader before this change (API 32 and below) ignores `layer`: it draws the cut tree, which is the exhibit, its `layers()` lists the cut document's layers, and its handle has no `exported()`. A page that needs `exported()` checks for API 33.

### 7. Tests, red first

On the bench of `src/layers.test.ts` (vitest, jsdom, the hand-written documents of `show-only-a-layer`), with a hand-written one-layer document: a root named `Braking` carrying two operations, holding a joined group `left · brake` and a group of one part, `layers` `[wheels, brakes]`, `layer: "brakes"`, and drivers qualified under a node the tree does not hold (`chassis.front.left.steer`, `chassis.pedal`).

- V12 a document with `layer` naming a listed key mounts; `exported()` is the very object `layers()` holds for `brakes` (`toBe`); a whole document answers `null` (red: no `exported`).
- V13 `layer` naming `brakez`, `layer` on a document with no `layers`, `layer: ""` and `layer: 3` each refuse the document with the sentence of Decision 1, nothing drawn (red: accepted today).
- V14 a republish to a document holding `wheels` answers the new list's `wheels` object, notified once; a republish to a whole document answers `null`; one changing nothing answers the same object.
- V15 `show(exported())` draws every part of the document.
- T1 in `src/tree.test.ts`: the world matrix of each part of the hand-written one-layer document equals, element for element within 1e-12, the world matrix of the same part in a hand-written whole document it was cut from (root without operations, `chassis` with the two, `left` and `brake` separate), at three driver values. Green on the base (it pins the composition the companion relies on) and stays green.
- L8 in `app/app.test.tsx`: `useLayers().exported` is the list's own object on the one-layer document and `null` on a whole one; a focus or hidden-path notification keeps the reading; a republish changing `layer` gives a new reading (red: no member).
- K1 in `src/controls.test.ts`, K2 in `src/runControls.test.ts`, K3 in `src/clockedControls.test.ts`: with the `unscoped` flag, the builders list every id labelled by the whole id and no child, at the root and at a focus; without it, the output is unchanged (red: no flag). And in `src/layers.test.ts`, V16: mounting the one-layer document with its drivers and no app, the posed panel's buttons carry no descent, and every driver id has a control (red: `chassis` is offered).
- The API case in `src/version.test.ts` (33), and the pins of `tests/test_documentation.py` (the widget's `machinomeViewerApi` and the manual's `source_viewer_api` both 33, the changelog's "Unreleased" naming viewer API 33) (red: 32).

The end-to-end proofs are the companion's X1 (the car-like fixture's app reads `exported` in Chromium) and X2 (a running one-layer document's controls are accepted).

### 8. The car

The validation on `pobeda_car` is the companion's tasks 4.4: the cut export opened in headless Chromium, the car's app mounting, `exported()` answering `braking`. The car's app reads `exported` only after its project change, which is not part of this change.

### 9. The manual and the changelog

Under `skills/write-the-manual/SKILL.md`, in the framework's `docs/` where the viewer's pages live, changing pages only by the facts named here: `docs/reference/viewer/viewer-handle.rst` gains `ViewerHandle.exported()` beside `layers()`; `docs/reference/viewer/app.rst`, `useLayers()`'s `exported`; `docs/reference/viewer/compatibility.rst`, API 33 for `layer` and `exported()` and what an older reader does; `docs/reference/viewer/troubleshooting.rst`, the two refusals of Decision 1; and `docs/howto/show-a-layer.rst`, in the section on exporting one layer the framework companion adds (its task 6.1), how an app reads `exported` and shows its panel, that a path an app names is the cut tree's, and what the panels of a model without an app present in a one-layer export. `CHANGELOG.md` gains one bullet under "Unreleased" naming viewer API 33.

## Risks / Trade-offs

- [A one-layer document's panels list the whole machine's inputs by qualified id, not by focus] → only for a model without an app; the open question below.
- [An app bundled before this change cannot read `exported`] → it is bundled again with each export, with the viewer that embeds it; the helper's interface is fixed at release (ADR-090).
- [The viewer does not check that every part is on the exported layer] → a producer guarantee, tested on the producer's side (companion C6).

## Open Questions

None. **The panels of a one-layer document** (Decision 5) were the one the first draft carried: listing every input unscoped is the smallest behaviour under which no offered path is missing and no input is unreachable. It was not put to the pilot, and it changes what a maker sees in the panel of a one-layer export of a model without an app, which no project has today. The reviewer accepted it on 20 December 2026 as that smallest behaviour, and the pilot is told of it in the cycle's report.

## Decision record

After the implementation confirms it, one ADR in `workflow/adrs/EXPORT/` at the next free number (091 at the time of writing): a document may name the layer it holds, the viewer refuses one it does not list, and the handle's `exported()` and the hook's `exported` answer it as the list's own object; a one-layer document's panels list the machine's inputs unscoped; viewer API 33 (Decisions 1-3, 5, 6). None is written before the implementation.
