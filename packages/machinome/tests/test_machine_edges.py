# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""An event on the edge a run ended on is found by the run that leaves it.

A STRICT surface reached exactly fires nothing: it belongs to the motion
that carries past it. Where that motion is another run, it begins on the
surface, and the first value past it may be further than the next
representable one, the level being rounded back onto its surface until
then. A surface touched and left on the side it was reached from is not
crossed and fires nothing.
"""

import math

from machinome.simulation import Sim

from .base import BaseNodeTest
from .machine_project.edges import Blowing, Departing, Sharing, Touching

#: The instant the first run begins, and how long the way home takes.
CASES = [(waited, seconds) for waited in (0.0, 1.0, 100.0)
         for seconds in (0.4, 1.0, 10.0)]


def on_the_edge(model, waited, **halves):
    """The machine at `waited`, each input of `halves` carried to its own
    value in a run of 0.2 s that ends there."""
    sim = Sim(model())
    sim.run(waited)
    for name, value in halves.items():
        sim.signal(name, to=value, duration=0.2)
    sim.run(0.2)
    return sim


def home(sim, seconds, *names):
    """Every input of `names` sent back to 0 over `seconds`, and run."""
    for name in names:
        sim.signal(name, to=0.0, duration=seconds)
    return sim.run(seconds)


class LeavingTest(BaseNodeTest):
    def test_the_run_that_leaves_the_edge_finds_its_event(self):
        for waited, seconds in CASES:
            with self.subTest(waited=waited, seconds=seconds):
                sim = on_the_edge(Departing, waited, wheel=0.5)
                self.assertEqual((sim.state['wheel'], sim.state['left']),
                                 (0.5, 0))
                ran = home(sim, seconds, 'wheel')
                self.assertEqual(sim.state['left'], 1)
                commit, = ran.commits
                # The first value the level reads past the surface: the
                # one next to a half still rounds onto it.
                self.assertEqual(commit.signals,
                                 {'wheel': math.nextafter(
                                     math.nextafter(0.5, 0), 0)})

    def test_it_is_found_once(self):
        sim = on_the_edge(Departing, 0.0, wheel=0.5)
        for _ in range(8):
            home(sim, 1.0, 'wheel')
        self.assertEqual(sim.state['left'], 1)
        for _ in range(3):
            sim.signal('wheel', to=0.5)
            sim.run(1)
            home(sim, 1.0, 'wheel')
        self.assertEqual(sim.state['left'], 4)

    def test_it_is_found_by_the_run_that_leaves_the_rounding_of_the_edge(
            self):
        """A run that ends where the wheel has moved and its level has not
        leaves the event to the next."""
        sim = on_the_edge(Departing, 0.0, wheel=0.5)
        sim.signal('wheel', to=0.0, duration=1.0)
        first = sim.run(1.2e-16)
        self.assertEqual(sim.state['wheel'], math.nextafter(0.5, 0))
        self.assertEqual(first.commits, ())
        self.assertEqual(len(sim.run(0.5).commits), 1)
        self.assertEqual(sim.run(0.5).commits, ())

    def test_two_inputs_that_leave_it_together(self):
        for waited, seconds in CASES:
            with self.subTest(waited=waited, seconds=seconds):
                sim = on_the_edge(Sharing, waited, wheel=0.25, lever=0.25)
                self.assertEqual(sim.state['left'], 0)
                ran = home(sim, seconds, 'wheel', 'lever')
                self.assertEqual(sim.state['left'], 1)
                self.assertEqual(len(ran.commits), 1)

    def test_a_motor_switched_there_turns_from_there(self):
        for waited, seconds in CASES:
            with self.subTest(waited=waited, seconds=seconds):
                sim = on_the_edge(Blowing, waited, wheel=0.5)
                stood = sim.node.fan.turn.value
                home(sim, seconds, 'wheel')
                self.assertAlmostEqual(sim.node.fan.turn.value - stood,
                                       10 * seconds, places=9)


class TouchingTest(BaseNodeTest):
    def test_an_edge_touched_and_not_crossed_fires_nothing(self):
        for waited, seconds in CASES:
            with self.subTest(waited=waited, seconds=seconds):
                sim = on_the_edge(Touching, waited, wheel=0.5)
                self.assertEqual(home(sim, seconds, 'wheel').commits, ())
                self.assertEqual(sim.state['left'], 0)

    def test_the_same_edge_crossed_by_the_next_run_fires_once(self):
        sim = on_the_edge(Touching, 0.0, wheel=0.5)
        sim.signal('wheel', to=1.0)
        self.assertEqual(len(sim.run(1).commits), 1)

    def test_a_run_that_stays_on_the_edge_fires_nothing(self):
        for model in (Departing, Touching):
            with self.subTest(model=model.__name__):
                sim = on_the_edge(model, 0.0, wheel=0.5)
                self.assertEqual(sim.run(10).commits, ())
                sim.signal('wheel', to=0.5)
                self.assertEqual(sim.run(1).commits, ())
