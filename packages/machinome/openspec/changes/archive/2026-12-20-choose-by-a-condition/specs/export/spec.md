## ADDED Requirements

### Requirement: A document that publishes a conditional declares version 15

A conditional SHALL be published in the scalar expression language as
`(C ? A : B)`, OpenSCAD's own conditional, wherever an expression is published:
an operation, a flexible part's parameter, a `bindings` entry, a running
program and a clocked machine. `C` SHALL always be a comparison, written in
place or published once in `bindings` and read by its entry's name: a
condition whose expression is not already one SHALL be published as
`(c != 0)`. A subexpression of a side SHALL be shared through `bindings` as
any other, and a conditional published only in a `bindings` entry SHALL
count for the version.

A document that publishes a conditional anywhere SHALL declare version 15,
read off the document's own expressions as the other content gates are. This
gate SHALL dominate every earlier step of the ladder, the version 14 colour
gate included; the execution kind SHALL still be identified by the `clocked`
or `program` payload, the absence of both identifying a posed document and
both together forbidden. A document that publishes no conditional SHALL keep
the version and the bytes it had before this change; a conditional with a
plain-number condition chose at once and publishes nothing new. A consumer
unable to read version 15 SHALL refuse it before rendering.

#### Scenario: A posed placement chosen by a driver

- **WHEN** a posed model translates a part by `when(lever > 0.5, 10, 0)` and is
  built
- **THEN** the operation reads `((lever > 0.5) ? 10 : 0)` and the document
  declares version 15 with neither `program` nor `clocked`

#### Scenario: A condition that is not a comparison

- **WHEN** a placement is `when(lever, 10, 0)` for a symbolic `lever`
- **THEN** it is published as `((lever != 0) ? 10 : 0)`

#### Scenario: Version 15 keeps each execution kind

- **WHEN** posed, running and clocked roots each publish a conditional
- **THEN** each declares version 15 and carries exactly its own payload

#### Scenario: Other documents do not move

- **WHEN** the existing producer fixtures, and a model whose `when` calls all
  had plain-number conditions, are published
- **THEN** their versions and bytes are those of the producer before this change

### Requirement: The engines' corpora exercise the conditional

The running conformance corpus SHALL carry a machine whose running law holds a
conditional with a side not chosen that leaves its domain during the script,
and one whose declared range's bound holds a conditional; the clocked
conformance corpus SHALL carry the bench whose two bounds are the seat line
written with `when`. Each generator SHALL refuse to write a corpus that does
not exercise a conditional in a planned law or bound, beside the features it
already refuses to miss, and its framework replay SHALL reproduce it.

#### Scenario: A corpus without the conditional is refused

- **WHEN** the running or the clocked generator is run with its conditional
  machine removed
- **THEN** it refuses to write, naming the conditional as uncovered

## MODIFIED Requirements

### Requirement: State-selected node colors carry an explicit format gate

A live document containing a symbolic color choice SHALL publish that node's `color` as exactly `{when: <scalar expression>, on: '#RRGGBB', off: '#RRGGBB'}` and declare document version 14, or version 15 when the document also publishes a conditional (`(C ? A : B)`) in any expression. `when` SHALL be a string in the existing scalar expression grammar and SHALL use the existing shared-binding machinery, with the same qualified scope as placement. This content gate SHALL dominate the earlier posed, clocked and running version ladders for choice-bearing documents; execution kind SHALL still be identified by its existing `clocked` or `program` payload, with the absence of both identifying a posed document and both together forbidden. No appearance bank or electrical behavior SHALL be published. A color choice SHALL be published in this form whether `machinome.math.when` or the deprecated `machinome.color.color_when` made it, and the two SHALL publish the same bytes for the same arguments.

Ordinary build, export and snapshot producers SHALL use the common color serialization. A numeric snapshot containing only a selected static hex SHALL retain that legacy color form, since it contains no deferred choice. Documents without a symbolic choice or a conditional SHALL retain their existing color representation, version and bytes. A consumer unable to honor version 14 SHALL refuse it before rendering, rather than silently displaying a static color.

#### Scenario: A live observed glass publishes its choice

- **WHEN** the glass's state-dependent color is built or exported through the standard producer
- **THEN** its existing node and model reference carry one conditional color and the document declares version 14

#### Scenario: Version 14 preserves all three execution modes

- **WHEN** posed, clocked and running roots each carry a symbolic color choice
- **THEN** each declares version 14 and retains exactly its own execution payload semantics; the posed document is not mistaken for a missing running program

#### Scenario: Static color publication remains compatible

- **WHEN** a document carries only hex/None colors, including the numeric result of a constant `color_when` or `when` call
- **THEN** its version and serialized bytes remain those of the existing producer

#### Scenario: Shared state predicates remain shared

- **WHEN** multiple lamps and placements reuse one predicate graph
- **THEN** normal publication preserves its sharing through bindings rather than duplicating its ancestry per lamp

#### Scenario: An older reader does not silently miss the lamp state

- **WHEN** a version-14 color document is opened by a reader supporting only versions 1–13
- **THEN** it refuses the version before rendering a misleading static lamp

#### Scenario: A colour choice beside a conditional

- **WHEN** a document carries a symbolic color choice and a conditional placement
- **THEN** it declares version 15 and its color is still published as `{when, on, off}`
