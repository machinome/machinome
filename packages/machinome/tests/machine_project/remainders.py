# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Parts placed by the REMAINDER of a crank that turns both ways.

- `TurnedBack`: a dial at `crank % 360` and a gear after it; a dial by a
  negative divisor and one by a divisor another input sets; and a motor's
  wheel, whose position takes one (a rate law refuses one).
- `Remainders`: those, a cam lifting a slide by how far the crank is into
  its turn, as the Lumière's follower
  (`photography-and-cinema-reconstruction`, `1896-lumiere`), and a peg and a
  colour whose remainders `simulate()` and `render()` take.
- `Reversed`: a part that is also a page's control and stands at
  `(-crank) % 360`, which jumps a whole turn where the machine rests.
"""

from machinome.color import color_when
from machinome.math import clamp, cos
from machinome.motion.joints import Revolute
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Turn

from .parts import Dial, Slide


def lift(crank):
    return (10 + 20 * (cos(clamp((8 * crank) % 360 - 60, 0, 60)) - 1)
            - 20 * (cos(clamp(180 - (8 * crank) % 360, 0, 60)) - 0.5))


class TurnedBack(AssemblyNode):
    crank = Driver(default=0.0)
    pitch = Driver(default=7.0)
    current = Driver(default=0.0, range=(0, 1))

    dial = Dial()
    gear = Dial()
    behind = Dial()
    divided = Dial()
    wheel = Dial()

    crank.drives(dial.turn, law=lambda sources, targets: (
        lambda crank: crank % 360))
    dial.turn.drives(gear.turn, ratio=-0.5)
    crank.drives(behind.turn, law=lambda sources, targets: (
        lambda crank: crank % -7))
    (crank & pitch).drives(divided.turn, law=lambda sources, targets: (
        lambda crank, pitch: 3 * (crank % pitch)))
    (crank & current).drives(
        wheel.turn,
        law=lambda sources, targets: lambda crank, current: crank % 90,
        rate=lambda sources, targets: (
            lambda crank, current: 4 * current))


class Remainders(TurnedBack):
    follower = Slide()
    peg = Dial()

    TurnedBack.crank.drives(follower.travel, law=lambda sources, targets: lift)

    def simulate(self):
        self.peg.turn = (self.crank + 5) % 40

    def render(self):
        self.peg.translate([100 % (self.pitch - 50), self.crank % 30, 0])
        self.gear.color = color_when(
            self.crank % 2 > 1, on='#ff0000', off='#00ff00')


class Handle(AssemblyNode):
    turn = Revolute(axis=(0, 0, 1))

    grip = Dial()


class Reversed(AssemblyNode):
    crank = Driver(default=0.0)

    handle = Handle()

    crank.drives(handle.turn, law=lambda sources, targets: (
        lambda crank: (-crank) % 360))

    controls = {
        'turn handle': Turn(handle.grip, crank, coordinate=handle.turn),
    }
