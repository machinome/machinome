## Context

The document and the file are the framework's (`pose-a-figure-by-its-bones`, design, Decisions 3 and 9): a figure's entry has `bones` (`name`, `head`, `parent`, `turns`), its part's entry has `skin` (`model`, `mtime`), and the `.skin` file holds positions at rest, four bone positions and four weights a vertex, the drawn corners with their normals, and triangles over those, in millimetres in the figure's frame.

Read on the bench at `06979b1d`; `src/` is `machinome/viewer/web/widget/src/`.

- **The pose** (`src/tree.ts`): `update` prepares every changed transform, refuses before writing, raises the picture if something is to be written, writes, then updates the flexible shapes. `reads`, `free` and `animated` tell which names a node needs. `prepareReconcile` (513) loads everything a republish needs and returns one closure that applies it.
- **Geometry** (`src/geometry-admission.ts` 183): `admitGeometry(url, owner, viewer, kind)` gives one request and one parse per URL while open and one holding per viewer, for any `ReadingKind`. A model file is held as positions alone (`STL_READING`, `src/tree.ts` 55) and drawn flat (`RIGID`, 139).
- **Materials** (`src/presentation.ts` 296-311, 449): an appearance is shared by kind and look; `mesh()` makes the `THREE.Mesh`.
- **Bounds** (`src/screen.ts` 77, `src/viewer.ts` 2719): the corners of `mesh.geometry.boundingBox` carried by `matrixWorld`. **Rays** (`src/viewer.ts` 987): `nearestVisibleMesh` casts through the whole scene; `partOnScreen` (1201) takes the bounds and then up to fifty probes.

three.js 0.156.1, read in `node_modules/three/src`:

- `SkinnedMesh` has a `boundingBox` and a `boundingSphere` of its own, null until computed, and `computeBoundingBox`/`Sphere` bend every vertex (`objects/SkinnedMesh.js` 41-88). Culling computes the sphere when it is null (`math/Frustum.js` 81-85). Nothing ever computes them again, so after a pose they are wrong unless they are set.
- Its `raycast` tests that sphere, then that box, then every triangle through `getVertexPosition` (`SkinnedMesh.js` 106-137; `Mesh.js` 366-368): each vertex bent once for each triangle it is in, for each ray.
- In `bindMode` `'attached'` the mesh's own `matrixWorld` is taken out of the bones' motion; in `'detached'` the bind matrix's inverse is used and the mesh keeps its place.
- `Skeleton.update()` multiplies each bone's `matrixWorld` by its `boneInverse`, once a drawn frame for each skeleton. `skeleton.dispose()` frees its texture.
- A material shared by a skinned and an unskinned mesh changes program at every switch between them (`renderers/WebGLRenderer.js` 1686-1693).

## Goals / Non-Goals

**Goals:** the framework's vertices; every present behaviour of a part, for a part of a figure; nothing bent on the processor unless a ray needs it.

**Non-Goals:** showing bones, posing a figure from the page, animation files, any new member, option or hook.

## Decisions

### 1. One skeleton a figure, holding the framework's motions

A new module, `src/figure.ts`. A figure's record makes one `THREE.Skeleton` whose bones stand outside the scene, their `boneInverses` the identity. After each pose the record writes each bone's motion `G`, by the framework's formula and in its order, straight into `matrixWorld`. Each part is a `SkinnedMesh` in its own group, `bindMode` `'detached'`, bind matrix the identity. The shader then gives `Σ w · G · v` in the figure's frame, and the groups place it as they place a rigid part. No rest matrix, roll or inverse is computed, so there is one formula in the two languages.

The meshes have their own material kind, `figure`: the material `materialForLook` makes, without the flat shading `RIGID` sets, lit by the file's normals, which three.js turns with the bones. An appearance is never shared with an unskinned mesh. The file says what is smooth and what is flat; no option does.

*Refused:* the bones in the scene graph. three.js would compose them from position, turn and scale, a second formula, and they would appear in every traversal. Bending on the processor and uploading, as a flexible part does: every vertex of every person in every frame.

### 2. The turns are prepared with the transforms

A figure's turns join its node's `reads`, `free` and `animated`. Where `update` prepares transforms it prepares the figure's motions: evaluated only when a name they read changed, judged finite, written only if every other part of the pose is good, and the picture raised only if one is written. `admit`, `admitPresentation` and the checks before a request judge them as they judge an operation. `positionReads` (`src/runtime/document.ts` 1018) and the document's walk of names (`src/viewer.ts`, `visit`) read them, the figure being the part.

### 3. The file is read by its own `ReadingKind`

`SKIN_READING` checks the mark, the format, the lengths and every index, and gives one `BufferGeometry` over the drawn corners (`position`, `normal`, `skinIndex` as uint16, `skinWeight`, index), the vertex each corner draws, the names of its bones, and one box at rest for each bone that moves a vertex, over the vertices it moves at all. `admitGeometry` shares it as it shares a model file. When it arrives the names must be the figure's, in order.

### 4. Bounds are found from the bones' boxes

A posed vertex is a weighted mean of the places its bones carry it to, and each of those places is inside that bone's box carried by the same motion. So the union of the boxes, each carried by its bone's `G`, encloses the posed part. For a part one bone carries, hair or a hat, it is a rigid part's bound.

The record computes it for each of the figure's parts, from a few dozen boxes, when it writes a pose that moved the figure, and sets it as the mesh's own `boundingBox` and `boundingSphere`; so three.js never computes one by bending, and culling and picking always read the standing pose's. `worldBounds` and `visibleBounds` read the mesh's own box when it has one and the geometry's when it has not.

**What the mill's app pays.** `partOnScreen` on a hat: eight corners carried and projected for the rectangle, as for a rigid part. A ray is tested against each figure's sphere and box, and bends only what it passes through (Decision 5). In frames where nothing moved, everything is already there.

*Refused:* three.js's own computation at each pose (every vertex); the box at rest (wrong at the first raised arm); one box widened for every pose (the rectangle around a hat would be the reach of the whole body).

### 5. A part is bent for picking once a pose, and only when a ray needs it

The mesh's `getVertexPosition` answers from an array filled, on the first question after a pose, by the framework's formula in double precision, once for each vertex and not for each drawn corner. Fifty probes of `partOnScreen` then bend a part once. This array is also what the parity test compares with Python, so the test covers the picking and the formula; the shader's agreement is seen in the browser proof.

### 6. A republish changes a figure whole

`prepareReconcile` prepares a figure's new skeleton and files beside the standing ones and applies them in its one closure. A changed `mtime` or path of a `skin` is a new file. `artifactChanged` on a path that only skins name does nothing: the file's `mtime` is in the document, so a changed file always brings a republished document, and applying the file alone would show a new body on old bones for a moment. What is disposed: the skeleton with its texture, the array of Decision 5, the holding of the geometry.

### 7. Refusals beside the present ones

`assertFigures` stands beside `assertMarkings` (`src/viewer.ts` 2823) and speaks as it does. `ManifestNode` (`src/types.ts` 86) gains `bones` and `skin`; `assembly()` answers `model: true` for a part with either file, so nothing in a host changes.

### 8. The capture stage copies the files

`machinome/viewer/web/stage.py` keeps a third map beside `artifacts` and `markings` and copies it the same way. The server needs nothing: `/build/{path}` serves any file of the build.

### 9. The numbers

`machinomeDocumentVersions` `[18]`, `machinomeViewerApi` 38, by the framework's Decision 9. A version-17 document is refused by the present words. The committed exports are made again by what made them.

## Risks / Trade-offs

- **A crowd that moves in every frame while the app probes** → each pose bends, once, each part a probe's ray enters. Task 5.3 measures it on ten figures of 13,000 vertices. The app already stops after seven milliseconds a frame.
- **The rectangle around a bent trunk is a little larger than the trunk** → it encloses, which is what is promised; a turned rigid part's rectangle is larger than the part in the same way.
- **The shader works in single precision** → the picture may stand a few thousandths of a millimetre from the array a press reads; no pixel shows it.
- **three.js may change what it reads of `boundingBox` and `getVertexPosition`** → the version is pinned, and the tests of Decisions 4 and 5 count the vertices bent.
- **This machine draws in software** → frame times here say little of a maker's machine; they are labelled so.
