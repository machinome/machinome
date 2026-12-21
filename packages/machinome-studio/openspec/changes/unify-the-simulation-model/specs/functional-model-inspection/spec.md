## MODIFIED Requirements

### Requirement: The shop floor presents the complete static viewer experience
The Floor browser SHALL render completed build artifacts with the established
machinome viewer semantics while obtaining only `viewer.json` and referenced
model files through Floor's static artifact route. It SHALL use nested node
groups, complete OpenSCAD expression evaluation, inherited colours, normal
material for uncoloured models, a Z-up fitted camera, and working orbit
rotation and zoom. A machine SHALL run from the moment Floor loads it, as
the viewer runs every machine, and Floor SHALL show no play button,
timeline or play and pause control for it. A capability that machinome adds
to that viewer SHALL reach the shop floor without the shop reproducing it.

#### Scenario: A colourless V8 model is displayed
- **WHEN** the build snapshot has no explicit or inherited colour for a model
- **THEN** Floor renders that mesh with the established viewer's normal-based material rather than a uniform grey material

#### Scenario: A build contains a part a motor moves
- **WHEN** the build snapshot's `machine` block carries a part a `rate=` relation moves, its position reading the machine's clock `time`
- **THEN** Floor shows that part moving from the moment the model loads, with no play button, timeline slider, play and pause controls or Timeline toggle

#### Scenario: The maker is inspecting a model when it refreshes
- **WHEN** the maker has rotated, panned, or zoomed the functional model and a successful rebuild refreshes it
- **THEN** Floor updates only the parts the rebuild republished, leaving the rest of the rendered model and the maker's camera position, orientation, zoom, and orbit target as they were

#### Scenario: machinome improves how models are seen
- **WHEN** the installed machinome changes how it renders a published model
- **THEN** the shop floor shows that change without a corresponding shop change

### Requirement: The build snapshot carries the machine the browser runs
The `machinome build` publication consumed by Floor SHALL be the
framework's one document form, carrying its `machine` block together with
the root viewer tree, so that Floor's viewer runs the machine without a
project runtime. It SHALL carry no animation cadence: no `animation` object
with `fps` and `frames`, and no `$t`.

#### Scenario: Floor opens a model whose part a motor moves
- **WHEN** `machinome build` publishes a model whose part a `rate=` relation moves
- **THEN** `viewer.json` carries the `machine` block the viewer runs that model from, the clock named `time` only in that part's position, and no `animation` object and no `$t`

#### Scenario: Floor opens a model at rest
- **WHEN** `machinome build` publishes a model in which nothing moves until it is signalled
- **THEN** `viewer.json` carries its `machine` block, and Floor shows the model standing at its inputs' defaults

## RENAMED Requirements

- FROM: `### Requirement: The build snapshot carries browser animation metadata`
- TO: `### Requirement: The build snapshot carries the machine the browser runs`
