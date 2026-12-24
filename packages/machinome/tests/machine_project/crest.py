# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A lever that lets a nut fall on its thread, both events at one place.

Past `CREST` the lever has `pressed` the nut, which then falls at `FALL`,
carried by a motor, until it has caught up with the lever: `seated`. At
`CREST` itself nothing is left to fall, so the second event comes as soon
as the first has fired, at the same instant within its rounding. The first
is landed in the lever and the second, which reads the lever and the nut's
fall, in the clock.
"""

from machinome.simulation import Driver, State
from machinome.node.assembly import AssemblyNode

from .parts import Dial

CREST = 0.024
SWING = 46.0
FALL = 460.0


def beyond(sources, targets):
    return lambda lever, pressed, seated: lever > CREST


def caught_up(sources, targets):
    return lambda lever, drop, pressed, seated: (
        SWING * (lever - CREST) + drop <= 0)


def pressing(sources, targets):
    return lambda lever, pressed, seated: ((lever > CREST) * 1.0, seated)


def seating(sources, targets):
    return lambda lever, drop, pressed, seated: (
        (lever > CREST) * 1.0, (lever > CREST) * 1.0)


def falling(sources, targets):
    return lambda pressed, seated: -FALL * pressed * (1 - seated)


class HalfNut(AssemblyNode):
    lever = Driver(default=0.0, range=(0, 1))
    pressed = State(default=0.0)
    seated = State(default=0.0)

    nut = Dial()

    (pressed & seated).drives(nut.turn, rate=falling)
    (lever & pressed & seated).commits((pressed, seated), at=beyond,
                                       law=pressing)
    (lever & nut.turn & pressed & seated).commits((pressed, seated),
                                                  at=caught_up, law=seating)
