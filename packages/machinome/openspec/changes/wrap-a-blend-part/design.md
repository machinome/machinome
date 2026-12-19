## Context

`<bench>` is `/home/asa/devel/machinome/machinome/WTs/wrap-a-blend-part`,
branch `wrap-a-blend-part`, cut from framework main `1bcf311e`. `<pinned>` is
`<bench>/.venv/bin/python` (trimesh 4.4.9, numpy 2.2.6). `<blender>` is
`/usr/bin/blender`, Blender 4.0.2 from Ubuntu 24.04's package
`4.0.2+dfsg-1ubuntu8`, whose Python is the system's 3.12.3 with numpy 1.26.4.
`<scratch>` is
`/tmp/claude-1000/-home-asa-devel-machinome/3ac254bb-8af8-4fbf-a6c3-4c07f84ea7c0/scratchpad/`,
which holds every probe script and output named below (the probes of the
revision after review under `<scratch>/revision/`). `<pobeda>` is
`/home/asa/devel/machinome/projects/engines-reconstruction/pobeda-car-1955`,
read-only for this whole cycle: another agent works in it. It was read on
19 December 2026 with its repository at `e7c29b9`; the masters, the twelve
STLs and the wrapper modules read below were then working files not yet
committed (`git status` listed `simulation/body/*/skin/` as untracked). Later
that day the project committed them in `6cf9559`: the STLs at the sizes read,
the masters re-saved (902 140 bytes together, against 902 277 read). The
revision's measurements of Decision 1 ran on copies of the committed masters
and found the counts read before. Every probe opened its `.blend` files in
background mode, saved nothing and wrote nothing in that tree; one Blender
ran at a time.

### The originating project, read

The masters and what they hold (`<scratch>/inventory.py`, one Blender run,
read by `<scratch>/show_inventory.py`). Every file was saved by Blender 4.0
(file version 4.0.36), has one scene, unit system `METRIC`, length unit
`MILLIMETERS`, unit scale `0.0010000000474974513` (the float32 Blender stores
for 0.001), frame 1, no linked library, and no shape key or animation on any
object. Every object that renders is exactly an object carrying the
`stl_name` custom property; every other object is a boolean cutter with
`hide_render` set, hidden with the eye switch (`hide_get()` true, not
`hide_viewport`), drawn as wire, and placed off the identity. Every exported
object's world matrix is the identity.

| master | objects that render (their `stl_name`) | hidden cutters | modifiers of the rendered objects |
|---|---|---|---|
| `front/skin/brow.blend` | `Radiator opening  •  folded return` (`brow`) | 1 | subsurf 2/2, solidify, boolean |
| `front/skin/wing.blend` | `30-8403012  •  Front wing` (`wing`) | 1 | subsurf 2/2, solidify, boolean |
| `shell/skin/canopy.blend` | `Roof, cant rails and rear pillars` (`roof`), `Rear window • rubber` (`rear_seal`), `Divided windscreen • rubber` (`screen_seal`) | 0 | roof subsurf 2/2 and solidify; seals subsurf 1/1 |
| `shell/skin/reveals.blend` | `Front  •  door reveal` (`hinge_jamb`), `Centre  •  door reveal` (`centre_jamb`), `Rear  •  door reveal` (`rear_jamb`) | 0 | subsurf 2/2, solidify |
| `shell/skin/scuttle.blend` | `Scuttle  •  split screen seat` (`scuttle`) | 0 | subsurf 2/2, solidify |
| `tail/skin/locker.blend` | `Rear valance and aperture returns` (`valance`), `Luggage lid  •  crown and lower face` (`lid`) | 2 | subsurf 2/2, solidify; valance two booleans |
| `tail/skin/quarter.blend` | `30-8404012  •  Rear wing` (`quarter`) | 1 | subsurf 2/2, solidify, boolean |

"subsurf a/b" is the subdivision modifier's viewport `levels` and
`render_levels`; they are equal in every file. Every boolean uses the
`EXACT` solver. Every modifier is enabled in both the viewport and render.
Object names carry double spaces and the bullet `•`.

So the approved selection rule holds on the project as it stands: four
masters hold exactly one object that renders and need no `blend_object`;
`canopy.blend` (three), `reveals.blend` (three) and `locker.blend` (two)
need it for each of their parts.

The model's wrappers (read in the working tree on 19 December 2026):
seventeen nodes over the twelve
STLs, seven single (`Brow`, `Valance`, the lid's `Skin`, `Top`, `Seal`,
`Surround`, `Scuttle`) and ten handed, a `HandedSkin` subclass constructed
once with `left=True` and once without (`Wing`, `Quarter`, `FrontJamb`,
`CentreJamb`, `RearJamb`), each a distinct artifact because `left` is a
build parameter.

### The exporter the project runs

`tools/export_body.py` opens each master, selects each object carrying
`stl_name`, and calls Blender's STL operator with modifiers applied,
forward Y, up Z, branching on the Blender version: `wm.stl_export` (the
native exporter of Blender 4.1 and later) when present, otherwise the
bundled add-on's `export_mesh.stl`, which is what runs on 4.0.2. The add-on
(`/usr/share/blender/scripts/addons/io_mesh_stl/blender_utils.py`,
`faces_from_mesh`, read, not copied) takes `bpy.context.evaluated_depsgraph_get()`,
the object's `evaluated_get(depsgraph).to_mesh()`, transforms it by
`global_matrix @ matrix_world` (identity for forward Y, up Z, scale 1, scene
unit off), flips the normals when that matrix is negative, triangulates with
`calc_loop_triangles()` and writes float32 triangles.

## Goals / Non-Goals

**Goals:**

- A project declares a part as one mesh object of a committed `.blend` with
  the approved two names, and no generated mesh is committed.
- The part is the mesh the Pobeda's exporter writes today, in millimetres,
  reproduced from the master by the build, only when its artifact is stale.
- Importing, declaring and constructing need no Blender; every Blender
  failure is refused by name, never turned into a wrong part.
- The package is registered everywhere the repository pins its package set.

**Non-Goals:** colour from Blender materials; curve, text, metaball,
surface, grease-pencil or any non-mesh object; joining several objects into
one part; collections or custom properties as selectors; parameters passed
into Blender; an animation frame, shape key or scene choice (the file's
current frame and the scene it opens with are what is evaluated);
render-mode evaluation (Decision 2); tracking a `.blend`'s linked libraries
or other external files; a Blender executable other than `blender` on
`PATH` (no `MACHINOME_BLENDER`); sharing one Blender run between nodes
(Decision 6); a `vet` rule for `blend_source` (Open Questions). None is
technically needed by the Pobeda: the measurements above and below show its
seven masters read correctly without any of them.

## Decisions

### 1. The worker reads the evaluated mesh through the depsgraph and hands back raw arrays

The program Blender runs is a worker script of the package,
`machinome/node/blender/worker.py`, executed by Blender's own Python. It
imports `bpy` and the standard library only (`array`, `json`, `sys`, `os`):
not numpy, not trimesh, not machinome. It opens the file, takes
`bpy.context.evaluated_depsgraph_get()`, selects the object (Decision 5),
takes `obj.evaluated_get(depsgraph)`, `to_mesh()`, `calc_loop_triangles()`,
reads the vertex coordinates (`vertices.foreach_get('co', array('f'))`,
float32, in the object's own frame) and the triangles
(`loop_triangles.foreach_get('vertices', array('i'))`), calls
`to_mesh_clear()`, and writes two raw little-endian files and one JSON
result into a temporary directory the node made: the coordinates, the
triangle indices, and the object's `matrix_world` (16 numbers), the scene's
unit system and unit scale, `bpy.app.version_string`, and the file's
inventory (Decision 5). The node, in the build's own Python, reads them with
numpy, transforms the coordinates by `matrix_world` in float64, reverses
each triangle's winding when the matrix's 3×3 determinant is negative (as the
add-on flips normals), scales them to millimetres (Decision 4), and builds
`trimesh.Trimesh(vertices, faces)` with trimesh's default processing, the
same processing `trimesh.load` gives a project's STL.

Measured (`<scratch>/extract.py`, a numpy variant of the same calls,
outputs under `<scratch>/npz/`, compared by `<scratch>/compare2.py` on
`<pinned>`), against the project's twelve STLs as read (working files then),
each loaded as `StlNode` loads it:

| the project's STL | vertices | triangles | watertight | bounds | volume, relative | float32 triangles identical |
|---|---|---|---|---|---|---|
| `brow.stl` | 6 716 = | 13 428 = | yes = | 0 | 0 | yes |
| `wing.stl` | 41 162 = | 82 324 = | yes = | 0 | 1.96e-9 | no, ≤ 6.10e-5 mm |
| `roof.stl` | 90 584 = | 181 168 = | yes = | 0 | 3.7e-10 | no, ≤ 6.10e-5 mm |
| `rear_seal.stl` | 11 840 = | 23 680 = | yes = | 0 | 0 | yes |
| `screen_seal.stl` | 11 840 = | 23 680 = | yes = | 0 | 0 | yes |
| `hinge_jamb.stl` | 13 262 = | 26 528 = | yes = | 0 | 0 | yes |
| `centre_jamb.stl` | 13 286 = | 26 576 = | yes = | 0 | 0 | yes |
| `rear_jamb.stl` | 6 554 = | 13 104 = | yes = | 0 | 0 | yes |
| `scuttle.stl` | 16 302 = | 32 608 = | yes = | 0 | 0 | yes |
| `valance.stl` | 12 206 = | 24 416 = | yes = | 0 | 0 | no, ≤ 7.63e-6 mm |
| `lid.stl` | 25 026 = | 50 048 = | yes = | 0 | 0 | no, ≤ 3.05e-5 mm |
| `quarter.stl` | 31 258 = | 62 512 = | yes = | 0 | 3.2e-10 | no, ≤ 6.10e-5 mm |

"=" means equal to the project's file; "bounds" is the largest difference
of the six bound values in mm. Seven of the twelve are the project's file
triangle for triangle in float32; the other five differ only in the last bit
of some coordinates (6.10e-5 mm is one float32 step between 512 and
1024 mm). That difference is Blender's, not the extraction's
(`<scratch>/operator_probe.py`, `<scratch>/operator_all.sh`): in one Blender
session the depsgraph extraction and Blender 4.0's own STL operator give the
same float32 triangles for `wing`, `quarter` and `roof`; the operator run
today differs from the project's `wing.stl`, `quarter.stl` and `roof.stl` by
the same 6.10e-5 mm; and two separate sessions of the extraction differ from
each other by 6.10e-5 mm on `wing` (the run-to-run variation the project's
surfaces page records). The operator's `wing` today has a volume
6.1e-9 away from the project's one, relatively, against the extraction's
1.96e-9; the reproduction of task 6.2 therefore allows 0.001 mm on the bounds
and 1e-8 on the volume. So the extraction reproduces the Pobeda's STLs to the
extent Blender reproduces them itself.

The run-to-run variation is Blender's threading, and one thread removes it.
Measured (`<scratch>/revision/sessions.sh`, `extract_raw.py`,
`compare_sessions.py`) on copies of the committed `wing.blend`,
`canopy.blend` (`roof`) and `quarter.blend`: three separate sessions each
with Blender's default threads (16 on this machine) and three with
`--threads 1`, the raw float32 coordinates and triangle indices compared
pair by pair. The triangles were identical in every pair. With the default
threads, coordinates differed between sessions in 8 of the 9 pairs: `wing`
in 2 of 3 pairs (one coordinate of 123 486, 3.05e-5 mm), `roof` in all 3
(11 to 52 coordinates of 271 752, up to 6.10e-5 mm), `quarter` in all 3 (1
or 2 coordinates of 93 774, up to 6.10e-5 mm). With `--threads 1` all 9
pairs were bit-identical. The single-threaded result differs from the first
default-thread session by up to 6.10e-5 mm on each master, so it is not the
project's multi-threaded STLs bit for bit either, and 6.2 keeps its
tolerances. Wall time per run, measured from
outside: default threads 1.04 to 1.32 s (means `wing` 1.23, `canopy` 1.07,
`quarter` 1.14), `--threads 1` 1.08 to 1.38 s (means 1.32, 1.09, 1.24), so
one thread costs 0.02 to 0.10 s a run. Decision 8 therefore runs Blender on
one thread. Measured on this machine with 4.0.2 only.

Alternatives. *Call Blender's STL operator from the worker*: it is the
exporter the project runs, but it differs by version (`export_mesh.stl`, an
add-on, in 4.0; `wm.stl_export`, native, from 4.1) with different option
names, which is why the project's script branches, and it writes float32
triangle soup that the node would then re-weld. *The worker writes a binary
STL with numpy*: Blender's Python carries numpy in the Ubuntu package and
the official builds, but the worker then depends on it for nothing the
`array` module cannot do. Raw arrays keep the worker to `bpy` and the
standard library and put every rule of geometry (placement, winding, units)
in the node, where the suite tests it without Blender. The calls used
(`evaluated_depsgraph_get`, `evaluated_get`, `to_mesh`, `to_mesh_clear`,
`calc_loop_triangles`, `loop_triangles`, `foreach_get`, `is_evaluated`,
`matrix_world`, `unit_settings`) are the current API reference's, checked
through Context7 against <https://docs.blender.org/api/current/>; only 4.0.2
was run.

### 2. Evaluation is the viewport's, and the Pobeda's result does not depend on it

A script's depsgraph is the view layer's, in viewport mode
(`depsgraph.mode` read `'VIEWPORT'` in every probe). Blender 4.0's STL
operator evaluates in that mode too: with the viewport `levels` of the
subdivision lowered from 2 to 1 in memory (render levels left at 2), both
the operator and the extraction gave 21 228 triangles for `wing` (82 324
before), 15 908 for `quarter` (62 512) and 45 976 for `roof` (181 168)
(`<scratch>/operator_probe.py`). So the project's STLs are viewport
evaluations; and because `levels == render_levels` and every modifier is
enabled for both in all seven masters, a render evaluation would give the
same meshes for the Pobeda.

The node therefore evaluates as the viewport does: each modifier enabled for
the viewport, at its viewport settings. A render-mode evaluation is not
reachable from a script's depsgraph; it would mean rewriting each modifier's
settings in memory (subdivision and multires levels, each modifier's
viewport and render switches, geometry nodes' viewport/render branch) by a
table the framework would have to keep complete. Not built: no project
needs it.

**For the reviewer:** the approved default selection reads the object's
*render* switch (`hide_render`), while the geometry follows the *viewport*
settings. On the Pobeda the two agree; a file whose viewport subdivision is
lower than its render subdivision would give the viewport's, as Blender's
own STL export does. The manual says so. This is not a contradiction of the
interface, but it is a mixed meaning the pilot approved without this
measurement.

### 3. An object Blender does not evaluate is refused

Measured on a synthetic cube with a subdivision at level 1
(`<scratch>/synthetic_probe.py`, `<scratch>/evaluated_probe.py`): shown,
hidden with the eye switch, hidden in the view layer, or disabled for
render, the evaluated mesh has the modifier's 26 vertices; disabled in the
viewport (`hide_viewport`), in a collection disabled in the viewport, or in
a collection excluded from the view layer, `evaluated_get` returns the
original object and `to_mesh()` gives the bare cage, 8 vertices, with no
error. `evaluated_get(depsgraph).is_evaluated` is false in exactly those
three cases and true in the other four. A modifier stack silently dropped
would be a wrong part, so the worker reports it and the node refuses the
object, saying it is disabled in the viewport and that Blender then does not
evaluate its modifiers. The Pobeda's cutters are hidden with the eye switch
only and evaluate (their booleans are applied: the table of Decision 1).

### 4. Millimetres through the unit scale, with 0.001 exactly 1

Blender's internal length is metres times the scene's unit scale: one
Blender unit is `scale_length` metres whatever the unit system, the system
choosing only how lengths are displayed. Blender stores the scale as a
float32 (measured: 0.001 is kept as `0.0010000000474974513`, 0.01 as
`0.009999999776482582`, 0.0254 as `0.02539999969303608`, 0.3048 as
`0.30480000376701355`). Multiplying by `1000 * scale_length` would scale the
Pobeda by 1.0000000475: a 4 000 mm car 0.19 µm long, and every coordinate's
bits changed.

The rule: millimetres per Blender unit is `1000 × scale_length` rounded to 6
significant digits, written in Python `float(f'{1000 * scale:.6g}')`. Six is
float32's guaranteed decimal precision (`FLT_DIG`): every decimal scale of
six significant digits survives the float32 round trip and comes back
exactly. Measured: 0.001 → 1.0, 0.01 → 10.0, 0.0254 → 25.4, 0.3048 →
304.8, 0.1 → 100.0, 1.0 → 1000.0, 1e-6 → 0.001. When the factor is exactly
1.0 the coordinates are not multiplied, so the Pobeda's come through
bit for bit (Decision 1's table is measured with no scaling). `METRIC` and
`IMPERIAL` follow the same rule (an imperial file whose scale is 1.0 is still
metres inside, and arrives ×1000). A default Blender file (`METRIC`, scale
1.0, measured from the factory scene) therefore arrives ×1000: a 2 m cube is
2 000 mm.

Unit system `NONE` has no length: Blender's own Units panel disables the
unit scale under it (`col.enabled = unit.system != 'NONE'`,
`/usr/share/blender/scripts/startup/bl_ui/properties_scene.py`). Under
`NONE` the coordinates are taken as millimetres as they stand, as an STL's
numbers are, and the unit scale is not read. The rule lives in the node, not
the worker, so the suite tests it without Blender; the worker only reports
`system` and `scale_length`.

### 5. Selection, the inventory and the declaration

`blend_source` is admitted through `require_source_file(cls,
'blend_source', blend_source)` at construction, before `super().__init__`,
exactly as `StlNode` admits `stl_source`: undeclared or empty, missing, not
a file, or outside the project, each refused there with the existing
wording, and nothing read or run.

The objects considered are those of the scene the file opens with
(`bpy.context.scene.objects`). `blend_object` is compared with each object's
Blender name exactly, case and spacing included. When it is declared, the
object of that name is taken whatever its render switch; a name the scene
does not hold is refused with the inventory; a named object whose type is not
`MESH` is refused saying its type and that the node reads mesh objects only.
When it is not declared, the mesh objects whose own `hide_render` is false
are counted: exactly one is the part; none, or more than one, is refused with
the inventory, saying which. Collection-level render switches are not read:
a mesh inside a render-disabled collection still counts, which can only
produce a refusal asking for `blend_object`, never a wrong part.

The inventory is every object of that scene, sorted by name, one line each:
the name quoted, the type, `renders` or `does not render`, the modifier
types in stack order (`SUBSURF, SOLIDIFY, BOOLEAN`), and for a mesh object
its world bounds in millimetres (from the evaluated bound box, or the
cage's when not evaluated). The worker applies the selection rule (it must
know what to evaluate) and returns the inventory; the node writes every
refusal from that data, so every message is in one voice and tested without
Blender where possible.

The wordings (`<path>` the absolute resolved `.blend`; `<inventory>` the
lines above, indented two spaces):

- several: `Top: <path> holds 3 mesh objects that render, so Top must say
  which one it is. Declare blend_object = '<name>' naming one object of this
  inventory:\n<inventory>`
- none: `Top: <path> holds no mesh object that renders. Declare
  blend_object = '<name>' naming one object of this inventory:\n<inventory>`
- unknown: `Top: <path> has no object named 'Roof'. Declare blend_object =
  '<name>' naming one object of this inventory:\n<inventory>`
- not a mesh: `Rail: 'Guide' in <path> is a CURVE object, not a mesh;
  BlenderNode reads mesh objects only. Convert it to a mesh in Blender, or
  name a mesh object of this inventory:\n<inventory>`
- not evaluated: `Top: 'Roof' in <path> is disabled in the viewport (its own
  switch, its collection's, or its collection excluded from the view layer),
  so Blender does not evaluate its modifiers. Enable it in the viewport and
  save the file.`
- empty: `Top: 'Roof' in <path> evaluates to no triangles.`

`blend_object` and `blend_source` are this node type's own class
attributes, as `stl_source` and `body` are `StlNode`'s; nothing is added to
the node base, so the rule that the names a node class reserves do not grow
is untouched. No exception class is added: refusals of a declaration, of a
file's content (including the Python refusal of Decision 8) or of a mesh are
`ValueError`, as `StlNode`'s are, and refusals of the program are
`RuntimeError` (Decision 8).

### 6. One Blender run per artifact; nothing is shared

Measured on `<blender>` (`<scratch>/run_all.sh`, `<scratch>/cold17.sh`):
Blender's own start-up and exit with nothing to do take 0.86 s. One run per
master, extracting every part it renders, takes 0.94 to 1.41 s of wall time
(the worker's own share 0.07 to 0.34 s: `brow` 0.11, `wing` 0.34, `canopy`
three objects 0.14, `reveals` three 0.08, `scuttle` 0.07, `locker` two 0.18,
`quarter` 0.25), with 242 to 344 MB resident. Seventeen sequential runs, one
per artifact of the Pobeda's body as the model declares it (the handed parts
twice), take 17.4 s together, every run succeeding. These runs used
Blender's default threads; on one thread (Decision 8) a run takes 0.02 to
0.10 s more (Decision 1), about a second more over the seventeen.

That cost is paid only when an artifact is stale: on a first build, on an
edit of a master (its parts only: two runs for `wing.blend`), or on an edit
of a wrapper module (its nodes only). For scale, the project's last recorded
mesh test run took 591.10 s over 1 115 rigid designs (`<pobeda>`
`docs/validation.md`, commit `c036f95`). `machinome build` runs one build
subprocess (`machinome/manager/build.py`), and no module under
`machinome/` starts a process pool or a thread, so the leaves are prepared
one after another and one Blender runs at a time.

So each artifact runs Blender once, for its own object, and nothing is
shared. Rejected: *one run per file for all its nodes*, which would save 10
of the 17 runs (about 10 s, cold only) but needs every node of a file known
before any is built and a place outside the artifact lifecycle to keep the
extraction; *a per-process memo keyed on the file's identity and the
object*, which would save the five second runs of the handed parts (about
5 s, cold only) for a cache with its own invalidation. Neither is worth its
mechanism at these numbers.

### 7. What is tracked, the identity, and what is not in currency

- **Tracked files**: `get_source_file()` returns the `.blend`, so the base
  tracks it and the artifact paths mirror its location (as
  `<dir>/wing-Wing-<hash>.stl`); the constructor then adds
  `source_closure(wrapper)`, the declaring module and the project modules it
  imports, as `StlNode` does (ADR-055), because `blend_object`, `adjust`,
  `require_watertight` and the build parameters live there. The `.blend` is
  digested whole (it is not Python), so a `touch` that changes no byte
  restamps rather than rebuilds, as for an STL.
- **Identity**: `ExternalSourceIdentity` is mixed in before `LeafNode`
  (ADR-155), so the wrapper module's project-relative path joins `uniq_id`;
  with the class and the build parameters already in it, `Top`, `Seal` and
  `Surround` over one `canopy.blend` are three artifacts, and `Wing(left=True)`
  and `Wing()` two.
- **Not in currency**: the Blender version and the worker script. No
  `source_recipe` is declared. Precedent: no external program's version is
  in any node's currency (OpenSCAD, `jscad`), and the framework's own code
  is excluded from every source closure (`FRAMEWORK_DIR`). Declaring the
  Blender version would also mean running Blender, or reading its
  executable, whenever a digest is computed, which happens at construction
  and on every currency check. Consequence, stated in the manual: a new
  Blender does not rebuild a current part; removing the build directory does.
- **Construction runs nothing**: `blender` is looked up with
  `shutil.which('blender')` only when an artifact is produced, never at
  import, class creation or construction. A model of the Pobeda's seventeen
  skins constructs, and a current build serves, on a machine with no
  Blender.

### 8. Running Blender

The command is `<blender> --background --threads 1 --factory-startup
--disable-autoexec --python-exit-code 1 --python <worker.py> --
<request.json>` with the working directory the node's temporary directory
(`tempfile.TemporaryDirectory(prefix='machinome-blender-')`), output
captured, the environment inherited (Blender ignores `PYTHONPATH` unless
asked), and a timeout of 300 s, a module constant (the longest measured run
is 1.41 s; FreeCAD's worker has 180 s). `--threads 1` makes the same file
give the same coordinates on every run, at 0.02 to 0.10 s a run (Decision
1). `--factory-startup` ignores the user's start-up file, preferences and
add-ons. `--disable-autoexec` keeps the scripts a file carries from running,
which is Blender's default, stated so a user preference cannot change it.

What Blender does with the file's Python, measured on 4.0.2 with files
written in the scratchpad (`<scratch>/script_fixture.py`,
`<scratch>/revision/e_author.py`, `e_author2.py`, `e_author_stale.py`,
`e_open.py`, each opened with `bpy.ops.wm.open_mainfile` as the worker
opens it, then evaluated; `bpy.app.autoexec_fail` and
`bpy.app.autoexec_fail_message` are the names in 4.0.2):

- A text block registered to run on load, writing a marker: with
  `--disable-autoexec` the marker is not written, the part is unaffected,
  and right after the file opens `autoexec_fail` is true with the message
  `Text 'on_load.py'`; with `--enable-autoexec` the marker is written.
- A 20 mm cube whose subdivision viewport level is driven by
  `bpy.context.scene.frame_current * 2` (an expression only Python
  evaluates), saved by an author whose session ran it, at level 2, 98
  vertices: with `--disable-autoexec` Blender prints
  `Error in PyDriver: expression failed`, sets the driven level to 0 and
  evaluates the bare 8-vertex cube, 20 mm instead of 16.79 mm, and exits 0;
  `autoexec_fail` is true with the message
  `Driver 'bpy.context.scene.frame_current * 2'`. The same expression
  driving the X scale (saved at 2, 40 mm) gives scale 0, a cube of no
  width. With `--enable-autoexec` both are as saved.
- The level driven by `var * 2` (`var` the scene's frame), which Blender's
  simple-expression evaluator handles without Python: level 2, 98
  vertices, with either flag, `autoexec_fail` false. A Python expression
  Blender treats as safe to run with scripts disabled (`len('ab')`) is also
  evaluated, even from a file stored at level 0, with `autoexec_fail`
  false.
- None of the Pobeda's seven masters carries a text block or a driver, and
  `autoexec_fail` is false after opening and evaluating each.

So Python that Blender did not run can change the part silently, the same
class of wrong part Decision 3 refuses. The worker reports `autoexec_fail`
and `autoexec_fail_message` after evaluating the depsgraph, and the node
refuses the file when the flag is true, before judging the selection and
before anything is published, a
`ValueError` (the file's content, as the selection refusals):

- Python not run: `Wing: <path> carries Python that Blender did not run
  (Blender reports Driver 'bpy.context.scene.frame_current * 2'), so the
  part could differ from what Blender shows its author. BlenderNode never
  runs a file's Python: remove the script, or rewrite the driver as an
  expression Blender evaluates without Python, and save the file.`

The fixtures of Decision 10 test both kinds and the simple driver that is
not refused.

The program's refusals, each a `RuntimeError` naming the node and the
absolute `.blend`, raised before anything is published:

- no program: `Wing: its part is read from <path> by Blender, and no
  'blender' command was found on PATH. Install Blender (this node is
  measured with Blender 4.0.2) and put its 'blender' command on PATH.`
- failure: `Wing: Blender could not read <path> (exit status 1). Its last
  output:\n<the last 4 000 characters of its standard error, then of its
  standard output>` — also when the exit status is 0 but no result was
  written.
- time: `Wing: Blender did not finish reading <path> within 300 seconds and
  was stopped.`

A worker exception (a file Blender cannot open, a crash in evaluation) is a
non-zero exit by `--python-exit-code 1`; a selection outcome and the
report of Python not run are a result, exit 0, judged by the node
(Decision 5 and above).

### 9. The package

`packages/machinome-node-blender/`, numbered and licensed with the set, in
the shape of `machinome-node-freecad` (a package directory) and
`machinome-node-stl` (no kernel):

- `pyproject.toml`: name `machinome-node-blender`, version `0.9.0`,
  description "The Blender node type of Machinome, a mesh object of a
  committed Blender file as a part", requiring `machinome~=0.9.0`,
  `trimesh` and `numpy`, unranged (the core pins both), comments in the
  siblings' voice saying Blender is a program no package installs; package
  search `include = ["machinome.node.blender"]`, `namespaces = true`.
- `README.md` in exactly the shape of `machinome-node-stl`'s: one paragraph
  (the module `machinome.node.blender`, whose `BlenderNode` is a part read
  from one mesh object of a committed Blender file, evaluated by Blender
  itself, found as `blender` on `PATH`), Install `pip install
  "machinome[blender]"`, Manual, Licence. Nothing else.
- the links `LICENSE` → `../../LICENSE`, `LICENSES` → `../../LICENSES`.
- `machinome/node/blender/__init__.py`: `BlenderNode(ExternalSourceIdentity,
  LeafNode)`, `namespace = None`, `render()` returning the node,
  `materialize` publishing the mesh through `publish_artifact(self.stl_file,
  ...)` as `StlNode` does, the private helpers (running Blender, reading the
  arrays, the unit factor, the inventory lines, the refusals). It calls no
  `require_extra`: it needs no kernel, like the JSCAD and STL modules. It
  defines `BlenderNode` there, so `BlenderNode.__module__` is
  `machinome.node.blender` (the roster test accepts that or `.adapter`).
- `machinome/node/blender/worker.py`: Decision 1's script, run only by
  Blender, never imported by the package.

Its modules are scanned by the repository's naming gates
(`tests/test_core_names_no_split_words.py`, `test_core_names_no_scad.py`):
they must not spell `faceted`, `occt`, `manifold` (so "non-manifold" is not
written; "watertight" is), the OpenSCAD family's name, or `exact` as a
component of a name or as a noun-like word (Blender's boolean solver is
named by its modifier type only).

The table of supported node types gains `'blender': NodeType(('BlenderNode',))`,
last, after `freecad`. The framework's extras gain `blender =
["machinome-node-blender~=0.9.0"]`, with a comment in the siblings' voice,
and `all` gains `blender`.

### 10. Tests and fixtures

No `.blend` is committed (the pilot's ruling that code-derived files are not
committed, and ADR-054's "no binary fixture" for imported meshes). A
committed generator, `tests/blend_fixtures.py`, run by Blender
(`blender --background --factory-startup --disable-autoexec
--python-exit-code 1 --python tests/blend_fixtures.py -- <dir>`; writing a
file runs none of its Python), writes the
fixtures into `tests/blend_project/`, once per test session, from
`setUpModule`; `packages/machinome/.gitignore` gains
`tests/blend_project/*.blend` and `tests/blend_project/*.blend1`. One run,
about 1 s (saving a file took 1.1 ms in the probe). The fixtures, each a
millimetre scene (`METRIC`, scale 0.001) unless said:

- `single.blend`: one mesh object that renders, a 20 mm cube with
  subdivision (viewport 1, render 2) and solidify, and a boolean cutter that
  is hidden with the eye switch and disabled for render, named with a double
  space and `•` as the Pobeda's are; a camera and a light.
- `trio.blend`: three mesh objects that render at known places; a curve
  object `Guide`; a mesh `Cutter` that does not render.
- `metres.blend`: the factory unit (`METRIC`, 1.0), a 0.02 m cube;
  `imperial.blend`: `IMPERIAL`, scale 0.3048; `unitless.blend`: `NONE` with
  the scale left at 0.5, a 20-unit cube.
- `mirrored.blend`: one cube scaled −1 on X, off the origin.
- `open.blend`: one plane (not watertight); `empty.blend`: one mesh object
  with no faces; `hidden.blend`: one cube disabled in the viewport;
  `nothing.blend`: one mesh that does not render.
- `edited.blend`: written twice by the tests (a cube, then a larger one) to
  make a source edit.
- `with_script.blend`: one cube that renders and a text block registered to
  run when the file opens, which would write a marker file beside it
  (Decision 8's refusal, the marker never written).
- `driven.blend`: one cube that renders, with a subdivision whose viewport
  level is driven by `bpy.context.scene.frame_current * 2`, an expression
  only Python evaluates (Decision 8's refusal, quoting the expression);
  `simple_driven.blend`: the same cube with the level driven by `var * 2`,
  `var` the scene's frame, which Blender evaluates without Python (built,
  at level 2).

The wrapper modules are `tests/blend_project/parts.py` (one class per case,
including the two classes of the approved interface spelled on fixtures)
and `tests/blend_project/handed.py` (a `HandedSkin`-shaped base with a
`left = Flag(False)` mirroring in `adjust`, and a subclass).

Tests that need Blender are skipped where `shutil.which('blender')` is
`None`, with the reason "the blender command is not on PATH" — the
precedent of `tests/test_jscad_integration.py`. Tests that need no Blender
always run: the module and a class import and declare with `PATH` holding no
`blender`; construction starts no process (`subprocess.run` patched to
fail); the source admission refusals (on files the test writes, any bytes);
a missing program refused at build with no artifact; a failing program and a
program that does not finish, each a stand-in `blender` script the test
writes into a temporary directory put first on `PATH` (exiting 1 with known
standard error; sleeping, with the timeout constant patched to 0.5 s;
recording its arguments, so the command of Decision 8 is asserted, one
thread and scripts disabled included); the
unit factor rule on the measured float32 values; the winding reversal on a
negative matrix; the inventory and refusal wording from a recorded result.

Red first: every new test is written and run before
`packages/machinome-node-blender/` exists, failing with
`ModuleNotFoundError` (refused by the node root's finder naming
`machinome[blender]` only once the table row exists; before it, a plain
`ModuleNotFoundError` for `machinome.node.blender`); the roster tests fail
on the missing row, extra, package and registrations. The spec scenarios
map onto these tests one to one (tasks.md section 2).

### 11. Continuous integration is not changed

`.github/workflows/python-app.yml` is not edited, and no job installs
Blender. In CI the tests that need Blender skip with the reason "the blender
command is not on PATH", the tests that need none run, and
`scripts/check-dist`'s smoke takes its no-Blender branch in the `dist` job
(Decision 12). The Blender tests run on a contributor's machine that has
Blender; task 6.1 records both runs.

Considered and declined: adding `blender` beside `openscad` to the `test`
job's cached apt step, so the Blender tests would run in CI. Ubuntu 24.04's
package is the one measured here (`4.0.2+dfsg-1ubuntu8`, 77 361 kB
installed, its dependencies more). Declined because the precedent is to
skip a node type's program in CI (the `jscad` tests skip where `jscad` is
absent, `tests/test_jscad_integration.py`, and the FreeCAD tests where their
FreeCAD runtime is not set, `tests/freecad_support.py`), and because of that
install's size in every test run. The pilot can reverse it later by adding
the package to that one step; nothing else in this design would change.

### 12. `scripts/check-dist`

A `SMOKES` row `machinome-node-blender`, `through: 'blender'`, by
`mesh_node_smoke('machinome-node-blender', 'blender',
['machinome/node/blender/__init__.py', 'machinome/node/blender/worker.py'],
['machinome~={version}'], ...)`: the project's `parts.py` declares `class
Part(BlenderNode): blend_source = 'cube.blend'`. Where `blender` is on
`PATH`, the smoke has Blender write a 2 × 3 × 4 mm box into `cube.blend`
(scale 0.001) with an inline `--python-expr`, builds the part and asserts its
volume 24; where it is not, it writes placeholder bytes to `cube.blend`,
constructs the part, and asserts that `assemble()` raises `RuntimeError`
naming `blender` and `PATH`, its `result` saying so, as the FreeCAD row does.

### 13. Records, manual and the public contract

- `docs/howto/imported-parts.rst`: title "Reuse a part from a STEP, STL or
  Blender file"; `.. needs:: step, stl, blender`; the introduction names a
  part shaped in Blender; a section "A part from a Blender file" after the
  STL section (`.. _blend-import:`), teaching, in this order: the two
  declarations of the approved interface as a code block importing
  `BlenderNode` from `machinome.node.blender`; that Blender is found as
  `blender` on `PATH`, runs only when the part is stale, and was measured
  with 4.0.2; what is evaluated (viewport modifiers,
  the object's placement, the file's current frame, Z up) and the units rule
  with `NONE`; selection and the inventory; that `adjust()` and
  `require_watertight` are the STL section's; that the `.blend` and the
  declaring module make it stale, and that a new Blender, a linked library
  and anything else outside the file do not; that an object disabled in the
  viewport is refused; that the file's scripts never run, and that a file
  carrying Python Blender did not run (a script, or a driver whose
  expression needs Python) is refused; that it is a mesh, as an STL is.
  Machines described by kind, no project named.
- `docs/howto/backends.rst`: the row `BlenderNode` |
  `machinome.node.blender` | `blend_source` (+ `blend_object`) | no |
  Blender and `machinome[blender]` (:doc:`imported-parts`), after
  `StlNode`; "nine node types" becomes "ten node types".
- `docs/reference/api.rst`: `.. autoclass::
  machinome.node.blender.BlenderNode` after `StlNode`, with `adjust`,
  `blend_source`, `blend_object` and `require_watertight` entries.
- `docs/_ext/manual_extras.toml`: `[blender]`, for "``BlenderNode``,
  compared on its mesh by the mesh engine", outside "Blender, its
  ``blender`` command on ``PATH``". The installation page lists it through
  `.. extras::`; its prose sentence on `machinome[jscad]` and
  `machinome[stl]` gains `machinome[blender]`.
- `docs/project/changelog.rst` and `HISTORY.rst`, `Unreleased`: one bullet
  each. `docs/project/status.rst` is not edited (the precedent of every
  change since 0.9.0 but `color_when`'s; Open Questions).
- `docs/architecture.md`: the leaf-adapter paragraph and the extras
  paragraph name `BlenderNode` and `[blender]`.
- `CREDITS.md`: a subsection "Called by the Blender node package" (Blender,
  GPL-2.0-or-later, the Blender Foundation and contributors,
  <https://projects.blender.org/blender/blender>, 4.0.2 measured; called,
  not bundled; the worker is an original program calling Blender's Python
  API, and the STL add-on's `faces_from_mesh` was read for its conventions,
  not copied) and a table row "Blender (called, not bundled) |
  GPL-2.0-or-later | ✓ Compatible".
- Root `README.md`: the table row after `machinome-node-stl`.
- The studio's `shop-skills/machinome-api/SKILL.md`: the import line, the
  "Node kinds" row, a bullet after `StlNode`'s, and the source-tracking line
  ("`StlNode`, `StepNode` and `BlenderNode` track their own file and
  declaring module").
- An ADR under `docs/adrs/NODE/`, the next free number (207 at `1bcf311e`),
  "A part may be one mesh object of a committed Blender file, evaluated by
  Blender", drafted with status Proposed at the end of the implementation
  and accepted when the change is archived, indexed in
  `docs/adrs/README.md`, citing 054, 055, 155 and 185.

## Risks / Trade-offs

- [Blender varies the last bit of some coordinates between sessions when it
  runs on several threads (up to 6.10e-5 mm on `wing`, `roof`, `quarter`)]
  → Blender runs on one thread (Decision 8): three sessions each of the
  three were bit-identical, at 0.02 to 0.10 s a run (Decision 1), so an
  artifact rebuilt after an unrelated edit holds the same coordinates and
  anything keyed on the mesh's bytes (the printed-piece id) stays. Measured
  on one machine with 4.0.2; another Blender, or another processor, may
  give other last bits (next bullet). A project moving from its own
  multi-threaded exports sees those last bits change once.
- [Another Blender version evaluates differently] → Only 4.0.2 is measured;
  the manual says so, and a new Blender does not rebuild a current part
  (Decision 7). The worker uses API calls the current reference documents.
- [A file saved by a newer Blender and read by an older one] → Blender reads
  it as far as it can. Not guarded (Open Questions).
- [Linked libraries] → An edit to a linked `.blend` does not make the part
  stale. Not tracked, stated in the manual.
- [A cold build of the Pobeda body runs Blender 17 times, 17.4 s, about a
  second more on one thread] → Paid only when stale; accepted at these
  numbers (Decision 6).
- [The Blender tests do not run in CI] → CI installs no Blender (Decision
  11); those tests skip there, as the `jscad` tests do, and run on a
  contributor's machine with Blender, where task 6.1 records them.
- [With scripts disabled, Blender still evaluates a driver expression it
  judges safe (`len('ab')` measured, Decision 8)] → Such a driver gives the
  value its author sees, so the part is right and is not refused; only
  Python Blender reports it did not run is refused. The manual says the
  file's scripts never run, not that no expression is evaluated.

## Migration Plan

Additive: no existing name, requirement or artifact changes.

This change implements the framework side only and writes nothing in the
Pobeda's repository. Its validation in the originating project is read-only
(task 6.2): the seven masters copied into a scratch project, the twelve
parts and one handed part built on the bench and compared with the
project's STLs by Decision 1's measures.

The Pobeda migrates in its own repository, by its own agent, on the pilot's
instruction, after this change: each `stl_source` becoming `blend_source`
(with `blend_object` for the parts of `canopy.blend`, `reveals.blend` and
`locker.blend`), `HandedSkin` subclassing `BlenderNode`, and the twelve
STLs, `tools/export_body.py`, the `stl_name` property and the export
procedure of `docs/body/surfaces.md` removed. That migration is not a task
of this change and gates neither its archive nor its integration.

## Open Questions

1. **`vet`.** `machinome vet` judges `stl_source`, `step_source` and
   `scad_source` literals for containment and refuses `jscad_source`
   (JavaScript is outside its universe); `freecad_source` is in neither
   list. A `.blend` is data Blender evaluates, its scripts never run and a
   file carrying Python Blender did not run refused (Decision 8). Whether `blend_source` joins the judged list, is refused
   like `jscad_source`, or stays out as `freecad_source` does is the pilot's;
   this change leaves `vet` as it is (construction already refuses a source
   outside the project).
2. **A file from a newer Blender.** The worker could refuse a file whose
   `bpy.data.version` is newer than the running Blender. No project has hit
   it; not built.
3. **`docs/project/status.rst`.** Its "Current source after this release"
   section names only `color_when`; the changes since (units, bent sheet,
   bent tube) did not edit it. Left as they left it.
