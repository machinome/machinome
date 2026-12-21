# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A simulation over one assembly: signals sent, time let pass.

Every machine is simulated the same way. An input changes by a signal
over a duration of machine time; `run(seconds)` lets that time pass,
every event on the way found and committed in the order it happens, and
the tree is posed where the run ends. There is no step: an instant is a
number of seconds, exact wherever it falls, and positions are exact at
any instant.

Scheduled actions are deferred callables. The ADR sketched
`sim.at(2.5).assertEqual(sim.state['x'], 0)`, which cannot work --
Python evaluates the arguments when the line is registered, so the
assertion would read the state at t=0 and pass or fail for the wrong
instant (spike/FINDINGS.md seam 3). `at(t).run(fn)` hands `fn` the
simulation instead, at the instant it was scheduled for.

Cadence exists because of the cost asymmetry the spike measured: a run
with nothing to solve costs a pose, while one mesh assertion is
milliseconds, so continuous checking is dominated entirely by the
assertions. Cadence budgets assertion cost. Each slot accounts its own
calls and seconds so a scenario report can say that separately from the
cost of the runs.
"""

import time
from collections import namedtuple

from .enumeration import qualified_declarations, qualified_drivers
from .timebase import finite_seconds


#: "No step was given": a step given at all is refused, `None` included.
_NO_DT = object()


CadenceCost = namedtuple('CadenceCost', 'period_ticks calls seconds')


class _Cadence:
    """One `every()` slot and the cost it has run up so far. Its
    period is in seconds."""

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
    """The registrar `at(t)` returns: what to do at one instant, in
    seconds.

    A separate object rather than `at(t, action)` so the scenario reads
    as the instant first and the intent second, and so the intent is
    always something to CALL later.
    """

    def __init__(self, sim, instant):
        self._sim = sim
        self._instant = instant

    def trigger(self, name):
        """Refused: an instruction is a named signal."""
        raise TypeError(
            f'sim.at({self._instant!r}).trigger({name!r}) is not a word of '
            f'this simulation: an instruction is a named signal. Write '
            f'sim.at({self._instant!r}).signal({name!r}).')

    def signal(self, name, to=None, by=None, duration=None):
        """Send a signal at this instant, with the words of
        `sim.signal`: it starts at this instant. What `sim.signal`
        refuses of the name and the words is refused here, and nothing
        is registered."""
        self._sim._clocked.checked(name, to=to, by=by, duration=duration)

        def send(sim):
            sim.signal(name, to=to, by=by, duration=duration)

        send.sends = True
        self._add(send)

    def run(self, fn):
        """Call `fn(sim)` at this instant, after the machine has been
        posed there."""
        self._add(fn)

    def _add(self, action):
        self._sim._at.setdefault(self._instant, []).append(action)


class Sim:
    """A simulation over one assembly.

    Construction enumerates every driver and every state in the node's
    LINKED TREE and binds each one's default by qualified id, so an
    assembly whose render() reads a driver -- including one whose
    drivers live only on its children -- is rendered under a complete
    snapshot from the very first render rather than failing on an
    unbound entry. The framework invents no defaults, the declarations
    state them.

    The bank, the instructions and the signals all key by that same
    qualified id, so two instances of one mechanism move independently
    and the id a scenario writes is the id the serialized document
    publishes.

    `meshes=True` additionally builds the node's STLs, which is what a
    scenario asserting on geometry needs and what a scenario asserting
    on state should not pay for. Poses never touch the artifact path, so
    this happens once, here.
    """

    def __init__(self, node, dt=_NO_DT, meshes=False, state=None,
                 record=None):
        if dt is not _NO_DT:
            raise TypeError(
                f'Sim({type(node).__name__}, dt={dt!r}) gives a step, and a '
                f'simulation takes none: positions are exact at any '
                f'instant. Write Sim(model), let time pass with '
                f'sim.run(seconds), and check along the way with '
                f'sim.every(period, fn).')
        self.node = node
        # A previous simulation over this tree posed the followers of its
        # plays itself: they are released before the first walk below, so
        # the rest render poses them as no simulation had.
        from .clocked import Clocked, release_followers

        release_followers(node)
        # Enumerated across the WHOLE linked tree, not off the root
        # class: a machine's drivers live on its mechanisms, and a
        # machine whose root declares none would otherwise get an empty
        # bank and fail on its own first render. The bank is keyed by
        # the same qualified ids the serialized document publishes,
        # because both come from this one authority.
        self.drivers = qualified_drivers(node)
        # ONE walk returns the three other tables, because this is the
        # caller that needs them all and `drive_tree`'s `visit` exists to
        # save the second descent.
        self.instructions, self.controls, self.states = \
            qualified_declarations(node)
        self._at = {}
        self._every = []
        self._clocked = Clocked(
            self, node, self.drivers, self.states, self.instructions,
            state=state, record=record, controls=self.controls)
        if meshes:
            node.build_stls()

    @property
    def identity(self):
        """The machine's identity, the string every document producer
        publishes for the same model.

        A consumer recording runs through this simulation compares it
        with an export's identity, and so refuses a recording made over
        a machine that differs from the one the export carries. It
        describes the MACHINE and not the bank: `state=`, a run,
        `restore` and `reset` leave it as it was. The producers compile
        their machine by constructing a simulation, so the two strings are
        one value by construction.
        """
        return self._clocked.identity

    ##############################################
    # Signals and runs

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
        self._clocked.signal(name, to=to, by=by, duration=duration)

    @property
    def commits(self):
        """The bounded ring of committed events `record=` asked for, and
        `()` when it asked for none. A run's own result is complete
        either way."""
        return self._clocked.commits

    @property
    def initial(self):
        """The snapshot taken at construction, which is the rest pose."""
        return self._clocked.initial

    def snapshot(self):
        """This simulation's whole state as a value object."""
        return self._clocked.snapshot()

    def restore(self, snapshot):
        """Put this simulation back to `snapshot`, refusing one taken
        over a different model before touching anything."""
        return self._clocked.restore(snapshot)

    def reset(self):
        """Restore the initial snapshot."""
        return self._clocked.reset()

    @property
    def state(self):
        """The current snapshot by qualified id, as a fresh dict, so a
        caller holding one holds a value and not a view of the
        simulation: every driver, every state and the clock, `time`."""
        return self._clocked.state

    @property
    def stops(self):
        """Every declared bound reached, oldest first: the bounded ring
        `record=` asked for, and `()` when it asked for none. Kept beside
        `sim.commits`, so a reader counting strokes need not filter out
        interlocks."""
        return self._clocked.stops

    @property
    def time(self):
        """The exact instant this simulation stands at, in seconds: the
        banked clock, which only a run moves."""
        return self._clocked.time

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
        t = finite_seconds(t, 'instant')
        if t < self.time:
            raise ValueError(
                f'instant {t!r} is before current simulation time '
                f'{self.time!r}')
        return _At(self, t)

    def every(self, period, fn, *args):
        """Call `fn(*args)` at every whole multiple of `period` seconds
        of machine time a run passes, the machine posed there.

        The arguments are bound now and the call deferred, which is
        exactly right for an assertion whose subject is a node: the
        node is the same object at every instant, and what changes is
        the snapshot bound into it.
        """
        period = finite_seconds(period, 'period')
        if period <= 0:
            raise ValueError(
                f'period must be a positive number of seconds, not '
                f'{period!r}')
        self._every.append(_Cadence(period, fn, args))

    def run(self, seconds):
        """Let `seconds` of machine time pass, as ONE run: the clock and
        every input with a signal on its way move together, every event
        on the way is found and committed in the order it happens, and
        the `Run` returned says what happened and where every signal got
        to.

        The run is split at every instant an action or a cadence is due
        inside it, the machine posed at each before what is due there is
        called -- actions first, then cadences -- and the consecutive
        runs reported as one. Splitting a run at an instant is the same
        as two runs, so it changes no event.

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

    def _fire(self, instant, refusing=None):
        """Call the actions due at `instant`. A signal an action of
        `at(t).signal` sends is the machine's own: while it is being
        sent, `refusing` says so, and its refusal is the run's."""
        for action in self._at.pop(instant, []):
            sends = refusing is not None and getattr(action, 'sends', False)
            if sends:
                refusing.append(True)
            action(self)
            if sends:
                refusing.pop()

    ##############################################
    # Removed words, each refused with what to write

    def move(self, input_id, by=None, to=None, duration=None):
        """Refused: an input changes by a signal, and time passes."""
        words = ''.join(f', {word}={value!r}' for word, value
                        in (('by', by), ('to', to), ('duration', duration))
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

    def trigger(self, name):
        """Refused: an instruction is a named signal."""
        raise TypeError(
            f'sim.trigger({name!r}) is not a word of this simulation: '
            f'an instruction is a named signal, sent over its declared '
            f'duration. Write sim.signal({name!r}), then sim.run(...) '
            f'to let its time pass.')

    def rate(self, input_id, rate):
        """Refused: a part that goes at a rate is a motor of the model."""
        raise TypeError(
            f'sim.rate({input_id!r}, {rate!r}) is not a word of this '
            f'simulation: a part that goes at a rate is stated in the '
            f'model, <on>.drives(<part>, rate=...), and moves while a '
            f'signal holds its source on.')

    @property
    def tick(self):
        """Refused: there is no step to count."""
        raise TypeError(
            'sim.tick is not a word of this simulation: there is no step '
            'to count. Read sim.time, the instant in seconds.')

    @property
    def dt(self):
        """Refused: there is no step."""
        raise TypeError(
            'sim.dt is not a word of this simulation: there is no step, '
            'and positions are exact at any instant. Read sim.time.')

    @property
    def trajectory(self):
        """Refused: nothing is recorded tick by tick."""
        raise TypeError(
            'sim.trajectory is not a word of this simulation: nothing is '
            'recorded step by step. Read sim.state at the instants you '
            'need with sim.every(period, fn).')

    @property
    def commands(self):
        """Refused: what a signal did is reported by the run."""
        raise TypeError(
            'sim.commands is not a word of this simulation: what each '
            'signal did is the signals of what sim.run(seconds) returns.')

    @property
    def program(self):
        """Refused: the machine is identified by its identity."""
        raise TypeError(
            'sim.program is not a word of this simulation: the machine '
            'is identified by sim.identity.')

    @property
    def crossings(self):
        """Refused: an event the machine found is a commit."""
        raise TypeError(
            'sim.crossings is not a word of this simulation: the events '
            'the machine found are sim.commits.')

    @property
    def clocked(self):
        """Refused: every machine is simulated the same way."""
        raise TypeError(
            'sim.clocked is not a word of this simulation: every machine '
            'is simulated the same way, and there is nothing to ask.')

    @property
    def running(self):
        """Refused: every machine is simulated the same way."""
        raise TypeError(
            'sim.running is not a word of this simulation: every machine '
            'is simulated the same way, and there is nothing to ask.')
