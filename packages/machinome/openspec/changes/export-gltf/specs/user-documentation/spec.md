## ADDED Requirements

### Requirement: Exporting a machine as glTF is documented

The command reference SHALL state `machinome export --gltf`: the file it writes,
that only the `$t` timeline is recorded, what is refused, and that it may be
combined with `--layer` and `--no-widget`. A how-to SHALL show a maker how to
write the file and open it in another tool, and SHALL state that it is a
recording and the manifest remains the machine; its units and axes; that a
machine moved only by drivers is written still; that `--frames` must be high
enough for a fast part; and that the meshes are the build's own, not reduced.
The changelog SHALL record the option under its unreleased section.

#### Scenario: A maker wants a machine in Blender

- **WHEN** a maker looks up how to open a machine in Blender
- **THEN** the how-to gives the command and says what the file holds and loses

#### Scenario: A maker's machine does not move

- **WHEN** a maker finds no animation in the file of a driver-moved machine
- **THEN** the how-to says that only the `$t` timeline is recorded
