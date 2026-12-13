# leaf-contract Specification

## Purpose

The declared leaf extension contract: the four leaf bases a node type written outside the core subclasses, each at one import path; what a mesh, a B-rep, a sheet and a flexible leaf provides and may override; the optional namespace guard; artifact publication through `publish_artifact`; source identity through `get_source_file`, `files`, `source_recipe` and the external-file helpers; what a subclass must not override; what the core guarantees a leaf; and the contract version checked at class creation.
## Requirements
### Requirement: The leaf bases are declared extension points

The system SHALL declare four leaf bases as the extension points through which
a node type outside the core produces geometry, each at exactly one import
path, the module that defines it:

- `LeafNode` at `machinome.node.leaf`, for every leaf, and the base a mesh
  leaf subclasses;
- `BrepLeafNode` at `machinome.node.brep_leaf`, for a leaf whose geometry is a
  boundary representation;
- `SheetLeafNode` at `machinome.node.sheet_leaf`, for a B-rep leaf cut from
  sheet stock;
- `FlexibleNode` at `machinome.node.flexible`, for a leaf whose shape is a
  function of its bound ports.

Each base declares these members, in addition to those of the base it
extends:

- `LeafNode`: `render`, `validate`, `namespace`, `present`, `presentation`,
  `materialize`, `generate_stl`, `kept_artifacts`, `publish_artifact`,
  `get_source_file`, `files`, `source_recipe`, `artifact_import`, `basepath`,
  `local_stl`, `stl_file`, `model`, `rigid`, `flexible`, `brep`, `optimize`,
  `base_mesh`, `declared_markings`, `leaf_contract`, and the signal
  `StlRenderStart` (`machinome.node.base`) a leaf rendering its STL in a
  subprocess raises;
- `BrepLeafNode`: `shape_from_rendered`, `linear_deflection`,
  `angular_deflection`, `brep`, `shape`, `brep_file`;
- `SheetLeafNode`: `profile`, `profile_faces`, `lies_on_xy_plane`, `extrude`,
  `write_dxf`, `thickness`, `validated_profile`, `dxf_file`;
- `FlexibleNode`: `tech`, `shape_parameters`, `shape_spec`, `snapshot_mesh`,
  `snapshot_stl`, `snapshot_shape`, `brep`.

`files`, `basepath`, `local_stl`, `stl_file`, `brep_file`, `dxf_file` and
`model` are instance attributes set by the base's constructor; the others are
class members. No declared member names a modelling technology.

A subclass that uses only the members this capability declares SHALL be a
complete node of its kind: it SHALL take part in the tree, preparation,
artifact currency, assembly, fusion, export, the viewer document and the
test framework exactly as the core's own adapters of that kind do, with no
change to the core. The declared members are the public names this capability
lists; a member whose name begins with an underscore is never part of the
contract.

Each base's docstring SHALL state that it is a declared extension point and
name this capability, and the API reference SHALL document each base with its
declared members.

#### Scenario: A mesh leaf written outside the core

- **WHEN** a module outside `machinome/` defines a `LeafNode` subclass that
  renders from a committed mesh file, publishes its STL through
  `publish_artifact` and uses no member whose name begins with an underscore
- **THEN** a project of that leaf builds with no CAD tool on the PATH, its
  STL artifact is written with its source record, a second build reuses it
  without rendering, and the mesh-based assertions compare it like any other
  rigid leaf

#### Scenario: A B-rep leaf written outside the core

- **WHEN** a module outside `machinome/` defines a `BrepLeafNode` subclass
  whose `render()` returns the B-rep engine's currency and that declares no
  `namespace` and overrides nothing
- **THEN** it builds its `.brep` and `.stl`, its `shape()` is that solid,
  it fuses on the B-rep engine with a core adapter's leaf, and an assertion
  in a run on the B-rep engine reaches its verdict on it

#### Scenario: The bases document themselves as extension points

- **WHEN** the docstrings of `LeafNode`, `BrepLeafNode`, `SheetLeafNode` and
  `FlexibleNode` are read
- **THEN** each says it is a declared extension point and names the
  `leaf-contract` capability, and none says it is framework-internal

#### Scenario: Every declared member exists and is public

- **WHEN** the members this capability declares for each base are looked up
  on that base, or on an instance of it for an instance attribute
- **THEN** each exists, none of their names begins with an underscore, and
  the base's docstring lists exactly the members declared for it

### Requirement: What a leaf provides, by kind

A subclass SHALL provide its geometry through the members of its kind, and
the core SHALL do everything else:

- **Every leaf** implements `render()`, returning one geometry object, never a
  list and never `None`. It MAY extend `validate(rendered)`, calling the
  base's first. Its `brep` is fixed by its type.
- **A mesh leaf** produces its own STL: it implements
  `materialize(rendered)` and writes `stl_file` through `publish_artifact`,
  or, when its tool runs as a subprocess, implements `generate_stl()` to
  start it and raise `StlRenderStart`. It need not implement `present`: the
  base presents its artifact by `artifact_import(local_stl)`, materializing it
  first when it is not current. A leaf that does implement `present` returns
  the core's description of an import of its artifact, or the object it
  authored. A leaf whose STL is still not current after its materialization
  is refused under the `node-model` capability, naming it; the core hands no
  leaf to another tool. A leaf of the OpenSCAD node family subclasses that
  package's leaf base, under the `openscad-node` capability, which writes its
  `.scad` and renders its STL with OpenSCAD.
- **A leaf that keeps an artifact beyond its STL, BREP and markings**
  declares its path in `kept_artifacts()`, and the build keeps it while the
  leaf is in the published tree.
- **A B-rep leaf** returns from `render()` an object its conversion hook
  `shape_from_rendered(rendered)` turns into the B-rep engine's currency; the
  default hook admits whatever the engine admits as its currency, and a
  subclass whose front end returns something else overrides the hook. It MAY
  declare `linear_deflection` and `angular_deflection` as class attributes.
  The core writes its `.brep` and `.stl` and serves `shape()`.
- **A sheet leaf** implements `profile()` and the four backend hooks
  `profile_faces(profile)`, `lies_on_xy_plane(face)`, `extrude(face)` and
  `write_dxf(face, path)`, the last writing the cut file to the path it is
  given. `render()` is the base's and SHALL NOT be overridden.
- **A flexible leaf** declares one port per shape parameter, declares `tech`,
  returns its backend's shape object from `render()`, and implements the five
  backend hooks `shape_parameters(rendered)`, `shape_spec(rendered)`,
  `snapshot_mesh(rendered, values)`, `snapshot_stl(rendered, values)` and,
  when it declares `brep` true, `snapshot_shape(rendered, values)`.

A subclass MAY extend `materialize(rendered)` on any base by calling the
base's implementation; the artifacts it then holds are the ones the base
published.

A subclass that declares its own metaclass SHALL derive it from the metaclass
of the base it subclasses (`NodeMeta`, at `machinome.node.declarative`).

#### Scenario: A SCAD-presented mesh leaf needs no producer of its own

- **WHEN** a subclass of the OpenSCAD node family's leaf base implements only
  `render()` returning a solid2 object, and is built with OpenSCAD available
- **THEN** its `.scad` is written by the family's leaf base and its STL is
  rendered by OpenSCAD from it, and a `LeafNode` subclass that implements only
  `render()` and an `as_scad()` method is refused for producing no STL

#### Scenario: A leaf presents its own artifact by artifact_import

- **WHEN** a `LeafNode` subclass implements `materialize()` publishing its
  STL and `present()` returning `self.artifact_import(self.local_stl)`
- **THEN** it is assembled, and when its parent's `.scad` is generated with
  the OpenSCAD node package installed, that SCAD imports the artifact by a
  path that resolves from the parent's `.scad` directory, exactly as a core
  adapter's does; a build writes no `.scad` for the leaf itself

#### Scenario: A self-materializing mesh leaf needs no SCAD hook

- **WHEN** a `LeafNode` subclass implements `render()` and `materialize()`
  publishing its STL, and no `present()`
- **THEN** it is assembled, and its presentation imports its STL artifact

#### Scenario: A sheet leaf supplies the four hooks

- **WHEN** a `SheetLeafNode` subclass implements `profile()` and the four
  backend hooks by their public names
- **THEN** it builds its STL, BREP and DXF, and the sheet rules of the
  `sheet-parts` capability refuse its authoring mistakes as they refuse
  `Build123dSheetNode`'s

#### Scenario: A flexible leaf supplies the five hooks

- **WHEN** a `FlexibleNode` subclass declares a port per parameter, its `tech`,
  and implements the five backend hooks by their public names
- **THEN** it is published in the document as a flexible object, its snapshot
  STL is written per binding, and its `shape()` is evaluated at the bound
  instant, as `MolejoNode`'s are under the `flexible-parts` capability

#### Scenario: Extending materialize keeps the base's artifacts

- **WHEN** a `BrepLeafNode` subclass extends `materialize()` and calls the
  base's implementation inside it
- **THEN** the `.brep` and `.stl` written are those the base would have
  written, with the same stamps and source records

### Requirement: The namespace guard is optional

A leaf MAY declare `namespace`, a module prefix. When it does, validation
SHALL refuse a render result whose type's module does not start with that
prefix, naming the node, the namespace and the type, before any artifact is
written. When it declares none, no module check is made.

`BrepLeafNode` SHALL declare no namespace. A B-rep leaf whose render returns
the engine's currency SHALL be admitted without declaring one: admission of
a B-rep render is the conversion hook's, under the `brep-geometry`
capability, and does not depend on the module of the kernel binding.

#### Scenario: A declared namespace refuses a foreign render

- **WHEN** a leaf declaring `namespace = 'solid2'` renders an object from
  another library
- **THEN** validation raises naming the node, `solid2` and the type, and no
  artifact is written

#### Scenario: A B-rep leaf rendering the engine's currency declares nothing

- **WHEN** a `BrepLeafNode` subclass with no `namespace` renders the
  engine's currency
- **THEN** it is validated, converted and built as if it had declared the
  binding's module

### Requirement: A leaf publishes an artifact through one call

`LeafNode.publish_artifact(path, write)` SHALL be the one way a leaf writes an
artifact of its own. `path` SHALL be one of the node's artifact paths: a path
beginning with the node's `basepath`; any other path SHALL be refused naming
the node and the path, before `write` is called.

When the artifact at `path` is current for the node's sources, the call SHALL
do nothing, SHALL NOT call `write`, and SHALL return false. Otherwise it SHALL
call `write` with a temporary path in the artifact's directory, then stamp
that file with the node's `mtime_ns` and put it in place of `path` together
with the record of the node's `source_digest` and `source_fingerprint`, in the
one step the core uses for every artifact, and SHALL return true. If `write`
raises, nothing SHALL be published: the previous artifact and its record stay
as they were, and the temporary file is removed.

A file published this way SHALL be byte for byte, and record for record,
what the core's own publication writes for the same content.

#### Scenario: A stale artifact is written and recorded

- **WHEN** a leaf whose STL is absent calls `publish_artifact(stl_file,
  write)`
- **THEN** `write` is called once with a temporary path, the STL is in
  place stamped with the node's `mtime_ns`, its source record names the
  node's digest and fingerprint, and the call returns true

#### Scenario: A current artifact is not rewritten

- **WHEN** a leaf whose STL is current calls `publish_artifact(stl_file,
  write)`
- **THEN** `write` is not called, the file's observation is unchanged, and
  the call returns false

#### Scenario: A failing writer publishes nothing

- **WHEN** `write` raises
- **THEN** the error propagates, the previous artifact and its record are
  unchanged, and no temporary file is left in the directory

#### Scenario: A path that is not the node's is refused

- **WHEN** a leaf calls `publish_artifact` with a path outside its
  `basepath`
- **THEN** the call raises naming the node and the path, and `write` is not
  called

### Requirement: A leaf states its source identity through declared members

A node's sources SHALL be stated through three declared members, and the
core SHALL derive every artifact's stamp and source record from them:

- `get_source_file()`: the file the node's build directory and artifact names
  are anchored on, the node's defining module by default. A leaf whose part
  comes from a file outside Python overrides it to return that file, and sets
  whatever attribute that file is declared by before calling the base's
  constructor, which reads it.
- `files`: the node's tracked source set. A subclass MAY add contributors to
  it after the base's constructor has run.
- `source_recipe`: what decides the node's artifacts beyond its tracked
  files, as a string, or `None`, the default. A node declaring one SHALL have
  it folded into the source digest and the source fingerprint of every
  artifact it publishes, so changing the recipe alone makes those artifacts
  stale. A node declaring `None` SHALL have exactly the digest and
  fingerprint it had before this member existed. `source_recipe` is read
  whenever the core computes the node's digest or fingerprint, so a node MAY
  raise `SourceChanged` from it to refuse a source generation that is no
  longer the one it was built from.

`mtime_ns`, `source_digest` and `source_fingerprint` are derived by the core
and SHALL NOT be overridden.

A leaf whose part comes from a file outside Python SHALL use, from
`machinome.node.sources`: `require_source_file` to refuse an undeclared,
missing or out-of-project file at construction, under the `node-model`
capability; `source_closure` to add a wrapper module's import closure to
`files`; and the mixin `ExternalSourceIdentity`, which makes the wrapper
module's project-relative path part of the node's artifact identity, as
ADR-155 specifies. A leaf that reads a foreign file while rendering SHALL tie
the read to the active source generation with `consumed_source` or
`coherent_read` from `machinome.source_generation`, and a node refusing a
changed source raises that module's `SourceChanged`. These members are
declared for leaves even though the project contract that `vet` enforces
does not offer `machinome.source_generation` to a project.

`require_source_file(klass, attribute, declared, path=None)` SHALL refuse a
`declared` value that names no file — `None` or an empty string — first,
before anything else, in the shape the `node-model` capability states. Called
with the declared value alone, it SHALL resolve that value against the
directory of the module defining `klass`, an absolute value resolving to
itself, judge the resolved path, and return it. Called with a `path` its
caller resolved, it SHALL judge that path as it always has and return it. A
leaf that resolves its declaration through the first form refuses an
undeclared source without joining it itself.

#### Scenario: A source recipe alone makes artifacts stale

- **WHEN** a B-rep leaf declaring a `source_recipe` is built, and is then
  constructed again with the same tracked files and a different recipe
- **THEN** its `.brep` and `.stl` are not current, and building writes them
  again with the new digest and fingerprint recorded

#### Scenario: No recipe changes nothing

- **WHEN** a node that declares no `source_recipe` is built
- **THEN** its artifacts' bytes, stamps and source records are those it had
  before `source_recipe` existed

#### Scenario: The recipe reaches every artifact of the node

- **WHEN** a node declaring a `source_recipe` publishes a `.scad`, an `.stl`,
  a `.brep` or a marking artifact
- **THEN** each artifact's recorded digest and fingerprint include the recipe

#### Scenario: An external-file leaf keeps its identity under the public mixin

- **WHEN** `StlNode`, `StepNode`, `OpenScadNode` and `JScadNode` mix in
  `ExternalSourceIdentity`
- **THEN** every artifact name they produce is the one they produced with the
  private mixin before

#### Scenario: A declaration given alone is resolved beside its module

- **WHEN** a leaf calls `require_source_file(type(self), 'mesh_source',
  self.mesh_source)` with `mesh_source = 'part.stl'` declared in a module
  whose directory holds `part.stl`
- **THEN** the call returns the real absolute path of that file, the path
  the four-argument call would have been given, and a subclass declaring no
  `mesh_source` is refused with `ValueError` naming it and `mesh_source`

### Requirement: What a subclass must not override

A subclass SHALL NOT override the framework's lifecycle or currency:
`assemble()`, `shape()` on `BrepLeafNode`, `render()` on `SheetLeafNode`,
`mtime_ns`, `mtime`, `source_digest`, `source_fingerprint`, `uniq_id`,
`children`, `time`, or any member whose name begins with an underscore. What a
subclass overrides beyond the members this capability declares is outside the
contract, and the core makes no promise about it across contract versions.

#### Scenario: The FreeCAD stand-in overrides only declared members

- **WHEN** the members the validated machinome-freecad leaf defines are
  compared with this capability's declared members
- **THEN** every member it overrides is a declared one

### Requirement: What the core guarantees a leaf

For a subclass that keeps to the contract, the core SHALL guarantee:

- its artifact paths, `stl_file` and, for a B-rep leaf, `brep_file`, named
  from its source file and its parameter-hashed `uniq_id`, under its
  project's build directory, with `basepath` their common stem, under which a
  leaf names any other artifact it keeps, and `local_stl` the STL's name for
  an import in a presentation;
- that every artifact it declares in `kept_artifacts()` survives the build's
  sweep while it is in the published tree;
- that each artifact is produced only when it is not current, is stamped with
  the node's `mtime_ns`, carries the record of its sources, and replaces the
  previous artifact by rename, so a reader never sees a partial file;
- for a B-rep leaf, that it is prepared again, and that a build does not take
  its published model as current, while an artifact it declares in
  `kept_artifacts()` is not current, so a kept artifact lost or stale alone is
  produced again by the leaf's `materialize`; a mesh leaf's kept artifacts do
  not decide when it is prepared;
- for a B-rep leaf, that a path it declares in `kept_artifacts()` which is
  still not current once its preparation's `materialize` has returned is
  refused, with an error naming the node, its class and the path and saying
  that a kept artifact is published in `materialize` through
  `publish_artifact`, so its build fails and never retries without end;
- for a B-rep leaf, `brep` true, `shape()` in the node's local frame in the
  engine's currency, reloaded from a current `.brep` without rendering, and
  never a stale shape for a replaced `.brep` (the `brep-geometry`
  capability);
- its place in the tree: naming from the parent's attribute, placement
  operations, joints and frames, and its entry in the viewer document;
- that the B-rep engine is resolved only on the paths the
  `brep-engine-dependency` capability lists.

No subclass SHALL need to evict, invalidate or reset a core cache to keep
these guarantees.

#### Scenario: A replaced artifact needs no eviction by the subclass

- **WHEN** a B-rep leaf's `.brep` is replaced by the core's publication under
  an unchanged source mtime and the leaf's `shape()` is read again in the
  same process
- **THEN** the new shape is returned without the subclass calling anything to
  invalidate the old one

#### Scenario: A B-rep leaf's lost kept artifact alone is produced again

- **WHEN** a B-rep leaf that publishes one more artifact in `materialize`
  through `publish_artifact` and declares it in `kept_artifacts()` has been
  built, and that artifact alone is removed
- **THEN** the leaf is not skipped when prepared, the artifact is written
  again while its `.brep` and `.stl` are not, and until then a build does not
  report its published model current

#### Scenario: A declared kept artifact that materialize leaves stale is refused naming it

- **WHEN** a B-rep leaf declares in `kept_artifacts()` a path its
  `materialize` never publishes, and it is assembled, or its project is
  built with `machinome build`
- **THEN** the assembly raises naming the node, its class and the path and
  saying that a kept artifact is published in `materialize` through
  `publish_artifact`, and the build ends with a failed exit carrying that
  sentence

#### Scenario: A leaf keeping nothing is skipped as before

- **WHEN** a B-rep leaf that keeps no artifact, and an OpenSCAD-family leaf
  whose kept `.scad` is missing, have current STL (and, for the first, BREP)
  artifacts
- **THEN** each is skipped when prepared, as it was before kept artifacts
  joined a B-rep leaf's currency

### Requirement: The contract is versioned and a declaration is checked

The core SHALL declare one integer, the leaf contract version it speaks, as
`CONTRACT` in `machinome.node.leaf`, which is `3`: version 2 removed
`as_scad`, `scad_file` and `generate_scad` from `LeafNode`, declared `present`
and the capability set of "A leaf declares its kind as one set on the leaf
base", and changed `generate_stl`, which no longer hands a leaf to OpenSCAD;
version 3 renamed the declared member `exact` to `brep` and the base
`ExactLeafNode` at `machinome.node.exact_leaf` to `BrepLeafNode` at
`machinome.node.brep_leaf`. A change to the meaning of a declared member, or
the removal or renaming of one, SHALL change that number in the same change.

A class MAY declare the version it was written against as the class attribute
`leaf_contract`, as an integer literal in its own body. When a subclass of
`LeafNode` declares `leaf_contract` in its own body, the system SHALL compare
it with `CONTRACT` when the class is created and, when they differ or the
declared value is not an integer, SHALL raise `TypeError` naming the class,
the version it declares, the version the core speaks and
`machinome.node.leaf`, so the class does not exist. A class that does not
declare `leaf_contract` in its own body is not checked; a subclass inherits
its parent's declaration without being checked again.

#### Scenario: A matching declaration is admitted

- **WHEN** a `LeafNode` subclass declares `leaf_contract = 3` and the core
  speaks 3
- **THEN** the class is created and its instances build normally

#### Scenario: A mismatched declaration is refused naming both versions

- **WHEN** a `BrepLeafNode` subclass declares `leaf_contract = 2` and the
  core speaks 3
- **THEN** defining the class raises `TypeError` naming the class, 2, 3 and
  `machinome.node.leaf`

#### Scenario: A project leaf declares nothing and is not checked

- **WHEN** a project defines a `CadQueryNode` subclass with no
  `leaf_contract`
- **THEN** the class is created as before, and so is a subclass of a class
  that declared a matching version

### Requirement: A leaf declares its kind as one set on the leaf base

What the core asks a node of a leaf kind SHALL be one set of members, declared
with a default on the node base so every node answers, and documented together
on `LeafNode` with this meaning:

- `rigid`, a class attribute: the node is a time-invariant solid with a cached
  STL, in the piece and artifact sets;
- `flexible`, a class attribute: its shape is a function of its bound ports;
- `brep`, a property: it exposes boundary-representation geometry through
  `shape()`;
- `optimize`, a class attribute: a presentation imports its STL when true, and
  carries what it rendered when false, in which case it is prepared on every
  build;
- `present(rendered)`: its presentation of one render; `presentation()`: its
  own presentation, its artifact imports resolving from its own build
  directory;
- `kept_artifacts()`: the paths of the artifacts beyond its STL, BREP and
  markings that a build keeps for it, `()` by default;
- `generate_stl()`: make its STL current;
- `stl_file`, `brep_file`, `basepath`, `local_stl`: its artifact paths;
- `base_mesh()`: its geometry in its own frame; `declared_markings()`: its
  declared markings.

No member of the set SHALL name a modelling technology. No module of the core
SHALL ask a node for a member of the set through `getattr` with a default or
through `hasattr`: it SHALL read the member, and a stand-in for a node, in the
framework's own suite, SHALL declare the members the code it stands in for
reads.

#### Scenario: The core reads the set directly

- **WHEN** every module under `machinome/` is parsed for calls of `getattr`
  with three arguments and of `hasattr` whose attribute is a member of the set
- **THEN** none is found

#### Scenario: A leaf written outside the core answers the whole set

- **WHEN** a `LeafNode` subclass defined outside `machinome/` that declares
  only `render()` and `materialize()` is asked each member of the set
- **THEN** each answers with the base's default meaning: rigid, not flexible,
  not `brep`, optimizing, presenting an import of its STL, keeping no other
  artifact

#### Scenario: A kept artifact survives the sweep by declaration

- **WHEN** a leaf whose `kept_artifacts()` names a file beside its STL is built
  and the build publishes and sweeps
- **THEN** that file is still present while the leaf is in the tree, and gone
  after a build of a tree without the leaf, with no rule of the sweep naming
  its suffix

