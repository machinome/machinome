## MODIFIED Requirements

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
