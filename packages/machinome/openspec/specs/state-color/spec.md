# State Color Specification

## Purpose

Select the existing body's unpowered/powered color from model state without changing its physical identity or introducing an appearance state machine.
## Requirements
### Requirement: A model selects between two fixed colors

The public helper `machinome.color.color_when(condition, *, on, off)` SHALL accept two required `#RRGGBB` strings and a finite numeric bool/real or supported framework symbolic scalar condition. Numeric zero SHALL select `off` and any other finite numeric value SHALL select `on`, returning the existing hex string. A symbolic input SHALL retain one condition graph and both validated strings without evaluating Python truth. Invalid colors, unsupported condition types and non-finite numeric conditions SHALL be refused by name. The result SHALL be assignable to the existing node `color` attribute; no new solid, model input or retained state SHALL be introduced.

#### Scenario: The same glass returns to its dark color

- **WHEN** an existing glass is assigned `color_when(energized > 0.5, on='#ffd978', off='#e5dfce')` at numeric observations 0, 1 and 0
- **THEN** its colors are exactly `#e5dfce`, `#ffd978` and `#e5dfce`, with the same body identity

#### Scenario: A symbolic observation stays deferred

- **WHEN** the same assignment is evaluated under ordinary symbolic driver publication
- **THEN** it retains the predicate and the two colors without `SymbolicTruthError` or a baked default color

#### Scenario: Invalid values do not become visual defaults

- **WHEN** either color is not a six-digit hex, or a numeric condition is NaN/infinite, or the condition has an unsupported type
- **THEN** the helper refuses it naming the invalid argument rather than selecting a fallback color

### Requirement: Color selection follows the standing model state

State-selected color SHALL be recomputed from the same numeric or symbolic model state that poses the node. Reset, restore and replay SHALL not require separate appearance state or host commands. Successful or failed symbolic publication SHALL leave the caller's prior numeric colors, state and pose standing. A color-only state change SHALL preserve geometry bytes, model references, piece identity, inventory and physical contract results for otherwise unchanged geometry.

#### Scenario: Reset and replay clear the lamp

- **WHEN** a sequence energizes a glass, clears the electrical observation on release or power loss, resets and replays, and restores a saved powered state
- **THEN** the same body's color follows those states identically on each replay and restore

#### Scenario: Publication is observational

- **WHEN** a numerically lit model is published, successfully or with a later deliberate publication failure
- **THEN** its prior lit color, bank and pose remain standing after publication exits

#### Scenario: The lamp changes look without changing the part

- **WHEN** the same glass changes only its color choice
- **THEN** its model path, mesh payload, printed-piece identity and physical assertions are unchanged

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

