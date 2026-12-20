# ADR-092: Every lit part is lit by surroundings the viewer makes at mount, in place of the fill light, and the sun stays

**Status:** Accepted

**Date:** 2026-12-19

**Change:** [light-every-part-from-its-surroundings](../../../openspec/changes/archive/2026-12-19-light-every-part-from-its-surroundings/)

**Builds on:** [ADR-012: Three.js for 3D Mesh Rendering and Visualization](../VIEWER-WEB/ADR-012-threejs-for-3d-rendering.md)
(three.js's physical lights and its prefiltered environment),
[ADR-076: A part's presented look has one owner](ADR-076-a-parts-presented-look-has-one-owner.md)
(the materials and their looks, which this decision does not touch),
[ADR-080: A continuous viewer draws a frame only when its picture has changed](ADR-080-a-continuous-viewer-draws-a-frame-only-when-its-picture-has-changed.md)
(the frame drawn after a restored context)

## Context

The viewer lit every coloured part with a sky-and-ground fill light,
`HemisphereLight(0xffffff, 0x556677, 1.2)`, and one sun,
`DirectionalLight(0xffffff, 1.5)` at `(1, -1, 2)`, and gave a part nothing
to reflect. The fill light points where three.js's default up points,
+Y, so a model whose up is +Z was lit from the side: from the default
view a box's front face saw only the ground.

The materials campaign's originating project, the Pobeda car
(`pobeda-car-1955` in the catalogue's `engines-reconstruction`), needs its
glass, brightwork and paint told apart by more than hue. Its probes found
that a metallic part with nothing to reflect is drawn black, that
three.js's stock room is too dark, and that plain bright surroundings make
metal read as metal. The pilot ruled on 19 December 2026, shown the choice
between adding surroundings to the fill light and replacing it: "Let's go
One lighting for all", accepting that every picture shifts.

## Decision

**Every part drawn in a colour is lit by plain surroundings the viewer
makes inside `mount()`, in place of the fill light, and by the same sun.**

1. **What the surroundings are.** A radiance over every direction in the
   model's coordinates, +Z up: the fill light's sky colour above the
   horizon and its ground colour below, times 1.2/π, graded front to back
   by `1 + 0.8·d_y` so that it is brighter behind the model (+Y) than in
   front of it. The scale is the fill light's own: a sky-and-ground light
   is exactly the irradiance of a sphere coloured sky above and ground
   below, so a matt part receives, averaged over every direction it
   faces, the fill it received; what moves is where it comes from. The
   grading keeps apart the two side faces the default view shows, which
   surroundings symmetric about Z would light alike because the sun and
   the default view share one azimuth. Orientation, grading and scale are
   constants of the viewer's internal module `src/surroundings.ts`, not
   options; the pilot may revisit them after seeing the pictures.
2. **How they are made.** From a unit sphere coloured at its vertices,
   through three.js's `PMREMGenerator.fromScene`, synchronously, after the
   renderer exists and before the document is loaded, so the first
   picture of every way the viewer draws is lit. The generator, the
   sphere's geometry and its material are released at once; the
   prefiltered target is kept.
3. **How they reach the parts.** Through `scene.environment` alone, which
   three.js applies to every `MeshStandardMaterial` without a map of its
   own: rigid, flexible and marking materials and every look derived from
   them. No material is written, so ADR-076's sharing, counts and order
   do not move. A part with no colour keeps `MeshNormalMaterial`, which no
   light affects. `scene.background` stays null: the canvas stays
   transparent where no part is.
4. **Each viewer holds its own** (a texture cannot be shared between
   WebGL contexts) and releases it in `dispose()` and when its mount is
   refused, before the renderer is disposed.
5. **The restore rule.** A listener for `webglcontextrestored`, in both
   render modes, registered before the initial load and removed by both
   disposal paths, releases the old target, makes the surroundings again
   and sets them on the scene; in the continuous mode it asks for the next
   frame, as the continuous-only listener it replaces did. The on-demand
   mode draws at the host's next call, lit.

No mount option, handle method, published name or document field is
added. Viewer API stays 32 and the document versions read stay 1 to 14.

## What was measured

In Chromium with SwiftShader, which is software rendering and says
nothing of a graphics card:

- **The calibration, by arithmetic.** The radiance integrated with the
  cosine weight over the six axis normals gives, per channel within 0.5 %,
  the fill light's mean, its value at ±Y for ±Z, and the grading's share
  at −Y (`src/surroundings.test.ts`, without a graphics card).
- **The reflection.** A part of metalness 0.1 and roughness 0.6 reflects
  the surroundings, which the fill light gave it nothing to do. Over six
  faces of a cube in `#c08040`, `#808080` and `#202020`, the light that
  follows the part's colour is the base's (the differences between two
  colours within 1.8 % of the base's) and on top of it every channel of
  every colour returns 0.0116 to 0.0142 more of linear light, whatever
  the colour: about a fifth more on a mid grey, about 3.5 times its own on
  the dark grey. The reflection depends on the direction a pixel is seen
  from, so a flat face lit by one normal now varies by about 2 steps of
  255 over its pixels, 7 on a top face.
- **The cost at mount.** One generation: a median of 96 ms from the call
  to a resolved mount of a cube, against 28.9 ms before, in software
  rendering.
- **The memory.** One render target of 768 by 1024 half-float texels a
  viewer, about 6.3 MB of graphics memory, for the mount's life; the
  generation's transient objects are released before `mount()` goes on.
  A disposed viewer leaves what it left before: the four placeholder
  textures three.js makes with every context, and no framebuffer.

## Consequences

- Every picture of a coloured part changes: forms are lit from above
  rather than from the side, every coloured part is a little lighter, dark
  ones visibly, and a flat face is no longer one exact shade. Colourless
  parts are drawn exactly as before.
- The materials of the next cycle are drawn under this lighting; a metal
  will reflect a sky of about 0.38 of white, darker than in the probe
  pictures the pilot saw.
- A graphics device without half-float render targets would give a black
  environment and parts lit by the sun alone; not measured, no project or
  host known to need it.

## Alternatives

- **Three.js's stock room (`RoomEnvironment`):** measured too dark for
  metal, and not of the viewer's colours.
- **Plain surroundings symmetric about Z:** a box's front and right faces
  one shade from the default view; the edge between them vanishes.
- **A second way of lighting to remove the reflection** (the fill light
  kept beside the surroundings, or a shader of the viewer's own): not one
  lighting, and the reflection is what a painted or plastic surface does
  under a sky. The reviewer read the pilot's ruling ("Things will render
  differently and better") as covering it; the pilot has not ruled on the
  reflection itself.
- **Today's +Y orientation, or a sky tilted toward +Y:** a metal would
  reflect a horizon on its side, or tilted.
- **A map set on each material:** touches every material and puts a
  per-viewer texture into materials shared per appearance.

## Review

Accepted at the review of the change's implementation on 19 December 2026
by the orchestrating agent of the materials campaign, under the pilot's
order of the campaign ("orchestrate the campaign with Opus subagents").
That is an agent's review, not a human one. It read the before-and-after
pictures of the Pobeda car, the Otto engine and the suite's fixtures, and
decided that the reflection measured above is accepted and that the tests
hold the light that follows a part's colour and the reflection's amount
as two facts. The grading, the sky's brightness and the lighter dark parts
are shown to the pilot with the pictures.

## Proof

[Design](../../../openspec/changes/archive/2026-12-19-light-every-part-from-its-surroundings/design.md) and
[evidence](../../../openspec/changes/archive/2026-12-19-light-every-part-from-its-surroundings/evidence.md)
record the tests, the mutations each turns red, the measurements and the
pictures.
