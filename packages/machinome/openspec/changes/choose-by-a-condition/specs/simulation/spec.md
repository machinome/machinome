## ADDED Requirements

### Requirement: A conditional in a planned law or bound selects by its condition

A running law, a declared range's bound, a clocked bound and a clocked event
level MAY hold a conditional (`machinome.math.when` with a symbolic
condition). Its condition, a comparison, SHALL be a jump of the law like any
other comparison: located inside the tick or the request, recorded as a
crossing where crossings are recorded, and read at each piece's midpoint. On
each piece the law SHALL take the side its condition's branch chooses, and a
side not chosen SHALL raise nothing and contribute nothing on that piece.

A side whose quantity is affine in the sources on a piece SHALL be solved as
any affine quantity is, and a conditional over two affine sides SHALL be
classified affine; over a kinked side, kinked. A kink inside a side whose level
cannot be evaluated at a point SHALL cut nothing there. A selection that reads
a coordinate only in one side SHALL read it only on the pieces where that side
is chosen, and SHALL count it among the reads a block has on every piece only
when both sides read it or the condition does.

A planned law or bound that holds a jump inside a side of a conditional —
a comparison, `floor`, `ceil`, `sign` or `%` there, a nested conditional's
condition included — SHALL be refused with `UnsupportedLaw` when the machine is
built, naming the relation or the bound as authored, its declarer and the
coordinate, and saying that a side of a conditional cannot itself jump in a
planned law. A conditional in a condition SHALL be accepted. A commit law,
which is evaluated at a point and not planned, SHALL NOT be refused for it.

#### Scenario: The seat bound written with when

- **WHEN** an event-driven bench declares the bounds `when(lift >= 1, -TRAVEL,
  x)` and `when(lift >= 1, TRAVEL, x)` on its travel and is requested to slide
  with the lever down and then with it lifted
- **THEN** its stops, admitted travel and banks are those of the same bench
  declared with `x + (-TRAVEL - x) * (lift >= 1)` and `x + (TRAVEL - x) *
  (lift >= 1)`

#### Scenario: A running law whose unchosen side leaves its domain

- **WHEN** a running law is `when(feed < 0.05, sqrt(0.1 - feed), 0)` and a
  command moves `feed` from 0 to 0.2, past the point where the side not chosen
  takes the root of a negative
- **THEN** no tick is refused, and each tick's increment is the chosen side's
  change over its pieces, the jump at 0.05 subtracted as any jump is

#### Scenario: A jump inside a side is refused when the machine is built

- **WHEN** a running law or a clocked bound is `when(a > 0, floor(b), 0)` or
  `when(a > 0, when(b > 0, 1, 2), 0)`
- **THEN** building the simulation raises `UnsupportedLaw` naming the relation
  or bound, its declarer, the coordinate and the jump inside a side

#### Scenario: A conditional in a condition is accepted

- **WHEN** a running law is `when(when(a > 0, a, b) > 1, 2 * a, 0)`
- **THEN** the machine builds and runs
