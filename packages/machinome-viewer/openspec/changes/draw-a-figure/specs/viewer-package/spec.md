## ADDED Requirements

### Requirement: A figure is drawn bent by its bones

The viewer SHALL draw a node that carries `bones` as an assembly whose parts
that carry a `skin` bend with those bones. Each vertex of such a part SHALL
stand where the framework puts it for the same document at the same state:
moved by the weighted mean of its bones' motions, a bone turned by its `turns`
about its head and carried by the bone it is attached to; then placed by the
part's own operations, the figure's and its ancestors'. With no turn it SHALL
stand at rest.

A part of a figure SHALL be drawn in its published look, a look chosen by
state included, and lit by the directions its file gives each corner, turned as
the corner's vertex is. It SHALL appear in the assembly tree as a part with a model, and
showing, hiding, focusing, layers, the inspector, highlighting, dimming,
ghosting and putting back SHALL act on it as on a rigid part.

#### Scenario: The browser agrees with Python

- **WHEN** the committed figure export is posed at each of the three states
  whose vertices the framework recorded
- **THEN** every vertex the viewer reports for picking stands within 0.0001 mm
  of the recorded one, and the picture shows the body bent, whole across every
  joint

#### Scenario: A smooth body and a flat coat

- **WHEN** a figure's file gives its body one direction a vertex and its coat
  one a facet, and the figure is turned at a joint
- **THEN** the body is drawn without its facets, across the joint too, and the
  coat with them

#### Scenario: Two people in two colours

- **WHEN** a document holds two figures over the same files, in two colours
  and two poses
- **THEN** each is drawn in its own colour and pose, and ghosting or hiding one
  leaves the other as it was

#### Scenario: A layer shows a coat

- **WHEN** a host shows the layer that holds only a figure's coat
- **THEN** the coat alone is drawn, bent as the figure stands

### Requirement: A figure poses with the machine

The turns of a figure's bones SHALL be evaluated when the operations of a part
reading the same names are, and the figure SHALL be drawn in the same frame as
the parts that pose moved. A pose that moves nothing of a figure SHALL not
evaluate its turns again nor bend it again, and SHALL draw nothing on its
account.

A turn that does not come to a finite number SHALL refuse the pose as a part's
operation does, naming the figure and the bone, and nothing of the machine or
the figure SHALL have moved. An input read only by the turns of bones SHALL
count as one that places something.

#### Scenario: A worker follows the wheel

- **WHEN** a motor turns a wheel and a figure's bone turns by an expression of
  the same angle
- **THEN** in every frame drawn the two stand at the same instant

#### Scenario: A figure at rest beside a moving part

- **WHEN** an input that no bone reads moves a part for a second
- **THEN** no turn of the figure is evaluated in that second

#### Scenario: A turn that is not a number

- **WHEN** an input takes a value at which one bone's turn is not finite
- **THEN** the pose is refused naming the figure and the bone, and the picture
  is the one before

### Requirement: Parts of figures that name one file share its geometry

Within one viewer the parts that name one file in their `skin` SHALL share its
geometry by the rules under which rigid parts share a model file: one request
and one parse while the request is under way, one geometry in the page and in
the graphics context, freed when no part holds it. What belongs to one figure,
its pose and what is computed from it, SHALL be its own and be freed with it.

#### Scenario: A crowd wears one body

- **WHEN** a document with ten figures over one file is mounted
- **THEN** the file is requested once and its vertices uploaded once, and
  disposing of the viewer frees them and every figure's own data

#### Scenario: One figure is republished

- **WHEN** a republished document changes one figure's file, bones or turns
- **THEN** that figure is drawn whole from the new document, its body and its
  bones never from two different ones, and the others are drawn as before
  without a request

### Requirement: A part of a figure is found where it stands

A press, a hover, the reported place of a part on screen, the framing of the
view and the drawing or skipping of parts outside it SHALL all follow a part of
a figure to where the pose has put it. The bounds the viewer uses for it SHALL
enclose every vertex of the posed part, and SHALL be as close as a rigid part's
for a part that one bone carries.

Finding those bounds SHALL NOT visit the part's vertices, and SHALL be done at
most once for each pose that moves the figure. Finding the point a press or a
probe reaches SHALL bend a part's vertices at most once for each pose that
moves the figure, and not at all for a part whose bounds the ray misses.

#### Scenario: The hat's place while nothing moves

- **WHEN** a host asks where a figure's hat stands on screen in a hundred
  frames in which the figure does not move
- **THEN** the answers follow the camera, no vertex of any figure is bent for
  the rectangle, and each part a probe reaches is bent once in all

#### Scenario: A raised hand is pressed

- **WHEN** a figure's arm is raised and a maker presses the hand where it is
  drawn, and then where it was at rest
- **THEN** the first press reaches the figure's part and the second does not

#### Scenario: A figure bent out of its rest bounds

- **WHEN** a pose carries a figure's arm to where only the arm is in view
- **THEN** the arm is drawn

### Requirement: A figure the viewer cannot read is refused by name

Before anything is drawn the viewer SHALL refuse a document, naming the node
and what is wrong, when: `bones` is not a list of bones each with a name of its
own and a head of three finite numbers; a bone's parent is not an earlier bone
of the list; a turn is not a rotation about three finite numbers; an expression
of a turn names what the document does not declare; a `skin` stands on a node
that is not directly under a figure, or beside a `model`, a `flexible`,
`markings` or `children`; or a `skin` names no file.

A file that cannot be fetched, is not a figure's geometry, is cut short, names
a bone or a vertex it does not have, or lists other bones than its figure SHALL
fail as a model file that cannot be read does, naming the file.

#### Scenario: A bone attached to a later one

- **WHEN** a document lists a bone whose parent comes after it
- **THEN** mounting fails naming the figure and the bone, and nothing is drawn

#### Scenario: A body of another skeleton

- **WHEN** a `skin` names a file whose bones are not its figure's
- **THEN** loading fails naming the file and the figure

### Requirement: Documents of version 18 are read

The viewer SHALL read documents of version 18, the one document form with
figures, and SHALL refuse every other version by name, version 17 included,
saying to export the model again. The document versions it declares SHALL be 18
alone and its API version SHALL be 38 or a later one: version 38 is the
drawing of figures. A document of version 18 without a figure SHALL be drawn as the same document of
version 17 was by the version before.

A picture the package takes of a model with a figure SHALL hold the figure
posed at the pictured instant.

#### Scenario: An older document is refused

- **WHEN** a host mounts a document of version 17
- **THEN** mounting fails naming version 17 and version 18 and saying to export
  the model again

#### Scenario: A host requires figures

- **WHEN** a host means to show a machine with people beside it
- **THEN** the declared API version tells it, before mounting, whether this
  viewer draws them

#### Scenario: A snapshot of a figure

- **WHEN** `machinome snapshot` pictures a machine at an instant in which a
  figure's arm is raised
- **THEN** the picture shows the arm raised
