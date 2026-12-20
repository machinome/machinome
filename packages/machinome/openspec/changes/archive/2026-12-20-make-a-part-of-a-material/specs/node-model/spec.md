## MODIFIED Requirements

### Requirement: Color declaration

A node's `color` SHALL name its surface. It SHALL accept a `SurfaceMaterial`
from `machinome.material`, `Color('#RRGGBB')` included; the choice
`machinome.math.when` returns over two surfaces or two `#RRGGBB` colours, or
the deprecated `machinome.color.color_when` returns, under the `state-color`
and `materials` capabilities; and, deprecated, a `#RRGGBB` string, which SHALL
mean `Color(string)`. Any other non-None value SHALL be refused: a `Material`
with `TypeError`, saying it is declared under another name, and a string that
is not six hexadecimal digits after `#` with `ValueError`, where it is written
— when the class that writes it is defined, at the line that assigns it, or
when a computed `color` returns it — rather than only on the OpenSCAD route.

A node's `color` remains one surface for the whole node and remains optional.
A **marking** declared on a rigid node under the `markings` capability carries
its own colour, validated in the same `#RRGGBB` form and rejected with the same
`ValueError`, and required rather than optional: a marking with no colour would
declare nothing. A marking's colour SHALL NOT change the node's own, SHALL stay
a string, and SHALL NOT be deprecated.

#### Scenario: Invalid color

- **WHEN** a node class declares `color = 'red'`
- **THEN** defining the class raises `ValueError` naming the colour

#### Scenario: A colour string still colours the part

- **WHEN** a node declares `color = '#222831'`
- **THEN** it is drawn and published exactly as `color = Color('#222831')`,
  its published colour is the string `#222831`, and a `FutureWarning` names
  the class statement once

#### Scenario: A marking's colour is separate from the node's

- **WHEN** a node declaring `color = Color('#222831')` carries a marking
  declaring `color = '#FFFFFF'`
- **THEN** the node's published colour is `#222831` and the marking's is
  `#FFFFFF`, and the marking's string warns nothing

#### Scenario: A conditional color preserves the same whole-node semantics

- **WHEN** a node's color is the supported two-color choice rather than a fixed hex
- **THEN** it colors that same node as a whole, inherits through uncolored descendants as before, and does not change fixed marking colors

#### Scenario: The choice when makes is accepted

- **WHEN** a node's `color` is `when(c, Color('#ff4b22'), Color('#682e2a'))`
  with a symbolic `c`
- **THEN** assembling and colorizing it succeeds exactly as for the same
  `color_when` call over the two strings, and publishes the same bytes
