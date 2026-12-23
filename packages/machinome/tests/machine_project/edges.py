# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Surfaces a run ends exactly on, and the next run leaves.

Every level here stands on its surface where the wheel stands at 0.5, or
two inputs at a sum of 0.5, and is rounded: the value of the wheel next to
0.5 gives the level it gives at 0.5, so the surface is left a value or two
further on.

- `Departing` counts each time the wheel leaves a half homeward,
  `ceil(-wheel - 0.5)`, from -1 on it to 0 below it;
- `Touching` would count the wheel going past a half, `ceil(wheel - 0.5)`,
  0 on it and below it;
- `Sharing` counts as `Departing` does over the sum of two inputs, so that
  an event lands in the clock where both move;
- `Blowing` turns a fan ten degrees a second while the wheel is below a
  half, `wheel + 0.5 < 1`.
"""

from machinome.math import ceil
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, State

from .parts import Dial


def homeward(sources, targets):
    return lambda wheel, left: ceil(-wheel - .5)


def onward(sources, targets):
    return lambda wheel, left: ceil(wheel - .5)


def homeward_together(sources, targets):
    return lambda wheel, lever, left: ceil(-(wheel + lever) - .5)


def one_more(sources, targets):
    return lambda *values: values[-1] + 1


class Departing(AssemblyNode):
    wheel = Driver(default=0.0)
    left = State(default=0, dtype=int)

    (wheel & left).commits(left, at=homeward, law=one_more)


class Touching(AssemblyNode):
    wheel = Driver(default=0.0)
    left = State(default=0, dtype=int)

    (wheel & left).commits(left, at=onward, law=one_more)


class Sharing(AssemblyNode):
    wheel = Driver(default=0.0)
    lever = Driver(default=0.0)
    left = State(default=0, dtype=int)

    (wheel & lever & left).commits(left, at=homeward_together, law=one_more)


def blown(sources, target):
    return lambda wheel: 10 * (wheel + .5 < 1)


class Blowing(AssemblyNode):
    wheel = Driver(default=0.0)
    fan = Dial()

    wheel.drives(fan.turn, rate=blown)
