## ADDED Requirements

### Requirement: The STEP module runs on OCP 8.0 as well as on its declared binding

The module `machinome.node.step`, which holds `StepNode` and `StepAssembly`,
SHALL keep the declared OCCT binding and CadQuery range the `kernel-extras`
capability states, and SHALL also import and read a STEP document where the
installed binding is OCP 8.0, which the framework does not declare.

On the declared binding the module's parts, assemblies, placements, colours,
inventories and messages SHALL be those it gave before this requirement.

#### Scenario: A STEP document is read on OCP 8.0

- **WHEN** a `StepNode` selects a product of a STEP document, and a
  `StepAssembly` reads the document's products and placements, where the
  installed binding is OCP 8.0
- **THEN** the part's shape and the assembly's products and placements are
  returned, with no import or binding error

#### Scenario: The inventory reads the same box

- **WHEN** a `StepNode` names a product the document lacks, on the declared
  binding
- **THEN** the inventory it raises states each product's box with the same
  numbers as before
