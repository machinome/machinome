# ADR-091: A document may name the layer it holds, the handle and the hook answer it, and its panels are not scoped

**Status:** Accepted

**Date:** 2026-12-20

**Change:** [export-one-layer](../../../openspec/changes/archive/2026-12-20-export-one-layer/) (design Decisions 1-3, 5, 6)

**Builds on:** [ADR-087](ADR-087-the-viewer-shows-one-declared-layer-through-the-handle.md)
(the document's layers and the handle's `layers()`), [ADR-088](ADR-088-a-models-app-reads-the-layers-through-a-hook-of-their-own-on-every-model.md)
(`useLayers()`), [ADR-090](ADR-090-the-helpers-interface-is-not-counted-by-the-viewer-api-number.md)
(what the API number counts); the framework's ADR-208 (the export that writes
such a document)

## Context

`machinome export --layer KEY` writes a document holding only the parts on one
layer, its tree cut and its machine whole (the framework's ADR-208). The model's
app is the same in every such export of a model and in its whole export, and
has to know which it was handed to present the right panel. The ids of the
document's drivers, states and instructions keep the whole model's
qualification, which the cut tree no longer holds: the viewer's panels read
those segments as focus paths.

## Decision

- **The document's top-level `layer`.** A non-empty string and a key of the
  document's `layers`. Any other value, a key the list lacks, or a `layer`
  without a list refuses the document before anything is drawn, as a node
  naming an unlisted key does. Additive and gated on no document version: a
  document without it is mounted as before.
- **`exported()` on the handle.** The very object `layers()` holds under that
  key, or `null` for a whole document. It follows a republish and needs no
  tree, so it never throws.
- **`exported` from `useLayers()`.** The same object; the reading is replaced
  when the list, the shown layer or the exported layer changes, by identity.
- **The panels of a one-layer document are not scoped.** The posed, running
  and clocked panels list every input, instruction, state readout and clock,
  each labelled by its whole id, whatever the focus, and offer no descent.
  The breadcrumb still returns to the root. A whole document's panels are
  unchanged, and a model with an app shows none.
- **Viewer API 33.** A handle member and a document field are what the number
  counts; the helper's `exported` is not counted (ADR-090). The document
  versions read stay 1 to 14.

## Alternatives

- A layer read from the page's address or a mount option: the export would not
  say what it holds, and two pages could disagree about one document.
- Offering only the descents whose path the cut tree holds: every input
  qualified under a joined or absorbed group would be reachable by no gesture.
- Matching id segments to joined names by splitting at ` · `: it guesses at
  names a project may write, and fails at the root, whose absorbed name is
  gone.

## Consequences

- A reader before API 33 ignores `layer` and draws the cut tree, which is the
  exhibit; its handle has no `exported()`.
- A one-layer export of a model without an app shows a long flat list of
  inputs. No project has one today; the pilot was told of the behaviour and
  did not choose it.
- The viewer does not check that every part of a one-layer document is on its
  layer: the producer guarantees it.

## Proof

`src/layers.test.ts` V12 to V17, `src/app.test.ts` V18, `src/tree.test.ts` T1,
`app/app.test.tsx` L8, `src/controls.test.ts` K1, `src/runControls.test.ts`
K2, `src/clockedControls.test.ts` K3, `src/version.test.ts`; the framework's
`tests/test_export_one_layer.py` X1 and X2 in Chromium; the Pobeda car's brake
layer opened in Chromium (`exported()` answering `braking`, the list's own
object, no page error), recorded in the framework change's `evidence.md`.
