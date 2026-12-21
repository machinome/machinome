## MODIFIED Requirements

### Requirement: Giving a part its material is documented

The manual SHALL have a how-to page on giving a part its material: a
`Material` and a `SurfaceMaterial` from `machinome.material` declared on a
part class under names the project chooses, one of each; glass seen through,
chrome over steel, paint, a film over glass; a lacquer as a surface's coat and
a cloth's sheen, by `coat_weight`, `coat_roughness`, `sheen_weight`,
`sheen_roughness` and `sheen_tint`; a look chosen by state under `color` with
`when`; what the browser viewer and OpenSCAD draw of a look, OpenSCAD drawing
no coat and no sheen; the surface a `BlenderNode` part shows from its file with
nothing written, what Python written on the part does to it, and what the
build says of what a file holds that a part cannot show; and that a material is
no part of a part's identity and that production does not read it. The page on
imported parts SHALL point a reader of its Blender section to that section. The
API reference SHALL document the three classes from their docstrings, with
Blender's parameter names and defaults. The tutorial's, the README's and every
other page's colour SHALL be written `Color('#RRGGBB')`, the README's example
staying the text of a tutorial module. The upgrading page SHALL map
`machinome.production.material` to `machinome.material` and a colour string to
`Color`. The publishing and compatibility pages SHALL state formats 16 and 17
and the viewer API that reads the latest through the configuration's
substitutions, and the changelog's `Unreleased` section and the status page
SHALL record the change as unreleased. The Studio-owned API contract skill
SHALL teach the same spelling, SHALL name the five coat and sheen parameters
and a Blender part's surface, and SHALL name a colour string and the old import
path only as deprecated.

#### Scenario: A maker looks for glass

- **WHEN** a maker looks up how to make a part that can be seen through
- **THEN** the how-to shows `material = Material('glass', base_color=…,
  transmission_weight=1)` on the part class and says what the viewer draws

#### Scenario: A maker looks for a lacquered paint

- **WHEN** a maker looks up how to give a painted part its clear coat
- **THEN** the how-to shows a `SurfaceMaterial` with `coat_weight` and says
  that the browser viewer draws it and OpenSCAD does not

#### Scenario: A maker's Blender part keeps its material

- **WHEN** a maker whose parts are objects of a Blender file looks up their
  materials
- **THEN** the how-to says that each part shows its object's material from the
  file with nothing written, that a colour or a surface written in Python takes
  its place, and what the build says when the file holds what a part cannot
  show

#### Scenario: The contract skill follows the framework

- **WHEN** the Studio's contract test reads the API skill
- **THEN** it finds `from machinome.material import`, `Material`,
  `SurfaceMaterial`, `Color(`, `coat_weight`, `sheen_tint`, format 17 and API
  36, and every colour string it shows under a node's `color` is named
  deprecated
