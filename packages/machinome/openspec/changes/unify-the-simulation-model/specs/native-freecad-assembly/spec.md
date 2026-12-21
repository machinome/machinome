## MODIFIED Requirements

### Requirement: Native assembly declaration and selected coordinate reference

The system SHALL export `FreeCADAssemblyNode` and `FreeCADJoint` from `machinome.node.freecad`. A subclass SHALL declare `freecad_source` naming its FCStd source, resolved relative to the Python module declaring that attribute. A class-body `alias = FreeCADJoint("Joint001")` SHALL select the existing imported revolute coordinate by native internal Name and SHALL be accepted as the target of an ordinary `Driver.drives(alias)` relation. The reference SHALL accept no replacement axis, frame, zero, type or range. Native existence and coordinate compatibility SHALL be checked after native resolution and before relation binding and simulation graph compilation.

Importing the public module or declaring the Python class SHALL NOT open CAD or require a FreeCAD runtime. Realizing a native assembly SHALL resolve its source before instance relations or simulation enumeration consume it. Every model instance SHALL own fresh nodes, joint arguments and bound slots; native mechanics SHALL NOT be mutable class-shared state.

Positive Dum-E scenarios in this capability SHALL use the explicitly project-repaired, constraint-consistent native copy described below. The untouched pinned upstream source SHALL remain negative admission evidence; repaired-source success SHALL NOT be reported as acceptance of that untouched source.

#### Scenario: The example constructs and moves

- **WHEN** the following class is instantiated from a valid supported source and its simulation is run

```python
from machinome.node.freecad import FreeCADAssemblyNode, FreeCADJoint
from machinome.simulation import Driver, Sim

class DumE(FreeCADAssemblyNode):
    freecad_source = "cad/MA_Dum_E_v2_Assembly.FCStd"
    turntable = FreeCADJoint("Joint001")
    turn = Driver(default=0, unit="deg")
    turn.drives(turntable)

sim = Sim(DumE())
sim.signal("turn", to=150, duration=1.0)
sim.run(1.0)
```

- **THEN** the relation addresses the native `Joint001` coordinate without any project-authored joint, frame or mechanical-limit declaration

#### Scenario: Source resolution does not depend on process cwd

- **WHEN** a supported subclass declares a relative source and is instantiated from another working directory or through an inheriting subclass in another module
- **THEN** the source resolves from the module that declared `freecad_source`

#### Scenario: Native selectors are not display labels

- **WHEN** a reference names an editable Label instead of the native internal Name, or selects a missing or fixed joint
- **THEN** realization refuses it naming the source, selector and type where present, and reports the available moving native Names

#### Scenario: Two instances are independent

- **WHEN** two instances of one native assembly class are simulated with different turntable signals
- **THEN** each retains its own coordinate values and placements and neither changes shared class declarations or the other's pose

### Requirement: Native coordinate conventions and enabled bounds are preserved

The system SHALL derive the native revolute coordinate, zero, positive orientation and own-rest-frame line from resolved native connector frames, offsets and placement semantics. A saved pose SHALL NOT be assumed to be coordinate zero, and a generic `Angle` property unrelated to the revolute coordinate SHALL NOT provide its value. Angular coordinates and limits SHALL be exposed in degrees with explicit unit validation. Each enabled native minimum or maximum SHALL become that side of the ordinary imported joint range; a disabled side SHALL be unbounded regardless of its stored number. Invalid nonfinite or reversed enabled bounds SHALL refuse import.

An imported-coordinate alias SHALL resolve to the original physical endpoint for reads, relation binding, state compilation and duplicate-writer checks. It SHALL create no second bank slot, coordinate or independently bound proxy. An uncommanded revolute SHALL retain its resolved saved coordinate as its guarded rest value and remain available to the machine; source defaults SHALL NOT overwrite a relation's binding.

#### Scenario: A nonzero saved pose keeps native zero

- **WHEN** an authored fixture saves a revolute at a nonzero coordinate and the project then commands zero and a positive angle
- **THEN** both poses match native FreeCAD reference placements within the declared tolerances rather than rotating from a new zero at the saved pose

#### Scenario: Disabled zero bounds do not lock the arms

- **WHEN** Dum-E's `Joint003`, `Joint004` and `Joint005` have disabled minimum and maximum flags with stored zero values
- **THEN** their imported coordinates are unbounded and a nonzero command on each is admitted and reproduces its native pose

#### Scenario: One-sided limits are respected

- **WHEN** an authored revolute enables only a minimum or only a maximum
- **THEN** only that side limits motion and the disabled side remains unbounded

#### Scenario: The alias has one physical identity

- **WHEN** two declared references select one native Name
- **THEN** they read the same physical endpoint and ordinary duplicate-writer checks refuse competing bindings; the simulation does not bank an additional coordinate under either alias

#### Scenario: Uncommanded native freedoms have rest values

- **WHEN** the Dum-E example binds only the turntable
- **THEN** all four imported revolutes have one rest coordinate, the three uncommanded ones retain native saved values, and fresh enumeration or rendering advances none of them

### Requirement: Imported limits govern ordinary admission

Native imported bounds SHALL be ordinary joint mechanical ranges consumed by existing initialization, binding and admission rules. The project's driver default or explicit initial state SHALL command the existing native coordinate and SHALL be validated against its enabled bounds. An initial out-of-range value SHALL be refused without silently changing native zero or range. A signal carrying the coordinate past an enabled bound SHALL be halted at that bound and its status reported as `blocked`, the clock going on, as every declared range halts the signals it reads; a signal to a valid in-range target SHALL complete. A driver range SHALL remain presentation metadata and SHALL NOT replace native mechanical bounds.

#### Scenario: The repaired baseline maximum admits 150 degrees

- **WHEN** a fresh Dum-E simulation uses the documented consistent project-repaired baseline, starts its turntable at 0 degrees using native 0–180 degree limits, is sent a signal to 150 degrees over one second and is run for that second
- **THEN** the physical turntable reaches 150 degrees, the signal's status is `completed`, and downstream occurrences have the matching native pose

#### Scenario: A native limits-only change blocks at 120 degrees

- **WHEN** the source is rebuilt from a FreeCAD-authored variant of that same repaired baseline changing only `Joint001.AngleMax` from 180 to 120 at a common valid saved pose and the unchanged project simulation sends a signal to 150 degrees
- **THEN** the physical turntable stops at 120 degrees and the signal's status is `blocked` without any project-authored limit edit

#### Scenario: An invalid initial command is refused

- **WHEN** an initial default or `state=` commands beyond an enabled native bound
- **THEN** construction refuses with the source/joint Name, requested value, bound and unit rather than clamping or inventing a new mechanical zero

### Requirement: Native parity and originating-project evidence establish acceptance

Acceptance SHALL include original-source inconsistency refusal, execution in the recorded native runtime and independently compared native/machinome world placements on the explicitly project-repaired consistent source, plus its unchanged-public-API Dum-E limits-only experiment. Static XML inventory, mocked importer success, solver status zero or correct target angle alone SHALL NOT establish native compatibility. At multiple turntable poses and at least one nonzero pose of each other revolute, all nine occurrences SHALL agree with the native reference within 0.01 mm translation and 0.001 degree orientation. All eight connections, four physical coordinates, saved/resolved placements, grounding and fixed-edge relative transforms SHALL be checked. The repaired-baseline limits-only variants SHALL have unchanged geometry and common saved placements within recorded tolerances. Source repair SHALL NOT weaken or replace any full-motion gate.

The completed record SHALL include source/runtime identities, native inventory and frames, constraint residuals, tolerances and maximum measured errors, signal statuses, source-change refresh observations, setup/correction effort, manual mappings and encountered failures. The native issue/correction records SHALL remain project-owned, linked from adapter acceptance evidence. Full adapter/native/project/framework validation SHALL be rerun after the admission change and repair against the recorded framework reference commit. A geometry-only STEP control from the repaired baseline SHALL record the mechanical declarations it needs and the edit needed after the native maximum change. Adapter-owned fixtures SHALL be authored synthetic assets with explicit provenance; ambiguous upstream CAD SHALL remain in the originating project's pinned submodule rather than be copied into adapter fixtures. Existing STEP/mate/simulation and exported motion behavior SHALL remain valid without a new viewer engine or document field/version.

#### Scenario: Independent native placement comparisons pass

- **WHEN** the complete admitted project-repaired Dum-E carrying tree is evaluated at the prescribed native reference poses
- **THEN** the record reports each tested pose and worst translation/orientation error, all within acceptance tolerances

#### Scenario: A mocked importer alone is insufficient

- **WHEN** unit tests or earlier provisional limit observations pass but original-source refusal or the repaired full native motion/limits-only/STEP gates have not been executed successfully
- **THEN** the change remains incomplete and its record identifies the missing empirical proof

#### Scenario: Existing consumers retain their contracts

- **WHEN** unchanged STEP models and existing declared-joint and mate models are built, simulated and exported after this change
- **THEN** their existing behavior and document format remain valid and models without native FreeCAD declarations do not require FreeCAD

### Requirement: The FreeCAD node package and its documented public contract

The implementation SHALL be the distribution `machinome-node-freecad` of the machinome repository, in its directory `packages/machinome-node-freecad/`, importing as the package `machinome.node.freecad`, installed by the framework's extra `machinome[freecad]`, numbered with the framework and distributed under the licence of the whole set. It SHALL depend on the framework and SHALL require no FreeCAD-specific edits, monkeypatches or copied native implementation in the framework's core, which reaches it only through the table of supported node types. Any unavoidable core integration failure SHALL be reported as evidence before a separate framework change is proposed. Incorporated third-party material SHALL retain its original copyright/licence and change notices, recorded in the framework's `CREDITS.md`. The package SHALL NOT redistribute the provisioned FreeCAD binary, and no extra SHALL install FreeCAD.

The package SHALL document its public imports, source-path resolution, native selector Names, supported graph, optional runtime setup, supported machinome compatibility, command/status observation and source-refresh behavior in the framework's manual. The independent empirical author SHALL be able to construct and validate the simulation through that documented public API without calling adapter-private importer methods. Required native runtime absence SHALL fail clearly at point of use while plain imports and existing machinome-only models remain usable.

The package's tests SHALL run in the framework's suite where `MACHINOME_FREECAD_ROOT` is set, and each of its test modules SHALL be reported skipped, with a reason naming that variable, where it is not.

#### Scenario: Core remains independent

- **WHEN** machinome is installed and used without machinome-node-freecad or a FreeCAD runtime
- **THEN** its existing imports, supported builds and simulation behavior remain valid

#### Scenario: The documented example requires no private importer calls

- **WHEN** the independent Dum-E author follows the package public documentation
- **THEN** source realization, native coordinate selection, signals and runs work using FreeCADAssemblyNode, FreeCADJoint and the existing framework public APIs only

#### Scenario: Packaged provenance is retained

- **WHEN** wheel and source distributions are built and inspected
- **THEN** the package's licence texts are included, the worker is present, FreeCAD binaries and FCStd documents are absent, `machinome~=<version>` and `machinome-engine-brep~=<version>` are declared with the framework's version, and the framework's `CREDITS.md` records what the package calls and what its worker adapted

#### Scenario: The suite without a runtime skips the native tests

- **WHEN** the framework's suite runs where `MACHINOME_FREECAD_ROOT` is not set
- **THEN** each of the four FreeCAD test modules is reported skipped with a reason naming `MACHINOME_FREECAD_ROOT`, and none of their tests fails or errors

## RENAMED Requirements

- FROM: `### Requirement: Imported limits govern ordinary running admission`
- TO: `### Requirement: Imported limits govern ordinary admission`
