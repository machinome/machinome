# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Stops a rounding would lose: a bound a unit in the last place short of
where its path ends, a bound flat at its limit up to a kink, and several
bounds met at one instant.

- `LiftedLever` and `PairedLevers` carry a slide to a target its bound
  stands one or two units in the last place short of;
- `SummedSlide` places a slide at the sum of two inputs, its bound one
  unit in the last place short of the sum of `SUMMED_TARGETS`;
- `Seated` and `Pinned` stand on a bound that is flat at its limit until
  a ring has turned `PLAY` degrees either way, and rises from there;
- `SeatedByTwo` and `PinnedByTwo` are the same with the ring's turn the
  sum of two inputs, so that two signals move the level together;
- `levers`, `shared`, `beside` and `Latches` are machines whose inputs
  meet bounds of their own at one instant: two inputs on a slide each,
  one that shares a second slide with another, one beside a slide two
  others move, and two that place no part.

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


def bounded(way, limit):
    """The range of a slide that moves `way` until it has gone `limit`."""
    return (None, limit) if way > 0.0 else (-limit, None)


def levers(rests, limits, way=1.0):
    """Two slides, each carried `way` by an input of its own from its rest
    to a bound of its own; one whose limit is `None` has no bound."""
    first, second = [None if limit is None else bounded(way, limit)
                     for limit in limits]

    class Levers(AssemblyNode):
        ring = Driver(default=way * rests[0], unit=Label('mm'))
        sleeve = Driver(default=way * rests[1], unit=Label('mm'))
        one = Slide(travel=Prismatic(axis=(0, 0, 1), range=first))
        two = Slide(travel=Prismatic(axis=(0, 0, 1), range=second))
        ring.drives(one.travel)
        sleeve.drives(two.travel)

    return Levers


def ahead(sources, target):
    """How far the sleeve stands ahead of the ring."""
    return lambda ring, sleeve: sleeve - ring


def behind(sources, target):
    """How far the ring stands ahead of the sleeve."""
    return lambda ring, sleeve: ring - sleeve


def lacking(kink):
    """The ring's travel, less what the sleeve still lacks of `kink`: past
    it the sleeve places nothing."""
    return lambda sources, target: (
        lambda ring, sleeve: ring + sym_min(0.0, sleeve - kink))


def shared(rests, limits, law, way=1.0):
    """A slide the ring carries alone and one the ring and the sleeve
    place together by `law`, each to a bound of its own."""
    first, second = [bounded(way, limit) for limit in limits]

    class Shared(AssemblyNode):
        ring = Driver(default=way * rests[0], unit=Label('mm'))
        sleeve = Driver(default=way * rests[1], unit=Label('mm'))
        one = Slide(travel=Prismatic(axis=(0, 0, 1), range=first))
        two = Slide(travel=Prismatic(axis=(0, 0, 1), range=second))
        ring.drives(one.travel)
        (ring & sleeve).drives(two.travel, law=law)

    return Shared


def beside(rests, limits, way=1.0):
    """A slide one input carries alone, and one placed at the sum of two
    others, each to a bound of its own."""
    first, second = [bounded(way, limit) for limit in limits]

    class Beside(AssemblyNode):
        lift = Driver(default=way * rests[0], unit=Label('mm'))
        ring = Driver(default=way * rests[1], unit=Label('mm'))
        sleeve = Driver(default=way * rests[2], unit=Label('mm'))
        one = Slide(travel=Prismatic(axis=(0, 0, 1), range=first))
        two = Slide(travel=Prismatic(axis=(0, 0, 1), range=second))
        lift.drives(one.travel)
        (ring & sleeve).drives(two.travel, law=together)

    return Beside


#: Two levers whose bounds are met half way, each the nearest number to
#: where its lever stands at half its path.
HalfwayLevers = levers((-1.0, -1.8), (2.85, 3.1999999999999997))

#: The same lever twice, its travel to `SHORT` the whole of its travel to
#: `TARGET` as a rounded fraction.
TwinLevers = levers((LEVER_REST, LEVER_REST), (SHORT, SHORT))

#: Where the levers of `LateLevers` and of `LeverAndFree` rest and where
#: they are sent, in millimetres: each bound is the last number short of
#: its lever's target, and the second lever of `LeverAndFree` has none.
LATE_RESTS = (-9.0, -2.9)
LATE_TARGETS = (3.4, 3.1)
LateLevers = levers(LATE_RESTS, [math.nextafter(to, -math.inf)
                                 for to in LATE_TARGETS])
LeverAndFree = levers(LATE_RESTS, (math.nextafter(LATE_TARGETS[0],
                                                  -math.inf), None))

#: The ring to a bound of its own and, at the same instant half way, the
#: two together to theirs: their sum, how far the ring leads, and how far
#: the sleeve does, which rests against the ring from the start.
SummedLevers = shared((-2.6, -7.1), (2.5, 1.6500000000000001), together)
LeadingLevers = shared((-2.9, -0.4), (2.45, 1.3499999999999999), behind)
RestingLevers = shared((-7.9, -7.9), (-0.3, 0.0), ahead)

#: Where the three inputs of `LiftBesideTwo` rest and where they are sent,
#: in millimetres: each bound is the last number short of where its slide
#: is sent.
BESIDE_RESTS = (-8.8, -0.3, -7.2)
BESIDE_TARGETS = (8.1, 1.2, 4.5)
LiftBesideTwo = beside(BESIDE_RESTS, (
    math.nextafter(BESIDE_TARGETS[0], -math.inf),
    math.nextafter(BESIDE_TARGETS[1] + BESIDE_TARGETS[2], -math.inf)))


def closing(travel, latch):
    """A range of 5 mm, closed by a latch as far as it is pushed."""
    return 5.0 - latch


class Latches(AssemblyNode):
    """Two latches, which place no part, so that a signal of no duration
    may push them, each closing the range a slide of its own stands 3 mm
    into: each is stopped at 2 mm."""

    left = Driver(default=0.0, unit=Label('mm'))
    right = Driver(default=0.0, unit=Label('mm'))
    near = Driver(default=3.0, unit=Label('mm'))
    far = Driver(default=3.0, unit=Label('mm'))
    one = Slide(travel=Prismatic(axis=(0, 0, 1), range=(
        None, Bound(closing, reads=(left,)))))
    two = Slide(travel=Prismatic(axis=(0, 0, 1), range=(
        None, Bound(closing, reads=(right,)))))
    near.drives(one.travel)
    far.drives(two.travel)
