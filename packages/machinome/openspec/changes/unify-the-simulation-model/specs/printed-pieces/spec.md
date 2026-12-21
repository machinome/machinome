## MODIFIED Requirements

### Requirement: Printed piece identity is content-derived

A **printed piece** is one distinct solid to manufacture. The system SHALL
identify a piece by a fingerprint of the built artifact's content, never by the
node class, its constructor parameters, its tree name, or its artifact path.

Two rigid nodes whose built artifacts have identical content SHALL be reported
as the same piece even when they come from different classes, different
parameters, or different source files. Rigid nodes whose artifacts differ in
content SHALL be reported as different pieces, including mirrored or otherwise
handed variants of the same shape.

An artifact's **content** is the multiset of its oriented triangles, with
their coordinates exactly as the artifact records them. How the artifact
encodes them SHALL NOT affect piece identity: the order its facets are written
in, which vertex of a facet is written first, its header, its stored normals
and its attribute words are encoding, not content (ADR-145). Winding is
content, so a facet is only ever rotated, never reflected.

Placement operations are applied outside the built artifact, so they SHALL NOT
affect piece identity: the same solid positioned differently, or moved by a
driver, remains one piece.

#### Scenario: A repeated part is one piece

- **WHEN** an assembly instantiates the same parameterized part sixteen times at
  sixteen different poses
- **THEN** the published document reports one piece with a count of sixteen, and
  all sixteen tree nodes reference that piece

#### Scenario: Identical geometry from different classes is one piece

- **WHEN** two node classes with different names produce artifacts with
  identical content
- **THEN** both are reported as a single piece whose contributing sources and
  model references include both

#### Scenario: One triangle set written in another order is one piece

- **WHEN** a CAD backend writes the same oriented triangles of two identical
  solids in different facet orders, as OpenSCAD 2021.01 does from run to run
- **THEN** both are reported as a single piece

#### Scenario: Handed variants stay distinct

- **WHEN** two nodes produce artifacts whose content differs, such as a
  left-handed and a right-handed variant of one shape
- **THEN** they are reported as two pieces

### Requirement: The inventory is additive to the published document

The inventory SHALL be published as a top-level `pieces` list beside `root`,
ordered by first encounter in the document tree, and every rigid node in the
tree SHALL carry a `piece` field holding its piece id. Existing node fields,
including `model`, SHALL keep their current meaning, and the document SHALL
keep declaring its current format and version: this growth is additive, so a
consumer reading only previously published fields is unaffected.

A **marking** published on a rigid node under the `markings` capability SHALL
NOT enter this inventory and SHALL NOT carry a piece id. A piece is one thing
to print, identified by the content of a built solid; a marking's artifact is a
surface the maker applies, paints or co-prints, and reporting it as a piece
would put a part in the bill of materials that no maker handles — which is the
exact failure that modelling each glyph as its own leaf commits. A part's
piece id and the whole inventory SHALL therefore be identical whether or not
its parts declare markings.

#### Scenario: An existing consumer keeps working

- **WHEN** a consumer written against the previous document reads a document
  containing the inventory
- **THEN** it finds the same `format`, `version` and `root` tree,
  with every previously published node field unchanged

#### Scenario: A tree node resolves to its piece

- **WHEN** a consumer reads a rigid node from the tree
- **THEN** the node's `piece` id matches exactly one entry in the top-level
  `pieces` list

#### Scenario: A marking is not a printed piece

- **WHEN** a document whose parts declare markings publishes its inventory
- **THEN** the `pieces` list is exactly the list the same tree publishes
  without the markings, no entry names a marking artifact, and no marking entry
  carries a `piece`
