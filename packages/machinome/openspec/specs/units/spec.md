# units Specification

## Purpose
TBD - created by archiving change write-a-unit-as-a-label. Update Purpose after archive.
## Requirements
### Requirement: The units package and its label module

The system SHALL provide a package `machinome.units` whose submodules group
units by what they are. It SHALL have the submodule
`machinome.units.label`, which SHALL export `Label` and no other public
name. Importing `machinome.units` SHALL load its submodules, so that
`units.label.Label` resolves after `from machinome import units`, and the
package SHALL export no name of its own: reading `Label`, or any other name
a submodule defines, off `machinome.units` SHALL raise `AttributeError`, so
there is exactly one import path for each name. `machinome` itself SHALL
NOT export `units`' names. `machinome.units.label` SHALL import no other
module of machinome, and the package SHALL be shipped in the core
distribution.

#### Scenario: The label is reached through the package

- **WHEN** a project writes `from machinome import units` and then
  `units.label.Label('digit')`
- **THEN** the name resolves to the class `machinome.units.label` defines,
  and constructing it needs no other import

#### Scenario: The label is imported from its module

- **WHEN** a project whose class body binds the name `units` writes
  `from machinome.units.label import Label`
- **THEN** `Label` is the same class `units.label.Label` names

#### Scenario: The package exports no name of its own

- **WHEN** a consumer reads `Label` off `machinome.units`, or writes
  `from machinome.units import Label`
- **THEN** `AttributeError` or `ImportError` is raised, and the submodule
  path is the only path

#### Scenario: The core distribution ships the package

- **WHEN** the core distribution's wheel is built
- **THEN** it contains `machinome/units/__init__.py` and
  `machinome/units/label.py`

### Requirement: A label is text printed beside a number

`Label(text)` SHALL be a label: text the framework prints beside a number
and publishes beside it, and never uses in a calculation. Nothing SHALL be
converted because of a label. `text` SHALL be a non-empty string; a
`Label` of anything else, the empty string included, SHALL be refused
where it is made with `TypeError`, naming the value and, for the empty
string, saying to leave the unit out. A label SHALL never change once
made and SHALL read its text back as `.text`.

Two labels SHALL be equal when their texts are equal. For as long as a
string is accepted where a unit is taken, as the deprecated spelling of a
label, a label SHALL be equal to a string of the same text, from either
side of `==` and `!=`, with a hash equal to that string's.
`str()` of a label, and a label formatted into a message, SHALL be its
text, under a format specification as that text would be (`f'{unit:>5}'`
reads `'  deg'` for `Label('deg')`); its `repr` SHALL be `Label('<text>')`. A label SHALL survive
`copy.copy`, `copy.deepcopy` and pickling as a label of the same text.

#### Scenario: Labels compare by their text

- **WHEN** `Label('deg')` is compared with `Label('deg')`, with `'deg'`,
  and with `Label('degrees')`
- **THEN** the first two comparisons are true and the third false,
  `'deg' == Label('deg')` is true with the string on the left, `!=` gives
  the opposite of each, and `hash(Label('deg')) == hash('deg')`, so a `set`
  or a `dict` holding `'deg'` and `Label('deg')` holds one entry

#### Scenario: A label prints its text

- **WHEN** a message is formatted as `f'{value} {unit}'` with
  `unit = Label('digit')`
- **THEN** it reads `3 digit`, and `repr(unit)` reads `Label('digit')`

#### Scenario: An empty label is refused

- **WHEN** a project writes `Label('')`, `Label(None)` or `Label(3)`
- **THEN** each is refused with `TypeError` naming the value, and the
  first says to leave the unit out

#### Scenario: A label cannot be changed

- **WHEN** code assigns to `.text` of a label
- **THEN** the assignment is refused and the label keeps its text

### Requirement: Every declaration that takes a unit takes a label

`Driver(unit=)`, `State(unit=)`, `Port(unit=)`, `RotationalPort(unit=)`,
`TranslationalPort(unit=)`, `SignalPort(unit=)`, `Revolute(unit=)`,
`Prismatic(unit=)`, `Orbit(unit=)`, a `Revolute` or `Prismatic` given as a
mate's freedom, and `Free(angle_unit=, length_unit=)` SHALL each accept a
`Label`, a string, or `None`. A declaration SHALL read back as `.unit`
(for `Free`, `.angle_unit` and `.length_unit`) exactly what was written: a
`Label` as that label, a string as that string. A declaration written with
no unit, or with `None`, SHALL read back its default: `None` for a
`Driver`, a `State` and a port; the string `'deg'` for a `Revolute` and an
`Orbit`; the string `'mm'` for a `Prismatic`; the strings `'deg'` and
`'mm'` for `Free`'s two. `Free`'s signature SHALL take `angle_unit=None,
length_unit=None`, `None` standing for those defaults.

A unit that is neither `None`, a string nor a `Label` SHALL be refused
where the declaration is made, with `TypeError` naming the declaration's
kind, the keyword and the value, and saying to write a `Label` or to leave
the unit out.

The coordinate a joint, a mate or a derived coordinate owns SHALL carry its
unit as the declaration it comes from carries it, a label or a string.

#### Scenario: A driver takes a label

- **WHEN** a root declares
  `digit = Driver(default=0, range=(0, 9), unit=units.label.Label('digit'))`
- **THEN** `type(root).digit.unit` is that label, equal to `'digit'`, and no
  warning is issued

#### Scenario: Each declaration kind takes a label

- **WHEN** a class declares a `State`, each port kind, a `Revolute`, a
  `Prismatic`, an `Orbit`, a `Free` with both units, and a mate whose
  `Revolute` freedom states a unit, each with a `Label`
- **THEN** each reads its label back, each coordinate the port enumerator
  reports carries that label, and no warning is issued

#### Scenario: A default reads back as a string

- **WHEN** a class declares `Revolute(axis=(0, 0, 1))`,
  `Prismatic(axis=(1, 0, 0))`, `Orbit(axis=(0, 0, 1), carries=(5, 0, 0))`,
  `Free()`, `Free(angle_unit=None, length_unit=None)` and
  `Driver(default=0)`
- **THEN** they read back the strings `'deg'`, `'mm'`, `'deg'`, `'deg'` and
  `'mm'`, `'deg'` and `'mm'`, and `None`, and no warning is issued

#### Scenario: A unit of another type is refused

- **WHEN** a class body writes `Driver(default=0, unit=3)` or
  `Revolute(axis=(0, 0, 1), unit=b'deg')`
- **THEN** the declaration raises `TypeError` naming `Driver` or
  `Revolute`, `unit`, and the value, and saying to write
  `unit=units.label.Label(...)` or to leave the unit out

### Requirement: A string is a label written the deprecated way

A string given where a declaration takes a unit SHALL behave in every
respect as `Label` of the same text, and SHALL be accepted.
Each such declaration SHALL issue one `FutureWarning`, for each keyword
given a string, whose text for a non-empty string `<text>` given as
`<keyword>` SHALL be exactly:

    <keyword>='<text>' is a string. Write <keyword>=units.label.Label('<text>') to keep it as the label it is. A string will be refused in the next version.

with `'<text>'` written as Python writes the string's `repr`. For an empty
string given to a `Driver`, a `State` or a port, the text SHALL be exactly:

    <keyword>='' is an empty string. Leave <keyword> out to show no unit. A string will be refused in the next version.

and for an empty string given to a joint or to `Free`, whose default is a
unit, exactly:

    <keyword>='' is an empty string. Leave <keyword> out to show '<default>', the default of a <Kind>, or write <keyword>=units.label.Label('...'). A string will be refused in the next version.

The warning SHALL name the file and line of the statement that makes the
declaration, which is a project's line for every declaration kind: a
`Driver` or a `State`, a port, a joint written in a class body, at a
declaration site or as a mate's freedom, and `Free`; a declaration made in
a project's own function is named at that function's line, and a project's
subclass of a declaration kind at the line that constructs it. A construction the
framework makes itself — the coordinate a joint, a mate, a `Free` or a
derived coordinate builds from a unit, the joint a mate installs from its
freedom, a node package building a declaration — SHALL NOT warn. A
declaration written with no unit or with a `Label` SHALL NOT warn. Under
Python's default warning filters a line that runs more than once SHALL
show each of its warnings once.

#### Scenario: A string warns at the author's line

- **WHEN** a module's class body writes, on line 101,
  `digit = Driver(default=0, range=(0, 9), unit='digit')` and the module is
  imported
- **THEN** one `FutureWarning` is issued with filename that module's file,
  line 101, and the text `unit='digit' is a string. Write
  unit=units.label.Label('digit') to keep it as the label it is. A string
  will be refused in the next version.`, and `type(root).digit.unit` is the
  string `'digit'`

#### Scenario: Every declaration kind warns at the author's line, once

- **WHEN** a class body writes a string unit on a `State`, on each port
  kind, on a `Revolute`, a `Prismatic` and an `Orbit`, on a joint passed at
  a declaration site, on a `Revolute` and on a `Prismatic` given as a
  mate's freedom, and on each of `Free`'s two keywords, one declaration to
  a line
- **THEN** exactly one `FutureWarning` is issued per string given, each
  naming the test module's file and the line of its declaration, and none
  is issued for the coordinates and joints the framework builds from them

#### Scenario: A project helper's declaration warns at the helper's line

- **WHEN** a project module defines a function whose body declares
  `Revolute(axis=(0, 0, 1), unit=unit)` from its string argument, and a
  class body calls it with `'deg'`
- **THEN** one `FutureWarning` is issued naming the helper's file and the
  line of the `Revolute(...)` in its body

#### Scenario: A project subclass of a joint warns where it is constructed

- **WHEN** a project defines a subclass of `Revolute` with its own
  `__init__` that calls `super().__init__(..., unit=unit)`, and a class
  body constructs it with `unit='deg'`
- **THEN** one `FutureWarning` is issued naming the line of the class body
  that constructs it, not a line of the subclass's `__init__`

#### Scenario: A line run twice warns once

- **WHEN** a function whose one line declares `Driver(default=0,
  unit='deg')` is called twice under Python's default warning filters
- **THEN** one warning is shown

#### Scenario: An empty string keeps working

- **WHEN** a class body writes `wave = Driver(default=0.0, range=(0.0, 1.0),
  unit='')` and `SignalPort(unit='')`
- **THEN** each declaration is made, reads back `''`, publishes `''`, and
  issues the empty-string warning saying to leave `unit`
  out

#### Scenario: A string and its label are one label

- **WHEN** a derived coordinate's terms are a joint stating `unit='deg'` and
  a joint stating `unit=units.label.Label('deg')`
- **THEN** the derived coordinate is accepted and carries a unit equal to
  `'deg'`

### Requirement: Labels are compared by their text where the framework compares units

Where the framework compares two units — the terms of one derived
coordinate, a range constraint an assembly states on a descendant's joint
against that joint, and a bound's read against the coordinate it reads —
it SHALL compare them as labels, by their text, whether each was written as
a string or as a `Label`. Two units of different text SHALL be refused with
the same exception kind and the same message text whichever way each was
written, a label printing its text where a string prints itself.

#### Scenario: Two spellings stay refused

- **WHEN** a derived coordinate's terms state `units.label.Label('deg')` and
  `'degrees'`
- **THEN** class definition raises the `TypeError` it raises for `'deg'`
  and `'degrees'`, with the same text: `... states the unit 'deg'
  and ... states 'degrees', so the two cannot be terms of one derived
  coordinate. Convert with a relation, whose ratio is the conversion.`

#### Scenario: One spelling stays accepted

- **WHEN** a derived coordinate's terms state `Label('deg')` and
  `Label('deg')`, or `'deg'` and `Label('deg')`
- **THEN** the derived coordinate is accepted

### Requirement: A label is published and printed as its text

Wherever the framework publishes a unit — the document's `drivers` and
`states` tables, each joint coordinate's entry of a running document's
`program.coordinates`, and each entry of a clocked document's
`clocked.bounds` — it SHALL publish the label's text, or `null` where there
is no unit, so that a published `unit` is always a string or `null`.
Wherever the framework prints a unit in a message — a range refusal, a
stop report, a constraint refusal, the identity listing a running program
is digested from — it SHALL print the label's text where it printed the
string. A document SHALL NOT change format or version because of a label.

#### Scenario: A label publishes its text

- **WHEN** a model whose driver states `unit=units.label.Label('digit')` is
  serialized
- **THEN** the driver's entry in the `drivers` table carries `"unit":
  "digit"`

#### Scenario: A range refusal prints the label

- **WHEN** a posed joint declared `Revolute(axis=(0, 0, 1), range=(0, 90),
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

- **WHEN** a posed root with drivers, ports and joints, a running root
  whose bank holds joint coordinates, and a clocked root with states and a
  bounded joint are each serialized once written with unit strings and
  once with `Label`s of the same texts
- **THEN** each pair of documents is byte-identical, and only the
  string-written roots issue warnings

