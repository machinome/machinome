## Why

The Engenho de Sergipe (`projects/water-power-reconstruction`, branch `unified-model`, `engenho/gente.py`, `engenho/works.py`, `engenho/test_works.py`) shows the people who worked the mill at their work. Each person is an assembly of 14 to 17 CadQuery parts turned at the joints, whose skin and clothes cannot bend across a joint. The machine's checks also take those pieces for solids of the machine, which a person is not.

A body modelled in Blender with a skeleton bends as one surface, but `BlenderNode` can read it only as one rigid part. The mill will replace its people with figures read from Blender files, turn their bones from its ports, and test what a hand does through the bone that carries it. That work is the project's and is outside this change.

## What Changes

- **`FigureNode`**, from `machinome.node.blender`: a figure standing in the scene, not part of the machine. It is placed, named, coloured, layered and moved like an assembly, and has ports and `simulate()`. It holds `BlenderNode` parts whose objects hang on one skeleton of one file, and they bend with it. It is no manufactured piece, and the checks over a whole machine for colliding or disconnected solids skip it.
- **`Bone(name)`**, from the same module, declared in a `FigureNode`'s class body: the bone of that name in Blender.
  - `bone.rotate(angle, axis)`, in the figure's `simulate()`, turns it at its joint; the bones attached to it follow.
  - `bone.mesh`, in tests, is the piece of the posed body it carries, a closed solid in world coordinates.
- **`BlenderNode` gets no new setting.** Outside a figure it is built and published as before, to the byte.
- **The published document** carries a figure's bones once and each part's mesh, with its weights, once per object of the file. **BREAKING:** the document's one form becomes version 18, and a viewer of version 17 refuses it by name.

Left out: animations and poses saved in the file, inverse kinematics, moving or scaling a bone, a bone's own axes, rigid parts carried by a bone, parts of a figure from another tool, and joints with ranges.

## Capabilities

### New Capabilities

- `figures`: declaring and posing a figure, what of its file is read and refused, its standing outside the machine's pieces and checks, what a test reads, its artifacts and its place in the document.

### Modified Capabilities

None as a delta here. The requirements that name version 17 belong to `unify-the-simulation-model`, which is not archived; they are restated for version 18 when this change is archived after it (design, Decision 9).

## Impact

- **Packages:** `machinome`; `machinome-node-blender`; `machinome-viewer`, through its change `draw-a-figure`; `machinome-movie`, through `serve-a-figures-parts`; the studio's API skill.
- **Documents:** every committed export and document fixture is made again at version 18, and every project exports its model again.
- **Manual, records:** the Blender page, the API reference, the compatibility tables, `HISTORY.rst`, one framework ADR.
- **Dependencies:** none new. Blender stays an external program, run only when a part is stale.

## Authority and review

The two names, their members and what is left out are the pilot's, ratified on 24 December 2026 from the plan in `workflow/ongoing/figures.md` (framework main, `5fe639b3`). The rest is this design's. An agent wrote these artifacts. The coordinating agent reviewed them the same day, under the pilot's standing delegation, and added that a figure is lit as its file is. The pilot answered "Yes, do it" to building the work and merging it into the local branch `unified-model`. Pushing, publication and the framework's main branch stay with the pilot.
