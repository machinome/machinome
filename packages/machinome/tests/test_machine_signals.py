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
from .clocked_project.calculator import Calculator
from .clocked_project.counter import Counter
from .clocked_project.pawl import ScaledStroke, Stroke
from .clocked_project.register import Register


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
