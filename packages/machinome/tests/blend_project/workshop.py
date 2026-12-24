# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The machine whose export the viewer's tests of figures read.

`export_fixtures.py`, beside this module, writes it into the viewer
package. Two people stand by a grindstone, over the same two objects of
`figure.blend`: they differ in the colour of their bodies and shirts, in
how far they raise the arm and bow, and in the layer the shirt of one of
them is on.
"""

import cadquery as cq

from machinome.layers import Layer
from machinome.material import Color
from machinome.motion.joints import Revolute
from machinome.motion.ports import RotationalPort
from machinome.node.assembly import AssemblyNode
from machinome.node.blender import Bone, FigureNode
from machinome.node.cadquery import CadQueryNode
from machinome.simulation import Driver

from .figures import Body, Shirt

CLOTHES = Layer('clothes', label='Clothes')


class Grindstone(CadQueryNode):
    color = Color('#9a9a92')
    turn = Revolute(axis=(0, 1, 0))

    def render(self):
        return cq.Workplane('XZ').polygon(6, 500).extrude(80)


class Smith(FigureNode):
    """Bows from the chest, and holds the arm by two turns: raised, and
    swung forward by half the bow."""

    lift = RotationalPort()
    bow = RotationalPort()

    body = Body()
    shirt = Shirt()

    chest = Bone('chest')
    arm = Bone('arm.L')

    def simulate(self):
        self.chest.rotate(self.bow.value, (1, 0, 0))
        self.arm.rotate(-self.lift.value, (0, 1, 0))
        self.arm.rotate(self.bow.value / 2, (0, 0, 1))


class LayeredShirt(Shirt):
    layers = CLOTHES


class Apprentice(Smith):
    shirt = LayeredShirt()


class Workshop(AssemblyNode):
    """`raised` lifts the arms of both and `bow` bends both, neither
    turning anything else; `grinding` turns the grindstone."""

    raised = Driver(default=0.0, range=(0.0, 90.0))
    bow = Driver(default=0.0, range=(-40.0, 40.0))
    grinding = Driver(default=0.0, range=(0.0, 1.0))

    grindstone = Grindstone()
    smith = Smith()
    apprentice = Apprentice()

    grinding.drives(grindstone.turn, rate=30)

    def render(self):
        self.grindstone.translate((650, 700, 400))
        self.smith.color = Color('#8a4b2a')
        self.smith.body.color = Color('#c58c6a')
        self.apprentice.color = Color('#3f6f8f')
        self.apprentice.body.color = Color('#6b4632')
        self.apprentice.rotate(20, (0, 0, 1)).translate((1300, 0, 0))

    def simulate(self):
        self.connect(self.raised, self.smith.lift)
        self.connect(self.raised * 0.5, self.apprentice.lift)
        self.connect(self.bow, self.smith.bow)
        self.connect(self.bow * -1, self.apprentice.bow)
