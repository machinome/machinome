# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Signals, and runs that let time pass.

A signal changes one input over a duration of machine time, one second
unless told, from where the input stands when it is sent. Sending it
moves nothing; `sim.run(seconds)` lets the time pass, the clock and every
input with a signal on its way moving together, every event on the way
found. What a run returns says where each signal got to.

Every expected value here is computed by hand.
"""

import math

from machinome.simulation import Sim

from .base import BaseNodeTest
from .machine_project.calculator import Calculator
from .machine_project.counter import Counter
from .machine_project.joint import Joint
from .machine_project.motors import Engine, MarbleCrank, SwitchMotor
from .machine_project.pawl import ScaledStroke, Stroke
from .machine_project.register import Adding, Register
from .machine_project.teeth import Teeth


def entry(run, input_id):
    """The one entry of `run.signals` naming `input_id`."""
    found = [one for one in run.signals if one.input == input_id]
    assert len(found) == 1, (input_id, run.signals)
    return found[0]


class SendingTest(BaseNodeTest):
    """A signal is sent; nothing happens until time passes."""

    def test_a_signal_returns_nothing_and_moves_nothing(self):
        sim = Sim(Counter(), record=8)
        before = sim.state
        crank = sim.node.units_dial.turn.value
        self.assertIsNone(sim.signal('crank', by=360))
        self.assertEqual(sim.state, before)
        self.assertEqual(sim.time, 0.0)
        self.assertEqual(sim.commits, ())
        self.assertEqual(sim.node.units_dial.turn.value, crank)

    def test_a_signal_with_no_duration_takes_one_second(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360)
        half = sim.run(0.5)
        self.assertEqual(sim.state['crank'], 180.0)
        self.assertEqual(entry(half, 'crank').status, 'active')
        whole = sim.run(0.5)
        self.assertEqual(sim.state['crank'], 360.0)
        self.assertEqual(sim.time, 1.0)
        self.assertEqual(entry(whole, 'crank').status, 'completed')
        self.assertEqual(entry(whole, 'crank').admitted, 360.0)
        self.assertEqual(sim.state['units'], 1)

    def test_a_run_of_a_signals_duration_lands_exactly_on_its_target(self):
        """The signal's end instant and the run's end are one addition:
        the input stands exactly at its target, whatever the instant the
        signal was sent at."""
        target = 251.99999999999997
        sim = Sim(Counter())
        sim.signal('crank', by=0.7, duration=0.7)
        sim.run(0.7)
        for duration in (0.1, 1 / 3, 0.07):
            with self.subTest(duration=duration):
                sim.signal('crank', to=target, duration=duration)
                sim.run(duration)
                self.assertEqual(sim.state['crank'], target)
                target = math.nextafter(target, -math.inf)

    def test_two_signals_sent_before_a_run_start_together(self):
        sim = Sim(Register())
        sim.signal('crank', by=360)
        sim.signal('ring', by=350)
        half = sim.run(0.5)
        # Both started at the run's start: each made half its travel.
        self.assertEqual(sim.state['crank'], 180.0)
        self.assertEqual(sim.state['ring'], 175.0)
        self.assertEqual(half.origin, 0.0)
        self.assertEqual(half.end, 0.5)
        whole = sim.run(0.5)
        self.assertEqual(sim.state['crank'], 360.0)
        self.assertEqual(sim.state['ring'], 350.0)
        self.assertEqual(entry(whole, 'crank').status, 'completed')
        self.assertEqual(entry(whole, 'ring').status, 'completed')

    def test_events_come_in_the_order_they_happen(self):
        """The ring reaches the wheels at 14, 110 and 210 degrees, the
        crank its stroke at 360; both arrive at one second."""
        sim = Sim(Register())
        sim.signal('operand', to=3, duration=0.5)
        sim.run(0.5)
        sim.signal('crank', by=360)
        sim.run(1)
        self.assertEqual(sim.state['w0.digit'], 3)
        sim.signal('crank', by=360, duration=2)
        sim.signal('ring', by=350)
        ran = sim.run(2)
        self.assertEqual([commit.time for commit in ran.commits],
                         [1.5 + 22.0 / 350.0, 1.5 + 110.0 / 350.0,
                          1.5 + 210.0 / 350.0, 3.5])
        self.assertEqual(ran.commits[0].targets, {'w0.digit': 0})
        self.assertEqual(ran.commits[0].signals,
                         {'crank': 360.0 + 180.0 * (22.0 / 350.0),
                          'ring': 22.0})
        self.assertEqual(ran.commits[-1].signals, {'crank': 720.0})
        self.assertEqual(ran.commits[-1].targets,
                         {'w0.digit': 3, 'w1.digit': 0, 'w2.digit': 0})
        self.assertEqual(sim.time, 3.5)


class ReplacementTest(BaseNodeTest):
    """A new signal on an input replaces the one on its way."""

    def test_a_new_signal_starts_where_the_input_stands(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360, duration=2)
        first = sim.run(1)
        self.assertEqual(sim.state['crank'], 180.0)
        self.assertEqual(entry(first, 'crank').status, 'active')
        self.assertEqual(entry(first, 'crank').admitted, 180.0)
        sim.signal('crank', to=0, duration=1)
        second = sim.run(1)
        self.assertEqual(sim.state['crank'], 0.0)
        cancelled, completed = second.signals
        self.assertEqual((cancelled.input, cancelled.status,
                          cancelled.admitted), ('crank', 'cancelled', 180.0))
        self.assertEqual((completed.input, completed.status,
                          completed.admitted), ('crank', 'completed', -180.0))

    def test_by_is_measured_from_where_the_input_stands(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360, duration=2)
        sim.run(1)
        sim.signal('crank', by=90)
        sim.run(1)
        self.assertEqual(sim.state['crank'], 270.0)

    def test_a_replaced_signal_moves_nothing_more(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360, duration=2)
        sim.run(1)
        sim.signal('crank', by=0)
        sim.run(5)
        self.assertEqual(sim.state['crank'], 180.0)


class StormTest(BaseNodeTest):
    """A machine whose time is not running, sent signal after signal on
    one input -- a page whose machine is stopped, its slider dragged --
    keeps the signal on its way and no more than one replaced signal per
    input: the one a run has listed. A signal sent and replaced with no
    run between is listed by no run."""

    def outcomes(self, ran):
        return [(one.input, one.status, one.admitted) for one in ran.signals]

    def storm(self, sim):
        for index in range(1000):
            sim.signal('crank', to=float(index), duration=2)

    def test_a_thousand_signals_keep_no_more_than_an_input_each(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360, duration=2)
        sim.run(1)
        self.storm(sim)
        self.assertLessEqual(len(sim._machine._replaced),
                             len(sim._machine.drivers))
        # The first, which the run before saw on its way, from 0 to 180;
        # the last, from 180 to 999 over two seconds, half way.
        self.assertEqual(self.outcomes(sim.run(1)),
                         [('crank', 'cancelled', 180.0),
                          ('crank', 'active', 409.5)])

    def test_with_nothing_on_its_way_before_a_run_lists_the_last(self):
        sim = Sim(Counter())
        self.storm(sim)
        self.assertLessEqual(len(sim._machine._replaced),
                             len(sim._machine.drivers))
        self.assertEqual(self.outcomes(sim.run(1)),
                         [('crank', 'active', 499.5)])

    def test_a_signal_a_run_of_zero_seconds_listed_is_listed_cancelled(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360, duration=2)
        self.assertEqual(self.outcomes(sim.run(0)),
                         [('crank', 'active', 0.0)])
        sim.signal('crank', by=90)
        self.assertEqual(self.outcomes(sim.run(1)),
                         [('crank', 'cancelled', 0.0),
                          ('crank', 'completed', 90.0)])

    def test_a_signal_a_restore_ends_before_any_run_is_listed_by_none(self):
        sim = Sim(Counter())
        saved = sim.snapshot()
        sim.signal('crank', by=360, duration=2)
        sim.restore(saved)
        self.assertEqual(self.outcomes(sim.run(1)), [])


class OutcomeTest(BaseNodeTest):
    """What a run says of each signal: its travel since it was sent, in
    the input's design units, and one of four words."""

    def test_admitted_is_the_travel_since_the_signal_was_sent(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360, duration=2)
        self.assertEqual(entry(sim.run(1), 'crank').admitted, 180.0)
        second = entry(sim.run(1), 'crank')
        self.assertEqual(second.admitted, 360.0)
        self.assertEqual(second.status, 'completed')
        # A completed signal is on its way no more.
        self.assertEqual(sim.run(1).signals, ())

    def test_admitted_speaks_design_units(self):
        """`lift` declares `scale=0.5`: four millimetres of design travel
        are eight native units in the bank."""
        sim = Sim(ScaledStroke())
        sim.signal('lift', by=4.0)
        ran = sim.run(1)
        self.assertEqual(sim.state['lift'], 8.0)
        self.assertEqual(entry(ran, 'lift').admitted, 4.0)
        self.assertEqual(ran.commits, ())

    def test_a_stop_blocks_the_signal_and_not_the_clock(self):
        sim = Sim(Stroke())
        sim.signal('lift', by=12.0)
        ran = sim.run(1)
        self.assertEqual(sim.state['lift'], 9.0)
        self.assertEqual(sim.time, 1.0)
        lift = entry(ran, 'lift')
        self.assertEqual((lift.status, lift.admitted), ('blocked', 9.0))
        stop, = ran.stops
        self.assertEqual((stop.coordinate, stop.side, stop.bound),
                         ('plate.lift', 'high', 9.0))
        self.assertEqual(stop.time, 9.0 / 12.0)
        self.assertEqual(stop.signals, {'lift': 9.0})
        # A blocked signal does not resume.
        self.assertEqual(sim.run(1).signals, ())
        self.assertEqual(sim.state['lift'], 9.0)

    def test_every_status_is_one_of_four_words(self):
        sim = Sim(Stroke())
        sim.signal('crank', by=360, duration=2)
        sim.signal('lift', by=12.0)
        words = {one.status for one in sim.run(1).signals}
        sim.signal('crank', by=0)
        words |= {one.status for one in sim.run(1).signals}
        self.assertEqual(words, {'active', 'completed', 'blocked',
                                 'cancelled'})

    def test_the_rings_hold_what_runs_found(self):
        sim = Sim(Stroke(), record=8)
        sim.signal('crank', by=360)
        sim.signal('lift', by=12.0)
        ran = sim.run(1)
        self.assertEqual(sim.commits, ran.commits)
        self.assertEqual(sim.stops, ran.stops)


class RunTest(BaseNodeTest):
    """A run lets its seconds pass, and only finite non-negative ones."""

    def test_a_run_of_zero_seconds_is_admitted(self):
        sim = Sim(Counter())
        ran = sim.run(0)
        self.assertEqual((ran.origin, ran.end), (0.0, 0.0))
        self.assertEqual(sim.time, 0.0)
        self.assertEqual(ran.commits, ())

    def test_a_run_with_nothing_on_its_way_moves_only_the_clock(self):
        sim = Sim(Counter())
        before = sim.state
        ran = sim.run(2.5)
        self.assertEqual((ran.origin, ran.end), (0.0, 2.5))
        self.assertEqual(sim.state, dict(before, time=2.5))
        self.assertEqual(ran.signals, ())

    def test_a_negative_or_unreal_run_is_refused_naming_the_instant(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360, duration=2)
        sim.run(1.5)
        before = sim.state
        for seconds in (-1, math.nan, math.inf, '1', True):
            with self.subTest(seconds=seconds):
                with self.assertRaises(ValueError) as caught:
                    sim.run(seconds)
                self.assertIn('1.5', str(caught.exception))
                self.assertEqual(sim.state, before)
        # The signal on its way is still on its way.
        sim.run(0.5)
        self.assertEqual(sim.state['crank'], 360.0)


class RefusedSignalTest(BaseNodeTest):
    """What a signal refuses, refused when it is sent, changing
    nothing."""

    def assertRefused(self, sim, *args, **kwargs):
        before = sim.state
        with self.assertRaises(ValueError) as caught:
            sim.signal(*args, **kwargs)
        # Nothing is on its way: a run moves only the clock.
        sim.run(1)
        self.assertEqual(sim.state, dict(before, time=before['time'] + 1))
        return str(caught.exception)

    def test_both_or_neither_of_to_and_by(self):
        sim = Sim(Counter())
        for words in ({}, {'to': 1.0, 'by': 1.0}):
            with self.subTest(words=words):
                message = self.assertRefused(sim, 'crank', **words)
                self.assertIn('to=', message)
                self.assertIn('by=', message)

    def test_a_negative_or_unreal_duration(self):
        sim = Sim(Counter())
        for duration in (-1.0, math.inf, math.nan, '1', True):
            with self.subTest(duration=duration):
                message = self.assertRefused(sim, 'crank', by=10,
                                             duration=duration)
                self.assertIn('duration', message)

    def test_a_state(self):
        message = self.assertRefused(Sim(Counter()), 'units', to=3)
        self.assertIn('units', message)
        self.assertIn('State', message)

    def test_the_clock(self):
        message = self.assertRefused(Sim(Counter()), 'time', by=1)
        self.assertIn('time', message)
        self.assertIn('sim.run', message)

    def test_a_name_nothing_declares_lists_inputs_and_instructions(self):
        message = self.assertRefused(Sim(Calculator()), 'w0.face.turn',
                                     by=10)
        self.assertIn('w0.face.turn', message)
        for name in ('crank', 'feed', 'operand', 'ring', 'setting',
                     'Stroke', 'Set four'):
            self.assertIn(name, message)


class NamedSignalTest(BaseNodeTest):
    """An instruction is a named signal: it states its input, its travel
    or target, and its duration in machine seconds."""

    def test_an_instruction_sends_its_signal_over_its_duration(self):
        sim = Sim(Adding())
        self.assertIsNone(sim.signal('Add one'))
        self.assertEqual(sim.state['crank'], 0)
        half = sim.run(1)
        self.assertEqual(sim.state['crank'], 180.0)
        self.assertEqual(sim.state['w0.digit'], 0)
        crank = entry(half, 'crank')
        self.assertEqual((crank.status, crank.admitted), ('active', 180.0))
        whole = sim.run(1)
        crank = entry(whole, 'crank')
        self.assertEqual((crank.status, crank.admitted),
                         ('completed', 360.0))
        self.assertEqual(sim.state['crank'], 360.0)
        self.assertEqual(sim.state['w0.digit'], 1)
        commit, = whole.commits
        self.assertEqual((commit.time, commit.signals), (2.0, {'crank': 360.0}))

    def test_an_instruction_is_the_signal_it_names(self):
        named = Sim(Adding())
        named.signal('Add one')
        by_name = named.run(2)
        plain = Sim(Adding())
        plain.signal('crank', by=360.0, duration=2.0)
        by_input = plain.run(2)
        self.assertEqual(by_name.commits, by_input.commits)
        self.assertEqual(by_name.signals, by_input.signals)
        self.assertEqual((by_name.origin, by_name.end),
                         (by_input.origin, by_input.end))
        self.assertEqual(named.state, plain.state)

    def test_an_absolute_instruction_lands_its_target(self):
        sim = Sim(Calculator())
        sim.signal('Set four')
        ran = sim.run(0.5)
        self.assertEqual(sim.state['operand'], 4)
        self.assertEqual(entry(ran, 'operand').status, 'completed')

    def test_a_named_signal_takes_no_words_of_its_own(self):
        sim = Sim(Adding())
        before = sim.state
        for words in ({'to': 0.0}, {'by': 90.0}, {'duration': 1.0}):
            with self.subTest(words=words):
                with self.assertRaises(TypeError) as caught:
                    sim.signal('Add one', **words)
                message = str(caught.exception)
                self.assertIn('Add one', message)
                self.assertIn(next(iter(words)) + '=', message)
                self.assertIn("sim.signal('Add one')", message)
        # Nothing was sent: a run moves only the clock.
        sim.run(1)
        self.assertEqual(sim.state, dict(before, time=1.0))

    def test_an_input_and_an_instruction_of_one_name_are_refused(self):
        from machinome.node.assembly import AssemblyNode
        from machinome.simulation import Driver, Instruction

        with self.assertRaises(TypeError) as caught:
            class Clash(AssemblyNode):
                home = Driver(default=0)
                instructions = {
                    'home': Instruction({'home': 0.0}, duration=1.0)}
        message = str(caught.exception)
        self.assertIn('Clash', message)
        self.assertIn('home', message)
        self.assertIn('Driver', message)
        self.assertIn('instruction', message)

    def test_an_inherited_instruction_clashes_with_a_new_input(self):
        from machinome.node.assembly import AssemblyNode
        from machinome.simulation import Driver, Instruction

        class Axis(AssemblyNode):
            motor = Driver(default=0)
            instructions = {
                'home': Instruction({'motor': 0.0}, duration=1.0)}

        with self.assertRaises(TypeError) as caught:
            class Clash(Axis):
                home = Driver(default=0)
        message = str(caught.exception)
        self.assertIn('Clash', message)
        self.assertIn('home', message)


class SeveralDriversTest(BaseNodeTest):
    """An instruction naming several drivers sends one signal on each,
    together, over its duration (design section 14)."""

    def test_two_drivers_are_two_signals_sent_together(self):
        from .machine_project.unsupported import TwoInputs

        sim = Sim(TwoInputs())
        sim.signal('Sweep')
        half = sim.run(0.5)
        self.assertEqual((sim.state['crank'], sim.state['ring']),
                         (180.0, 45.0))
        self.assertEqual({signal.input: (signal.status, signal.admitted)
                          for signal in half.signals},
                         {'crank': ('active', 180.0),
                          'ring': ('active', 45.0)})
        whole = sim.run(0.5)
        self.assertEqual({signal.input: (signal.status, signal.admitted)
                          for signal in whole.signals},
                         {'crank': ('completed', 360.0),
                          'ring': ('completed', 90.0)})
        self.assertEqual(sim.state['value'], 1)

    def test_they_are_the_two_signals_it_names(self):
        from .machine_project.unsupported import TwoInputs

        named = Sim(TwoInputs())
        named.signal('Sweep')
        by_name = named.run(1)
        plain = Sim(TwoInputs())
        plain.signal('crank', by=360.0, duration=1.0)
        plain.signal('ring', by=90.0, duration=1.0)
        by_input = plain.run(1)
        self.assertEqual(by_name.commits, by_input.commits)
        self.assertEqual(sorted(by_name.signals, key=lambda s: s.input),
                         sorted(by_input.signals, key=lambda s: s.input))
        self.assertEqual(named.state, plain.state)

    def test_an_arm_homes_two_joints_at_once(self):
        from machinome.node.assembly import AssemblyNode
        from machinome.simulation import Instruction

        from .machine_project.arm import Arm

        class Homing(Arm):
            instructions = {
                'Home': Instruction({'yaw': 0.0, 'pitch': 0.0},
                                    duration=2.0)}

        self.assertTrue(issubclass(Homing, AssemblyNode))
        sim = Sim(Homing(), state={'yaw': 40.0, 'pitch': -20.0})
        sim.signal('Home')
        sim.run(1.0)
        self.assertEqual((sim.state['yaw'], sim.state['pitch']),
                         (20.0, -10.0))
        sim.run(1.0)
        self.assertEqual((sim.node.base.turn.value,
                          sim.node.shoulder.turn.value), (0.0, 0.0))

    def test_a_state_target_is_still_refused(self):
        from machinome.simulation import MachineError

        from .machine_project.unsupported import Instructed

        with self.assertRaises(MachineError) as caught:
            Sim(Instructed())
        self.assertIn('which is a State', str(caught.exception))


class JointLocationTest(BaseNodeTest):
    """Events located while several names move: each relation landed in
    the one moving name its level reads, otherwise in the clock, and
    every firing found once, in the order it happens."""

    def piece(self, instant):
        """Where the joint fixture's inputs stand at `instant` on the one
        piece of `run(2)` after the crank is signalled to 720 and the
        lever to 100, both over two seconds: each at the fraction of the
        piece the instant is."""
        fraction = (instant - 0.0) / (2.0 - 0.0)
        return {'crank': 0.0 + (720.0 - 0.0) * fraction,
                'lever': 0.0 + (100.0 - 0.0) * fraction}

    def ran(self):
        sim = Sim(Joint())
        sim.signal('crank', to=720, duration=2)
        sim.signal('lever', to=100, duration=2)
        return sim, sim.run(2)

    def test_every_firing_is_found_once_in_instant_order(self):
        sim, ran = self.ran()
        instants = [commit.time for commit in ran.commits]
        self.assertEqual(instants, sorted(instants))
        # By hand: the crank stands at 360 t and the lever at 50 t, so
        # crank + lever = 410 t crosses a hundred 8 times, 2 t + lever /
        # 40 = 3.25 t crosses a whole number 6 times, and crank / 36 =
        # 10 t 20 times, the last at the run's end.
        self.assertEqual(len(ran.commits), 8 + 6 + 20)
        self.assertEqual((sim.state['sums'], sim.state['beats'],
                          sim.state['teeth']), (8, 6, 20))
        for commit in ran.commits:
            self.assertEqual(len(commit.relations), 1)
        exact = sorted([10 * k / 41 for k in range(1, 9)]
                       + [4 * k / 13 for k in range(1, 7)]
                       + [k / 10 for k in range(1, 21)])
        for found, by_hand in zip(instants, exact):
            self.assertAlmostEqual(found, by_hand, places=12)

    def test_an_event_reading_one_moving_name_lands_in_it(self):
        sim, ran = self.ran()
        teeth = [commit for commit in ran.commits if 'teeth' in commit.targets]
        self.assertEqual(len(teeth), 20)
        for k, commit in enumerate(teeth, start=1):
            self.assertEqual(commit.signals['crank'], 36.0 * k)
            self.assertEqual(commit.targets['read'], 36.0 * k)
        # Landed in the clock, 1.1 s would have read 396.00000000000006.
        self.assertEqual(teeth[10].targets['read'], 396.0)

    def test_an_event_reading_two_moving_names_lands_in_the_clock(self):
        _sim, ran = self.ran()
        joint = [commit for commit in ran.commits
                 if 'sums' in commit.targets or 'beats' in commit.targets]
        self.assertEqual(len(joint), 14)
        for commit in joint:
            with self.subTest(commit=commit):
                at = self.piece(commit.time)
                self.assertEqual(commit.signals, at)
                before = self.piece(math.nextafter(commit.time, -math.inf))
                if 'sums' in commit.targets:
                    level = lambda p: math.floor((p['crank'] + p['lever'])
                                                 / 100)
                    count = commit.targets['sums']
                else:
                    t = commit.time
                    level = lambda p, t=t: math.floor(2 * t + p['lever']
                                                      / 40)
                    count = commit.targets['beats']
                    before_t = math.nextafter(t, -math.inf)
                    self.assertEqual(
                        math.floor(2 * before_t + before['lever'] / 40),
                        count - 1)
                    continue
                self.assertEqual(level(at), count)
                self.assertEqual(level(before), count - 1)

    def test_two_crossings_at_one_instant_are_two_events_in_bank_order(self):
        """The crank alone: its teeth at every tenth of a second, and the
        clock's beats at every half, each at the same instant as a
        tooth. Each pair is two events, the crank's first (the bank
        lists `crank` before `time`), the beat reading the teeth the
        tooth just committed."""
        sim = Sim(Joint())
        sim.signal('crank', to=720, duration=2)
        ran = sim.run(2)
        # With the lever standing at 0 the sums count the crank's
        # hundreds, 7 of them, at no instant a tooth or a beat has.
        self.assertEqual(len(ran.commits), 20 + 4 + 7)
        self.assertEqual((sim.state['teeth'], sim.state['beats'],
                          sim.state['sums']), (20, 4, 7))
        beats = [index for index, commit in enumerate(ran.commits)
                 if 'beats' in commit.targets]
        self.assertEqual(len(beats), 4)
        for n, index in enumerate(beats, start=1):
            beat, tooth = ran.commits[index], ran.commits[index - 1]
            self.assertEqual(beat.time, 0.5 * n)
            self.assertEqual(tooth.time, beat.time)
            self.assertEqual(tooth.targets['teeth'], 5 * n)
            self.assertEqual(beat.targets, {'beats': n, 'seen': 5 * n})


class ZeroDurationTest(BaseNodeTest):
    """A signal of `duration=0` changes its input at once: refused where
    a part's position reads the input, admitted where the input only
    triggers events."""

    def test_refused_where_a_part_is_placed_from_the_input(self):
        sim = Sim(Teeth())
        before = sim.state
        with self.assertRaises(ValueError) as caught:
            sim.signal('crank', by=90, duration=0)
        message = str(caught.exception)
        self.assertIn("'crank'", message)
        self.assertIn('crank_dial', message)
        sim.run(1)
        self.assertEqual(sim.state, dict(before, time=1.0))

    def test_admitted_where_the_input_only_triggers_events(self):
        """The counter's crank places no part; its strokes commit the
        units, which turn the units dial."""
        sim = Sim(Counter())
        sim.run(0.5)
        self.assertIsNone(sim.signal('crank', by=1080, duration=0))
        ran = sim.run(1)
        self.assertEqual([commit.time for commit in ran.commits],
                         [0.5, 0.5, 0.5])
        self.assertEqual([commit.signals for commit in ran.commits],
                         [{'crank': 360.0}, {'crank': 720.0},
                          {'crank': 1080.0}])
        self.assertEqual(sim.state['units'], 3)
        self.assertEqual(sim.state['crank'], 1080)
        self.assertEqual(sim.time, 1.5)
        self.assertEqual(entry(ran, 'crank').status, 'completed')

    def test_a_state_committed_there_moves_its_part_at_once(self):
        sim = Sim(Counter())
        dial = sim.node.units_dial.turn.value
        sim.signal('crank', by=360, duration=0)
        ran = sim.run(0)
        self.assertEqual((ran.origin, ran.end), (0.0, 0.0))
        self.assertEqual(sim.state['units'], 1)
        self.assertEqual(sim.node.units_dial.turn.value, dial + 36.0)

    def test_a_zero_duration_instruction_on_a_position_is_refused(self):
        """It constructs, and is refused when it is signalled."""
        from machinome.simulation import Instruction

        class Set(Teeth):
            instructions = {'Set': Instruction({'crank': 90.0},
                                               duration=0.0)}

        sim = Sim(Set())
        before = sim.state
        with self.assertRaises(ValueError) as caught:
            sim.signal('Set')
        self.assertIn("'crank'", str(caught.exception))
        self.assertIn('crank_dial', str(caught.exception))
        sim.run(1)
        self.assertEqual(sim.state, dict(before, time=1.0))

    def test_admitted_on_an_input_only_a_rate_reads(self):
        """Switching a motor changes its speed, not where its part
        stands: the shaft holds through the switch and goes on at the
        new rate from there."""
        sim = Sim(SwitchMotor())
        sim.run(2)
        self.assertIsNone(sim.signal('current', to=1, duration=0))
        sim.run(0)
        self.assertEqual(sim.node.shaft.turn.value, 0.0)
        sim.run(1)
        self.assertEqual(sim.node.shaft.turn.value, 6.0)
        sim.signal('current', to=0, duration=0)
        sim.run(0)
        self.assertEqual(sim.node.shaft.turn.value, 6.0)
        sim.run(1)
        self.assertEqual(sim.node.shaft.turn.value, 6.0)

    def test_two_inputs_a_rate_reads_switched_at_once(self):
        """Both inputs of one rate law changed in zero time together,
        with a counter reading the part: no event level reads them
        while the clock stands, so both are admitted."""
        sim = Sim(Engine())
        sim.run(1)
        sim.signal('key', to=1, duration=0)
        sim.signal('throttle', to=0.5, duration=0)
        sim.run(0)
        self.assertEqual(sim.node.crankshaft.turn.value, 0.0)
        sim.run(2)
        self.assertEqual(sim.node.crankshaft.turn.value, 600.0)
        self.assertEqual(sim.state['turns'], 1)

    def test_refused_on_an_input_a_motors_position_reads(self):
        sim = Sim(MarbleCrank())
        with self.assertRaises(ValueError) as caught:
            sim.signal('angle', to=90, duration=0)
        self.assertIn("'angle'", str(caught.exception))
        self.assertIn('crank', str(caught.exception))
        sim.signal('running', to=1, duration=0)
