# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver

from .parts import SlidingCube


class Slider(AssemblyNode):
    """Green fixture for keyframe idempotency: a cube sliding along X
    at 10 units a second, moved by a motor on a driver that is on from
    the moment the machine is built. At every instant t the cube must
    sit at exactly x = 10*t -- an ABSOLUTE position. If operations
    accumulate across set_keyframe() re-renders, the second sampled
    instant already drifts."""

    on = Driver(default=1.0, range=(0, 1))

    cube = SlidingCube()

    on.drives(cube.travel, rate=10)
