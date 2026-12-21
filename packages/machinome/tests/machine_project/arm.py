# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A machine with NO `State`: a small arm posed by its drivers.

The shape of the catalogue's robots: a base that turns, a shoulder that
pitches, a jaw that slides, every joint driven straight from a driver,
two of them ranged. Nothing is committed and nothing reads the clock, so
a run on it does no work but its poses.
"""

from machinome.math import sin
from machinome.motion.joints import Prismatic, Revolute
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Instruction
from machinome.units.label import Label

from .parts import Dial, Slide


class Arm(AssemblyNode):
    """`yaw` turns the base within 90 degrees either way, `pitch` the
    shoulder at half its travel within 45, and `grip` the jaw, which has
    no range."""

    yaw = Driver(default=0.0, unit=Label('deg'))
    pitch = Driver(default=0.0, unit=Label('deg'))
    grip = Driver(default=0.0, unit=Label('mm'))

    base = Dial(turn=Revolute(axis=(0, 0, 1), range=(-90, 90)))
    shoulder = Dial(turn=Revolute(axis=(1, 0, 0), range=(-45, 45)))
    jaw = Slide(travel=Prismatic(axis=(1, 0, 0)))

    yaw.drives(base.turn)
    pitch.drives(shoulder.turn, ratio=0.5)
    grip.drives(jaw.travel)

    instructions = {
        'Home': Instruction({'yaw': 0.0}, duration=2.0),
        'Open': Instruction(by={'grip': 5.0}, duration=0.5),
    }

    def render(self):
        self.shoulder.translate([0.0, 0.0, 20.0])
        self.jaw.translate([0.0, 0.0, 40.0])


##############################################
# Ranges the engine cannot follow along a path


def reached(source, target):
    """An elbow placed by a law curved in its input: sixty degrees times
    the sine of the reach, the shape of an arm's inverse kinematics."""
    return lambda reach: 60 * sin(reach)


class HandArm(AssemblyNode):
    """A wrist the model positions by its own code, at twice the reach,
    within 0 to 90 degrees."""

    reach = Driver(default=0.0, unit=Label('deg'))

    wrist = Dial(turn=Revolute(axis=(0, 0, 1), range=(0, 90)))

    def simulate(self):
        self.wrist.turn = 2 * self.reach


class CurvedArm(AssemblyNode):
    """An elbow positioned through a law curved in its input, within 45
    degrees either way, beside the arm's base, which the engine can
    follow and stops at 90."""

    reach = Driver(default=0.0, unit=Label('deg'))
    yaw = Driver(default=0.0, unit=Label('deg'))

    elbow = Dial(turn=Revolute(axis=(0, 0, 1), range=(-45, 45)))
    base = Dial(turn=Revolute(axis=(0, 0, 1), range=(-90, 90)))

    reach.drives(elbow.turn, law=reached)
    yaw.drives(base.turn)
