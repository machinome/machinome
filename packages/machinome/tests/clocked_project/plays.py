# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""PLAYS: a follower picked up by its source across a clearance.

`(source & follower).drives(follower, law=Play(low, high))` keeps
`source - follower` between `low` and `high`: the follower stands still
while the source crosses the clearance, and is carried at a flank. Every
machine here has a `State`, so the engine takes it, and a button that
counts its presses is that state; nothing in the plays reads it.

- `PlayTrain`: `x` carries `y` and `y` carries `z`, gaps of ten degrees
  either way -- the shape of `PlayTrain` under `Time.running()` in
  `tests/test_running_play.py`; `BoundedTrain`, the same with `z`
  stopped at twenty degrees either way;
- `wheel_pack(...)`: the vault lock's wheel pack
  (`Locks/Vault_with_combination_lock`, `simulation/vault.py`), a dial
  and three wheels in one chain with its measured contacts, a cam the
  dial turns directly, a pointer turned back twice the last wheel, and
  a motor nothing in the chain reads; optionally a range on the last
  wheel or on the pointer;
- `Measured`: one play with the vault's first measured contacts, for the
  spec's pickup and clearance;
- the refused: `OrdinarySource` (a play read through an ordinary
  relation), `Branched` (one source, two plays), `Cycle` (two plays
  reading each other), `Ambiguous` (a follower another relation drives
  too), `InvalidRest` (a follower outside its admissible interval where
  the machine starts).
"""

from machinome.math import floor
from machinome.motion.joints import Revolute
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Play, State

from .parts import Dial


def pressed(sources, targets):
    """The button, past half way: pressed."""
    return lambda button, presses: floor(button + 0.5)


def one_more(sources, targets):
    return lambda button, presses: presses + 1


class Pressed(AssemblyNode):
    """A button and the count of its presses: the `State` that puts a
    machine on the engine."""

    button = Driver(default=0.0, range=(0, 1))
    presses = State(default=0, dtype=int)

    (button & presses).commits(presses, at=pressed, law=one_more)


def resting(*dials, at=0.0):
    """Where each follower stands when the machine is built, where
    nothing has bound it yet."""
    for dial in dials:
        if dial.turn.value is None:
            dial.turn = at


##############################################
# Two plays

class PlayTrain(Pressed):
    """`x` carries `y`, `y` carries `z`; ten degrees of play either way."""

    x = Driver(default=0.0)
    y = Dial()
    z = Dial()

    (x & y.turn).drives(y.turn, law=Play(low=-10.0, high=10.0))
    (y.turn & z.turn).drives(z.turn, law=Play(low=-10.0, high=10.0))

    def simulate(self):
        resting(self.y, self.z)


class Stopped(Dial):
    """A dial ranged to twenty degrees either way."""

    turn = Revolute(axis=(0, 0, 1), range=(-20, 20))


class BoundedTrain(PlayTrain):
    """`PlayTrain` with `z` stopped at twenty degrees either way."""

    z = Stopped()


##############################################
# The vault lock's wheel pack

#: The vault's measured contact intervals, in degrees of the dial, and
#: the clearance left at each (`simulation/kinematics.py`).
CONTACT_INTERVALS = ((3.2957369, 31.2011892),
                     (94.9984270, 122.8808278),
                     (100.2910715, 128.3488697))
CONTACT_CLEARANCE_DEG = 0.02


def pickup(interval):
    """The vault's own pickup law: the play between two contacts."""
    start, end = interval
    return Play(low=end - 360 + CONTACT_CLEARANCE_DEG,
                high=start - CONTACT_CLEARANCE_DEG)


#: `(low, high)` of each of the three plays.
CONTACTS = tuple((pickup(interval).low, pickup(interval).high)
                 for interval in CONTACT_INTERVALS)


def wheel_pack(contacts=CONTACTS, initial=0.0, bounded=False,
               pointer_bound=False):
    """The vault's wheel pack: `dial` carries `wheel3`, which carries
    `wheel2`, which carries `wheel1`. `bounded` ranges the last wheel to
    -20..20 degrees, and `pointer_bound` ranges the pointer, which turns
    back twice the last wheel, to -40..40."""

    class Last(Dial):
        turn = Revolute(axis=(0, 0, 1),
                        range=(-20, 20) if bounded else None)

    class Pointer(Dial):
        turn = Revolute(axis=(0, 0, 1),
                        range=(-40, 40) if pointer_bound else None)

    class WheelPack(Pressed):
        dial = Driver(default=initial)
        motor = Driver(default=0.0)
        wheel3 = Dial()
        wheel2 = Dial()
        wheel1 = Last()
        cam = Dial()
        pointer = Pointer()
        independent = Dial()

        dial.drives(cam.turn)
        (dial & wheel3.turn).drives(wheel3.turn, law=Play(*contacts[0]))
        (wheel3.turn & wheel2.turn).drives(wheel2.turn,
                                           law=Play(*contacts[1]))
        (wheel2.turn & wheel1.turn).drives(wheel1.turn,
                                           law=Play(*contacts[2]))
        wheel1.turn.drives(pointer.turn, ratio=-2)
        motor.drives(independent.turn)

        def simulate(self):
            resting(self.wheel3, self.wheel2, self.wheel1, at=initial)

    return WheelPack()


class Measured(Pressed):
    """One play with the vault's first measured contacts, about
    `Play(low=-329, high=3)`."""

    dial = Driver(default=0.0)
    wheel = Dial()

    (dial & wheel.turn).drives(wheel.turn, law=Play(-329, 3))

    def simulate(self):
        resting(self.wheel)


##############################################
# Refused

class OrdinarySource(Pressed):
    """A play whose source an ordinary relation moves."""

    x = Driver(default=0.0)
    middle = Dial()
    last = Dial()

    x.drives(middle.turn)
    (middle.turn & last.turn).drives(last.turn, law=Play(-10.0, 10.0))

    def simulate(self):
        resting(self.last)


class Branched(Pressed):
    """One source, two plays."""

    x = Driver(default=0.0)
    a = Dial()
    b = Dial()

    (x & a.turn).drives(a.turn, law=Play(-10.0, 10.0))
    (x & b.turn).drives(b.turn, law=Play(-10.0, 10.0))

    def simulate(self):
        resting(self.a, self.b)


class Cycle(Pressed):
    """Two plays, each reading the other's follower."""

    a = Dial()
    b = Dial()

    (a.turn & b.turn).drives(b.turn, law=Play(-10.0, 10.0))
    (b.turn & a.turn).drives(a.turn, law=Play(-10.0, 10.0))

    def simulate(self):
        resting(self.a, self.b)


class Ambiguous(Pressed):
    """A follower another relation drives too."""

    x = Driver(default=0.0)
    other = Driver(default=0.0)
    wheel = Dial()

    (x & wheel.turn).drives(wheel.turn, law=Play(-10.0, 10.0))
    other.drives(wheel.turn)


class InvalidRest(Pressed):
    """The source starts at 100 and the follower at 0, outside a play of
    ten degrees either way."""

    x = Driver(default=100.0)
    wheel = Dial()

    (x & wheel.turn).drives(wheel.turn, law=Play(-10.0, 10.0))

    def simulate(self):
        resting(self.wheel)
