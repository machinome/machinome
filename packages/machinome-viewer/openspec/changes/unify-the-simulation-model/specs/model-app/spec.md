## ADDED Requirements

### Requirement: An app reads the machine's bank

The helper's hook `useMachine()` SHALL answer, on every machine, the
machine's bank as the machine's handle answers it from `state()`, frozen,
as the reading's `bank`. It SHALL re-render the app after every change of
the bank the page is told of, whoever made it — a signal the app sent, a
played instruction, the panel, a gesture on a part, a script on the page, a
restore or a reset, a republish that adds or removes a driver — and SHALL
answer the same reading between two such changes, so a frame in which only
the machine's clock moved SHALL NOT give the app a new reading. A frame
that moves several inputs SHALL give the app one render. A change made
between the app's first render and its subscription SHALL NOT be lost. The
hook SHALL NOT limit a value to its driver's range, SHALL NOT answer the
layers and SHALL NOT answer whether a transition is drawn. It SHALL refuse
no machine for what its tree declares.

#### Scenario: The app's own signal is read back

- **WHEN** an app sends a signal on a driver through the machine's handle
  in a click handler
- **THEN** the app re-renders as the signal carries the input, reading the
  input's value from the hook without reading the handle, and its reading
  after the signal ends holds the input at the signal's target

#### Scenario: A played instruction moves the readout

- **WHEN** an instruction is sent as a named signal while the app is shown
- **THEN** the app re-renders once in each frame in which the bank moved,
  and its last reading holds the instruction's targets

#### Scenario: A republish adds a driver

- **WHEN** the model is republished declaring one more driver
- **THEN** the hook's bank answers it at its default

#### Scenario: Time passing alone re-renders nothing

- **WHEN** the machine stands with no signal on its way while its time runs
- **THEN** the app is not re-rendered and the hook answers the same reading

#### Scenario: A machine that declares no state

- **WHEN** the hook is used by the app of a model whose tree declares no
  `State`
- **THEN** it answers the bank of its drivers and the app is not refused

### Requirement: An app reads where a part stands

The helper's hook `usePlace(name)` SHALL answer, on every machine, where the
part a joint moves stands, as the machine's handle answers it from
`place(name)`. It SHALL render the component again in each frame or after
each operation that leaves the part standing elsewhere, whatever moved it, a
motor's rate alone among them, once however many joints the component reads,
and SHALL NOT render it for one that leaves the part where it stood. A part
moved between the component's first render and its subscription SHALL NOT be
lost, and a republish SHALL give the place the new document says. A name the
handle refuses SHALL refuse the app with the handle's own message.

#### Scenario: A blade a motor turns

- **WHEN** a component reads the turn of a blade a motor turns, and another
  reads the machine's bank
- **THEN** the first is rendered in each frame the blade turns in, with where
  it stands, and the second in none of them

#### Scenario: A part that stands still

- **WHEN** the motor is switched off
- **THEN** the component reading the blade is not rendered again

#### Scenario: A name that is no joint

- **WHEN** an app reads `usePlace('arm')` on a model whose joint is
  `arm.turn`
- **THEN** the app is refused in its place, the notice naming `arm` and
  `arm.turn`

## MODIFIED Requirements

### Requirement: A model's own app takes the place of the automatic panel

When a published document names its model's app, and the viewer is mounted
with continuous rendering and with its on-screen chrome presented (the
default), the viewer SHALL show that app in the area the host gave it, in
place of the automatic panel the document would otherwise get and of its
instruction buttons. Every page that mounts the viewer — the export page,
the development page, a host's own page such as the Studio's — SHALL show
the app with no change of its own. A mount with the chrome suppressed, and
every on-demand mount (a still taken in the browser, a film's take), SHALL
NOT load or show the app and SHALL fetch nothing of it; the handle SHALL be
whole either way. A document that names no app SHALL be mounted with the
automatic panel, its elements and its sizing as a document naming no app is
mounted.

The viewer's own bundle SHALL NOT contain React or any other user-interface
framework; an app brings its own.

#### Scenario: An export of a model with an app shows the app

- **WHEN** a reader opens the export page of a model whose document names an
  app
- **THEN** the app is drawn in the viewer's area, the model's picture is
  where the app placed it, and no automatic panel is drawn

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
- **THEN** its panel, its canvas's place in the container and its sizing
  are those of a document naming no app

### Requirement: An app operates the machine through the mount's handle

An app SHALL be given the mount's handle and nothing else of the viewer. The
viewer SHALL provide a small React helper, imported by an app as
`@machinome/viewer/app`, offering: a component that places the picture;
`useViewer()`, answering the handle; `useLayers()`, answering the
document's layers and the one shown; `useMachine()`, answering the
machine's bank, which re-renders the app after every change of it, whoever
made it, and which SHALL NOT answer the layers; `usePlace(name)`, answering
where a part stands; and `usePlayer()`, which
plays a declared instruction as a named signal, as the panel's button does,
its refusal answered as the machine's own error, and stops the one it
plays. Every hook SHALL work on every machine and SHALL refuse no model for
what its tree declares. The helper SHALL answer no reading of whether a
transition is drawn: the bank at each frame is the transition.

`usePose()` and `usePlay()` SHALL NOT be offered as hooks. An app that calls
either SHALL be refused in its place, the notice naming the hook it called
and the one to write instead: `useMachine()` for `usePose()`, and
`usePlayer()` for `usePlay()`.

#### Scenario: The keyboard follows a pressed key

- **WHEN** an app's key plays the instruction `Key Q`
- **THEN** the app re-renders as the instruction's signal carries the key's
  input, in each frame in which the bank moved, and its reading after the
  signal ends holds the key at the instruction's target

#### Scenario: A change made elsewhere reaches the app

- **WHEN** a host script sends a signal through the machine's handle while
  the app is shown
- **THEN** the app re-renders with the new bank

#### Scenario: A refused instruction is the app's to report

- **WHEN** an app plays an instruction the machine refuses
- **THEN** the helper's call raises the machine's refusal and the bank is
  unchanged

#### Scenario: The machine's reading carries no layers

- **WHEN** an app reads the machine of a model that declares two layers
- **THEN** it receives the bank, and no list of layers and no answer whether
  a transition is drawn

#### Scenario: Every hook on a machine that declares no state

- **WHEN** the app of a model whose tree declares no `State` uses
  `useViewer()`, `useLayers()`, `useMachine()` and `usePlayer()`
- **THEN** none of them refuses and the app is shown

### Requirement: An app that cannot be shown is refused in its place

When a model's app cannot be shown — the document says why it could not be
built, its script or stylesheet cannot be loaded, its script starts no app
this viewer can start, its start fails, it places no picture, it fails while
drawing, or it calls `usePose()` or `usePlay()`, which the helper no longer
offers — the viewer SHALL show the model's picture filling the viewer's
area and, over it, a notice reading "This model's app is not shown:"
followed by the reason, SHALL write the same sentence to the browser's
console, SHALL NOT present the automatic panel in the app's place, and
SHALL complete the mount. A document whose app record is malformed SHALL be
refused by name, naming the record.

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

#### Scenario: An app that still reads its pose

- **WHEN** an app that calls `usePose()` is shown
- **THEN** the notice reads "This model's app is not shown:" followed by a
  reason naming `usePose()` as removed and `useMachine()` as what to write,
  and the model is drawn

#### Scenario: An app that still plays through the removed hook

- **WHEN** an app that calls `usePlay()` is shown
- **THEN** the notice names `usePlay()` as removed and `usePlayer()` as what
  to write, and the model is drawn

### Requirement: The app capability has an explicit reader capability

The viewer SHALL advertise viewer API 31 or a later one for reading a
document's app record, showing a model's app and notifying a page of a
machine's changes. The app record SHALL be part of the one document form,
version 17, the only document version the viewer reads; it SHALL NOT change
the document versions read.

#### Scenario: A host requires the capability

- **WHEN** a host reads the mount handle's API version
- **THEN** it is 31 or later, and the only document version reported is 17

### Requirement: An app reads and shows the layers on any model

The helper's hook `useLayers()` SHALL answer, on every machine alike, the
layers the document declares, as the handle answers them; the layer shown,
as the very object of that list, or `null` while the whole machine is
shown; the layer the document holds, as the very object of that list, or
`null` for a document that holds the whole model; and the handle's
operation that shows one layer, or the whole machine for `null`, with the
handle's own refusals. It SHALL re-render the app when the list, the shown
layer or the layer the document holds changes, whoever changed it — the
app, the inspector, a script on the page, a republish — and SHALL answer
the same reading between two such changes, so a change of the focus, of the
hidden parts or of the machine's bank alone SHALL NOT give the app a new
reading. A change made between the app's first render and its subscription
SHALL NOT be lost. It SHALL NOT refuse any model; a model declaring no layer
answers an empty list, no shown layer and no layer held.

#### Scenario: The shown layer is one of the list

- **WHEN** a model's app renders a button per layer from the hook and a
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

#### Scenario: A machine that declares no state

- **WHEN** the hook is used by the app of a model whose tree declares no
  `State`
- **THEN** it answers the layers and the shown one, and the app is not
  refused

#### Scenario: An exhibit's app knows its exhibit

- **WHEN** the car's app reads the hook on the export of its layer `braking`
- **THEN** the layer the document holds is the list's `braking` entry, and on
  the car's whole export it is `null`

### Requirement: An app plays the machine's instructions

The helper's hook `usePlayer()` SHALL answer, on every machine, the name of
the instruction this call of the hook started and that is still playing, or
`null`; an operation that plays a declared instruction by sending it as a
named signal through the machine's handle; and an operation that stops it.
The name SHALL be `null` between two plays of a sequence, and a play started
otherwise than by this call of the hook — through the handle directly, by
another component's call of the hook, by a script on the page — SHALL NOT be
reported, the player's state being the component's that called the hook.
Playing an instruction SHALL answer a promise that resolves when the play
ends: to `'stopped'` when this player stopped it, by its stop, by a later
play on the same hook or by the component going away; and to `'ended'`
otherwise, when every signal the play sent has ended — completed, halted by
a stop, or replaced by a signal sent from outside the hook — which SHALL NOT
be told apart. Playing an instruction SHALL make its name the one playing
and SHALL stop the play the hook started before; when a play ends, and no
later play replaced it, the hook SHALL answer `null`; stopping SHALL end the
play's signals where their inputs stand, each with status `cancelled`, and
answer `null`. An instruction the machine refuses SHALL be refused with the
handle's own error, changing nothing. The play SHALL be cancelled when the
component using the hook goes away, and a play asked after that SHALL start
nothing and SHALL resolve to `'stopped'`. The hook SHALL refuse no machine
for what its tree declares.

#### Scenario: A move button waits for its move

- **WHEN** an app plays `Reach` and disables its buttons while an
  instruction is playing
- **THEN** the buttons are disabled until `Reach` ends, the hook then
  answers `null`, and the play's promise resolves to `'ended'`

#### Scenario: Stop

- **WHEN** the app stops the instruction playing
- **THEN** the inputs stand where the play's signals had carried them, each
  of those signals is `cancelled`, the hook answers `null`, and the play's
  promise resolves to `'stopped'`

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

- **WHEN** a script on the page sends signals through the machine's handle
  on every input of the hook's play
- **THEN** the hook's play resolves to `'ended'`, the hook answers `null`,
  and the script's signals are not reported as playing

#### Scenario: An undeclared instruction

- **WHEN** the app plays `Nope`, which the document does not declare
- **THEN** the call throws the handle's own error and what was playing goes
  on playing

#### Scenario: A play asked after the app went away

- **WHEN** a sequence, pausing between two plays, asks for its next play
  after the component using the hook went away
- **THEN** no instruction is played, and the play's promise resolves to
  `'stopped'`, so the sequence ends

#### Scenario: A machine that declares no state

- **WHEN** the hook is used by the app of a model whose tree declares no
  `State`
- **THEN** it plays the model's declared instructions and the app is not
  refused

## REMOVED Requirements

### Requirement: An app reads a posed model's drivers

**Reason**: There is one machine model: no model is told apart as one that
declares nothing, and a driver's value is part of the machine's bank, which
one hook reads on every machine.

**Migration**: `useMachine()`, whose `bank` holds every driver's value; the
behaviour is "An app reads the machine's bank". An app that calls
`usePose()` is refused in its place, the notice naming `useMachine()`.

## RENAMED Requirements

- FROM: `### Requirement: An app plays a posed model's instructions`
- TO: `### Requirement: An app plays the machine's instructions`
