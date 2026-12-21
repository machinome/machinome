# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.test import TestCase, testing_steps

from .steered_wheel import Steering


class SteeringTest(TestCase):
    node = Steering

    @testing_steps(2, start=0.5, end=1.0)
    def test_wheel_tracks_both_animators(self):
        # Five units a second along X from the steering, three along Z
        # from the axle: the instant is the axle's travel over five.
        t = self.steering.axle.travel.value / 5
        self.assertGreater(t, 0)
        center = self.steering.axle.wheel.mesh.center_mass
        self.assertAlmostEqual(center[0], 5 * t, delta=0.01)
        self.assertAlmostEqual(center[2], 3 * t, delta=0.01)
