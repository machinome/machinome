## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: An app reads and shows the layers on any model

The helper's hook `useLayers()` SHALL answer, on a posed, a running or a
clocked model alike, the layers the document declares, as the handle answers
them; the layer shown, as the very object of that list, or `null` while the
whole machine is shown; and the handle's operation that shows one layer, or
the whole machine for `null`, with the handle's own refusals. It SHALL
re-render the app when the list or the shown layer changes, whoever changed
it — the app, the inspector, a script on the page, a republish — and SHALL
answer the same reading between two such changes, so a change of the focus or
of the hidden parts alone SHALL NOT give the app a new reading. A change made
between the app's first render and its subscription SHALL NOT be lost. It
SHALL NOT refuse any model; a model declaring no layer answers an empty list
and no shown layer.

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
