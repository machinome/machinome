## ADDED Requirements

### Requirement: The manual says a unit is a label

Every reader-facing page and public docstring that describes `unit=`,
`angle_unit=` or `length_unit=` SHALL say that a unit is a label: text the
framework prints beside the number and publishes, never used in a
calculation, so that nothing is converted because of it and a ratio or a
law is what converts. The manual SHALL teach the label as
`units.label.Label('...')` after `from machinome import units`, SHALL name
`from machinome.units.label import Label` for a module in which `units` is
already a name, SHALL say that a string is the deprecated spelling of the
same label, which warns and will be refused in the next version, and SHALL
say what a joint's or `Free`'s label is when none is written. The API
reference SHALL document `machinome.units.label.Label` beside `Layer` and
`App`, and SHALL state that `machinome.units` exports no name of its own.

No example a reader is shown — in a page, a tutorial module, a how-to's
example module, a docstring or the studio's shop skills — SHALL write a
unit as a string, except the one passage per document that shows the
deprecated spelling beside its warning. A joint whose label would only restate its default SHALL
be written without one. History SHALL NOT be rewritten: ADRs, release notes
and the released sections of the changelog keep the spelling they recorded.
The changelog's `Unreleased` section SHALL record the label, the deprecated
string and its warning, and the refusal of a unit of another type.

#### Scenario: A reader learns what a unit does

- **WHEN** a reader reads the tutorial chapter that introduces a driver, or
  the concept pages on values, joints and relations
- **THEN** each says the unit is a label printed beside the number and
  that nothing is converted, and none calls a port "unit-tagged" or reads
  a range or a mate's coordinate as a quantity in a physical unit

#### Scenario: No example teaches the string

- **WHEN** every `.rst` page under `docs/` outside `docs/adrs/`,
  `docs/releases/` and the changelog's released sections, every example and
  tutorial module under `docs/`, the public docstrings of the framework,
  and the studio's two shop skills are searched for a unit written as a
  string literal
- **THEN** none is found outside the passages that show the deprecated
  spelling beside its warning

#### Scenario: A reader whose module binds `units` finds the other import

- **WHEN** a reader's class body already declares `units = State(...)`
- **THEN** the manual tells them to write `from machinome.units.label
  import Label` and `unit=Label('digit')`
