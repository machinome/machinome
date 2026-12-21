# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver

from .parts import Cube, SlidingCube


class AssemblyIntegrityAnimated(AssemblyNode):
    """A nested moving solid is clear, overlapping, then touching."""

    def __init__(self):
        self.fixed = Cube()
        self.carriage = MovingCarriage()
        super().__init__()

    def render(self):
        return [self.fixed, self.carriage]


class MovingCarriage(AssemblyNode):
    """A cube a motor slides back along X at 3 units a second from
    x = 2: t=0 clear at x=2; t=.5 positive overlap at x=.5; t=1
    boundary contact at x=-1."""

    on = Driver(default=1.0, range=(0, 1))

    moving = SlidingCube()

    on.drives(moving.travel, rate=-3)

    def render(self):
        self.moving.translate([2, 0, 0])
