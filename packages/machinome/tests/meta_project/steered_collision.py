# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver

from .parts import Cube
from .steered_wheel import Axle


class SteeringCollision(AssemblyNode):
    """Red fixture for kinematics moved from two assemblies: same
    topology as Steering/Axle (steered_wheel.py), plus a static obstacle
    sitting exactly where the wheel genuinely arrives at t=1.0:
    (5, 0, 3). The no-intersection test must FAIL.

    This is the dangerous direction: were either contribution frozen
    short of its value at the instant, the wheel would stand well short
    of the obstacle and a genuinely colliding mechanism would be
    reported collision-free."""

    on = Driver(default=1.0, range=(0, 1))

    axle = Axle()
    obstacle = Cube()

    on.drives(axle.travel, rate=5)

    def render(self):
        self.obstacle.translate([5, 0, 3])
