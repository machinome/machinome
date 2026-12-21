## MODIFIED Requirements

### Requirement: Snapshot command

The system SHALL provide `machinome snapshot [reference]` rendering a PNG, with
options: `-o/--output` (defaulting to a file name derived from the resolved
node), `--time` (an instant in elapsed seconds, validated, default 0.0,
applied via `set_keyframe`), `--camera` (gimbal or vector spec),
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

`--time` SHALL be an instant in elapsed seconds, on every machine: the machine
SHALL be built at rest and run to that instant with the signals that are on by
default and nothing sent, every event on the way committed, before the image
is taken. A time that is negative or not a finite number SHALL be refused,
naming the value given, and nothing SHALL be rendered.

`--drive` SHALL bind a DECLARED DRIVER by its qualified id, to a value parsed
as a number and checked by the declaration exactly as `set_state` checks it,
after the node is loaded and before it is keyframed and assembled, under
either viewer: the named drivers stand at those values, in place of their
declared defaults, where the machine starts, and the machine runs from that
start to `--time`. It is distinct from `--set`, which reaches the root's
declared parameters; a driver is not a parameter and a parameter is not a
driver. A name that is not a declared driver of the tree — a joint
coordinate's id among them — SHALL fail listing the drivers the tree
publishes, and nothing SHALL be rendered. A name that is a declared state
SHALL be refused by name: a state is written by the machine at an event and
is not posed from the command line.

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
SHALL prepare the tree and build its STLs without composing one. What the
OpenSCAD text writes for the position of a part a `rate=` relation moves is
not settled by this requirement.

With `--viewer web` the image is produced by the web viewer's capture, in the
command's process, on a staging directory the viewer prepares, with a
transparent background, as specified in the web-snapshot capability, and no X
display is required. Each viewer declares the options it honours beyond
`-o/--output`, `--time`, `--imgsize` and `--camera`: supplying an option the
chosen viewer does not honour SHALL fail with one error naming every such
option rather than ignoring it, so `--projection`, `--colorscheme`, `--view`,
`--render` and `--preview` with `--viewer web` fail naming them. Options with
viewer-independent meaning (`-o/--output`, `--time`, `--imgsize`, `--camera`)
SHALL be accepted by either viewer, `-o/--output`, `--imgsize` and `--camera`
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
  project where that id is a joint coordinate
- **THEN** the command fails listing the declared drivers, and writes no
  image

#### Scenario: A state is not posed from the command line

- **WHEN** an agent runs `machinome snapshot --drive units=3` on a project
  where `units` is a declared state
- **THEN** the command fails naming `units` as a state, and writes no image

#### Scenario: A name that is neither

- **WHEN** `--drive crnak=3` names no declared driver
- **THEN** the command fails listing the drivers the tree publishes, and
  writes no image

#### Scenario: An instant runs the machine from rest

- **WHEN** an agent runs `machinome snapshot --viewer web --time 2.5` on a
  project whose model states `on = Driver(default=1)` and
  `on.drives(hand.turn, rate=6)`
- **THEN** the image shows the hand at 15 degrees, nothing having been sent

#### Scenario: An instant before rest is refused

- **WHEN** an agent runs `machinome snapshot --time -1`
- **THEN** the command fails naming the value given, and writes no image

#### Scenario: Headless snapshot

- **WHEN** an agent runs `machinome snapshot --time 0.5 -o pose.png` on a
  machine with no X display but xvfb installed
- **THEN** the machine is run from rest to 0.5 elapsed seconds before it is
  presented, and a PNG of the project model is written to `pose.png`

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

### Requirement: Export command

The system SHALL provide `machinome export [reference]` with `-o/--output` (default
`export`), `--viewer <name>` (the viewer whose files the export embeds;
default the project's declared viewer, else `web`), `--no-widget` and
`--layer <key>` (the key of one layer the model declares, as written in
`Layer(key, label=...)`; the export then holds only the parts on that layer,
under the export capability). With the widget, the chosen viewer SHALL be
asked through the seam for the files it embeds, and a viewer that does not
embed SHALL be refused by name; `--no-widget` SHALL resolve no viewer. A node
that fails to load reports to stderr and exits 1. A key the export refuses
SHALL be reported to stderr as the export's sentence, and the command SHALL
exit 1 having written nothing. Artifact contents are specified in the export
capability.

The former options `--fps` and `--frames` SHALL be refused, each with exit
status 2 and one `Error:` line naming the option and saying that nothing
replaces it, the viewer running the machine, before anything is loaded or
written.

#### Scenario: Default export

- **WHEN** a user runs `machinome export -o docs/_exports/windmill`
- **THEN** the output directory contains `manifest.json`, `models/`, and the
  embeddable widget files

#### Scenario: The former pacing options are refused

- **WHEN** a user runs `machinome export --fps 30` or `machinome export
  --frames 360`
- **THEN** the command exits 2 with an `Error:` line naming the option, loads
  no node and writes no output directory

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
standalone export page, its integer API version, the document versions it
reads — for a viewer of the document's one form, the one version 17 — and the
viewer package version, the report the web viewer gives through the seam, and
SHALL take no option. When the viewer package is not installed it SHALL print
nothing on standard output, name `pip install "machinome[viewer]"` on
standard error, and exit 1.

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
  `1920x1080` and the time to 0; the time SHALL be an instant in elapsed
  seconds, the viewer building the machine at rest and running it to that
  instant, with the signals that are on by default and nothing sent, before
  it photographs; the eye and target, the up direction and the field of view
  SHALL reach the viewer as given, each one not given being left to the
  viewer; a time that is negative or not a finite number SHALL exit 2 before
  the viewer is asked, and a capture the viewer cannot make SHALL be one
  `Error:` line, exit 1, and no image; the staging directory SHALL be left in
  place.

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
  API version, the document versions `[17]` and the package version, and the
  command exits 0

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

#### Scenario: A late instant is photographed

- **WHEN** a user runs `machinome viewer capture STAGING -o still.png --time
  2` on a staged document of a machine
- **THEN** the web viewer photographs the machine run from rest to two
  elapsed seconds, and writes `still.png`

#### Scenario: A time before rest

- **WHEN** a user runs `machinome viewer capture STAGING -o still.png --time
  -2`
- **THEN** the command exits 2 with one `Error:` line naming `--time` and the
  value given, and writes no image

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

## REMOVED Requirements

### Requirement: Snapshot time under a declared time base

**Reason**: No model declares a time base and there is no timeline: `--time`
is no longer a 0.0–1.0 position on a loop, and no root is refused a non-zero
time.

**Migration**: `machinome snapshot --time` is an instant in elapsed seconds on
every machine, the machine built at rest and run to it, under the requirement
"Snapshot command". A position on a former loop is written as the seconds it
stood for.
