# ADR-089: A posed model's app reads its drivers through `usePose()` and plays its instructions through `usePlayer()`, and `usePlay()` stays clocked-only

**Status:** Accepted

**Date:** 2026-12-13

**Change:** [give-an-app-hooks-for-any-model](../../../openspec/changes/archive/2026-12-13-give-an-app-hooks-for-any-model/) (design Decisions 3-5)

**Builds on:** [ADR-084](ADR-084-a-models-app-is-a-script-the-viewer-starts-inside-mount.md)
(the helper and its refusal at render), [ADR-088](ADR-088-a-models-app-reads-the-layers-through-a-hook-of-their-own-on-every-model.md)
(the store kept until what it holds changes)

## Context

The helper served a clocked model only: `useMachine()` and `usePlay()`
refuse every other kind. The three posed apps of the project catalogue,
Faze4-Robotic-arm, SO-ARM100 (two models, one app) and reBot-DevArm, each
wrote the same code against the handle: read every driver through
`driver(id)` and `onDriverChange`, coalesced to one render per animation
frame, read again after their own `setDriver`; and play an instruction
through `trigger`, keeping its handle to stop it and to cancel it on unmount,
with a flag to learn after the await whether they had stopped it. Faze4 and
reBot had each named that code `usePlayer`.

## Decision

**`usePose()` answers a posed model's driver values; `usePlayer()` answers
`{playing, play, stop}`; each refuses at render every model that is not
posed (neither `machine()` nor `run()`), with `this model is not posed; ...`
naming itself.**

1. **Values only.** `usePose()` answers every declared driver, by id, with
   the value `driver(id)` answers in native units, frozen, the same object
   between two changes. No setter and no clamping: each app clamps to its
   own policy before `setDriver` (two to ranges they keep, one to the
   declared ranges), the handle's `range` never clamps, and `setDriver`
   announces synchronously, so the next render already has the value. The
   declarations stay with `useViewer().drivers()`.
2. **Two subscriptions.** The store hears `onDriverChange` and
   `onAssemblyChange`, because a republish reconciles the drivers (a new
   one at its default, a removed one gone) and announces no driver change;
   only the assembly notification follows it. A notification marks the
   reading stale; the next read replaces it only when an id or a value
   differs (`Object.is`). A played frame sets every value before announcing
   any, and React batches what the store schedules within one task, so a
   frame moving several drivers renders the app once, with no coalescer.
3. **One player per call of the hook.** The handle has no reading of what
   is playing, so the player knows only the plays it started: `playing` is
   the instruction this call started and that is still playing, `null`
   between two plays of a sequence, a play started elsewhere not reported.
   An app calls the hook once and passes the player down. `play` and `stop`
   are stable; the object holding them is new each render.
4. **`play(name)` answers `Promise<'ended' | 'stopped'>`.** It calls the
   handle's `trigger`; a refused name throws the handle's own error at once
   and changes nothing. `'stopped'` means this player stopped the play: its
   `stop()`, a later `play`, or the component going away. `'ended'` means
   anything else: the play landed, or its drivers were taken over from
   outside, which the handle's `done` does not tell apart and the hook does
   not pretend to; it never says "landed". An app that needs the targets
   reached checks them, as Faze4 does. A string union reads at a sequence's
   call site as what it means: `if ((await play(name)) === 'stopped') return;`.
5. **A new play stops the one before,** cancelled after the new `trigger`
   succeeded, so a refused name stops nothing; a replaced play's `done`
   leaves `playing` as it is.
6. **The component going away** marks the current play stopped and cancels
   it, and sets no state. A `play` asked after that (a sequence resuming
   after its pause) starts nothing, calls no `trigger` and answers a promise
   resolved `'stopped'`, whatever the model has become; `stop()` then does
   nothing. Presence is set by the hook's effect, so a development
   double-invocation leaves it present, and it starts present, so a child's
   effect can already play.
7. **`usePlay()` stays clocked-only.** `trigger` answers a different thing on
   each kind: a `ClockedRequest` reported through the bank and `drawing`, a
   posed `{done, cancel}` that nothing else reports, a running promise of
   outcomes. One hook over the three would answer a union an app takes
   apart by kind and change `usePlay()`'s callers' types. A clocked app
   knows what plays from `drawing`, which is why `usePlayer()` keeps
   `playing` and `usePlay()` does not. Each hook refuses the other's kind by
   name at the first render, so their two-letter difference does not pass
   silently.

## Alternatives

- **A setter in `usePose()`:** every app would wrap it in its own clamp, as
  it wraps `setDriver`.
- **The name `useDrivers()`:** the handle's `drivers()` answers the
  declarations; one word would mean two things on one page.
- **`useTrigger()`:** the hook answers more than the verb.
- **A boolean answer of `play`:** the reader must recall which way it runs,
  and `await play(name)` as a condition reads as "it succeeded".
- **A player per host:** two components would each believe they own the
  other's play.
- **A progress or a sequence in the player:** the sequence, its pause and
  its messages are each app's own.

## Consequences

- A posed app's reading and playing become one hook call each; what an app
  keeps of its own (Faze4's move timing and `landed`, SO-ARM100's
  demonstration loop and its check for a stop in its pause, reBot's
  animation) stays its own.
- A stop made in an app's pause between two plays reaches no play; the app
  keeps its own check for it.
- A hook for a running model is deferred
  (`packages/machinome/workflow/ongoing/model-app-api.md`).

## Proof

`app/app.test.tsx` (P1 to P7, Q1 to Q8), `tests/test_model_app.py` (B8, in
Chromium, a posed fixture app playing `Turn` to 90), and the mutations of
the change's `evidence.md` (one subscription, an uncompared reading, a
clamp, cancelling before `trigger`, no cancel on unmount, either answer
always: each red).
