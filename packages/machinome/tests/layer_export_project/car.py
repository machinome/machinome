# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""`Car`: a machine with a `State` whose braking parts are the one layer exported.

The tree, written out so that a test can name every path of it:

    Car
    |-- body            operations; holds shell (TRIM, a colour choice over
    |                   the state) and glass (no layer)
    |-- spoiler         a part on no layer, carrying a marking
    `-- chassis         operations; the root's only child holding a BRAKES part
        |-- front       WHEELS, operations; holds bumper (no layer) and two
        |   |           corners, left and right
        |   |-- left    operations reading `steer`; holds tyre (WHEELS) and
        |   |           upright (operations), which holds only knuckle
        |   |           (operations, a set colour), which holds only brake
        |   |           (BRAKES, operations reading `pedal`; holds drum, with
        |   |           a marking, and shoe)
        |   `-- right   the same, its brake declaring a colour of its own and
        |               its drum no marking
        |-- pedal_box   BRAKES; holds one part, pedal_arm
        |-- services    no layer, operations; holds pipe (BRAKES) and hose
        `-- hollow      EMPTY; an assembly that publishes no part

`AppCar` is the same machine declaring its own app.
"""

import cadquery as cq
from solid2 import cube

from machinome.app import App
from machinome.color import color_when
from machinome.node.assembly import AssemblyNode
from machinome.node.cadquery import CadQueryNode
from machinome.node.markings import Flat, Marking, Svg
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver, Instruction, State

from .layers import BRAKES, EMPTY, TRIM, WHEELS

OFF = '#e5dfce'
ON = '#ffd978'


class Shell(Solid2Node):
    layers = TRIM

    def render(self):
        return cube([20, 10, 4], center=True)


class Glass(Solid2Node):
    def render(self):
        return cube([18, 8, 2], center=True)


class Spoiler(CadQueryNode):
    """A part on no layer wearing a marking: its artifact is never copied
    into a one-layer export of `brakes`."""

    badge = Marking(
        Svg('label.svg'),
        Flat(at=(0.0, 0.0, 0.5), normal=(0, 0, 1), x_axis=(1, 0, 0)),
        color='#FFFFFF',
    )

    def render(self):
        return cq.Workplane('XY').box(10, 4, 1)


class Bumper(Solid2Node):
    def render(self):
        return cube([22, 2, 2], center=True)


class Tyre(Solid2Node):
    layers = WHEELS

    def render(self):
        return cube([8, 3, 8], center=True)


class MarkedDrum(CadQueryNode):
    """A drum wearing a marking: its artifact is copied into a one-layer
    export of `brakes`."""

    mark = Marking(
        Svg('label.svg'),
        Flat(at=(0.0, 0.0, 1.0), normal=(0, 0, 1), x_axis=(1, 0, 0)),
        color='#FFFFFF',
    )

    def render(self):
        return cq.Workplane('XY').box(4, 4, 2)


class Drum(Solid2Node):
    def render(self):
        return cube([4, 4, 1.8], center=True)


class Shoe(Solid2Node):
    def render(self):
        return cube([1, 3, 1], center=True)


class PedalArm(Solid2Node):
    def render(self):
        return cube([2, 2, 9], center=True)


class Pipe(Solid2Node):
    layers = BRAKES

    def render(self):
        return cube([1, 1, 12], center=True)


class Hose(Solid2Node):
    def render(self):
        return cube([1.5, 1.5, 12], center=True)


class Body(AssemblyNode):
    shell = Shell()
    glass = Glass()


class LeftBrake(AssemblyNode):
    layers = BRAKES

    drum = MarkedDrum()
    shoe = Shoe()


class RightBrake(AssemblyNode):
    layers = BRAKES
    color = '#aa2222'

    drum = Drum()
    shoe = Shoe()


class LeftKnuckle(AssemblyNode):
    color = '#334455'

    brake = LeftBrake()


class RightKnuckle(AssemblyNode):
    color = '#334455'

    brake = RightBrake()


class LeftUpright(AssemblyNode):
    knuckle = LeftKnuckle()


class RightUpright(AssemblyNode):
    knuckle = RightKnuckle()


class LeftCorner(AssemblyNode):
    tyre = Tyre()
    upright = LeftUpright()


class RightCorner(AssemblyNode):
    tyre = Tyre()
    upright = RightUpright()


class Front(AssemblyNode):
    layers = WHEELS

    bumper = Bumper()
    left = LeftCorner()
    right = RightCorner()


class PedalBox(AssemblyNode):
    layers = BRAKES

    pedal_arm = PedalArm()


class Services(AssemblyNode):
    pipe = Pipe()
    hose = Hose()


class Hollow(AssemblyNode):
    """An assembly on a layer that publishes no part."""

    layers = EMPTY

    def render(self):
        return []


class Chassis(AssemblyNode):
    front = Front()
    pedal_box = PedalBox()
    services = Services()
    hollow = Hollow()


class Car(AssemblyNode):
    pedal = Driver(default=2., range=(0., 10.))
    steer = Driver(default=0., range=(-30., 30.))
    count = State(default=0, dtype=int)
    (pedal & count).commits(
        count,
        at=lambda sources, targets: lambda pedal, count: pedal > 5.,
        law=lambda sources, targets: lambda pedal, count: count + 1)

    instructions = {'Brake': Instruction({'pedal': 8.}, duration=.5)}

    body = Body()
    spoiler = Spoiler()
    chassis = Chassis()

    def simulate(self):
        self.body.translate((0, 0, 10))
        self.body.rotate(self.steer * .1, (0, 0, 1))
        self.body.shell.color = color_when(self.count > 0, on=ON, off=OFF)
        self.spoiler.translate((0, -30, 10))
        self.chassis.translate((0, 0, 5))
        self.chassis.rotate(15, (0, 0, 1))
        front = self.chassis.front
        front.translate((30, 0, 0))
        for corner, side in ((front.left, 1), (front.right, -1)):
            corner.translate((0, side * 12, 0))
            corner.rotate(self.steer, (0, 0, 1))
            corner.upright.translate((0, 0, 2))
            corner.upright.knuckle.translate((0, 1, 0))
            corner.upright.knuckle.brake.rotate(self.pedal * 3, (1, 0, 0))
        self.chassis.pedal_box.translate((-10, 0, 0))
        self.chassis.pedal_box.pedal_arm.rotate(self.pedal * 2, (0, 1, 0))
        self.chassis.services.translate((0, 0, -8))


class AppCar(Car):
    """The machine, declaring its own app."""

    app = App('app/index.tsx')
