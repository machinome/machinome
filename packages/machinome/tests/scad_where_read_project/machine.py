# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Where SCAD is read (OpenSpec change `scad-presentation`, design.md
Decision 3): an assembly placing a sub-assembly of an exact part, a faceted
fusion of two imported STLs, a numerically bound flexible part and one
`Solid2Node`, the only part whose SCAD a build writes. The `Solid2Node` is
the presentation golden's `FineCylinder`, declared the same, so its `.scad`
is that golden's bytes; a motor on from the moment the machine is built
turns it, so two snapshot instants differ."""

from molejo import Circle, Helix, P, Shape
from solid2 import cylinder

from machinome.motion.joints import Revolute
from machinome.motion.ports import TranslationalPort
from machinome.node.assembly import AssemblyNode
from machinome.node.fusion import FusionNode
from machinome.node.molejo import MolejoNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver
from machinome.units.label import Label

from .native import Block, Bracket, Plinth, Tab


class FineCylinder(Solid2Node):
    fn = 24

    turn = Revolute(axis=(0, 0, 1))

    def render(self):
        return cylinder(r=3, h=8)


class Fused(FusionNode):
    def render(self):
        return [Bracket(), Tab().translate([2, 0, 0])]


class Spring(MolejoNode):
    height = TranslationalPort(unit=Label('mm'))

    def render(self):
        return Shape(
            profile=Circle(radius=0.5),
            path=[Helix(radius=3.0, turns=2.0, height=P.height)],
            path_samples=40,
            profile_samples=6,
        )


class Group(AssemblyNode):
    def render(self):
        return [Block()]


class Machine(AssemblyNode):
    on = Driver(default=1.0, range=(0, 1))

    group = Group()
    fused = Fused()
    spring = Spring()
    fine = FineCylinder()

    on.drives(fine.turn, rate=360)

    def render(self):
        self.spring.height = 12.0
        self.fused.translate([-40, 0, 0])
        self.spring.translate([0, -15, 0])


class Mixed(AssemblyNode):
    """One `Solid2Node` among exact parts, for the develop builder."""

    def render(self):
        return [FineCylinder(), Block().translate([20, 0, 0]),
                Plinth().translate([0, 0, -6])]
