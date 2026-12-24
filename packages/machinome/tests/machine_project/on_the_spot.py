# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A limit that comes to stand exactly where the part is.

A crank turns a wheel, and a choice sets how far the wheel may turn: short
of 1 there is no limit, and from 1 on it stands `TURN * (choice - 1)`
degrees from the wheel's rest. Where the choice passes 1 the limit comes to
stand on the wheel itself, which rests there, and goes on past it: the
wheel is at its limit and never beyond it, so the choice goes where it is
sent.

- `limited` is that machine, with the limit `off` degrees from the wheel
  where the choice passes 1: on it (`OnTheSpot`), before it, where the
  wheel is truly past its limit, or beyond it;
- `LimitedByTwo` places a gauge at the sum of two inputs, whose limit the
  wheel reads, so that two signals move it together;
- `LimitedByProduct` opens its limit by the product of two inputs, a level
  of degree two along their path;
- `Gated` closes its limit again over a thousandth of the choice's way: a
  stop further on, which the one on the spot must not hide.

Every expected value in the tests is computed by hand.
"""

from machinome.motion.joints import Bound, Revolute
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver

from .parts import Dial


#: How far the limit goes for each unit of the choice, in degrees, and
#: where it stands while there is none.
TURN = 360.0
FREE = 1e8

#: Where the gate of `Gated` closes and where it opens again.
GATE = (2.2, 2.201)


def from_one(off):
    """No limit short of 1; from there on, `off` degrees from the wheel's
    rest and `TURN` further for each unit past it."""
    return lambda turn, choice: (
        (TURN * (choice - 1) + off) * (choice >= 1)
        + FREE * (1 - (choice >= 1)))


def limited(off=0.0, rest=0.0):
    """The wheel and its limit, the choice resting at `rest`."""

    class Limited(AssemblyNode):
        crank = Driver(default=0.0)
        choice = Driver(default=rest)
        wheel = Dial(turn=Revolute(axis=(0, 0, 1), range=(
            None, Bound(from_one(off), reads=(choice,)))))
        crank.drives(wheel.turn)

    return Limited


OnTheSpot = limited()


def together(sources, target):
    """The sum of two inputs, which two signals move together."""
    return lambda choice, second: choice + second


class LimitedByTwo(AssemblyNode):
    """The limit read from a gauge two inputs place together."""

    crank = Driver(default=0.0)
    choice = Driver(default=0.0)
    second = Driver(default=0.0)
    gauge = Dial()
    wheel = Dial(turn=Revolute(axis=(0, 0, 1), range=(
        None, Bound(from_one(0.0), reads=(gauge.turn,)))))
    (choice & second).drives(gauge.turn, law=together)
    crank.drives(wheel.turn)


def by_product(turn, choice, second):
    """`from_one` with `second` in place of `TURN`."""
    return (second * (choice - 1) * (choice >= 1)
            + FREE * (1 - (choice >= 1)))


class LimitedByProduct(AssemblyNode):
    """The limit goes `second` degrees for each unit of the choice past
    1, both on their way together."""

    crank = Driver(default=0.0)
    choice = Driver(default=0.0)
    second = Driver(default=5.0)
    wheel = Dial(turn=Revolute(axis=(0, 0, 1), range=(
        None, Bound(by_product, reads=(choice, second)))))
    crank.drives(wheel.turn)


def gated(turn, choice):
    """`from_one`, closed a degree before the wheel within `GATE`."""
    shut = (choice >= GATE[0]) * (choice < GATE[1])
    return from_one(0.0)(turn, choice) * (1 - shut) - shut


class Gated(AssemblyNode):
    """The limit on the spot at 1, and a gate further on."""

    crank = Driver(default=0.0)
    choice = Driver(default=0.0)
    wheel = Dial(turn=Revolute(axis=(0, 0, 1), range=(
        None, Bound(gated, reads=(choice,)))))
    crank.drives(wheel.turn)
