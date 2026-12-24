# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""MOTORS: parts that go at a rate while a signal is on.

No machine here declares a time base or reads the clock: a part a
`rate=` relation moves advances because its sources say so, and the
engine keeps what the rate has carried.

- `SwitchMotor`: `current.drives(shaft.turn, rate=6)`, six degrees a
  second while the current is on; nothing reads the shaft, and `presses`
  counts the switch going on;
- `motor_class(rate)`: the same at another rate;
- `FastMotor`: the same at 90 degrees a second with a counter of the
  shaft's whole turns, an event reading the part;
- `Engine`: `(key & throttle).drives(crankshaft.turn, rate=engine_speed)`,
  `R * key * throttle` degrees a second, with a counter of whole turns
  and a spark half a turn past each counted one;
- `ReversibleEngine`: the engine with a signed throttle, so a glide
  passes through zero rate and the crankshaft turns back;
- `Astrarium`: a rate that reads its own part through a comparison,
  stopping the shaft ten degrees ahead of the wound weight;
- `MarbleCrank`: a position and a rate on one relation;
- `Train`: a motor, a gear driven from its part by `ratio=` and a
  pendulum swinging as a law of its angle;
- `Flywheel`: a wheel turning at the speed an input sets, standing until
  it is given one, in a frame nothing moves;
- `TwoMotors`: a drum and the pinion that follows it, and a fan, each of
  the two motors with its own switch, in a frame nothing moves;
- `OneTurnClutch`: a shaft a press of the pedal sets turning, which its
  own whole turn stops;
- the refused: `ProductRate` (a rate multiplying two sources), `SineRate`
  and `SineRateUnread` (a rate curved in its source, with and without an
  event reading the part), `Cam` (a kinked level over a motor's part),
  `CubicPart` (a motor's part multiplied by an input in a level);
- ranges after a motor, judged where a run ends: `RangedMotor` (a range
  on a motor's part), `RangedShaft` (a ranged shaft and a ranged gear
  after it) and `StoppedShaft` (the stop stated in the rate law).

Every expected value in the tests is computed from the closed form.
"""

from machinome.math import abs as absolute
from machinome.math import floor, sin
from machinome.motion.joints import Prismatic, Revolute
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, State

from .parts import Dial, Slide


def pressed(sources, targets):
    """The switch, past half way: on."""
    return lambda current, presses: floor(current + 0.5)


def one_more(sources, targets):
    return lambda *values: values[-1] + 1


def whole_turns(sources, targets):
    return lambda angle, turns: floor(angle / 360)


def turn_counted(sources, targets):
    return lambda angle, turns: turns + 1


##############################################
# The switched motor

class SwitchMotor(AssemblyNode):
    """Six degrees a second per unit of current."""

    current = Driver(default=0.0, range=(0, 1))
    presses = State(default=0, dtype=int)

    shaft = Dial()

    current.drives(shaft.turn, rate=6)
    (current & presses).commits(presses, at=pressed, law=one_more)


def motor_class(rate):
    """`SwitchMotor` at `rate` degrees a second."""

    class Motor(AssemblyNode):
        current = Driver(default=0.0, range=(0, 1))
        presses = State(default=0, dtype=int)

        shaft = Dial()

        current.drives(shaft.turn, rate=rate)
        (current & presses).commits(presses, at=pressed, law=one_more)

    Motor.__name__ = Motor.__qualname__ = f'Motor{int(rate)}'
    return Motor


FAST = 90.0


class FastMotor(AssemblyNode):
    """Ninety degrees a second, and the whole turns of the shaft."""

    enabled = Driver(default=0.0, range=(0, 1))
    turns = State(default=0, dtype=int)

    shaft = Dial()

    enabled.drives(shaft.turn, rate=FAST)
    (shaft.turn & turns).commits(turns, at=whole_turns, law=turn_counted)


##############################################
# The engine

#: Degrees a second per unit of throttle, the key on.
R = 600.0


def engine_speed(sources, target):
    return lambda key, throttle: R * key * throttle


def sparked(sources, targets):
    return lambda angle, turns, sparks: angle - 360 * turns >= 180


def spark_counted(sources, targets):
    return lambda angle, turns, sparks: sparks + 1


class Engine(AssemblyNode):
    """A key (0 or 1) and a throttle (0 to 2): `R * key * throttle`
    degrees a second. `turns` counts whole turns; `sparks` fires each
    time the crankshaft passes half a turn past the last whole turn
    counted."""

    key = Driver(default=0.0, range=(0, 1))
    throttle = Driver(default=1.0, range=(0, 2))
    turns = State(default=0, dtype=int)
    sparks = State(default=0, dtype=int)

    crankshaft = Dial()

    (key & throttle).drives(crankshaft.turn, rate=engine_speed)
    (crankshaft.turn & turns).commits(turns, at=whole_turns,
                                      law=turn_counted)
    (crankshaft.turn & turns & sparks).commits(sparks, at=sparked,
                                               law=spark_counted)


def turned_back(sources, targets):
    return lambda angle, backs: floor(-angle / 360)


class ReversibleEngine(AssemblyNode):
    """The engine with a signed throttle (-2 to 2): `turns` counts whole
    turns passed forward, `backs` whole turns passed backward."""

    key = Driver(default=0.0, range=(0, 1))
    throttle = Driver(default=1.0, range=(-2, 2))
    turns = State(default=0, dtype=int)
    backs = State(default=0, dtype=int)

    crankshaft = Dial()

    (key & throttle).drives(crankshaft.turn, rate=engine_speed)
    (crankshaft.turn & turns).commits(turns, at=whole_turns,
                                      law=turn_counted)
    (crankshaft.turn & backs).commits(backs, at=turned_back,
                                      law=turn_counted)


##############################################
# A rate that reads its own part

def powered(sources, target):
    """One degree a second while enabled, and while the shaft stands
    less than ten degrees ahead of the wound weight."""
    return lambda enabled, wind, angle: (enabled > 0.5) * (angle - wind < 10)


def halted(sources, targets):
    return lambda angle, wind, halts: angle - wind >= 10


class Astrarium(AssemblyNode):
    """`(enabled & wind & shaft.turn).drives(shaft.turn, rate=powered)`,
    and `halts`, an event on the surface the rate stops at."""

    enabled = Driver(default=1.0, range=(0, 1))
    wind = Driver(default=0.0)
    halts = State(default=0, dtype=int)

    shaft = Dial()

    (enabled & wind & shaft.turn).drives(shaft.turn, rate=powered)
    (shaft.turn & wind & halts).commits(halts, at=halted, law=one_more)


##############################################
# A position and a rate on one relation

def set_angle(sources, target):
    return lambda angle, running: angle


def motor(sources, target):
    return lambda angle, running: 45 * (running > 0.5)


class MarbleCrank(AssemblyNode):
    """The crank stands at `angle` plus what the motor has carried, 45
    degrees a second while running; and its whole turns are counted."""

    running = Driver(default=0.0, range=(0, 1))
    angle = Driver(default=0.0)
    turns = State(default=0, dtype=int)

    crank = Dial()

    (angle & running).drives(crank.turn, law=set_angle, rate=motor)
    (crank.turn & turns).commits(turns, at=whole_turns, law=turn_counted)


##############################################
# A chain through a motor's part

#: The pendulum's amplitude, in degrees, and its swings per turn.
AMPLITUDE = 30.0
SWINGS = 2.0


def swing(source, target):
    return lambda angle: AMPLITUDE * sin(SWINGS * angle)


class Train(AssemblyNode):
    """A motor at 90 degrees a second, a gear turning half as fast the
    other way, and a pendulum swinging as a law of the motor's angle."""

    on = Driver(default=1.0, range=(0, 1))
    presses = State(default=0, dtype=int)

    rotor = Dial()
    gear = Dial()
    pendulum = Dial()

    on.drives(rotor.turn, rate=90)
    rotor.turn.drives(gear.turn, ratio=-0.5)
    rotor.turn.drives(pendulum.turn, law=swing)
    (on & presses).commits(presses, at=pressed, law=one_more)


##############################################
# Motors that stand still

class Flywheel(AssemblyNode):
    """A wheel turning `speed` degrees a second, which is none until it is
    given one, in a frame nothing moves."""

    speed = Driver(default=0.0)

    wheel = Dial()
    frame = Dial()

    speed.drives(wheel.turn, rate=1)


class TwoMotors(AssemblyNode):
    """A drum at 90 degrees a second while `winding` is on, a pinion turning
    three times as fast the other way as a law of the drum's angle, and a
    fan at 200 degrees a second while `cooling` is on, in a frame nothing
    moves."""

    winding = Driver(default=0.0, range=(0, 1))
    cooling = Driver(default=0.0, range=(0, 1))

    drum = Dial()
    pinion = Dial()
    fan = Dial()
    frame = Dial()

    winding.drives(drum.turn, rate=90)
    drum.turn.drives(pinion.turn, ratio=-3)
    cooling.drives(fan.turn, rate=200)


def thrown_in(sources, target):
    return lambda pedal, engaged: 1


def thrown_out(sources, target):
    return lambda angle, engaged: 0


class OneTurnClutch(AssemblyNode):
    """A press of the pedal throws the clutch in, the shaft turns at 400
    degrees a second, and each whole turn it makes throws the clutch out:
    events start the motor and stop it."""

    pedal = Driver(default=0.0, range=(0, 1))
    engaged = State(default=0, dtype=int)

    shaft = Dial()
    frame = Dial()

    engaged.drives(shaft.turn, rate=400)
    (pedal & engaged).commits(engaged, at=pressed, law=thrown_in)
    (shaft.turn & engaged).commits(engaged, at=whole_turns, law=thrown_out)


##############################################
# Refused

class ProductRate(AssemblyNode):
    """`R * key * throttle`, which is not straight when both glide, with
    a counter reading the part."""

    key = Driver(default=1.0, range=(0, 1))
    throttle = Driver(default=1.0, range=(0, 2))
    turns = State(default=0, dtype=int)

    crankshaft = Dial()

    (key & throttle).drives(crankshaft.turn, rate=engine_speed)
    (crankshaft.turn & turns).commits(turns, at=whole_turns,
                                      law=turn_counted)


def sine_speed(sources, target):
    return lambda throttle: R * sin(throttle)


class SineRate(AssemblyNode):
    """`R * sin(throttle)`, with a counter reading the part."""

    throttle = Driver(default=1.0, range=(0, 2))
    turns = State(default=0, dtype=int)

    crankshaft = Dial()

    throttle.drives(crankshaft.turn, rate=sine_speed)
    (crankshaft.turn & turns).commits(turns, at=whole_turns,
                                      law=turn_counted)


def throttle_pressed(sources, targets):
    return lambda throttle, presses: floor(throttle + 0.5)


class SineRateUnread(AssemblyNode):
    """`R * sin(throttle)`, which nothing reads."""

    throttle = Driver(default=1.0, range=(0, 2))
    presses = State(default=0, dtype=int)

    crankshaft = Dial()

    throttle.drives(crankshaft.turn, rate=sine_speed)
    (throttle & presses).commits(presses, at=throttle_pressed,
                                 law=one_more)


class RangedMotor(AssemblyNode):
    """A slide a motor carries, ranged to fifty."""

    on = Driver(default=0.0, range=(0, 1))
    presses = State(default=0, dtype=int)

    slide = Slide(travel=Prismatic(axis=(1, 0, 0), range=(None, 50.0)))

    on.drives(slide.travel, rate=10)
    (on & presses).commits(presses, at=pressed, law=one_more)


##############################################
# A range after a motor, judged where a run ends

class RangedShaft(AssemblyNode):
    """A shaft a motor turns at thirty degrees a second, ranged 0 to 90,
    and a gear it turns half as fast the other way, ranged -30 to 0."""

    on = Driver(default=0.0, range=(0, 1))
    presses = State(default=0, dtype=int)

    shaft = Dial(turn=Revolute(axis=(0, 0, 1), range=(0, 90)))
    gear = Dial(turn=Revolute(axis=(0, 0, 1), range=(-30, 0)))

    on.drives(shaft.turn, rate=30)
    shaft.turn.drives(gear.turn, ratio=-0.5)
    (on & presses).commits(presses, at=pressed, law=one_more)


def stopping(sources, target):
    """Thirty degrees a second while on, and while the shaft stands
    short of ninety: the stop stated in the rate law."""
    return lambda on, angle: 30 * (on > 0.5) * (angle < 90)


class StoppedShaft(AssemblyNode):
    """`RangedShaft`'s shaft with its stop stated in the motor's rate
    law, which reads the part it moves."""

    on = Driver(default=0.0, range=(0, 1))
    presses = State(default=0, dtype=int)

    shaft = Dial(turn=Revolute(axis=(0, 0, 1), range=(0, 90)))

    (on & shaft.turn).drives(shaft.turn, rate=stopping)
    (on & presses).commits(presses, at=pressed, law=one_more)


def cammed(sources, targets):
    return lambda angle, lifts: floor(absolute(angle - 180) / 90)


class Cam(AssemblyNode):
    """A cam whose level is kinked in the crankshaft's angle."""

    key = Driver(default=1.0, range=(0, 1))
    throttle = Driver(default=1.0, range=(0, 2))
    lifts = State(default=0, dtype=int)

    crankshaft = Dial()

    (key & throttle).drives(crankshaft.turn, rate=engine_speed)
    (crankshaft.turn & lifts).commits(lifts, at=cammed, law=one_more)


def tuned(sources, targets):
    return lambda angle, gain, hits: floor(angle * gain / 1000)


class CubicPart(AssemblyNode):
    """A level multiplying the crankshaft's angle by an input."""

    key = Driver(default=1.0, range=(0, 1))
    throttle = Driver(default=1.0, range=(0, 2))
    gain = Driver(default=1.0)
    hits = State(default=0, dtype=int)

    crankshaft = Dial()

    (key & throttle).drives(crankshaft.turn, rate=engine_speed)
    (crankshaft.turn & gain & hits).commits(hits, at=tuned, law=one_more)


##############################################
# A long run, and machines that never settle

#: Sixty turns a second.
SIXTY = 360.0 * 60


class SixtyHertz(AssemblyNode):
    """A shaft turning sixty times a second from the moment the machine
    is built, and the whole turns it has made."""

    on = Driver(default=1.0, range=(0, 1))
    turns = State(default=0, dtype=int)

    shaft = Dial()

    on.drives(shaft.turn, rate=SIXTY)
    (shaft.turn & turns).commits(turns, at=whole_turns, law=turn_counted)


#: Degrees a second on an even turn of the shaft; an odd turn goes at
#: half that.
QUICK = 72000.0


def alternating(sources, target):
    """`QUICK` on an even turn and half of it on an odd one: the rate
    switches at every whole turn of the part it moves."""
    return lambda on, angle: on * (
        QUICK - QUICK / 2 * (floor(angle / 360) - 2 * floor(angle / 720)))


class Alternating(AssemblyNode):
    """A rate law of its own part that switches at every turn."""

    on = Driver(default=1.0, range=(0, 1))

    shaft = Dial()

    (on & shaft.turn).drives(shaft.turn, rate=alternating)
