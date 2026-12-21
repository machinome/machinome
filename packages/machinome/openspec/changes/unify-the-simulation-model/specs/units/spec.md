## MODIFIED Requirements

### Requirement: A label is published and printed as its text

Wherever the framework publishes a unit — the document's `drivers` and
`states` tables and each entry of the document's `machine.bounds` —
it SHALL publish the label's text, or `null` where there
is no unit, so that a published `unit` is always a string or `null`.
Wherever the framework prints a unit in a message — a range refusal, a
stop report, a constraint refusal, the identity listing a machine is
digested from — it SHALL print the label's text where it printed the
string. A document SHALL NOT change format or version because of a label.

#### Scenario: A label publishes its text

- **WHEN** a model whose driver states `unit=units.label.Label('digit')` is
  serialized
- **THEN** the driver's entry in the `drivers` table carries `"unit":
  "digit"`

#### Scenario: A range refusal prints the label

- **WHEN** a joint declared `Revolute(axis=(0, 0, 1), range=(0, 90),
  unit=units.label.Label('deg'))` is bound to `120`
- **THEN** the `JointRangeError` reads exactly as it reads for
  `unit='deg'`

### Requirement: A string and the label of the same text are indistinguishable

A model whose units are written as strings and the same model written with
`Label`s of the same texts SHALL be indistinguishable in every published
document, byte for byte; in which declarations are refused, and in the
exception kind and text of each refusal; and in what every message and
readout prints. The only differences SHALL be the `FutureWarning` each
string issues and what `.unit` (for `Free`, `.angle_unit` and
`.length_unit`) reads back: the string where a string was written, the
label where a label was.

#### Scenario: A string model and a label model publish the same document

- **WHEN** a root with drivers, ports and joints and a root with states
  and a bounded joint are each serialized once written with unit strings
  and once with `Label`s of the same texts
- **THEN** each pair of documents is byte-identical, and only the
  string-written roots issue warnings
