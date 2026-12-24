## ADDED Requirements

### Requirement: A figure stands in the scene and is no part of the machine

`FigureNode`, imported from `machinome.node.blender`, SHALL be a node for a
person or another body shown with the machine. A subclass SHALL be declared,
placed, named, coloured, put on layers, omitted and moved as an assembly is,
SHALL have parameters, ports and `simulate()` as an assembly has, and SHALL
declare its parts as an assembly does.

A figure and its parts SHALL NOT be manufactured pieces: none SHALL appear in
the published piece inventory, SHALL be asked for an owner, a material or a
production record, or SHALL be fused into a part. The checks a test makes over
a whole machine (`assertNoSolidInterference`, `assertNoDisconnectedSolids` and
the deprecated `assertNoPairwiseIntersections`) SHALL skip every figure under
the node they are given, and SHALL give the verdict they give for the same
machine without its figures.

Importing `machinome.node.blender`, declaring a figure and constructing a
model that holds one SHALL NOT need Blender and SHALL NOT start a process.

#### Scenario: A figure is placed and named like an assembly

- **WHEN** a machine declares two figures of one class, places each, gives
  each its own colour and puts one of them on a layer
- **THEN** each has the name of its attribute, stands where it was placed,
  passes its colour to its parts that have none, and the layer shows and hides
  its figure alone

#### Scenario: A figure is no piece

- **WHEN** a machine of two rigid parts and one figure of two parts is built
- **THEN** its piece inventory holds the two rigid parts and nothing of the
  figure, and a production profile that owns the two rigid parts is complete

#### Scenario: A figure touching the machine is not a collision

- **WHEN** a figure's hand passes through a rigid part, two parts of the
  figure overlap, and a test calls each of the three checks on the machine
- **THEN** each check passes, and each still fails when two rigid parts of the
  machine overlap or a rigid part is in two pieces

#### Scenario: A model with a figure constructs without Blender

- **WHEN** a model holding a figure is imported and constructed where no
  `blender` command is on `PATH`
- **THEN** it constructs, and no process is started

### Requirement: A figure's parts hang on one skeleton of one file

Every part of a figure SHALL be a `BlenderNode` whose object carries an
Armature modifier, enabled in the viewport, naming an armature object of its
file. All the parts of one figure SHALL name one `.blend` file and one
armature. The bones of that armature are the figure's bones.

Each of the following SHALL be refused, naming the figure, the part and what
was found, before anything of the figure is published:

- a child that is not a `BlenderNode`: another node type, an assembly, a
  fusion or another figure;
- a part whose class declares a marking or an `adjust` hook;
- a part whose object has no such modifier, or more than one;
- two parts from two files, naming both files;
- two parts on two armatures of one file, naming both armatures;
- a part with vertices that no bone moves, saying how many. A bone moves a
  vertex when the vertex has a weight above zero in the group named for that
  bone and the bone's Deform switch is on.

A part of a figure SHALL be selected in its file, admitted as a closed mesh
and shown in its file's surface by the rules the `blend-import` capability
gives any `BlenderNode` part, `blend_object` and `require_watertight`
included. No setting of `BlenderNode` SHALL be needed or offered for it to
bend.

#### Scenario: A body and a shirt make a figure

- **WHEN** a figure declares two `BlenderNode` parts of one file, `Body` and
  `Shirt`, both hanging on the armature `Skeleton`
- **THEN** it builds, and both parts bend with the bones of `Skeleton`

#### Scenario: A part of another kind is refused

- **WHEN** a figure holds a CadQuery part beside its body
- **THEN** it is refused naming the figure and the part and saying a figure
  holds `BlenderNode` parts only

#### Scenario: An object without a skeleton is refused

- **WHEN** a figure holds a part whose object has no Armature modifier
- **THEN** its build fails naming the part, the object and the file, and
  saying to attach the object to the figure's skeleton in Blender

#### Scenario: Two skeletons are refused

- **WHEN** two parts of a figure hang on two armatures of one file
- **THEN** its build fails naming both parts and both armatures

#### Scenario: Vertices no bone moves are refused

- **WHEN** eight vertices of a part's object have no weight on any bone
- **THEN** its build fails naming the part and the object and saying that 8
  vertices have no bone

### Requirement: A bone is declared by its name in Blender

`Bone(name)`, imported from `machinome.node.blender`, SHALL be declared in the
class body of a `FigureNode` subclass, under any attribute the author chooses,
and SHALL be recognised by its type. `name` SHALL be the bone's name in
Blender, compared exactly. A subclass SHALL inherit its base's bones, and MAY
replace one by assigning to its attribute.

Each of the following SHALL raise `TypeError` when the class is made, naming
the class and the attribute: a `Bone` in the body of a class that is not a
`FigureNode`; a `Bone` assigned outside a class body; one bone name declared
under two attributes; a `name` that is not a non-empty string.

A bone the armature does not have SHALL be refused when the file has been
read, naming the figure, the attribute, the name and the armature, and listing
the names the armature has. An armature's bones that a figure does not declare
SHALL be left as they are and SHALL follow the bones they are attached to.

#### Scenario: A bone is found under any attribute

- **WHEN** a figure declares `braco = Bone('upper_arm.L')`
- **THEN** `self.braco` in its `simulate()` is that bone of the figure, and
  each instance of the class turns its own

#### Scenario: A bone outside a figure is refused

- **WHEN** an `AssemblyNode` or a `BlenderNode` subclass declares a `Bone`
- **THEN** the class statement raises `TypeError` naming the class and the
  attribute and saying a `Bone` belongs in a `FigureNode`

#### Scenario: A misspelt bone lists the ones there are

- **WHEN** a figure declares `Bone('upper_arm_L')` and its file's armature has
  `upper_arm.L`
- **THEN** its build fails naming the attribute, `upper_arm_L` and the
  armature, and listing every bone of the armature by name

### Requirement: A figure turns its bones in its own simulate

`bone.rotate(angle, axis)` SHALL turn the bone by `angle` degrees about
`axis`, a direction in the figure's own frame as the figure stands at rest, by
the right-hand rule, through the bone's head. The bones attached to it SHALL
follow. Several turns of one bone SHALL apply in the order in which the same
calls turn a part, each about the head and each axis read in the figure's
frame at rest. `angle` SHALL accept every value a part's `rotate` accepts,
ports and the machine's inputs, states and time among them.

A bone SHALL be turned only in the `simulate()` of its own figure. A turn
anywhere else, in `render()`, in another node's `simulate()` or outside a
simulation, SHALL be refused naming the bone and the figure and saying to give
the figure a port. Turns SHALL be stated anew at each `simulate()`, as a
part's motion is: a turn a later instant does not state is gone.

An input read only by the turns of a figure's bones SHALL count as an input
that places something, wherever the framework asks what an input moves.

#### Scenario: The parts below a joint follow it

- **WHEN** a figure turns its upper arm by 90 degrees and its forearm not at
  all
- **THEN** the forearm and the hand are carried round the shoulder with the
  upper arm, straight as at rest

#### Scenario: Two turns of one bone

- **WHEN** a figure calls `self.arm.rotate(30, (1, 0, 0))` and then
  `self.arm.rotate(40, (0, 0, 1))`
- **THEN** the arm stands where a part standing at the arm's head stands after
  the same two calls

#### Scenario: A turn follows the machine

- **WHEN** a figure turns a bone by an expression of a port its machine binds
  to an input, and that input moves
- **THEN** the bone stands at the expression's value at every instant, and at
  rest when the expression is zero

#### Scenario: A turn from outside is refused

- **WHEN** a machine's `simulate()` calls `self.worker.arm.rotate(...)`
- **THEN** the call is refused naming the bone, the worker and the machine

### Requirement: A figure's parts bend with its bones

A figure SHALL stand, before its bones are turned, as its file's objects stand
with the armature at its rest position, every modifier enabled in the viewport
applied, where they sit in the scene, in millimetres, by the rules of
`blend-import` for units, placement and winding. A pose, an animation, a
constraint, a limit or an inheritance setting the file gives a bone SHALL NOT
be read.

Each vertex SHALL move by the weighted mean of the motions of the bones that
move it, its weights those of its object in the file, the four largest of them,
normalised to one. For an object whose vertices have at most four bones each,
the posed part SHALL be the one Blender shows for the same turns, within
0.01 mm for a body the size of a person. A part's own rotation and
translation in its figure SHALL apply to the bent part, and then the figure's
and its ancestors'.

A file set to bend an object in any other way SHALL be refused, naming the
part, the object and the setting to change:

- a modifier enabled in the viewport after the Armature modifier, by its name;
- the Armature modifier's Preserve Volume, Multi Modifier or its own Vertex
  Group, or its Vertex Groups switched off;
- a bone that moves the part and has more than one segment, or that
  multiplies its weights by its envelope.

#### Scenario: The posed body is Blender's

- **WHEN** a body with a Subdivision before its Armature modifier is read, and
  two of its bones are turned, one of them twice about two axes
- **THEN** every vertex stands within 0.01 mm of where Blender puts it when
  the same turns are given to its pose bones

#### Scenario: A pose saved in the file is not read

- **WHEN** one file is saved with a pose and an action on its armature, and
  another is the same file without them
- **THEN** a figure of either stands the same at rest and at every turn

#### Scenario: A subdivision after the skeleton is refused

- **WHEN** a part's object has a Subdivision modifier after its Armature
- **THEN** its build fails naming the part, the object and the Subdivision and
  saying to move the Armature below it

#### Scenario: A body preserving its volume is refused

- **WHEN** a part's Armature modifier has Preserve Volume on
- **THEN** its build fails naming the part, the object and Preserve Volume

### Requirement: A figure is lit as its file is

The geometry a figure publishes SHALL carry, for each corner of each triangle,
the direction Blender lights that corner by at the armature's rest position,
by the rules of `blend-import` for placement and winding: a face shaded smooth
in the file is smooth, a face shaded flat is flat, and an edge the file marks
sharp is sharp where Blender shows it so. No setting of a part SHALL be needed
or offered for it. A `BlenderNode` part outside a figure SHALL stay as it is.

#### Scenario: A body shaded smooth

- **WHEN** every face of a figure's body is shaded smooth in Blender
- **THEN** the corners that meet at one vertex carry one direction, and it is
  Blender's within a thousandth

#### Scenario: A box shaded flat

- **WHEN** a figure's part is a box whose faces are shaded flat in Blender
- **THEN** each corner carries the direction of its own face

### Requirement: A test reads the piece of the body a bone carries

`bone.mesh` SHALL be the piece of the posed body its bone carries, a closed
mesh in world coordinates at the state the model stands in, as `node.mesh` is.
It SHALL hold every triangle of the figure's present parts whose weight, summed
over its three vertices, is largest on that bone, the first of two equal bones
in the armature's order taking the triangle, each rim where the piece was cut
closed. The pieces of a figure's bones SHALL share no triangle of the body and
SHALL together hold all of them. The caller MAY change the mesh it is given.

A bone that carries no triangle SHALL be refused when its mesh is asked,
naming the bone and the figure. The `mesh` of a part of a figure SHALL be that
whole part, posed. The assertions that take a node SHALL measure a part of a
figure they are given by that mesh.

#### Scenario: A hand is measured where it is

- **WHEN** a test turns a figure's arm and asks the hand bone's `mesh`
- **THEN** it is watertight, holds the hand's part of the body and of every
  garment there, and stands in world coordinates where the turned hand stands

#### Scenario: A bone with no surface

- **WHEN** a test asks the `mesh` of a bone that moves no vertex the most
- **THEN** it is refused naming the bone and its figure

#### Scenario: A named part of a figure is measured posed

- **WHEN** a test calls `assertIntersecting` with a rigid part and a figure's
  shirt, at a state in which the turned arm brings the sleeve through the part
- **THEN** the assertion passes, and it fails at the state in which the arm is
  at rest away from it

### Requirement: A figure's geometry is kept once for each object of its file

The build SHALL keep, for a part of a figure, its mesh at rest with its
vertices' bones and weights and its corners' directions, produced from the file when it is stale and never
otherwise. It SHALL depend on the file and the object alone: figures and parts
that differ in class, parameters, name, colour or pose SHALL share one artifact
for one object of one file. Editing the wrapper module SHALL NOT make it stale;
a changed file SHALL. A lost or stale one SHALL be produced by the next build,
and one no figure uses any more SHALL be removed as any unreferenced artifact
is.

The parts of figures and the other parts of a file built together SHALL share
one run of Blender, and a refusal that concerns one object SHALL fail only its
own parts, as `blend-import` says of any `BlenderNode` parts.

A `BlenderNode` part outside a figure SHALL be built and published exactly as
it is without this capability: the same artifact, byte for byte, under the
same name, with the same currency, whether or not its object hangs on a
skeleton and whether or not a figure uses the same object.

#### Scenario: Two people share a body

- **WHEN** a machine holds two figures over one file, in two colours and two
  poses
- **THEN** one artifact holds the body's geometry, Blender was started once,
  and a second build starts it not at all

#### Scenario: A lost geometry comes back

- **WHEN** the artifact of a figure's body is deleted and the model is built
  again with nothing else changed
- **THEN** the build produces it again

#### Scenario: The same object as a rigid part

- **WHEN** one object is a part of a figure in one model, and in another is a
  `BlenderNode` standing by itself
- **THEN** the second is the rigid part it was before this capability, its
  artifact the same bytes, in the pose its file is saved in

### Requirement: A document carries a figure's bones and its parts' geometry

A published document SHALL carry a figure as an assembly's entry with
`bones`: every bone of its armature, each after the bone it is attached to,
with its `name`, its `parent` as a position in the list when it has one, its
`head` in millimetres in the figure's frame at rest, and, for a bone the
figure turns, its `turns`, in the form and order of a part's `operations`. A
part of a figure SHALL carry, in place of a `model`, a `skin`: the path of its
artifact as `model` and its `mtime`. It SHALL carry no `piece`. The formulas of
the turns SHALL take part in the document's shared `bindings` as every other
expression does.

Every file a `skin` names SHALL lie where a model file lies and be handled as
one: published by a build, copied once by an export whatever the number of
parts naming it, and staged for a picture. An export of one layer SHALL carry a
figure with those of its parts that are on the layer, its bones whole.

#### Scenario: Bones are written once

- **WHEN** a figure of four parts that turns three of its nineteen bones is
  exported
- **THEN** its entry lists nineteen bones, three with `turns`, no part's entry
  repeats a bone or a formula, and the export holds one file for each part's
  object

#### Scenario: Two figures of one file share its files

- **WHEN** a machine with two figures over one file is exported
- **THEN** the parts of both name the same files, each copied once

#### Scenario: One layer holds a figure's coat

- **WHEN** a model whose figure's coat alone is on a layer is exported with
  that layer
- **THEN** the document holds the figure with its coat and all its bones, and
  the export holds the coat's file and not the body's

### Requirement: The document's one form is version 18

Every document SHALL declare version 18, whether or not it holds a figure:
version 18 is version 17 with a figure's `bones` and a part's `skin`. A
document of a model with no figure SHALL differ from its version-17 document in
`version` alone. Whatever asks a viewer which versions it reads SHALL require
18, and a viewer that does not read it SHALL be refused by name as any viewer
too old for a document is.

#### Scenario: A model without a figure

- **WHEN** a model with no figure is exported before and after this capability
- **THEN** the two documents are equal but for `version`, 17 and 18, and every
  other file of the two exports is the same bytes

### Requirement: A static picture shows a figure as it is posed

A presentation that is not the browser's, the OpenSCAD text and its snapshot
among them, SHALL show each part of a figure as its posed mesh at the state the
model stands in, as it shows a flexible part's shape. A browser snapshot of a
state SHALL show the figure posed at that state.

#### Scenario: An OpenSCAD snapshot of a turned arm

- **WHEN** `machinome snapshot --viewer openscad` pictures a machine at an
  instant in which a figure's arm is raised
- **THEN** the picture shows the arm raised

### Requirement: The manual teaches figures beside Blender parts

The manual's page on imported parts SHALL say how to declare a figure and its
bones, turn them from a port and test a hand; what the file must hold, the
order of its modifiers and the settings refused included; and what a figure
does not do. The API reference SHALL describe `FigureNode` and `Bone` from
their docstrings, and the compatibility pages SHALL name version 18 and the
viewer API that reads it.

#### Scenario: An author prepares a file

- **WHEN** an author reads the page before opening Blender
- **THEN** they learn that every object hangs on one armature, that the
  Armature modifier is the last one, and that the rest position is where the
  figure stands
