# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+


"""A motor on from the moment the machine is built: an arm turning six
degrees a second, so an instant of elapsed seconds is where it stands."""

from solid2 import cube

from machinome.motion.joints import Revolute
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver


class Arm(Solid2Node):

    turn = Revolute(axis=(0, 0, 1))

    def render(self):
        return cube([20, 2, 2])


class Turning(AssemblyNode):

    on = Driver(default=1.0, range=(0, 1))

    arm = Arm()

    on.drives(arm.turn, rate=6)
