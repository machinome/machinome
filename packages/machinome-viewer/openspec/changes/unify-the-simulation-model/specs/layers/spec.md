## MODIFIED Requirements

### Requirement: A model's app shows a layer and the viewer adds no control

The helper SHALL answer the document's layers and the one shown through a
hook of their own on every machine, re-rendering the app when either
changes; the hook that answers the machine's bank SHALL NOT answer them. Any
app SHALL also read them, and show one, through the mount's handle. The
viewer SHALL present no control of its own that shows or switches a layer:
not in its panel, the inspector, the navigator or the export page. A model
with no app SHALL get no layer control from this capability.

#### Scenario: The Enigma's buttons

- **WHEN** the Enigma's app renders a button per layer from the hook and one
  for the whole machine
- **THEN** each button shows its layer, or the whole machine, with no other
  control of the viewer's appearing

#### Scenario: A model without an app

- **WHEN** a model declaring layers and no app is shown
- **THEN** the whole machine is drawn and no layer control is presented

#### Scenario: An arm's layer buttons

- **WHEN** the app of an arm whose tree declares no `State` renders a button
  per layer from the hook and marks the one shown
- **THEN** the app is not refused, and the mark follows the layer shown,
  whoever showed it

### Requirement: The layers capability has an explicit reader capability

The viewer SHALL advertise viewer API 32 or a later one for reading a
document's layers and showing one through the mount's handle, and SHALL read
them in the one document form, version 17, the only document version it
reads.

#### Scenario: A host requires the capability

- **WHEN** a host reads the mount handle's API version
- **THEN** it is 32 or later, and the only document version reported is 17

### Requirement: The panels of a one-layer document list the whole machine's inputs

In a document that names the layer it holds, the viewer's panel SHALL
present every input, instruction and state readout the document declares,
whatever the focus, each labelled by its qualified id, and SHALL offer no
subassembly to descend into; the breadcrumb SHALL still show the focused
path and return to the root. A document that names no layer SHALL keep the
focus scoping of the panel as before. A model whose app takes the panel's
place SHALL show no panel, as before.

#### Scenario: An input qualified under a joined group

- **WHEN** a one-layer document without an app declares the driver
  `chassis.front.left.steer` and its tree has no node `chassis`
- **THEN** the panel presents a control labelled `chassis.front.left.steer`
  at the root, and offers no `chassis` to descend into

### Requirement: The exported layer has an explicit reader capability

The viewer SHALL advertise viewer API 33 or a later one for reading a
document's `layer` and answering it through the mount's handle. The field
SHALL be part of the one document form, version 17, the only document
version the viewer reads, and SHALL NOT change the document versions read.

#### Scenario: A host requires the exported layer

- **WHEN** a host reads the mount handle's API version
- **THEN** it is 33 or later, and the only document version reported is 17
