# model-app Specification

## Purpose
TBD - created by archiving change show-a-models-own-app. Update Purpose after archive.
## Requirements
### Requirement: A model's own app takes the place of the automatic panel

When a published document names its model's app, and the viewer is mounted
with continuous rendering and with its on-screen chrome presented (the
default), the viewer SHALL show that app in the area the host gave it, in
place of every automatic panel the document would otherwise get (posed,
running or clocked), of its instruction buttons and of its animation bar.
Every page that mounts the viewer — the export page, the development page, a
host's own page such as the Studio's — SHALL show the app with no change of
its own. A mount with the chrome suppressed, and every on-demand mount (a
still taken in the browser, a film's take), SHALL NOT load or show the app
and SHALL fetch nothing of it; the handle SHALL be whole either way. A
document that names no app SHALL be mounted exactly as before this
capability existed: the same panels, the same elements and the same sizing.

The viewer's own bundle SHALL NOT contain React or any other user-interface
framework; an app brings its own.

#### Scenario: An export of a model with an app shows the app

- **WHEN** a reader opens the export page of a model whose document names an
  app
- **THEN** the app is drawn in the viewer's area, the model's picture is
  where the app placed it, and no clocked, running or posed panel and no
  animation bar is drawn

#### Scenario: The development page shows the app

- **WHEN** a maker opens `machinome develop`'s page on the same model
- **THEN** the app is drawn in the viewer's pane beside the inspector's
  sidebar

#### Scenario: A host that builds its own panel gets no app

- **WHEN** a host mounts the same document with the chrome suppressed
- **THEN** neither the app nor any panel is drawn, no file of the app is
  requested, and the machine's handle answers as before

#### Scenario: A still taken in the browser carries no app

- **WHEN** a still of the model is taken by the web viewer
- **THEN** the image shows the model alone

#### Scenario: A model without an app is unchanged

- **WHEN** a document naming no app is mounted
- **THEN** its panels, its canvas's place in the container and its sizing
  are those of the viewer before this capability

### Requirement: An app owns its layout and places the model's picture

An app SHALL fill the area the host gave the viewer and SHALL place the
model's picture — the drawn model and the full-screen control in its corner —
where it chooses. The picture SHALL take the size of the place the app gives
it and follow that place as it grows and shrinks. The parts of the page that
are not the viewer's panels SHALL stay as they are: the inspector's sidebar
and navigator beside the viewer's area, orbiting the picture, touching parts
the document declares touchable, and the full-screen root, so that full
screen shows the whole app with its picture.

#### Scenario: The picture fills the place it is given

- **WHEN** an app places the picture in the upper part of its area above a
  keyboard
- **THEN** the model is drawn at that place's size and redrawn at the new
  size when the window is resized

#### Scenario: Full screen takes the whole app

- **WHEN** the maker activates the full-screen control in the picture's
  corner
- **THEN** the app, its picture and everything around it in the viewer's
  layout go full screen together

### Requirement: An app operates the machine through the mount's handle

An app SHALL be given the mount's handle and nothing else of the viewer. The
viewer SHALL provide a small React helper, imported by an app as
`@machinome/viewer/app`, offering: a component that places the picture; a
hook answering the handle; on any model, a hook answering the document's
layers and the one shown; for a clocked machine, a hook answering its
committed bank and whether a transition is being drawn, which re-renders the
app after every change of either, whoever made it, and which SHALL NOT answer
the layers; for a clocked machine, a hook that plays a declared instruction as
the panel's button does, its refusal answered as the machine's own error; for
a posed model, a hook answering its drivers' values; and for a posed model, a
hook that plays a declared instruction. A hook that reads a clocked machine,
used on a model that is not a clocked machine, SHALL refuse naming that; a
hook that reads a posed model, used on a model that is not posed, SHALL refuse
naming that.

#### Scenario: The keyboard follows a pressed key

- **WHEN** an app's key plays the instruction `Key Q` on a clocked model
- **THEN** the app re-renders with the committed bank in which the key is
  held and with a transition being drawn, and re-renders again when the
  drawing lands

#### Scenario: A change made elsewhere reaches the app

- **WHEN** a host script moves the machine through the handle while the app
  is shown
- **THEN** the app re-renders with the new bank

#### Scenario: A refused instruction is the app's to report

- **WHEN** an app plays an instruction the machine refuses
- **THEN** the helper's call raises the machine's refusal and the bank is
  unchanged

#### Scenario: The clocked machine's reading carries no layers

- **WHEN** an app reads the clocked machine of a model that declares two
  layers
- **THEN** it receives the committed bank and whether a transition is being
  drawn, and no list of layers

### Requirement: An app that cannot be shown is refused in its place

When a model's app cannot be shown — the document says why it could not be
built, its script or stylesheet cannot be loaded, its script starts no app
this viewer can start, its start fails, it places no picture, it fails while
drawing, it reads a clocked machine on a model that is not one, or it reads or
plays a posed model on a model that is not posed — the viewer SHALL show the
model's picture filling the viewer's area and, over it, a notice reading
"This model's app is not shown:" followed by the reason, SHALL write the same
sentence to the browser's console, SHALL NOT present the automatic panel in
the app's place, and SHALL complete the mount. A document whose app record is
malformed SHALL be refused by name, naming the record.

#### Scenario: A script that does not load

- **WHEN** a document names an app script that the server answers with 404
- **THEN** the model is drawn filling the area, the notice names the script
  and the failure, no panel is drawn, and the mount resolves

#### Scenario: The producer could not build the app

- **WHEN** a document records that its app could not be built, with the
  producer's sentence
- **THEN** the notice carries that sentence and the model is drawn

#### Scenario: An app that places no picture

- **WHEN** an app renders without placing the picture
- **THEN** it is taken away and the notice says it places no picture, with
  the model drawn filling the area

#### Scenario: A malformed record

- **WHEN** a document's `app` record names both a script and a refusal
- **THEN** the mount is refused naming the record

#### Scenario: A posed model's hook on a clocked model

- **WHEN** an app that reads a posed model's drivers is shown on a clocked
  model
- **THEN** the notice reads "This model's app is not shown: this model is not
  posed; usePose() reads a posed model's drivers" and the model is drawn

### Requirement: A republished document keeps or replaces the app in place

When a document is republished or reloaded in place, the viewer SHALL keep a
running app whose files are unchanged, which then hears the change like any
subscriber; SHALL replace an app whose files changed by the new one, the
picture standing in the viewer's area between the two; SHALL take an app away
and present the automatic panel when the document no longer names one; and
SHALL take the panel away and show the app when the document now names one.
A replacement that fails SHALL be refused in place as an app that cannot be
shown.

#### Scenario: An edited app replaces the running one

- **WHEN** the maker edits the app and the rebuilt document names its new
  script
- **THEN** the page shows the new app without reloading the page or the
  model's geometry

#### Scenario: The open development page shows the edited app, the picture standing

- **WHEN** the development page is open on a model with an app and is told
  that a document naming the app's new files was published
- **THEN** the page shows the new app without being loaded again, the
  model's picture stays drawn on the same canvas, and no part's geometry is
  fetched again

#### Scenario: An unrelated rebuild keeps the app

- **WHEN** the model is rebuilt and its document names the same app files
- **THEN** the running app is kept with its own state

### Requirement: Disposing the viewer disposes its app

Disposing a viewer SHALL leave full screen first, then take the app away
while the handle still answers it, removing its stylesheet and every element
it added, and SHALL start no app whose script was still loading.

#### Scenario: A host unmounts a viewer showing an app

- **WHEN** a host disposes the viewer while its app is shown
- **THEN** the app's own clean-up runs, the container is empty, and the
  app's stylesheet is no longer in the page

### Requirement: The viewer bundles a model's app with its own toolchain

The web viewer SHALL offer the seam's operation that bundles a model's app.
Given the app's entry file, the project's root and an output directory, it
SHALL bundle the app's own TypeScript, JavaScript and CSS files with the
viewer's own build tool, its own copy of React and React DOM, and the
helper, into one script and at most one stylesheet in the output directory,
each named by its content, and SHALL answer their names and the project files
the bundle read. A project SHALL need no package manifest of its own. The
same sources SHALL bundle to the same bytes wherever the project lies on
disk. The script SHALL carry React's MIT notice and the helper's licence and
source. The operation SHALL refuse, by name and writing nothing: an import
of anything but the app's own files, React, React DOM and the helper; a file
read from outside the project's root; source that does not build, with its
file and line; a viewer installed without the toolchain; a checkout whose
JavaScript dependencies are not installed, naming the command that installs
them; and a machine with no Node.js. It SHALL NEVER install a dependency.

#### Scenario: An app with a stylesheet is bundled

- **WHEN** the viewer bundles an app whose entry imports a component and a
  stylesheet
- **THEN** it writes one script and one stylesheet named by their content,
  the script opening with React's MIT notice, and answers their names and
  the app's files it read

#### Scenario: An import the viewer does not provide

- **WHEN** an app imports `three`
- **THEN** the bundling is refused naming the import and what an app may
  import, and nothing is written

#### Scenario: Two copies bundle alike

- **WHEN** the same app is bundled from two copies of a project in
  different directories
- **THEN** the scripts are byte-identical and have the same name

### Requirement: The app capability has an explicit reader capability

The viewer SHALL advertise viewer API 31 or a later one for reading a
document's app record, showing a model's app and notifying a page of a clocked
machine's changes, and SHALL keep reading document versions 1 to 14. The app
record SHALL be additive within those versions: it SHALL NOT change the
document versions read, and a viewer before this capability, which ignores
it, shows the automatic panel.

#### Scenario: A host requires the capability

- **WHEN** a host reads the mount handle's API version
- **THEN** it is 31 or later, and the document versions reported are 1 to 14

### Requirement: An app reads and shows the layers on any model

The helper's hook `useLayers()` SHALL answer, on a posed, a running or a
clocked model alike, the layers the document declares, as the handle answers
them; the layer shown, as the very object of that list, or `null` while the
whole machine is shown; the layer the document holds, as the very object of
that list, or `null` for a document that holds the whole model; and the
handle's operation that shows one layer, or the whole machine for `null`, with
the handle's own refusals. It SHALL re-render the app when the list, the shown
layer or the layer the document holds changes, whoever changed it — the app,
the inspector, a script on the page, a republish — and SHALL answer the same
reading between two such changes, so a change of the focus or of the hidden
parts alone SHALL NOT give the app a new reading. A change made between the
app's first render and its subscription SHALL NOT be lost. It SHALL NOT refuse
any model; a model declaring no layer answers an empty list, no shown layer
and no layer held.

#### Scenario: The shown layer is one of the list

- **WHEN** a posed model's app renders a button per layer from the hook and a
  script on the page shows the layer `electrical`
- **THEN** the app re-renders, and the hook's shown layer is the same object
  as the list's `electrical` entry

#### Scenario: The navigator's work does not re-render the app

- **WHEN** a maker hides a part in the navigator while a layer is shown
- **THEN** the hook answers the same reading as before

#### Scenario: A republish relabels the shown layer

- **WHEN** the model is republished with the shown layer's label changed
- **THEN** the app re-renders with the new list, and the shown layer is the
  new list's entry for that key

#### Scenario: A running model's app

- **WHEN** the hook is used by the app of a running model
- **THEN** it answers the layers and the shown one, and the app is not
  refused

#### Scenario: An exhibit's app knows its exhibit

- **WHEN** the car's app reads the hook on the export of its layer `braking`
- **THEN** the layer the document holds is the list's `braking` entry, and on
  the car's whole export it is `null`

### Requirement: An app reads a posed model's drivers

The helper's hook `usePose()` SHALL answer, on a posed model, every driver
the document declares, keyed by its id, with the value the handle answers for
it, frozen. It SHALL re-render the app after every change of a value, whoever
made it — the app's own setting of a driver, a played instruction, a script on
the page, a republish that adds or removes a driver — and SHALL answer the
same reading between two changes. A played frame that moves several drivers
SHALL give the app one render. A change made between the app's first render
and its subscription SHALL NOT be lost. The hook SHALL NOT limit a value to
its driver's range. On a model that is not posed it SHALL refuse the app with
"this model is not posed; usePose() reads a posed model's drivers".

#### Scenario: The app's own setting is read back

- **WHEN** a posed model's app sets a driver through the handle in a click
  handler
- **THEN** the app's next render reads the new value from the hook, without
  reading the handle

#### Scenario: A played instruction moves the readout

- **WHEN** an instruction is played on the posed model
- **THEN** the app re-renders with each frame's values, once per frame, and
  ends with the instruction's targets

#### Scenario: A republish adds a driver

- **WHEN** the model is republished declaring one more driver
- **THEN** the hook answers it with its default

#### Scenario: A clocked model

- **WHEN** the hook is used on a clocked model
- **THEN** the app is refused with "this model is not posed; usePose() reads
  a posed model's drivers"

### Requirement: An app plays a posed model's instructions

The helper's hook `usePlayer()` SHALL answer, on a posed model, the name of
the instruction this call of the hook started and that is still playing, or
`null`; an operation that plays a declared instruction through the handle;
and an operation that stops it. The name SHALL be `null` between two plays of
a sequence, and a play started otherwise than by this call of the hook —
through the handle directly, by another component's call of the hook, by a
script on the page — SHALL NOT be reported, the player's state being the
component's that called the hook. Playing an instruction SHALL answer a
promise that resolves when the play ends: to `'stopped'` when this player
stopped it, by its stop, by a later play on the same hook or by the component
going away; and to `'ended'` otherwise, when the play landed or its drivers
were taken over from outside the hook, which SHALL NOT be told apart. Playing
an instruction SHALL make its name the one playing and SHALL stop the play the
hook started before; when a play ends, and no later play replaced it, the
hook SHALL answer `null`; stopping SHALL cancel the play where its drivers
stand and answer `null`. An instruction the handle refuses SHALL be refused
with the handle's own error, changing nothing. The play SHALL be cancelled
when the component using the hook goes away, and a play asked after that SHALL
start nothing and SHALL resolve to `'stopped'`. On a model that is not posed it
SHALL refuse the app with "this model is not posed; usePlayer() plays a posed
model's instructions". The hook that plays a clocked machine's instructions
SHALL stay as it is.

#### Scenario: A move button waits for its move

- **WHEN** a posed model's app plays `Reach` and disables its buttons while
  an instruction is playing
- **THEN** the buttons are disabled until `Reach` ends, the hook then
  answers `null`, and the play's promise resolves to `'ended'`

#### Scenario: Stop

- **WHEN** the app stops the instruction playing
- **THEN** the drivers stand where they were, the hook answers `null`, and
  the play's promise resolves to `'stopped'`

#### Scenario: A second move replaces the first

- **WHEN** the app plays `Stand` while `Reach` is playing
- **THEN** `Stand` is playing, `Reach` is stopped and its promise resolves to
  `'stopped'`, and `Reach` ending does not change what is playing

#### Scenario: A sequence stopped in its middle

- **WHEN** an app plays three instructions in turn, awaiting each play, and
  the maker stops the second while it plays
- **THEN** the second play's promise resolves to `'stopped'`, and the app,
  learning it from the play it awaited, plays no third

#### Scenario: A play taken over from outside

- **WHEN** a script on the page triggers an instruction through the handle
  that takes over every driver of the hook's play
- **THEN** the hook's play resolves to `'ended'`, the hook answers `null`,
  and the script's play is not reported as playing

#### Scenario: An undeclared instruction

- **WHEN** the app plays `Nope`, which the document does not declare
- **THEN** the call throws the handle's own error and what was playing goes
  on playing

#### Scenario: A play asked after the app went away

- **WHEN** a sequence, pausing between two plays, asks for its next play
  after the component using the hook went away
- **THEN** no instruction is played, and the play's promise resolves to
  `'stopped'`, so the sequence ends

#### Scenario: A running model

- **WHEN** the hook is used on a running model
- **THEN** the app is refused with "this model is not posed; usePlayer()
  plays a posed model's instructions"

