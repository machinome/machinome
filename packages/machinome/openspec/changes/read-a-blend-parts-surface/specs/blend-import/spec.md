## ADDED Requirements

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

## MODIFIED Requirements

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
