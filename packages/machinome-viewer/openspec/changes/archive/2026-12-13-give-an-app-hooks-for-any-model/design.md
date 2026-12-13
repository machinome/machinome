## Context

The helper `@machinome/viewer/app` is `widget/app/index.tsx`, outside `src/`, so the viewer's own bundle and its currency never read it (`show-a-models-own-app` design Decision 7). It is bundled into each app by `app-build.mjs` with the app's own sources and React; an app reaches the viewer only through the mount's handle, which the helper wraps. Today it exports `Viewport`, `useViewer`, `useMachine`, `usePlay` and the types `MachineReading` and `Layer`. `useMachine()` keeps one store per host (`MachineStore`, a `WeakMap` keyed by the host) over `onMachineChange`, replaces its frozen reading on every notification, re-reads at subscription so a change between the first render and the subscription is not lost, and refuses at render, by throwing `AppRefusal`, which the error boundary passes to the viewer verbatim (`app/host.tsx` 27-57). `show-only-a-layer` (design Decision 7) added `layers` to that reading, read from `viewer.layers()` and compared by identity.

What the handle offers that the new hooks read, all present at API 32 and unchanged here:

- Layers: `layers()` answers a frozen array of frozen `{key, label}`, the same array and objects until a document whose list differs is installed; `navigation().layer` answers a **copy** `{key, label}` of the shown layer or `null` (`src/assembly.ts` 28-32, 48-53); `show(layer | null)` matches by key, refuses a string by name, and notifies `onAssemblyChange` once per accepted call (`src/viewer.ts` 2922-2941). `onAssemblyChange` is also notified by `setRoot`, `setVisible` and every republish, once, after the drivers, the layers and the shown layer are reconciled (`viewer.ts` 2875-2902).
- Drivers: `drivers()` answers copies of the declarations; `driver(id)` a value in native units; `setDriver` announces to `onDriverChange` synchronously when the value changes (`src/drivers.ts` 197-212); a played ramp sets every value it moves for the frame first and then announces each (`drivers.ts` 236-257). A republish reconciles the table (`drivers.ts` 150-165), keeping the values of the drivers it still declares and giving a new one its default, and announces **nothing**; only `onAssemblyChange` hears it.
- Instructions: on a posed model `trigger(name)` answers `{done, cancel}` (`drivers.ts` 26-30, 261-289): `done` resolves when every driver the play moves has landed, been cancelled, or been taken over by a later `trigger`, the three alike; `cancel()` stops the play's own ramps where they stand and resolves `done`. An undeclared name throws `no instruction '<name>' in this document; declared: <names>`. On a clocked model the handle's `trigger` throws, naming `machine().trigger` (`viewer.ts` 2966-2981); a running model plays through `run().trigger`, a promise of outcomes.
- Kind: `machine()` is non-null exactly for a clocked model and `run()` exactly for a running one (`viewer.ts` 351-359, 3051-3054); a model with neither is posed (the manual's `reference/viewer/compatibility.rst`: "a document with neither is posed").

The five apps are listed with the commits they were read at in `evidence.md`.

## Goals / Non-Goals

**Goals:**

- Before the release, the one name the helper exports that is in the wrong place, `useMachine().layers`, is moved to a hook every model can use, and that hook answers the shown layer so no app subscribes or matches keys by hand.
- A posed model's app reads its drivers and plays its instructions with one hook each, replacing the code three apps wrote alike.
- Every member a hook answers is one at least one of the five apps uses today (the tables in Decisions 2, 3 and 4).

**Non-Goals:**

- A hook for a running model (one project, the Curta's `app/running.ts`, is not evidence of what a second would need), a way for a model to hand its app data, the order of a model's layers, and the handle's types reaching a project: all recorded for later in `packages/machinome/workflow/ongoing/model-app-api.md`.
- A setter in `usePose()`, the drivers' declarations in it, a progress or a sequence in `usePlayer()`, `layer(key)` in `useLayers()` (Decisions 2-4 say why).
- Any change to the handle, to `useViewer()`, `<Viewport/>`, `usePlay()`, the `App` declaration, the bundle contract (`contract: 1`) or what a document carries.

## Decisions

### 1. `layers` leaves `useMachine()`

`useMachine()` answers `{bank, drawing}`, as `show-a-models-own-app` first made it. `MachineStore.read()` stops reading `viewer.layers()`, and `sameReading` compares the bank and `drawing` only. The refusal, the notification it follows and the identity rule (a new reading per notification) are unchanged.

Why it is the breaking change that must precede the release: layers are a fact of every model, and a hook that refuses every model but a clocked one is the wrong place to read them. Three of the four apps that show layers could not read them there (Faze4's and reBot's are posed, the Curta's is shared with a running model) and subscribed by hand; the fourth, the Enigma's, read the list there and still subscribed by hand for the shown layer. Leaving `layers` in `useMachine()` beside `useLayers()` would give a clocked app two readings of one list; removing it after the release would break every app that read it. The cost now is one app, the Enigma's, two lines (Decision 10).

### 2. `useLayers()`: the layers, the shown one, and `show`, on any model

```ts
export interface LayersReading {
  /** The layers the document declares, as the handle's `layers()` answers them. */
  readonly layers: readonly Layer[];
  /** The layer shown, as the object `layers` holds, or null for the whole machine. */
  readonly shown: Layer | null;
  /** The handle's `show`: one of `layers`, or null for the whole machine. */
  show(layer: Layer | null): void;
}
export function useLayers(): LayersReading;
```

**`shown` is the declared object, not `navigation().layer`.** The handle reports the shown layer as a copy, so that the navigation state is a serializable snapshot (`assembly.ts` 28-32). An app that keeps that copy cannot compare it with a layer of the list, which is why all four apps keep a key and compare `shown === layer.key`. The hook does the matching once: `shown` is the element of `layers` whose key is `navigation().layer.key`, or `null` when no layer is shown. The handle reconciles the two in the same republish (a shown layer the new document no longer declares is reset to the whole machine, `layers` spec "A republished document keeps the shown layer it still declares"), so a shown key is always in the list; should it ever not be, the hook answers `null`. So an app writes `aria-pressed={shown === layer}` and hands `shown` back to `show` as it is.

**`show` is in the hook** because every app that reads the shown layer also shows one (Enigma `LayerBox.tsx:30, 35`; Curta `Views.tsx:28`; Faze4 `index.tsx:174, 204`; reBot `index.tsx:82`), and the object it takes is the one the hook answers. It is the handle's own `show`, refusals included (a string, an unknown key), wrapped once per host so its identity is stable. It changes nothing else: after it the hook re-renders the app because the handle notifies, not because the hook set anything.

**Not in the hook: `layer(key)`.** One app looks a layer up by key with genuine need, the Curta, whose `<select>` gives a string (`Views.tsx:28`); reBot's call (`index.tsx:82`) looks up an object it already holds. The handle answers it through `useViewer().layer(key)`, which the Curta keeps. Ruled by the reviewer (proposal "Review").

**The store.** One per host, subscribed once to `onAssemblyChange`. On each notification it reads `viewer.layers()` and `viewer.navigation().layer` and replaces the frozen reading **only when the list (by identity) or `shown` (by identity) changed**; a notification of a focus or a hidden path, which moves neither, keeps the reading, so the app is not re-rendered for the navigator's work. This differs from `useMachine()`, which replaces its reading on every notification: a machine notification means the bank may have moved, whereas most assembly notifications are about something else (Faze4 hides and shows paths on every pick, `index.tsx` 160-190). As `useMachine()`'s does, it re-reads at subscription and calls back if the reading changed since the first render. It unsubscribes when the last component using it unmounts.

**No refusal.** Every model answers `layers()` and `navigation()`; a model that declares none answers `{layers: [], shown: null}` and the Curta's `Views.tsx:21` shows nothing, as today.

Every member, and where an app uses it today:

| Member | Used by |
| --- | --- |
| `layers` | Enigma `index.tsx:21`, `LayerBox.tsx:33`; Curta `Views.tsx:14, 19, 21, 31`; Faze4 `index.tsx:84, 99`; reBot `index.tsx:51, 74` |
| `shown` | Enigma `LayerBox.tsx:18-22, 30, 34`; Curta `Views.tsx:12-13, 18, 25`; Faze4 `index.tsx:85, 98, 173`; reBot `index.tsx:52, 73` |
| `show` | Enigma `LayerBox.tsx:30, 35`; Curta `Views.tsx:28`; Faze4 `index.tsx:174, 204`; reBot `index.tsx:82` |

### 3. `usePose()`: a posed model's driver values

```ts
export type Pose = Readonly<Record<string, number>>;
export function usePose(): Pose;
```

It answers every driver the document declares, keyed by its id, with the value `driver(id)` answers (native units), frozen. The app re-renders after every change of a value, whoever made it: the app's own `setDriver`, a played instruction's ramp, a host script, another subscriber, a republish that adds, removes or re-defaults a driver. Between two changes it gets the same object.

**Values only.** All three apps read values (the table below). None needs a setter from the hook: each wraps `setDriver` in its own clamp, two of them to ranges the app keeps (Faze4 `CONTROL_RANGE`, `arm.ts:96-103`; reBot `clamp`, `arm.ts:17-20, 44`) and one to the declared ranges (SO-ARM100 `inputs.ts:72-79`); clamping is the app's policy, since the handle's `range` never clamps, and a setter in the hook would be wrapped by each app the same way. What the hook removes is the re-read each setter makes after `setDriver` (`arm.ts:104`, `inputs.ts:80`, reBot `arm.ts:45`): `setDriver` announces synchronously, so the next render already has the value. The declarations are not answered either: one app reads them, SO-ARM100's ranges, once (`inputs.ts:45-50, 55`), and `useViewer().drivers()` answers them.

**The store.** One per host, subscribed once to `onDriverChange` and once to `onAssemblyChange` (a republish reconciles the drivers and announces no driver change; only the assembly notification follows it). A notification marks the reading stale; `getSnapshot` reads every declared driver when stale and replaces the frozen reading only when an id or a value differs (`Object.is`). A played frame sets every value it moves before it announces any (`drivers.ts` 238-252), so the first announcement already reads the whole frame and the others find nothing new. React batches the updates a store schedules within one task, so a frame that moves six drivers renders the app once; the three apps coalesced to one render per animation frame by hand for the same reason (Faze4 `arm.ts:74`, SO-ARM100 `inputs.ts:64`, reBot `arm.ts:32`). That the batching holds for notifications from outside a React event (a ramp in the render loop) is tested (P2), not assumed; if it does not, the applier reports it rather than adding a frame coalescer the design did not choose.

**On a model that is not posed it refuses the app**, at render, as `useMachine()` does: `this model is not posed; usePose() reads a posed model's drivers`. A model is posed when `machine()` and `run()` are both `null`. A republish that turns the model into another kind refuses at the next render, the store answering until then.

Faze4's listener also measures each joint's last move from the timing of its changes (`arm.ts:64-73`, a quiet spell of 400 ms ending a move); that is the app's own and stays its own subscription. The hook replaces the reading around it.

| Member | Used by |
| --- | --- |
| the values | Faze4 `arm.ts:39, 52, 59-80, 104`; SO-ARM100 `inputs.ts:39-43, 54, 56-70, 80`; reBot `arm.ts:15, 23, 26-38, 45` |

### 4. `usePlayer()`: playing a posed model's instructions

```ts
export interface Player {
  /**
   * The instruction this call of the hook started and that is still playing, or null.
   * Null between two plays of a sequence. A play started elsewhere (the handle's
   * `trigger`, another component's `usePlayer()`, a script on the page) is not reported.
   */
  readonly playing: string | null;
  /**
   * Play a declared instruction through the handle's `trigger`, stopping the one this
   * player started before. Resolves 'stopped' when this player stopped the play (its
   * `stop()`, a later `play`, the component going away), and 'ended' otherwise: the play
   * landed, or its drivers were taken over from outside, which are not told apart.
   * A refused instruction throws the handle's own error and changes nothing.
   */
  play(name: string): Promise<'ended' | 'stopped'>;
  /** Stop the instruction this player is playing, where its drivers stand. */
  stop(): void;
}
export function usePlayer(): Player;
```

- `play(name)` calls the handle's `trigger(name)`. If it throws (an undeclared instruction), the error is the handle's own, thrown from `play` synchronously, and nothing changes: what was playing goes on playing. Otherwise the play this hook started before, if it is still playing, is marked stopped by this player and cancelled (after the new one started, so a refused name stops nothing; its ramps on the drivers the new play moves were already taken over, and `cancel()` stops only its own); `playing` becomes `name`; and `play` returns a promise that resolves when the play's `done` resolves, with the play's answer.
- **The answer.** `'stopped'` when this player stopped the play while it was the hook's current play: by `stop()`, by a later `play` on the same hook (whether or not the new play had already taken over every driver of the old one), or by the component going away. `'ended'` in every other case: the play landed, or its drivers were taken over from outside the hook (a direct `trigger` on the handle, another component's `usePlayer()`, a script on the page). The handle's `done` resolves alike for a landing and a take-over and the hook does not pretend to tell them apart; an app that needs to know whether the targets were reached checks them itself, as Faze4 does (`Moves.tsx:24-25, 72-75`, `landed`). The hook is the one party that knows it stopped a play, so the answer is exactly that knowledge.
- **Why a string union and not a boolean.** The answer is read at the call site of a sequence's loop, where it must read as what it means: `if ((await play(name)) === 'stopped') return;`. A boolean would make the reader recall whether `true` means "ended" or "stopped", and `await play(name)` used as a condition reads as "it succeeded", which is not what the hook knows.
- When a play's `done` resolves, and it is still the hook's current play, `playing` becomes `null`, re-rendering the app. A play replaced by a later one changes nothing when its `done` resolves; its promise resolves `'stopped'`.
- `stop()` marks the current play stopped and cancels it, if any; `playing` becomes `null` at once; its promise resolves `'stopped'` when its `done` resolves, which `cancel()` makes immediate.
- Unmounting the component marks the current play stopped and cancels it; its promise resolves `'stopped'`. The hook sets no state after the unmount.
- `play(name)` called after the unmount (a sequence that pauses between two plays, as SO-ARM100's demonstration does, `Poses.tsx:55`, and then plays the next) starts nothing: it does not call the handle's `trigger`, so it does not validate the name either, and it answers a promise resolved `'stopped'`, the answer of a play the unmount cancelled, so the sequence's loop ends on it; otherwise it would start ramps that nothing cancels. `stop()` after the unmount does nothing. The hook knows the component is present from its effect, which marks it present when it runs and gone when it cleans up, so React's development double-invocation of effects leaves it present; it starts present, so a child's effect, which runs before the hook's, can already play.
- On a model that is not posed it refuses the app at render: `this model is not posed; usePlayer() plays a posed model's instructions`; `play` called after a republish turned the model into another kind throws the same sentence and starts nothing, as `usePlay()`'s callback does.

**What `playing` is and is not.** It is the name of the instruction this call of the hook started and that is still playing. It is `null` between two plays of a sequence, since the sequence is the app's and not the hook's. A play started through `useViewer().trigger`, by another component's `usePlayer()` or by a script on the page is not reported: the handle has no reading of what is playing, and the hook knows only the plays it started. The player's state is therefore per call of the hook, per component, not per host as the stores of `useLayers()` and `usePose()` are: every app that plays calls it once at its top and passes it down (Faze4 `index.tsx:82, 249, 271` hands the `player` its own hook answers to `HomeBar` and `MoveList`, reBot `index.tsx:50, 152` to `Poses`; SO-ARM100 plays from one component, `Poses.tsx`), so one call is one player.

Sequences, their progress, the pause between two plays, timing, `landed` and the message an app shows are the app's (Faze4 `Moves.tsx:14, 24-25, 31-32, 35, 48-87`; SO-ARM100 `Poses.tsx:28, 45-61`; reBot `Poses.tsx:13, 20-22, 28-29`).

**Why `usePlay()` is not widened.** `trigger` answers three different things on the three kinds: a clocked `machine().trigger` answers a `ClockedRequest` synchronously, its transition drawn and reported through the bank and `drawing`; a posed `trigger` answers `{done, cancel}` and nothing else reports the play; a running `run().trigger` answers a promise of outcomes. One hook over the three would answer a union an app must take apart by kind, and `usePlay()`'s callers (the Enigma, the calculator fixture) would change type. A clocked app already knows what is playing from `drawing`; a posed app has no such reading, which is why `usePlayer()` keeps `playing` and `usePlay()` does not.

Every member, in the hook's own sense, and where an app uses it today:

| Member | Used by |
| --- | --- |
| `playing`, the name of the one instruction this player started | reBot only: `Poses.tsx:12, 23, 32` (set to `{name, began, seconds}` before the trigger, cleared after), read as the name to mark the button, `Poses.tsx:50-51`, and as "something plays" to disable the buttons and enable Stop, `Poses.tsx:52, 65`, and the other controls, `index.tsx:98`. Faze4's `playing` (`Moves.tsx:14, 31, 61`) and SO-ARM100's (`Poses.tsx:28, 36, 49, 59`) are a sequence's, not the hook's: they stay the apps' own |
| `play` | Faze4 `Moves.tsx:64-66`; reBot `Poses.tsx:25-27`; SO-ARM100 `Poses.tsx:42, 52-53` |
| the `'stopped'` answer | Faze4 `Moves.tsx:34, 39, 48, 68-71, 92` (the `stopped` ref, set by its `stop` and by the unmount, read after the awaited play); SO-ARM100 `Poses.tsx:29, 33, 47, 54` (`run.stopped`, set by its `stop`, read after each awaited play) |
| `stop` | Faze4 `Moves.tsx:91-94`; reBot `Poses.tsx:38`; SO-ARM100 `Poses.tsx:31-37` |
| a new `play` stops the one before | SO-ARM100 `Poses.tsx:41, 46` (`stop()` before a pose's `trigger` and before the demonstration; what it stops is the demonstration, since a single pose's play keeps no handle, `Poses.tsx:42`) |
| cancelled on unmount | Faze4 `Moves.tsx:37-44`; reBot `Poses.tsx:16`; SO-ARM100 `Poses.tsx:38` |
| a refusal thrown as the handle's own error | Faze4 `Moves.tsx:81-82`; reBot `Poses.tsx:28-29` |

What each keeps of its own: Faze4 the sequence and its progress (`Moves.tsx:14, 31, 50-61, 76, 84-85`), the frame ticker (`Moves.tsx:35, 41, 51-55, 84`), `landed` (`Moves.tsx:24-25, 72-75`) and the messages (`Moves.tsx:32, 49, 69, 73, 78-82`); SO-ARM100 the demonstration's loop and its `playing` (`Poses.tsx:28, 45-61, 75-76`), the pause between two plays (`Poses.tsx:55`) and the check that a stop came during that pause (`Poses.tsx:51`), the one moment no play of the hook is running; reBot the lookup of its moves (`Poses.tsx:20-21`), the button's animation from the move's own seconds (`Poses.tsx:51`) and the message (`Poses.tsx:13, 22, 28-29`).

### 5. The names

The helper's names mirror the handle: `useMachine` its `machine()`, `useViewer` the handle itself, `usePlay` the verb of the panel's button. The reviewer ruled these names (proposal "Review"):

- **`useLayers()`**, mirroring `layers()`; it answers the list first. Considered: `useShownLayer()` (names one of three members).
- **`usePose()`** for the values. The posed model is the kind this serves, and the three apps call what it answers a pose (Faze4 `arm.ts:15, 52`, reBot `arm.ts:13, 23`; SO-ARM100's comment, `inputs.ts:8`). **Runner-up: `useDrivers()`**, rejected because the handle's `drivers()` answers the *declarations*, and a hook of that name answering values would give one word two meanings on the same page. Also considered: `useDriverValues()` (accurate, long).
- **`usePlayer()`** for playing. It answers a player, `{playing, play, stop}`, and it is the name Faze4 and reBot gave the hook they wrote. **Runner-up: `useTrigger()`**, mirroring the handle's `trigger`, rejected because the hook answers more than the verb. The risk of `usePlayer()` is its closeness to `usePlay()`; each refuses the other's kind of model by name at the first render, so a mix-up does not pass silently.

### 6. What does not change

`useViewer()`, `<Viewport/>`, `usePlay()` (and its refusal), `useMachine()`'s refusal, notification and members other than `layers`, `start`, the error boundary, the `AppHost` and `contract: 1`, the bundler and what it lets an app import, the handle and its API, what a document carries. The `Layer` type stays exported; `MachineReading` loses `layers`; `LayersReading`, `Pose` and `Player` are added.

### 7. Viewer API stays 32

`machinomeViewerApi` is the number a **host** reads on the mount handle (`apiVersion`) to know which handle members and document fields it may rely on. API 31 (`show-a-models-own-app` design Decision 13) and 32 (`show-only-a-layer` design Decision 10) were raised because the handle gained members (`onMachineChange` and `drawing()`; `layers()`, `layer(key)`, `show()`) and the viewer read new document fields. This change adds and changes no handle member and reads no new field; the new hooks call only members the handle has had since API 32. The project's convention also raises the number on an incompatible interface change, and removing `layers` from `useMachine()` is one, but of the helper, which no host reads: an app carries the helper it was bundled with (Decision 8), so no number on the handle could tell an app or a host anything about it. `src/version.test.ts`'s pin of 32 stays, and so do the manual's `source_viewer_api` and every document pin.

### 8. The helper is bundled into each app

`app-build.mjs` bundles the helper's source with the app, so an app built before this change keeps the old helper until it is bundled again. Two consequences:

- **An app bundled before the change keeps working** against a viewer after it: the old helper reads `viewer.layers()` and `onMachineChange`, both still on the handle. The Enigma's published build (and any export of it) shows its layer buttons as before.
- **The break lands when the app is bundled again**, from its unchanged source, with the new helper: `useMachine()` answers no `layers`, so the Enigma's `LayerBox` receives `undefined` and fails at its first render (`layers.length`, `LayerBox.tsx:28`), and the viewer refuses the app with *it failed as it rendered:* and the TypeError's message, drawing the model with the notice. The bundler checks no types (`show-a-models-own-app` "Rulings": no type check of an app's sources), so the bundling itself succeeds. Task 6.1 bundles the Enigma's app unchanged to confirm that it bundles, and records the exact behaviour.

Since the feature is unreleased, the Enigma's app is the only one affected; changing it is project work, owed after integration (Decision 10).

### 9. Tests, red first

Widget (vitest, jsdom, real React), `app/app.test.tsx`, run alone from `widget/`. The fake host grows the members the hooks read: `run()` (a kind option `'posed' | 'clocked' | 'running'`, default clocked as today), `navigation()`, `onAssemblyChange`, `show` (recording its argument and notifying), `drivers()`, `driver(id)`, `setDriver` (announcing synchronously when the value changes), `onDriverChange`, `trigger(name)` answering `{done, cancel}` with `done` resolved by the test or by `cancel`, and throwing for an undeclared name. The new hooks are read through the module's namespace (`import * as helper from './index'`) so the file loads on the base.

- **H1** (restated): `useMachine()`'s reading after a notification equals `{bank, drawing}` exactly. **H7** (restated): `useMachine()` answers no `layers` key, on a document declaring two layers. Red on the base: the reading carries `layers`.
- **L1** on a posed host: `useLayers()` answers the handle's list (by identity) and `shown: null`; after the handle shows `electrical` and notifies, `shown` is the very object `layers[0]`, and after `show(null)` it is `null`. **L2** a notification that moves neither the list nor the shown layer (a hidden path) gives the same reading and no render with a new one. **L3** a republish that relabels the shown layer gives a new list and `shown` the new object; one that drops it gives `shown: null`. **L4** the hook's `show(layer)` calls the handle's `show` with that object, and its refusal of a string is the handle's own error. **L5** a change between the first render and the subscription is not lost. **L6** the same hook on a clocked host and on a running host answers without refusing. **L7** unmounting unsubscribes. Red on the base: `useLayers` is not exported (`helper.useLayers is not a function`).
- **P1** on a posed host: `usePose()` answers every declared driver's value, frozen; a driver notification re-renders with the new value; an assembly notification that changes no value keeps the reading. **P2** three drivers moved and announced from outside a React event (as a ramp frame) give one render and one new reading. **P3** `setDriver` in a click handler: the render that follows shows the new value with no read by the app. **P4** a republish that adds a driver, followed by an assembly notification only, gives a reading with its default. **P7** a republish that removes a driver, followed by an assembly notification only, gives a reading without it. **P5** a change between the first render and the subscription is not lost. **P6** on a clocked host and on a running host the app is refused with the sentence of Decision 3. Red on the base: not exported.
- **Q1** on a posed host: `play('Reach')` calls `trigger('Reach')` and the app renders `playing === 'Reach'`; the test resolving `done` renders `playing === null`, and `play`'s promise resolves `'ended'`. **Q2** `stop()` cancels the play and renders `null`, and `play`'s promise resolves `'stopped'`. **Q3** `play('Stand')` while `Reach` plays: `trigger('Stand')` is called before `Reach`'s `cancel`, `playing` is `Stand`, `Reach`'s promise resolves `'stopped'`, and `Reach`'s `done` resolving leaves `playing` `Stand`; `Stand`'s promise is unaffected, and resolves `'ended'` when its own `done` resolves. **Q4** `play('Nope')` throws the handle's own error, `playing` is unchanged and the current play is not cancelled. **Q5** unmounting cancels the current play and its promise resolves `'stopped'`, with no warning of a state set after the unmount. **Q6** on a clocked and on a running host the app is refused with the sentence of Decision 4; on a posed host turned clocked by a republish, `play` throws that sentence and calls no `trigger`. **Q7** a `trigger` made directly on the handle while this hook plays nothing leaves `playing` `null`; and a play of the hook whose drivers are taken over by a direct `trigger` on the handle (the fake resolving the first play's `done`) resolves `'ended'`, and `playing` becomes `null`. **Q8** after unmounting, `play('Reach')` calls no `trigger` and its promise resolves `'stopped'`; `stop()` does nothing. Red on the base: not exported.
- H2-H6 unchanged and green throughout.

`npm run typecheck:app` (`tsc --noEmit -p tsconfig.app.json`, which checks `app/` without its tests) must pass after the change; it reads no test, so it is a check of the helper's types, not red-first evidence.

Python, `packages/machinome-viewer/tests/`:

- **B8**, `tests/test_model_app.py`, in Chromium as B1-B7: a new fixture app `tests/fixtures/posed-app/` (written for this package, under its licence; its `README.md` says what it shows) over a temporary copy of the posed build `tests/fixtures/marked/` (document version 2, driver `angle`), the copy's `manifest.json` given by the test an instruction `Turn` (`targets {angle: 90}`, a short duration) and two layers on its nodes, as B7 gives the calculator's layers. The app renders the angle from `usePose()`, a `Turn` button from `usePlayer()` disabled while `playing`, and a button per layer from `useLayers()` with `aria-pressed={shown === layer}`. Checked: clicking `Turn` disables it, and once it is enabled again the readout reads 90; a page script's `setDriver('angle', 30)` is followed by the readout; a page script's `show(layer('…'))` presses that layer's button and `show(null)` the whole machine's. Red on the base: the bundle refuses or the app is refused (the hooks do not exist); the test records which. Skips as B1 does. If `marked` does not admit an instruction added this way, the applier stops and reports instead of choosing another fixture.
- **`tests/test_documentation.py`**: a new `test_the_apps_hooks_are_documented` (Decision 11) red on the base; in `test_layers_are_an_unreleased_source_capability`, the assertions `'{bank, drawing, layers}' in app.rst` and `'useMachine()' in howto` (for `show-a-layer.rst`) are restated to `{bank, drawing}` and `useLayers()`, red on the base because the pages say the old.

### 10. Validation owed in the projects

Project sources are not copied into this repository. After the pilot integrates the change, each app's own repository replaces its hand-written code by a hook as follows; that is the proof in the originating projects and is not part of this change:

| App | File | Lines today | Hook |
| --- | --- | --- | --- |
| Enigma | `simulation/app/index.tsx` | 21 (`layers` from `useMachine()`), 43 | `useLayers()` |
| Enigma | `simulation/app/LayerBox.tsx` | 18-22, 30, 34-35 | `useLayers()` |
| Curta | `simulation/app/Views.tsx` | 11-20 (28 keeps `useViewer().layer(key)`) | `useLayers()` |
| Faze4 | `simulation/app/index.tsx` | 84-85, 94-102, 173-176, 204-205 | `useLayers()` |
| Faze4 | `simulation/app/arm.ts` | 39, 52, 59-63, 74-79, 104 (the move timing, 64-73, stays) | `usePose()` |
| Faze4 | `simulation/app/Moves.tsx` | 33-34, 39-40, 48, 64-71 (the trigger, the handle and the `stopped` check become `if ((await play(name)) === 'stopped')`), 91-94 (its `stop` becomes the hook's); its own `playing` (the sequence and its progress), the frame ticker, `landed` and the messages stay | `usePlayer()` |
| SO-ARM100 | `simulation/app/inputs.ts` | 39-43, 54, 56-70, 80 | `usePose()` |
| SO-ARM100 | `simulation/app/Poses.tsx` | 29, 34, 38, 42, 52-54 (the handle kept, the cancel on unmount, the pose's trigger, and the `run.stopped` check after each awaited play, which becomes `if ((await play(name)) === 'stopped') return;`); the demonstration's loop and its `playing` (28, 45-61, 75-76), the pause (55) and the flag that catches a stop made during the pause (51) stay | `usePlayer()` |
| reBot | `simulation/b601_rs/app/index.tsx` | 51-52, 69-77, 82-83 | `useLayers()` |
| reBot | `simulation/b601_rs/app/arm.ts` | 15, 23-38, 45 | `usePose()` |
| reBot | `simulation/b601_rs/app/Poses.tsx` | 12, 14, 16, 23-27, 30-32, 38 (the handle, its `playing`, which becomes the hook's name, read at 50-52 and 65 as `playing === move.name` and `playing !== null`, the cancel on unmount, `stop`); its own `play` keeps the lookup of its moves (20-21) and the message (13, 22, 28-29), and the button's animation (51) stays | `usePlayer()` |

Within the cycle, the proof is the fixture apps and fakes of Decision 9, shaped like those uses, and task 6.1, which bundles the five apps unchanged (six entries: SO-ARM100 has two models) with the bench's toolchain into a temporary directory outside every repository, reading each project read-only.

### 11. The manual and the changelog

Under the workspace's `skills/write-the-manual/SKILL.md`, every change a fact replaced in place:

- `docs/reference/viewer/app.rst`: the helper offers seven names (the import line lists them); `useMachine()` returns `{bank, drawing}`; new entries `useLayers()`, `usePose()`, `usePlayer()` with what each answers, when it re-renders and what it refuses, verbatim. For `usePlayer()` the entry also states that `play` resolves `'stopped'` when this player stopped the play (its `stop()`, a later `play`, the component going away) and `'ended'` otherwise, a landing and a take-over from outside not told apart; that `playing` is the instruction this call of the hook started and that is still playing, `null` between two plays of a sequence, a play started elsewhere not reported; and that the player is per call of the hook, so an app calls it once and passes it down. `useViewer()`'s paragraph no longer sends a posed app to the handle for layers and drivers.
- `docs/howto/give-a-model-its-app.rst`: "Read the machine" and "Operate the machine" say which hooks serve which kind of model: a posed model reads `usePose()` and plays with `usePlayer()`, a clocked one `useMachine()` and `usePlay()`, a running one drives `useViewer().run()`; "the four names" becomes the seven.
- `docs/howto/show-a-layer.rst`: the example and "Read the layers and show one" use `useLayers()` on any model, with `aria-pressed={shown === layer}`; "The hook belongs to a clocked machine…" goes; "When the model is published again" says the buttons follow because `useLayers()` answers again.
- `docs/reference/viewer/troubleshooting.rst`: a row for `this model is not posed; ...` (`usePose()` or `usePlayer()` used on a clocked or a running model) beside the clocked row.
- `docs/reference/viewer/compatibility.rst`: the API 32 sentence loses "and ``layers`` in the reading ``useMachine()`` answers", which would be false.
- `CHANGELOG.md`, "Unreleased": the two existing bullets are corrected in place, since neither was released: the layers bullet says `useLayers()` answers the layers and the shown one on any model instead of "`useMachine()` answers `layers`"; the app bullet lists the helper's hooks with the two posed ones. No bullet narrates a change to a name never released.

`test_the_apps_hooks_are_documented` pins: the seven names and the two new refusal sentences in `app.rst`, the two answers of `play`, `'ended'` and `'stopped'`, in `app.rst`, `{bank, drawing}` there and `{bank, drawing, layers}` nowhere in the manual, `useLayers()` in `show-a-layer.rst`, `usePose()` and `usePlayer()` in `give-a-model-its-app.rst`, the posed row in `troubleshooting.rst`, and `useLayers()` in the CHANGELOG's "Unreleased" section.

## Risks / Trade-offs

- [The Enigma's app breaks at its next bundling until it is changed] → two lines of project work (Decision 10), owed after integration; its published build keeps working (Decision 8). Recorded in the review for the pilot.
- [`usePose()` reads every driver on every notification] → seven at most in the five apps; a value compare per notification, one render per frame.
- [`usePlayer()` cancels the previous play when a new one starts] → used by SO-ARM100, harmless to the two apps that disable their buttons while playing; the drivers the new play moves were taken over by the viewer in any case.
- [`play`'s promise says whether this player stopped the play, not whether it landed] → `done` does not tell a landing from a take-over; the one app that asks checks the targets (Decision 4).
- [`playing` reports only what this call of the hook started] → the handle has no reading of what is playing; every app calls the hook once and passes it down (Decision 4).
- [A stop made in an app's pause between two plays reaches no play] → the sequence and its pause are the app's; SO-ARM100 keeps its check for it (Decision 4).
- [`usePlayer()` and `usePlay()` differ by two letters] → each refuses the other's kind by name at the first render (Decision 5).

## Decision record

Written after the implementation confirmed them, in `workflow/adrs/EXPORT/`:

- ADR-088, "A model's app reads the layers through a hook of their own on every model, and `useMachine()` answers only the clocked machine" (Decisions 1-2; amends ADR-087).
- ADR-089, "A posed model's app reads its drivers through `usePose()` and plays its instructions through `usePlayer()`, and `usePlay()` stays clocked-only" (Decisions 3-5).
- ADR-090, "The helper's interface is not counted by the viewer API number, because an app carries the helper it was bundled with" (Decisions 7-8).

## Open Questions

None. (`layer(key)` in `useLayers()` and a new `play` stopping the one before were ruled by the reviewer: proposal "Review".)
