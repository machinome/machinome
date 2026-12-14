# What a model's app is still owed

Status: findings recorded, nothing planned; the five apps were ported to the
new hooks the same day, and what the ports showed has its section. What the
catalogue's apps show is added from 13 December 2026.
Written 13 December 2026 from a
reading of the five model apps the project catalogue held that day, against
framework main `a0a26b96`. It is evidence for later changes and proposes
none: no interface below is designed, and no item is a requirement until it
is taken up as a framework change.

## Where this comes from

The model-app feature (a model's own React app, shown by the viewer in place
of its panels) is unreleased. Before its release the pilot asked what the app
is given and what to refine. Three refinements were taken up at once as the
viewer change `give-an-app-hooks-for-any-model`: layers get their own hook on
any model and leave `useMachine()`, and posed models get a hook that reads
their drivers and one that plays their instructions. The pilot's order for
the rest, the same day: "create a workflow document for the leave for later".
This is that document.

What separates the two lists is one rule: a name the helper exports cannot be
changed after a release without breaking apps, and anything can still be
added. Every item below is an addition. None of them has to precede the
release, and none is made harder by it.

The five apps, with the commit each was read at:

| Project | Model kind | App | Read at |
|---|---|---|---|
| `enigma-i` | event-driven | `simulation/app/` | `c434f57` |
| `Calculators/Curta-Type-I-3x` | one event-driven, one mechanistic | `simulation/app/` | `f1a099c` |
| `Robotic-Arms/Faze4-Robotic-arm` | posed | `simulation/app/` | `e67a808` |
| `Robotic-Arms/SO-ARM100` | posed, two models | `simulation/app/`, `simulation/so100/app/`, `simulation/so101/app/` | `44c347b` |
| `Robotic-Arms/reBot-DevArm` | posed | `simulation/b601_rs/app/` | `044e189` |

## 1. A model cannot hand its app any data

The model's whole part in its app is `app = App('app/index.tsx')`, which names
a file. At run time the app reaches the viewer's handle and, through it, what
the document already publishes: drivers, states, instructions, layers, part
controls and the assembly tree, each addressed by a string. A number, a table
or an ordering the model computes in Python has no way to the app.

Four of the five apps needed such data, and each built its own way to carry
it and its own guard against the copy drifting:

- **Faze4** writes the numbers by hand in `app/constants.ts` (179 lines:
  standby, ranges, stops, homing poses, ratios, the DH model, layer order,
  assembly paths per joint). A project tool,
  `simulation/tools/app_constants.py` (297 lines), writes the same tables
  from the model into `_upstream/app-constants.json`, and
  `app/test/constants.test.ts` compares the two under `node --test`.
- **reBot** generates the file instead: `simulation/b601_rs/tools/app_model.py`
  (141 lines) writes `app/model.ts` from the model's tables (the kinematic
  chain, the controls and their ranges, the poses, the layers in order, the
  parts list). The file is ignored by Git; the root module rewrites it when
  it is loaded and a model source is newer, and `test_app.py` holds the file
  equal to what the tool writes.
- **SO-ARM100** keeps each arm's numbers in a small file beside the model
  (`simulation/so101/app/arm.ts`, `simulation/so100/app/arm.ts`) and has each
  model's `test_app.py` run the app's `kinematics.ts` with them against that
  model's chain. The six input names and the assembly paths each input moves
  are written again in `app/inputs.ts`.
- **Curta** copies lists by hand, each pinned to the model by a Python test:
  the result and counter dials in place order (`app/registers.ts`), the
  decimal markers' datums and tracks and the panel's arrangement
  (`app/arrangement.ts`, measured by `simulation/tools/panel_arrangement.py`).

The Enigma's app restates nothing of its model beyond the keyboard's rows.

Four projects, four mechanisms, and in each the larger part of the work is
the guard, not the data. What a change would have to settle: where the model
states what its app is given (the `App` declaration is the one place that
exists today), whether the data travels in the document or in the app's
bundle, what it may hold (the document is JSON), and whether an edit to it
republishes the app, the document or both. A new declaration is an object
found by its type, never a new reserved name on a node class.

## 2. A model cannot state the order of its layers

The document lists a model's layers in the order its tree first meets them.
Three apps wanted another order and each re-sorts by a list of keys kept in
the app, placing a layer the list does not name last:

- **Curta**: `app/viewOrder.ts`, pinned by a test to the order in which
  `simulation/explained.py` defines them. The pilot's ruling there, on
  24 November 2026, when the alternative was an empty node placed first
  under each root to force the order: "just hardcode in the app".
- **Faze4**: `LAYER_ORDER` in `app/constants.ts`, sorted in `app/Layers.tsx`.
- **reBot**: `LAYERS` in the generated `app/model.ts`, sorted in
  `app/Layers.tsx`.

Two of the three carry the order across by the mechanism of item 1, so a way
for a model to give its app data would also serve this; a model that states
its layers' order would serve it without. What a change would have to settle
is where the order is stated, since a `Layer` is made once and placed on many
classes.

## 3. The handle's types do not reach a project

A project carries only its app's sources: no package manifest and no
installed packages, so nothing resolves `@machinome/viewer/app` to its
declarations for an editor, and the bundler removes types without checking
them. The viewer's own `npm run typecheck:app` covers the helper, not an
app. So nothing verifies an app against the interface it calls:

- the three arm apps take the handle as `any`: 20 lines write `any` across
  Faze4 (7), SO-ARM100 (8) and reBot (5);
- the Curta restates the run handle's interface by hand in
  `app/running.ts`, with its own `Outcome` and `Frame`;
- Faze4 and reBot declare `type Layer = { key: string; label: string }`
  themselves, though the helper exports the type.

A member renamed in the handle would reach these apps as a failure in the
browser. What a change would have to settle: how the declarations reach a
project that installs nothing (a file the framework writes beside the app, or
one the project points its editor at), and whether a build checks an app's
types or only an editor does.

## 4. No hook for a mechanistic machine

`useMachine()` and `usePlay()` read an event-driven machine, and the change
this note accompanies adds their counterparts for a posed one. A mechanistic
machine
still has only `useViewer().run()`. One app drives one: the Curta's
mechanistic model, in `app/running.ts` (132 lines: the committed frame, the
stops a step met, whether the run is started, a request over a whole number
of ticks). One project is not evidence of what a second would need, so
nothing is proposed; a second mechanistic machine with an app is what would make
this a finding to act on.

## What the ports showed

On 13 December 2026, after the change was merged (framework main
`11aaaaf5`), the pilot ordered the five apps ported to the hooks: "port the
four apps", the Enigma's having been moved first because it read
`useMachine().layers`. Each port is one commit in its project, none pushed:

| Project | Commit | Lines | Hooks taken |
|---|---|---|---|
| `enigma-i` | `7c7e013` | +8 −14 | `useLayers()` |
| `Calculators/Curta-Type-I-3x` | `f2f429e` | +6 −14 | `useLayers()`, on both its machines |
| `Robotic-Arms/reBot-DevArm` | `82a5be3` | +41 −84 | all three |
| `Robotic-Arms/SO-ARM100` | `1a0d3b0` | +24 −40 | `usePose()`, `usePlayer()` |
| `Robotic-Arms/Faze4-Robotic-arm` | `3f74a8a` | +66 −94 | all three |

Every hook was taken by every app it was written for, and no app kept a
hand-written copy of what a hook answers. The three arms were each checked
by the project's own app tests and by one script run in headless Chromium
against the page before and after the port; the Curta by its page test of
the View element on both machines; the Enigma, which has no test of its
page, by a script run in headless Chromium after the port.

One thing changed on the pages, a correction. The three arms had each
gathered their renders into one per animation frame, and their readouts
could trail the arm: on SO-ARM100, 82% shown against a gripper at 42 in the
middle of a squeeze, and a degree left behind after a pose landed; on reBot,
85.9 degrees shown 150 ms after a pose landed at 90. With `usePose()` the
readout is the value the arm stands at.

What the apps still write for themselves, each a finding and none a
requirement:

- **A clamp, and the ranges to clamp to.** `usePose()` answers values only,
  by design. All three arms still clamp before `setDriver`; SO-ARM100 reads
  the declared ranges from `drivers()` once, and Faze4 and reBot clamp to
  ranges their own tables carry (item 1).
- **A sequence of plays.** `usePlayer()` plays one instruction. Faze4's
  homing and SO-ARM100's demonstration keep their own loops, and SO-ARM100
  keeps a flag of its own for a stop that comes in the pause between two
  plays, when the player has nothing to stop.
- **Whether a play landed.** `'ended'` does not tell a landing from a
  take-over, because the handle's `done` does not. Faze4 keeps its own check
  of the targets and says "did not land on its targets" from it.
- **Every change of a driver.** Faze4 times each joint's moves from every
  change with its id and value, which a reading of the pose does not give; it
  keeps its own `onDriverChange` beside `usePose()`.
- **The handle's type.** The helper exports `Layer`, `Pose`, `Player` and the
  readings but not `ViewerHandle`; Faze4 spells it
  `ReturnType<typeof useViewer>`.
- **The pose's keys.** `usePose()` answers `Record<string, number>`;
  SO-ARM100 casts it to its six named inputs.

Two things bear on decisions already open:

- **The name `usePlayer()`.** Faze4 and reBot each keep a wrapper of their
  own named `usePlayer` (for their messages and, in Faze4, the sequence) and
  import the helper's hook under another name, `useViewerPlayer`. The name
  was taken from those two apps, and it collides with them.
- **Item 3, the types.** For these ports each app was type-checked against
  the helper with a configuration written outside the project: the widget's
  compiler, `paths` mapping `@machinome/viewer/app` and `react` to the
  framework checkout's sources and declarations, and a declaration for
  `*.css`. Taking the handle as itself and not as `any` showed a camera
  passed as a plain array in reBot and Faze4 and two more loose types in
  Faze4, all corrected in the ports; Faze4's `Tool.tsx` has two errors of
  its own that the ports did not touch. The Enigma's, the Curta's and
  SO-ARM100's apps check clean. So a check of an app's types is feasible
  today with nothing installed in the project; what is missing is a place
  for that configuration to live.

## What the catalogue's apps showed

From 13 December 2026 the pilot had an app written for every model of the
site's catalogue (the workspace's `workflow/ongoing/model-apps-queue.md`).
What those apps show is added here as each is built.

- **The manual gives a driver's range in the wrong unit.** The viewer
  manual's page on the handle says of `drivers()`: "Default/range are native
  values" (`docs/reference/viewer/viewer-handle.rst`). The default is native;
  the range is not. `machinome/simulation/driver.py` declares `range` "in
  DESIGN units, like an instruction target and unlike `default`", and the
  handle hands it on as declared. The Metamaquina 2's `z` shows the
  difference: it is held in degrees of the Z screws, default -43200, scale
  about -0.003472 mm per degree, range (0, 150) in millimetres. An app that
  read the page and compared a native value against the range would compare
  degrees with millimetres. The page's sentence is the defect; nothing in
  the code is. It is not corrected here.

- **A posed model's app cannot own the timeline.** The Fender-Bender
  (`3D-Printers/fender-bender`, `18220bd`) had a demonstration written on
  `time`. The development page plays a posed model's timeline by itself, so
  the loops moved under the app while its readouts said 0 mm; `setTime` is
  overwritten by the autoplay and `setSpeed` refuses 0. The project removed
  its demonstration to give its app the machine. The ZeroBug (`Robots/ZeroBug`,
  `f3f5e42`) met the same: its gait moved with `time`, and now moves with
  its phase input alone. So did the SpiderBot (`35e0bc1`), whose gait and
  wave moved with `time`, and AlbertPro (`97efe27`), whose approved mock
  had a clock with Play and Pause that the page cannot give, and the posed
  Pascaline (`Calculators/calculators-reconstruction`, `45b9a8f`), whose
  demonstration opened playing under the page: five models of the
  catalogue changed to take their motion off the clock. The Pascaline's
  tests that sampled the demonstration with `@testing_steps` had to be
  rewritten as loops over the new input, the decorator sampling `time`
  only.
- **Drivers cannot follow a parameter.** The same model now holds a slack
  and a lift for each channel, written out five times, because a driver is a
  class declaration read before any parameter is known. A buffer built with
  more channels has no input for the further ones.
- **The development page hands a test no handle.** To read drivers back in
  headless Chromium the project's check wrapped `mountDevelopment` in an
  init script, copying the frozen module object.
- **A narrow window leaves an app little room.** At 420 px wide the open
  navigator leaves the app about 125 px; the check collapsed it.

- **The moves come in alphabetical order.** `instructions()` lists a
  model's instructions by name, not in the order the model declares them.
  The Metamaquina 2's app (`3D-Printers/Metamaquina2`, `245b682`) and the
  Fender-Bender's each restate the order in the app and pin it with a test.
- **The handle's type, again.** The printers' common panel spells it
  `ReturnType<typeof useViewer>`, as Faze4 does (item 3).

- **A child that rebinds its own port publishes an earlier pose.** In the
  abacus (`Calculators/calculators-reconstruction`, `155680e`) a column's
  `simulate()` set its ports to their own current values, to keep a
  fallback for a column built alone. Numeric `set_state` behaved, so every
  test of the model passed; the publication walk wrote the earlier numeric
  pose, or the fallback, in place of the root's symbolic binding, and the
  published picture did not follow the drivers at all. Only `viewer.json`
  showed it. The manual's "parent simulates before children" does not
  cover the case. Found because the app made the picture's motion the
  thing looked at.
- **A stopped development server leaves its children.** `machinome
  develop` killed by its process id leaves a `multiprocessing.spawn`
  child and its resource tracker running, each child holding the file
  watches (one held 221). After six apps' checks twelve such processes
  were left and the next server failed with "inotify instance limit
  reached". Not an app finding; met while building them.
- **`machinome test` does not find an app's test.** It runs the test
  file named after the model's module; a `test_app.py` beside it is run
  by `unittest` or `pytest` (the three printers).
- **A mechanistic model's app has no hook.** The helper gives an
  event-driven model `useMachine()` and `usePlay()`, and a posed one
  `usePose()` and `usePlayer()`; a mechanistic model's app reaches its run
  through `useViewer().run()`, keeps the handle itself (each call answers
  a new object), subscribes to `onCommit` by hand, and restates the
  handle's interface, no type being exported. The Pascaline's page
  (`45b9a8f`) does so for its mechanistic model, as the Curta's does.
- **An event-driven entry is not drawn.** A request on an event-driven
  machine lands at once, so the wheel would jump to its end. The
  Pascaline's page draws the entry itself: one `move` a frame to where the
  wheel has turned by then, the machine committing each step and its
  carries as the wheel reaches it.

## What this note does not cover

Two limits of the app toolchain are recorded elsewhere and are not repeated
as findings here: an app is bundled only from a source checkout of the
repository, an installed viewer refusing by name (stated in the manual's
`howto/give-a-model-its-app`), and the Studio rebuilds only when a Python
file changes (`packages/machinome-studio/workflow/warts.md`). The first
bears on a release of this feature more than any item above.
