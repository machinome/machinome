# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Ranges an event of the same run moves a part, or its limit, against.

- `Winder` winds a weight up a thread, ten millimetres in each turn of a
  crank: the turns made are a state, committed as each ends, and between
  two of them the weight stands at the turns made and what the turn under
  way has wound, which is never more than one turn's. The thread is
  42.5 mm long, so it runs out a quarter of the way through the fifth
  turn, a place no reading of the turns made at the start of a longer
  run shows;
- `Shutter` closes and opens a limit of 3 mm at every ninety degrees of
  a crank, 10 mm while it is open, before a slide an input of its own
  carries, or two together; `latch` places no part and closes it as well.
  A fan turns at the speed the feed gives it. Two more slides, an input
  each, have limits of 5 mm that read the shutter: the tray's comes down
  to 3 mm while it is closed, the drawer's stands where it is.

Every expected value in the tests is computed by hand.
"""

from machinome.math import clamp, floor
from machinome.motion.joints import Bound, Prismatic
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, State
from machinome.units.label import Label

from .parts import Dial, Slide


#: How much thread a turn winds, and how long the thread is, in
#: millimetres.
WOUND = 10.0
THREAD = 42.5


def turn_ends(sources, targets):
    return lambda crank, turns: floor(crank / 360)


def one_more(sources, targets):
    return lambda crank, turns: turns + 1


def wound(sources, target):
    """The turns made, and what the turn under way has wound of its
    own: as a wheel whose teeth have all passed winds no more."""
    return lambda crank, turns: (
        WOUND * turns + WOUND * clamp(crank / 360 - turns, 0, 1))


class Winder(AssemblyNode):
    crank = Driver(default=0.0, unit=Label('deg'))
    turns = State(default=0, dtype=int)

    weight = Slide(travel=Prismatic(axis=(0, 0, 1), range=(0, THREAD)))

    (crank & turns).commits(turns, at=turn_ends, law=one_more)
    (crank & turns).drives(weight.travel, law=wound)


#: Where the slide's limit stands while the shutter is open and while it
#: is closed, in millimetres.
OPEN = 10.0
CLOSED = 3.0

#: Where the drawer's stands, and the tray's while the shutter is open.
DRAWN = 5.0


def quarter(sources, targets):
    return lambda crank, shut: floor(crank / 90)


def other_way(sources, targets):
    return lambda crank, shut: 1 - shut


def latched(sources, targets):
    return lambda latch, shut: latch >= 1


def closed(sources, targets):
    return lambda latch, shut: 1


def together(sources, target):
    return lambda feed, trim: feed + trim


def speed(sources, target):
    return lambda feed: feed


class Shutter(AssemblyNode):
    crank = Driver(default=0.0, unit=Label('deg'))
    latch = Driver(default=0.0)
    feed = Driver(default=0.0, unit=Label('mm'))
    trim = Driver(default=0.0, unit=Label('mm'))
    draw = Driver(default=0.0, unit=Label('mm'))
    push = Driver(default=0.0, unit=Label('mm'))
    shut = State(default=0, dtype=int)

    slide = Slide(travel=Prismatic(axis=(1, 0, 0), range=(None, Bound(
        lambda travel, shut: OPEN - (OPEN - CLOSED) * shut,
        reads=(shut,)))))
    drawer = Slide(travel=Prismatic(axis=(1, 0, 0), range=(None, Bound(
        lambda travel, shut: DRAWN - 2 * (shut > 1), reads=(shut,)))))
    tray = Slide(travel=Prismatic(axis=(1, 0, 0), range=(None, Bound(
        lambda travel, shut: DRAWN - (DRAWN - CLOSED) * shut,
        reads=(shut,)))))
    fan = Dial()

    (crank & shut).commits(shut, at=quarter, law=other_way)
    (latch & shut).commits(shut, at=latched, law=closed)
    (feed & trim).drives(slide.travel, law=together)
    draw.drives(drawer.travel)
    push.drives(tray.travel)
    feed.drives(fan.turn, rate=speed)
