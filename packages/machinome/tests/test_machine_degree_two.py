# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Levels of degree two along a run's path, solved by one square root per
monotone stretch and landed by the far-side walk; a level of degree three
refused when the signal that would make it so is sent.

Every expected value here is computed by hand.
"""

import math

from machinome.simulation import Sim
from machinome.simulation import MachineError
from machinome.simulation.executor import _counting

from .base import BaseNodeTest
from .machine_project.degree_two import (Bilinear, Cubic, Product,
                                        SteppedProduct)


class EventTest(BaseNodeTest):
    """`floor(a * time)` with `a` signalled from 0 to 5 over one second:
    `a * time = 5 t^2`, which reaches `k` at `t = sqrt(k / 5)`."""

    def a_at(self, instant):
        """`a` at `instant` on the run's one piece, as the run reads it:
        at the fraction of the piece the instant is."""
        return 0.0 + (5.0 - 0.0) * ((instant - 0.0) / (1.0 - 0.0))

    def test_five_events_at_the_square_roots(self):
        sim = Sim(Bilinear())
        sim.signal('a', to=5, duration=1)
        with _counting() as counts:
            ran = sim.run(1)
        self.assertEqual(len(ran.commits), 5)
        self.assertEqual(sim.state['hits'], 5)
        self.assertGreater(counts['quadratic_solves'], 0)
        for k, commit in enumerate(ran.commits, start=1):
            with self.subTest(k=k):
                self.assertAlmostEqual(commit.time, math.sqrt(k / 5),
                                       places=12)
                instant = commit.time
                self.assertEqual(commit.signals, {'a': self.a_at(instant)})
                # Landed on the far side, by the walk: the level reads
                # `k` at the landing and `k - 1` one instant before.
                before = math.nextafter(instant, -math.inf)
                self.assertEqual(math.floor(self.a_at(instant) * instant), k)
                self.assertEqual(math.floor(self.a_at(before) * before),
                                 k - 1)
                self.assertEqual(commit.targets, {'hits': k})


class BoundTest(BaseNodeTest):
    """A slide at `a * b / 10`, ranged to 50, with `a` and `b` each
    signalled from 0 to 30 over one second: `9 t^2` reaches 5 at
    `t = sqrt(5 / 9)`."""

    def test_both_signals_halt_at_the_last_instant_the_bound_holds(self):
        sim = Sim(Product())
        sim.signal('a', to=30, duration=1)
        sim.signal('b', to=30, duration=1)
        ran = sim.run(1)
        self.assertEqual(sim.time, 1.0)
        stop, = ran.stops
        self.assertEqual((stop.coordinate, stop.side, stop.bound),
                         ('slide.travel', 'high', 50.0))
        self.assertAlmostEqual(stop.time, math.sqrt(5 / 9), places=12)
        for one in ran.signals:
            self.assertEqual(one.status, 'blocked')
        self.assertEqual(stop.signals, {'a': sim.state['a'],
                                        'b': sim.state['b']})

        def travel(instant):
            fraction = (instant - 0.0) / (1.0 - 0.0)
            a = 0.0 + 30.0 * fraction
            b = 0.0 + 30.0 * fraction
            return a * b / 10

        self.assertLessEqual(travel(stop.time), 50.0)
        self.assertGreater(travel(math.nextafter(stop.time, math.inf)), 50.0)
        self.assertEqual(stop.signals['a'],
                         30.0 * ((stop.time - 0.0) / (1.0 - 0.0)))
        self.assertLessEqual(sim.node.slide.travel.value, 50.0)


class DegreeThreeTest(BaseNodeTest):
    """`floor(a * b * time)`: of degree two while `a` moves with the
    clock, of degree three once `b` would move too."""

    def test_the_signal_that_makes_degree_three_is_refused(self):
        sim = Sim(Cubic())
        sim.signal('a', to=2, duration=2)
        before = sim.state
        with self.assertRaises(MachineError) as caught:
            sim.signal('b', to=2, duration=2)
        message = str(caught.exception)
        for name in ('a', 'b', 'time'):
            self.assertIn(name, message)
        self.assertIn('(a * b) * time', message)
        self.assertIn("signal('b', ...)", message)
        self.assertEqual(sim.state, before)
        # Nothing changed: `a` is still on its way, `b` is not.
        ran = sim.run(2)
        self.assertEqual((sim.state['a'], sim.state['b']), (2, 1.0))
        self.assertEqual([one.input for one in ran.signals], ['a'])


class BoundJumpTest(BaseNodeTest):
    """A slide at `10 * floor(a * b / 100)`, ranged to 50: its bound's
    level jumps where `a * b / 100` crosses a whole number, straight in
    `a` alone and in `b` alone, of degree two when both are signalled."""

    def test_the_signal_that_makes_the_jump_of_degree_two_is_refused(self):
        sim = Sim(SteppedProduct())
        sim.signal('a', to=30, duration=1)
        before = sim.state
        with self.assertRaises(MachineError) as caught:
            sim.signal('b', to=30, duration=1)
        message = str(caught.exception)
        self.assertIn("the high bound of 'slide.travel'", message)
        self.assertIn('a, b', message)
        self.assertIn('jump', message)
        self.assertIn("signal('b', ...)", message)
        self.assertEqual(sim.state, before)
        # Nothing changed: `a` is still on its way, `b` is not.
        ran = sim.run(1)
        self.assertEqual((sim.state['a'], sim.state['b']), (30.0, 0.0))
        self.assertEqual([one.input for one in ran.signals], ['a'])
