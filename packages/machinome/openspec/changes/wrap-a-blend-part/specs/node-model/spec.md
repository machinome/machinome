## MODIFIED Requirements

### Requirement: A source-bound leaf names its missing file

A leaf adapter whose part comes from a file outside Python — `StlNode`
(`stl_source`), `StepNode` (`step_source`), `JScadNode` (`jscad_source`),
`OpenScadNode` (`scad_source`) and `BlenderNode` (`blend_source`) — SHALL
refuse to construct when the file it declares is not there, and the refusal
SHALL name the declaring class, the attribute and the value declared on it,
and the absolute path the framework resolved that value to.

Every one of these adapters SHALL also refuse to construct when its source
attribute names no file — left at the adapter's `None`, or declared as an
empty string — and SHALL refuse it in ONE shape: `ValueError`, naming the
class, the attribute and the module defining the class, saying that the
attribute is not declared or names no file, and raised before the
declaration is resolved, before anything is read from it and before any
process is started for it. `require_source_file` in
`machinome.node.sources` SHALL make this refusal, so a leaf written outside
the core that resolves its declaration through it refuses an undeclared
source in the same shape.

The refusal SHALL happen when the node is CONSTRUCTED: the same moment at
which a subclass declaring no source file at all is already refused, and the
moment at which the declaration can first be judged. A class body that writes
a child declaration constructs nothing, so declaring such a leaf inside
another node's body SHALL NOT itself fail; the failure arrives when the
parent is instantiated and realizes that child, before any geometry is read
and before any artifact is written.

A resolved path that exists but is not a regular file SHALL be refused in the
same way and SHALL say that it is not a file, rather than being handed to the
mesh or document reader.

Every one of these adapters SHALL also refuse to construct, with
`ValueError`, when the real path its source attribute resolves to is not
under the real path of the project root of the module that declares the
class, whatever expression computed the declared value and whether or not
the file exists. The project root SHALL be found through the kernel-free
manifest module from the declaring module's file, and a module that lies
in no project SHALL NOT be judged. The refusal SHALL name the class, the
attribute and its declared value, the resolved path and the project root,
and SHALL happen at construction, before any source is read or any
process is started for it.

This governs a declaration that was already wrong when the model was loaded.
It SHALL NOT change what happens to a source file that disappears after its
node was constructed: that remains a build failure raised when the node's
sources are read for freshness.

#### Scenario: A declared file that is not there

- **WHEN** a node whose adapter binds it to an external file is constructed,
  and the file that adapter's source attribute names does not exist
- **THEN** construction fails with an error naming the class, the source
  attribute and its declared value, and the absolute path resolved from it,
  and no artifact is written

#### Scenario: The failure arrives when the parent realizes the child

- **WHEN** an assembly's class body declares such a leaf as a child and the
  leaf's file is absent
- **THEN** importing the module holding that class body succeeds, and
  instantiating the assembly fails with that same error

#### Scenario: A declared source that is a directory

- **WHEN** the path a source attribute resolves to exists but is a directory
- **THEN** construction fails saying the path is not a file, naming the class
  and the attribute, rather than the mesh or document reader failing on it
  later

#### Scenario: A source removed after the node was constructed

- **WHEN** a node is constructed with its source file present and the file is
  removed before the build reads its sources for freshness
- **THEN** the build still fails on the missing source exactly as it does
  today; the construction-time check does not apply retroactively

#### Scenario: An OpenSCAD source outside the project

- **WHEN** an `OpenScadNode` subclass declares a `scad_source` that
  resolves, through `../`, to an existing file above its project root
- **THEN** construction raises `ValueError` naming the class,
  `scad_source`, the resolved path and the project root, and OpenSCAD is
  not run

#### Scenario: A JScad source outside the project

- **WHEN** a `JScadNode` subclass declares a `jscad_source` that
  resolves, through a symbolic link, to a file outside its project root
- **THEN** construction raises `ValueError` saying the source lies
  outside the project, and node is not run

#### Scenario: A Blender source outside the project

- **WHEN** a `BlenderNode` subclass declares a `blend_source` that resolves,
  through `../`, to an existing file above its project root
- **THEN** construction raises `ValueError` naming the class,
  `blend_source`, the resolved path and the project root, and Blender is not
  run

#### Scenario: A class outside any project is not judged

- **WHEN** a source-bound leaf is declared in a module with no
  `[tool.machinome]` manifest above it, and its source file exists
- **THEN** construction succeeds as before

#### Scenario: A source attribute that is not declared

- **WHEN** a subclass of `StlNode`, `StepNode`, `JScadNode`,
  `OpenScadNode` or `BlenderNode` that declares no source attribute is
  constructed
- **THEN** each raises `ValueError` naming that subclass, its adapter's
  source attribute and the module defining the subclass, and saying the
  attribute is not declared, and no file is read and no process is
  started

#### Scenario: An empty declaration names no file

- **WHEN** a subclass of any of the five adapters declares its source
  attribute as `''`
- **THEN** construction raises the same `ValueError`, saying the attribute
  names no file, rather than refusing the module's own directory as not a
  file

#### Scenario: A leaf written outside the core refuses it the same way

- **WHEN** a leaf defined outside `machinome/` resolves its declared source
  attribute through `require_source_file`, and a subclass of it declares
  none
- **THEN** construction raises the same `ValueError`, naming that subclass
  and its attribute

### Requirement: Each leaf type is one module under the node package

Each leaf type the framework supports SHALL be defined at one address directly
under `machinome.node`, named for its technology, and imported from there: a
module,
or, for the OpenSCAD node family, the package `machinome.node.openscad`, whose
`__init__` defines the node type and whose other modules are its machinery
under the `openscad-node` capability, for the FreeCAD node type, the
package `machinome.node.freecad`, whose node is a whole native assembly rather
than a leaf, under the `native-freecad-assembly` capability, and, for the
Blender node type, the package `machinome.node.blender`, whose `__init__`
defines the node type and whose module `worker` is the program Blender runs,
under the `blend-import` capability. Which node types exist, with the class
names each node type's module defines for a project to import, SHALL be stated
once, in the table of supported node types `machinome.node.supported`:

| module | defines |
|---|---|
| `machinome.node.cadquery` | `CadQueryNode` |
| `machinome.node.build123d` | `Build123dNode`, `Build123dSheetNode`, `Build123dBentSheetNode`, `Build123dBentTubeNode`, `RoundTube`, and the reducer of `Svg` artwork |
| `machinome.node.step` | `StepNode`, `StepAssembly`, `solids_from_faces`, `cached_document` |
| `machinome.node.molejo` | `MolejoNode` |
| `machinome.node.solid2` | `Solid2Node` |
| `machinome.node.openscad` (a package) | `OpenScadNode` |
| `machinome.node.jscad` | `JScadNode` |
| `machinome.node.stl` | `StlNode` |
| `machinome.node.freecad` (a package) | `FreeCADAssemblyNode`, `FreeCADJoint` |
| `machinome.node.blender` (a package) | `BlenderNode` |

Each of those classes SHALL be imported from its node type's module and from
nowhere else: the node root resolves none of them, and refuses each naming its
module, under the requirement "The node package's root exports nothing".

Every node type's module SHALL be shipped by its own distribution,
`machinome-node-<key>`, as a namespace portion of `machinome.node` with no
`__init__.py` under `machinome/` or `machinome/node/`: a module at
`machinome/node/<key>.py`, or, for the OpenSCAD node family, the FreeCAD
node type and the Blender node type, the package directory
`machinome/node/openscad/`, `machinome/node/freecad/` or
`machinome/node/blender/` with its own `__init__.py`. The framework's
distribution SHALL ship none of them, so its `machinome/node/` holds only the
node base and its machinery, the root's refusals and the table of supported
node types; their address, their classes and their behaviour SHALL be those
they had in the framework's distribution, and the FreeCAD node type's, which
joined the repository from a repository of its own, those it had there under
the module `machinome_freecad`, whose name it does not keep. In the repository each lives at
`packages/machinome-node-<key>/machinome/node/<key>.py`, the OpenSCAD package
at `packages/machinome-node-openscad/machinome/node/openscad/`, the FreeCAD
package at `packages/machinome-node-freecad/machinome/node/freecad/` and the
Blender package at `packages/machinome-node-blender/machinome/node/blender/`.

The package `machinome.node.adapters` SHALL hold no leaf. Importing it, or any
module or name beneath it, SHALL raise `ImportError` at the import line, whose
message names `machinome.node.adapters` as dissolved, states that
`machinome.node.adapters.<x>` is now `machinome.node.<x>` with
`build123d_sheet` folded into `machinome.node.build123d`, and shows the
import to write. It SHALL NOT re-export, alias or forward any name.

#### Scenario: A leaf is imported from its module

- **WHEN** a module runs `from machinome.node.step import StepAssembly,
  StepNode` and `from machinome.node.build123d import Build123dSheetNode`
- **THEN** it receives the classes those modules define, and
  `from machinome.node import StepNode` and
  `from machinome.node import Build123dSheetNode` each raise `ImportError`
  naming `machinome.node.step` and `machinome.node.build123d` respectively

#### Scenario: A former address is refused naming the new one

- **WHEN** a module runs `from machinome.node.adapters.step import
  StepAssembly`, `from machinome.node.adapters import step` or
  `import machinome.node.adapters.cadquery`
- **THEN** each raises `ImportError` whose message names
  `machinome.node.adapters`, the rule `machinome.node.<x>`, and an import
  line to write instead, and no leaf module is imported by the attempt

#### Scenario: The node root's refusals come from the table

- **WHEN** each class name the table of supported node types lists is imported
  from `machinome.node`, and then from `machinome.node.<key>` of its row
- **THEN** the first raises `ImportError` naming `machinome.node.<key>`, the
  second returns the class that module defines, and no class name the table
  lists is in `machinome.node.__all__`

#### Scenario: Two types in one module stay distinct

- **WHEN** `Build123dNode`, `Build123dSheetNode`, `Build123dBentSheetNode`
  and `Build123dBentTubeNode`, all defined in `machinome.node.build123d`, are
  tested against each other with `isinstance`
- **THEN** none is an instance of another

#### Scenario: A node type over the B-rep engine resolves from its own distribution

- **WHEN** the repository's workspace is synced and `machinome.node.step` is
  imported
- **THEN** its file is `packages/machinome-node-step/machinome/node/step.py`,
  `StepNode` is the class the module defines, the module's
  `workplane_shape` is `machinome.node.cadquery`'s, from
  `packages/machinome-node-cadquery/`, and the framework's `machinome/node/`
  holds none of `cadquery.py`, `build123d.py`, `step.py` and `molejo.py`

#### Scenario: A node type resolves from its installed wheel

- **WHEN** the framework's wheel is installed with its `step` extra, which
  installs `machinome-node-step` and `machinome-node-cadquery`
- **THEN** `from machinome.node.step import StepNode` returns the class, whose
  module's file is listed in `machinome-node-step`'s installed files, which
  list no `__init__.py`

#### Scenario: A node type over no B-rep engine resolves from its own distribution

- **WHEN** the repository's workspace is synced and `machinome.node.openscad`,
  `machinome.node.solid2`, `machinome.node.jscad` and `machinome.node.stl` are
  imported
- **THEN** their files are
  `packages/machinome-node-openscad/machinome/node/openscad/__init__.py` and
  `packages/machinome-node-<key>/machinome/node/<key>.py` for the other three,
  `Solid2Node` subclasses the OpenSCAD package's `ScadLeafNode`, and each class
  of the table is the class its module defines

#### Scenario: The framework's node package holds no node type

- **WHEN** the framework's `machinome/node/` is listed
- **THEN** it holds no module and no directory named for a key of the table of
  supported node types, and the layout test fails naming any that appears

#### Scenario: The FreeCAD node type resolves from its own distribution

- **WHEN** the repository's workspace is synced and
  `from machinome.node.freecad import FreeCADAssemblyNode, FreeCADJoint` runs
- **THEN** the package's file is
  `packages/machinome-node-freecad/machinome/node/freecad/__init__.py`, the
  two classes are those its module `adapter` defines, importing them from
  `machinome.node` raises `ImportError` naming `machinome.node.freecad`, and
  the framework's `machinome/node/` holds no `freecad`

#### Scenario: The bent tube and its stock are refused at the root naming their module

- **WHEN** a module runs `from machinome.node import Build123dBentTubeNode`
  or `from machinome.node import RoundTube`
- **THEN** each raises `ImportError` naming `machinome.node.build123d`, and
  `from machinome.node.build123d import Build123dBentTubeNode, RoundTube`
  returns the two names that module defines

#### Scenario: The Blender node type resolves from its own distribution

- **WHEN** the repository's workspace is synced and
  `from machinome.node.blender import BlenderNode` runs
- **THEN** the package's file is
  `packages/machinome-node-blender/machinome/node/blender/__init__.py`,
  `BlenderNode` is the class that file defines, importing it from
  `machinome.node` raises `ImportError` naming `machinome.node.blender`, the
  package's other module is `worker`, and the framework's `machinome/node/`
  holds no `blender`
