## MODIFIED Requirements

### Requirement: A symbolic value is the framework's own type

Every symbolic value the framework produces SHALL be an instance of
`machinome.expression_graph.GraphValue`, a class defined there once, whose
method resolution order contains no class defined in a `solid2` module:
animation time where it is not bound, a driver read in symbolic mode, a
symbolic port value, every symbolic result of `machinome.math`, of arithmetic
on a framework symbolic value, and of a law, bound, chain, jump plan or
profile contact the simulation compiles. Importing `machinome.math` or
`machinome.expression_graph` SHALL NOT import SolidPython.

The value SHALL support, with a framework symbolic value or a plain number on
either side, `+`, `-`, `*`, `/`, `%`, `**` (published as `^`), the six
comparisons, unary `-` and `abs()`, each producing a framework symbolic value
whose evaluation follows the operation in its written operand order; and
`float()` of a value with no free input. It SHALL NOT be iterable or hashable,
and unary `+` SHALL raise `TypeError`. Asking for its truth SHALL raise
`machinome.expression_graph.SymbolicTruthError`, a subclass of `Exception`
that is not a `TypeError`, whose message identifies the value with bounded
detail and names, as the remedy, choosing between two values with
`machinome.math.when(condition, something, otherwise)`, composing with
`machinome.math` (`min`, `max`, `clamp`, `sign`), or binding the drivers
first.

Its `str()` and `value` SHALL be the framework's compact closed scalar text,
the same text the framework emitted for the same construction before this
type had its own class; consequently a standalone operation serialization, a
generated SCAD file, an identity derived from that text, and a published
document SHALL be byte-identical to what the same model produced before, and
the document version SHALL NOT change because of the type.

#### Scenario: Time and math carry no SolidPython class

- **WHEN** a project reads unbound `self.time`, a driver in symbolic mode, and
  `machinome.math.sin(self.time * 360)`
- **THEN** each is a `GraphValue` and no class in its MRO comes from a
  `solid2` module

#### Scenario: Importing the vocabulary imports no SolidPython

- **WHEN** a fresh interpreter imports `machinome.math` and
  `machinome.expression_graph`
- **THEN** no `solid2` module is among the imported modules

#### Scenario: Truth is refused without a TypeError

- **WHEN** a project writes `if self.time < 0.5:` on a symbolic time
- **THEN** `SymbolicTruthError` is raised naming the comparison with bounded
  detail, and an `except TypeError` around it does not catch it

#### Scenario: The refusal names when

- **WHEN** a project writes `x if self.time < 0.5 else y` on a symbolic time
- **THEN** the `SymbolicTruthError` message names
  `machinome.math.when(condition, something, otherwise)`

#### Scenario: Outputs do not change

- **WHEN** a model whose operations, flexible parameters, laws and bounds
  carry symbolic values is built, published and its SCAD written, before and
  after the type became the framework's own
- **THEN** its SCAD files, its operations' standalone serializations and its
  published document are byte-identical
