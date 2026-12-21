# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The JOINT fixture: two inputs and the clock, read together.

The clock is read through a timer's arbor, which a motor on a driver
that is on from the moment the machine is built turns one degree a
second: its angle IS the elapsed seconds, and a level over a motor's
part is located in the clock. Three committing relations, each reading
a different set of what a run moves:

- `sums` reads the crank AND the lever, `floor((crank + lever) / 100)`:
  with both signalled it moves with two names at once, and its events
  land in the clock;
- `beats` reads the timer and the lever, `floor(2 * time + lever / 40)`,
  and writes, beside its count, the teeth it SAW when it fired: it moves
  with the clock alone while the lever stands, and with both while the
  lever is signalled;
- `teeth` reads the crank alone, `floor(crank / 36)`, and writes the
  crank value its law read: with the crank signalled its events land in
  the crank, so the value read is the surface itself.

Every expected value in the tests is computed by hand.
"""

from machinome.math import floor
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, State
from machinome.units.label import Label

from .parts import Dial


def summed(sources, targets):
    return lambda crank, lever, sums: floor((crank + lever) / 100)


def add_one(sources, targets):
    return lambda crank, lever, sums: sums + 1


def beat(sources, targets):
    return lambda time, lever, beats, seen, teeth: floor(2 * time + lever / 40)


def heard(sources, targets):
    return lambda time, lever, beats, seen, teeth: (beats + 1, teeth)


def tooth(sources, targets):
    return lambda crank, teeth, read: floor(crank / 36)


def counted(sources, targets):
    return lambda crank, teeth, read: (teeth + 1, crank)


class Joint(AssemblyNode):
    """A crank and a lever, a timer the clock turns, and three counters
    of what they pass."""

    on = Driver(default=1.0, range=(0, 1))
    crank = Driver(default=0.0, unit=Label('deg'))
    lever = Driver(default=0.0, unit=Label('deg'))

    sums = State(default=0, dtype=int)
    beats = State(default=0, dtype=int)
    seen = State(default=0, dtype=int)
    teeth = State(default=0, dtype=int)
    read = State(default=0.0)

    timer = Dial()
    dial = Dial()

    on.drives(timer.turn, rate=1)
    (crank & lever & sums).commits(sums, at=summed, law=add_one)
    (timer.turn & lever & beats & seen & teeth).commits(
        (beats, seen), at=beat, law=heard)
    (crank & teeth & read).commits((teeth, read), at=tooth, law=counted)

    crank.drives(dial.turn)
