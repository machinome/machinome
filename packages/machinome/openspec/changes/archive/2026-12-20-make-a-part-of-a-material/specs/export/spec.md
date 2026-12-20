## ADDED Requirements

### Requirement: A document that publishes a look declares version 16

A node's `color` SHALL carry the node's own look (`materials` capability) in
one of four forms:

- `null`, when it has none;
- a `#rrggbb` string, when its look equals a plain colour — metallic 0.1,
  roughness 0.6 and transmission 0 — however it was declared: a colour string
  is published as written, as before this change, and any other look as its
  lower-case hex;
- the look object `{"base_color": "#rrggbb", "metallic": m, "roughness": r,
  "transmission_weight": t}`, exactly these four keys, each number from 0 to
  1, for every other look;
- the choice `{"when": C, "on": A, "off": B}`, for a look chosen by state, `C`
  published as the two-colour choice publishes its condition, in the same scope
  and through the same shared bindings as placement, and `A`, chosen where `C`
  is not zero, and `B` each a `#rrggbb` string or a look object.

A document SHALL declare version 16 when any node's `color` is a look object or
a choice with a look-object side, read off the document as the other content
gates are. This gate SHALL dominate the conditional gate (15), the colour gate
(14) and every earlier step of the ladder; the execution kind SHALL still be
identified by the `clocked` or `program` payload, the absence of both
identifying a posed document and both together forbidden. A document whose
looks are all plain colours, chosen or not, SHALL keep the version and the
bytes it had before this change. A consumer unable to read version 16 SHALL
refuse it before rendering. Every producer — build, export and snapshot — SHALL
publish the same forms; a numeric snapshot SHALL publish the look its state
chose.

#### Scenario: A pane of glass

- **WHEN** a posed model with a part declaring only `material = GLASS` is built
- **THEN** that part's `color` is the look object of the glass and the document
  declares version 16 with neither `program` nor `clocked`

#### Scenario: Paint over steel stays a colour

- **WHEN** a part declares `material = STEEL` and `color = Color('#5288a4')`
- **THEN** its `color` is the string `#5288a4`

#### Scenario: A lens chosen between lit and clear

- **WHEN** a lens's `color` is `when(switch > 0.5, Color('#ffe684'), CLEAR)` over
  `material = GLASS`, `CLEAR` letting everything through
- **THEN** its `color` is `{when, on, off}` with `on` the string `#ffe684` and
  `off` a look object whose transmission is 1, and the document declares 16

#### Scenario: Version 16 keeps each execution kind

- **WHEN** posed, running and clocked roots each publish a look object, one of
  them also a conditional
- **THEN** each declares version 16 and carries exactly its own payload

#### Scenario: Documents without a material do not move

- **WHEN** the producer fixtures of `tests/color_project` and
  `tests/when_project`, and the catalogue models of `engines-reconstruction`,
  `printing-presses-reconstruction` and `enigma-i`, are published
- **THEN** their versions and bytes are those published before this change

## MODIFIED Requirements

### Requirement: State-selected node colors carry an explicit format gate

A live document containing a symbolic color choice between two plain colours SHALL publish that node's `color` as exactly `{when: <scalar expression>, on: '#RRGGBB', off: '#RRGGBB'}` and declare document version 14, or version 15 when the document also publishes a conditional (`(C ? A : B)`) in any expression, or version 16 when it also publishes a look object (`materials` capability). `when` SHALL be a string in the existing scalar expression grammar and SHALL use the existing shared-binding machinery, with the same qualified scope as placement. This content gate SHALL dominate the earlier posed, clocked and running version ladders for choice-bearing documents; execution kind SHALL still be identified by its existing `clocked` or `program` payload, with the absence of both identifying a posed document and both together forbidden. No appearance bank or electrical behavior SHALL be published. A color choice SHALL be published in this form whether `machinome.math.when` made it over two `Color`s or two strings, or the deprecated `machinome.color.color_when` made it, and they SHALL publish the same bytes for the same colours written in lower case.

Ordinary build, export and snapshot producers SHALL use the common color serialization. A numeric snapshot containing only a selected static hex SHALL retain that legacy color form, since it contains no deferred choice. Documents without a symbolic choice, a conditional or a look object SHALL retain their existing color representation, version and bytes. A consumer unable to honor version 14 SHALL refuse it before rendering, rather than silently displaying a static color.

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

#### Scenario: Two Colors publish what two strings published

- **WHEN** a lamp's colour is chosen by `when` over `Color('#ffe684')` and `Color('#b4b1a4')`, and its twin by `color_when` over the same strings
- **THEN** both publish the same bytes at version 14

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

A document that publishes a conditional anywhere SHALL declare version 15, or
version 16 when it also publishes a look object (`materials` capability), read
off the document's own expressions as the other content gates are. This gate
SHALL dominate every earlier step of the ladder, the version 14 colour gate
included; the execution kind SHALL still be identified by the `clocked` or
`program` payload, the absence of both identifying a posed document and both
together forbidden. A document that publishes no conditional SHALL keep the
version and the bytes it had before this change; a conditional with a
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

#### Scenario: A conditional beside a look

- **WHEN** a document publishes a conditional placement and a pane of glass
- **THEN** it declares version 16
