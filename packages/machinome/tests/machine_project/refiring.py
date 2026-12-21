# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A relation that fires again as soon as it has fired.

`mark` remembers where the crank stood at the last event, and the event
fires where the crank passes it, so each event sets its own surface at
the landing it fired on and the next representable value of the crank
fires it again: a machine that never settles. `ArmedRefiring` does the
same once the crank has passed 72 degrees.
"""

from machinome.math import max as greatest
from machinome.simulation import Driver, State
from machinome.node.assembly import AssemblyNode
from machinome.units.label import Label

from .parts import Dial


def passed(sources, targets):
    return lambda crank, mark: crank > mark


def marked(sources, targets):
    return lambda crank, mark: crank


class Refiring(AssemblyNode):
    crank = Driver(default=0.0, unit=Label('deg'))
    mark = State(default=0.0)

    dial = Dial()

    (crank & mark).commits(mark, at=passed, law=marked)
    mark.drives(dial.turn)


#: Where `ArmedRefiring` starts to fire.
ARMED = 72.0


def passed_armed(sources, targets):
    return lambda crank, mark: crank > greatest(mark, ARMED)


class ArmedRefiring(AssemblyNode):
    crank = Driver(default=0.0, unit=Label('deg'))
    mark = State(default=0.0)

    dial = Dial()

    (crank & mark).commits(mark, at=passed_armed, law=marked)
    mark.drives(dial.turn)
