## MODIFIED Requirements

### Requirement: A snapshot can be rendered with a transparent background

The system SHALL render a node to a PNG carrying a real alpha channel, in which
every pixel not covered by the model is fully transparent, by having the web
viewer, `machinome.viewer.web`, present the node in a staging directory and
display that document in a headless browser and capture its canvas, in the
process of the command that asks it. The rendered model SHALL be the published
build of the node at the requested instant: the machine built at rest and run
to that many elapsed seconds, with the signals that are on by default and
nothing sent.

#### Scenario: A host composites a model onto its own surface

- **WHEN** a maker renders a snapshot with the web viewer
- **THEN** the PNG's background pixels are fully transparent and the model
  pixels are opaque, so a host may composite it over any surface without
  removing a background

#### Scenario: An enclosed light feature survives

- **WHEN** the model contains a light-coloured region enclosed by the
  silhouette
- **THEN** that region remains opaque in the PNG

### Requirement: The framework stages and the viewer photographs

The web viewer's provider SHALL hold every step of a web still: bringing
artifacts up to date and serializing the photographed node into its own
staging directory, from what the core offers it (the assembled node, the
presentation description, the document serializer and the artifact
inventory), linking the models it names, and photographing that directory with
the image size, the instant in elapsed seconds and the resolved camera, in the
command's process. The snapshot command SHALL ask the provider to present the
node inside the build lock, to capture after the lock is released, and to
withdraw the staging directory afterwards whether the capture succeeded or
failed. A capture failure SHALL be reported with the viewer's own message and
SHALL write no image.

#### Scenario: The staged document is what the viewer photographs

- **WHEN** the web viewer takes an image
- **THEN** it photographs a directory holding the staged `viewer.json` and the
  models it names, and nothing of the project's published build is handed
  over or altered

#### Scenario: The viewer's failure is the framework's failure

- **WHEN** the web viewer's capture fails
- **THEN** the command fails with the viewer's message, writes no image and
  leaves no staging directory

### Requirement: A document the installed viewer cannot read is refused before the browser starts

The web renderer SHALL compare the schema version of the document it is about
to stage against the document versions the installed viewer reports it
renders, and SHALL REFUSE — naming the version the document needs, the
versions the viewer renders and the viewer's package version — before the
browser process starts, writing no image and leaving no staging directory
behind.

The framework produces one version, that of the document's one form, for
every machine, and the version the viewer reports SHALL be the one thing
consulted: the renderer SHALL NOT keep a list of its own, and a viewer whose
report names no document versions at all SHALL be read as rendering the
versions every viewer released before the field existed renders. A model
SHALL be refused here by exactly this comparison and by no refusal of its
own, whatever its tree declares, and SHALL be photographed here as soon as
the installed viewer reports that version.

A capture is a one-shot: the viewer's own refusal would reach the caller as
an opaque non-zero exit from a headless page, and this capability's standing
rule is to fail with what is missing rather than substitute. It SHALL NOT
fall back to the OpenSCAD renderer, which is the same rule stated for a
missing viewer package and a missing browser.

When the installed viewer does report the version the document needs, the
capture SHALL proceed exactly as it does for any other document.

#### Scenario: A model photographed by a viewer that cannot read it

- **WHEN** a maker runs the web renderer on any model in an installation
  whose viewer renders versions 1 to 16
- **THEN** the command fails naming document version 17, the versions the
  viewer renders and the viewer's package version, no browser is started, no
  image is written, no staging directory is left behind, and no OpenSCAD
  render is attempted instead

#### Scenario: A viewer that can read it photographs it

- **WHEN** the same model is photographed in an installation whose viewer
  reports that it renders version 17
- **THEN** the staged document is handed to the viewer's capture and a PNG is
  written, exactly as for any other document

#### Scenario: Every machine meets the same comparison

- **WHEN** a maker photographs, with the web renderer, a root whose tree
  declares a `State` and a root that declares only drivers
- **THEN** both documents need version 17, and the same comparison decides
  for both
