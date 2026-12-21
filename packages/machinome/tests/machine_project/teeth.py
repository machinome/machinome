# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The TEETH fixture: a crank whose every tenth of a revolution is
counted.

`floor(crank / 36)` has a surface every 36 degrees, so a crank brought
to a few ulps short of one of them and then carried past it starts its
second path a few ulps before a crossing. That is where the branch the
path stands in before the crossing has to be read where the path
resumed: anywhere between there and the crossing can round onto the far
side, and the event is then lost.
"""

from machinome.math import floor
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, State
from machinome.units.label import Label

from .parts import Dial


TOOTH = 36.0


def tooth(sources, targets):
    """The event: which tooth the crank stands on."""
    return lambda crank, teeth: floor(crank / TOOTH)


def count(sources, targets):
    """The commit: one more tooth counted."""
    return lambda crank, teeth: teeth + 1


class Teeth(AssemblyNode):
    """A crank and the teeth it has passed."""

    crank = Driver(default=0.0, unit=Label('deg'))
    teeth = State(default=0, dtype=int)

    crank_dial = Dial()

    (crank & teeth).commits(teeth, at=tooth, law=count)

    crank.drives(crank_dial.turn)
