## Context

The authority is the framework's change of the same name: its proposal
("What a developer writes", rulings 1 to 17), its `design.md` sections 21
(the names), 22 (the refusals) and 25 (the `machinome-studio` entry), and
its task 6.3. Nothing here adds a word a developer writes; the Studio states
the framework's words.

What the package says and does today, searched on 21 December 2026 over
`packages/machinome-studio/machinome/studio/` (node modules and caches
excluded) for the three ways and the removed words: the kind words
(`clocked`, `Clocked`, `CLOCKED`, `untimed`, `mechanistic`,
`event-driven`, `running root`, `running machine`, `posed machine`,
`stepped`), the time declarations (`Time.running`, `Time.elapsed`,
`Time(loop`, `self.time`, `time.drives`), the removed test words
(`sim.move`, `.trigger(`, `sim.tick`, `sim.dt`, `Sim(..., dt)`, `dt`,
`tick`, `RampProgram`, `RunConflict`, `UnsupportedLaw`,
`TooManyCrossings`, `Crossing`, `sim.rate`, `sim.commands`,
`sim.program`, `sim.crossings`, `sim.trajectory`), `Follow`,
`ConvexProfile`, `profile_overlap`, the page's removed words (`$t`,
`setDriver`, `onDriverChange`, `setTime`, `usePose`, `usePlay`,
`clockPlaying`, `drawing()`, `viewer.run()`, `autoplay`), the commands'
(`--fps`, `--frames`), `timeline` and `animation`. Lines matched, per file:

| File | Lines | Read as |
| --- | --- | --- |
| `shop-skills/machinome-api/SKILL.md` | 177 | all the one model's matter (below) |
| `shop-skills/machinome/SKILL.md` | 40 | all the one model's matter (below) |
| `frontend/src/main.tsx` | 8 | the running step `RUN_STEP_SECONDS` and its comment, `animation: "toggle"`, `run: {dt}` |
| `frontend/src/styles.css` | 6 | `.timeline-toggle`, `.animation-controls` |
| `frontend/src/machinome-viewer.d.ts` | 4 | the mount options `animation` and `run.dt` |
| `profiles/fordesmac/designer.md` | 1 | "animation conventions" of a design document: an ordinary word, kept |
| `profiles/fordesmac/machinist.md` | 1 | "tick its checkboxes": not the word, kept |
| `orchestrator.py` | 1 | "the event-driven agent shop": the floor's own sense, kept |

Not matched by those words and found by reading: `mcp_server.py` line
1274, the `machinome_snapshot` tool's `time` described as "Animation time
to render at."; `screenshots.py` line 99, the hub preview made with
`machinome snapshot --time 0.1`; `shop-skills/machinome-simulate/SKILL.md`
line 85, "Distinguish normalized animation time from physical seconds". No
profile prompt (`profiles/*/*.md`) names a kind of machine, a time
declaration or a removed word. In `tests/`: `test_shop_lifecycle_e2e.py`
line 762 (a document fixture with `animation: {fps: 24, frames: 1}`),
`fixtures/fake_machinome.py` line 147 (a fake bundle that draws a Timeline
toggle when a document names `$t`), and `test_state_color_contract.py`
and `test_frame_precision_contract.py`, which pin phrases of the API skill
("document 14", "document 15", "document 16" and viewer API numbers).

The API skill's sections today (its line numbers have moved since the
framework's design counted them: "Clocked simulations" starts at line 2391,
not 2315; `Time` is at lines 597 to 647):

| Section (lines) | Matched | What it says that goes |
| --- | --- | --- |
| preamble (6-26) | 2 | the clocked machine, `Time.elapsed()`, document version 8 |
| Imports (27-91) | 3 | `Time`, `RampProgram`, `RunConflict`, `UnsupportedLaw`, `TooManyCrossings`, `Crossing`, `Stop`, `from machinome.simulation.clocked import ClockedError` |
| Node kinds (92-270) | 2 | `self.time` read in a leaf's `simulate()`; version numbers |
| Lifecycle (469-520) | 4 | `simulate()` reads `self.time`, symbolic `$t` |
| Drivers, time, ports, joints, relations, instructions (521-1604) | 35 | `set_keyframe` and `set_state(time=)`; the `Time` bases; "a tree with a `State` is a CLOCKED model"; ranges under a clocked root; an instruction as one request (`sim.move`, `sim.trigger`); controls only under `Time.running()`; the timeline transport |
| Instance surface (1605-1721) | 1 | `set_keyframe`; version 14 payloads `clocked`/`program` |
| Test surface (1885-2035) | 0, read | `@testing_instant(t)` pins time; `@testing_steps(n, ...)` |
| Scenario tests (2036-2074) | 13 | `Sim(node, dt)`, ticks, `sim.at(t).trigger`, `sim.trajectory`, `RampProgram`, `dt = 0.02` |
| Running simulations (2075-2390) | 48 | the whole section: `Time.running()`, commands, `sim.move`, `sim.rate`, `Follow`, `RunConflict`, `UnsupportedLaw`, `TooManyCrossings` |
| Clocked simulations (2391-2779) | 52 | the whole section: the table of kinds, `sim.clocked`, requests, `ClockedError`, `Time.elapsed()`, document version 8 |
| CLI (2780-2874) | 6 | `export --fps --frames`, `snapshot --time` as a timeline fraction |
| Build directory (2875-2952) | 11 | versions 4, 5, 8, `program`, `clocked`, `$t` |
| Viewer HTTP surface (2953-2964) | 0, read | API levels per version |

The open change `make-shop-floor-event-driven` (this package) modifies
`functional-model-inspection`'s "The shop floor refreshes a changed
functional model" and adds "A rebuild does not trigger itself", and adds
`shop-live-state-stream` and changes `shop-floor-lifecycle`. Its
"event-driven" is the floor's: the browser and the model watcher driven by
streamed events and filesystem notifications instead of polls. It names no
kind of machine and no simulation word. The two changes touch different
requirements of `functional-model-inspection` and no other capability in
common, so neither delta overwrites the other in any order of archiving.
Both edit `frontend/src/main.tsx`, in different places (its live-state
stream and interval; this change's viewer mount), a textual merge only. Its
`Impact` names files under `floor/`, the layout before the join; that is
its own to correct.

## Goals / Non-Goals

**Goals:**

- An agent that reads the API skill writes the one model and nothing the
  framework refuses.
- The Floor shows a machine running from the moment it loads, as the
  viewer does, with no control the viewer no longer has.

**Non-Goals:**

- Reproducing in the Studio anything the viewer's companion builds (the
  page's `machine()`, the panel, the slider).
- Changing a runtime role's conduct; no profile prompt names a kind.

## Decisions

### 1. One section on how a machine is simulated

The API skill's "Running simulations" and "Clocked simulations" become one
section, in the order a maker meets the words: a model's drivers, states,
`commits` and instructions; a motor as `rate=` on a driver on by default; a
test's `Sim(model)`, `sim.signal`, `sim.run` and its `Run` (with
`admitted` and `status`); halts; duration zero; `Play`; controls;
`sim.every` and `sim.at`; the instant of a test as elapsed seconds and
`set_state` as the start (ruling 17); `MachineError`, `MachineSnapshot`;
the cost. The worked examples that survive (the counter, the lift's bound,
the ratchet) are rewritten as signals and runs; those whose subject was a
removed behaviour (a `Follow` envelope, a clock read by `self.time`, a
stepped ramp) are replaced by the framework's own examples of what to write
(the refusal table, framework design section 22). The other sections
change in place. A removed word appears only where the skill states that
it is refused and what the framework's message says to write, as the
skill already does for its deprecated spellings.

### 2. The Floor mounts the viewer as every page does

`animation: "toggle"` and `run: {dt: RUN_STEP_SECONDS}` go from the mount
(`main.tsx`), with their types (`machinome-viewer.d.ts`) and styles
(`.timeline-toggle`, `.animation-controls`), once the viewer's companion
has removed them; what the mount takes instead is read from that
companion. The comment's measurements of the running step go with it.

### 3. The snapshot tool's `time`

The `machinome_snapshot` tool keeps its parameter `time` (the framework
keeps `--time`, ruling 10) and describes it as the elapsed seconds the
machine is run to from rest.

## Risks / Trade-offs

- [The skill's phrases pinned by tests] → `test_state_color_contract.py`
  and `test_frame_precision_contract.py` pin "document 14", "document 15",
  "document 16" and viewer API numbers. The one form is version 17 and the
  viewer reads no other; the pinned phrases are revised with the skill, to
  what the framework then states.
- [The skill is long and read whole by every agent] → The one section
  replaces two; the skill should end shorter than it is.

## Migration Plan

None of the Studio's own: the projects the floor opens are migrated on
their `unified-model` worktrees, outside this change.

## Open Questions

1. **The instant of the hub's preview.** `screenshots.py` makes each hub
   preview with `machinome snapshot --time 0.1`. Today that is a tenth of
   the timeline (or 0.1 s under a declared time base); after the change it
   is 0.1 s of a machine run from rest (ruling 10), so a model that a loop
   moved shows almost its rest pose. Smallest: keep the argument, the
   preview then showing the machine at rest but for its motors. The
   alternative, another instant, is a choice of what makers see in the hub
   and is the pilot's. Nothing else depends on it.
