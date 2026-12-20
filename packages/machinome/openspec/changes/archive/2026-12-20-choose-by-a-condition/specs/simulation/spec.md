## ADDED Requirements

### Requirement: A conditional in a planned law or bound selects by its condition

A running law, a declared range's bound and a clocked bound MAY hold a
conditional (`machinome.math.when` with a symbolic condition). A clocked event
level keeps its rule of exactly one jump, which a conditional's condition
beside the level's own comparison exceeds. Its condition, a comparison, SHALL
be a jump of the law like any
other comparison: located inside the tick or the request, recorded as a
crossing where crossings are recorded, and read at each piece's midpoint. On
each piece the law SHALL take the side its condition's branch chooses, and a
side not chosen SHALL raise nothing and contribute nothing on that piece.

A side whose quantity is affine in the sources on a piece SHALL be solved as
any affine quantity is, and a conditional over two affine sides SHALL be
classified affine; over a kinked side, kinked. A kink inside a side whose level
cannot be evaluated at a point SHALL cut nothing there. For the ordering of a
block a conditional SHALL read, on every piece, every coordinate its condition
or either of its sides reads: the union, as the viewer reads it, so that the
two runtimes accept and order the same blocks.

A running law, a `Follow` envelope or a clocked bound that holds a jump inside
a side of a conditional — a comparison, `floor`, `ceil`, `sign` or `%` there, a
nested conditional's condition included — SHALL be refused with
`UnsupportedLaw` when the machine is built, naming the relation or the bound as
authored, its declarer and the coordinate, and saying that a side of a
conditional cannot itself jump in a planned law. A conditional in a condition
SHALL be accepted. A commit law and a running machine's declared range bound,
which are evaluated at a point and not planned, SHALL NOT be refused for it: a
jump inside a side of one is admitted as any jump there already is.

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

#### Scenario: A block reads both sides of a conditional

- **WHEN** two running laws each read the other's coordinate in one side only
  of a conditional, on sides that are never chosen together
- **THEN** building the simulation refuses the block as a cycle the run cannot
  order, as the viewer refuses it

#### Scenario: A conditional in a condition is accepted

- **WHEN** a running law is `when(when(a > 0, a, b) > 1, 2 * a, 0)`
- **THEN** the machine builds and runs
