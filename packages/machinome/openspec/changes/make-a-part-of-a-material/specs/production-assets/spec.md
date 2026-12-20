## ADDED Requirements

### Requirement: Production takes the model's Material and computes nothing new from it

`Printed(material)` and `Sheet(material, *, thickness_mm)` SHALL accept and
require the one `Material` class of `machinome.material`, whichever import path
a project read it from. Production SHALL read a material's `name` and
`density_kg_m3` as before and SHALL compute nothing from its look: grouping,
stock, mass and findings SHALL give, for every material constructible before
`machinome.material` existed, what they gave before. Two materials SHALL be one
material for grouping only when they are equal, so two that differ only in look
remain separate lines, as two materials do. Production SHALL NOT read a node's
declared material. Its records SHALL describe a material by its class's module,
`machinome.material`, and all its fields.

#### Scenario: A production written before the move

- **WHEN** the production test project, importing `Material` from either path,
  computes its bill of materials, stock and mass
- **THEN** every line, quantity, mass and finding is the one it computed before
  the move

#### Scenario: A part's declared material is not production's

- **WHEN** a part declares `material = STEEL` and its production item is
  `Printed()`
- **THEN** the item's material is unknown, as `Printed()` declares

#### Scenario: Two looks of one name

- **WHEN** two items share geometry and are `Printed(Material('a'))` and
  `Printed(Material('a', base_color='#ff0000'))`
- **THEN** they remain separate lines
