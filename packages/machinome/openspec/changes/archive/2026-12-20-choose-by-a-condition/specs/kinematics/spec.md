## ADDED Requirements

### Requirement: A conditional chooses one of two values, and only the chosen one counts

`machinome.math` SHALL export `when(condition, something, otherwise)`, whose
three parameters are positional only. It SHALL choose `something` when the
condition is not zero and `otherwise` when it is zero; a condition that is not
a number (NaN) or is infinite is not zero and SHALL choose `something`.

With a plain-number condition (a `bool` or a real number) `when` SHALL return
the chosen value itself, unchanged. With a symbolic condition it SHALL return
a symbolic value that chooses when it is evaluated, and SHALL NOT ask Python
for the condition's truth. A condition that is a declared parameter or a
formula over declared parameters SHALL be refused with `TypeError`, as a
comparison of declarations is today; any other condition SHALL be refused with
`TypeError` naming it.

The two values SHALL be of one kind, checked whatever the condition chooses:

- two scalars: plain numbers (`int` or `float`, not `bool`) or symbolic
  scalars, in any mixture;
- two declared quantities or formulas, or one of them and a plain number,
  where the parameter algebra allows the two in one sum: equal dimensions, or
  either unchecked; a mismatch SHALL raise `DimensionError` naming both;
- two six-digit `#RRGGBB` strings, whose result a node's `color` accepts: the
  chosen string for a plain-number condition, and the two-colour choice of the
  `state-color` capability for a symbolic one; a string that is not six-digit
  hex SHALL raise `ValueError` naming the argument.

Values of two different kinds, a `bool`, a sequence, `None` and any other
value SHALL be refused with `TypeError` naming them. A symbolic condition with
a declared quantity or formula SHALL be refused as any other call mixing the
two is. A symbolic condition over a colour that is itself chosen by a symbolic
condition SHALL be refused with `TypeError`.

Wherever the symbolic value is evaluated — by the framework in Python, by the
running and event-driven engines, by the browser viewer and by OpenSCAD — the
result SHALL be the chosen side's value, and a side not chosen SHALL raise
nothing and contribute nothing to the result, whatever it holds: a square root
of a negative, a division by zero, an inverse sine out of range. That SHALL
hold where the side's subexpressions are published once in the document's
`bindings` table and evaluated before the conditional is.

Called with plain numbers, Python computes `something` and `otherwise` before
`when` receives them, as for any function, so a side that cannot be computed
raises there whether it is chosen or not; the manual SHALL say so. That
includes a model's own code wherever the framework runs it on numbers: a
model posed at its drivers' values, and a machine's laws and bounds computed
at its starting state when the simulation is built. A side that cannot be
computed at that state therefore refuses the model there, chosen or not; a
side that can be computed and gives not-a-number or an infinity does not, and
its value never reaches the result. No existing function of `machinome.math`
changes what it returns or raises.

#### Scenario: Plain numbers are computed before when sees them

- **WHEN** `when(x > 0, sqrt(x), 0)` is called with the plain number `x = -4`
- **THEN** it raises what `sqrt(-4)` raises, as before this change

#### Scenario: A machine whose unchosen side cannot be computed at its start

- **WHEN** a running machine's law is `when(a > 1, 1 / a, 0)` and `a` starts
  at 0
- **THEN** building its simulation raises the division by zero, as the same
  law written without `when` would

#### Scenario: The seat line chooses its stop

- **WHEN** a bound is written `lambda x, h: when(h >= 1, -TRAVEL, x)` and
  evaluated with `h` at 0 and at 1
- **THEN** it is `x` at 0 and `-TRAVEL` at 1, numerically and through the
  symbolic value

#### Scenario: A plain condition returns the chosen object

- **WHEN** `when(True, a, b)` is called with `a` a symbolic value and `b` a
  number
- **THEN** the result is `a` itself and no new symbolic value is built

#### Scenario: The side not chosen does not count

- **WHEN** `when(x > 0, sqrt(x), 0)` is published for a symbolic `x` and
  evaluated at `x = -4` by the framework, the viewer and OpenSCAD
- **THEN** each gives 0, with no error and no not-a-number

#### Scenario: A shared subexpression of an unchosen side

- **WHEN** a side not chosen holds a subexpression the document publishes once
  in `bindings`, and that subexpression divides by zero at the evaluated point
- **THEN** the result is the chosen side's value and no evaluator raises

#### Scenario: Kinds must match

- **WHEN** `when(c, length, 0.0)` is written in a class body with `length` a
  `Length`, or `when(c, 1.0, '#ff0000')`, or `when(c, True, False)`
- **THEN** the first raises `DimensionError` and the other two `TypeError`,
  whatever `c` is

#### Scenario: A declaration is not a condition

- **WHEN** a class body writes `when(flag, a, b)` with `flag` a `Flag`, or
  `when(length, a, b)` with `length` a `Length`
- **THEN** it raises `TypeError` saying a condition on a declaration belongs
  where the declaration is a value

#### Scenario: A colour choice by state

- **WHEN** a node's `color` is `when(self.live.value > 0.5, '#ff4b22',
  '#682e2a')` under a numeric and under a symbolic observation
- **THEN** the numeric result is one of the two strings and the symbolic one is
  the same two-colour choice `color_when` gives for the same arguments

### Requirement: The parity corpus pins the conditional

The cross-runtime parity corpus SHALL carry cases whose published expressions
hold the conditional: over animation time and over a driver; a condition that
is not a comparison; a conditional nested in a side and one nested in a
condition; and a subexpression of a side that the document publishes once in
`bindings`. A side not chosen that cannot be computed has no producer value in
plain Python and SHALL be pinned instead by tests that evaluate the published
text in the framework and in the viewer against the chosen side's value. The
corpus cases SHALL be added as a tree beside the
existing ones, changing no case already pinned. The checks that say every
emitted builtin is covered SHALL also refuse a corpus that carries no
conditional.

#### Scenario: The conditional is pinned

- **WHEN** the parity fixture is regenerated
- **THEN** it carries conditional cases with producer values, every case the
  previous fixture carried keeps its key and its expected value, and removing
  the conditional tree makes the coverage check fail naming the conditional
