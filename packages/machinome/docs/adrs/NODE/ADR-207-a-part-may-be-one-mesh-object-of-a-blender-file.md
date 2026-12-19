# ADR-207: A Part May Be One Mesh Object of a Committed Blender File, Evaluated by Blender

**Status:** Accepted (extracted after implementation; the interface accepted
by the pilot on 19 December 2026, who authorised the cycle in advance with
the Pobeda reconstruction as its originating project; the remaining
decisions this change's own, the shared run of Blender among them, reviewed
by the orchestrating agent in place of a reading of the finished text by
the pilot)
**Date:** 2026-12-19
**Change:** [`wrap-a-blend-part`](../../../openspec/changes/archive/2026-12-19-wrap-a-blend-part/)
**Related to:**
- [ADR-054: Imported meshes are admitted, selected and corrected explicitly](ADR-054-imported-meshes-admitted-selected-and-corrected-explicitly.md): the node is a mesh leaf in the STL leaf's shape — its own artifact published by the node, the watertight gate, `adjust`, no knobs, no binary fixture committed
- [ADR-055: The wrapper module is in the imported part's source set](ADR-055-wrapper-module-in-the-imported-part-source-set.md): `blend_object` and `adjust` live in the declaring module, which joins the tracked set with its project imports
- [ADR-155: An external wrapper's identity includes its defining source](ADR-155-external-wrapper-identity-includes-defining-source.md): `ExternalSourceIdentity` before `LeafNode`, so several classes over one file are several artifacts
- [ADR-185: A node type may read a whole assembly through an external program](ADR-185-a-node-type-may-read-a-whole-assembly-through-an-external-program.md): the precedent of a node package whose program no pip extra installs, run in its own interpreter by a worker the package ships
- [ADR-164: The loaded-shape cache keys on the artifact's observation](ADR-164-the-loaded-shape-cache-keys-on-the-artifacts-observation.md): the reading of a file is kept per process in the shape of that cache and of `StepNode`'s documents, keyed on an observation of the file, a miss for a path dropping its other entries
- [ADR-084: One fresh builder per sealed source generation](../BUILD/ADR-084-one-fresh-builder-per-sealed-source-generation.md): a build, and each `develop` builder, is one process living one source generation, so a reading kept per process never outlives the file it read

## Context and Problem Statement

A reconstruction project authors the outer panels of a car body as seven
Blender masters. The framework could not read a Blender file, so the
project kept a hand script, run in Blender, that wrote twelve STLs beside
the masters (28 004 608 bytes against the masters' 902 140), and wrapped
each STL in an `StlNode`. A code-derived mesh sat in the source tree, 31
times its master's size, stale unless a person re-exported after every
edit, and churned by every re-export, Blender varying the last digits of
evaluated coordinates from one session to the next. A file derived from
the repository is not source and is not committed (the pilot's ruling of
20 November 2026). The pilot asked for a node that reads the master and
approved its interface on 19 December 2026: `blend_source`, `blend_object`
selecting by Blender name, omitted when exactly one mesh object renders,
viewport evaluation with world placement and Z up, millimetres through the
unit scale, `adjust` and `require_watertight` as `StlNode`'s, and `blender`
found on `PATH`. While the node was implemented, the project replaced its
seven masters with one master of 99 parts (67 937 453 bytes, 109 mesh
objects of which 99 render), which the first implementation, starting
Blender once per part, built in 347.7 s on every save of the master,
against 3.2 s for the project's own exporter.

## Considered Options

1. **A worker run by Blender that hands back raw arrays, and a node that
   places, converts and judges them** (chosen)
2. Blender's own STL operator called by the worker; rejected, because it
   differs by version (`export_mesh.stl`, an add-on, in 4.0;
   `wm.stl_export`, native, from 4.1) with different option names, and
   writes float32 triangle soup the node would re-weld
3. A worker writing a binary STL with numpy; rejected: Blender's Python
   carries numpy in the measured builds, but the worker would depend on it
   for nothing the `array` module cannot do, and the rules of geometry
   would live where the suite cannot test them without Blender
4. **One Blender run per file for every node over it, the reading kept
   per process** (chosen, after first being rejected at the seven
   masters' costs; below)
5. One run per artifact, nothing shared (first chosen; overturned by a
   master of 99 parts, below)
6. A run reading every mesh object of the file; rejected: on the master of
   99 parts it reads 71.0 MB instead of 22.6 MB, 0.64 s instead of 0.20 s,
   for two reference meshes no part names
7. A run reading exactly the objects the constructed nodes declared;
   rejected: it depends on every node over a file being constructed before
   the first is built, which a node made in a `render()` is not, and reads
   the same 99 objects there
8. The core grouping the stale leaves of one file before building them;
   rejected: a new member of the leaf contract and a core change for a
   program the core knows nothing of
9. A reading kept on disk in the build directory; rejected: files outside
   the artifact lifecycle, 22.6 MB more per master, to save one run of
   3.3 s when one wrapper is edited

## Decision Outcome

**The worker reports; the node decides.** `machinome/node/blender/worker.py`,
run only by Blender's Python and importing `bpy` and the standard library
alone, opens the file, takes the evaluated depsgraph, describes every
object of the scene, and reads the object the request names (when it is a
mesh of the scene) and every mesh object that renders, each written as raw
little-endian arrays (float32 coordinates in the object's frame, int32
triangle indices from `calc_loop_triangles`), with a JSON result: Blender's
version, the unit system and scale, whether Blender reported Python it did
not run, the inventory, a record per object read (whether Blender evaluated
it, its world matrix, its counts) and the objects other than the requested
one whose reading raised. The node applies the selection rule to the
inventory, takes its object's arrays, transforms the coordinates by the world matrix
in double precision, reverses each triangle's winding under a negative
determinant (as Blender's exporter flips normals), converts to millimetres,
and builds the trimesh mesh with trimesh's default processing. Measured
against the twelve committed STLs, the extraction gives the same vertex and
triangle counts, watertightness and bounds; seven are the STL triangle for
triangle in float32, five differ in the last bit of some coordinates (at
most 6.10e-5 mm), which is Blender's own run-to-run variation: in one
session the extraction and Blender 4.0's operator agree.

**Viewport evaluation.** A script's depsgraph is the viewport's, and so is
Blender 4.0's STL operator's (with the viewport subdivision lowered in
memory both gave the lowered mesh). The part is each modifier enabled for
the viewport at its viewport settings. A render-mode evaluation is not
reachable from a script's depsgraph and is not built.

**An object Blender does not evaluate is refused.** Disabled in the
viewport, in a collection that is, or in one excluded from the view layer,
`evaluated_get` returns the original object and `to_mesh()` its bare cage
with no error; `is_evaluated` is false in exactly those cases, and the node
refuses the object rather than write the cage.

**Millimetres through the unit scale, six significant digits.** One
Blender unit is `scale_length` metres whatever the unit system; Blender
stores the scale as float32 (0.001 as 0.0010000000474974513). The factor is
`float(f'{1000 * scale:.6g}')`, single precision's guaranteed decimal
digits, so 0.001 gives exactly 1 and a millimetre file's coordinates are
not multiplied; under unit system `NONE` the coordinates are millimetres as
they stand.

**Selection and its refusals.** `blend_object` is compared with the
object's Blender name exactly and found whether or not the object renders;
without it, the part is the scene's one mesh object whose own
`hide_render` is off. None, several, an unknown name and a non-mesh object
are refused with the scene's inventory (name, type, renders or not,
modifiers in stack order, world bounds in millimetres for a mesh). Every
refusal of a declaration or of a file's content is a `ValueError`, of the
program a `RuntimeError`; no exception class and no name on the node base
is added.

**Tracked sources and identity.** The `.blend` is the node's source file,
digested whole, and the declaring module's closure joins the tracked set
(ADR-055); `ExternalSourceIdentity` puts the wrapper's path in `uniq_id`
(ADR-155). Neither Blender's version nor the worker is in the currency, as
no external program's version is in any node's: a new Blender does not
rebuild a current part. Construction finds no program: `blender` is looked
up with `shutil.which` only when an artifact is produced.

**Running Blender.** `blender --background --threads 1 --factory-startup
--disable-autoexec --python-exit-code 1 --python worker.py -- request.json`
in a temporary directory, output captured, with a timeout of 300 s. With
Blender's default threads (16 on the measuring machine), three sessions of
each of three masters differed pairwise in up to 52 of 271 752 coordinates,
by up to 6.10e-5 mm; with `--threads 1` all nine pairs were bit-identical,
at 0.02 to 0.10 s more a run (1.08 to 1.38 s a run against 1.04 to 1.32 s).

**One run per file in a build: the reading kept per process.** A run reads
the file, and the node keeps what it read in a private module-level dict,
keyed on what `consumed_source(blend_source, label='Blender file read')`
yields (the resolved path, device, inode, size and both times, the build
phase's census inside a build), as `StepNode` keys its documents and
`machinome.brep_cache` its loaded shapes (ADR-164): a miss for a path drops
the path's other entries, so at most one reading per file lives and a file
saved since is read again. A node takes its file's reading or runs Blender
once (requesting its own `blend_object`) and keeps it; refuses the file
when Blender reports Python it did not run, every node over it in its own
name, with no further run; applies the selection rule; and, when it selects
an object the reading does not hold (a named object that does not render,
or one whose reading raised), runs Blender once more naming it and merges
that reading into the entry. Every other refusal is judged per node on its
own object, so an object Blender did not evaluate refuses its own part and
no other. A run that fails, writes no result or does not finish raises for
the node that started it, in the words above, and nothing of it is kept. A
build is one process living one source generation, and so is each
`develop` builder (ADR-084), so the dict never outlives the file it read;
it holds about 12 bytes per vertex and per triangle of the objects read.

It was first decided otherwise, for the seven masters: one run per
artifact, nothing shared, because seventeen sequential runs for the body's
seventeen artifacts took 17.4 s, paid only when stale, and one run per
file would have saved about 10 s cold and a memo about 5 s, neither worth
its mechanism then. The master of 99 parts overturned it: 347.7 s a build,
on every save, of which about 337 s was 99 runs of about 3.4 s. Measured on
that master, a run takes about 0.86 s to start Blender and about 2.2 s to
open and evaluate the file whatever is read; reading its 99 rendering
objects (627 366 vertices, 1 254 432 triangles, 22.6 MB raw) adds 0.2 s,
3.21 to 3.33 s a run against 3.04 to 3.13 s for one object. A part read
among the 98 others is byte for byte the part read alone, and the 99
artifacts written from one run are byte for byte those of 99 runs. With
one run shared, the 99 parts build cold in 11.75 s, once current in 2.44
s with no run, and with one part stale in 6.72 s with one run.

**The file's Python never runs, and Python Blender did not run refuses the
file.** `--disable-autoexec` keeps a text block registered to run on load
from running (its marker was not written). Measured on 4.0.2, a
subdivision level driven by `bpy.context.scene.frame_current * 2`, saved at
level 2 by an author whose session ran it, evaluates with scripts disabled
to level 0, the bare cube, with exit status 0 and only a printed error; the
same expression driving a scale gives a part of no width. Blender sets
`bpy.app.autoexec_fail` in both cases, with the message `Text
'on_load.py'` or `Driver 'bpy.context.scene.frame_current * 2'`; a driver
Blender evaluates without Python (`var * 2`) does not set it and is
applied. The worker reports the flag after the depsgraph is evaluated, and
the node refuses the file, quoting Blender's message, before judging the
selection and before anything is published.

### Consequences

- Good: a Blender master is a project's source and its mesh a build
  artifact; no exported mesh is committed, and a rebuild after an
  unrelated edit holds the same coordinates.
- Good: every rule of geometry, the selection rule and every refusal's
  wording are in the node and tested without Blender; the tests that need
  Blender skip where there is none.
- Good: a master of many parts costs one run of Blender a build, not one
  per part.
- Bad: a run reads every mesh object that renders, whether or not a part
  names it, and a process keeps that reading in memory until it ends; a
  part naming an object that does not render may need a second run.
- Bad: CI installs no Blender, so the tests that run Blender run only on a
  contributor's machine that has it.
- Bad: only Blender 4.0.2 is measured; another version, or another
  processor, may give other last bits, and a new Blender does not rebuild a
  current part.
- Neutral: a project moving from its own multi-threaded exports sees the
  last bits of some coordinates change once.
- Neutral: a linked library, an animation frame other than the file's, a
  shape key, a non-mesh object and colour from materials are not read;
  `machinome vet` does not judge `blend_source`.
