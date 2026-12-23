# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Stops a rounding would lose: a bound a unit in the last place short of
where its path ends, and a bound flat at its limit up to a kink.

- `LiftedLever` and `PairedLevers` carry a slide to a target its bound
  stands one or two units in the last place short of;
- `SummedSlide` places a slide at the sum of two inputs, its bound one
  unit in the last place short of the sum of `SUMMED_TARGETS`;
- `Seated` and `Pinned` stand on a bound that is flat at its limit until
  a ring has turned `PLAY` degrees either way, and rises from there;
- `SeatedByTwo` and `PinnedByTwo` are the same with the ring's turn the
  sum of two inputs, so that two signals move the level together.

Every expected value in the tests is computed by hand.
"""

import math

from machinome.math import abs as sym_abs, max as sym_max, min as sym_min
from machinome.motion.joints import Bound, Prismatic
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver
from machinome.units.label import Label

from .parts import Dial, Plate, Slide


#: Where a lever is sent, in millimetres, and the bounds a law may
#: compute for it: the last numbers short of the target, one and two
#: units in the last place away.
TARGET = 3.9075
SHORT = math.nextafter(TARGET, 0.0)
SHORTER = math.nextafter(SHORT, 0.0)

#: Where the lever rests: far enough from the target that the travel to
#: `SHORT`, divided by the travel to `TARGET`, rounds to 1.
LEVER_REST = -4.9425


def lever(low, high, rest=LEVER_REST):
    """A lever one input carries along one ranged joint, resting at
    `rest`."""

    class Lever(AssemblyNode):
        height = Driver(default=rest, unit=Label('mm'))
        slide = Slide(travel=Prismatic(axis=(0, 0, 1), range=(low, high)))
        height.drives(slide.travel)

    return Lever


def paired(first, second):
    """One input carrying two slides, each stopped by a high bound of
    its own."""

    class Paired(AssemblyNode):
        height = Driver(default=LEVER_REST, unit=Label('mm'))
        front = Slide(travel=Prismatic(axis=(0, 0, 1), range=(None, first)))
        back = Slide(travel=Prismatic(axis=(0, 0, 1), range=(None, second)))
        height.drives(front.travel)
        height.drives(back.travel)

    return Paired


#: The farther bound declared first, so that the order of declaration
#: does not give the nearer.
PairedLevers = paired(SHORT, SHORTER)


class LiftedLever(AssemblyNode):
    """A lever and a plate, each carried by an input of its own: the
    plate's stop breaks the lever's path where its instant falls."""

    height = Driver(default=LEVER_REST, unit=Label('mm'))
    lift = Driver(default=0.0, unit=Label('mm'))
    slide = Slide(travel=Prismatic(axis=(0, 0, 1), range=(None, SHORT)))
    plate = Plate(lift=Prismatic(axis=(0, 0, 1), range=(None, 9)))
    height.drives(slide.travel)
    lift.drives(plate.lift)


def together(sources, target):
    """The sum of two inputs, which two signals move together."""
    return lambda ring, sleeve: ring + sleeve


#: Where the two inputs of `SummedSlide` rest and where they are sent,
#: in millimetres.
SUMMED_RESTS = (-3.1811, -7.6438)
SUMMED_TARGETS = (4.5534, 2.7118)


def summed(rests, low, high):
    """A slide placed at the sum of two inputs resting at `rests`, along
    one ranged joint."""

    class Summed(AssemblyNode):
        ring = Driver(default=rests[0], unit=Label('mm'))
        sleeve = Driver(default=rests[1], unit=Label('mm'))
        slide = Slide(travel=Prismatic(axis=(0, 0, 1), range=(low, high)))
        (ring & sleeve).drives(slide.travel, law=together)

    return Summed


SummedSlide = summed(SUMMED_RESTS, None,
                     math.nextafter(sum(SUMMED_TARGETS), -math.inf))


#: A ring's play either way from its seat, in degrees, before a pin
#: meets the frame; where the carriage's low bound stands along that
#: play, in millimetres; and how much it rises per degree past it.
PLAY = 1.95
SEAT = 2.0
RISE = 4.0

#: How long the narrow pin of `Pinned` is, and where its wall stands.
PIN = 0.01
WALL = 2.5


def seated(travel, turn):
    """Flat at `SEAT` along the play, rising from there, and rising twice
    as fast from twice the play on."""
    return (SEAT + RISE * sym_max(0.0, sym_abs(turn) - PLAY)
            + RISE * sym_max(0.0, sym_abs(turn) - 2 * PLAY))


def pinned(travel, turn):
    """Flat at `SEAT` along the play, rising and falling back within
    `PIN` degrees, and rising for good at `WALL`."""
    return (SEAT + RISE * sym_max(0.0, sym_min(
        sym_abs(turn) - PLAY, PLAY + PIN - sym_abs(turn)))
            + RISE * sym_max(0.0, sym_abs(turn) - WALL))


class Seated(AssemblyNode):
    """A carriage standing on its low bound, and a ring that turns
    `PLAY` degrees either way before that bound rises: a level flat at
    its limit up to a kink, rising from there, and rising twice as fast
    from twice the play on."""

    ring = Driver(default=0.0, unit=Label('deg'))
    lift = Driver(default=SEAT, unit=Label('mm'))
    dial = Dial()
    carriage = Slide(travel=Prismatic(axis=(0, 0, 1), range=(
        Bound(seated, reads=(dial.turn,)), None)))
    ring.drives(dial.turn)
    lift.drives(carriage.travel)


class Pinned(AssemblyNode):
    """`Seated` with a narrow pin at the end of the play and a wall
    behind it: the bound rises and falls back within `PIN` degrees, and
    rises for good at `WALL`."""

    ring = Driver(default=0.0, unit=Label('deg'))
    lift = Driver(default=SEAT, unit=Label('mm'))
    dial = Dial()
    carriage = Slide(travel=Prismatic(axis=(0, 0, 1), range=(
        Bound(pinned, reads=(dial.turn,)), None)))
    ring.drives(dial.turn)
    lift.drives(carriage.travel)


class SeatedByTwo(AssemblyNode):
    """`Seated` with its dial turned by the ring and the sleeve
    together."""

    ring = Driver(default=0.0, unit=Label('deg'))
    sleeve = Driver(default=0.0, unit=Label('deg'))
    lift = Driver(default=SEAT, unit=Label('mm'))
    dial = Dial()
    carriage = Slide(travel=Prismatic(axis=(0, 0, 1), range=(
        Bound(seated, reads=(dial.turn,)), None)))
    (ring & sleeve).drives(dial.turn, law=together)
    lift.drives(carriage.travel)


class PinnedByTwo(AssemblyNode):
    """`Pinned` with its dial turned by the ring and the sleeve
    together."""

    ring = Driver(default=0.0, unit=Label('deg'))
    sleeve = Driver(default=0.0, unit=Label('deg'))
    lift = Driver(default=SEAT, unit=Label('mm'))
    dial = Dial()
    carriage = Slide(travel=Prismatic(axis=(0, 0, 1), range=(
        Bound(pinned, reads=(dial.turn,)), None)))
    (ring & sleeve).drives(dial.turn, law=together)
    lift.drives(carriage.travel)
