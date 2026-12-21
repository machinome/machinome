## MODIFIED Requirements

### Requirement: Solid2Node is machinome.node.solid2 over the package

`Solid2Node` SHALL be defined in the module `machinome.node.solid2`, a
`ScadLeafNode` declaring `namespace = 'solid2'`, whose `as_number` evaluates a
SolidPython value through the OpenSCAD binary of
`machinome.node.openscad.binary` exactly as before. The module SHALL define
`adopt(value)`, which returns, for a SolidPython scalar constant (an instance of
SolidPython's `OpenSCADConstant`, including `ScadValue` and the result of
`scad_inline`), the expression graph node the core's own parser reads from the
value's text, or a node carrying that text verbatim when the text is outside the
parser's language, and `None` for any other value; and it SHALL register `adopt`
with the core's expression graph when it is imported. The adopted node SHALL
evaluate as the text would and SHALL carry the text's free names.

#### Scenario: A SolidPython constant in the language

- **WHEN** `adopt` is given a SolidPython scalar constant whose text the
  core's parser reads
- **THEN** it returns the expression graph node the parser reads from that
  text, which evaluates as the text would and carries its free names

#### Scenario: SolidPython arithmetic over a framework value

- **WHEN** `adopt` is given the text constant SolidPython builds for a
  SolidPython operand on the left of a framework value
- **THEN** the returned graph evaluates as the two operands in that order
  would and its free names are the operands' free names

#### Scenario: Text outside the language

- **WHEN** `adopt` is given `scad_inline('$mystery ? 1 : 2')`
- **THEN** it returns a node carrying that text verbatim, which a law or a
  bound refuses as raw text and publication emits verbatim with its existing
  warning

#### Scenario: Not a SolidPython value

- **WHEN** `adopt` is given a number, a string, a framework symbolic value or
  an expression graph node
- **THEN** it returns `None`

#### Scenario: Importing the module registers the adopter

- **WHEN** a fresh interpreter asks `machinome.expression_graph.symbolic` of
  a SolidPython scalar constant before and after importing
  `machinome.node.solid2`
- **THEN** the first answer is `None` and the second is the node `adopt`
  returns for that constant

### Requirement: The package writes the SCAD text of a presentation, byte for byte

`machinome.node.openscad.writer.scad_text(description, fn=None)` SHALL return
the SCAD text of a presentation description the core composed: an artifact
import as OpenSCAD's `import(file = ...)` of its path as given, a colour as
`color` with the given components and alpha, a rotation as `rotate` with the
angle and axis as given, a translation as `translate` with the vector as given,
a union of two or more children as `union`, a union of none as an empty
`union();`, and the geometry a family leaf authored, as SolidPython writes that
object. A scalar in a rotation or translation SHALL be written as SolidPython
writes a parameter value: a number in its own form, and any other value,
including the core's symbolic value and a SolidPython value, by its `str()`,
which for the core's symbolic value is its closed text. With `fn` given, the
text SHALL begin with `$fn = <fn>;` and a blank line. The writer SHALL NOT
re-anchor, round, reorder or otherwise alter what the description holds.

`scad_code(node)` SHALL be `scad_text` of the node's own presentation
(`node.presentation()`, its artifact imports resolving from the node's own build
directory) with the node's `fn` when it declares one; `generate_scad(node)`
SHALL publish that text at `<basepath>.scad`, stamped and recorded like every
artifact, replacing nothing whose bytes, stamp and record already match, and
reusing within one source generation the text already published for the same
full source identity of a rigid node. A family leaf's `scad_code` and
`generate_scad()` SHALL be these for the leaf; `OpenScadNode.scad_code` SHALL be
its source followed by a blank line and the last line of the writer's text of
its presentation, as before.

The writer SHALL write SCAD through SolidPython, so for any tree and any process
the text SHALL be byte-identical to the text the framework wrote for that tree in
that process before the family became a package: no header, comment or
whitespace added or removed, and the `use` and `include` lines SolidPython
prefixes kept.

#### Scenario: A placed, coloured artifact import

- **WHEN** `scad_text` is given a rotation by `30.0` about `[0, 0, 1]` of a
  translation by `[1, 2.5, 0]` of a colour `[1.0, 0.5, 0.0]` with alpha `1` of
  the import of `a/b.stl`
- **THEN** it returns `rotate(a = 30.0, v = [0, 0, 1]) {` over a nested
  `translate(v = [1, 2.5, 0])`, `color(alpha = 1, c = [1.0, 0.5, 0.0])` and
  `import(file = "a/b.stl", origin = [0, 0]);`, tab-indented, exactly as
  SolidPython renders those calls

#### Scenario: A symbolic angle

- **WHEN** a rotation's angle is the core's symbolic value over a driver
- **THEN** the text carries `rotate(a = <text>, v = [0, 0, 1])`, `<text>`
  being the value's closed text, unquoted

#### Scenario: The goldens are unchanged

- **WHEN** the `expression-type` and `scad-presentation` goldens' fixtures are
  built and the SCAD text of every recorded node is read through the writer
- **THEN** every SHA-256 and length equals `tests/data/expression_type_golden.json`
  and `tests/data/scad_presentation_golden.json`

#### Scenario: Authored geometry is written as authored

- **WHEN** a `Solid2Node`'s render result, with an `import_stl` of a project
  file by a relative path inside it, is written
- **THEN** the text is SolidPython's rendering of that object, its import path
  exactly as the project wrote it

#### Scenario: Text after an imported SCAD library keeps its use line

- **WHEN** a process has imported a SCAD library through SolidPython's
  `import_scad` and the writer writes a description holding only artifact imports
- **THEN** the text begins with the `use` line SolidPython prefixes, exactly as
  before the family became a package
