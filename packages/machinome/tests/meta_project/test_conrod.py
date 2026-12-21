# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

import math

from machinome.test import TestCase, testing_steps

from .conrod import Conrod


class ConrodTest(TestCase):
    node = Conrod

    @testing_steps(7, start=0.0, end=1.0)
    def test_rod_tip_follows_the_conrod_angle(self):
        # The crank stands where one turn a second puts it.
        theta = math.radians(self.conrod.wheel.turn.value)
        swing = math.asin((self.conrod.r / self.conrod.l) * math.sin(theta))

        center = self.conrod.rod.mesh.center_mass
        self.assertAlmostEqual(center[0], 2 * math.cos(swing), delta=0.01)
        self.assertAlmostEqual(center[1], 2 * math.sin(swing), delta=0.01)
