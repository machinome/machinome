# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A machine with no `State`, on the one engine (design section 17).

`Sim(model)` constructs the engine for a tree that declares no `State`:
its bank is its drivers and the clock, it compiles no committing
relation, and its ranged joints are its bounds. A run on it with nothing
on its way does no work but a pose where it ends and at every instant
scheduled inside it.
"""

from machinome.simulation import Sim
from machinome.simulation.executor import _counting

from .base import BaseNodeTest
from .machine_project.arm import Arm


class ConstructionTest(BaseNodeTest):

    def test_a_root_with_no_state_constructs_with_no_step(self):
        sim = Sim(Arm())
        self.assertEqual(sim.time, 0.0)
        self.assertEqual(sim.state, {'grip': 0.0, 'pitch': 0.0,
                                     'time': 0.0, 'yaw': 0.0})

    def test_its_identity_exists_and_describes_the_machine(self):
        first = Sim(Arm())
        self.assertRegex(first.identity, '^[0-9a-f]{64}$')
        self.assertEqual(Sim(Arm(), state={'yaw': 10.0}).identity,
                         first.identity)

    def test_a_signal_carries_its_input_over_a_run(self):
        sim = Sim(Arm())
        self.assertIsNone(sim.signal('yaw', to=30.0, duration=1.0))
        self.assertEqual(sim.node.base.turn.value, 0.0)
        happened = sim.run(1.0)
        self.assertEqual(sim.node.base.turn.value, 30.0)
        self.assertEqual(sim.state['yaw'], 30.0)
        self.assertEqual(sim.time, 1.0)
        self.assertEqual([(signal.input, signal.status)
                          for signal in happened.signals],
                         [('yaw', 'completed')])
        self.assertEqual(happened.commits, ())

    def test_a_named_signal_sends_what_its_instruction_states(self):
        sim = Sim(Arm())
        sim.signal('Open')
        sim.run(0.5)
        self.assertEqual(sim.node.jaw.travel.value, 5.0)

    def test_every_poses_the_machine_at_each_instant(self):
        sim = Sim(Arm())
        seen = []
        sim.every(0.5, lambda: seen.append(
            (sim.time, sim.node.base.turn.value)))
        sim.signal('yaw', to=40.0, duration=2.0)
        sim.run(2.0)
        self.assertEqual(seen, [(0.5, 10.0), (1.0, 20.0), (1.5, 30.0),
                                (2.0, 40.0)])

    def test_at_runs_and_signals_at_its_instant(self):
        sim = Sim(Arm())
        seen = []
        sim.at(1.2).run(lambda sim: seen.append(sim.time))
        sim.at(0.4).signal('pitch', by=10.0, duration=0.5)
        sim.run(1.5)
        self.assertEqual(seen, [1.2])
        self.assertEqual(sim.state['pitch'], 10.0)
        self.assertEqual(sim.node.shoulder.turn.value, 5.0)

    def test_a_snapshot_restores_the_bank(self):
        sim = Sim(Arm())
        sim.signal('grip', to=3.0)
        sim.run(1.0)
        taken = sim.snapshot()
        sim.signal('grip', to=0.0)
        sim.run(1.0)
        sim.restore(taken)
        self.assertEqual(sim.state['grip'], 3.0)
        self.assertEqual(sim.node.jaw.travel.value, 3.0)


class CostTest(BaseNodeTest):
    """What a run costs on a machine with no `State`: one pose per
    scheduled instant and per run end, and nothing else."""

    QUIET = ('events', 'commits', 'relations_examined', 'next_event_calls',
             'level_evaluations', 'solves', 'quadratic_solves',
             'kink_cut_calls', 'bound_clips', 'bound_evaluations')

    def assertOnlyPoses(self, counts, poses):
        self.assertEqual(counts['poses'], poses)
        self.assertEqual(counts['requests'], poses)
        self.assertEqual({name: counts[name] for name in self.QUIET},
                         dict.fromkeys(self.QUIET, 0))

    def test_a_run_with_nothing_on_its_way_poses_at_its_end(self):
        sim = Sim(Arm())
        with _counting() as counts:
            sim.run(5.0)
        self.assertOnlyPoses(counts, 1)

    def test_a_cadence_poses_once_at_each_of_its_instants(self):
        sim = Sim(Arm())
        sim.every(0.5, lambda: None)
        with _counting() as counts:
            sim.run(2.0)
        self.assertOnlyPoses(counts, 4)

    def test_an_action_inside_a_run_poses_once_more(self):
        sim = Sim(Arm())
        sim.at(0.3).run(lambda sim: None)
        with _counting() as counts:
            sim.run(1.0)
        self.assertOnlyPoses(counts, 2)

    def test_a_signal_no_range_reads_examines_nothing(self):
        sim = Sim(Arm())
        sim.every(0.25, lambda: None)
        sim.signal('grip', to=4.0, duration=1.0)
        with _counting() as counts:
            sim.run(1.0)
        self.assertOnlyPoses(counts, 4)
        self.assertEqual(sim.node.jaw.travel.value, 4.0)


class RangeTest(BaseNodeTest):
    """Ruling 13: a range the engine cannot follow along a path -- on a
    coordinate the model positions by its own code in `simulate()`, or
    one a law curved in its input positions -- is no stop. It is judged
    at the pose where a run ends and at each `sim.every` instant, and a
    position beyond it refuses the run, which commits nothing. A range
    the engine can follow halts the signals its level reads."""

    def refused(self, sim, seconds):
        from machinome.motion.joints import JointRangeError

        before = (sim.state, sim.snapshot())
        with self.assertRaises(JointRangeError) as caught:
            sim.run(seconds)
        self.assertEqual((sim.state, sim.snapshot()), before)
        return str(caught.exception)

    def test_a_range_on_a_coordinate_the_model_positions_is_no_stop(self):
        from .machine_project.arm import HandArm

        sim = Sim(HandArm())
        self.assertEqual(sim._machine.bounds, ())
        self.assertEqual([coordinate for coordinate, _why
                          in sim._machine.judged], ['wrist.turn'])
        sim.signal('reach', to=40.0)
        happened = sim.run(1.0)
        self.assertEqual(happened.stops, ())
        self.assertEqual(sim.node.wrist.turn.value, 80.0)

    def test_a_run_leaving_it_beyond_its_range_is_refused(self):
        from .machine_project.arm import HandArm

        sim = Sim(HandArm())
        sim.signal('reach', to=60.0)
        message = self.refused(sim, 1.0)
        self.assertIn("joint 'turn'", message)
        self.assertIn('wrist', message)
        self.assertIn('120.0', message)
        self.assertIn('0 to 90', message)
        self.assertIn('above its high bound', message)
        self.assertEqual(sim.node.wrist.turn.value, 0.0)
        # The signal is still on its way, as it stood before the run.
        sim.run(0.5)
        self.assertEqual(sim.node.wrist.turn.value, 60.0)

    def test_a_range_through_a_curved_law_is_no_stop(self):
        from .machine_project.arm import CurvedArm

        sim = Sim(CurvedArm())
        self.assertEqual([(bound.coordinate, bound.side)
                          for bound in sim._machine.bounds],
                         [('base.turn', 'low'), ('base.turn', 'high')])
        self.assertEqual([coordinate for coordinate, _why
                          in sim._machine.judged], ['elbow.turn'])
        sim.signal('reach', to=30.0)
        self.assertEqual(sim.run(1.0).stops, ())
        self.assertEqual(sim.node.elbow.turn.value, 60 * 0.49999999999999994)

    def test_a_run_ending_beyond_a_curved_range_is_refused(self):
        from .machine_project.arm import CurvedArm

        sim = Sim(CurvedArm())
        sim.signal('reach', to=90.0)
        message = self.refused(sim, 1.0)
        self.assertIn('elbow', message)
        self.assertIn('60.0', message)
        self.assertIn('above its high bound', message)

    def test_it_is_judged_at_each_every_instant_and_nowhere_between(self):
        from .machine_project.arm import CurvedArm

        # Out to 60 degrees at one second and back: between the run's
        # ends nothing judges it.
        sim = Sim(CurvedArm())
        sim.signal('reach', to=180.0, duration=2.0)
        sim.run(2.0)
        self.assertLessEqual(abs(sim.node.elbow.turn.value), 45.0)
        # At an instant of a cadence the machine is posed and judged.
        sim = Sim(CurvedArm())
        seen = []
        sim.every(0.5, lambda: seen.append(sim.time))
        sim.signal('reach', to=180.0, duration=2.0)
        message = self.refused(sim, 2.0)
        self.assertEqual(seen, [0.5])
        self.assertIn('elbow', message)
        self.assertIn('60.0', message)

    def test_a_range_the_engine_follows_halts_the_signals_it_reads(self):
        from .machine_project.arm import CurvedArm

        sim = Sim(CurvedArm())
        sim.signal('yaw', to=120.0)
        sim.signal('reach', to=30.0)
        happened = sim.run(1.0)
        self.assertEqual(sim.time, 1.0)
        self.assertEqual(sim.node.base.turn.value, 90.0)
        self.assertEqual({signal.input: signal.status
                          for signal in happened.signals},
                         {'yaw': 'blocked', 'reach': 'completed'})
        self.assertEqual([(stop.coordinate, stop.side)
                          for stop in happened.stops],
                         [('base.turn', 'high')])
