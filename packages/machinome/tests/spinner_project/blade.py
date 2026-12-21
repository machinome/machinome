# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.motion.joints import Revolute
from machinome.node.solid2 import Solid2Node
from solid2 import cube


class Blade(Solid2Node):
    color = '#4477cc'

    def render(self):
        return cube([40, 4, 4])


class SpinningBlade(Blade):
    """A blade turning about Z."""

    turn = Revolute(axis=(0, 0, 1))
