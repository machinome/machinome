## MODIFIED Requirements

### Requirement: Complete builds publish a viewer snapshot

The builder SHALL publish the versioned viewer snapshot named `viewer.json` in
the normal build directory only after the current project model has assembled
and every required STL artifact is current. The document SHALL declare
`format: "machinome-export"`, the version of the document's one form,
`version: 17`, and a `root` with the same observable schema and child-name
behavior as export `manifest.json`, and SHALL carry no `animation` object:
no `fps`, `frames` or `loop`. The root SHALL include node identity, type,
colour, `mtime`, serialized operations, child relationships, and
build-root-relative rigid-model paths. The shared format SHALL identify this
versioned tree-document schema without implying portability. The snapshot SHALL
be written after the model files it references, atomically, so that every path
it names is readable the moment the snapshot itself is. The build publication
SHALL remain non-portable: it SHALL NOT create an export-style `models/`
directory or copy models into one. Changes to the shared tree shape or operation
serialization are breaking and MUST bump `version` and update every producer and
consumer of the shared schema together.

When the serialized document contains a subexpression occurring more than
once, `viewer.json` SHALL carry the same ordered `bindings` table the export
manifest carries, under the same shared-subexpression and naming rules. When
it contains no such subexpression the key SHALL be absent.

`viewer.json` SHALL carry the same `machine` object, `drivers`, `states` and
`instructions` tables the export manifest carries, under the same rules,
whatever the built root declares, and its pose expressions SHALL be
expressions over the bank under the export requirement "The bank poses the
geometry". It SHALL carry no `program` key.

Because publication is decided by comparing the serialized document against the
one already published, the `bindings` table SHALL be ordered deterministically
for a given tree: rebuilding an unchanged model SHALL NOT republish merely
because its bindings were named or ordered differently. The `machine` object
and every name it mints SHALL be ordered deterministically for the same
reason.

A producer that writes a document whose version the installed viewer does not
report as one it renders SHALL WARN once, naming the version written, the
versions the installed viewer renders and the installed viewer's package
version, and SHALL publish the document anyway: the build, its artifacts and
a viewerless watch loop are unaffected by a browser that cannot render, and
the document's own refusal is the consumer's to make.

#### Scenario: A built model publishes its machine

- **WHEN** `machinome build <project>` completes a model, whether or not its
  tree declares a `State`
- **THEN** its `viewer.json` declares `version: 17`, carries a `machine`
  object, and carries no `program` key and no `animation` object

#### Scenario: A viewer that cannot read what was written

- **WHEN** `machinome build <project>` publishes a version 17 document in an
  installation whose viewer reports that it renders versions 1 to 16
- **THEN** the build completes, the document is published, and one warning
  names the version written, the versions the viewer renders and the viewer's
  package version

#### Scenario: An unchanged machine is not republished

- **WHEN** an unchanged model is built twice
- **THEN** the second build finds the serialized document equal to the
  published one — the `machine` object's ordering and its minted names
  included — and does not republish

#### Scenario: A complete model is built once
- **WHEN** `machinome build <project>` completes successfully
- **THEN** its `_build` directory contains `viewer.json` with the shared format
  and node fields, and each rigid model path resolves relative to that same
  published build directory

#### Scenario: A model with a motor is published

- **WHEN** `machinome build <project>` completes a model one of whose parts a
  `rate=` relation moves
- **THEN** its `viewer.json` carries no `animation` object, that part's
  placement reads the clock's name `time`, and no expression reads `$t`

#### Scenario: A model whose expressions repeat a subexpression

- **WHEN** `machinome build <project>` completes a model in which one
  subexpression appears in the operations of several nodes
- **THEN** its `viewer.json` carries a non-empty ordered `bindings` array,
  and holds that subexpression's text exactly once

#### Scenario: A model with nothing shared carries no bindings

- **WHEN** `machinome build <project>` completes a model whose expressions repeat
  no subexpression
- **THEN** its `viewer.json` has no `bindings` key

#### Scenario: An unchanged model is not republished for its bindings

- **WHEN** an unchanged model carrying bindings is built twice
- **THEN** the second build finds the serialized document equal to the
  published one and does not republish

#### Scenario: Linked names match the portable export

- **WHEN** the same attribute-linked assembly is published as a normal build
  and as a static export
- **THEN** `viewer.json` and `manifest.json` contain the same linked node names,
  operations, bindings, colour, `mtime`, and rigid/non-rigid tree structure
  while retaining their distinct model path roots

### Requirement: New documents carry the Machinome format identity

Every `viewer.json` and `manifest.json` published by Machinome 0.7 and later
SHALL carry `format: "machinome-export"`. No other document behavior or
version is changed by the product rename. A `format: "solid-node-export"`
document produced and committed by solid-node 0.6 and earlier SHALL NOT be
refused by the coordinated viewer for its format identity: it declares a
version earlier than the one form, and SHALL be refused by that version, as
every document of an earlier version is, saying that it is to be exported
again.

#### Scenario: Machinome publishes a build

- **WHEN** Machinome 0.7 or later completes a build or export
- **THEN** its document declares `format: "machinome-export"`

#### Scenario: A maker retains a committed 0.6 export

- **WHEN** the viewer opens a `solid-node-export` document a maker kept
- **THEN** it is refused by its version, saying it is to be exported again,
  and not by its format identity
