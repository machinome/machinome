# Evidence: give-an-app-hooks-for-any-model

## Authorization

On 13 December 2026 the pilot asked what to refine in the unreleased
model-app API before its release. The orchestrating agent recommended one
breaking change (layers out of `useMachine()`, into a hook for any model) and
two additions (a hook reading a posed model's drivers, a hook playing a posed
model's instructions) before the release, the rest deferred. The pilot
answered, verbatim:

> Ok, do it using Opus 5.5 subagents, and create a workflow document for the leave for later.

That authorizes the proposal and the application of exactly those three
items, end to end, with the orchestrating agent's adversarial review standing
in for ratification. It does not authorize integration into `main`, a push,
publication, a release or contact. The items left for later are recorded by
the orchestrating agent in `packages/machinome/workflow/ongoing/model-app-api.md`.

## The five apps

Read, never written, under `/home/asa/devel/machinome/projects/`, each clean
under `simulation/` at the commit given, on 13 December 2026. No source of
theirs is copied into this repository.

| Project | Kind | App | Commit |
| --- | --- | --- | --- |
| `enigma-i` | clocked | `simulation/app/` | `c434f57` |
| `Calculators/Curta-Type-I-3x` | one clocked, one running, one app | `simulation/app/` | `f1a099c` |
| `Robotic-Arms/Faze4-Robotic-arm` | posed | `simulation/app/` | `e67a808` |
| `Robotic-Arms/SO-ARM100` | posed, two models, one app | `simulation/app/`, entries `simulation/so100/app/index.tsx`, `simulation/so101/app/index.tsx` | `44c347b` |
| `Robotic-Arms/reBot-DevArm` | posed | `simulation/b601_rs/app/` | `044e189` |

What each uses of the helper and of the handle, by file and line, is in
design Decisions 2, 3 and 4 (one table per hook) and Decision 10 (what each
hook replaces). Counts from that reading:

- `useMachine().layers`: one reader, `enigma-i/simulation/app/index.tsx:21`.
  `useMachine()` is otherwise called by the Enigma (`index.tsx:21`, `bank`)
  and the Curta (`app/clocked.ts:45`, `bank`); `usePlay()` by the Enigma only
  (`index.tsx:22`).
- The shown layer subscribed by hand (`onAssemblyChange` and
  `navigation().layer`): four apps, Enigma `LayerBox.tsx:18-22`, Curta
  `Views.tsx:11-20`, Faze4 `index.tsx:84-85, 94-102`, reBot
  `index.tsx:51-52, 69-77`. SO-ARM100 shows no layer; it focuses with
  `setRoot` (`app/Teleoperation.tsx:84-87`).
- A posed model's drivers read through `driver(id)` and `onDriverChange`,
  coalesced to one render per animation frame: three apps, Faze4
  `app/arm.ts:39, 51-80`, SO-ARM100 `app/inputs.ts:39-43, 53-70`, reBot
  `b601_rs/app/arm.ts:15, 22-38`; each reads again after its own
  `setDriver` (`arm.ts:104`, `inputs.ts:80`, `arm.ts:45`) and clamps first,
  Faze4 and reBot to ranges the app keeps, SO-ARM100 to the declared ranges
  read once from `drivers()` (`inputs.ts:45-50, 55`).
- A posed instruction played through `trigger`, its handle kept to stop and
  to cancel on unmount: Faze4 `app/Moves.tsx:29-100` and reBot
  `b601_rs/app/Poses.tsx:11-39` (both named `usePlayer`), SO-ARM100
  `app/Poses.tsx:28-61` inline. Only reBot keeps the name of the one
  instruction playing (`Poses.tsx:12, 23, 50-52, 65`); Faze4's and
  SO-ARM100's `playing` are a sequence's (Faze4 `Moves.tsx:14, 31`, its
  progress; SO-ARM100 `Poses.tsx:28`, a boolean for the demonstration). The
  two sequence apps keep a flag to learn, after awaiting a play, whether they
  stopped it: Faze4's `stopped` ref (`Moves.tsx:34, 39, 48, 68, 92`),
  SO-ARM100's `run.stopped` (`Poses.tsx:47, 51, 54, 33`), the check at
  `Poses.tsx:51` catching a stop made during its 350 ms pause between two
  plays (`Poses.tsx:55`).

## Facts of the viewer checked while proposing (base `a0a26b96`)

- A republish reconciles the drivers without announcing a driver change
  (`src/drivers.ts` 150-165) and then notifies `onAssemblyChange` once
  (`src/viewer.ts` 2875-2902): a hook reading drivers must also hear the
  assembly notification.
- A played frame sets every value it moves before announcing any
  (`src/drivers.ts` 236-257); `setDriver` announces synchronously
  (`drivers.ts` 197-212).
- `navigation().layer` is a copy `{key, label}` (`src/assembly.ts` 48-53);
  `layers()` answers the same frozen array until the list differs.
- The handle's `trigger` on a clocked document throws, naming
  `machine().trigger` (`src/viewer.ts` 2966-2981); `run()` is null for a
  document carrying no program and builds no runtime when called
  (`viewer.ts` 3051-3054).
- The viewer API was raised to 31 and 32 for handle members and document
  fields (`src/version.test.ts` 162-177); `widget/package.json` declares 32.
- `npm run typecheck:app` is `tsc --noEmit -p tsconfig.app.json`, which
  includes `app/` and excludes `app/**/*.test.tsx`.
- The machinome-api skill
  (`packages/machinome-studio/machinome/studio/shop-skills/machinome-api/SKILL.md`)
  names none of the helper's hooks.

## Red on the base

(Written by the applier, task 2.4.)
