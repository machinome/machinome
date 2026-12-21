## MODIFIED Requirements

### Requirement: No node reads time

The system SHALL refuse a read of `time` on every node, the `AssemblyNode`
included: reading `self.time`, in `render()`, in `simulate()` or anywhere
else, SHALL raise `TypeError`, its message saying to write a signal and a
`rate=` — `on = Driver(default=1)` and `on.drives(part, rate=...)` — for a
part that moves as time passes. A model reads no time: every machine has a
clock, which a test reads and a model does not, and a part moves only
through the drivers, states, ports and relations its tree declares. Rigid
geometry therefore stays time-invariant, the precondition for STL caching
(ADR-003/008).

#### Scenario: Fusion cannot read time

- **WHEN** a `FusionNode` subclass reads `self.time` during `render()`
- **THEN** `TypeError` is raised, its message naming a signal and a `rate=`
  as what to write

#### Scenario: An assembly cannot read time

- **WHEN** an `AssemblyNode`'s `simulate()` rotates a child by
  `6 * self.time`
- **THEN** reading `self.time` raises `TypeError`, the message naming a
  signal and a `rate=` as what to write, and nothing is posed

## RENAMED Requirements

- FROM: `### Requirement: Animation-time access restrictions`
- TO: `### Requirement: No node reads time`
