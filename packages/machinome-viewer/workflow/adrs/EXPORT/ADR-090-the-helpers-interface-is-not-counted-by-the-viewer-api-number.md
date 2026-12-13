# ADR-090: The helper's interface is not counted by the viewer API number, because an app carries the helper it was bundled with

**Status:** Accepted

**Date:** 2026-12-13

**Change:** [give-an-app-hooks-for-any-model](../../../openspec/changes/archive/2026-12-13-give-an-app-hooks-for-any-model/) (design Decisions 7-8)

**Builds on:** [ADR-084](ADR-084-a-models-app-is-a-script-the-viewer-starts-inside-mount.md)
(the app reaches the viewer only through the handle), [ADR-086](ADR-086-the-viewer-bundles-a-models-app-with-its-own-toolchain.md)
(the helper is bundled into each app)

## Context

`machinomeViewerApi` is the number a host reads on the mount handle
(`apiVersion`) to know which handle members and document fields it may rely
on; 31 and 32 were raised for handle members and new document fields. This
change removes `layers` from `useMachine()` (ADR-088), an incompatible
change, and adds three hooks (ADR-088, ADR-089), but adds and changes no
handle member and reads no new field. The convention also raises the number
on an incompatible interface change; the question is whose interface the
helper's is.

## Decision

**Viewer API stays 32. The helper `@machinome/viewer/app` is source bundled
into each app by `app-build.mjs`, outside the viewer's own bundle, so its
interface is the app's build input, not the handle, and no number on the
handle can describe it.**

1. **An app bundled before keeps working** against a viewer after it: its
   old helper reads `viewer.layers()` and `onMachineChange`, both still on
   the handle. enigma-i's published build shows its layer buttons as before.
2. **The break lands when an app that read `useMachine().layers` is bundled
   again** from unchanged source: `layers` is `undefined`, its first render
   throws, and the viewer refuses the app (*it failed as it rendered:* and
   the message), drawing the model with the notice. The bundler checks no
   types, so the bundling itself succeeds.
3. The pin of 32 in `src/version.test.ts`, the manual's `source_viewer_api`
   and every document pin stay.

## Alternatives

- **Raising the API to 33:** a host would read a new number on a handle that
  did not change, and an app, which carries its own helper, would learn
  nothing from it.
- **Keeping `layers` in `useMachine()` for compatibility:** two readings of
  one list for a feature not yet released (ADR-088).

## Consequences

- The helper's names are fixed by the release, not by the API number: once
  released, a change to them breaks an app at its next bundling, which no
  host can detect.
- Of the five apps of the project catalogue, all six entries (enigma-i,
  Curta-Type-I-3x, Faze4-Robotic-arm, SO-ARM100's two models,
  reBot-DevArm) bundle unchanged with the new helper; enigma-i's is the one
  that reads `useMachine().layers`, and its change to `useLayers()` is
  project work owed after integration.

## Proof

`src/version.test.ts` (the pin of 32, unchanged), and the change's
`evidence.md`: the six entries bundled with the bench's helper, the projects
left as they were.
