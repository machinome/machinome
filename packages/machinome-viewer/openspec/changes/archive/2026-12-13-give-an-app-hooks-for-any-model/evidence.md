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

Task 1.2: the bench was clean at `b6c077bf`, one commit above `a0a26b96`,
and its root `node_modules` is a directory, not a link.

The tests of section 2 were written against the base helper (`app/index.tsx`
as at `a0a26b96`) and run before any change to it, on 13 December 2026.

### `app/app.test.tsx` (task 2.1)

`npx vitest run app/app.test.tsx` from the widget: **21 failed, 9 passed (30)**.

- H2, H3, H4 (two), H5, H6 (three, their fake now built with
  `kind: 'posed'` in place of `clocked: false`): green.
- H1 red: `AssertionError: expected { …(3) } to deeply equal { …(2) }` (the
  reading carries `layers`).
- H7 red: `expected true to be false` (`'layers' in` the reading).
- L1-L7, P1-P6, Q1-Q7 red, each app refused at render with
  `TypeError: hooks.useLayers is not a function`, `hooks.usePose is not a
  function`, `hooks.usePlayer is not a function`, and the assertions failing
  on the missing reading (`Cannot read properties of undefined (reading
  'layers')`, `expected undefined to deeply equal { shoulder: +0, … }`,
  `Cannot read properties of null (reading 'play')`, and so on). L6, P6 and
  Q6 fail on the refusal: the refusal is the TypeError's, not the hooks'.
- L2 first passed on the base vacuously (an undefined reading is the same
  undefined after a notification, and no render was counted); it was given
  the assertion that the shown layer is the list's object before the
  notification, and then failed red as the others (`Cannot read properties
  of undefined (reading 'shown')`).

### B8, `tests/test_model_app.py` (task 2.2)

`pytest tests/test_model_app.py -q -k b8`: **1 failed**. The **bundling**
refuses, in `setUp`, so the app is never shown:

```
machinome.viewer.ViewerError: the app app/index.tsx does not build:
app/index.tsx:12:19: No matching export in ".../widget/app/index.tsx" for import "useLayers"
app/index.tsx:12:30: No matching export in ".../widget/app/index.tsx" for import "usePlayer"
app/index.tsx:12:41: No matching export in ".../widget/app/index.tsx" for import "usePose"
```

The `marked` copy admitted the instruction `Turn` and the two layers as the
test writes them (the bundling is reached only after the document is
written; the document is read by the viewer only after the implementation,
below).

### `tests/test_documentation.py` (task 2.3)

`pytest tests/test_documentation.py -q`: **2 failed, 14 passed**.

- `test_layers_are_an_unreleased_source_capability`:
  `assert '{bank, drawing}' in "…"` of `reference/viewer/app.rst` (the page
  says `{bank, drawing, layers}`).
- `test_the_apps_hooks_are_documented`: `AssertionError: useLayers` (not in
  `reference/viewer/app.rst`).

## Green (tasks 3 to 5)

- 3.1, `useMachine()` without `layers`: `vitest run app/app.test.tsx -t "^H"`
  **10 passed** (H1-H7, every H case).
- 4.1 and 5.1-5.2, `useLayers()`, `usePose()`, `usePlayer()`: the first run
  of the whole file gave **26 passed, 4 failed**: Q1, Q3, Q4 and Q7 rendered
  `playing` as `none` where `Reach`/`Stand` was expected. The cause is the
  test, not the hook: React 19 renders a state set outside an event (a call
  from the test, a play's `done` resolving) in a later scheduler task, which
  `settle()`'s microtasks never reach. The Q block now waits with `idle()`
  (`settle()`, two `setTimeout(0)` tasks, `settle()`); the hook is unchanged.
  Then **30 passed (30)**. The Q cases had been red on the base for the hook's
  absence (`hooks.usePlayer is not a function`), which waiting longer does
  not change.
- **P2: one render for one frame.** Three drivers set and then announced from
  outside a React event give exactly one more render and one new reading, so
  no frame coalescer was needed (the stop condition of 5.1 was not met).
- 5.3: `npm run -s typecheck:app` exit 0; `npm run -s typecheck` exit 0.
  B8 alone: **1 passed**. `tests/test_model_app.py` whole: **8 passed**
  (B1-B8), no skip. `tests/test_app_bundle.py`: **13 passed**. The `marked`
  copy admitted the added instruction and layers: the viewer read them and
  the app played `Turn` to 90.

## The five apps, bundled unchanged (task 6.1)

Driver: `bundle_six.py` in this session's scratch directory
(`/tmp/claude-1000/-home-asa-devel-machinome/86ac783f-3b4a-424e-9f37-27b367a25d5a/scratchpad/bundle-six/`),
run with the bench's venv; `machinome.viewer.web.app` resolved to the bench's
`packages/machinome-viewer/machinome/viewer/web/app.py`, so the bench's
helper was bundled. Each entry rooted at its project repository's top level
and written into its own subdirectory of that scratch directory, left in
place for the reviewer to remove.

| Entry | Project commit | Result |
| --- | --- | --- |
| `enigma-i/simulation/app/index.tsx` | `c434f57` | bundled, `app-96b04361385f519b.js` + `.css`, 6 inputs |
| `Calculators/Curta-Type-I-3x/simulation/app/index.tsx` | `f1a099c` | bundled, `app-cbef91cc98e0c6a6.js` + `.css`, 20 inputs |
| `Robotic-Arms/Faze4-Robotic-arm/simulation/app/index.tsx` | `e67a808` | bundled, `app-bf8e312e46d7a889.js` + `.css`, 10 inputs |
| `Robotic-Arms/SO-ARM100/simulation/so100/app/index.tsx` | `44c347b` | bundled, `app-0db47fd6df370795.js` + `.css`, 11 inputs |
| `Robotic-Arms/SO-ARM100/simulation/so101/app/index.tsx` | `44c347b` | bundled, `app-c27c70a104062ca2.js` + `.css`, 11 inputs |
| `Robotic-Arms/reBot-DevArm/simulation/b601_rs/app/index.tsx` | `044e189` | bundled, `app-6b46e509f89c0adc.js` + `.css`, 9 inputs |

All six bundle, as expected: the bundler checks no types. `git status
--short` of each project was the same before and after: `enigma-i` ` M
screenshot.png`; `Curta-Type-I-3x` five untracked entries (`"3D Printed Curta
Calculator Assembly_720p.mp4"`, `CREDITS`, `curta-2x-files/`, two
`screenshots/*.png`); Faze4, SO-ARM100 and reBot clean. That dirty state
predates this task and is the projects' own.

The Enigma's source reads `const { bank, layers } = useMachine();`
(`simulation/app/index.tsx:21`) and `LayerBox.tsx:28` reads `layers.length`.
Rebundled with this helper, `layers` is `undefined` there, so its first render
throws a TypeError and the viewer refuses the app (*it failed as it rendered:*
and the message), drawing the model with the notice. The lines it must change
are those of design Decision 10 (`index.tsx` 21 and 43, `LayerBox.tsx` 18-22,
30, 34-35, to `useLayers()`). Its bundle was not run in a browser here.

## The tests bite (task 7.1)

Each mutation was applied with Edit, `app/app.test.tsx` run alone, and the
mutation undone with Edit; after each, `git diff` of `app/index.tsx` hashed
to the same `579b5cab80148804f874e8b396d3d0fc` (stat: 260 insertions, 20
deletions) as before the first.

| Mutation | Red |
| --- | --- |
| `useMachine()` still answering `layers` | H1, H7 |
| `useLayers()` answering `navigation().layer`'s copy as `shown` | L1, L2, L3, L5 |
| the layers store replacing its reading on every notification | L2 |
| the store not re-reading at subscription | see below: L5 and P5 |
| `usePose()` subscribed to `onDriverChange` only | P4 |
| `usePose()` replacing its reading on every notification, uncompared | P1 (same-reading assertion) |
| `usePose()` clamping to `range` | P3 (`'90'` for `'120'`) |
| `usePlayer()` cancelling the previous play before `trigger` | Q3 (order), Q4 (cancel called) |
| `usePlayer()` clearing `playing` when a replaced play ends | Q3 |
| `usePlayer()` not cancelling on unmount | Q5 |
| `usePlayer()` resolving every play `'ended'` | Q2, Q3, Q5 |
| `usePlayer()` resolving every play `'stopped'` | Q1, Q3, Q7 |
| `usePose()` refusing only a clocked model (not a running one) | P6 |

**One mutation turned nothing red as first applied.** Removing only the
explicit call back at subscription (`if (this.getSnapshot() !== before)
callback();`), with the store still marked stale there, left all 30 green:
React's `useSyncExternalStore` itself reads the snapshot again after it
subscribes, and the stale mark makes that read see the change. Removing the
stale mark too (the store neither re-reads nor calls back) turned L5 and P5
red. So what the cases prove is the re-read at subscription; the explicit
call back the design names is redundant with React's own check and no case
can show it missing.

The re-read lives in the store base shared by `useLayers()` and `usePose()`,
so the mutation turns both L5 and P5 red. The mutation "a play taken over
from outside resolving `'stopped'`" can only be "every play not stopped by
the player resolves `'stopped'`", since the hook cannot tell a take-over from
a landing; Q7 is among the cases it turns red.

## The manual and the changelog (tasks 8.1, 8.2)

Pages changed, each fact in place, no section added:
`reference/viewer/app.rst` (seven names in the text and the import line;
`useMachine()` answers `{bank, drawing}` and no layers; entries `usePose()`,
`usePlayer()`, `useLayers()`; `useViewer()`'s paragraph no longer sends an app
to the handle for layers and posed drivers), `howto/give-a-model-its-app.rst`
("Read the machine" and "Operate the machine" say which hooks serve a clocked,
a posed and a running model; "four names" is seven), `howto/show-a-layer.rst`
(the example and its paragraph on `useLayers()` with `aria-pressed={shown ===
layer}`; the sentence sending a posed or running app to the handle is gone;
the republish paragraph names `useLayers()`),
`reference/viewer/troubleshooting.rst` (the `this model is not posed; ...`
row), `reference/viewer/compatibility.rst` (the API 32 sentence without
`layers` in `useMachine()`'s reading). `CHANGELOG.md`: the two "Unreleased"
bullets corrected in place, no bullet added. No README touched.

- `tests/test_documentation.py` (viewer): **16 passed**.
- `tests/test_docs_structure.py` (framework): **39 passed, 6597 subtests
  passed**.
- `tests/test_viewer_documentation_links.py` (framework): **15 passed**.
- A strict Sphinx build of the framework manual was attempted
  (`python -m sphinx -b html -n -W --keep-going docs docs/_build/html` from
  `packages/machinome`) and could not run: the bench's venv has no
  `sphinx_rtd_theme` (`ThemeError: no theme named 'sphinx_rtd_theme'
  found`), and installing it is outside this task. So the new
  `:js:func:` references (`useLayers` from `useMachine()`'s entry) were not
  resolved by a build. The attempt left an empty, ignored
  `packages/machinome/docs/_build/html/` on the bench and Sphinx's own log at
  `/tmp/sphinx-err-egjp1zbf.log`.

## Final runs (before the report, one at a time)

| Run | Result | On the base |
| --- | --- | --- |
| widget suite, `npx vitest run` | 81 files passed, 1 skipped; **2255 passed, 2 skipped** | 2236 passed, 2 skipped (the reviewer's run); the difference is the 19 cases this change adds net |
| `npm run -s typecheck` | exit 0 | clean |
| `npm run -s typecheck:app` | exit 0 | clean |
| `tests/test_model_app.py` | **8 passed** | 7 passed (B8 is new) |
| `tests/test_app_bundle.py` | **13 passed** | not run by the applier on the base |
| `tests/test_documentation.py` (viewer) | **16 passed** | 2 failed, 14 passed with the new pins (task 2.3) |
| `tests/test_docs_structure.py` (framework) | **39 passed** | not run by the applier on the base |
| `tests/test_viewer_documentation_links.py` (framework) | **15 passed** | not run by the applier on the base |

No failure, no skip in these runs other than the widget suite's two skipped
cases and one skipped file, which are the base's.

## Departures from the design, and decisions it left open

- **Test-only.** The fake host's `clocked: false` option is replaced by the
  design's `kind` option, so H6 now builds `fakeHost({ kind: 'posed' })`; its
  behaviour is unchanged. The Q block waits with `idle()` (above). L2 asserts
  its precondition (the shown layer) so that it is red on the base. P1 also
  checks that unmounting unsubscribes both of `usePose()`'s listeners. P3 sets
  120 on a driver declared `[-90, 90]` from the start, so the clamp mutation
  bites without a case added later. The H7 case for a list changed before the
  subscription is gone with `layers`; L5 is its successor.
- **`test_layers_are_an_unreleased_source_capability` had a third assertion
  naming the old example**, `'viewer.show(null)' in howto`, which the design
  did not list among those to restate. The example now shows through the
  hook's `show`, as the design asks, so it is restated to `'show(null)'`.
- **`bundle_into` in `tests/test_model_app.py` takes the document's name**
  (default `viewer.json`), so B8 keeps the copy's document as `manifest.json`,
  as the design names it, and mounts that.
- **One store base for `useLayers()` and `usePose()`.** Both stores are a
  `ReadingStore`: a notification marks the reading stale and calls the
  subscribers; the next `getSnapshot` reads and keeps the previous reading
  when nothing in it differs. For the layers this is lazy where the design
  says the store reads on each notification; what an app sees is the same
  (the reading replaced only when the list or the shown layer changed, no
  render otherwise, L2). The store re-reads and calls back at subscription,
  and unsubscribes and marks itself stale when its last component unmounts.
  `storeOf` became generic over the three stores' maps.
- **`usePlayer()` answers a new `{playing, play, stop}` object on every
  render**, its `play` and `stop` stable (`useCallback`); the design does not
  say whether the player's identity is stable.
- The helper imports the type `TriggerHandle` from `../src/drivers` (type
  only; nothing under `src/` changed).
- In `howto/give-a-model-its-app.rst`, "Read the machine" also names
  `useViewer().run()` for a running model, and "Operate the machine" names
  `useViewer().setDriver` beside `machine().move` among what the handle does.

## Closures after the review

Three findings of the reviewer's adversarial review, closed on the
uncommitted bench. `tasks.md` is left as the applier's record; the two cases
added here are recorded in design Decision 9 and below.

- **A republish that removes a driver was untested.** The spec says
  `usePose()` re-renders after a republish that adds or removes a driver; the
  reviewer planted `const now = { ...(previous ?? {}) }` in `PoseStore.read`
  (the pose keeps a driver the document no longer declares) and all 30 cases
  stayed green. Added **P7**: a republish declaring only `shoulder` and
  `elbow`, followed by an assembly notification only, answers
  `{shoulder: 30, elbow: 0}`, with no `wrist`. With the fault applied:
  31 passed, **1 failed, P7** (`expected { shoulder: 30, elbow: +0, wrist: +0 }
  to deeply equal { shoulder: 30, elbow: +0 }`). Fault undone; P7 green
  (31 passed, before Q8 was added).
- **`play()` after the component went away started a play nothing
  cancelled** (a sequence pausing between two plays, SO-ARM100
  `Poses.tsx:55`, then playing the next). Ruling: after the unmount `play`
  starts nothing, calls no `trigger` (so validates no name) and answers a
  promise resolved `'stopped'`; `stop()` does nothing. Added **Q8**, red
  first: 31 passed, **1 failed, Q8** (`expected "spy" to not be called at
  all, but actually been called 1 times`). Implemented with a `present` ref
  in `usePlayer()`, cleared by its effect's cleanup and set again when the
  effect runs, so React's development double-invocation leaves it set; it
  starts set, so a child's effect, which runs before the hook's, can already
  play. The check comes before the kind check, so a play asked after the
  unmount answers `'stopped'` whatever the model has become. Green: 32 passed.
  Stated in design Decision 4 (a bullet after the unmount bullet) and
  Decision 9 (Q8), in the spec requirement "An app plays a posed model's
  instructions" (one sentence, scenario "A play asked after the app went
  away"), in `app.rst`'s `usePlayer()` entry (one clause) and in the
  `Player.play` doc comment.
- **Three over-long lines** re-wrapped to the surrounding width, no word
  changed: the app bullet of `CHANGELOG.md` (from "model of another kind" to
  the bullet's end), the first paragraph of "Operate the machine" in
  `howto/give-a-model-its-app.rst`, and the API 32 sentences of
  `reference/viewer/compatibility.rst`.

Final runs, one at a time:

| Run | Result |
| --- | --- |
| `app/app.test.tsx` | **32 passed** |
| `npm run -s typecheck:app` | exit 0 |
| `npm run -s typecheck` | exit 0 |
| viewer `tests/test_documentation.py tests/test_model_app.py` | **24 passed** |
| framework `tests/test_docs_structure.py tests/test_viewer_documentation_links.py` | **54 passed** |
| `openspec validate give-an-app-hooks-for-any-model --strict` | valid |

## The reviewer's review of the implementation (task 8.4)

By the orchestrating agent, 13 December 2026, on the uncommitted bench. The
implementation was read against the design and the specs, and faults of the
reviewer's own choosing, none taken from task 7.1's list, were planted one at
a time in `app/index.tsx`, each run against `app/app.test.tsx` alone and the
file restored to the same bytes afterwards (checked by its sha256). A
comment-only edit, the control, stayed green.

| Planted fault | Caught by |
| --- | --- |
| the pose store leaks its driver subscription on unsubscribe | P1 |
| the pose keeps a driver the document no longer declares | **nothing**; closed by P7 |
| `play()` does not refuse at call once the model is no longer posed | Q6 |
| the unmount cancels the play but does not mark it stopped | Q5 |
| a replaced play is cancelled but not marked stopped | Q3 |
| the layers hook swallows `show()`'s refusal | L4 |
| the pose is not frozen | P1 |
| the layers reading is not frozen | L1 |
| `usePlayer()` refuses a clocked model but not a running one | Q6 |
| `stop()` cancels but leaves `playing` to the play's end | Q2 |
| the pose answers a new object when nothing changed | P1 |
| the shown layer is matched by label instead of key | L1 to L5 |
| the layers store never unsubscribes | L7, P1 |
| the machine reading answers `layers` again | H1, H7 |
| a second `play` does not cancel the one before | Q3 |

Fifteen faults before the closures, one survivor. The review also found, by
reading, that a `play()` asked after the component went away started a play
nothing would cancel, and three over-long lines; the three findings are
closed above. After the closures the survivor was planted again and P7
caught it, and three more faults were planted in the closed code:

| Planted fault | Caught by |
| --- | --- |
| the unmount does not mark the play stopped (the closed code) | Q5 |
| `play()` after the component went away starts a play | Q8 |
| the presence flag is never set again after a cleanup | **nothing** |

The last survivor is left standing. The flag is set again only for React's
development double-invocation of effects, which the cases do not exercise,
and an app's bundle is built with `process.env.NODE_ENV` defined as
`"production"` (`app-build.mjs`), where React does not double-invoke: the
line cannot matter in an app the viewer bundles.

The manual was built strictly from the bench's sources with the workspace's
environment, which has the theme the bench's lacks (`python -m sphinx -W
--keep-going -b html packages/machinome/docs`): exit 0, no warning, the new
`:js:func:` references resolved.

## Final runs on the archived state (task 8.6)

By the reviewer, one at a time, after the ADRs, the sync and the archive:

| Run | Result |
| --- | --- |
| `npm run -s typecheck`, `npm run -s typecheck:app` | exit 0 |
| `npx vitest run` (whole widget) | 81 files passed, 1 skipped; **2257 passed**, 2 skipped; one error of the runner, below |
| `npx vitest run app/app.test.tsx` | **32 passed**, 1.8 s, no error |
| viewer `pytest tests` (whole package) | **325 passed**, 3 skipped, **3 failed**, below |
| framework `tests/test_docs_structure.py tests/test_viewer_documentation_links.py` | **54 passed** |
| `openspec validate --specs --strict` | 18 passed |

Two results are not this change's, and both are recorded in
`workflow/warts.md`:

- The three failures are in `tests/test_widget_e2e.py`, which this change
  does not touch, and they read members under `src/`, which it does not
  touch either: two expect `navigation()` without `layer` and one expects
  API 31. They were not run on the base; the test file and everything it
  reads are the base's bytes.
- The runner's error is `[vitest-worker]: Timeout calling "onTaskUpdate"`,
  raised when case G1 of `src/follow-the-slider.test.ts`, one synchronous
  test, runs for about 59 seconds or more. It appeared in four of four
  whole runs with this change's test file and in one of two whole runs
  without it (G1 at 60.4 s), and not in the base's run before the change
  (G1 at 56.5 s).
