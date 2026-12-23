## Why

Today a machine is simulated in one of three ways, chosen by what its model
declares: posed (nothing declared), mechanistic (`time = Time.running()`)
and event-driven (a `State` in the tree). Each has its own engine, its own
`Sim` words, its own document and its own page handle. Seven calculators
are written two or three times because of it.

The pilot, 17 December 2026:

> I don't like the three simulation kinds we have. I want to achieve a
> unified model that works for every machine. Posed exists because it's the
> simplest thing. Then I needed state and created Time.running(), because I
> needed state, and I had state on everything. Then it was too heavy, and I
> made event-driven which is state on some things.

18 December 2026: "The one model is the event-driven grown."

20 December 2026:

> So, let me tell what the plan is. Make one worktree unifying all models.
> Then migrate all the projects to this worktree, so every project will
> have a worktree with same name. When all projects are done, we merge
> everything to main. I want to get rid of mechanistic and posed and
> event-driven. There won't be a property to name. This "kind" thing is
> terrible, I want to remove the property "kind" from everywhere and not
> see this word anymore as an entity in code. You seem to have been fooling
> me pushing something else.

His rules for time, 18 and 19 December 2026: "there is no movement with
zero time, we can have 1s as the default. Moving with zero time should be an
error, as this propagates badly"; "time does not loop, but the machine can
loop as time passes, it just needs to calculate its position based on
elapsed time"; "there is no such thing as motoperpetuo. a machine moves
because something makes it move. There's always something triggering";
"Stops: a machine stop if its inputs stop, otherwise what can be stopped is
time". And of an input, 19 December: "an input signal is not a movement".

The projects that need it now:

- **The Pobeda car's engine** (`engines-reconstruction`). The pilot,
  17 December 2026: "We need a model that allows the engine to run at real
  rpm, continuously, and we'll most likely see an ilusion of weird motion,
  and the throtle will regulate the speed. The state of the engine will be
  calculated like posed based on time past last throtle state change."
  Today its page plays the motor itself, two requests a frame.
- **The astrarium and the marble machine.** Their motors exist only in a
  mechanistic model (`time.drives(...)`). The pilot, 20 December 2026: "I'd
  like a continuous input signal to be able to be modelled, and that signal
  be on/off. This works for electricity. Or for someone continuously
  spinning a crank. make sense?"
- **The vault lock** (`Locks/Vault_with_combination_lock`). Its wheel pack is
  three backlash pickups (`Play`), mechanistic only. The pilot,
  20 December 2026, on keeping `Play`: "keep it."
- **The Curta.** Its hand controls exist only in its mechanistic model. The
  pilot, 20 December 2026: "yes, keep its event-driven form only, and
  migrate features from mechanistic (like the interaction with the model
  existing in curta)."

The cost, in his words: "It's important that this unified model preserves
the current amount of processing of the Curta" (17 December 2026), and "I
expect this to have the same cost as event driven. We're changing how the
signals are organized with time, and I expect this to fit the event-driven
model behind in terms of processing. The car needs to keep viable, it's the
heaviest model. Also enigma and curta need to keep computationally viable"
(19 December 2026).

## What a developer writes

### A model

Before, a motor needed the mechanistic kind:

```python
class Astrarium(AssemblyNode):
    time = Time.running()
    enabled = Driver(default=0, range=(0, 1))
    ...
    time.drives(shaft.turn, law=...)       # integrated, tick by tick
```

After, every machine writes the same thing, and declares no time:

```python
class Astrarium(AssemblyNode):
    enabled = Driver(default=0, range=(0, 1))
    ...
    enabled.drives(shaft.turn, rate=1)     # 1 degree a second while on
```

With several sources the rate is a law of them, and a relation may carry a
position and a rate together:

```python
(key & throttle).drives(crankshaft.turn, rate=engine_speed)
(angle & running).drives(crank.turn, law=set_angle, rate=motor)
```

A model reads no time. A part that moved as a formula of the timeline moves
because a signal makes it move ("yes, remove it.", the pilot, 20 December
2026):

```python
# before
self.hand.turn = 6 * self.time

# after
on = Driver(default=1)                 # on from the moment the machine is built
on.drives(hand.turn, rate=6)
```

`State`, `commits`, `Instruction`, `Play(low, high)`, joint ranges, `Bound`
and the `controls` table with `Button`, `Turn` and `Slide` are written as
today, on every machine.

### A test

```python
# before: three ways
sim = Sim(Counter())                  # event-driven: no dt
request = sim.move('crank', by=360)   # lands at once, no time passes
sim = Sim(Arm(), dt=0.1)              # posed or mechanistic: a step
sim.trigger('Home'); sim.run(2.0)

# after: one way, every machine
sim = Sim(Counter())
sim.signal('crank', by=360)           # sent; one second by default
happened = sim.run(1)                 # time passes; events are found
sim.signal('Home')                    # an instruction is a named signal
sim.run(2)
sim.every(0.5, self.assertNoSolidInterference)
sim.at(2.0).signal('Crouch')          # a signal sent at an instant

@testing_instant(2.5)                 # run from rest to 2.5 s, then tested
def test_hand(self): ...

@testing_steps(10, end=5.0)           # ten instants from 0 to 5 s
def test_sweep(self): ...
```

`sim.signal` returns nothing. `sim.run(seconds)` returns a `Run`: `origin`
and `end` (the two instants), `commits`, `stops` and `signals`, one entry
per signal with `admitted`, the travel since the signal was sent in the
input's units, and `status`, one of `active`, `completed`, `blocked`,
`cancelled`. A named signal takes no `to=`, `by=` or `duration=`: the
instruction states them. The memory the engine keeps for `rate=` and
`Play` is not listed in `sim.state`; a part's position is read from the
part (`sim.node.shaft.turn.value`).

An instant of `@testing_instant(t)` is elapsed seconds: the machine is
built at rest and runs to `t` with the signals that are on by default and
nothing sent, every event on the way found. `@testing_steps` states its
end. `set_keyframe(t)` means the same instant.

`MachineError` and `MachineSnapshot` are imported from
`machinome.simulation`, beside `Sim`. A removed word raises `TypeError`
naming what was written and what to write; a model the engine cannot take
raises `MachineError`.

### A page

```ts
// before: three ways
viewer.setDriver('crank', 90);                        // posed
viewer.run()?.move('crank', { by: 360 });             // mechanistic
viewer.machine()?.move('crank', { by: 360 });         // event-driven

// after: one way, every machine
const machine = viewer.machine();
const [throttle] = await machine.signal('throttle', { to: 0.6, duration: 0.5 });
const moved = await machine.signal('Add');            // one entry per input
machine.stop();                                       // time stops
machine.run();                                        // time runs again
```

A machine runs from the moment it is loaded. There is no play button.
Every signal answers a list, one `{input, status, admitted}` per input it
moved, a list of one for a single input; an entry that ended `blocked`
also lists the stops that halted it (ruling 21). The speed is a positive
timescale; `setSpeed(0)` is refused, naming `machine().stop()`. A page's
`?t=` (and the Sphinx directive's `:t:`), `machinome snapshot --time` and
`machinome viewer capture --time` are elapsed seconds, the machine run from
rest to that instant; `?autoplay=`, `:autoplay:`, `--fps` and `--frames`
are gone.

### An app

`useViewer`, `useLayers`, `useMachine` and `usePlayer` work on every
machine. `usePose` and `usePlay` are gone.

## What changes

- **One engine for every machine**, grown from the event-driven one. The
  `Sim` no longer asks what a machine is.
- **Inputs are signals.** A signal changes an input over a duration of
  machine time, one second unless told. Signals sent before a run take
  effect together. A new signal on an input replaces the one on its way.
- **A run lets time pass.** The clock and every signal on its way move
  together; every event on the way is found exactly, in the order it
  happens.
- **Every machine has a clock.** It always runs and never loops. A test
  reads it as `sim.time` and a page as the machine's time; a model does not
  read it, and the published document names it `time` only inside the
  position of a part a motor moves.
- **Nothing moves in zero time.** A signal of `duration=0` is refused where
  a part's position reads its input, and allowed where the input only
  triggers events.
- **A stop halts the signals it blocks**, never the clock. A range the
  engine cannot follow (a part positioned by the model's own code, or
  through a curved law) is judged where a run ends and at each `sim.every`
  instant, and a position beyond it refuses the run.
- **Motors**: `rate=` on `drives`. A part that moved with the timeline is
  given a motor on a driver that is on by default.
- **Backlash** (`Play`) and **controls on parts** work on every machine.
- **An instruction is a named signal.** Inputs and instructions share one
  set of names; a clash is refused where the class declares it.
- **`sim.every` and `sim.at`** work on every machine, at exact instants;
  `sim.at(t).signal(...)` takes the words of `sim.signal`.
- **The instant of a test, a snapshot and a page is elapsed seconds**:
  `@testing_instant`, `@testing_steps` (which states its end),
  `set_keyframe`, `machinome snapshot --time`, `machinome viewer capture
  --time`, a page's `?t=` and the Sphinx directive's `:t:` keep their
  names; the machine is built at rest and runs to the instant with the
  signals that are on by default and nothing sent.
- **One document form**, version 17, with a `machine` block where the
  event-driven block was `clocked`, gaining `rates` and `plays`. The viewer
  opens only that form.
- **Two defects of the event-driven engine are fixed**: an event a few ulps
  past a request's start was lost, and the next event was chosen by solved
  fraction instead of by when it happens.
- **The cost is pinned** by deterministic work counters in the tests, and
  checked on the Curta, the car and the Enigma.
- **Films of a take keep working, with their check of the viewer.** The
  film recorder sends signals and runs time. A machine's performance in a
  movie is written as a `Take`; a `Loop`, and a document in
  `normalized-loop`, are refused naming `Take` (the films' companion,
  rulings of 21 December 2026).

## What is removed

Every word below is refused where it is written, with a message saying what
to write instead.

- In a model: `self.time` (the pilot, 20 December 2026: "yes, remove
  it."; the message says to write a signal and a `rate=`),
  `time = Time(loop=...)`, `time = Time.running()`,
  `time = Time.elapsed()`, a relation driven by the clock
  (`time.drives(...)`), `Follow`, `ConvexProfile` and `profile_overlap`.
  Two more go because the one engine integrates nothing: a position law
  that reads the coordinate it drives, and a dependency cycle broken by
  selection. Each is restated with a `State` and `commits`, as the
  event-driven Curta did; this was told to the pilot on 20 December 2026
  as needing no further ability of the framework.
- In a test: the step (`Sim(model, dt)`, `ScenarioTest.dt`), `sim.tick`,
  `sim.dt`, `sim.move`, `sim.trigger`, `sim.rate`, `sim.commands`,
  `sim.program`, `sim.crossings`, `sim.trajectory`, `sim.clocked`,
  `sim.running`, `RampProgram`, `RunConflict`, `UnsupportedLaw`,
  `TooManyCrossings` and `Crossing`; `to=`, `by=` and `duration=` on a
  named signal.
- In the names: every public name that says `Clocked` says `Machine`
  (`ClockedError` and `ClockedSnapshot` become `MachineError` and
  `MachineSnapshot`, imported from `machinome.simulation`; the module
  `machinome.simulation.clocked` is no import path; the document's
  `clocked` block is `machine`). The result of a run is a `Run`.
- On a page (the viewer's companion change): `viewer.run()`, `setDriver`,
  `driver`, `onDriverChange`, `setTime`, the viewer's own `trigger`,
  `machine().move`, `clockPlaying`, `setClockPlaying`, `drawing`,
  `setSpeed(0)`, `?autoplay=`, and the mount options `animation`,
  `autoplay`, `time` and `run`; in an app, `usePose` and `usePlay`. No
  player and no play button.
- In the commands: `machinome export --fps` and `--frames`; in the Sphinx
  directive, `:autoplay:`.
- In the document: the `program` block, the loop, the timeline, `$t`, the
  `animation` object (`fps`, `frames`, `loop`), and every version before
  17.
- In the framework: the mechanistic engine (`simulation/run.py` and the
  integrating half of `simulation/program.py`), the stepped loop and its
  ramps, and the three conformance corpora of the mechanistic engine.

## What does not change

- `Driver`, `State`, `commits`, `Instruction`, `drives` with `ratio=`,
  `offset=` and `law=`, joint ranges, `Bound`, `Play(low, high)`, `Button`,
  `Turn`, `Slide`.
- In a test: `Sim(model)`, `ScenarioTest`, `sim.state`, `sim.time`,
  `sim.commits`, `sim.stops`, `sim.snapshot()`, `sim.restore()`,
  `sim.reset()`, `sim.identity`, `sim.every`, `sim.at`, and the names of
  `@testing_instant`, `@testing_steps` and `set_keyframe`.
- On a page: `viewer.machine()`, `speed()`, `setSpeed()` with a positive
  timescale, `onMachineChange`, `controls`, `drivers`, `instructions`.
- The other uses of the word `kind` (a control's `button`, `turn` or
  `slide`; a formula node; a material): the pilot, 20 December 2026, "that
  reading is right. the work is terrible, but let's not expand scope."
- A machine with a `State` that is sent one signal and run for that
  signal's duration finds the same events, in the same order, with the same
  values, as today's request of the same travel, at the same cost.
- Everything outside simulation: geometry, the build, parts, layers,
  colours, markings.

## Ruled on 20 December 2026

The items this plan first left open, and the removal of `self.time`, each
put to the pilot and answered the same day (the note, "The open points,
gone through one by one with the pilot"). The numbers are the ones he was
given; `inventory.md` and `design.md` cite them as "ruling n".

1. **Speed zero.** `viewer.setSpeed(0)` is refused, naming
   `machine().stop()`; the speed stays a positive timescale. "accept
   recommendation".
2. **Where the renamed names live.** `MachineError` and `MachineSnapshot`
   are imported from `machinome.simulation`, beside `Sim`; each name is at
   that one module. Where the code lives is the builder's matter. "accept
   recommendation".
3. **What `sim.run` returns** is a `Run`. "accept recommendation".
4. **The words of a signal's entry.** `admitted` is the travel since the
   signal was sent, in the input's units; `status` is one of `active`,
   `completed`, `blocked`, `cancelled`; a page's promise answers the same
   words. "accept recommendation".
5. **What a signal answers on a page.** Every signal answers a list, one
   entry `{input, status, admitted}` per input it moved, a list of one for
   a single input. "every signal answer a list."
6. **`sim.at(t).signal(...)`**, the same words as `sim.signal`. Told to him
   as following from his rulings and taken unless he objects.
7. **`duration=` on a named signal** is refused, as `to=` and `by=` are.
   "accept recommendation".
8. **The engine's memory for `rate=` and `Play`** is not listed in
   `sim.state`; snapshots and a film's record carry it; a part's position
   is read from the part (`sim.node.<part>.<joint>.value`). "accept
   recommendation".
9. **The document.** Version 17 (he was told 15; the materials campaign
   took 15 and 16 on main the same day, and the number is not a word a
   developer writes); the block `machine`, gaining `rates` and
   `plays`; the clock named `time` in the formulas where a motor reads it;
   `$t` and the `animation` object (`fps`, `frames`, `loop`) gone. Told to
   him as the inside of a form he had ruled on, taken unless he objects.
10. **The instant of a test.** `@testing_instant(t)` and
    `@testing_steps(n, end=)` stay: "yes, decorators stay, it's a core
    concept in testing. It should imply machine is running, right?" The
    instant is elapsed seconds; the machine is built at rest and runs to it
    with the signals that are on by default and nothing sent, events on the
    way found; `@testing_steps` states its end; `set_keyframe` follows the
    decorators. `machinome snapshot --time`, `machinome viewer capture
    --time`, a page's `?t=` and the Sphinx directive's `:t:` keep that
    meaning; `--fps`, `--frames`, `?autoplay=` and `:autoplay:` are
    removed. (The note: his yes named the decorators; the commands' and the
    page's words were in the same question.)
11. **The other uses of the word `kind`** (a control's `button`, `turn`,
    `slide`; a formula node; a material) stay: "that reading is right. the
    work is terrible, but let's not expand scope."
12. **The refusals.** A removed word raises `TypeError` naming what was
    written and what to write; a model the engine cannot take raises
    `MachineError`. "accept recommendation".
13. **A range the engine cannot follow** (a part positioned by the model's
    own code, or through a curved law) is judged where the run ends and at
    each `sim.every` instant, and a position beyond it refuses the run;
    where the engine can follow the part, a range is a stop. "accept
    recommendation".
14. **`self.time` leaves a model's words.** "yes, remove it." A model that
    reads the clock to position a part is refused with a message saying to
    write a signal and a `rate=`; the clock itself, `sim.time` in a test and
    time on a page stay. The catalogue's files that read `self.time` (92 in
    the note's count of 20 December 2026, 81 of them with no time declared
    in the same file) are rewritten with a default-on `Driver` and `rate=`
    in their projects' migrations.
15. **A part that swings** reads its swing from the part its machine's
    signal turns, and that part is the real one, modelled. Of a clock:
    "the clock has a signal from the gravity on the weight." Of a
    motor: "the real motor has current input. that's the signal we're
    modelling." The gravity or the current is a driver that is on by
    default, it turns the weight's wheel or the motor by `rate=`, and
    the pendulum or the rotor is a law of that part's angle. The
    framework gains no word for a swing.
16. **`Run`, `Commit`, `Stop` and `TooManyEvents` are imported from
    nowhere.** They are what `sim.run` returns and raises. No file of the
    catalogue's main checkouts imports any of the four (counted
    20 December 2026), and `TooManyEvents` is a `MachineError`, so a test
    catches it under that name. One is added to `machinome.simulation`
    when a project needs it by name. "accept recommendation"
    (20 December 2026).
17. **`set_state` says where the inputs stand when the machine starts.**
    `node.set_state(crank=30)` stays a test's word: nothing has moved, no
    signal is sent and no time has passed; the values take the place of
    the declared defaults for that test, and the machine's memory stands
    at its defaults, as `set_state` refuses a name the machine writes.
    `time=t` in the same call runs the machine from that start to `t`
    elapsed seconds, as the decorators do (ruling 10), so
    `set_state(time=3600.0, rod_turns=0.0)` is the clock started with the
    rod at 0 and run for an hour, and `set_state(time=t)` alone is
    `set_keyframe(t)`. `clear_keyframe()` stays and returns the tree to
    rest. Counted in the catalogue's main checkouts on 20 December 2026:
    `.set_state(` on 1875 lines in 568 files, 1490 naming inputs and no
    time, 319 naming `time` with inputs, 66 `time` alone;
    `clear_keyframe(` on 3 lines. "accept recommendation"
    (20 December 2026). Told to him with it as not checked: a start the
    memory at its defaults disagrees with (a crank two turns in and a
    turn counter at zero); the plan shows that case before any project
    depends on it (known point 7).
    Shown on 21 December 2026 (`DisagreeingStartTest`) and put to him:
    the counter stays at zero, starting there being no event, and one
    more turn counts one. Kept as it is; a test that wants the machine
    as if turned there sends the signal and runs it, or opens the
    simulation on a full bank. "accept".
18. **A range on a part a motor moves is judged, not refused** (ruled on
    21 December 2026). A range on a part a `rate=` relation moves,
    directly or through the relations after it, is treated as ruling 13
    treats a range the engine cannot follow: it is not a stop and halts
    no signal; it is checked where a run ends and at each scheduled
    instant, and a run that ends beyond it is refused. The model is no
    longer refused when the simulation is built. Put to him with the
    count: seven ranged joints in four models after a part a formula of
    `self.time` turns today (Leonardo's rack-and-pinion, pulley block and
    cam hammer; the Deepseek sawmill), posed machines whose ranges are
    judged at every pose already, and the Pobeda car's brake freeze,
    whose starter states the freeze in its rate law. "Yes, judged that
    way."
19. **A whole-number input glides through fractions** (ruled on
    21 December 2026). A signal on an input declared `dtype=int` carries
    it straight through the values between, fractions included; where the
    signal ends the input stands at a whole number. A part it places
    glides; a relation that reads it while the signal is on its way reads
    the fraction, and a model that must read a whole number at any instant
    rounds in its own law. The mechanistic engine stepped such an input
    through whole values, and that promise is not carried. "accept".
    The count given to the pilot that day was short (the pascaline demo's
    ten, Poleni's `setting` in two copies, the Enigma's two switches, and
    "the Curta's setting inputs are plain numbers", which is true of its
    event-driven model only). Counted again on 21 December 2026 by syntax
    tree over the main checkouts, studies and derived sources left out:
    61 drivers declared `dtype=int` in the models, benches and tests of
    11 machines: the Curta's posed model (`operand`, `initial_result`,
    `initial_turns`, `subtract`) and its benches (19), the Enigma (18),
    the pascaline demo (10), the OpenFlexure microscope (3), the pascaline
    reconstruction (2), Poleni (one in each of two copies), the mechanical
    multiplier (2), the split-flap (2), the marble machine, the demo
    abacus and the Lumiere camera (one each). Task 3.12 met the
    first whose law refuses a fraction: the mechanical multiplier's `pose`
    raises on a station that is not whole, where the stepped ramp gave it
    whole numbers. Each such model is read at its project's migration and
    rounds in its own law where it needs a whole number.
20. **A run is never refused for being long** (ruled on 21 December
    2026). The limit of a thousand events of one relation in one run was
    written for requests; with time running an engine idling for a minute
    reaches it honestly, and a test at a late instant or a film's long step
    cannot split its run. The count stays as a guard against a machine that
    never settles, one relation firing again and again with no time passing
    between: a relation that fires again as soon as it has fired, and a
    motor against a stop that retreats more slowly than it advances, each
    still refused by name. Nothing a developer writes changes. How the
    engine tells a long run from a runaway is shown failing first; if no
    clean way exists it returns to him. "accept".
21. **A blocked signal says on a page what stopped it** (ruled on
    22 December 2026: "add the stops"). Ruling 5 gave a page's signal one
    entry `{input, status, admitted}` per input, and no stop, while a
    test reads the stops from `sim.run`. The Curta's panel is the
    finding: it names the part that stopped a motion ("the positioning
    ball stopped it, at its upper limit") and on the one model could only
    work that out again from the bank, for each of its ten kinds of stop;
    the viewer's own panel had lost "held by knob.travel" the same way.
    Each entry of a page's signal answer therefore also carries `stops`:
    the stops that halted that input when the signal ended `blocked`, each
    the record a run reports (`coordinate`, `side`, `bound`, `value`,
    `time`, `signals`), and an empty list for an entry that was not
    blocked. Nothing changes in Python, where the run already lists its
    stops beside its signals.

## Known and not solved

The list that closes the record of what was ratified on 20 December 2026,
and what the removal of `self.time` adds to it, with what this plan does
about each:

1. **A part running against a stop that retreats more slowly than it
   advances** (the astrarium's weight wound slowly while its shaft runs).
   Events would chatter at the smallest float spacing. The plan refuses
   such a run by name, naming the rate and the stop. Carrying it needs the
   part to take the stop's speed while they touch; nothing more is built.
2. **A cam read by a part whose rate glides.** Refused by name. Nothing
   more is built.
3. **Films of machines positioned from the old timeline.** Seventeen
   films of the catalogue depend on the loop that goes (thirteen Python
   movies that declare a `Loop`, four YAML episodes in the films'
   "normalized-loop" mode; counted by the writer of the films'
   companion, where the plan first said four), with the films' own test
   fixture, and the machines they film are rewritten with motors in
   their projects. Answered on 21 December 2026, in the films' companion
   (its proposal, rulings 1 and 2): a machine's performance in a movie is
   always written as a `Take`; `Loop` and `normalized-loop` are refused
   naming `Take`, and the loop's code and tests go; the film's document
   names no kind and no time mode. The seventeen films are rewritten when
   their projects migrate. Found when the films' spec text was rewritten
   to those rulings: a YAML episode can say nothing but `normalized-loop`,
   so every episode is refused. Asked what becomes of the rest of the
   YAML form, the pilot the same day: "yaml can be removed, it's was an
   initial prototype that ended up coded in framework...". It is removed
   in the films' companion (its proposal, ruling 3).
4. **How a slider follows the hand**, by his idea of 20 December 2026: "the
   slider moves the input following the time scale. onslide on one side
   measures the percent, calculate the timescale, and signal for it to
   follow. should work." The viewer's companion shows it on a real page
   before the panel's drag is built.
5. **Dum-E** was not measured: it needs the native FreeCAD runtime. Nothing
   in this plan depends on it.
6. **A swing as a law of a part a motor turns was not tried.** By ruling
   15 a swing reads the part its machine's signal turns. The spikes
   showed a position and a rate on one relation, and events reading a
   part a rate moves; they did not show a second part positioned by a
   law of such a part. It is shown red first in phase 2, before any
   machine that swings is migrated. An event or a range that reads the
   swing itself, a curved level in the clock, stays refused by name. The
   machines it touches are counted in `design.md`, "Open Questions": the
   49 clock models of `3DPrintedClocks`, which pass through one shared
   module and have the weight and its powered wheel as parts, and the
   wave of `Robotic-Arms/openarm`.
7. **A start the machine's memory disagrees with.** By ruling 17 a test
   states where the inputs stand when the machine starts, and the memory
   stands at its defaults. What the engine does when the two disagree (a
   crank two turns in and a turn counter at zero: an event due at the
   start, or none) was not checked. It is shown red first in phase 3,
   with the instant of a test, before any project depends on it.

## Not ratified: for the pilot

Nothing a developer writes is left unsettled in this plan: the items first
listed here are among rulings 1 to 17 above, and rulings 18 to 20 settle
what the build met on 21 December 2026. An interface the build finds it
needs and this plan did not foresee is brought to him before it is
written.

## Capabilities

### New Capabilities

None. The one model is stated in the existing `simulation` capability.

### Modified Capabilities

- `simulation`: the one model (added); signals, runs, `rate=`, `Play`,
  controls, `every` and `at` on every machine; every requirement that
  names a kind, the step, `move`, `trigger`, `rate()`, the mechanistic
  program, `Follow` or profile contact is modified or removed.
- `export`: the one document form and version; the `program` block, the
  loop, the timeline and the mechanistic corpora removed; the one
  conformance corpus.
- `couplings`: `rate=` on `drives`; the clock as a source, `Follow` and a
  law reading its own driven coordinate removed.
- `kinematics`: the declared time base and `self.time` removed; a model
  reads no time; `set_keyframe` takes elapsed seconds.
- `joints`, `ports`, `mates`, `native-freecad-assembly`, `units`,
  `state-color`, `cli`, `cli-startup-cost`, `build-viewer-artifacts`,
  `sphinx-embedding`, `viewer-seam`, `viewer-distribution`,
  `web-snapshot`, `motion-expression-sharing`, `test-framework`,
  `user-documentation`: wording and rules that name a kind or a time base.

### Removed Capabilities

- `convex-profile-contact`.

The full list, requirement by requirement and across the framework, the
viewer, the movie and the Studio, is `inventory.md`.

## Impact

- Source: `machinome/simulation/` (`sim.py`, `clocked.py` renamed and
  grown, `run.py` and most of `program.py`, `trajectory.py`, `follow.py`,
  `profile.py`, `contact_proof.py` and the ramps of `driver.py` deleted,
  `control.py`, `scenario.py`, `instruction.py`), `machinome/motion/`
  (`ports.py`, `couplings.py`), `machinome/core/serializer.py`,
  `machinome/node/assembly.py`, `machinome/test.py`, `machinome/manager/`
  (snapshot, export, viewer), `machinome/sphinx.py`,
  `machinome/expression_graph.py`.
- Tests: every `tests/test_running_*`, `tests/test_*follow*`,
  `tests/test_*profile*`, `tests/test_time_*` and the three mechanistic
  corpora removed or rewritten; `tests/test_clocked_*` renamed and moved to
  signals and runs; new tests for signals, runs, the cost, `rate=`, `Play`
  and controls on the one engine.
- Manual, `HISTORY.rst`, `workflow/warts.md`, the ADRs.
- Companions, written after the pilot has read this plan:
  `packages/machinome-viewer` (the one runtime, the page, the app, the
  panel, the slider), `packages/machinome-movie` (the recorder, the films'
  check, the loop's removal),
  `packages/machinome-studio` (`shop-skills/machinome-api/SKILL.md`).
- The catalogue: 109 manifests in 87 repositories, migrated on worktrees
  of the same name after this lands on the branch, outside this change;
  among the rewriting, every file that reads `self.time` gets a default-on
  `Driver` and `rate=`, and the 49 clock models follow ruling 15.

## Standing

The plan of one OpenSpec change, built in six phases on the framework
worktree `machinome/WTs/unified-model`, branch `unified-model`, from
framework main `d6814812`, to which the branch was rebased on
20 December 2026 after the materials campaign merged (it was cut from
`719bc257`). The interfaces in
"What a developer writes" were ratified by the pilot between 19 and
20 December 2026: the workspace's
`workflow/ongoing/unified-simulation-model.md` gathers them in "What is
ratified, in one place", and the rulings made after this plan was first
written, which override that summary where they differ, in "The open
points, gone through one by one with the pilot" ("Ruled on 20 December
2026" above). This text, corrected to those rulings, has not been read by
him. The two spikes that showed the
mechanism (`clock-with-inputs-spike`, commits `644ed696`, `5bfbe857`,
`ec799a52`) are evidence and are not merged. Nothing here authorizes
building, touching a project's model, merging into `main`, pushing or
publishing.
