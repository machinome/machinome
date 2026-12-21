## MODIFIED Requirements

### Requirement: All normal consumers preserve bounded expression handling

Building, exporting, generating SCAD, collecting flexible parameters, inspecting
whether a value reads the machine's clock and reporting errors SHALL NOT materialize the fully expanded
tree of a shared framework expression. Publication SHALL account for the
reachable expressions and output slots together. SCAD output SHALL remain
bounded by the compact expressions it actually writes, even where separate
output sites carry separate self-contained copies.

Diagnostics SHALL bound the expression detail they produce before rendering
large text, rather than expanding a value and truncating afterward.

#### Scenario: The clock reaches a flexible part

- **WHEN** the position of a part a `rate=` relation moves, which reads the
  machine's clock, reaches a flexible port through shared intermediates
- **THEN** the build preserves the existing time-fed no-snapshot behavior and
  publishes the live flexible parameter without flattening its expression

#### Scenario: Unresolved driver is not mistaken for the clock

- **WHEN** a flexible port holds an unresolved driver-only expression on the
  SCAD snapshot path
- **THEN** the framework reports the existing binding error with bounded
  expression detail and does not silently omit the part as time-fed

#### Scenario: A diagnostic encounters a large shared expression

- **WHEN** an invalid use of a large shared expression must be reported
- **THEN** the error identifies the use and gives bounded expression detail
  without allocating the expression's fully expanded spelling

### Requirement: A symbolic value is the framework's own type

Every symbolic value the framework produces SHALL be an instance of
`machinome.expression_graph.GraphValue`, a class defined there once, whose
method resolution order contains no class defined in a `solid2` module:
a driver read in symbolic mode, a symbolic port value, every symbolic result
of `machinome.math`, of arithmetic on a framework symbolic value, and of a
law, rate, bound, chain or jump plan the simulation compiles. Importing `machinome.math` or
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

#### Scenario: A driver and math carry no SolidPython class

- **WHEN** a project reads a driver `crank` in symbolic mode and
  `machinome.math.sin(self.crank * 360)`
- **THEN** each is a `GraphValue` and no class in its MRO comes from a
  `solid2` module

#### Scenario: Importing the vocabulary imports no SolidPython

- **WHEN** a fresh interpreter imports `machinome.math` and
  `machinome.expression_graph`
- **THEN** no `solid2` module is among the imported modules

#### Scenario: Truth is refused without a TypeError

- **WHEN** a project writes `if self.crank < 0.5:` on a symbolic driver
- **THEN** `SymbolicTruthError` is raised naming the comparison with bounded
  detail, and an `except TypeError` around it does not catch it

#### Scenario: The refusal names when

- **WHEN** a project writes `x if self.crank < 0.5 else y` on a symbolic
  driver
- **THEN** the `SymbolicTruthError` message names
  `machinome.math.when(condition, something, otherwise)`

#### Scenario: Outputs do not change

- **WHEN** a model whose operations, flexible parameters, laws and bounds
  carry symbolic values is built, published and its SCAD written, before and
  after the type became the framework's own
- **THEN** its SCAD files, its operations' standalone serializations and its
  published document are byte-identical

## REMOVED Requirements

### Requirement: Rebinding an expression path uses current piece values

**Reason**: The searched stop inside a step, and the replay of a constraint's path prefix it rested on, go with the engine that integrated laws step by step: every machine is simulated by one engine that locates an event or a stop on a run's straight pieces in closed form, never by sampling a path.

**Migration**: Nothing replaces it for a model: a declared range or `Bound` is written as before and is a stop of the machine, which halts the signals its level reads.

### Requirement: Running Bound reads demand their actual motion paths

**Reason**: The bound search inside a step, whose reads this requirement fed with their motion paths, goes with the engine that integrated laws step by step; a bound of the one engine is located on a run's pieces in closed form.

**Migration**: Nothing replaces it for a model: a declared range or `Bound` is written as before and is a stop of the machine, which halts the signals its level reads.
