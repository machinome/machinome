## Context

### Where the authority is

The framework's change `unify-the-simulation-model` is the authority:
its proposal's "What a developer writes" (a page, an app) and "Ruled on
20 December 2026" (rulings 1 to 20, the last three of 21 December 2026,
cited here as "ruling n"), and its `design.md` section 25, the
`machinome-viewer` entry, which is this change's contract. Its sections 2
to 13 state the engine the viewer's runtime mirrors, section 17 the names
of joint coordinates, section 19 the document, section 20 the corpus,
section 22 the refusals and section 23 the cost; its `evidence.md`,
sections "3.14" to "3.16, built", the three corrections of the engine the
runtime must make the same way. What the plan did not state for a page was
put to the pilot and ruled on 21 December 2026: this change's proposal,
"Not stated by the plan: for the pilot", items 1 to 4, cited here as
"page item n". Nothing a page or an app writes is added beyond those.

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
- **The panels.** The panel of a document carrying a `program`
  (`runControls.ts`) gives each input a
  readout, a nudge in each direction (`DEFAULT_NUDGE`, 1 design unit over
  0.2 s, both editable through `run: {nudge}`), a hold-to-jog (`DEFAULT_JOG`,
  1 unit a second, `run: {jog}`) and a transport: run, pause, step, the
  speed ladder (`ladderFor`) and an elapsed readout. The panel of a
  document carrying a `clocked` block (`clockedControls.ts`) gives each
  input a slider or a typed value and a
  nudge amount, drawn over `gestureSeconds`: the duration a declared `by=`
  instruction on that input takes for the travel, or `GESTURE_SECONDS`
  (0.2 s) where none states one, in wall seconds; and, where the machine
  declares a clock, a transport with play, pause, a step of the clock, the
  speed ladder and the clock's readout.
- **The mount options** (`options.ts`): `animation`, `time` (an instant of
  the loop, 0 to 1), `autoplay`, `speed` and `run: {dt, record, autostart,
  nudge, jog}`; an on-demand mount requires `animation: 'external'` and
  `autoplay: false`.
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
  drag is built (shown and approved on 21 December 2026).

**Non-Goals:**

- Any word a page or an app writes beyond the plan's and the pilot's
  rulings on the items the plan left unstated (proposal, "Not stated by the
  plan", ruled 21 December 2026).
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

**What the engine settled on 21 December 2026, done the same way here**
(framework `evidence.md`, "3.14" to "3.16, built"; rulings 18 to 20):

- *A row of events, never a run's count* (ruling 20, task 3.15). The
  runtime drops the count of a relation's events over a request and the
  caps on the surfaces one location enumerates (`clocked/events.ts`,
  `found.length > limits.maxCrossings` and the refusal in `solved`; in
  `run/jumps.ts`, which the runtime keeps, `span > limits.maxCrossings` and
  the other caps of a location over a piece with duration). It keeps, per
  relation and per switch of a rate law, the instant, the name landed in
  and the landing of its last event and how many it has fired in a row: an
  event at the same instant, or landed in the same name at the same value
  or at the next representable value beyond it, extends the row; anything
  else starts it at one; a row over `limits.max_crossings` refuses the run,
  nothing committed. Each run starts every row afresh (the page has no
  scheduled instants inside a run). A bound's partition of a piece is
  capped (`clocked/bounds.ts`) only on a piece of no duration, the
  zero-duration signals at the standing clock. `limits.max_crossings` keeps
  its key and value. The corpus's Counter step, once a run refused for
  1111 events over a second, is now a signal of zero duration refused
  naming `crank`, saying to give it a duration; the replay meets it as a
  refusal like any other.
- *The listing of replaced signals* (task 3.16). For each input the
  runtime keeps the signal on its way and no more than one replaced signal:
  one a run has listed and that was replaced since, which the next run
  lists `cancelled` once. A signal sent and replaced with no run between is
  listed by no run; a signal ended by `restore` or `reset` is kept only if
  a run listed it. A refused run puts back what it took. On a page a
  promise must still be answered: a signal replaced while the machine's
  time is stopped, or sent and replaced with no run between, is answered
  `cancelled` when it is replaced, since no run will list it.
- *A joint coordinate named by its path* (task 3.14). The engine keys a
  joint coordinate by the part's path of linked names with no rule on the
  segments (`Column 9.earth_beads-3.travel`), the name a stop and a judged
  range give it, and no published expression names such a coordinate.
  Nothing is built here for it: the loader takes a bound's `coordinate` as
  any non-empty string (`clocked/document.ts`, `readBound`), never resolves
  it as a name, and a stop reports it verbatim (`clocked/machine.ts`). No
  task is added; the delta's scenario passes on today's loader.
- *A range on a part a motor turns is judged* (ruling 18). The producer
  compiles no constraint for it, so the document publishes none; the
  runtime keeps its refusal at load of a published constraint that reads
  the clock. The judgement where a run ends is the producer's: the document
  publishes nothing a page could judge such a range by (the framework's
  "Open Questions", item 6), so a page halts no signal for it and refuses
  no run for it. Nothing is built.
- *A whole-number input glides* (ruling 19). A signal carries an input
  declared `dtype: "int"` through fractions and stands it on its rounded
  target where it ends; the runtime converts the target once
  (`clocked/machine.ts`, `halfToEven` on the target) and never rounds the
  banked value of a driver at a run's end while its signal is on its way.
  The panel needs nothing: an input's readout is `formatReadout` of the
  bank, fixed decimals, and the drawn transition that stepped such an input
  through whole values (`clocked/drawing.ts`, `integer`) goes with the
  drawings.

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
`clockAdvance(wall seconds, speed())` seconds, capped, wall time beyond
the cap lost. The cap was first kept as it stood (four frames' worth at
the current speed), and is half a second of wall time at the current
speed since the Curta's first real page on the one model (22 December
2026): on a host drawing the Curta four times a second, a `Turn crank` of
six machine seconds took 23.35 s of wall time, where the page before took
6.5 s by drawing a transition against the wall. Four frames' worth made
the machine's time run slow below fifteen frames a second, which is where
the heaviest models are drawn. The cap is there for a stall (a hidden
tab, a blocked thread), not for a slow host: a run is never refused for
being long (the framework's ruling 20), so what a longer frame costs is
its own events, the same events a fast host fires over more frames. A
frame in which nothing is on its way and no part a `rate=` relation moves
is read adds to `time` and does nothing else: no relation examined, no
level evaluated, no pose, no draw. That is what the counters pin.

A frame draws only when its picture changed (ADR-080): a frame at rest
draws nothing; a frame in which a signal or a motor moved a part poses and
draws once. A frame in which the machine moved and every part a draw
reaches came out where it stood, looking and shaped as it was, poses and
does not draw (24 December 2026, from the Pobeda car idling in neutral:
its engine turned, the gears it would turn stood still, and every frame
was drawn). The tree compares each node's new matrix with the one it has,
number for number, and raises the picture only for a node that differs
and that a draw reaches; a node that is hidden, or under a hidden one, is
placed and raises nothing, and `applyVisibility` raises the picture when
it is shown. Whoever reads where a part stands between draws
(`partOnScreen`, the controls on parts, the framing) brings the scene's
matrices up to date itself, as before. This narrows two points of
ADR-080: its point 2, which raised the picture whenever an update's
change set reached a node, and its point 4, which drew every frame while
something moved. The ADR's own text is left as accepted; bringing it in
line is for this change's archive. The page is told of a change (`onMachineChange`) in a frame in
which a bank value other than `time` moved, never for a frame in which
only `time` moved (the viewer-package delta).

A machine's time runs from the moment it is loaded. `machine().stop()`
stops it: frames add nothing and signals on their way stand. A page that
calls `machine().stop()` as soon as the document is loaded gets the machine
at rest at time zero, no frame having moved it (page item 3). The frame
loop starts before the mount answers today (`viewer.ts`,
`setAnimationLoop`, then `await startWantedApp()` before `return handle`),
so no frame runs the machine until the mount has answered the handle. `machine().run()`
starts it again. `machine().run(seconds)` on a stopped machine lets exactly
that many seconds pass as one run and draws once; it is how an on-demand
mount (a still, a film's take) brings a machine to an instant. It answers
at once, as plain data and not as a promise, what `sim.run(seconds)`
answers a test, the same record under the same names: `origin`, `end`,
`commits`, `stops` and `signals` (page item 1). On a machine whose time is
running it is refused, naming `machine().stop()` (page item 1).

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
  page believe a refused signal was sent. A signal no run will list — one
  replaced while time is stopped, or sent and replaced with no run between —
  is answered `cancelled` when it is replaced (decision 1).
- `state()`: the bank, `time` included; `snapshot()`, `restore()`,
  `reset()`: the bank and not the signals, `restore` and `reset` ending
  every signal on its way with status `cancelled` (framework section 8).
- `run()`, `stop()`, `run(seconds)` (section 2 above).
- `identity()`, `clock()` (always `'time'`), `order()`, `drivers()`,
  `states()`, as they are.

Nothing tells a page whether the machine's time is running: no member
replaces `clockPlaying()` (page item 2). A page that stops time knows it
did, and nothing on the panel stops time (page item 4).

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

The mount options that paced the timeline or the stepped run are refused
the same way, at mount, before anything is loaded (page item 3):
`animation` and `autoplay` (there is no timeline; a machine runs from the
moment it is loaded; `machine().stop()`), `time` (`machine().run(seconds)`
on a stopped machine; the export page's `?t=`), and `run` carrying `dt`
(there is no step), `record` (what `machine().run(seconds)` answers),
`autostart` (a machine runs from the moment it is loaded), `nudge` or `jog`
(nothing replaces them; page item 4). `speed` stays. The on-demand mount
then requires only that the chrome and the part controls be suppressed,
which it requires today beside `animation` and `autoplay`.
`machine().clockPlaying()` is refused saying that nothing replaces it
(page item 2); `setClockPlaying(b)` names `run()` and `stop()`.

### 5. The app's hooks

- `useViewer()` answers the handle, as today.
- `useLayers()` answers the layers on every machine, as today; it is told
  nothing by a change of the bank alone.
- `useMachine()` answers `{bank}`, the bank as `state()` answers it,
  frozen, re-rendering after every `onMachineChange`; its `drawing` field
  goes. It refuses no machine. A frame in which only `time` moved is not a
  change the page is told of, so it re-renders nothing.
- `usePlace(name)` answers where the part a joint moves stands, as
  `machine().place(name)` does, and re-renders when that number changes. It
  is told by the run of the pose, not by the draw and not by
  `onMachineChange`, which stays silent while only a motor turns: a page
  that reads the bank is not made to render every frame for a part it does
  not read. *Not taken:* notifying `onMachineChange` of such a frame, which
  would render every app of a motor's machine at every frame.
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

**The nudge, the jog and the speed** (page item 4, ruled 21 December
2026). Every input keeps a nudge and a jog in each direction, on every
machine. A nudge sends one signal `by` the amount the panel shows, editable
as today, over the pace the model's own instruction states for that input,
or 0.2 s where it states none, in machine time. The pace is today's
`gestureSeconds` read in machine seconds where it was wall seconds: the
duration a declared `by=` instruction on that input takes for the nudge's
travel, the first such instruction the document declares, a `targets=`
instruction or a travel of zero stating none (`clockedControls.ts`). A jog,
held, sends a signal toward the end of the input's range in its direction
at that pace, the speed a nudge moves at (its amount over its duration),
the signal's duration being the distance to the end at that speed; on an
input with no range it keeps the input going at that pace for
as long as it is held, by signals the panel sends on, each replacing the
last; releasing it, or losing the pointer, the window's focus or the page,
ends the signal where the input stands, by the same viewer-internal
operation `usePlayer().stop()` uses, so its outcome reads `cancelled`. One
pace per input serves both: `runControls.ts`'s `seconds` and `rate`
settings go, with `run: {nudge, jog}` at mount. The panel keeps the speed
ladder (`ladderFor`) on every machine; play, pause, step and the readout of
elapsed time go, and nothing on the panel stops time. The page's
`machine().stop()` is the only way to stop it.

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

Shown on 21 December 2026, on a scratch copy of the OpenMANIPULATOR-X (the
Curta and the Enigma not being on the one model yet), and approved:
"slider is great". The drag as approved:

- each move of the hand on the thumb sends one signal on that input TO
  where the thumb is, its duration the wall seconds the hand took since
  its last move times the speed, so in the machine's seconds, and never
  under a sixtieth of a wall second;
- from the moment the hand takes the thumb to the moment it lets go, the
  thumb is the hand's and the frames do not write it; let go, it shows
  where the input stands, pinned at an end where the input is past it;
- a thumb moved with no time of a hand to measure (the first move after
  the hand takes hold, a click on the track, a key) sends one signal over
  the input's own pace, as a value typed in the editor does;
- a signal of a drag replaces the one before it on that input, as every
  signal does; the outcome reported when the drag ends is the drag's
  whole travel.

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
sources), ADR-072 (source timing), ADR-074 (path pieces), ADR-075
(`Follow`), ADR-089 (a posed model's hooks).
Amended: ADR-047 (one corpus), ADR-048 and ADR-053 (controls send signals),
ADR-073 (the declared tempo kept as the pace of a nudge and a jog, in
machine seconds: page item 4),
ADR-054 (a constraint derived on the one runtime), ADR-061 (kinks on runs),
ADR-062 (the one runtime in the thread), ADR-063 (the clock in every bank,
a frame runs time), ADR-077 (an on-demand machine run by seconds), ADR-080
(a frame at rest draws nothing), ADR-081 (by the slider, on the pilot's
answer), ADR-085 (no drawing), ADR-088 (every machine). New records,
written after implementation confirms them: the one runtime with signals
and runs; the page's handle on every machine; time runs every frame; the
slider as the pilot approved it.

### 14. The other changes open in this package

Ruled on 21 December 2026 and recorded in the proposal, "The other changes
open in this package": all three are archived as they stood on this branch,
before this change, and nothing of them is applied a second time.
`execute-running-time-drives`'s five requirements were already in the
baselines, and this change removes or replaces each.
`slide-and-turn-parts` had shipped with its boxes unticked; its gestures are
rewritten as signals here with the rest of the panel. `scripted-camera`
entered its two requirements into the baseline: this change keeps
"Scripted viewpoints preserve the machine" (`setView` changes no time)
and removes "Offline posed capture can avoid idle
rendering", whose subject "An on-demand viewer poses and draws a machine"
covers on every machine.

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
  does not re-render for it] → Stated as it is. Brought to the pilot as a
  finding by the 1К62 lathe, the Vandercook press and the car, and answered
  on 24 December 2026: `usePlace(name)` and `machine().place(name)`.
- [The slider's drag was not built until the pilot answered] → He
  answered on 21 December 2026; until task 4.11 is built a ranged input
  keeps its typed value, its nudges and its jogs, which send signals.
- [A range the producer judges is not judged on a page] → A range on a part
  a motor turns, or one the engine cannot follow, halts no signal on either
  side; the producer refuses a run that ends beyond it and the page does
  not, the document publishing nothing to judge it by (framework "Open
  Questions", item 6). A corpus case of such a refusal would fail the
  replay; it is brought back with that item, not worked around here.
- [Every page and film host that mounts with `animation`, `autoplay`,
  `time` or `run` is refused at mount] → Intended (page item 3); the
  movie's stage and player mount with `animation: 'external'` and
  `autoplay: false` today and drop them in the movie's companion, which
  follows what this change makes of the mount options.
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

The four items of the proposal's "Not stated by the plan: for the pilot"
were ruled on 21 December 2026 and are settled in decisions 2, 3, 4 and 6:
what `machine().run(seconds)` answers and its refusal while time runs
(page item 1); no member reading whether time runs (page item 2); the mount
options refused, `speed` kept, a machine stopped at load standing at rest
(page item 3); the nudge, the jog and the speed ladder, with no play, step
or elapsed readout (page item 4). What stays open:

1. **The slider**: settled. Shown on a real page and approved on
   21 December 2026 (task 4.10); built by task 4.11 as decision 6 states.
2. **A range the producer judges** (ruling 18, ruling 13) has nothing in
   the document a page could judge it by; whether the document publishes
   one is the framework's "Open Questions", item 6, and a published form
   would be a document field this change does not invent.
