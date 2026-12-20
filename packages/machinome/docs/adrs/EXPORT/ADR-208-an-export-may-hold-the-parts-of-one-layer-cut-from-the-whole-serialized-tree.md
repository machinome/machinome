# ADR-208: An Export May Hold the Parts of One Layer, Cut From the Whole Serialized Tree, With the Whole Machine's Behaviour Kept

**Status:** Accepted
**Date:** 2026-12-20
**Change:** [`export-one-layer`](../../../openspec/changes/archive/2026-12-20-export-one-layer/) (design Decisions 1-8)
**Related to:**
- [ADR-201: A layer is defined once and declared on node classes as `layers`](../NODE/ADR-201-a-layer-is-defined-once-and-declared-on-node-classes-as-layers.md): the declaration an export is cut by
- [ADR-202: A document carries each node's declared layer keys and a top-level table](ADR-202-a-document-carries-each-node-s-declared-layer-keys-and-a-top-level-table.md): the membership rule the cut reads, and the table a cut document still carries
- [ADR-158: An export records the revision it was made from](ADR-158-an-export-records-the-revision-it-was-made-from.md): `source`, the precedent for a top-level key only the export writes
- [ADR-198: A model's app is declared on its root and bundled by the viewer beside every document](../BUILD/ADR-198-a-model-s-app-is-declared-on-its-root-and-bundled-by-the-viewer-beside-every-document.md): the app a cut document carries unchanged
- The viewer's own decision log, `packages/machinome-viewer/workflow/adrs/` (ADR-091): how the viewer reads the layer a document holds

## Context

The GAZ M-20 Pobeda car (`projects/engines-reconstruction`, the model
`pobeda_car`) exports 4,201 parts in 424 MB behind one app. The pilot wanted
its subsystems shown as exhibits of their own without writing the car a
second time. Every relation and every `commits` of the car is declared on its
root, and an event reads only drivers and states, so a subsystem given a root
of its own would need the car's programme rewritten. The viewer downloads
every part of an export, while the solver's share of a frame on the car is
about 0.2 ms: what a visitor pays for is the download and the interface.

The pilot ratified `machinome export <model> --layer <key>` on 20 December
2026, with a rule for the tree: parts off the layer go, groups left empty go,
a group whose only child is a group is joined to it.

## Considered Options

1. **Cut the serialized whole tree inside the export, keep the programme
   whole, write only what the kept parts name** (chosen)
2. Build and serialize only the kept parts: a second statement of layer
   membership inside the builder, while the programme and the clocked machine
   are compiled off the whole tree anyway.
3. A root class per subsystem composing the same part classes: the event
   programme copied per subsystem, to be kept in step with the car.
4. Cut an export after it is written, outside the framework: the app bundle
   and the piece inventory belong to the export, and a reader has no way to
   know which layer it was handed.

## Decision Outcome

**The cut is made on the whole serialized tree.** `export_node(..., layer=KEY)`
builds and serializes the whole model as before. The key is checked against
the layers of the whole tree, so a model the whole export refuses is refused
the same way. The cut (`machinome.core.one_layer`, functions over
dictionaries) then runs before `document_body`:

- a part is kept when its own entry, or an entry above it, names the key;
- a group left with no part goes;
- a group whose only remaining child is a group is joined to it, repeatedly.
  The joined entry is named `A · B`, carries the inner group's operations
  followed by the outer's (a list is applied in order, so every part below
  keeps its world transform at every input), the inner colour unless it is
  unset, the later `mtime`, the inner `type`, and the outer's layer keys
  followed by the inner's;
- a group with exactly one part is left alone;
- the root is always kept, joins an only-child group the same way, and is
  named by the layer's label.

**Dropped parts are built but never registered.** In a one-layer export the
serializer's piece callback returns a placeholder; only kept entries are
registered in the piece inventory, after the cut and in its order. A dropped
part is not counted, not pinned and not copied, and neither are its markings.

**The machine stays whole.** `drivers`, `states`, `instructions`, `program`,
`clocked`, `animation` and `app` are those of the whole model: none of them
looks a node up in the tree. `bindings` are those of the cut document.

**A control's joint is never the outer group of a join.** A running
document's `controls` name a part and a joint by path and index the joint's
operations. Entries of dropped parts are left out, as entries of omitted parts
already are, and the two paths become the cut tree's. A join puts the inner
group's operations first, so a joint kept from being the outer group of a join
keeps its own operations leading its entry: no `operation_span` changes and an
entry without one still reads the same operations. Rewriting spans was
rejected: it needed a new refusal and rested on the shapes the producer
publishes today.

**The document names its layer and declares the version its content needs.**
The export writes a top-level `layer`, the key, as it writes `source`:
`document_body` does not, so `viewer.json` and the capture never carry it. The
key is absent from a whole export, which is byte for byte what it was, and it
moves no version: a reader that ignores it draws the parts the document
holds. The version is read off the cut content by the existing rule, so a cut
that leaves out the only content needing a higher version declares a lower one
than the whole export (the car's brake layer: 8, the whole car: 14). The
`layers` table is gathered over the cut tree: the exported layer and every
other layer a kept part is on.

**Refusals.** A model declaring no layer, a key it does not declare (listing
the declared keys) and a layer holding no part are refused once the model is
built, before anything is written.

### Consequences

- One model serves several exhibits with one behaviour. On the car's brake
  layer: 144 of 4,201 parts, 55 of 1,291 pieces, 25 MB of 424 MB, exported in
  22 s with the parts current against 28 s for the whole car; the largest
  difference of a kept part's world matrix from the whole export's is
  4.5e-13 over four input assignments.
- The names of a cut tree differ from the whole model's wherever a group was
  joined or absorbed by the root. Driver, state and instruction ids keep the
  whole model's qualification; an app that names tree paths meets the
  difference, one that names layers, drivers and coordinates does not.
- The root of a cut document may carry operations, those of the groups it
  absorbed.
- A running model with a press or a drag on a part keeps one level the tree
  rule would otherwise join.
- An unknown key costs a build before it is refused.
- Nothing is added to `machinome develop` or `machinome snapshot`.

## References

- `machinome/core/one_layer.py`, `machinome/core/export.py`
  (`_cut_one_layer`, `ExportLayerRefused`), `machinome/core/serializer.py`
  (`layer_table`), `machinome/manager/export.py`.
- `tests/test_export_one_layer.py`, `tests/layer_export_project/`.
- The change's `evidence.md`, with the measurements on the car.
