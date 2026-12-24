# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""An event reads where a part stands, whatever places the part.

An event was located on inputs, on states and on a motor's part alone, so
one that depended on where any other part stands wrote the part's law a
second time. The place it reads is the one the part is posed at.
"""

import unittest

from machinome.motion.ports import RotationalPort
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Sim, State

from .base import BaseNodeTest
from .machine_project import placed
from .machine_project.parts import Dial


def events(commits):
    return [(commit.time, commit.signals, commit.targets)
            for commit in commits]


class PlacedTest(BaseNodeTest):

    def place(self, sim, part, coordinate='travel'):
        return getattr(getattr(sim.node, part), coordinate).value

    def carried(self, machine):
        """A carriage wound against its stop, twice, while the hand draws
        it back: two inputs moving it together."""
        sim = Sim(machine)
        sim.signal('screw', to=20, duration=4)
        found = list(sim.run(1).commits)
        sim.signal('hand', to=70, duration=2)
        found += sim.run(4).commits
        sim.signal('hand', to=0, duration=1)
        found += sim.run(2).commits
        return sim, found

    def test_the_same_events_as_the_law_written_again(self):
        sim, found = self.carried(placed.Carriage())
        twin, expected = self.carried(placed.CarriageByHand())
        self.assertGreaterEqual(len(found), 4)
        self.assertEqual(events(found), events(expected))
        self.assertEqual(sim.state, twin.state)
        self.assertEqual(self.place(sim, 'carriage'),
                         self.place(twin, 'carriage'))

    def test_it_is_caught_at_the_stop(self):
        sim = Sim(placed.Carriage())
        sim.signal('screw', to=10, duration=1)
        caught, = sim.run(0.9).commits
        self.assertAlmostEqual(caught.signals['screw'], 100 / 12, places=12)
        self.assertAlmostEqual(caught.targets['kept'], -placed.HAIR,
                               places=15)
        self.assertAlmostEqual(caught.time, caught.signals['screw'] / 10,
                               places=15)

    def test_a_kink_in_the_law(self):
        sim = Sim(placed.Clamped())
        sim.signal('screw', to=10, duration=1)
        passed, = sim.run(1).commits
        self.assertAlmostEqual(passed.signals['screw'], 40 / 12, places=12)
        sim.signal('screw', to=0, duration=1)
        self.assertEqual(sim.run(1).commits, ())

    def test_a_jump_that_no_input_enters(self):
        """The law changes with a state, by a comparison and a remainder of
        a negative; the event stands where the part does."""
        for fast, reached in ((0, 40 / 12), (1, 49 / 24)):
            with self.subTest(fast=fast):
                sim = Sim(placed.Geared())
                sim.signal('lever', to=fast, duration=0)
                sim.run(0.1)
                sim.signal('screw', to=10, duration=1)
                passed, = sim.run(1).commits
                self.assertAlmostEqual(passed.signals['screw'], reached,
                                       places=12)
                self.assertAlmostEqual(passed.targets['passed'],
                                       placed.MARK, places=12)

    def test_a_port_a_motor_moves(self):
        """The tea works' water: `brook.drives(water.flow, rate=1)`."""
        passed, = Sim(placed.Hourglass()).run(10).commits
        self.assertAlmostEqual(passed.time, 8, places=12)

    def test_a_gear_a_motor_turns_through_another(self):
        sim = Sim(placed.GearTrain())
        sim.signal('current', to=1, duration=0)
        commits = sim.run(20).commits
        self.assertEqual([round(commit.time, 9) for commit in commits],
                         [8, 16])
        self.assertEqual(sim.state['turns'], 2)

    def test_the_follower_of_a_play(self):
        sim = Sim(placed.Backlash())
        for to in (30, 10, 60):
            sim.signal('crank', to=to, duration=1)
            commits = sim.run(1).commits
        passed, = commits
        self.assertAlmostEqual(passed.signals['crank'], 45, places=12)
        self.assertAlmostEqual(sim.state['passed'], 40, places=12)

    def test_through_ports_and_a_derived_coordinate(self):
        sim = Sim(placed.Through())
        sim.signal('hand', to=30, duration=1)
        commits = sim.run(1).commits
        for commit, reached in zip(commits, (12.5, 27.5), strict=True):
            self.assertAlmostEqual(commit.signals['hand'], reached,
                                   places=12)

    def test_a_part_placed_by_a_mate(self):
        sim = Sim(placed.Hinged())
        sim.signal('crank', to=100, duration=1)
        passed, = sim.run(1).commits
        self.assertAlmostEqual(passed.signals['crank'], 80, places=12)

    def test_what_an_event_writes_may_read_a_curved_place(self):
        """Nothing is located on it: the law is evaluated at the event."""
        sim = Sim(placed.CrankNoted())
        sim.signal('crank', to=75, duration=1)
        sim.run(1)
        sim.signal('button', to=1, duration=0)
        sim.run(0.1)
        self.assertEqual(sim.state['place'], self.place(sim, 'slide'))

    def test_a_snapshot_goes_back_to_it(self):
        sim = Sim(placed.Carriage())
        sim.signal('screw', to=20, duration=4)
        sim.run(1)
        before = sim.snapshot()
        found = events(sim.run(2).commits)
        sim.restore(before)
        sim.signal('screw', to=20, duration=3)
        again = events(sim.run(2).commits)
        self.assertEqual(len(again), len(found))
        self.assertAlmostEqual(again[0][1]['screw'], found[0][1]['screw'],
                               places=12)


class PublishedTest(BaseNodeTest):
    """The document names no part an event reads: it carries where the
    part stands, over the inputs, the states and the memory."""

    def commit(self, machine):
        published = Sim(machine)._machine.published()
        return published['commits'][-1]

    def test_the_law_that_places_it_is_what_is_published(self):
        read, written = (self.commit(machine()) for machine in (
            placed.Carriage, placed.CarriageByHand))
        self.assertEqual(read['sources'],
                         ['hand', 'kept', 'screw', 'caught'])
        self.assertEqual(sorted(read['sources']),
                         sorted(written['sources']))
        self.assertEqual(read['shapes'], written['shapes'])
        bank = {'screw': 7.0, 'hand': 3.5, 'kept': -0.25, 'caught': 2.0}
        for ours, theirs in ((read['at']['level'], written['at']['level']),
                             *zip(read['law'], written['law'])):
            self.assertEqual(ours.evaluate(bank), theirs.evaluate(bank))

    def test_a_motors_part_behind_it_is_a_source(self):
        commit = self.commit(placed.GearTrain())
        self.assertEqual(commit['sources'], ['shaft.turn', 'turns'])
        self.assertEqual(sorted(commit['shapes']), ['current', 'time'])


class RefusedTest(BaseNodeTest):

    def refused(self, machine):
        with self.assertRaises(Exception) as caught:
            Sim(machine())
        return str(caught.exception)

    def test_a_place_curved_in_its_input(self):
        message = self.refused(placed.CrankCaught)
        self.assertIn("reads 'slide.travel'", message)
        self.assertIn("curves as 'crank' moves", message)
        self.assertIn('cos', message)

    def test_a_place_that_jumps_with_its_input(self):
        message = self.refused(placed.Stepped)
        self.assertIn("reads 'slide.travel'", message)
        self.assertIn('floor', message)

    def test_inputs_that_curve_it_only_together(self):
        """Each alone moves it straight: the signal that would move the
        third with the other two is refused, and nothing changes."""
        sim = Sim(placed.Multiplied())
        for name in 'ab':
            sim.signal(name, to=5, duration=1)
        with self.assertRaises(Exception) as caught:
            sim.signal('c', to=5, duration=1)
        message = str(caught.exception)
        self.assertIn("It reads 'slide.travel', which its laws place at",
                      message)
        self.assertIn('curves when they move together', message)
        sim.run(1)
        sim.signal('c', to=5, duration=1)
        passed, = sim.run(1).commits
        self.assertAlmostEqual(passed.signals['c'], 40 / 25, places=12)

    def test_a_part_the_models_own_code_places(self):
        message = self.refused(placed.Posed)
        self.assertIn('slide.travel', message)
        self.assertIn('BY HAND', message)

    def test_a_part_nothing_moves(self):
        message = self.refused(placed.Resting)
        self.assertIn("'slide.travel'", message)
        self.assertIn('nothing', message)

    def test_a_port_and_a_derived_coordinate(self):
        """Neither is a part's place, unless a motor moves the port; the
        joint they turn is."""
        def port():
            class Read(AssemblyNode):
                hand = Driver(default=0.0)
                count = State(default=0.0)
                middle = RotationalPort()
                hand.drives(middle)
                (middle & count).commits(count, at=placed.past_mark,
                                         law=placed.noted)

        def derived():
            class Read(AssemblyNode):
                hand = Driver(default=0.0)
                count = State(default=0.0)
                wheel = Dial()
                ahead = wheel.turn + 15
                hand.drives(wheel.turn)
                (ahead & count).commits(count, at=placed.past_mark,
                                        law=placed.noted)

        for name, body in (('middle', port), ('ahead', derived)):
            with self.subTest(source=name):
                with self.assertRaises(TypeError) as caught:
                    body()
                self.assertIn(name, str(caught.exception))
                self.assertIn('joint', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
