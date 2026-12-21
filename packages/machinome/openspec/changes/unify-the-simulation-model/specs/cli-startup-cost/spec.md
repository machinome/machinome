## ADDED Requirements

### Requirement: The machine's engine is imported where a machine is compiled

The system SHALL import the simulation's engine — the compile step and the
engine beneath `machinome.simulation` — only where a machine is compiled:
when a `Sim` is constructed, and when a document is published, since every
document carries the compiled `machine` object. Importing
`machinome.simulation`, loading a node, and importing `machinome.motion.ports`
or `machinome.motion.couplings` SHALL NOT import them, so the motion
package's import cost is unchanged.

#### Scenario: Importing the simulation package imports no engine

- **WHEN** a fresh interpreter imports `machinome.simulation`
- **THEN** the compile step and the engine modules are absent from the
  process's imported modules

#### Scenario: Ports and couplings cost what they cost

- **WHEN** `machinome.motion.ports` and `machinome.motion.couplings` are
  imported in fresh interpreters
- **THEN** their imported `machinome` modules are the sets the "The motion
  package is cheap to import" requirement already states, with nothing
  from `machinome.simulation` among them

#### Scenario: A simulation imports the engine on construction

- **WHEN** a `Sim` is constructed over any model
- **THEN** the compile step and the engine are imported then, and no CAD
  backend and no B-rep stack with them

## MODIFIED Requirements

### Requirement: The test framework is imported by the paths that run tests

The system SHALL import `machinome.test` where tests are discovered or run,
not at the module scope of the loader that every node-scoped command goes
through. Importing `machinome.core.loader` SHALL NOT import
`machinome.test`, and therefore SHALL NOT import the B-rep stack.

The system SHALL likewise resolve `machinome.simulation`'s exports on first
access rather than at package import, so reaching
`machinome.simulation.enumeration` — which the serializer does on every
publication — does not import the scenario module and through it the test
framework.

Neither deferral makes the test framework optional. Discovering or running a
test SHALL import it exactly as it does without the deferral, and every name
either package exports SHALL be importable and identical however it is
reached. A name the simulation no longer has is refused as the `simulation`
capability states, with what to write, and not by the deferral.

#### Scenario: Loading a node does not import the test framework

- **WHEN** `machinome.core.loader` is imported in a fresh interpreter
- **THEN** `machinome.test` and `cadquery` are absent from `sys.modules`

#### Scenario: Discovering companion tests still works

- **WHEN** a node's companion tests are discovered
- **THEN** the same `TestCase` subclasses are returned as an eager import
  returns, and the test framework is imported

#### Scenario: Publishing does not import the scenario module

- **WHEN** a build serializes its viewer document
- **THEN** the driver enumeration it needs is available and
  `machinome.simulation.scenario` is not imported

#### Scenario: The simulation package still exports its names

- **WHEN** a consumer imports a name `machinome.simulation` exports
- **THEN** it receives the same object whichever way the name is reached

## REMOVED Requirements

### Requirement: The running engine costs nothing to a model that declares no running time

**Reason**: One engine simulates every machine and no model declares a time
base: the time base and the run-binder marker this requirement spoke of are
gone.

**Migration**: "The machine's engine is imported where a machine is
compiled".
