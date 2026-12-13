## MODIFIED Requirements

### Requirement: A free joint owns six coordinates and floats a body

The system SHALL provide `Free(at=(0, 0, 0), angle_unit=None,
length_unit=None)`, exported from `machinome.motion.joints` beside the
one-coordinate pairs, for a body with no parent to be jointed to: a
walking robot's chassis, a floating platform, anything whose pose against
the world is stated rather than constrained. `angle_unit` and
`length_unit` SHALL be labels, as the `units` capability states; left out,
or given as `None`, they SHALL read back `'deg'` and `'mm'`. It SHALL be
declared as a
class attribute of the node it moves, exactly as every other joint is,
and SHALL occupy ONE position in the declaration order the joints
enumerator reports.

A `Free` SHALL own SIX coordinates: `roll`, `pitch` and `yaw`, each a
ROTATIONAL coordinate carrying `angle_unit`, and `x`, `y` and `z`, each a
TRANSLATIONAL coordinate carrying `length_unit`. Read on an instance, a
`Free` SHALL yield a view of those six from which each coordinate is
reachable by its own name, so `chassis.pose.roll` is that coordinate's
bound value slot exactly as `wheel.turn` is a `Revolute`'s. Assigning to
one of the six SHALL bind it through the one binding path every other
coordinate is bound through, and SHALL place the body. Assigning to the
`Free` itself SHALL be refused, naming the node, the joint and the six
coordinates.

A `Free` SHALL take NO `axis`: a free body turns about the three
directions of the frame it is stated in, which are not an author's
choice. A `Free` SHALL take NO `range`: a floating body has no travel to
bound. `at` SHALL mean what it means on every other joint — a point of
three components in the declaring body's REST frame, defaulting to that
body's own origin, resolved against the instance at realization — and
SHALL be the point the three rotations pass through.

Each of the six SHALL be an ORDINARY coordinate in every other respect:
reported by the port enumerator, bindable by hand, nameable as either end
of `drives`, readable by a driver or an expression, and published as an
ordinary operation value. A `Free` coordinate SHALL differ from any other
coordinate only in the NAME it is reached by, and in that it SHALL NOT be
reachable as a wiring keyword; see "A joint owns one or more coordinates,
and each is a port".

#### Scenario: A floating body is declared with one joint

- **WHEN** a chassis class declares
  `pose = Free(angle_unit=units.label.Label('deg'),
  length_unit=units.label.Label('mm'))`
- **THEN** the class carries that joint by name, the joints enumerator
  reports it as one entry, the port enumerator reports six coordinates,
  and no instance was constructed

#### Scenario: A free joint with no units reads its defaults

- **WHEN** a chassis class declares `pose = Free()`, or `pose =
  Free(angle_unit=None, length_unit=None)`
- **THEN** `pose.angle_unit` reads `'deg'`, `pose.length_unit` reads
  `'mm'`, the six coordinates carry them, and no warning is issued

#### Scenario: The six coordinates are read and bound by name

- **WHEN** a realized chassis binds `chassis.pose.roll = 12.0` and
  `chassis.pose.z = 165.0`
- **THEN** `chassis.pose.roll.value` reads `12.0` with the rotational
  domain and the declared angle unit, `chassis.pose.z.value` reads
  `165.0` with the translational domain and the declared length unit,
  `chassis.pose.x.value` is unbound, and a second instance reads its own
  six slots

#### Scenario: Binding the joint as a whole is refused

- **WHEN** a `simulate()` executes `self.chassis.pose = 12.0`
- **THEN** the binding is refused naming the node, the joint and the six
  coordinates, and the node carries no motion from it

#### Scenario: A free joint declares no axis and no range

- **WHEN** a class body writes `Free(axis=(0, 0, 1))` or
  `Free(range=(-10, 10))`
- **THEN** the declaration is refused, because a free body turns about
  three directions and has no travel to bound
