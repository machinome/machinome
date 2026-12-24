# CLI Specification

## Purpose

The `machinome` command-line interface: command-first grammar, environment
loading, and the commands (`develop`, `test`, `snapshot`, `new`, `export`,
`viewer`). Encodes ADR-024 (command-first grammar and duck-typed command
registry), ADR-021 (snapshot command for agent autonomy), and the process
orchestration retained after ADR-018.

Code: `machinome/cli.py`, `machinome/manager/{develop,test,snapshot,new,
export,viewer}.py`.
## Requirements
### Requirement: Command-first grammar with migration guard

The system SHALL parse `solid <command> <path> [options]` with one argparse
subparser per command, using each command's docstring as help. The command is
the first argument that does not begin with `-`; a later argument that spells
a command, as a contributed command's own verb or positional may, SHALL NOT
select that command. The command names are the registry's together with the
contributed commands' (requirement "An installed package may contribute a
command"). When invoked with the pre-0.4 path-first order (`argv[1]` not a
command name but `argv[2]` one, either read over those names), it SHALL exit
with code 2 and the message "The CLI grammar changed in 0.4: commands come
first. Try: solid {command} {path} [options]". With no subcommand it prints
help.

#### Scenario: Legacy grammar

- **WHEN** a user runs `solid mynode.py develop`
- **THEN** the CLI exits with code 2 and prints the migration hint

#### Scenario: Legacy grammar with a contributed command

- **WHEN** a distribution contributing `movie` is installed and a user runs
  `machinome film.yaml movie`
- **THEN** the CLI exits with code 2 and prints the migration hint

#### Scenario: A later argument spells a framework command

- **WHEN** a distribution contributing `movie` is installed and a user runs
  `machinome movie build film.yaml`
- **THEN** the movie command runs with the verb `build`, no migration hint is
  printed, and the framework's `build` command is not imported

### Requirement: Dotenv loading with environment precedence

The system SHALL read `./.env` from the current directory before every
command, applying `KEY=value` lines via `os.environ.setdefault` — real
environment variables always win. Recognized variables: `MACHINOME_PORT`
(backend, default 8000), `MACHINOME_FRONTEND_PORT` (npm dev server, default
3000), `SOLID_BUILD_DIR` (default `_build`).

#### Scenario: Worktree ports

- **WHEN** a worktree's `.env` sets `MACHINOME_PORT=8003`
- **THEN** `machinome develop` run from that directory serves on port 8003,
  unless the variable was already set in the real environment

### Requirement: Node path resolution

The system SHALL accept an optional `reference` positional for every command
that operates on a node (all except `new`, `viewer`, `models` and `vet`). When the
positional is given, it SHALL be a node reference in any of the four spellings
the loader accepts: a declared model name, `package.module:Class`,
`path/to/file.py`, or `path/to/file.py:Class`. A bare word that equals a name
declared in the project manifest's `[tool.machinome.models]` table SHALL
resolve to that model; a bare word that is not a declared name SHALL be read
as a module qualifier exactly as today, and a reference containing `:`, `/` or
`.` is never a model name.

When the positional is omitted, the command SHALL operate on the project's
default model: the model named by `[tool.machinome] model`, whether that key
holds a reference or, beside a `models` table, a declared name. When the
project declares models and no default, the command SHALL exit nonzero with an
error listing the declared names, and SHALL NOT pick one.

`machinome vet` SHALL take its own optional `reference` positional, which
accepts the same four spellings and resolves a declared name the same way.
It SHALL NOT take `--set`, because vet constructs no node. When that
positional is omitted, vet SHALL vet every model the project declares
rather than the default model, and a project that declares models and no
default SHALL NOT be an error for vet.

The system SHALL NOT rewrite a directory argument to `<dir>/__init__.py`. A
directory is not a node reference and SHALL be reported as an error naming the
accepted spellings.

#### Scenario: No argument uses the project model

- **WHEN** a user runs `machinome build` anywhere inside a project whose manifest
  declares `model = "windmill.windmill:Windmill"`
- **THEN** the command builds that node

#### Scenario: Any node by qualifier

- **WHEN** a user runs a node-scoped command with `windmill.windmill:Sail`
- **THEN** the command operates on `Sail`, not on the project model

#### Scenario: A directory is not a reference

- **WHEN** a user passes a directory to a node-scoped command
- **THEN** the command exits nonzero with an error naming the accepted
  reference spellings

#### Scenario: A command that operates on the installation

- **WHEN** a user runs `machinome viewer` with no further argument
- **THEN** the command runs and does not require or load a node

#### Scenario: A declared name is a reference

- **WHEN** a user runs `machinome build wall_clock_02` in a project whose manifest
  declares `wall_clock_02 = "design.wall_clock_02.clock:WallClock02"`
- **THEN** the command builds `WallClock02` into that model's build directory

#### Scenario: No argument uses the default among declared models

- **WHEN** a user runs `machinome develop` in a project declaring models and
  `model = "wall_clock_01"`
- **THEN** the session opens on `wall_clock_01`

#### Scenario: No argument and no default

- **WHEN** a user runs `machinome build` in a project declaring models and no
  `model` key
- **THEN** the command exits nonzero listing the declared model names and
  builds nothing

#### Scenario: A bare word that is not a declared name

- **WHEN** a user runs `machinome build sail` in a project whose `models` table
  has no `sail` key
- **THEN** the reference is read as the module qualifier `sail`, as before

#### Scenario: Vet with no argument vets every model

- **WHEN** a user runs `machinome vet` in a project declaring models and no
  `model` key
- **THEN** the command vets every declared model and does not fail for the
  missing default

#### Scenario: Vet takes no parameters

- **WHEN** a user runs `machinome vet -h`
- **THEN** the help lists `reference`, `--tests` and `--json`, and no
  `--set`

### Requirement: Develop command

The system SHALL provide `machinome develop [reference]`, orchestrating the
builder and the viewer that serves, by default the web viewer. It SHALL choose
the viewer by `--viewer <name>`, else the project's declared viewer, else
`web`, under the `viewer-seam` capability, and SHALL ask it, through the seam,
to serve the project's build directory. With no viewer flag, and with the
retained explicit `--web` spelling, it SHALL require the `machinome-viewer`
package and fail before starting development processes, naming `pip install
"machinome[viewer]"`, when that package is not installed. `--web` combined
with `--viewer` naming another viewer SHALL be rejected as an argument error.
A chosen viewer that does not serve SHALL be refused by name before any
process starts. The framework SHALL provide no OpenSCAD GUI viewer flag or
fallback.

`--no-web` runs the builder watch loop alone and SHALL NOT resolve a viewer or
bind `MACHINOME_PORT`. The web viewer SHALL serve in the develop process,
in a session the viewer owns; `--web-dev` SHALL be accepted and SHALL change
nothing but a warning that the development page is served directly, with no
separate frontend process; `--debug-builder` runs the builder once in-process
for breakpoints. `--no-web` SHALL be rejected with a clear argument error when
combined with a flag that explicitly requests the browser viewer (`--web`,
`--web-dev`). Each rebuild cycle SHALL respawn the builder and tell every open
page, through the session, that a build was published, without closing its
connection. When it serves through a session it SHALL also tell every open
page, through the session, each time a build replaces the published
document, after the files that document names are in place, so a page reads
the build it is told of rather than the one before it. Ctrl-C stops the
session and exits 0.

#### Scenario: Default develop session

- **WHEN** a user runs `machinome develop` in an installation with
  `machinome-viewer`
- **THEN** the builder and the web viewer start on the project model, and the
  model is viewable at `http://localhost:<MACHINOME_PORT>`

#### Scenario: Default develop session without the viewer

- **WHEN** a user runs `machinome develop` in an installation without
  `machinome-viewer`, whether or not OpenSCAD is installed
- **THEN** the command fails before starting development processes, naming
  `pip install "machinome[viewer]"`, and does not open OpenSCAD

#### Scenario: The web viewer is requested but not installed

- **WHEN** a user runs `machinome develop --web` without `machinome-viewer`
- **THEN** the command fails naming the extra and starts no builder or viewer

#### Scenario: The removed OpenSCAD flag is rejected

- **WHEN** a user runs `machinome develop --openscad`
- **THEN** command-line parsing rejects the unknown option and starts no
  development process

#### Scenario: Headless develop session

- **WHEN** a user runs `machinome develop --no-web` without
  `machinome-viewer`
- **THEN** the builder watch loop runs and rebuilds on source changes, and no
  listener is bound on `MACHINOME_PORT`

#### Scenario: Browser viewer requested and suppressed at once

- **WHEN** a user runs `machinome develop --no-web --web-dev`
- **THEN** the command exits with a clear argument error before starting
  development processes

#### Scenario: The browser viewer runs in its own process

- **WHEN** `machinome develop` serves through the web viewer and a source
  file changes
- **THEN** no viewer program is run, the server runs in the develop process,
  and every open page receives `reload` on its socket after the builder is
  respawned, without the socket being closed

#### Scenario: A viewer that does not serve

- **WHEN** a user runs `machinome develop --viewer openscad`
- **THEN** the command fails naming the `openscad` viewer, serving and `web`,
  and starts no builder

#### Scenario: An open page shows a source edit when it is published

- **WHEN** a maker edits the model's source while its development page is
  open
- **THEN** the page receives `reload` once the rebuilt document is
  published, and shows the edit then rather than at a later edit

#### Scenario: An open page shows an app edit without a model reload

- **WHEN** a maker edits the model's app while its development page is open
- **THEN** the page receives `reload` once the watching builder has
  published the document naming the new app, and no builder is respawned

### Requirement: Build command

The system SHALL provide `machinome build [reference]` as a node-scoped command
using the command-first grammar and shared node reference resolution. On success
it SHALL publish the complete build directory of the resolved model, including
the viewer snapshot and its referenced model artifacts. When the reference
cannot be resolved to a node class, the command SHALL report it on standard
error and exit with the model-not-found status.

`machinome build --all` SHALL build every declared model in declaration order,
each into its own build directory, and SHALL NOT accept a reference beside the
flag. A model whose build fails SHALL NOT stop the walk: the command SHALL go
on to the next model, report each model's outcome on standard error as it
settles, and exit nonzero when any model failed and zero when every model is
current. In a project that declares no models, `--all` SHALL fail with an
error saying so.

#### Scenario: Build command appears in CLI help

- **WHEN** a user runs `machinome -h`
- **THEN** the command list includes `build`

#### Scenario: Build output is available to a viewer host

- **WHEN** a user runs `machinome build` successfully
- **THEN** a framework viewer host can read the completed build directory
  without importing project code

#### Scenario: Unresolvable reference

- **WHEN** a user runs `machinome build windmill.windmill:NoSuchClass`
- **THEN** the command reports the reference on standard error and exits with
  the model-not-found status

#### Scenario: Every declared model is built

- **WHEN** a user runs `machinome build --all` in a project declaring
  `wall_clock_01` and `wall_clock_02`
- **THEN** both models are published, each in its own build directory, and
  the command exits 0

#### Scenario: One model fails, the rest still build

- **WHEN** `machinome build --all` runs and `wall_clock_01` fails to assemble
  while `wall_clock_02` builds
- **THEN** `wall_clock_02` is published, `wall_clock_01`'s directory carries
  its `errors.json`, the report names both outcomes, and the command exits
  nonzero

#### Scenario: A model whose module does not import

- **WHEN** `machinome build --all` runs and `wall_clock_01`'s module raises on
  import while `wall_clock_02` builds
- **THEN** the failure is recorded in `wall_clock_01`'s `errors.json`, the
  walk goes on to publish `wall_clock_02`, and the command exits nonzero

#### Scenario: All in a single-model project

- **WHEN** a user runs `machinome build --all` in a project that declares no
  models
- **THEN** the command exits nonzero saying the project declares no models

### Requirement: Callback mode validation

The `machinome develop` command SHALL accept `--callback URL` in normal browser
mode and in `--no-web` mode, and reject it with `--web-dev` with a clear
argument error. `machinome build` SHALL NOT accept a callback option.

#### Scenario: Callback requested for viewer-development mode

- **WHEN** a user runs `machinome develop --web-dev --callback URL`
- **THEN** the command exits with a clear argument error before starting
  development processes

#### Scenario: Callback for an external viewer host

- **WHEN** a user runs `machinome develop --no-web --callback URL`
- **THEN** the command starts the builder watch loop without a browser viewer and
  POSTs the callback after each complete successful build

### Requirement: Test command

The system SHALL provide `machinome test [reference]` with `--failfast`, the
mutually exclusive engine selectors `--brep` and `--mesh`,
`--volume-epsilon MM3`, `--placement-quantum MM`, and the pair
`--verdict-store` / `--no-verdict-store`. It accepts a node reference in any
accepted spelling, or the path of a companion test file, which resolves to
the node module it exercises. Without a flag, each setting comes from its
environment variable, read through the same `.env` rule as the other
`SOLID_*` settings:

- the engine from `SOLID_TEST_ENGINE` (`SOLID_TEST_KERNEL`, its former
  name, is refused when set);
- a mesh run's epsilon from `SOLID_TEST_VOLUME_EPSILON`;
- the run's placement quantum from `SOLID_TEST_PLACEMENT_QUANTUM`, else the
  framework's default;
- whether the run keeps and consults the project's verdict store from
  `SOLID_TEST_VERDICT_STORE` (`on` or `off`), else on.

Unlike the volume epsilon, the placement quantum and the verdict-store switch
are accepted under both engines. Runner behavior, the resolution order and the
errors are specified in the test-framework capability.

`machinome test --all` SHALL run, as one test run reported once, the tests of every
declared model in declaration order, each model built in its own build
directory. A model that fails reference resolution, load, construction,
initial keyframe binding, render, assembly, or artifact generation SHALL be
reported and counted once as a failure of that declared model. Its tests SHALL
NOT run, and the runner SHALL proceed to the next declared model unless
`--failfast` is given. The final report and exit status SHALL include every
model failure and test result observed before the run completed or stopped.
The command SHALL NOT accept a reference beside the flag and SHALL fail in a
project that declares no models.

#### Scenario: Test file as argument

- **WHEN** a user runs `machinome test windmill/test_gear.py`
- **THEN** the runner resolves and builds the nodes defined in
  `windmill/gear.py` and runs their tests

#### Scenario: One node by qualifier

- **WHEN** a user runs `machinome test windmill.gear:Gear`
- **THEN** the runner builds `Gear` and runs its own test methods and the test
  cases bound to it

#### Scenario: A developer runs the fast engine by flag

- **WHEN** a user runs `machinome test --mesh --volume-epsilon 0.5`
- **THEN** the runner compares every pair on meshes with that epsilon and
  labels the run as a mesh-engine run

#### Scenario: Both selectors together are refused

- **WHEN** a user runs `machinome test --brep --mesh`
- **THEN** argument parsing fails naming the two flags as mutually exclusive

#### Scenario: The former selectors are not accepted

- **WHEN** a user runs `machinome test --faceted` or `machinome test
  --exact`, or `machinome test` with `SOLID_TEST_ENGINE=faceted` or
  `SOLID_TEST_ENGINE=exact`, or `machinome test` with the former variable
  `SOLID_TEST_KERNEL` set to any non-empty value
- **THEN** argument parsing fails naming the unrecognised flag, or the run
  exits with status 1 before any node is built, with an error naming
  `SOLID_TEST_ENGINE`, `'brep'`, `'mesh'` and, for a former value, the
  value given

#### Scenario: A developer sets the placement quantum

- **WHEN** a user runs `machinome test --placement-quantum 0`
- **THEN** the run's verdict memo keys on the exact bytes of the relative
  placement, under whichever engine the run selected

#### Scenario: A developer runs without the verdict store

- **WHEN** a user runs `machinome test --no-verdict-store`
- **THEN** every comparison the run asks is computed rather than served from
  the project's verdict store, nothing is written to it, and the summary line
  says the store is off

#### Scenario: Every declared model is tested

- **WHEN** a user runs `machinome test --all` in a project declaring two models,
  each with companion tests
- **THEN** one run executes both models' tests, the summary counts all of
  them, and the exit status is nonzero iff any test failed

#### Scenario: A model build failure is aggregated

- **WHEN** the first declared model fails during construction, render,
  assembly, or artifact generation and a later declared model can build
- **AND** the user runs `machinome test --all` without `--failfast`
- **THEN** the first model is named and counted once as failed
- **AND** the later model's tests run
- **AND** one final report covers both models and the command exits nonzero

#### Scenario: A model build failure honors failfast

- **WHEN** the first declared model fails to build and a later declared model
  can build
- **AND** the user runs `machinome test --all --failfast`
- **THEN** the first model is named and counted once as failed
- **AND** the later model does not build or run tests
- **AND** one final report covers the failure and the command exits nonzero

### Requirement: Snapshot command

The system SHALL provide `machinome snapshot [reference]` rendering a PNG, with
options: `-o/--output` (defaulting to a file name derived from the resolved
node), `--time` (0.0–1.0, validated, default
0.0, applied via `set_keyframe`), `--camera` (gimbal or vector spec),
`--autocenter`, `--viewall`, `--imgsize` (default `1920x1080`, validated),
`--projection` (`ortho`|`perspective`), `--colorscheme` (the 11 OpenSCAD
schemes, default Cornfield), mutually exclusive `--render`/`--preview`,
`--view` (comma-separated of axes, crosshairs, edges, scales, wireframe),
`--viewer <name>` (`openscad` or `web`; default the project's declared viewer,
else `openscad`), and `--drive NAME=VALUE` (repeatable). The snapshot command
SHALL name no viewer technology itself and SHALL read no table of node types:
it SHALL reach the chosen viewer through the seam `machinome.viewer`, asking it
to present the posed root inside the build lock, to capture it after, and to
withdraw what it presented, under the `viewer-seam` capability. The former
option `--renderer` SHALL be refused, with exit status 2 and the line `Error:
machinome snapshot --renderer is --viewer since Machinome 0.9: write --viewer
<the value given>`, before anything is loaded or written.

`--drive` SHALL bind a DECLARED DRIVER by its qualified id, to a value parsed
as a number and checked by the declaration exactly as `set_state` checks it,
after the node is loaded and before it is keyframed and assembled, under
either viewer. It is distinct from `--set`, which reaches the root's
declared parameters; a driver is not a parameter and a parameter is not a
driver. A name that is not a declared driver of the tree SHALL fail listing
the drivers the tree publishes, and nothing SHALL be rendered.

A `--drive` naming a JOINT COORDINATE of a running root SHALL be REFUSED by
name, saying that a coordinate's value is what the run makes of it and
naming the drivers that can be set instead. The refusal states a fact rather
than a preference: with no run to own it, the enumeration that binding runs
immediately recomputes that coordinate from the drivers, so the value would
be silently discarded.

Under a running root the image is therefore the untimed REST POSE at the
requested driver values, the state a simulation itself starts from, and
admissible by construction. A state carrying HISTORY is not posed from the
command line: only a run knows which banks are reachable.

The default viewer SHALL remain `openscad`, unless the project declares
another, regardless of whether the project's model has B-rep geometry,
regardless of whether the binary is installed, and regardless of whether the
viewer package is installed. Choosing a viewer by availability, or by the
project's backends, would change the appearance of snapshots taken of
existing projects; the viewer is selected explicitly and never substituted,
as the web-snapshot capability requires.

With `--viewer openscad` the image is produced by the OpenSCAD CLI; without a
`DISPLAY` it SHALL wrap the render under `xvfb-run -a`, and error clearly if
xvfb is also unavailable. When the chosen viewer cannot be imported (the
`openscad` extra's SolidPython is absent, the OpenSCAD node package or the
OpenSCAD viewer is not installed, or the web viewer is not installed) the
command SHALL fail at its start, before loading the node, with one line
`Error: machinome snapshot --viewer <name> needs the <extra> extra: <the
refusal>; or use --viewer <the other viewer>`, exit 1, and write nothing. A
name no viewer answers, a viewer that does not capture and a viewer of another
contract SHALL each fail with one `Error:` line naming it, exit 1. When the
OpenSCAD binary itself is unavailable the command SHALL fail naming it and
naming `--viewer web` as the alternative, and SHALL write no image.

Under the OpenSCAD viewer, `--preview` SHALL draw the image with OpenSCAD's
ThrownTogether previewer, and a snapshot taken with `--preview` SHALL write its
image as one taken without it does. The option SHALL reach the OpenSCAD CLI in
the form that binary accepts for that previewer, and SHALL never leave the
binary reading the model's `.scad` path as the option's own value.

The OpenSCAD viewer alone SHALL compose the root's presentation for the
image (its `present` calls `assemble()` inside the build lock); the web viewer
SHALL prepare the tree and build its STLs without composing one.

With `--viewer web` the image is produced by the web viewer's capture, in the
command's process, on a staging directory the viewer prepares, with a
transparent background, as specified in the web-snapshot capability, and no X
display is required. Each viewer declares the options it honours beyond
`-o/--output`, `--time`, `--imgsize` and `--camera`: supplying an option the
chosen viewer does not honour SHALL fail with one error naming every such
option rather than ignoring it, so `--projection`, `--colorscheme`, `--view`,
`--render` and `--preview` with `--viewer web` fail naming them. Options with
viewer-independent meaning (`-o/--output`, `--time`, `--imgsize`, `--camera`)
SHALL behave equivalently under either viewer, and `--autocenter` and
`--viewall` describe what the web viewer does by default. When the viewer
package is not installed, `--viewer web` SHALL fail naming `pip install
"machinome[viewer]"` and write no image.

Node preparation, with the viewer's `present`, SHALL hold the project build
lock, and SHALL release it before the capture begins, so a snapshot never
blocks a rebuild while an image is being produced.

#### Scenario: A driver posed for a still

- **WHEN** an agent runs `machinome snapshot --drive units_entry=3` on a project
  declaring that driver
- **THEN** the image shows the machine posed at that driver value, and the
  drivers left unnamed stand at their declared defaults

#### Scenario: A coordinate is not a driver

- **WHEN** an agent runs `machinome snapshot --drive units.drum.turn=108` on a
  running root
- **THEN** the command fails naming that id as a joint coordinate the run
  owns, lists the declared drivers, and writes no image

#### Scenario: A name that is neither

- **WHEN** `--drive crnak=3` names no declared driver
- **THEN** the command fails listing the drivers the tree publishes, and
  writes no image

#### Scenario: Headless snapshot

- **WHEN** an agent runs `machinome snapshot --time 0.5 -o pose.png` on a
  machine with no X display but xvfb installed
- **THEN** a PNG of the project model at `$t = 0.5` is written to `pose.png`

#### Scenario: A ThrownTogether preview

- **WHEN** an agent runs `machinome snapshot --preview -o quick.png` with the
  OpenSCAD viewer
- **THEN** OpenSCAD draws the model with its ThrownTogether previewer and the
  PNG is written to `quick.png`, as it is for the same command without
  `--preview`

#### Scenario: Snapshotting a sub-assembly

- **WHEN** an agent runs `machinome snapshot windmill.windmill:Sail` with no `-o`
- **THEN** the image is written to a file derived from the resolved node, not
  to a fixed default name

#### Scenario: A snapshot does not block a rebuild

- **WHEN** a snapshot has finished preparing its node and is rendering the image
- **THEN** another process can acquire the project build lock and rebuild the
  same project

#### Scenario: Transparent snapshot for a host

- **WHEN** an agent runs `machinome snapshot --viewer web -o card.png` with the
  viewer installed
- **THEN** a PNG of the assembly with a transparent background is written to
  `card.png`

#### Scenario: An OpenSCAD-only option with the web renderer

- **WHEN** an agent runs `machinome snapshot --viewer web --colorscheme
  Metallic`
- **THEN** the command fails, reporting that `--colorscheme` is not supported
  by the web viewer, and writes no image

#### Scenario: The OpenSCAD extra is missing

- **WHEN** an agent runs `machinome snapshot` without choosing a viewer in an
  installation where `solid2` cannot be found
- **THEN** the command fails before loading the node with the line naming
  `machinome snapshot --viewer openscad`, the `openscad` extra,
  `pip install "machinome[openscad]"` and `--viewer web`, exits 1, and writes
  no image and no `.scad`

#### Scenario: The OpenSCAD binary is missing

- **WHEN** an agent runs `machinome snapshot` on an all-B-rep project on a
  machine with no `openscad` on the PATH
- **THEN** the command fails naming the missing binary and `--viewer web`,
  and writes no image

#### Scenario: The default does not follow the project's backends

- **WHEN** a snapshot is taken of an all-B-rep project that declares no
  viewer, without choosing one, on a machine where OpenSCAD and the
  `openscad` extra are installed
- **THEN** the OpenSCAD viewer produces the image, as it does for any other
  project

#### Scenario: The default does not follow the viewer's presence

- **WHEN** a snapshot is taken without choosing a viewer in an installation
  with `machinome-viewer`, of a project that declares none
- **THEN** the OpenSCAD viewer produces the image

#### Scenario: The web renderer without the viewer

- **WHEN** an agent runs `machinome snapshot --viewer web` in an installation
  without `machinome-viewer`
- **THEN** the command fails naming the extra, and writes no image

#### Scenario: The OpenSCAD node package is missing

- **WHEN** an agent runs `machinome snapshot` without choosing a viewer in an
  installation where the OpenSCAD viewer is installed and no installed
  distribution ships `machinome.node.openscad`
- **THEN** the command fails before loading the node with the line `Error:
  machinome snapshot --viewer openscad needs the openscad extra: the
  openscad node type (OpenScadNode) needs machinome.node.openscad, which is
  not installed; install it with 'pip install "machinome[openscad]"'; or use
  --viewer web`, exits 1, and writes no image and no `.scad`

#### Scenario: The table's renderer is the OpenSCAD node package's

- **WHEN** the OpenSCAD viewer is resolved in an installation with
  `machinome-viewer-openscad`
- **THEN** it is the module `machinome.viewer.openscad` of that distribution,
  and the table of supported node types names no viewer

#### Scenario: The former option is refused

- **WHEN** an agent runs `machinome snapshot --renderer web -o card.png`
- **THEN** the command exits 2 with the line `Error: machinome snapshot
  --renderer is --viewer since Machinome 0.9: write --viewer web`, loads no
  node and writes no image

#### Scenario: The project's viewer takes the image

- **WHEN** a project declares `viewer = "web"` under `[tool.machinome]` and an
  agent runs `machinome snapshot -o card.png`
- **THEN** the web viewer writes the image `--viewer web` writes

### Requirement: Snapshot time under a declared time base

`machinome snapshot --time` SHALL keep its meaning as a 0.0–1.0 position on the
animation timeline under either renderer. When the snapshotted root declares
a time base, the command SHALL keyframe the node at `time * loop` seconds
before rendering, so the image shows the same instant the viewer shows at
that slider position; when the root declares none it SHALL keyframe the
fraction as before. Validation of the option does not change.

When the snapshotted root declares `time = Time.running()` there is no
timeline to be a position on: elapsed simulation seconds never wrap and the
document publishes no loop. A non-zero `--time` on such a root SHALL be
REFUSED by name, saying that a running root has no timeline and naming
`--drive` as the way to pose it; `--time 0.0`, the default, SHALL be
accepted and SHALL keyframe zero, which is the instant the rest pose is
defined at.

#### Scenario: A fraction lands on the declared instant

- **WHEN** `machinome snapshot --time 0.5` runs on a project whose root declares
  `time = Time(loop=43200)`
- **THEN** the node is keyframed at 21600 seconds and the image shows the
  machine half a loop in

#### Scenario: An undeclared root is keyframed at the fraction

- **WHEN** `machinome snapshot --time 0.5` runs on a project whose root declares
  no time base
- **THEN** the node is keyframed at `0.5`, exactly as before

#### Scenario: A running root has no timeline

- **WHEN** `machinome snapshot --time 0.5` runs on a project whose root declares
  `time = Time.running()`
- **THEN** the command fails saying a running root has no timeline, naming
  `--drive`, and writes no image

#### Scenario: The default time is accepted on a running root

- **WHEN** `machinome snapshot` runs on a running root with no `--time`
- **THEN** the node is keyframed at zero and the image shows the rest pose

### Requirement: New command

The system SHALL provide `machinome new <name>` scaffolding a project offline from
templates packaged in the wheel. It SHALL normalize the input basename to an
ASCII Python package identifier `<package>` by replacing non-alphanumeric or
underscore characters with underscores, removing boundary underscores, and
using `project` when nothing remains. If that sanitized name starts with a
digit or is a Python keyword, the command SHALL prefix it with `project_`.
After deriving `<ClassName>` from that final package identifier, it SHALL
create:

- `<package>/pyproject.toml`, declaring
  `model = "<package>.<package>:<ClassName>"`;
- `<package>/<package>/__init__.py`;
- `<package>/<package>/<package>.py`, defining the model node: a
  `Solid2Node` from the `solid2` template when `machinome.node.solid2` imports,
  otherwise a `CadQueryNode` from the `cadquery` template when
  `machinome.node.cadquery` imports;
- `<package>/<package>/test_<package>.py`, defining a companion `TestCase`
  whose generated `test_solid_integrity` calls
  `assertNoDisconnectedSolids(self.node)` and whose generated
  `test_assembly_integrity` calls `assertNoSolidInterference(self.node)`; and
- `<package>/.gitignore`.

The node module and companion test filenames SHALL use the same normalized
package name, so the existing companion-file mapping discovers the tests
without a new loader convention. The generated tests SHALL be ordinary project
source: visible, editable, and deletable, with no registration or automatic
execution outside `machinome test`. The assembly test SHALL use the runner's
default testing instant and SHALL remain valid when the generated model is a
single rigid node.

When neither node type imports, the command SHALL write nothing and fail with
`Error: machinome new scaffolds its first part with SolidPython or CadQuery,
and neither is installed; install one with 'pip install "machinome[solid2]"' or
'pip install "machinome[cadquery]"'`, exit 1. It SHALL reach the two node types
through the table of supported node types, and the template it copies SHALL be
the only module of the framework, outside the OpenSCAD node family, that
imports SolidPython.

The command SHALL refuse to overwrite an existing target directory (exit 1)
and SHALL print next steps for entering the generated directory and running
`machinome develop`. It SHALL NOT predict a viewer kind or endpoint; the develop
command owns viewer selection, configured ports, and dependency diagnostics.

#### Scenario: Fresh project includes both declared integrity tests

- **WHEN** a user runs `machinome new my-project` in an empty directory
- **THEN** `my_project/my_project/my_project.py`,
  `my_project/my_project/test_my_project.py`, `my_project/pyproject.toml`, and
  `my_project/.gitignore` are created with no network access
- **AND** the companion test explicitly calls
  `assertNoDisconnectedSolids(self.node)` and
  `assertNoSolidInterference(self.node)` in separate named tests

#### Scenario: The scaffolded tests are discovered normally

- **WHEN** the user enters a freshly scaffolded project and runs `machinome test`
- **THEN** the existing companion-test loader discovers `test_<package>.py`
  and the summary counts exactly the two generated integrity tests
- **AND** both pass for the generated single-rigid-node model

#### Scenario: Non-test commands do not execute the scaffolded tests

- **WHEN** a freshly scaffolded project is run with `machinome build`,
  `machinome develop`, or `machinome snapshot`
- **THEN** the generated tests are not discovered or executed

#### Scenario: The template follows the installed extras

- **WHEN** `machinome new my-project` runs where `solid2` cannot be found and
  CadQuery is installed, and again where neither is installed
- **THEN** the first writes a `CadQueryNode` model whose generated source
  compiles, builds and passes its two tests with the mesh engine installed, and
  the second writes nothing and fails naming both extras

#### Scenario: Existing target is preserved

- **WHEN** the normalized target directory already exists
- **THEN** `machinome new` exits 1 without overwriting it

#### Scenario: Digit-leading project is made identifier-safe

- **WHEN** a user runs `machinome new 3d-printer`
- **THEN** the command creates `project_3d_printer` with package
  `project_3d_printer`, class `Project3dPrinter`, and a matching manifest
- **AND** its generated source compiles, builds, and tests without edits

#### Scenario: Python-keyword project is made identifier-safe

- **WHEN** a user runs `machinome new class`
- **THEN** the command creates `project_class` with package `project_class`,
  class `ProjectClass`, and a matching manifest
- **AND** its generated source compiles, builds, and tests without edits

#### Scenario: Next steps defer viewer details to develop

- **WHEN** `machinome new my-project` succeeds in any viewer installation or port
  configuration
- **THEN** its next steps name the generated directory and `machinome develop`
- **AND** they do not claim a browser URL or viewer kind

### Requirement: Export command

The system SHALL provide `machinome export [reference]` with `-o/--output` (default
`export`), `--fps` (default 30), `--frames` (default 360), `--viewer <name>`
(the viewer whose files the export embeds; default the project's declared
viewer, else `web`), `--no-widget` and `--layer <key>` (the key of one layer
the model declares, as written in `Layer(key, label=...)`; the export then
holds only the parts on that layer, under the export capability). With the
widget, the chosen viewer SHALL be asked through the seam for the files it
embeds, and a viewer that does not embed SHALL be refused by name;
`--no-widget` SHALL resolve no viewer. A node that fails to load reports to
stderr and exits 1. A key the export refuses SHALL be reported to stderr as
the export's sentence, and the command SHALL exit 1 having written nothing.
Artifact contents are specified in the export capability.

#### Scenario: Default export

- **WHEN** a user runs `machinome export -o docs/_exports/windmill`
- **THEN** the output directory contains `manifest.json`, `models/`, and the
  embeddable widget files

#### Scenario: A viewer that does not embed

- **WHEN** a user runs `machinome export --viewer openscad`
- **THEN** the command fails naming the `openscad` viewer, embedding and
  `web`, and writes no output directory

#### Scenario: One layer of a model

- **WHEN** a user runs `machinome export pobeda_car --layer braking`
- **THEN** the output directory holds the export of the parts on the layer
  `braking`, with the widget and the model's app

#### Scenario: A key the model does not declare

- **WHEN** a user runs `machinome export --layer brakez` on a model that
  declares no such layer
- **THEN** the command writes `Error:` followed by the sentence naming
  `brakez` and the keys the model declares, exits 1, and writes no output
  directory

### Requirement: Viewer command

The system SHALL provide `machinome viewer`, a command that takes no node path.
With no verb it SHALL print one JSON object on standard output with the
absolute path of the installed web viewer's bundle, the absolute path of its
standalone export page, its integer API version, the document versions it reads
and the viewer package version, the report the web viewer gives through the
seam, and SHALL take no option. When the viewer package is not installed it
SHALL print nothing on standard output, name `pip install "machinome[viewer]"`
on standard error, and exit 1.

The command SHALL take the viewer's verbs, each dispatching through the seam
`machinome.viewer` to the viewer named by its `--viewer <name>` option, the web
viewer when none is named, and reading no project manifest, under the
`viewer-seam` capability:

- `machinome viewer describe` SHALL print the chosen viewer's report, for the
  web viewer the same bytes `machinome viewer` prints;
- `machinome viewer serve --build-dir DIR [--port N]` SHALL ask the chosen
  viewer to serve the published build directory `DIR`, on `N`, else
  `MACHINOME_PORT`, else 8000, SHALL print the line `Serving at
  http://0.0.0.0:PORT (Ctrl+C to stop)` on standard output once the server
  listens, and SHALL run until interrupted: an interrupt
  from the terminal stops the session and exits 0, and a termination signal
  stops it and ends the process by that signal; a server that cannot listen
  SHALL be one `Error:` line on standard error and exit 1; without
  `--build-dir` the command SHALL exit 2;
- `machinome viewer capture STAGING -o PNG [--imgsize WxH] [--time T] [--view
  EX,EY,EZ,TX,TY,TZ] [--up X,Y,Z] [--fov DEGREES]` SHALL ask the chosen viewer
  to photograph the published document staged in the directory `STAGING` into
  a PNG with a transparent background, the image size defaulting to
  `1920x1080` and the time to 0; the eye and target, the up direction and the
  field of view SHALL reach the viewer as given, each one not given being left
  to the viewer; a time outside [0, 1] SHALL exit 2 before the viewer is asked,
  and a capture the viewer cannot make SHALL be one `Error:` line, exit 1, and
  no image; the staging directory SHALL be left in place.

A verb SHALL be refused by name when the chosen viewer cannot perform it:
`describe` needs a viewer that embeds, `serve` one that serves, and `capture`
one that captures and reads published documents. The refusal SHALL name the
verb, what it needs, the viewer and the viewers that can, print nothing on
standard output, and exit 1; no viewer SHALL be used in place of the one
chosen. A name no viewer answers, an absent viewer and a viewer of another
contract SHALL be refused as the seam refuses them, exit 1.

#### Scenario: Viewer command appears in CLI help

- **WHEN** a user runs `machinome -h`
- **THEN** the command list includes `viewer`

#### Scenario: A consumer reads the installed viewer

- **WHEN** a program runs `machinome viewer` against an installation with
  `machinome-viewer`
- **THEN** it parses one JSON object carrying the bundle path, export page,
  API version and package version, and the command exits 0

#### Scenario: No bundle installed

- **WHEN** a user runs `machinome viewer` in an installation without
  `machinome-viewer`
- **THEN** the command exits 1 and standard error names the extra

#### Scenario: The report is the one the viewer's own command prints

- **WHEN** `machinome viewer`, `machinome viewer describe` and `python -m
  machinome.viewer.web describe` run in one installation
- **THEN** their standard outputs are identical

#### Scenario: The verbs are listed

- **WHEN** a user runs `machinome viewer -h`
- **THEN** the help lists `describe`, `serve` and `capture`, the command exits
  0, and no viewer is imported

#### Scenario: A staged document is photographed

- **WHEN** a user runs `machinome viewer capture STAGING -o still.png
  --view=-80,60,40,0,0,0` on a directory holding a published document and its
  models
- **THEN** the web viewer writes `still.png` from that eye towards that
  target, with its own up direction and field of view, the image the web
  viewer's capture writes for those options, and `STAGING` still exists

#### Scenario: A time outside the cycle

- **WHEN** a user runs `machinome viewer capture STAGING -o still.png --time 2`
- **THEN** the command exits 2 with the line `Error: --time must be between 0.0
  and 1.0, got 2.0` and writes no image

#### Scenario: A verb the viewer cannot perform

- **WHEN** a user runs `machinome viewer serve --viewer openscad --build-dir
  _build`
- **THEN** the command exits 1 naming `machinome viewer serve`, serving, the
  `openscad` viewer and `web`, prints nothing on standard output, and listens
  on no port

#### Scenario: A viewer that reads no document is not asked to photograph one

- **WHEN** a user runs `machinome viewer capture --viewer openscad STAGING -o
  still.png`
- **THEN** the command exits 1 naming `machinome viewer capture`, a published
  document, the `openscad` viewer and `web`, and writes no image

#### Scenario: Serving until interrupted

- **WHEN** a user runs `machinome viewer serve --build-dir _build --port 8791`
  and interrupts it from the terminal once its page has been served
- **THEN** the page, `/_viewer` and `/build/viewer.json` were answered on that
  port, the reload socket greeted with `reload`, standard output held the line
  `Serving at http://0.0.0.0:8791 (Ctrl+C to stop)`, and the command exits 0
  with nothing left listening

#### Scenario: The port is taken

- **WHEN** a user runs `machinome viewer serve --build-dir _build --port 8791`
  while another program listens on that port
- **THEN** the command exits 1 with an `Error:` line, and does not wait

#### Scenario: The verbs read no project

- **WHEN** a user runs `machinome viewer describe` inside a project whose
  manifest declares `viewer = "openscad"` under `[tool.machinome]`
- **THEN** the web viewer's report is printed and the command exits 0

### Requirement: Root parameter overrides

Every command that loads a node SHALL accept `--set name=value`, repeatable,
applied to the root node's declared parameters under the `declarative-nodes`
capability. A value SHALL be parsed by the parameter's declared kind — a
float for `Length`, `Angle`, `Ratio` and `Scalar`, an integer for `Count`,
`true` or `false` for `Flag` — and checked by the declared constraints
exactly as a Python caller's value would be. A name that is not a declared
parameter of the root, or names a derived parameter, SHALL fail listing the
root's settable parameters; a root that declares no parameters SHALL refuse
the flag naming the root. The develop command SHALL apply the same overrides
to every rebuild of its watch loop.

#### Scenario: A build at another bore

- **WHEN** `machinome build engine.py --set bore=32.0` runs on a root declaring
  `bore = Length(30.0)`
- **THEN** the build realizes the root with `bore` at `32.0`, every
  dependent child follows, and the published artifacts are those of that
  parameter set

#### Scenario: A value the declaration refuses

- **WHEN** `--set count=1` names a `Count(8, min=2)`, or `--set
  guard_installed=maybe` names a `Flag`
- **THEN** the command fails naming the parameter and the violated
  constraint or the expected form, and nothing is built

#### Scenario: An unknown name

- **WHEN** `--set boar=32.0` names no declared parameter of the root
- **THEN** the command fails listing the root's settable parameters

#### Scenario: A node without a default is loaded directly

- **WHEN** `machinome develop piston.py` loads a leaf declaring
  `diameter = Length()` without `--set diameter=...`
- **THEN** the command fails naming the class and the parameter, and
  `machinome develop piston.py --set diameter=29.4` loads it

#### Scenario: Overrides survive a reload

- **WHEN** a develop session started with `--set bore=32.0` rebuilds after
  a source edit
- **THEN** the rebuilt root is realized with `bore` at `32.0`

### Requirement: Models command

The system SHALL provide `machinome models`, a command that takes no node reference
and lists the project's models without importing project code. For each model
it SHALL report the name (absent for a project that declares no models), the
reference, whether it is the default, the build directory, and a state judged
from that directory alone: `failed` when it holds an `errors.json`, `published`
when it holds a `viewer.json` and no `errors.json`, and `unbuilt` otherwise.
Models SHALL be listed in declaration order.

Without a flag the command SHALL print one line per model on standard output.
With `--json` it SHALL print exactly one JSON object holding the project root,
the build root, the default model's name or `null`, and the list of models
with the fields above, so a host can read a project's models the way it reads
`machinome viewer`. A malformed manifest SHALL be reported on standard error with
exit status 1 and no standard output.

#### Scenario: Models command appears in CLI help

- **WHEN** a user runs `machinome -h`
- **THEN** the command list includes `models`

#### Scenario: A multi-model project is listed

- **WHEN** a user runs `machinome models` in a project declaring `wall_clock_01`
  (the default, built) and `wall_clock_02` (never built)
- **THEN** the output lists `wall_clock_01` as default and `published` and
  `wall_clock_02` as `unbuilt`, in that order

#### Scenario: A host reads the models

- **WHEN** a program runs `machinome models --json` in a project declaring models
- **THEN** it parses one JSON object whose `models` array carries each model's
  `name`, `reference`, `default`, `build_dir` and `state`, and the command
  exits 0 without having imported the project's modules

#### Scenario: A single-model project is listed

- **WHEN** a user runs `machinome models --json` in a project declaring only
  `model = "windmill.windmill:Windmill"`
- **THEN** the object's `models` array holds one entry with `name` null, that
  reference, `default` true and the build root as its `build_dir`

#### Scenario: A model that failed to build

- **WHEN** a declared model's build directory holds an `errors.json`
- **THEN** `machinome models` reports that model's state as `failed`

### Requirement: Import-step command

The system SHALL provide `machinome import-step FILE [--into PACKAGE_DIR]
[--model NAME]`, a one-shot scaffold that reads a STEP document's assembly
structure and writes project-owned source the pilot then edits. It SHALL
take no node reference and SHALL NOT load a node.

`--into` names the package directory the source is written into and SHALL
default to the current directory; the command SHALL create it when it does
not exist and SHALL write an `__init__.py` into it when it holds none, so
the generated modules are importable as a package. `--model` names the
model and SHALL default to a name derived from the document's root product,
or from the STEP file's stem when that product is unnamed.

The command SHALL write exactly two files into that directory, `parts.py`
and `assembly.py`, whose content is specified in the step-assembly
capability.

The command SHALL never overwrite. When either file already exists it SHALL
write nothing, report which file stopped it, and exit 1, so a pilot's edits
to generated source can never be lost.

The command SHALL write nothing when the reader reports any placement of
the document improper. It SHALL name each improper occurrence with its
determinant and scale factor and exit 1, because the framework's rest
operations cannot express that placement.

The command SHALL NOT modify `pyproject.toml`. It SHALL print the manifest
lines that declare the generated model, for the pilot to add, together with
the next steps for building it.

The command needs the STEP reader, `machinome.node.step`, which the `step`
extra installs, in the distribution `machinome-node-step`. When that module
refuses because its kernel cannot be found, or because no installed
distribution ships it, the CLI SHALL answer `import-step` before the command parses its arguments or
runs: it SHALL print one line on standard error naming `import-step`, the
`step` extra and the install line `pip install "machinome[step]"`, write
nothing, and exit 1, rather than fail with an import traceback or report an
unknown command. A STEP reader whose kernel is found but fails to import SHALL
report its own import error.

A `FILE` that does not exist, or that the STEP reader cannot read or
transfer, SHALL be reported on standard error with exit status 1 and no
file written.

When the `--into` directory lies in a project, meaning a `pyproject.toml`
with `[tool.machinome]` is found above it, the command SHALL refuse a
document whose real path is not under that project's real root, because
the adapters refuse a declared source outside its project and the
scaffold could not construct. It SHALL refuse before creating or writing
anything, naming the document, the project root and the remedy (copy the
document under the project root), and exit 1. When the `--into`
directory lies in no project, the document's location SHALL NOT be
judged.

#### Scenario: The command appears in CLI help

- **WHEN** a user runs `machinome -h`
- **THEN** the command list includes `import-step` with its docstring help

#### Scenario: A vendor assembly is scaffolded

- **WHEN** a user runs `machinome import-step vendor/actuator.stp --into
  actuator --model actuator` in an empty project
- **THEN** `actuator/parts.py` and `actuator/assembly.py` are written, one
  leaf class per part of the document and one assembly class per assembly
  product, and the command prints the manifest lines declaring the model
  and exits 0

#### Scenario: Generated source is never overwritten

- **WHEN** the command is run a second time into a directory that already
  holds `parts.py`
- **THEN** neither file is written, the message names `parts.py`, and the
  command exits 1

#### Scenario: An improper placement stops the scaffold

- **WHEN** the document places a product through a mirrored or scaled
  transform
- **THEN** no file is written, the message names that occurrence with its
  determinant and scale factor, and the command exits 1

#### Scenario: The manifest is printed, not edited

- **WHEN** the command completes in a project holding a `pyproject.toml`
- **THEN** the file is unchanged on disk and the lines that would declare
  the generated model are printed for the user to add

#### Scenario: The kernel is missing

- **WHEN** `machinome import-step vendor/actuator.step --into sim` is run in
  an installation without the `step` extra's kernel
- **THEN** standard error names `import-step` and `pip install
  "machinome[step]"`, nothing is created or written, no traceback is printed,
  and the command exits 1

#### Scenario: The STEP package is missing

- **WHEN** `machinome import-step vendor/actuator.step --into sim` is run in
  an installation without `machinome-node-step`
- **THEN** standard error names `import-step`, `machinome.node.step` and
  `pip install "machinome[step]"`, nothing is created or written, no
  traceback is printed, and the command exits 1

#### Scenario: Help for the command is answered the same way

- **WHEN** `machinome import-step -h` is run in an installation without the
  `step` extra's kernel
- **THEN** the same refusal is printed and the command exits 1

#### Scenario: An unreadable file is reported

- **WHEN** `FILE` does not exist or is not a STEP document the reader can
  transfer
- **THEN** the failure is reported on standard error, nothing is written,
  and the command exits 1

#### Scenario: A document outside the project is refused

- **WHEN** a user runs `machinome import-step /elsewhere/actuator.step
  --into sim` in a directory whose `pyproject.toml` declares
  `[tool.machinome]`
- **THEN** nothing is created or written, the message names the document,
  the project root and the remedy of copying the document under the
  root, and the command exits 1

#### Scenario: A document inside the project scaffolds

- **WHEN** a user runs `machinome import-step vendor/actuator.step --into
  sim` in that project, with the document under its root
- **THEN** `sim/parts.py` and `sim/assembly.py` are written and the
  command exits 0

### Requirement: A snapshot never silently drops geometry OpenSCAD could not open

`machinome snapshot --viewer openscad` SHALL fail when OpenSCAD reports that it
could not open a file the design imports: the command SHALL exit non-zero
with an error naming the file OpenSCAD could not open and the `.scad` it was
rendering, and SHALL write no image. OpenSCAD reports such a file as a
warning and exits zero, so a command that only consults the exit status
reports success over a picture that is missing a part: the failure the
maker needs to see is the missing geometry, not the process status.

Every other warning, error or deprecation OpenSCAD reports on either stream
SHALL reach the operator's log, on the channel `viewer.openscad`, at a level a
normal run shows, rather than only the debug stream, so a warning the
framework does not classify is still visible to whoever is looking at the
image. OpenSCAD's progress output stays on the debug stream, as today.

This SHALL NOT change `--viewer web`, which renders from the published
document and opens no `.scad`.

#### Scenario: An unopenable import stops the image

- **WHEN** `machinome snapshot` renders a `.scad` whose `import()` names a file
  OpenSCAD cannot open
- **THEN** the command exits non-zero naming that file and the `.scad`, and
  no image file is written

#### Scenario: A clean render still succeeds

- **WHEN** `machinome snapshot` renders a design whose imports all resolve
- **THEN** the image is written and the command reports success, exactly as
  before

#### Scenario: Other OpenSCAD output is visible

- **WHEN** OpenSCAD reports a warning that is not an unopenable import
- **THEN** the run logs what OpenSCAD said and the image is still written

### Requirement: The command surface uses the framework identity

Every framework command SHALL be invoked through `machinome`. Command-first
grammar and the existing command set SHALL otherwise remain unchanged. Help,
errors, subprocess launches, templates and tests SHALL name `machinome`, and
worktree-specific runtime configuration SHALL use `MACHINOME_*` variables.

#### Scenario: A user asks for command help

- **WHEN** the user runs `machinome --help`
- **THEN** the existing framework commands are listed under the Machinome
  executable name

#### Scenario: A manager starts a child build

- **WHEN** a command delegates a build or test to a fresh interpreter
- **THEN** the child runs the Machinome module/command and receives the
  `MACHINOME_*` environment

### Requirement: Vet command

The system SHALL provide `machinome vet [reference] [--tests] [--json]`,
registered in the command registry after `import-step`, with the help text
taken from its docstring. Its behaviour is specified by the `vet`
capability. A directory given as its reference SHALL be refused naming the
accepted spellings, as it is for the node-scoped commands, but with exit
status 2 and nothing on standard output.

#### Scenario: Vet appears in CLI help

- **WHEN** a user runs `machinome -h`
- **THEN** the command list includes `vet`, after `import-step`

#### Scenario: A directory is refused

- **WHEN** a user runs `machinome vet sim/`, where `sim/` is a directory
- **THEN** the command writes an error naming the accepted reference
  spellings to standard error, prints nothing on standard output, and
  exits 2

### Requirement: A command that needs an extra is answered by the extra

The command registry SHALL be able to name, for a command, the one node type
of the table of supported node types (`machinome.node.supported`) that command
needs beyond its own implementation, whose module is `machinome.node.<type>`;
the registry and the command's implementation SHALL NOT spell that module
themselves. Dispatching
that command SHALL import that module first; when the module refuses because
its kernel cannot be found (the `kernel-extras` capability), the CLI SHALL
print one line on standard error naming the command and the install line the
refusal names, and exit 1, without running or parsing the command. The extra
SHALL be the one the module's refusal names, not a second copy kept in the
CLI.

The command SHALL stay registered and listed whether or not its extra is
installed: `machinome -h` SHALL list it with its docstring help and SHALL NOT
import the module it needs, and an invocation of it SHALL never be reported as
an unknown command. `import-step` is the one such command; its entry names
the node type `step`, whose module is `machinome.node.step`, and the table's
`step` entry lists `import-step` among the commands that need it. No
entry-point group SHALL be consulted to find or dispatch a registry command:
the registry's commands are found from the registry alone, and the commands of
other packages through the requirement "An installed package may contribute a
command".

#### Scenario: The command is listed without its extra

- **WHEN** `machinome -h` is run in an installation without the `step`
  extra's kernel
- **THEN** the command list includes `import-step` with its docstring help,
  the command exits 0, and `machinome.node.step` is not imported

#### Scenario: Dispatching a command imports the module it needs

- **WHEN** `machinome import-step FILE` is dispatched with the `step` extra
  installed
- **THEN** `machinome.node.step` is imported before the command runs, and the
  command behaves as the Import-step command requirement states

#### Scenario: A command needing no module imports none

- **WHEN** `machinome viewer` is dispatched
- **THEN** no leaf module under `machinome.node` is imported

### Requirement: Generated project source imports every name from its module

The source the CLI writes into a project SHALL import every framework name from
the module that defines it, never from the node package's root, which resolves
no name (`node-model`, "The node package's root exports nothing"):

- the model module `machinome new` scaffolds SHALL import its node type from
  that node type's module: `from machinome.node.solid2 import Solid2Node` from
  the `solid2` template, `from machinome.node.cadquery import CadQueryNode` from
  the `cadquery` template;
- the `parts.py` `machinome import-step` writes SHALL import `StepNode` from
  `machinome.node.step`, and its `assembly.py` SHALL import `AssemblyNode` from
  `machinome.node.assembly`.

The import-step command SHALL compose each of its import lines from the class it
names, its module and its name as the class reports them, so the command's own
module spells no node type's module (`kernel-extras`, "The core imports no
kernel outside its kernel modules"); the templates are a project's files and
spell their own node type's module.

#### Scenario: The scaffolded part imports its node type from its module

- **WHEN** `machinome new my-project` runs where SolidPython is installed, and
  again where only CadQuery is
- **THEN** the first model module's import line is
  `from machinome.node.solid2 import Solid2Node` and the second's
  `from machinome.node.cadquery import CadQueryNode`, neither generated file
  contains `from machinome.node import`, and each generated project builds and
  passes its two tests as the "New command" requirement states

#### Scenario: The STEP scaffold imports from the modules

- **WHEN** `machinome import-step` scaffolds a document into a package
- **THEN** `parts.py` holds `from machinome.node.step import StepNode`,
  `assembly.py` holds `from machinome.node.assembly import AssemblyNode`,
  neither holds `from machinome.node import`, and both modules import

### Requirement: An installed package may contribute a command

The system SHALL take its commands from two sources: the command registry of
the framework (`machinome.cli.COMMANDS`), and the entry-point group
`machinome.commands`, in which an installed distribution declares a command
as `name = "package.module:Class"`. The framework's own distribution SHALL
declare no entry in the group.

A contributed command's class SHALL meet the contract the registry's commands
meet: it is constructed with no argument; its docstring, not empty, is its
help; `add_arguments(parser)` registers its options on its subparser;
`handle(args)` runs it, its exit status set by `SystemExit` and 0 when it
returns; and it declares `needs_node` as `True` or `False`. A contributed
command declaring `needs_node = True` SHALL receive the shared `reference`
positional, `--set` and the refusal of a directory as a reference, as a
node-scoped registry command does.

`machinome -h` and the invocation with no command SHALL list every
contributed command after the registry's commands, in the order of their
names, each with its docstring as its help. `machinome <name> ...` for a
contributed name SHALL import that command's module and no registry command's
module, and run it with the arguments its parser accepts.

A contributed name equal to a registry command's SHALL NOT be used: the
registry's command runs, and every invocation that reads the group SHALL
write, for that entry, one line on standard error naming its distribution,
its location and the name, without changing standard output or the exit
status. A name contributed by two or more distributions SHALL run none of
them: invoking it SHALL write one line on standard error naming each
distribution and location, import none of their modules and exit 1. A
distribution found more than once on the path SHALL count once.

When a contributed command's module refuses for an absent extra
(`machinome.extras.ExtraUnavailable`), invoking it SHALL write `Error:
machinome <name> needs the <extra> extra: <refusal>` on standard error and
exit 1 before its arguments are parsed. When its class does not meet the
contract, invoking it SHALL write one line naming the command, its
distribution, its location and the first unmet term, and exit 1 before its
arguments are parsed. Any other failure to import or construct it SHALL
propagate, naming what could not be loaded. On the help path, each of these
cases and the name contributed by two distributions SHALL instead be listed
with a help that begins `(unavailable:` and gives the reason, and the help
SHALL exit 0, listing every other command as it would without it.

#### Scenario: A contributed command is listed

- **WHEN** a distribution declaring `movie` in `machinome.commands` is
  installed and a user runs `machinome -h`
- **THEN** the command list holds the registry's commands in their order,
  then `movie` with its docstring help, and the command exits 0

#### Scenario: A contributed command runs

- **WHEN** a user runs `machinome movie render film.yaml` with that
  distribution installed
- **THEN** the movie command's `handle` receives the verb `render` and the
  source `film.yaml`, its module is imported, and no registry command's
  module is imported

#### Scenario: A contributed command operates on a node

- **WHEN** a contributed command declares `needs_node = True` and a user runs
  it with a reference and `--set bore=3`, and again with a directory as its
  reference
- **THEN** its `handle` receives the reference and the override as a
  registry command's does, and the directory is refused naming the accepted
  spellings, with exit 2

#### Scenario: A contributed name is a framework command's

- **WHEN** an installed distribution declares `build` in `machinome.commands`
  and a user runs `machinome -h`, then `machinome build -h`
- **THEN** the help is the one printed without that distribution, with one
  line on standard error naming the distribution, its location and `build`;
  and `machinome build -h` prints the framework's `build` help, writes nothing
  on standard error and imports nothing of that distribution

#### Scenario: Two packages contribute one name

- **WHEN** two installed distributions each declare `movie` and a user runs
  `machinome movie list .`
- **THEN** nothing is printed on standard output, one line on standard error
  names both distributions and their locations, neither module is imported,
  and the command exits 1; and `machinome -h` lists `movie` once, as
  unavailable, naming both

#### Scenario: A contributed command lacks its extra

- **WHEN** a contributed command's module raises the `step` extra's refusal
  at its import and a user invokes the command
- **THEN** standard error holds `Error: machinome <name> needs the step
  extra: ` followed by the refusal, and the command exits 1; and `machinome
  -h` exits 0, listing the command as unavailable for that extra

#### Scenario: A contributed class does not meet the contract

- **WHEN** a contributed command's class has no docstring and a user invokes
  it
- **THEN** one line on standard error names the command, its distribution,
  its location and the missing docstring, and the command exits 1; and
  `machinome -h` lists it as unavailable with that reason

#### Scenario: A contributed module cannot be imported

- **WHEN** a contributed entry names a module that does not exist
- **THEN** `machinome -h` exits 0, listing the command as unavailable and
  naming the import error; and invoking the command fails with the import
  error naming the module

### Requirement: Skills command

When the distribution `machinome-skills` is installed, `machinome skills`
SHALL be the command it contributes through the entry-point group
`machinome.commands`, listed by `machinome -h` after the registry's commands
with its docstring as its help, declaring `needs_node = False`, with the verbs
`install`, `update` and `list` that the `skills-distribution` capability
specifies. Its dispatch SHALL import no registry command's module, and its
module SHALL import nothing at module scope beyond the standard library. In
the suite's environment, synced from the lock, the contract walk over the
group SHALL find the entry `skills` of `machinome-skills` and its class
meeting the contract of a contributed command.

#### Scenario: The skills command is listed

- **WHEN** `machinome-skills` is installed and a user runs `machinome -h`
- **THEN** `skills` is listed after `vet` with its docstring, and `machinome
  skills -h` lists `install`, `update` and `list`

#### Scenario: The skills command runs alone

- **WHEN** a user runs `machinome skills list`
- **THEN** the command's module and its installer are imported, no registry
  command's module is, and the command exits 0

#### Scenario: The suite walks a real contributor

- **WHEN** the suite runs on the workspace synced from the lock
- **THEN** the walk of the group finds `skills` contributed by
  `machinome-skills` alone, its class imports and constructs with no
  argument, carries a docstring, `add_arguments` and `handle`, and declares
  `needs_node` as a boolean

### Requirement: Movie command

When the distribution `machinome-movie` is installed, `machinome movie` SHALL
be the command it contributes through the entry-point group
`machinome.commands`, listed by `machinome -h` after the registry's commands
with its docstring as its help, declaring `needs_node = False`, with the verbs
`list`, `evaluate`, `watch`, `check`, `speech`, `preview`, `render`, `build`,
`live`, `review` and `setup` that the `movie-distribution` capability
specifies. Its dispatch SHALL import no registry command's module, and its
module SHALL import nothing at module scope beyond the standard library.
`python -m machinome.movie` SHALL run the same command. In the suite's
environment, synced from the lock, the contract walk over the group SHALL
find the entry `movie` of `machinome-movie` and its class meeting the contract
of a contributed command, and no fake distribution of the suite SHALL declare
the name of a package of the set.

#### Scenario: The movie command is listed

- **WHEN** `machinome-movie` is installed and a user runs `machinome -h`
- **THEN** `movie` is listed after the registry's commands with its docstring,
  and `machinome movie -h` lists the eleven verbs

#### Scenario: A verb's own argument spells a framework command

- **WHEN** a user runs `machinome movie build film.yaml`
- **THEN** the movie command runs its verb `build` on `film.yaml`, and the
  framework's `build` command is neither imported nor run

#### Scenario: The suite walks the real movie command

- **WHEN** the suite runs on the workspace synced from the lock
- **THEN** the walk of the group finds `movie` contributed by
  `machinome-movie` alone, its class imports and constructs with no argument,
  carries a docstring, `add_arguments` and `handle`, and declares
  `needs_node` as a boolean, and the seam's own tests pass beside it

### Requirement: Studio command

When the distribution `machinome-studio` is installed, `machinome studio`
SHALL be the command it contributes through the entry-point group
`machinome.commands`, listed by `machinome -h` after the registry's commands
with its docstring as its help, declaring `needs_node = False`, with the
options `--projects-dir PATH` and `--port PORT`. It SHALL start the studio's
project hub as the studio's launcher does: the project folder from the
option, else the studio configuration file's `projects` key; the port from
the option, else `FLOOR_PORT`, else the configuration file's `port` key, else
9000; listening on 127.0.0.1 only; refusing without the OpenSpec CLI on the
PATH; printing `shop-floor open at http://127.0.0.1:PORT` once the hub
listens and running until interrupted, opening no browser. A failed
prerequisite SHALL write one line beginning `error:` to standard error and
exit 1; an unknown option SHALL exit 2. Its dispatch SHALL import no registry
command's module. No console script `machinome-studio` and no module `floor`
SHALL be installed; `python -m machinome.studio.orchestrator` SHALL start the
same studio and `python -m machinome.studio` the same hub without agents. In
the suite's environment, synced from the lock, the contract walk over the
group SHALL find the entry `studio` of `machinome-studio` and its class
meeting the contract of a contributed command.

#### Scenario: The studio command is listed

- **WHEN** `machinome-studio` is installed and a user runs `machinome -h`
- **THEN** `studio` is listed among the contributed commands with its
  docstring, and `machinome studio -h` lists `--projects-dir` and `--port`

#### Scenario: The studio opens its hub

- **WHEN** a user runs `machinome studio --projects-dir PATH --port PORT` with
  the OpenSpec CLI on the PATH
- **THEN** it prints `shop-floor open at http://127.0.0.1:PORT`, the hub
  answers on that address listing the folder's projects, and no agent runs
  until a project is opened in the browser

#### Scenario: The studio command refuses without a project folder

- **WHEN** a user runs `machinome studio` with no `--projects-dir` and no
  configuration file naming one
- **THEN** it writes one line beginning `error:` to standard error and exits
  1

#### Scenario: The former launcher is gone

- **WHEN** a user runs `machinome-studio` or `python -m floor` in an
  environment where `machinome-studio` 0.8 or later is installed
- **THEN** the shell finds no such command and Python no such module, and
  `machinome studio` is the command

#### Scenario: The suite walks the studio's entry

- **WHEN** the suite runs on the workspace synced from the lock
- **THEN** the walk of the group finds `studio` contributed by
  `machinome-studio` alone, its class imports and constructs with no
  argument, carries a docstring, `add_arguments` and `handle`, and declares
  `needs_node` as a boolean

### Requirement: The test command compares several pairs at once

`machinome test` SHALL accept `--jobs N`, `N` a whole number of 1 or more, and
under it SHALL have `assertNoSolidInterference` compare up to `N` pairs of
parts at the same time and name every pair that shares a place, as the
`test-framework` capability states. Another number SHALL be refused before
anything is built, naming the option. It SHALL be accepted on both engines and
with `--all`. Without it a run SHALL be the run it was: one pair at a time, no
process started, the same output. No environment variable SHALL set it.

#### Scenario: Four pairs at a time

- **WHEN** a user runs `machinome test lathe-1k62 --brep --jobs 4`
- **THEN** the pairs of the whole-assembly interference assertion are compared
  up to four at a time, and the run passes or fails as it would without the
  option

#### Scenario: No jobs

- **WHEN** a user runs `machinome test --jobs 0`
- **THEN** the command writes one error naming `--jobs` and exits nonzero,
  having built nothing

