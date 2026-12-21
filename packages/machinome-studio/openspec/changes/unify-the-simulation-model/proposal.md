## Why

The framework's change of the same name (`packages/machinome/openspec/changes/unify-the-simulation-model/`)
replaces its three ways of simulating a machine with one model and removes
the notion of a kind of machine from everything a developer sees. Every
word it removes (`Time(loop=...)`, `Time.running()`, `Time.elapsed()`,
`self.time`, the step and `dt`, `sim.move`, `sim.trigger`, `sim.clocked`,
`Follow`, the document's `program` block, `animation` object and `$t`,
`machinome export --fps` and `--frames`, the page's `setDriver` and
`setTime`) is refused by name, with a message saying what to write.

The Studio's agents learn the framework from
`shop-skills/machinome-api/SKILL.md`, the framework's complete public
contract as the runtime profiles allowlist it, and from the craft skill
`shop-skills/machinome/SKILL.md`. Today both teach the three ways: the API
skill's "Running simulations" and "Clocked simulations" sections, its
`Time` paragraphs, its imports of `RampProgram`, `RunConflict`,
`UnsupportedLaw`, `TooManyCrossings`, `Crossing` and
`machinome.simulation.clocked`; the craft skill's "running root" and
"CLOCKED model" disciplines. An agent of any project the floor opens would
write the refused words on the first model it touches after the framework
changes. The Floor itself mounts the viewer with a timeline toggle and a
running step (`run: {dt}`), and its build snapshot requirement asks for the
`animation` cadence the framework stops publishing.

The contract with the framework's change is its `design.md` section 25
(the `machinome-studio` entry) and its `tasks.md` task 6.3: the API skill
states the one model, a model that reads no time among it, in place of its
running, stepped and clocked sections and of `Time`, with the package's
`CHANGELOG.md`.

## What Changes

- **The API skill states the one model.** One section on how a machine is
  simulated replaces "Running simulations" and "Clocked simulations":
  signals, runs and the `Run`, `rate=` on a default-on driver for a motor,
  `Play`, controls and instructions as named signals on every machine,
  bounds that halt signals, duration zero, `sim.every` and `sim.at`, the
  instant of a test as elapsed seconds, `set_state` as the start, the
  imports of `MachineError` and `MachineSnapshot` from
  `machinome.simulation`. The `Time` paragraphs become "a model reads no
  time". The CLI, build-directory and viewer sections state the one
  document form, version 17, its `machine` block, `snapshot --time` as
  elapsed seconds, and no `--fps`, `--frames` or `?autoplay=`. Each removed
  word is named only where the skill says it is refused and what to write.
- **The craft skill** drops the "running root" and "CLOCKED model"
  disciplines for the one machine, and says where to sample meshing
  geometry without the animation cycle.
- **The Floor runs a machine from the moment it loads.** No Timeline toggle,
  no play and pause controls, no running step passed to the viewer; the
  build snapshot is the one document form with its `machine` block and no
  `animation` cadence. Moving among the workspace areas keeps the mounted
  viewer's camera and machine, as it kept its timeline.
- **The Studio's MCP tool** `machinome_snapshot` describes its `time` as
  elapsed seconds, the meaning `machinome snapshot --time` takes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `functional-model-inspection`: a machine runs from the moment Floor loads
  it, with no timeline; the build snapshot carries the `machine` block and
  no animation cadence (`The build snapshot carries the machine the browser
  runs`).
- `shop-browser-workspace`: area changes keep the viewer's camera and its
  machine, where they kept its timeline.
- `shop-runtime-profile`: the machining skill's meshing rule names no
  animation cycle.

### Removed Capabilities

None.

## Impact

- `machinome/studio/shop-skills/machinome-api/SKILL.md`,
  `machinome/studio/shop-skills/machinome/SKILL.md`,
  `machinome/studio/shop-skills/machinome-simulate/SKILL.md` (one line).
- `machinome/studio/frontend/src/main.tsx`, `machinome-viewer.d.ts`,
  `styles.css`; the built frontend bundle.
- `machinome/studio/mcp_server.py` (one description);
  `machinome/studio/screenshots.py` (the hub preview's instant, design
  "Open Questions").
- Tests: `tests/test_state_color_contract.py` and
  `tests/test_frame_precision_contract.py` (phrases of the skill),
  `tests/test_shop_lifecycle_e2e.py` (its document fixture),
  `tests/fixtures/fake_machinome.py` (the fake bundle's Timeline), and a new
  contract test of the skill.
- `CHANGELOG.md` under "Unreleased"; `workflow/design/README.md` where it
  describes the Timeline toggle as the Floor's.
- Depends on the framework's phases 1 to 4 and on the viewer's companion
  change; carried out as the framework's task 6.3.
- The open change `make-shop-floor-event-driven` is not touched (design,
  "Context").
