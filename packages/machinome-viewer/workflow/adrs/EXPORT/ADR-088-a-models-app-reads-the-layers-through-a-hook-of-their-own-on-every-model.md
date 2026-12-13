# ADR-088: A model's app reads the layers through a hook of their own on every model, and `useMachine()` answers only the clocked machine

**Status:** Accepted

**Date:** 2026-12-13

**Change:** [give-an-app-hooks-for-any-model](../../../openspec/changes/archive/2026-12-13-give-an-app-hooks-for-any-model/) (design Decisions 1-2)

**Amends:** [ADR-087](ADR-087-the-viewer-shows-one-declared-layer-through-the-handle.md)
(its Decision 7: `useMachine()` answered `layers`)

**Builds on:** [ADR-084](ADR-084-a-models-app-is-a-script-the-viewer-starts-inside-mount.md)
(the helper an app imports), [ADR-085](ADR-085-a-clocked-machine-notifies-a-page-on-the-mount-handle.md)
(the store over a notification, refreshed at subscription)

## Context

ADR-087 put the declared layers in `useMachine()`'s reading. But layers are a
fact of every model, and `useMachine()` refuses every model but a clocked
one. Of the four apps of the project catalogue that show layers, three could
not read them there (Faze4-Robotic-arm's and reBot-DevArm's are posed, the
Curta-Type-I-3x's is shared with a running model) and subscribed to
`onAssemblyChange` by hand; the fourth, enigma-i's, read the list there and
still subscribed by hand for the shown layer. All four kept a key and compared
`shown === layer.key`, because the handle's `navigation().layer` is a copy.
The feature was unreleased: a name the helper exports cannot change once it
is released, so this was the last moment to move it.

## Decision

**`useLayers()` answers `{layers, shown, show}` on any model, `shown` being
the list's own object; `useMachine()` answers `{bank, drawing}`.**

1. **`layers` leaves `useMachine()`** before the feature's first release.
   Its store no longer reads `viewer.layers()` and compares the bank and
   `drawing` only; its refusal, its notification and its new reading per
   notification are unchanged.
2. **`useLayers()`.** `layers` is the handle's `layers()` as it answers it;
   `shown` is the element of `layers` whose key is `navigation().layer.key`,
   or `null` for the whole machine (and `null` should a shown key ever be
   missing from the list); `show` is the handle's own `show`, refusals
   included, one function per host so its identity is stable. An app writes
   `aria-pressed={shown === layer}` and hands `shown` back to `show` as it
   is. It refuses no model: one declaring none answers
   `{layers: [], shown: null}`.
3. **The reading is replaced only when the list or the shown layer changed,**
   each by identity. Most assembly notifications are about something else (a
   focus, a hidden path: Faze4 hides and shows paths on every pick), so a
   notification that moves neither keeps the reading and re-renders nothing.
   `useMachine()` replaces its reading on every notification because a
   machine notification means the bank may have moved.
4. **The store,** one per host, shares a base with `usePose()`'s (ADR-089):
   a notification of `onAssemblyChange` marks the reading stale, and the next
   read keeps the previous reading when nothing in it differs. It re-reads at
   subscription, so a change between the first render and the subscription
   is not lost, and unsubscribes when its last component unmounts.

## Alternatives

- **Keeping `layers` in `useMachine()` beside `useLayers()`:** a clocked app
  would get two readings of one list.
- **Removing it after the release:** breaks every app that read it.
- **`shown` as `navigation().layer`'s copy:** every app would keep matching
  keys by hand.
- **`layer(key)` in the hook:** one app looks a layer up by a string with
  need, the Curta's `<select>`; `useViewer().layer(key)` answers it.
- **The name `useShownLayer()`:** names one of three members.

## Consequences

- An app shows layers the same way on a posed, a clocked and a running
  model, and is not re-rendered for the navigator's work.
- enigma-i's app, the one reader of `useMachine().layers`, must move to
  `useLayers()` before its next bundling (ADR-090).
- The order of a model's layers and the handle's types reaching a project
  stay deferred (`packages/machinome/workflow/ongoing/model-app-api.md`).

## Proof

`app/app.test.tsx` (H1, H7, L1 to L7), `tests/test_model_app.py` (B8, in
Chromium), and the mutations of the change's `evidence.md` (the copy as
`shown`, a reading replaced on every notification, no re-read at
subscription: each red).
