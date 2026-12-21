# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Every word the one simulation model removed, refused with what to write.

One test per row of the table of refusals: a removed word raises
`TypeError` where it is written, and a model the engine cannot take
raises `MachineError`, imported from `machinome.simulation`; each
message names what was written and what to write instead.

The rows the framework refuses in a command, a page or the viewer's
loader -- `machinome export --fps` and `--frames`, `?autoplay=`,
`:autoplay:`, an older document, `viewer.setSpeed(0)` and the page's
words -- are refused where the one document form and the viewer are
changed, and tested there.
"""

import importlib
import sys
from unittest import TestCase

from machinome.motion.ports import Time
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Sim, State
from machinome.units.label import Label

from .base import BaseNodeTest
from .machine_project.parts import Dial
from .machine_project.register import Adding


def refused(test, call, kind=TypeError):
    """The message of the `kind` that `call()` raises."""
    with test.assertRaises(kind) as caught:
        call()
    return str(caught.exception)


def machine_error():
    from machinome.simulation import MachineError

    return MachineError


class SimulationWordsTest(BaseNodeTest):
    """The words of a simulation: each refused where it is written,
    naming it and what to write, and the simulation unchanged."""

    def sim(self):
        sim = Sim(Adding(), record=4)
        self.before = sim.state
        return sim

    def unchanged(self, sim):
        self.assertEqual(sim.state, self.before)
        self.assertEqual(sim._at, {})

    def test_a_step_given_to_the_simulation(self):
        for call, written in ((lambda: Sim(Adding(), 0.1), 'dt=0.1'),
                              (lambda: Sim(Adding(), dt=0.1), 'dt=0.1')):
            with self.subTest(written=written):
                message = refused(self, call)
                self.assertIn(f'Sim(Adding, {written})', message)
                self.assertIn('Sim(model)', message)
                self.assertIn('sim.run(seconds)', message)
                self.assertIn('sim.every(period, fn)', message)

    def test_a_step_declared_on_a_scenario(self):
        from machinome.simulation import ScenarioTest

        class Declared(ScenarioTest):
            node = Adding
            dt = 0.1

            def runTest(self):
                pass

        class Given(ScenarioTest):
            node = Adding

            def runTest(self):
                pass

        for call, written in (
                (lambda: Declared().simulation(), 'dt = 0.1'),
                (lambda: Given().simulation(dt=0.1),
                 'simulation(dt=0.1)')):
            with self.subTest(written=written):
                message = refused(self, call)
                self.assertIn(written, message)
                self.assertIn('Drop dt', message)

    def test_tick_and_dt(self):
        sim = self.sim()
        for written, call in (('sim.tick', lambda: sim.tick),
                              ('sim.dt', lambda: sim.dt)):
            with self.subTest(written=written):
                message = refused(self, call)
                self.assertIn(written, message)
                self.assertIn('sim.time', message)
        self.unchanged(sim)

    def test_move(self):
        sim = self.sim()
        for words, written in (
                ({'by': 360.0}, "sim.move('crank', by=360.0)"),
                ({'to': 90.0}, "sim.move('crank', to=90.0)"),
                ({'by': 360.0, 'duration': 2.0},
                 "sim.move('crank', by=360.0, duration=2.0)")):
            with self.subTest(written=written):
                message = refused(self, lambda: sim.move('crank', **words))
                self.assertIn(written, message)
                self.assertIn("sim.signal('crank'", message)
                self.assertIn('sim.run(', message)
        self.unchanged(sim)

    def test_moving_the_clock(self):
        sim = self.sim()
        message = refused(self, lambda: sim.move('time', by=2.5))
        self.assertIn("sim.move('time', by=2.5)", message)
        self.assertIn('sim.run(2.5)', message)
        self.unchanged(sim)

    def test_trigger_and_a_trigger_at_an_instant(self):
        sim = self.sim()
        for written, call, write in (
                ("sim.trigger('Add one')",
                 lambda: sim.trigger('Add one'), "sim.signal('Add one')"),
                ("sim.at(0.5).trigger('Add one')",
                 lambda: sim.at(0.5).trigger('Add one'),
                 "sim.at(0.5).signal('Add one')")):
            with self.subTest(written=written):
                message = refused(self, call)
                self.assertIn(written, message)
                self.assertIn(write, message)
        self.unchanged(sim)

    def test_trigger_is_not_refused_as_a_cadence(self):
        """`trigger` is refused as a removed word, naming the named
        signal to write -- never by the cadence refusal, and naming no
        sort of machine."""
        from .machine_project.counter import Counter

        sim = Sim(Counter())
        with self.assertRaises(TypeError) as caught:
            sim.trigger('Home')
        message = str(caught.exception)
        self.assertIn('Home', message)
        self.assertIn("sim.signal('Home')", message)
        self.assertNotIn('CLOCKED', message)

    def test_rate(self):
        sim = self.sim()
        message = refused(self, lambda: sim.rate('crank', 90))
        self.assertIn("sim.rate('crank', 90)", message)
        self.assertIn('<on>.drives(<part>, rate=...)', message)
        self.assertIn('signal', message)
        self.unchanged(sim)

    def test_the_removed_readings(self):
        sim = self.sim()
        for name, write in (('commands', 'sim.run(seconds) returns'),
                            ('program', 'sim.identity'),
                            ('crossings', 'sim.commits'),
                            ('trajectory', 'sim.every(period, fn)')):
            with self.subTest(written=f'sim.{name}'):
                message = refused(self, lambda: getattr(sim, name))
                self.assertIn(f'sim.{name}', message)
                self.assertIn(write, message)
        self.unchanged(sim)

    def test_what_a_machine_was(self):
        sim = self.sim()
        for name in ('clocked', 'running'):
            with self.subTest(written=f'sim.{name}'):
                message = refused(self, lambda: getattr(sim, name))
                self.assertIn(f'sim.{name}', message)
                self.assertIn('every machine is simulated the same way',
                              message)
        self.unchanged(sim)

    def test_words_on_a_named_signal(self):
        sim = self.sim()
        for words, written in (({'duration': 2}, 'duration=2'),
                               ({'to': 0}, 'to=0'),
                               ({'by': 360.0}, 'by=360.0')):
            for call, said in (
                    (lambda: sim.signal('Add one', **words),
                     "signal('Add one', "),
                    (lambda: sim.at(0.5).signal('Add one', **words),
                     "signal('Add one', ")):
                with self.subTest(written=written):
                    message = refused(self, call)
                    self.assertIn(said + written, message)
                    self.assertIn("sim.signal('Add one')", message)
                    self.assertIn('states its own targets and its duration',
                                  message)
        self.unchanged(sim)

    def test_a_sweep_with_no_end(self):
        from machinome.test import testing_steps

        message = refused(self, lambda: testing_steps(3))
        self.assertIn('@testing_steps(3)', message)
        self.assertIn('@testing_steps(3, end=seconds)', message)


class TimeWordsTest(TestCase):
    """The declarations of a time base, and a model reading the time."""

    def test_a_looping_time(self):
        from machinome.motion.ports import Time

        def declare():
            class Clock(AssemblyNode):
                time = Time(loop=60)

        message = refused(self, declare)
        self.assertIn('Time(loop=60)', message)
        self.assertIn('on = Driver(default=1)', message)
        self.assertIn('on.drives(<part>, rate=...)', message)
        self.assertIn('a law of the part the motor turns', message)
        self.assertIn('Instruction', message)

    def test_the_running_time(self):
        from machinome.motion.ports import Time

        def declare():
            class Machine(AssemblyNode):
                time = Time.running()

        message = refused(self, declare)
        self.assertIn('Time.running()', message)
        self.assertIn('delete it', message)
        self.assertIn('rate=', message)
        self.assertIn('State written by commits', message)

    def test_the_elapsed_time(self):
        from machinome.motion.ports import Time

        def declare():
            class Machine(AssemblyNode):
                time = Time.elapsed()

        message = refused(self, declare)
        self.assertIn('Time.elapsed()', message)
        self.assertIn('delete it', message)
        self.assertIn('Every machine has the clock', message)
        self.assertIn('rate=', message)

    def test_a_model_reading_the_time(self):
        class Reads(AssemblyNode):
            def render(self):
                return [self.time]

        message = refused(self, lambda: Reads().render())
        self.assertIn('Reads reads self.time', message)
        self.assertIn('on = Driver(default=1)', message)
        self.assertIn('on.drives(<part>, rate=', message)


class DeclarationRefusedTest(TestCase):
    """Each spelling of a time base is refused where the class is
    created, naming what was written and what to write; `Time` is read
    off the motion package, where it is only the refusal."""

    def test_a_looping_base_is_refused(self):
        def declare():
            class Clock(AssemblyNode):
                time = Time(loop=60)

        message = refused(self, declare)
        self.assertIn('Time(loop=60)', message)
        self.assertIn('on = Driver(default=1)', message)
        self.assertIn('rate=', message)
        self.assertIn('a law of the part the motor turns', message)
        self.assertIn('Instruction', message)

    def test_the_running_base_is_refused(self):
        def declare():
            class Machine(AssemblyNode):
                time = Time.running()

        message = refused(self, declare)
        self.assertIn('Time.running()', message)
        self.assertIn('delete it', message)
        self.assertIn('rate=', message)
        self.assertIn('State written by commits', message)

    def test_the_elapsed_base_is_refused(self):
        def declare():
            class Machine(AssemblyNode):
                time = Time.elapsed()

        message = refused(self, declare)
        self.assertIn('Time.elapsed()', message)
        self.assertIn('delete it', message)
        self.assertIn('every machine has the clock', message.lower())
        self.assertIn('rate=', message)

    def test_a_time_with_no_base_is_refused_too(self):
        message = refused(self, Time)
        self.assertIn('Time()', message)
        self.assertIn('rate=', message)

    def test_every_word_given_is_named(self):
        message = refused(self, lambda: Time(loop=60, phase=0.5))
        self.assertIn('loop=60', message)
        self.assertIn('phase=0.5', message)

    def test_the_moved_time_base_is_the_refusal_of_one(self):
        with self.assertRaises(TypeError) as caught:
            class Root(AssemblyNode):
                time = Time(loop=60)

        self.assertIn('Time(loop=60)', str(caught.exception))

    def test_time_is_read_off_the_motion_package_not_the_node_one(self):
        from machinome.motion import ports

        self.assertIs(ports.Time, Time)
        moved_name = 'Time'
        with self.assertRaises(ImportError) as raised:
            exec(f'from machinome.node import {moved_name}\n', {})
        self.assertIn('machinome.motion.ports', str(raised.exception))


class RemovedDeclarationsTest(TestCase):
    """`Follow`, `ConvexProfile` and `profile_overlap`, refused where they
    are written, from where they were imported."""

    def test_follow(self):
        from machinome.simulation import Follow

        message = refused(self, lambda: Follow('lower', 'upper'))
        self.assertIn('Follow(lower, upper)', message)
        self.assertIn('State written by committing relations', message)
        self.assertIn('drives whose law reads it', message)

    def test_profile_contact(self):
        from machinome.simulation.profile import (ConvexProfile,
                                                  profile_overlap)

        for written, call in (('ConvexProfile(...)', lambda: ConvexProfile(())),
                              ('profile_overlap(...)',
                               lambda: profile_overlap(None, None))):
            with self.subTest(written=written):
                message = refused(self, call)
                self.assertIn(written, message)
                self.assertIn('a rule of the machine\'s position', message)
                self.assertIn('Bound', message)


def self_reading(sources, target):
    return lambda rack, wheel: rack * (wheel % 360 > 0)


def added(sources, target):
    return lambda a, other: a + other


class ReadsItself(AssemblyNode):
    """A wheel whose position law reads the wheel's own angle."""

    rack = Driver(default=0.0, unit=Label('deg'))
    wheel = Dial()

    (rack & wheel.turn).drives(wheel.turn, law=self_reading)


class Cycle(AssemblyNode):
    """Two dials each placed by a law of the other."""

    a = Driver(default=0.0, unit=Label('deg'))
    b = Dial()
    c = Dial()

    (a & b.turn).drives(c.turn, law=added)
    (a & c.turn).drives(b.turn, law=added)


class RestingCycle(Cycle):
    """`Cycle` whose own code stands each dial at rest where nothing has
    placed it yet."""

    def simulate(self):
        for dial in (self.b, self.c):
            if dial.turn.value is None:
                dial.turn = 0.0


class CountingReadsItself(ReadsItself):
    """`ReadsItself` with a `State`."""

    count = State(default=0, dtype=int)


class CountingCycle(Cycle):
    """`Cycle` with a `State`."""

    count = State(default=0, dtype=int)


class UntakenModelTest(BaseNodeTest):
    """What the engine cannot take because it integrates nothing: refused
    with `MachineError` where the simulation is built, saying to state
    what the machine remembers as a `State` written by `commits`."""

    def test_a_position_law_reading_the_coordinate_it_drives(self):
        for model in (ReadsItself, CountingReadsItself):
            with self.subTest(model=model.__name__):
                message = refused(self, lambda: Sim(model()),
                                  machine_error())
                self.assertIn('(rack, wheel.turn) drives wheel.turn', message)
                self.assertIn(model.__name__, message)
                self.assertIn('State written by commits', message)

    def test_a_dependency_cycle(self):
        for model in (Cycle, CountingCycle, RestingCycle):
            with self.subTest(model=model.__name__):
                message = refused(self, lambda: Sim(model()),
                                  machine_error())
                self.assertIn('(a, b.turn) drives c.turn', message)
                self.assertIn('(a, c.turn) drives b.turn', message)
                self.assertIn('State written by commits', message)


class RemovedNamesTest(TestCase):
    """The names `machinome.simulation` no longer exports, and the module
    that was the engine's import path."""

    def test_the_removed_exports(self):
        import machinome.simulation as simulation

        for name, write in (('RampProgram', 'Instruction'),
                            ('RampProgram', 'sim.signal'),
                            ('RunConflict', 'status'),
                            ('UnsupportedLaw', 'MachineError'),
                            ('TooManyCrossings', 'MachineError'),
                            ('Crossing', 'commits')):
            with self.subTest(name=name, write=write):
                message = refused(self, lambda: getattr(simulation, name))
                self.assertIn(name, message)
                self.assertIn(write, message)
                # What to write is imported from machinome.simulation, and
                # nothing names the engine's own module.
                self.assertNotIn('simulation.clocked', message)

    def test_the_renamed_names(self):
        from machinome.simulation import MachineError, MachineSnapshot

        self.assertTrue(issubclass(MachineError, Exception))
        self.assertIsInstance(MachineSnapshot, type)
        for old in ('ClockedError', 'ClockedSnapshot'):
            with self.subTest(name=old):
                message = refused(
                    self, lambda: exec(
                        f'from machinome.simulation import {old}', {}))
                self.assertIn(old, message)
                self.assertIn('from machinome.simulation import '
                              'MachineError, MachineSnapshot', message)

    def test_the_old_module(self):
        name = 'machinome.simulation.clocked'
        for call in (lambda: importlib.import_module(name),
                     lambda: exec(f'from {name} import ClockedError', {}),
                     lambda: exec(f'import {name}', {})):
            with self.subTest(call=call):
                self.assertNotIn(name, sys.modules)
                message = refused(self, call)
                self.assertIn(name, message)
                self.assertIn('from machinome.simulation import '
                              'MachineError, MachineSnapshot', message)

    def test_what_a_run_returns_and_raises_is_imported_from_nowhere(self):
        import machinome.simulation as simulation
        from machinome.simulation import MachineError

        for name in ('Run', 'Commit', 'TooManyEvents'):
            with self.subTest(name=name):
                self.assertNotIn(name, simulation.__all__)
                with self.assertRaises(AttributeError):
                    getattr(simulation, name)
        sim = Sim(Adding())
        self.assertEqual(type(sim.run(0)).__name__, 'Run')
        too_many = next(kind for kind in MachineError.__subclasses__()
                        if kind.__name__ == 'TooManyEvents')
        self.assertTrue(issubclass(too_many, MachineError))
