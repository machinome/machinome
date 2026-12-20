# ADR-209: A Part's Material and Surface Are Objects Found by Their Type, and the Look Is the Surface over the Material

**Status:** Accepted (at the review of the implementation on 20 December
2026 by the orchestrating agent of the materials campaign, under the
pilot's order of the campaign; an agent's review, not a human reading of
the finished text. The interface and the rules listed under "Review" were
ruled by the pilot on 19 December 2026; every other decision below was made
by agents under that delegated review)
**Date:** 2026-12-20
**Change:** [`make-a-part-of-a-material`](../../../openspec/changes/archive/2026-12-20-make-a-part-of-a-material/), with the viewer's companion [`draw-a-part-in-its-material`](../../../../machinome-viewer/openspec/changes/archive/2026-12-20-draw-a-part-in-its-material/)
**Related to:**
- [ADR-061: A call in a class body is a declaration](ADR-061-a-call-in-a-class-body-is-a-declaration.md) — a material is a value in the class body, not a `Declaration`
- [ADR-063: Identity from resolved declared values](ADR-063-identity-from-resolved-declared-values.md) — a material never reaches `identity_values`, so no artifact key moves
- [ADR-174: Production is an independent nested lazy asset](../BUILD/ADR-174-production-is-an-independent-nested-lazy-asset.md) — production takes the moved class and reads none of its look
- [ADR-197: A state color is presentation on the existing body](../EXPORT/ADR-197-a-state-color-is-presentation-on-the-existing-body.md) — the `{when, on, off}` form, extended so that either side may be a look
- [ADR-201: A layer is defined once and declared on node classes as `layers`](ADR-201-a-layer-is-defined-once-and-declared-on-node-classes-as-layers.md) — a class-level record, inherited down the published tree by the consumer, an instance holding one refused at publication
- [ADR-203: A model's app is an `App` object found by its type](../BUILD/ADR-203-a-model-s-app-is-an-app-object-found-by-its-type.md) — the collection by type under any name, whose walk this one follows
- [ADR-208: A conditional is the language's own `?:`](../MATH/ADR-208-a-conditional-is-the-language-s-own-and-only-its-chosen-side-counts.md) — `when` and the private table of kinds a module registers into

## Context and Problem Statement

The Pobeda car (`pobeda-car-1955` in the catalogue's
`engines-reconstruction` repository), the originating project of the
materials campaign, cannot be seen into: its own record says its glazing
uses opaque, tinted solids, and its interior is seen only by hiding the
glazing layer. Its glass, brightwork, paint and rubber are four colour
strings told apart only by hue, because a node's `color` was six
hexadecimal digits and every part was drawn at one finish. A second
finding beside it, in the framework's `workflow/warts.md`: a colour string
that is not six digits was accepted by the export and the browser viewer
and drawn grey, refused only on the OpenSCAD route.

The pilot ruled on 19 December 2026: a material is one thing,
`machinome.material.Material`, that a model declares, the old import path
kept with a deprecation warning; a surface material is a different kind,
`SurfaceMaterial`; seeing through is a property of the mass, a surface may
have its own, and what passes through is the product of both; the look
parameters are Blender's (`base_color`, `metallic`, `roughness`,
`transmission_weight`), with density kept as `density_kg_m3`; a colour is a
declaration of material, `Color(hex_code)` is the helper and a
`SurfaceMaterial`, a colour string is deprecated and warns, and two
materials on one part are a conflict; `Color` is drawn with today's
metallic and roughness and the new classes use Blender's defaults; glass is
drawn as plain see-through; production stops at the move of the class.

## Decision Drivers

- The ratified names and nothing beside them: no node attribute the
  framework reserves, no parameter, no command option.
- One rule for what a part shows, computed in one place and read by the
  document and by OpenSCAD alike.
- No document that uses no material changes its version or a byte; a model
  that writes colour strings keeps loading and publishing what it did.
- A deprecation a maker sees once per place written, never once per part
  built, under any warning filter.
- No geometry rebuilt for a material.

## Considered Options

1. **Objects found by their type under any name, the look computed by one
   function, published under the existing `color` key** (chosen)
2. Reserved node attributes `material` and `surface`
3. A data descriptor for `color` on the node base
4. Inheriting a material and a surface down the tree each on its own
5. A new key beside `color`, or a look object replacing `{when, on, off}`
6. Per-field conditionals inside a look
7. Equality of a `Material` by name and density only; production recording
   a `Material` by name and density only
8. Letting `when` mix a colour string and a `Color`
9. The colour rule as proposed, `(1 − t_S)·S + t_S·M` whatever the material

## Decision Outcome

**The classes.** `machinome/material.py` holds three frozen dataclasses:
`Material(name, *, density_kg_m3=None, base_color='#e7e7e7', metallic=0.0,
roughness=0.5, transmission_weight=0.0)`, `SurfaceMaterial(name, *,
base_color='#e7e7e7', metallic=0.0, roughness=0.5, transmission_weight=0.0)`
and `Color(hex_code, /)`, a `SurfaceMaterial` at metallic 0.1 and roughness
0.6. The defaults are Blender's Principled BSDF's, `#e7e7e7` being its
linear grey 0.8 written as sRGB hex. Every parameter is checked where the
object is made and refused with `ValueError` naming the class, the
parameter and the value; a colour is kept in lower case; equality and hash
cover the class and every field. The module imports the standard library,
`machinome.math` and `machinome.expression_graph`, never production.
`machinome.production.material` keeps `positive` and answers `Material`
through a module `__getattr__` that returns the same class and warns with a
`FutureWarning` once per reading line; the framework reads the new path.

**The declaration.** `NodeMeta.__new__`, after `_collect_app`, walks
`cls.__mro__`, counts each attribute at its first holder, mixins included,
and keeps the one `Material` and the one `SurfaceMaterial` it finds, under
any name, as `_declared_material` and `_declared_surface`; a
`SurfaceMaterial` under `color` is the surface. It imports
`machinome.material` only when that module is already loaded or a colour
string must be judged, so a model that uses neither pays nothing. A
subclass replaces a declaration under the name it inherited and removes it
with any other value; one object may be declared by any number of classes,
the `App` owner rule not applying. Refused with `TypeError` at the class
statement: two `Material`s, two surfaces (`color` included, one object
under two names counting once), a `Material` under `color`, and anything
under `color` beside a surface declared under another name, except a
`color` that a framework node type supplies itself (the STEP node's file
colour, recognised by its holder's module). The node base's `__setattr__`
acts for `color` only: it refuses a `Material`, validates and warns a
string, and refuses a value beside a declared surface, then defers to
`object.__setattr__` so the STEP node's setter is still reached. At
publication and presentation an instance attribute holding a `Material` or
a `SurfaceMaterial` under another name is refused, and so is anything under
`color` that is no surface, string or choice. The records are not
`Declaration`s and never reach an artifact key.

**The look.** One private function computes a node's own look from its
material M and surface S: M's alone, S's alone, or S over M, with
transmission `t_S × t_M`, the finish S's, and the base colour
`((1 − t_S)·S + t_S·(1 − t_M)·M) / ((1 − t_S) + t_S·(1 − t_M))` mixed in
linear light by the sRGB curve of IEC 61966-2-1 and written back as the
nearest `#rrggbb`, M's where both let everything through. A colour string
counts as `Color(string)`. The serializer and `_colorize` are its two
readers. A node with no look of its own takes, in the consumer, the whole
look of its nearest ancestor that has one, as a colour always was.

**Colour strings.** A string under `color` keeps working, means
`Color(string)` and publishes as written. It warns with a `FutureWarning`
once at each place it is written: a node class body, or a plain mixin's it
takes, at the class statement (the first frame that does not hold the
class's namespace); a line that assigns one; a line that calls `when` over
two strings; and a getter that returns one, through `warnings.warn_explicit`
at the getter's code. The places are kept in module sets, so no filter
repeats a warning. The framework's own frames and getters are not warned.
A malformed string is refused with `ValueError` where it is written, which
closes the wart. A marking's `color` is unchanged.

**A look chosen by state.** `machinome.material` registers two kinds into
`when`'s table: two surfaces give the chosen one for a plain-number
condition and a private `_SurfaceChoice` for a symbolic one, which `color`
accepts and which may not be chosen again; two `Material`s give the chosen
one for a plain-number condition and refuse a symbolic one. Mixtures are
refused by `machinome.math`, whose text names the kinds without importing
them.

**The published form.** The node entry keeps the key `color`: `null`; the
`#rrggbb` string for a look equal to a plain colour (metallic 0.1,
roughness 0.6, transmission 0), a string published as written and any
other such look as its lower-case hex; the object `{base_color, metallic,
roughness, transmission_weight}` for every other look; and `{when, on,
off}` with either side one of those two. `LOOK_DOCUMENT_VERSION = 16`: a
document holding a look object anywhere declares 16 ahead of the
conditional (15) and colour (14) gates, the execution kind still its
payload's; the three walks of the serializer tell a choice from a look.

**OpenSCAD.** `_colorize` writes `Color(rgb, alpha, child)` with
`alpha = 1 − 0.9 × transmission`, the opacity the browser viewer draws; a
plain colour keeps alpha 1 and its text; a chosen look writes each channel
and the alpha as the conditional over the two sides, except two plain
colours, which keep `_ColorChoice.rgb()`'s text. Metalness and roughness
are not written.

### Why not the others

- **Reserved attributes** would take two names from every project's class
  bodies; the workspace's rule is that a new thing a node declares is an
  object recognised by its type under the name the project gives it, as
  `App` is.
- **A descriptor for `color`** is shadowed by a subclass that writes a plain
  `color` in its body, so instance assignments there would escape the
  check.
- **Inheriting each kind on its own** would paint a pane with its own glass
  opaque under a painted assembly, which no colour does today.
- **A new key, or a replacement of `{when, on, off}`,** would give a
  consumer two keys to inherit and a node with both, and would move every
  choice of two colours the catalogue publishes; extending the form keeps
  those bytes and gives a reader of 16 one choice form.
- **Per-field conditionals** would stop a colour being a hex and evaluate
  every part field by field at every pose, for continuous looks no project
  has yet.
- **Equality by name and density**, or production recording a `Material`
  by them, would make a value object ignore half its fields, or teach
  production something the pilot's "stop at the move" did not ask; no
  tracked project's production holds a `Material`.
- **A string with a `Color` in `when`** would invite the deprecated form
  into new code, and no project needs it.
- **The proposed colour rule** made a dark window film on clear glass a
  pale grey, `#8d9191`, by mixing in the glass's near white, which for glass
  is the tint of the light passing and not a colour seen. Corrected at the
  implementation's review; the rule is the same wherever the material is
  opaque, and what passes through is unchanged.

## What Was Measured

- **Planted faults.** The applier took 49 rules out one at a time: 47 were
  caught by the change's tests; one is an economy with no visible effect
  (a node base's string skipped in its subclasses) and one cannot be seen
  by any document (the colour-choice gate reading only a choice, which the
  look gate above it always answers first). The reviewer planted 38 more:
  26 were caught; of the 12 that survived, five change nothing a reader can
  see, and seven were gaps, each now with a test that fails with its fault
  planted; the test of a cached getter found a defect (a string returned by
  a `functools.cached_property` never warned), corrected. Five faults
  planted in the corrected colour rule were all caught.
- **The car's seconds.** Loaded and published against the clean base
  worktree and against the bench, alternating, six runs each, at one moment
  of its repository: the same body both ways (`05c545d1713c`, version 14),
  12.69 s against 12.78 s of processor time, means, a difference inside the
  runs' own spread.
- **Documents without materials keep their bytes.** The eleven exports of
  `tests/color_project` and `tests/when_project` keep their versions and
  their manifest and model SHA-256. The serialization of three catalogue
  models (the Pobeda car, 4897 nodes, the 14-bis, 2778, and the Gutenberg
  press, 262), compared with the one it replaced in one interpreter at one
  moment, as text and as graph values, is equal both ways, version 14
  before and after. The thirteen other model roots of the catalogue's
  engines and printing presses publish bodies with the same SHA-256 and
  version before and after the change.
- **The car's existing build, drawn.** Its `viewer.json`, version 14, is
  drawn by the viewer before and after the companion change pixel for pixel
  alike from two views (518,400 pixels each, none differing).
- **The car's warnings.** Loading the car warns at 873 places, each once:
  871 class statements and two assigning lines (its panels' `__init__`,
  through which hundreds of panels are built, and a tuple assignment in its
  wiring); about a dozen named constants in the car's own modules give
  them.
- **The car's constants tried as materials, in a copy.** With its paint,
  brightwork and rubber as surfaces and its glass a `Material` of
  transmission 1 declared on its two glass classes, a copy of the car
  publishes version 16 with its 4043 model references equal to the build's;
  drawn on the build's meshes, its interior is seen through its windscreen
  and side windows.

## Consequences

- Glass is a class's, not an instance's: a material is declared in the
  class body, and one held on an instance is refused when the model is
  published. The car's glass classes also hold its chrome divider and door
  frames, which become chrome over glass, looking as chrome does, unless
  its own cycle splits them.
- Paint or a `Color` over any material looks exactly like the paint; a
  `Color` on a pane makes it opaque.
- Every model that writes colour strings warns once per place, hundreds of
  times for the car, until its own cycle moves to `Color`.
- A malformed colour string is refused when its module is imported, where
  it was drawn grey; no literal node colour of the catalogue is malformed.
- Production's records of a `Material` now show its four look fields and
  the class's new module, `machinome.material:Material`, in
  `production.json` and in a `bom.csv` description; two materials that
  differ only in look are two lines.
- OpenSCAD shows a look's colour and alpha only, and its full render no
  colour, as before.
- A marking's `color` stays a string.
- In the browser viewer (its ADR-092), nothing seen through glass is
  tinted by it and there is no refraction or reflection of the scene; a
  highlighted pane of clear glass shows its highlight faintly; a press
  through glass still lands on the glass.

## Review

The pilot ruled the three classes and their module, the old path kept with
a warning, the surface as a different kind, the product of what each lets
through, Blender's four parameters with `density_kg_m3` kept, `Color` as a
`SurfaceMaterial` with today's finish and Blender's defaults for the new
classes, the colour string deprecated, two materials on one part as a
conflict, plain see-through glass, and production stopping at the move.
Everything else — the declaration found by type and its refusals, where
each warning is raised and its once-per-place memory, the colour rule of a
surface over a material, whole-look inheritance, the published forms,
version 16, the OpenSCAD alpha — was decided by agents: an Opus agent
proposed it, and the orchestrating agent reviewed the proposal and the
implementation, changing the colour rule as described above. This record
was written after the implementation's review, at the reviewer's decision;
the pilot has not reviewed it.

## References

- Change records: [proposal](../../../openspec/changes/archive/2026-12-20-make-a-part-of-a-material/proposal.md),
  [design](../../../openspec/changes/archive/2026-12-20-make-a-part-of-a-material/design.md),
  [evidence](../../../openspec/changes/archive/2026-12-20-make-a-part-of-a-material/evidence.md)
- Tests: `tests/test_material.py`, `tests/test_material_declaration.py`,
  `tests/test_material_document.py`, `tests/test_material_openscad.py`,
  `tests/materials_project/`, `tests/test_production.py`
