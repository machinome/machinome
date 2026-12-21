# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A soroban in the shape of the catalogue's abacus, and its twin.

The columns are held in a list under names with a space (`Column 1`),
each column holds its beads by `.repeat()` (the framework names them
`earth_beads-0`, ...), each bead slides on a prismatic joint, and one
relation fanned over the beads lifts them from a port of the column the
root feeds. The root feeds the list-held columns in its own
`simulate()`, as the abacus does; one more column, held on an attribute
under a name with a space, is fed by a relation from a driver, and its
beads are ranged, so a signal meets that range as a stop. The rightmost
list-held column's beads are ranged too, and a range the root's own code
reaches is judged at the pose (ruling 13).

`TwinSoroban` is the same machine with every part on an attribute of
its own and every name an identifier: the positions it gives are the
ones the soroban must give.
"""

from machinome.math import clamp01
from machinome.motion.joints import Bound, Prismatic
from machinome.motion.ports import SignalPort
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, State

from .parts import Plate, Slide

#: Earth beads on a rod, and how far each slides toward the beam.
BEADS = 4
STROKE = 7.0
#: The range of a ranged bead, short of its stroke.
REACH = (0.0, 5.0)
LEVELS = (0.0, float(BEADS))


def lifted(level, index):
    """How far earth bead `index` (0 nearest the rail) has slid when its
    column stands at `level`; the bead nearest the beam moves first."""
    return STROKE * clamp01(level - (BEADS - 1 - index))


def earth_lift(column, bead):
    return lambda level: lifted(level, bead.index)


def lift_of(index):
    return lambda column, bead: (lambda level: lifted(level, index))


class Bead(Slide):
    """A bead: one prismatic joint along the rod, no range."""

    travel = Prismatic(axis=(0, 1, 0))


class RangedBead(Slide):
    """A bead whose travel is ranged short of its stroke."""

    travel = Prismatic(axis=(0, 1, 0), range=REACH)


class Column(AssemblyNode):
    """A rod's earth beads, lifted from the column's port."""

    earth = SignalPort()
    earth_beads = Bead().repeat(BEADS)

    earth.drives(earth_beads.travel, law=earth_lift)

    def simulate(self):
        if self.earth.value is None:
            self.earth = 0.0


class RangedColumn(AssemblyNode):
    """A column whose beads are ranged."""

    earth = SignalPort()
    earth_beads = RangedBead().repeat(BEADS)

    earth.drives(earth_beads.travel, law=earth_lift)

    def simulate(self):
        if self.earth.value is None:
            self.earth = 0.0


class Columns(AssemblyNode):
    """The list-held columns, named from the right."""

    def __init__(self, *, count, name=None):
        super().__init__(count=count, name=name)
        self.places = [
            (RangedColumn if n == 1 else Column)(name=f'Column {n}')
            for n in range(count, 0, -1)]

    def render(self):
        for index, column in enumerate(self.places):
            column.translate([18.0 * index, 0.0, 0.0])
        return self.places


class Soroban(AssemblyNode):
    """Two list-held columns fed by the root's code, and a third on an
    attribute, named `Column 9`, fed by a relation."""

    earth_1 = Driver(default=0.0, range=LEVELS)
    earth_2 = Driver(default=0.0, range=LEVELS)
    earth_9 = Driver(default=0.0, range=LEVELS)

    bank = Columns(name='Columns', count=2)
    ninth = RangedColumn(name='Column 9')

    earth_9.drives(ninth.earth)

    def render(self):
        self.ninth.translate([-18.0, 0.0, 0.0])

    def simulate(self):
        earth = (self.earth_1, self.earth_2)
        for index, column in enumerate(self.bank.places):
            column.earth = earth[len(self.bank.places) - 1 - index]


##############################################
# The twin: every part on an attribute of its own


class TwinColumn(AssemblyNode):
    earth = SignalPort()
    bead_0 = Bead()
    bead_1 = Bead()
    bead_2 = Bead()
    bead_3 = Bead()

    earth.drives(bead_0.travel, law=lift_of(0))
    earth.drives(bead_1.travel, law=lift_of(1))
    earth.drives(bead_2.travel, law=lift_of(2))
    earth.drives(bead_3.travel, law=lift_of(3))

    def simulate(self):
        if self.earth.value is None:
            self.earth = 0.0


class TwinRangedColumn(AssemblyNode):
    earth = SignalPort()
    bead_0 = RangedBead()
    bead_1 = RangedBead()
    bead_2 = RangedBead()
    bead_3 = RangedBead()

    earth.drives(bead_0.travel, law=lift_of(0))
    earth.drives(bead_1.travel, law=lift_of(1))
    earth.drives(bead_2.travel, law=lift_of(2))
    earth.drives(bead_3.travel, law=lift_of(3))

    def simulate(self):
        if self.earth.value is None:
            self.earth = 0.0


class TwinColumns(AssemblyNode):
    column_2 = TwinColumn()
    column_1 = TwinRangedColumn()

    def render(self):
        self.column_1.translate([18.0, 0.0, 0.0])

    @property
    def places(self):
        return [self.column_2, self.column_1]


class TwinSoroban(AssemblyNode):
    earth_1 = Driver(default=0.0, range=LEVELS)
    earth_2 = Driver(default=0.0, range=LEVELS)
    earth_9 = Driver(default=0.0, range=LEVELS)

    bank = TwinColumns()
    ninth = TwinRangedColumn()

    earth_9.drives(ninth.earth)

    def render(self):
        self.ninth.translate([-18.0, 0.0, 0.0])

    def simulate(self):
        earth = (self.earth_1, self.earth_2)
        for index, column in enumerate(self.bank.places):
            column.earth = earth[len(self.bank.places) - 1 - index]


##############################################
# What stays refused by name


class PushedBead(AssemblyNode):
    """A repeated child that declares a driver of its own."""

    push = Driver(default=0.0)
    bead = Bead()

    push.drives(bead.travel)


class DriverOnARepeat(AssemblyNode):
    rods = PushedBead().repeat(2)


class Tally(AssemblyNode):
    """A child that declares a state of its own."""

    count = State(default=0, dtype=int)
    bead = Bead()


class Tallies(AssemblyNode):
    def __init__(self, name=None):
        super().__init__(name=name)
        self.places = [Tally(name=f'Tally {n}') for n in (1, 2)]

    def render(self):
        return self.places


class StateOnAList(AssemblyNode):
    feed = Driver(default=0.0)
    tallies = Tallies()


class Gate(AssemblyNode):
    """A plate rising in a guide, one level down."""

    plate = Plate()


class ReadAcross(AssemblyNode):
    """A slide whose bound reads a coordinate under a node named `Gate 1`."""

    lift = Driver(default=0.0)
    feed = Driver(default=0.0)

    gate = Gate(name='Gate 1')
    slide = Slide(travel=Prismatic(
        axis=(1, 0, 0),
        range=(None, Bound(lambda travel, lift: 9 - lift,
                           reads=(gate.plate.lift,)))))

    lift.drives(gate.plate.lift)
    feed.drives(slide.travel)


class MotorAcross(AssemblyNode):
    """A motor moving a part under a node named `Gate 1`."""

    on = Driver(default=1.0)
    gate = Gate(name='Gate 1')

    on.drives(gate.plate.lift, rate=2)
