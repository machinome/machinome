# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Scenario tests for the driven axis fixture.

This class is the portability claim of the scenario layer, which is
why it lives here rather than beside the framework's other tests: it
is a companion test of a node file, so `machinome test tests/meta_project/
axis.py` runs it through the CLI, the loader, the builder and the
runner -- and tests/test_simulation_scenario.py imports this same
class so pytest runs it too. Neither runner is modified for it, and
nothing in it is written for one runner or the other.
"""

from machinome.simulation import ScenarioTest

from .axis import Axis


class AxisScenarioTest(ScenarioTest):
    node = Axis
    meshes = True

    def test_homing_stays_clear_of_the_stop(self):
        """The SCOPE scenario: home at t=0, check interference at a
        0.1s cadence, check the terminal state at t=2.5, run 3.0s."""
        sim = self.simulation()
        arrived = []

        sim.at(0.0).signal('Home')
        sim.every(0.1, self.assertNoSolidInterference, self.node)
        sim.at(2.5).run(lambda s: arrived.append(s.state['x']))
        sim.run(3.0)

        self.assertEqual(arrived, [0])
        self.assertEqual(sim.assertion_stats[0], 30)
        self.assertAlmostEqual(self.node.carriage.mesh.center_mass[0], 6.0,
                               delta=0.01)

    def test_a_crash_is_caught_at_the_instant_it_appears(self):
        """The teeth of the scenario above: the same cadence assertion
        over an instruction that drives the carriage into the stop must
        stop the run, or the homing scenario proves nothing."""
        sim = self.simulation()

        sim.at(0.0).signal('Crash')
        sim.every(0.1, self.assertNoSolidInterference, self.node)

        with self.assertRaises(AssertionError) as caught:
            sim.run(3.0)

        self.assertIn('should not interfere', str(caught.exception))
        # 1mm of clearance and 7.5mm of travel a second: the carriage
        # first shares volume with the stop at 1.48 s, and the first
        # cadence check at or after that instant is the fifteenth.
        self.assertEqual(sim.time, 15 * 0.1)

    def test_each_scenario_starts_from_the_declared_defaults(self):
        sim = self.simulation()

        self.assertEqual(sim.state, {'time': 0.0, 'x': 800})
        self.assertEqual(self.node.x, 800)
