# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.motion.joints import Prismatic
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver

from .parts import RisingCube


class Axle(AssemblyNode):
    """An axle sliding along X, lifting its wheel at 3 a second."""

    on = Driver(default=1.0, range=(0, 1))
    travel = Prismatic(axis=(1, 0, 0))

    wheel = RisingCube()

    on.drives(wheel.lift, rate=3)


class Steering(AssemblyNode):
    """Green fixture for kinematics moved from two assemblies: the
    wheel is lifted along Z by its axle's motor, and the axle carrying
    it is moved along X by this one's. At every instant t the wheel
    must sit at exactly (5t, 0, 3t) -- both contributions current and
    additive.

    This is the adversarial twin of Slider/Nested, which move a part
    from a single assembly: here the wheel's place is the sum of two
    assemblies' motions, and neither may freeze at the value it had
    when the other first posed the wheel."""

    on = Driver(default=1.0, range=(0, 1))

    axle = Axle()

    on.drives(axle.travel, rate=5)
