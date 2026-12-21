## Context

### Where the authority is

The framework's change `unify-the-simulation-model` is the authority:
its proposal's "What a developer writes" (a page, an app) and "Ruled on
20 December 2026" (rulings 1 to 17, cited here as "ruling n"), and its
`design.md` section 25, the `machinome-viewer` entry, which is this
change's contract. Its sections 2 to 13 state the engine the viewer's
runtime mirrors, section 19 the document, section 20 the corpus, section 22
the refusals and section 23 the cost. Where this design needs something the
plan does not state, the sentence says "(Not stated by the plan: for the
pilot.)" and the item is listed in the proposal's section of that name.
Nothing a page or an app writes is added here.

The evidence is the framework's: the spike `clock-with-inputs` (commit
`5bfbe857` for the viewer's runtime: "what several moving inputs need is
derived at load") and `rate-while-on` (commit `ec799a52`, node recomputing
29 of 29 square roots bit-identically). Their code is throwaway; this design
takes their findings, never their spellings.

### What exists today

- **Two runtimes.** `widget/src/run` (8,719 lines outside tests) executes a
  document's mechanistic program in a worker (ADR-045), with its own corpus
  (`src/running-corpus.json`, `src/time-drive-corpus.json`) and the caches
  of eight capabilities this change removes. `widget/src/clocked` (2,267
  lines) executes the event-driven block in the page's thread (ADR-062),
  with `src/clocked-corpus.json`. The second imports `nextAfter`, the jump
  walk, `evaluateExpression`, `JUMP_PRIMITIVES` and the `PathHost` and
  `ProgramJump` types from the first.
- **Three page handles.** Posed: `setDriver`, `driver`, `onDriverChange`,
  `trigger`, `setTime` and a looping timeline with its bar (`playback.ts`,
  `animation`, `autoplay`). Mechanistic: `viewer.run()` (`RunHandle`, with
  `dt`, `tick`, `step`, `move`, `rate`, `trigger`). Event-driven:
  `viewer.machine()` (`ClockedMachine`: `move`, `trigger`, `state`,
  `snapshot`, `restore`, `reset`, `identity`, `clock`, `order`, `drivers`,
  `states`, and `step` and `rate` refusing) with `clockPlaying`,
  `setClockPlaying` and `drawing` (`MachineHandle`).
- **The frame.** A clock transport advances a declared clock by
  `clockAdvance` (`src/clocked/clock.ts`: wall seconds times the speed,
  capped at four frames' worth); an instruction is one request drawn over
  its duration (`clocked/drawing.ts`, ADR-064, ADR-065); a dragged slider is
  one posed request a frame (ADR-081).
- **The app's helper** (`widget/app/index.tsx`): `Viewport`, `useViewer`,
  `useLayers`, `useMachine` (bank and `drawing`, refusing a model that is
  not event-driven), `usePlay`, `usePose` and `usePlayer` (refusing a model
  that is not posed).
- **The declarations**: `package.json` declares `machinomeViewerApi` 35 and
  `machinomeDocumentVersions` 1 to 16.
- **Findings** in `workflow/warts.md`: "An event-driven request loses an
  event that lies a few ulps past its start" (19 December 2026); "A slider
  cannot be held while the clock's transport plays".

## Goals / Non-Goals

**Goals:**

- One runtime and one page handle for every machine, with no member,
  branch, document block or hook that names or asks what a machine is.
- Everything the framework's proposal says a page and an app write, on
  every machine; every removed member refused naming what to write.
- The runtime replays the framework's one corpus byte for byte.
- The cost kept: a frame at rest adds to the clock and does nothing else; a
  run with one signal on its way does the work today's request does on the
  same travel; a motor nothing reads does no solving. Pinned by counters.
- The pilot's slider idea shown to him on a real page before the panel's
  drag is built.

**Non-Goals:**

- Any word a page or an app writes beyond the plan's. The items the plan
  leaves unstated go to the pilot (proposal, "Not stated by the plan").
- A timescale a model declares; the viewer's speed stays the one timescale.
- Migrating any project's page or app. The catalogue's pages are migrated
  on their worktrees after this lands, outside this change.
- New film features; the films' companion is the movie's.

## Decisions

### 1. The one runtime is `widget/src/clocked`, grown

It grows as the framework's engine grows, section by section of that
design: the clock in every bank under the id `time` (section 8); signals,
their exact end instants and replacement (section 2); a run as one request
over a piecewise path in (clock, moving inputs) (section 3); the
classification of a level over the set of names moving on a piece, derived
at load from the per-input shapes the document carries and kept per set
(section 4); landing in the one moving name, otherwise in the clock, with
two crossings at one instant in different names taken in bank order
(section 5); second-degree levels by one square root per monotone stretch,
landed by the far-side walk (section 6); the memory kept at signal
instants, `rate=` and `Play` on it (sections 8 to 10); halts (section 11);
zero duration and the set of inputs a part's position reads, derived from
the same expressions at load, colours excluded (section 13); an instruction
sent as the signals it states, several drivers allowed (section 14).

The two corrections of 19 December 2026 are made first, red-first on
today's request: the branch before a crossing is read where the path
resumes, not at the midpoint (`src/clocked/events.ts`, line 228, the
warts entry of 19 December 2026); the next event is chosen by its landing
instant, not by solved fraction (`src/clocked/machine.ts`, line 213).

It stays in the page's thread (ADR-062). The worker of ADR-045 goes with
the runtime it ran. *Not taken:* moving the one runtime into a worker. The
Curta's page already makes one request a frame in the thread (19 ms with the
pose, 24 November 2026), and a worker would add a round trip to every
signal's answer.

From `widget/src/run` the runtime keeps exactly what it imports today
(`run/jumps.ts`: `nextAfter` and the jump walk; `run/program.ts`:
`evaluateExpression`, `JUMP_PRIMITIVES`, `PathHost`, `ProgramJump`),
moved into a module the runtime owns, and the rest of `widget/src/run` is
deleted with its tests. The list is read from the imports; the builder
confirms it with the import graph before deleting.

### 2. Time runs every frame

Every animation frame of a continuous viewer makes one run of
`clockAdvance(wall seconds, speed())` seconds, the cap kept as today
(four frames' worth at the current speed, wall time beyond it lost). A
frame in which nothing is on its way and no part a `rate=` relation moves
is read adds to `time` and does nothing else: no relation examined, no
level evaluated, no pose, no draw. That is what the counters pin.

A frame draws only when its picture changed (ADR-080): a frame at rest
draws nothing; a frame in which a signal or a motor moved a part poses and
draws once. The page is told of a change (`onMachineChange`) in a frame in
which a bank value other than `time` moved, never for a frame in which
only `time` moved (the viewer-package delta).

A machine's time runs from the moment it is loaded. `machine().stop()`
stops it: frames add nothing and signals on their way stand. `machine().run()`
starts it again. `machine().run(seconds)` on a stopped machine lets exactly
that many seconds pass as one run and draws once; it is how an on-demand
mount (a still, a film's take) brings a machine to an instant.

### 3. The page's handle

`viewer.machine()` answers on every machine; it is `null` only while no
document is loaded. It answers:

- `signal(name, {to, by, duration})` and `signal(name)`: refused when sent,
  by name, changing nothing, for the framework's refusals (section 2: both
  or neither of `to` and `by`, a bad duration, a state, `time`, an unknown
  name listing the inputs and instructions, `to`, `by` or `duration` on a
  named signal, a zero duration where a part's position reads the input, a
  level of degree above two). Otherwise a promise of a list, one
  `{input, status, admitted}` per input the signal moved, a list of one for
  a single input (ruling 5), resolved when every one of its signals has
  ended: arrived (`completed`), halted by a stop (`blocked`), replaced, or
  ended by a restore, a reset or a player's stop (`cancelled`) (ruling 4).
  A refusal is thrown when the signal is sent, as the framework refuses it
  when it is sent; *not taken:* a promise rejected later, which would let a
  page believe a refused signal was sent.
- `state()`: the bank, `time` included; `snapshot()`, `restore()`,
  `reset()`: the bank and not the signals, `restore` and `reset` ending
  every signal on its way with status `cancelled` (framework section 8).
- `run()`, `stop()`, `run(seconds)` (section 2 above).
- `identity()`, `clock()` (always `'time'`), `order()`, `drivers()`,
  `states()`, as they are.

On the viewer: `speed()` and `setSpeed(speed)` with a positive finite
timescale, `setSpeed(0)` refused naming `machine().stop()` (ruling 1), a
negative or non-finite speed refused as today; `onMachineChange`,
`controls`, `drivers`, `instructions` as they are.

`usePlayer().stop()` needs the runtime to end a signal where it stands
with status `cancelled`. That is a viewer-internal operation with no
Python word and no page member.

### 4. Removed members throw, naming what to write

Each removed member stays on the handle only as a function that throws an
error naming what was called and what to write (the table of the
proposal, "What is removed"). The texts are the builder's; the substance
is the framework's section 22. They live in one module of the viewer, the
only place the old words are spelled, as the framework keeps its table of
refusals in one module.

### 5. The app's hooks

- `useViewer()` answers the handle, as today.
- `useLayers()` answers the layers on every machine, as today; it is told
  nothing by a change of the bank alone.
- `useMachine()` answers `{bank}`, the bank as `state()` answers it,
  frozen, re-rendering after every `onMachineChange`; its `drawing` field
  goes. It refuses no machine. A frame in which only `time` moved is not a
  change the page is told of, so it re-renders nothing.
- `usePlayer()` plays an instruction by `machine().signal(name)`, and keeps
  its words: `playing`, `play(name)` resolving `'ended'` or `'stopped'`,
  `stop()`. Its `stop()` ends the play's signals where they stand. It
  refuses no machine.
- `usePose()` and `usePlay()` stay exported only as refusals: an app that
  calls either is refused in its place (`AppRefusal`), the notice naming
  the hook and `useMachine()` or `usePlayer()`. *Not taken:* removing the
  exports, which would make an app that imports one fail at bundling with a
  bundler's message that says nothing of what to write.

### 6. The panel and the parts send signals

The automatic panel, the parts a `controls` table names (on every machine,
framework section 15) and the instruction buttons send signals. A press on
a part sends its instruction's named signal; a turn or a slide sends
signals on its input. The drawn transitions (`clocked/drawing.ts`) go: the
bank at each frame is the transition. The panel's exact gestures are the
viewer-package delta's.

**The slider.** The pilot's idea of 20 December 2026: "The slider issue, I
have an idea: the slider moves the input following the time scale. onslide
on one side measures the percent, calculate the timescale, and signal for
it to follow. should work." The framework's note reads it, not checked with
him: each move of the hand sends a signal to where the thumb is, over the
time the hand took, converted to machine seconds by the timescale. It is
shown to him on a real page (a working page on the floor's port, on a
scratch copy of a real model with a slider: the Enigma's case or the
Curta's selectors) before the panel's drag is built; the drag is built on
his answer and only then. The drag of ADR-081 (one posed request a frame)
belonged to the event-driven runtime's requests; what replaces it waits for
his answer.

### 7. The loader reads one form

The loader reads version 17 alone, the `machine` block on every machine
(`identity`, `clock` always `"time"`, `own`, `commits`, `bounds`, `limits`,
`rates`, `plays`) and `controls` on every machine, and refuses every older
version by name, saying to export again (ruling 9). `$t` is refused with
them: no version 17 document publishes it. A version 17 document carrying a
`program` block or an `animation` object is malformed and refused by name.
`package.json` declares `machinomeDocumentVersions` `[17]`; the report, the
bundle and the handle say the same (`viewer-distribution`, unchanged in its
single-declaration rule).

A motor's part is placed by the expression the document publishes over the
bank, the memory ids and the clock (framework sections 9 and 19), so the
pose needs no evaluator of its own; a play's follower likewise.

### 8. An instant is elapsed seconds

The export page's `?t=` runs the machine from rest to that instant, with
the signals on by default and nothing sent, before the first drawing; then
time runs on from there. `?autoplay=` is refused naming `?t=` (ruling 10).
`machinome viewer capture --time` mounts on demand and runs the stopped
machine from rest for `--time` seconds with `machine().run(seconds)`, then
draws once. Every staged document is captured on demand: the continuous
path that a document with instructions or a mechanistic program needed
goes, since nothing is played and no program exists.

### 9. The development page keeps or resets the machine by its identity

A republish whose `machine` block's identity is unchanged keeps the
machine, its bank, its clock and its signals on their way, as the
event-driven machine is kept today; otherwise the new machine is loaded at
rest and the page says it was reset. This is today's rule, by identity, on
every machine.

### 10. One corpus, byte for byte

The framework's one corpus (renamed from `tests/clocked-corpus.json`,
regenerated at its tasks 1.19, 2.8 and 4.3) is copied into the widget
byte for byte in place of `src/clocked-corpus.json`, and its replay test
pins the bytes. `src/running-corpus.json`, `src/time-drive-corpus.json`
and the Follow and profile fixtures are deleted with their tests. The warts
entry of 20 December 2026 (the copy lacks `EndpointRelease`) is closed by
the regeneration.

### 11. The cost, pinned by counters

The runtime counts relations examined, `nextEvent` calls, level
evaluations, bound evaluations, quadratic solves and poses, as a private
test seam no public module imports (the pattern of `src/clocked/cost.test.ts`
and of the framework's section 23). Pinned: a frame at rest, nothing but the
addition; a run with one signal on its way, the same relations examined,
`nextEvent` calls and level evaluations as today's request of the same
travel, numbers taken from the unmodified runtime before the first change
and written into the test as numbers; a motor nothing reads, no `nextEvent`
call, no level, no solve; a machine with no `State`, one pose per run end.
Milliseconds on the Curta's, the car's and the Enigma's pages are recorded,
not asserted (the framework's task 4.7).

### 12. Names

The four error classes and the interfaces named `Clocked…` (`ClockedError`,
`ClockedConflict`, `ClockedRangeError`, `ClockedRequestError`,
`ClockedMachine`, `ClockedRequest`, `ClockedSnapshot`, `ClockedCommit` and
the rest), the `Run…` names of the deleted runtime, the directories
`widget/src/clocked` and `widget/src/run` and `clockedControls.ts` are
renamed or deleted; the public type names follow the framework's
(`MachineError`, `MachineSnapshot`, `Run`, `Commit`, `Stop`,
`TooManyEvents`) where a page's TypeScript names them. A test greps the
widget's source for the identifiers the framework's section 21 lists, and
fails on any hit outside the table of refusals. The control's `kind`
(`button`, `turn`, `slide`) stays (ruling 11). The API version rises once
(`viewer-package`, "The viewer declares its API version").

### 13. Decision records

Superseded, read from their titles and confirmed from their text when the
records are written: ADR-045 (the run in a worker), ADR-057 (a self-read
edge), ADR-058 (a block per piece), ADR-060 (a step's path), ADR-064 and
ADR-065 (drawn requests), ADR-067 (play in the running bank), ADR-068 (time
drives), ADR-069, ADR-070 and ADR-071 (moving stops, contacts, determined
sources), ADR-072 (source timing), ADR-073 (a gesture at a declared tempo),
ADR-074 (path pieces), ADR-075 (`Follow`), ADR-089 (a posed model's hooks).
Amended: ADR-047 (one corpus), ADR-048 and ADR-053 (controls send signals),
ADR-054 (a constraint derived on the one runtime), ADR-061 (kinks on runs),
ADR-062 (the one runtime in the thread), ADR-063 (the clock in every bank,
a frame runs time), ADR-077 (an on-demand machine run by seconds), ADR-080
(a frame at rest draws nothing), ADR-081 (by the slider, on the pilot's
answer), ADR-085 (no drawing), ADR-088 (every machine). New records,
written after implementation confirms them: the one runtime with signals
and runs; the page's handle on every machine; time runs every frame; the
slider, once the pilot has answered.

### 14. The other changes open in this package

Stated in the proposal, "The other changes open in this package", as facts
for the pilot: `execute-running-time-drives` (implemented, synced, not
archived) and `slide-and-turn-parts` (not started, on the mechanistic run)
collide with this change; `scripted-camera` collides in its second
requirement. This change touches none of them; their archiving, rewriting
or withdrawal is the pilot's decision, and the order matters: archiving
`execute-running-time-drives` after this change would add back what this
change removes.

## Risks / Trade-offs

- [Every page and app of the catalogue that writes a removed member breaks
  on purpose] → Each refusal names what to write; the pages and apps are
  migrated on their projects' worktrees (the framework counted
  `setDriver(` on 48 lines in 23 files, `usePose(` 26 in 23, `.move(` 51 in
  30, `.run()` 9 in 9, `.machine()` 32 in 24).
- [A frame now always makes a run] → At rest it is one addition, pinned by
  the counters.
- [An app that re-renders once per frame while a signal glides costs a
  React render a frame] → It is what the app asked for by reading the bank;
  a frame in which only time moved re-renders nothing.
- [A motor's part moves while its bank does not change, so `useMachine()`
  does not re-render for it] → Stated as it is; an app that needs to show a
  motor's angle as it turns is brought to the pilot as a finding, with no
  hook added for it here.
- [The slider's drag is not built until the pilot answers] → A document
  with a ranged input keeps its typed value and nudges, which send signals;
  only the drag waits.
- [Square roots across two runtimes] → Landings never depend on the root;
  the corpus pins parity; the spike measured 29 of 29 bit-identical in node.
- [Every recorded snapshot and film take is refused once, as every
  identity changes] → Intended (framework section 19); re-recorded.

## Migration Plan

The framework's tasks place the whole of this change at its task 4.6. The
runtime's arithmetic can follow the framework's engine phase by phase,
since the corpus is handed to the viewer at tasks 1.19 and 2.8; the page,
the app, the panel and the loader wait for the one form at phase 4. The
tasks say which framework task each waits on. Nothing merges to `main`
before the framework's change does.

## Open Questions

The items listed in the proposal, "Not stated by the plan: for the pilot":
what `machine().run(seconds)` answers and whether it is refused on a
running machine; how a page reads whether time runs; the mount options
`time`, `autoplay`, `animation` and `run`; the panel's nudge and jog and
whether it shows the clock. And the slider, by the pilot's idea, shown
before it is built.
