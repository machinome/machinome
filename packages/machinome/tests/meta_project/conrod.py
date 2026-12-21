# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome import math as snmath
from machinome.motion.joints import Revolute
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver

from .parts import Cube

R = 1.0
L = 4.0


class Crank(Cube):
    """The crank: a part turning about Z."""

    turn = Revolute(axis=(0, 0, 1))


class Rod(Cube):
    """The rod, swinging about the crank's axis two units away."""

    swing = Revolute(axis=(0, 0, 1), at=(-2.0, 0.0, 0.0))


def standing_at(sources, target):
    """The crank stands where the `crank` input puts it..."""
    return lambda angle, on: angle


def one_turn_a_second(sources, target):
    """...and turns one turn a second while `on` is."""
    return lambda angle, on: 360.0 * on


def conrod_angle(sources, target):
    """The classic slider-crank conrod angle."""
    return lambda theta: snmath.asin((R / L) * snmath.sin(theta))


class Conrod(AssemblyNode):
    """Green fixture for genuinely non-linear kinematics (skill-repo
    improvements.md #19): the classic slider-crank conrod angle,
    swing = asin((r/l) * sin(theta)), theta the crank's angle.

    The crank stands at the `crank` input and a motor turns it one turn
    a second from the moment the machine is built, so theta is the
    input plus 360 degrees a second. The rod's swing is a law of the
    crank's angle: numeric under set_keyframe() (tests), and symbolic
    in the document's walk, where `crank` is a symbol. A plain
    math.asin(...) call raises TypeError the moment it touches a
    symbolic value -- the first non-linear mechanism kills `machinome
    develop`. machinome.math must compute the correct numeric swing
    under set_keyframe AND build the equivalent OpenSCAD asin(...)
    expression, unevaluated, when the input is symbolic.

    r=1, l=4: the crank sweeps a full revolution a second; the rod's
    swing angle is a genuine asin, never linearizable away.
    """

    r = R
    l = L

    on = Driver(default=1.0, range=(0, 1))
    crank = Driver(default=0.0)

    wheel = Crank()
    rod = Rod()

    (crank & on).drives(wheel.turn, law=standing_at, rate=one_turn_a_second)
    wheel.turn.drives(rod.swing, law=conrod_angle)

    def render(self):
        self.rod.translate([2, 0, 0])
