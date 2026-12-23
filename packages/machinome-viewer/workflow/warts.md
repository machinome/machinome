# Calculators/Curta-Type-I-3x (2026-09-16, the operating Curta in the studio)

Found while answering "why is the operating Curta so slow in the browser",
against the project's own published document rather than a fixture.
**Status: recorded; triage open.** The dominant cost of that document is the
SEARCHED self-read crossing, which is the framework's, is already recorded in
`machinome/workflow/warts.md` under `read-the-driven-coordinate` and under
"Originating Curta follow-up: seconds per Python tick", and is not restated
here. What follows is the part that is the VIEWER's, and it is the smaller
part: no correctness failure, and no claim that removing it makes the
document interactive.

## The run rebuilds its evaluation scope on every expression it evaluates

- **Symptom.** A tick of a large running document spends more time
  materializing scope objects and comparing them than evaluating the
  expressions the document actually states. It is paid on every tick,
  including a tick in which nothing moves.

- **Cause.** `run/program.ts`'s `evaluateExpression` is deliberately the one
  evaluation site of `src/run/`, and by design D11 every call builds a FRESH
  scope: `drivers: nest(values)`. `run/scope.ts`'s `nest` splits each dotted
  id and allocates the owner chain, so the cost of one call is the whole id
  set, not the expression. The freshness rule itself is right — the comment
  at that call site explains what a reused, mutated object would silently do
  to the memo, and that reasoning is not disputed here.

  The second cost follows from the first. `expressions.ts`'s `ensurePass`
  takes an identity fast path — `scope === lastScope` — whose own comment says
  it is "true for every evalExpr call of one `tree.update` walk". Under a run
  there is no such walk: each call arrives with a new object, so the fast path
  cannot hit, `scopesEqual` deep-compares the nested driver map through
  `mapsEqual`, and on the (frequent) miss the pass counter advances and every
  memoized node value in the shared DAG is abandoned. The hash-consing
  ADR-043 bought for the POSE path is therefore largely unavailable to the RUN
  path, by construction rather than by accident.

- **Evidence.** Viewer `main` at `94ecbd3` (API 16), engine loaded in-thread
  under Node v24.11.1. Document: `Calculators/Curta-Type-I-3x`,
  `simulation.running:OperatingCurta` as exported to
  `_build_running/viewer.json` — version 7, 208 coordinates, 268 law edges,
  547 jump nodes, 32 self-read edges, 8 594 shared bindings, 148 pieces.
  Step `1/240` s, the viewer's own `DEFAULT_DT`.

  Counted per tick, by instrumenting a bundled copy of the engine:

  |                              | idle tick | crank turning |
  |------------------------------|-----------|---------------|
  | `evaluateExpression` calls   |     4 206 |         8 458 |
  | ids nested by `nest`         |    67 261 |       190 371 |
  | DAG nodes computed           |    20 513 |     1 392 215 |
  | `mapsEqual` calls            |    13 049 |        54 862 |
  | evaluation passes started    |     3 508 |         6 003 |

  An idle tick therefore splits and allocates 67 261 id segments to evaluate
  20 513 arithmetic nodes, and a crank tick abandons the whole memo 6 003
  times. `node --cpu-prof` over 200 idle ticks attributes **40.1%** of
  self time to `nest` (9.1% `foldedNames`, 3.5% `mapsEqual`); over 100 crank
  ticks, **20.0%** to `nest` and 3.0% to `mapsEqual`, with `compute`,
  `valueOf` and `resolveName` — the search itself — taking 59.3%.

  Wall time on that bench: 17-21 ms an idle tick, 152-170 ms a crank tick.
  The measured shares put at most roughly a quarter to two fifths of a tick
  inside this finding; the rest is the framework's searched crossing.

- **Workaround.** None needed for correctness. A host that can raise the step
  pays this fixed cost fewer times per simulated second, which is what the
  studio did (`libresolid-studio`, floor mount option `run.dt`); that changes
  how often the cost is paid, not the cost.

- **Proposed interface.** None. This is an internal cost, not a behaviour: the
  ratified contract — one evaluation site, a scope a caller cannot mutate
  underneath the memo — should survive whatever fixes it. Two directions were
  considered and neither is ratified:

  1. Resolve a dotted id against the FLAT bank in `resolveName`, so no nested
     object is materialized at all. `assertNestable` already refuses the one
     id shape that makes flat and nested resolution disagree.
  2. Keep the nested scope but build it ONCE per tick and hand the DAG an
     explicit generation stamp, so a pass is invalidated by the producer
     saying so rather than by `mapsEqual` inferring it.

  Either would have to keep the guarantee the D11 comment names: an engine
  must not be able to read a previous evaluation's memoized numbers.

- **Skill text this would delete:** none. It is a performance finding, not a
  capability the shop currently works around in prose.

- **After-measurement (2026-09-16, `walk-only-what-moves`, ADR-060).** A
  quantity followed along a step's path now reads a followed point's
  qualified ids from the run's FLAT bank directly (Proposed interface
  direction 1, above) — but only for the five call sites that FOLLOW a
  quantity along many points of one piece; `evaluateExpression` itself is
  unchanged for every call that is not one of them, so `nest` does not
  disappear, it falls out of the HOT path. Measured on this cycle's own
  bench (node v24.11.1, in-thread, the same document and bundle): `nest`'s
  self time fell from 40.1% to **12.0%** of an idle tick and from 20.0% to
  **4.65%** of a crank tick. `foldedNames` (the selection fold, untouched
  by this cycle) is now the largest single self-time contributor on an
  idle tick, at 16.6%.

  **Triage: largely retired by ADR-060; the remainder is not worth a cycle
  on this document.** This cycle's own measurement (its proposal's Non-
  goals, "Retiring the rest of the scope-rebuild wart") found that after
  the change 100% of this document's cost is inside the two evaluation
  sites `walk-only-what-moves` already addresses, and that direction 2
  above (a per-tick generation stamp) buys nothing further on it. The
  entry is kept rather than deleted: the memo's SECOND cost — that it
  shares no node between two DIFFERENT followed quantities under one run,
  because each gets its own fresh scope by the D11 rule this finding does
  not dispute — is unaddressed, and a document whose followed quantities
  overlap more than the Curta's own could still pay for it.

- **OperatingCurta v11 follow-up (2026-09-22).** The earlier conclusion was
  for the v7 export and no longer describes this project's v11 running source
  timing. On its pinned 213-coordinate export, with WebGL absent, 48/480 crank
  ticks took 32.605 s. ADR-074's unchanged-node cache fell that to 27.838 s
  (14.6%), and its selector setup from 11.553 s to 7.004 s. The post-cache
  profile still assigns substantial CPU to `nest`, `compute`, `resolveName`
  and full-bank copies at `ExpressionPath.bind` (alongside necessary
  `PathValue.at` work); see `workflow/evidence/operating-curta-path-cache-2026-09-22.md`.
  **Triage: reopened for this v11 document.** A next cycle must measure and
  address the remaining viewer-owned evaluation/scope cost without weakening
  the admitted path or changing dt; this cache alone does not make the
  declared two-second turn interactive.

- **Minimal retained inputs (2026-09-22).** The next viewer cycle removed
  `ExpressionPath.bind`'s full-bank generation-reset copy: the same pinned
  48-tick window fell from 24.420 s to 22.075 s (9.6%) in a paired CPU run,
  with the exact 213-entry digest unchanged. See
  `workflow/evidence/operating-curta-minimal-path-inputs-2026-09-22.md`.
  Remaining `nest` and whole-expression evaluation are not covered by this
  cycle. **Triage: still open; no full-turn browser acceptance.**

# The clocked machine (2026-09-17, `execute-the-commit`, ADR-062)

Four findings met while mirroring machinome's clocked executor (ADR-125,
ADR-126, ADR-128) into the viewer. They are recorded HERE rather than only
in the change's own `evidence.md` — which is where a finding met while
applying a cycle normally lives, and which holds each one's full text —
because none of them belongs to a viewer cycle to fix: two are the
PRODUCER's, one is the producer's CORPUS's, and one is a property of this
repository's suite rather than of any change in it. **Status: recorded;
triage the pilot's.**

## A machine's identity is not a function of the machine

- **Symptom.** The same class exported two ways publishes two
  `clocked.identity` hashes, so a bank snapshotted against one export is
  refused when restored against the other. That is not what machinome
  ADR-128 §13 means by "a bank taken against one machine is refused
  against another".

- **Cause.** `Clocked.described` opens its digest with
  `root {klass.__module__}.{klass.__qualname__}`. The module path is a
  property of how the class was IMPORTED, not of the machine.

- **Evidence.** The corpus's `Calculator` (imported as
  `tests.clocked_project.calculator`) publishes
  `6eb8e57724cde8a15bc10a2966d02e039ba6fa4aee8c3392bb02c951064eb4a7`; the
  same class exported by `machinome export
  tests/clocked_project/calculator.py:Calculator` publishes
  `979b1a0ef4fe214106f329844ef1c5af789dd18608b5d883eaf22bfdc73ba684`.
  **Every other field of the two `clocked` objects is byte-identical** —
  `clock`, `own`, all six `commits`, all three `bounds`, `limits` — as are
  the `drivers`, `states`, `instructions` and `bindings` tables. Importing
  the class the corpus's way in a throwaway copy reproduces the corpus's
  hash exactly.

- **Not the viewer's.** It is PRODUCER-side, and it is shared with the
  running half: `Program.described` opens the same way, which ADR-057
  already recorded for a program's `identity`. Nothing in the viewer works
  around it; the acceptance fixture's README records both strings.

## The clocked corpus does not discriminate the landing walk's segment scale

- **Symptom.** machinome ADR-128's closure 2 — the far-side walk's first
  step is sized by the SEGMENT rather than by the ulp of a value that
  happens to be `0.0` — is unpinned by the corpus. Dropping the scale in
  BOTH clocked callers (the event landing and the stop landing) leaves all
  104 of this cycle's clocked tests green.

- **Cause.** Structural, and the framework's own: the ulp-of-zero hazard is
  reached only where the walk starts from zero, and the clip says the
  zero-travel case OFF the crossing (closure 1) rather than leaving it to
  the walk — which masks closure 2 on every corpus fixture.

- **Evidence.** One of ten mutations in the cycle's battery, each applied
  and reverted; this one and its stop-side twin were the only two that bit
  NOTHING. The behaviour is pinned here instead by a direct unit test of
  `farSideOf` in both directions (`src/run/jumps.test.ts`), where it is
  unambiguous.

- **Not the viewer's to fix.** The gap is in the producer's corpus, and the
  same is presumably true of the framework's own suite: a corpus fixture
  whose landing walk starts from zero at a crossing the clip does not
  short-circuit would close it on both sides at once.

## What an instruction MEANS under a clocked root

- **Symptom.** machinome ADR-128 §14 publishes a clocked root's declared
  instructions in the version 5 shape and gives the table NO runtime
  meaning. A consumer can neither honour one nor honestly hide it.

- **What this build does.** Lists them, DISABLED, with the reason available
  to a reader and to assistive tools, and refuses `machine().trigger()` by
  name. Hiding them would make the panel disagree with a document the maker
  can read; showing them live would offer a gesture nothing can honour.

- **Open, in both repositories.** The framework records it as its own wart
  and the cycle's design as its one open question. If the answer is "an
  instruction is a request on its targets", it is a later cycle here and
  there.

## One vitest run in six failed and was never reproduced

- **Symptom.** During `execute-the-commit`, one full `npx vitest run` —
  started while the Python suite's Chromium was still settling — reported
  `1 failed | 1138 passed` without the run being captured. Five consecutive
  runs before and after it, and three consecutive runs of
  `src/clocked/cost.test.ts` alone, are clean at 1139/1139.

- **The one candidate.** The only load-sensitive assertions in the suite are
  the cost floors, and this cycle's are the ratified design's own: 4 ms
  against a measured 0.26–0.95 ms, which is four to fifteen times' headroom
  on an idle box and less on a loaded one.

- **Left at the ratified number rather than quietly widened.** Recorded so
  that the next unexplained red in this suite is met with a known suspect
  rather than a fresh investigation, and so the pilot knows which assertion
  in this repository can be made to fail by load alone.

# The clock (2026-09-17, `run-the-clock`, ADR-063)

Two findings met while mirroring machinome's CLOCK (ADR-127, ADR-128 §10)
into the viewer, recorded HERE rather than only in the change's own
`evidence.md` — which is where a finding met while applying a cycle normally
lives, and which holds each one's full text — for the same exception the
entry above names: neither belongs to a viewer cycle to fix. One is the
PRODUCER's, and one is a limit of a decision this cycle ratified rather than
a defect anywhere. A third of ADR-125's own narrowings — a MULTI-INPUT
request moving a driver and the clock together — is recorded in the change's
`evidence.md` and is not opened here, because nothing has asked for it: the
corpus does not script one and no fixture wants one. **Status: recorded;
triage the pilot's.**

Three of the four findings recorded for `execute-the-commit` above are
carried forward unchanged and are not restated: a machine's identity is not a
function of the machine (reproduced exactly by this cycle's `Regulator`
fixture — `281dfdc2…` from `machinome export`, `2e172caa…` from the corpus
generator, every other field of both `clocked` objects identical), what an
instruction MEANS under a clocked root, and the load-sensitive cost floors —
of which this cycle moved exactly one, to the design's own ratified 16 ms
frame budget, and said so.

## A CLIP in time, and a chain that follows the clock

- **Symptom.** A clocked machine cannot express a stop over elapsed seconds.
  No published constraint may name the clock — in its chain, its bound, its
  level or its `shapes` — and no declared stop ever clips a request that
  moves the clock.

- **Not a defect: a ratified decision with a recorded narrowing.** ADR-127
  decides it, for the reason that a declared range is a MECHANICAL stop
  (ADR-108) and nothing is in the way of the next second, and it records the
  later cycle that would take the clipped time request. This cycle MIRRORS
  the producer's refusal rather than anticipating that cycle: the viewer's
  loader now refuses exactly what `clocked.py`'s `_over_the_bank` refuses,
  where before it was silently wider and would have clipped a hand-written
  document against a clock-driven coordinate.

- **Producer-side if it is ever to change**, and its first task is the
  producer's too: settling ADR-126's contested direction test for a level
  that is PERIODIC in time. Nothing here works around it.

## `max_crossings` bounds a played frame, and the refusal cannot name the speed to drop to

- **Symptom.** Playing an elapsed machine at a high speed on a machine with a
  fast release can ask one frame to cross more surfaces of one relation than
  the machine's own published `limits.max_crossings` admits. The request is
  refused whole, the transport pauses and reports — and the message can say
  what it refused but not what speed WOULD work.

- **Cause.** A frame is one request (ADR-063), by the decision that keeps
  every event inside it located exactly and in order, so the machine's own
  per-request limit applies to it. Computing the largest admissible speed
  would need the EVENT RATE, which the published document does not carry:
  `Regulator`'s one release a second is a property of its law, not a field.

- **Evidence.** At the corpus's `max_crossings` of 1000 and `Regulator`'s one
  event a second, a frame at ×3600 carries ~58 events and a one-second stall
  at that speed would carry 3600. The per-frame cap (four frames' worth of
  machine time, wall time beyond it lost) keeps the ordinary case well inside
  the limit; the acceptance drives the refusal deliberately at ×100000 and
  asserts that it pauses and reports ONCE.

- **Left as a limit rather than worked around.** A maker's remedy is a lower
  speed. Producer-side if it is ever to change: the machine would have to
  publish something it does not — an event rate, or a `max_crossings` a
  consumer could reason about per second rather than per request.

# The drawn instruction (2026-09-17, `play-the-instruction`, ADR-064)

Three findings met while giving a clocked root's declared instructions a
runtime meaning (machinome ADR-129), recorded HERE rather than only in the
change's own `evidence.md` — which holds each one's full text — for the same
exception the entries above name: none belongs to a viewer cycle to fix. One
is this package's own but is NOT this cycle's surface, one is the PRODUCER's,
and one is a property of the host the measurement ran on rather than of any
change in it. **Status: recorded; triage the pilot's.**

**One wart above is CLOSED by this cycle and is not carried forward.** "What
an instruction MEANS under a clocked root", open under both `execute-the-commit`
and `run-the-clock`, is answered: machinome ADR-129 decided that an
instruction under a clocked root is ONE REQUEST over the ONE driver it names,
with the declared duration saying how long a consumer draws the transition,
and this cycle implements it — the buttons are pressable, a press is drawn,
and an instruction this build could not play is refused at load. The two
identity findings and the load-sensitive cost floors are carried forward
unchanged and are not restated (this cycle moved no floor).

## `dispose()` does not remove the clocked panel

- **Symptom.** Mounting a widget twice on one host element leaves TWO clocked
  panels stacked, the older one reading a bank nothing updates. It bit this
  cycle's screenshots, which now clear the host before mounting.

- **Cause.** Pre-existing and ADR-062's: `dispose()` removes `driverChrome`
  and `runChrome` and never `clockedChrome`. The clocked panel was added as a
  third chrome and the teardown was not extended with it.

- **Not this cycle's surface.** `play-the-instruction` changes what the panel's
  instruction rows DO; it does not own the mount lifecycle, and fixing teardown
  inside it would have been a second change riding on a cycle's evidence.
  Nothing here works around it: the acceptance clears the host, which is what
  any host remounting a widget would do anyway.

- **Cheap to fix when the pilot wants it**: one removal beside the two that
  already run, red-first against a double mount.

## A machine's identity does not cover its instruction table

- **Symptom.** A clocked root that GAINS declared instructions publishes the
  same `clocked.identity` as before. A snapshot taken against the old export
  restores into the new one, although pressing a button on the new one makes a
  request the old machine had no name for.

- **Evidence.** The acceptance fixture re-exported from the producer's own
  `tests/clocked_project/calculator.py:Calculator` at `2ab9505`, which now
  declares `'Stroke'` and `'Set four'`, publishes the UNCHANGED identity
  `979b1a0e…`; the two exports differ in the `instructions` key and in the
  `mtime` fields alone, and both meshes are byte for byte identical.
  `Clocked.described` does not hash the instruction table.

- **Producer-side, and smaller than it looks.** An instruction is one request
  over a declared driver, so a bank restored across the difference is still a
  bank of the same drivers and states — the identity guards what a bank MEANS,
  and that has not changed. It is recorded because ADR-128 §13's promise is
  about what the identity covers, and this is a published field it does not.
  It sits beside the identity finding this file already records (a machine's
  identity is not a function of the machine).

## The Curta's clocked page renders at 3 fps IDLE on this host

- **Symptom.** The measurement of a drawn stroke on
  `Calculators/Curta-Type-I-3x`'s own clocked build reports **3.0 fps before
  anything is drawn**, and 2.0 fps while drawing.

- **Cause: the rasteriser, not the pose.** Headless Chromium on `swiftshader`
  software rendering, with 54 MB of meshes in the page. The measurement takes
  an IDLE phase on the same page first precisely so the two can be told apart:
  a frame of the DRAWING costs **9.20 ms** more than a frame of that idle page,
  against **9.50 ms** for the posed `fast_curta`'s ramp in the same session —
  so the clocked pose is not more expensive than the posed one, and both are
  inside a 60 Hz budget. For a document this host can render at 60 Hz, the
  committed calculator acceptance draws 120 frames over 2.02 s (59.4 fps) with
  a per-frame pose median of 0.40 ms.

- **Recorded rather than explained away.** The number on a machine with a GPU
  is not known from here, and no claim in ADR-064 rests on the page's own
  frame rate. What it means in practice: a per-frame FPS figure measured in
  this repository's headless harness is a figure about the harness, and a
  claim about how a document FEELS needs hardware the pilot has.

- **2026-09-17, `draw-at-the-declared-tempo`: this is now the BINDING limit on
  the Curta measurement.** With a gesture drawn at the document's declared
  tempo, the pilot's nudge of a whole turn went from 1 frame (`[0, 360]`, the
  teleport) to 3 frames over 2.21 s on this host — but the thing the pilot is
  watching, a one-tooth digit advance, is 11.25 of 360 degrees, which at 2.2
  fps is **0.09 of a frame**. No rule can draw a 3% band of a stroke on a page
  that renders three times in it. The same rule on the calculator fixture,
  which this host DOES render at 60 fps, gives the stroke 121 frames and the
  passage 3.8. Where the Curta harness needs the RULE measured without the
  rasteriser in the way, it hands the animation loop timestamps at a stated
  spacing (`FREEZE`'s `stride`): at a simulated 20 fps, 100 ms into the same
  nudge, the crank stood at 180 degrees before the change and 18 after.

## The clocked nudge AMOUNT reaches a row's buttons only at the next rebuild

**CLOSED 2026-09-17 at the orchestrator's review of `draw-every-request`:** the
amount box is now built before the `±` buttons and a press reads the amount
the box holds at that instant (falling back to the remembered one), so the
first press after typing 360 moves 360. The finding below is kept as its
record.

- **Symptom.** A maker types `360` into a clocked row's amount box and presses
  `+`. The machine moves **1 degree**. The next press moves 360. It is the
  pilot's own sequence on the Curta — the one that project's record prescribes
  (`simulation/docs/clocked-curta-2026-09-17.md:42`) — and it was measured
  while writing `draw-every-request`'s acceptance:
  `the first press after setting the amount moved to 1 (moved 1 deg)`.

- **Cause.** `setNudge` writes `clockedNudge[id]` and rebuilds nothing, while
  the `±` buttons of a built row carry `control.nudge` — the amount the panel
  was BUILT with (`viewer.ts:3446-3455`). The setting therefore reaches the
  button only at the next rebuild, which any request performs, so the second
  press is correct and the first is not. The RUNNING chrome does not have this:
  its amount lives in a live closure its nudge button reads
  (`viewer.ts:4038-4048`).

- **Pre-existing**, ADR-062's, and untouched by ADR-064 and ADR-065 — it is a
  SETTING that does not reach a control, not a request that does the wrong
  thing. It is more visible now that the gesture is drawn: a maker watches a
  one-degree transition and reads `moved 1 deg`.

- **Not worked around silently.** Both new harnesses ARM the amount with a
  reset — the rebuild the setting needs — and the acceptance records the
  stale press rather than skipping it.

- **Cheap to fix when the pilot wants it**: `setNudge` rebuilding the panel, or
  the row reading the setting at click time, red-first against "type an amount
  and press once".

## A value committed with the field still focused loses the field

- **Symptom.** A maker types a value into a clocked handle's number field and
  presses Enter. The request is made, and the element they typed into is gone:
  `document.activeElement` is the body a moment later, and the new field
  follows the drawing rather than keeping what was typed (measured at `30.06`
  one frame after a commit of 360).

- **Cause.** Every clocked request rebuilds the whole panel
  (`rebuildClockedChrome`), which removes the focused `<input>` and builds a
  new one. The focus guard that protects a control a maker is editing
  (`viewer.ts:3502`) can only protect an element that still exists.

- **What is still true.** The requirement's clause is met and reachable: a
  maker whose cursor is in a field WHILE a drawing runs keeps what they typed,
  pinned by `test_calculator_document.py`'s section 5, where `42` survives
  twelve frames of a whole turn. What the guard does NOT protect is the field
  a value was committed FROM. `draw-every-request`'s design said otherwise in
  its open item 3 and was wrong.

- **It is the rebuild, not the drawing.** The same rebuild also destroys
  selection and scroll position on every request, and ADR-064 already chose a
  narrow per-frame writer over a per-frame rebuild for exactly that reason.
  The per-REQUEST rebuild is what remains, and shrinking it is its own cycle.

## The Curta drawing tests find the Curta's builds by the checkout's depth

Found 1 October 2026 while running the suite on the primary checkout after
`on-demand-clocked` was fast-forwarded into `main`.

- **What happened.** `tests/test_curta_drawing.py` locates the Curta's
  builds at `ROOT.parents[2] / 'projects' / 'Calculators' / 'Curta-Type-I-3x'
  / '_build'` unless `MACHINOME_CURTA_BUILDS` is set. From a worktree
  (`machinome-viewer/WTs/<name>/`) that is the workspace; from the primary
  checkout it is `/home/asa`, so the two tests skip there (`242 passed,
  2 skipped`) and run in every worktree (`244 passed`). With the variable
  set they pass from the primary in 96 s.
- **Triage.** Recorded. The smallest fix walks up to the workspace by a
  marker (its `projects/` directory) instead of a fixed depth, or documents
  the variable as the only way.

## A multisampled context is about 70 % of a software frame

Found 1 October 2026 by Videomaker's `render-cost` investigation (its report
under the addition-warts campaign of that repository), measuring the Curta
film's frames in headless Chromium without a GPU (ANGLE on SwiftShader).

- **What was measured.** A 1920×1080 frame of the clocked Curta costs about
  1.1 s, 88 % of it SwiftShader rasterizing the viewer's WebGL draw in the
  GPU process; with the context's multisampling forced off the same frame
  costs 0.35 to 0.37 s (3.2 against about 11 CPU-seconds), but every
  picture changes (60 796 pixels a frame, by up to 223 levels).
- **Triage.** Recorded as data for the pilot's decision about a GPU for
  filming; the viewer's antialiasing is a drawing decision, not a
  performance switch, and nothing is proposed here.

# Voron-2 — portable export stalls before model loading (5 October 2026)

**Status: portable-export mounting resolved in the reviewed worktree;
capture-fetch triage remains open.** The historical findings and release-work
pause below are retained; the accepted disposition follows them. Originating project:
`projects/3D-Printers/Voron-2`, integration `c08fa72`, evidence checkpoint
`1fc9e9f`. Tested viewer: `cb39942e28145f0f988991681c968af38dfca4ec`, API 29,
documents 1–13; producer: `8d811411b13174e9f78eb636fcecc4943a740f5b`.
Installed 0.7.0 distribution metadata does not identify those source commits.
These are findings, not proposed interfaces or release changes.

## A successful export does not mount in the recorded browser environment

- **Symptom.** `machinome export -o _build_resume_browser_export` succeeds,
  but its unmodified page never mounts in headless Chromium with SwiftShader
  on Linux. The renderer remains active while the page stops answering.
- **Evidence.** A temporary loopback HTTP server records only three requests:
  HTTP 200 for `/`, `/machinome-viewer.js` and `/manifest.json` (about 26 MB).
  No model requests follow. After a 30 s settling period, the long observation
  times out in `Locator.inner_text` after another 180,000 ms. No page errors,
  failed requests or HTTP errors were reported before the stall. No working
  printer mount or screenshot was obtained.
- **What already passes.** Independent document replay checks 1,636 nodes,
  1,565 model paths and 232,347 finite bindings for default/Home/Center/Present.
  Twelve exported belt meshes match independent route evaluation. Those
  checks do not execute the browser and are not a browser acceptance result.
- **Source investigation, not confirmed cause.** `viewer.ts` fetches/parses
  the document and synchronously runs `assertRenderable` before constructing
  `WidgetTree` and requesting models. Its per-expression `note` calls
  `table.roots()`; `bindings.ts` prepares all table entries again after the
  expression-store generation changes. `expressions.ts` resets that store
  at the next outer operation once it reaches 125,000 nodes. With 232,347
  bindings this is an amplification risk worth profiling, not demonstrated
  cache thrashing: binding count is not distinct interned-node count.
- **Diagnostic limits.** Two attempted CPU profiles stalled at `Profiler.stop`.
  The first owned diagnostic browser was deliberately terminated; the later
  bounded attempt timed out and exited cleanly. The same bounded profiler
  succeeded on a plain local HTML control. There is no successful printer
  profile and no smaller isolated reproduction of the dominant cost.
- **Project workaround/evidence.** No functioning browser workaround was
  accepted. The project retains `simulation/tools/browser_export_probe.py`,
  immutable job logs/status records, and
  `docs/evidence/resumed-browser-blocker.json` with artifact hashes. Serving
  the unmodified export through that loopback probe is the demonstrated
  reproduction. Its inspected OpenSCAD snapshots prove only those rendered
  views, not browser delivery. No literal skill workaround exists to delete.
- **Triage.** Viewer document loading/validation investigation. Producer size
  is evidence, not proof of a producer defect. No implementation authorized
  or interface ratified by this record.

## Web capture's fetch failure does not identify the failing resource

- **Symptom/evidence.** The project's default-camera web snapshot ends with
  `Browser viewer failed to mount: TypeError: Failed to fetch`. The error
  record names no failed URL, and the framework removes the staged directory
  afterward. Existing evidence cannot distinguish staging, serving, model or
  other-resource fetch, or browser resource pressure.
- **Triage.** Unresolved capture/diagnostic finding. It is separate from the
  portable-export stall; no shared cause is established. The earlier gimbal
  camera failure occurs before capture because the producer passes a
  negative-leading `--up` tuple as a separate argv token; that producer-owned
  finding is in the framework's Voron-2 wart entry. Neither capture passed.

## Main-branch recheck, 5 October 2026

The pilot directed use of the merged environment main branches. Framework
`d22d0a1`, viewer `ccc05a6` and project `df9ad29`, with no campaign
`PYTHONPATH` override, produce a new `_build_resume_main_browser_export`
successfully from the existing browser build directory. This is not a cold
build. The bounded unmodified-page probe again gets exactly three HTTP 200
responses (page, bundle, manifest), then fails the body read after the 30 s
settling period and 180 s timeout. No models are requested, no screenshot is
obtained, and no page, request or HTTP errors identify a cause. The diagnostic
browser exits cleanly; the job finishes at 12:45:19 UTC.

The project keeps commands, terminal status and export/bundle/log hashes in
`docs/evidence/resumed-main-validation.json`. The old CPU-profile and capture
diagnoses were not rerun or promoted to confirmed causes. All 84 production
hashes remain unchanged; the viewer implementation was not changed. The pilot
explicitly authorized rebasing and locally merging these documentation-only
wart records into main, without pushing or authorizing a fix.

## Portable-export disposition — 5 October 2026

The subsequently authorized viewer change
[mount-voron-export](../openspec/changes/archive/2026-10-05-mount-voron-export/) resolves the
portable-export mounting finding in its isolated worktree. The parent's
[accepted adversarial review](../openspec/changes/archive/2026-10-05-mount-voron-export/parent-review.md)
and [implementation evidence](../openspec/changes/archive/2026-10-05-mount-voron-export/evidence.md)
retain the red/green controls and full unchanged printer acceptance. This is
not yet a publication or a claim that local integration has occurred.

The confirmed validation costs were repeated complete binding-map preparation
between individually scoped checks and repeated negative profile-subgraph
traversal. Full synchronous validation protection and validation-owned proven
negative facts remove those costs without changing the 125,000-node trigger,
numeric semantics or malformed-document refusals. That candidate exposed a
second actual-browser failure: unrestricted loading rejected 290 models with
`ERR_INSUFFICIENT_RESOURCES`. The reviewed four-group shared FIFO correction
preserves all model/marking resources, overlap, owner isolation and disposal.

With final production bundle SHA256
`02bde914f9d30f4d5866d2eb64cdb76abb73be1aac77a949ca3475ccc7a132b4`,
the original portable page/manifest/assets mount with all 1,568 responses HTTP
200, all 1,565 models, zero request/HTTP/page errors and peak four pending models.
The manifest remains `e9fee11746ff36a1f585f24a3db154b472a207bfc83db00e183ebdc96f2cb0c7`;
all 1,568 input file hashes are unchanged. Full host acceptance checks 1,636
nodes, defaults and actual Home/Center/Present instruction targets, finite
bounds, reload and independent published-document matrix/flexible-mesh parity.
Rest and moved/interior screenshots were inspected. Final tests pass 1,715
widget cases with two retained missing-input skips and 81 Python/browser cases
without skips. The five-second graceful browser-close deadline still expires;
bounded owned-group termination verifies no survivors, not graceful-close success.

The **web-capture fetch finding above remains unresolved**: the portable-page
result does not establish its failed resource or staged-capture behavior. A
separate project physical-oracle comparison also found approximately 16.06 mm
CoreXY belt disagreement caused by Python floor modulo versus published
truncated remainder; its project-owned `publish-voron-corexy-signed-wraps`
cycle remains separate. Viewer/document parity does not establish intended
physical belt correctness or finish the whole-printer qualification.

## Local integration and separate default-camera capture recheck — 5 October 2026

The earlier worktree-only disposition is now locally integrated in actual viewer
main commit `3a51e0d8bda231040a7a2f838125476501ef3679`
(`mount-voron-export`). That is local integration, not publication.

A separately bounded rerun of the original default-camera public web snapshot
passes on that viewer main and framework
`5de66e776fd3020bb6cc0529644c752c2815ca99`, with PYTHONPATH unset:

```sh
env -u PYTHONPATH SOLID_BUILD_DIR=_build_corexy_signed_wraps_20261005 /home/asa/devel/machinome/.venv/bin/machinome snapshot --renderer web --autocenter --viewall --imgsize 1400x1100 -o snapshot-default-web-main-recheck-20261005.png
```

It exits zero in 48.849 seconds. The capture agent and parent independently
inspect the saved 1400×1100 image: the whole closed printer is visible with
margins from its elevated default camera; top, two exterior sides and lower red
fittings are visible, while unchanged opaque panels occlude its interior.
Image SHA256 is
`3ac2f0d6dcd3f515c56fda8ceeb0acb3f1494082f7210449ffe038c57add7ed2`.
Owned-group cleanup records exit zero and no survivors; cleanup SHA256 is
`68d03160116ba83ac3e2dda4053b169a55cbb38b4ae103f0ff9cb8d904b8da48`.
The actual capture log SHA256 is
`d1d761b55a853ff8dae2ece36bf002d9ad513d0c80771f6b18f19b7a63f35f12`.

The originating project's new
`docs/evidence/default-web-main-recheck-2026-10-05/` retains the exact
command/status/cleanup/logs, inspected PNG and sampled unchanged bundle,
Printer build and separate export-manifest pins. This evidence is separate
from historical failures; no source/interface change was made by the recheck.

**Disposition:** current-main default-camera capture passes and its scoped
outcome is accepted. The historical `Failed to fetch` resource and cause
remain unidentified: the quiet original CLI supplies no full per-request
network telemetry, and a successful snapshot does not establish that old
failure's cause or a shared cause with the portable-export stall. No new
all-resource HTTP-count/no-network-error claim, universal capture guarantee,
mechanical certification or publication is made. The separate producer
negative-leading `--up` argv wart remains untested and unfixed.

# Videomaker's player (2026-10-06, filed from the player campaign of 4 October)

Found by Videomaker's `player-page` change while mounting the viewer alone
on a take surface (its `openspec/changes/archive/2026-10-04-player-page/evidence.md`,
finding 4). **Status: recorded; triage open.** The viewer's handle's missing
release that the same campaign recorded was checked before filing and is
not the viewer's: `ViewerHandle.dispose()` is declared in `viewer.ts` and
documented in `docs/reference/mount.rst`; Videomaker's own handle type
omits it, and that is recorded in Videomaker's log instead.

## The mount styles the element it is mounted in

- **Symptom.** A page that mounts the viewer in an element placed by
  `position: absolute; inset: 0` loses that placement: the host collapsed
  to 150 px and the model drew small in the top left of the surface. The
  page's bank proof passed regardless; a screenshot showed it.

- **Cause.** `mount` sets `container.style.position = 'relative'` on the
  host it is given (`viewer.ts`, beside the renderer's creation), so that
  the chrome it adds inside can be placed against it. The assignment
  replaces whatever position the host had; nothing in `mount.rst` says the
  host's position is taken over.

- **Worked around on the embedding side.** Videomaker mounts in a target
  element inside the placed host and asserts the canvas fills the surface.
  Either the mount should wrap its own relatively placed element instead
  of restyling the host, or the manual should state that a host is
  positioned by the mount; which is the pilot's.

# Enigma I (2026-11-20, pressing a button on the machine's page)

Found while answering the pilot's "I'd like to press a button and see things
moving, but everything freezes during movement and I only see a change from
initial to final", on the project's own page (`enigma-i` at `081f4e6`,
`_build-page/`, viewer `3d1fdfa8`). The measurements, their method and their
limits are in `evidence/enigma-press-script-cost-2026-11-20.md`. They time
script with every draw call skipped, because the measuring host has no GPU
and the pilot's browser has one: nothing below is a statement about how long
a GPU takes to draw the scene.

**Status: recorded.** The first finding is closed by the change
`keep-a-live-model-parsed`, the second by
`rebuild-only-changed-flexible-parts` and the third by
`draw-a-press-from-its-first-frame`, all archived 20 November 2026; what
closed each is noted under it. The formula evaluation below is closed by
`evaluate-a-pose-in-one-flat-pass`, archived 21 November 2026. The drawing
load is open.

## A model larger than the store's ceiling is parsed again at every pose

- **Symptom.** A press takes 4.6 to 7.2 s of script before the first frame
  and 1.7 to 3.6 s for each frame after it, so an instruction declared at
  0.4 to 4 s shows its start and its end and nothing between. An instruction
  that moves nothing (`Key A`) still takes 2.4 s.

- **Cause.** `expressions.ts`'s `withExpressions` empties the store whenever
  it holds `EXPRESSION_LIMITS.nodes` (125,000) or more at the start of an
  outermost operation. The Enigma's document holds 546,768 nodes, so the
  store is emptied before every pose and every request, and `bindings.ts`'s
  `roots()` prepares all 214,278 entries again, about 2.3 s each time. The
  comment on `withExpressions` says the threshold "is headroom for obsolete
  work, not a limit on one live document's working set"; the test it applies
  cannot tell the two apart.

- **Confirmed by removing it.** With the ceiling set above the document, and
  nothing else changed, the same presses took 65 to 900 ms and the flap and
  hood drew 29 and 80 pictures instead of 2. The heap grew by about 30 MB of
  1.9 GB.

- **Correction to the line above.** The 30 MB is not the store's size: both
  heap readings were taken with the store full. Measured directly on this
  page, by emptying it, the store is 115.6 MB, and the viewer held it between
  operations before the change as well.

- **Closed by `keep-a-live-model-parsed`.** Ordinary operations no longer
  reclaim the store; it is reclaimed where obsolete state is created (a load,
  a refusal, the settlement of a replacement, a disposal), and the 125,000
  stays as headroom for that state only (ADR-043, amendment of 20 November
  2026). On this page the table is now prepared once across the mount and
  nine instructions, press tasks are 47 to 775 ms, and the flap and the hood
  show 46 and 124 pictures. The change's
  `openspec/changes/archive/2026-11-20-keep-a-live-model-parsed/evidence.md`
  has the measurement and its limits.

- **Third meeting.** `retain-large-expression-working-set` (22 September)
  raised the ceiling from 50,000 to 125,000 for the Curta's 102,690 and
  wrote that "a later concrete project may justify a different policy".
  `mount-voron-export` (5 October) met 483,728 nodes, protected validation
  instead, and wrote that raising the trigger "would fit this printer by
  accident and conceal the same failure for the next larger supported
  document". By this cause every pose of the mounted Voron pays the same
  re-parse; that was not timed here.

## A flexible part is rebuilt when a changed name reaches it, whatever its values

- **Symptom.** With the first cause removed, a frame of a key press is still
  about 420 ms of script, against 44 ms for a frame of the flap.

- **Cause.** `tree.ts`'s `updateShapes` evaluates a flexible part when
  `touchedBy(this.flexible.free, changed)`: a name its parameters read is in
  the change set. `flexible.ts`'s `evaluate` then refills the part's buffers
  and recomputes its bounds, without asking whether a parameter took a new
  value. On each frame of a Press, 86 parts are refilled, 8.47 million
  triangles, where the instruction travels one key.

- **Limit of the evidence.** That the other parts received identical vertex
  data was reasoned from the model and not compared.

- **Compared.** With the first finding closed, the refilled parts' vertex
  data was compared from frame to frame
  (`evidence/enigma-flexible-refills-2026-11-20.md`). A Press refills 86
  parts of which 9 change, 2.33 of 8.47 million triangles; a wheel step and
  the selection of a different key refill the same 86 of which none
  changes. Taken up as the change `rebuild-only-changed-flexible-parts`.

- **Closed by `rebuild-only-changed-flexible-parts`**, archived 20 November
  2026. A flexible part now remembers the values its vertex data was built
  from and is rebuilt only when one of them differs. On this page a key
  press refills 7 parts a frame instead of 86, a key selection none, and a
  right-wheel step one, whose values move by rounding. It bought less than
  the triangle counts suggested: a key press frame went from 0.33 s to
  0.22 s of script and a wheel step still shows its start and its end,
  because what a moved input feeds must still be evaluated and the press
  path is unchanged. The change's
  `openspec/changes/archive/2026-11-20-rebuild-only-changed-flexible-parts/evidence.md`
  has the measurement.

- **Seen without any motion.** Measured with the first finding closed:
  selecting a different key (`Key B`, an instruction of no duration) moves no
  mesh and refills the same 86 parts, in a press task of 0.37 to 0.44 s;
  selecting the key already selected refills nothing and takes 0.05 s.

## A press draws the scene twice before its first frame, and its own time is taken from the motion

- **Symptom.** Every press calls `renderer.render` twice inside the click's
  own task. With the first cause removed, a 0.4 s wheel step still shows its
  start and its end only.

- **Cause.** `viewer.ts`'s `clockedPlay` makes the request, whose pose hook
  poses and draws the END state that the comment above it calls "computed and
  never seen"; then `startDrawing` poses frame 0 and `clockedPlay` draws
  again. `drawingFrame` advances the transition by the loop's wall delta
  since the previous frame, which contains the press's own task, so a press
  that took longer than its instruction lands on its first frame.

- **Sized.** `evidence/enigma-press-path-2026-11-20.md`: a drawn
  instruction updates the whole tree twice inside the click, at the
  transition's end and then at its origin, 320 of a Press's 381 ms and 202
  of a wheel step's 249 ms; the wheel step's first frame begins 0.25 s into
  its 0.4 s. Taken up as the change `draw-a-press-from-its-first-frame`.

- **Closed by `draw-a-press-from-its-first-frame`**, archived 20 November
  2026, for what the viewer can do. A drawn request's final pose is now
  judged without being shown, the drawing starts where the scene stands,
  nothing is rendered inside the press, and the declared duration is counted
  from the first drawn frame (ADR-064, amendment of 20 November 2026). On
  this page a Press's click fell from 381 to 192 ms and a wheel step's from
  249 to 109 ms, with no tree update and no draw call in either. The
  change's
  `openspec/changes/archive/2026-11-20-draw-a-press-from-its-first-frame/evidence.md`
  has the measurement.

- **The wheel step still jumps, and not for this reason.** The Enigma
  declares each wheel input a whole number and a step moves it by 1; the
  viewer draws a whole-number input truncated (ADR-064), so the step has no
  picture between its start and its end. Showing a wheel between two
  positions takes a model whose wheel input is not a whole number, or a
  different rule for drawing one. Neither is a viewer finding yet; it is
  with the pilot.

- **Measured with the first two findings closed.** A right-wheel step's
  press task is 0.30 s against a motion declared at 0.4 s: the first
  animation frame begins 0.30 s after the click and the next one lands the
  step, so it still shows its start and its end.

## A moved input recomputes the whole formula graph, node by node

- **Symptom.** With the three findings above closed, a frame of a key press
  is still about 0.2 s of script, about half of it in evaluating formulas:
  about 540,000 node values a pass.

- **Cause.** Of the document's 546,768 expression nodes, 518,888 depend on
  `operation.press` and about 507,000 on the press, the selected key, the
  stage and all three rotor positions at once; 16 to 21 depend on the flap,
  the hood or the case. The bindings are 214,278 small arithmetic steps with
  no construct that skips a case (32,568 `max`, 13,240 `abs`, 2,757
  comparisons used as gates). `valueOf` computes them by a recursive,
  memoized walk, one call and one stamp per node.

- **Two prototypes** (`evidence/enigma-formula-evaluation-2026-11-20.md`,
  with the patch beside it). Keeping a value whose inputs did not change is
  correct and does not pay: there is almost nothing a moved input does not
  feed. Compiling the graph once into a flat program over typed arrays, run
  in one loop before a pose, does: a run costs about 4 ms where the walk
  costs about 100, a key press frame went from 187 to 111 ms and showed 19
  pictures in its two seconds instead of 11, and 30.6 million values
  compared with the walk's showed no mismatch.

- **Taken up** as the change `evaluate-a-pose-in-one-flat-pass`, on the
  pilot's "yes, go" of 20 November 2026.

- **Closed by `evaluate-a-pose-in-one-flat-pass`**, archived 21 November
  2026. A pose of a document with a large table now computes its formulas
  in one flat pass over a compiled program, only where an input moved, with
  the walk kept as the reference and for everything the program does not
  cover (ADR-043, amendment of 21 November 2026). On this page a key press
  frame went from 197 to 108 ms and shows 20 pictures in its two seconds
  instead of 10, with 24.5 million values compared with the walk's and no
  difference. What is left of that frame is mostly the seven flexible parts
  rebuilt. The change's
  `openspec/changes/archive/2026-11-21-evaluate-a-pose-in-one-flat-pass/evidence.md`
  has the measurement.

- **Not the viewer's.** That the graph is this large, and that every case of
  a piecewise law is computed and gated, is how the framework writes the
  model's laws. A construct that selects one case would shrink the graph,
  the document and the load; it is a framework matter and is not recorded
  as a finding there.

## Every part has its own geometry and material, and an idle page draws all of it every frame

- **Symptom.** A frame in which nothing moves is 34 ms of script before any
  draw call is executed: 3,347 meshes, as many draw calls, geometries and
  materials, 44.8 million triangles, 1,681 MB of vertex attributes.

- **Cause.** `tree.ts` gives each leaf its own `MeshStandardMaterial` and
  its own parsed geometry, the 26 identical lamp caps included, and the
  `continuous` render mode draws the whole scene on every animation frame
  whether or not anything changed.

- **Related.** "The Curta's clocked page renders at 3 fps IDLE on this host"
  above is the same idle cost seen through a software rasteriser. Here the
  script share is separated out; the GPU share on the pilot's hardware is
  not known.

- **On the pilot's hardware, 20 November 2026.** With the first finding
  closed, the pilot reports from a browser with a GPU that "the case, flap
  and hood go smooth now". At this scene's size the GPU is therefore not
  what limits those instructions there. No frame time was measured on that
  machine, and nothing is known about a weaker one.

- **Not the viewer's.** How many triangles a part has is the model's
  declaration: 28.3 of the 44.8 million are flexible parts, 19.1 million of
  them in 104 springs declared as 24-sided sweeps through 960 points. That
  is recorded in the project and is being lightened there.

- **Correction to the line above.** It is not being lightened there. The
  model's own checks measure on those meshes, and a part has one mesh
  density for its checks, its printed piece and its picture alike, so the
  model cannot simply declare less. What to do about that is with the pilot
  and is not a recorded finding yet.

- **Deferred by the pilot, 20 November 2026.** "I want to defer anything
  that reduces the resolution of the pieces." Nothing that lowers a part's
  mesh density or a flexible part's sampling, for the picture or otherwise,
  is to be proposed from this section until the pilot reopens it.

- **The materials, measured 21 November 2026**
  (`evidence/enigma-material-per-part-cost-2026-11-21.md`). The 3,347
  materials have 79 distinct appearances. With every mesh of one appearance
  pointed at one material, a frame in which nothing moves went from 22 to
  30 ms of script to 17 to 21; the calls into WebGL hardly change, so the
  time is three.js refreshing a material's uniforms at every change of
  material. Sharing also changes the order the opaque parts are drawn in,
  which today follows the materials' numbers in document order: grouped by
  material, one pixel differed in four of ten pictures; with the shipped
  order kept, none did, and the frame was 19 to 22 ms. 754 parts take
  their colour from a choice, and a highlight that dims or ghosts the
  others reaches every part.

- **Taken up, the materials only,** as the change
  `share-one-material-per-appearance`, on the pilot's "yes" of 21 November
  2026. One geometry per part and the redraw of an idle page stay open.

- **The materials closed by `share-one-material-per-appearance`**, archived
  21 November 2026. The owner of a part's look holds the materials: parts
  of one appearance are drawn with one, a hover, a highlight and a chosen
  colour point parts at other shared materials and back, and each part
  keeps its place in the order of drawing (ADR-076, amendment of 21
  November 2026). On this page 3,347 meshes are drawn with 79 materials;
  forty pictures drawn in software, highlights and a chosen colour among
  them, have no pixel different from the base's. Script only: a frame in
  which nothing moves went from 24 to 29 ms to 17.5 to 23, a frame of a key
  press from 56 to 63 ms to 50 to 54 with molejo's `main` and from 81 to 92
  to 72 to 80 with the published molejo. The change's
  `openspec/changes/archive/2026-11-21-share-one-material-per-appearance/evidence.md`
  has the measurement.

- **Left open in this section.** One parsed geometry per part, and the
  whole scene drawn on every animation frame whether or not anything
  changed, with a tree update that changes nothing (about 3 ms of that
  frame here).

- **The idle frame, measured 21 November 2026**
  (`evidence/enigma-idle-frame-cost-2026-11-21.md`). With the materials
  shared, a frame in which nothing changes is 20 to 23 ms of script: 16 to
  19 the draw, 3 to 4 a tree update whose change set names nothing. With
  both skipped from outside the viewer the loop costs 0.1 ms. In the eight
  seconds after a key press 281 to 338 frames are drawn and 33 to 38 of
  them change anything. Each drawn frame asks the graphics card for 3,347
  draw calls and 44.8 million triangles; what that costs a real one was
  not measured. A turn of the model, a resize, a hover and a reload,
  among others, reach the screen today only because the loop draws the
  next frame anyway.

- **Taken up, the idle frame,** as the change
  `draw-only-when-the-picture-changes`, on the pilot's "yes" of 21
  November 2026. One parsed geometry per part stays open.

- **The idle frame closed by `draw-only-when-the-picture-changes`**,
  archived 22 November 2026. In the continuous mode the loop draws only
  when the picture can have changed since its last draw, or while
  something moves, and skips the update that names no change (ADR-080).
  On this page a still frame went from 16 to 20 ms of script to 0.03 to
  0.05, with no draw call; the eight seconds after a key press from 7.4 to
  7.5 s of script to 1.9 to 2.0. What is on screen in 18 states equals a
  forced draw and the previous viewer's picture pixel for pixel. The
  change's
  `openspec/changes/archive/2026-11-22-draw-only-when-the-picture-changes/evidence.md`
  has the measurement.

- **Left open in this section, as of 22 November 2026 before the geometry
  was taken up.** One parsed geometry per part. And what a frame costs
  while something moves, which no change of this section has touched
  since the materials.

- **The geometry, measured 22 November 2026**
  (`evidence/enigma-page-memory-2026-11-22.md`), on the pilot's "yes" to
  measuring where one open copy's 4.3 GB goes. One copy is 4,214 MiB here,
  and 3,207 of it is the model's triangles held twice: 1,603 MiB of typed
  arrays in the tab and the same bytes again as WebGL buffers in the
  graphics process. Of each 1,603, the 2,868 parts read from model files
  are 1,110 (positions and normals, not indexed), the 426 flexible parts
  490, the markings 3. No geometry is used by more than one mesh, and the
  2,868 parts name 993 files: 16.2 million triangles are held where 7.8
  million are distinct. One geometry a file would hold 573.5 MiB less in
  each process.

- **Taken up, the geometry,** as the change
  `share-one-geometry-per-model-file`, on the pilot's "go" of 22 November
  2026, after they asked how a changed file would be handled. It revises
  ADR-078, which gave each subscriber its own parse and its own mutable
  geometry and set a cache aside.

- **The geometry closed by `share-one-geometry-per-model-file`**, archived
  22 November 2026. One reading of a model file is one request and one
  parse, and within one viewer the parts and markings that join it are
  drawn from its one geometry, each holding a share; the geometry is freed
  when the last share is let go, and a second viewer takes a copy
  (ADR-082, which amends ADR-078). On this page one open copy went from
  4,217 MiB to 3,034: 1,472 geometries for the same 3,347 meshes, the
  tab's typed arrays and the WebGL buffers each 573.5 MiB less. The peak
  while the page loads went from 4,343 MiB to 3,265, and while a reload
  holds two models from 6,286 to 4,581. Sixteen states drawn in software
  equal the previous viewer's pictures pixel for pixel. The change's
  `openspec/changes/archive/2026-11-22-share-one-geometry-per-model-file/evidence.md`
  has the measurement.

- **Left open in this section, as of 22 November 2026 before the stored
  normals were taken up.** What a frame costs while something moves.
  And of one open copy's memory: the `normal` attribute of the parts read
  from files (268 MiB in each process now), the tab's copy of every
  geometry after its upload, and the flexible parts' 490 MiB in each
  process; none proposed.

- **The stored normals, measured 22 November 2026**
  (`evidence/enigma-rigid-part-normals-2026-11-22.md`), on the pilot's
  "ok, merge and next". A part read from a file holds a `normal` attribute
  the viewer computes itself, one normal a triangle written three times;
  a flexible part holds none and is drawn with the normal taken from the
  derivatives. With the 993 file geometries drawn that way on this page,
  one open copy is 2,489 MiB where it is 3,034, the tab's typed arrays
  and the WebGL buffers each 268.4 MiB less, and in nine states at most
  508 of a picture's 605,864 pixels differ, each by one step of 255, with
  one pixel differing by 11 in three of them. Drawn in software; no
  graphics card was measured.

- **Taken up, the stored normals,** as the change
  `draw-rigid-parts-without-stored-normals`, on that word of the pilot's.

- **The stored normals closed by `draw-rigid-parts-without-stored-normals`**,
  archived 22 November 2026. A reading removes the `normal` attribute the
  loader makes and computes none, and the rigid kind of material is flat,
  as the flexible kind was: each facet is lit from its own plane (ADR-083,
  which amends ADR-082 and ADR-056). On this page one open copy went from
  3,034 MiB to 2,489, the tab's typed arrays and the WebGL buffers each
  268.4 MiB less. The picture is no longer equal to the previous viewer's
  pixel for pixel: in sixteen states at most 534 of 605,864 pixels differ,
  by one step of 255, with one pixel by 11 in three states and one to five
  by 2 in three others; a facet seen within a pixel of edge-on and a
  triangle of nearly no area can be lit as from another direction at a
  few pixels; and a one-step rounding now moves from frame to frame.
  Drawn in software; no graphics card was measured. The change's
  `openspec/changes/archive/2026-11-22-draw-rigid-parts-without-stored-normals/evidence.md`
  has the measurement.

- **Left open in this section.** What a frame costs while something moves.
  And of one open copy's memory: the tab's copy of every geometry after
  its upload (268 MiB of positions for the parts read from files, which
  picking reads), and the flexible parts' 490 MiB in each process; none
  proposed.

## After an in-place update, the order new parts are drawn in can follow which fetch finished first

- **Symptom.** None seen in a project. Found on 21 November 2026 while
  the order of drawing was read for `share-one-material-per-appearance`.

- **Cause.** The opaque parts are drawn in the order their materials were
  made. A fresh mount makes every mesh and material before any model can
  arrive, in document order, which is what "Fresh mounts draw loaded rigid
  assets independently of fetch completion order" rests on. A republish
  does not: `tree.ts`'s `prepareReconcile` awaits a node's replacement
  model before it makes that node's new flexible part and its stale
  markings, while the node's siblings prepare theirs meanwhile. Two
  siblings whose models and markings are both replaced therefore get
  their new markings in the order their models arrived (the proposing
  agent saw it on `e72d1ae7` with a mocked loader; the reviewer read it
  in the source). Where two such surfaces lie at the
  same depth, which one shows can differ from one republish to the next.

- **Related.** A part that receives a new material after load (a flexible
  part or a marking changing colour, a part gaining or losing its colour)
  moves to the end of the order. That is deterministic, but it means the
  order after an update is not the document's.

- **Status.** Open. The baseline promises the order for fresh mounts only.
  `share-one-material-per-appearance` reproduces both behaviours exactly
  and changes neither: deciding which of two coincident surfaces shows
  after an update is a choice about pictures.

## A flexible part reads every parameter by its text and walks its vertices three times for its bounds

- **Symptom.** With the four findings above closed, a frame of a key press
  is 111 ms of script. About 64 to 77 ms of it is the flexible parts: 30 to
  40 in molejo's evaluator, 16 to 17 reading parameters, 16 to 19 computing
  bounds.

- **Cause, the parameters.** `flexible.ts`'s `evaluate` reads each
  parameter with `evalExpr`, which looks the expression's text up and opens
  a scope of the expression store for it alone. A frame of a Press reads
  36,415 parameters over the 86 parts it visits, to rebuild six or seven.

- **Cause, the bounds.** After a rebuild it calls three.js's
  `computeBoundingBox` and `computeBoundingSphere`, which pass over the
  position attribute three times through its accessors: about a million
  vertices a frame here.

- **Two prototypes** (`evidence/enigma-flexible-rebuild-cost-2026-11-21.md`,
  with the patch beside it). The bounds in two passes over the array:
  16 to 19 ms down to 5. The parameters read by a node prepared once, in
  one scope for the part: 16 to 17 ms down to 10. Compared with the shipped
  path on the page: 349 rebuilds' bounds and 2.1 million parameter values,
  no difference.

- **Not the viewer's.** The evaluator's own share is molejo's. It was taken
  up there as `refill-without-allocating` and is on molejo's `main`,
  unreleased; the viewer receives it with a molejo release.

- **Taken up** as the change `rebuild-a-flexible-part-for-less`, on the
  pilot's "go on" of 21 November 2026.

- **Closed by `rebuild-a-flexible-part-for-less`**, archived 21 November
  2026. A part now reads its parameters by the roots it prepared, in one
  scope, and bounds a rebuilt geometry in two passes over its array, with
  three.js's own numbers (ADR-043, amendment of 21 November 2026). On this
  page reading the parameters went from 13 to 19 ms a frame to 8 to 10,
  and the bounds from 15 to 23 ms to 4 to 5. A key press frame went from
  105 to 126 ms to 83 to 97 with the published molejo, and from 80 to 93
  to 60 to 65 with molejo's `main`, which then shows 30 or 31 pictures in
  the two seconds. 6.2 million parameter values and 990 rebuilds' bounds
  were compared with the shipped computation, with no difference. The
  change's
  `openspec/changes/archive/2026-11-21-rebuild-a-flexible-part-for-less/evidence.md`
  has the measurement.

- **Left in that frame.** The 36,415 reads themselves, which every visited
  part still pays to learn that it need not be rebuilt; molejo's evaluator
  until a molejo release reaches the viewer; the rest of the tree update;
  the renderer's bookkeeping.

## A clocked machine's slider moves nothing until it is released

- **Symptom.** On the Enigma I page the pilot drags the slider that opens
  the case: the case stands still for as long as the thumb is held, and at
  the release the thumb goes back to where the input stood and the case
  then swings there in a fifth of a second. The pilot wants the case to
  follow the thumb.

- **Cause.** The clocked panel's slider listens on `change` alone, so a
  drag is one request made at the release, and every request a gesture
  makes is drawn from where the input stood (ADR-065). It was written that
  way on 17 September 2026 and has not changed since; the slider of a
  document that carries no machine writes on `input` and is followed.
  ADR-065 set a request per pointer sample aside on the Curta's cost, by
  analogy with the pilot's rejection of an instruction sliced into
  requests; the pilot was not asked about a drag.

- **Measured** (`evidence/enigma-dragged-slider-2026-11-22.md`). A real
  pointer on the case's slider: twelve `input` events and nothing moved;
  after the release nine frames of drawing. One request posed at once in
  every animation frame costs 25 to 30 ms of script on the case, the hood
  and the flap, against 16 to 25 for a frame of that drawing, and 54 to 58
  on `operation.press`, against 50 to 54 for a frame of a played press.

- **Taken up** as the change `follow-the-slider-as-it-is-dragged`, on the
  pilot's "I want the case to follow the slider as I drag" of 22 November
  2026.

- **Closed by `follow-the-slider-as-it-is-dragged`**, archived 22 November
  2026. While a pointer drags a clocked slider's thumb the machine is
  asked for its latest position once per animation frame, posed and drawn
  by the loop's one draw, and the panel is written in place, so the slider
  keeps the pointer and the focus (ADR-081, which amends ADR-065). A click
  on the track, a key, a typed value and a nudge stay one drawn request. On
  this page, with a real pointer: the machine's `case_open` equals the
  thumb at each of twelve positions, 18.6 to 24.2 ms of script in a
  followed frame, and nothing is asked or drawn while the thumb is held
  still or after it is let go. The pictures a drag ends in equal the
  previous viewer's pictures of the same banks pixel for pixel outside the
  panel. The change's
  `openspec/changes/archive/2026-11-22-follow-the-slider-as-it-is-dragged/evidence.md`
  has the measurement.

- **Seen while measuring, not taken up.** The sliders of the wheels and of
  a key's press stand under the `operation` focus, and that node of the
  Enigma's tree has no part: with it in focus the page shows the panel and
  an empty stage, on the previous viewer as on this one. It is how the
  project's tree is cut, not a fault of the viewer's; recorded here because
  a maker can drag those sliders only without seeing the machine.

## A slider cannot be held while the clock's transport plays

- **Symptom, read from the source and seen in jsdom, not in a browser.**
  While a clocked machine's clock plays, its transport makes one request in
  every frame through `clockedRequest`, which ends by replacing the whole
  panel. A slider pressed in one frame is a different element in the next,
  so a pointer cannot hold its thumb.

- **Found** while planning `follow-the-slider-as-it-is-dragged`, 22 November
  2026. That change follows a dragged thumb only while no transport plays
  and leaves this case as it was.

- **Taken up** as the change `unify-the-simulation-model`: the transport
  is gone, the machine's time running every frame without rebuilding the
  panel, which follows the bank field by field; how a dragged slider
  follows the hand waits for the pilot (that change's tasks 4.10 and
  4.11).

## An update that asks for a file still being fetched is given the earlier request's bytes

- **Symptom, measured in the suites and not reported by a project.** A
  host calls `artifactChanged()` for a path, the file is rewritten, and the
  host calls it again while the first call's request is still outstanding:
  one request is made in all, and the part ends showing the first call's
  bytes. In the suite's Chromium, with the bundle of framework `4b456edf`,
  the part's rectangle on screen was 53.4 px wide where a fresh mount of
  the final file gives 76.3. In the widget suite, with three.js's own
  loaders over a stubbed network, a new tree for the document (the path
  `reload()` takes) and a republish adding a part, each begun while a
  request for their file was held and after the file was rewritten, showed
  the earlier bytes too.

- **Cause.** three.js 0.156.1's `FileLoader` keeps one table of the URLs
  in flight for the whole page and hands every caller of a URL in it the
  same response. The admission of ADR-078 lets a later load join a group
  until its first subscriber settles, and each subscriber's own
  `loadAsync` is then folded into the request already made. "A later
  genuine artifact request must read the current resource, not join a
  completed group" holds for a completed group and not for one in flight.

- **Reach.** `machinome develop` never calls `artifactChanged()`
  (`develop.ts`): a changed file reaches the viewer there as a republish
  with a moved `mtime`. A host that sends artifact notices can meet it when
  two builds of one file land within the time of one fetch.

- **Found** on 22 November 2026 by the agent proposing
  `share-one-geometry-per-model-file`, whose scratch tests are not kept;
  that change's test S4 asserts the base's behaviour as it is.

- **Not taken up.** The proposal carried a correction (an update never
  joins a request sent before it began, and its own request waits for the
  earlier one to settle); the review struck it from that change, whose
  finding is the page's memory, and which gives every part the bytes it is
  given today. It costs extra requests whenever updates overlap, two
  viewers mounting together included. With the pilot.

## A navigator chip whose colour the machine chooses shows the choice of the last assembly change, not of the pose

- **Symptom, read from the source and not observed on a page.** A part
  whose colour is `{when, on, off}` changes colour in the scene as the
  machine is posed, and its chip in the navigator does not: after a key
  press on the Enigma I the scene lights a current path, and the chips stay
  at the choice they had when the navigator last received an assembly,
  until the maker hides, shows or focuses something or the document is
  republished, when they jump to the choice of that moment.

- **Cause.** The navigator reads `viewer.assembly()` once at mount
  (`navigator.ts:248`, drawn at `:516`) and redraws from the assembly each
  notification carries (`navigator.ts:518-519`, `:443`); an expand or a
  collapse redraws from the assembly it already holds (`navigator.ts:423`).
  A pose (a driver, a clocked request, a run tick, a reset) recolours the
  scene through `WidgetTree.update` → `setColor` (`tree.ts:797-799`) and
  notifies nobody: the viewer notifies only from `replaceTree`
  (`viewer.ts:2118`), `focusOn` (`:2194`), `artifactChanged` (`:2567`),
  `manifestChanged` (`:2630`) and `setVisible` (`:2651`), which is the
  baseline contract ("each accepted operation that publishes a tree or
  changes the focused root or the visibility state"). Following the pose
  would need a notification the viewer does not send, or the navigator
  subscribing to poses: a change of the notification contract (ADR-049)
  and a redraw of up to 4,173 rows per frame on the Enigma I.

- **Reach.** Every version 14 document with a conditional colour: 754
  nodes of the Enigma I carry one.

- **Found** by reading the source while proposing
  `colour-a-node-by-what-it-holds`, 22 November 2026. That change makes a
  group's chip exactly as current as its parts' chips, and no more: a
  group row is decided from the same assembly its parts' rows are drawn
  from.

- **Not taken up.** With the pilot.

## `AssemblyNode.model` is false for a flexible part

- **Symptom, read from the source.** The assembly snapshot reports
  `model: false` for a flexible part, exactly as it does for an empty
  assembly, so a host cannot tell from the snapshot which nodes are drawn:
  the 426 flexible parts of the Enigma I report `model: false` like its one
  empty assembly, `operation`.

- **Cause.** `tree.ts:725` reports `this.model !== undefined`, and a
  flexible leaf has no model path: it has "neither a model nor children"
  (`types.ts:77-79`). The baseline says the snapshot gives "whether it has
  model geometry", while the manual says "``model`` is a boolean indicating
  geometry" (`packages/machinome/docs/reference/viewer/viewer-handle.rst:139`).

- **Found** while proposing `colour-a-node-by-what-it-holds`, 22 November
  2026. That change counts a group's parts as the nodes without children
  beneath it instead of the nodes reporting `model: true` (its design,
  Decision 1), so the snapshot's flag is not read for them.

- **Not taken up.** With the pilot.

## Every `setDriver` draws the whole picture, and several cannot be set for one draw

- **Symptom, measured.** The Faze4 arm
  (`projects/Robotic-Arms/Faze4-Robotic-arm`, 1 055 leaves, six drivers)
  in headless Chromium on a machine with no GPU, where one draw of the
  whole arm takes about 1.4 s: 200 `setDriver` calls made in one script
  turn return in 2.5 s, the next frame arrives 27.5 s later, and the next
  `setDriver` blocks the page for 295 s (291 to 325 s in eight of the nine
  stalls observed over three runs, 151 s in the other).
  A sampled profile shows the page idle throughout. Nine calls followed by
  a wait for a frame show nothing: the frames after are 17 ms.

- **Cause, read from the source.** The handle's `setDriver` is `driveTo`
  (`viewer.ts:793`): it sets the value, updates the tree and calls
  `drawPicture()`, in the continuous mode as on demand. Each call hands the
  renderer a whole frame. That the software renderer falls one frame behind
  per call and the page blocks when its queue is full is the reading that
  fits the numbers (200 draws at 1.4 s are 280 s); the browser's side was
  not inspected. With a GPU the draw should be short and nothing should
  queue; not measured.

- **What it costs a model's app, GPU or not.** The Faze4's app moves the
  tool point by solving six joint angles and setting six drivers, so one
  pointer movement is six draws of the arm; its Home is five played
  instructions, which do not go through this door. The app could not ask
  for one draw after the six: the handle has no way to set several drivers
  at once, and nothing to hold the draw. On the full arm one `setDriver`
  cost about 20 ms of the page's time and the six about 81 ms, as the
  app's builder measured them.

- **Found** by the Faze4 project's wiring builder, whose benchmark stalled,
  and traced at review on 28 November 2026.

- **Not taken up.** With the pilot. One project, one app that sets several
  drivers per gesture.

## What the Faze4's app could not ask the viewer for

Found building the app of `projects/Robotic-Arms/Faze4-Robotic-arm`
(`simulation/app/`), a posed model with layers, 27 and 28 November 2026, and
recorded in that project's `simulation/docs/app.md`. Each was worked round
in the app. The first two were read in the source at review; the rest are as
the app's builder observed them.

- **`setView` refuses the shape `view()` reports.** `scriptedView`
  (`camera.ts:29`) takes an array or the viewer's own `THREE.Vector3`; a
  plain `{x, y, z}` is refused with "setView camera must contain three
  finite coordinates", and an app cannot construct the viewer's vector
  class. The app passes arrays.
- **An on-demand viewer refuses a posed document that has instructions**
  (`assertOnDemandDocument`, `options.ts:106`), so a host that wants to
  draw only on its own request cannot mount a posed model with moves, even
  if it never plays one.
- **A posed model's app has no hook for the shown layer**, as it has none
  for the drivers (the SO-ARM101 entry in the framework's log):
  `useMachine()`, which carries `layers`, refuses a posed model. The app
  subscribes `onAssemblyChange` itself.
- **A played instruction of a posed model runs on the wall clock, and
  `setSpeed` does not reach it.** The arm's Home is the steppers' own 81.5
  s; the app cannot offer it faster without writing its own ramps.
- **Nothing frames a set of parts from a chosen direction.** `partOnScreen`
  answers in pixels with the projected world-aligned box, which from an
  oblique view is much larger than the parts; `setRoot` frames by focusing,
  which hides the rest. To turn the view onto a picked joint's drive the
  app iterates `setView` and `partOnScreen` from its own kinematics.
- **One highlight stands at a time, in one tint, added as glow.** A drive's
  motor, discs, pins and belt in one bright tint read as one flat shape;
  the app uses a darker tint so that the members keep their shading, and
  cannot give the driving and the driven members different colours.
- **`highlight()` of an assembly that holds no geometry is accepted and
  tints nothing.** While the drives were stubs, picking a joint dimmed the
  whole arm and lit nothing, with no error to say why.
- **A hide made by an app is the maker's hide.** Picking a joint hides the
  case round its reducer; the navigator then shows that case unchecked, as
  if the maker had hidden it. The app reads `navigation().hidden` so that
  it restores only what it hid.
- **The navigator's names are cut short from the sixth level down** in its
  260 px column (`output_…`, `bea…`); the Faze4's reducer members stand at
  levels 7 to 10 and are read by hovering.

## Three browser tests of the mount still pin the handle as it was before layers

- **Symptom, measured.** `tests/test_widget_e2e.py` fails three cases on
  main `a0a26b96`:
  `test_the_bundle_and_mount_handle_report_one_api_version` expects API 31
  and reads 36, and
  `test_navigation_reads_focus_and_hidden_and_notifies_once_per_source` and
  `test_a_targeted_update_notifies_once_with_reconciled_state` expect
  `navigation()` to answer `{root, hidden}` and read `{root, hidden,
  layer}`. The rest of the package's suite passes: 325 passed, 3 skipped.

- **Cause.** `show-only-a-layer` raised the API to 32 and added `layer` to
  the navigation state; these three pins were not restated with it.

- **Found** on 13 December 2026 by the whole-suite run that closed
  `give-an-app-hooks-for-any-model`, which touches neither the file nor
  anything under `src/`.

- **Not taken up.** With the pilot.

## One widget test runs for a minute, at the limit the test runner allows a worker

- **Symptom, measured.** `npx vitest run` over the whole widget passes
  every test and still exits with one error, `[vitest-worker]: Timeout
  calling "onTaskUpdate"`, whenever case G1 of
  `src/follow-the-slider.test.ts` (200 seeded sequences of 40 steps, one
  synchronous test) takes about 59 seconds or more. On 13 December 2026, on
  this machine: no error at 56.5 s; the error at 58.8, 59.1, 60.2 and
  60.4 s. The file run alone takes 52.7 s and reports none.

- **Cause, as read.** The runner gives a worker 60 seconds to answer it,
  and a worker inside one synchronous test answers nothing. The test's
  length is at that limit, so the outcome follows the machine's load.

- **Found** on 13 December 2026 while closing
  `give-an-app-hooks-for-any-model`: the error appeared with and without
  that change's test file, which runs in 0.2 s.

- **Not taken up.** With the pilot.

## An event-driven request loses an event that lies a few ulps past its start

- **Symptom, measured.** On the published document of a machine with a
  relation `at = floor(crank / 36)`, run in node on 19 December 2026: a
  request of the crank to 251.99999999999997 and then one to
  254.99999999999997 leaves the counted teeth at 6, with no event in the
  second request. A request from 251 to 255 gives 7, and so does one
  request from 0.

- **Cause, as read.** `nextEvent` in `src/clocked/events.ts` reads the
  branch the path came from at the midpoint between the request's start
  and the crossing, and that midpoint rounds onto the far side. The
  framework's own request reads the same midpoint and loses the same
  event; the framework's `workflow/warts.md` holds the finding and where
  its evidence is.

- **Found** on 19 December 2026 by the clock-with-inputs spike (bench
  branch `clock-with-inputs-spike`, not merged), whose opt-in switch reads
  the branch at the path's start and finds the event.

- **Taken up** as the change `unify-the-simulation-model` (its task 1.3):
  the branch before a crossing is read where the path resumes, and the
  corpus's `Teeth` counts 7.

## A hover is judged only when the pointer moves, and the mount answers before a model's app has placed the picture

- **Symptom, measured.** On the Curta's page (22 December 2026, this
  branch at `9ff0365f`, headless Chromium through llvmpipe, about four
  frames a second): `viewer.controls()` read as soon as `mount()` has
  answered gives the crank's point as (644, 299); from about 2.7 s on it
  gives (405, 286), the model's app having by then taken the picture into
  its own area (`<Viewport>`), narrower than the host. A pointer brought
  to the first point is judged over the crank while the picture is still
  drawn across the host. When the picture moves, the canvas's title goes
  on naming "lift crank · one revolution · turn crank" with the crank
  240 px away, while the gesture handles stand at the crank's new place.
  A press where the pointer is then picks nothing.

- **Cause, as read.** `onPointerMove` marks the hover due and `pollHover`
  judges it at the next frame (`src/viewer.ts`); nothing marks it due
  when the picture changes under a still pointer: a new layout, a camera
  move, a part the machine carries away. And `mount()` answers when the
  viewer is ready, before the app's first layout has placed the viewport.

- **What it cost.** Two page tests of the Curta. One hovered once at the
  first point and waited 900 s for a handle. Corrected to hover until the
  title named the part, it pressed at the first point in two runs of four
  and pressed nothing (the press itself plays its revolution in six
  seconds when it lands on the crank).

- **Found** on 22 December 2026 in the Curta's migration (project change
  `make-the-three-curtas-one`, task 5.4): the first by its builder, the
  second by the review's probe, kept in the workspace as
  `workflow/ongoing/unified-simulation-model-probes/curta_press_probe.py`.

- **Not taken up.** The Curta's test reads the part's place again after
  hovering and hovers again if it moved. A person meets it only by
  resting the pointer on a part in a page's first seconds, or on a part
  the machine then moves away.

## A frame the machine refuses is told to the panel only, not to a model's app

- **As read** (`src/viewer.ts`, `runFrame`, this branch at `7b4161af`):
  when the run of a drawn frame is refused, the viewer stops the
  machine's time and keeps the machine's message for the panel it draws
  itself (`clockRefusal`, shown across the panel). A model's own app
  stands in that panel's place and is given nothing: `useMachine()`
  answers a bank that no longer moves, and no hook or member says that
  time stopped or why. Its operator sees a machine that has stopped
  answering.

- **Found** on 22 December 2026 by the plan of the Enigma's move to the
  one model (project change `move-the-enigma-to-the-one-model`, design
  section 10); the Curta's panel is in the same position. Not measured
  on a page.

- **Not taken up.** The Enigma's plan keeps dead every button whose
  signal the machine could refuse. What an app would read to be told is
  a new interface, the pilot's to ratify.

## A bound published as `-0.0` is read as `0`

- **As read** (`src/runtime/document.ts`, this branch at `f78f08e5`):
  a bound's number is taken through `String(bound.bound)`, which writes
  `0` for a negative zero. A stop at such a bound reports `0` where the
  framework's engine reports `-0.0`; nothing else differs.

- **Found** on 23 December 2026 by the builders of the viewer's task
  4.22 (change `unify-the-simulation-model`): 4 of 1,396 random machines
  and 1 of 1,427 differ from the framework's engine in this alone. No
  machine of the corpus has such a bound.

- **Not taken up.**

