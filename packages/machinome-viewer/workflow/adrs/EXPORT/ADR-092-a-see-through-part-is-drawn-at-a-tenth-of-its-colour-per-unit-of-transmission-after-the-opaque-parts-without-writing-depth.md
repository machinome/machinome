# ADR-092: A see-through part is drawn at a tenth of its colour per unit of transmission, after the opaque parts, without writing depth

**Status:** Accepted (at the review of the implementation on 20 December
2026 by the orchestrating agent of the materials campaign, under the
pilot's order of the campaign; an agent's review, not a human reading of
the finished text. "Plain see-through" was ruled by the pilot on
19 December 2026; every other decision below was made by agents under that
delegated review)

**Date:** 2026-12-20

**Change:** [draw-a-part-in-its-material](../../../openspec/changes/archive/2026-12-20-draw-a-part-in-its-material/), the companion of the framework's [make-a-part-of-a-material](../../../../machinome/openspec/changes/archive/2026-12-20-make-a-part-of-a-material/) (framework ADR-209)

**Builds on:** [ADR-076: A part's presented look has one owner](ADR-076-a-parts-presented-look-has-one-owner.md)
(appearances shared per look, and every overlay computed from the plain
material's own values),
[ADR-091: Every lit part is lit by surroundings the viewer makes at mount](ADR-091-every-lit-part-is-lit-by-surroundings-the-viewer-makes-at-mount.md)
(the one lighting every look is drawn under)

## Context

The materials campaign's originating project, the Pobeda car
(`pobeda-car-1955` in the catalogue's `engines-reconstruction`), cannot be
seen into: its glazing is drawn opaque, and its glass, brightwork and paint
differ only in hue. The framework's `make-a-part-of-a-material` gives a
part a `Material` and a `SurfaceMaterial` and publishes each node's own
look under `color`: a `#rrggbb` string when it is a plain colour, otherwise
`{base_color, metallic, roughness, transmission_weight}`, and `{when, on,
off}` with either side one of those, in a document of version 16. This
viewer drew every coloured part at metalness 0.1 and roughness 0.6 and
admitted only a string or a choice of two strings.

The pilot ruled on 19 December 2026: "Keep this fully compatible with
blender", "let's have plain see-through", and "One lighting for all", which
ADR-091 delivered; asked about the pointer on a pane, he struck any new
behaviour. The probe of the campaign's plan, in this machine's headless
browser under software rendering, drew a pane before a seat at an opacity
of 0.1 on front faces without writing depth: it read as a clean windscreen
at 18 ms a frame, where three.js's true transmission took 140 ms, darkened
everything behind by the glass colour and did not draw a rear pane through
a front one.

## Decision

**A part is drawn in its published look, and a part that lets light
through is drawn as plain see-through.**

1. **A look** is `{color, metalness, roughness, transmission}` or none. A
   string colour is the look `{color, 0.1, 0.6, 0}`, so it makes the very
   material it made before; a look object maps `base_color`, `metallic`,
   `roughness` and `transmission_weight` onto it; none keeps
   `MeshNormalMaterial`. A marking keeps its own opaque colour.
2. **See-through.** A look whose transmission T is above 0 is a
   `MeshStandardMaterial` with `transparent: true`,
   `opacity = 1 − 0.9 × T` (`CLEAR_OPACITY` 0.1 at T = 1; 0.73 at T = 0.3),
   `depthWrite: false`, the kind's own single front face, and its colour,
   metalness and roughness. The rule lives once in `src/color.ts`
   (`lookOpacity`, `lookParameters`), read by the rigid and the flexible
   kinds. The framework's OpenSCAD route writes the same alpha.
3. **Order.** Opaque parts are drawn first in the viewer's order;
   see-through parts after them, farther first by their centres, three.js's
   own transparent sort. Depth is not written, so a pane behind a pane is
   drawn through it.
4. **Overlays.** The presentation owner keys an appearance by its kind and
   the four fields of its look, and keeps computing every overlay from the
   plain material's values: a hover or a highlight sets the emissive colour,
   seen at the part's own opacity; a dim multiplies the colour; a ghost
   takes the lesser of the part's opacity and 0.15. `setBaseColor` keeps its
   name and takes a look, moving a mesh between two looks in its place.
5. **A look chosen by state** is switched at each pose on the same body
   between any two looks, three.js moving the part between its opaque and
   transparent lists. A node that publishes no look takes its nearest
   ancestor's, whole. `assembly().color` stays a string or `null`: the base
   colour of the look shown.
6. **Admission.** Viewer API 34 reads document versions 1 to 16. A look
   object has exactly its four keys, a six-digit hex colour and numbers from
   0 to 1; a malformed look, and a look or a choice with a look side in a
   document declaring less than 16, are refused by name before anything is
   drawn. From version 14 on the payload names the kind: `clocked` a
   clocked machine, `program` a running one, neither a posed one.
7. **Picking is unchanged.** A press or a hover names the nearest visible
   part under the pointer, a pane included; `partOnScreen` sees through
   ghosted parts only.

No mount option, handle method or document field is added beyond the look
the document carries.

## What was measured

In this machine's headless Chromium under SwiftShader, which is software
rendering and says nothing of a graphics card:

- **Planted faults.** The applier took 37 rules out one at a time against
  the widget tests: 33 were caught; three survived (an unchanged look
  compared on its colour alone, a whole look handed down only on a
  republish, a flexible part's look to or from none) and each now has a
  test that fails with its fault planted; one cannot be caught (the
  conditional walk below version 15 reading `when` of a choice only, where
  a look object has no `when`). The reviewer planted twenty more in
  `color.ts`, `presentation.ts`, `tree.ts` and `flexible.ts`: all were
  caught. A fault letting a press pass through a see-through part, planted
  in `pickAt` and built, was caught by the browser test of a press on a
  control seen through a pane.
- **The car's existing build, drawn unchanged.** `_build/pobeda_car/viewer.json`,
  version 14, drawn by the bundle before this change and by this one from
  the default view and through the windscreen: none of the 518,400 pixels
  of either view differs.
- **The scratch model** (glass over a seat, a chromed knob, painted steel, a
  filmed pane, a lamp): through a clear pane a pixel of the seat moves by
  9 steps of 255, within the 26 a pane at 0.1 can move; a rear pane is seen
  through a front one; the film is mostly its own colour with the seat
  faintly behind; a green highlight on the clear pane moves that pixel by
  12; a ghosted clear pane keeps its opacity; the lens is see-through, lit
  and see-through on one body. A median frame of 28.7 to 31.7 ms and a
  mount of 84.6 to 110.3 ms.
- **The car's constants tried as materials, in a copy** (the framework's
  evidence): drawn on the build's meshes, the cabin is seen through the
  windscreen and side windows, the glass itself a very faint veil. Mount
  5.35 s and median frames of 30.2 and 30.0 ms, against 5.15 s and 47.8 and
  36.0 ms for the build in the same run.

## Consequences

- Nothing seen through glass is tinted by it, and there is no refraction,
  nor any reflection of the rest of the machine: plain see-through, as
  ruled.
- A clear pane on the white background is a faint grey veil; a clear pane
  over a coloured part is hardly seen at all.
- The chromed knob of the scratch model (metallic 1, roughness 0.05) and
  the copy's chrome read as dark polished metal with a bright top, not
  unmistakably as chrome: a mirror shows the viewer's surroundings
  (ADR-091), which are dark at the sides. Left as it is.
- Two see-through parts that pass through each other, or whose centres
  mislead the order, can be drawn in the wrong order; the car's panes are
  separate solids.
- A highlighted or hovered pane of clear glass shows its highlight at a
  tenth of its strength.
- A press through glass lands on the glass, as on any part in front of a
  control.
- The first switch of a part between opaque and see-through compiles one
  more program.

## Alternatives

- **True transmission** (three.js's physical material): about eight times
  the probe's frame cost, tints everything behind at full strength, and
  does not draw a rear pane through a front one. Deferred by the pilot.
- **Two faces:** two layers of veil, and each pane drawn twice by three.js.
- **Writing depth:** a pane would hide a pane behind it.
- **Raising a highlighted pane's opacity** so its highlight shows: new
  behaviour no project asked for.
- **Per-pixel ordering of see-through parts:** not needed by the car, whose
  panes do not interpenetrate.
- **Combining material and surface in the viewer:** the producer computes
  each node's own look once, for the document and for OpenSCAD alike.

## Review

Accepted at the review of the change's implementation on 20 December 2026
by the orchestrating agent of the materials campaign, under the pilot's
order of the campaign ("orchestrate the campaign with Opus subagents").
That is an agent's review, not a human one. It read the source diff whole,
planted its twenty faults, looked at the pictures of the scratch model and
of the car's build, and accepted where the see-through rule lives, the name
`setBaseColor` kept for a look, and the holder still accepting a plain
colour; it ordered the test of a press through a pane, which was written
with the records. The opacity, the order, the depth rule, the overlays and
the admission rules were decided by agents; the pilot ruled plain
see-through and has not reviewed this record. The pictures are shown to
him.

## Proof

[Design](../../../openspec/changes/archive/2026-12-20-draw-a-part-in-its-material/design.md) and
[evidence](../../../openspec/changes/archive/2026-12-20-draw-a-part-in-its-material/evidence.md)
record the tests, the faults each turns red, the measurements and the
pictures.
