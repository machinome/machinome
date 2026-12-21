# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Scenario tests run under the plain pytest suite.

The scenario class itself lives in tests/meta_project/test_axis.py,
where it is the companion test of a node file and therefore reachable
by `machinome test`. Importing it here is the whole point: ONE class,
unmodified, collected by both runners. If the scenario base ever came
to depend on something only the CAD runner provides -- a built node,
an instant already selected, a checkpoint restored -- this import is
what would go red.

The class is imported rather than subclassed so that what pytest runs
is byte-for-byte what `machinome test` runs.
"""

from machinome.simulation import ScenarioTest

from .base import BaseNodeTest
from .meta_project.axis import Axis
from .meta_project.test_axis import AxisScenarioTest         # noqa: F401


class StepRefusalTest(BaseNodeTest):
    """A scenario takes no step: one declared on the class, or given to
    `simulation()`, is refused saying to drop it."""

    def test_a_declared_step_is_refused(self):
        class Stepped(ScenarioTest):
            node = Axis
            dt = 0.02

            def runTest(self):
                pass

        with self.assertRaises(TypeError) as caught:
            Stepped().simulation()

        self.assertIn('dt = 0.02', str(caught.exception))
        self.assertIn('Drop dt', str(caught.exception))

    def test_a_step_given_to_the_simulation_is_refused(self):
        class Plain(ScenarioTest):
            node = Axis

            def runTest(self):
                pass

        with self.assertRaises(TypeError) as caught:
            Plain().simulation(dt=0.02)

        self.assertIn('simulation(dt=0.02)', str(caught.exception))
        self.assertIn('Drop dt', str(caught.exception))
