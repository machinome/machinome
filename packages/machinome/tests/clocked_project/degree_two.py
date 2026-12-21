# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Levels of degree two along a run's path: two names that move
together, multiplied.

- `Bilinear` counts `floor(a * time)`: straight in `a` alone and in the
  clock alone, of degree two while `a` is signalled and the clock runs;
- `Product` places a slide at `a * b / 10` and ranges it to `50`: its
  bound's level is of degree two while both are signalled;
- `Cubic` counts `floor(a * b * time)`: of degree two while one input
  moves with the clock, and of degree three when both do;
- `SteppedProduct` places a slide at `10 * floor(a * b / 100)` and ranges
  it to `50`: its bound's level jumps, and the jump's argument is of
  degree two while both inputs are signalled.

Every expected value in the tests is computed by hand.
"""

from machinome.math import floor
from machinome.motion.joints import Prismatic
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, State

from .parts import Dial, Slide


def bilinear(sources, targets):
    return lambda a, time, hits: floor(a * time)


def bumped(sources, targets):
    return lambda a, time, hits: hits + 1


class Bilinear(AssemblyNode):
    """A count of `a * time`, the time read off a timer's arbor a motor
    turns one degree a second from the moment the machine is built."""

    on = Driver(default=1.0, range=(0, 1))
    a = Driver(default=0.0)
    hits = State(default=0, dtype=int)

    timer = Dial()
    dial = Dial()

    on.drives(timer.turn, rate=1)
    (a & timer.turn & hits).commits(hits, at=bilinear, law=bumped)

    a.drives(dial.turn)


def tenth_of_the_product(sources, target):
    return lambda a, b: a * b / 10


def thousands(sources, targets):
    return lambda a, count: floor(a / 1000)


def counted(sources, targets):
    return lambda a, count: count + 1


class Product(AssemblyNode):
    """A slide placed at a tenth of the product of two inputs, stopped at
    fifty; and a count of `a`'s thousands, which no test reaches, so the
    machine has a `State`."""

    a = Driver(default=0.0)
    b = Driver(default=0.0)
    count = State(default=0, dtype=int)

    slide = Slide(travel=Prismatic(axis=(1, 0, 0), range=(None, 50.0)))

    (a & b).drives(slide.travel, law=tenth_of_the_product)
    (a & count).commits(count, at=thousands, law=counted)


def cubic(sources, targets):
    return lambda a, b, time, hits: floor(a * b * time)


def bumped_cubic(sources, targets):
    return lambda a, b, time, hits: hits + 1


class Cubic(AssemblyNode):
    """A count of `a * b * time`, the time read as `Bilinear` reads it."""

    on = Driver(default=1.0, range=(0, 1))
    a = Driver(default=1.0)
    b = Driver(default=1.0)
    hits = State(default=0, dtype=int)

    timer = Dial()
    dial = Dial()

    on.drives(timer.turn, rate=1)
    (a & b & timer.turn & hits).commits(hits, at=cubic, law=bumped_cubic)

    a.drives(dial.turn)


def stepped_product(sources, target):
    return lambda a, b: 10 * floor(a * b / 100)


class SteppedProduct(AssemblyNode):
    """A slide placed in steps of ten by the hundreds of the product of
    two inputs, stopped at fifty; and the count of `a`'s thousands that
    gives the machine its `State`."""

    a = Driver(default=0.0)
    b = Driver(default=0.0)
    count = State(default=0, dtype=int)

    slide = Slide(travel=Prismatic(axis=(1, 0, 0), range=(None, 50.0)))

    (a & b).drives(slide.travel, law=stepped_product)
    (a & count).commits(count, at=thousands, law=counted)
