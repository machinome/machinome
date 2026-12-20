## ADDED Requirements

### Requirement: A conditional is read and only its chosen side counts

The viewer SHALL advertise API 33 and document versions 1 to 15. In a document
of version 14 or later, the `clocked` payload SHALL identify an event-driven
machine, the `program` payload a mechanistic one, the absence of both a posed
one, and both together SHALL refuse the document. A document declaring a
version below 15 whose expressions hold the conditional `(C ? A : B)` SHALL be
refused by name before anything is rendered. A reader supporting only versions
1 to 14 refuses version 15 by its version list.

Wherever the viewer evaluates an expression holding a conditional — a pose,
the flat pass, a `bindings` entry, a running law or bound, a clocked bound or
event level — the result SHALL be the chosen side's value, its truth read from
the comparison that is the condition, and a side not chosen SHALL throw
nothing and contribute nothing to the result, whatever it holds. Every value
SHALL agree with the producer's in the parity fixture and the running and
clocked corpora the framework generates.

#### Scenario: The seat bench stops where the producer stops

- **WHEN** the framework's bench whose bounds are `when(lift >= 1, -TRAVEL, x)`
  and `when(lift >= 1, TRAVEL, x)` is mounted from its standard export and slid
  with the lever down and then lifted, through ordinary controls
- **THEN** its stops and positions are the producer's

#### Scenario: The lamp chooses its colour

- **WHEN** the framework's lamp whose colour is `when(switch > 0.5, '#ffe684',
  '#b4b1a4')` is mounted and switched off, on and off
- **THEN** `assembly().color` reads `#b4b1a4`, `#ffe684` and `#b4b1a4` and the
  glass is drawn in those colours

#### Scenario: A side not chosen divides by zero

- **WHEN** `((x != 0) ? (1 / x) : 7)` and the same with `(1 / x)` published in
  `bindings` are evaluated at `x = 0`
- **THEN** both give 7, through the walk and through a pose served by the flat
  pass

#### Scenario: Version 15 keeps each execution kind

- **WHEN** standard-produced posed, mechanistic and event-driven documents of
  version 15 are mounted
- **THEN** each runs as its own kind, and the posed one is not taken for a
  running document without a program

#### Scenario: A conditional below version 15 is refused

- **WHEN** a document declaring version 14 carries `(C ? A : B)` in an
  operation
- **THEN** the viewer refuses it before rendering, naming the version
