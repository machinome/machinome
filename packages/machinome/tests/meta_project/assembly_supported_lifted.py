# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Animated fixture: a block resting flush on its base at t=0, lifted
3mm clear of it by t=1.

The support verdict has to come from the instant the runner placed the
assembly at, so the same one-line assertion passes at the first instant
and fails at the second -- the assertion itself neither accepts nor sets
a keyframe.
"""

from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver

from .support_parts import Block, RisingBlock


class AssemblySupportedLifted(AssemblyNode):
    """A block a motor lifts at 3 mm a second from flush on its base:
    t=0 resting flush at z=2; t=.5 1.5 clear, past the drop; t=1 3
    clear."""

    on = Driver(default=1.0, range=(0, 1))

    base = Block([4, 4, 2])
    block = RisingBlock([2, 2, 2])

    on.drives(block.lift, rate=3)

    def render(self):
        self.block.translate([1, 1, 2])
