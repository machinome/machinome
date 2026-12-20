## Context

`machinome export` is `manager/export.py` (options 26-59, `handle` 61-105) calling `core/export.py` `export_node` (122-208). `export_node` refuses a widget-less export of a root with an app (170-172), bundles the app's sources into a staging directory, clears any keyframe (182), records the Git revision (183), builds every STL of the tree (`node.build_stls()`, 185-186, which is `trigger_stl` over every child, `node/base.py` 1242-1248 and 1407-1413) and hands over to `_write_export` (211-299). There, inside one `PieceInventory`, the program and the clocked machine are compiled off the whole tree (232, 238), and inside `symbolic_document` the tree is serialized once by `serialize_node` (240-252) with three callbacks: `model_path` records each rigid node's STL in `models` (242-244), `piece_id` is `inventory.register` (245), which reads the artifact's facts and counts the instance (`core/pieces.py` 329-357), and `marking_path` records each marking's artifact in `markings` (247-251). `document_body` (`core/serializer.py` 885-969) then gathers the layers (`_publish_layers`, 972-1007), binds the shared subexpressions over the tree, the program and the clocked object together (`bind_document`, 749-782), reads the version off the content (`document_version`, 535-589) and assembles the keys; the export adds `root`, `pieces` and `source` (264-270), copies every recorded model and marking (275-282) and writes `manifest.json` (291-293). Nothing is written to the output directory before line 274.

A serialized node is `{name, type, color, mtime, operations, layers?}` and then `model` (with `piece` and `markings?`), `flexible`, or `children` (`serialize_node` 1102-1149). `operations` is a list of `['r', angle, axis]` and `['t', [x, y, z]]`. The viewer applies a node's list in order, so the node's matrix is `M_opN … M_op1` (`machinome-viewer/…/widget/src/tree.ts` 1104-1105, 1119-1155), and composes a node under its parent's world matrix (`tree.ts` 7-12, 890-906); the framework composes the same way (`node/base.py` 1393-1405, "its own operations applied first, then each ancestor's"). The root is posed like any node: its matrix is its own operations with no parent (`tree.ts` 905). A node's colour is its own `color` or, when that is `null`, the nearest ancestor's (`tree.ts` 337). A node's layers are its entry's keys and every key named above it (`openspec/specs/layers/spec.md`, "A document carries a model's layers").

What refers to a node inside a document, found by reading every producer of a key: the tree itself; each rigid entry's `model`, `piece` and `markings[].model`; the `pieces` list's `models`; the node entries' `layers` and the top-level `layers` table; and in a running document the `controls` table, whose `part` and `joint` are root-relative name paths and whose `operation_span` indexes the joint node's `operations` (`simulation/program.py` `published_controls` 3055-3083, `_compiled_controls` 3664-3715, `instance_path` in `node/qualified.py` 242-262). The viewer resolves those two paths in the tree and refuses the document when one does not resolve or the span is not the joint's placement (`widget/src/partControls.ts` 185-302). Nothing else names a node: `drivers`, `states`, `instructions` and the program's `coordinates` are keyed by qualified ids, which are strings in expressions and never looked up in the tree; a clocked bound's `node` and `joint` are a class name and a joint name used in messages (`simulation/clocked.py` 2047-2048; the viewer's one use is a message, `widget/src/clocked/machine.ts` 283); a commit's `stated_by` is a class name; a flexible leaf's `spec` and `params` name only parameters and ids.

The originating document, read for this design: the car's whole export in the museum's working tree (`machinome.org/workflow/ongoing/museum/pobeda/pobeda-car-1955/use/manifest.json`) declares version 14, carries 142 layers, 95 drivers, 12 states, an empty `instructions` table, 2,696 bindings, a `clocked` object (`identity`, `clock`, `own`, `commits`, `bounds`, `limits`), an `app`, 1,291 pieces and no `controls`; its root `PobedaCar` has no operations. The layer `braking` (label "Brake system") is declared on five groups: `Chassis/Brakes`, the two `Chassis/Axle/<side>/Brake` and the two `Chassis/Front/<side>/Upright/Knuckle/Brake`. Applying the rule of Decision 4 by hand to that document keeps 144 leaves (24 of them flexible) naming 56 of its 1,297 model files, 23 MB of 434 MB; the root absorbs `Chassis` and so carries its 4 operations; four joined entries are made (`Left · Brake` and `Right · Brake` under `Axle`, `Left · Upright · Knuckle · Brake` and `Right · Upright · Knuckle · Brake` under `Front`); none of its 24 colour choices is on a kept node.

## Goals / Non-Goals

**Goals:**

- One command exports one exhibit of the car: the parts of one layer, with the whole machine's behaviour, in a document a reader accepts.
- Every reference left in the cut document resolves in it; no kept part moves differently from the whole export at any input.
- A whole export is unchanged in every byte.

**Non-Goals:**

- `--layer` on `machinome develop`, `machinome snapshot` or `machinome build`; a layer chosen in the viewer's URL; exporting several layers into one document; removing a driver, a state, an instruction or a commit that moves nothing kept; building only the kept parts (Decision 1); any name a model writes.
- Films: `machinome movie` reads an export's `manifest.json` for its source record (`machinome-movie/…/evaluate.py` 47-48) and is not asked to read a one-layer export; nothing here claims it can.

## Decisions

### 1. Where the cut happens, and what is built and written

The whole tree is built and serialized exactly as today, and the cut is made on the serialized tree inside `_write_export`, inside the `symbolic_document` block, right after `serialize_node` returns and before `document_body` is called. Nothing before that line changes: the app is bundled, the revision recorded, every STL built, the program and the clocked machine compiled off the whole tree.

**Dropped parts are still built.** `node.build_stls()` builds the whole tree before anything is serialized, and this change keeps it. The reasons: the program and the clocked machine are compiled from the whole tree anyway (232, 238), so every assembly is rendered whatever is kept; the build is cached, so on a model whose parts are current (as the car's are after any whole export or `machinome build` of its current sources) it costs the currency checks of the dropped parts and nothing else; and building only the kept parts would need a membership walk inside the builder, before the serializer's own, a second statement of the rule to keep in step with Decision 3. Nothing in the cut needs a dropped part's artifact: its model path is computed without reading the file and its piece is never registered (below). The cost is measured at apply time (tasks 4.4).

**What is written: only what kept parts name.** With a layer, the export changes two of the three callbacks it hands to `serialize_node`:

- `piece_id` does not register. It returns a placeholder holding the node and its model path, and the placeholder is what the entry's `piece` holds until the cut is done. After the cut, a walk of the kept tree in child order replaces each kept rigid entry's placeholder by `inventory.register(node, model)`. A dropped part is never registered: its facts are not read, it is not counted, it is not in `pieces`, and its artifact is never pinned or copied. The kept tree keeps the whole tree's child order (Decision 4), so `pieces` lists the kept pieces in the order a whole export lists them, with the counts of the kept instances.
- `model_path` and `marking_path` still record every rigid node's STL and every marking's artifact, because the path and its containment guard (`_artifact_model_path`, 371-393) are computed as the entry is written; after the cut, `models` and `markings` are restricted to the paths a kept entry names. A part whose artifact lies outside its build directory therefore still refuses the export when the part is dropped, as it refuses the whole export: the model is at fault either way.

So the copy loops (275-282) copy only the kept models and the kept markings, and `inventory.validate()` (290) revalidates only the pinned kept artifacts. The whole-export path, with no layer, hands `serialize_node` exactly today's callbacks.

### 2. The key, and the refusals

`machinome export [reference] --layer KEY` passes the key to `export_node(…, layer=KEY)`, and `_write_export` checks it against the **whole** serialized tree before cutting: the layer table of the whole tree is read with the same walk `_publish_layers` makes, split into a read-only walk that answers the `{key: Layer}` table in first-met order and refuses two `Layer` objects of one key (the existing refusal, unchanged, so a cut export of a model with a key conflict is refused exactly as its whole export is, even when one of the two is on a dropped part), and the existing in-place replacement of objects by keys, which `document_body` still calls on whatever tree it is given. Three refusals, each an `ExportLayerRefused` raised before the output directory is created, written by the command as `Error: <sentence>` with exit status 1:

- the model declares no layer: `PobedaCar declares no layer, so it has no layer 'braking' to export`;
- the key is not declared: `PobedaCar declares no layer 'brakes'; it declares the layers foundation, frame, road_gear, …` (every key, in the table's order, which is the document's order);
- the layer holds no part: `the layer 'braking' (Brake system) of PobedaCar holds no part, so its export would hold nothing`. A layer can be declared and hold no part: declared on an assembly whose render publishes no part.

The model's name in each sentence is the root's class name, as the existing export refusals name a class. The check runs after the build, because the declared layers are a fact of the published tree, which only the serializer walks; a refused key on a model never built costs that build. A walk of the tree before the build to answer the question earlier would be a second renderer of the published tree; not done (Open Questions).

**`--layer` with `--no-widget`** is allowed. Nothing in a one-layer export needs the widget: the document, the models and the refusals are the same. A model whose root declares an app is still refused without the widget, by the existing rule and its sentence, before anything is built; `--layer` changes nothing about that.

### 3. Which parts are kept

A **part** is a rigid entry (one carrying `model`, a `FusionNode` included) or a flexible leaf (one carrying `flexible`). A part is kept when the layer's key is among its own entry's layers or among the layers of any entry above it in the whole serialized tree: the membership rule the `layers` capability already states, read on the document the whole export would publish. Every part on the layer is kept and no other part is: the export holds exactly the parts the viewer draws when it shows that layer on the whole export. A group is any other entry carrying `children`. An entry with neither, the partial representation `serialize_node` leaves for lifecycle validation (1138-1140), is not a part and is dropped.

### 4. The tree rule

Applied to the whole serialized tree in one bottom-up walk, in child order:

1. A part not on the layer goes.
2. A group left with no child goes. A group's children are its kept children, in their order.
3. A group whose only remaining child is a group is joined to it, repeatedly, so a chain `Front > Left > Upright > Knuckle > Brake` whose links each hold one group becomes one entry. A group with exactly one child that is a part is left alone, and so is a group with two or more children. One exception: a group that a kept control of a running document names as its joint is never the outer group of a join; it keeps the group below it as a level of its own (Decision 6). It may still be joined, as the inner group, to a group above it.
4. The root is always kept. If no part is kept, the export is refused (Decision 2). The root joins an only-child group by the same rule, and its name becomes the layer's label whatever it absorbed.

**The joined entry.** Joining an outer group `A` to its only child group `B` makes one entry:

- `name`: `A · B` (A's name, a space, U+00B7, a space, B's name), so `Left · Upright · Knuckle · Brake` for the chain above and the two sides keep different names; for the root, the label.
- `operations`: B's operations followed by A's. The viewer's matrix of a list is its operations applied in order and the world matrix of B was `W(parent of A) · M(A) · M(B)` (`tree.ts` 1104-1105, 905-906); the joined list gives `M(B, then A) = M(A) · M(B)` under the same parent, so the world matrix of everything below B is unchanged, at every input. In a chain the innermost node's operations come first and the outermost's last. This is the contract's own order, "a node's own operations apply before its ancestors'".
- `color`: B's when B's is not `null`, else A's. Below B the nearest non-null colour was B's when B had one and A's otherwise (`tree.ts` 337), so every descendant's colour is unchanged; a colour choice is carried as a colour is.
- `mtime`: the larger of the two. A group's `mtime` is the latest source time of the nodes rendered inside it (`node/base.py` 1194-1204), so the outer's is never smaller; the larger is stated rather than assumed.
- `type`: B's. The joined entry holds B's children; both are groups, and the viewer does not read `type`.
- `layers`: A's keys followed by B's that A does not already name; absent when neither names one. Every descendant of B was on A's layers and B's, and still is.
- `children`: B's kept children.

No other field exists on a group entry (`serialize_node` 1102-1119, 1142-1149). A joined entry keeps the key order `serialize_node` writes.

**The root carries operations.** The car's root absorbs `Chassis` and so carries `Chassis`'s four operations, where the whole export's root carries none. The document allows it: the manifest contract gives every node, the root included, its `operations`; the viewer computes the root's matrix from its own operations like any node's (`tree.ts` 897, 905) and the framework's export spec makes no exception for the root. No reader refuses it, so the ratified rule needs no alternative here; X1 and tasks 4.5 prove it on the car.

**The cut also answers a path map**: for every node of the whole tree that stands in the cut tree, its root-relative path there. Decision 6 consumes it; nothing is published from it.

### 5. Every reference in the cut document

| Field | What the cut does | Why a reader accepts it |
| --- | --- | --- |
| `root` | cut by Decision 4 | every entry has the shape `serialize_node` writes |
| entry `model`, `markings[].model` | only on kept entries; their files are the only ones copied | each resolves to a copied file under `models/` |
| entry `piece`, top-level `pieces` | registered for kept entries only, in kept order | each `piece` is an `id` of `pieces`, each `pieces[].models` names a copied file, `count` counts the kept instances |
| entry `layers`, top-level `layers` | joined entries union both nodes' keys; the table is gathered by `document_body` over the cut tree | every entry key is in the table (Decision 7) |
| `controls` | entries of dropped parts left out, paths rewritten by Decision 6 | every `part` and `joint` resolves, every span is the joint's placement, unchanged |
| `bindings` | recomputed by `document_body` over the cut tree, the program and the clocked object | every name an expression reads is defined; numbering differs from the whole export's |
| `drivers`, `states`, `instructions`, `program`, `clocked`, `animation`, `app`, `source` | unchanged | keyed by qualified ids, class names and file names, none of them a tree lookup |
| `version` | read off the cut content by the existing rule (Decision 8) | a version the viewer reads |
| `layer` | added (Decision 8) | names a key of `layers` |

A driver, a coordinate or a state that moves nothing kept stays in its table, as the pilot was told; its expressions in the program and the clocked object are unchanged. The `drivers` ids keep the whole model's qualification (`Chassis.Brakes.Hand.turn` still says `Chassis`), because they are names the expressions, the program, the commits and the model's app all use; they are not paths into the cut tree. The viewer's panels read those segments as focus paths; that is the companion's Decision 5.

### 6. The controls of a running document

`compiled_controls(program, initial)` (`serializer.py` 1021-1034) answers the whole tree's table; with a layer, `_write_export` rewrites it with the path map before handing it to `document_body`:

- An entry whose `part` is not kept is left out, as an entry whose part the render omitted is (`program.py` 3664-3672; export spec "A running document publishes the controls its parts carry"). Its instruction stays in `instructions` and its input in `drivers`.
- Otherwise `part` and `joint` become their cut paths. The joint is the part or one of its ancestors, so it is kept whenever the part is.
- The joint node of a kept entry is never the outer group of a join (Decision 4, rule 3). A join puts the inner group's operations before the outer's, so only an outer group's operations change their indices; a joint that is never the outer keeps its own operations leading the entry that holds it, at the indices they have in the whole export. So an `operation_span` is published unchanged, and an entry without one (an inferred rotational control, ADR-117), which the viewer reads off the operations leading its joint's node (`partControls.ts` 250-257, 295-302), still reads the same operations. `axis` and `origin` are unchanged. The joints of kept entries are read from the whole table before the cut is made, so the cut knows which groups to leave.

The cost is a level the tree rule would otherwise have joined, in a running model that declares a press or a drag on a part and is exported by one layer. No project does that today, and the alternative considered, raising each span by the number of operations joined before the joint's own and publishing a span for an inferred entry, needs a new refusal for a joint whose leading operations are neither of the two shapes the viewer accepts and rests on the producer's shapes staying what they are. The reviewer chose the rule that changes no span (review, 20 December 2026).

The car's document carries no `controls` (a clocked root publishes none: `compiled_controls` answers `{}` without a program). The rewrite is proved on a running fixture (Decision 12, D6 and X2).

### 7. The layers of a cut export

`document_body` gathers the table over the cut tree exactly as it does over a whole one (`_publish_layers`): one `{key, label}` per distinct key named by an entry of the cut tree, in the order a depth-first walk of the cut tree first meets it, a joined entry's keys in the outer-then-inner order of Decision 4. So a layer that keeps no part is gone and every layer that keeps one is listed, with the label it was declared with. The exported layer is always listed: every kept part is on it through its own entry or an entry above it; that entry is kept, being an ancestor-or-self of a kept part, and a join keeps its keys. Conversely every listed layer holds a kept part: an entry naming it is kept only when it is, or holds, a kept part. For every kept part and every listed key, the part is on the layer in the cut document exactly when it is in the whole one, because a dropped node holds no kept part and a joined node's keys are both nodes' (tested, C6). For `braking` on the car the table starts `road_gear`, the key `Chassis` brought to the root.

The `layers` spec's "Every producer publishes the same layers" holds for whole documents and is restated to except a one-layer export; a new requirement states the table above.

### 8. The `layer` key and the version

The export writes `manifest['layer'] = key` right after `document_body` returns and before `root`, so the key sits after the body's keys and before `root`, `pieces` and `source`. Like `source`, it is producer-owned: `document_body` does not write it, so `viewer.json` and the browser capture never carry it. It is absent from a whole export.

`layer` moves no version: it adds no solid and enters no operation, binding or program, and a reader that ignores it draws exactly the parts the document holds, which is the truthful picture of that document (the `markings`, `source`, `layers` and `app` precedent).

The version is the one `document_version` reads off the cut document, by the existing rule that a producer emits the lowest version its content needs. A clocked root still declares 8 and a running root still 11, 12 or 13 according to its program, because those rungs follow the root's declaration and the whole program, which the cut keeps. The content rungs follow the cut tree: a document whose kept parts carry no colour choice declares 8 where the whole export, holding one, declares 14; one whose kept parts carry no flexible leaf and share nothing declares 2 where the whole declares 3 or 4. For `braking` on the car the cut document declares 8, the whole export 14. This is the reading of the ratified "the document version does not move", which speaks of what `layer` does to the format; the reviewer settled it (Open Questions).

### 9. Whole exports are unchanged in every byte

With no layer, `_write_export` hands `serialize_node` today's three callbacks, cuts nothing, rewrites nothing and writes no `layer`; `document_body`, `serialize_node`, `document_version` and `bind_document` are unchanged, and the split of `_publish_layers` (Decision 2) keeps its output and its refusal. Proved by: the existing byte pins run unchanged (`tests/base_documents/` through their tests, the markings golden documents, `tests/test_layers.py` P5, `tests/test_model_app.py`); and W1, a new pin: the fixture's whole export, written by `export_node` on the base before any source change into a temporary directory outside any Git work tree (so `source` is absent), its `manifest.json` hashed with each `"mtime": <seconds>` written `"mtime": 0` as `tests/test_layers.py` does, the SHA-256 recorded in `evidence.md` and pinned; and the sorted list of files under its `models/` pinned beside it.

### 10. Readers, and what the export requires of the viewer

A reader that does not know `layer` (a viewer before the companion change, the Sphinx extension, the movie) ignores it: none of them refuses an unknown top-level key (`machinome/sphinx.py` 102-113 reads `format` and `version`; the viewer validates the keys it knows, `widget/src/viewer.ts` 3918-4031). It draws the cut tree, which is the exhibit; only a model's app loses `exported`, which the viewer that embeds the export supplies when it is the companion's. A document whose `layer` names a key its `layers` lacks is never produced by this framework (Decision 7); the companion refuses it by name.

The export requires nothing new of the viewer. The seam's contract (`machinome/viewer/__init__.py` 45-47, `CONTRACT = 1`) does not move: no seam operation changes. The document version does not move for `layer`, so `_warn_unreadable` has nothing new to say. The framework's `viewer` extra pins the viewer released with it (`pyproject.toml` 84-88, `machinome-viewer~=0.9.0`), which is how the embedding viewer and the app's helper come to know `exported`; the viewer API number is the companion's to move (companion Decision 6).

### 11. Internal names, not developer-facing ones

`export_node` gains a keyword `layer=None` and `core/export.py` a refusal class `ExportLayerRefused`, beside `ExportAppRefused`. Both live in `machinome.core`, which the manual's API reference does not document and the `machinome-api` skill does not state; no model, test case or project writes them. The command's option is the one ratified interface on this side. No node class gains a reserved name and no public module gains a name.

### 12. Tests, red first

A fixture `tests/layer_export_project/` (solid2 cubes; files with the package's licence header):

- `layers.py`: `BRAKES = Layer('brakes', label='Braking')`, `WHEELS = Layer('wheels', label='Wheels')`, `TRIM = Layer('trim', label='Trim')`, `EMPTY = Layer('empty', label='Nothing')`.
- `car.py`: `Car`, a clocked root on the pattern of `tests/layers_project/machine.py:Bare` (a driver `pedal`, a driver `steer`, one `State`, one committing relation, one instruction), and `AppCar(Car)` declaring a tiny app (`app/index.tsx`, which writes `useLayers().exported?.label ?? 'whole'` into an element with a known class, beside a `<Viewport/>`). The tree: `body` (operations, holding `shell`, a part on `TRIM` whose `color` is a colour choice over the state, and `glass`, on no layer); `spoiler`, a part on no layer carrying a marking on the pattern of `tests/markings_project`; and `chassis` (operations, the root's only child that holds a `BRAKES` part) holding `front`, `pedal_box`, `services` and `hollow`. `front` is on `WHEELS`, has operations and holds `bumper` (on no layer) and two corners `left` and `right`. Each corner has operations reading `steer` and holds `tyre` (on `WHEELS`) and `upright` (operations), which holds only `knuckle` (operations, a set colour), which holds only `brake` (on `BRAKES`, operations reading `pedal`, holding `drum` and `shoe`); `left`'s `brake` declares no colour and `right`'s declares its own, and `left`'s `drum` carries a marking. `pedal_box` is on `BRAKES` and holds one part, `pedal_arm`; `services` (no layer, operations) holds `pipe` (on `BRAKES`) and `hose` (on no layer); `hollow` is an assembly on `EMPTY` that publishes no part.
- `running.py`: a running root `Rig` (`GRIP = Layer('grip', label='Grip')`) with inputs `crank` and `feed`, one instruction, and two children. `arm` has a `Revolute` joint about z through its origin and holds `cover` (a part on no layer) and `hand` (on `GRIP`, exactly one operation, a translation, holding `finger` and `palm`). `carriage` has a prismatic joint and holds `cap` (a part on no layer) and `sled` (on `GRIP`, operations, holding `runner` and `stop`). Controls: a `Turn` on `arm.hand.finger` against `crank`, inferred (no span, its joint `arm`'s); a `Slide` on `carriage.sled.runner` against `feed` (a span, its joint `carriage`'s); a `Button` on `arm.cover` naming the instruction. Cut for `grip`, `arm` and `carriage` each hold one group and each is the joint of a kept control, so neither is joined: the cut tree keeps `arm` > `hand` and `carriage` > `sled`.
- `untagged.py`: `Car` with no layer declared anywhere.
- `conflict.py`: `Car` whose `glass` (dropped for `brakes`) declares a second `Layer('brakes', label='Stopping')`.

Expected cut of `Car` for `brakes`, written out in the test: the root, named `Braking`, absorbs `chassis` (the only child left to it once `body` and `spoiler` are gone) and carries `chassis`'s operations; it holds `front`, `pedal_box` and `services`, `hollow` being gone. `front` loses `bumper` and keeps two group children, so it is not joined; each corner loses `tyre`, so `left` and `upright`, `knuckle` and `brake` become one entry, `left · upright · knuckle · brake`, holding `drum` and `shoe`, and the same on the right. `pedal_box` (one part) and `services` (holding `pipe` only, `hose` gone) are left alone.

In `tests/test_export_one_layer.py` (exports through `export_node` in a temporary copy of `tests/`; the pure functions of `core/one_layer.py` on hand-written trees where a case says so):

- E1 the command parses `--layer brakes` and passes it to `export_node` (red: unknown option).
- E2 an undeclared key is refused with the sentence of Decision 2 listing the keys in document order; no output directory exists afterwards (red: the option does not exist; then, the export ignores it).
- E3 `untagged.py` is refused as declaring no layer, nothing written.
- E4 `--layer empty` is refused as holding no part, nothing written.
- E5 `--layer brakes --no-widget` on `Car` writes `manifest.json` and `models/` only; on `AppCar` it is refused by the existing app sentence before anything is built.
- E6 two layers of one key on a kept and a dropped part are refused with the existing conflict sentence.
- C1 the cut tree's names and shape are exactly the expected cut above.
- C2 each joined corner's `operations` equal its `brake`'s, then its `knuckle`'s, then its `upright`'s, then its own, element for element; the root's equal `chassis`'s followed by the root's own (none).
- C3 the left joined entry's `color` is `knuckle`'s (its `brake` declares none) and the right one's is its `brake`'s; each entry's `mtime` is the largest of its four; its `type` is `brake`'s; its `layers` are the outer-first union (`brakes` alone here, and `[a, b]` then `[b, c]` giving `[a, b, c]` in a pure-function case); the root's name is `Braking`.
- C4 `pedal_box` and `services` (one part each) and `front` (two groups) are not joined; a group whose only child is a part is not joined (pure-function case).
- C5 **the property the reviewer can attack**: for every kept part, the world matrix composed down the cut document equals the one composed down the whole export, element for element within 1e-9, at five input assignments (the defaults; `pedal` and `steer` at each end of their ranges; two interior pairs) with the state at its default and at one other value. Each document's own `bindings` are resolved in order into the scope and its own operations evaluated with the evaluator of `tests/test_expression_bindings.py` (`_Evaluator`, 660-662); matrices are composed as the viewer composes them (each list applied in order, each node under its parent). The correspondence between whole and cut paths is the test's own written list, not the implementation's map. Red on the base: there is no cut.
- C6 for every kept part and every key of the cut table, the part is on the layer in the cut document exactly when it is in the whole one; every kept part is on `brakes`; the set of kept parts is exactly the set of whole-document parts on `brakes`.
- D1 the cut manifest carries `layer: "brakes"`, placed before `root`; the whole export carries no `layer`.
- D2 the cut `layers` table is `[wheels, brakes]` (first met in the cut tree), `trim` and `empty` gone, `brakes` included.
- D3 `drivers`, `states`, `instructions`, `animation` and `app` equal the whole export's; `clocked` equals it once every binding reference in each is replaced by its expression.
- D4 `pieces` names only kept parts, with kept counts, in whole-export order restricted to kept; every kept rigid entry's `piece` is in it; the files under `models/` are exactly those the cut document names; `spoiler`'s marking artifact is not copied and `drum`'s is.
- D5 the cut document declares the version the cut content needs (8, `shell`'s colour choice being dropped) and the whole export 14.
- D6 `Rig` cut for `grip`: the `Button` on `cover` is gone, its instruction still in `instructions`; `arm` and `carriage` are not joined to `hand` and `sled`; the `Turn`'s `part` is `['arm', 'hand', 'finger']` and its `joint` `['arm']`, still without a span; the `Slide`'s `part`, `joint` and `operation_span` equal the whole export's; every `part` and `joint` resolves in the cut tree and every span lies inside its joint entry's `operations`, on the same operations as in the whole export. Two pure-function cases: a joint group that is the only child of a group holding nothing else is joined to it as the inner group, its `joint` path becomes the joined entry's and its span is unchanged; and a control whose part is dropped does not keep its joint from being joined.
- W1 the whole export of `Car` (no layer) hashes to the SHA-256 pinned on the base, and its `models/` listing equals the pinned list (green on the base and after).
- X1 end to end: `AppCar` exported with `--layer brakes` and its widget into a temporary directory, served statically and opened in headless Chromium (the arguments of `machinome.viewer.web.capture.Capture.launch`, as `tests/test_layers.py` X1): the page is not refused, the app's element reads `Braking`, the handle's `exported()` is the `layers()` entry `brakes`, `partOnScreen(['front', 'left · upright · knuckle · brake', 'drum'])` is not null; the whole export's page reads `whole`. Skips, saying why, without Chromium, the viewer's JavaScript dependencies or OpenSCAD. Needs the companion's tasks 3 to 5.
- X2 the `Rig` cut export opened in Chromium: the page is not refused and `controls()` lists the `Turn` and the `Slide` with their cut paths. Same skips.

E1-E6, C1-C6, D1-D6, X1 and X2 are red on the base; W1 is green on the base and stays green.

### 13. The manual, the changelog, the contract and the record

Under `skills/write-the-manual/SKILL.md`, folded into the pages that own the subject, no page added: `docs/reference/cli.rst`, the `machinome export` section gains `--layer KEY` (what is kept, what stays, the three refusals, `--no-widget` allowed); `docs/howto/show-a-layer.rst` gains a section on exporting one layer (the tree rule as a maker sees it, the root named by the label, what stays whole, that paths an app names are the cut tree's, and, with the companion, `exported`); `docs/concepts/publishing.rst`'s "An export" section gains one sentence naming `layer` and linking the how-to. `HISTORY.rst` gains one bullet under "Unreleased" in this cycle (the framework's changelog is `HISTORY.rst`, rendered as `docs/project/changelog.rst`; there is no `CHANGELOG.md` in this package). `docs/architecture.md`'s export section gains a paragraph: where the cut happens, the deferred pieces, the tree rule, the controls rewrite, `layer` producer-owned. The `machinome-api` skill gains, in its Layers paragraph and its `machinome export` paragraph and synopsis, `--layer`, the top-level `layer` and `exported`, under the Studio's own process.

## Risks / Trade-offs

- [A refused key on a never-built model costs a full build] → stated in the manual; the car is built; Open Questions.
- [A cut export declares a lower version than its whole export when it drops the content that needed the higher one] → the existing content rule; settled by the reviewer and reported to the pilot (Open Questions).
- [A running model with a press or a drag on a part keeps one level the tree rule would have joined] → no project exports such a model by layer today; the how-to says so.
- [Paths an app passes to `setRoot`, `setVisible`, `partOnScreen` or `highlight` are the cut tree's, and differ from the whole model's wherever a group was joined or absorbed by the root] → the car's app addresses the machine by layer key, driver name and coordinates, never by a path (plan note); the how-to says so.
- [A node name that already contains ` · ` makes a joined name ambiguous to a person] → names come from attribute names or an explicit `name=`; no project in the catalogue is known to use the character; not refused.
- [The joined chain's `type` is the inner node's] → no reader uses `type` for rendering; stated.

## Open Questions

None. The three the first draft carried were settled by the reviewer on 20 December 2026, and the pilot is told of each in the cycle's report:

- **The document version.** The sentence ratified was "it is absent in a whole export, so a whole export stays byte for byte what it is today and the document version does not move": it speaks of what `layer` does to the format. The cut document declares the version its own content needs by the existing rule, so on the car `--layer braking` declares 8 where the whole export declares 14, none of the car's colour choices being on the braking layer. A document claiming a rung its content does not use would break that rule for no reader's benefit.
- **The refusal of an unknown key after the build.** Kept as designed: a check before the build would need a second walk of the published tree. The manual says the key is checked once the model is built.
- **Controls whose joint would be joined above a group.** Replaced: the joint of a kept control is never the outer group of a join, so no span is rewritten and no refusal is added (Decision 6).

## Decision record

After the implementation confirms them, ADRs under `docs/adrs/EXPORT/` at the next free numbers (208 onwards at the time of writing): an export may hold the parts of one layer, cut on the serialized whole tree with dropped parts built but never registered or copied (Decisions 1-3); the tree rule, with joined entries composing operations inner first and taking the inner colour, and the root named by the label (Decision 4); the controls of a one-layer export follow the cut tree's paths, and a control's joint is never joined to the group below it, so no span changes (Decision 6); a one-layer document names its layer in a producer-owned top-level `layer` and declares the version its content needs (Decision 8). None is written before the implementation.
