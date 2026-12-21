# blend-import Specification

## Purpose
The Blender part leaf: how one mesh object of a committed `.blend` becomes a mesh part -- its declaration and admission, the object selected by its Blender name or as the only one that renders with the inventory as the failure, the object as Blender's viewport evaluates it where it sits in the scene and in millimetres, the node's own artifact produced only when stale, Blender as an external program found as `blender` on `PATH` that never runs a file's Python, one run shared by the stale parts of a file, correction in code and the watertight gate, and its mesh-only participation.
## Requirements
### Requirement: A Blender file is declared and admitted as a part's source

A `BlenderNode` subclass, imported from `machinome.node.blender`, SHALL
declare its part with a `blend_source` class attribute naming a `.blend`
file, resolved relative to the directory of the Python module defining the
subclass, or absolute. The resolved file SHALL be the node's source file: its
artifacts mirror its location. A subclass that leaves `blend_source`
undeclared or empty, names a file that does not exist or that is not a
regular file, or names a file whose real path lies outside the project root
of the declaring module SHALL be refused when the node is constructed, in the
shape every source-bound leaf refuses its source under the `node-model`
capability, before anything is read from the file and before any process is
started.

Importing `machinome.node.blender`, declaring a subclass, declaring it as a
child in another node's class body and constructing it SHALL NOT run Blender
and SHALL NOT need Blender to be installed.

#### Scenario: The declared file resolves beside the wrapper module

- **WHEN** a `BlenderNode` subclass in `parts/body.py` declares
  `blend_source = 'skin/wing.blend'`
- **THEN** the node reads `parts/skin/wing.blend`, and its build artifacts
  mirror that location

#### Scenario: An undeclared source is refused by name

- **WHEN** a `BlenderNode` subclass declaring no `blend_source` is
  constructed
- **THEN** `ValueError` is raised naming the class, `blend_source` and the
  module defining the class, and no process is started

#### Scenario: A missing master is refused at construction

- **WHEN** a `BlenderNode` subclass whose `blend_source` names a file that
  does not exist is constructed
- **THEN** an error is raised naming the class, `blend_source`, its declared
  value and the absolute path it resolved to, and Blender is not run

#### Scenario: A master outside the project is refused

- **WHEN** a `BlenderNode` subclass declares a `blend_source` that resolves,
  through `../` or a symbolic link, to a file outside its project root
- **THEN** construction raises `ValueError` naming the class,
  `blend_source`, the resolved path and the project root, and Blender is not
  run

#### Scenario: A model of Blender parts constructs without Blender

- **WHEN** a model whose parts are `BlenderNode` subclasses is imported and
  constructed where no `blender` command is on `PATH`
- **THEN** the model constructs, and no process is started

### Requirement: The part is one mesh object, named or the only one that renders

A `BlenderNode` subclass MAY declare `blend_object`, a string naming one
object of the scene the file opens with, compared exactly with the object's
Blender name. A named object SHALL be found among that scene's objects
whether or not it renders. When `blend_object` is not declared, the part
SHALL be the scene's one mesh object whose own render switch is on; a file
holding no such object, or more than one, SHALL be refused.

Each of the following SHALL fail the build of the node, naming the node and
the absolute path of the file, before any artifact is written:

- several mesh objects that render and no `blend_object`, saying how many;
- no mesh object that renders and no `blend_object`;
- a `blend_object` the scene does not hold, naming it;
- a named object that is not a mesh, naming it and its type and saying the
  node reads mesh objects only;
- an object Blender does not evaluate because it is disabled in the
  viewport, or its collection is, or its collection is excluded from the
  view layer, saying so and saying to enable it;
- an object that evaluates to no triangles.

The first four SHALL carry the file's inventory: one line per object of the
scene, ordered by name, giving its name, its type, whether it renders, its
modifiers by type in stack order, and, for a mesh object, its bounds in
millimetres, so the author learns what to declare from the failure itself.

#### Scenario: A file with one rendered part needs no selection

- **WHEN** a `BlenderNode` subclass wraps a file holding one mesh object that
  renders, a boolean cutter that does not render, a camera and a light, and
  declares no `blend_object`
- **THEN** the part is the mesh object that renders, with the cutter's
  boolean applied

#### Scenario: A file of several parts asks which one

- **WHEN** a `BlenderNode` subclass wraps a file holding three mesh objects
  that render and declares no `blend_object`
- **THEN** the build fails saying the file holds 3 mesh objects that render
  and that the node must say which, and lists every object of the scene with
  its type, whether it renders, its modifiers and, for each mesh, its bounds

#### Scenario: A named object is the part

- **WHEN** three `BlenderNode` subclasses wrap that file, each declaring one
  object's name as `blend_object`, the names holding double spaces and `•`
- **THEN** each builds its own artifact holding only that object's mesh,
  where the object sits in the scene

#### Scenario: A named object that does not render is still found

- **WHEN** a subclass names, as `blend_object`, a mesh object whose render
  switch is off
- **THEN** that object is the part

#### Scenario: An unknown name lists the inventory

- **WHEN** a subclass declares a `blend_object` the file does not hold
- **THEN** the build fails naming the missing object and the file, with the
  inventory, and no artifact is written

#### Scenario: A curve is refused as not a mesh

- **WHEN** a subclass names a curve object as `blend_object`
- **THEN** the build fails saying the object is a `CURVE` object, not a
  mesh, with the inventory

#### Scenario: An object disabled in the viewport is refused

- **WHEN** the selected mesh object, which has a subdivision modifier, is
  disabled in the viewport
- **THEN** the build fails saying the object is disabled in the viewport and
  Blender does not evaluate its modifiers, rather than writing the object's
  unmodified cage

### Requirement: The part is the object as Blender evaluates it, in millimetres

The part's geometry SHALL be the selected object's mesh as Blender evaluates
it for the viewport: every modifier enabled for the viewport applied, at its
viewport settings, at the scene's current frame, triangulated as Blender
triangulates it, and placed where the object sits in the scene (its world
placement), Z up, with no axis conversion. A placement that mirrors the
object SHALL still give a closed mesh whose faces point outward.

Lengths SHALL arrive in millimetres through the scene's unit scale: one
Blender unit is `1000 × scale_length` millimetres, rounded to six
significant digits so that the single-precision value Blender stores for a
decimal scale counts as that decimal, under the `METRIC` and `IMPERIAL`
unit systems alike. Under the unit system `NONE` the coordinates SHALL be
taken as millimetres as they stand and the unit scale SHALL NOT be read. A
factor of exactly 1 SHALL leave every coordinate unchanged.

#### Scenario: A millimetre file comes through unchanged

- **WHEN** a part is read from a file whose unit system is `METRIC` and whose
  unit scale is 0.001, stored as `0.0010000000474974513`
- **THEN** every coordinate of the artifact is the Blender coordinate
  unchanged, a 20 mm cube measuring 20 mm

#### Scenario: A file in metres arrives in millimetres

- **WHEN** a part is read from a file with Blender's default units, `METRIC`
  and unit scale 1.0, holding a 0.02 m cube
- **THEN** the artifact's cube measures 20 mm

#### Scenario: An imperial file in feet arrives in millimetres

- **WHEN** a part is read from an `IMPERIAL` file whose unit scale is 0.3048,
  holding a cube of side 1
- **THEN** the artifact's cube measures 304.8 mm

#### Scenario: A file without units is read as millimetres

- **WHEN** a part is read from a file whose unit system is `NONE`, its unit
  scale left at 0.5, holding a cube of side 20
- **THEN** the artifact's cube measures 20 mm

#### Scenario: Modifiers are applied as the viewport shows them

- **WHEN** the part's subdivision modifier has viewport level 1 and render
  level 2
- **THEN** the artifact holds the level-1 subdivision's triangles, as
  Blender's own STL export would

#### Scenario: A mirrored object stays a closed solid

- **WHEN** the selected object is scaled −1 along X in the scene
- **THEN** the artifact sits where the object sits, is watertight, and
  encloses a positive volume

### Requirement: The node owns its artifact, produced only when stale

`BlenderNode`'s presentation SHALL be an import of its own STL artifact,
produced from the `.blend` when it is not up to date and never otherwise:
the selected object evaluated, `adjust` applied, written in binary,
stamped as every leaf artifact is. Beside it the node SHALL keep what it read of
the object's surface, under the requirement "What was read of a part's surface
is kept beside its mesh". The tracked sources SHALL be the `.blend` and the
Python module defining the subclass together with the project modules it
imports, so editing the file, the `blend_object` declaration, `adjust` or
anything else in the wrapper module makes both artifacts stale. The node type
SHALL declare a `source_recipe` naming what it reads of the file, which the
core folds into both artifacts' records, so a change to that recipe makes them
stale as well; a subclass declaring its own `source_recipe` replaces it. A
change to the file's modification time alone that leaves its bytes as they
were SHALL NOT make an artifact be produced again. Two subclasses over one
file, and one subclass built with different build parameters, SHALL be
distinct artifacts, and the recipe SHALL NOT change an artifact's name.
Neither the version of Blender nor anything outside the `.blend`, the tracked
modules and the recipe, such as a library the file links, SHALL make an
artifact stale.

#### Scenario: A current artifact runs no Blender

- **WHEN** a `BlenderNode` whose STL is up to date is built again
- **THEN** Blender is not run and the presentation is unchanged

#### Scenario: A part prepared on every build runs no Blender while current

- **WHEN** a `BlenderNode` declaring `optimize = False`, whose STL and kept
  surface are up to date, is built again in a new process
- **THEN** Blender is not run and neither artifact is written

#### Scenario: Editing the master rebuilds the part

- **WHEN** the `.blend` is replaced by one whose object is larger, after a
  build
- **THEN** the artifact reports not up to date, and the next build writes
  the larger part

#### Scenario: Editing the wrapper rebuilds the part

- **WHEN** the module defining the subclass is edited after a build, for
  example its `blend_object` or its `adjust`
- **THEN** the artifact reports not up to date and is produced again on the
  next build

#### Scenario: Touching the master does not rebuild the part

- **WHEN** the `.blend`'s modification time is advanced with its bytes
  unchanged, after a build
- **THEN** the next build does not run Blender for the node

#### Scenario: A handed pair is two artifacts

- **WHEN** one subclass whose `adjust` mirrors the mesh across Y when its
  build parameter `left` is true is constructed with `left=True` and without
- **THEN** the two are distinct artifacts, one the other's mirror image

#### Scenario: The recipe moves no name

- **WHEN** a `BlenderNode` part is constructed with the node type's recipe and
  with none
- **THEN** its `basepath`, `stl_file` and the model reference its document
  carries are the same, and its source digest and fingerprint differ

### Requirement: Blender is an external program found as `blender` on `PATH`

The node SHALL find Blender as the command `blender` on `PATH`, when and only
when an artifact is produced, and SHALL run it in the background with
Blender's factory settings, so that the user's start-up file, preferences and
add-ons do not change the part, and with automatic script execution disabled,
so that no script a `.blend` carries is run. The same file SHALL give the
same part on every build with the same Blender, whether the part is built
together with other parts of that file or by itself: the artifact's
coordinates and triangles SHALL be bit for bit those of the previous build
of that file and object.

A file for which Blender reports Python it did not run (a script registered
to run when the file opens, or a driver whose expression Blender evaluates
only with scripts enabled) SHALL fail the build of the node with
`ValueError`, naming the node and the absolute path of the file, saying that
the file carries Python that Blender did not run and quoting what Blender
reports, and SHALL publish nothing, rather than build a part that may differ
from what its author sees. A driver Blender evaluates with scripts disabled
SHALL NOT be refused.

Each of the following SHALL fail the build of the node with `RuntimeError`,
naming the node and the absolute path of the file, and SHALL publish
nothing:

- no `blender` on `PATH`: the error says that the part is read by Blender,
  that no `blender` command was found on `PATH`, and to install Blender and
  put its `blender` command on `PATH`;
- Blender exiting with a failure, or writing no result: the error gives the
  exit status and the end of Blender's output;
- Blender not finishing within 300 seconds: the error says so, and Blender is
  stopped.

#### Scenario: Building without Blender names what to install

- **WHEN** a `BlenderNode` whose artifact is not current is built where no
  `blender` is on `PATH`
- **THEN** `RuntimeError` is raised naming the node, the file, the
  `blender` command and `PATH`, and no artifact is written

#### Scenario: A failing Blender is reported with its output

- **WHEN** the `blender` on `PATH` exits with status 1 after printing an
  error
- **THEN** the build fails naming the node, the file, the exit status and
  that printed error, and no artifact is written

#### Scenario: A Blender that does not finish is stopped

- **WHEN** the `blender` on `PATH` does not finish within the time allowed
- **THEN** it is stopped and the build fails saying it did not finish, and
  no artifact is written

#### Scenario: Python in the file does not run

- **WHEN** a part is read from a file carrying a text block registered to
  run when the file is opened, which would write a file
- **THEN** the build is refused saying the file carries Python that Blender
  did not run, naming the text block, that file is not written, and no
  artifact is written

#### Scenario: A driver that needs Python refuses the part

- **WHEN** the selected object's subdivision level is driven by an
  expression that only Python evaluates, such as one reading `bpy`
- **THEN** the build is refused saying the file carries Python that Blender
  did not run, quoting the driver's expression, and no artifact is written,
  rather than the mesh at the level Blender gives the failed driver

#### Scenario: A driver Blender evaluates without Python is applied

- **WHEN** the selected object's subdivision viewport level is driven by
  `var * 2`, `var` the scene's frame, which is 1
- **THEN** the build succeeds and the artifact holds the level-2
  subdivision's triangles

#### Scenario: Rebuilding gives the same part

- **WHEN** a part is built, its artifact is removed, and the part is built
  again from the same file
- **THEN** the two artifacts hold the same coordinates and triangles, bit
  for bit

### Requirement: The stale parts of one file built together share one run of Blender

When several `BlenderNode` parts over one `.blend` are stale in one build,
Blender SHALL be started once for that file for every one of those parts
whose object renders, the parts that declare no `blend_object` included; a
part naming a mesh object that does not render MAY start it once more for
that object. A part SHALL be read from its file as the file is when the part
is built: after the file changes, the next stale part of it SHALL start
Blender again. A run that fails or does not finish SHALL fail only the part
whose build started it, and SHALL NOT be reused: the next stale part of that
file SHALL start Blender again.

A refusal that concerns one object (no such object, not a mesh, not
evaluated, no triangles, not watertight) SHALL fail only the parts whose
object it is; the other parts read in the same run SHALL build. A file for
which Blender reports Python it did not run SHALL refuse every part over it,
each refusal naming its own node. Every refusal and failure SHALL keep the
words the other requirements of this capability give it.

#### Scenario: Several stale parts of one file start Blender once

- **WHEN** three parts, each naming a different mesh object that renders of
  one file, all stale, are built in one build
- **THEN** Blender is started once, and each artifact holds only its own
  object's mesh

#### Scenario: A named object that does not render may need one more run

- **WHEN** a fourth part over that file names a mesh object that does not
  render, and is built in the same build after the three
- **THEN** Blender is started at most once more, and that part is that
  object's mesh

#### Scenario: A part built with others is the part built alone

- **WHEN** a part is built in one build with the other parts of its file,
  its artifact is removed, and it is built again by itself in another build
- **THEN** the two artifacts hold the same coordinates and triangles, bit
  for bit

#### Scenario: One object's refusal does not fail another part

- **WHEN** two parts of one file are built together, and Blender does not
  evaluate the object of one of them, or it evaluates to no triangles
- **THEN** that part is refused in its own words, the other part builds, and
  Blender is started once

#### Scenario: Python Blender did not run refuses every part of the file

- **WHEN** two parts of a file for which Blender reports Python it did not
  run are built together
- **THEN** each is refused saying the file carries Python that Blender did
  not run, naming its own node, and Blender is started once

#### Scenario: A failed run is not reused

- **WHEN** Blender fails while reading a file for one part, and another
  stale part of that file is then built
- **THEN** the first part fails with Blender's exit status and output,
  and Blender is started again for the second

#### Scenario: A changed file is read again

- **WHEN** a part of a file is built, the file is then saved with other
  content, and another stale part of that file is built in the same build
  session
- **THEN** Blender is started again, and the part is read from the file as
  it now is

### Requirement: The watertight gate and the adjust hook are the STL leaf's

A `BlenderNode` subclass MAY implement `adjust(self, mesh)`, receiving the
evaluated object as a trimesh mesh in millimetres in the scene's frame and
returning the corrected mesh; what it returns is what the artifact holds. The
node SHALL fail the build when the final mesh, after `adjust`, is not
watertight, naming the file, the object and the number of open edges, and
writing no artifact, unless the subclass declares `require_watertight =
False`. The flag SHALL govern admission only: it SHALL NOT alter geometry and
SHALL NOT take part in the artifact's identity. `BlenderNode` SHALL offer no
scale, unit, recentering or axis parameter.

#### Scenario: An open mesh is refused

- **WHEN** a part is read from a file whose object is a single plane
- **THEN** the build fails naming the file, the object and its open edges,
  and saying to declare `require_watertight = False` to admit it knowingly,
  and no artifact is written

#### Scenario: The escape hatch admits an open mesh

- **WHEN** the same subclass declares `require_watertight = False`
- **THEN** the build succeeds and the artifact holds the plane

#### Scenario: A correction reaches the artifact

- **WHEN** a subclass's `adjust` mirrors the mesh across Y
- **THEN** the artifact holds the mirrored mesh, and the gate judges that
  mesh

### Requirement: A Blender part is a mesh

`BlenderNode` SHALL be a mesh leaf: `brep` is false, it exposes no
`shape()`, and a `FusionNode` holding one is a mesh fusion, unioned by the
mesh engine. Producing its artifact SHALL need Blender and SHALL NOT need
OpenSCAD.

#### Scenario: The node does not declare `brep`

- **WHEN** `brep` is read on a `BlenderNode` instance
- **THEN** it reports false

#### Scenario: A project of Blender parts builds without OpenSCAD

- **WHEN** a project whose leaves are `BlenderNode`s, with no fusion, is
  built with `blender` and no `openscad` on `PATH`
- **THEN** every leaf's artifact is produced and the build succeeds

### Requirement: A Blender part shows the surface its object has in the file

A `BlenderNode` part on whose class nothing is written about its surface SHALL
show, as its surface under the `materials` capability, the `SurfaceMaterial`
read from the material of its object in the file, under the requirement "A
part's surface is read from its object's material slots and its Principled
BSDF", or no surface when none is read. The node SHALL supply it as its own
`color`, as the STEP node supplies the colour of its file, and SHALL add no
public member, parameter or declaration: a project writes nothing to have it.

Python written on the part SHALL take the file's place:

- a `color` written in the class body of the part or of a base, whether a
  `SurfaceMaterial`, a colour string or `None`;
- a `color` computed by a property, a choice made with `when` included;
- a non-None value assigned to the part's `color`;
- a `SurfaceMaterial` declared on its class under any name.

Assigning `None` to the part's `color` SHALL NOT remove the file's surface. A
`Material` declared on the part's class SHALL lie beneath whichever surface the
part shows, by the rule of a surface over a material. A part showing its file's
surface has a look of its own, so an assembly's look SHALL NOT reach it, as it
does not reach any part with a look of its own.

The surface a part shows SHALL be the one kept beside its mesh under the
requirement "What was read of a part's surface is kept beside its mesh",
whenever that kept surface exists. A part never built SHALL show no surface
from the file. Asking for a part's look SHALL NOT start Blender. A part whose
tracked sources changed since its last build SHALL show the surface its last
build kept until it is built again, as its document shows the mesh of that
build.

#### Scenario: Nothing written

- **WHEN** a `BlenderNode` part whose object carries a Principled BSDF of base
  colour `#5288a4`, metallic 0.15, roughness 0.27 and coat weight 0.5, and whose
  class writes nothing about its surface, is built
- **THEN** its surface is a `SurfaceMaterial` named as the material is in
  Blender, with those values, and the document publishes it

#### Scenario: A colour written takes the file's place

- **WHEN** the same part's class writes `color = Color('#e1e5de')`, or its
  `__init__` assigns that colour, or its `color` property chooses by `when`, or
  its class declares `finish = CHROME`, a `SurfaceMaterial`
- **THEN** its surface is the one written, and not the file's

#### Scenario: No surface written as None in the class

- **WHEN** the part's class writes `color = None`
- **THEN** it shows no surface

#### Scenario: None assigned keeps the file's surface

- **WHEN** the part's `__init__` writes `self.color = None`
- **THEN** it shows the file's surface

#### Scenario: A material beneath the file's glass

- **WHEN** a part whose object carries the car's glass (transmission 0.91)
  declares an opaque `Material` on its class
- **THEN** it lets nothing through, while the same part declaring no material
  lets 0.91 through

#### Scenario: An assembly's surface

- **WHEN** an assembly declares `surface = PAINT` over a Blender part whose
  object has a material and one whose object has none
- **THEN** the first shows its file's surface and the second the paint

#### Scenario: A part not yet built

- **WHEN** a model of Blender parts is serialized without being built
- **THEN** no part shows a surface from its file and Blender is not started

#### Scenario: A part changed since its build

- **WHEN** a Blender part is built, its `.blend` is then saved with another
  base colour, and the model is serialized without being built
- **THEN** the part shows the surface its build kept, the document references
  the mesh that build wrote, and Blender is not started

### Requirement: A part's surface is read from its object's material slots and its Principled BSDF

The surface SHALL be read in the run of Blender that reads the part's mesh,
from the selected object as Blender evaluates it:

- **Its material** SHALL be read from the evaluated object's material slots,
  its modifiers applied, a slot linked to the object giving the object's
  material. The indices its faces carry SHALL NOT be read, since Blender gives
  an evaluated face an index that can differ from one run to the next on one
  unchanged file. An object with no slot, or only empty slots, SHALL have no
  material. An object whose every slot holds one and the same material SHALL
  have that material. Any other object (slots holding two materials, a
  material beside an empty slot, a slot a boolean modifier added from its
  cutter) SHALL give no surface.
- **A material without nodes** SHALL give a surface of its display colour,
  metallic and roughness, its other parameters at their defaults.
- **A material with nodes** SHALL give a surface only when the Surface input of
  the material output Blender's real-time renderer uses (`EEVEE`) is linked,
  through any reroutes and by no muted link, from a Principled BSDF that is not
  muted and none of whose nine inputs below is linked. The surface SHALL then
  take the Principled BSDF's Base Color, Metallic, Roughness, Transmission
  Weight, Coat Weight, Coat Roughness, Sheen Weight, Sheen Roughness and Sheen
  Tint, as `base_color`, `metallic`, `roughness`, `transmission_weight`,
  `coat_weight`, `coat_roughness`, `sheen_weight`, `sheen_roughness` and
  `sheen_tint`. A Principled BSDF that lacks one of those nine inputs by name
  and kind SHALL give no surface.
- **A colour** SHALL be converted from Blender's linear values to `#rrggbb` by
  the sRGB curve of IEC 61966-2-1, as the core converts its own colours, its
  alpha dropped, each channel clamped to 0 to 255; **a number** SHALL be
  rounded to six significant digits.
- **The surface's name** SHALL be the material's Blender name.
- **A value** the surface refuses SHALL give no surface.

Blender's defaults SHALL be read in the same run from a Principled BSDF Blender
makes, never from a table. When the surface is read, each enabled input other
than the nine that is linked from a node, or that is unlinked and whose value
differs from that node's, SHALL be named under the requirement "What a part's
surface cannot carry is said, and refuses nothing", and SHALL NOT stop the
reading; a disabled input SHALL NOT be named.

#### Scenario: A face index past the one slot

- **WHEN** an object's one slot holds a material and its faces' index is 3
- **THEN** its surface is that material's

#### Scenario: A slot linked to the object

- **WHEN** an object's slot is linked to the object, which holds another
  material than its mesh
- **THEN** its surface is the object's material

#### Scenario: Two slots holding one material

- **WHEN** an object's two slots both hold one material
- **THEN** its surface is that material's

#### Scenario: A material without nodes

- **WHEN** an object's material has no nodes, display colour linear
  `(0.045, 0.1, 0.126)`, metallic 0 and roughness 0.4
- **THEN** its surface has base colour `#3c5963`, metallic 0 and roughness 0.4

#### Scenario: Every input read

- **WHEN** an object's Principled BSDF sets each of the nine inputs away from
  its default
- **THEN** its surface carries each of them, the colours converted to
  `#rrggbb` and the numbers to six significant digits

#### Scenario: A reroute

- **WHEN** the Principled BSDF reaches the Surface output through a reroute
- **THEN** its surface is read

#### Scenario: The real-time renderer's output

- **WHEN** a material has an output for EEVEE and an active output for Cycles
  fed by different Principled BSDFs
- **THEN** the surface is read from the one on the EEVEE output

### Requirement: What a part's surface cannot carry is said, and refuses nothing

The build of a part SHALL say, as a warning logged under `node.blender`, naming
the node, the object and the absolute path of the file in the voice of the
node's refusals:

- for an input other than the nine set away from Blender's default, the
  material and those inputs, and that the part shows the rest of the material
  without them; the nine SHALL be read;
- for an input other than the nine fed by a texture or a node, the material,
  those inputs and the nodes feeding them, and that the part shows the rest of
  the material without them; the nine SHALL be read;
- for one of the nine fed by a texture or a node, the inputs and the nodes
  feeding them, and that no surface is read;
- for a Surface output fed by anything other than a Principled BSDF, fed by
  nothing, fed through a muted link or by a muted node, or a material with no
  output for EEVEE, which it is, and that no surface is read;
- for an object whose material slots hold more than one material, or a
  material beside an empty slot, how many and which, that no surface is read,
  and that the slots it does not draw with are to be removed or given one
  material;
- for a Principled BSDF lacking one of the nine inputs, which, the Blender
  version, and that no surface is read;
- for a value the surface refuses, the refusal, and that no surface is read;
- for a material Blender could not read, the material and why, and that no
  surface is read. One material that cannot be read SHALL NOT keep the other
  materials of the file from being read, nor fail the build of any part.

An object with no material SHALL be said nothing. None of these SHALL refuse
the part or fail the build. The warning SHALL be said once per part in each
process that publishes the part's look, whether or not Blender ran in it, and
not at all when Python written on the part takes the file's place.

#### Scenario: An emission not carried

- **WHEN** an object's Principled BSDF sets IOR 1.5 and Emission Strength 2
- **THEN** its surface is read without them, the build logs a warning naming
  `'IOR'` and `'Emission Strength'`, and the build succeeds

#### Scenario: A bump on the normal

- **WHEN** an object's Principled BSDF has its nine inputs plain and its Normal
  fed by a Bump node
- **THEN** its surface is read from the nine, the build logs a warning naming
  `'Normal'` and `Bump`, and the build succeeds

#### Scenario: A texture

- **WHEN** an object's Base Color is fed by a Noise Texture
- **THEN** it shows no surface from the file, the build logs a warning naming
  `'Base Color'` and `Noise Texture`, and the build succeeds

#### Scenario: Another shader

- **WHEN** an object's Surface output is fed by a Mix Shader
- **THEN** it shows no surface from the file and the build logs a warning
  naming `Mix Shader`

#### Scenario: Two materials in the slots

- **WHEN** an object's slots hold two materials, whether its faces use both or
  only the first
- **THEN** it shows no surface from the file and the build logs a warning
  naming both and telling to remove the slot it does not draw with

#### Scenario: A material Blender could not read

- **WHEN** the reading of one material of a file raises in Blender
- **THEN** a part whose object holds it is built with no surface from the
  file and a warning naming the material and the error, and a part of the
  same file holding another material shows that material's surface

#### Scenario: Said again on a build that runs nothing

- **WHEN** a part whose reading was said is built again in a new process with
  nothing changed
- **THEN** Blender is not run and the warning is logged again

#### Scenario: Not said when Python takes its place

- **WHEN** such a part's class writes a `color`
- **THEN** nothing is logged for its surface

### Requirement: What was read of a part's surface is kept beside its mesh

The node SHALL keep what it read of its object's surface as an artifact of its
own beside its STL, `<basepath>.surface.json`, whether or not a surface was
read, and SHALL declare it in `kept_artifacts()`, so the build keeps it while
the part is in the published tree and sweeps it with its record when the part
leaves. It SHALL be published through `publish_artifact` in `materialize`,
before the STL and in the same preparation, and only once the mesh has been
made and admitted, so that a refused part publishes neither, a current STL
always has beside it the surface of the same reading, and a preparation that
dies between the two leaves the STL stale.

The part SHALL be prepared by the mesh leaf's rule: when its STL is not
current. A kept surface lost alone, with its STL current, SHALL NOT be written
again until the part is next stale, and the part SHALL show no surface from the
file meanwhile.

The node type SHALL declare a `source_recipe` naming what it reads of the file,
the mesh and the surface, so that a part whose artifacts were recorded without
it is stale. A part built before this change SHALL so be prepared once on its
next build: Blender SHALL read the file once for all the stale parts of it, the
surface SHALL be kept, and the STL SHALL be written again with the same bytes
and the same stamp.

#### Scenario: Built once, kept

- **WHEN** a Blender part is built, then built again with nothing changed
- **THEN** Blender runs once, and both builds publish the same surface

#### Scenario: A part built before this change

- **WHEN** a Blender part's STL was recorded without the node type's recipe and
  no surface is kept beside it
- **THEN** its next build runs Blender once, writes the STL again with the same
  bytes and stamp, writes the kept surface and publishes it

#### Scenario: A kept surface lost alone

- **WHEN** a built Blender part's kept surface alone is removed
- **THEN** its next build runs no Blender, writes nothing, and the part shows
  no surface from the file

#### Scenario: A refused mesh publishes neither

- **WHEN** a Blender part's mesh is refused as not watertight
- **THEN** neither its kept surface nor its STL is published

#### Scenario: Only the material changed

- **WHEN** a part's `.blend` is saved with only its material's colour changed
- **THEN** the next build runs Blender and publishes the new surface

#### Scenario: The sweep

- **WHEN** a built Blender part is renamed in its model and the model is built
  again
- **THEN** the old kept surface and its record are swept with the old STL

