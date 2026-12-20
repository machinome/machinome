## ADDED Requirements

### Requirement: A model chooses a colour with when

`machinome.math.when(condition, something, otherwise)` over two six-digit
`#RRGGBB` strings SHALL be the way a model chooses a node's colour by state.
A plain-number condition SHALL return the chosen string. A symbolic condition
SHALL return the same two-colour choice `color_when` returns for the same
condition and colours, assignable to `color` with every behaviour this
capability states: the same body, the standing state, reset, restore and
replay, and publication as `{when, on, off}`. Unlike `color_when`, a
plain-number condition that is not a number or is infinite SHALL NOT be refused:
it is not zero and SHALL choose `something`.

#### Scenario: The lamp written with when

- **WHEN** a lamp's `color` property returns `when(self.live.value > 0.5,
  '#ffe684', '#b4b1a4')` and is posed at observations 0, 1 and 0 and published
  symbolically
- **THEN** its colours are `#b4b1a4`, `#ffe684` and `#b4b1a4`, and its
  published colour is the `{when, on, off}` object `color_when` publishes for
  the same lamp, byte for byte

### Requirement: color_when is deprecated and wraps when

`machinome.color.color_when(condition, *, on, off)` SHALL keep its signature,
its checks and its results, and SHALL issue one `FutureWarning` at the line
that called it, saying that it is deprecated, that it will be removed, and to
write `when(condition, on, off)` from `machinome.math` instead. After its own
checks it SHALL return what `when(condition, on, off)` returns. Every model
that calls it SHALL publish the same documents, byte for byte, as before this
change, and SHALL pose the same colours.

#### Scenario: The standard colour exports are unchanged

- **WHEN** the producer fixtures of `tests/color_project` are exported again
  after this change
- **THEN** each manifest and each model file has the bytes the export produced
  before the change, and each export warned once per calling line

#### Scenario: The deprecated call still refuses what it refused

- **WHEN** `color_when(float('nan'), on='#ffffff', off='#000000')` or
  `color_when(1, on='red', off='#000000')` is called
- **THEN** it raises the `ValueError` it raised before, after warning
