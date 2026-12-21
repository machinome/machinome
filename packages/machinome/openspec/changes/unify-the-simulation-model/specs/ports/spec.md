## MODIFIED Requirements

### Requirement: A reused-joint mate handle shares the child slot

Reading a reused-joint mate on an instance SHALL return the same bound coordinate slot as its referenced child's joint; assigning through either spelling SHALL use the same original joint binding and placement path. The handle SHALL create no port slot on its assembly and SHALL not be reported as an assembly-owned coordinate by declared_ports. The child's joint SHALL remain reported once under its original name. Domain and unit of declaration references to the handle SHALL come from that joint without renaming its port metadata. Existing one-binder and wiring refusals SHALL apply to the physical child slot regardless of spelling.

The attachment SHALL add no wiring and SHALL not impose fresh-freedom mate-exclusive binding on the existing joint. If the joint already has an author wiring, that wiring SHALL remain the sole writer under the existing rules. Guarded initialization and unbound reads SHALL behave as they did before attachment. A fresh-freedom mate SHALL retain its separate assembly port and exclusive wiring unchanged.

#### Scenario: A handle reads and writes the original coordinate

- **WHEN** an assembly reads its reused-joint mate handle and child.turn, then binds one spelling in an otherwise permitted phase
- **THEN** both reads identify the same child slot and the original joint places the child once

#### Scenario: A guarded dial default remains permitted

- **WHEN** simulate tests dial.turn.value is None and initializes dial.turn
- **THEN** the guard sees the original unbound state and the ordinary initialization succeeds without a mate-exclusive wiring refusal

#### Scenario: Existing wiring is not taken over

- **WHEN** a child joint already wired from an author coordinate is reused by an attachment
- **THEN** the original wiring remains, no mate wiring is added, and a conflicting assignment through the handle receives the same original wiring refusal

#### Scenario: Enumeration carries no assembly alias

- **WHEN** ports are enumerated on an assembly with one reused-joint mate and on its child
- **THEN** no coordinate entry appears for the mate on the assembly, and the child reports its original joint coordinate once

### Requirement: The motion package holds what moves

The system SHALL provide a package `machinome.motion` whose subject is
what moves and what drives what, laid out as three submodules so that an
import line names the kind of thing it brings in:

- `machinome.motion.ports` — a value that flows between nodes: the port
  declarations, their bound value slot, the binding helper, the
  declaration enumerator, and `Time`, which declares nothing: a model
  declares no time, and `Time(loop=...)`, `Time.running()` and
  `Time.elapsed()` written in a class body SHALL each be refused with
  `TypeError` where the class is created, the message saying what to
  write instead — a motor (`on.drives(part, rate=...)` with
  `on = Driver(default=1)`) for a part that moves as time passes, what
  repeats stated as a law of the part the motor turns, a `State` with
  `commits` for what the machine remembers, an `Instruction` for a
  sequence with an end;
- `machinome.motion.joints` — a pair that places a body: `Revolute` and
  `Prismatic`, their error kind and their enumerator (capability
  `joints`);
- `machinome.motion.couplings` — a law between two coordinates: `Affine`,
  the relation and derived-coordinate kinds, their error kinds and their
  enumerators (capability `couplings`).

The package `__init__` SHALL export no name of its own and SHALL NOT
resolve a submodule's names as attributes of the package, so there is
exactly one import path for each name.

#### Scenario: The submodules hold their kinds

- **WHEN** a consumer imports `machinome.motion.joints` and
  `machinome.motion.couplings`
- **THEN** `Revolute` and `Prismatic` are read off the first and `Affine`
  off the second, and each module's docstring states its subject

#### Scenario: The package itself exports nothing

- **WHEN** a consumer reads any port, joint or coupling name, or `Time`,
  off `machinome.motion` directly
- **THEN** `AttributeError` is raised, so
  `from machinome.motion import RotationalPort` fails at the import and
  the submodule path is the only path

#### Scenario: A time declaration is refused where it is written

- **WHEN** a consumer writes `from machinome.motion.ports import Time` and a
  root's class body declares `time = Time.running()`, `time = Time.elapsed()`
  or `time = Time(loop=60)`
- **THEN** the class is refused where it is created with `TypeError`, the
  message saying what to write instead, and no class is defined

### Requirement: Ports are not node exports

The system SHALL NOT export `Port`, `RotationalPort`,
`TranslationalPort`, `SignalPort`, `declared_ports` or `Time` from
`machinome.node`, and SHALL NOT provide a module
`machinome.node.ports` or `machinome.node.timebase`. There SHALL be no
re-export, alias, or deprecation shim by which a project can keep
importing them from the node package: a project that has not migrated
SHALL fail at its import line.

Reading one of those names — or either of the two removed submodule
names — as an attribute of `machinome.node` SHALL raise an error whose
message names `machinome.motion.ports` as the module that now answers
for it, so a reader of the failure learns where the name went. Because
the import machinery converts that attribute failure, `from
machinome.node import <name>` SHALL raise `ImportError` carrying the
same message.

#### Scenario: The old path is refused

- **WHEN** a project runs
  `from machinome.node import RotationalPort, SignalPort, Time`
- **THEN** the import raises `ImportError`, the message names
  `machinome.motion.ports` and shows the import line that replaces it,
  and no port name and no `Time` is bound

#### Scenario: The removed submodules are gone

- **WHEN** a consumer imports `machinome.node` and reads
  `machinome.node.ports` or `machinome.node.timebase`
- **THEN** the read fails with a message naming
  `machinome.motion.ports`, and no such module exists on disk

#### Scenario: A node class is imported from its module

- **WHEN** a project runs `from machinome.node.assembly import AssemblyNode`
  after the move, and `from machinome.node import AssemblyNode`
- **THEN** the first receives the class, and the second raises `ImportError`
  naming `machinome.node.assembly`, not `machinome.motion.ports`: a node class
  is imported from its own module (`node-model`, "The node package's root
  exports nothing"), and only the port names and `Time` are redirected to
  the motion package

## REMOVED Requirements

### Requirement: A run-owned coordinate has one binder, the run

**Reason**: No simulation owns a joint coordinate: every machine is simulated by one engine whose bank holds its drivers, its states, its clock and the memory of its `rate=` and `Play` relations, and which poses the tree through the ordinary binding path at the end of a run and at each scheduled instant. There is no run binder and no run-owned slot.

**Migration**: Nothing replaces it. A coordinate is bound by an author's `simulate()`, a wiring, a relation or a driver read, under the one-binder rule of the couplings capability; a law the author stated in `simulate()` still belongs in a relation.

## RENAMED Requirements

- FROM: `### Requirement: Ports and the time base are not node exports`
- TO: `### Requirement: Ports are not node exports`
