# ADR-094: A coat or a sheen is drawn on three.js's physical material, and every other look on the standard one

**Status:** Accepted (at the review of the implementation on 21 December
2026 by the orchestrating agent of the materials campaign, under the
pilot's order of the campaign; an agent's review, not a human reading of
the finished text. The pilot accepted on 21 December 2026 the scope that
says a look with a coat or a sheen is "drawn on three.js's physical
material; every other document and drawing as it is"; every other decision
below was made by agents under that delegated review)

**Date:** 2026-12-21

**Change:** [draw-a-coat-and-a-sheen](../../../openspec/changes/archive/2026-12-21-draw-a-coat-and-a-sheen/), the companion of the framework's [read-a-blend-parts-surface](../../../../machinome/openspec/changes/archive/2026-12-21-read-a-blend-parts-surface/) (framework [ADR-211](../../../../machinome/docs/adrs/NODE/ADR-211-a-blender-part-shows-the-surface-its-object-has-in-the-file-and-a-surface-may-have-a-coat-and-a-sheen.md))

**Builds on:** [ADR-076: A part's presented look has one owner](ADR-076-a-parts-presented-look-has-one-owner.md)
(appearances shared per look, every overlay computed from the plain
material's own values),
[ADR-092: Every lit part is lit by surroundings the viewer makes at mount](ADR-092-every-lit-part-is-lit-by-surroundings-the-viewer-makes-at-mount.md)
(the one lighting a coat and a sheen are drawn under),
[ADR-093: A see-through part is drawn at a tenth of its colour per unit of transmission](ADR-093-a-see-through-part-is-drawn-at-a-tenth-of-its-colour-per-unit-of-transmission-after-the-opaque-parts-without-writing-depth.md)
(the look, its admission at version 16 and plain see-through, which a
coated glass keeps)

## Context

The framework's `read-a-blend-parts-surface` gives `SurfaceMaterial` a coat
(`coat_weight`, `coat_roughness`) and a sheen (`sheen_weight`,
`sheen_roughness`, `sheen_tint`), by Blender's names, and publishes a look
carrying either as a look object with those keys, in a document of version
17. The need is the Pobeda car's (`pobeda-car-1955` in the catalogue's
`engines-reconstruction`): its Blender master lacquers its two paints at a
coat weight of 0.5 and its ivory plastic at 0.18. This viewer advertised
API 35 and documents 1 to 16, admitted a look object of exactly four keys,
and drew every look on three.js's standard material, which has no coat and
no sheen. three.js 0.156.1's `MeshPhysicalMaterial` extends the standard
material with `clearcoat`, `clearcoatRoughness`, `sheen`, `sheenRoughness`
and `sheenColor`, and keeps every value the presentation owner writes.

The pilot's criteria for the scope were "only what has counterpart in three
makes sense. only what is simple to implement beyond the empirical evidence
makes sense"; the scope he accepted draws a coat and a sheen on the
physical material and every other document as it is.

## Decision

1. **A look carries its coat and its sheen.** `Look` and `MaterialLook`
   gain `coat`, `coatRoughness`, `sheen`, `sheenRoughness` and
   `sheenColor`, internal names written by no host. A string and a
   four-key look object carry the framework's defaults (0, 0.03, 0, 0.5,
   `#ffffff`); a look object's own keys are read when present. Two looks
   are the same, and share an appearance, only when all nine fields are.
2. **One choice of material.** `lookMaterial` in `src/color.ts`, called by
   the rigid and the flexible kinds alike, makes a `MeshPhysicalMaterial`
   from `lookParameters(look)` with `clearcoat`, `clearcoatRoughness`,
   `sheen`, `sheenRoughness` and `sheenColor` set from the look when its
   coat or its sheen is above 0, and otherwise exactly the
   `MeshStandardMaterial` it made before. `sheenColor` is always the
   look's tint, read as sRGB as the base colour is, never three.js's black
   default. A marking keeps its own plain colour. A coated glass is plain
   see-through on the physical material, by the values `lookParameters`
   gives.
3. **Admission of version 17.** API 36 reads document versions 1 to 17. A
   look object has its four keys and exactly one of: nothing more, the
   coat's two, the sheen's three, or both; each number from 0 to 1, the
   tint six-digit hex, a weight of 0 admitted, the order not checked. A
   coat or a sheen in a document declaring less than 17, alone or as a
   side of a choice, and any other key set or value, are refused by name
   before anything is drawn.
4. **Overlays** are computed from the plain material's own five values, as
   ADR-076 has them; `clone()` carries the coat and the sheen into every
   variant. A hover or a highlight sets the emissive colour under the coat;
   a dim multiplies the base colour and leaves the coat's reflection and
   the sheen, so a dimmed lacquered part keeps a faint gloss; a ghost
   takes the lesser of the part's opacity and 0.15.
5. **A look chosen by state** switches a part between a coated or sheened
   look and one without on the same body, `setBaseColor` moving its meshes
   to the other appearance in their place, whichever class its material
   is. `assembly().color` stays the base colour.

No mount option, handle method or public type changes.

## What was measured

In this machine's headless Chromium under SwiftShader, which is software
rendering and says nothing of a graphics card:

- **Planted faults.** The applier took 46 rules out one at a time against
  the widget tests, among them each of the five values set, the tint left
  at three.js's black, the standard material kept for a look with neither,
  each of the nine fields compared and keyed, the gate at 16 and at 18, and
  each admission rule: all 46 were caught. The reviewer planted seven more
  of its own (an overlay's variant made standard, a sheen alone left on
  the standard material, a coat admitted below 17, a tint not read, two
  tints made one look, 17 not listed, a coat number above 1 admitted): all
  were caught.
- **Documents without a coat, drawn unchanged.** The Pobeda car's existing
  build, a version 14 document, and the last cycle's posed materials
  fixture, a version 16 document, drawn by the bundle before this change
  (`c5ef450f…`) and by this one (`46bcd3e8…`) from two views each: none of
  the 518,400 pixels of any of the four pairs differs.
- **The scratch model** (the framework's `tests/coat_project/`). Seen from
  far and narrow so that a panel and its twin are drawn alike, the mean
  difference of each coated panel against its uncoated twin, in levels of
  255, against two pairs of one look at two places (0.93 and 0.75): the
  lacquer (coat 0.5) 2.02, the enamel (0.5) 4.29, the ivory (0.18) 1.18;
  the velvet (sheen 1) against its felt 20.72. The plan's probe, on other
  forms, had measured 4.3, 7.7 and 1.1. The lamp switched on, off and on
  changes its shade's and its cushion's pixels and no other, and off again
  equals off pixel for pixel. A lacquered panel highlighted keeps its coat
  and lights; a ghosted coated part is drawn at the ghost's opacity.
- **The pictures, looked at.** The velvet is plainly paler, with a light
  rim, beside its felt. The lacquered panel shows a crisp glint on one
  facet where its twin shows a softer one in one view of many, and
  otherwise looks like its twin; uncoated panels at a roughness of 0.25
  catch sharp glints too at some angles.
- **The car's copy** (the framework's evidence: its panels' Python colours
  taken off, 226 parts showing the file's surfaces, version 17), drawn on
  the build's meshes beside the build: its paint deeper and glossier, its
  chrome dark polished metal, its cabin seen through clear glass (the
  bench's cloth, the ivory wheel, the door cards), its rubber black. The
  coat is not seen apart from the paint's lower roughness. Mount 4.1 s
  against 4.0 s for the build; median frames 53.7 and 30.5 ms against 30.6
  and 26.9 ms.
- **The first switch** of the lamp to its coat and sheen, which compiles
  the physical program, took about 110 ms more than a later one.

## Consequences

- Every document without a coat or a sheen draws the picture it drew.
- The sheen is plain to see. The coat is faint under the viewer's plain
  surroundings: a lacquered part and its twin look nearly alike from most
  views, and the coat adds a crisper highlight where one falls.
- A dimmed coated or sheened part keeps its coat's reflection and its
  sheen; no rule is added for it.
- Only coated or sheened parts pay for the physical material's program and
  per-pixel cost; the first switch of a part to it compiles one more
  program.
- three.js's coat and sheen are its own models of Blender's inputs, not
  Blender's renderers'; nothing is claimed beyond the pictures.

## Alternatives

- **The physical material for every look:** almost the same picture, but
  another program and other uniforms (the IOR, the specular), so every
  picture would move; nobody asked.
- **A separate kind for coated parts:** a kind names a family of meshes
  (rigid, flexible, marking); a coat is a look, and the appearance key
  already separates looks.
- **Dimming the coat's reflection and the sheen:** a new overlay rule no
  project asked for.
- **Three.js's default sheen colour:** black, which draws no sheen at any
  weight.

## Review

Accepted at the review of the change's implementation on 21 December 2026
by the orchestrating agent of the materials campaign, under the pilot's
order of the campaign. That is an agent's review, not a human one. It read
the source diff whole, planted its seven faults, rewrapped one comment and
looked at the scratch model's pictures; the pictures of the car's copy were
taken after it, by the applier that wrote these records, and looked at by
the reviewer when it read them, where it also brought the scenario of the
lacquered panel and its twin to what its test holds. The pilot accepted
the scope that puts a coat and a sheen on the physical material; the
internal names, the admission rules, the dim keeping the gloss and the
tests were decided by agents. The pilot has not reviewed this record; the
pictures are shown to him.

## After the merge of the one simulation model

On 21 December 2026, at the pilot's request, the bench that holds this
decision took in the branch `unified-model` (at `6d5e467a`), the change
`unify-the-simulation-model`: the viewer reads one document form, version
17, alone, and refuses every other by name. Both lines had taken viewer
API 36 and document version 17. The merge has them share the two numbers:
a coat and a sheen are keys a look of the one form may carry. That is the
resolution of the orchestrating agent that made the merge, not a ruling of
the pilot's.

Of this record, on that line:

- Decision 3 no longer admits a ladder. API 36 reads version 17 alone; a
  document declaring less is refused by its version before its looks are
  read, whatever they carry. The check of a coat against the document's
  version stays in `color.ts`, as the look's own check does on that
  branch; no document reaches either and no test fails without them.
- The sets of keys a coat and a sheen come in, the physical material, the
  sheen's white default, the overlays and the look chosen by state stand
  as decided, and their tests pass unchanged: the same pairs, the same
  thresholds.
- The fixtures are two, `posed` and `counting`, each a document of the
  one form; the twin that declared a time base went with the declaration.
- The picture of a document without a coat or a sheen is compared with
  the bundle built from `6d5e467a` (SHA-256 `3581283f8223…`), on the
  previous cycle's fixture `materials/posed` from the same two views: 0
  of 518,400 pixels differ in each. The car's build is of an older form,
  which neither bundle opens; its pictures stay those taken before the
  merge until the car is migrated, which is that change's campaign.
- Measured again on the merged bundle (SHA-256 `b9560affa10c…`), under
  software rendering: every figure of the pairs, the lamp and the
  highlight is the one recorded above, to the last digit (lacquer mean
  2.02, enamel 4.29, ivory 1.18, cloth 20.72, against 0.93 and 0.75 for
  one look at two places; the lamp's switch changes 7,608 pixels, none
  outside its two parts).

The spec text is carried in the open change's deltas (`viewer-package`:
"A part with a coat or a sheen is drawn on three.js's physical material"
and "A look's coat and sheen are read whole") until that change is
archived.

## Proof

[Design](../../../openspec/changes/archive/2026-12-21-draw-a-coat-and-a-sheen/design.md) and
[evidence](../../../openspec/changes/archive/2026-12-21-draw-a-coat-and-a-sheen/evidence.md)
record the tests, the faults each turns red, the measurements and the
pictures.
