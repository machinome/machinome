# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A sail held by its corners. Needs molejo 0.3, for `Sheet`."""

import cadquery
from molejo import P, Sheet

from machinome.node.assembly import AssemblyNode
from machinome.node.cadquery import CadQueryNode
from machinome.node.molejo import MolejoNode
from machinome.motion.ports import TranslationalPort
from machinome.simulation import Driver
from machinome.units.label import Label

THICKNESS = 0.5
SPAN_SAMPLES = 4
DROP = 30.0
MAX_HAUL = 20.0
STAY_AT = 9.0


class Sail(MolejoNode):
    """Three rows of three points: the head on its yard, the belly, and a
    foot whose height and reach the machine gives."""

    foot_x = TranslationalPort(unit=Label('mm'))
    foot_z = TranslationalPort(unit=Label('mm'))

    def render(self):
        return Sheet(
            points=[
                [[0, -20, 0], [0, 0, 0], [0, 20, 0]],
                [[3, -20, -10], [5, 0, -10], [3, 20, -10]],
                [[P.foot_x, -20, P.foot_z], [P.foot_x, 0, P.foot_z],
                 [P.foot_x, 20, P.foot_z]],
            ],
            thickness=THICKNESS, span_samples=SPAN_SAMPLES,
        )


class Stay(CadQueryNode):
    """An upright rope before the sail, which the slack cloth must not
    pass through."""

    def render(self):
        return (cadquery.Workplane('XY').center(STAY_AT, 0).circle(0.5)
                .extrude(-DROP))


class Rig(AssemblyNode):
    """The foot rises with the haul, and swings forward as it does."""

    haul = Driver(default=0.0, range=(0.0, MAX_HAUL), unit=Label('mm'))

    def __init__(self):
        self.sail = Sail()
        self.stay = Stay()
        super().__init__()

    def render(self):
        return [self.sail, self.stay]

    def simulate(self):
        self.connect(self.haul / 2, self.sail.foot_x)
        self.connect(self.haul - DROP, self.sail.foot_z)
