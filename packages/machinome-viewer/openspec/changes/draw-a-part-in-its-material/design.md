## Context

The framework's `make-a-part-of-a-material` design is the authority for these:

- the classes;
- the look a part shows: the surface over the material, transmissions multiplied, base colours mixed in linear light, the finish the surface's;
- inheritance of the whole look down the tree;
- the four forms of `color` and version 16;
- the scratch model (`packages/machinome/tests/materials_project/`).

The viewer receives each node's own look already combined. It computes no combination.

**What exists**, read on the bench at `0b017ce7`:

- **Admission and colour resolution.**
  - `src/color.ts`: `assertColor` (10-22) admits `null`, a string, and from version 14 on `{when, on, off}` over two hex strings. `initialColor` (26-28) returns `off`. `resolveColor` (30-39) returns `off` for a zero condition, `on` otherwise, and refuses a non-finite one.
  - `src/viewer.ts` calls them where the document is walked (4153-4154, and `assertNoConditional` at 4001). Both read `node.color.when` for any object colour.
- **The material kinds.**
  - `src/tree.ts`: `materialForColor` (103-112) makes `MeshNormalMaterial` for `null` and `MeshStandardMaterial({color, metalness: 0.1, roughness: 0.6})` otherwise. `RIGID` (124-131) shades it flat, and `MARKING` (199-211) builds a decal on it.
  - A tree node keeps `colorSpec = data.color ?? inheritedColor` (337, 495, 965) and `color`, the resolved string. `setColor` (695-712) moves meshes to another colour keeping their place, or recolours them with a new place when one side is `null`. `assembly()` (760-768) publishes `color: this.color`.
  - `src/flexible.ts` 428-442: `FLEXIBLE`, the same pair, flat-shaded.
- **The presentation owner.** `src/presentation.ts` keys an appearance by its kind and its colour (`colourKey`, 143-146; `acquire`, 401-428).
  - It reads the plain material's `emissive`, `color`, `transparent`, `opacity` and `depthWrite` once (412-418).
  - It derives the looks from those values (528-537): hover and highlight set `emissive`, dim multiplies `color` by `DIM_FACTOR` 0.35, and ghost sets `transparent`, `opacity = min(base, GHOST_OPACITY 0.15)` and `depthWrite = false`.
  - It keeps a variant whose `transparent` differs from its plain material's, so a second ghost finds its program compiled (`keeps`, 464-466).
  - `drawOrderSort` (203-215) replaces three.js's opaque sort with each mesh's place. The transparent sort is three.js's own, `reversePainterSortStable` (`node_modules/three/src/renderers/webgl/WebGLRenderLists.js` 27-47): farther first, by the object's bounding-sphere centre.
- **Picking.** `src/viewer.ts` `nearestVisibleMesh` (979-996) takes the nearest visible hit of the ray. `pickAt` (1001-1008) names the controls of that mesh, so a press or a hover, ghost included, stops at the first visible part. `partOnScreen`'s search (1215) passes a test that skips ghosted meshes only.
- **three.js 0.156.1** reads a hex colour as sRGB (`ColorManagement.enabled`, `Color.setStyle`), as Blender's hex is (framework design, findings 6 and 7). A transparent `DoubleSide` material is drawn in two passes unless `forceSinglePass` is set (`WebGLRenderer.js` 916, 1456).
- **The probe.** `packages/machinome/workflow/ongoing/materials-probes/glass.html` draws a pane before a seat, a chrome knob and a second pane, as `MeshStandardMaterial({transparent: true, opacity: 0.10, depthWrite: false})` on front faces, with three.js's own transparent sort. The plan records that it read as a clean windscreen and cost 18 ms a frame against 140 ms for three.js's transmission. Those are software-rendering timings in this machine's headless browser, not a graphics card's.

## Goals / Non-Goals

**Goals:**

- Read version 16 and refuse what is malformed or undeclared.
- Draw each look under the existing lighting.
- Draw glass as plain see-through with stated ordering, depth and overlays.
- Switch a look by state.
- Leave every document without a material drawing exactly what it drew.

**Non-goals:**

- true transmission, refraction, tinting of what is behind, coat, sheen and emission (deferred by the pilot);
- per-pixel sorting of see-through parts;
- any new picking or clicking behaviour (struck by the pilot);
- a handle, option or type change;
- materials on markings;
- combining material and surface in the viewer, which is the producer's.

## Decisions

### 1. A look, and the kinds made from it

A **look** is `{color, metalness, roughness, transmission}`, or `null`:

- a string colour is the look `{color, 0.1, 0.6, 0}`;
- a look object maps `base_color`, `metallic`, `roughness` and `transmission_weight` onto it.

`MaterialKind.make` takes a look instead of a colour, and `materialForColor` becomes `materialForLook`:

- `null` gives the `MeshNormalMaterial` as today.
- Any other look gives `MeshStandardMaterial({color, metalness, roughness})`, plus the see-through values of Decision 2.
- `MARKING` keeps building a decal from its own colour as the look `{color, 0.1, 0.6, 0}`. It is unchanged.

**Why the plain colour is unchanged.** A plain colour therefore makes the very material it makes today, and every picture without a material is unchanged. This is proved in pixels (Decision 6).

*Fails without it:* `src/look.test.ts`:

- the material for a string, for a look object and for `null`;
- the values carried;
- a marking's material unchanged.

### 2. See-through: opacity, depth, faces, order

**The values.** A look whose `transmission` T is above 0 is drawn as follows:

- `transparent: true`;
- `opacity = 1 − 0.9 × T`;
- `depthWrite: false`;
- `side` the kind's own, the front face, as every part;
- its colour, metalness and roughness as given.

A look with T equal to 0 keeps today's opaque values. The constant 0.1, the opacity of a part that lets everything through, is `CLEAR_OPACITY` in `tree.ts`. The framework's OpenSCAD route uses the same formula (its Decision 9), and a test on each side holds the same table: T 0 gives 1, T 0.3 gives 0.73, T 1 gives 0.1.

**What a viewer of a model sees:**

- A clear pane shows what is behind it almost unchanged, under a faint veil of its own colour and its reflections of the surroundings at a tenth of their strength. That is plain see-through, as ruled.
- A window film (T 0.3) is mostly its own colour, with the inside faintly behind.
- Nothing behind glass is tinted by it, unlike real glass, which tints by its base colour. That is true transmission, deferred.

**Ordering.** Opaque parts are drawn first, in the viewer's order. See-through parts are drawn after them, farther first by their centres, by three.js's own sort, so a pane occludes nothing and is occluded by an opaque part in front of it. Two see-through parts that interpenetrate, or whose centres mislead the order, can draw in the wrong order. That is the known limit of sorting by object, stated rather than hidden; the car's panes do not interpenetrate.

**Depth is not written.** A pane behind another pane is still drawn: the probe's rear pane is seen through its front pane.

**One face.** Every part of a document is a closed solid shaded flat, and its far side is culled as today. A pane is therefore one layer of veil, as the probe drew it.

*Considered:*

- **Two faces.** Rejected: two layers would double the veil, and three.js would draw each pane twice.
- **Writing depth.** Rejected: a pane would hide a pane behind it.
- **True transmission.** Deferred: about eight times the probe's cost, and it does not draw a rear pane through a front one (plan, "What was measured").

*Fails without it:* `src/look.test.ts`:

- the values for T 0, 0.3 and 1;
- the transparent list, against a mount;
- the rear pane's pixels changing when the front pane is present, against a front pane removed (`tests/test_material_drawing.py`, in the browser).

### 3. Overlays on a see-through part

The owner keeps computing every look from the plain material's own values (ADR-076). A see-through plain material carries `transparent: true`, its opacity and `depthWrite: false`, so:

- **Hover and highlight** set the emissive colour, seen at the part's own opacity: faint on clear glass.
- **Dim** multiplies the colour.
- **Ghost** takes `min(opacity, 0.15)`: a clear pane stays at 0.1, and a film drops to 0.15. Its `transparent` no longer differs from its plain material's, so `keeps` discards that variant like any other.
- **Hiding and showing** are unchanged.

**The appearance key.** An appearance is keyed by its kind and its look: colour, metalness, roughness and transmission, each written under `Object.is` as colours are now. Parts of one look still share one material.

*Considered:*

- **Raising a highlighted pane's opacity** so that its tint shows. Rejected: it is new behaviour no project asked for. It is said to the pilot.

*Fails without it:* `src/presentation.test.ts` and `src/shared-materials.test.ts`:

- two parts of one look share a material, and two looks that differ only in roughness do not;
- each overlay's values on a see-through plain material;
- a put-back restores the plain material.

### 4. Picking stays as it is

This is today's behaviour, unchanged and stated so that nobody is surprised:

- A press or a hover names the nearest visible part under the pointer, whatever its look. A pane before a control takes the press, and a control seen through glass is not pressed through it.
- `partOnScreen` sees through ghosted parts only, so a part behind a pane is not reported at a point the pane covers.

No code changes here. A test pins it, so that a later change to picking is a decision and not an accident.

*Fails without it:* `tests/test_material_drawing.py`: a press at a control seen through the scratch model's pane names nothing, and the same press with the pane hidden names the control.

### 5. Admission, the chosen look and inheritance

**Admission** (`assertColor`, renamed `assertLook`):

- From version 16 on it admits a look object with exactly its four keys, a six-digit hex colour and numbers from 0 to 1, and a `{when, on, off}` whose `on` and `off` are each a hex string or such an object.
- Below version 16 a look object anywhere is refused, naming the version and the node, before anything is rendered.
- The v14 rules for a string choice are kept.

**The walks** of `viewer.ts` (4001, 4154) read `when` only from a choice, never from a look object.

**The chosen look.** `initialLook` and `resolveLook` return the chosen side as a look, by the v14 rule: zero chooses `off`, and a non-finite condition refuses the candidate presentation. `admitPresentation` keeps its atomicity.

**On a tree node:**

- `colorSpec` becomes the look spec, inherited as `data.color ?? inherited` exactly as today: the whole look.
- `setColor` becomes `setLook`. Between two looks it moves meshes keeping their place (`setBaseColor` generalised). When one side is `null` it gives them a new place, as today.
- **Flexible parts** do the same through `FlexibleShape.setLook`.
- **Opaque to see-through.** Between an opaque and a see-through look three.js moves the part between its opaque and transparent lists by itself. The first switch compiles one more program.
- **`assembly().color`** is the look's base colour, or `null`.

*Fails without it:*

- `src/look.test.ts`: admission at 15 and 16; malformed looks; a choice with a look side.
- `tests/test_material_drawing.py`: the lamp of the scratch model, off, on and off. Its `assembly().color`, and a pixel of the lens, see-through then lit then see-through.

### 6. API 34, versions 1 to 16, and the pictures

`package.json` moves both numbers, and `version.test.ts`, `tests/test_documentation.py` and the framework's `docs/conf.py` follow.

**The pictures.** All are taken by the shipped bundle in this machine's headless browser, under software rendering, and their timings are never presented as a graphics card's:

- **(a) The scratch model.** Glass over the seat, the chrome knob, painted steel, the filmed pane, the lamp off and on, and one pane hovered, highlighted, dimmed and ghosted.
- **(b) The car's existing build, drawn unchanged.** The Pobeda car's `_build/pobeda_car/viewer.json`, version 14, is mounted from a scratch directory under the bench that links to the build read-only. It is drawn by cycle 2's bundle (SHA-256 `d200b999…`) and by this one, from the default view and from one view through the windscreen. The two are compared pixel by pixel, and must be equal. Any difference is reported with its count and its largest value.
- **(c) The car's copy with materials** (framework design, "Evidence"). Its published body is mounted the same way, on the existing build's meshes, and drawn from the same two views beside (b). The frame time of each is taken and labelled as software rendering.

*Fails without it:* `version.test.ts`; `tests/test_documentation.py`; (b) itself.

## Risks / Trade-offs

- **Order by object.** See-through parts that interpenetrate, or whose centres mislead, can draw out of order. This is stated. The car's panes are separate solids.
- **Faint overlays on clear glass.** A hover or a highlight on a clear pane is a tenth as strong. It is said to the pilot, and no new behaviour is added.
- **No tint through glass.** Plain see-through does not darken or tint what is behind. That was ruled, and true transmission is deferred.
- **The first switch between opaque and see-through compiles a program.** It is one hitch per look. It is measured in (a) and labelled.
- **Picking stops at glass,** as it stops at any part today. It is pinned and said.

## Tests that go red

`src/version.test.ts` (33, versions to 15), `src/color.test.ts` (messages), `src/shared-materials.test.ts` and `src/presentation.test.ts` (appearances keyed by colour), `tests/test_documentation.py` (API 33), and, before Decisions 1 to 5, the new tests for their stated reasons. Any other red is reported, not adjusted.
