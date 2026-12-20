## ADDED Requirements

### Requirement: Every machine is simulated by one model of signals and time

The system SHALL simulate every machine the same way, whatever its tree
declares: `Sim(model)` SHALL take no step, and nothing in the framework
SHALL ask or name what sort of machine a model is. The machine SHALL have a
clock in seconds from `0.0`, banked as `time` and read by a test as
`sim.time`; it SHALL never loop and SHALL run only when a run lets time
pass. A model SHALL NOT read the clock: `self.time` read in a model SHALL
raise `TypeError` with a message saying to write a signal and a `rate=`.

The outside world SHALL change a machine's inputs by SIGNALS.
`sim.signal(name, to=value, duration=seconds)` and `sim.signal(name,
by=travel, duration=seconds)` SHALL take exactly one of `to` and `by`, in
the driver's design units, and SHALL return nothing, having moved nothing.
A signal SHALL start at the instant the clock stands at when it is sent,
from where its input stands then, and SHALL carry the input straight to its
target over its duration, standing exactly at the target from its end
instant on. A signal given no duration SHALL take one second. Every signal
sent before a run SHALL take effect in it together, and a new signal on an
input SHALL replace the one on its way. `sim.signal(name)` naming a
declared instruction SHALL send the signals the instruction states, over
its declared duration in machine seconds.

`sim.run(seconds)` SHALL let `seconds` of machine time pass, moving the
clock and every input with a signal on its way together, locating every
event on the way exactly and committing it in the order it happens, and
posing the tree once at its end. It SHALL return a `Run`: `origin` and
`end`, the two instants; `commits`, the events in order, each with its
`relations`, `targets`, `time` and `signals`; `stops`, each with its
`coordinate`, `side`, `bound`, `time` and `signals`; and `signals`, one
entry per signal, its `admitted` being the travel since the signal was
sent, in the input's units, and its `status` one of `active`,
`completed`, `blocked` and `cancelled`.

A signal of `duration=0` SHALL be refused when it is sent, naming the input
and one part, where a part's position reads that input; it SHALL be
admitted on an input that only triggers events or only switches a rate.

`drives` SHALL accept `rate=`: the driven part SHALL advance at that rate,
in its units a second, while the rate's sources hold it above zero, SHALL
hold where it stands while the rate is zero, and SHALL resume from there.
The developer SHALL declare no state and no time for it.

A declaration of a time base — `Time(loop=...)`, `Time.running()`,
`Time.elapsed()` — SHALL be refused where it is written, with a message
saying what to write instead.

`@testing_instant(t)` SHALL test the machine at `t` elapsed seconds: built
at rest and run to `t` with the signals that are on by default and nothing
sent, every event on the way committed.

#### Scenario: A signal is sent and nothing happens until time passes

- **WHEN** a counter fixture standing at rest, whose crank's teeth are
  counted by a committing relation, is sent `sim.signal('crank', by=360)`
- **THEN** the call returns `None`, `sim.time` reads `0.0`, the crank's
  value and every state stand as they stood, and nothing is committed

#### Scenario: A signal with no duration takes one second

- **WHEN** the same fixture is then run with `sim.run(1)`
- **THEN** the crank stands exactly 360 degrees from where it started,
  `sim.time` reads `1.0`, and the result's `signals` reports the crank's
  signal `completed` with its whole travel admitted

#### Scenario: A run finds every event on its way, in order

- **WHEN** the fixture is sent `sim.signal('crank', by=720, duration=2)` and
  run with `sim.run(2)`
- **THEN** the result's `origin` is the instant the run started and its
  `end` that instant plus two seconds, every tooth the crank passes is one
  entry of `commits`, in the order the crank reaches them, each entry's
  `time` lies between `origin` and `end`, and the counted teeth equal those
  a crank turned 720 degrees passes

#### Scenario: Two signals sent together move together

- **WHEN** two inputs of one machine are each sent a signal of one second
  before one `sim.run(1)`
- **THEN** both start at the run's start and arrive at its end, and an event
  whose level reads both is found once, at the instant the two inputs
  together reach it

#### Scenario: A motor runs while its signal is on

- **WHEN** a machine states `enabled.drives(shaft.turn, rate=6)` with
  `enabled` a driver of range 0 to 1 at `0`, is sent
  `sim.signal('enabled', to=1, duration=0)` and run for ten seconds
- **THEN** the shaft stands at 60 degrees, and no state, event or time
  declaration was written for it

#### Scenario: A motor holds while its signal is off and resumes

- **WHEN** that machine is then sent `sim.signal('enabled', to=0,
  duration=0)` and run for five seconds, then sent
  `sim.signal('enabled', to=1, duration=0)` and run for one second
- **THEN** the shaft stands at 60 degrees after the five seconds and at 66
  degrees after the last second

#### Scenario: A machine with no state is simulated the same way

- **WHEN** `Sim(arm)` is constructed over an arm whose tree declares
  drivers and no `State`, the arm is sent `sim.signal('shoulder', to=45)`,
  `sim.every(0.25, check)` is registered, and the arm is run for one second
- **THEN** the construction takes no step, `check` is called at 0.25, 0.5,
  0.75 and 1.0 with the arm posed at each instant, and the shoulder stands
  at 45 after the run

#### Scenario: Nothing names what sort of machine a model is

- **WHEN** a test reads `sim.clocked` or `sim.running`, or constructs
  `Sim(model, dt=0.1)`, over any model
- **THEN** each is refused by name, with a message saying what to write
  instead, and the simulation is unchanged

#### Scenario: A model that reads the clock is refused

- **WHEN** a model's `simulate()` writes `self.hand.turn = 6 * self.time`
- **THEN** reading `self.time` raises `TypeError`, the message naming a
  signal and a `rate=` as what to write, and nothing is posed

#### Scenario: A default-on motor stands where its time puts it at a tested instant

- **WHEN** a machine states `on = Driver(default=1)` and
  `on.drives(hand.turn, rate=6)`, and a test method is decorated
  `@testing_instant(2.5)`
- **THEN** the method sees the hand at 15 degrees, nothing having been
  sent

#### Scenario: A time base is refused where it is written

- **WHEN** a class body declares `time = Time.running()`
- **THEN** the class is refused where it is created, the message naming
  `rate=` for a motor and a `State` with `commits` for what the machine
  remembers

#### Scenario: A part never moves in zero time

- **WHEN** a machine whose dial is placed from an input is sent a signal of
  `duration=0` on that input
- **THEN** the signal is refused when it is sent, naming the input and the
  dial, and nothing changes
