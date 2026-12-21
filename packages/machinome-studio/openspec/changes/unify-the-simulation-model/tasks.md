How to read these tasks:

- Every behaviour is proved failing before it is implemented: write the
  test, run it from `packages/machinome-studio` on the framework worktree's
  venv, see it fail for the reason stated, then implement until it passes.
- Each group names the framework phase (the framework change's `tasks.md`)
  it waits on. The skill states what the framework does, so it is written
  only after the words it teaches exist on the branch `unified-model`.
- The open change `make-shop-floor-event-driven` is not touched.
- Nothing is pushed or published.

## 0. Before anything is applied

- [ ] 0.1 The pilot reads this change with the framework's; it is carried
  out as the framework's task 6.3.
- [ ] 0.2 Design "Open Questions", item 1 (the hub preview's instant) goes
  to the pilot; his answer is recorded here before task 3.3.

## 1. The API skill (waits on framework phases 1 to 4; written in phase 6)

- [ ] 1.1 Red, new `tests/test_one_model_contract.py` over
  `shop-skills/machinome-api/SKILL.md`: it teaches
  `from machinome.simulation import` with `MachineError` and
  `MachineSnapshot`, `sim.signal(`, `sim.run(`, `rate=`, `Driver(default=1)`,
  `Play(`, `sim.at(`, `.signal(`, `@testing_steps(` with `end=`, `set_state`
  as where the inputs stand when the machine starts, document 17 and its
  `machine` block; and every line naming a removed word (design section 22
  of the framework: `Time(loop`, `Time.running`, `Time.elapsed`,
  `self.time`, `Sim(..., dt`, `sim.move`, `sim.trigger`, `sim.tick`,
  `sim.rate`, `sim.clocked`, `sim.running`, `RampProgram`, `RunConflict`,
  `UnsupportedLaw`, `TooManyCrossings`, `Crossing`, `Follow`,
  `ConvexProfile`, `profile_overlap`, `machinome.simulation.clocked`,
  `ClockedError`, `ClockedSnapshot`, `--fps`, `--frames`, `$t`,
  `?autoplay=`, `setDriver`, `setTime`, `usePose`, `usePlay`) also says it
  is refused, as the skill already does for its deprecated spellings; and
  no line names a kind of machine (`clocked`, `running root`, `untimed`,
  `mechanistic`, `event-driven`). Fails today on 177 lines.
- [ ] 1.2 Rewrite, section by section (the table in design "Context"):
  the preamble; Imports (the `machinome.simulation` block, no `Time`, no
  mechanistic exceptions, `MachineError` and `MachineSnapshot`); Node kinds
  and Lifecycle (`simulate()` reads drivers, states and ports, never time);
  Drivers, time, ports, joints, relations, instructions (`Time` becomes "a
  model reads no time; a motor is `rate=` on a driver on by default";
  `set_state` and `set_keyframe` by ruling 17 and ruling 10; ranges as
  stops that halt signals, and ruling 13 for ranges the engine cannot
  follow; an instruction as a named signal; controls on every machine);
  Instance surface; Test surface (the decorators' instant in elapsed
  seconds; `@testing_steps(n, end=)`); Scenario tests (no `dt`,
  `sim.at(t).signal`); "Running simulations" and "Clocked simulations"
  replaced by one section (design, decision 1); CLI (`--fps`, `--frames`
  gone, `snapshot --time` and `viewer capture --time` in elapsed seconds);
  Build directory (the one form, version 17, `machine` with `rates` and
  `plays`, the clock `time` only in a motor's position, no `program`, no
  `animation`, no `$t`); Viewer HTTP surface (the viewer API the one form
  needs, `?t=` in elapsed seconds, no `?autoplay=`). 1.1 passes.
- [ ] 1.3 Revise the phrases `tests/test_state_color_contract.py` and
  `tests/test_frame_precision_contract.py` pin ("document 14", "document
  15", "document 16" and viewer API numbers) to what the skill then states
  of the one form; each test still asserts the subject it asserted.

## 2. The craft and simulate skills (waits on framework phases 1 to 3; written in phase 6)

- [ ] 2.1 Red, `tests/test_one_model_contract.py`: the same refusals over
  `shop-skills/machinome/SKILL.md` and `shop-skills/machinome-simulate/SKILL.md`;
  the machining rule samples meshing geometry over one tooth pitch and names
  no animation cycle. Fails today on 40 lines of the craft skill and line 85
  of the simulate skill.
- [ ] 2.2 Rewrite the craft skill's lines that teach the three ways:
  "Operations, placement, motion" (lines 215, 220: `render()` and
  `simulate()` without `self.time`; 353 to 362: `self.time` as the shared
  clock and the CLOCKED model), "Machines operated over time" (382 to 442:
  `Time.running()`, ticks, the running root's controls) and "Machines that
  keep a few values" (443 to 527: the running and clocked disciplines, the
  Curta's `clocked-spike` record, "Running is the oracle", "A clocked model
  plays in the browser") as one discipline of signals and runs; "Testing"
  (550 to 561: `@testing_steps(n, start=..., end=...)` by ruling 10,
  `sim.at(t).trigger`, "A CLOCKED machine has no cadence"; 687: the tooth
  pitch without the animation cycle; 728 and 746: "the animation" and "the
  timeline"); "Definition of done" (860 to 886: inspecting `$t`,
  `version: 5`, the running root, the animation fraction). The simulate
  skill's line 85 says to distinguish a signal's machine seconds from
  physical seconds. 2.1 passes. `start=` on `@testing_steps` is kept only if
  the framework keeps it.

## 3. The Floor (waits on framework phase 4, task 4.6, the viewer's companion)

- [ ] 3.1 Red, `tests/test_shop_lifecycle_e2e.py`: the Floor mounts the
  functional viewer without `animation: "toggle"` and without `run.dt`
  (the fake bundle's mount history records the options); a document of
  the one form with a `machine` block whose part a `rate=` relation moves
  opens with no Timeline toggle and no play and pause controls; the
  document fixture of line 762 carries no `animation` object. Fails: the
  mount passes both options and the fake draws a Timeline for `$t`.
- [ ] 3.2 Implement in `frontend/src/main.tsx` (no `RUN_STEP_SECONDS`, no
  `run`, the mount options the viewer's companion keeps),
  `frontend/src/machinome-viewer.d.ts` and `frontend/src/styles.css` (no
  `.timeline-toggle`, no `.animation-controls`); `tests/fixtures/fake_machinome.py`
  draws no Timeline; the frontend bundle rebuilt. 3.1 passes; the e2e test
  that the viewer is not mounted again when the maker changes area is kept
  (`shop-browser-workspace`).
- [ ] 3.3 Red then green, the MCP tool and the hub preview:
  `machinome_snapshot`'s `time` described as elapsed seconds from rest
  (`mcp_server.py` line 1274, a schema test); `screenshots.py`'s
  `--time 0.1` as task 0.2 records.
- [ ] 3.4 With a real viewer bundle of the companion: the e2e test of the
  navigator's look (`_discover_real_viewer_bundle`) passes on a document of
  the one form.

## 4. The end

- [ ] 4.1 `CHANGELOG.md` under "Unreleased": the API skill teaches the one
  model and names each removed word only as refused; the Floor runs a
  machine from the moment it loads, with no timeline.
- [ ] 4.2 `workflow/design/README.md`: where it describes the Floor's
  Timeline toggle and bar (lines 191 to 192) as current, say it is gone.
- [ ] 4.3 The Studio's whole suite; `openspec validate
  unify-the-simulation-model --strict` from `packages/machinome-studio`;
  sync and archive with the framework's change (its task 6.6).
