## MODIFIED Requirements

### Requirement: The molejo adapter

The system SHALL provide `MolejoNode`, a flexible leaf adapter whose
`render()` returns a molejo `Shape` or `Sheet` authored with molejo's Python
constructors, validated by the adapter `namespace` mechanism
(`molejo`). The embedded document form SHALL be the object's own
serialization, and mesh evaluation SHALL be molejo's Python evaluator
over the spec plus the resolved port values — fixed declared
tessellation, parameter-independent vertex count and ordering. The
adapter SHALL surface molejo's own evaluation failures verbatim rather
than wrapping them silently.

#### Scenario: The backend object is the render contract

- **WHEN** a `MolejoNode.render()` returns an object outside the
  `molejo` namespace
- **THEN** namespace validation rejects it naming the node

#### Scenario: The mesh is molejo's evaluation

- **WHEN** a molejo leaf is evaluated at a bound snapshot
- **THEN** its mesh has exactly the vertex count molejo's declared
  tessellation implies and matches molejo's evaluation of the same
  spec and values

#### Scenario: A sheet of cloth follows the machine by its corner

- **WHEN** a `MolejoNode` renders a molejo `Sheet` whose corner is bound to
  ports a parent drives
- **THEN** the leaf travels in the document as the sheet's own serialization,
  its mesh and its solid at each instant are molejo's evaluation of it, and
  the spatial assertions hold it apart from the other parts as they hold a
  swept part
