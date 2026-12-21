# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""The Pobeda car's lines, written with `when` and as the car writes them.

The originating project is the Pobeda car (`pobeda-car-1955` in the
catalogue's `engines-reconstruction` repository), read on 20 December
2026: its front bench is held where it stands until the lever is lifted,
stated as `x + (-TRAVEL - x) * (h >= 1)` and `x + (TRAVEL - x) * (h >=
1)` (`simulation/interior/seating/assembly.py`), and its lamps choose
their colour by state with `color_when` (`simulation/common/optics.py`,
`simulation/interior/furnishings.py`).

`Bench` is that seat written with `when`, under a root with a `State` as
the car's is; `IdiomBench` is the same seat written as the car writes it.
`Lamp` is a posed root whose glass chooses the car's dome lamp colours
with `when`, and whose marker turns by a conditional over animation time;
`IdiomLamp` is the same lamp written with `color_when` and the
multiplication idiom. Each twin must behave and publish as the other
does, the conditional's own document version aside.
"""
from solid2 import cube

from machinome.color import color_when
from machinome.math import when
from machinome.motion.joints import Bound, Prismatic, Revolute
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver, State
from machinome.units.label import Label

#: The bench's travel either side of its middle, in millimetres.
TRAVEL = 20.0

#: The dome lamp's two colours, lit and dark, as the car declares them.
LIT = '#ffe684'
DARK = '#b4b1a4'


class Seat(Solid2Node):
    """The bench on its rails: one prismatic joint on a leaf."""

    travel = Prismatic(axis=(1, 0, 0))

    def render(self):
        return cube([40, 20, 6], center=True)


class Lever(Solid2Node):
    """The release handle: one revolute joint on a leaf."""

    turn = Revolute(axis=(0, 1, 0))

    def render(self):
        return cube([4, 4, 12], center=True)


def lifted(sources, targets):
    """The event: the handle reaches its lifted stop."""
    return lambda lift, count: lift >= 1


def counted(sources, targets):
    """The commit: one more lift."""
    return lambda lift, count: count + 1


class Bench(AssemblyNode):
    """The car's front bench, its catch written with `when`."""

    slide = Driver(default=0.0, range=(-TRAVEL, TRAVEL), unit=Label('mm'))
    lift = Driver(default=0.0, range=(0.0, 1.0))
    lifts = State(default=0, dtype=int)

    lever = Lever()
    seat = Seat(travel=Prismatic(axis=(1, 0, 0), range=(
        Bound(lambda x, h: when(h >= 1, -TRAVEL, x), reads=(lift,)),
        Bound(lambda x, h: when(h >= 1, TRAVEL, x), reads=(lift,)))))

    (lift & lifts).commits(lifts, at=lifted, law=counted)

    slide.drives(seat.travel)
    lift.drives(lever.turn, ratio=22)


class IdiomBench(AssemblyNode):
    """The same bench with the car's own multiplication lines."""

    slide = Driver(default=0.0, range=(-TRAVEL, TRAVEL), unit=Label('mm'))
    lift = Driver(default=0.0, range=(0.0, 1.0))
    lifts = State(default=0, dtype=int)

    lever = Lever()
    seat = Seat(travel=Prismatic(axis=(1, 0, 0), range=(
        Bound(lambda x, h: x + (-TRAVEL - x) * (h >= 1), reads=(lift,)),
        Bound(lambda x, h: x + (TRAVEL - x) * (h >= 1), reads=(lift,)))))

    (lift & lifts).commits(lifts, at=lifted, law=counted)

    slide.drives(seat.travel)
    lift.drives(lever.turn, ratio=22)


class Glass(Solid2Node):
    """The dome lamp's glass."""

    color = DARK

    def render(self):
        return cube([12, 12, 6], center=True)


class Marker(Solid2Node):
    """A pointer whose turn is chosen over a phase driver."""

    def render(self):
        return cube([2, 10, 2], center=True)


class Lamp(AssemblyNode):
    """The dome lamp, its colour chosen with `when`."""

    switch = Driver(default=0.0, range=(0.0, 1.0))
    phase = Driver(default=0.0, range=(0.0, 1.0))
    glass = Glass()
    marker = Marker()

    def simulate(self):
        self.glass.color = when(self.switch > 0.5, LIT, DARK)
        self.marker.rotate(when(self.phase < 0.5, 90 * self.phase, 45),
                           [0, 0, 1])
        self.marker.translate([20, 0, 0])


class IdiomLamp(AssemblyNode):
    """The same lamp with `color_when` and the multiplication idiom."""

    switch = Driver(default=0.0, range=(0.0, 1.0))
    phase = Driver(default=0.0, range=(0.0, 1.0))
    glass = Glass()
    marker = Marker()

    def simulate(self):
        self.glass.color = color_when(self.switch > 0.5, on=LIT, off=DARK)
        self.marker.rotate(90 * self.phase * (self.phase < 0.5)
                           + 45 * (self.phase >= 0.5), [0, 0, 1])
        self.marker.translate([20, 0, 0])
