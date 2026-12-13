## Why

A model's own app (`show-a-models-own-app`, `show-only-a-layer`, both unreleased) imports the helper `@machinome/viewer/app`, which has four names: `<Viewport/>`, `useViewer()`, `useMachine()` (`{bank, drawing, layers}`, a clocked machine only, the app refused otherwise) and `usePlay()` (a clocked machine only). Five apps were written on it in the project catalogue (`evidence.md`, "The five apps"), three of them for posed models, and they show three gaps, each written by hand in several apps:

- **The layers are reached through the clocked hook.** `useMachine().layers` is read by one app, the Enigma's (`projects/enigma-i/simulation/app/index.tsx:21`), and it is the only reading of it. Every app that shows a layer, the Enigma's included, writes the same subscription by hand to know which layer is shown, because no hook answers it: `enigma-i/simulation/app/LayerBox.tsx:18-22`, `Calculators/Curta-Type-I-3x/simulation/app/Views.tsx:11-20`, `Robotic-Arms/Faze4-Robotic-arm/simulation/app/index.tsx:84-85, 94-102`, `Robotic-Arms/reBot-DevArm/simulation/b601_rs/app/index.tsx:51-52, 69-77`. Faze4's and reBot's apps are on posed models and the Curta's is shared with a running one, so they cannot call `useMachine()` at all, and also subscribe by hand to the list itself. All four keep the shown layer as a key string copied from `navigation().layer`, which is a copy and not the declared object, and match keys by hand (`shown === layer.key`, LayerBox.tsx:34; Faze4 `Layers.tsx:37`; reBot `Layers.tsx:33`).
- **A posed model's drivers are read by hand.** Three apps write the same hook: read every driver through `driver(id)`, subscribe to `onDriverChange`, coalesce the renders to one per animation frame, and read again after their own `setDriver` (Faze4 `app/arm.ts:39, 51-80, 104`; SO-ARM100 `simulation/app/inputs.ts:39-43, 53-70, 80`; reBot `b601_rs/app/arm.ts:15, 22-38, 45`).
- **A posed model's instructions are played by hand.** `trigger(name)` answers a `{done, cancel}` handle that each app keeps, to stop the play and to cancel it when the app goes away: Faze4 `app/Moves.tsx:29-100` and reBot `b601_rs/app/Poses.tsx:11-39` each write a `usePlayer`, and SO-ARM100 `simulation/app/Poses.tsx:28-61` the same handle-keeping inline. reBot also keeps the name of the instruction playing (`Poses.tsx:12, 23, 50-52`); Faze4 and SO-ARM100, which play sequences, keep a flag of their own to learn, after awaiting a play, whether they stopped it (Faze4's `stopped`, `Moves.tsx:34, 68`; SO-ARM100's `run.stopped`, `Poses.tsx:47, 54`).

The feature is unreleased. The first item is a breaking change to a name the helper exports, which is possible only before the release; the other two are additions, taken up now because three apps already wrote them.

## What Changes

- **BREAKING** `useMachine()` answers `{bank, drawing}`: `layers` is taken out. Its refusal on a model that is not a clocked machine, its notification and its other members are unchanged. The one app that reads `useMachine().layers`, the Enigma's, moves to `useLayers()` (owed after integration, design "Validation owed in the projects").
- `useLayers()`, on **any** model (posed, running, clocked): `{layers, shown, show}`. `layers` is what the handle's `layers()` answers; `shown` is the layer shown, **as the very object `layers` holds**, or `null` for the whole machine, so an app compares it by identity and hands it back without matching keys; `show(layer | null)` is the handle's `show`. The app re-renders when the list or the shown layer changes, whoever changed it (the app, the inspector, a host script, a republish), and only then. No refusal of its own.
- `usePose()`, on a **posed** model: every declared driver's value as the handle's `driver(id)` answers it, frozen, the app re-rendering after every change whoever made it (its own `setDriver`, a played instruction's ramp, a host script, a republish). Values only: no setter (each app clamps by its own policy, and the handle's `range` never clamps) and no declarations (one app reads ranges, once, from `drivers()`). Refuses the app on a model that is not posed.
- `usePlayer()`, on a **posed** model: `{playing, play, stop}`. `play(name)` plays a declared instruction through the handle's `trigger`, answering a promise that resolves when the play ends, to `'stopped'` when this player stopped it (its `stop()`, a later `play`, the component going away) and to `'ended'` otherwise (it landed, or its drivers were taken over from outside, which are not told apart), so a sequence's loop reads `if ((await play(name)) === 'stopped') return;`; `playing` is the name of the instruction this call of the hook started and that is still playing, or `null`, `null` between two plays of a sequence, a play started elsewhere not reported; the player is per call of the hook; `stop()` cancels the play; a new `play` stops the one before; the play is cancelled when the app goes away. A refused instruction throws the handle's own error and changes nothing. Refuses the app on a model that is not posed. `usePlay()` stays clocked-only, exactly as it is: `trigger` answers a different thing on each kind of model (design Decision 4).
- `useViewer()`, `<Viewport/>`, `usePlay()`, the `App` declaration, the bundle contract (`contract: 1`) and the handle do not change. Viewer API stays **32** (design Decision 7).
- The manual (`howto/give-a-model-its-app.rst`, `howto/show-a-layer.rst`, `reference/viewer/app.rst`, `reference/viewer/troubleshooting.rst`, `reference/viewer/compatibility.rst`) and the two existing "Unreleased" bullets of `CHANGELOG.md`, corrected in place.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `model-app`: "An app operates the machine through the mount's handle" is restated with the helper's seven names (every baseline scenario kept); "An app that cannot be shown is refused in its place" is restated so a hook used on a model of the wrong kind is a refusal, whichever hook (every baseline scenario kept); three requirements are added, one per new hook.
- `layers`: "A model's app shows a layer and the viewer adds no control" is restated: the layers are answered by a hook of their own on any model, not by the clocked machine's (its two scenarios kept, one added).
- `user-documentation`: a requirement is added for the manual's statement of the new hooks and of `useMachine()` without `layers`.

## Impact

- Source (widget): `app/index.tsx` only (the helper: `useMachine()` without `layers`; `useLayers`, `usePose`, `usePlayer` and their stores and types). No file under `src/`, so the viewer's own bundle, its currency inputs and its API are unchanged. `app/host.tsx` and `app/start.tsx` are unchanged.
- Tests: `app/app.test.tsx` (H1 and H7 restated, new L, P and Q cases; vitest, jsdom); `tests/test_model_app.py` gains B8 in Chromium over a new fixture app `tests/fixtures/posed-app/` and a copy of the existing posed build `tests/fixtures/marked/`; `tests/test_documentation.py` (a new pinning test, and the two assertions of `test_layers_are_an_unreleased_source_capability` that name `useMachine()` for layers restated).
- Records: the CHANGELOG's two "Unreleased" bullets; the manual pages above (in `packages/machinome/docs/`); ADR candidates after the implementation (design "Decision record"). The public contract `packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md` names none of the helper's hooks (it says an app shows a layer through the handle's `show`, which stays true) and is not changed. No README changes.
- Dependencies: none.
- Projects: no project file is read into, copied into or changed by this change (project sources carry their own licences). The five apps are bundled unchanged, read-only, with the bench's toolchain (tasks 6), to show that the four which do not read `useMachine().layers` still bundle and to record what the Enigma's needs. What each app does with the result is the validation owed after the pilot integrates (design "Validation owed in the projects").
- Not in this change, recorded for later in `packages/machinome/workflow/ongoing/model-app-api.md`: a way for a model to hand its app data, the order of a model's layers, the handle's types reaching a project, and a hook for a running model.

## Authorization

Standalone viewer cycle in the framework worktree `machinome/WTs/give-an-app-hooks-for-any-model`, branch `give-an-app-hooks-for-any-model`, based on framework `main` at `a0a26b96`.

On 13 December 2026 the pilot asked what to refine in the unreleased model-app API before its release. The orchestrating agent recommended one breaking change and two additions before the release, the rest deferred. The pilot answered: "Ok, do it using Opus 5.5 subagents, and create a workflow document for the leave for later." That authorizes the proposal and the application of exactly the three items above, end to end, with the orchestrating agent's adversarial review standing in for ratification. It does not authorize integration into `main`, a push, publication, a release or contact.

## Review

On 13 December 2026 the orchestrating agent reviewed these artifacts adversarially against the helper's source (`widget/app/index.tsx`), the handle (`src/drivers.ts`, `src/viewer.ts`) and the five apps, and ruled:

- The names are `useLayers()`, `usePose()` and `usePlayer()`. The closeness of `usePlayer()` to `usePlay()` is put to the pilot in the closing report, a rename being cheap until the release.
- Viewer API stays 32: the helper is not the handle, and an app carries the helper it was bundled with (design Decisions 7-8).
- The two "Unreleased" bullets of the CHANGELOG are corrected in place.
- `useLayers()` does not answer `layer(key)`.
- A new `play` stops the one the hook started before.
- The player's state is per call of the hook.
- The evidence for `playing` was overstated: it is restated app by app in the hook's own sense (design Decision 4), and `play`'s promise now says whether the player stopped the play, `'stopped'` or `'ended'`.
- The applier stops before sync, archive and the implementation commit and reports; the reviewer reviews the implementation before the ADRs, the sync, the archive and the commit (tasks 8.3-8.6).
