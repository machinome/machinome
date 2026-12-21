# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.motion.joints import Revolute
from machinome.node.assembly import AssemblyNode
from machinome.node.fusion import FusionNode
from machinome.simulation import Driver

from .parts import Cube


class Bracket(FusionNode):
    """Two cubes overlapping by 0.4mm along X: one connected body with
    a real weld between the named features, turning about its own Z."""

    turn = Revolute(axis=(0, 0, 1))

    def __init__(self):
        self.hub = Cube()
        self.boss = Cube()
        super().__init__()
        self.boss.translate([0.6, 0, 0])

    def render(self):
        return [self.hub, self.boss]


class Welded(AssemblyNode):
    """Green fixture for solid-local connectivity: one printed part,
    moved as a whole.

    The bracket is a real fusion of two overlapping cubes, and the
    assembly both offsets it and turns it with a motor, one turn a
    second. Connectivity inside the bracket must be answered in the
    bracket's OWN frame: unaffected by where the assembly puts it, and
    identical at every instant. Composing the world frame here would
    resolve the motor's rotation, which is exactly the coupling this
    fixture exists to keep out."""

    on = Driver(default=1.0, range=(0, 1))

    bracket = Bracket()

    on.drives(bracket.turn, rate=360)

    def render(self):
        self.bracket.translate([25, 0, 0])
