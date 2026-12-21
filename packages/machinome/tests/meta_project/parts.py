# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.motion.joints import Prismatic
from machinome.node.solid2 import Solid2Node
from solid2 import cube


class Cube(Solid2Node):
    """A centered cube, the only geometry the fixture projects need."""

    def __init__(self, size=1.0, name=None):
        self.size = size
        super().__init__(size=size, name=name)

    def render(self):
        return cube(self.size, center=True)


class SlidingCube(Cube):
    """The cube on a joint that slides it along X: the part a motor
    moves as time passes."""

    travel = Prismatic(axis=(1, 0, 0))


class RisingCube(Cube):
    """The cube on a joint that lifts it along Z."""

    lift = Prismatic(axis=(0, 0, 1))
