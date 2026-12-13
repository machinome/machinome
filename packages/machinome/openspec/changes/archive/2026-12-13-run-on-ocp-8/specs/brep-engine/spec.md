## ADDED Requirements

### Requirement: The engine runs on OCP 8.0 as well as on its declared binding

The engine SHALL keep the declared OCCT binding the `kernel-extras`
capability states, and SHALL also import and run its operations where the
installed binding is OCP 8.0, which the framework does not declare.

On the declared binding the engine's results, its errors and the bytes of
every artifact it writes SHALL be those it gave before this requirement.

#### Scenario: The engine's operations give results on OCP 8.0

- **WHEN** the engine is imported where the installed binding is OCP 8.0,
  and a characterization fixture's solid is measured, intersected with
  another, fused, bounded and given its face boxes
- **THEN** each operation returns its result, a volume, a common, a fusion,
  an optimal box and an `(F, 2, 3)` face-box array, with no import or
  binding error

#### Scenario: On the declared binding nothing changes

- **WHEN** the engine's characterization fixtures are built and measured on
  the declared binding
- **THEN** every `.brep` and `.stl` SHA-256, volume, solid count, optimal
  bounding box and per-face box array digest is the one recorded before

#### Scenario: A void box is refused as before

- **WHEN** `bounds` is asked of an empty compound, whose box is void, on the
  declared binding
- **THEN** the kernel's `Standard_ConstructionError` is raised, as before
