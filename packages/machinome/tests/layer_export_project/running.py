# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""`Rig`: a machine with a state and controls, cut for the layer `grip`.

    Rig
    |-- arm        a revolute joint about z; holds cover (no layer) and
    |   |          hand (GRIP, exactly one operation, a translation)
    |   `-- hand   holds finger and palm
    `-- carriage   a prismatic joint; holds cap (no layer) and sled (GRIP,
        |          operations)
        `-- sled   holds runner and stop

Three controls: a `Turn` on `arm.hand.finger` against `crank` (its joint,
`arm`, is inferred), a `Slide` on `carriage.sled.runner` against `feed` (its
joint, `carriage`, publishes a span), and a `Button` on `arm.cover`. For
`grip`, `arm` and `carriage` each hold one group and each is the joint of a
kept control, so neither is joined to the group below it.
"""

from solid2 import cube

from machinome.layers import Layer
from machinome.motion.joints import Prismatic, Revolute
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.math import floor
from machinome.simulation import (Button, Driver, Instruction, Slide, State,
                                  Turn)
from machinome.units.label import Label

GRIP = Layer('grip', label='Grip')


class Cover(Solid2Node):
    def render(self):
        return cube([12, 12, 2], center=True)


class Finger(Solid2Node):
    def render(self):
        return cube([2, 8, 2], center=True)


class Palm(Solid2Node):
    def render(self):
        return cube([6, 6, 2], center=True)


class Cap(Solid2Node):
    def render(self):
        return cube([10, 10, 2], center=True)


class Runner(Solid2Node):
    def render(self):
        return cube([8, 2, 2], center=True)


class Stop(Solid2Node):
    def render(self):
        return cube([2, 2, 4], center=True)


class Hand(AssemblyNode):
    layers = GRIP

    finger = Finger()
    palm = Palm()


class Arm(AssemblyNode):
    turn = Revolute(axis=(0, 0, 1))

    cover = Cover()
    hand = Hand()

    def render(self):
        self.hand.translate((10, 0, 0))


class Sled(AssemblyNode):
    layers = GRIP

    runner = Runner()
    stop = Stop()


class Carriage(AssemblyNode):
    travel = Prismatic(axis=(1, 0, 0))

    cap = Cap()
    sled = Sled()

    def render(self):
        self.sled.translate((0, 5, 0))
        self.sled.rotate(10, (0, 0, 1))


def whole_turns(sources, targets):
    return lambda crank, swings: floor(crank)


def one_more(sources, targets):
    return lambda crank, swings: swings + 1


class Rig(AssemblyNode):

    crank = Driver(default=0., unit=Label('turn'))
    feed = Driver(default=0., unit=Label('mm'))
    swings = State(default=0, dtype=int)

    arm = Arm()
    carriage = Carriage()

    crank.drives(arm.turn, ratio=360.)
    feed.drives(carriage.travel, ratio=1.)
    (crank & swings).commits(swings, at=whole_turns, law=one_more)

    instructions = {
        'Swing': Instruction(by={'crank': 1.}, duration=1.),
    }
    controls = {
        'swing': Button(arm.cover, 'Swing'),
        'turn arm': Turn(arm.hand.finger, crank),
        'slide carriage': Slide(carriage.sled.runner, feed),
    }

    def render(self):
        self.carriage.translate((0, 30, 0))
