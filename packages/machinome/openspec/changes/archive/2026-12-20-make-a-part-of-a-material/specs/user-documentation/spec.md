## ADDED Requirements

### Requirement: Giving a part its material is documented

The manual SHALL have a how-to page on giving a part its material: a
`Material` and a `SurfaceMaterial` from `machinome.material` declared on a
part class under names the project chooses, one of each; glass seen through,
chrome over steel, paint, a film over glass; a look chosen by state under
`color` with `when`; what the browser viewer and OpenSCAD draw of a look; and
that a material is no part of a part's identity and that production does not
read it. The API reference SHALL document the three classes from their
docstrings, with Blender's parameter names and defaults. The tutorial's, the
README's and every other page's colour SHALL be written `Color('#RRGGBB')`,
the README's example staying the text of a tutorial module. The upgrading page
SHALL map `machinome.production.material` to `machinome.material` and a colour
string to `Color`. The publishing and compatibility pages SHALL state format 16
and the viewer API that reads it through the configuration's substitutions,
and the changelog's `Unreleased` section and the status page SHALL record the
change as unreleased. The Studio-owned API contract skill SHALL teach the same
spelling and SHALL name a colour string and the old import path only as
deprecated.

#### Scenario: A maker looks for glass

- **WHEN** a maker looks up how to make a part that can be seen through
- **THEN** the how-to shows `material = Material('glass', base_color=…,
  transmission_weight=1)` on the part class and says what the viewer draws

#### Scenario: The contract skill follows the framework

- **WHEN** the Studio's contract test reads the API skill
- **THEN** it finds `from machinome.material import`, `Material`,
  `SurfaceMaterial`, `Color(`, format 16 and API 34, and every colour string it
  shows under a node's `color` is named deprecated

## MODIFIED Requirements

### Requirement: The state color helper has one public contract

The public API reference SHALL document choosing a node's colour or surface by state with `machinome.math.when` over two `Color`s or `SurfaceMaterial`s from `machinome.material`, its finite zero/nonzero semantics, its same-body effect, its symbolic publication and its reset/restore/replay behaviour, and SHALL name `machinome.color.color_when(condition, *, on, off)` and `when` over two strings only as deprecated. The compatibility reference SHALL state the format/consumer requirement of a colour choice (14) and of a look (16), and distinguish visual selection from emitted light. Work after a released version SHALL be recorded as unreleased without restating the release as having this new capability. The Studio-owned API shop skill SHALL be synchronized with this public spelling and semantics before the coordinated feature is called complete.

#### Scenario: A maker finds a supported model spelling

- **WHEN** a maker looks up how to color a body from a state observation
- **THEN** the reference shows `when` over two `Color`s in `simulate()` and ordinary publication, with no host script or duplicate-body workaround

#### Scenario: Existing installed versions remain described honestly

- **WHEN** the new source capability has not been released
- **THEN** the changelog/status records it as unreleased with its required viewer capability, while released static-color behavior remains accurately described
