# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver

from .parts import SlidingCube


class Nested(AssemblyNode):
    """Green fixture for keyframe propagation: the moving part lives
    inside a child assembly. set_keyframe on the root must reach it --
    otherwise the inner assembly stands at rest and its children's
    meshes do not show the instant."""

    def __init__(self):
        self.inner = Inner()
        super().__init__()

    def render(self):
        return [self.inner]


class Inner(AssemblyNode):
    """A cube sliding along X at 10 units a second."""

    on = Driver(default=1.0, range=(0, 1))

    cube = SlidingCube()

    on.drives(cube.travel, rate=10)
