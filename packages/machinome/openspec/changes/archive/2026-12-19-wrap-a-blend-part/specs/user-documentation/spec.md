## ADDED Requirements

### Requirement: A part from a Blender file is documented

The how-to guide on imported parts, `howto/imported-parts`, SHALL declare the
`blender` extra beside `step` and `stl`, SHALL name a part shaped in Blender
in its title and introduction, and SHALL carry a section "A part from a
Blender file" after the STL section, teaching `BlenderNode` imported from
`machinome.node.blender`, and stating:

- the declaration: `blend_source` relative to the declaring module, inside
  the project; `blend_object` naming one object by its Blender name, and
  that it may be omitted when the file holds exactly one mesh object that
  renders;
- that Blender is found as the `blender` command on `PATH`, runs only when
  the part is stale, was measured with Blender 4.0.2, and that importing,
  declaring and constructing need no Blender;
- that the stale parts of one file built together share one run of
  Blender, and that a part naming an object that does not render may need
  one more;
- what the part is: the object with its modifiers as the viewport evaluates
  them, where it sits in the scene, at the file's current frame, Z up; the
  units rule, with what a file in metres and a file with unit system `None`
  give;
- the selection refusals and the inventory they carry, and the refusal of
  an object disabled in the viewport;
- that `adjust()` and `require_watertight` are the STL section's;
- that the `.blend` and the declaring module make the part stale, and that
  a new Blender, a library the file links and anything else outside the file
  do not; that the file's scripts never run, and that a file carrying Python
  Blender did not run, a script or a driver whose expression needs Python,
  is refused;
- that the part is a mesh, as an STL is;
- what is not read: materials and colour, objects that are not meshes,
  several objects as one part, animation frames and shape keys.

The page SHALL describe machines by kind and name no project. The API
reference SHALL document `machinome.node.blender.BlenderNode` with its
`blend_source`, `blend_object`, `require_watertight` and `adjust`; the
how-to on choosing a part backend SHALL list `BlenderNode` with its module
and the `blender` extra and count ten node types; the manual's table of
extras SHALL carry `blender` with what it is for and that it needs Blender's
`blender` command on `PATH`, so the installation page lists it; and the
changelog's `Unreleased` section SHALL record the node.

#### Scenario: A maker with a Blender master looks for the task

- **WHEN** a reader with a part modelled in Blender opens the how-to guides
- **THEN** the imported-parts guide's title names Blender, and its Blender
  section shows `from machinome.node.blender import BlenderNode` with
  `blend_source` and `blend_object` and says that `blender` must be on
  `PATH`

#### Scenario: A reader picks the Blender extra

- **WHEN** a reader looks up what to install for `BlenderNode`
- **THEN** the installation page names `machinome[blender]` and
  `machinome-node-blender`, and says that Blender's `blender` command is
  needed outside pip

#### Scenario: A reader learns what makes the part stale

- **WHEN** a reader edits a Blender master after reading the section
- **THEN** the section has told them that the edit rebuilds the part on the
  next build, and that installing a new Blender does not
