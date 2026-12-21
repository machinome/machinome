# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The PENDULUM fixtures: a machine that moves as time passes, with
memory.

A clock moves because gravity pulls its weight: `gravity` is a driver
that is on from the moment the machine is built, and it turns the
weight's wheel by `rate=`, one degree a second, so the wheel's angle IS
the elapsed seconds. The bob's swing is a law of that angle, and a count
beside it is written when the pendulum's phase -- an expression of the
wheel's angle -- crosses its release. An event on a motor's part is
located in the clock, as every event is.

Every expected value in the tests is computed BY HAND. The levels below
are never called to produce one.

- the swing is written `A * sin(360 * a / T)`, because
  `machinome.math.sin` takes DEGREES;
- `A` is the bob's amplitude in degrees and `T` its period in seconds,
  so the release level `floor((a + T / 4) / (T / 2))` rises at
  `a = T/4 + k * T/2` -- the swing's own extremes, TWICE per period,
  where an escapement releases.
"""

from solid2 import cube, cylinder

from machinome.math import floor, sin
from machinome.motion.joints import Prismatic, Revolute
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver, State
from machinome.units.label import Label


#: The pendulum's period, in seconds. Exactly representable, and chosen
#: so every release instant a test names is an exact float.
T = 2.0

#: The bob's amplitude, in degrees.
A = 12.0

#: The first release, in seconds: a quarter period in, where the swing
#: reaches its extreme. Releases follow every `T / 2` from there.
FIRST = T / 4

#: The whole travel of the fixtures that carry a ranged lift, in
#: millimetres.
STROKE = 9.0

#: Degrees of dial rotation per counted release.
DIGIT = 36.0

#: The quarter turn a counted dial is admitted through: two releases
#: stand inside it and three do not.
QUARTER = 90.0


def release(sources, targets):
    """The event level: which half swing the pendulum stands in.

    AFFINE in the wheel's angle, which is straight in the clock -- a
    floor over a linear function of time -- so its crossings are SOLVED
    by one division and no tolerance is introduced.
    """
    return lambda angle, engaged, count: floor((angle + T / 4) / (T / 2))


def advance(sources, targets):
    """The commit: the count after one release, read from the count as
    it stood before it. A disengaged escapement counts nothing."""
    return lambda angle, engaged, count: count + engaged


def held(sources, targets):
    """The level of a relation no INPUT moves: its sources are the
    wheel the clock turns and a state."""
    return lambda angle, count: floor((angle + T / 4) / (T / 2))


def counted(sources, targets):
    """The commit of that relation."""
    return lambda angle, count: count + 1


def curved(sources, targets):
    """A CURVED level in the wheel's angle, and so in the clock: no
    crossing of it is solved by a division, so it is refused at
    simulation construction."""
    return lambda angle, count: floor(sin(angle))


def swung(sources, target):
    """The bob's swing, a law of the wheel's angle."""
    return lambda angle: A * sin(360.0 * angle / T)


def strokes(sources, targets):
    """Cycle 1's own level, on a driver: the clockless twin's event."""
    return lambda crank, count: floor(crank / 360)


def bump(sources, targets):
    return lambda crank, count: count + 1


class Bob(Solid2Node):
    """The swinging mass: ONE box on one revolute joint.

    A box and not a cylinder because the document-producer check of
    design section 6 runs `machinome build` and `machinome export` over `Swing`,
    and a single box is the whole of the geometry that claim needs.
    """

    swing = Revolute(axis=(0, 0, 1))

    def render(self):
        return cube([2, 2, 40], center=True)


class Quarter(Solid2Node):
    """A counted dial that cannot turn past a quarter."""

    turn = Revolute(axis=(0, 0, 1), range=(0.0, QUARTER))

    def render(self):
        return cylinder(r=10, h=3)


class Plate(Solid2Node):
    """A plate rising in its guide, bounded at the whole stroke."""

    lift = Prismatic(axis=(0, 0, 1), range=(0.0, STROKE))

    def render(self):
        return cube([12, 12, 3], center=True)


class Weight(Solid2Node):
    """The weight's wheel, which gravity turns: one revolute joint."""

    turn = Revolute(axis=(0, 0, 1))

    def render(self):
        return cylinder(r=6, h=2)


class Regulator(AssemblyNode):
    """A clock: gravity turning the weight's wheel, a driver, a state,
    the bob swinging as a law of the wheel, and one committing relation
    whose event is located on the wheel's angle."""

    gravity = Driver(default=1.0, range=(0, 1))
    engaged = Driver(default=1, dtype=int)
    count = State(default=0, dtype=int)

    wheel = Weight()
    bob = Bob()

    gravity.drives(wheel.turn, rate=1)
    wheel.turn.drives(bob.swing, law=swung)
    (wheel.turn & engaged & count).commits(count, at=release, law=advance)

    def render(self):
        self.wheel.translate([0.0, 0.0, 30.0])


class Clockless(AssemblyNode):
    """A machine with memory and nothing that moves as time passes:
    its event is on a driver."""

    crank = Driver(default=0.0, unit=Label('deg'))
    count = State(default=0, dtype=int)

    bob = Bob()

    (crank & count).commits(count, at=strokes, law=bump)


class ClockAlone(AssemblyNode):
    """A committing relation no input moves: its sources are the wheel
    gravity turns and a state."""

    gravity = Driver(default=1.0, range=(0, 1))
    count = State(default=0, dtype=int)

    wheel = Weight()

    gravity.drives(wheel.turn, rate=1)
    (wheel.turn & count).commits(count, at=held, law=counted)


class Curved(AssemblyNode):
    """An `at` that CURVES as the clock turns the wheel."""

    gravity = Driver(default=1.0, range=(0, 1))
    count = State(default=0, dtype=int)

    wheel = Weight()

    gravity.drives(wheel.turn, rate=1)
    (wheel.turn & count).commits(count, at=curved, law=counted)


class Lift(AssemblyNode):
    """The clock carrying a ranged joint a DRIVER moves.

    A signal on the driver halts at the bound and reports its stop; the
    clock goes on through it.
    """

    gravity = Driver(default=1.0, range=(0, 1))
    engaged = Driver(default=1, dtype=int)
    lift = Driver(default=0.0, unit=Label('mm'))
    count = State(default=0, dtype=int)

    wheel = Weight()
    bob = Bob()
    plate = Plate()

    gravity.drives(wheel.turn, rate=1)
    wheel.turn.drives(bob.swing, law=swung)
    (wheel.turn & engaged & count).commits(count, at=release, law=advance)

    lift.drives(plate.lift)


class Ranged(AssemblyNode):
    """The clock whose COUNT poses a bounded dial.

    A run whose commits carry that dial past the quarter is refused
    WHOLE by the end-of-run judgement: a coordinate outside its declared
    range is an impossible pose, and nothing stopped the clock.
    """

    gravity = Driver(default=1.0, range=(0, 1))
    engaged = Driver(default=1, dtype=int)
    count = State(default=0, dtype=int)

    wheel = Weight()
    face = Quarter()

    gravity.drives(wheel.turn, rate=1)
    (wheel.turn & engaged & count).commits(count, at=release, law=advance)

    count.drives(face.turn, ratio=DIGIT)
