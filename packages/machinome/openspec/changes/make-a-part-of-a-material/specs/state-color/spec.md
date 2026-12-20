## MODIFIED Requirements

### Requirement: A model chooses a colour with when

`machinome.math.when(condition, something, otherwise)` over two colours SHALL
be the way a model chooses a node's colour by state, written with two `Color`s
from `machinome.material`. A plain-number condition SHALL return the chosen
`Color`. A symbolic condition SHALL return a two-colour choice assignable to
`color` with every behaviour this capability states: the same body, the
standing state, reset, restore and replay, and publication as
`{when, on, off}`, its sides the two colours' lower-case hex, the same bytes
`color_when` publishes for the same condition and colours written in lower
case. Unlike `color_when`, a plain-number condition that is not a number or is
infinite SHALL NOT be refused: it is not zero and SHALL choose `something`.

`when` over two six-digit `#RRGGBB` strings SHALL keep working, returning the
chosen string or the same choice, publishing the same bytes as before this
change, and SHALL warn with the `FutureWarning` of a colour string once at the
line that calls it (`materials` capability).

#### Scenario: The lamp written with when

- **WHEN** a lamp's `color` property returns `when(self.live.value > 0.5,
  Color('#ffe684'), Color('#b4b1a4'))` and is posed at observations 0, 1 and 0
  and published symbolically
- **THEN** its colours are `#b4b1a4`, `#ffe684` and `#b4b1a4`, and its
  published colour is the `{when, on, off}` object `color_when` publishes for
  the same lamp, byte for byte, in a document of version 14

#### Scenario: The lamp written with two strings

- **WHEN** the same property returns `when(self.live.value > 0.5, '#ffe684',
  '#b4b1a4')`
- **THEN** it publishes the same bytes and warns once at that line
