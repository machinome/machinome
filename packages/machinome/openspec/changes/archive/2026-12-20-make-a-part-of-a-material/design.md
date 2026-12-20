## Context

**The need** is in the proposal's "Why". The car was read on 20 December 2026, read-only:

- `simulation/body/forms.py` 7-12 defines `PAINT`, `GLASS`, `BRIGHT`, `GASKET`, `INNER` and `BONE` as `#rrggbb` strings.
- `simulation/body/skins.py` 13-27 defines `Panel(BlenderNode)`, whose `__init__(self, key, *, left=None, rear=None, color=PAINT, name=None)` writes `self.color = color` on the instance. `FixedGlass(Exterior)` and `MovingGlass(DoorSkin)` are subclasses of `Panel` that add only layers.
- The panes are `FixedGlass("glass/screen", left=True, color=GLASS)` (`body/shell/screen.py` 11-12), `FixedGlass("glass/backlight", color=GLASS)` (`body/shell/crown.py` 64), and two `MovingGlass(..., color=GLASS)` (`body/doors/panes.py` 53, 70).
- The lamps choose their colour by state with `color_when` in a `color` property (`common/optics.py` 14-15, `interior/furnishings.py` 83-84).
- The built document `_build/pobeda_car/viewer.json` declares version 14. Cycle 2's evidence (`choose-by-a-condition/evidence/catalogue-after.json`) records the car's body as event-driven, with 2696 `bindings` and 24 colour objects, published in 14 s without building geometry.

**What exists**, read on the bench at `0b017ce7`:

- **`machinome/production/material.py`** holds `Material(name, *, density_kg_m3=None)`, a frozen dataclass with a custom `__init__`, and the helper `positive`.
  - `stock.py` imports both, and `process.py` imports `Material`. `profile.py` reads `material.density_kg_m3` (722, 738).
  - `profile.py` groups lines by keys holding the process (558, 574-582), so equality and hashing of `Material` decide the grouping.
  - `profile.py` records each value through `_serial` (53-72): every dataclass field plus `"type": "<module>:<qualname>"`. This lands in `production.json`, and in `bom.csv` as the description of a line with no requirement (918).
  - The tests import it from the old path: `tests/test_production.py` 555, 711, 798, `tests/production_project/profile.py` 4 and `tests/vet_projects/production_writers/sim/model.py` 5.
  - The manual names the old path (`docs/reference/api.rst` 154-155).
- **The node's colour.**
  - `AbstractBaseNode.color = None` (`node/base.py` 517-518).
  - `_colorize` (1044-1056) colours the OpenSCAD presentation: `Color(rgb, 1, child)` from `machinome.node.presentation`, whose `alpha` the SCAD writer already writes (`machinome-node-openscad/.../writer.py` 49-50). It refuses a string that is not six digits there and only there: this is the wart.
  - The serializer publishes `color` on every node entry (`core/serializer.py` 1176). A string is published as written, a `_ColorChoice` as `{when, on, off}`, and `None` as `null`.
  - `document_version` (600) puts the conditional gate (15) above the colour gate (14) above the execution ladder. `_tree_expressions` (586), `_has_color_choice` (714) and `_collect_slots` (747) treat any `dict` colour as a choice with a `when`.
- **`machinome/color.py`** holds three things:
  - `_ColorChoice(condition, on, off)` with `rgb()`, the multiplication form for OpenSCAD.
  - The colour kind of `when` (`_colours`, `_choose_colours`), registered through `_register_chooser`.
  - `color_when`, which warns with a `FutureWarning` at `stacklevel=2` and returns `when(condition, on, off)`.
- **`machinome/math.py` 549-591:** `when` picks its chooser from the pair before it looks at the condition. It imports `machinome.color` on the first string it meets, and its refusal names "two #RRGGBB colours".
- **How `App` and `Layer` are found:**
  - `NodeMeta.__new__` (`node/declarative.py` 1013-1088) sets `cls._declared_layers = _collect_layers(cls, name)` and `cls._declared_app = _collect_app(cls, name)` once every other class-body check is done.
  - `_collect_app` (1155-1201) walks `cls.__mro__`, keeps the first holder of each attribute name, and finds `App` values by `isinstance`, mixins included. It skips its own record `_declared_app`. A subclass assigning to the base's name replaces the base's `App`; a second one under another name is refused ("has two apps … assign the new one to the name it is inherited under").
  - `_collect_layers` (1228-1255) unions instead, and refuses `layers` set on an instance at serialization (`core/serializer.py` 1180-1183).
  - `App` additionally refuses an object seen anywhere but the class body that first placed it (`App.__set_name__`, ADR-203). That rule cannot apply to materials, which projects share as module constants.
- **The STEP node** supplies a colour read from its file through a `color` property with a setter (`machinome-node-step/.../step.py` 534-555). A subclass that writes its own `color` shadows it.
- **Deprecation precedents:**
  - `color_when`, `node/phase.py` 217-245 and `units/label.py` 95-135 all use `FutureWarning`, because Python shows it to a maker by default.
  - `phase.py` deduplicates by class in a module set (`_warned`), and `label.py` skips the framework's own frames (`_framework`, 131-134).
  - The package roots `node/__init__.py` 200 and `simulation/__init__.py` 124 use module `__getattr__`.

**Found while proposing**, each checked on 20 December 2026:

1. **The briefing's count of `GLASS` is one too many.** The colour `GLASS` is used in 3 files besides `forms.py` (`screen.py`, `crown.py`, `panes.py`), not 4. `services/climate/wipers.py` 79 defines its own `GLASS = 18.419`, a dimension. Counting `forms.py`, `PAINT` appears in 31 files and `BRIGHT` in 15, which is what the briefing counts.
2. **The car's glass is chosen per instance, not per class.** `FixedGlass` and `MovingGlass` also hold the windscreen divider and the door frames in `BRIGHT` (`screen.py` 14, `panes.py` 56-61, 75). A material declared in the body of `FixedGlass` would therefore also be the mass of its chrome parts. The car's own cycle must split those classes, or accept glass beneath chrome. The look is the same either way, since chrome is opaque (Decision 5).
3. **No tracked project of the catalogue constructs a `Material`.** The only import of `machinome.production.material` under `projects/` is `3DPrintedClocks/WTs/production/production/wall_clock_02/profile.py`, a worktree.
4. **How the catalogue writes colours.** A text search over `projects/`, skipping `WTs`, `_build*`, `.venv`, `node_modules`, `sandbox`, `sources` and `*-worktrees`, finds 3858 indented `color =` lines, 11 `self.color =` assignments and 21 `def color(` getters. Under the car's two packages, `pobeda-car-1955/simulation` has 794 indented `color =` lines and `gaz-m20-1955/simulation` 77.
5. **No literal node colour in the catalogue is malformed.** The only non-hex string colours found are plotting and tooling locals (`color='tab:green'`, `color = 'ALUMINUM'` in Curta tools); no module constant of the form `NAME = "#…"` is anything but six digits.
6. **Blender's defaults.** Blender's Principled BSDF declares `Base Color` default `(0.8, 0.8, 0.8, 1.0)`, `Metallic` 0.0, `Roughness` 0.5 and `Transmission Weight` 0.0, each a factor from 0 to 1, and `IOR` 1.5. Source: `source/blender/nodes/shader/nodes/node_shader_bsdf_principled.cc` on Blender's main branch, read through Context7 (`/blender/blender`). Blender's manual (Color Picker, "Hex") says "Hex values are automatically Gamma-corrected for the sRGB Color Space", and Blender stores colours linear. The linear grey 0.8 is sRGB 0.9063, which is 231 of 255, so Blender's default base colour written as hex is `#e7e7e7`.
7. **three.js reads a hex colour as sRGB.** In three.js 0.156.1 (`node_modules/three`), `ColorManagement.enabled` is `true` (`src/math/ColorManagement.js` 70) and `Color.setStyle` takes `SRGBColorSpace` by default (`src/math/Color.js` 154). A `#rrggbb` therefore means the same colour in Blender, in the document and in the viewer.
8. **Colour is inherited down the tree today.** The viewer takes a node's colour as `data.color ?? inheritedColor` (`widget/src/tree.ts` 337, 495, 965). In OpenSCAD a nested `color()` leaves an inner one standing, so an assembly's colour reaches only the children that declare none.
9. **Warnings are not errors anywhere that matters.** No `pyproject.toml`, `pytest.ini`, `setup.cfg` or `conftest.py` under `projects/` or in the framework, viewer or studio packages turns warnings into errors.

## Goals / Non-Goals

**Goals:**

- The three ratified classes, and the old path kept working.
- The declaration by type, with its refusals.
- One rule for what a part shows, the same in the document and on the OpenSCAD route.
- Colour strings deprecated: the same pictures and bytes, warned once per place written, refused where malformed.
- A look chosen by state.
- A version gate that moves no document which does not use a material.
- The records.
- Evidence on a scratch model and on the car, without writing in any project.

**Non-goals**, each deferred by the pilot or needed by no project:

- alternatives written with `|`;
- anything about mass beyond keeping `density_kg_m3`;
- production reading a node's material;
- true transmission, index of refraction, coat, sheen, subsurface scattering, emission, thin film and Blender's `Alpha`;
- reading materials from a Blender, STEP or 3MF file;
- materials on markings, whose `color='#RRGGBB'` is unchanged and not deprecated;
- a material chosen by state;
- any new clicking behaviour;
- editing any project.

## Decisions

### 1. The classes

All three are frozen dataclasses in `machinome/material.py`. The module imports the standard library and `machinome.math`, for its chooser (Decision 7).

| | parameters | defaults |
| --- | --- | --- |
| `Material` | `name, *, density_kg_m3=None, base_color, metallic, roughness, transmission_weight` | `None`, `'#e7e7e7'`, `0.0`, `0.5`, `0.0` |
| `SurfaceMaterial` | `name, *, base_color, metallic, roughness, transmission_weight` | `'#e7e7e7'`, `0.0`, `0.5`, `0.0` |
| `Color` | `hex_code, /` | metallic 0.1, roughness 0.6, transmission 0 |

- **Field order.** `Material`'s fields are `name`, `density_kg_m3`, then the four look fields, so the published fields keep their place.
- **The look parameters are Blender's.** They follow finding 6: the names, the meanings (Blender's base colour is also the tint of the light passing through), the range 0 to 1, and the defaults.
- **`Color` is a subclass of `SurfaceMaterial`** with its own `__init__(self, hex_code, /)`. Its name and its base colour are both the colour. Its parameter is positional only, so the name `hex_code` is documentation, never something a developer writes.

**Validation.** Every check runs where the object is made and raises `ValueError` naming the class, the parameter and the value:

- `name` must be non-empty text. The message is today's, "material name must be nonempty text".
- `density_kg_m3` is `None` or a finite positive number, by the rule of today's `positive`, with today's message. `positive` stays in `production/material.py` for `Sheet`, and `machinome.material` has its own private copy, so the new module never imports production.
- `base_color` must match `#[0-9a-fA-F]{6}` and is stored lower-case.
- `metallic`, `roughness` and `transmission_weight` must each be a finite `int` or `float`, not a `bool`, from 0 to 1. They are stored as `float`.

For example: `Material.base_color must be a six-digit #RRGGBB colour, not '#5c7b8940'`. This is where the wart is closed. A string colour means `Color(string)` (Decision 6), so it reaches this check wherever it is written.

**Equality and hashing.** Production keys its BOM groups on processes holding a `Material` (`profile.py` 558-582). The dataclass's own equality and hash cover every field, and the class: two materials are equal when their class and all their fields are equal.

- Every `Material` constructible today has the default look, so every equality production meets today keeps its answer.
- Two materials that differ only in look are two materials, and production keeps them on two lines, as it does for any two materials (`production-assets`, "One mesh two materials").
- A `Material` never equals a `SurfaceMaterial`, and a `Color` never equals a `SurfaceMaterial` with the same values. The repr is the dataclass's, so every field shows.

*Considered:*

- Equality by `name` and `density_kg_m3` alone, so that production would ignore the look. Rejected: a value object whose equality ignores half its fields surprises every other reader. No project names two materials alike.
- Keeping colours as written, rather than lower-casing them. Rejected: `Color('#FFFFFF')` and `Color('#ffffff')` would differ.

*Tests that fail without these rules:* `tests/test_material.py`:

- Blender's defaults on each class, cited;
- each refusal, with its message;
- the lower-casing;
- equality and hash across a changed look, a changed class, and `Color` against an equal `SurfaceMaterial`;
- `isinstance(Color('#ffffff'), SurfaceMaterial)`, and that `Color` is not a `Material`.

### 2. The old import path

- **What stays.** `machinome/production/material.py` keeps `positive`, and keeps its module docstring, now saying where `Material` lives. It defines `__getattr__(name)`. For `'Material'`, that warns and returns `machinome.material.Material`, the same class object, so `isinstance` and equality hold across both paths. Any other unknown name raises `AttributeError`.
- **The warning** is a `FutureWarning`, by the precedent of `color_when`, `phase.py` and `label.py`: Python shows it to a maker by default. Its text: "machinome.production.material is deprecated and will be removed; import Material from machinome.material".
- **Where it points.** It is raised at the line that reads the name: `stacklevel=2`, which for `from machinome.production.material import Material` is the importing line, since `IMPORT_FROM` calls the module's `__getattr__` from the importer's frame.
- **Once per line.** It is warned once per reading line, kept in a module set of `(filename, lineno)`, as `phase.py` keeps `_warned`. An attribute read in a loop is therefore warned once, under any filter.
- **What moves to the new path.** `stock.py`, `process.py`, `profile.py` and every test except the one that proves the warning import from `machinome.material`. The framework never warns itself.

*Considered:* a module re-export without a warning. Refused by the ruling. *Fails without it:*

- `tests/test_material.py::OldPathTest` checks three things: the importing line in a scratch module; one warning for two reads on one line; `machinome.production.material.Material is machinome.material.Material`.
- `tests/test_production.py`, moved to the new path, keeps its results.

### 3. Production stops at the move

Production code changes only its imports. Grouping, mass and findings compute exactly what they do today. A `Material` is still recorded by `_serial`, whole: its `"type"` now reads `machinome.material:Material`, and its four look fields appear in `production.json` and in a `bom.csv` description.

*Considered:* teaching `_serial` to record a `Material` by its name and density only. Not chosen: it is a production change the ruling did not ask for, and it would print two lines with one description for two materials that differ in look. No tracked project's production records a `Material` (finding 3), so no published output moves. This is reported to the reviewer as a choice (see "For the reviewer").

*Fails without it:* the existing production tests, run on the new path with their expected values unchanged, plus one new test that a `Printed(Material('a', base_color='#ff0000'))` and a `Printed(Material('a'))` on one mesh are two lines.

### 4. Declaration by type

**Collection.** `NodeMeta.__new__` sets `cls._declared_material` and `cls._declared_surface` beside `_declared_app`, after the class-body checks. A private helper walks `cls.__mro__` exactly as `_collect_app` does:

- each attribute of each class's own `__dict__`, mixins included, counts once, at its first holder;
- the framework's three records are skipped by name;
- `Material` and `SurfaceMaterial` values are kept by `isinstance`, with the class that holds each.

`_collect_app`'s walk and this one may be one pass. The node base reads `None` for both records.

- **Replacing and removing.** A subclass that writes another material under its base's name replaces it. One that writes `None` or anything else under that name removes it from view.
- **The App owner rule is not applied.** One `GLASS` constant may be declared by any number of classes.
- **Only direct values.** A `Material` inside a tuple, a dict or another object is not a declaration.
- **The import is lazy.** When `machinome.material` is not in `sys.modules`, no class can hold one of its objects, so the helper returns `None` and `None` without importing it. This keeps the cost of a model that uses no material, which the `cli-startup-cost` tests pin, at what it is today.
- **Not a parameter.** These records are not `Declaration`s, so they never reach `identity_values`. A material is no part of a part's identity, and changing one rebuilds no geometry. The file-closure currency of ADR-033 and ADR-060 still applies to an edit of the file that defines it, as to any edit.

**`color`, and the refusals.** Each refusal is a `TypeError` raised by `NodeMeta.__new__` at the class statement, naming the classes and attribute names it read:

- *Two materials:* "`Pane` has two materials, `Pane.material` and `Glazing.glass`: a node has one Material; to replace an inherited one, assign the new one to the name it is inherited under".
- *Two surfaces:* the same, for `SurfaceMaterial`. A `SurfaceMaterial` held under `color` counts as the surface.
- *A `Material` under `color`:* "`Pane.color` is a Material; `color` names the part's surface (a SurfaceMaterial such as Color('#…')): declare the material under another name, as `material = GLASS`".
- *A colour beside a surface* (the conflict the pilot named). The class sees, under `color`, something that is not `None` and is not the declared `SurfaceMaterial` itself: a string, a property, or any other value. At the same time it sees a `SurfaceMaterial` under another name. The message names both and says a node has one surface: write it as `color = …` or set `color = None`.
  - **The exception** is a `color` defined by a framework node type's own class, the STEP node's property, recognised by its holder's module being `machinome` or under `machinome.`, as `label.py` judges a frame. That colour is a default the declared surface replaces (Decision 5); it is not a second surface.

**Instances.** `AbstractBaseNode` gains `__setattr__`. It does work only for the name `color`, then defers to `object.__setattr__`, so the STEP node's setter is still reached. Its checks, in order:

1. A `Material` is refused, with the message above.
2. A string is validated (Decision 6) and warned (Decision 6).
3. A non-`None` value on a node whose class declares a `SurfaceMaterial` under another name is refused, at the assigning line, as the conflict.

At presentation and publication, an instance attribute other than `color` that holds a `Material` or a `SurfaceMaterial` is refused, by the layers precedent (`'layers' in vars(node)`). The message names it and says a material is declared in its class body, so that `self.material = GLASS` in an `__init__` (the car's per-instance pattern, finding 2) is never silently drawn opaque.

*Considered:*

- **A data descriptor for `color` on the node base.** Not chosen: a subclass that writes a plain `color` in its body shadows it, so instance assignments in such classes would escape the hook.
- **Reading instance values at publication.** Not chosen: it loses the line a warning must name.

The `__setattr__` cost is measured (see "Evidence"). If the car's load-and-publish time grows by more than 2 %, the applier stops and reports.

*Tests that fail without these rules:* `tests/test_material_declaration.py`:

- a material in a body, a base's body and a plain mixin;
- a subclass replacing it under the same name;
- `None` removing it;
- one object shared by two classes;
- each refusal with its message, for two materials, for two surfaces (`color` and another name), for a `Material` under `color`, and for a string, a property and an instance assignment beside a declared surface;
- a `StepNode` subclass declaring a surface, accepted, its file colour unused;
- an instance attribute holding a `Material`, refused at publication;
- the uniq_id and the STL path of a leaf, unchanged by adding a material.

### 5. What a part shows

Each node's **look** is computed from its own declarations: its class's `Material` M, and its surface S. S is found in one of two ways:

- **Declared under another name.** When the class declares a `SurfaceMaterial` under a name other than `color`, S is that surface, and `color` is `None` or a framework default by Decision 4's refusals.
- **Read from `color`.** Otherwise S is the value `node.color` reads, the instance's or the class's: a `SurfaceMaterial`, a choice of two, or a string meaning `Color(string)`.

It is computed in one private function of `machinome.material`, which the serializer and `_colorize` both call.

| declares | base colour | metallic, roughness | lets through |
| --- | --- | --- | --- |
| neither | none: the colourless normal-shaded look, as today | — | — |
| M only | M's | M's | M's `transmission_weight` |
| S only | S's | S's | S's `transmission_weight` |
| both | S lying over M: ((1 − t_S)·S + t_S·(1 − t_M)·M) / ((1 − t_S) + t_S·(1 − t_M)), mixed in linear light | S's | t_S × t_M |

- **What passes through** is the product of what each lets through, as ruled. A missing layer lets everything through, so S alone lets through t_S.
- **The base colour** is the surface's lying over the material's, each counted by what it shows: the surface by what it does not let through, 1 − t_S, and the material by what the surface lets through of what the material itself does not let through, t_S·(1 − t_M). The two weights are divided by their sum. Over an opaque material that is (1 − t_S)·S + t_S·M, the plan's "the body's colour shows through a surface in the same proportion". A material that is itself see-through has less colour to show, and clear glass has none: window film on clear glass has the film's colour. Where neither shows anything, both letting everything through, the colour is the material's. It is mixed in linear light, by the sRGB curve of IEC 61966-2-1 that three.js uses, and written back as the nearest `#rrggbb`. When t_S is 0 the result is S's colour exactly, and when it is 1 it is M's, so the common cases round nothing.
  - *Changed at the implementation review, 20 December 2026, by the orchestrating agent.* As proposed the rule was (1 − t_S)·S + t_S·M whatever the material. On the scratch model it made the dark film `#20242a` on clear glass a pale grey, `#8d9191`, because the glass's near white, which for glass is the tint of the light passing and not a colour seen, was mixed in as paint would be. The rule above is the same wherever the material is opaque, which is every other case the tests and the catalogue hold. What passes through is unchanged: the product, as the pilot ruled.
- **The finish is the surface's.**
- **Consequences** a modeller sees:
  - Paint or a `Color` over any `Material` looks exactly like the paint.
  - Glass alone is see-through.
  - Window film (t 0.3) over glass lets through 0.3 and has the film's colour.
  - A `Color` on a glass pane makes it opaque, as paint on glass would. The car's panes therefore drop their colour when they take glass (finding 2).
- **Considered:** mixing metalness in the same proportion as the colour, which a clear lacquer over brass would want. Not chosen: no project has a transmitting surface over a metal, and the plan's rule is simpler.

**Inheritance down the tree is of the whole look.** A node that declares a material, a surface or a colour has the look of its own declarations. A node that declares none has the look of the nearest node above it that declares one. This is exactly how `color` is inherited today (finding 8). A child with its own glass is therefore never painted by its assembly's surface.

*Considered:* inheriting each kind separately. Rejected: a pane with its own glass under a painted assembly would be painted opaque, which no colour today does.

*Tests that fail without these rules:* `tests/test_material_document.py` publishes the scratch model (Decision 11) and asserts, per part:

- every row of the table, the film on clear glass, on steel and on a half-clear material included;
- a `Color` over glass published as the colour's string;
- an assembly's look on an undeclared child;
- the pane under a painted assembly keeping its glass.

### 6. Colour strings deprecated

A string under `color` keeps working. It means `Color(string)`: the same look (metallic 0.1, roughness 0.6, opaque), which cycle 1's viewer already draws for a string, and the same published bytes (Decision 8).

**Validation where written.** A malformed string is refused with the `ValueError` of `Color` at the place it is written:

- at class definition, for a class body or a plain mixin's body;
- at the assignment, for an instance;
- at the read, for a computed `color`.

This replaces the refusal in `_colorize`. The first string met imports `machinome.material`, as `when` imports `machinome.color` on the first string it meets. No literal node colour of the catalogue is malformed (finding 5).

**The warning**, a `FutureWarning`, says: "<where>: a colour written as a string is deprecated and will be removed; write Color('<value>') from machinome.material". It is warned **once per place it is written**, kept in a module set of places so that it holds under any warning filter, and never once per node built:

| place | where it is raised |
| --- | --- |
| a node class body that writes a string `color`, or a node class that takes one from a plain mixin's body | `NodeMeta.__new__`, attributed to the class statement (`stacklevel` past the metaclass frames, as `label.py` walks past constructors) |
| an assignment of a string to a node's `color` (`self.color = color` in the car's `Panel.__init__`; `self.glass.color = …` in a parent's `simulate()`) | `__setattr__`, at the assigning line |
| `when` over two strings | the colour chooser of `machinome/color.py`, at the `when` call's line; `color_when` reaches the same kind without it, so its callers keep its one warning (`state-color`) |
| a computed `color` (a property) that returns a string | the look function, attributed with `warnings.warn_explicit` to the getter's code (file and first line), once per getter |

Frames and getters in the framework's own modules are not warned. The STEP node's property, which returns its file's colour as a string (`step.py` 539-545), is such a getter and is left as it is; `tests/test_step_node.py` 548-592 reads that string.

*What it costs the catalogue* (finding 4): about one warning per class body that writes a colour string, and one per assignment line. The car prints about 870 when it loads, plus one for `Panel.__init__`, until its own cycle moves to materials. This is reported to the pilot.

*Tests that fail without these rules:* `tests/test_material_declaration.py::ColourStringTest`:

- 50 instances built through one `self.color = '#…'` line give one warning there, under `simplefilter('always')`;
- one class-body string gives one warning at its class statement;
- `when(c, '#a', '#b')` gives one warning at the call;
- a getter gives one warning at its definition;
- a malformed string is refused at each place;
- a `StepNode` gives none;
- `color_when` gives exactly its own.

### 7. A look chosen by state

`machinome.material` registers two kinds with `_register_chooser` when it is imported.

- **Two `SurfaceMaterial`s, `Color` included.** A plain-number condition returns the chosen object. A symbolic condition returns a private `_SurfaceChoice(condition, something, otherwise)`, which `color` accepts.
  - A side that is itself a symbolic choice is refused with `TypeError`, as a colour choice is today: one condition per choice, the v14 limit.
  - A choice of two plain colours is published, in the document and in OpenSCAD, exactly as `_ColorChoice` is.
- **Two `Material`s.** A plain-number condition returns the chosen object. A symbolic condition raises `TypeError`: "when(condition, <a>, <b>): a part's Material does not change with its state; choose its surface by state under `color`". A symbolic choice of masses could be declared nowhere: a class body holds no state, and `color` holds surfaces.
- **Mixtures are refused.** A `Material` with a `SurfaceMaterial`, or a string with a `Color`, is refused with `machinome.math`'s `TypeError`. Its text gains "two materials of one kind (two Materials, or two SurfaceMaterials such as Color('#…'))". `machinome.math` names materials only in that text and never imports them.
- **`color_when`** is unchanged in result and bytes.

*Considered:* letting a string and a `Color` mix, since a string means `Color(string)`. Not chosen: it would invite the deprecated form into new code, and no project needs it.

*Fails without it:*

- `tests/test_material.py::WhenTest`: each kind, each refusal, `when(True, a, b) is a`, and the nested refusal;
- the lamp of the scratch model, published both ways (Decision 11).

### 8. The published form

The node entry's key stays `color`, so that every document without a material keeps its bytes. Its value is the node's own look:

- `null`: no look;
- `"#rrggbb"`: a look whose metallic is 0.1, roughness 0.6 and transmission 0, that is, any look equal to a plain colour, whether written as a string, a `Color`, or paint or a `Color` over any `Material`. A string is published as written, as today; a `Color` or a mixed colour as its lower-case hex;
- `{"base_color": "#rrggbb", "metallic": m, "roughness": r, "transmission_weight": t}`: every other look, each number a JSON number from 0 to 1, exactly these four keys;
- `{"when": C, "on": side, "off": side}`: a look chosen by state, each side one of the two forms above, `on` chosen where `C` is not zero. `C` is published as the v14 choice publishes it, the condition as written, shared through `bindings`.

**Why a plain colour stays a string.** It is the same look old readers and cycle 1's viewer already draw for a string. Documents that use no material keep their version and bytes, so every catalogue document and every committed fixture is unmoved. A project that moves from strings to `Color` publishes the same document, unless it wrote capitals.

**Why `{when, on, off}` is extended rather than replaced.** The briefing asked for a form that replaces it for new documents. This design keeps the one form and lets its sides be looks:

- A choice of two colours, which is every choice the catalogue makes today, stays the version 14 bytes that API 30 readers draw.
- A reader of 16 meets one choice form, not two.
- The viewer already switches a part between appearances by this form.

*Considered:*

- Per-field conditionals `(C ? A : B)` inside a look, with colour channels as numbers. Rejected: the colour stops being a hex, every part is evaluated field by field at every pose, and continuous looks, the Enigma's fading wires, are an intention, not this cycle's need.
- A new key beside `color`. Rejected: two keys to inherit down the tree, and a node with both.

**Version 16.** `LOOK_DOCUMENT_VERSION = 16`. `document_version` asks first whether any node's `color` is a look object, or a choice with a look-object side. If so it returns 16, above the conditional (15) and the colour choice (14), with the execution kind the payload's as from 14 on. Otherwise it answers exactly as today.

`_tree_expressions`, `_has_color_choice` and `_collect_slots` read the three dict forms apart: a choice has `when`, a look has `base_color`. A look object therefore never reaches the binding pass as a slot.

A numeric snapshot publishes the chosen look: a string where it is a plain colour, as the v14 requirement keeps.

*Fails without it:* `tests/test_material_document.py`:

- each form;
- the version of each scratch root (posed, running, clocked) with a look, and with a look and a conditional;
- 14 for two `Color`s alone;
- the bindings pass over a look object;
- the colour fixtures (`tests/color_project`) and cycle 2's `tests/when_project` exported to the same bytes as before the change (Decision 12, recorded first).

### 9. OpenSCAD: colour and alpha only

`_colorize` writes `Color(rgb, alpha, child)` from the look, where `rgb` comes from the base colour and `alpha = 1 − 0.9 × transmission`, the opacity the browser viewer draws (its companion, Decision 2).

- A plain colour keeps alpha 1, so the SCAD text of every model without a material is unchanged.
- A chosen look writes each of `rgb` and `alpha` as `when` over the two sides' numbers, published `(C ? a : b)`, except a choice of two plain colours, which keeps `_ColorChoice.rgb()`'s text.
- Metalness and roughness have no counterpart in OpenSCAD and are not written. The spec says so.
- OpenSCAD's preview draws the alpha; its full render draws no colour, as today.

*Fails without it:* `tests/test_material_openscad.py`:

- the SCAD text of a glass, a film and a chosen look;
- a plain colour's text against the text before the change;
- with `openscad` installed, the preview of a pane before a block shows the block's colour through it (skipped, and reported as skipped, without `openscad`).

### 10. Records

- **Manual,** under `skills/write-the-manual/SKILL.md`:
  - **How-to:** a new page, `docs/howto/materials.rst`, "Give a part its material": glass, chrome over steel, paint, a film, a lamp chosen by state, what OpenSCAD draws.
  - **API reference** (`docs/reference/api.rst`): the section "State-selected color" becomes "Materials", with `.. autoclass::` for the three classes, and teaches `when` over `Color`s. The production paragraph names `machinome.material`, and the "Choosing" example uses `Color`.
  - **Tutorial and README:** the tutorial's colour sentence (`tutorial/01-part.rst` 67-68) and the counter modules' colour lines (`docs/tutorial/counter/*.py`) become `Color('#…')`. So does the README's one colour line (`README.rst` 52), in place; it must stay the text of `docs/tutorial/counter/readme.py`.
  - **Backends:** the "Colour" section of `howto/backends.rst`.
  - **Upgrading:** `project/upgrading.rst` gets the two moves, the old import path and colour strings.
  - **Formats and status:** `concepts/publishing.rst` and `reference/viewer/compatibility.rst` get format 16. `docs/conf.py` gets `source_viewer_api = '34'` and `source_document_versions = '1 to 16'`. Then `project/status.rst` and `project/changelog.rst`.
  - **Changelog:** one bullet in `HISTORY.rst` under `Unreleased`.
- **The studio:** the contract skill, `packages/machinome-studio/.../machinome-api/SKILL.md`, at its colour paragraphs (1625-1655) and wherever `color = '#RRGGBB'` is taught. Also `tests/test_state_color_contract.py` (new phrases: `Color(`, `SurfaceMaterial`, `machinome.material`, `document 16`, `API 34`), and one bullet in the studio's `CHANGELOG.md`.
- **ADR-209** (NODE), "A part's material and surface are objects found by their type, and the look is the surface over the material", written after the implementation's review. It covers the classes, the declaration and refusals, the look rule, the string deprecation, the published forms and version 16, and OpenSCAD. It cites ADR-061, 063, 174, 197, 201, 203 and 208.
- The workflow plan's progress is brought up to date on `main`, not here.

### 11. The scratch model

`tests/materials_project/` (framework test tree) holds `Cabin`, a posed root. It is the probe's scene (`workflow/ongoing/materials-probes/glass.html`) written as a model:

- a floor and a seat, `material = STEEL` with `surface = PAINT`;
- a chromed knob, `material = STEEL` with `color = CHROME`, a `SurfaceMaterial`;
- a front and a rear pane, `material = GLASS`;
- a filmed pane, `material = GLASS` with `surface = FILM`;
- an assembly `Trim`, `surface = PAINT`, with an undeclared child and a child with its own glass;
- an undeclared part, which stays colourless;
- a part with a legacy string;
- a `Lamp` whose lens is `material = GLASS` and whose `color` property is `when(self.switch > 0.5, Color('#ffe684'), CLEAR)`, `CLEAR` being a fully transmitting `SurfaceMaterial`. It is see-through when off and opaque when lit.

There are also `RunningCabin` and `ClockedCabin` twins, for the version of each kind. `export_fixtures.py` exports them with `export_node(widget=False)` for the viewer's companion.

### 12. Tests that go red

**Before the change,** the new tests go red, each for its stated reason: `machinome.material` absent; no refusal; no warning; version 15 or less; the SCAD alpha 1.

**After the change,** these are expected to go red and are corrected in this cycle:

- `tests/test_production.py`, `tests/production_project/profile.py` and `tests/vet_projects/production_writers/sim/model.py`: moved to the new path;
- any test that defines a malformed colour at module level, now refused at class definition;
- the tests that pin `when`'s refusal text (`tests/test_when.py`);
- `tests/test_docs_exports.py`: the new names need reference entries;
- `tests/test_docs_structure.py`: the README block and `readme.py` change together;
- the tests pinning `source_viewer_api` and the versions;
- `tests/test_state_color.py`, where it asserts no warning for a string;
- the studio's `test_state_color_contract.py`.

Any other red is reported, not adjusted.

## Evidence

Recorded on the base, before any source change:

- **Fixture bytes.** The SHA-256 of `tests/color_project` and `tests/when_project`, exported by `export_node(widget=False)`.
- **The framework's whole suite.** Its counts.
- **Catalogue bodies.** The script of cycle 2's `evidence/color_when_identity.py`, adapted: it publishes every declared model root of `engines-reconstruction`, `printing-presses-reconstruction` and `enigma-i` without building geometry, recording for each:
  - the body's SHA-256;
  - its version;
  - the seconds taken;
  - the warnings under `simplefilter('always')`, grouped by category, file and line, with counts.

  It writes under the bench's ignored `tests/_build_materials_evidence/`, with `TMPDIR` there, 15 minutes per model, and `git status` of each repository before and after.
- **The whole catalogue's load.** `scripts/load-projects --bench <bench> --json …`, one model at a time.

Recorded after the change:

- **The same script and the same load.** Every body must be byte-identical. Every colour-string place of the car must appear exactly once, `skins.py` 26 included, against hundreds of panels built through it. Every load row that was `ok` must stay `ok`, and a row that changed is the change's to explain.
- **The time cost.** The car's seconds, before against after, is the cost of `__setattr__` (Decision 4).
- **The car's constants tried as materials, without writing in the project.** The applier copies three things into the ignored `tests/_build_materials_evidence/car/`: `pobeda-car-1955/simulation`, `gaz-m20-1955/simulation` (which the car imports through `common/geometry.py` 7-8) and the root `pyproject.toml`. The car's `coachwork` directory, which holds the Blender file its panels read, is linked rather than copied. In the copy only:
  - `forms.py`'s `PAINT`, `BRIGHT` and `GASKET` become `SurfaceMaterial`s, and `GLASS` becomes `Material('glass', base_color=…, transmission_weight=1)`;
  - `FixedGlass` and `MovingGlass` declare `material = GLASS`;
  - the four pane lines pass `color=None`.

  The body is published without geometry, with the build's own model-path function. Its `model` references are compared with the existing `_build/pobeda_car/viewer.json`, read only: equal model references are required, since no material reaches an artifact key, and the script stops if any differs. Its looks and version (16) are recorded. The viewer's companion photographs it on the existing build's meshes.

  What this does not prove: that the car's own cycle will write it this way (finding 2: its pane classes hold chrome parts, so the copy's frames are glass beneath chrome); that the car rebuilds (no geometry is built); the export bundle; and any graphics card's cost.

## Risks / Trade-offs

- **About 870 warnings each time the car loads, and thousands across the catalogue, until projects move.** This is what was ruled; it is warned once per place, never per node, and the pilot is told the count.
- **`__setattr__` on every node instance.** It is measured on the car, with a 2 % stop. The alternative, a descriptor, misses assignments in classes that write a body colour.
- **A malformed colour is now refused at import rather than drawn grey.** No catalogue literal is malformed (finding 5), and the catalogue load proves it.
- **Production records show the look.** No tracked project's production holds a `Material` (finding 3). The reviewer chooses (see "For the reviewer").
- **The car's glass classes hold chrome parts.** That is the car's cycle to settle (finding 2). It changes no look.
- **Plain-number Python computes both sides of `when`, as cycle 2 recorded.** Both looks are constructed, which is harmless.

## For the pilot

1. A part with only a colour draws exactly as before, and its document is unchanged. Only a part with a material, or with a surface that is not a plain colour, publishes the new form, version 16.
2. Paint or a `Color` over any material looks exactly like the paint. A pane keeps a colour only if it is meant to be opaque, so the car's panes drop theirs when they become glass.
3. The car prints about 870 deprecation warnings when it loads until its own cycle moves its colours to materials, one per class that writes a colour string, never one per part.
4. The car's `FixedGlass` and `MovingGlass` classes also hold its chrome frames. In its own cycle either those classes are split, or the frames are glass beneath chrome, which looks the same.
5. A part's `Material` cannot be chosen by state, since its mass does not change. Its look by state is the surface, under `color`.
6. Glass is drawn at about a tenth of its colour where it lets everything through (the viewer's companion), in pictures.

## For the reviewer

These are choices this design made where the briefing left room, each with the alternative not taken:

- **`{when, on, off}` is extended, not replaced** (Decision 8). The briefing expected a replacement.
- **Production records a `Material` whole, look included** (Decision 3), rather than by name and density.
- **Inheritance down the tree is of the whole look** (Decision 5), rather than by kind.
- **A string with a `Color` is refused in `when`** (Decision 7), rather than treated as two colours.
- **An instance `__setattr__`** is used rather than a descriptor (Decision 4).
- **A symbolic choice between two `Material`s is refused** (Decision 7). This is a refusal; it adds no interface.
