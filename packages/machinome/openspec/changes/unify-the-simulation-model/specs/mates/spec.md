## MODIFIED Requirements

### Requirement: A moving mate's range reads the assembly that declares it

Either side of a fresh Revolute or Prismatic mate freedom's range SHALL accept the existing Bound(expression, reads=(...)) vocabulary. The expression SHALL receive the generated joint's own coordinate first and declared reads in written order. Reads SHALL be checked within the assembly that declares the mate and resolved against that realized assembly when needed, including inherited declarations. Its axis, anchor, placement order and rest frame SHALL retain their existing meanings in the moving child's frame. This SHALL apply both to a written range pair and a pair returned by the existing whole-range function of the assembly; the function SHALL retain its once-per-instance timing. Read coordinates SHALL NOT be evaluated during child realization, so a valid read through a later declared sibling SHALL be supported. A reused existing joint SHALL retain its original class/site Bound declarer
scope; the attachment SHALL not make its Bounds assembly-scoped or change
the receiver or timing of its original argument functions. Non-mate joint
declarer scopes SHALL remain unchanged. Under a simulation such a bound SHALL
be a bound of the machine like every declared range: where the engine can
follow it, it SHALL halt the signals its level reads where the coordinate
reaches it, the clock going on, and where it cannot, it SHALL be judged where
a run ends and at each `sim.every` instant.

#### Scenario: The crank freedom reads its sibling pawl

- **WHEN** a Curta-shaped assembly states a revolute crank mate with an upper Bound reading its anti-reversal pawl's turn
- **THEN** the bound uses that assembly's pawl at evaluation, the own argument is the generated crank joint's coordinate, and a signal carrying the crank into the bound is halted there with status `blocked` while the clock goes on

#### Scenario: A range factory returns a Bound

- **WHEN** a mate's whole-range function returns a pair containing a Bound with declared assembly-scoped reads
- **THEN** the function runs once with the realized assembly, its returned reads receive the same scope and validity checks, and later bindings do not call the factory again

#### Scenario: A later sibling can be read

- **WHEN** a mate freedom's Bound names a coordinate on a sibling realized after the moving child
- **THEN** creating the child does not read the sibling's value and evaluation resolves it once the complete assembly exists

#### Scenario: Two assemblies keep independent bound reads

- **WHEN** two instances of an assembly have different pawl positions, including instances of a subclass inheriting the mate
- **THEN** each crank range reads its own assembly's pawl and no read cache or range metadata leaks between instances

#### Scenario: Invalid returned reads are refused

- **WHEN** a whole-range factory returns a Bound reading an out-of-scope declaration or the mate's own generated coordinate
- **THEN** the assembly is refused when that returned declaration becomes available, naming the mate and invalid read
