## Context

The framework's `read-a-blend-parts-surface` design is the authority for these:

- the five parameters and their defaults: coat weight 0, coat roughness 0.03, sheen weight 0, sheen roughness 0.5, sheen tint `#ffffff`;
- the look a part shows: the surface's coat and sheen, none for a material alone;
- the keys a look object carries at version 17 (its Decision 6): the coat's two only at a coat weight above 0, the sheen's three only at a sheen weight above 0, in a fixed order;
- the gate: 17 above 16, 15 and 14;
- the scratch model, `packages/machinome/tests/coat_project/`.

The viewer receives each node's own look already combined, as it did at version 16.

**What exists**, read on the bench at `2f426ae3`:

- **The look** (`src/color.ts`):
  - `Look` (36-41) and `MaterialLook` (44-49) carry colour, metalness, roughness and transmission;
  - `plainLook` (52-54) and `lookOf` (57-63) make them from a string or an admitted side;
  - `sameLook` (66-70) compares the four;
  - `lookParameters` (83-89) gives the standard material's values, plain see-through when the look lets light through.
- **Admission.** `assertLookObject` (100-124) refuses a look below version 16, any key set but the four, a colour that is not hex and a number outside 0 to 1. `assertLook` (130-154) applies it to a look and to each side of a choice. `src/viewer.ts` calls it where the document is walked (4194).
- **The kinds.**
  - `materialForLook` (`src/tree.ts` 110-115) makes `MeshNormalMaterial` for no look and `MeshStandardMaterial(lookParameters(look))` otherwise. `RIGID` (137-144) shades it flat, and `MARKING` (223-225) draws a marking in its own plain colour.
  - `materialForFlexible` (`src/flexible.ts` 433-438) makes the same pair, flat-shaded.
- **The presentation owner** (`src/presentation.ts`).
  - `materialLook` (136-146) turns an `Appearing` into a `MaterialLook`.
  - `lookKey` (178-182) keys an appearance by the four, so parts of one look share a material.
  - The overlays write five values, `emissive`, `color`, `transparent`, `opacity` and `depthWrite`, read once from the plain material (`acquire`, 439-466) and composed in `materialFor` (554-605). A variant is a `clone()` of the plain material with those five set.
  - `setBaseColor` (328-336) moves a mesh to another look's appearance, keeping its place.
- **A tree node's look.** `setLook` (`src/tree.ts` 720-737): between two looks, `setBaseColor` moves the meshes keeping their place; when one side is no look they take a new place.
- **three.js 0.156.1** (`node_modules/three` at the bench's root):
  - `MeshPhysicalMaterial` extends `MeshStandardMaterial` (`src/materials/MeshPhysicalMaterial.js` 6). It adds `clearcoat`, `clearcoatRoughness` (default 0), `sheen` (default 0), `sheenRoughness` (default 1) and `sheenColor` (default black, `0x000000`), and keeps `color`, `emissive`, `transparent`, `opacity` and `depthWrite`, so every value the owner writes is there.
  - A coat is drawn only when `clearcoat > 0` and a sheen only when `sheen > 0`: the uniforms are set under those conditions (`src/renderers/webgl/WebGLMaterials.js` 388, 412). The sheen's colour is `sheenColor × sheen` (390), as Blender's sheen is its tint times its weight.
  - The scene's environment lights both materials alike (`src/viewer.ts` 497-504 relies on three.js applying it to every `MeshStandardMaterial`).
- **The probe.** `packages/machinome/workflow/ongoing/materials-probes/coat.html` draws the car's three coated materials with and without the coat under the built viewer's lighting. The plan records the difference over the drawn pixels: on average 4.3, 7.7 and 1.1 levels of 255 for the blue, the enamel and the ivory, and up to 33, 36 and 61 at the highlight. That is a crisper highlight and a slightly brighter edge, in this machine's headless browser under software rendering.

## Goals / Non-Goals

**Goals:**

- Read version 17 and refuse what is malformed or undeclared.
- Draw a coat and a sheen on three.js's physical material.
- Draw every part without them exactly as today.
- Keep the overlays, the choice by state and flexible parts working on such a part.

**Non-goals:**

- the emission, alpha, IOR, specular, anisotropy and the coat's tint and IOR (out of the accepted scope);
- dimming a coat's reflection or a sheen (no new overlay rule);
- a handle, option or public type change;
- a coat or a sheen on a marking.

## Decisions

### 1. A look carries its coat and its sheen

`Look` and `MaterialLook` gain five fields, named here for the viewer's own code and written by no host: `coat`, `coatRoughness`, `sheen`, `sheenRoughness` and `sheenColor` (a hex string in `Look`, a `THREE.Color` in `MaterialLook`).

- `plainLook` gives them the framework's defaults: 0, 0.03, 0, 0.5, `#ffffff`.
- `lookOf` reads them from a look object's keys when present, and the defaults otherwise.
- `sameLook` and `lookKey` compare and key all nine, so a coated and an uncoated look of one colour are two appearances and never share a material.
- `materialLook` carries them, the tint read by three.js as sRGB as the base colour is.

*Fails without it:* `src/coat.test.ts`:

- the look of a string and of a four-key object has the defaults;
- a coated object's look has its two, a sheened one's its three;
- two looks differing only in coat roughness are not the same look and key apart.

### 2. The physical material for a coat or a sheen, the standard one otherwise

A look whose `coat` or `sheen` is above 0 is drawn on `MeshPhysicalMaterial`, made from `lookParameters(look)` and:

| three.js | from the look |
| --- | --- |
| `clearcoat` | `coat` (`coat_weight`) |
| `clearcoatRoughness` | `coatRoughness` (`coat_roughness`) |
| `sheen` | `sheen` (`sheen_weight`) |
| `sheenRoughness` | `sheenRoughness` (`sheen_roughness`) |
| `sheenColor` | `sheenColor` (`sheen_tint`) |

Every look with neither makes exactly the `MeshStandardMaterial` it made before this change, from the same `lookParameters`. The choice lives in one function of `src/color.ts` that both `materialForLook` (`RIGID`) and `materialForFlexible` (`FLEXIBLE`) call, so rigid and flexible parts cannot drift. `RIGID` and `FLEXIBLE` set `flatShading` on whichever they get. `MARKING` stays the plain look of the marking's colour.

**Why the standard material stays for every other part.** A physical material with no coat and no sheen would draw almost the same, but it compiles another program: `PHYSICAL` is defined, and the IOR, specular intensity and specular colour are uniforms of their own. "Almost" is not the rule. Every document published before this change must draw the picture it drew, and that is proved in pixels (Decision 6), not argued.

**The tint.** three.js's `sheenColor` defaults to black, which would draw no sheen whatever its weight; Blender's default tint is white. The viewer always sets `sheenColor` from the look, whose default is white, never from three.js's default.

**Transmission and a coat together** (the coated glass): plain see-through on the physical material, by the values `lookParameters` already gives.

*Considered:*

- **The physical material for every look.** Rejected: it moves every picture, and nobody asked.
- **A separate kind of material for coated parts.** Rejected: a kind names a family of meshes (rigid, flexible, marking); a coat is a look, and the appearance key already separates looks.

*Fails without it:* `src/coat.test.ts`:

- a four-key look and a string make a `MeshStandardMaterial` that is not a `MeshPhysicalMaterial`;
- a coated look makes a physical one with `clearcoat` 0.5 and `clearcoatRoughness` 0.03;
- a sheened look's `sheen`, `sheenRoughness` and `sheenColor`, white by default;
- a coated glass's transparency and opacity;
- the rigid and the flexible kinds alike;
- a marking unchanged.

### 3. Admission of version 17

`assertLookObject` admits, beside `base_color`, `metallic`, `roughness` and `transmission_weight`, exactly one of these sets of further keys: none; `coat_weight` and `coat_roughness`; `sheen_weight`, `sheen_roughness` and `sheen_tint`; or all five. The rules:

- **Below version 17** a look carrying any of the five is refused, naming the node and the version: a coat or a sheen is declared from version 17 on.
- **Any other key set** is refused, naming the keys, as today: one key of a coat without the other, or a key no look has.
- **Each number** is from 0 to 1, and the tint is a six-digit hex colour.
- **A weight of 0** is admitted: the producer never writes one, and a reader drawing nothing for it loses nothing.

The order of the keys is not checked; the producer's order is its own. The rules apply to a look alone and to either side of a choice, through `assertLook`, as at 16.

*Fails without it:* `src/coat.test.ts`:

- version 16 with a coat key refused, naming 17;
- version 17 admits each of the four sets;
- `coat_weight` alone refused;
- `sheen_tint` `'white'` refused;
- `coat_roughness` 2 refused;
- a choice with a coated side at 16 refused and at 17 admitted.

### 4. Overlays on a coated or sheened part

The owner keeps computing every look from the plain material's own five values (ADR-076). `MeshPhysicalMaterial` has all five, and `clone()` carries its coat and its sheen into every variant. So:

- **Hover and highlight** set the emissive colour, under the coat, as on any part.
- **Dim** multiplies the base colour. The coat's reflection and the sheen are not dimmed, so a dimmed lacquered part keeps a faint gloss. No rule is added for it; it is said to the pilot.
- **Ghost** takes `min(opacity, 0.15)` with no depth written, as on any part.
- **Hiding, showing and putting back** are unchanged.

*Fails without it:* `src/coat.test.ts` with the owner:

- each overlay's variant of a coated plain material is a `MeshPhysicalMaterial` with the plain material's `clearcoat` and `sheen`, and the overlay's five values;
- a put-back restores the plain material.

### 5. A look chosen by state, with a coat on one side

`resolveLook` returns the chosen side with its coat and its sheen. Between two looks `setLook` moves the meshes to the other look's appearance keeping their place (`setBaseColor`), whether the material changes class or not. The first switch to a material of the other class compiles one more program, as the first switch between opaque and see-through already does. `assembly().color` stays the base colour.

*Fails without it:*

- `src/coat.test.ts`: a tree node switched from a coated look to an uncoated one and back is on a physical, then a standard, then a physical material, with the same place;
- `tests/test_coat_drawing.py`: the fixture's lamp switched on, off and on, its shade and cushion pixels changing and every other pixel unchanged.

### 6. API 36, versions 1 to 17, and the pictures

`package.json` moves both numbers. `src/version.test.ts`, `tests/test_documentation.py` and the framework's `docs/conf.py` follow.

**The pictures** are taken by the shipped bundle in this machine's headless browser, under software rendering. Their timings are labelled so and never presented as a graphics card's.

- **(a) The scratch model** (`tests/fixtures/coat/`): the lacquered, enamel and ivory panels beside their uncoated twins, the cloth beside its twin, the coated glass, and the lamp off and on. Recorded: the mean and largest difference over each coated panel against its twin, written beside the plan's 4.3, 7.7 and 1.1 levels (largest 33, 36 and 61). The plan's figures were taken by the probe on a ball and a wing-like form; the scratch model's panels are other forms, so no equality is expected and the figures are recorded, not held to the plan's. What `tests/test_coat_drawing.py` holds is that a lacquered panel differs from its twin and that the lamp's switch changes its shade and cushion and nothing else.
- **(b) Unchanged pictures.**
  - The Pobeda car's existing build (`_build/pobeda_car/viewer.json`, read only, version 14) is mounted from a scratch directory of links, as the last cycle did. It is drawn by the bundle built from the base and by this one, from the default view and through the windscreen.
  - The last cycle's `tests/fixtures/materials/` posed document (version 16) is drawn the same two ways.
  - Every pair must be equal pixel for pixel; any difference is reported with its count and its largest value.
- **(c) The car's copy** whose panels show their file's surfaces (the framework's task 8.3) is mounted on the existing build's meshes and drawn from the same two views beside (b). The pictures are looked at and described in `evidence.md`: paint, chrome, glass, rubber, cloth, and the lacquer on the paint.

*Fails without it:* `src/version.test.ts`; `tests/test_documentation.py`; (b) itself, as a test of `tests/test_coat_drawing.py` that runs when its pictures are asked for, as `tests/test_material_drawing.py`'s `PicturesTest` does.

## Risks / Trade-offs

- **[Two materials' programs.]** → A model that switches a part between a coated and an uncoated look compiles one more program at the first switch. This is measured in (a) and labelled as software rendering.
- **[Dim keeps the gloss.]** → A dimmed coated part keeps its coat's reflection and its sheen. It is said, and no rule is added.
- **[three.js's coat and sheen are not Blender's renderers'.]** → They are three.js's own models of the same inputs. The pictures are the evidence, and nothing is claimed beyond them.
- **[The physical material costs more per pixel.]** → Only coated or sheened parts pay; every other part keeps its material.

## Tests that go red

Before Decisions 1 to 5, the new tests go red for their stated reasons. After them, the pins of `src/version.test.ts` (API 35, versions to 16) and `tests/test_documentation.py` (API 35) go red and are corrected, and so does any pin of the words refusing a look's keys. Any other red is reported, not adjusted.
