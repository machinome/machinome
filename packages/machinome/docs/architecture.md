# machinome Architecture

This is the synthesis document: the current architecture of machinome
in one place. It sits between two other records and is derived from
them:

- **[`openspec/specs/`](../openspec/specs/)** — the behavioral
  contracts: what the system observably does, requirement by
  requirement.
- **[`docs/adrs/`](adrs/README.md)** — the decision log: each ADR is a
  delta explaining *why* one piece is the way it is.

ADRs accumulate; this document integrates. When an OpenSpec change is
archived and it shifted the structure described here, updating this
document is part of landing the change — same rule as the specs.

## The big picture

**Source code for machines.** The tree, shared parameters, mechanical
relations, inputs and retained state describe a whole machine. CAD
backends supply its geometry; assembly, operation and tests share its
declared relationships.

Machinome 0.7 is the clean successor to solid-node 0.6 (ADR-130). The Python
distribution/import package and command are `machinome`; project manifests use
`[tool.machinome]`, runtime settings use `MACHINOME_*`, and the source
repository is `machinome/machinome`, where the framework is the directory
`packages/machinome/` (ADR-182). No `solid_node` import or
`solid` command alias is shipped. Former manifest/environment spellings are
recognized only to produce migration errors. New serialized documents use the
`machinome-export` family, while Machinome Viewer retains a reader for the
legacy `solid-node-export` family.

A machinome project is a **Python program that evaluates to a tree of
nodes**. Leaves generate solid geometry; internal nodes compose and
place it. From that single tree, the framework derives everything else:

```
                     your_project.py
                           │  load_node()                (BUILD)
                           ▼
                      node tree                          (NODE)
       render/simulate → validate → native materialize
                           │
           ┌───────────────┼──────────────────┐
           ▼               ▼                  ▼
     optional SCAD      STL/BREP         serialized ops
      presentation    (OCCT / JSCAD /   ($t expressions)
      → OpenSCAD       imported mesh /        │
      where selected   manifold3d)             ▼
           │                            viewer.json / manifest.json
           ▼                            → machinome-viewer
      dev loop, OpenSCAD snapshot,        (own process)
      export models                     evaluates $t per frame
```

Three architectural commitments shape almost every subsystem:

1. **Geometry follows the strongest backend path available**
   (ADR-004/044/045/046/047/102). Native preparation precedes optional SCAD
   presentation. Solid2 and raw `.scad` leaves render through OpenSCAD because
   it is their backend; mesh fusions compose current child meshes directly
   through the mesh engine. The OCCT backends — CadQuery and build123d — preserve
   B-rep geometry, and all-B-rep fusions compose and tessellate on the B-rep engine
   without OpenSCAD, whichever of the two produced each child. JSCAD produces
   its STL through its own `jscad` tool, and a flexible part through molejo's
   evaluators — mesh, STL and B-rep from one analytic spec.
   OpenSCAD is therefore conditional on
   the paths that invoke it, not a universal framework prerequisite. The same
   rule governs the mesh engine (ADR-052/102/176/180), the provider
   `machinome.engine.mesh` over `manifold3d`, installed by the `mesh` extra
   and resolved through its seam in the engine package, `machinome.engine`:
   it decides mesh fusion and mesh comparison geometry, and is also required
   by `assertAssemblySupported`, whose statics phase is on meshes for every
   body, and by `machinome test` on the mesh engine, which refuses at its
   start without it.
   Both tools are resolved once per process at
   the point of use and report by name when absent.
2. **The build artifact is the currency, mtime is its clock**
   (ADR-006/026/033/050/081). STLs are cached per parameter-hashed identity
   and validated by mtime *equality* against the max source mtime, in integer
   nanoseconds — never as a float, which cannot survive the `os.utime`
   round trip off a filesystem coarser than a nanosecond (ADR-050). That
   equality is guarded by a recorded metadata fingerprint of every tracked
   contributor, so a future-dated source cannot hide an edit to an older one
   (ADR-081). Base-mesh and mesh-solid caches key the path together with its
   strong observable identity — device, inode, size, integer-nanosecond mtime
   and ctime — so a same-size restored-mtime replacement cannot serve old
   mesh geometry (ADR-085). Artifact freshness remains the one invalidation
   concept the whole system shares. The source set behind
   that clock is a node's own file plus the project-local modules it
   imports, transitively (ADR-033), so a contributing module edit
   invalidates the nodes that read it — and only those. Beneath the
   clock, content decides: when the stamp or source fingerprint moved, a
   digest of what the node names — across the whole of its tracked
   closure, not only its own file — is what says whether the artifact is
   still the one those sources produce (ADR-071/182).
3. **One kinematic truth, recomputed absolutely, consumed everywhere**
   (ADR-023/027/028). A node's placement is its operation list. Every
   consumer — SCAD output, world-space meshes for assertions, the two
   browser renderers — folds that same list, own-ops-first then
   ancestors, later operations outermost. Nothing tracks incremental
   mutations; every consumer recomputes pose from declared state, which
   is what makes re-renders idempotent and caching safe.

## Subsystems

### Node model (NODE · spec `node-model`)

`AbstractBaseNode` roots a composite tree (ADR-001): `InternalNode`
subclasses return child lists from `render()`, `LeafNode` subclasses
return one geometry object, and validation enforces the split on every
assembly. Users implement `render()`; the framework owns the
non-overridable lifecycle. `_prepare()` renders/simulates, validates, links the
tree and materializes native artifacts; `assemble()` is the separately
memoized compatibility consumer that composes the node's presentation
*description* (`machinome/node/presentation.py`: artifact imports, colours,
rotations, translations, unions and the geometry a leaf authored), imports
optimized STL and applies operations (ADR-002/102/172); `present(rendered)`
is a node's presentation of one render and `presentation()` its own, its
artifact imports resolving from its own build directory. It writes no
presentation file and needs no modelling technology: the core describes its
presentation and an installed node package writes it, only where a path reads
it — the OpenSCAD node family's writer (`machinome.node.openscad.writer`) for a
family leaf's own `.scad` and for the root `.scad` the OpenSCAD snapshot
renderer draws (ADR-173, ADR-177). Geometry-only consumers stop after native
preparation.

A node is authored in one of two forms, freely mixed in one tree. The
**constructor form** builds children in `__init__` and forwards
parameters to `super().__init__()`. The **declarative form** states
them in the class body: typed parameters (`Length`, `Angle`, `Count`,
`Ratio`, `Flag`, `Scalar`), derived parameters as bare formulas over
them, children as calls, ports, and **joints** — where the node itself
may move (ADR-088) — because every node class carries
`NodeMeta`, a call inside a node class body yields a `ChildDeclaration`
rather than an instance, recognized by the body's marked namespace on
the stack (ADR-061). Each parent instance realizes its own children
last in `__init__`, in declaration order, into its instance dict under
the declaring attribute, so naming, qualification and the serialized
document see the tree they always saw; a literal list declares
enumerated children and `repeat(count)` count-many identical ones,
named `<attr>-<index>` without renumbering. Tokens, a `Flag` among them, pass to children by
reference and resolve top-down from the root's values, so
`Engine(bore=32.0)` moves the whole machine and `--set bore=32.0` on any
node-loading command does the same from the shell. A parameter is a
data descriptor: the token on the class, a plain `float`, `int` or
`bool` on the instance, assignment refused, base attributes protected
from shadowing; a declaration without a default fails at
instantiation, never at class definition, when neither the parent nor
the caller supplies it. A guard over several parameters at once is the
node's `check()`, called once its parameters are resolved and before any
child is realized; an exception refuses the instance (ADR-065). A formula's dimension is a mapping from axis to
exponent — products add, quotients subtract, sums require equality,
`Angle` its own axis, `Count` and `Ratio` dimensionless — checked on
`import`, with `machinome.math`'s emitted primitives carrying their own
rules and its compositions inheriting theirs, and a project free to
subclass `Quantity` with new exponents (ADR-062). By the time any `render()` runs every parameter is a plain
value; backends, `uniq_id` and the serializer never see a token. Reading
a parameter off a sibling declaration is refused: shared values are
declared on the ancestor and passed down. A keyword argument to a child
declaration whose VALUE is a port or joint declared on the same class is
a **wiring**, not a parameter (ADR-088): it never reaches
`resolve_parameters`, the child's construction or its identity, it is
validated against both ends at class definition, and the framework
rebinds the child's end from the parent's after every `simulate()` of
the parent. Every other keyword keeps the meaning it has, including the
`TypeError` an unknown one raises.

A fourth kind of declaration says what a part CARRIES rather than what
it is made of: a **marking** (ADR-120), `digits = Marking(Svg(path),
Wrapped(...) | Flat(...), color='#RRGGBB')` in the class body of a rigid
node. `NodeMeta.__new__` recognizes it duck-typed on `marking_kind`,
exactly as it recognizes a control by `control_kind`, and refuses it at
class creation on a non-rigid node, on a name that clashes with a
parameter, a child, a port or a joint coordinate, on a name a node
attribute already carries (`color` among them), and when it is
malformed. Collection walks `reversed(cls.__mro__)` as `declared_children`
does, so a marking is inherited — including from a PLAIN MIXIN that is
not a node, which is how a family of fitted parts is usually spelled;
the artwork path resolves against the module that DECLARED it, captured
in `__set_name__`, and a subclass assigning `None` drops it. A marking is
deliberately neither a `Declaration` nor a descriptor: it never reaches
`identity_values` or `_build_uniq_id`, so it cannot key an artifact, and
automatic child naming, which scans the instance dict, can never mistake
it for a child. It contributes no solid, no child and no printed piece —
volume, bounds, STL and BREP bytes, piece id and every interference and
connectivity verdict are what they are without it — and it lives in the
part's own adjusted frame, so the part's placement carries it and
nothing about time or a joint is involved.

A fifth kind says WHERE on a node another node attaches: a **frame**
(ADR-147), `hinge = Frame(at=(0, 0, 81.5), z=(0, 1, 0), x=(1, 0, 0))`, an
origin and a right-handed triad in the declarer's OWN rest frame, the
frame a class-declared joint is read in (ADR-097). It follows the
marking's mould — duck-typed on `frame_kind` in `NodeMeta.__new__`,
collected off the MRO by `declared_frames` (a plain mixin contributes,
`None` drops one), refused on a name clashing with a parameter, a child,
a joint, a port, a marking or a mate or shadowing a node attribute,
neither a `Declaration` nor a descriptor and so never identity — with
one departure: it is allowed on ANY node kind, an assembly included,
because an assembly's frames are its connectors to the one above it.
Its arguments follow the joint argument rule (`resolved_vector`, shared
with `Joint`) and resolve to numbers per instance in the constructor,
right after `resolve_declared_joints`, cached as `_frame_arguments` —
read publicly on the instance by `resolved_frames`, which returns those
very objects in a fresh mapping and refuses a class, a non-node and a
read before resolution, never off the class (`declared_frames` gives the
declarations); `z` is normalized, `x` squared up against it. Supplying both
directions explicitly retains normalized/projected/cross-product precision
without component snap, including an explicit default z. A private wrapped
initializer records z presence while preserving the public literal signature
and handling subclass super-initialization. With z omitted or x omitted/None,
each direction snaps as a whole (`joints._snapped_direction`, shared with the
joint's axis): exactly a principal axis, in integers, when every component is
within `1e-9` of `0`, `1` or `-1`, otherwise only components within `1e-9` of
`0` become `0`, so every resolved direction is unit to `1e-12`. Readout and
mate composition use the same cached basis; the final mate snap is unchanged.
An omitted
`x` is derived only for a principal `z` (the next principal axis, where
`Wrapped`'s zero lands) and refused for any other. A frame builds nothing; it is the end
of a **mate** (Kinematics, below).

A **layer** says which group of a machine a node belongs to
(`declare-a-parts-layers`, ADR-201): `Layer(key, *, label)` from `machinome.layers`,
a module that imports nothing, defined once by a project and declared in a
node class body as `layers = ELECTRICAL` or a non-empty tuple. `layers` is
a reserved class-body name checked by form where the class is written, like
`controls`; it is neither a `Declaration` nor a descriptor, so it
never reaches `identity_values` and keys no artifact. `NodeMeta.__new__`
collects the DECLARED layers off `reversed(cls.__mro__)`, a plain mixin
included, each once, base before subclass, and keeps them on the class as
`_declared_layers` (`()` on the node base): a subclass's declaration adds
to its bases' and nothing removes a layer. The serializer reads the class,
never the instance, and refuses an instance whose own `__dict__` holds
`layers`. Membership is inherited down the PUBLISHED tree by the consumer,
which unions the keys along the path from the root as it inherits `color`;
a part fused into a rigid node and a child omitted from its parent's render
are not published and contribute nothing.

A part's **material and surface** are objects found by their type
(`make-a-part-of-a-material`, ADR-210): `Material`, `SurfaceMaterial` and
`Color(hex)`, a `SurfaceMaterial`, are frozen value objects of
`machinome/material.py`, their four look fields Blender's Principled BSDF
inputs (`base_color`, `metallic`, `roughness`, `transmission_weight`), each
checked where it is made; `machinome.production.material` keeps the old
address through a module `__getattr__` that warns once per reading line.
`NodeMeta.__new__` walks `cls.__mro__` as `_collect_app` does, each
attribute counted at its first holder, and keeps the one `Material` and the
one `SurfaceMaterial` it finds, under any name, as `_declared_material` and
`_declared_surface` (`None` on the node base); `color` holding a
`SurfaceMaterial` is the surface. It imports `machinome.material` lazily, so
a model that uses none pays nothing. Two of a kind, a `Material` under
`color` and a colour beside a surface declared under another name are
refused there, the STEP node's own file colour excepted; the node base's
`__setattr__` checks an instance's `color`, and publication refuses a
material held on an instance. They are not `Declaration`s: no material
reaches `identity_values` or an artifact key. One private function of the
module, `_look`, computes a node's own look — the surface over the
material, what passes through the product of the two transmissions, the
colours mixed in linear light by what each shows, the finish the
surface's — and both readers of a node's colour call it: the serializer and
`_colorize`, which writes OpenSCAD's colour and an alpha of
`1 − 0.9 × transmission`. A look is inherited whole down the published tree
by the consumer, as a colour is. A colour string under `color` means
`Color(string)` and warns once per place written (class statement,
assigning line, `when` call, getter), remembered in module sets so no
filter repeats it; a malformed one is refused where written. `when` chooses
between two surfaces through the private table `machinome.material`
registers into, and refuses a symbolic choice of two `Material`s. A
`SurfaceMaterial` also carries Blender 4.0's coat and sheen inputs,
`coat_weight`, `coat_roughness`, `sheen_weight`, `sheen_roughness` and
`sheen_tint` (`read-a-blend-parts-surface`, ADR-211), which a `Material`
does not take; the look keeps them as five more fields of the private
`_Look`, taken from the surface whenever there is one and left at their
defaults for a material alone. A look with a coat or a sheen is never a
plain colour, and OpenSCAD's `_colorize` writes neither: a choice between
two looks asks whether each side's finish alone is a plain colour's.

The public surface is split by concern above the node package, so an
import line says what each name is for: build parameters come from
`machinome/parameters.py`, node classes from `machinome/node/`, ports
and the declared time base from `machinome/motion/ports.py`, runtime
inputs from `machinome/simulation/`, the test case from
`machinome/test.py` (ADR-062, amended). One module answers one question,
and a name is imported from the module that answers it (ADR-087) — the
rule the parameter split establishes and the motion package (below) is
built on. The parameter module holds the
declaration descriptor every other declaration follows, the exponent
algebra, the kinds and the parameter enumerator, and imports nothing at
all — not the framework, not a third party — because it is on the
import path of every node module in every project.
`machinome/node/declarative.py` keeps the structural half, the child
declarations and `NodeMeta`, and imports the parameter module; the node
package exports no parameter kind, and `machinome/math.py` reaches the
formula algebra sideways rather than down into the node package.

Automatic child names come from one parent-attribute snapshot per traversal.
Public direct attributes win in insertion order, then the first public
list/tuple membership supplies `<attr>-<index>`; private attributes and the
framework's linked `children` list never name. Every returned sibling is
linked from that common snapshot before recursion, so lookup is constant-time
per child and user code in an earlier child cannot rename a later sibling
mid-traversal. Reassignment, replacement and even same-length list reordering
are visible when the next traversal takes its new snapshot. An explicit
`name=` still wins and every link refreshes the parent.

On a declarative internal node `render()` places at rest and selects
and may return nothing, in which case the framework's render wrapper —
the same `__init_subclass__` hook that installs the lifecycle —
substitutes the realized declared children in declaration order minus
those `omit()` marked; a returned list keeps its contract untouched,
and a class with nothing to position needs no `render()` at all
(ADR-064). Declaration is independent of realized count: a zero repeat or
omission of every child substitutes `[]`, which an assembly carries through
its ordinary lifecycle and serializes explicitly as `children: []`
(ADR-082). An omitted child is not linked, built, exported, fused or
serialized. Structure varies with parameters, never with time: `omit()`
raises in `simulate()`, and on the legacy path the wrapper records the
omitted set of an instance's first render and raises on a later render
whose set differs. A read of an internal node's `children` inside a
`render()` or `simulate()` phase, before `present()` or `materialize()`
has assigned it, raises `StructureError` naming the declared attributes
to address instead. The reference's rename of `render()` is dropped
(ADR-066): *render* also means *to make*.

Two concrete internal nodes encode the **rigid/non-rigid** axis
(ADR-003): `FusionNode` (rigid union, no `time`) and `AssemblyNode`
(non-rigid, animatable). Rigidity is static and determined by node type;
a fusion rejects any non-rigid child during validation, enforcing "fuse
solids, then assemble them" (ADR-039). An empty assembly is valid grouping
and produces no STL of its own; an empty fusion is rejected before artifact
generation because a rigid fusion must denote at least one solid (ADR-082).
Only rigid nodes produce STLs, which
is why cached geometry must be time-invariant. A topmost rigid node is the
first rigid node on a branch below an assembly, or a rigid root itself; its
STL is the complete printed solid for that branch.

The axis has **three** cases, not two, because *leaf* and *rigid* are not
the same word (ADR-057). Beside the rigid leaves and the non-rigid
assembly stands one **non-rigid leaf** kind, `FlexibleNode`: a part whose
shape follows machine state. It composes with the rules above rather than
relaxing them — a fusion rejects it as it rejects any non-rigid child, it
enters no cached-artifact set so the time-invariance precondition is
untouched, it is never a topmost rigid node and contributes no printed
piece, and `time` raises on it as on any leaf.

Leaf adapters (ADR-004) wrap the backends: `Solid2Node`,
`CadQueryNode` and `Build123dNode` (both export to STL and re-import),
`OpenScadNode` (`scad_source` + module call), `JScadNode` (shells out to the
`jscad` CLI), `StlNode` (`stl_source`, a mesh materialized with
no backend at all), `StepNode` (`step_source` + `part`, a STEP
document's own kernel writing its artifacts), and `BlenderNode`
(`blend_source` + `blend_object`, one mesh object of a committed `.blend`
evaluated by Blender itself, an external program found as `blender` on
`PATH` and run in the background only when the artifact is stale, its
arrays placed, converted to millimetres and published by the node as a
mesh, under `StlNode`'s watertight gate and `adjust` hook, ADR-207; the
same run reads the object's material, and the part shows it as its own
`color`, the STEP node's route, unless Python written on the part takes its
place, ADR-211: what was read is kept beside the STL as
`<basepath>.surface.json`, published just before it in `materialize`,
declared in `kept_artifacts()` and read whenever it is there, and the node
type's `source_recipe` names the mesh and the surface, so a part built
before it is prepared once more; the package reaches no private member of
the core and converts colours by its own sRGB function). A figure, a person
beside the machine, is an assembly whose `BlenderNode` parts bend by the
bones of one armature of their file (ADR-212): `machinome/node/figure.py`
holds what the core recognises by type, `Figure(AssemblyNode)` and
`FigureBone`, and the Blender package derives `FigureNode` and `Bone` from
them. A figure's part is not rigid, that instance alone, from the figure's
construction, so it is no piece and no check over the machine's solids meets
it; its geometry is one `.skin` file
for each object of the `.blend`, the mesh at rest with its bones, weights and
normals, read in the same run of Blender and current by the `.blend` alone;
a bone is turned in the figure's own `simulate()` by the operation that turns
a part, and Python and the viewer bend the vertices by the same rule from
that file and the document's `bones`. Every node exposes a derived
read-only `brep` flag (ADR-044, named by ADR-180): the OCCT adapters have
B-rep geometry, the other leaf adapters are mesh leaves, and an internal
node is a B-rep only when every child is. B-rep geometry does not require
one backend — every B-rep adapter converts its render result to the B-rep
engine's one currency at the adapter boundary, a rewrap of the kernel object
the result already holds, so every B-rep node returns a single type and a
fusion may mix CadQuery and build123d children (ADR-047). That type is the
engine's decision, and the OCCT engine's is the kernel's own
`OCP.TopoDS.TopoDS_Shape` (ADR-160): `shape()` returns it, and a consumer
that wants CadQuery's methods wraps it, `cadquery.Shape.cast(node.shape())`.
`BrepLeafNode.shape_from_rendered` admits whatever the engine admits — its
currency, or an object carrying it as `.wrapped` — so a leaf rendering the
kernel's own shape needs no override; `CadQueryNode` and `StepNode` add a
`Workplane`'s values, `Build123dNode` a builder's finished part. Because that
conversion makes everything after it backend-neutral, the contract itself —
`brep`, `shape()`, native materialization and `present()` presentation —
lives once on `BrepLeafNode`, the declared
base every B-rep adapter extends; each supplies only its `namespace` and any
validation its own API needs. Adapters remain distinct types regardless of the
bases they share. Because build123d
groups solids, sketches and curves under one namespace, `Build123dNode`
additionally rejects a render result that is not a solid, and accepts a
`BuildPart` builder by taking its finished `.part`.

Each leaf type is one module, or one package, directly under
`machinome.node`, named for its technology (ADR-169): `machinome.node.cadquery`,
`.build123d` (both build123d node types and the `Svg` artwork reducer), `.step`
(`StepNode`, `StepAssembly`), `.molejo`, `.solid2`, `.openscad` (a package,
below), `.jscad` and `.stl`. The **table of supported node types**,
`machinome/node/supported.py` (ADR-179), is the one place the core names them:
`NODE_TYPES` maps each node type to the class names its module defines, the
renderers it contributes to `machinome snapshot` (a
provisional column: the viewer cycle replaces it with a seam
`machinome.viewer`) and the CLI commands that need its module; a node type's
address and extra are its name, `machinome.node.<key>` and
`machinome[<key>]`. `load(key)` imports a node type's module, refusing one
that cannot be found as an absent extra; `renderer(name)` and
`needed_by(command)` read the other two columns. The node root, the CLI, the
snapshot and `import-step` commands and `machinome new` read it, and
importing it imports no node type.

**The node root exports nothing** (ADR-181). Every class, function and
declaration of the node package has one address, the module that defines
it — `from machinome.node.assembly import AssemblyNode`,
`from machinome.node.step import StepNode` — so that cutting a node package
moves a module and never a second spelling. `machinome/node/__init__.py`
is the package's path (extended with portions, below), its refusals and its
submodules: `__all__` is empty, its namespace binds no public name but
submodules, and importing it imports neither `base` nor any node type's
module. The twenty-one names it resolved until `root-cleanup` are refused
with an `ImportError` naming the module and the line to write, from two
sources: the node types' class names read from `NODE_TYPES` when a name is
asked for (so the root spells none of them, and a new row's classes are
refused with no edit there), and `_DEFINED_IN`, the closed record of the
core's own twelve. The lookup is of the requested name in a mapping and
decides only the words of the error, which is not class-name recognition
(ADR-166). `_MOVED` still refuses the port and time-base names, and the
former `machinome.node.adapters` package is dissolved: its `__init__.py`
raises an `ImportError` naming the rule, so every spelling beneath it fails
at its import line. A submodule is still reached through the package
(`machinome.node.step`, `from machinome.node import supported`), imported
on first read by `__getattr__`. The source `machinome new` and
`machinome import-step` write imports from the modules too; `import-step`
composes each line from the class's own `__module__` and `__name__`. The CAD kernels are extras, not required dependencies
(ADR-167): each is installed by the extra named by the last component of
the address of the module that needs it — `machinome[cadquery]`,
`[build123d]`, `[step]`, `[molejo]`, `[brep]` and `[mesh]` for the engines'
modules `machinome.engine.brep` and `machinome.engine.mesh`,
`[openscad]`, `[solid2]`, `[jscad]` and `[stl]` for the node types that
need no B-rep engine (the distributions `machinome-node-openscad`, with
SolidPython, `machinome-node-solid2`, which requires it, and
`machinome-node-jscad` and `machinome-node-stl`, which install no kernel),
`[freecad]` for the FreeCAD node package (the distribution
`machinome-node-freecad`, over the B-rep engine; FreeCAD itself is a
program no extra installs, found through `MACHINOME_FREECAD_ROOT`),
`[blender]` for the Blender node package (the distribution
`machinome-node-blender`, which installs no kernel; Blender itself is a
program no extra installs, found as `blender` on `PATH`),
`[mechanics]` for the mechanics helpers (the distribution
`machinome-mechanics`, at its own version), `[skills]` for the machinome
skills (the distribution `machinome-skills`), `[movie]` for the films (the
distribution `machinome-movie`), and `[all]` — every OCCT kernel
extra including `brep`, so the OCCT range is stated once. Each of those
modules calls `machinome.extras.require_extra`
before it imports a kernel; the check asks `find_spec` and imports nothing,
and an absent kernel raises one `ExtraUnavailable`, a `ModuleNotFoundError`
whose `name` is the missing kernel and which carries the extra. It reaches a
caller unchanged at three doors: the module's own import, however spelled —
through the package too, `from machinome.node import step`, whose `_load`
re-raises it without its broken-install splice, since an absent extra is not
a broken install; the table's `load(key)`, which reads it as an absent node
type; and the CLI command that needs the module. The root's refusal of a
class name imports no node type, so it is not a door. A node type of the table whose distribution is not installed is refused at those same doors by the node root's last finder, with the table's refusal naming its extra (ADR-184). A kernel that is found and fails to import reports its own error.
`machinome` and `machinome.node` extend their `__path__` with
`pkgutil.extend_path`, admitting only portions that ship no `__init__.py` of
their own: a node package cut later resolves at the same address, and a
second copy of the core on `sys.path` — an editable checkout behind a
development bench — is never merged into the package.

The four leaf bases — `LeafNode` (`machinome.node.leaf`), `BrepLeafNode`
(`machinome.node.brep_leaf`), `SheetLeafNode` (`machinome.node.sheet_leaf`)
and `FlexibleNode` (`machinome.node.flexible`) — are declared extension
points, the `leaf-contract` capability (ADR-163): a node type written
outside the core, as each node package will be, subclasses one of them at
that one path and uses only the members it declares, and no core leaf
reaches a private either. What a leaf provides is its render, its
conversion hook if it has B-rep geometry (`shape_from_rendered`, a rewrap only), the
public backend hooks of the sheet and flexible bases, and its source
identity: `get_source_file()`, additions to `files`, and `source_recipe`, a
string stating what decides its artifacts beyond its tracked files, which
the core folds into the digest and fingerprint of every artifact the node
publishes (`None` changes nothing). A leaf writes an artifact of its own
only through `publish_artifact(path, write)`, the core's one sequence of
temporary file, stamp, source record and atomic rename, skipped when the
artifact is current; an external-file leaf mixes in
`ExternalSourceIdentity` (`machinome.node.sources`, ADR-155). What the core
guarantees in return — artifact naming, currency, the tree, assembly,
fusion, export, the document, the test framework, and a `shape()` never
served from a replaced `.brep` — needs no cooperation from the subclass:
none evicts a core cache. The contract is versioned:
`machinome.node.leaf.CONTRACT` is the version the core speaks, and a class
declaring `leaf_contract` in its own body is refused at class creation when
the numbers differ (ADR-165), ADR-162's check moved to the moment an
imported package's class meets the core; a class declaring nothing is not
checked. Version 3 (ADR-180: the member `brep`, the base `BrepLeafNode`) is
the current one.

A leaf declares its kind as **one set** on the leaf base, which the core reads
directly and never probes for with `getattr` and a default or `hasattr`
(ADR-178, ADR-180): `rigid`, `flexible`, `brep`, `optimize`, `present(rendered)`,
`presentation()`, `kept_artifacts()` (the artifacts beyond its STL, BREP and
markings a build keeps for it, none by default), `generate_stl()`, its
artifact paths, `base_mesh()` and `declared_markings()`, each with its default
on the node base. `LeafNode.present` imports the leaf's own STL, materialized
first when stale; a rigid leaf whose STL is still not current after its
materialization is refused by `generate_stl`, naming it
(`ArtifactNotProduced`), before any process starts, and a leaf whose tool runs
in a subprocess starts it there and raises `StlRenderStart`. The suite's node
doubles derive the set's defaults from `tests/stand_in.py`.

The **OpenSCAD node family** is the package `machinome.node.openscad`
(ADR-177): its `__init__` defines `OpenScadNode`, its `leaf` module
`ScadLeafNode`, the family's leaf base (`fn`, `scad_file`, `scad_code`,
`generate_scad()`, a `materialize` writing its own `.scad`, which it keeps,
and the STL runner launching OpenSCAD), its `writer` module the SCAD text of a
presentation through SolidPython, byte for byte the text the framework always
wrote (`scad_text`, `scad_code(node)`, `generate_scad(node)`), and its
`binary` module the OpenSCAD executable's contract. `Solid2Node` is
`machinome.node.solid2` over it, which registers `adopt`, the reading of a
SolidPython value as an expression, with the expression graph when it is
imported. SolidPython is the family's kernel, the `openscad` extra; the
package and the `solid2` module refuse its absence at import, naming
`machinome[openscad]` or `machinome[solid2]`. The package holds no viewer:
the OpenSCAD viewer, which draws a still with the package's writer and
binary, is `machinome.viewer.openscad` of the distribution
`machinome-viewer-openscad`, a provider of the seam of viewers (ADR-194);
until that change it was the package's module `renderer`, named by a
provisional renderer column of the table of supported node types (ADR-179),
which the change removed. The package is the
distribution `machinome-node-openscad`, and `Solid2Node` the distribution
`machinome-node-solid2`. Nothing outside those two distributions, the
OpenSCAD viewer's, the table and the seam of viewers names the technology:
a token scan of the framework's `machinome/` and
every extension package's in the suite (`tests/test_core_names_no_scad.py`)
is the gate.

One leaf kind has no modelling backend at all. `StlNode` is a part that
arrives as an STL mesh: it declares `stl_source` beside its wrapper
module, resolves and tracks it like `JScadNode` does its `.js`, and
materializes its own artifact through its native producer — selected body,
`adjust` correction, binary export, stamped with the source mtime, so no
external tool runs for the leaf at all (ADR-054). Three rules make the import
honest rather than credulous. A mesh that is not watertight is refused at
materialization, naming the file and the defect and writing nothing, unless
the node declares `require_watertight = False`; nothing is ever auto-repaired.
A multi-body file is a pack of parts, one of which the node selects by `body`,
a 0-based index into the components ordered by centroid (x, then y, then z),
with the failure of an unselected pack carrying the full inventory. And
normalization is code — an `adjust(self, mesh)` hook over the trimesh — not
constructor knobs. Because the wrapper module carries `body` and `adjust`, it
joins the node's tracked source set (ADR-055) — a rule `StepNode` below
also needs and for the same reason.
`StlNode` is a mesh leaf: `brep` is false, mesh-only is settled doctrine for
imported meshes, and a fusion containing one is a mesh fusion and composes child
meshes through the mesh engine (ADR-102, ADR-176).

A second external-file leaf reads the *other* file every vendor
publishes, and it has B-rep geometry rather than a mesh. `StepNode` declares
`step_source` beside its wrapper module exactly as `StlNode` declares
`stl_source`, and derives `BrepLeafNode` directly rather than writing
its own `present()`: a STEP product is a boundary representation the
moment it is read, so `shape()`, the `.brep`, B-rep fusion and declared
tessellation precision (ADR-077) all come from that base whole, and no
external tool of any kind produces its artifacts. `part` selects one
product out of the document by name — the candidates being every
top-level XCAF label except a root that is itself an assembly, so a
bare single-part file and the commoner file wrapping one part in an
assembly root both select themselves, while a multi-component root is
never handed to a node by omission. A name is not always unique — a
document may carry several distinct products under one name — so a
subclass may also declare `part_index`, the 1-based position of the
product meant among the products of that name, in document order,
relative to the name so it can never contradict it (ADR-115). A wrong
or missing selection fails with the document's own inventory — name,
kind, occurrence count, solid count, bounding box, volume, one line per
product, a shared name additionally carrying its index — the failure
again the discovery tool. The selected shape is always the product's own
frame, never an occurrence's placed copy; `adjust(self, shape)`
corrects it, and a shape holding no solid after `adjust` fails
admission naming what it does hold, with the explicit
`solids_from_faces(shape, tolerance)` helper the only sanctioned way to
turn a face-only vendor part into one. A subclass that declares no
`color` takes it from the document's own surface colour (converted from
XCAF's linear RGB to the framework's sRGB `#RRGGBB`) through a property
resolved lazily, so a build whose artifacts are current never opens the
file for it. The XCAF document itself is read and transferred at most once per
strong source observation per process. The read is bracketed and registered
with the active source generation, so replacement during transfer cannot enter
the cache or leave constructor geometry tied to another epoch. The cache uses
the source census's path/device/inode/size/mtime/ctime identity because the
read is expensive (11.79 s
measured on a 35 MB vendor assembly) and a project may hold many leaves
over one file (ADR-078).

The other half of a STEP document — where each product sits — is a
reader, not a node: `StepAssembly(path)`, in the same module, `machinome.node.step`,
walks every occurrence through nested sub-assemblies over the identical
cached document, reporting each one's placement matrix, its world
matrix composed outward through its parents, and, for a proper rigid
placement, the exact `(angle, axis)`/translation pair that reproduces
it through the framework's own `rotate` then `translate` — decomposed
through OCCT's own quaternion (`gp_Trsf.GetRotation()`,
`GetVectorAndAngle`) rather than the trace and an `acos`, which is not
accurate enough at a 180° turn. A placement that is not proper — a
mirror or a scale, neither of which `rotate`/`translate` can state — is
reported with its determinant and scale factor and left undecomposed;
the rest of the document is unaffected. Because a name does not
identify a product, each reported product also carries its own document
identity and the `part_index` selector relative to its name, and each
reported occurrence carries the identity of the product it places and
of the product it is placed in, alongside their names — so two
same-named products, or two same-named sub-assemblies, are always told
apart (ADR-115). The CLI command `machinome import-step` turns this reader
into project-owned source in one shot: `parts.py` (one `StepNode`
subclass per part PRODUCT) and `assembly.py` (one `AssemblyNode` per
assembly PRODUCT, its children placed at the document's own
transforms, machine at rest — no driver, no `simulate()`) — keyed on
each product's identity end to end, so two products sharing one name
each get their own generated class, and a generated class whose name is
shared also declares the `part_index` that selects it — never
overwriting existing source and never touching `pyproject.toml`
(ADR-079, amended by ADR-115).

One leaf kind names a *manufacturing method* rather than a backend.
`SheetLeafNode` — a declared base, `Build123dSheetNode` its v1 adapter — is a
part cut from sheet stock, authored as a 2D `profile()` plus a declared
`thickness`. The base owns `render()`, which validates the profile and
extrudes it from the XY plane along +Z, so the solid in the tree and the file
a cutter consumes derive from one authored thing and cannot drift apart;
`profile()` is a part's only extension point (ADR-053), and a sheet backend
supplies the four public hooks `profile_faces`, `lies_on_xy_plane`,
`extrude` and `write_dxf(face, path)`, the base publishing the DXF. The profile contract is
the base's: exactly one planar face, one outer boundary with holes strictly
inside, on the XY plane, rejected naming the node and the offending type
before anything is written. `thickness` is required and positive at
construction, and as a constructor argument it keys artifacts like any other
parameter. The extrusion is an ordinary backend solid, so a sheet part is an
B-rep leaf in every respect above — the B-rep path needed no change, and a
fusion may mix a sheet part with any other B-rep child.

A part *folded* from sheet stock goes the other way round
(`Build123dBentSheetNode`, ADR-204, experimental): no core base, a
`BrepLeafNode` whose author writes `render()` returning build123d's
`BuildSheet` builder or the folded `Shell`, with one `SheetMetalParameters`
declared on the class and found by its type in the second case. Validation
develops the render once — thickened into the solid, unfolded into the flat,
by build123d — so every refusal comes before any artifact; the conversion
hook rewraps the derived solid, and `materialize` publishes the flat, one
layered DXF, beside the `.brep` and `.stl`. The flat is the node's one kept
artifact, and a B-rep leaf's kept artifacts are in its currency, both where
it is prepared and in the build's "already current" check, so a lost flat
alone comes back. It needs build123d 0.14 on OCP 8.0, which the framework
does not declare; elsewhere a subclass is refused when it is defined.
A part *bent from round tube* (`Build123dBentTubeNode`, ADR-206,
experimental) is the same shape of node on the declared kernel, where
build123d has no tube operation to call: a `BrepLeafNode` with no core base
and no `namespace`, whose author's `render()` returns a `RoundTube`, the
centreline drawn as lines and tangent arcs with the stock's outside diameter
and wall. Validation develops it once — the annular section swept along the
centreline by build123d's `sweep`, then the class's optional `adjust()`,
read on this leaf only, trimming and drilling it into one solid — and reads
the bend table off the centreline's own lines and arcs, never off what
`adjust()` returns; the conversion hook rewraps the derived solid, and
`materialize` publishes the bend file, plain text, as the node's one kept
artifact, in its currency by ADR-204's rule. It builds the same on OCP 8.0,
so one project holds bent sheets and bent tubes.

One leaf kind carries no solid at all. `FlexibleNode` — a declared base,
`MolejoNode` its v1 adapter, which implements its five public backend hooks
— is a part whose *geometry*, not merely whose
placement, is a function of machine state: a valve spring, a belt, a loom
(ADR-057). Its per-instant parameters arrive **through declared ports**,
connected by the parent assembly's `connect()` — ADR-056's guardrail
extended from *pose is a pure function of the driver snapshot* to *shape
is*. Constructor arguments stay structural, because every one of them
enters `uniq_id` (ADR-026) and a value that follows a cam would otherwise
mint an artifact identity per frame; `uniq_id` therefore stays structural
and two instances of one flexible class share it. The port name is the
parameter name, and the two name sets are checked in both directions
immediately after `render()`, an unbound port failing loudly rather than
defaulting. `MolejoNode.render()` returns a molejo `Shape`, validated by
the ordinary `namespace` mechanism: the render contract is the backend's
object, as for every other adapter. It has B-rep geometry by type, `shape()`
evaluating the bound instant through molejo's B-rep evaluator and
returning molejo's own `TopoDS_Solid`, already the B-rep engine's currency
(ADR-160), with the backend's declared
approximation surfaced as `shape_tolerance` (`1e-6` for a helix or spline
sweep, `0.0` where every surface is analytic) rather than hidden. Nothing
of that geometry is persisted: `shape()` computes on demand behind an
in-memory memo keyed on the binding, because `(path, mtime)` keying is
currency for a *source* and never for a *binding*.

B-rep nodes expose unplaced B-rep geometry through
`shape()`; placement remains the caller's responsibility through the same
composed matrices as the mesh path. A B-rep `FusionNode` fuses its placed
children on the B-rep engine and represents that fuse in both BREP and STL
(ADR-045).

The core holds no kernel code (ADR-161). The two engines are named for the
representation each consumes (ADR-180): every operation on a B-rep shape —
reading and writing BREP, tessellating to STL, placing, fusing, intersecting
with the empty-common witness, counting solids, measuring volume, bounds and
per-face boxes, classifying containment — is the B-rep engine's,
`machinome.engine.brep`, one module on bare OCP, a module of the engine
package `machinome.engine`, each operation defined there once; it is also
where a project imports the five B-rep operations it calls directly
(`intersect_shapes`, `fuse_shapes`, `placed_shape`, `solid_count`,
`solid_volume`). The core reaches it through one seam in the engine
package's own module: `BREP_CONTRACT`, the Protocols naming the thirteen
operations the core calls, the error types, and `brep_engine()` /
`require_brep_engine()`, which try-import the one known provider once per
process, answer `None` or refuse naming `pip install "machinome[brep]"` when
it is absent, raise its own error when it is broken, and refuse a provider
whose declared `CONTRACT` differs (ADR-162). The mesh engine's seam,
`mesh_engine()` / `require_mesh_engine()` and `MESH_CONTRACT`, sits beside it
in the same module, and the package's path admits portions, so each
provider, shipped by its own distribution (`machinome-engine-brep`,
`machinome-engine-mesh`, ADR-183), installs its module there. No seam is
named like its provider: resolving `machinome.engine.brep` binds that
module as the package's attribute `brep`, which would replace a seam
function of that name. To the core a B-rep shape is an
opaque handle. What it keeps is what an abstract B-rep node needs: the B-rep
leaf and fusion nodes; `machinome.brep_cache`, the memos over handles and
artifact files, filled by engine operations, a loaded shape keyed on its
`.brep`'s observation — path, device, inode, size, mtime and ctime from one
`stat` — so a `.brep` replaced under an unchanged source stamp is read again
and nothing outside the cache evicts it (ADR-164); `machinome.brep_artifacts`,
which publishes what the engine writes; the test framework's culling order;
and the verdict memo. A leaf converts its render result only inside the
branch that writes a stale artifact, and a fusion resolves the engine only
in its B-rep branch, so a node whose artifacts are current is reused
without resolving the engine, and a model with no B-rep node never imports
it. Outside the engine, only `machinome.node.step` imports OCP and cadquery
(its reader and `adjust`), `machinome.node.build123d` build123d (inside its
functions) and `machinome.node.molejo` molejo, each after checking its extra;
the seam reads the engine's own `brep` refusal as an absent engine, so
`require_brep_engine` names the install either way. The markings reach the
`Svg` reducer through a seam of their own: `Svg.tessellate` resolves
`machinome.node.build123d` on first use and refuses a reducer declaring
another `SVG_REDUCER_CONTRACT`, so declaring a marking and reusing a current
one need no kernel, and building a stale one without the `build123d` extra
is refused naming the part's class, the marking and its artwork.
Each adapter can still present SCAD, as a description the OpenSCAD engine
writes on demand, but artifact production follows its backend:
Solid2 and raw OpenSCAD leaves use OpenSCAD, CadQuery and build123d — sheet
parts included — use the B-rep engine, JSCAD uses `jscad`, a flexible leaf uses molejo's
Python evaluator, and an imported mesh uses no
tool whatsoever (ADR-046). Emitting SCAD
does not itself require the OpenSCAD binary. A build writes the `.scad` of a
family leaf (`ScadLeafNode`: `Solid2Node`, `OpenScadNode`), which the leaf
declares in `kept_artifacts()` and from which OpenSCAD renders its STL, and no
other (ADR-173, ADR-177); a project leaf that only presented its render as
SCAD, through the leaf base's former SCAD hook, is handed to no tool and
refused for producing no STL (ADR-178). A sheet leaf writes one artifact
the others do not: a nominal DXF of its profile, in millimeters with arcs
preserved, beside its `.stl` and `.brep` and under the same freshness rules,
declared in `kept_artifacts()`, so a build keeps it and, as every B-rep
leaf's kept artifact, it is in the leaf's currency (ADR-204); a bent sheet's
flat and a bent tube's bend file are kept the same way (ADR-206). A flexible leaf writes another: a
per-binding snapshot STL when its description is composed, so the root's
SCAD the fixed-pose OpenSCAD snapshot renderer draws stays complete (a build
composes no description and writes none) — a snapshot camera, never
animation, the treatment drivers already receive. The camera declines where there is no instant to
photograph: a port fed by animation time, which nothing binds on this path
(ADR-008), yields no artifact and no geometry rather than failing the build
or inventing a moment. An unbound port, or one still carrying a raw driver
token the loader should have bound, is a wiring mistake and still fails
loudly (ADR-057).

Identity is split three ways. `uniq_id` (class component + canonicalized
params, 12-hex sha256, readable prefix) keys build artifacts —
parameters change, artifacts change; `name` (explicit or derived from
the parent attribute holding the child) addresses the tree for tests
and the viewer, and never touches geometry (ADR-026). On a declarative
class the params are the resolved, coerced declared values sorted by
name, computed by the framework through the same serialization, so a
class that forwarded everything keeps its key and no keyword can be
forgotten; repeated identical units share one key and one artifact
(ADR-063). Ordinary Python class components are the unchanged qualname.
The four external-file adapters instead qualify that component with their
real defining Python source relative to the asset-owning project (ADR-155):
their artifacts mirror a shared asset, so qualname alone cannot distinguish
same-named wrappers in different Python files. An unambiguous internal encoding
keeps origin and qualname distinct. Import/source aliases and relocation of a
project with its local wrappers preserve keys; generated site-joint and fresh
mate specializations retain the author's origin. An already admitted outside
wrapper can use relative `..` without gaining a new manifest requirement.
Source contents and times remain currency, not identity; external layout,
parameters and name exclusion are unchanged. A **piece** id
(12-hex sha256 of the built STL's canonical oriented-triangle content,
not its raw bytes, ADR-145) identifies one thing to print,
so solids factored into different classes but building identical geometry
are one piece, while handed variants are two (ADR-043). Each answers a
different question — rebuild needed, addressed how, same thing to print —
and conflating any two produces silently wrong answers. A flexible leaf's
snapshot artifact adds a fourth key beside — never inside — `uniq_id`: a
`binding_hash` of its resolved parameter values, which is what makes a
changed *state* a different file rather than a rewrite of one whose mtime
already claims it is current (ADR-057).

### Kinematics (NODE · spec `kinematics`)

Transforms are first-class operation objects (ADR-023):
`Rotation`/`Translation` render for four consumers — `.presented()`, the
presentation description holding the operation's own values, which the
OpenSCAD engine writes as SCAD (ADR-172), `.mesh()`, `.serialized`,
`.matrix()` (ADR-028) — plus `.reversed`.
`AssemblyNode` is the only animatable node, and it binds a
**multi-driver state snapshot** (ADR-056 stage 1): `set_state(**states)`
merges named plain-number driver values and propagates down the
rendered tree. `render()` reads a driver it declares **as an
attribute** — `x = Driver(...)` is read `self.x` (ADR-056, amended
2026-08-27) — which is
the only read there is; the snapshot has no mapping view. An unbound
read fails loudly naming `set_state`, assigning to a driver fails the
same way, and a driver declared over a name the node class already
carries fails at class-definition time. Every bound name must name a
declared driver, bare or qualified, because nothing could read an
entry with no declaration behind it; `time` is the exception, one
snapshot entry with the ADR-008 fallback to symbolic OpenSCAD `$t`
(0..1) when unbound, read through the `time` property. **What that
entry means is the root's to declare** (ADR-072): a root class may
carry `time = Time(loop=<seconds>)` — a frozen data descriptor bound to
the name `time`, refused under any other name or on a non-assembly,
readable off the class as `Root.time.loop` — and then `self.time` reads
seconds on every path: unbound, the symbolic product `$t * loop`, so
`$t` stays the 0..1 slider and published expressions carry the
multiplication; bound, whatever the binder stated in seconds
(`set_keyframe`, the testing decorators, `Sim`'s `k*dt`). One reader in
`machinome/node/assembly.py` (`read_time`) serves the base property and
the descriptor: bound entry first, else walk `_parent` to the root of the
linked tree and scale by its declaration — a descendant reads what its
root reads with no state propagated, and a declaration on a node strictly
below the root is refused at the read naming both nodes. The walk relies
on the link every walker makes before recursing; a bare `render()` links
nothing, by contract, so a child rendered by hand before any walker
reached it is its own root for that read. An undeclared root is
unchanged. `set_keyframe(t)`/`clear_keyframe()` are the preserved
time-only surface — exactly `set_state(time=t)`/`clear_state('time')`.
Clearing is reversible by re-render: an operation records whatever
value `render()` computed, so a bound tree has no symbolic form left
to recover until it re-renders (ADR-051).

A root may declare the base the OTHER two ways: `Time.running()`
(ADR-104) and `Time.elapsed()` (ADR-127) are the same frozen descriptor
with `loop` at `None`, told apart from `Time(loop=)` and from each other
by `Root.time.mode`, and `Time()` with none of them is refused naming
all THREE spellings. `loop` stays the one FIELD — what tells the two
unwrapping bases apart is a private marker read only through `mode`, so
no producer learns a second thing to read — and two declarations are
equal exactly when they declare the same base, `__eq__`/`__hash__` being
defined over `(loop, mode)` because the generated pair would make
`Time.running() == Time.elapsed()`. Elapsed simulation seconds never
wrap, so there is no span to scale by and no symbolic form to publish
yet: unbound, `self.time` reads bare `$t` exactly as an undeclared
root's does, and every producer that reads the declaration treats
`loop is None` as no loop — no `loop` key in the document's `animation`
object, a snapshot keyframed at the fraction. A running root's document
and an elapsed root's are therefore byte-identical to an undeclared
root's, and what either base changes is entirely what a simulation over
the root owns: `Time.running()` the run's whole mechanics, and
`Time.elapsed()` the MEANING of `time` — elapsed seconds that never
wrap, which is what a machine that is operated has and a loop has not —
plus, under a clocked root alone, a banked clock.

An entry is addressed to the whole tree or to one instance in it
(ADR-056 stage 3a). A **qualified driver id** is the dotted path of
linked child names from the addressing root plus the class-local
driver name — `x_axis.motor`; a root-declared driver keeps its bare
name. `set_state(**{'x_axis.motor': 8000})` reaches only that
instance's subtree, stripping the consumed segment as it descends, so
two instances of one class hold independent values for their
same-named driver. `time` remains the one global entry and propagates
flat. A bare project-driver name stays valid while exactly one
declared driver in the tree bears it; when two do, binding fails
naming both qualified ids rather than silently giving them one value.
The propagation walk links each child before recursing, exactly as the
scad and serializer passes do, because a name is derived by the parent
and an unlinked node has none. Qualification never falls back and never
sanitizes: a driver reachable only through an unlinked node, or through
a list-held child's `<attr>-<index>` name (a legal node name, an
illegal expression identifier), raises. `machinome/node/qualified.py`
owns the id, the linked walk, and `DriverToken` — an `OpenSCADConstant`
subclass whose string *is* the qualified id, so ordinary solid2
arithmetic and `machinome.math`'s degree trig retain native shared graphs
behind a compatibility facade until publication (ADR-101).
It also carries `DriverDeclaration`,
which is both the marker the node layer needs to recognize a
declaration and the data descriptor that hands its bound value back
(ADR-056 amendment) — the same responsibility over the same `_states` dict, and
the same shape `Port` already had. What a driver *means* stays in the
simulation layer, which subclasses it.

An assembly's lifecycle is **`render()` at rest, `simulate()` per
instant** (ADR-066). `render()` declares structure and places what does
not move, reads no driver, time or port, and runs once per instance;
`simulate()` — a no-op in the base — is run by the framework after it
on every enumeration of the children, under the current binding, and
is where drivers, `self.time` and ports are read. Both run inside the
wrapper `__init_subclass__` installs (`_lifecycle_render`), so every
walker still calls `render()` and gets a tree posed for the binding.
Operations applied in `simulate()` are **motion**: inserted at the head
of the node's single `operations` list, before every rest placement, so
composition in list order puts motion inside placement; they are tagged
with the simulating assembly (**animator-tagged idempotency**, ADR-023;
tag renamed from "driver" so that word can mean a simulation input) and
each run sweeps only its own tags before re-expressing pose absolutely.
Rest placement (untagged) survives; independent animators of one node
don't disturb each other. The phase stack lives in
`machinome/node/phase.py`; `DriverDeclaration.__get__`,
`AssemblyNode.time` and `BoundPort.value` report a read to the innermost
render phase, and a `render()` whose first run read one keeps the
previous behaviour — re-run, tagged, swept — and warns once per class
with a `FutureWarning`. `omit()` in `simulate()` raises. Leaves never
simulate; a flexible leaf renders from its bound ports when the tree is
walked.

**Ports** (spec `ports`) are domain-typed connection points declared
as class attributes (`RotationalPort`, `TranslationalPort`,
`SignalPort`), exported from `machinome/motion/ports.py` — the module
that answers what moves and what drives what, not `machinome.node`,
which has no port or time-base export (ADR-087): stateless declarations
carrying domain, unit, direction,
and an optional design-units-per-native-unit scale, discoverable off
the class via `declared_ports()`, with per-instance value slots
materialized by descriptor. `connect(source, sink)` on internal nodes
is causal, immediate, per-render rebinding — value flows one way,
scaled by the sink; no flow variable exists yet (the bond-graph
extension ADR-056 reserves). A port's unit, like a driver's, a state's
and a joint's, is a label, `machinome.units.label.Label` (ADR-205):
text printed and published beside the value, never used in a
calculation; a string is its deprecated spelling, checked and warned
at the declaration, at the author's own line. The declared time base, `Time`, lives in
the same module for the same reason `Port` does: it is a declaration
descriptor with a per-instance value.

**Joints** (spec `joints`) are the three one-coordinate declarations,
`Revolute`, `Prismatic` and `Orbit`, and the one that is not a lower
pair, `Free`, exported from
`machinome/motion/joints.py` and declared as a class attribute of the
node they move (ADR-088, ADR-094, ADR-095, ADR-097, ADR-098). **A joint is
stated in the frame of whoever declares it** (ADR-097): a joint written
in a CLASS BODY is the body's own statement about itself, so `axis` and
`at` are read in that body's OWN REST FRAME — the frame its own
`render()` states its geometry in, one rest placement away from the
parent's, and the frame MuJoCo's `<joint pos>` reads too — with an
optional `(lo, hi)` `range` and a `unit`; either bound of that pair may
be `None` for unbounded on that side, a CALLABLE of one argument
stating the bound as an expression over the joint's own coordinate
(ADR-109), or a `Bound(expression, reads=(...))` stating it over the
joint's own coordinate AND the coordinates it names (ADR-113) — reads
named as a relation's ends are, checked at class definition, resolved
against the joint's declarer where values are needed — each applied
where the bound is used rather than resolved to a number at
realization; an `Orbit` states one further
own-frame point, `carries`; a `Free` states only `at`, with an
`angle_unit` and a `length_unit`, and takes no axis and no range. `at`
defaults to `(0, 0, 0)`, the body's own origin, so a joint whose line
runs through the body's own origin — a wheel on its own bearing, a gear
on its own axle — is written with no anchor at all; `Orbit`'s `carries`
defaults to `(0, 0, 0)` for the same reason. All of them resolve
per instance at realization, from numbers, tokens, derived formulas, or
a callable of the realized node, and are outside identity.

**An ancestor may add a constraint without replacing the joint** (ADR-134).
`path.to.joint.constrain(range=(lo, hi))` records additive metadata in an
assembly class body, targeting an explicit scalar descendant joint.
The same verb accepts a moving mate bare in its declaring assembly or by a
descendant path, installing on its actual generated child joint (ADR-153).
Structural values and typed reads belong to the declaring ancestor; the joint's frame,
owner, order and original range do not change. Inherited declarations stay
additive and resolve independently per instance, with missing/incompatible
paths refused. At untimed enumeration close, every known contribution is
checked independently. The shared running/clocked span compiler validates each
scoped bound before intersecting lower sides with `max` and upper sides with
`min`, preserving original and added read scopes. Empty numeric intersections
fail. The result is an existing-format span and qualified read union; no new
coordinate, solver branch or viewer field exists. The uncontributed path is
unchanged. This amends ADR-113's separate-bound rejection by giving multiple
limits an explicit intersection meaning, not competing replacement authority.

**A joint may also be declared at a DECLARATION SITE** (ADR-098): passed
as a keyword where a parent declares a child, it is the PARENT's own
statement about a child it is placing, read in the DECLARING PARENT's
frame — URDF's rule, the frame `render()`'s `translate`/`rotate` on that
child are written in — rather than the child's own. `at` defaults to
`(0, 0, 0)`, the DECLARING PARENT's own origin this time, so a child the
parent translates swings about the parent's origin unless `at` names the
child's own placement — the reading a shared catalogue class (a bought
bearing, a fastener) needs, since its own class body cannot state a line
belonging to the assembly that places it. An `Orbit`'s `carries` keeps
ADR-094's asymmetry: WRITTEN at a site it follows `at` into the parent's
frame; DEFAULTED it is still the CHILD's own origin, reviving ADR-094's
`_OWN_PLACED_ORIGIN` sentinel for exactly this case. A site joint may
ride a `.repeat()` — one declaration, every copy's arguments resolved
once against the same parent, each copy's own rest placement supplying
the number a sign, a flag or an index would otherwise have to. A site
joint of a name the child's class already declares REPLACES that
declaration WHOLE and keeps its slot (ADR-093's rule, one writer further
out); a site joint of a new name is appended after every class-declared
joint, in keyword order. A callable argument at a site is called with
the REALIZED DECLARING PARENT, never the child and never a `.repeat()`
copy's `index` (it is handed the parent, not the copy). The
declaration works by SPECIALIZING the child's class — a subclass built
once per site, carrying the site's joints as ordinary class attributes,
its `__qualname__`/`__name__`/`__module__`/source file copied from the
written class verbatim so a joint stays outside identity and `isinstance`
holds, though `type(x) is C` no longer does. Site-declared joints are the
one case whose operations ARE carried: through the inverse of the
child's own rest placement, since their arguments are stated in a
different frame from the one they are placed in — restoring the
inversion a class-declared joint does not need — so a rest placement
the framework cannot evaluate numerically refuses binding a
site-declared joint by name, where it would not refuse a class-declared
one on the same body.
A joint OWNS one or more coordinates and every one of them is a
**port**: `Joint`
holds a `Port` rather than subclassing one, `declared_ports()` reports
them through a duck-typed `coordinates` mapping (ports cannot import
joints, which import ports), and
`declared_joints()` is the sibling enumerator for the axis and the
anchor. **The naming rule**: a joint owning ONE coordinate names it
after the joint; a joint owning SEVERAL names each
`<joint name>.<coordinate name>` — `pose.roll` — and that one string is
the port's name, the enumerator's key and the tail of a relation path,
with no second spelling. An enumerated port name is therefore not
guaranteed to be a Python identifier, and a dotted one is deliberately
NOT a wiring keyword: both wiring roles are refused at class definition,
and such a coordinate is reached by assignment on the instance, by a
relation, or by a driver or an expression. A joint owning several does
not stand for any one of them: named as a relation end, or as the one
joint of a node named as one, it is refused listing what it owns.
Binding the coordinate PLACES the body, at the binding: the framework
uses the resolved axis, anchor and any further declared point AS THEY
RESOLVED, with no transformation — a joint's operations were always
placed innermost, before every rest operation, in the body's own frame,
so there is nothing to carry them through. The normalized axis is
snapped as a whole: exactly a principal axis, in integers, when every
component is within `1e-9` of 0/1/−1, otherwise only its components within
`1e-9` of 0 become 0, so it stays unit; an anchor is published exactly
as the author wrote it. The framework applies ordinary
`Rotation`/`Translation` objects — `translate(-anchor)`,
`rotate(value, axis)`, `translate(anchor)` for a revolute, the two
centring translations omitted when every anchor component is zero
within `1e-9`; one `translate(value * axis)` for a prismatic; for an
orbit ONE translation, `(cos(value) − 1)·v + sin(value)·b`, where `v` is
the component of the carried point across the line and `b` is that
vector turned a quarter turn about it; and for a free joint up to SIX —
the centring pair around `rotate(roll, x̂)`, `rotate(pitch, ŷ)`,
`rotate(yaw, ẑ)` about the declaring body's own rest-frame's three unit
directions, then one translation outermost, `x`, `y` and `z` displacing
along those SAME rest-frame directions rather than along whatever the
rotations have just turned. A body its parent ROTATES therefore carries
its joint line WITH it: the line a class-body joint states is fixed in
the body, so one class placed at several sites, or several attitudes,
states one joint and gets the right line everywhere. An orbit is the
body carried round the line without turning: its coordinate is an
angle, its operation carries no rotation at all, and the point of the
body it carries is `carries`, defaulting to `(0, 0, 0)`, the body's own
origin. Its radius and phase are DERIVED from the point and the line
and can never be declared, so a project forbidden to type its bore
centre can still state the joint; a carried point ON the line derives a
radius of zero and is refused by name at the first binding, the one
joint refusal that is not made at realization. A rest placement the
framework cannot evaluate numerically no longer prevents a joint from
being bound: nothing inverts it, so nothing can fail to invert.

A `Free` is the six freedoms of a body with no parent to be jointed to —
a walking robot's chassis (ADR-095). Its composition is fixed by the
contract, innermost first,
`R(roll, x̂) · R(pitch, ŷ) · R(yaw, ẑ) · T(x, y, z)`, which as a matrix
product is `T · Rz(yaw) · Ry(pitch) · Rx(roll)`: the extrinsic x-y-z
sequence the aircraft convention states as intrinsic yaw, then pitch,
then roll, and the product the hexapod's chassis applies by hand and
inverts for every leg solution in the model. Binding ANY of the six
re-places the whole joint from the values the six then hold, so the
composition never depends on the order they were bound in; an UNBOUND
coordinate places nothing — no rotation, a plain numeric `0` in the
component its direction reaches — while still reading as unbound. The
whole run is one contiguous block at the joint's own declaration slot,
so a `Free` composes with a `Revolute`, a `Prismatic` or an `Orbit` on
the same body exactly as they compose with each other. `Free` carries
Euler angles and gimbal-locks at `pitch = ±90°`; a quaternion-valued
`Spherical` is the joint that does not exist yet.

The operations are always placed as motion, whatever phase is current
(`apply_joint_motion` in `node/base.py`, the joint's own seam, because `_place_operation`
appends outside a phase and a carried line must stay innermost);
under a `simulate()` phase they are tagged and swept like any motion.
A rest placement that is not numeric is refused by name rather than
placing the body about a wrong line, and a numeric binding outside the
declared range raises `JointRangeError` — a callable bound being
evaluated AT THE VALUE BEING BOUND, so a bound no value satisfies forbids
every value and says so by name at the first binding. Two simulations
judge their own instead, and the site steps aside for exactly them: a
coordinate the RUNNING simulation owns (ADR-113) and a coordinate a
CLOCKED simulation compiled a constraint for, at the pose one of its
requests makes (ADR-126). One authority judges one binding.

Several joints on one body — a disk that spins on its own centre while an
orbit carries it round another line, say — compose in **declaration
order**, innermost first (ADR-093): the first joint `declared_joints()` reports is applied
closest to the body and the last is outermost, whatever order their
coordinates were bound in — by hand, by a wiring, or by relations a
solver reached in an order the class body does not show — so a class
read top to bottom reads a machine from the body outward. Each joint's
operations are one contiguous run at its own slot, which is what makes
re-binding one joint of several, a sweep and re-bind, and two
assemblies animating different joints of one node all leave the
composition alone. A node's motion block therefore has two parts:
the joint block by declaration slot, then hand-written motion in call
order OUTSIDE it (`_insert_motion`, unchanged, is the hand-written
path). Hand-written motion and joint motion still coexist on one node —
nothing is deprecated.

**A joint's own slot is also how its placement is REMOVED** (ADR-114):
`Joint.place` clears the previous placement before applying the new one
by dropping every operation of `node.operations` that is motion and
whose `_joint_slot` matches this joint's own, never by the particular
objects a previous `place` happened to create. The slot survives a
node's `operations` list being replaced wholesale — a test runner's
checkpoint restore, a pose capture — which a remembered object cannot,
so a placement removed by mark can never be stranded beside the one that
replaces it, however the list arrived at its current content.

**A mate places a child and declares its freedom in one sentence**
(ADR-147, ADR-148, ADR-150, ADR-151, ADR-152, spec `mates`): `elbow = forearm.hinge.on(elbow_pin,
Revolute(range=(-135, 135)))` in an assembly's class body, the frame that
speaks being the one that MOVES. Reading a frame off a child declaration
yields a `FrameRef` (`machinome/motion/mates.py`), a place like a
`PathRef` that refuses `drives`, arithmetic and further reads; `on()`
records a `Mate` through the relations channel (`record_mate`), and
`NodeMeta.__new__` validates it BEFORE the class's constraints and
relations — the moving end a frame of a child this body declares, the
fixed end the assembly's own frame or a frame of a declared child whose
class declares no joint (a sibling does not carry a sibling), both ends
depth one, neither list-held nor repeated, one mate per child, the
fixed child placed by no mate, the freedom left out (ADR-152: the rigid
mate, for a part that is held) or a fresh `Revolute` (the one place a `Revolute` may omit its
axis) or a fresh `Prismatic` (ADR-151: always stating its axis, as its
constructor requires; `anchor_written` and the default anchor shared
with `Revolute` through `joints._MateFreedom`), checked by one rule in
one order, whose stated `at`, if any, is three numbers, whose stated `axis`
is three numbers of non-zero length or one function, and whose range is
a pair including assembly-scoped Bounds or one function (ADR-153, refused by
`_check_stated` naming the mate). A function `axis` or `range` is of the
ASSEMBLY that states the mate (ADR-150): `ChildDeclaration.realize`
calls it once with the realized assembly before constructing the moving
child (`call_freedom_functions`, ADR-098's moment), checks its result by
the numbers' rules naming the assembly, and after construction resolves
the joint against the child by `Joint.resolve` with the results in the
functions' place (`resolve_freedom_functions`); `_install` marks such a
joint `_resolved_by_mate`, which `resolve_declared_joints` skips and
`Joint.arguments`' lazy path refuses.
A fresh-freedom mate compiles to a rest placement and a
joint and a coordinate, three things that already exist: (1) the
child's REST PLACEMENT `P_owner · F_fixed · F_moving⁻¹`, one rotation
then one translation, appended untagged by `apply_mates` from `_rest`
after the author's `render()` returns — a render that also places the
child is refused from its phase's `applied` list, and a legacy re-run
drops and re-applies by the `_mate_slot` mark; (2) a joint of the
child's class of the freedom's kind, a `Revolute` or a `Prismatic`,
whose axis is the freedom's stated `axis`, else (a `Revolute` freedom's
only) the moving frame's DECLARED `z`, and whose anchor is the freedom's written `at`
(told from a left-out one by identity, `anchor_written`), else the
moving frame's DECLARED `at` — a stated line is read in the child's own
frame, like the frame itself, so the frames fix the rest placement and
the zero and the freedom only the line — installed by `_specialize`
(ADR-098) so it takes the slot after the child's own joints and
resolves in the child's own frame with nothing carried, a
`Prismatic`'s anchor placing nothing and carried for a control's origin
(ADR-112); (3) a COORDINATE of the assembly of the freedom's port kind,
in its unit (a `RotationalPort` for a `Revolute`, a `TranslationalPort`,
`'mm'` by default, for a `Prismatic`, chosen in `Mate.__init__` by
`_coordinate_kind`) — the `Mate` itself, a `Coordinate` owning one port and deliberately not a `Joint` — wired to
the child's joint through the child declaration's `wiring` (ADR-088),
the one wiring whose unbound source rests instead of being refused
(`Wiring.rests_unbound`). Binding the installed joint by any other route
is refused naming the mate's coordinate (`BoundPort.mated_by`). A RIGID
mate (ADR-152) compiles to (1) alone: `_install` returns before
building a joint, so the child keeps its declared class and gets no
wiring, and `Mate.__init__` builds no port (`coordinate` `None`,
`coordinates` empty), so `declared_ports` reports nothing; the mate
itself is what an instance read yields, `Mate.__set__` refuses by
`AttributeError`, and one message (`mates._owns_no_coordinate`) refuses
it named bare in a relation or a term (`coordinate_ref`), by path
(`read_through` passes it as a place, `coordinate_ref` refuses the
`PathRef`) and as a wiring (`ChildDeclaration.__init__`). The held child
moves only as its declaring assembly does. Nothing new is published:
operations and a binding, a rigid mate's operations and none, at the
version the machine declares without mates.

**Mechanical contracts follow a moving mate to its physical joint**
(ADR-153). `motion.mechanical` normalizes only Bound reads, additive constraint
targets and explicit control selections of fresh-freedom mates; ordinary relation ends, wiring and
author binding still name the assembly port. The generated joint's existing
`installed_by` provenance supplies assembly scope for Bound reads without a
site-joint marker or any geometric carry. Static Bounds are checked after
installation; returned Bounds when the once-per-instance range factory returns.
Neither resolves read values during construction, and evaluation consumes the
resolved span after the parent link and complete tree exist. Read caches are
instance-local. Written ownership precedes rewalking effective inherited paths;
canonical physical paths refuse self and duplicate reads through a mate, its
explicit generated joint or a node inferring that single joint. Missing or
incompatible effective paths and rigid mates are refused. The same existing
joint is banked once and consumed by running, clocked and untimed evaluation;
no solver, document field or version is added.

**An existing-joint mate is a reference handle, not a new coordinate**
(ADR-154). `ones_mount = ones.axle.on(ones_seat, ones.turn)` accepts only
an explicit scalar Revolute/Prismatic of the same directly declared moving
child. `_install` keeps that original joint without specialization, markers,
renaming, slot changes or identity wiring; ordinary class/site declarer scope,
argument factories, Bounds, defaults and binders therefore remain authoritative.
The same mate rest-placement calculation applies after `render()`.
`Mate.__get__` returns the original child's BoundPort and `__set__` invokes
the original joint binder. No assembly port, bank value or public id is added.
`couplings` recognizes this mode in own/path references and resolves every
reference context to the same endpoint, preserving fresh-freedom port semantics.
Handle/child aliases share numeric formula terms and supported retained-law
self identity; grouped aliases and duplicate writers are refused. Formula
provenance is stored separately from canonical terms, so original foreign
handles are checked against the final declaring class even after scaling,
flattening, zero multiplication or cancellation. Ordinary formulas retain
their direct dictionary merge without alias-key traversal. Existing mechanical
contracts use the original joint name and scope; rigid and fresh modes,
inheritance restrictions, solver and document versions remain unchanged.

**A relation** (spec `couplings`) says that one coordinate's motion IS
another's: `a.drives(b, ratio=…, offset=…, law=…)`, written as a
STATEMENT in a class body and recorded on the class (ADR-089). An END is
coordinates of five kinds — a port or joint of the declaring class, a
child declaration standing for its class's one joint, a path reference
through declared children (`shoulder.art2.art3.wrist`), a `Driver`
(a source only), and a derived coordinate — **and an end may be SEVERAL
of them at once** (ADR-100): a source group is written with `&`,
`(count & next_count).drives(pawl.swing, law=…)`; a driven group is
written as a tuple or with `&`, `x.drives((rod.spin, rod.lean), law=…)`.
`&` is free on every declaration that carries `drives`, chains flat
(`x & y & z` is one group of three), and is refused on anything that is
not a coordinate or on an already-stated relation (the missing-parens
case, `count & next_count.drives(...)`). A group names at least two
coordinates, none of them named twice, none of them named on both sides
of one relation naming several ends, and holds no other group. `drives`
states the MECHANICAL direction; which way the framework SOLVES it is
decided per run from whichever end is bound — except a relation naming
several ends, which is FORWARD ONLY, whatever its law offers, because
recovering n sources from m driven values would mean comparing or
solving values. The law is project code handed in: `law=` is a callable
of two arguments, called once per instance at realization, each argument
the realized OWNER of the coordinate its side names, or the TUPLE of
owners when that side names several. It returns anything with `forward`
and optionally `inverse` — the framework looks up no hook on any class
and never learns what a gear is. `forward` is called with one positional
argument per source and returns the driven value itself for one driven
end, or a SEQUENCE of exactly as many values, in written order, for
several — checked by name at every application, because a value slot
takes whatever is put into it and a wrong-shaped return would be a pose
nobody stated. A **derived coordinate**, a linear formula over
coordinates (`art3.elbow - shoulder`, `wrist + 2 * tool`), is itself a
coordinate: it owns a `Port` as a joint does, reads on an instance as a
bound slot, is reported by `declared_ports()`, and solves in both
directions through its one unknown — a group is never a term of one, and
a group is not itself a coordinate: the guidance a project follows is
that a LINEAR combination is a derived coordinate and keeps both
directions, and anything else is a `law=` over several sources and loses
the reverse.

**A relation whose driven end passes through a `.repeat()`ed child is a
BROADCAST** (ADR-096): it resolves to one relation per realized copy, at
the position its declaration was written, in copy order, so the fixpoint
still runs one flat pass. `law=` is called once per COPY rather than
once per instance — the owner of the driven coordinate under a broadcast
is the copy, which is what lets a per-copy sign, phase or rank be one
attribute read, the copy's `index` (a plain 0-based instance attribute
that `RepeatDeclaration.realize` writes before the copy's construction
runs — never a declared parameter, never part of identity, never a child
name); `ratio=`/`offset=`
resolve once against the declaring instance and the resulting `Affine`
is shared by every copy. A repeated end is a driven end only: named as a
source it is refused at class definition, and once bound it is never
read backwards, whatever its law offers — the n copies would have to
agree on one source value, which the framework does not decide by
comparing values. `get_coordinate(node, name)`, exported beside
`set_coordinate`, is the matching reader for any name `declared_ports`
reports, plain or dotted. A driven GROUP fans out the same way, one
record per copy holding that copy's several driven ends, provided every
member passes through the SAME repeated segment (a group mixing a
broadcast with a plain end, or two different repeats, is refused at
class definition); the record's `copy` is the node the repeated segment
itself realized, which can differ from a member's own owner when the
path continues past the repeat (`legs.femur.lift`'s copy is the leg, not
the femur).

**The simulate phase runs in a fixed order** (ADR-099 over ADR-089):
first the framework CLEARS the value and binder record of every
coordinate this assembly bound during its PREVIOUS phase — the author's
own `simulate()` included — without which a value slot would still hold
the last instant's value, or a rest-default joint would keep a stale
number once its swept motion had already gone; then the author's
`simulate()`; then the class's wirings and relations, ATTEMPTED
TOGETHER to a fixpoint, each relation applied from whichever end is
bound and each wiring binding as soon as its source is. What one
instance's own attempt cannot reach is DEFERRED rather than refused. A
slot some OTHER assembly has already (re)bound in the CURRENT
enumeration is left uncleared — a coordinate's own `_enum_marker` says
which enumeration last bound it, so a stale record from this assembly's
own PREVIOUS phase never wipes out a value another assembly's phase,
earlier in the same cascade, just produced. All of it happens while the
phase is still that assembly's, so a relation's motion is tagged and
swept exactly as a hand-written rotation is.

**The value's clear also clears its joint's placement, by slot**
(ADR-114): for every coordinate whose value and binder this step drops
(the same two exemptions apply — a slot another assembly already
re-bound this enumeration, and a coordinate a RUNNING SIMULATION owns),
the framework finds the joint that owns it and clears it too. This is
what makes "cleared with the motion it caused" literal rather than
delegated to the sweep one line earlier: the sweep only reaches a TAGGED
operation, and a placement made outside any phase — a test runner's
checkpoint restore re-placing a child from its coordinates, a hand
binding between two enumerations — is untagged, so without this a body
could stand at a pose no coordinate states once its value was dropped
out from under it.

**One ENUMERATION is one tree pass** (ADR-099): the outermost `render()`
call that finds none already open OWNS it, and drives every assembly's
phase in the subtree it renders — parents before children, declaration
order among siblings, linking each node's children before attempting
its own relations so a refusal names them by path — before that call
returns. Because each instance attempts its own relations in its own
phase and phases run parent-first, an ancestor's relation reaching a
coordinate by path still binds it before the descendant's own relations
run — the 30-site guarantee the catalogue depends on, unchanged. Once
every phase in the subtree has run, the pass propagates over everything
DEFERRED to a fixpoint, in tree order, and only then refuses
`UnreachedCoordinate` or `NotInvertible` for what is left; a
`DoublyBound` coordinate is never deferred, because it is a
contradiction and not a question of timing, and refuses where it is
found. A READ of a coordinate a relation, a derived formula or a wiring
binds is recorded while it is unbound and judged the same way, at the
end of the pass: bound afterward by that binder — refused, naming both
classes; bound afterward by the reading class's OWN author code instead
— not refused, which is the rest-default guard the catalogue's own
sites write. A subclass assigning a relation to a name a base already
used REPLACES it, at the base's position in the enumeration (the rule a
redeclared joint already obeys, ADR-093); a bare statement, or a name no
base used, stays additive. A node's phase, once run, is marked against
the enumeration so a walker that revisits it while that SAME enumeration
is still open does not run it again; the mark is not honoured against a
merely-remembered PAST enumeration, because `set_state`/`clear_state`
and `qualified.drive_tree` may bind a fresh snapshot and call `render()`
again with none currently open. `set_state`/`clear_state` and
`drive_tree` therefore deliver their whole snapshot over the tree AT
REST first — a rest-only descent, no phase touched — and enumerate
exactly ONCE afterward, so a descendant simulates against the binding
just requested rather than the previous one.

World pose is one composed 4×4 matrix — own operations then ancestors,
premultiplied (ADR-028) — recomputed on *every* access because
operation values can be animated expressions and the operations list
is mutated by design. The base mesh under it is cached per strong artifact
observation, and each caller still receives a mutable copy (ADR-085, amending
ADR-028).

### Simulation (NODE · spec `simulation`)

`machinome/simulation/` is the layer that *produces* driver
snapshots (ADR-056 stage 2); `machinome/node/` never imports it, so
a node without drivers pulls none of it in. `Driver` is a frozen
class-attribute declaration on an assembly (default, range, unit — a
label, ADR-205 —, optional `dtype=int` for discrete devices, optional scale in design
units per native unit), discovered off the class MRO exactly like
`declared_ports` and read off an instance exactly like a port
(ADR-056 amendment); all mutable state — current value, active program —
lives in the per-simulation bank a `Sim` builds, so two simulations
share nothing and there is nothing to reset. `RampProgram` advances
state as a pure function of the tick (`start + delta*k//n` for
integer drivers — integer-exact, exact landing), which is what makes
two runs of one scenario comparable with `==`. `Instruction` records
design-unit targets plus a duration; conversion to native state
happens once, at trigger time, through the driver's declared scale.

`simulation/enumeration.py` is the **one authority** on what drivers a
machine has (ADR-056 stage 3a). `declared_drivers(cls)` reads a single
class, which stops being enough the moment a machine is built out of
mechanisms — a printer's drivers live on its axes and its root may
declare none. `qualified_drivers(root)` walks the linked tree and
returns `{qualified_id: Driver}`, binding each declaration's own
default as it descends because finding children means rendering.
Everything that names a driver reads it: the `Sim` bank,
instruction-target resolution, the loader's opening snapshot, and the
serialized document's driver table — so the id in the document and the
key in the bank are the same string by construction rather than by two
implementations agreeing. `qualified_declarations(root)` does the same
for instructions, controls AND states in ONE walk — three tables from
the pass `drive_tree` already makes, each declared with class-local
names and qualified by its declaring node's path;
`qualified_instructions`, `qualified_controls` and `qualified_states`
are its thin faces. A **state** (ADR-125, below) is a driver the MACHINE
writes: it declares exactly a driver's five fields, reads off an
instance exactly as a driver does, qualifies by exactly a driver's rule,
and differs only in who may write it.
A **control** (`simulation/control.py`) says how a person issues a
request by touching the machine rather than a panel beside it —
`Button(part, instruction)` is a press, `Turn(part, input)` a drag ABOUT
the rotational coordinate the part rides and `Slide(part, input)` a drag
ALONG the translational one — declared in a
`controls` dict beside `instructions` on a root that declares
`Time.running()`, validated where it is written by `NodeMeta` (duck-typed
on the control's own `control_kind`, so the node layer still imports
nothing from this one), and compiled by `compile_program` to the
coordinate, joint node, axis and origin the tree already carries, with
the gesture's ratio MEASURED off the compiled program at rest rather
than declared. The coordinate is the one owned by the nearest
ancestor-or-self of the part whose joint the run banks, and a body
with TWO freedoms — a crank that lifts and turns — has no nearest
joint: the keyword-only `coordinate=` names one existing
single-coordinate joint declaration or moving mate instead, by the same path a
relation's end is written, required to pose the part or an ancestor
of it in the same tree and never to reach sideways (ADR-117, ADR-153). A
control moves nothing itself and changes nothing the run computes:
`Program.described()`, and therefore the program identity, never
learns that one exists. An explicit subclass `controls` table replaces
the inherited table. If that table preserves an ancestor control object
under its original name, the control follows a same-path, subclass-compatible
child replacement into the effective tree; a newly written or foreign
same-name reference does not. Effective part, selected joint, domain,
ancestry, bank ownership and input reachability still govern the compiled
gesture (ADR-146).

`Sim` is the fixed-`dt` loop: instants become integer tick counts the
moment they are stated (rejected if not whole — the ADR-050 reasoning
applied to simulated time). Public time values are finite real seconds,
excluding booleans; `dt` is strictly positive, while run and instruction
durations are nonnegative (ADR-083). Those boundaries are validated before
state changes. Absolute `at(t)` scheduling rejects a tick already passed but
accepts the current tick, whose deferred actions can fire through `run(0)`.
A zero-duration instruction settles and binds its complete target snapshot at
the current tick without adding a trajectory entry. Construction enumerates
the whole linked tree and binds every declared default through `set_state` by
qualified id before the first render, so a driverless root with driver-declaring
children simulates. The bank, trajectory, programs, and instruction
targets all key by qualified id, and `trigger('x_axis.Home')` ramps
only that instance. Each tick advances programs and binds the full
snapshot together with the global `time` entry set to the exact
instant `k*dt` **in seconds**, computed from the integer tick count
and never accumulated — so under a simulation `self.time` reads the
stepped clock, while the normalized 0..1 `$t` animation path outside
simulations is untouched. Then it records the trajectory and runs
deferred `at(t)` actions (`.trigger(name)`, `.run(fn)`) and cadence
`every()` slots, each accounting its own cost — ticks are free,
cadence budgets assertion cost. `ScenarioTest` composes over the CAD
`TestCase`: one class runs unchanged under pytest and the `solid
test` runner, building STLs only when `meshes = True`.

`Sim` has THREE branches, one per STATE DISCIPLINE, and the discipline
is a property of the tree rather than of the caller: the fixed-`dt` loop
above retains NOTHING (a pose is a function of the drivers), the running
mode below retains EVERY coordinate and integrates every law at a
cadence, and the clocked mode retains a FEW declared values and writes
them at located events. **The time base and the state discipline are
INDEPENDENT AXES, and only the state discipline selects the branch**
(ADR-127): `tree_declares_states(node)` answers the discipline
structurally before anything is bound, and the base is consulted for the
running branch alone. So the table reads — untimed × none is the ordinary
pose, untimed × memory is the clocked mode (ADR-125), elapsed × none is
ADMITTED and equivalent down to its published bytes, elapsed × memory is
the clocked mode with a BANKED CLOCK (ADR-127), elapsed × integrated is
`Time.running()`, and looping × memory is the one square refused by name,
a loop replaying from zero replaying every commit.

**The running mode** (ADR-105 to ADR-109, ADR-113) is the second branch of the same
`Sim`, taken when `declared_time(type(node)).mode` is `'running'`, whose
two modules — `simulation/program.py` (the compile step) and
`simulation/run.py` (the engine, the commands, the snapshot) — are
imported inside the constructor and nowhere else, so a model declaring no
running time pays for neither (capability `cli-startup-cost`). Under it
the simulation owns a BANK of every driver AND every joint coordinate of
the linked tree — assemblies and leaves alike, class-declared and
site-declared joints alike — keyed by the qualified ids
`qualified_drivers` and the port enumeration produce, and initialized
from the untimed rest pose: construction binds the driver values,
enumerates the tree exactly as an untimed root is enumerated, and reads
every coordinate off it, refusing an unbound one by name. Plain ports and
derived coordinates are deliberately not banked; they are calculations
the ordinary enumeration recomputes every tick. There is no memory bank
and the author declares no state: a `State` (ADR-125) under a running
root is refused by name, its meaning defined — a self-read switch of
ADR-121's kind, buying no speed because every other coordinate is still
integrated at the cadence — and deliberately not implemented.

The PROGRAM is compiled once from what that render solved: each
relation's law applied ONCE to a symbolic token per source, in the
direction the render solved it, the resulting graph over coordinate ids
being what the run evaluates; a wiring into a bank coordinate an identity
edge, a derived coordinate a linear one, and edges ordered by Kahn over
the ends they determine with every nontrivial STRONGLY CONNECTED
COMPONENT of that graph contracted to ONE entry, a BLOCK (ADR-122,
amending ADR-106). A need an edge itself gives is excluded from the
graph — that is the self-read, not a wait on something else — so a
program with no block is ordered exactly as it always was. What the
expression cannot say is refused there, by relation identity: a law that
cannot be applied to a symbol, an edge into a bank coordinate whose
source no edge computes, a driven group mixing banked and unbanked ends,
a law that can move its coordinate only by JUMPING, a jumping law none of
whose driven ends the run owns, and a CYCLE NO SELECTION BREAKS. A
relation reaching no bank coordinate is not compiled at all and stays the
ordinary solver's.

The root's running time declaration may also be an explicit read-only source
of `drives` (ADR-133), alone or in a group. Compilation recognizes it as a
clock source, not an unowned port, and refuses an undeclared free symbolic
clock captured inside a law. The existing owner/value factory protocol and
exclusive run binder remain unchanged. `self.time` still reads absolute time
for ordinary transforms; it does not grant a second writer to a joint.

Each resolved time-source relation gets an independent admission identity.
Every tick admits `dt` seconds from the global `tick * dt` start, even with
no command; an instantaneous input operation admits zero seconds. These
sources join the ordinary incremental path evaluation, including jump
subtraction and self-read gates, without turning laws into velocity callbacks.
They are not drivers, controls, bank coordinates or command handles.

A stop suppresses its pushing time admissions for the tick's remainder while
unrelated time relations and elapsed time continue. Grouped targets share one
admission, and downstream trains share the retained movement. Subsequent ticks
retry their current global interval, with no backlog or local-age state; a
source stopped earlier in a tick never reopens during that tick. Real blocked
commands still retire. Stop records keep actual `inputs` and separately carry
default-empty `time_drives`. Clock values and admitted prefixes are local
staging, so existing tick/bank snapshots suffice and refusal stays atomic.
Stop localization through time-driven trains evaluates their determining
prefix from the original sources; a curved upstream law must not be replaced
by a line between its endpoint values. Non-affine upstream prefixes use the
existing bounded search and its limitations. No force solver is introduced.

A graph carrying a DISCONTINUOUS primitive (`floor`, `ceil`, `sign`, `%`,
a comparison) is compiled a second time, into a JUMP PLAN (ADR-107): the
jump nodes in the graph's postorder, each with the LEVEL QUANTITY whose
surfaces it crosses and that quantity's SHAPE in the sources, and a
SKELETON of the whole law with every jump node replaced by a branch
placeholder. Over a tick the plan cuts the path the sources take at every
crossing it meets — solved exactly where the level quantity is affine, or
PIECEWISE AFFINE and therefore cut at its own kinks and solved on each
piece (ADR-123), bracketed over 64 sub-intervals and bisected otherwise —
reads one branch
per jump node at each piece's MIDPOINT, and sums the branch-substituted
law's change over the pieces. So a jump never moves a part, nothing in
the sum ever spans one, and no epsilon or direction test appears
anywhere. A tick crossing more than `_MAX_CROSSINGS` surfaces of one law,
or meeting a `%` whose divisor is zero, refuses the tick and commits
nothing, exactly as a conflict does; `record=N` keeps a second bounded
ring of the crossings located inside a tick.

A law may READ THE COORDINATE IT DRIVES (ADR-121), which is how a
mechanism whose engagement depends on where the driven part itself
stands — the Curta's missing-tooth clearing rack — states itself: a
coordinate named in a relation's source group AND as its one driven end
is a read of that end, recognized where the old shared-coordinate
refusal stood (`_self_read_index`), handed to the law exactly as any
source's owner is, and refused where the driven end is a group. The read
must be a SWITCH: with the skeleton substituted the law must no longer
name it, or the relation is a differential equation and is refused by
relation identity at compile; so must the driven end be a coordinate the
run BANKS, because a retained value is a history. Under a running root
such a relation binds NOTHING at rest — the dial's rest value is the
author's own guarded default — and under any other time base it is
refused by name at the close of the enumeration.

Backlash and clearance are a separate explicit law (ADR-131), not an
interpretation of that switch. `Play(low, high)` projects one retained bank
coordinate to `max(source - high, min(retained, source - low))`. The compiler
admits only linear play chains rooted at a run-owned driver and refuses
invalid rest intervals, cycles, fan-out, ambiguous writers and potentially
reversing sources. Propagation passes exact absolute landings down a chain;
stop localization replays from the original driver through the complete play
prefix and any downstream observer. Publication carries a `kind: "play"`
edge with its ordered endpoints and offsets, selecting document version 9.

The Curta's radial positioning ball needs a second, narrower explicit
clearance law (ADR-141). `Follow(lower=, upper=)` has two independent
source coordinates and one banked retained output, with structurally
matching dynamic lower and upper Bounds. It projects the retained value
through certified piecewise-affine boundary paths and visits both one-sided
values at every authored cut. The source path must be an exact ordinary
affine line; the follower is terminal among program edges. Incompatible
surface excursions add certified cut-side candidates to the existing Bound
search, without changing its uniform samples or bisection. Absolute
landings keep the ball where a retreating surface left it. Unsupported
source paths or envelope shapes refuse atomically; self-read switch laws
and `Play` are unchanged. Publication selects document version 12 and
includes the producer's nullable jump plans for both surfaces.

The Curta reverser's angular-cover finding adds a different, pointwise
operation (ADR-144), not another relation or stop kind. An immutable
`ConvexProfile` holds independent authored finite convex planar loops;
`profile_overlap` places two of them in rigid XY and returns numeric 0/1
under inclusive AABB/SAT contact. A symbolic call is admitted only as a
term inside an existing running Bound's absolute limit expression. That
Bound's own sample/bisection path and attribution stay the authority;
the predicate is not continuous collision detection and proves no installed
geometry cover. A private per-integration 1,024-pair/256-placement cache may
reuse successful exact finite repeated work, but never persists into the
next tick, run or replay or answers an uncertain/custom input.

A quantity a tick follows along ONE path with ONE branch reading is
evaluated as that path, not as an expression (ADR-124): `_PathValue`
decides, in the same postorder walk `GraphValue.evaluate` would have
made anyway for the piece's own first point, which of a graph's nodes
MOVE — a source whose increment is non-zero, plus the driven coordinate
where a level is handed its own value per sample — and computes every
other node ONCE, from that piece's own branches. A later point of the
same piece walks only the moving cone; a new piece ordinarily re-binds the
standing part. ADR-140 allows the *same path object* to return its last
successful first-point result when all graph-referenced plain numeric inputs
are finite and bit-identical, including signed zero; changed or uncertain
inputs still take the complete eager walk with its original first error.
This entry never outlives the path or replaces a sample. The arithmetic is
unchanged node for node, so the value at any
point is the same float a whole-graph evaluation gives, and the run pays
the classification once per graph per tick rather than once per sample.
`_Walk._skeleton` and `_Walk._level`, and `JumpPlan`'s own `_level`,
`_level_at` and `_branches` when reached through `_LevelPaths`, are the
call sites; `_KinkCuts.between`'s own kink levels stay on
`GraphValue.evaluate`, because a kink's level is a separate sub-graph too
small for this to help. These path values do not outlive the tick that built
them, and
a machine whose followed quantities move entirely, or whose graphs are
small, pays only that one classification walk per graph per tick.
The running bound search also uses one search-local path value when ADR-137
has determined every required read path: its first level binds the complete
bound graph eagerly, later samples follow only read names whose actual paths
move, and the bound's own coordinate remains the tick-start value. A read
without a determined path keeps the existing sub-program replay; no search
sample or tolerance changes.
ADR-139 makes one narrower exception for the first bind of a traced running
bound: the owning `Run` retains at most one successful standing-value snapshot
per compiled constraint. A later search reuses it only for the identical
graph and moving-name set with identical finite IEEE bits for every referenced
standing input; its moving cone still runs at the first point in original
postorder. Uncertain or changed inputs take the complete eager bind, and
restore/reset clears the snapshots. Other path values remain path-local.
After a successful eager bind, the private path also keeps the moving
cone's numeric operation and positional operands for its own lifetime;
later samples still walk the original postorder with fresh moving values
and the current piece's standing values. No generated code or process-wide
expression cache is involved.

Mixed moving contacts also admit a conservative zero-motion certificate
(ADR-136). Exact rational affine composition of the skeleton increment into
the contact level can prove that relative position is constant, so rounded
point samples cannot invent a branch departure. Continuous selection knots
are split exactly and certified piece by piece; unsupported expressions,
nonzero slopes and exhausted proof work retain ordinary execution. The
certificate does not replace point evaluation or bank arithmetic. At a real
mixed crossing, a branch-verified local near-to-far bracket orients the
existing ordinal landing walk, because a moving threshold can overtake a
part travelling the other way relative to that threshold. Stationary
thresholds and clocked execution keep their existing paths.

Its tick is integrated in TWO LAYERS (`_Retained`, decided once at
compile, and `_Walk`, which runs it). Layer one is ADR-107's own
`_partition`, unchanged, over the jump nodes that do NOT depend on the
driven coordinate — a well posed plan of its own, because dependence is
upward closed along the argument subtrees. Inside each of its pieces the
DEPENDENT nodes are walked: their branches are read at the piece's LEFT
END with the coordinate at its retained value and every other source at
that same fraction (a node sitting exactly on a surface takes its
operator's branch and is FLIPPED once if the level then leaves the
surface, a second flip refusing the tick as a sliding mode); the
substituted skeleton gives the coordinate's own path; and the piece is
cut at the FIRST surface any dependent level reaches. After a cut the
coordinate is placed at the nearest representable value on the FAR SIDE
of the surface — bracketed by a doubling stride from one ulp and
bisected in float space, no tolerance anywhere — and `Edge.increments`
REPORTS that absolute value beside its increment so `Run.integrate`
commits it where it already commits a stop at its bound, a stop on the
same coordinate in the same segment winning. The self-read id is a
`needs` of the edge that is also one of its `gives`, so `_ordered`
ignores a need an edge itself gives and a consumer identifies the read
as `needs ∩ gives` with no new document key. A law with no self-read
takes ADR-107's path on one boolean test, at the same evaluation count.

A SELECTION DECIDES WHICH SOURCES A LAW READS (ADR-122), which is how a
machine whose dependencies change with where one of its own parts stands
— the Curta's carry levers on the fixed frame, its dials on the carriage
— states itself. Nothing new is declared: the selection is the
comparison the model already writes, a term multiplied by a gate. A
cycle every selection breaks is a BLOCK, one entry of the program
(`_components`, `_blocked`), so the program as a whole is acyclic again
and `run.py` meets a block through the `Edge` interface it already
calls. A SELECTOR is a jump node of a member's law whose LEVEL QUANTITY
reads no coordinate the block determines, resolved transitively through
placeholders (`_selectors`), so its branch is known before the block
runs; a node reading the member's own driven end is not one and stays in
ADR-121's walked layer. A source is SWITCHED when folding that node's
branch to ZERO removes it from the member's skeleton (`_folded`,
`_reads_under`) — admissible only where the primitive holds zero over an
INTERVAL of its level (`floor`, `ceil`, a remainder's quotient, a
comparison), never for `sign`, whose zero is a single point. The fold is
MONOTONE, so ONE all-zero fold per member decides both what is
unconditional and what is switched.

Over a stretch a block locates its selectors FIRST, by ADR-107's own
partition and under the same three tolerances, and then runs PIECE BY
PIECE: on each piece every selector's branch is read at the MIDPOINT and
SUBSTITUTED into the member's own integration rather than located again
(`JumpPlan._partition` and `JumpPlan._branches` are the only two forcing
points), the run-time fold gives each member's ACTIVE in-block reads,
Kahn over those gives the piece's order, and the members run with their
in-block values carried forward. What the block reports for a coordinate
some piece LANDED is the absolute value it has advanced that coordinate
to by the stretch's END — landing plus every later piece's increment —
because `Run._landed` commits a reported landing absolutely. A piece
whose active graph is STILL cyclic refuses the tick, naming the piece,
the selector branches it was read under and the relations on the cycle,
and commits nothing: a FOURTH way a running tick refuses, beside a
conflict, an over-crossed law and an unintegrable level.

Membership is decided BEFORE the rest render, by a pre-pass over the
records (`_block_members`, run from `Sim.__init__` and from
`bind_declared_defaults`, ahead of the first enumeration either makes):
one graph over resolved driven slots from every relation, wiring and
derived coordinate taken forward as declared, and every relation record
in a nontrivial component holding at least one BANKED driven end is
marked. It must be that early because without a self-read the rest
render is what refuses such a cycle today. A marked relation binds
NOTHING at rest — `_step_relation` records it solved `'forward'` under a
running root and only there — so every coordinate a block drives needs
the author's own guarded rest default, and the run refuses by name when
there is none. The pre-pass is idempotent, is not cleared by
`release_tree` (the marks are a function of the declared relations, not
of run state), and the compile asserts its own membership equals the
pre-pass's (`_agree_on_membership`). Refused at construction by relation
identity: a wiring or a derived coordinate inside a block, a block whose
unconditional dependencies are still cyclic, an INTERMEDIATE among a
block's driven ends, and a block member driving a GROUP. Every newly exported
running program is a VERSION 11 document (ADR-138),
including one carrying a block, its members published as
ordinary law edges contiguous at the block's position in an order that
is a LISTING and not an execution order; `Program.described()` gains one
`block` line, so the identity distinguishes membership, and all running
identities additionally carry `source-timing version=11`.
Legacy affine payloads change only in version and identity, not their physics.

The compile step also carries the SPAN TABLE and the CANDIDATE table.
Every banked coordinate's declared range is resolved once, each bound a
number, `None`, or — where the declaration states it as a callable of the
joint's own coordinate — an expression graph compiled exactly as a law
is, with jumps admitted because a bound is evaluated at one point per
tick and never integrated (ADR-109). The spans enter `Program.described()`
and therefore the identity a snapshot is checked against. `Program.sources`
is the inputs reaching each node key, one pass over the already ordered
edges, a `check` edge contributing nothing; `Edge.shapes` is the
per-driven-end classification that decides whether a stop on that end is
solved or searched, and `Edge.affine` is the two-valued statement of it
the document publishes. This static classification alone does not certify an
actual source path (ADR-137).

**Determined sources retain timing** (ADR-137). `simulation/trajectory.py`
composes demanded motion paths from the existing evaluator and retained walks.
Pure request-local caches retain actual pieces, dwell and landing; restriction
preserves them rather than constructing an endpoint chord. Active branch folds
classify against actual source paths. Certified affine pieces are solved;
curves retain bounded search. Selected ordering, held inactive dependencies,
absolute landings and transactional refusal remain unchanged. Crossing budgets
cover the whole law across inherited pieces, even in record-disabled probes.
Play and its downstream chain retain clearance-aware prefix replay.

A TICK is increments only until it commits, and it is integrated in
SEGMENTS (ADR-108): every input's increment is what its active command
admits, increments propagate over the program — forward through a law as
`f(end) − f(start)` over the sources' start and end values, backward
through an invertible one, identity through a wiring, linear through a
formula — and a coordinate no edge determines holds. A disagreement
beyond `1e-9·max(1, |a|, |b|)` refuses the tick with nothing committed
and retires the commands that moved an input in it as `refused`. A
coordinate that ends the stretch OUTSIDE a declared bound and further
outside than it began it does not refuse anything: its bound is a
PHYSICAL STOP. The fraction `t*` at which it reaches the bound is located
— solved from the full-tick increment where its determiner is affine,
solved piece by piece over its own jump partition where it has one and
over its own KINK BREAKPOINTS where it is piecewise affine (ADR-123),
sampled over 64 sub-intervals and bisected otherwise, on the same three
tolerances a jump crossing uses — the stretch is re-integrated over
`[0, t*]`, the coordinate is committed AT its bound exactly, and every
input whose own movement pushes it (a candidate of `Program.sources`
whose admission alone gives it a nonzero increment) is stopped for the
rest of the tick, its commands retired `blocked` with the travel they
actually admitted. The remainder is examined again, the earliest `t*`
always taken first and stops within the crossing tolerance of each other
taken as one event; the bank, the admitted travel and the three records
are staged across the segments, so a failure in any of them commits
nothing. On success the bank advances and is bound with `set_state` at
`k*dt`, and `record=N` keeps a third bounded ring, `sim.stops`, of the
stops located inside a tick.

A bound that READS OTHER COORDINATES is a CONSTRAINT (ADR-113),
evaluated along the stretch's path rather than frozen at the tick's
start: the joint's own coordinate in the expression takes the tick's
committed value (ADR-109's rule, which keeps a ratchet's tooth), and
every read takes the value it has along the same determined path used by
propagation. When a required path is unavailable, a fresh pass over the bound's
SUB-PROGRAM scales admissions from the original bank (ADR-137), so probes do
not invent endpoint chords. Detection and localization are one procedure that
looks inside the stretch: whenever a READ moves, the constraint level is
sampled at `_SUBDIVISIONS` fractions, the first sample carried outward
(`g > 0` and `g > g(0)`) brackets the stop, and `t*` is the inside end
of the bisected bracket; when only the bounded coordinate moves the
bound is the number its standing reads give and the self-only path
applies, solved and snapped; a quiet stretch evaluates nothing. The locator
keeps both ends of its final bracket. The group is every input whose own
admission raises the level across that contact bracket (ADR-135), tested
alone over the sub-program from the original stretch origin — the reads'
inputs included, so a dependency's motion that would invalidate a
standing coordinate is stopped where the constraint becomes active and
the standing coordinate does not move. A later free endpoint of a periodic
request cannot cancel the pushing motion at an earlier contact. Time-drive
admissions use the same test; simultaneous constraints retain their own
brackets. This evidence is private and ephemeral, with no new tolerance,
persisted state or document field. No snap onto the bound; the run
asserts the level at the committed state is at most zero. Untimed, such
a bound is recorded on the enumeration at binding and judged when the
enumeration closes, over the values then bound, refusing by name with
every read's value; a run-owned coordinate is not judged by the
enumeration. `Program.constraints` carries, per such bound, the read
ids, the sub-program and the candidate inputs, derived rather than
published.

The RUN IS A BINDER the solver recognizes rather than a second kind of
state (`motion/ports.py::RunBinder`, recognized in `couplings`): the
freshness clear leaves a run-bound slot alone, `ResolvedEnd.bound` reads
one as bound before any question of freshness, a relation all of whose
driven ends it owns is recorded as solved `'run'`, a wiring whose target
it owns is recorded as applied, and any other binding of such a slot is
refused as doubly bound naming the run. The scoping is load-bearing: the
run binder wraps the DELIVERY of `set_state` and never the enumeration
that follows, so a plain port an author's `simulate()` binds keeps the
author as its binder and is cleared and rebound every tick — the
ADR-099 shape. Because the run binds through `set_state` alone,
`render()` and `simulate()` stay pure over the snapshot: an inspection,
an extra render or an extra binding of the same snapshot advances
nothing. `set_state` accepts a qualified joint-coordinate id under a
running root and only there, delivered to the owning node — a leaf
included — through `set_coordinate`.

Requests replace bindings: `move(input, by=|to=, duration=)`,
`rate(input, rate)` and `trigger(name)` are one path with one ownership
rule, only a declared driver being movable and one owner at a time, each
returning a handle reporting `active`/`completed`/`blocked`/`refused`/
`cancelled` and the travel admitted in design units, retired from
`sim.commands` the tick it completes, blocks or is refused, and the
moment it is cancelled — `handle.cancel()` retires the command at once,
freeing its input immediately, so a replacement is accepted the same
tick with no tick passing in between. A reverse request — a negative
`by`, a `to` below the committed value, a negative rate — is ordinary
and meets a stop exactly as a forward one does. A blocked command never
resumes: nothing remembers the travel it did not make, and the caller
issues a new one. `Instruction(by=...)` is the
relative form, ramping relatively under every base and becoming a
relative move under a running one; the serializer omits a relative
instruction from the document's table below version 5 and publishes both
forms in it. `snapshot`/`restore`/`reset` act on the bank and refuse a
snapshot whose program identity or `dt` differs before touching live
state; recording is explicit and bounded.

Known stage boundaries (ADR-056 stage 3c+ territory): a `Driver`'s own
`range` is declarative metadata, not a clamp, and stays one under every
time base — a joint's range is what became a stop; `Driver.scale` and `Port.scale`
remain two declarations; a driver on a list-held child is forbidden
rather than sanitized; the viewer's `trigger` runs one instruction's
ramps and nothing sequences them — programs and G-code are a later
layer, and determinism belongs to `Sim`, not to the client animation.
ONE simulation owns a tree at a time and the NEWEST takes it: constructing
a simulation over a tree a previous run owns releases that ownership
before the rest render, so the render finds a tree no run owns and poses
it as it would a fresh one, and the released run refuses to advance
rather than binding over the simulation that now poses the tree. That is
what makes `ScenarioTest.simulation()`'s "fresh per call" true over a
node built once per class. `time` is reserved: a driver or joint
coordinate qualifying to that id is refused at construction.

Under the running mode: a crossing
reached exactly at a tick's own boundary is integrated correctly but not
recorded, a coordinate that leaves its range and returns within one tick
is not stopped (impossible for an affine determiner, and for a
piecewise-affine one that is monotone between its kinks; a smaller `dt`
otherwise), a constraint violated and relieved inside one sub-interval
of the search is not seen either, a constraint's pushing test is net
over the stretch rather than local at `t*` — so a push that needs TWO
inputs moving together (a clutch engaging mid-tick while its shaft
turns) is invisible to it and the tick is refused `StopInvariantError`
rather than answered wrongly, with or without a block — a constraint's
reach is its declarer's subtree, a tick in which a constraint's READS
move samples the same paths, falling back to up to `_SUBDIVISIONS`
sub-program passes when paths are unavailable. Historical endpoint-era costs
were measured on `Gate`: 0.36 ms quiet, 5.4 ms active, 3.3 ms blocking; on
the lock 2.9 ms idle, 4.7 ms turning, 45 ms advancing the key.
A block's static give is never affine, but a certified actual path is solved
piece by piece (ADR-137); other stops retain bounded search. A block's
candidate table is over-broad (every input reaching any member is a
candidate for a stop on any other, filtered per tick by the pushing
test). The evaluator is `GraphValue.evaluate` per edge per tick —
measured at 1.05 ms/tick against the untimed loop's 0.33 ms, a
jump-carrying law costing 1.3x its continuous twin on a non-crossing tick
and 1.8x on a crossing one, a blocking tick costing its own localization
plus one propagation pass per segment and one per pushing candidate, with
memory flat. A block's own cost was measured later, on a different
machine, so it is quoted against its own control: at `dt = 0.02`,
`Train` with no block 0.482 ms/tick, the same two laws as separate edges
with the selection frozen 0.799, one block of two 1.306 quiet and 2.671
on the tick that crosses a selector surface (1.6x and 2.0x the frozen
baseline), a seven-member Curta carriage block 10.658, and the tick that
drives a block coordinate into its declared range — the searched stop —
17.186, some 22x a quiet tick of the same machine. No test pins any of
these numbers.

**The clocked mode** (ADR-125, ADR-126, ADR-127, ADR-128) is the third branch, taken when
anything in the linked tree declares a `State` — `simulation/state.py`'s
declaration, reached only through the package's lazy export when a
project names it, and `simulation/clocked.py`'s solver, imported inside
the `Sim` constructor and nowhere else exactly as the running pair is.
It is the
discipline of a machine with a FEW retained values, closed-form
positions between events, and a commit of those values at each event —
the originating Curta, whose running model is correct and costs about
0.73 s per 0.1 s Python tick, and whose fast closed form carries nothing
forward at all. The bank is DRIVERS AND STATES and, where the root
declares `Time.elapsed()`, THE CLOCK: no joint coordinates and no ports,
a pose under a clocked root being the existing untimed enumeration over
that bank. Under an untimed clocked root `time` stays the symbolic `$t`
through ADR-008's fallback and a `simulate()` reading `self.time` sees
what it sees under any untimed root; under an ELAPSED one the bank holds
`time` in SECONDS, initial `0.0`, under the bare `CLOCK_NAME` no
declaration can collide with (a root-declared `Driver` or `State` named
`time` is already refused as shadowing `AssemblyNode.time`, and a
child-declared one qualifies). It is opened by `state={'time': ...}`,
returned by `sim.state`, carried by `snapshot`/`restore`, zeroed by
`reset` and read by `sim.time` — the one name of the refused cadence
surface an elapsed base lifts, the rest staying refused. `sim.identity`
is the compiled machine's own identity, the string every producer
publishes as `clocked.identity` because each compiles its machine by
constructing a `Sim`; it is taken before `state=` is applied and never
recomputed, so it names the machine and not the bank, a clocked snapshot
carries it, and `restore` refuses a snapshot whose identity differs
before touching anything, and a `Sim` that is not clocked refuses it by
name. The clock is
delivered to the pose through `drive_tree`'s EXISTING `visit` hook, per
visited assembly because `read_time` reads each node's own snapshot
entry first, so the walk gains no parameter and a request still costs
ONE pose; a root with no clock passes no `visit` at all.

A `State` is written by nothing but a **committing relation**, stated
beside `drives` on the same `&` groups:
`(crank & result).commits((result, turns), at=strokes, law=registers)`.
Both factories follow the existing law-factory protocol — called once at
realization with the realized `(sources, targets)`, returning a callable
over the sources' values — so no event object and no mutable protocol
reaches a project's laws. Sources are drivers, states and — under a root
declaring `Time.elapsed()` — THE CLOCK, named as the root's own `time`
declaration and grouped by the same `&` (ADR-127); `at` is
ONE jump node of ADR-107's vocabulary, which is what gives the solver a
level quantity and its surfaces for free. Refused at class definition: a
target that is not a `State`, a target named twice among the targets
(decided by the reference's own key, the child path plus the local name,
never by the local name, so seventeen identical wheels are one written
line), a source that is none of the three, the clock as a driven end or
as either end of `drives`, the clock named under `Time(loop=)` or
`Time.running()` (where the base declaration is written), a missing `at`
or `law`, a `ratio=`/`offset=`, and a `.repeat()` broadcast. A class body
declaring no base does not see `AssemblyNode.time` at all, so `time` there
is whatever the module bound — and a reflected `__rand__` on every kind
that carries `&` refuses a foreign LEFT operand by name, naming a MODULE
as a module and saying a clock is named only through the root's own
declaration, while a body that bound no `time` at all keeps Python's own
`NameError`. Refused at
simulation construction: a state nothing writes, a relation no REQUEST
can reach (every source a state, so its level can never move — the clock
counts as reachable, so a relation the clock alone moves is legal), and a
level that CURVES — a clocked event is solved, never searched, and
admitting a bisected one would make the exactness claim untrue for a
model whose author cannot see which `at` curves. Refused elsewhere, each
where its facts exist: `set_state` on a state (naming the relation that
writes it), an `Instruction` target, a control input, a `.drives` driven
end, and a `State` under `Time(loop=)` or `Time.running()` — the latter
with its meaning defined and not implemented, and a `State` under
`Time.elapsed()` ADMITTED.

`Sim(model)` takes NO `dt`, and the whole cadence surface — `run`, `at`,
`every`, `tick`, `rate`, `crossings`, `commands`,
`program`, and `time` under every base but the elapsed one — is refused
by name. `sim.move(input, by=|to=)`
moves ONE declared driver, or the CLOCK, along a straight path: each
relation's level
is bound at the standing sources, classified by `_shape_of` and solved —
by one division where affine, at ADR-123's own breakpoints where kinked
— its earliest RISING crossing located, and the earliest over all
relations taken as the next event. The input lands on ADR-121's FAR SIDE
of the surface through `program.far_side_of` (the `_Walk` method
extracted to a free function, body unchanged, so there is ONE landing
walk in the framework), every relation firing there evaluates `at`'s and
`law`'s ordinary Python callables at the PRE-EVENT bank, the targets
take their results together, and the solve resumes from the landing.
Relations are ONE synchronous event exactly when their landings are the
SAME float — identity, not `_CROSSING_TOLERANCE`, whose tick-fraction
units cannot be carried onto a path whose travel the author chooses — so
the clocked path adds no NEW use of any tolerance and introduces none. It
does REACH one (ADR-128): a kinked event level's crossings are merged and
a jumped constraint level's cuts are folded by `_CROSSING_TOLERANCE`
inside the shared locator, which is why a version 8 document publishes it
under `clocked.limits` rather than claiming there is none. The landing
walk itself has none: it bisects in the ORDINAL space of a double's own
bits, and its first step is sized by the SEGMENT it walks — never by the
ulp of a coordinate standing at exactly zero, which is a denormal no
segment can express.
SEVERAL relations may write one state (the Curta's digit is written at
the stroke end and again at the clearing reach); two of them at ONE
landing refuse the REQUEST by name, which is the only place a landing
exists. A commit law reads and returns NATIVE values and is never passed
through `Driver.native()`; a `dtype=int` state rounds to nearest ONCE,
at the commit. The tree is bound ONCE, at the end, so a request costs no
pose — measured on this cycle's own fixtures at 0.9 us per commit
against 60.0 us per pose, and ten events adding 320 us and no further
pose. A refused request commits NOTHING, the FINAL POSE included: the
executor poses the working bank and assigns it only if the tree accepted
it, re-posing the previous bank on failure, and `restore()` is the same
shape.

A declared `range` is a **STOP on the request's path** (ADR-126), and the
stop is a TRUNCATION of the travel in front of the event loop above —
since one driver moves, ADR-108's group of pushing inputs IS that driver,
and none of the run's candidate-set machinery is ported. `compile_bounds`
composes, ONCE at construction, a CHAIN from the bank to every bounded
coordinate and every coordinate a `Bound` reads: the relations the rest
render already resolved, substituted into one expression graph over the
bank's qualified ids, intermediate PORTS traversed as calculations and
nothing simplified, so the chain performs arithmetic EQUIVALENT to the
enumeration's over the identical native values. Neither a symbolic pose
(it would make clocked construction demand a symbolically poseable tree)
nor `compile_program` (it refuses candidate edges before it knows which
matter, and carries the RUNNING reading of a jump) is the vehicle; what
is reused is the layer below both. The rest render's own records decide
three cases: a slot nothing bound compiles as the CONSTANT it rests at
and stops nothing even when that constant lies outside the declared pair,
a slot a relation, wiring or derived formula bound is composed through,
and a slot the author's own `simulate()` bound is REFUSED at construction
— naming the assembly whose `simulate()` bound it — beside a chain through
a non-expression law, a read no chain reaches, a read of a plain port, a
self-read chain and a cyclic one. The LEVEL is the coordinate's chain
against the compiled bound, with the bound's OWN coordinate read at the
value the request STARTED from (which is what makes a ratchet's bound the
last seated tooth, and an interlock stating a FREEZE — both bounds reading
the own coordinate, gated on the crank's phase — expressible at all) and
each `reads=` taken ALONG the path. It is classified structurally per
driver by `_shape_of`: affine is one division, kinked is cut at ADR-123's
breakpoints, a level carrying JUMPS is partitioned at its own surfaces and
its skeleton solved per piece, and a CURVED one is refused by name. The
driver then lands on the nearest representable value on the SATISFIED side
through the same `far_side_of` walk, membership decided by EVALUATING the
level and never by comparing a float to a bound, so an inclusive bound met
exactly lands ON it and a jumped level lands on the last float before its
surface; the stopped COORDINATE is never snapped, there being none in the
bank. The admitted fraction is the largest at which no level exceeds
`max(0, g(0))` — so a bank standing outside a bound may move inward and may
not go further out — read ONCE per request and not recomputed between
events, which makes a bound reading a state the same request commits
coarser by exactly one request. A request stopped at ZERO travel is
ADMITTED: it commits nothing, poses nothing new and reports its stop,
which is what makes an interlocked machine operable.

**Nothing stops a clock** (ADR-127). A request moving `time` carries no
compiled constraint — plans are compiled per declared driver — so it is
never clipped, and that is a decision and not an accident: a declared
range is a MECHANICAL stop (ADR-108), and no interlock holds the next
second. What judges a time request is ADR-126's end-of-request
judgement, unchanged — a coordinate that leaves its range at some
instant is an impossible POSE, and the request that reaches it is refused
WHOLE, commits nothing and never poses. A time request is in seconds,
which are both its design and its native unit; travel BACKWARDS is
refused by name (a refusal and not a stop: no bound was met, the request
has no meaning), and zero is admitted, firing nothing and posing what
already stands. Correspondingly a compiled CHAIN may not follow the
clock: any free name surviving a composed chain that is not a bank id,
`$own` aside, is refused at construction naming the node, the joint, the
side and the name — the general rule ADR-126 promised, whose one
reachable case is a `law=` FACTORY that read `owner.time` at realization,
captured the unbound animation symbol and closed over it, and which
otherwise died on a bare `KeyError` at the first request.

For the constraints it compiled the clocked simulation is the **sole
authority** during a request: `compile_bounds` returns the `(id(node),
joint name)` marks, `ports._clocked_marked` holds them for the duration of
that request's pose, and `Joint._refuse_out_of_range` (after recording the
binding) and `couplings.refuse_bounds` skip a marked coordinate exactly as
`refuse_bounds` already skips a run-owned one — ADR-113's own "one
authority judges one binding", taken for the request. The simulation
judges those constraints itself at the END of every request, over the
final bank and through the same chain, raising `JointRangeError` and
committing nothing where a COMMIT carried a coordinate out of range; the
agreement between chain and pose is a TEST at `rel_tol=abs_tol=1e-12` and
never a runtime refusal, because an ulp of disagreement is not a maker's
bug. A pose that is NOT a request — construction, `state=`, `restore` — is
marked by nothing and judged by the enumeration, unchanged. `move` reports
`admitted` (design units), BOTH ENDS of the path travelled — `origin` and
`end`, the bank's own entries before and after, and so in the input's
NATIVE units, the units every commit's value speaks (ADR-129) — and
`stops` (ADR-108's vocabulary: coordinate, side, evaluated bound, value,
input, fraction), and `record=N` keeps
`sim.stops` beside `sim.commits`, which is why `stops` is missing
from the refused cadence names above; `trigger` is missing from them
because an instruction under a clocked root IS one such request
(ADR-129), and it returns it.

A clocked model is **published at version 8** (ADR-128), carrying the
machine compile time decided: every committing relation as its sources,
its `at` jump node and level, one law expression per target and its
per-input shapes; every compiled constraint as its chain, its bound
under the minted own-name, its jump plan and its per-input shapes, the
LEVEL left as the consumer's own subtraction; the banked clock as the
free name `time` under an elapsed base and `null` otherwise; and the two
`limits` a clocked path reaches. A `%` in a published commit LAW is
DESUGARED to Python's floored remainder, because the executor CALLS the
project's callable rather than evaluating the graph, while a chain, a
bound and a constraint level keep the document's truncated `%`, which is
what the framework evaluates them by. `serializer.document_body` — the
one function `machinome build`, `machinome develop`, `machinome export` and `machinome
snapshot --viewer web` all reach — still refuses by name, but now
refuses a clocked tree published WITHOUT its compiled machine, which is
a PRODUCER error and is what stops a producer added later from reaching
a lower version by an unchecked route. A build and an export warn and
publish where the installed viewer cannot read 8; a web snapshot is
refused before the browser starts, leaving no image and no staging
directory; `render()`, `assemble()`, `build_stls()`, `machinome test` and an
OpenSCAD snapshot are untouched. The two runtimes share a clocked
conformance corpus that is EXACT, bit for bit, with a stated basis and
an inventory the generator refuses to write below.
A tree that declares no `State` pays nothing structurally: the states
come from the walk `qualified_declarations` already makes, every clocked
path is entered only when that table is non-empty, and the package's
exports stay lazy, so such a model imports no new module, compiles no
constraint, poses at the same cost (43.9/43.7/48.9 us against
44.8/42.5/42.0 us across the change) and publishes a byte-identical
document — and that stays true of a tree that declares `Time.elapsed()`
and no `State`, whose document, export and viewer snapshot are asserted
byte-identical against an undeclared twin. A clocked tree whose joints
declare no range compiles nothing
either: the span table is empty and the request is ADR-125's request,
field for field, plus an `admitted` equal to its travel. A clocked tree
whose root declares no elapsed base banks no clock: `time` is absent
from `sim.state` and every clock path is dead, so the clock costs a model
that has none nothing (one stroke request 0.107 ms and one stateless pose
0.044 ms, before and after).

### Build pipeline (BUILD · spec `build-pipeline`)

Nodes are addressed by **reference** — a declared model name, a qualifier
(`package.module:Class`), a filesystem path, or a path plus class —
dynamically imported and resolved against a project root discovered
from the nearest ancestor `pyproject.toml` carrying `[tool.machinome]`
(ADR-005, superseded by project-manifest-node-references). A bare path
to a file defining several node classes must name the one meant in the
reference; implicit discovery remains limited to classes defined in the
loaded file. Artifacts remain keyed to the selected class's real
implementation source. The source set tracks that implementation/import
closure, so an edit to it invalidates and reloads the active node.

A project has one model, `model = "package.module:Class"`, or several
declared by name in `[tool.machinome.models]`, with `model` then naming
the default by its key (ADR-119). A name is one word, so it is never
mistaken for a qualifier or a path, and it may not equal a directory at
the project root. The **build root** is `$SOLID_BUILD_DIR` (default
`_build`, resolved against the discovered project root rather than the
working directory). A single model builds in the root itself; a declared
model owns `<build root>/<name>/`, with its own published document,
errors file, lock and sweep, so publishing one model never disturbs
another. A sub-node reference builds in the root, whose sweep does not
descend into a model's directory. Every command selects before it loads:
the selection turns a name, or the default, into the concrete reference
and the directory it owns, anchored for the process and inherited by the
fresh interpreters it starts. Within a build directory artifacts mirror
the source layout, basename `<script>-<uniq_id>`. Every side of that
mirror is a resolved path: the project root is discovered resolved, and
a node's own source file is resolved where it enters the node, so a
project reached through a symbolic link builds in the same directory as
through its real path (change `sim-through-a-symlink`).

A rigid node that declares markings writes one more artifact per
marking, `<basename>.marking-<attribute>.stl`, beside its own `.stl`:
the artwork's surface in the part's adjusted frame, on the nominal
cylinder or plane with no offset, subdivided so a wrap follows its
cylinder to within the part's own tessellation precision (ADR-120). Its
currency is **separate** from the solid's: its tracked set is the node's
`files` together with the artwork file, and the artwork is deliberately
not in `node.files`, so editing the drawing rebuilds only the decal
while the STL, the BREP, the `.scad` and every ancestor stay current.
The pass runs in `_prepare` AFTER and OUTSIDE the solid's skip decision,
each marking guarded by the same `_up_to_date` predicate and the same
`_artifact_recipe` hook the solid uses, so a lost decal always comes
back and costs no render — the one place the sheet leaf's DXF is not the
model, since that file IS derived from the rendered profile and a
marking never is. The artifact records the recipe
`marking-svg-v1:<tolerance>`, because a part that declares no
`linear_deflection` is meshed at a framework default that lives in no
project file. Unlike the `.brep`, a marking is NAMED by the published
document, so the sweep spares it by reference and removes the artifact
of a declaration that was deleted.

Every `import(file = …)` the framework writes into a generated `.scad` is
anchored on that same build directory — the directory the artifact layout
mirrors the source tree under, whichever node ends up importing it — so a
leaf declared in `sim/` is always spelled `sim/parts-Leaf-….stl` inside the
assembled tree, agreeing with how the published document already names
that artifact. A node re-anchors that path onto its OWN build directory
only when it writes its OWN `.scad`, since one assembled child tree is
inlined into more than one `.scad` file at more than one depth and no
single string is correct in two directories; a parent's `.scad` therefore
always resolves the artifact it imports, whatever package it is declared
in relative to the part it places (ADR-116). Re-anchoring is a pure
function over the core's own description (`presentation.reanchored`): it
rewrites `ArtifactImport` paths only, shares every other node and never
enters authored geometry, so a project's own `import_stl` stays as written
(ADR-172).

Loading a node also **binds its declared driver defaults** across the
tree by qualified id, before the first render (ADR-056 stage 3a), so a
driver-declaring project builds, tests, and serves through the CLI
without restating its declarations in `__init__`. A tree that declares
no driver is left strictly alone — not bound, not even walked, since
the walk renders — so a driverless project loads exactly as it always
did. The binding lives in the loader, which may import
`machinome/simulation/`; the node layer never does, and a hook there
for the simulation layer to register into would hide that dependency
rather than place it.

Project-local source execution belongs to one request-local **source
generation** (ADR-084). The loader observes and coherently reads the selected
entry/facade and every project module before executing its bytes, then requires
an uncached post-load identity match; it does not trust timestamp-and-size
`.pyc` validity. Late imports join the same handshake while external packages
keep Python's ordinary import behavior. Artifact-producing phases share one
distinct-path source census internally and compare fresh uncached observations
at their boundaries. Assembly seals the recursively discovered Python and
foreign SCAD/JS/STL/STEP contributors; later retained passes, asynchronous
renderer waits and publication must still match that generation. A missing,
replaced, retargeted, newly selected or changed contributor returns
`SOURCE_CHANGED` before a stale document can be published.

STL generation is asynchronous only at an actual OpenSCAD backend:
`StlRenderStart` carries that spawned process, PID lock files guard concurrency,
and `build_stls()` loops until nothing is stale. B-rep and imported producers
run natively; mesh fusion unions current child meshes through the mesh
engine in dependency order. The metadata-only currency path is
**artifact mtime equality plus source-set fingerprint equality** — generated
files are back-dated with `os.utime` to the max source mtime (ADR-006), and a
sidecar records path, filesystem identity, size, mtime, and change time for
every member of `node.files` (ADR-081): the node's own source
plus its project-local import closure, unioned upward from children
(ADR-033) — and, for an imported mesh, the closure of the wrapper module
that declares it as well, since the mesh file has no imports of its own to
walk and the wrapper is where its geometry-affecting code lives (ADR-055).
Both sides of that equality are integer nanoseconds
(`st_mtime_ns`, `os.utime(ns=…)`), so the back-date is a fixed point at
whatever resolution the filesystem stores — a float stamp is not, and on a
millisecond-resolution filesystem it left every artifact permanently stale
and this loop non-terminating (ADR-050).

A producer recipe mismatch is first a hard cache miss for artifacts whose
production semantics changed; mesh fusion includes child recipes so nested
caches migrate. A timestamp or fingerprint mismatch then invokes the node-scoped content digest
(ADR-060/071/102/182). Equal content restamps the artifact and refreshes the sidecar
without rendering, which preserves cheap clone, checkout, relocation, and
sibling-only changes. A sidecar says which rule wrote it: a record of the
earlier rule verifies once against that rule's own digest and, when it
leaves out nothing the current rule retains, is re-recorded under the
current one without rendering (ADR-186); a legacy digest-only sidecar
follows the same path. Settled checks stat tracked files and read the
sidecar, but never read source contents or parse Python.

OpenSCAD availability is resolved once per process, at the first operation
that actually requires it (ADR-046/102), by the binary contract
`machinome.node.openscad.binary` (ADR-177). A family leaf's STL rendering,
Solid2 symbolic-value evaluation, and the OpenSCAD snapshot renderer are the
complete requiring set. A missing binary
raises one actionable error naming the operation and remedy before subprocess
launch; an all-B-rep build never performs the check.

A rigid, optimizing **leaf** whose artifacts are current assembles by
importing its STL — `render()` and `present()` never run (ADR-033), so
the check happens before the expensive work rather than after it.
Internal nodes always prepare: their file set is the union of their
children's and is only known by walking them. Native adapter materializers —
CadQuery, build123d, sheet, JSCAD and imported STL — carry the same guard for
nodes that opt out of optimization. A flexible leaf
carries it per binding: mtime equality decides *source* currency within one
binding exactly as elsewhere, and a different binding is a different file
rather than a question mtime is asked and cannot answer (ADR-057).

`machinome build` and the watchdog-driven development loop start one builder per
sealed source generation (ADR-084, amending ADR-067). Every child still starts
from a **fresh interpreter**, never a fork of the command process: parent model
resolution may initialize OCCT's OpenMP team, whose bookkeeping a fork would
inherit without its threads and then deadlock on parallel tessellation. A fresh
child receives a module-level target and plain reconstructable values. Within
one stable generation it retains the same loaded root and complete assembly
across all sequential artifact passes; source change or failure ends reuse of
that tree, so the next build attempt again has fresh native and module state.
A failed development reload writes `errors.json`, releases the build lock and
performs no more geometry while that same child remains solely as a recovery
watch over known source locations and the broad Python area; repair ends it
`SOURCE_CHANGED`. Candidate
builds publish `viewer.json` with the versioned `machinome-export` tree
schema, linked node names, per-node `mtime`, and build-root-relative model
paths, so private NodeAPI consumers can serve a completed build without
loading project Python (ADR-031/034). Sharing that schema marker with export
does not make a build publication portable: it copies no meshes and retains
its private `viewer.json` document boundary.

SCAD publication is the OpenSCAD writer's (ADR-177). Rigid base SCAD may be
reused within one source generation only when the canonical path's
*currently published* full timestamp/digest/fingerprint identity matches,
which the generation records (`has_published`, `remember_published`); every
other request is compared and atomically published at once
(`currency.publish_text`). ADR-086's assembly-phase coalescing went with its
one producer, an assembly's `.scad` no build writes since ADR-173: the assembly
phase checkpoints as every phase does.

Artifacts write directly into one ordinary build directory. Each artifact is
written to a temporary sibling and replaced with `os.replace`; OpenSCAD renders
to a temporary STL and publishes it only on completion. `viewer.json` is the
manifest and is written last, so it never names a partial artifact; a later
sweep removes files it no longer names. A build whose artifacts are all current
still republishes that manifest when it no longer matches the model, since the
pass that renders an artifact exits before writing the document. The project
lock serializes builders, while readers remain lock-free. This intentionally
permits a mixed model during a build and a failed build can leave partial new
work, but no reader sees a torn file (ADR-038, reversing ADR-030 and
superseding ADR-032). Errors go to an atomically written `errors.json` in the
build dir — file-based IPC, no broker
(ADR-018). A broken initial build kills develop; a broken reload waits outside
the lock for a relevant repair, then exits `SOURCE_CHANGED` so the supervisor
starts a fresh child and source generation.

A B-rep rigid node has a private `.brep` beside its `.stl` (ADR-044). Both
must match the node mtime for the build to be current; the BREP is spared by
the artifact sweep but is never named in a viewer or export document. That
freshness rule is why a flexible leaf persists no B-rep geometry at all: the
`.brep` requirement is scoped to nodes that are both rigid and B-rep, the
sweep spares `.brep` files unconditionally by extension so per-binding ones
could never be collected, and nothing reads them anyway — the B-rep
composition path fuses the shapes children *return*, and a fusion refuses a
flexible child (ADR-057). An
all-B-rep fusion is the exception to the subprocess protocol: it writes its
BREP and tessellates its fused shape synchronously in process (ADR-045).
Every B-rep artifact's STL, a leaf's or a fusion's, is written without the
zero-area triangles OCCT's mesher emits, so the mesh engine's edge pairing
sees only the surface (ADR-074). The tessellation itself is at whatever
`linear_deflection` (mm) and `angular_deflection` (rad) a `BrepLeafNode`
or `FusionNode` subclass declares as a class attribute — 0.1 and 0.1,
the framework's historical values, when it declares neither — read and
validated once, immediately before each write (ADR-077). Precision is
not artifact identity and rides the node's own source set instead
(ADR-071), so redeclaring it rewrites the same `.stl` in place; the
`.brep` and `shape()` are unaffected, and a fusion's declaration shapes
only its own fused solid, never a child's.

The artifact sweep learns one thing from the tree rather than from the
document: which files a node keeps. A file is kept by declaration, not by
kind — every path a node of the published tree lists in `kept_artifacts()`,
with its currency record — and every other unreferenced file is removed when
the document changes. A **transient** artifact, one its writer published for
one process's own use and marked so in its currency record
(`currency.record(..., transient=True)`, read by `recorded_transient`), never
survives a successful build: it is removed with its record also by a build
that republishes an unchanged document, which removes nothing else. The root
`.scad` the OpenSCAD snapshot renderer writes is published transient unless
the root keeps it, so an interrupted snapshot's goes with the next build. No
rule of the sweep names a kind. No build composes a presentation, so no
flexible leaf's per-binding snapshot is referenced and the next
document-changing build removes those an `assemble()` left (ADR-057, ADR-173,
ADR-177).

Publication enforces build mechanics and model validity, not project-selected
geometry contracts. It therefore does not count STL components or invoke
whole-solid connectivity assertions. The incomplete-render guard remains: a
manifest may not name a rigid artifact that has not been written, independently
of any geometric test (ADR-039, amended 2026-08-10).

### CLI (BUILD · spec `cli`)

`solid <command> <path>` — command-first grammar since 0.4, with an
exit-2 migration guard for the old order (ADR-024). Commands are a
duck-typed registry naming where each lives: `build`, `develop`, `test`,
`snapshot`, `new` (offline scaffold), `export`, `viewer`, `models`,
`import-step`, `vet`. An entry also names the one module a command needs
beyond its implementation, when its kernel is an extra (ADR-168):
`import-step` names `machinome.node.step`, which dispatching imports before
the command parses; when it refuses for an absent kernel the CLI writes
`Error: machinome import-step needs the step extra: <refusal>` and exits 1.
The help path imports no such module, so every command is listed with or
without its extra.
An installed package may add a command through the entry-point group
`machinome.commands`, `name = "package.module:Class"`, a class meeting the
table's contract with `needs_node` declared (ADR-189). The command is the
first argument that is not an option; the group is read only when that
argument is not a framework command, so a framework command's dispatch
reads no entry point, and the guard, the help and an unknown name's error
read the union. A framework name is never taken; a name two packages
declare runs neither; an absent extra is answered by it, an unmet contract
refused, other failures propagate, and the help lists each as unavailable.
The first is `machinome movie`, from the repository's distribution
`machinome-movie` (ADR-191); `machinome skills`, from the repository's
distribution `machinome-skills`, is the second (ADR-190); `machinome
studio`, from the repository's distribution `machinome-studio`, is the
third (ADR-193).
`models` lists a project's models from the manifest and their build
directories alone — `unbuilt`, `published` or `failed` — as text or
`--json`, importing no project code; `build --all` and `test --all` walk
every declared model in order and never stop at a failing one (ADR-119).
`vet` checks statically that a project stays inside the machinome
universe — a versioned declaration shipped as `machinome/vet/universe.toml`
— reading project files as bytes through the kernel-free
`machinome.manifest` and importing no project code, no node module and no
kernel; it is a static check, not a sandbox, and the reads it admits are
bounded by the runtime, declared sources by the adapters, which refuse at
construction a source whose real path leaves its project (ADR-149).
Every command
that loads a node takes `--set name=value`, registered once beside the
shared reference positional: the loader parses each value by the root's
declared kind and constructs the root with the overrides, the develop
loop carries them into every builder it starts, and an unknown or derived
name fails listing what is settable (ADR-062). `machinome snapshot` alone also
takes `--drive NAME=VALUE`, repeatable, which binds a declared DRIVER by
its qualified id through `set_state` before the node is keyframed and
assembled — a driver is not a parameter, and under a running root the
image is the untimed rest pose at those values. A name that is no
declared driver fails listing the drivers the tree publishes; a joint
coordinate of a running root is refused by name, because with no run to
own it the enumeration that binding runs would recompute it from the
drivers and discard the value. A non-zero `--time` on a running root is
refused too: elapsed seconds never wrap, so there is no timeline to be a
position on (ADR-110). Only the invoked
command's module is imported, the node package imports no backend (its root
exports nothing, ADR-181) and the simulation package resolves its exports on
first access, so a command pays for the backends it uses and not for the rest
(ADR-059) — `machinome viewer` answers from the web viewer's report,
asked through the seam of viewers, loading no server, capture or browser
driver (ADR-194). Top-level `-h` is the exception: it renders every command's
docstring, so it loads them all, the contributed ones included. The test framework defers the B-rep stack
through the B-rep engine seam (ADR-161): its B-rep path resolves the engine
at the first B-rep comparison and calls each engine operation, and each memo
of `machinome.brep_cache`, as an attribute of its defining module at the
moment of the call, so a name patched where it is defined is honoured and
`machinome.test` binds none of them. A mesh-only project runs its whole
suite without importing cadquery, OCP or the engine. Snapshot has an explicit viewer choice
(ADR-021/041/046/194): `--viewer <name>`, else the project's `viewer` under
`[tool.machinome]`, else the OpenSCAD viewer, the external-tool default with
xvfb fallback, whether or not the browser viewer is installed; the `web`
viewer stages the node and photographs it in sandboxed headless Chromium, in
the command's process, to produce a true-alpha PNG. The command reaches
either through the seam `machinome.viewer` and names neither: the viewer
presents the posed root inside the build lock, captures it after, and
withdraws what it presented. The options a viewer does not honour are
rejected rather than ignored or substituted, and `--renderer` is refused
naming `--viewer`. The OpenSCAD viewer obtains the SCAD it draws on demand: it
requires the OpenSCAD engine before the node is loaded, writes the root's
`.scad` for the snapshot's pose inside the build lock, and removes it once
OpenSCAD has read it, succeeded or failed; the web viewer reads no SCAD
(ADR-173). If the default OpenSCAD viewer or the engine is unavailable, the command
names `--viewer web` but does not select it silently; if the viewer is
not installed, `--viewer web` names the `viewer` extra. Under
`--viewer openscad`, every warning, error or deprecation line OpenSCAD
reports on either stream reaches the operator's log rather than only the
debug stream, and a line reporting it could not open an imported file
fails the command — naming the missing file and the `.scad` that imported
it, exiting non-zero, and leaving no image behind — rather than reporting
success over a picture with the part silently missing (ADR-116). `./.env`
is read with
`setdefault` semantics (real environment wins), carrying
`MACHINOME_PORT` / `MACHINOME_FRONTEND_PORT` / `SOLID_BUILD_DIR`.

### Test framework (TEST-FRAMEWORK · spec `test-framework`)

Test-driven CAD is the framework's reason to exist: contracts about
geometry, checked on the real meshes. Tests live in companion files or
on the node via `TestCaseMixin` (ADR-010), run by `machinome test` — which
builds first, then runs `test_` methods per declared animation instant
(`@testing_instant` / `@testing_steps`, ADR-011) with operation
checkpoints restored between instants. The restore is by CONTENT, so an
operation a test leaked anywhere in a child's list is reverted — and
then, for every joint that child declares, RE-PLACED from the
coordinates it holds (ADR-114): cleared if any is unbound, placed
otherwise, through the same seam `CoordinateDelivery`'s own rollback of
a refused `set_state` uses. This is what keeps a child's placement and
its coordinates from disagreeing across a test boundary — including a
child a running simulation posed, whose own placement the content
restore alone cannot make consistent again. Only `node.children` are
checkpointed and re-placed this way; a joint the node under test
declares on itself is neither. A method's verdict is not only pass or
fail: `self.skipTest`/`unittest`'s skip decorations report it SKIPPED
(counted as neither, the unit of a skip being the animation instant, and
never overwriting a real failure's traceback), and
`@unittest.expectedFailure` reports it an EXPECTED FAILURE when it
raises or an UNEXPECTED SUCCESS — which fails the run — when it does not
(ADR-118), and an exception from its `setUp` or its class's `setUpClass`
reports it an ERROR — which fails the run, and the run goes on to the
next test. A failure is reported at its first failing instant, named.

Collision assertions (ADR-009/044) select the strongest shared representation
the run allows: intersection-volume and connectivity questions use placed
B-rep shapes when both operands have B-rep geometry and retain trimesh and the
mesh engine for mixed or mesh pairs. Which engine a run compares on is the
run's property, not the model's (ADR-073, named by ADR-180): `machinome test`
resolves one comparison policy — `--brep`/`--mesh`, else `SOLID_TEST_ENGINE`
from the project's ignored `.env`, else the B-rep engine; the former variable
is refused when set — and a run on the mesh engine answers every one of those
questions on meshes, reads no `shape()`, applies one run-wide volume epsilon
to every engine verdict after the memo is read, and labels itself before the
first build and on its summary line. The B-rep run is unchanged, `node.brep`
still reports the geometry's capability, and the build does not depend on
the run's engine. That selection reaches the placement step too (ADR-052): a solid is
placed into the spatial index from its cached bounds alone, and its
mesh-engine solid is built only when a comparison really reads it, so an all-B-rep assembly
builds none and needs no mesh engine. Distance and containment assertions
remain mesh-sampled. This includes the
**paired kinematic fit contract** (ADR-025): `assertBlockedBeyond` +
`assertFreeWithin` perturb a part along its working degree of freedom
(rotational `axis=` or translational `along=`, injected before every
operation of the node so the direction is the node's own and all of its
rotations carry it, ADR-075; always restored) — fit is certified only by the
pair. `volume_epsilon` separates real interference from boolean noise,
with a deliberately strict default: a flush contact that is non-empty
at exactly 0.0 mm³ **is** a foul until the test opts into an epsilon.

The shared intersection path (ADR-029/044) caches one mesh-engine solid per
strong artifact observation — canonical path, device, inode, size,
nanosecond mtime and change time — built by the engine at the first mesh
read and judged there by the engine's own `fault` (ADR-074): a mesh the
engine refuses raises by file name with the engine's word for the fault,
a mesh trimesh doubts and the engine accepts is compared, and selection,
the broad phase and the B-rep path never judge a mesh at all. It culls
provably disjoint pairs with a conservative world-AABB broad-phase of its
own — always world axis here,
whatever indexing frame the whole-assembly interference index below may
have chosen for its own candidates (ADR-091) — and reads
the engine's `is_empty` and `volume` straight off solids it placed lazily
(`placed_solid`) — verdict-identical to the naive mesh path. The core
holds every mesh solid as an opaque handle and asks the mesh engine for each
construction, admission, placement, Boolean, measurement and read-back,
looked up on the provider at the moment of the call (ADR-176);
`assertJoined`'s union of meshes and the `.mesh` fallback run the same steps
through the engine rather than through `trimesh.boolean`, so no core path
reaches `manifold3d` but the provider. B-rep pairs share the same
world-AABB
broad phase, then a second exact-negative tier (ADR-092) may decide the
pair empty before any boolean: each solid's face boxes (the engine's
`face_bounds`, `BRepBndLib.Add_s(face, box, False)`, a pure function of the
parametric surface, cached once per shape identity by `brep_cache`) are compared
in one solid's own
frame, enlarging only the other solid's boxes by a fixed margin, and if
none meet, a containment guard — the engine's `mutually_outside`: one
representative vertex of every solid of each shape classified against every
solid of the other, in both directions — tells a genuinely disjoint pair
from one solid wholly inside
another before reporting it empty; disjoint face boxes alone are never
by themselves a verdict, because two closed solids with disjoint
boundaries may still be nested rather than separate. Anything the tier
cannot prove — a faceless or solid-less shape, a vertex-less solid, a
non-finite relative placement, or any classification that is not
strictly outside — falls through to OCCT common exactly as before, and
flush contact still reaches the kernel because touching face boxes count
as meeting, and interpret "contains no solid" as empty there; kernel
failure raises and never falls back. `volume_epsilon` is
ignored with a warning when every comparison in a call was on B-rep geometry.
After an OCCT common reports no solids, the shared B-rep path makes one
bounded, independent native section/classifier check. A zero-tolerance
point classified inside both solids and separated from every boundary face
by more than that face's native tolerance, whose six axis neighbours at half
its smaller face distance in the two solids are classified inside both too,
contradicts that empty Boolean and
raises an inconsistency instead of returning clearance or inferring a
volume. No face lies within that distance, so a neighbour classified
outside proves a reading wrong, and that candidate is skipped while the
search goes on; a failed section or indeterminate classification likewise refuses
the clearance verdict. At each point the operand with fewer faces is
classified first; for a point inside it, each solid's nearest boundary point
is found face by face in ascending lower bound (face box, and the plane or
cylinder a face lies in), one extrema per face visited, and its face normal
or two-faced edge's normals give the side, so a point outside, or on the
boundary of, every solid of either operand is skipped without being put to
the other operand's classifiers; a side reading never makes a point count.
Native face tolerance qualifies only the witness,
never an existing positive common. This is a one-way witness search, not a proof that
all unwitnessed empty commons are true empties. Ordinary face/edge
contacts and nonempty native commons retain their existing semantics
(ADR-142).
Framework-owned native Common and Fuse, and the empty-common witness's
Section, receive call-local deep copies of both operands before using OCCT's
default operation mode. The caller-owned source and placed input B-reps remain
reusable by subsequent B-rep comparisons; the copies do not enter the retained
shape caches (ADR-143). OCCT's nominal non-destructive mode is not used: it
made a valid Curta fresh-input common invalid. Copy failure remains a named
refusal, never a shared-input, mesh, or fuzzy fallback.

Verdicts are memoized within a run (ADR-070, amended by ADR-090) and kept
between runs (ADR-156). The
identity of an intersection question is `(both geometry identities,
evaluation path, the run's placement quantum, the relative rigid placement
quantised to it)` — the relative matrix `inv(M1) @ M2` divided by the
quantum and rounded to integer cell indices, so a pair carried together by a
shared parent is the same question even though composing the parent's
placement through each child's own chain leaves float noise between the two
matrices, while a pair that genuinely moved relative to each other is not.
The quantum is a stated property of the run (`placement_quantum`,
`--placement-quantum`, `SOLID_TEST_PLACEMENT_QUANTUM`), resolved and
validated before the engine is chosen and carried by both engines' policies;
its default of 1e-9 mm merges only placements IEEE 754 arithmetic could not
have told apart in the first place, and `0` restores the exact-bytes key
ADR-070 specified. This is a judgement about arithmetic noise, not about
material: deciding that two placements differing by a real, INTENDED amount
are one question stays the judgement `volume_epsilon` exists to leave with
the project, and remains untouched by the quantum. B-rep and mesh entries
never serve one another, a node with no file identity is never cached, a
relative matrix carrying a non-finite entry is never cached either, and
entries are evicted when a geometry identity changes, on the same discipline
as the mesh-solid cache.
Under `machinome test --jobs N` the whole-assembly interference assertion
hands the booleans neither tier nor memo settles to processes of its own
(`machinome._pair_workers`, started clean as builds are), several at a time;
they answer raw verdicts and the run keeps them (ADR-213).
Beneath that in-process memo sits a persistent tier, consulted only at an
in-process miss: the project's verdict store, the directory `.verdicts` at
the top of the build root the testing process resolves (the anchored root,
so every declared model of a project shares one store; else an absolute
`SOLID_BUILD_DIR`; else `SOLID_BUILD_DIR` under the project root above the
working directory, and no store at all when there is none). A kept question
is identified by state, never by a path or a time: the same key with each
identity replaced by a persistent one — the SHA-256 of the artifact bytes
the compared geometry was READ from (the BREP whose load `cached_shape`
observed coherently, or the STL whose observation keyed the mesh-engine
solid), or a
flexible leaf's state identity — and bound to a STAMP of the store format,
the machinome version, every Python source of the running package, the
installed versions of `cadquery-ocp`, `cadquery`, `trimesh` and `molejo`,
and the platform, read from metadata inside the stamp function and never by
importing a kernel. A mesh verdict's key carries as well the name and
version the resolved mesh engine reports of itself (`identity`, ADR-176), so
a `manifold3d` upgrade starts the mesh verdicts afresh and not the B-rep
ones; a B-rep verdict's key carries none, and a mesh question whose
engine cannot name its version is computed without being kept. The store
keeps raw verdicts (emptiness, volume bits, which engine) as immutable
checksummed segments published by atomic rename and merged on read, so
concurrent runs need no lock; a reader that finds a listed segment gone
lists once more, because compaction
publishes its merged segment before deleting the inputs; the store is
bounded and evicts foreign stamps first, then its least recently used
records. The builder's sweep spares `.verdicts` by location, its name taken
from `machinome._artifact`. The run switch is `verdict_store`
(`--verdict-store` / `--no-verdict-store`, `SOLID_TEST_VERDICT_STORE`), on
by default, silent when on and named on the summary line when off. The
failure direction is a miss: an identity that cannot be made persistent, a
file changed since it was read, a foreign stamp, or a corrupt, unreadable
or unwritable store computes exactly as a run without a store would, and
the store never raises into an assertion.
Bounding boxes, and the per-face bounding boxes the B-rep-only face-box
tier above reads, share those stable geometry identities. B-rep placements use a
512-entry LRU keyed by stable shape identity and the exact placement-matrix
bytes, with no rounding; eviction merely recomputes the same placement and a
new managed `machinome test` run starts empty. A stock `FlexibleNode` keeps a
separate 64-entry LRU of evaluated mesh, bounds and mesh-engine solids keyed by
its full source identity, canonical structural identity, exact binding and
serialized shape specification. That cache keeps geometry, never verdicts.
A flexible leaf's verdicts are memoized in both tiers under its STATE
identity, taken from the same coherent snapshot the geometry comes from:
technology, defining module, project-relative source digest, full
structural identity, exact bound values and spec digest — the geometry key
without its absolute source path and source fingerprint. On the B-rep path
the leaf records that identity beside the solid its per-instance
last-binding memo built, so a key always names the geometry compared. A
subclass that overrides the stock evaluation seam a comparison reads
(`base_mesh` on the mesh path, `shape` on the B-rep path), or whose
sources cannot be read, is conservatively uncached in both tiers.

The root-level integrity boundary is the first rigid node on every branch
(ADR-039/040). Connectivity is deliberately solid-local.
`assertNoDisconnectedSolids(node)` explicitly checks that every printed solid
in a selected subtree is one connected body; it reads each topmost rigid
node's local STL. `assertNoSolidInterference(node)` is its world-space
assembly complement: zero or one selected solid passes without geometry work;
otherwise the whole-assembly index takes its conservative bounds in a chosen
INDEXING FRAME (ADR-091) — the world frame, or the placement frame of one of
the assembly's `_INDEXING_FRAME_CANDIDATES` largest topmost solids by
local-bounds diagonal, whichever scores the smallest total (padded) box
volume, ties resolved to the earliest candidate with world first. A bound
taken in a non-world frame is enlarged by a fixed absolute margin
(`_INDEXING_FRAME_MARGIN`) absorbing the extra inversion and matrix product
the frame change costs in float residue, so a flush-contact pair does not
fall through it; world boxes are never padded, so an assembly that gains
nothing from the choice is indexed exactly as it is today. The choice can
only change which candidate pairs are emitted, never a verdict — a bound
taken in any invertible frame remains a superset of the solid's placed
geometry expressed in that frame, so box disjointness in one common frame
stays a necessary condition for intersection whichever frame was chosen.
Given that box list, a sweep-and-prune index estimates interval pressure on
X, Y and Z, chooses the least-pressure axis (X, then Y, then Z on ties), and
emits the potentially interacting pairs in the historical X-order before each
is settled by an exact same-engine
intersection — the sole verification path, with no whole-assembly measurement.
Exact zero-volume boundary contact passes, every positive candidate volume
fails, and no public volume epsilon or private numerical tolerance is exposed.
A finite negative mesh candidate also passes this assembly-only decision:
it does not report positive shared material. The raw engine emptiness and
signed volume remain intact for strict pairwise and fit assertions, whose
non-empty contact still fouls. Non-finite candidate volumes still fail, and
B-rep candidate decisions are unchanged. The candidate's
existing representation tag carries this distinction even in a mixed assembly.
Correctness rests on the broad phase being complete in whichever frame it
indexed, which is proved by
framework tests rather than re-checked at runtime (ADR-040). Up to 8,192
accepted candidates are buffered to restore that order; at the cap the buffer
is discarded and the original streaming X sweep is used, preserving bounded
memory and the same candidate set. The old all-leaf
`assertNoPairwiseIntersections` sweep remains deprecated and
behavior-compatible.

`assertAssemblySupported(node, gravity=(0, 0, -1), max_drop=1.0, ground=None,
supports=None, stability_margin=0.0)` asks the physical inverse over the same
selection and the same
placement (ADR-048): not whether two parts share material, but whether any part
is floating. A solid is directly supported by another when, displaced by
`max_drop` along the normalized gravity vector — one world-frame translation
folded into the placement matrix — it intersects that solid with positive
volume; zero-volume contact after the drop is not a hold. Those edges form a
support graph, seeded by the solids within `max_drop` of the assembly's
furthest extent along gravity (or by an explicit `ground`, resolved up from a
feature or down through an assembly), and groundedness propagates from
supporter to supported, so a mutual-lean cycle is grounded exactly when a
member reaches ground. `supports=[(supported, supporter), ...]` declares holds
the drop cannot prove — press fits, glue, friction — without grounding
anything by itself. This assertion's own boxes stay world-axis always, never
in an indexing frame chosen for the interference assertion above, because
gravity is a world-frame fact (ADR-048) and a projection along it is only
meaningful in that frame. The broad phase is the same sweep-and-prune, run over the
displaced and placed boxes at once so an emitted cross-half pair is exactly a
directed overlap; B-rep pairs still route to the B-rep engine. Zero or one selected
solid passes without geometry work; a zero `gravity`, a non-positive
`max_drop`, a negative `stability_margin`, and an unresolvable
`ground`/`supports` entry are loud errors.

When reachability holds, a second phase proves frictionless static equilibrium
(ADR-049): that push-only normal forces over the detected interfaces balance
every non-anchored solid's weight and its torque about its own centre of mass,
decided by one deterministic `scipy.optimize.linprog` HiGHS solve of the
L1-relaxed feasibility program. Its constraint matrix is assembled sparsely:
each contact or declared wrench contributes only to its affected solid rows,
per-cell contributions are accumulated in the historical deterministic order,
and CSR identity and horizontal blocks preserve the same equations and
diagnostics without allocating the dense mostly-zero matrix. Interfaces are extracted by meshing each
displaced intersection and classifying its faces to the supporter's boundary by
nearest surface, so contact points and normals sit on the supporter's real,
undisplaced surface; gravity-perpendicular faces are discarded as walls the
displacement drove into. Detection runs the drop sweep and a symmetric lift
sweep through the same broad phase, the lift contributing contacts only so a
snug hole's upper wall can complete a couple, never support-graph edges.
Contact extraction and mass properties (placed facets, uniform unit density, so
weight is volume) are on meshes even for B-rep pairs, whose edge existence
still routes to the B-rep engine. With `ground=None` a virtual floor slab in the gravity
frame is the sole anchored body, so a default seed must balance on its real
footprint; an explicit `ground` anchors exactly the resolved solids and no
floor exists. A declared `supports` edge carries a free six-component wrench.
`stability_margin` shrinks each patch toward its centroid first. The failure
names each unbalanced solid and whether force or torque does not close, and
points at `supports=`. The assertion now claims support reachability, force
balance, torque balance and toppling over the detected contacts; friction,
adhesion, purely lateral wall reactions, single-solid floor toppling and
dynamics remain outside it.

All three integrity assertions run only when ordinary project test source
calls them. `machinome new` declares the connectivity and interference pair as two
counted companion tests; non-test commands do not load that companion. `assertJoined(a, b,
min_weld_volume=...)` checks the separate pairwise claim that two named
features meet directly. It composes operations only below their enclosing
topmost rigid node, excluding whole-solid placement and every animated
ancestor. That frame is meaningful only within one part, so the assertion
refuses a pair drawn from two different solids instead of comparing them at
their own origins. Collision remains world-framed and time-dependent.

### Viewers (VIEWER-WEB · specs `viewer-seam`, `viewer-distribution`, `cli`)

Viewers are providers behind one seam, chosen by name (ADR-194). The core's
`machinome/viewer/__init__.py` declares the contract: the integer
`CONTRACT`, the operations a viewer may offer (`present`, `capture`,
`serve`, `embed`) as Protocols, the viewers it knows with the extra that
installs each, each operation's default viewer, and the refusals — an
absent viewer by its extra, an unknown name, a provider of another contract,
an operation a viewer lacks — of which none substitutes a viewer. A viewer
is resolved by importing `machinome.viewer.<name>`, a portion of the seam's
path shipped by its own distribution (`machinome._namespace_portions`), and
nothing else: no entry point is read. A command chooses by `--viewer`, else
the project's `[tool.machinome] viewer`, else the operation's default; no
availability is consulted. The seam imports the standard library and
`machinome.extras` alone, and each provider imports its machinery only when
an operation is called.

The browser viewer is the repository's distribution `machinome-viewer` at
`packages/machinome-viewer/`, the package `machinome.viewer.web`, the web
provider, offering the four operations, numbered with the framework and
installed through the `viewer` extra (ADR-103, ADR-188, ADR-194); the
framework is complete for non-interactive use without it. The OpenSCAD
viewer is the distribution `machinome-viewer-openscad` at
`packages/machinome-viewer-openscad/`, the package
`machinome.viewer.openscad`, offering `present` and `capture` over the
OpenSCAD node family's writer and binary, installed by `viewer-openscad`
and by the `openscad` and `solid2` extras; it is the default fixed-pose
snapshot viewer, not an interactive one. `machinome viewer`, `machinome
export`, the Sphinx directive, the manual's configuration, the films and the
builder's readability warning ask the web viewer through the seam for its
report, its files and the document versions it reads, and name one remedy
when it is absent. Before ADR-194 the framework found the viewer through an
entry point and ran it as a separate process (ADR-068); the one licence
removed the reason for that boundary. `machinome viewer` is also the
viewer's command: with no verb it prints the web viewer's report, and its
verbs `describe`, `serve` and `capture` ask the viewer their `--viewer`
names, `web` by default and never the project's, for the operation each
needs (`embed`, `serve`, `capture` of a published document), refusing by
name a viewer that lacks it; `capture` hands the viewer the camera's parts
in the seam's request. The viewer's distribution installs no command of its
own: its console script `machinome-viewer`, the second program of the set
until 0.9, is removed, and `python -m machinome.viewer.web` runs `machinome
viewer` with the same parser (ADR-196).

`machinome develop` asks the chosen viewer to serve, by default the web
viewer, and fails before starting development processes with the
`viewer`-extra remedy when its package is absent, or naming the viewer when
it does not serve; `--web` remains an explicit spelling of the default, and
`--no-web` runs the builder watch loop without resolving a viewer. The web
viewer serves the project's atomically published build directory in a thread
of the command's process, on a port it binds before the builder starts, and
after each completed build the session sends `reload` on every open page's
socket, which stays open; the reload channel's "greet a connecting browser
with `reload`" contract is unchanged. The
server, the development page, the bundle routes and the reload and
build-error surfaces are specified in the viewer's `development-server`
capability; how the widget renders — tree traversal, world-matrix
composition, expression evaluation, animation, targeted in-place updates —
in its `viewer-package` capability. Those decisions (ADR-012/013/014/027/
035/036/037/042) are kept in the viewer's own decision log,
`packages/machinome-viewer/workflow/adrs/`, under their original numbers.

The web viewer's `present` (`machinome/viewer/web/stage.py`) holds the half
that knows what a node is, from what the core offers it: it
renders any stale artifact of the photographed node, serializes that node's
tree into a temporary sibling and copies each artifact from the same pinned,
strongly observed snapshot used for its piece facts, all while the snapshot
command holds the project build lock. It validates the observation after each
copy; the command then releases the lock and asks the viewer's `capture` to
photograph that pinned staging directory, in its own process, with the image
size, the animation instant and the camera resolved from OpenSCAD's syntax. It never
republishes or sweeps the build itself: the published document belongs to the
producer serving it, so a snapshot of one part leaves the rest of the project
intact. The viewer adds the bundle and a mount page, serves the directory on
an ephemeral loopback port and captures only the transparent canvas under
Chromium/SwiftShader; staging is removed after either success or failure
(ADR-041/068).

### Export and embedding (EXPORT · specs `export`, `sphinx-embedding`)

`machinome export` (ADR-020/034/035/042) emits a self-contained static artifact:
`manifest.json` (`format: machinome-export`, at the versioned tree-document
schema shared with `viewer.json` — `version: 2`, `3` when the tree holds a
flexible node, `4` when its expressions share a subexpression (ADR-080),
or `5`, `6`, `7`, `9` or `10` for a `Time.running()` root according to its laws,
and `8` for a tree declaring `State` (ADR-110/121/122/128); not a
portability claim),
deduplicated `models/*.stl`, and — copied from the installed viewer
package — a React-free three.js **widget** whose side-effect-free imperative core mounts a
published tree into a host and returns a lifecycle handle; its published entry
auto-mounts `data-machinome-widget` containers, animates `$t` client-side (play/
pause + timeline when animated), and honors `?t=`/`?autoplay=0`. The browser
global is `MachinomeViewer`, exposing API 20 in the matching 0.2.0 viewer
source and accepting document schemas 1–8. That package remains unpublished.
Running models are executed through `run()` and clocked models through
`machine()`; a host can check both the API and readable schemas before mounting.
The handle exposes immutable assembly metadata and host-controlled subtree
focus and visibility by root-relative name path. Those inspection controls are
session state: they neither mutate nor unload the published tree, and valid
paths survive targeted updates while removed paths are discarded.
Hosts may supply camera position/target, an up direction, and field of view;
the latter two retain Z-up/50° defaults when absent. OpenSCAD camera conversion
is isolated as pure math and supplies the browser renderer with eye, target,
up, and OpenSCAD's 22.5° perspective field of view (ADR-041).

A version 5 document whose tree declares at least one control also
carries a top-level `controls` table beside `instructions`: each entry's
kind, the part's node-name path, the instruction or the input it names
with the measured `per_unit`, and the gesture's geometry read off the
tree — the joint node's path, the coordinate's qualified id, the joint's
axis and the point it turns about, both in the joint node's own frame.
A TRANSLATIONAL or explicitly selected entry carries `operation_span`
last: the half-open pair of indices identifying that coordinate's own
placement inside the joint node's `operations`, derived from the slot
mark every placed operation carries (ADR-093, ADR-114) rather than from
searching an expression. Private block length and index marks also prove that
the selected placement is complete and ordered, not merely contiguous.
The gesture's frame is then the joint node's
parent's current world matrix composed with the operations AFTER that
block, so an inner joint's motion never turns an outer joint's line and
a sliding pivot travels with its rail; an entry inferred over a single
rotational joint carries no span and is byte-identical to the entry
published before spans existed, because a rotation carries its own axis
and its own pivot into themselves (ADR-117).
The table is ADDITIVE within version 5 (a consumer that ignores it still
drives the machine from the panel and still renders the truth), absent
when empty, and carries no expression, so it never enters the `bindings`
pass. The build's `viewer.json` and the export's `manifest.json` publish
it; the headless browser-snapshot capture does not, because it bakes one
instant and already publishes an empty `instructions` table.

A rigid node that declares markings carries a `markings` list in its
entry: one object per declared marking in declaration order, with the
marking's `name`, a `model` reference to its artifact under the same
portability rules and the same containment guard as the node's own
model, its `color`, and its own `mtime` — the marking's, so a consumer
that reloads on change sees a redrawn decal without the part appearing
to change. No placement is published: the artifact already holds the
artwork's surface in the part's own frame, so a consumer applies the
part's operations to it and no consumer reproduces the placement
arithmetic. A marking carries no `piece` and never enters the inventory:
a piece is one thing to print, and a decal is a surface the maker
applies. The list is ADDITIVE and moves no version — a marking adds no
solid and enters no operation, binding or program, so a document whose
tree declares no marking is byte-identical to the one published before
markings existed (ADR-120, the `piece` precedent of ADR-043).
`machinome export` copies each named marking under `models/` with an
ordinary atomic copy rather than through the piece inventory, which
serves only registered pieces; the browser-snapshot capture stages them
beside the models it links.

A node entry whose class declares layers (ADR-202) carries a `layers` list, the keys
it declares itself and not the ones it inherits, after `operations`; the
document's top level carries `layers`, one `{"key", "label"}` per distinct
layer in the order a depth-first walk of the published tree first meets it,
after `instructions` and `controls`. Both are gathered ONCE, in
`document_body` (`_publish_layers`): `serialize_node` leaves each entry's
declared `Layer` objects, and the one walk replaces them by their keys,
builds the table and refuses two different `Layer` objects of one key in one
tree, naming the key and the first node declaring each, so the build, the
export and the browser-snapshot capture cannot disagree and no call site
changes. Both keys are ABSENT where nothing is declared and move no version:
a document whose tree declares no layer is byte-identical to the one
published before layers existed, and a consumer that ignores them draws the
whole machine.

**A one-layer export** (`machinome export --layer KEY`, change
`export-one-layer`) is cut on the serialized whole tree inside `_write_export`,
after `serialize_node` and before `document_body`; nothing before that line
changes, so the whole tree is built, the program and the clocked machine are
compiled off it, and a whole export hands `serialize_node` the callbacks it
always did. With a key, `piece_id` returns a pending placeholder, the key is
checked against the whole tree's `layer_table` (the read-only half of
`_publish_layers`, so a key conflict is refused as in a whole export), and
`core/one_layer.py`, functions over dictionaries only, keeps the parts on the
layer, drops groups left empty, joins a group whose only child is a group
(names joined by ` · `, the inner node's operations then the outer's, the
inner colour unless unset, the larger `mtime`, both nodes' layers) and names
the root by the layer's label. A group a kept control names as its joint is
never the outer group of a join, so no `operation_span` changes; the controls
table only drops the entries of dropped parts and rewrites `part` and `joint`
to cut paths. Pieces are then registered for the kept parts in cut order, and
`models` and `markings` are restricted to the files a kept entry names, so a
dropped part is never read, counted, pinned or copied. Drivers, states,
instructions, program and clocked object stay whole and keep the whole
model's qualified ids. The top-level `layer` is producer-owned like `source`,
written before `root`, and the version is the one the cut content needs.

**An export records the revision it was made from** (ADR-158). Before it
builds, `export_node` asks Git at the node's project root (`project_root`,
the root the build directory is anchored on) for `rev-parse --verify HEAD`
and `status --porcelain --untracked-files=normal`, with
`GIT_OPTIONAL_LOCKS=0` so nothing in `.git` is rewritten, and appends
`source: {revision, dirty}` as the manifest's last key, `dirty` being
whether the status listed anything. Any failure — no work tree, no commit,
no `git` — leaves the key absent, silently, and the manifest byte-identical
to the one published before the record existed; a dirty tree is exported.
The key is producer-owned like `pieces`, written by the export alone (not
by `document_body`, so `viewer.json` and the browser snapshot do not carry
it), and ADDITIVE: it moves no version and the viewer reads nothing new.
This is the framework's only read of version control.

**The handle also drives the document** (ADR-056 stage 3b). A document
whose `drivers` table is non-empty loads and renders at the pose its
expressions evaluate to under the declared defaults; what is refused is
a document naming an id its own table does not declare, which has no
value to bind. The handle exposes `drivers()` and `instructions()`
verbatim, `driver(id)`/`setDriver(id, value)` in **native** driver
units (a `range` never clamps, and an unknown id fails loudly listing
the declared ones), `onDriverChange(fn)` — once per changed driver per
frame, synchronously on `setDriver`, returning an unsubscribe — and
`trigger(name)`, which converts the instruction's design-unit targets
through the driver table and ramps each target driver linearly from its
current value over the declared duration, returning `{done, cancel()}`.
Ramps advance on wall-clock elapsed time in the existing animation
loop: endpoints and duration are contract (integer dtypes are whole at
every frame and land exactly on target), intermediate values are
sampling, and a new trigger replaces an active ramp from where it
stands, as `Sim`'s programs do. Determinism stays with the Python
simulation; the client is an animation. Which operations recompute is
decided by the **free variables of their parsed expressions**, not by a
substring test: a driver change re-evaluates exactly the operations
naming it, `$t` operations keep animating from the time transport, and
a driver named `total` is never found inside a function name.

**The widget evaluates shape per frame the way it evaluates pose**
(ADR-057). It bundles molejo's JavaScript evaluator through the ADR-035
delivery path, and per flexible node parses its `params` once through the
existing expression cache, evaluates them in the existing scope (`$t` plus
the nested driver map), and hands the values to molejo. Buffers are
allocated by molejo's *first* evaluation — only that call can know the
counts, which the spec fixes — and every later binding refills the same
`Float32Array` in place, leaving the index untouched: no reallocation and
no topology change ever happens at frame rate. Gating is **one rule over
two dependency sets**: `touchedBy(free, changed)` decides both whether a
node's matrix recomputes, from its operations' free variables, and whether
its geometry does, from its `params`' — so a driver named by no `params`
expression costs a spring nothing and the two sets cannot drift into two
rules. The surface is shaded **flat**, which is a decision rather than a
default: molejo emits no normals, its mesh is indexed and shares rim
vertices between wall and caps so computed vertex normals would round the
rim, an STL arrives non-indexed and therefore already looks flat, and
skipping the pass spares O(V) work per driven frame. Two refusals stand in
the prepare phase, before the live tree is touched, so a rejected document
leaves the standing scene intact: a document version outside the accepted
set — `[1, 2, 3]` at this writing, and, once the paired viewer change
(ADR-080) that evaluates a `bindings` table lands, `[1, 2, 3, 4]` — a check
the loader previously did not perform at all — and a `flexible` node whose
`tech` this build cannot evaluate, each named in the error. Until that
viewer change lands, a version-4 document — which this framework can
already publish — is refused here by design (ADR-080): silently ignoring
`bindings` would resolve a reference to nothing and render a wrong pose, so
a version bump forces the loud refusal instead.
The tree
walk is the same rigid-stops/non-rigid-recurses rule as the NodeAPI;
operations ship as raw expression strings. Both producers use the same core
serializer, which links rendered children before recursion and includes
`mtime`; export alone maps and copies rigid models beneath `models/`.

The serializer is a pure walk: **which time a document is written in is a
producer decision** (ADR-051). `export_node` clears any keyframe before
serializing, so `manifest.json` carries `$t` whatever the caller did to the
node, and leaves it in symbolic time; the builder never keyframes; the browser
snapshot keyframes deliberately and bakes one instant through `math.py`, whose
degree semantics are the ADR-022 source of truth. A new producer states its own
time contract.

**Schema version 2 extends that guarantee from `$t` to named drivers**
(ADR-056 stage 3a). `symbolic_drivers(node)` is a serialization *mode*,
not a relaxed validator: it binds every declared driver of the tree to
its qualified `DriverToken` through an internal path — `set_state`'s
numbers-only contract is untouched, which is what keeps a bound pose a
pure function of numbers — serializes, then restores exactly the
snapshot each node held and re-renders under it. So a document
serialized from a numerically stepped node still publishes
`(x_axis.motor * 0.1125)` rather than the constant that instant
computed. Beside `root` it publishes a **`drivers` table**: qualified
id → `default`, `range`, `unit`, `dtype`, `scale`, straight from the
declaration, the unit as its label's text (ADR-205), presentation metadata only (`range` is never a clamp), and
every id any serialized expression references appears in it. The export
manifest and the normal-build `viewer.json` use the mode; the browser
snapshot does not, because it photographs one instant on purpose — its
document names no driver, so its table is empty. A tree declaring no
drivers is not walked at all and serializes the version 1 document with
an empty table added, which is why consumers gate on the table rather
than the number: an empty one renders exactly as version 1, a non-empty
one is refused by a consumer that cannot evaluate driver expressions
rather than rendered at a wrong pose. The `.scad` path is unchanged —
bound drivers collapse to numerals because Python evaluates eagerly,
and `$t` stays live.

Beside it, still within `version: 2`, the document publishes an
**`instructions` table** (ADR-056 stage 3b): qualified instruction name
→ design-unit targets keyed by qualified driver id, plus a duration,
verbatim from the declarations the same tree walk found. The key is
additive rather than a version bump because an instruction targets a
driver, so a document carrying instructions necessarily carries a
non-empty `drivers` table, which a consumer without driver evaluation
already refuses loudly — no consumer can misread it. Targets stay in
design units: the conversion to native state belongs to the driver
declaration, and the client performs it exactly once, exactly as
`Driver.native` does.

**`animation.loop` is the third additive key** (ADR-072). Every producer
builds its `animation` object through one helper (`animation_block`) that
reads `declared_time(type(root))` and adds `loop` — the declared seconds
one turn of `$t` covers — beside `fps` and `frames` when the root declares
a time base, and omits it otherwise, so an undeclared root's document is
byte-identical to before. The key needs no version: the tree shape and the
operation serialization do not change, the expressions already carry
`$t * loop`, and a consumer ignoring it plays `frames / fps` as it always
did. `machinome snapshot --time` keeps its 0..1 meaning and keyframes
`fraction * loop` in Python when a base is declared; the renderers' `$t`
is untouched.

**Schema version 3 adds a third node shape** (ADR-057). Beside a `model`
reference and a list of `children`, a node may carry `flexible`: the
evaluating technology (`tech`), the shape spec verbatim as the adapter
serialized it (`spec`, inlined — a molejo document is a few kilobytes and
there is no mesh to deduplicate), and a `params` table of one raw
expression string per shape parameter. The producer reads that shape off
`node.flexible` exactly as it reads `node.rigid`, so the document's shape
follows the node's kind rather than a type test; `type` keeps publishing
the framework node *kind* (`LeafNode`), unchanged. `params` expressions are
produced by the same symbolic mode as operations and carry the same
verbatim guarantee structurally — `drive_tree` binds every declared driver
before serialization — so a snapshot-bound tree still publishes
`(46.8 - valvetrain.lift)` rather than the constant that instant computed,
and every id they reference appears in the `drivers` table. A flexible leaf
contributes no `models/` entry and no piece: its geometry *is* the spec.
The version is a property of the **content**, not of the producer:
`document_version()` reads it off the finished tree, so a document with no
flexible node stays byte-identical to the version 2 it always was and an
old consumer refuses only what it genuinely cannot render. Consumers accept
1, 2 and 3.

**Schema version 4 publishes each subexpression more than one operation or
`params` entry uses, once, as a named `bindings` table** (ADR-080). Sharing
begins during construction (ADR-101): `machinome/expression_graph.py` owns
immutable native scalar nodes independent of any modelling backend, and the
core's own symbolic value over them, `GraphValue`, which derives from no
backend class, defines every operator it supports and refuses a truth test
with `SymbolicTruthError` (ADR-170). A value a modelling library built is an
expression only when a node package registered an adopter for it
(`register_adopter`, which `symbolic` asks after the core's own types):
`machinome.node.solid2` registers SolidPython's when it is imported, and in a
process that never imported it a SolidPython value is not one (ADR-177).
Arithmetic retains references, not expanded strings. Values own their graphs,
and compiler tables are publication-local, with no global strong graph arena.
`machinome/core/expressions.py` collects native `operations` and flexible
`params` together with legacy scalar text. Iterative postorder interning and
root/edge occurrence analysis preserve deep chains and repeated operands;
discarded temporaries do not count as uses. The compiler rewrites
every occurrence of a subexpression that repeats — except a bare number or a
bare driver id, shorter written out than referenced — into a reference to a
named entry. `bindings` is a top-level array beside `drivers` and
`instructions`, each entry `{name, expression}`, ordered so an entry names
only `$t`, a declared driver id, or an **earlier** entry: a consumer
evaluates it in one forward pass, before any operation or `params`
expression, into the same scope it already builds for `$t` and drivers.
Names are `_b0`, `_b1`, … in table order, under a prefix lengthened by a
leading underscore whenever a declared driver id would otherwise collide
with one — deterministically, so a legal model is never refused for a
driver's name. A reference is the binding's name written where an
expression would be, resolved exactly as `$t` and a driver id are: **a name
resolves as a binding before it is judged an undeclared driver**, and
dependence flows through it, so an operation whose whole expression is a
binding name over `$t` is still time-dependent and one over a driver still
depends on that driver. An expression the parser cannot read — outside the
grammar two producers emit, reachable only through a hand-written
`scad_inline` string — is published verbatim and unshared, with a warning,
never failing the build; the producer refuses to publish only when the
table it would write is wrong (an entry naming a later entry, a name
colliding with a driver id, a rewrite that does not reproduce what was
built), which is a framework defect, never a project's. The version, like
the drivers table before it, is read off the finished document rather than
declared while building it: non-empty `bindings` → **4**; empty → the
version the tree's shape already needed (2, or 3 with a flexible leaf),
with the key omitted entirely, so a document with nothing to share is
byte-identical to the one published before this existed. Unlike the
additive keys above, this bump is not additive — a consumer ignoring
`bindings` would resolve a reference to nothing and render a wrong pose —
so it is a genuine refusal for a consumer that cannot read version 4, by
design, in the phase that already refuses an unknown version. **SCAD output
uses self-contained local scalar closures**, never the document's table.
`str`, `.value` and standalone operation serialization emit compact `let`
bindings when needed; bare and unshared expressions keep their spelling.
Local names avoid free inputs. The iterative closure importer recovers
supported legacy wrappers and standalone round-trips, lowering them to the
existing viewer language, not forwarding `let` to JSON. Numeric operation
placement refuses unresolved inputs; normal poses still rerun project laws
with numbers, and legacy Solid2 numeric evaluation remains available.
Flexible time detection follows graph inputs and diagnostics are bounded
before rendering. `machinome snapshot --viewer web` keyframes and bakes constants
before serializing, so its staged document shares nothing, carries no
table, and stays at version 2 or 3 — or at 5, under a running root, whose
version follows the declaration rather than the content. The independent
viewer's current content
accepts versions 1, 2, 3 and 4; expression graphs require no viewer change.
OpenSCAD remains a supported backend, and the SCAD-centred assembly lifecycle
is not replaced by this cycle.

**Schema version 5 publishes the COMPILED PROGRAM** (ADR-110). A root
declaring `time = Time.running()` publishes, beside the geometry, a
top-level `program` object holding what compile time decided and nothing
the tick computes: the coordinate table with each bank id's kind, rest
value, declared unit and domain (an input's domain is `null` — a driver
declares none); the intermediates; the compiled edges IN PROGRAM ORDER
with their law expressions, per-end `affine` flags and jump plans, a
wiring's `factor`, a formula's and a check's coefficients; the spans; the
candidate `sources` table; the program `identity`; the `clock` name; and
the five constants the algorithm is defined by, `agreement` included, so
a consumer cannot silently differ from the producer. What the TICK
computes — every bank value after the initial one, the determiner
inversion, the partition, a stop's `t*`, the statuses — is derived, not
published. The producer compiles it through the run's own construction
(`program_of`), so the published program and identity are the run's by
construction; a live run is asked for its own instead, and a root the run
refuses has no program to publish.

**The program's own coordinates are exactly the bank's, plus every end
its COMPILED edges read or give.** `compile_program` builds a candidate
edge for every relation, wiring and derived coordinate in the tree
before it knows which reach the bank, so it reduces the coordinate
table once the candidates that do not are dropped: a relation whose
driven ends are all outside the bank and reach no bank coordinate — a
`.repeat()` child's port, or a joint an unfitted `omit()` removed — is
left to the ordinary enumeration, and leaves nothing in the program.
Such a coordinate is published nowhere, in neither `coordinates` nor
`intermediates` nor `sources`, and it is not a reason to refuse the
document however its node is named: a class-name fallback that no
compiled edge reads or gives cannot collide with anything, because
nothing publishes it. The refusal for an unqualifiable id therefore
stands only over what the program DOES compute — a coordinate a kept
edge still reads or gives, reached through an omitted node a chain of
relations passes through on its way to the bank, is refused exactly as
before.

Under that base the serialization ALSO binds every joint coordinate of
the linked tree to a symbolic token of its qualified id, beside every
driver's, through the delivery a run's own `set_state` uses, with a
`RunBinder` installed for the duration so the solver records the
relations as solved and a live run's slots are admitted and restored.
What the producer puts back afterwards is not the coordinates alone: the
walk's own phases also overwrite each assembly's record of what its
previous phase bound — the record its NEXT phase clears — and under a
running root they have nothing to put in it, because the delivery binds
the joint coordinates outside the enumeration. That record is therefore
snapshotted with the driver states and restored beside them, before the
epilogue re-renders, so a tree an enumeration POSED clears and re-solves
after the publication exactly as it would have if nothing had been
published. The untimed path needs none of it: with no delivery its own
phases bind the same coordinates through the relations.
Every joint's placement therefore publishes as its coordinate's own id
and every plain port, derived coordinate and flexible `params`
expression as an expression over the bank: a consumer poses the geometry
from a bank it COMMITTED, which is the whole difference between a
machine that accumulates and one that snaps back. `time` leaves the
document with it, published as `program.clock` and bound by a runtime to
elapsed simulation seconds; the Python `$t` preview outside the producer
is unchanged. The program's expressions travel through the document's own
`bindings` pass, so nothing is published twice and no `let(...)` reaches
the wire, and branch placeholders are minted document-wide as `_j0`,
`_j1`, … The version is the one step of the ladder read off the
DECLARATION rather than the content, because a running root with a
trivial program is still a machine a version 4 consumer would animate
wrongly, and the bump is not additive. Earlier running rungs selected 5, 6, 7,
9 or 10 from their content. ADR-138 supersedes that selection: every newly
exported running program declares **version 11**, or **version 12** when it
carries a `Follow` edge (ADR-141), or **version 13** when a running Bound
uses finite profile contact (ADR-144, whether or not it also carries
`Follow`), and carries a source-timing
semantic generation in its canonical identity. This protects both portable
exports from old consumers and corrected runs from endpoint-era snapshots.
Version 13 alone adds `program.profiles`: ordered immutable point/loop tables
deduplicated by exact content, referenced by literal indices in small
`profileOverlap(...)` calls inside existing span expressions. Complete table
content participates in program identity, so a changed cover refuses a stale
snapshot; no-profile programs retain their prior bytes and identity. With
explicit time drives (ADR-133),
`program.time_drives` maps each `@time:<edge-index>` ID to its flattened
published edge index in ascending order. The edge reads `time` in `needs`,
never `gives`; source candidates carry its admission ID beside driver IDs.
The mapping and semantics version participate in identity. No time entry is
added to coordinates, intermediates, drivers or controls. Without explicit
time drives the field is absent; version and identity still receive the semantic upgrade.

**State-selected color is a content gate above that ladder** (ADR-197).
`machinome.color.color_when(condition, *, on, off)` selects a fixed hex for a
finite numeric scalar, or retains one immutable scalar graph and two
validated palettes. The common serializer publishes it on the same node as
`color: {when, on, off}`, compiling `when` in the ordinary shared-expression
pass. Any symbolic choice selects document 14 regardless of execution kind;
`program` means running, `clocked` means clocked, and neither means posed.
Legacy documents without a choice keep their earlier bytes and version.
Color does not key geometry, create a second body or add retained state.
Numeric reset/restore/replay and ordinary presentation recompute it from
standing state. An authored color property may consume an explicitly
referenced signal after the normal whole-tree fixpoint, without an early
simulate read or a changed solver order. The paired viewer (API 30) prepares
colors with placement admission and rebases the existing material
presentation owner before composing overlays; no electrical or light-emission
law is added. The publication context's restoration boundary includes its
initial symbolic tree traversal, so a failure there restores numeric drivers,
colors and pose through the existing replay rather than leaking tokens.

**The conditional is a content gate above that one** (ADR-209).
`machinome.math.when(condition, something, otherwise)` returns the chosen
argument for a plain-number condition and, for a symbolic one, a graph node
of kind `when`, published in the scalar expression language as OpenSCAD's own
`(C ? A : B)` with `C` a comparison. A document that publishes one anywhere,
a `bindings` entry included, declares 15 ahead of the color gate and the
execution ladder, and the payload still names the execution kind; a document
without one keeps its version and bytes. The graph evaluator and the running
engine's path evaluator walk a graph holding a conditional a second time when
the plain walk fails, holding each failure in place of a value, so a side not
chosen counts for nothing; a graph without one takes the code it always took.
The condition is planned as the jump it is; a jump inside a side is refused
in a running law, a `Follow` envelope and a clocked bound, and a block's
order reads the union of both sides, as the viewer does. Two colors are a
kind `when` chooses between through a private table that `machinome.color`
registers into, which is how `color_when`, deprecated, returns what `when`
returns and its documents keep their bytes at 14. The paired viewer (API 34)
reads 15 and refuses a conditional in a document that declares less.

**The look is a content gate above that one** (ADR-210). A node's `color`
keeps its key and publishes its look: `null`, the `#rrggbb` string when the
look equals a plain colour (metallic 0.1, roughness 0.6, transmission 0),
the object `{base_color, metallic, roughness, transmission_weight}`
otherwise, and `{when, on, off}` with either side a string or such an
object. A document holding a look object anywhere declares 16 ahead of the
conditional and the color gates; the three walks that read `color` tell a
choice (`when`) from a look (`base_color`), so a look never reaches the
binding pass as a slot. Documents that publish no look object keep their
version and bytes. The paired viewer (API 35) reads 16 and draws a
see-through look at an opacity of `1 − 0.9 × transmission`.

**A coat or a sheen is a content gate above the look** (ADR-211). A look
whose `coat_weight` is above 0 adds `coat_weight` and `coat_roughness` to
its object, one whose `sheen_weight` is above 0 adds `sheen_weight`,
`sheen_roughness` and `sheen_tint`, in that order after the four; a weight
of 0 publishes none of its layer's keys. A document holding such a look
object, alone or as a side of a choice, declares
`COAT_AND_SHEEN_DOCUMENT_VERSION = 17` ahead of the look gate, the
execution kind still its payload's; every other document keeps its version
and bytes. The paired viewer (API 36) reads 17 and draws such a part on
three.js's physical material, every other on the standard one.

**Version 8 is the CLOCKED rung** (ADR-128), read off the declaration by
the same rule and DOMINATING every other: a tree in which anything
declares a `State` publishes 8 whatever its content, because its pose
expressions read those states as FREE NAMES and a lower consumer would
resolve them to nothing. Such a document carries a top-level `clocked`
object — `identity`, `clock`, the minted own-name, `commits`, `bounds`
and `limits` — beside a second table, `states`, which joins `drivers`
without merging with it, the split being the handle rule: every key of
`drivers` is an input a person may move and no key of `states` ever is.
There is no `coordinates` table, because a clocked bank holds no joint
coordinate and every number in it is already published. A root that
declares no `State` never declares 8; running roots use 11 and posed/looping
roots retain their existing selection.

The framework asks the installed viewer what it can read, through the
seam of viewers: the web viewer's `document_versions()` returns what its
widget declares (ADR-194; before it, the entry point's report's
`documentVersions`, or `[1, 2, 3, 4]` when the field was absent). `machinome build`, `machinome develop` and `machinome export` publish a
running document and WARN once when the installed viewer cannot read its version; the Sphinx directive warns about a
committed export it embeds, off the manifest it already opened and with
no CAD runtime loaded; `machinome snapshot --viewer web` REFUSES before the
browser starts, because a capture is a one-shot. A CONFORMANCE CORPUS
(ADR-111) pins the two runtimes to each other: a generator writes
`tests/running-corpus.json` from the framework's own run over a set of
small running roots, exact for discrete state and at the run's own
`1e-9` agreement window for floats, and refuses to write a corpus
missing any stated feature. The running corpus additionally carries
the Curta-derived periodic first-contact stop and snapshot replay (ADR-135),
with coverage and old-attribution mutation checks. This is producer evidence;
the independent viewer must reproduce it before parity is claimed.
`tools/generate_time_drive_corpus.py` separately
originally published `tests/time-drive-corpus.json`: seven version-10 scenarios with 54
ticks covering no-command motion, gates, winding/exhaustion, independent and
connected stops, mixed commands, curved stop paths and replay/reset. The
independent viewer (API 23 at the time, API 27 in 0.7.0) reads version 10 and executes these
scenarios in its own repository; that is the viewer's evidence, not
producer parity claimed here. Source-timing fixtures from
`tools/generate_source_timing_fixtures.py` additionally pin compact and unchanged
Curta carry requests with content hashes, full banks and records. The paired
viewer (API 24 and later) passes these in its own repository and rejects malformed v11
programs; the old API-23 bundle refuses v11 before operation. Existing legacy
corpus bytes remain controls, not regenerated physics expectations.

Every producer — export, build snapshot, browser snapshot — also publishes a
**printed-piece inventory** (ADR-043): a top-level `pieces` list beside `root`,
one entry per distinct built artifact content, carrying `id`, `name`,
contributing `sources` and `models`, `count`, bounding `size`, `volume`, and
`watertight`, with every rigid node carrying the `piece` id that resolves into
it. Expensive content-derived facts live in a private versioned sidecar keyed
by the artifact's strong observation and current currency record (ADR-085).
The internal identity is the full content digest; a collision in its public
short prefix is refused rather than merged. Current tree metadata is always
serialized afresh. Facts and any export or snapshot staging bytes are read or
copied from one pinned artifact snapshot with a fresh post-read identity check,
so metadata and bytes cannot describe different file generations. Build and
browser-snapshot producers hold the project lock for that operation; direct
export relies on the pinned validation and retries without acquiring it. No
pose or `$t` leaks into the facts. The section is additive; a consumer reading
only the tree is unaffected.

The Sphinx extension (`.. machinome:: <export-dir>`) embeds exports
as iframes, copies them at `html-collect-pages`, and completes missing
widget files from the installed package — docs build without the CAD
stack.

### Expression math (MATH · in spec `kinematics`)

There is exactly one expression semantics: **OpenSCAD's degree
conventions**, with `^` as power (ADR-022, revised). `machinome/math.py`
is the source of truth, and every function in it wears **three faces**:
numeric on plain numbers (keyframes, tests), a deferred OpenSCAD
expression when any argument is symbolic (the build and viewer path),
and a dimension-checked `Formula` when any argument is a declared
parameter (ADR-062). Three runtimes must agree — `math.py`, OpenSCAD,
and the one TypeScript evaluator in the viewer package — and since
ADR-056 stage 3b the same semantics govern **driver expressions** too: a
qualified id resolves through a nested driver map, needing no grammar
extension.

A relation lowers into that same arithmetic: `Affine(ratio, offset)`
computes `ratio * driver + offset` and `(driven - offset) / ratio` with
ordinary operators, so a `DriverToken` or `$t` rides through either face
as a deferred graph value and a plain number stays a number
(ADR-089). The backward face uses more of solid2's operator surface than
the forward one — a number on the left, `/`, unary negation — and that
dependency is pinned by a test evaluating the PUBLISHED string through
the same parity helper as the rest of this section. A chain solved
backwards through several stages nests one wrapping per stage, and
ADR-080's interner publishes each distinct subexpression once.

The module is split in two, and the split is load-bearing.
**Primitives** are what it emits as an OpenSCAD call: the degree
trigonometry, `sqrt`, and the direct builtins `abs`, `floor`, `ceil`,
`sign`, `min` and `max`. Each carries a dimension rule in
`function_formula`. **Compositions** — `clamp`, `clamp01`, `ramp`,
`lerp`, `wrap`, `piecewise`, `bump`, and the vector helpers `polar`,
`turn`, `rotate_x`, `rotate_y`, `rotate_z` — are built from those and
carry no rule, so each has exactly one definition and its declared face
is the same function as the other two; what they do to dimensions is a
consequence of the primitives' rules and the algebra's. The consequence
a caller meets is that a bound, period or centre stated as a bare number
against a dimensioned quantity is refused, exactly as `length + 1` is.

A name enters the vocabulary only if all three runtimes compute it
identically, which is why there is no `round` (OpenSCAD rounds halves
away from zero, JavaScript toward +infinity, Python to even) and no
`mod` (OpenSCAD spells it as the `%` operator, whose sign rule differs
from Python's). `SYMBOLIC_BUILTINS` in `math.py` is the single inventory
of every name that may be emitted; `_symbolic_call` refuses any other.

That agreement is **enforced**, not documented: `parity-fixture.test.ts`
runs the shipped evaluator against `parity-fixture.json`, whose expected
values are producer values — one numeric render of a tree paired by
structure with one symbolic serialization of it, so nothing recomputes
an expression a second way. `tools/generate_parity_fixture.py`
regenerates it from **two** corpora — the ADR-056 expression spike's
two-axis machine (linear driver terms, port scales, degree-trig chains,
`^` terms, mixed `$t`-and-driver formulas) and
`tests/expression_project/vocabulary.py`, which puts every remaining
emitted builtin on the wire under a driver bound negative as well as
positive — for 421 cases in all. The generator reads `SYMBOLIC_BUILTINS`
and **refuses to write while any emitted name is uncovered**, so the
enforcement cannot silently narrow; `tests/test_expression_corpus.py`
says the same in the framework's own suite. The fixture also pins
`Driver.native`'s design-to-native conversion, integer
round-half-to-even included, for the same reason. The fixture itself is
committed in the viewer's package, `packages/machinome-viewer/` (ADR-068,
ADR-188), so widening the vocabulary regenerates it there.

### Mechanics helpers (the distribution `machinome-mechanics` · spec `mechanics-distribution`)

The twelve gear, screw, crank, delta and linkage formulas introduced by
ADR-076 live in the repository's `packages/machinome-mechanics/`, imported
as `machinome.mechanics`, at their own version, with their tests, specs and
working record in that directory (ADR-132, ADR-187). Their numeric and
symbolic faces compose over `machinome.math`; the package owns their
conventions, tests and formula specification.

The dependency runs from mechanics to machinome. The default framework
installation does not require it, while `machinome[mechanics]` selects it
as an extra. Framework code neither imports nor re-exports its helpers and
ships no `machinome.mechanisms` package. A project's `law=` callable may
compose `machinome.mechanics` formulas exactly as it may compose its own
arithmetic; motion evaluation remains independent of their implementation.

### Skills package (the distribution `machinome-skills` · spec `skills-distribution`)

The repository's `packages/machinome-skills/`, imported as
`machinome.skills`, numbered with the set and installed by
`machinome[skills]`, ships two skills in the Agent Skills format,
`machinome` and `machinome-simulate`, as package data under
`machinome/skills/agent-skills/`, read through `importlib.resources`, and
contributes the command `machinome skills` through `machinome.commands`
(ADR-189, ADR-190). The tools it installs for are data, `tools.toml`: every
id of OpenSpec's installer that has a skills directory, and `agents` for
`.agents/skills/`, each with its detection paths, its project directory
and its personal directory, the client's documented directory where it
differs from OpenSpec's. `install` copies each skill directory whole into
the chosen tools' directories, its `SKILL.md` marked in its frontmatter's
`metadata` (`installed-by: machinome-skills` and the version); a target
without the marker is refused unless `--force`, nothing is ever deleted,
and a file the package does not ship is left alone. `update` rewrites the
copies older than the installed package, `list` prints the registry and
the copies. The marker is written and read as text, by the standard
library alone. The package keeps its tests and its working record in its
directory; its specification is the framework's. The framework never
imports it.

### Movies (the distribution `machinome-movie` · spec `movie-distribution`)

The repository's `packages/machinome-movie/`, imported as `machinome.movie`,
numbered with the set and installed by `machinome[movie]`, makes a narrated
film of a machine (ADR-191). A project declares a movie in Python, a tree of
classes (`Movie`, `Chapter`, `Shot`, `Narration`, the take, `Loop` for a
posed model or `Take` for a clocked machine, and the stage's `Set`, `Slot`
and `Element`), listed in its `pyproject.toml`; evaluation runs once, purely,
records a clocked take's steps through the framework's simulation, and
writes the movie document, `machinome-movie/0.2`, JSON data whose schema both
runtimes read. A YAML episode loads into the same resolved document through
three sets the tool ships. The Node side, `machinome/movie/js/` as package
data, loads the document and resolves its anchors against the narration's
cached takes, generates speech through ElevenLabs, bundles the project's
React stage module with the stage runtime, poses every frame, a pure
function of video time, on the browser viewer in a headless Chromium driven
by Playwright, proves what it drew in pixels, caches frames by content,
encodes them with FFmpeg, and makes the review pack of the encoded film; a
live session serves the film's frames and its player page on the loopback
interface. The command `machinome movie`, contributed through
`machinome.commands` (ADR-189), joins the two: `list`, `evaluate` and `watch`
run in Python; the film verbs run the Node side with the user's Node, 22 or
newer, found through `MACHINOME_NODE` or the `PATH`, give it the installed
viewer's bundle through the seam of viewers, as `machinome develop`
finds it, and evaluate a project's movie first when given a project
and a movie name; `setup` installs the Node side's dependencies into the
installed package's own directory from the package's own lock; in the
repository's checkout the Node side is the root npm workspace's second
member, after the viewer's widget, installed by the root's `npm ci` with each
member's direct dependencies beside it (the root's `.npmrc`). The package
root reads each name from its module on first use, so `machinome -h` loads
none of the evaluation. The package keeps its decision log (its own ADR
numbers, `workflow/adrs/`), its specs, its changelog, its working record and
its tests in its directory; its manual is the framework's. The framework
never imports it, and `machinome vet` refuses a model that reaches it.

### Studio (STUDIO · specs `studio-distribution`, `cli`)

The repository's `packages/machinome-studio/`, imported as
`machinome.studio`, numbered with the set and installed by
`machinome[studio]`, is Machinome Studio, the project hub and workspace in
which a team of agents builds a machinome project with its maker (ADR-193).
It is a product that reaches the framework and the viewer only as processes
of its own: it runs the `machinome` command beside its interpreter for every
build, test and snapshot and reads the viewer's bundle from the report of
`machinome viewer`, importing no framework module. Its command `machinome
studio`, contributed through `machinome.commands` (ADR-189), starts the
FastAPI hub on the loopback interface; opening a project starts its session,
the agents its profile declares (Claude Code, OpenCode or Codex), which
reach the project through the studio's MCP server, run as `python -m
machinome.studio.mcp_server`. Its built browser surface, its profiles and its
shop skills are package data, found in the package directory in a checkout
and in an installed wheel alike; `machinome-simulate` is the skills
package's, linked in the checkout and carried as files by the archives. Its
frontend is the root npm workspace's third member, keeping no lock of its
own. The package root reads its one name on first use, so `machinome -h`
loads none of the application. Its architecture and decisions are its own,
in `workflow/architecture-overview.md` and `workflow/adrs/` (its own ADR
numbers), with its specs, its changelog and its tests in its directory; its
manual is the framework's. The framework never imports it, and `machinome
vet` refuses a model that reaches it.

## Load-bearing invariants

The short list that changes must not silently break:

- An artifact is fresh **iff** its mtime equals the node's max source
  mtime, compared as integer nanoseconds and never as a float, **and** the
  recorded metadata fingerprint of every tracked source equals its current
  path identity, size, mtime and change time (ADR-050/081); a B-rep node
  requires both STL and BREP current, and every
  cache keys on that signal, the base-mesh and loaded-shape caches on the
  artifact's full observation so that a replacement under an unchanged
  stamp is never served (ADR-006/028/029/044/164). Equality, not
  tolerance: a window wide enough to absorb a filesystem's timestamp
  quantum is a window in which a real edit is invisible. When and only
  when either equality fails, a content-verified fallback compares a digest
  of the node's tracked sources against the digest recorded beside the
  artifact when it was written; identical sources restamp rather than
  re-derive, so a clone, a branch switch or a stash pop costs a settled
  rebuild instead of a full one (ADR-060). The fresh path reads source
  metadata and the small sidecar but no source contents; the fallback is
  strictly stricter than the rule it stands behind
  — byte equality rather than timestamp equality — so it cannot report a
  changed source current. The digest is scoped to the node (ADR-071/182):
  across every tracked Python file, not only the node's own, a top-level
  definition — a class, a function, an assignment to plain names, an
  import other than a star import — is left out only when nothing the
  node's retained text ever names it, resolved as Python resolves a
  name. Every non-definition statement, a star import, a decorated
  definition other than a decorated node class, a dunder definition, and
  a statement sharing a line with another are never left out; a dynamic
  lookup (`vars`, a computed `getattr` on a module) keeps a file or a
  module whole, as does a file a node tracks beyond its own source's
  import closure (an `StlNode`'s or `StepNode`'s wrapper module). An
  internal node's digest covers the union of its children's scopes and
  whole-file sets. Two nodes sharing a file therefore rebuild
  independently, an edit to code they both name rebuilds both, and a
  closure that leaves nothing out digests byte for byte as before. One
  node per file is not a premise of the cache; what remains true of a
  multi-node file is a property of node references (a bare path to it is
  ambiguous), not of currency. The exposure is stated, not closed: a
  definition reached only through a name no retained text spells — a
  registry filled by a decorator and read under another key, a module
  reached through `sys.modules`, a variable, a parameter or a call — is
  outside what the digest can see (ADR-033's boundary).
- A **marking** contributes no solid and no piece (ADR-120). A part's
  volume, bounds, STL bytes, BREP bytes, `uniq_id` and piece id are
  identical whether or not it declares markings, every interference and
  connectivity verdict is unchanged under both comparison engines, and
  the tree, the part count and the published inventory never see one. It
  is enforced by construction rather than by care: a marking is not a
  `Declaration`, so no code path carries it into the artifact key, and
  its own artifact is derived from the artwork and the declaration and
  never from the part's render — so a stale decal cannot re-derive a
  solid, and an artwork edit cannot invalidate one.
- A loaded tree belongs to one sealed source generation. Project Python is
  executed from coherently observed bytes, all consumed Python and foreign
  contributors retain their canonical targets and strong identities, and
  every producing phase and asynchronous wait rechecks them before stale work
  can publish (ADR-084). The F04 project lock spans assembly, artifact work and
  publication, not callbacks, project tests or development recovery waits.
- A node's source set is its own file plus the project-local modules it
  imports, transitively — never the `__init__.py` of a package containing
  the importing module, which would make every node depend on every file,
  though a sibling package's `__init__.py` is followed (ADR-033, amended).
  The set over-approximates on purpose: a spurious rebuild is
  cheap, a stale model is not — which is why a leaf whose source is a
  foreign file adds the closure of the python module wrapping it when that
  module carries geometry-affecting code (ADR-055). Resolving the package a
  file was imported as, which the closure needs for relative imports, reads a
  one-shot index of the loaded module table keyed on the exact set of module
  names, so building a closure does not scale with what the interpreter has
  imported and cannot answer from a superseded module set (ADR-058).
- `name=` never influences geometry or `uniq_id`; any parameter change
  changes the artifact key (ADR-026), and on a declarative class the
  framework computes the key from every declared value, so none can be
  left out (ADR-063). A declaration is realized per parent instance;
  a class body never holds a node instance (ADR-061). Piece identity is the converse: it
  derives from built content only, never from a class, its parameters, or
  its artifact path. Piece facts and staged bytes come from one strongly
  observed pinned artifact snapshot; an artifact that changes or cannot be
  read gets no piece id rather than borrowing one (ADR-043/085).
- Re-rendering an instant is absolute, never cumulative; only
  driver-tagged operations are swept (ADR-023).
- All pose consumers compose own-ops-first, ancestors after, later
  operations outermost — Python and both browsers alike (ADR-027/028).
- A non-empty, zero-volume **mesh** flush contact fouls at
  `volume_epsilon=0`; B-rep boundary contact contains no solid and is empty.
  Kinematic fit still needs the Blocked **and** Free pair (ADR-025/029/044).
- The `machinome-export` format/version identifies a shared tree-document
  schema; breaking its tree shape or operation serialization means bumping the
  version and updating every producer and consumer together. A producer emits
  the **lowest version its content needs**, so a consumer refuses exactly the
  documents it genuinely cannot render and no others (ADR-057). Portability stays
  producer-specific: `manifest.json` is copied and portable, `viewer.json` is
  build-root-relative and private (ADR-020/031/034).
- Every expression evaluator — of `$t` or of a driver id — uses degree
  trig and treats `^` as power, and the client's agreement with the
  producer's numerics is held by the parity fixture (ADR-022).
- A `range` is presentation metadata. Nothing in the framework, the
  simulation, or the viewer clamps a driver to it (ADR-056).
- Users never override `assemble()`; rigid geometry is time-invariant
  (ADR-002/003). Structure varies with parameters, never with time: a
  render that omits a different set of declared children than the
  instance's first render raises (ADR-064). A part whose shape follows machine state is therefore
  not rigid — the one non-rigid leaf kind — and it is fused by nothing,
  persisted as nothing, and printed as nothing. Its stock evaluated geometry
  may be memoized only by the complete binding and shape identity; its verdicts
  are never reused (ADR-057).
- A topmost rigid node is the boundary of one printed solid, not a guarantee
  that its geometry is connected. Whole-solid integrity is an explicit
  project assertion; connectivity uses the solid-local frame and collision
  uses the world frame (ADR-039, amended 2026-08-10).

## Known gaps and tensions

- **OpenSCAD is outside the parity fixture** (ADR-022): the corpus pins
  the TypeScript evaluator to Python's numerics, and the `.scad`
  boundary is exercised by rendered spike snapshots rather than by a
  test. Closing it needs OpenSCAD in the loop, which nothing yet
  requires.
- **The CI browser-snapshot job builds the viewer from the repository**
  (the repository's `.github/workflows/python-app.yml`), with Node to build
  its widget, where the manual's build installs the published package
  (`docs/requirements.txt`).
- **Sequential STL rendering**: `build_stls` renders one STL at a
  time; cold builds could parallelize `openscad` jobs
  (`docs/performance-improvement.md` §4–5, unscheduled).
- **A self-read gate with no WIDTH is silently wrong** (ADR-121): the
  framework cannot tell a knife-edge gate — one whose disengaged state
  is a single value of the coordinate — from a band, because the
  distinction is numeric rather than syntactic. It is documented in
  `docs/concepts/running.rst` and tested for what the framework promises, not
  refused.
- **A driven GROUP with a self-read is refused** (ADR-121): a member
  reading a sibling would need that sibling's path while the sibling's
  own walk is cutting it — a joint walk over several plans that no
  mechanism has asked for yet.
- **Curved source paths retain bounded search** (ADR-137): active folds and
  actual source pieces now certify solvable motion where available; this does
  not promise arbitrary curved excursions are all found. No generic coupled
  solver, microstep schedule or new tolerance is introduced.
- **A block's construction check is necessary and not sufficient**
  (ADR-122): which selector branch VECTORS are reachable is arithmetic
  about the selecting input rather than structure, so a particular
  selection that leaves a cycle active is refused only when it happens —
  transactionally, at run time, which is a failure mode an author can
  meet only by running.
- **Block stop location follows actual paths** (ADR-137): certified affine
  pieces are solved and other paths retain bounded search. Static block
  affinity remains false and cannot by itself certify a whole request.
- **A `sign`-gated source is never SWITCHED** (ADR-122): `sign`'s zero is
  a single point of its level, so a model gating its only conditional
  dependency on one is refused at construction rather than admitted and
  refused at the first tick. A block member driving a GROUP is refused
  for the same kind of reason — the fold is computed per driven end while
  a group's ends are bound together.
- **A push that needs TWO inputs moving together is invisible to the
  pushing test** (ADR-113, restated by ADR-122): it displaces one input
  with the others held, so a clutch that engages mid-tick while its shaft
  turns leaves the stop with no moving input to stop and the tick is
  refused `StopInvariantError`. Pre-existing and identical with no block
  anywhere.
- **The framework has TWO meanings of `%`** (ADR-128): a commit law is
  CALLED, so its `%` is Python's floored remainder, while a chain, a
  bound, a constraint level and a running law edge are EVALUATED as
  graphs, whose `%` is `fmod`. A published commit law is desugared so
  the document says what the executor computed; the cross-mode
  divergence (the same law text means two things under the two roots)
  and the POSE-versus-GRAPH one — a `drives(law=)` taking `%` of a
  negative poses through the callable and publishes through the graph,
  in every document version from 2 upward — are recorded and unfixed,
  because reconciling either moves versions 5, 6 and 7.
- **An instruction under a clocked root names exactly ONE driver**
  (ADR-129): it MEANS one request over that driver, `trigger` makes it
  and returns it, and the version 8 document is unchanged — so one
  naming two drivers would be a SEQUENCE, which is a program, and one
  naming none would move nothing; both are refused where the machine is
  compiled. No clocked machine anywhere in this repository or in the
  originating Curta declares one, and the refusal is a deliberate
  narrowing kept until a project writes the machine that needs it —
  lifting it costs a snapshot/restore envelope around the sequence, a
  rule for a STOP in the middle, a third meaning for one declaration and
  a changed return shape. An instruction over the CLOCK, and a `trigger`
  that returns anything under an UNTIMED root, stay unwritten for the
  same reason.
- **The RUNNING landing walk still scales its first step by the ulp of
  the value it starts from** (ADR-128): the clocked callers now size it
  by the segment, which is what lets a bank standing at exactly zero
  report its stop, but `_Walk._far_side` passes no segment so that
  `tests/running-corpus.json` stays byte-identical. The same defect is
  therefore latent on the running path, unmeasured.
- **A clock is not clipped, and a chain may not follow one** (ADR-127):
  a time request makes its whole travel or is refused whole, and a clip
  IN time is deliberately not half-built — it needs the animation symbol
  renamed to a bank id, a level classified in the clock, and a direction
  test for a level PERIODIC in time, which is the case ADR-126's
  contested `max(0, g(0))` reading was never asked about. Until then a
  ranged joint driven by a relation whose law factory captured the clock
  is refused at construction. A `State` under a LOOPING base stays
  refused, `Time.elapsed()` under a running root is a category error,
  and neither an `Instruction`, a control, a `move(duration=)`, a
  multi-input request nor `time` as a `drives` source exists over the
  clock.
- **A class body that binds no `time` gets Python's `NameError`**
  (ADR-127): a body declaring no base does not see `AssemblyNode.time`,
  so the framework is never reached and no refusal can name
  `Time.elapsed()` there. Where the file imported the stdlib `time` the
  reflected `&` does name it; where nothing bound the name at all, it
  does not, and this is a recorded blind spot rather than a promise.
- **A clocked bound is read ONCE per request, and the machine's own
  threshold is read with it** (ADR-126): a bound that reads a STATE a
  commit inside the same request writes is clipped against the state the
  request STARTED at, so one long request and two short ones split at that
  event admit different travels — deliberate, on ADR-109's own
  once-per-quantum rule, with the exact workaround being to split the
  request. On the same rule the threshold `max(0, g(0))` is read per
  request, so a bank that stood outside a bound and has moved back inside
  cannot return to where it stood; a threshold REMEMBERED across requests
  is a different design and wants its own evidence.
- **A clocked model's ranged joint must be REACHED from the bank**
  (ADR-126): a bounded coordinate the author's own `simulate()` binds is
  refused at construction, an author's rest-default guard
  (`if self.wheel.turn is None: self.wheel.turn = 0`) included, because
  the framework cannot tell a guard's constant from a `simulate()` that
  computes the coordinate from three other things. The message names the
  joint and the one-line fix; the alternative is an interlock that fails
  open on the day it is first met. Two rows of that refusal table — a
  self-read chain and a cyclic one — are unreachable, the relation layer
  refusing both earlier under every non-running root, so the guards stand
  untested as backstops.
- **The clocked authority mark is process-wide** (ADR-126):
  `ports._clocked_marked` is a module-level frozenset of the shape
  `run_owned` already has, empty outside one request's pose. A
  per-simulation mark would be cleaner and nothing yet requires it.
- **Two clocked writers at one event are found by RUNNING, not by
  reading** (ADR-125): whether two levels land on the same float depends
  on the bank and the path, so a model can carry a guaranteed conflict and
  meet it only on the request that reaches it. A structural pre-check —
  two relations on one input with the same level graph — is possible and
  wants its own evidence.

## Independent production consumption

Production assets are separate `Production[Model]` bindings over existing
instances, not mechanical model declarations or simulation metadata (ADR-174).
Nested assets reserve actual reference-selected subtrees; immutable typed
recipes feed lazy BOM, stock, instruction, mass and diagnostic reports.
Unknown assignments and mass remain visible. Atomic portable exports are drafts,
not fabrication acceptance. Neutral Standard/Product records live in
`machinome.components`; the production root exports no convenience names.

`machinome.model` owns the public consumption facade (ADR-175). It adapts
core-owned validated rest-only traversal without running simulation or preparing
the tree, preserves actual child identities and runtime state, and requests
native geometry only on demand. Source closure and consumed artifacts define
one pinned root/child generation. Any observed change invalidates all bindings;
directly constructed instances remain explicitly unverified as executed code.
Production accesses no private core API. Vet rejects the facade and writer from
pure model closures without rejecting their pure declaration records.

## Map

| Subsystem | Code | Spec capability | ADRs |
|---|---|---|---|
| Repository layout | the repository root (its `pyproject.toml`, `uv.lock`, `.bumpversion.cfg`, `Makefile`, `scripts/check-dist` and CI workflow `.github/workflows/python-app.yml`) and `packages/machinome/` | `framework-identity`, `release-tooling` | 182, 183, 192 |
| Production consumption | `machinome/production/`, `machinome/components.py`, `machinome/model.py` | `production-assets`, `model-consumption`, `vet` | 174, 175 |
| Node model | `machinome/node/` (`frames.py`, `presentation.py`, the presentation description, and `supported.py`, the table of supported node types, among them; every node type in its own distribution, rows below), `machinome/engine/__init__.py` (the two engine seams), `machinome/brep_cache.py`, `machinome/brep_artifacts.py` | `node-model`, `leaf-contract`, `brep-geometry`, `brep-engine-dependency`, `flexible-parts`, `step-assembly`, `mates` | 001–004, 006, 026, 044–045, 047, 053–055, 057, 077, 078, 079, 082, 115, 120, 147, 148, 150, 151, 152, 161, 162, 163, 164, 165, 172, 178, 179, 180, 184 |
| B-rep engine, on OCCT, the distribution `machinome-engine-brep` | the repository's `packages/machinome-engine-brep/` (`machinome/engine/brep.py`) | `brep-engine` | 160 (`docs/adrs/OCCT/`), 180, 183 |
| Mesh engine, on manifold3d, the distribution `machinome-engine-mesh` | the repository's `packages/machinome-engine-mesh/` (`machinome/engine/mesh.py`) | `mesh-engine` | 176, 180, 183 |
| Node types over the B-rep engine, the distributions `machinome-node-cadquery`, `-build123d`, `-step` and `-molejo` | the repository's `packages/machinome-node-<x>/` (`machinome/node/<x>.py`) | `node-model`, `kernel-extras`, `step-import`, `step-assembly`, `flexible-parts`, `markings` | 057, 078, 079, 115, 162, 167, 169, 183, 184 |
| OpenSCAD node family, the distributions `machinome-node-openscad` and `machinome-node-solid2` | the repository's `packages/machinome-node-openscad/` (`machinome/node/openscad/`: `__init__.py` `OpenScadNode`, `leaf.py` `ScadLeafNode`, `writer.py`, `binary.py`) and `packages/machinome-node-solid2/` (`machinome/node/solid2.py`: `Solid2Node`, `adopt`) | `openscad-node`, `openscad-dependency`, `kernel-extras` | 046, 102, 172, 173, 177, 178, 179, 183 |
| OpenSCAD viewer, the distribution `machinome-viewer-openscad` | the repository's `packages/machinome-viewer-openscad/` (`machinome/viewer/openscad/__init__.py`: `OpenScadViewer` and the provider's operations) | `viewer-seam`, `web-snapshot`, `openscad-node`, `kernel-extras` | 046, 173, 183, 194 |
| JSCAD and STL node types, the distributions `machinome-node-jscad` and `machinome-node-stl` | the repository's `packages/machinome-node-<x>/` (`machinome/node/<x>.py`) | `node-model`, `kernel-extras`, `stl-import` | 169, 181, 183 |
| FreeCAD node type, the distribution `machinome-node-freecad` | the repository's `packages/machinome-node-freecad/` (`machinome/node/freecad/`: `__init__.py`, `adapter.py` `FreeCADAssemblyNode` and `FreeCADJoint`, `runtime.py` the runtime and its worker process, `worker.py` the script FreeCAD's Python runs) | `native-freecad-assembly`, `kernel-extras`, `node-model` | 004, 183, 184, 185 |
| Blender node type, the distribution `machinome-node-blender` | the repository's `packages/machinome-node-blender/` (`machinome/node/blender/`: `__init__.py` `BlenderNode`, `FigureNode` and `Bone`, `worker.py` the script Blender's Python runs), and the core's `node/figure.py` | `blend-import`, `figures`, `kernel-extras`, `node-model`, `materials` | 054, 055, 155, 183, 207, 211, 212 |
| Build parameters | `machinome/parameters.py`, `node/declarative.py` | `declarative-nodes` | 061–065, 082 |
| Kinematics | `node/operations.py`, `node/assembly.py`, `motion/ports.py`, `math.py`, `expression_graph.py` | `kinematics`, `motion-expression-sharing` | 008, 022, 023, 028, 087, 088, 101, 104, 127, 170 |
| Motion | `machinome/motion/` (`mates.py` among them) | `ports`, `joints`, `couplings`, `mates` | 056, 072, 087, 088, 089, 096, 097, 098, 100, 105, 121, 122, 125, 126, 127, 147, 148, 150, 151, 152 |
| Simulation | `machinome/simulation/` (`sim.py`, `driver.py`, `state.py`, `instruction.py`, `enumeration.py`, `scenario.py`, `program.py`, `run.py`, `clocked.py`) | `simulation`, `cli-startup-cost` | 050, 056, 083, 104, 105, 106, 121, 122, 123, 124, 125, 126, 127, 128, 129 |
| Mechanics helpers, the distribution `machinome-mechanics` | the repository's `packages/machinome-mechanics/` (`machinome/mechanics/`: `__init__.py` and the nine family modules; its own `tests/`, `openspec/` and `workflow/`) | `mechanics-distribution` | 022, 076, 132, 187 |
| Skills package, the distribution `machinome-skills` | the repository's `packages/machinome-skills/` (`machinome/skills/`: `cli.py`, `installer.py`, `tools.toml`, `agent-skills/`; its own `tests/` and `workflow/`) | `skills-distribution` | 187, 189, 190 |
| Movies, the distribution `machinome-movie` | `packages/machinome-movie/` (`machinome/movie/`: the declarations, the evaluation, `cli.py`, `js/`; its own `tests/`, `openspec/`, `workflow/`) | `movie-distribution` | 189, 191 |
| Studio, the distribution `machinome-studio` | `packages/machinome-studio/` (`machinome/studio/`: the hub, the floor, `cli.py`, `backends/`, `frontend/`, `profiles/`, `shop-skills/`; its own `tests/`, `openspec/`, `workflow/`) | `studio-distribution`, `cli` | 189, 193 |
| Build pipeline | `machinome/core/` | `build-pipeline` | 005–007, 018, 026, 038, 067, 080, 081, 084, 086 |
| CLI | `cli.py`, `machinome/manager/`, `machinome/manifest.py`, `machinome/vet/` | `cli`, `vet` | 021, 024, 068, 079, 103, 115, 149, 168, 179, 189 |
| Test framework | `machinome/test.py`, `machinome/engine/__init__.py`, `machinome/brep_cache.py`, `manager/test.py` | `test-framework`, `mesh-engine-dependency`, `cli-startup-cost` | 009–011, 025, 029, 040, 048, 052, 070, 073, 142, 143, 161, 176, 180 |
| Viewers: the seam, the web provider's staging and session | `machinome/viewer/__init__.py`; the repository's `packages/machinome-viewer/` (`machinome/viewer/web/`: `__init__.py` the provider's operations, `stage.py`, `session.py`) | `viewer-seam`, `viewer-distribution`, `web-snapshot` | 015, 018, 041, 068, 103, 188, 194 |
| Export | `core/export.py`, `core/serializer.py`, `core/expressions.py` | `export` | 020, 034, 043, 051, 057, 068, 080, 085, 125, 128, 129 |
| Sphinx embedding | `machinome/sphinx.py` | `sphinx-embedding` | 020 |
| The manual | `docs/` (`conf.py`, `_ext/manual_extras.py` and its table `_ext/manual_extras.toml`) | `user-documentation` | 195 |
