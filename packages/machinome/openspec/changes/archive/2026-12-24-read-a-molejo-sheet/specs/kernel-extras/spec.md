## MODIFIED Requirements

### Requirement: The CAD kernels are extras, not required dependencies

The framework's required dependencies SHALL NOT include a CAD kernel: neither
`cadquery`, `build123d`, `ocp-gordon`, `molejo`, `cadquery-ocp`,
`manifold3d` nor `solidpython2`, nor an engine or node distribution. Each
kernel SHALL be installed by an extra named by the last component of the
address of the module that needs it:

- `brep`, for the B-rep engine `machinome.engine.brep`: the distribution
  `machinome-engine-brep`, which requires the OCCT binding;
- `mesh`, for the mesh engine `machinome.engine.mesh`: the distribution
  `machinome-engine-mesh`, which requires `manifold3d`;
- `cadquery`, for `machinome.node.cadquery`: the distribution
  `machinome-node-cadquery`, which requires CadQuery and the B-rep engine;
- `build123d`, for `machinome.node.build123d`: the distribution
  `machinome-node-build123d`, which requires build123d, its `ocp-gordon`
  bound and the B-rep engine;
- `step`, for `machinome.node.step`: the distribution `machinome-node-step`,
  which requires `machinome-node-cadquery`, CadQuery and the B-rep engine;
- `molejo`, for `machinome.node.molejo`: the distribution
  `machinome-node-molejo`, which requires `molejo[brep]` and the B-rep engine;
- `openscad`, for the package `machinome.node.openscad`: the distribution
  `machinome-node-openscad`, which requires SolidPython;
- `solid2`, for `machinome.node.solid2`: the distribution
  `machinome-node-solid2`, which requires `machinome-node-openscad` and
  SolidPython;
- `jscad`, for `machinome.node.jscad`: the distribution `machinome-node-jscad`,
  which requires no Python package the core does not require (its renderer,
  the `jscad` command, is a Node program no pip extra installs);
- `stl`, for `machinome.node.stl`: the distribution `machinome-node-stl`, which
  requires trimesh, a required dependency of the core;
- `freecad`, for the package `machinome.node.freecad`: the distribution
  `machinome-node-freecad`, which requires the B-rep engine, `numpy` and
  `scipy` (its runtime, FreeCAD, is a program no pip extra installs, found
  through `MACHINOME_FREECAD_ROOT`);
- `blender`, for the package `machinome.node.blender`: the distribution
  `machinome-node-blender`, which requires trimesh and `numpy`, required
  dependencies of the core (Blender, the program that reads its files, is
  one no pip extra installs, found as `blender` on `PATH`);
- `all`, every extra above.

Every extra above but `all` SHALL require its distribution with the
compatible-release pin `~=<version>`, the version being the framework's own,
and each of those distributions SHALL require the framework with the same pin
and state its kernel: `machinome-engine-brep` the OCCT binding
`cadquery-ocp>=7.8.1,<7.9`, stated there and nowhere else;
`machinome-engine-mesh` `manifold3d`, unranged; each node distribution over
the B-rep engine its kernel and `machinome-engine-brep~=<version>`, and
`machinome-node-step` also `machinome-node-cadquery~=<version>`, whose module
it imports; `machinome-node-openscad` SolidPython; `machinome-node-solid2`
`machinome-node-openscad~=<version>`, whose modules it imports, and
SolidPython; `machinome-node-freecad` `machinome-engine-brep~=<version>`, whose
OCCT binding its package imports, with `numpy` and `scipy`;
`machinome-node-blender` `trimesh` and `numpy`. A distribution of the set SHALL declare every third-party package
its module imports directly, unranged when the framework pins the range.

Every node type of the table of supported node types SHALL have the extra of
its key, so the install line a refusal or a manifest names for a node type,
`machinome[<key>]`, is always one pip resolves, and each such extra SHALL
install the node type's distribution; the framework's distribution SHALL ship
no node type, so a bare install carries none. `machinome.node.jscad`,
`machinome.node.stl` and `machinome.node.blender` SHALL check no kernel and
refuse nothing at import.

Every kernel requirement SHALL keep the version range the framework required
before it became an extra, and a kernel named by two manifests SHALL carry the
same range in both, so installing several extras resolves one OCCT binding and
one SolidPython.
No node extra and no node distribution SHALL require the mesh engine: a B-rep
project needs it only for a mesh question, which it may never ask.

`watchdog`, `trimesh`, `numpy`, `scipy`, `shapely`, `rtree` and the other
dependencies the core imports SHALL stay required.

The extra that installs the development tools SHALL include `all`, and the
continuous integration SHALL install the repository's workspace from its
lock, whose default group installs that extra, so the framework's own suite
runs every kernel, both engines and every node package.

The installation page of the manual SHALL name, for each extra that installs a
distribution of the set, the distribution it installs.

#### Scenario: A bare install carries no kernel

- **WHEN** the framework's package metadata is read
- **THEN** its required dependencies name none of `cadquery`, `build123d`,
  `ocp-gordon`, `molejo`, `cadquery-ocp`, `manifold3d`, `solidpython2`,
  `machinome-engine-brep`, `machinome-engine-mesh` or a
  `machinome-node-<name>` distribution, and they still name `watchdog` and
  `trimesh`

#### Scenario: Each extra installs what its module needs

- **WHEN** the package metadata's extras are read
- **THEN** `brep`, `mesh`, `cadquery`, `build123d`, `step`, `molejo`,
  `openscad`, `solid2`, `jscad`, `stl`, `freecad`, `blender` and `all` are
  declared, `brep` requires `machinome-engine-brep~=<version>`, `mesh`
  `machinome-engine-mesh~=<version>`, and each of `cadquery`, `build123d`,
  `step`, `molejo`, `openscad`, `solid2`, `jscad`, `stl`, `freecad` and
  `blender` `machinome-node-<key>~=<version>`, with the framework's version
  and nothing else, `all` includes every one of them, every key of the table
  of supported node types is an extra, and the development extra includes
  `all`

#### Scenario: Each engine distribution requires the framework and its kernel

- **WHEN** the manifests of `machinome-engine-brep` and
  `machinome-engine-mesh` are read
- **THEN** each requires `machinome~=<version>` with the framework's
  version and `numpy`, the B-rep engine `cadquery-ocp>=7.8.1,<7.9` and the
  mesh engine `manifold3d`

#### Scenario: Each node distribution requires the framework, its kernel and the B-rep engine

- **WHEN** the manifests of `machinome-node-cadquery`,
  `machinome-node-build123d`, `machinome-node-step` and
  `machinome-node-molejo` are read
- **THEN** each requires `machinome~=<version>` and
  `machinome-engine-brep~=<version>` with the framework's version; the
  CadQuery package `cadquery==2.7.*`; the build123d package
  `build123d==0.10.*`, `ocp-gordon>=0.2.2,<0.3` and `numpy`; the STEP package
  `machinome-node-cadquery~=<version>`, `cadquery==2.7.*` and `numpy`; the
  molejo package `molejo[brep]>=0.2,<0.4` and `trimesh`; and none names
  `cadquery-ocp`, `machinome-engine-mesh` or `machinome[mesh]`

#### Scenario: Each node distribution over no B-rep engine requires the framework and what its module imports

- **WHEN** the manifests of `machinome-node-openscad`, `machinome-node-solid2`,
  `machinome-node-jscad`, `machinome-node-stl` and `machinome-node-blender`
  are read
- **THEN** each requires `machinome~=<version>` with the framework's version;
  the OpenSCAD package `solidpython2==2.1.*`; the solid2 package
  `machinome-node-openscad~=<version>` and `solidpython2==2.1.*`; the JSCAD
  package nothing more; the STL package `trimesh`; the Blender package
  `trimesh` and `numpy`, unranged; and none names an engine distribution or
  `machinome[mesh]`

#### Scenario: The ranges are the ones required before

- **WHEN** the extras' and the distributions' requirements are read
- **THEN** CadQuery is `==2.7.*` wherever it is named, build123d `==0.10.*`,
  `ocp-gordon` `>=0.2.2,<0.3`, molejo `molejo[brep]>=0.2,<0.4`, the OCCT
  binding `>=7.8.1,<7.9` and named only in `machinome-engine-brep`'s
  manifest, SolidPython `solidpython2==2.1.*` wherever it is named and nowhere
  in the framework's manifest, and `manifold3d` carries no range, as when it
  was required

#### Scenario: Continuous integration installs every kernel

- **WHEN** the CI workflow and the repository's lock are read
- **THEN** the `lint`, `test` and `browser-snapshot` jobs each run
  `uv sync --locked` at the repository root, and the lock holds every
  concrete requirement of the `all` extra, `manifold3d`, `cadquery-ocp`,
  `solidpython2`, both engine distributions and the ten node distributions
  among them

#### Scenario: The installation page names the extension distributions

- **WHEN** the manual's installation page is read
- **THEN** it names `machinome[brep]`, `machinome[mesh]`,
  `machinome[cadquery]`, `machinome[build123d]`, `machinome[step]`,
  `machinome[molejo]`, `machinome[openscad]`, `machinome[solid2]`,
  `machinome[jscad]`, `machinome[stl]`, `machinome[freecad]` and
  `machinome[blender]` and the distributions `machinome-engine-brep`,
  `machinome-engine-mesh`, `machinome-node-cadquery`,
  `machinome-node-build123d`, `machinome-node-step`, `machinome-node-molejo`,
  `machinome-node-openscad`, `machinome-node-solid2`, `machinome-node-jscad`,
  `machinome-node-stl`, `machinome-node-freecad` and `machinome-node-blender`
  they install

#### Scenario: The FreeCAD node distribution requires the framework and the B-rep engine

- **WHEN** the manifest of `machinome-node-freecad` is read
- **THEN** it requires `machinome~=<version>` and
  `machinome-engine-brep~=<version>` with the framework's version, `numpy`
  and `scipy`, unranged, and names neither `cadquery-ocp`, a FreeCAD
  distribution, `machinome-engine-mesh` nor `machinome[mesh]`

#### Scenario: The Blender node package checks nothing at import

- **WHEN** `machinome.node.blender` is imported where no `blender` command is
  on `PATH`
- **THEN** it imports, `BlenderNode` is defined, and no process is started
