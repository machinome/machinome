# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A limit that comes to stand exactly where the part is stops nothing.

A bound that jumps is read piece by piece between its jumps, and each
jump is solved to the last place of a fraction: the end of a piece may lie
a rounding on the other side of its jump, where the piece's own reading of
the bound is not the machine's. A part standing exactly at the limit is
there read past it by that rounding, and at no value the machine takes.

Every expected value is computed by hand: where a signal is not stopped it
ends at its target with the wheel at rest, and where the limit stands
before the wheel it is stopped at the last number short of 1.
"""

import math
import random

from machinome.simulation import Sim

from .base import BaseNodeTest
from .machine_project.on_the_spot import (GATE, Gated, LimitedByProduct,
                                          LimitedByTwo, OnTheSpot, limited)

#: The last number at which there is no limit yet.
SHORT_OF_ONE = math.nextafter(1.0, 0.0)

#: How long a page's frame lasts, in seconds.
FRAME = 1 / 60


def ends(count, seed=7, low=1.0001, high=3.0):
    """`count` places to send the choice to."""
    drawn = random.Random(seed)
    return [drawn.uniform(low, high) for _ in range(count)]


def lengths(seed):
    """Frames of 4 to 250 ms, for ever."""
    drawn = random.Random(seed)
    while True:
        yield drawn.uniform(0.004, 0.25)


def every(seconds):
    while True:
        yield seconds


def in_frames(sim, frames, seconds=1.0):
    """The signals sent, run in `frames` until their `seconds` are over:
    how each of them ended, and the stops met."""
    done, stops, left = {}, [], sim.time + seconds
    for frame in frames:
        ran = sim.run(frame)
        done.update({one.input: one.status for one in ran.signals})
        stops.extend(ran.stops)
        if sim.time >= left:
            return done, stops


class OnTheSpotTest(BaseNodeTest):
    """The limit comes to stand on the wheel: every signal completes, and
    the wheel stands where it stood."""

    def assertPassed(self, sim, targets, statuses, stops):
        self.assertEqual(statuses, dict.fromkeys(targets, 'completed'))
        self.assertEqual(stops, [])
        for name, target in targets.items():
            self.assertEqual(sim.state[name], target)
        self.assertEqual(sim.node.wheel.turn.value, 0.0)

    def assertRunPasses(self, sim, **targets):
        for name, target in targets.items():
            sim.signal(name, to=target)
        ran = sim.run(1)
        self.assertPassed(sim, targets,
                          {one.input: one.status for one in ran.signals},
                          list(ran.stops))

    def test_every_signal_past_it_completes(self):
        sim = Sim(OnTheSpot())
        for end in ends(300):
            with self.subTest(end=end):
                sim.reset()
                self.assertRunPasses(sim, choice=end)

    def test_every_signal_back_over_it_completes(self):
        """The limit comes up to the wheel, reaches it where the choice is
        1, and is gone below."""
        for rest in (2.7, 1.9, 3.0):
            sim = Sim(limited(rest=rest)())
            for end in ends(100, low=0.0, high=0.9999):
                with self.subTest(rest=rest, end=end):
                    sim.reset()
                    self.assertRunPasses(sim, choice=end)

    def test_a_signal_that_starts_a_rounding_short_of_it_completes(self):
        """As one frame may leave it for the next."""
        short = 1.0
        for units in range(1, 6):
            short = math.nextafter(short, 0.0)
            sim = Sim(limited(rest=short)())
            for end in ends(10):
                with self.subTest(units=units, end=end):
                    sim.reset()
                    self.assertRunPasses(sim, choice=end)

    def test_a_signal_of_no_duration_completes(self):
        sim = Sim(OnTheSpot())
        for end in ends(60):
            with self.subTest(end=end):
                sim.reset()
                sim.signal('choice', to=end, duration=0)
                ran = sim.run(0)
                self.assertPassed(
                    sim, {'choice': end},
                    {one.input: one.status for one in ran.signals},
                    list(ran.stops))

    def test_two_signals_that_move_it_together_complete(self):
        sim = Sim(LimitedByTwo())
        for one, two in zip(ends(300), ends(300, seed=11, low=0.1, high=2)):
            with self.subTest(choice=one, second=two):
                sim.reset()
                self.assertRunPasses(sim, choice=one, second=two)

    def test_two_signals_whose_product_opens_it_complete(self):
        sim = Sim(LimitedByProduct())
        for one, two in zip(ends(300), ends(300, seed=11, low=1, high=40)):
            with self.subTest(choice=one, second=two):
                sim.reset()
                self.assertRunPasses(sim, choice=one, second=two)

    def test_in_frames_it_ends_as_in_one_run(self):
        seconds = ends(24, seed=11, low=0.1, high=2)
        for model, targets in (
                (OnTheSpot, [{'choice': end} for end in ends(24)]),
                (LimitedByTwo, [{'choice': end, 'second': second}
                                for end, second in zip(ends(24), seconds)])):
            sim = Sim(model())
            for index, sent in enumerate(targets):
                for kind, frames in (('page', every(FRAME)),
                                     ('drawn', lengths(index))):
                    with self.subTest(sent=sent, frames=kind):
                        sim.reset()
                        for name, target in sent.items():
                            sim.signal(name, to=target)
                        self.assertPassed(sim, sent, *in_frames(sim, frames))

    def test_a_frame_that_ends_a_rounding_short_of_it_is_gone_on_from(self):
        """The choice goes 1 a second, so the frame ends at the last
        number short of 1."""
        sim = Sim(OnTheSpot())
        sim.signal('choice', to=2.0, duration=2.0)
        sim.run(SHORT_OF_ONE)
        self.assertEqual(sim.state['choice'], SHORT_OF_ONE)
        self.assertPassed(sim, {'choice': 2.0},
                          *in_frames(sim, every(FRAME), seconds=1.1))


class BesideTheSpotTest(BaseNodeTest):
    """What is truly past its limit is still stopped, and what is short of
    it still goes."""

    def test_a_limit_before_the_part_stops_the_signal_short_of_it(self):
        for off in (-0.5, -1e-3, -1e-6):
            sim = Sim(limited(off=off)())
            for index, end in enumerate(ends(8)):
                for kind, frames in (('one run', every(1.0)),
                                     ('page', every(FRAME)),
                                     ('drawn', lengths(index))):
                    with self.subTest(off=off, end=end, frames=kind):
                        sim.reset()
                        sim.signal('choice', to=end)
                        statuses, stops = in_frames(sim, frames)
                        self.assertEqual(statuses, {'choice': 'blocked'})
                        stop, = stops
                        self.assertEqual((stop.coordinate, stop.side),
                                         ('wheel.turn', 'high'))
                        self.assertEqual(sim.state['choice'], SHORT_OF_ONE)
                        self.assertEqual(sim.node.wheel.turn.value, 0.0)

    def test_a_limit_beyond_the_part_lets_the_signal_through(self):
        for off in (0.5, 1e-3, 1e-6, 1e-12):
            sim = Sim(limited(off=off)())
            for index, end in enumerate(ends(8)):
                for kind, frames in (('one run', every(1.0)),
                                     ('page', every(FRAME)),
                                     ('drawn', lengths(index))):
                    with self.subTest(off=off, end=end, frames=kind):
                        sim.reset()
                        sim.signal('choice', to=end)
                        self.assertEqual(in_frames(sim, frames),
                                         ({'choice': 'completed'}, []))
                        self.assertEqual(sim.state['choice'], end)

    def test_a_stop_further_on_is_met(self):
        """The gate is a thousandth of the choice's way long, and the limit
        on the spot lies before it."""
        sim = Sim(Gated())
        for end in ends(300, low=2.21, high=9.0):
            with self.subTest(end=end):
                sim.reset()
                sim.signal('choice', to=end)
                ran = sim.run(1)
                self.assertEqual([one.status for one in ran.signals],
                                 ['blocked'])
                self.assertEqual(sim.state['choice'],
                                 math.nextafter(GATE[0], 0.0))
