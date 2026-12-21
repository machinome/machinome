# Materials: what a part is made of and how it is drawn

Plan, provisional. Written 19 December 2026 from the workspace conversation
of that day, in which the pilot asked for a way to see the interior of the
Pobeda car through its glass and settled, question by question, the
direction recorded here. Working record, not a promise: nothing here is
ratified, no ADR is accepted by it, no OpenSpec change is cut from it, and a
baseline spec or an accepted ADR outranks every sentence.

What is the pilot's is listed under "What the pilot ruled", in his words.
Everything else — the spellings, the internal forms, the measurements and
the order of work — is this note's proposal. Under the workspace contract
every developer-facing name below is presented to the pilot and ratified by
him before it is built; "The names he ratified" records the ones presented
to him one at a time after the direction was settled.

## The finding

The originating project is the Pobeda car, `pobeda-car-1955` in the
catalogue's `engines-reconstruction` repository. Its panes are ordinary
solids and its own record says so: "Glazing uses opaque, tinted solids"
(`docs/body/README.md`). They take one colour constant, `GLASS`, from
`simulation/body/forms.py`; the body takes `PAINT` and the brightwork
`BRIGHT` from the same file. The interior can be seen only by hiding the
Glazing layer.

What the framework offers today:

- A node's `color` is six hexadecimal digits, fixed or chosen between two
  by `color_when`. The document carries no opacity and no finish.
- The browser viewer draws every part with one look, metallic 0.1 and
  roughness 0.6, under a sky-and-ground fill light and one sun, with no
  surroundings to reflect. Steel, brass, rubber and glass differ only in
  hue.
- The catalogue names materials through colours: about 220 colour
  constants are named after one (`STEEL` 83, `IVORY` 21, `BRASS` 15,
  `BRIGHT` 14, `GLASS` 8, counted by text search on 19 December 2026).
- `machinome.production.material.Material(name, *, density_kg_m3=None)` is
  published since 0.8.0 and documented in the manual's API reference. Its
  one reader is production's solid-mass calculation. No project constructs
  one.
- An earlier intention asks for part of the same thing: the Enigma I's
  wires that fade while a key is held
  (`workflow/ongoing/enigma-route-highlighting.md` in the workspace
  repository, 22 November 2026).

A second finding was met on the way and is recorded in `warts.md`: a colour
string that is not six digits is accepted by the export and by the browser
viewer and drawn wrong, with no message.

## What the pilot ruled

In the order he ruled it, 19 December 2026.

- **Glass is a material, and materials are done properly.** "I think we
  need proper material implementation. and glass would be a material."
- **One `Material`, at `machinome.material`, declared by the model.** "I
  think material can be one thing used in different contexts. a model for
  material. so Material would become machinome.material, model declares a
  material".
- **The old import path keeps working and warns.** "moving the class: keep
  supporting the old path with a deprecation warning."
- **A replica is a different model, and material belongs to the model.**
  "the replica case is a different model, really. [...] The production
  layer says which technique you'll use for something, or if something is
  sourced or produced. The material has to be property of the model, and
  there may be a surface material."
- **The surface is a different kind.** "I think SurfaceMaterial should be a
  different kind."
- **Seeing through belongs to the mass, and a surface may have its own.**
  "This is property of the mass. If we apply a paint, that reduces opacity
  (but this could also have its own opacity [...]). maybe the overall
  opacity must be a multiplication of both." Told that what multiplies is
  what each lets through, not the opacities, he answered "so, this is
  good", adding window film as a surface that lets light through.
- **Alternatives with `|` are deferred.** `material = PLA | PETG`, the
  first being the default, and the same for surfaces, as a car's factory
  colours: "this belongs to the workflow plan and roadmap, but I'll defer
  until we have empirical evidence."
- **Fully compatible with Blender.** "Keep this fully compatible with
  blender."
- **Density stays as it is.** "ok, no removal of density", and of its
  spelling `density_kg_m3`, "ok, so just keep". Nothing about mass is added
  or designed now.
- **`color` as a string is deprecated; a colour is a material.** "color
  will become deprecated. I think we can have a helper Color(hex_code)
  that's a simple material, with string generating a deprecation warning.
  declaring color is a declaration of material. two materials on the same
  seems a conflict."
- **A generic `when`, positional; `color_when` deprecated.** "let's use
  when then. color_when becomes deprecated, warns and wraps when." Its
  form: "no on off named paremeters, just ordered parameters, like a ? :
  in javascript. when condition, something, otherwise." Its kind is taken
  from what it is given: "we just get the type of the second and third
  parameters (that need to be the same or compatible)". It is not renamed
  for materials: "I don't want to rename to material_when."
- **Defaults.** "Color implements metallic and roughness as today, new
  classes use blender's defaults."
- **One lighting for all.** "It's okay to have some disruption, we don't
  need to preserve an experience that was not planned. Things will render
  differently and better. Let's go One lighting for all."
- **Glass is drawn as plain see-through.** "let's have plain see-through".
- **Production: only the class moves.** Asked whether production should
  also start reading the model's material: "yes, stop at the move".

Struck by the pilot as no part of this: what the pointer does on a pane.
The note's author had listed it as an open question; it is not one.

## The names he ratified

Presented to him one at a time later the same day, each with what a
developer writes, what it does and the need behind it.

- **The four look parameters are Blender's**: `base_color`, `metallic`,
  `roughness`, `transmission_weight`. "ok, take from blender."
- **`when` is imported from `machinome.math`**, beside `min`, `max`,
  `clamp`, `sign`, `ramp` and `piecewise`, the module the refusal of a
  symbolic `if` already points to. Accepted as proposed.
- **The helper is `Color`, in `machinome.material`.** The internal class
  of the same name in `machinome.node.presentation`, which no model
  imports, is left alone. Accepted as recommended.
- **`Color(hex)` is a `SurfaceMaterial`**, not a `Material`: a colour is
  what is seen on the outside. A part with a colour takes a real material
  beneath it without its colour line changing, and a part with only a
  colour has no material, so it stays unknown to a later bill of
  materials. Accepted as recommended; the note's first reading, a
  `Material`, is withdrawn.

## The shape

Illustration of what a project would write. The numbers are illustrative.

```python
from machinome.material import Material, SurfaceMaterial, Color
from machinome.math import when

STEEL  = Material('steel', density_kg_m3=7850,
                  base_color='#8a8d8f', metallic=1, roughness=0.4)
GLASS  = Material('glass', base_color='#eef3f2', transmission_weight=1)
PAINT  = SurfaceMaterial('body paint', base_color='#5288a4', roughness=0.3)
CHROME = SurfaceMaterial('chrome', base_color='#e1e5de', metallic=1,
                         roughness=0.05)
FILM   = SurfaceMaterial('window film', base_color='#20242a',
                         transmission_weight=0.3)

class FrontGlass(Handed):
    material = GLASS

class Wing(HandedSkin):
    material = STEEL
    surface = PAINT

class Lit(CadQueryNode):
    live = SignalPort()

    @property
    def color(self):
        return when(self.live.value > 0.5, Color('#ff4b22'), Color('#682e2a'))
```

- **`Material` is the mass.** Its look describes its bare skin. It keeps
  `name` and `density_kg_m3` exactly as published.
- **`SurfaceMaterial` is a coating**, with the same look and nothing else.
- **The look is the Principled BSDF's**, by Blender's names, ranges and
  meanings. The first cut carries four inputs: `base_color`, `metallic`,
  `roughness`, `transmission_weight`. The rest of the node keeps Blender's
  names for when a project needs them. Blender's volume slot, should it
  ever be wanted, belongs to `Material` and never to a surface.
- **`Color(hex)` is a `SurfaceMaterial` with only a base colour**, drawn
  at today's metallic 0.1 and roughness 0.6. A part's colour and a second
  surface are therefore two of a kind, and refused; a colour over a
  `Material` is one of each.
- **A node carries at most one of each kind**, found by its type under
  whatever name the project gives it, as `App` is, and inherited through
  its classes. Two of one kind are refused when the class is defined. A
  material is no part of a part's identity: changing one rebuilds no
  geometry.
- **What is shown is the surface over the material.** What passes through
  is the product of what each lets through; the body's colour shows
  through a surface in the same proportion; the finish is the surface's.
- **`when(condition, something, otherwise)`** is a true conditional: only
  the chosen side is evaluated. It chooses between numbers and between
  things made of numbers, a material among them. It cannot choose which
  parts exist or what shape they have.
- **Colours stay written `#RRGGBB`.** With transmission, Blender's base
  colour is the tint of the light passing through, so clear glass is near
  white; the car's present `#5c7b89` is a paint colour and too dark for it.

## What was measured

In the viewer's own headless browser, on the three.js it pins (0.156.1),
under software rendering, with the viewer's lights. The pages are in
`materials-probes/`; the pictures were scratch files and are not kept.

- **An eight-digit colour today** (`#5c7b8940` on a pane before a block):
  the export writes it as given, the browser viewer draws the pane opaque
  and grey, the OpenSCAD route refuses the model, and `color_when` refuses
  it by its own check.
- **Metals need surroundings.** With none, chrome and bare steel are black
  with one highlight. three.js's stock room is not enough: chrome stays
  mostly black. Plain bright surroundings in the viewer's own light
  colours make both read as metal. Generating them took 75 ms.
- **Surroundings added on top of the fill light count the ambient light
  twice**: non-metals come out brighter and flatter. With the surroundings
  replacing the fill light and the sun kept, non-metals look close to
  today, slightly softer, and metals read as metal. This is the "one
  lighting for all" the pilot chose.
- **Corrected by the first cycle (19 and 20 December 2026).** "Close to
  today" rested on a probe whose surroundings lay on their side (Y up),
  which is where today's fill light itself points: three.js aims it at +Y
  and the viewer never turns it, so a Z-up model was lit from the side.
  Upright surroundings at the probe's colours would have been about 2.6
  times the fill, and plain upright ones draw a box's two side faces
  alike from the default view, which shares the sun's azimuth. The cycle
  therefore set the surroundings at the fill light's own brightness
  (1.2/π of its colours) and graded them from front to back
  (`materials-probes/orient.html` draws the four ways). Measured on the
  built viewer: a part keeps the light its own colour returned, and on
  top of it reflects its surroundings by 0.012 to 0.014 of linear light
  whatever its colour, about a fifth more on a mid grey and several times
  its own on a near-black part. Two consequences follow for the third
  cycle and are the pilot's to see in pictures: the sky a metal reflects
  is about 0.38 of white, darker than in the probe pictures he was shown;
  and dark parts are drawn visibly lighter.
- **Glass.** A pane before a seat, a chrome knob and a second pane: plain
  see-through at 10 % reads as a clean windscreen and costs 18 ms a frame;
  three.js's true transmission costs 140 ms a frame, darkens everything
  behind it by the glass colour at full strength, and does not draw the
  rear pane through the front one.
- **three.js 0.156.1 has Blender's parameters** except subsurface
  scattering and the coat's own index and tint; everything beyond the base
  row needs its physical material in place of the standard one.

Not measured: partly metallic values; the cost of any of this on a
graphics card. A real model before and after the one lighting was
photographed in the first cycle (the Pobeda car and the Otto engine; the
pictures are scratch files of the bench, not kept in git).

## Scope of the first change

What the Pobeda needs for its glass, its chromed parts and its painted
steel, and no more.

**Framework** (`packages/machinome`)

- `machinome.material`: `Material` moved there with its two existing
  fields and the four look inputs; `SurfaceMaterial`; `Color`. The old
  path `machinome.production.material` warns and keeps working.
- The declaration on a node, by type, one of each kind.
- A colour string under `color` warns. The name `color` stays recognised
  where the value is computed, as a property or assigned in `simulate()`.
- `when`, with its counterpart wherever an expression is evaluated: plain
  Python, the viewer and OpenSCAD, and its case in the shared corpus.
  `color_when` warns and wraps it.
- The document: a new version, written only when a part needs it. Each
  part carries the one look it shows; a part whose material depends on
  state carries its conditions and its candidates.
- The OpenSCAD route shows what passes through as alpha and ignores the
  finish.

**Viewer** (`packages/machinome-viewer`)

- Reads the new version and draws each part's look.
- One lighting for every part: plain bright surroundings in place of the
  fill light, the sun kept.
- Glass as plain see-through: a fully transmitting pane at about 10 % of
  its base colour, less transmission scaling from there to opaque.
- A part whose material depends on state is switched at each pose.

**Records**: the public contract skill, the manual's API reference, which
names the old path, and both packages' changelogs.

**The car**, in its own repository: the constants of
`simulation/body/forms.py` become materials (`GLASS` is used in 4 files,
`PAINT` in 31, `BRIGHT` in 15), and `docs/body/README.md` loses its
sentence about opaque glazing.

## Left out and deferred

- **`|` alternatives**, deferred by the pilot until a project brings the
  evidence. No project constructs a material today, and the Pobeda's
  documents list no factory colours.
- **Production reading the model's material.** It is where "material is a
  property of the model" leads, and it is its own change: a bare colour
  would otherwise appear in a bill of materials as a material, a part
  fused from children of different materials needs a rule, and `Cut`'s
  sheet would no longer name one. The ratified requirement "Printed SHALL
  allow unspecified material and retain that uncertainty" stands until
  then.
- **The rest of Blender's parameters**: coat, sheen, emission, the index
  of refraction, alpha; and its volume slot.
- **True transmission and refraction** in the viewer. The material stores
  Blender's transmission, so the drawing can change later without changing
  a model.
- **Materials read from a Blender file.** `BlenderNode` reads a mesh, not
  its material; the car's materials are written in Python in this cut.
- **Materials read from STEP or 3MF files**, and flexible parts.

## What is still to be ratified

Nothing the pilot has been shown. The two classes' remaining spellings
(`SurfaceMaterial` is his name, `Material` and its `name` and
`density_kg_m3` are published) appeared in "The shape" as he saw it.
Anything a developer would write that is not on this page is presented to
him before it is built.

The question this note first listed here, what a material, a surface and
a computed `color` mean together, is answered by `Color` being a
`SurfaceMaterial`: a computed `color` is a surface chosen by state, a
second surface beside it is refused, and a `Material` beneath it is shown
through it by the rule above.

## What this note does not claim

No measurement here was taken on a model of the catalogue. A name here
exists in the framework only where "The campaign" below records its cycle
as done.

## The campaign

Ordered by the pilot on 19 December 2026, after he was shown the cut below:
"Ok, orchestrate the campaign with Opus subagents". The cut is the note's;
he did not amend it.

Bench `machinome/WTs/materials`, branch `materials`, base main `14c414e1`.
The cycles are stacked on that one branch, in order, because the third
needs the first two. One agent at a time; an Opus agent proposes and
another applies; agents never commit; the orchestrating agent reviews each
proposal before its planning commit and each implementation before its
closing commit, and makes both commits. Integration into main is the
pilot's to order and is not part of the campaign.

| # | Change | Package | What it does | Judged on |
| - | --- | --- | --- | --- |
| 1 | one lighting | viewer | plain bright surroundings light every part, in place of the fill light; the sun stays | the Pobeda car and catalogue models, before and after |
| 2 | `when` | framework and viewer | `machinome.math.when`, a true conditional wherever an expression is evaluated; `color_when` warns and wraps it | the Pobeda's lamps and its seat and selector limits |
| 3 | materials | framework and viewer | `machinome.material`, the declaration on a node, the string deprecation, the new document version, the viewer drawing each look, glass as plain see-through | the Pobeda's glass, brightwork and paint |
| 4 | the car | `engines-reconstruction` | the constants of `body/forms.py` become materials | the car itself; waits for the merge |

No cycle adds a developer-facing name beyond those ratified above. One
that seems to need another stops and returns to the pilot.

### Progress

The three framework cycles are on main since 20 December 2026, merge commit
`8cb74f01`, on the pilot's order of that day: "commit and merge everything
to main, and fix whatever happens incrementally later". Not pushed. Each
cycle's record is its archived change.

The export of one layer was merged into main while the campaign ran and
took viewer API 33, ADR-208 and viewer ADR-091, so at the merge the
campaign's numbers moved up by one: the conditional is viewer API 34 and
ADR-209, materials viewer API 35 and ADR-210, the lighting viewer ADR-092,
a see-through part viewer ADR-093. Document versions 15 and 16 did not
move. The archived changes keep the numbers they were written with; the
entries below use the merged ones.

The whole framework suite ran on the bench before the merge of main into it
(2 failed, both red before the campaign; 5529 passed); on the merged tree
only the tests beside the conflicts and the renumbering ran before main
moved, and the whole suite after.

- **1, one lighting: closed on the bench, 20 December 2026**, commits
  `13d53534` (proposal) and `48df50d7` (implementation), viewer change
  `light-every-part-from-its-surroundings`, viewer ADR-092. The design
  expected the reflection within 5 %; it measured about a fifth on a mid
  grey, and the orchestrating agent accepted it under the delegated
  review, reading the pilot's "Things will render differently and better"
  as covering it. The pilot has not ruled on the reflection, the grading
  or the sky's brightness; all three are constants he is shown in
  pictures.
- **2, `when`: closed on the bench, 20 December 2026**, commits `62ed21dc`
  (proposal) and `0b017ce7` (implementation), framework change
  `choose-by-a-condition` with the viewer's `read-a-conditional`,
  ADR-209. `when(condition, something, otherwise)` from `machinome.math`,
  as the pilot ruled; published as OpenSCAD's `(C ? A : B)` in a document
  of version 15, read by viewer API 34; `color_when` deprecated and
  returning what `when` returns, its nine catalogue models publishing the
  same bodies. Decided by agents under the delegated review, and told to
  the pilot as limits he has not ruled on: with plain numbers Python
  computes both values, which reaches a model posed at its drivers' values
  and a simulation built at its starting state (the proposal's remedy,
  not-a-number from `sqrt`, `asin`, `acos`, `floor` and `ceil`, was struck:
  no project needs it); a value that itself jumps is refused in a
  mechanistic law, a `Follow` envelope and an event-driven bound; a block
  of laws is ordered by what both values read. A new kind for `when`, a
  material among them, is added through a private table of
  `machinome.math` that the kind's own module registers into.
- **3, materials: closed on the bench, 20 December 2026**, commits
  `e9edff39` (proposal), `f3e783b4` (the framework's part) and `e30fc8d4`
  (the viewer's part and the records), framework change
  `make-a-part-of-a-material` with the viewer's
  `draw-a-part-in-its-material`, ADR-210 and viewer ADR-093.
  `Material`, `SurfaceMaterial` and `Color` from `machinome.material`, as
  the pilot ruled; a look other than a plain colour published in a
  document of version 16, read by viewer API 35; glass drawn as plain
  see-through. A copy of the car with its glass as a `Material` shows its
  interior through the windscreen and the side windows; the car's existing
  build is drawn pixel for pixel as before. Decided by agents under the
  delegated review, and told to the pilot as things he has not ruled on:
  - the colour of a surface over a see-through material, changed by the
    orchestrating agent at the implementation's review (a film on clear
    glass keeps the film's colour);
  - a material is a class's, not an instance's, so the car's own cycle
    declares its glass on its pane classes;
  - the car warns at 873 places until its colour constants become
    `Color`s;
  - a highlight on clear glass is faint, a press on a control seen through
    a pane lands on the pane, and nothing seen through glass is tinted;
  - production's records of a `Material` show its four look fields;
  - chrome reads as dark polished metal under the first cycle's lighting.
- **4, the car:** not started; the merge it waited for is made.

## Materials read from a Blender file

Asked by the pilot on 21 December 2026: "We have deferred supporting
materials from blender, right? I'd like to work on that now. What do we
need for that?" Nothing in this section is decided. It records what was
measured to answer him, and what he was told.

**What the car's master holds.** `pobeda-car-1955/coachwork/pobeda-body.blend`
of `engines-reconstruction` at `1fb509f`, read without writing by
`materials-probes/blender_materials.py` under Blender 4.0.2
(`blender --background --factory-startup --disable-autoexec --python
blender_materials.py -- <file> <output.json>`).

- 358 mesh objects, 227 of which render. Each of the 227 has exactly one
  material slot. Eleven of them carry faces whose material index points
  past that slot, which Blender draws with the one slot: a reader goes by
  the slots, never by the faces' indices.
- 15 materials; no image and no texture in the file. Twelve are one
  Principled BSDF whose inputs are all plain numbers. Three have no node
  tree, only a display colour, metallic and roughness.
- No object has a colour attribute.

| Material | Colour as `#rrggbb` | Metallic | Roughness | Transmission | Coat | Rendered parts |
| --- | --- | --- | --- | --- | --- | --- |
| Baltic blue | `#5288a4` | 0.15 | 0.27 | 0 | 0.5 | 25 |
| Binding | `#7c4f35` | 0 | 0.62 | 0 | 0 | 8 |
| Chrome | `#e0e5e6` | 1 | 0.14 | 0 | 0 | 84 |
| Enamel | `#be221b` | 0.08 | 0.25 | 0 | 0.5 | 9 |
| Floor felt | `#88654d` | 0 | 0.95 | 0 | 0 | 8 |
| Glass | `#a3c4cc` | 0 | 0.09 | 0.91 | 0 | 11 |
| Ivory plastic | `#e9ce92` | 0 | 0.32 | 0 | 0.18 | 7 |
| Machinome (no nodes) | `#869093` | 0 | 0.4 | 0 | none | 0 |
| Outgoing body (no nodes) | `#b87642` | 0 | 0.4 | 0 | none | 0 |
| Return (no nodes) | `#3c5963` | 0 | 0.4 | 0 | none | 16 |
| Rubber | `#26282b` | 0 | 0.65 | 0 | 0 | 8 |
| Shadow | `#2e3333` | 0.18 | 0.53 | 0 | 0 | 3 |
| Silvered mirror | `#e7edeb` | 1 | 0.035 | 0 | 0 | 1 |
| Textovinite | `#af764b` | 0 | 0.49 | 0 | 0 | 34 |
| Woven cloth | `#e1caa4` | 0 | 0.88 | 0 | 0 | 13 |

The colours are Blender's linear values converted to sRGB and rounded to
eight bits. Every input the look carries is there as a plain number. What
the look does not carry and the file uses is the coat: 0.5 on the two
paints and 0.18 on the ivory plastic.

**The model says it again in Python.** `simulation/body/forms.py` writes
`PAINT = "#5288a4"`, which is `Baltic blue` exactly; `GLASS = "#5c7b89"`,
which is not the file's glass; and `BRIGHT = "#e1e5de"`, near `Chrome` and
not equal to it. `Panel` in `simulation/body/skins.py` is one class whose
instances each name their object (`self.blend_object = key`) and are
passed a colour, so the file's material belongs to an instance, where a
declared material belongs to a class.

**What reading them needs**, as the orchestrating agent told the pilot,
none of it ruled:

- the worker reads each object's material in the run of Blender that reads
  its mesh, and converts the colour;
- the look is kept beside the built mesh, because Blender runs only when
  the file has changed and a build that runs nothing must still know it;
- the look enters where a part's look is resolved, and is published as the
  look object of document version 16. The document, the browser viewer and
  the OpenSCAD route need nothing new;
- a rule for what a file can hold and a part cannot show: an input fed by
  a texture or another node, a surface that is not the Principled BSDF, an
  object with several materials. The car has none of the three.

**Ruled by the pilot, 21 December 2026**, answering the three points the
agent brought him:

- "1: nothing is written, but writing something can override the
  material." A `BlenderNode` part shows the material its object has in the
  file with nothing written in Python.
- "2: Surface material, that's how blender deals, right?" The agent
  confirmed it: a Blender material's node tree ends in an output with a
  Surface, a Volume and a Displacement socket, the Principled BSDF is a
  surface shader on the first, and all four inputs a look carries,
  transmission among them, are its inputs. No material of the car's
  master uses the Volume socket. What is read is therefore the part's
  `SurfaceMaterial`.
- "3: explain", of the coat: not decided.

The agent's reading of the first two together, told to him and not ruled:
a surface written in Python (a `color`, a `SurfaceMaterial`) takes the
place of the file's; a `Material` written in Python lies beneath it by the
rule that exists, so what passes through is the product of both, and the
file's glass over a declared opaque material shows nothing through. A
surface with no material beneath keeps its own transmission
(`_look_over`), so the file's glass alone is drawn see-through.

**The coat, measured for him.** In Blender the coat is a second, clear,
glossy layer over the surface, the lacquer over a car's paint. The car's
master sets only its weight (0.5 on `Baltic blue` and `Enamel`, 0.18 on
`Ivory plastic`); the coat's roughness (0.03), index (1.5) and tint
(white) are Blender's defaults on every material, and so is every other
input beyond the four: no emission, sheen, subsurface or alpha is used.
three.js 0.156.1 draws a coat with its physical material (`clearcoat`,
`clearcoatRoughness`), not with the standard one the viewer uses.
`materials-probes/coat.html` draws the three materials with and without
it under the built viewer's lighting. Over the drawn pixels the two rows
differ by 4.3 levels of 255 on average for the blue, 7.7 for the enamel
and 1.1 for the ivory, and by 33, 36 and 61 at most, at the highlight: a
crisper highlight and a slightly brighter edge. The viewer's surroundings
are a plain sky and ground, with nothing for a clear layer to reflect.
Carrying the coat would take a fifth look parameter a developer can write,
a fifth field of the published look and so a new document version and
viewer API number, and the physical material for coated parts.

**All of Blender's inputs, counted for him.** The pilot asked, the same
day, whether supporting every input would be complex: "we test with the
car, but the others are there. it seems weird to implement partial
interface just because our evidence is limited." Not decided when this was
written. What the agent counted to answer, on Blender 4.0.2's Principled
BSDF (28 inputs) and the pinned three.js 0.156.1, read from its installed
source:

- 4 are carried today.
- 20 more are plain numbers or colours. Eleven have a counterpart in
  three.js: IOR (`ior`), Alpha (`opacity`), Specular IOR Level and
  Specular Tint (`specularIntensity`, `specularColor`), Coat Weight and
  Coat Roughness (`clearcoat`, `clearcoatRoughness`), Sheen Weight,
  Roughness and Tint (`sheen`, `sheenRoughness`, `sheenColor`), Emission
  Color and Strength (`emissive`, `emissiveIntensity`). All but the
  emission and the opacity need the physical material. Nine have none or
  cannot be drawn on our meshes: the five subsurface inputs, Coat IOR and
  Coat Tint, and Anisotropic with its rotation, which three.js draws along
  a tangent it takes from vertex tangents or texture coordinates, and a
  part's mesh has neither.
- 4 are not values: Normal, Coat Normal and Tangent mean something only
  when a texture or a node feeds them, and Weight is internal.

Blender's list is one version's: 4.0 renamed several inputs and later
versions add more. An input fed by a texture or another node is a
different size of work (coordinates on the mesh, images travelling with
the document, node graphs) and the car has none.

**The scope drawn for him, 21 December 2026, and accepted by him the same
day: "accept".** He asked for it with two criteria: "only what has counterpart
in three makes sense. only what is simple to implement beyond the
empirical evidence makes sense. draw me a scope." The agent's drawing:

- *Inputs in*, beyond the four, by Blender's names, ranges and defaults,
  as parameters of `SurfaceMaterial`: `coat_weight` (0; the car sets it),
  `coat_roughness` (0.03), `sheen_weight` (0), `sheen_roughness` (0.5),
  `sheen_tint` (white). Each has a three.js property of the same range
  (`clearcoat`, `clearcoatRoughness`, `sheen`, `sheenRoughness`,
  `sheenColor`). The sheen has no project's evidence: the car has cloth
  and felt and sets none. `Material` keeps its four; that is the agent's
  proposal.
- *Out though three.js has a counterpart*: the emission (the viewer shows
  hover and highlight by lifting a part's emissive colour,
  `presentation.ts`, so a glowing part needs a rule for the two together);
  alpha (in the plain see-through drawing it does what transmission does,
  and would need its own rule in the surface over the material); the
  index of refraction (its bending of what is seen through is not drawn,
  and Blender 4.0's default, 1.45, is not the 1.5 every part is drawn
  with today); the specular level and tint (Blender's level reaches twice
  three.js's maximum, and its tint colours metals where three.js's does
  not); the anisotropy (it needs a direction along the surface that a
  part's mesh does not carry, and Blender draws it in Cycles only).
- *Out for want of a counterpart*: the five subsurface inputs and the
  coat's index and tint.
- *Reading*: one material per object; a Principled BSDF with plain values
  on the Surface output becomes a surface named as in Blender; a material
  without nodes gives its display colour, metallic and roughness; no
  material, nothing. An input outside the scope set away from Blender's
  default: the rest is read and the build names what was not. An input
  fed by a texture or a node, another shader, or an object using several
  materials: nothing is read for that part and the build says why.
- *Document and viewer*: a look with a coat or a sheen in a new document
  version, read by a new viewer API number, drawn on three.js's physical
  material; every other document and drawing as it is. The OpenSCAD route
  ignores both.
- *Evidence*: a copy of the car with the Python colours taken off its
  Blender panels, in pictures; small Blender files as test fixtures.
- *Not in*: textures and node graphs, the Volume and Displacement
  sockets, several materials on one object, and the car's own migration,
  whose repository is being edited by someone else.

His acceptance ratifies the five parameter names on `SurfaceMaterial` and
`Material` keeping its four. The coat's roughness and the sheen are in by
his own criterion, "only what is simple to implement beyond the empirical
evidence makes sense", which is his exception to the rule that a feature
needs a project's evidence; the car's evidence is the reading itself and
the coat's weight. Everything else in the drawing is the agent's, accepted
as drawn and open to the cycle's delegated review.

The cycle runs on the bench `WTs/materials`, branch `materials`, brought
forward to main, by the campaign's method: an Opus agent proposes and
another applies, the orchestrating agent reviews both and makes the
commits. Integration into main and any push stay the pilot's order. The
agents' briefs are in the workspace, `workflow/ongoing/materials-build/`.
