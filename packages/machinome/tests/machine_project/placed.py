# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""EVENTS READING WHERE A PART STANDS, whatever places the part.

- `Carriage`: a screw and a hand move a carriage together, `lead` adding
  what an earlier catch left; the event that catches it at `STOP`, and
  then every `STEP`, reads `carriage.travel`. `CarriageByHand` is the
  same machine with the carriage's law written a second time in its event,
  which is what a model had to do before;
- `Clamped`: a carriage that stands still at the ends of its way, a kink in
  its law; `Geared`: a law that changes with a state, a jump no input enters;
- `Hourglass`: a port a motor moves, a flow that is no part of its own;
- `GearTrain`: a gear driven from a motor's part, its whole turns counted;
- `Backlash`: the follower of a `Play`, noted as it passes `MARK`;
- `Through`: a hand read through a port and a derived coordinate, on two
  parts one after the other;
- `Hinged`: a part placed by a mate;
- `CrankNoted`: a slider on a crank, curved, read by what an event WRITES;
- the refused: `CrankCaught` (the same slider read by the event itself),
  `Stepped` (a law jumping in the input that moves it), `Multiplied` (three
  inputs multiplied, when they move together), `Posed` (a part the
  model positions by its own code), `Resting` (a part nothing moves).
"""

from machinome.math import clamp, cos, floor, when
from machinome.motion.joints import Revolute
from machinome.motion.ports import RotationalPort, SignalPort
from machinome.node.assembly import AssemblyNode
from machinome.node.frames import Frame
from machinome.simulation import Driver, Play, State

from .parts import Dial, Slide

LEAD = 12.0
STOP = 100.0
HAIR = 1e-3
STEP = 25.0
MARK = 40.0
RADIUS = 30.0


def lead(sources, targets):
    return lambda screw, hand, kept: LEAD * screw - hand + kept


def past_stop(sources, targets):
    return lambda place, kept, caught: place - caught >= STOP


def caught_at(sources, targets):
    """What brings the carriage back a hair, and how far past the stop it
    is caught again."""
    return lambda place, kept, caught: (kept - HAIR, place - STOP + STEP)


class Carriage(AssemblyNode):
    screw = Driver(default=0.0)
    hand = Driver(default=0.0)
    kept = State(default=0.0)
    caught = State(default=0.0)

    carriage = Slide()

    (screw & hand & kept).drives(carriage.travel, law=lead)
    (carriage.travel & kept & caught).commits(
        (kept, caught), at=past_stop, law=caught_at)


class CarriageByHand(AssemblyNode):
    screw = Driver(default=0.0)
    hand = Driver(default=0.0)
    kept = State(default=0.0)
    caught = State(default=0.0)

    carriage = Slide()

    (screw & hand & kept).drives(carriage.travel, law=lead)
    (screw & hand & kept & caught).commits(
        (kept, caught),
        at=lambda sources, targets: lambda screw, hand, kept, caught: (
            LEAD * screw - hand + kept - caught >= STOP),
        law=lambda sources, targets: lambda screw, hand, kept, caught: (
            kept - HAIR, LEAD * screw - hand + kept - STOP + STEP))


def one_more(sources, targets):
    return lambda *values: values[-1] + 1


def past_mark(sources, targets):
    return lambda place, *_: place >= MARK


def noted(sources, targets):
    return lambda place, *_: place


class Clamped(AssemblyNode):
    screw = Driver(default=0.0)
    passed = State(default=0, dtype=int)

    carriage = Slide()

    screw.drives(carriage.travel, law=lambda sources, targets: (
        lambda screw: clamp(LEAD * screw, 10, 60)))
    (carriage.travel & passed).commits(passed, at=past_mark, law=one_more)


class Geared(AssemblyNode):
    screw = Driver(default=0.0)
    lever = Driver(default=0.0)
    fast = State(default=0.0)
    passed = State(default=0.0)

    carriage = Slide()

    (screw & fast).drives(carriage.travel, law=lambda sources, targets: (
        lambda screw, fast: when(fast > 0.5, 2 * LEAD, LEAD) * screw
        + 3 * (fast % -4)))
    lever.commits(fast, at=lambda sources, targets: (
        lambda lever: lever >= 0.5), law=lambda sources, targets: (
            lambda lever: 1.0))
    (carriage.travel & passed).commits(passed, at=past_mark, law=noted)


class Hourglass(AssemblyNode):
    open = Driver(default=1.0, range=(0, 1))
    passed = State(default=0.0)

    sand = SignalPort()

    open.drives(sand, rate=5)
    (sand & passed).commits(passed, at=past_mark, law=noted)


class GearTrain(AssemblyNode):
    current = Driver(default=0.0, range=(0, 1))
    turns = State(default=0, dtype=int)

    shaft = Dial()
    gear = Dial()

    current.drives(shaft.turn, rate=90)
    shaft.turn.drives(gear.turn, ratio=-0.5, offset=30)
    (gear.turn & turns).commits(
        turns, at=lambda sources, targets: (
            lambda angle, turns: floor((30 - angle) / 360)), law=one_more)


class Backlash(AssemblyNode):
    crank = Driver(default=0.0)
    passed = State(default=0.0)

    follower = Slide()

    (crank & follower.travel).drives(follower.travel,
                                     law=Play(low=-5.0, high=5.0))
    (follower.travel & passed).commits(passed, at=past_mark, law=noted)

    def simulate(self):
        if self.follower.travel.value is None:
            self.follower.travel = 0.0


class Through(AssemblyNode):
    hand = Driver(default=0.0)
    count = State(default=0, dtype=int)

    middle = RotationalPort()
    wheel = Dial()
    pointer = Dial()
    ahead = wheel.turn + 15

    hand.drives(middle, ratio=2)
    middle.drives(wheel.turn, ratio=3)
    ahead.drives(pointer.turn)
    (pointer.turn & count).commits(
        count, at=lambda sources, targets: (
            lambda angle, count: floor(angle / 90)), law=one_more)


class Arm(Dial):
    axle = Frame()


class Hinged(AssemblyNode):
    crank = Driver(default=0.0)
    passed = State(default=0.0)

    post = Frame(at=(20, 0, 0))
    arm = Arm()
    hinge = arm.axle.on(post, Revolute())

    crank.drives(hinge, ratio=0.5)
    (hinge & passed).commits(passed, at=past_mark, law=noted)


def slider(sources, targets):
    return lambda crank: RADIUS * (1 - cos(crank))


class CrankNoted(AssemblyNode):
    crank = Driver(default=0.0)
    button = Driver(default=0.0, range=(0, 1))
    place = State(default=0.0)

    slide = Slide()

    crank.drives(slide.travel, law=slider)
    (button & slide.travel).commits(
        place, at=lambda sources, targets: (
            lambda button, place: button >= 0.5),
        law=lambda sources, targets: lambda button, place: place)


class CrankCaught(AssemblyNode):
    crank = Driver(default=0.0)
    passed = State(default=0, dtype=int)

    slide = Slide()

    crank.drives(slide.travel, law=slider)
    (slide.travel & passed).commits(passed, at=past_mark, law=one_more)


class Stepped(AssemblyNode):
    crank = Driver(default=0.0)
    passed = State(default=0, dtype=int)

    slide = Slide()

    crank.drives(slide.travel, law=lambda sources, targets: (
        lambda crank: 10 * floor(crank / 36)))
    (slide.travel & passed).commits(passed, at=past_mark, law=one_more)


class Multiplied(AssemblyNode):
    a = Driver(default=1.0)
    b = Driver(default=1.0)
    c = Driver(default=1.0)
    passed = State(default=0, dtype=int)

    slide = Slide()

    (a & b & c).drives(slide.travel, law=lambda sources, targets: (
        lambda a, b, c: a * b * c))
    (slide.travel & passed).commits(passed, at=past_mark, law=one_more)


class Posed(AssemblyNode):
    crank = Driver(default=0.0)
    passed = State(default=0, dtype=int)

    slide = Slide()

    (slide.travel & passed).commits(passed, at=past_mark, law=one_more)

    def simulate(self):
        self.slide.travel = self.crank * 2


class Resting(AssemblyNode):
    crank = Driver(default=0.0)
    passed = State(default=0, dtype=int)

    slide = Slide()

    (slide.travel & passed).commits(passed, at=past_mark, law=one_more)
