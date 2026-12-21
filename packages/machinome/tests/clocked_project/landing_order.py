# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Two committing relations whose landings come in the opposite order
to the fractions their crossings are solved at.

`floor(crank * (1 / 13))` lands at `13.0`, and `crank >= EARLY` one
representable value below it; carried from `0` to `14`, the fraction
solved for the floor is not above the one solved for the comparison,
though the comparison is reached first. The next event is the one that
comes first along the path, so the comparison fires at `EARLY` and the
floor after it, reading what the comparison committed.
"""

import math

from machinome.math import floor
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, State
from machinome.units.label import Label

from .parts import Dial


PER_TURN = 1 / 13.0

LATE = 13.0
EARLY = math.nextafter(LATE, -math.inf)


def turns(sources, targets):
    return lambda crank, a, b: floor(crank * PER_TURN)


def reach_early(sources, targets):
    return lambda crank, a, b: crank >= EARLY


def bump_a(sources, targets):
    return lambda crank, a, b: a + 1


def read_a(sources, targets):
    """`b` from what `a` reads at this event: `11` where the comparison
    fired before it, `1` where it did not."""
    return lambda crank, a, b: a * 10 + 1


class LandingOrder(AssemblyNode):
    """A crank, two states, and the two relations, the floor first."""

    crank = Driver(default=0.0, unit=Label('deg'))
    a = State(default=0, dtype=int)
    b = State(default=0, dtype=int)

    a_dial = Dial()
    b_dial = Dial()

    (crank & a & b).commits(b, at=turns, law=read_a)
    (crank & a & b).commits(a, at=reach_early, law=bump_a)

    a.drives(a_dial.turn, ratio=1.0)
    b.drives(b_dial.turn, ratio=1.0)
