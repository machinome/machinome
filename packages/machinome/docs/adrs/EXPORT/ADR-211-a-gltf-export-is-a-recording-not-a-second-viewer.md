# ADR-211: A glTF Export Is a Recording, Not a Second Viewer

**Status:** Proposed
**Date:** 2026-12-30
**Change:** [`export-gltf`](../../../openspec/changes/export-gltf/) (design Decision 1)
**Related to:**
- [ADR-034: Shared Node-Tree Document Schema](ADR-034-shared-node-tree-document-schema.md): the document, which this does not change
- [ADR-051: Producer-Owned Animation Time in Node-Tree Documents](ADR-051-producer-owned-animation-time-in-node-documents.md): the timeline the recording samples
- [ADR-158: An Export Records the Revision It Was Made From](ADR-158-an-export-records-the-revision-it-was-made-from.md): the record the file repeats
- [ADR-208: An Export May Hold the Parts of One Layer](ADR-208-an-export-may-hold-the-parts-of-one-layer-cut-from-the-whole-serialized-tree.md): the cut the recording follows

## Context

The published document carries unevaluated operations: a rotation's angle is an
expression that may read `$t`, a driver, a state, a joint coordinate or a shared
binding. A consumer evaluates it, which is how the viewer animates and offers
controls. Only the viewer has that evaluator.

Tools outside the project read glTF 2.0. It has no expression layer: a node's
transform is fixed or sampled. It can hold the angles a shaft took over a span,
and not that the shaft follows the crank.

## Considered Options

1. **Sample the timeline and write a recording** (proposed). Opens in any
   consumer; loses the controls.
2. Publish the expressions through a glTF extension. Keeps the behaviour, for a
   consumer that implements the evaluator; a third-party tool would have to
   write one, so the file would be glTF in name only.
3. Sample the timeline and also put the expressions in the file's extras, as
   the spike in `workflow/ongoing/game-assets.md` did. It worked there. It
   publishes the expression language to consumers with no version contract, so
   it is left for a change that needs it; nothing here prevents it.
4. Export USD or STEP instead. USD is heavier to write, STEP carries no
   animation, and neither is what a web page or a game engine reads first.

## Decision Outcome

An export may carry `model.glb`, a recording of the machine along its `$t`
timeline, in metres and Y-up. `manifest.json` remains what the machine is.

## Consequences

- Drivers, instructions, controls, a running program and a clocked machine do
  not survive as behaviour. Drivers are written at the values they hold;
  running and clocked roots are refused.
- A machine moved only by drivers is written still. Recording its instructions
  as clips is compatible with this decision and is not part of it.
- No document version moves, and no consumer of the document is affected.
- The framework gains a second artifact that must place every part where the
  document does. The proof is a test that compares the two at several instants.
