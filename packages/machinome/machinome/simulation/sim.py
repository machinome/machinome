# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The fixed-dt stepping loop.

One assembly, one step size, one integer tick counter. Everything a
scenario says in seconds is converted to a whole number of ticks the
moment it is said, and rejected there if it is not one: an instant
carried as an accumulating float would drift off the tick it names,
and no assertion scheduled on it would be reproducible. That is
ADR-050's integer-arithmetic reasoning applied to simulation time, and
it is what lets two runs of one scenario be compared with `==`.

Scheduled actions are deferred callables. The ADR sketched
`sim.at(2.5).assertEqual(sim.state['x'], 0)`, which cannot work --
Python evaluates the arguments when the line is registered, so the
assertion would read the state at t=0 and pass or fail for the wrong
instant (spike/FINDINGS.md seam 3). `at(t).run(fn)` hands `fn` the
simulation instead, at the tick it was scheduled for.

Cadence exists because of the cost asymmetry the spike measured: a
bare tick is microseconds while one mesh assertion is milliseconds, so
continuous checking is dominated entirely by the assertions. Ticks are
free; cadence budgets assertion cost. Each slot accounts its own calls
and seconds so a scenario report can say that separately from the cost
of stepping.
"""

import time
from collections import namedtuple

from machinome.motion.ports import declared_time

from .driver import DriverState
from .enumeration import (qualified_declarations, qualified_drivers,
                          tree_declares_states)
from .timebase import finite_seconds


#: "No dt was given", which `None` cannot say: a clocked root takes no
#: dt at all, and every other root must still be refused for omitting
#: one (OpenSpec change ``declare-the-state``).
_NO_DT = object()


CadenceCost = namedtuple('CadenceCost', 'period_ticks calls seconds')


class _Cadence:
    """One `every()` slot and the cost it has run up so far."""

    __slots__ = ('period_ticks', 'fn', 'args', 'calls', 'seconds')

    def __init__(self, period_ticks, fn, args):
        self.period_ticks = period_ticks
        self.fn = fn
        self.args = args
        self.calls = 0
        self.seconds = 0.0

    def next_after(self, instant):
        """The first whole multiple of this slot's period, in seconds,
        after `instant`: computed as `k * period`, never accumulated."""
        k = int(instant // self.period_ticks) + 1
        while k * self.period_ticks <= instant:
            k += 1
        return k * self.period_ticks

    def due(self, instant):
        """Whether `instant` is a whole multiple of the period, as
        `next_after` computes one."""
        k = round(instant / self.period_ticks)
        return k > 0 and k * self.period_ticks == instant

    def run(self):
        started = time.perf_counter()
        try:
            self.fn(*self.args)
        finally:
            # Accounted even when the action raises: the run stops
            # there, and a scenario report of a failed run should still
            # be able to say what its assertions cost.
            self.seconds += time.perf_counter() - started
            self.calls += 1


class _At:
    """The registrar `at(t)` returns: what to do at one instant -- a
    tick of a stepped simulation, and an instant in seconds of a machine
    with a `State`.

    A separate object rather than `at(t, action)` so the scenario reads
    as the instant first and the intent second, and so the intent is
    always something to CALL later.
    """

    def __init__(self, sim, tick):
        self._sim = sim
        self._tick = tick

    def trigger(self, name):
        """Trigger the named instruction at this instant. Refused on a
        machine with a `State`, where an instruction is a named
        signal."""
        if self._sim._clocked is not None:
            raise TypeError(
                f'sim.at({self._tick!r}).trigger({name!r}) is not a word of '
                f'this simulation: an instruction is a named signal. Write '
                f'sim.at({self._tick!r}).signal({name!r}).')
        self._add(lambda sim: sim.trigger(name))

    def signal(self, name, to=None, by=None, duration=None):
        """Send a signal at this instant, with the words of
        `sim.signal`: it starts at this instant. What `sim.signal`
        refuses of the name and the words is refused here, and nothing
        is registered."""
        self._sim._clocked_only('at().signal()').checked(
            name, to=to, by=by, duration=duration)

        def send(sim):
            sim.signal(name, to=to, by=by, duration=duration)

        send.sends = True
        self._add(send)

    def run(self, fn):
        """Call `fn(sim)` at this instant, after the machine has been
        posed there."""
        self._add(fn)

    def _add(self, action):
        self._sim._at.setdefault(self._tick, []).append(action)


class Sim:
    """A stepped simulation over one assembly at a fixed `dt`.

    Construction enumerates every driver in the node's LINKED TREE and
    binds each one's default through `set_state` by qualified id, so an
    assembly whose render() reads a driver -- including one whose
    drivers live only on its children -- is rendered under a complete
    snapshot from the very first render rather than failing on an
    unbound entry. That is the resolution stage 1 deferred to this
    layer: the framework invents no defaults, the declarations state
    them.

    The bank, the trajectory, the programs and instruction targets all
    key by that same qualified id, so two instances of one mechanism
    step independently and the id a scenario writes is the id the
    serialized document publishes.

    `meshes=True` additionally prepares the node and builds its STLs,
    which is what a scenario asserting on geometry needs and what a
    scenario asserting on state should not pay for. Per-tick re-renders
    never touch the artifact path, so this happens once, here.
    """

    def __init__(self, node, dt=_NO_DT, meshes=False, state=None,
                 record=None):
        # Which engine takes the tree is answered STRUCTURALLY, before
        # anything is bound. A tree that declares a `State` takes no
        # `dt`: its inputs change by signals and every event on a run is
        # solved exactly. Every other tree constructed with no `dt` is
        # taken by the same engine; given a `dt`, it is stepped, or run
        # by the running engine where its root declares
        # `Time.running()`, which integrates tick by tick and so needs
        # one.
        base = declared_time(type(node))
        running = base is not None and base.mode == 'running'
        stated = tree_declares_states(node)
        if stated and dt is not _NO_DT:
            raise TypeError(
                f'Sim({type(node).__name__}, dt={dt!r}) gives a dt '
                f'over a CLOCKED root: its tree declares a State, so '
                f'it has no cadence -- its inputs change by signals, '
                f'and every event on a run is solved exactly rather '
                f'than met at a tick. Construct it as Sim(model), '
                f'send sim.signal(input, by=...) and let time pass '
                f'with sim.run(seconds).')
        if dt is _NO_DT and running and not stated:
            raise TypeError(
                f'Sim({type(node).__name__}) gives no dt, and '
                f'{type(node).__name__} declares time = Time.running(): '
                f'the running engine integrates its relations tick by '
                f'tick, over a fixed dt in seconds. Give one, '
                f'Sim(model, dt).')
        clocked = dt is _NO_DT
        if clocked:
            dt = None
        else:
            dt = finite_seconds(dt, 'dt')
            if dt <= 0:
                raise ValueError(f'dt must be greater than zero, not {dt!r}')
        self.node = node
        self.dt = dt
        self._tick = 0
        self._run = None
        self._clocked = None
        if clocked:
            # A previous simulation over this tree posed the followers of
            # its plays itself: they are released before the first walk
            # below, so the rest render poses them as no simulation had.
            from .clocked import release_followers

            release_followers(node)
        if running:
            # ONE simulation owns a tree at a time, and the NEWEST takes
            # it. A previous run's claim is released BEFORE the FIRST
            # enumeration of this construction, so every walk below finds
            # a tree no run owns and poses it exactly as it would a tree
            # no run ever touched -- which is what makes
            # `ScenarioTest.simulation()`'s "fresh per call" true over a
            # node built once per class. The released run then refuses to
            # advance rather than binding over this one.
            #
            # The BLOCK PRE-PASS follows it, and must: the driver walk
            # below is itself an enumeration, and a dependency cycle
            # every selection breaks is refused THERE -- `DoublyBound`
            # where its driven ends carry rest guards and
            # `UnreachedCoordinate` where they do not -- long before any
            # compile is reached (OpenSpec change ``select-the-source``,
            # design.md section 5).
            from .program import _block_members, release_tree

            release_tree(node)
            _block_members(node)
        # Enumerated across the WHOLE linked tree, not off the root
        # class: a machine's drivers live on its mechanisms, and a
        # machine whose root declares none would otherwise get an empty
        # bank and fail on its own first render. The bank is keyed by
        # the same qualified ids the serialized document publishes,
        # because both come from this one authority.
        self.drivers = {identifier: DriverState(identifier, declaration)
                        for identifier, declaration
                        in qualified_drivers(node).items()}
        # After the declaration walk, not before: `qualified_declarations`
        # is another `drive_tree`, and it rebinds every declared default
        # as it descends. The rest render below has to be the LAST thing
        # that poses the tree before the run reads its coordinates off it.
        # ONE walk returns both tables, because this is the caller that
        # needs both and `drive_tree`'s `visit` exists to save the second
        # descent.
        self.instructions, self.controls, self.states = \
            qualified_declarations(node)
        self._trajectory = []
        self._at = {}
        self._every = []
        if self.controls and not clocked and not running:
            _refuse_control_without_a_run(node, self.controls)
        if clocked:
            # The engine is imported HERE, and nowhere else: a stepped
            # simulation never loads it, exactly as a model that declares
            # no running time never loads the run.
            from .clocked import Clocked

            self._clocked = Clocked(
                self, node,
                {identifier: driver.declaration
                 for identifier, driver in self.drivers.items()},
                self.states, self.instructions, state=state, record=record,
                controls=self.controls)
            if meshes:
                node.build_stls()
            return
        self._bind_initial(state)
        if running:
            # The running engine and the compile step are imported HERE,
            # and nowhere else: a model that declares no running time
            # never loads either (capability `cli-startup-cost`). The
            # construction that follows is design.md section 4 -- the
            # untimed rest render above, the bank read off the tree, the
            # program compiled from what that render solved, the initial
            # snapshot, and then the run's own binding of the whole bank.
            from .run import Run

            self._run = Run(self, record)
        if meshes:
            node.build_stls()

    def _bind_initial(self, state):
        """Bind the declared defaults, overridden by `state=`, and render
        once: the untimed rest pose every simulation starts from.

        A name in `state` that is not a declared driver id is refused
        here rather than delivered: a joint coordinate id among them is
        refused too, because under a running root the initial
        coordinates come from the rest pose and nowhere else.
        """
        for identifier, value in (state or {}).items():
            try:
                self.drivers[identifier].value = value
            except KeyError:
                known = ', '.join(sorted(self.drivers)) or 'none'
                raise ValueError(
                    f"state={{'{identifier}': ...}} names no declared "
                    f'driver of {type(self.node).__name__}. An initial '
                    f'state names a driver by its qualified id -- a joint '
                    f"coordinate's initial value comes from the rest pose "
                    f'the declared drivers produce, never from here; '
                    f'declared: {known}.') from None
        self.node.set_state(**self._binding())

    @property
    def running(self):
        """Whether this simulation's root declares `Time.running()`, and
        the run therefore owns its coordinates."""
        return self._run is not None

    @property
    def clocked(self):
        """Whether this simulation was constructed with no `dt`, and a
        run therefore solves its own events."""
        return self._clocked is not None

    @property
    def identity(self):
        """The clocked machine's identity, the string every document
        producer publishes as `clocked.identity` for the same model.

        A consumer recording requests through this simulation compares it
        with an export's `clocked.identity`, and so refuses a recording
        made over a machine that differs from the one the export carries.
        It describes the MACHINE and not the bank: `state=`, a request,
        `restore` and `reset` leave it as it was. The producers compile
        their machine by constructing a simulation, so the two strings are
        one value by construction.

        Refused by name over a root that is not clocked.
        """
        return self._clocked_only('identity').identity

    @property
    def tick(self):
        """The integer tick this simulation stands at.

        Refused over a CLOCKED root: there is no cadence to count, and a
        state moves on requests.
        """
        self._not_clocked('tick')
        return self._tick

    @tick.setter
    def tick(self, value):
        self._tick = value

    def _not_clocked(self, what):
        """Refuse `what` over a clocked root, by name."""
        if self._clocked is None:
            return
        raise TypeError(
            f'{what} belongs to a simulation with a CLOCK, and '
            f'{type(self.node).__name__} is CLOCKED: it was constructed '
            f'with no dt, so it has no cadence. Its '
            f'inputs change by signals -- sim.signal(input, by=...), and '
            f'sim.signal(name) for an instruction -- and sim.run(seconds) '
            f'lets machine time pass, every event on the way solved '
            f'exactly. Read sim.state, sim.time and what sim.run returns.')

    def _clocked_only(self, what):
        """The clocked machine, or `what` refused by name over a root that
        is not clocked."""
        if self._clocked is not None:
            return self._clocked
        message = (
            f'{what} belongs to a CLOCKED simulation, and '
            f'{type(self.node).__name__} is not clocked: nothing in its '
            f'tree declares a State and it was constructed with a dt, so it '
            f'compiles no clocked machine. Sim(model), with no dt, '
            f'constructs one.')
        if self._run is not None:
            message += (
                ' Under Time.running() the compiled program carries its '
                'own identity: sim.program.identity.')
        raise TypeError(message)

    def _running(self, what):
        self._not_clocked(what)
        if self._run is None:
            raise TypeError(
                f'{what} belongs to a RUNNING simulation, and '
                f'{type(self.node).__name__} declares no time base or a '
                f'looping one. Declare time = Time.running() on the root '
                f'to have the simulation own its coordinates, retain their '
                f'history and take commands.')
        return self._run

    ##############################################
    # The running surface

    def signal(self, name, to=None, by=None, duration=None):
        """Send a signal: the declared input `name` carried straight from
        where it stands to `to`, or by `by`, both in design units, over
        `duration` seconds of machine time -- one second unless told.

        Returns nothing and moves nothing: the signal starts at the
        instant the clock stands at, and `run(seconds)` lets its time
        pass. A new signal on an input replaces the one on its way.
        `name` may be a declared instruction, which sends the signals it
        states over its declared duration and takes no words of its own.
        """
        self._clocked_only('signal()').signal(name, to=to, by=by,
                                              duration=duration)

    def move(self, input_id, by=None, to=None, duration=None):
        """Move a declared input BY a travel or TO a value.

        Under a RUNNING root the move takes `duration` seconds and
        returns the handle reporting what the run admits. On a machine
        with a `State` it is refused, naming the signal and the run to
        write instead.
        """
        if self._clocked is not None:
            words = ''.join(f', {word}={value!r}' for word, value
                            in (('by', by), ('to', to),
                                ('duration', duration))
                            if value is not None)
            written = f'sim.move({input_id!r}{words})'
            if input_id == 'time':
                seconds = 'seconds' if by is None else repr(by)
                raise TypeError(
                    f'{written} is not a word of this simulation: the clock '
                    f'is not moved, time passes. Write sim.run({seconds}).')
            seconds = 'seconds' if duration is None else repr(duration)
            raise TypeError(
                f'{written} is not a word of this simulation: an input '
                f'changes by a signal over a duration of machine time, and '
                f'a run lets that time pass. Write '
                f'sim.signal({input_id!r}{words}) then sim.run({seconds}).')
        return self._running('move()').move(input_id, by=by, to=to,
                                            duration=duration)

    @property
    def commits(self):
        """The bounded ring of committed events `record=` asked for, and
        `()` when it asked for none. A request's own result is complete
        either way."""
        if self._clocked is not None:
            return self._clocked.commits
        return self._running('commits').commits

    def rate(self, input_id, rate):
        """Run a declared input at `rate` design units per simulated
        second until released with `rate(input, 0)`."""
        return self._running('rate()').rate(input_id, rate)

    @property
    def commands(self):
        """The handles of the commands currently owning an input."""
        return self._running('commands').commands

    @property
    def program(self):
        """The compiled program the run integrates."""
        return self._running('program').program

    @property
    def initial(self):
        """The snapshot taken at construction, which is the rest pose."""
        if self._clocked is not None:
            return self._clocked.initial
        return self._running('initial').initial

    def snapshot(self):
        """This simulation's whole state as a value object."""
        if self._clocked is not None:
            return self._clocked.snapshot()
        return self._running('snapshot()').snapshot()

    def restore(self, snapshot):
        """Put this simulation back to `snapshot`, refusing one taken
        over a different model before touching anything."""
        if self._clocked is not None:
            return self._clocked.restore(snapshot)
        return self._running('restore()').restore(snapshot)

    def reset(self):
        """Restore the initial snapshot."""
        if self._clocked is not None:
            return self._clocked.reset()
        return self._running('reset()').reset()

    @property
    def state(self):
        """The current snapshot by qualified id, as a fresh dict, so a
        caller holding one holds a value and not a view of the running
        simulation.

        Under a RUNNING root that is the run's whole bank -- every driver
        AND every joint coordinate of the linked tree -- because under
        that base the coordinates are the state. Under a root whose tree
        declares a `State` it is every driver, every state and the clock,
        `time`. Under any other root it is the driver bank, exactly as it
        always was."""
        if self._clocked is not None:
            return self._clocked.state
        if self._run is not None:
            return self._run.state
        return {name: driver.value
                for name, driver in sorted(self.drivers.items())}

    @property
    def trajectory(self):
        """What was recorded, oldest first.

        Under a running root that is the bounded ring `record=` asked
        for, and `[]` when it asked for none; under any other root the
        list every tick is appended to, as before."""
        if self._run is not None:
            return self._run.trajectory
        return self._trajectory

    @property
    def crossings(self):
        """Every jump surface met inside a tick, oldest first.

        The bounded ring `record=` asked for, and `[]` when it asked for
        none: each entry names the tick, the relation as written, the
        driven coordinate, the primitive that jumped, the surface it
        reached and the fraction of the tick at which it did.
        """
        return self._running('crossings').crossings

    @property
    def stops(self):
        """Every declared bound reached, oldest first.

        The bounded ring `record=` asked for, and `[]` when it asked for
        none. Under a RUNNING root each entry names the tick, the
        coordinate that stopped, which bound it reached and that bound's
        evaluated value, the fraction of the tick at which it was
        reached, and the inputs the stop blocked.

        Under a CLOCKED root it is the bounds requests stopped at, beside
        `sim.commits`: a clocked model has no clock, but it does have
        STOPS, and a reader counting strokes must not have to filter out
        interlocks (OpenSpec change ``a-bound-stops-the-request``, design
        section 11).
        """
        if self._clocked is not None:
            return self._clocked.stops
        return self._running('stops').stops

    @property
    def time(self):
        """The exact instant this simulation stands at, in seconds.

        Computed from the integer tick count on every access, never
        accumulated: `k*dt` is a fixed point, and a float advanced by
        `+= dt` drifts off the instant a scenario names (ADR-050's
        reasoning applied to simulation time).

        Under a root whose tree declares a `State` it is the banked
        clock, which only a run moves.
        """
        if self._clocked is not None:
            return self._clocked.time
        return self._tick * self.dt

    def _binding(self):
        """The full snapshot as `set_state` takes it: every driver by
        qualified id, plus the one global entry.

        `time` is a driver like the rest, and under a simulation it is
        this clock in SECONDS -- a machine executing instructions has no
        period to normalize against, so the 0..1 `$t` timeline ADR-008
        provides is the wrong thing to bind here. Outside a simulation
        that path is untouched.
        """
        return dict(self.state, time=self.time)

    @property
    def cadence_costs(self):
        """What each cadence slot has cost so far, in declaration
        order: a scenario report states assertion cost per slot."""
        return tuple(CadenceCost(slot.period_ticks, slot.calls, slot.seconds)
                     for slot in self._every)

    @property
    def assertion_stats(self):
        """(calls, mean seconds per call) across every cadence slot."""
        calls = sum(slot.calls for slot in self._every)
        seconds = sum(slot.seconds for slot in self._every)
        return calls, (seconds / calls if calls else 0.0)

    def at(self, t):
        """The registrar for instant `t`, in seconds: an absolute instant,
        not before the one the machine stands at, whose actions run in
        the run that reaches it, or in the next run when it is now."""
        if self._clocked is not None:
            t = finite_seconds(t, 'instant')
            if t < self.time:
                raise ValueError(
                    f'instant {t!r} is before current simulation time '
                    f'{self.time!r}')
            return _At(self, t)
        tick = self._ticks(t, 'instant')
        if tick < self._tick:
            raise ValueError(
                f'instant {t} is before current simulation time '
                f'{self.time} (tick {self._tick})')
        return _At(self, tick)

    def every(self, period, fn, *args):
        """Call `fn(*args)` every `period` seconds of simulated time.

        The arguments are bound now and the call deferred, which is
        exactly right for an assertion whose subject is a node: the
        node is the same object at every tick, and what changes is the
        snapshot bound into it.
        """
        if self._clocked is not None:
            period = finite_seconds(period, 'period')
            if period <= 0:
                raise ValueError(
                    f'period must be a positive number of seconds, not '
                    f'{period!r}')
            self._every.append(_Cadence(period, fn, args))
            return
        ticks = self._ticks(period, 'period')
        if ticks < 1:
            # A cadence of no ticks is the one thing this cannot mean:
            # "every tick" is period == dt, and the loop would divide
            # by zero rather than say so.
            raise ValueError(
                f'period {period} is shorter than one dt={self.dt} tick')
        self._every.append(_Cadence(ticks, fn, args))

    def trigger(self, name):
        """Start the named instruction's ramps at the current tick.

        `name` is qualified the same way a driver id is: an instruction
        declared on a child is `x_axis.Home`, one declared on the root
        keeps its bare name. Its targets are class-local, so they
        resolve against the declaring node's own path -- which is what
        makes "home the X axis" home only the X axis.

        On a machine with a `State` it is refused, naming the named
        signal to write instead.
        """
        if self._clocked is not None:
            raise TypeError(
                f'sim.trigger({name!r}) is not a word of this simulation: '
                f'an instruction is a named signal, sent over its declared '
                f'duration. Write sim.signal({name!r}), then sim.run(...) '
                f'to let its time pass.')
        path, instruction = self._instruction(name)
        if self._run is not None:
            # Under a running root an instruction is the run's own
            # command: `targets=` a move TO each target, `by=` a move BY
            # each travel, every input claimed before any of them starts.
            return self._run.trigger(path, instruction, name)
        ticks = self._ticks(instruction.duration,
                            f"duration of instruction '{name}'")
        for driver_name, amount in (instruction.targets
                                    or instruction.by).items():
            driver = self._driver('.'.join(path + (driver_name,)), name)
            native = driver.declaration.native(amount)
            if instruction.relative:
                # A relative instruction ramps from where the driver
                # stands, which is well defined over a driver bank under
                # every time base.
                native = driver.value + native
            driver.ramp_to(native, ticks, self._tick)
        if ticks == 0:
            # A zero-tick ramp is complete at the trigger instant. Rebind
            # once after every target has settled so the node sees one
            # complete, internally consistent snapshot.
            self.node.set_state(**self._binding())

    def run(self, duration):
        """Let `duration` seconds of machine time pass.

        Under a root whose tree declares a `State` this is ONE run: the
        clock and every input with a signal on its way move together,
        every event on the way is found and committed in the order it
        happens, the tree is posed once at the end, and the `Run`
        returned says what happened and where every signal got to.

        Under any other root it steps for `duration` seconds of simulated
        time.

        Actions already due at the current tick run first, so a
        scenario opening with `at(0.0).trigger(...)` takes effect on
        the first tick rather than one tick late. Then each tick
        advances every program, binds the whole snapshot, records it,
        and only then runs what was scheduled -- an action must see the
        state its tick produced, never the one before it.
        """
        if self._clocked is not None:
            return self._run_clocked(duration)
        duration = finite_seconds(duration, 'duration')
        if duration < 0:
            raise ValueError(
                f'duration must be non-negative, not {duration!r}')
        end = self._tick + self._ticks(duration, 'duration')
        self._fire(self._tick)
        while self._tick < end:
            if self._run is not None:
                # One tick of design.md section 7: the increments the
                # active commands admit, propagated over the compiled
                # program, committed only once nothing refused them, and
                # bound as the run.
                self._run.advance()
            else:
                self._tick += 1
                states = {name: driver.advance(self._tick)
                          for name, driver in sorted(self.drivers.items())}
                self.node.set_state(**dict(states, time=self.time))
                self._trajectory.append((self._tick, states))
            self._fire(self._tick)
            for slot in self._every:
                if self._tick % slot.period_ticks == 0:
                    slot.run()

    def _run_clocked(self, seconds):
        """`run(seconds)` on a machine with a `State`: split at every
        instant an action or a cadence is due inside it, the machine
        posed at each before what is due there is called -- actions
        first, then cadences -- and the consecutive runs reported as
        one. Splitting a run at an instant is the same as two runs, so
        it changes no event.

        It is still ONE run: the events of each relation are counted
        over all of it, and where the machine refuses any of it -- a
        piece, or a signal sent at an instant inside it -- the bank, the
        signals on their way, the records, the pose and the actions
        still to come are put back as they stood before the call, so
        the same run can be made again. What a called function did
        outside the machine is its own; an exception it raises leaves
        the machine at the instant it was called."""
        clocked = self._clocked
        clocked.checked_seconds(seconds)
        asked = f'the run sim.run({seconds!r})'
        start = clocked.time
        end = start + seconds
        kept = clocked.kept()
        scheduled = {due: list(actions) for due, actions in self._at.items()}
        fired = {}
        refusing = []
        try:
            self._fire(start, refusing)
            runs = []
            instant = start
            while True:
                boundary = min(
                    [due for due in self._at if instant < due < end]
                    + [due for due in (slot.next_after(instant)
                                       for slot in self._every)
                       if due < end] + [end])
                refusing.append(True)
                runs.append(clocked.run_to(boundary, asked, fired))
                refusing.pop()
                instant = clocked.time
                self._fire(instant, refusing)
                if instant > start:
                    # A cadence is called at the instants a run passes,
                    # so a run of zero seconds calls none.
                    for slot in self._every:
                        if slot.due(instant):
                            slot.run()
                if instant >= end:
                    break
        except BaseException:
            if refusing:
                clocked.put_back(kept)
                self._at = scheduled
            raise
        from .clocked import _merged

        return _merged(runs)

    def _fire(self, tick, refusing=None):
        """Call the actions due at `tick`. A signal an action of
        `at(t).signal` sends is the machine's own: while it is being
        sent, `refusing` says so, and its refusal is the run's."""
        for action in self._at.pop(tick, []):
            sends = refusing is not None and getattr(action, 'sends', False)
            if sends:
                refusing.append(True)
            action(self)
            if sends:
                refusing.pop()

    def _ticks(self, value, what):
        value = finite_seconds(value, what)
        count = round(value / self.dt)
        if abs(count * self.dt - value) > 1e-9:
            raise ValueError(
                f'{what} {value} is not a whole number of dt={self.dt} ticks')
        return count

    def _instruction(self, name):
        try:
            _, path, instruction = self.instructions[name]
        except KeyError:
            known = ', '.join(sorted(self.instructions)) or 'none'
            raise KeyError(f"no instruction '{name}' declared anywhere in "
                           f'{type(self.node).__name__}; declared: '
                           f'{known}') from None
        return path, instruction

    def _driver(self, name, instruction_name):
        try:
            return self.drivers[name]
        except KeyError:
            known = ', '.join(sorted(self.drivers)) or 'none'
            raise KeyError(f"instruction '{instruction_name}' targets driver "
                           f"'{name}', which nothing in "
                           f'{type(self.node).__name__} declares; declared: '
                           f'{known}') from None


def _refuse_control_without_a_run(node, controls):
    """A control belongs to a RUNNING root, refused by name.

    A control issues a movement request, and `trigger`, `move` and
    `rate` -- the three the run accepts -- exist only under
    `Time.running()`. An untimed root's `trigger` exists too, but posing
    the pressed part from a target ramp is a different chrome and is out
    of scope in this release, so the declaration is refused rather than
    published as something a consumer cannot act on. The other place
    this is refused is `serializer.symbolic_document`'s own walk, which
    every publication passes through.
    """
    name = sorted(controls)[0]
    declaring, _path, _control = controls[name]
    raise TypeError(
        f"{type(declaring).__name__} declares the control '{name}', and "
        f"{type(node).__name__} declares no running time base. A control "
        f"is how a person issues a movement request, and only a running "
        f"simulation takes one: declare time = Time.running() on the root, "
        f"or drop the control.")
