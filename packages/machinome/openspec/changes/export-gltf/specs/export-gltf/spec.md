## ADDED Requirements

### Requirement: An export may carry a glTF recording

`export_node` SHALL take `gltf`, false by default and, when true, SHALL also
write `model.glb`, a binary glTF 2.0 file, beside `manifest.json`. The file
SHALL use no glTF extension. It SHALL be written from the build, the tree and
the pieces the document is written from. The document SHALL be the one the same
export writes without it. An export without `gltf` SHALL write the bytes and
the files it wrote before this capability existed. The file SHALL NOT be left
half-written, and SHALL be complete before `manifest.json` is written. The node
SHALL be left in symbolic animation time, as every export leaves it.

#### Scenario: A recording beside the document

- **WHEN** a timeline machine is exported with `gltf` true
- **THEN** the output directory holds `model.glb` beside `manifest.json` and
  `models/`

#### Scenario: An export that does not ask

- **WHEN** the same machine is exported without `gltf`
- **THEN** no `model.glb` is written and the manifest is unchanged

### Requirement: The recording holds the published tree

The file SHALL hold one scene whose root is the document's root, one node per
tree entry, named as the entry and in the document's order, and under each part
one node per marking it publishes. The triangles of a piece SHALL be stored
once, whatever the number of parts that are instances of it. With a layer, the
tree SHALL be the cut tree the document publishes.

#### Scenario: One piece twice

- **WHEN** a machine holds two instances of one piece in different colours
- **THEN** the file holds two nodes, two materials and the piece's triangles
  once

#### Scenario: One layer

- **WHEN** a machine is exported with a layer and `gltf`
- **THEN** the file's nodes are the entries of the cut document

### Requirement: The recording is in metres and Y-up

A point the document places at `(x, y, z)` millimetres SHALL be placed by the
file at `(x, z, -y)` thousandths of a metre, for every part, at every sample.
The conversion SHALL be carried by the vertices and the nodes' own transforms,
with no correcting node.

#### Scenario: A nested moving part

- **WHEN** a part turns inside a group that also moves
- **THEN** at each sample every point of it is where the document places it,
  converted

### Requirement: The recording plays the animation timeline

When the `$t` timeline moves a node, the file SHALL hold exactly one animation,
named `cycle`, with as many samples as the document's `frames`. Sample `i` SHALL
be the pose at `$t = i / frames`, at `i / fps` seconds or, under a declared
loop, at `i × loop / frames` seconds. Only the values that change SHALL have a
channel. Rotations SHALL be unit quaternions, consecutive ones on the same side.
Drivers SHALL keep the values they hold. When the timeline moves nothing, the
file SHALL hold no animation.

#### Scenario: A clock's hand

- **WHEN** a machine turning a hand by `-360 * self.time` is exported at 30 fps
  and 360 frames
- **THEN** `cycle` has 360 samples a thirtieth of a second apart, on the hand's
  rotation alone

#### Scenario: A machine moved by a driver

- **WHEN** a machine moved only by a driver is exported
- **THEN** the file holds no animation and the machine stands at the driver's
  value

### Requirement: The recording carries each part's look

Each part SHALL have the look the viewer resolves for it, its own or the nearest
ancestor's, in linear colour: a plain colour at metallic 0.1 and roughness 0.6,
and a look object at its own metallic and roughness. A look that lets through
`T` greater than zero SHALL be blended at opacity `1 - 0.9 T`. A part with no
look SHALL be drawn `#e7e7e7` at the plain finish. A look chosen by state SHALL
be the side chosen in the recorded pose. A marking SHALL have its own colour at
the plain finish and SHALL be visible from both sides.

#### Scenario: A pane of glass

- **WHEN** a part's look lets everything through
- **THEN** its material is blended at opacity 0.1

#### Scenario: A colour inherited

- **WHEN** an assembly declares a colour and its part declares none
- **THEN** the part's material is the assembly's colour

### Requirement: What the recording cannot hold is refused

With `gltf`, a flexible part, a running root, a clocked root, a part whose look
changes along the cycle and a tree whose entries change along the cycle SHALL
each be refused with a sentence giving the reason and, for a part, its path.
With a layer, only the kept parts SHALL be considered. A refusal SHALL write
nothing, neither create nor modify the output directory.

#### Scenario: A machine with a belt

- **WHEN** a machine with a flexible part is exported with `gltf`
- **THEN** the export is refused naming the part, and no directory is created

#### Scenario: A running machine

- **WHEN** a running root is exported with `gltf`
- **THEN** the export is refused, saying that its pose depends on its history

#### Scenario: A belt off the layer

- **WHEN** a machine whose flexible part is off the layer exported is exported
  with that layer and `gltf`
- **THEN** the recording is written

### Requirement: The recording says where it came from and is reproducible

The file SHALL name Machinome as its generator, and its scene's extras SHALL
hold the document's version, `fps` and `frames`, and its `loop`, `layer` and
`source` when the document carries them. Two exports of one tree at one revision
on one machine SHALL write the same bytes.

#### Scenario: A file found alone

- **WHEN** a `model.glb` exported from a Git repository is read by itself
- **THEN** its extras name the revision and whether the tree was dirty

#### Scenario: Exported twice

- **WHEN** a machine is exported twice with `gltf`, nothing changed between
- **THEN** the two files are byte-identical
