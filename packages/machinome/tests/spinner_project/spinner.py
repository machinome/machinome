# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver
from .hub import Hub
from .blade import SpinningBlade


class Spinner(AssemblyNode):
    """A hub with three blades a motor spins around Z, one full turn a
    second from the moment the machine is built, blades at static
    120/240 degree offsets."""

    on = Driver(default=1.0, range=(0, 1))

    hub = Hub()
    b0 = SpinningBlade()
    b1 = SpinningBlade()
    b2 = SpinningBlade()

    on.drives(b0.turn, rate=360)
    on.drives(b1.turn, rate=360)
    on.drives(b2.turn, rate=360)

    def render(self):
        self.b1.rotate(120, [0, 0, 1])
        self.b2.rotate(240, [0, 0, 1])
