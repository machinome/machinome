# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""`sim.every` and `sim.at` on a machine with a `State`: actions and
cadences at exact instants, the machine posed at each, and a run split
there finding the same events as the same span run in pieces.

Every expected value here is computed by hand.
"""

from machinome.simulation import Sim
from machinome.simulation.solving import TooManyEvents

from .base import BaseNodeTest
from .machine_project.joint import Joint
from .machine_project.refiring import ArmedRefiring
from .machine_project.teeth import Teeth


class EveryTest(BaseNodeTest):
    """A cadence is called at every whole multiple of its period the
    machine passes, with the machine posed there."""

    def test_every_half_second_of_a_run_of_one_point_six(self):
        sim = Sim(Teeth())
        sim.signal('crank', by=160.0, duration=1.6)
        seen = []
        sim.every(0.5, lambda: seen.append(
            (sim.time, sim.state['crank'], sim.node.crank_dial.turn.value)))
        ran = sim.run(1.6)
        self.assertEqual(seen, [(0.5, 50.0, 50.0), (1.0, 100.0, 100.0),
                                (1.5, 150.0, 150.0)])
        self.assertEqual((ran.origin, ran.end), (0.0, 1.6))
        self.assertEqual(sim.state['crank'], 160.0)
        # The teeth the crank passed, at every 36 degrees, in one Run.
        self.assertEqual([commit.time for commit in ran.commits],
                         [0.36, 0.72, 1.08, 1.44])
        self.assertEqual(sim.cadence_costs[0].calls, 3)

    def test_a_period_is_a_finite_positive_number_of_seconds(self):
        sim = Sim(Teeth())
        for period in (0, -1.0, float('inf'), float('nan')):
            with self.subTest(period=period):
                with self.assertRaises(ValueError):
                    sim.every(period, print)


class AtTest(BaseNodeTest):
    """An action at an instant sees the machine posed there."""

    def test_an_action_sees_its_instant(self):
        sim = Sim(Teeth())
        sim.signal('crank', by=200.0, duration=2)
        seen = []
        sim.at(1.2).run(lambda s: seen.append(
            (s.time, s.state['crank'], s.node.crank_dial.turn.value)))
        sim.run(2)
        self.assertEqual(seen, [(1.2, 120.0, 120.0)])

    def test_a_signal_sent_at_an_instant_starts_there(self):
        sim = Sim(Teeth())
        sim.at(0.4).signal('crank', by=36)
        ran = sim.run(2)
        commit, = ran.commits
        self.assertEqual((commit.time, commit.signals), (1.4, {'crank': 36.0}))
        crank, = ran.signals
        self.assertEqual((crank.input, crank.status, crank.admitted),
                         ('crank', 'completed', 36.0))
        self.assertEqual(sim.state['teeth'], 1)

    def test_a_signal_at_an_instant_takes_the_words_of_a_signal(self):
        sim = Sim(Teeth())
        for words in ({}, {'to': 1.0, 'by': 1.0}, {'by': 1, 'duration': -1}):
            with self.subTest(words=words):
                with self.assertRaises(ValueError):
                    sim.at(0.4).signal('crank', **words)
        with self.assertRaises(ValueError):
            sim.at(0.4).signal('nothing', by=1)
        # Nothing was registered: a run moves only the clock.
        self.assertEqual(sim.run(1).signals, ())

    def test_an_instant_before_the_machine_is_refused(self):
        sim = Sim(Teeth())
        sim.run(1)
        with self.assertRaises(ValueError) as caught:
            sim.at(0.5).run(print)
        message = str(caught.exception)
        self.assertIn('0.5', message)
        self.assertIn('1.0', message)

    def test_the_current_instant_runs_in_the_next_run(self):
        sim = Sim(Teeth())
        sim.run(1)
        seen = []
        sim.at(1.0).run(lambda s: seen.append(s.time))
        with self.assertRaises(ValueError):
            sim.run(-1)
        self.assertEqual(seen, [])
        ran = sim.run(0)
        self.assertEqual(seen, [1.0])
        self.assertEqual((ran.origin, ran.end), (1.0, 1.0))

    def test_a_run_of_zero_seconds_calls_no_cadence(self):
        sim = Sim(Teeth())
        seen = []
        sim.every(0.5, lambda: seen.append(sim.time))
        sim.run(1)
        sim.run(0)
        self.assertEqual(seen, [0.5, 1.0])

    def test_actions_run_before_the_cadences_of_their_instant(self):
        sim = Sim(Teeth())
        order = []
        sim.every(0.5, lambda: order.append(('every', sim.time)))
        sim.at(1.0).run(lambda s: order.append(('at', s.time)))
        sim.run(1)
        self.assertEqual(order, [('every', 0.5), ('at', 1.0),
                                 ('every', 1.0)])


class WholeRunTest(BaseNodeTest):
    """A run split at scheduled instants is still ONE run: as many events
    as its time holds, and a refusal anywhere in it leaves the machine as
    it stood before the call."""

    TEETH = 36.0 * 1200

    def test_a_long_run_split_at_its_instants_commits_what_it_holds(self):
        """1200 teeth in one run with a cadence every half second, 300 in
        each of its four pieces: admitted, every one, as the four runs of
        half a second admit them (ruling 20)."""
        cadenced, pieces = Sim(Joint()), Sim(Joint())
        for sim in (cadenced, pieces):
            sim.signal('crank', by=self.TEETH, duration=2)
        cadenced.every(0.5, lambda: None)
        ran = cadenced.run(2)
        found = []
        for _ in range(4):
            found.extend(pieces.run(0.5).commits)
        self.assertEqual(sum('read' in commit.targets
                             for commit in ran.commits), 1200)
        self.assertEqual(list(ran.commits), found)
        self.assertEqual(cadenced.state, pieces.state)

    def test_a_refusal_after_a_scheduled_instant_changes_nothing(self):
        """A relation that fires again as soon as it has fired, met in the
        run's second piece, after an action at 1.1 s was called and before
        the one at 2.9 s: the bank, the clock, the signals on their way,
        the tree, the records and the actions still to come stand as they
        stood before the call, and the same run is refused again."""
        sim = Sim(ArmedRefiring(), record=50)
        sim.signal('crank', to=10.0, duration=1)
        sim.run(1)
        sim.signal('crank', by=100.0, duration=2)
        seen = []
        sim.at(1.1).run(lambda s: seen.append(s.time))
        sim.at(2.9).run(lambda s: seen.append(s.time))
        state = sim.state
        snapshot = sim.snapshot()
        commits = sim.commits
        dial = sim.node.dial.turn.value
        for attempt in (1, 2):
            with self.subTest(attempt=attempt):
                with self.assertRaises(TooManyEvents):
                    sim.run(2)
                # The action at 1.1 was called; what it did is its own.
                self.assertEqual(seen, [1.1] * attempt)
                self.assertEqual(sim.state, state)
                self.assertEqual(sim.time, 1.0)
                self.assertEqual(sim.snapshot(), snapshot)
                self.assertEqual(sim.commits, commits)
                self.assertEqual(sim.node.dial.turn.value, dial)
        # The signal is still on its way, as it was sent, and the actions
        # are still due: a shorter run reaches the first of them.
        ran = sim.run(0.2)
        self.assertEqual(seen, [1.1, 1.1, 1.1])
        crank, = ran.signals
        self.assertEqual((crank.input, crank.status), ('crank', 'active'))
        self.assertEqual(crank.admitted, (10.0 + 100.0 * (
            (1.0 + 0.2 - 1.0) / (3.0 - 1.0))) - 10.0)


class SplitTest(BaseNodeTest):
    """Splitting a run at instants changes no event."""

    def test_a_cadence_and_eight_runs_find_the_same_events(self):
        cadenced = Sim(Joint())
        pieces = Sim(Joint())
        for sim in (cadenced, pieces):
            sim.signal('crank', to=1440, duration=4)
            sim.signal('lever', to=200, duration=4)
        cadenced.every(0.5, lambda: None)
        whole = cadenced.run(4)
        found = []
        for _ in range(8):
            found.extend(pieces.run(0.5).commits)
        self.assertGreater(len(found), 60)
        self.assertEqual(list(whole.commits), found)
        self.assertEqual(cadenced.state, pieces.state)
        self.assertEqual((whole.origin, whole.end), (0.0, 4.0))
        self.assertEqual([(one.input, one.status) for one in whole.signals],
                         [('crank', 'completed'), ('lever', 'completed')])
