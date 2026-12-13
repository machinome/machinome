## MODIFIED Requirements

### Requirement: A nominal DXF artifact is built beside the solid

Each sheet leaf SHALL produce a DXF artifact of its profile during the build,
through the same artifact lifecycle that produces its STL and BREP: written
beside them, regenerated when stale, and not rewritten when current. The
DXF SHALL be in the build directory after every successful build of a model
that holds the sheet leaf, whether or not that build published a new
document, and SHALL stay there while the leaf is in the built model. A build
SHALL NOT take its published model as current while a sheet leaf's DXF is
missing or stale, and SHALL then write the DXF again without rewriting a
current STL or BREP. The build SHALL treat the sheet leaf's work as
skippable only when the DXF is current along with the other artifacts.

The DXF SHALL be nominal: the authored profile's boundary and holes at model
scale (millimeters), with no kerf or other machine compensation applied.
Circular and arc edges SHALL be preserved as arc entities, not tessellated
into polylines.

#### Scenario: A build produces the cut file

- **WHEN** a project containing a sheet leaf is built
- **THEN** a `.dxf` artifact for that leaf exists beside its `.stl`,
  containing the profile's outer boundary and holes

#### Scenario: The cut file outlasts every build

- **WHEN** a project whose model holds a sheet leaf is built with
  `machinome build` from an empty build directory, then again with nothing
  changed, then again after its source file's modification time has
  changed, then again with nothing changed
- **THEN** after each of those builds the leaf's `.dxf` is in the build
  directory

#### Scenario: A current DXF is not rewritten

- **WHEN** a sheet leaf is assembled and all its artifacts, the DXF
  included, are current
- **THEN** no artifact is rewritten

#### Scenario: A missing DXF alone forces regeneration

- **WHEN** a sheet leaf's STL and BREP are current but its DXF is absent
- **THEN** the build regenerates the DXF

#### Scenario: A build writes a lost cut file again

- **WHEN** a project whose model holds a sheet leaf has been built with
  `machinome build`, the leaf's `.dxf` is then deleted, and the project is
  built again
- **THEN** the `.dxf` is in the build directory after that build, and the
  leaf's `.stl` and `.brep` were not rewritten

#### Scenario: Arcs stay exact in the cut file

- **WHEN** a sheet leaf's profile contains a circular hole
- **THEN** the DXF represents it as a circle or arc entity at the modelled
  radius, not as a polyline approximation
