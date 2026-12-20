# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""`Car` with no layer declared anywhere: the model a one-layer export
refuses for having no layer to export."""

from solid2 import cube

from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver


class Wheel(Solid2Node):
    def render(self):
        return cube([4, 2, 4], center=True)


class Body(AssemblyNode):
    wheel = Wheel()


class Car(AssemblyNode):
    steer = Driver(default=0., range=(-30., 30.))

    body = Body()

    def simulate(self):
        self.body.rotate(self.steer, (0, 0, 1))
