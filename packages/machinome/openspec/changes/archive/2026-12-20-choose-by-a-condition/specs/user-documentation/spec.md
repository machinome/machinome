## ADDED Requirements

### Requirement: The conditional is documented with its limit

The API reference SHALL document `machinome.math.when(condition, something,
otherwise)` under the expression math, from its docstring: what counts as
true, the kinds it chooses between and what each refuses, that only the chosen
side counts wherever an expression is evaluated, that called with plain
numbers Python computes both arguments first, and that it chooses between
values and never which parts exist or what shape they have. The reference
SHALL say how it is published and that a document publishing one needs format
15 and the viewer API that reads it, through the configuration's
substitutions. The state-selected colour section SHALL teach `when` and name
`color_when` as deprecated in favour of it. The changelog's `Unreleased`
section and the status page SHALL record the new function and the deprecation. The
Studio-owned API contract skill SHALL teach the same spelling, kinds and
limits, and SHALL name `color_when` only as deprecated.

#### Scenario: A maker finds how to choose by state

- **WHEN** a maker looks up how to choose a value or a colour from a driver or
  an observation
- **THEN** the reference shows `when` imported from `machinome.math` with a
  bound and a colour example, and `color_when` appears only as deprecated

#### Scenario: The contract skill follows the framework

- **WHEN** the Studio's contract test reads the API skill
- **THEN** it finds `from machinome.math import when`, its signature, the
  format 15 requirement and `color_when` named as deprecated
