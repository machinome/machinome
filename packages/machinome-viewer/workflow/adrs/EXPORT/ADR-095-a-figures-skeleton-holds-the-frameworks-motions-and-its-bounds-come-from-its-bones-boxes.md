# ADR-095: A figure's skeleton holds the framework's motions, and its bounds come from its bones' boxes

**Status:** Proposed (written with the implementation on 24 December 2026,
for its review)

**Date:** 2026-12-24

**Change:** `draw-a-figure`, the companion of the framework's
`pose-a-figure-by-its-bones`

**Builds on:** [ADR-076: A part's presented look has one owner](ADR-076-a-parts-presented-look-has-one-owner.md)
(appearances shared per kind and look),
[ADR-080: A continuous viewer draws a frame only when its picture has changed](ADR-080-a-continuous-viewer-draws-a-frame-only-when-its-picture-has-changed.md)
(the picture raised before a write),
[ADR-082: One reading of a model file is one geometry, held by count](ADR-082-one-reading-of-a-model-file-is-one-geometry-held-by-count.md)
(the admission a `.skin` file goes through),
[ADR-083: A part read from a file holds its positions alone](ADR-083-a-part-read-from-a-file-holds-its-positions-alone.md)
(the flat drawing a figure's part departs from)

## Context

The framework's `pose-a-figure-by-its-bones` shows people beside a machine:
a figure is an assembly whose parts bend by the bones of a Blender file. The
document gives each bone its name, the place of its head at rest, the
earlier bone it is attached to and its turns, and names for each part a
`.skin` file: vertices at rest, four bones and four weights a vertex, and
drawn corners with their normals. The need is the Engenho de Sergipe's, in
the catalogue's `water-power-reconstruction`, whose workers turn with the
machine and whose app asks where each person's hair or hat stands on screen,
a few at a time, in every frame.

three.js 0.156.1 has skinned meshes. Read in its source: a `SkinnedMesh`
finds its own box and sphere by bending every vertex, and only while they
are null, so after a pose they are wrong; its raycast bends each vertex once
for each triangle it is in, for each ray; and it composes bones from a
position, a turn and a scale, in the scene, relative to a rest matrix.

## Decision

1. **One formula, the framework's.** A figure has one `THREE.Skeleton`. Its
   bones are in no scene, their inverses are the identity, and after a pose
   each bone's `matrixWorld` is set to the motion the framework gives it,
   `G(parent) · T(head) · R · T(−head)`, `R` composed by the function that
   composes a part's operations. The meshes are bound `'detached'` with the
   identity, so the shader gives the weighted mean of those motions in the
   figure's frame and the groups place it as they place a rigid part.
2. **Bounds from the bones' boxes.** A posed vertex is a weighted mean of
   the places its bones carry it to, each inside that bone's box carried the
   same way. So a part's box is the union of one box at rest for each bone
   that moves a vertex of it, each carried by its bone's motion, and its
   sphere, about that box's middle, holds the carried spheres. They are set
   as the mesh's own whenever its figure moves, so three.js never finds them
   by bending. In the world each bone's box is carried there in one motion
   rather than boxed twice, so a part one bone carries has a rigid part's
   box however its figure is turned.
3. **Bent once a pose, and only for a ray.** The mesh answers
   `getVertexPosition` from an array filled on the first question after a
   pose that moved the figure, once a vertex, in double precision.
4. **A kind of its own.** A figure's part is drawn in the material any look
   makes, not flat, lit by its file's normals, which three.js turns with the
   bones: the file says what is smooth and what is flat. No appearance is
   shared with a mesh that does not bend.
5. **A figure poses with the transforms.** Its motions are worked out and
   judged finite before anything of the pose is written, only when a name
   its turns read changed, and are not written when they are the standing
   ones, so such a pose draws nothing.
6. **A republish changes a figure whole.** New bones or turns make a new
   figure beside the standing one, and its parts pass to it, with any new
   file, when everything is applied. A changed artifact only skins name does
   nothing by itself: the document that carries its new time follows.

The viewer API is 38, whose meaning is the drawing of figures, and the
document version read is 18 alone. No option, member or hook is added.

## What was measured

In headless Chromium under software drawing, ten figures over a body of
13,248 vertices, all moving: the pose took 1.3 ms (median), asking where the
ten hats stand 19.8 ms, of which bending the bodies the rays met is 2.5 ms,
and one drawing 374 ms, which says nothing of a graphics card.

## Consequences

- Python, the picture, the bounds and the picking agree by construction, and
  the tests compare the array of decision 3 with Python's vertices.
- A document without a figure takes the path it took.
- The box around a bent trunk is a little larger than the trunk: it
  encloses, which is what is promised.
- The picture works in single precision and may stand a few thousandths of a
  millimetre from the array a press reads.
- A figure's parts cost a program of their own beside the rigid parts'.
- What three.js reads of `boundingBox`, `boundingSphere` and
  `getVertexPosition` is relied on; its version is pinned and the tests
  count the vertices bent.

## Alternatives

- **The bones in the scene:** three.js would compose them from position,
  turn and scale, a second formula, and every traversal would meet them.
- **Bending on the processor and uploading, as a flexible part does:** every
  vertex of every person in every frame.
- **three.js's own bounds at each pose:** every vertex again; **the box at
  rest:** wrong at the first raised arm; **one box for every pose:** the
  rectangle around a hat would be the reach of the whole body.
- **Averaging normals in the viewer:** it would smooth what the file keeps
  sharp.
