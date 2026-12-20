## MODIFIED Requirements

### Requirement: The layers capability has an explicit reader capability

The viewer SHALL advertise viewer API 32 or a later one for reading a
document's layers and showing one through the mount's handle, and SHALL keep
reading document versions 1 to 14.

#### Scenario: A host requires the capability

- **WHEN** a host reads the mount handle's API version
- **THEN** it is 32 or later, and the document versions reported are 1 to 14

## ADDED Requirements

### Requirement: A document may name the layer it holds

The viewer SHALL read a document's top-level `layer`: the key of the one layer
whose parts the document holds. When present it SHALL be a non-empty string
and a key of the document's `layers` list; any other value, a key the list
does not hold, or a `layer` in a document with no `layers` list SHALL refuse
the document by name before anything is drawn. A document without `layer`
SHALL be mounted exactly as before this capability. A viewer before this
capability, which ignores the field, draws the parts the document holds.

#### Scenario: An export of the brake parts

- **WHEN** a document lists the layers `wheels` and `brakes` and names
  `brakes` as its `layer`
- **THEN** the document is mounted and drawn

#### Scenario: A layer the document does not list

- **WHEN** a document names `brakez` as its `layer` and its `layers` list holds
  no such key
- **THEN** the document is refused naming `brakez`, and nothing is drawn

### Requirement: A host reads the layer a document holds

The mount's handle SHALL answer the layer the document holds, as the very
object its list of layers holds for that key, or `null` for a document that
holds the whole model. The answer SHALL follow a republish, and SHALL be the
same object between two documents whose list and layer are the same.

#### Scenario: The exhibit's app asks which layer it shows

- **WHEN** an app reads the handle's exported layer on the document that names
  `brakes`
- **THEN** it receives the same object the handle's list holds for `brakes`

#### Scenario: A whole export

- **WHEN** an app reads it on a document that names no layer
- **THEN** it receives `null`

### Requirement: The panels of a one-layer document list the whole machine's inputs

In a document that names the layer it holds, the viewer's panels, posed,
running and clocked, SHALL present every input, instruction, state readout and
clock the document declares, whatever the focus, each labelled by its qualified
id, and SHALL offer no subassembly to descend into; the breadcrumb SHALL still
show the focused path and return to the root. A document that names no layer
SHALL keep the focus scoping of the panels as before. A model whose app takes
the panels' place SHALL show no panel, as before.

#### Scenario: An input qualified under a joined group

- **WHEN** a one-layer document without an app declares the driver
  `chassis.front.left.steer` and its tree has no node `chassis`
- **THEN** the panel presents a control labelled `chassis.front.left.steer`
  at the root, and offers no `chassis` to descend into

### Requirement: The exported layer has an explicit reader capability

The viewer SHALL advertise viewer API 33 for reading a document's `layer` and
answering it through the mount's handle, and SHALL keep reading document
versions 1 to 14; the field SHALL NOT change the document versions read.

#### Scenario: A host requires the exported layer

- **WHEN** a host reads the mount handle's API version
- **THEN** it is 33, and the document versions reported are 1 to 14
