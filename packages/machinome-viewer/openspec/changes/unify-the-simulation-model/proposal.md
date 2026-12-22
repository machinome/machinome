## Why

The framework's change of the same name, `unify-the-simulation-model`
(`packages/machinome/openspec/changes/unify-the-simulation-model/`),
replaces the three ways a machine is simulated with one model of signals
and time, and removes from everything a developer sees the notion of a kind
of machine. This is the viewer's side of it, its contract stated in section
25 of that change's `design.md` and carried out at its task 4.6.

The pilot, 20 December 2026: "I want to get rid of mechanistic and posed
and event-driven. There won't be a property to name. This "kind" thing is
terrible, I want to remove the property "kind" from everywhere and not see
this word anymore as an entity in code." Of the document: "Only the new
form. 0.9 bundles the viewer in the application, so the loss is not that
much."

The viewer today has two runtimes and three page handles. The posed page
sets drivers (`setDriver`) and plays a looping timeline; a document carrying
the mechanistic program is driven through `viewer.run()` in a worker
(`widget/src/run`, 8,719 lines outside tests); a document carrying the
event-driven block is driven through `viewer.machine()` in the page's
thread (`widget/src/clocked`, 2,267 lines), with a clock transport and
drawn transitions beside it. It reads document versions 1 to 16 and
declares viewer API 35.

The pages that need the one model now, from the framework's proposal: the
Pobeda car's engine, whose page plays the motor itself, two requests a
frame; the astrarium and the marble machine, whose motors exist only in the
mechanistic model; the Curta, whose hand controls exist only in its
mechanistic model; the Enigma, whose app and whose case slider run on the
event-driven runtime. The cost, in the pilot's words of 19 December 2026:
"The car needs to keep viable, it's the heaviest model. Also enigma and
curta need to keep computationally viable."

## What a page and an app write

From the framework's proposal, "What a developer writes":

```ts
// before: three ways
viewer.setDriver('crank', 90);                        // posed
viewer.run()?.move('crank', { by: 360 });             // mechanistic
viewer.machine()?.move('crank', { by: 360 });         // event-driven

// after: one way, every machine
const machine = viewer.machine();
const [throttle] = await machine.signal('throttle', { to: 0.6, duration: 0.5 });
const moved = await machine.signal('Add');            // one entry per input
machine.stop();                                       // time stops
machine.run();                                        // time runs again
```

A machine runs from the moment it is loaded. There is no play button.
Every signal answers a list, one `{input, status, admitted}` per input it
moved, a list of one for a single input (ruling 5); `admitted` is the travel
since the signal was sent, in the input's units, and `status` one of
`active`, `completed`, `blocked`, `cancelled` (ruling 4). An entry that
ended `blocked` also carries `stops`, the stops that halted that input, as
a run reports them; any other entry carries an empty list (the framework's
ruling 21, 22 December 2026: "add the stops"). The speed is a
positive timescale; `setSpeed(0)` is refused, naming `machine().stop()`
(ruling 1). A page's `?t=` is elapsed seconds, the machine run from rest to
that instant before the first drawing; `?autoplay=` is gone (ruling 10).

In an app, `useViewer`, `useLayers`, `useMachine` and `usePlayer` work on
every machine. `usePose` and `usePlay` are gone.

## What Changes

- **One runtime.** The event-driven runtime grows as the framework's engine
  grows (that design's sections 2 to 13): the clock in every bank, signals,
  runs as one request over a path in time, landing in the one moving name
  or the clock, the two corrections of 19 December 2026, second-degree
  levels, the memory kept at signal instants, `rate=` and `Play` on that
  memory, halts, zero duration, instructions as named signals. The
  mechanistic runtime is deleted except the pieces the one runtime imports.
- **Time runs every frame.** Every animation frame advances the machine's
  clock by the frame's wall seconds times `speed()`, capped as one frame's
  advance is capped today. A frame at rest adds to the clock and does
  nothing else.
- **`viewer.machine()` exists on every machine** and answers
  `signal(name, {to, by, duration})` and `signal(name)` with a promise of a
  list of `{input, status, admitted}`; `state`, `snapshot`, `restore`,
  `reset`, `run()`, `stop()` and `run(seconds)` on a stopped machine;
  `identity`, `clock`, `order`, `drivers` and `states` as they are. On the
  viewer, `speed`, `setSpeed` (positive only), `onMachineChange`,
  `controls`, `drivers` and `instructions` stay.
- **The app's hooks** `useViewer`, `useLayers`, `useMachine` and `usePlayer`
  work on every machine; `useMachine` answers the bank with no `drawing`;
  `usePlayer` plays an instruction as a named signal and stops it, ending
  its signals where they stand.
- **The panel and the parts send signals.** The drawn transitions go: the
  bank at each frame is the transition. Every input keeps a nudge and a
  jog, and every machine the speed ladder; play, pause, step and the
  readout of elapsed time go (item 4 of "Not stated by the plan"). A
  dragged slider sends, at each move of the hand, one signal to where the
  thumb is, over the time the hand took, in the machine's seconds: the
  pilot's idea, shown to him on a real page and approved on
  21 December 2026 (known point 4).
- **One document form.** The loader reads version 17 alone, with its
  `machine` block on every machine, and refuses every older version by
  name, saying to export again; `$t` is refused with them. The clock is the
  name `time` in the formulas of a motor's position.
- **One corpus,** the framework's, copied byte for byte and replayed; the
  running and time-drive corpora go.
- **The cost is pinned** by deterministic counters in the runtime's tests.
- **The instant of a page and a still is elapsed seconds**: the export
  page's `?t=` and `machinome viewer capture --time`, the machine run from
  rest to the instant.
- **Names**: no viewer name says `Clocked` or `Run…` of a kind of machine;
  the API version rises and the bundle reports document version 17 alone.

## What is removed

Every member and option below is refused where it is called or given,
naming what to write (the framework's design, section 22, last rows; the
mount options and `clockPlaying()` by items 2 and 3 of "Not stated by the
plan: for the pilot"):

| Called | What the refusal says to write |
| --- | --- |
| `viewer.run()` | `viewer.machine()`, which every machine has |
| `viewer.setDriver(id, value)` | `machine().signal(id, {to: value})` |
| `viewer.driver(id)` | `machine().state()[id]` |
| `viewer.onDriverChange(fn)` | `viewer.onMachineChange(fn)` |
| `viewer.setTime(t)` | `machine().run(seconds)`; `?t=` for an instant from rest |
| `viewer.trigger(name)` | `machine().signal(name)` |
| `machine().move(input, {to or by})` | `machine().signal(input, {to or by, duration})` |
| `machine().trigger(name)` | `machine().signal(name)` |
| `machine().step()` | `machine().run(seconds)` |
| `machine().rate(input, rate)` | `rate=` on the model's `drives`, switched by a signal |
| `machine().clockPlaying()` | nothing: time runs from the moment the machine is loaded until the page calls `machine().stop()` |
| `machine().setClockPlaying(b)` | `machine().run()`, `machine().stop()` |
| `machine().drawing()` | nothing: the bank at each frame is the transition; `state()` |
| `viewer.setSpeed(0)` | `machine().stop()` |
| `?autoplay=` | nothing: a machine runs from the moment it is loaded; `?t=` for an instant |
| the mount options `animation`, `autoplay` | nothing: there is no timeline, a machine runs from the moment it is loaded; `machine().stop()` |
| the mount option `time` | `machine().run(seconds)` on a stopped machine; `?t=` for an instant from rest |
| the mount option `run: {dt, record, autostart}` | nothing: there is no step (`dt`); what `machine().run(seconds)` answers (`record`); a machine runs from the moment it is loaded (`autostart`) |
| the mount option `run: {nudge, jog}` | nothing: the panel's nudge and jog take the pace the model's own instruction states |
| `usePose()` in an app | `useMachine()` |
| `usePlay()` in an app | `usePlayer()` |
| a document of a version before 17 | export again |

`machine().trigger` and `machine().step` are not in the framework's list of
removed page words; they go by the pilot's "yes, remove trigger, signal is
enough" and because there is no step.

## Ruled on 20 December 2026, as they touch the viewer

The framework proposal's numbering:

1. `viewer.setSpeed(0)` is refused, naming `machine().stop()`; the speed
   stays a positive timescale.
4. A signal's entry: `admitted`, the travel since the signal was sent, in
   the input's units; `status`, one of `active`, `completed`, `blocked`,
   `cancelled`; a page's promise answers the same words.
5. Every signal answers a list, one `{input, status, admitted}` per input it
   moved, a list of one for a single input.
9. The document is version 17, its block `machine`, gaining `rates` and
   `plays`; the clock named `time` in the formulas where a motor reads it;
   `$t` and the `animation` object (`fps`, `frames`, `loop`) gone.
10. A page's `?t=` and `machinome viewer capture --time` are elapsed
    seconds, the machine run from rest to that instant with the signals
    that are on by default and nothing sent; `?autoplay=` is removed.
11. The other uses of the word `kind` stay: a control's `kind`, `button`,
    `turn` or `slide`, on `controls()`.
14. A model reads no time; the clock is read by a test as `sim.time` and by
    a page as the machine's time.

## Ruled on 21 December 2026, as they touch the viewer

The framework proposal's numbering, each built in its engine and done the
same way by this change's runtime (the framework's `evidence.md`, "3.5a",
"3.15" and "3.16, built"):

18. A range on a part a `rate=` relation moves is judged where a run ends
    and at scheduled instants, not refused at load; it halts no signal.
19. A whole-number input glides through fractions while its signal is on
    its way and stands whole where it ends.
20. A run is never refused for being long: the limit bounds the events one
    relation fires in a row with no time passing between them.

Built with them, from the framework's review of its tasks 3.14 to 3.16: a
joint coordinate is named by its part's path of linked names, as a stop
reports it; and for each input the machine keeps no more than the signal
on its way and one replaced signal still to be listed, so a page answers
the promise of a signal no run will list when it is replaced.

## Known and not solved

- **How a slider follows the hand** (the framework's known point 4). The
  pilot, 20 December 2026: "The slider issue, I have an idea: the slider
  moves the input following the time scale. onslide on one side measures
  the percent, calculate the timescale, and signal for it to follow. should
  work." The framework's note reads it, not checked with him, as: each move
  of the hand sends a signal to where the thumb is, over the time the hand
  took, converted to machine seconds by the timescale. This change shows it
  to him on a real page before the panel's drag is built, and builds the
  drag only on his answer. **Answered on 21 December 2026.** Shown on the
  floor's port on a scratch copy of the OpenMANIPULATOR-X, built to that
  reading: each move of the hand one signal to where the thumb is, over
  the time the hand took, in the machine's seconds (wall seconds times
  the speed); the thumb the hand's while it is held, and showing where the
  input stands once released; a thumb that jumped (a click on the track, a
  key) one signal over the input's own pace, as a typed value. His
  answer: "slider is great". The drag is built so (task 4.11).
- **Films of machines positioned from the old timeline** (known point 3)
  belong to the movie's companion; the on-demand mount this change gives
  (`machine().run(seconds)` on a stopped machine, a bank restored per
  frame) is what the films' check uses.

## Not stated by the plan: for the pilot

Brought to him before anything they touch is built (task 0.2). All four,
as ruled below, are written into the specs of this change
(`specs/viewer-package/spec.md`), its design and its tasks.

1. What `machine().run(seconds)` answers on a page, and whether it is
   refused on a machine whose time is running. **Ruled on 21 December
   2026 ("accept"):** it answers what `sim.run(seconds)` answers a test,
   the same record with the same names (`origin`, `end`, `commits`,
   `stops`, `signals`), as plain data and at once, not a promise; on a
   machine whose time is running it is refused, naming `machine().stop()`.
2. How a page reads whether the machine's time is running, now that
   `clockPlaying()` goes. Smallest: no member; a page that stops time knows
   it did. **Ruled on 21 December 2026 ("accept"):** no member. If
   the panel is given a control that stops time, a reader is brought back
   to him with that decision.
3. The mount options that paced the timeline or the mechanistic run:
   `time` (an instant of the loop), `autoplay`, `animation` (the timeline's
   bar), and `run` (`dt`, `record`, `autostart`, `nudge`, `jog`). The plan
   names none of them. Smallest: each refused naming what to write, as the
   page members are, and `speed` kept. **Ruled on 21 December 2026
   ("accept"):** `animation`, `autoplay`, `time` and `run: {dt, record,
   autostart}` are each refused at mount, by name, saying what to write;
   `speed` stays; a page that calls `machine().stop()` as soon as the
   document is loaded gets the machine at rest, at time zero, no frame
   having moved it. `run: {nudge, jog}` go with item 4.
4. What the panel's nudge and jog ask for once a request is a signal over a
   duration, and whether the panel shows the machine's clock on every
   machine. **Ruled on 21 December 2026 ("Accept"), the nudge and the
   jog:** a nudge sends one signal `by` the amount the panel shows,
   editable as today, over the pace the model's own instruction states for
   that input, or 0.2 s where it states none, in machine time; a jog stays
   on every input: holding sends a signal toward the end of the input's
   range at the nudge's pace, keeps going on an input with no range, and
   releasing ends the signal where the input stands; one pace an input
   serves both; `run: {nudge, jog}` at mount are refused with the rest of
   `run`, nothing replacing them. **And the clock ("accept"):** the panel
   keeps the speed ladder on every machine; play/pause and step go; no
   readout of elapsed time. Nothing in the panel stops time.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `viewer-package`: the one runtime, the page's `machine()`, the speed, the
  loader of the one form, the panel and the parts, the frame (written by
  another hand in this change).
- `model-app`: the hooks on every machine; `usePose` and `usePlay` refused.
- `layers`: layers on every machine; the reader capabilities read version 17.
- `running-target-endpoint`: a signal's exact target and the snapshot.
- `snapshot-capture`: `--time` in elapsed seconds, one document form,
  every still on demand.
- `development-server`: the machine kept or reset on a republish by its
  identity; no animation controls.
- `inspector-layout`: machine chrome without a kind.
- `user-documentation`: the manual of one machine model, its hooks and its
  removed members.
- `viewer-distribution`: the earlier capability declarations removed; the
  film-annotation declaration no longer fixes the document versions.

### Removed Capabilities

Every requirement of each is removed, their runtime being deleted:
`constant-block-motion-reuse`, `finite-convex-profile-contact`,
`follow-prefix-replay-cache`, `incremental-path-piece-evaluation`,
`kink-probe-throughput`, `minimal-path-input-retention`,
`running-two-envelope-follow`, `standing-bound-bind-cache`.

## The other changes open in this package

Three changes stood unarchived in `openspec/changes/` when this change was
written. Each was put to the pilot, and each is archived on this branch as
he ruled below; this change applies none of them a second time.

- **`execute-running-time-drives`** collides. Its six tasks are done and its
  five requirements are already in the baselines (viewer-package "A maker
  operates an autonomously powered running machine", "An autonomous
  mechanical stop does not stop elapsed time", "Time-drive compatibility is
  checked before execution", "Producer time-drive parity includes browser
  acceptance"; viewer-distribution "Installed viewer support includes
  retained time drives"), and this change removes or replaces every one of
  them. Archiving it after this change would add them back. **Ruled on 21 December
  2026 ("accept"):** archived as it stands on this branch, nothing applied
  a second time (`archive/2026-12-21-execute-running-time-drives`).
- **`slide-and-turn-parts`** collides. None of its nine tasks is done; its
  deltas modify four requirements this change also modifies (viewer-package
  "The viewer declares its API version", "A maker presses and turns the part
  itself", "A host reads the controls a document's parts carry", and "A
  controls table the viewer cannot resolve is refused by name") in terms of
  the mechanistic run ("the run commits", "a document carrying a program",
  API 13). Its aim, a part dragged along its sliding direction and lift and
  turn reachable apart, would have to be restated as signals on the one
  runtime, or withdrawn. **Corrected and ruled on 21 December 2026
  ("accept"):** its boxes were never ticked, but the work shipped (commit
  `b02c4a45`, the changelog's "Touching the parts", sliding in the
  baseline); archived as it stands on this branch, nothing applied
  (`archive/2026-12-21-slide-and-turn-parts`). Its gestures are rewritten
  as signals by this change with the rest of the panel.
- **`scripted-camera`** collides in part. Its implementation is done and one
  task (sync and archive) is open. Its first requirement, "Scripted
  viewpoints preserve the machine" (`setView`), does not touch this change.
  Its second, "Offline posed capture can avoid idle rendering", speaks of a
  posed model, of the host changing time, and refuses a running or clocked
  document on demand; this change removes changing time from the page and
  runs every on-demand machine with `machine().run(seconds)`. Archived as it
  stands it would add a requirement naming kinds of machine. **Ruled on
  21 December 2026 ("ok, accept it"):** archived as it stands on this
  branch (`archive/2026-12-21-scripted-camera`), its two requirements
  entering the baseline as written and built; this change removes the
  second by name and keeps the first. He asked first whether a film could
  still be previewed in the viewer: yes, by `setView` and the on-demand
  mount, which stay.

## Impact

- Source: `machinome/viewer/web/widget/src/clocked/` grown and renamed;
  `widget/src/run/` deleted but for the jump walk, `nextAfter`,
  `evaluateExpression`, `JUMP_PRIMITIVES`, `PathHost` and `ProgramJump`;
  `viewer.ts` (the handle, the frame, the loader's dispatch), `options.ts`,
  `widget.ts` (`?t=`, `?autoplay=`), `playback.ts`, `runControls.ts`,
  `clockedControls.ts`, `partControls.ts`, `drivers.ts`,
  `machineChange.ts`, `version.ts`, `widget/app/index.tsx`, `develop.ts`,
  `package.json` (`machinomeViewerApi`, `machinomeDocumentVersions`);
  `machinome/viewer/web/capture.py` and `stage.py`.
- Tests: the runtime's tests rewritten as signals and runs; the running,
  time-drive, source-timing, profile and Follow tests and their corpora and
  fixtures deleted, each named with what replaced it; new counter tests.
- `README.md` (one sentence names the three kinds), `CHANGELOG.md`,
  `workflow/warts.md`, the ADRs.
- The viewer's pages of the Machinome manual, with the framework's phase 6.

## Standing

The viewer's side of a plan whose interfaces the pilot ratified between 19
and 20 December 2026; this text has not been read by him. Nothing here is
built, and nothing authorizes building, merging, pushing or publishing.
