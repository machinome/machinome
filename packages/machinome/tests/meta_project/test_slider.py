# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.test import TestCase, testing_steps


class SliderTest(TestCase):

    @testing_steps(2, start=0.5, end=1.0)
    def test_cube_at_absolute_position(self):
        # The motor stands where ten units a second put it, and the
        # mesh stands where the joint says: no operation accumulates.
        expected = self.slider.cube.travel.value
        self.assertGreater(expected, 0)
        self.assertAlmostEqual(
            self.slider.cube.mesh.center_mass[0], expected, delta=0.01)
