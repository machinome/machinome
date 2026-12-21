# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A motor is a relation with `rate=`: a part that goes at a rate while
a signal is on.

The rate is a number of the part's units a second per unit of its one
source, or a law of several sources; with `law=` or `ratio=` on the same
relation the part stands at that position plus what the rate has
carried. The engine keeps what the rate has carried as memory of its
own, captured where the rate's course can change, and the part stands
at `position + carried + (time - since) * (rate_then + rate_now) / 2`.

Every expected position is a closed form computed here in exact
rationals (`fractions.Fraction`) and rounded once to the nearest double;
every expected event instant is the exact root of that closed form at
the surface.
"""

import math
import struct
from fractions import Fraction as F

from machinome.motion.couplings import declared_relations
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Sim, State
from machinome.simulation import MachineError
from machinome.simulation.executor import _counting
from machinome.simulation.solving import TooManyEvents

from .base import BaseNodeTest
from .machine_project import motors
from .machine_project.parts import Dial


##############################################
# The words

class WordsTest(BaseNodeTest):
    """What `rate=` admits where the class body states it, and what it
    refuses there by name."""

    def test_a_number_a_law_of_several_sources_and_a_position(self):
        for machine, part in ((motors.SwitchMotor, 'shaft'),
                              (motors.Engine, 'crankshaft'),
                              (motors.MarbleCrank, 'crank'),
                              (motors.Astrarium, 'shaft')):
            with self.subTest(machine=machine.__name__):
                rated = [relation for relation in declared_relations(machine)
                         if relation.rate is not None]
                self.assertEqual(len(rated), 1)
                self.assertIn(part, rated[0].described())

    def test_a_number_reads_one_source(self):
        with self.assertRaises(TypeError) as caught:
            class Twice(AssemblyNode):
                key = Driver(default=0.0)
                throttle = Driver(default=0.0)
                crankshaft = Dial()

                (key & throttle).drives(crankshaft.turn, rate=6)
        message = str(caught.exception)
        self.assertIn('rate=6', message)
        self.assertIn('key', message)
        self.assertIn('throttle', message)
        self.assertIn('law factory', message)

    def test_a_rate_moves_one_part(self):
        with self.assertRaises(TypeError) as caught:
            class Pair(AssemblyNode):
                on = Driver(default=0.0)
                left = Dial()
                right = Dial()

                on.drives(left.turn & right.turn, rate=6)
        message = str(caught.exception)
        self.assertIn('left.turn', message)
        self.assertIn('right.turn', message)
        self.assertIn('ONE part', message)

    def test_a_position_law_does_not_read_its_own_part(self):
        def held(sources, target):
            return lambda on, angle: angle

        def speed(sources, target):
            return lambda on, angle: 6 * on

        with self.assertRaises(TypeError) as caught:
            class Itself(AssemblyNode):
                on = Driver(default=0.0)
                shaft = Dial()

                (on & shaft.turn).drives(shaft.turn, law=held, rate=speed)
        message = str(caught.exception)
        self.assertIn('shaft.turn', message)
        self.assertIn('position', message)
        self.assertIn('Only its rate', message)
        self.assertIn('rate=speed', message)

    def test_a_rate_is_a_number_or_a_law_factory(self):
        for rate in ('fast', float('inf'), True):
            with self.subTest(rate=rate):
                with self.assertRaises(TypeError) as caught:
                    class Wrong(AssemblyNode):
                        on = Driver(default=0.0)
                        shaft = Dial()

                        on.drives(shaft.turn, rate=rate)
                self.assertIn(repr(rate), str(caught.exception))


##############################################
# The closed forms

class Segment:
    """`value(t) = a + b (t - t0) + c (t - t0)^2` on `[t0, t1]`, every
    number an exact rational."""

    def __init__(self, t0, t1, a, b, c):
        self.t0, self.t1, self.a, self.b, self.c = t0, t1, a, b, c

    def value(self, t):
        u = t - self.t0
        return self.a + self.b * u + self.c * u * u

    def slope(self, t):
        return self.b + 2 * self.c * (t - self.t0)


def trace(t0, v0, pieces):
    """A part's timeline from `(t0, v0)`: each piece `(t1, s0, s1)` a
    stretch over which its SLOPE -- the rate, plus the velocity of a
    stated position -- goes straight from `s0` to `s1`."""
    t0, v0 = F(t0), F(v0)
    segments = []
    for t1, s0, s1 in pieces:
        t1, s0, s1 = F(t1), F(s0), F(s1)
        c = (s1 - s0) / (2 * (t1 - t0)) if t1 != t0 else F(0)
        segment = Segment(t0, t1, v0, s0, c)
        segments.append(segment)
        v0 = segment.value(t1)
        t0 = t1
    return segments


def value_at(segments, t):
    t = F(t)
    for segment in segments:
        if segment.t0 <= t <= segment.t1:
            return segment.value(t)
    raise ValueError(f'{float(t)} outside the timeline')


def root_fraction(x, bits=200):
    """`sqrt(x)` as a rational within `2**-bits`."""
    if x == 0:
        return F(0)
    scale = 1 << bits
    return F(math.isqrt(x.numerator * x.denominator * scale * scale),
             x.denominator * scale)


def crossings(segments, levels, direction):
    """Every instant the timeline reaches one of `levels` moving in
    `direction` (+1 up, -1 down), in time order: `(instant, level)`."""
    found = []
    for segment in segments:
        span = segment.t1 - segment.t0
        for level in levels:
            a, b, c = segment.a - F(level), segment.b, segment.c
            if c == 0:
                roots = [] if b == 0 else [-a / b]
            else:
                disc = b * b - 4 * c * a
                if disc < 0:
                    continue
                root = root_fraction(disc)
                roots = [(-b - root) / (2 * c), (-b + root) / (2 * c)]
            for u in roots:
                if 0 < u <= span and segment.slope(segment.t0 + u) \
                        * direction > 0:
                    found.append((segment.t0 + u, F(level)))
    return sorted(found)


def multiples(step, low, high, offset=0):
    """Every `offset + k * step` in `[low, high]`."""
    k0 = math.floor((F(low) - offset) / step)
    k1 = math.ceil((F(high) - offset) / step)
    return [F(offset) + k * F(step) for k in range(k0, k1 + 1)
            if F(low) <= F(offset) + k * F(step) <= F(high)]


def ulps(expected, value):
    """How many doubles `value` lies past `expected`, signed."""
    def ordinal(x):
        i = struct.unpack('<q', struct.pack('<d', x))[0]
        return i if i >= 0 else -(i & 0x7fffffffffffffff)

    return ordinal(value) - ordinal(expected)


def switched(sim, name, value):
    """An input switched where it stands, in zero time."""
    sim.signal(name, to=value, duration=0)


class Checked:
    """A script's record: where the part stood at each check."""

    def __init__(self, sim, part):
        self.sim = sim
        self.part = part
        self.positions = []
        self.events = []

    def value(self):
        node = self.sim.node
        for segment in self.part.split('.'):
            node = getattr(node, segment)
        return node.value

    def run(self, seconds):
        ran = self.sim.run(seconds)
        self.events.extend(ran.commits)
        return ran

    def check(self, label):
        self.positions.append((label, self.sim.time, self.value()))


class ClosedFormTest(BaseNodeTest):
    """Positions at scripted instants, bit-identical to the closed form
    rounded once."""

    def assertAtClosedForm(self, checked, segments):
        self.assertTrue(checked.positions)
        for label, instant, value in checked.positions:
            with self.subTest(check=label):
                self.assertEqual(value, float(value_at(segments, instant)))


class MotorTest(ClosedFormTest):

    def test_a_switched_motor(self):
        sim = Sim(motors.SwitchMotor())
        checked = Checked(sim, 'shaft.turn')
        switched(sim, 'current', 1)
        checked.run(10)
        checked.check('after 10 s on')
        switched(sim, 'current', 0)
        checked.run(5)
        checked.check('after 5 s off')
        switched(sim, 'current', 1)
        checked.run(10)
        checked.check('after 10 s on again')
        self.assertAtClosedForm(checked, trace(0, 0, [
            (10, 6, 6), (15, 0, 0), (25, 6, 6)]))
        self.assertEqual(sim.state['presses'], 2)

    def test_the_engine_switched(self):
        sim = Sim(motors.Engine())
        checked = Checked(sim, 'crankshaft.turn')
        checked.run(5)
        checked.check('5 s before the key')
        switched(sim, 'key', 1)
        checked.run(10)
        checked.check('10 s at throttle 1')
        switched(sim, 'throttle', 2)
        checked.run(1)
        checked.check('throttle to 2 at once, 1 s')
        switched(sim, 'key', 0)
        checked.run(2)
        checked.check('key off, 2 s')
        checked.run(5)
        checked.check('5 s more')
        switched(sim, 'key', 1)
        checked.run(1)
        checked.check('key on again, 1 s')
        self.assertAtClosedForm(checked, trace(0, 0, [
            (5, 0, 0), (15, 600, 600), (16, 1200, 1200), (23, 0, 0),
            (24, 1200, 1200)]))

    GLIDE = trace(0, 0, [(1, 600, 600), (F(3, 2), 600, 1200),
                         (2, 1200, 1200)])

    def test_a_glide_in_one_run(self):
        sim = Sim(motors.Engine())
        checked = Checked(sim, 'crankshaft.turn')
        switched(sim, 'key', 1)
        checked.run(1)
        checked.check('1 s at throttle 1')
        sim.signal('throttle', to=2, duration=0.5)
        checked.run(1)
        checked.check('throttle 1 to 2 over 0.5 s, one run of 1 s')
        self.assertAtClosedForm(checked, self.GLIDE)

    def test_a_glide_split_across_runs(self):
        sim = Sim(motors.Engine())
        checked = Checked(sim, 'crankshaft.turn')
        switched(sim, 'key', 1)
        checked.run(1)
        sim.signal('throttle', to=2, duration=0.5)
        checked.run(0.25)
        checked.check('a quarter second into the glide')
        checked.run(0.75)
        checked.check('the glide ended, half a second at 1200')
        self.assertAtClosedForm(checked, self.GLIDE)

    def test_the_key_off_during_a_glide(self):
        sim = Sim(motors.Engine())
        checked = Checked(sim, 'crankshaft.turn')
        switched(sim, 'key', 1)
        checked.run(1)
        sim.signal('throttle', to=2, duration=0.5)
        checked.run(0.25)
        checked.check('a quarter second into the glide')
        switched(sim, 'key', 0)
        checked.run(0.5)
        checked.check('key off, the glide runs out')
        switched(sim, 'key', 1)
        checked.run(0.25)
        checked.check('key on at throttle 2, a quarter second')
        self.assertAtClosedForm(checked, trace(0, 0, [
            (1, 600, 600), (F(5, 4), 600, 900), (F(7, 4), 0, 0),
            (2, 1200, 1200)]))

    def test_the_engine_through_zero_rate(self):
        sim = Sim(motors.ReversibleEngine())
        checked = Checked(sim, 'crankshaft.turn')
        switched(sim, 'key', 1)
        checked.run(0.5)
        checked.check('half a second at throttle 1')
        sim.signal('throttle', to=-1, duration=1)
        checked.run(1.5)
        checked.check('throttle 1 to -1 over 1 s, then half a second')
        self.assertAtClosedForm(checked, trace(0, 0, [
            (F(1, 2), 600, 600), (F(3, 2), 600, -600), (2, -600, -600)]))

    def test_the_marble_crank(self):
        sim = Sim(motors.MarbleCrank())
        checked = Checked(sim, 'crank.turn')
        switched(sim, 'running', 1)
        sim.signal('angle', to=540, duration=2)
        checked.run(4)
        checked.check('motor on, angle 0 to 540 over 2 s, 4 s')
        switched(sim, 'running', 0)
        sim.signal('angle', to=720, duration=2)
        checked.run(2)
        checked.check('motor off, angle 540 to 720 over 2 s')
        sim.signal('angle', to=0, duration=4)
        checked.run(1)
        checked.check('angle 720 to 0 over 4 s, 1 s in')
        switched(sim, 'running', 1)
        checked.run(3)
        checked.check('the motor switched on while the angle glides, 3 s')
        # The slope is the angle's velocity plus 45 while running.
        self.assertAtClosedForm(checked, trace(0, 0, [
            (2, 270 + 45, 270 + 45), (4, 45, 45), (6, 90, 90),
            (7, -180, -180), (10, -135, -135)]))


class ChainTest(ClosedFormTest):
    """A part driven from a motor's part by `ratio=`, and one placed by a
    law of its angle, stand where the motor's part does, through their
    relations."""

    def test_a_gear_and_a_pendulum_follow_the_motor(self):
        from machinome.math import sin

        sim = Sim(motors.Train())
        for seconds in (0.5, 1.25, 3.0):
            with self.subTest(seconds=seconds):
                sim.run(seconds)
                rotor = float(F(90) * F(sim.time))
                self.assertEqual(sim.node.rotor.turn.value, rotor)
                self.assertEqual(sim.node.gear.turn.value, -0.5 * rotor)
                self.assertEqual(
                    sim.node.pendulum.turn.value,
                    motors.AMPLITUDE * sin(motors.SWINGS * rotor))


class MemoryTest(BaseNodeTest):
    """The memory a motor keeps is not listed in `sim.state`; a snapshot
    carries it; the part's position is read from the part."""

    def test_the_memory_is_carried_by_a_snapshot_and_not_listed(self):
        sim = Sim(motors.Engine())
        switched(sim, 'key', 1)
        sim.signal('throttle', to=2, duration=0.5)
        sim.run(0.25)
        self.assertEqual(sorted(sim.state), [
            'key', 'sparks', 'throttle', 'time', 'turns'])
        snapshot = sim.snapshot()
        self.assertGreater(set(snapshot.values), set(sim.state))
        stood = sim.node.crankshaft.turn.value
        sim.run(2)
        later = sim.node.crankshaft.turn.value
        sim.restore(snapshot)
        self.assertEqual(sim.node.crankshaft.turn.value, stood)
        # The glide was ended by the restore, where the throttle stood.
        sim.signal('throttle', to=2, duration=0.25)
        sim.run(2)
        self.assertEqual(sim.node.crankshaft.turn.value, later)

    def test_a_glide_ends_where_a_snapshot_taken_during_it_is_restored(self):
        """The current glides from 1 to 0 over half a second; a snapshot
        a quarter of a second in, restored, leaves the current at 0.5 with
        no signal on its way, and the shaft goes on at 3 degrees a second
        from where it stood: 15 + (6 + 3) / 2 / 4 = 16.125, then 3 a
        second. The same in a new simulation the snapshot is restored
        into."""
        sim = Sim(motors.SwitchMotor())
        switched(sim, 'current', 1)
        sim.run(2.5)
        sim.signal('current', to=0, duration=0.5)
        sim.run(0.25)
        snapshot = sim.snapshot()
        sim.run(1)
        other = Sim(motors.SwitchMotor())
        for restored in (sim, other):
            with self.subTest(simulation='same' if restored is sim
                              else 'new'):
                restored.restore(snapshot)
                self.assertEqual(restored.node.shaft.turn.value, 16.125)
                restored.run(1)
                self.assertEqual(restored.node.shaft.turn.value, 19.125)
                restored.run(1)
                self.assertEqual(restored.node.shaft.turn.value, 22.125)

    def test_a_state_names_no_memory(self):
        sim = Sim(motors.Engine())
        memory = sorted(set(sim.snapshot().values) - set(sim.state))
        self.assertTrue(memory)
        with self.assertRaises(ValueError) as caught:
            Sim(motors.Engine(), state={memory[0]: 1.0})
        self.assertNotIn(memory[0], str(caught.exception).split(
            'declared:')[1])


##############################################
# Events reading a motor's part

def merged(*named):
    """`(name, instant)` of every crossing of every list, in time
    order."""
    found = [(instant, name) for name, events in named
             for instant, _level in events]
    return [(name, instant) for instant, name in sorted(found)]


def short(commit):
    """The state a commit wrote: the name an event is known by here."""
    names = sorted(commit.targets)
    return names[0] if len(names) == 1 else '+'.join(names)


class EventTest(ClosedFormTest):
    """Events reading a motor's part, found at the closed form's
    instants, in order, landed in the clock."""

    def assertEventsAt(self, checked, expected):
        found = [(short(commit), commit.time) for commit in checked.events]
        self.assertEqual([name for name, _ in found],
                         [name for name, _ in expected])
        for (name, instant), (_, exact) in zip(found, expected):
            with self.subTest(event=name, exact=float(exact)):
                self.assertTrue(math.isclose(instant, float(exact),
                                             rel_tol=1e-14, abs_tol=1e-14),
                                (instant, float(exact)))

    def test_a_turn_counter_on_a_switched_motor(self):
        sim = Sim(motors.FastMotor())
        checked = Checked(sim, 'shaft.turn')
        switched(sim, 'enabled', 1)
        checked.run(10)
        checked.check('after 10 s on')
        switched(sim, 'enabled', 0)
        checked.run(5)
        checked.check('after 5 s off')
        switched(sim, 'enabled', 1)
        checked.run(10)
        checked.check('after 10 s on again')
        segments = trace(0, 0, [(10, motors.FAST, motors.FAST), (15, 0, 0),
                                (25, motors.FAST, motors.FAST)])
        self.assertAtClosedForm(checked, segments)
        self.assertEventsAt(checked, merged(('turns', crossings(
            segments, [360 * k for k in range(1, 7)], +1))))
        self.assertEqual(sim.state['turns'], 5)

    def engine_events(self, segments):
        """Turns at every whole turn passed forward; sparks half a turn
        past each."""
        low = min(segment.value(segment.t0) for segment in segments)
        high = max(max(segment.value(segment.t0), segment.value(segment.t1))
                   for segment in segments)
        return merged(
            ('turns', crossings(segments, [m for m in multiples(360, low, high)
                                           if m > 0], +1)),
            ('sparks', crossings(segments, multiples(360, low, high, 180),
                                 +1)))

    def test_turns_and_sparks_of_the_engine_switched(self):
        sim = Sim(motors.Engine())
        checked = Checked(sim, 'crankshaft.turn')
        checked.run(5)
        switched(sim, 'key', 1)
        checked.run(10)
        switched(sim, 'throttle', 2)
        checked.run(1)
        switched(sim, 'key', 0)
        checked.run(2)
        checked.run(5)
        switched(sim, 'key', 1)
        checked.run(1)
        checked.check('the end')
        segments = trace(0, 0, [(5, 0, 0), (15, 600, 600), (16, 1200, 1200),
                                (23, 0, 0), (24, 1200, 1200)])
        self.assertAtClosedForm(checked, segments)
        expected = self.engine_events(segments)
        self.assertEqual(len(expected), 46)
        self.assertEventsAt(checked, expected)

    def test_turns_and_sparks_while_the_throttle_glides(self):
        sim = Sim(motors.Engine())
        checked = Checked(sim, 'crankshaft.turn')
        switched(sim, 'key', 1)
        checked.run(1)
        sim.signal('throttle', to=2, duration=0.5)
        with _counting() as counts:
            checked.run(1)
        checked.check('the end')
        segments = MotorTest.GLIDE
        self.assertAtClosedForm(checked, segments)
        self.assertEventsAt(checked, self.engine_events(segments))
        self.assertGreater(counts['quadratic_solves'], 0)

    def test_a_backward_counter_through_zero_rate(self):
        sim = Sim(motors.ReversibleEngine())
        checked = Checked(sim, 'crankshaft.turn')
        switched(sim, 'key', 1)
        checked.run(0.5)
        sim.signal('throttle', to=-1, duration=1)
        checked.run(1.5)
        segments = trace(0, 0, [(F(1, 2), 600, 600), (F(3, 2), 600, -600),
                                (2, -600, -600)])
        levels = [360 * k for k in range(-3, 4)]
        expected = merged(
            ('turns', crossings(segments, [level for level in levels
                                           if level > 0], +1)),
            ('backs', crossings(segments, levels, -1)))
        self.assertEqual([round(float(instant), 4) for _, instant in expected],
                         [0.6127, 1.3873, 2.0])
        self.assertEventsAt(checked, expected)

    def test_a_position_and_a_rate_and_their_turns(self):
        sim = Sim(motors.MarbleCrank())
        checked = Checked(sim, 'crank.turn')
        switched(sim, 'running', 1)
        sim.signal('angle', to=540, duration=2)
        checked.run(4)
        checked.check('4 s')
        switched(sim, 'running', 0)
        sim.signal('angle', to=720, duration=2)
        checked.run(2)
        checked.check('6 s')
        sim.signal('angle', to=0, duration=4)
        checked.run(1)
        switched(sim, 'running', 1)
        checked.run(3)
        checked.check('10 s')
        self.assertEqual([value for _, _, value in checked.positions],
                         [720.0, 900.0, 315.0])
        self.assertEventsAt(checked, [('turns', F(8, 7)), ('turns', F(4))])

    def test_the_astrarium_stops_ten_degrees_ahead_of_the_weight(self):
        sim = Sim(motors.Astrarium())
        checked = Checked(sim, 'shaft.turn')
        checked.run(20)
        checked.check('20 s from rest: held at wind + 10')
        sim.signal('wind', to=8, duration=4)
        checked.run(4)
        checked.check('wind 0 to 8 over 4 s: resumed at once')
        sim.signal('wind', to=0, duration=4)
        checked.run(4)
        checked.check('wind 8 to 0 over 4 s: held early')
        switched(sim, 'enabled', 0)
        sim.signal('wind', to=-10, duration=2)
        checked.run(2)
        checked.check('disabled, wind 0 to -10 over 2 s: held')
        switched(sim, 'enabled', 1)
        sim.signal('wind', to=20, duration=3)
        checked.run(3)
        checked.check('enabled, wind -10 to 20 over 3 s: resumed')
        # By hand: one degree a second to 10 at 10 s, held to 20; then
        # one a second while the wind rises at two; with the wind
        # falling at two, `3u - 4` holds it at 76/3; held through 30;
        # resumed when the wind passes 16/3, at 30 + 23/15.
        resumed = 30 + F(23, 15)
        segments = trace(0, 0, [(10, 1, 1), (20, 0, 0), (24, 1, 1),
                                (F(76, 3), 1, 1), (resumed, 0, 0),
                                (33, 1, 1)])
        # Where the weight releases the shaft, at 20 s, the switch lands
        # on the first instant its level reads released, a double past
        # the exact one, and the shaft stands that much behind the
        # closed form from then on: by these doubles.
        self.assertEqual([ulps(float(value_at(segments, instant)), value)
                          for _label, instant, value in checked.positions],
                         [0, -2, -1, -1, -1])
        self.assertEventsAt(checked, [('halts', F(10)), ('halts', F(76, 3))])


##############################################
# Refused

class RefusalTest(BaseNodeTest):
    """What a motor's part cannot carry, refused by name, changing
    nothing: at construction where the tree alone says so, when the
    signal that would cause it is sent, and a run that would chatter."""

    def assertUnchanged(self, sim, state, part):
        self.assertEqual(sim.state, state)
        self.assertEqual(part(), part.stood)

    def test_a_rate_curved_in_a_source_an_event_reads_the_part_of(self):
        with self.assertRaises(MachineError) as caught:
            Sim(motors.SineRate())
        message = str(caught.exception)
        self.assertIn('throttle drives crankshaft.turn', message)
        self.assertIn('crankshaft.turn', message)
        self.assertIn("curves as 'throttle' moves", message)
        self.assertIn('sin', message)

    def refused(self, sim, *signals):
        """The last of `signals` refused, nothing changed: the bank, the
        part and the signals already on their way."""
        for name, words in signals[:-1]:
            sim.signal(name, **words)
        state = sim.state
        name, words = signals[-1]
        with self.assertRaises(MachineError) as caught:
            sim.signal(name, **words)
        self.assertEqual(sim.state, state)
        ran = sim.run(0)
        self.assertEqual(sorted(one.input for one in ran.signals),
                         sorted(name for name, _words in signals[:-1]))
        return str(caught.exception)

    def test_a_cam_over_a_part_whose_rate_glides(self):
        message = self.refused(Sim(motors.Cam()),
                               ('throttle', {'to': 2, 'duration': 1}))
        self.assertIn('crankshaft.turn', message)
        self.assertIn('(key, throttle) drives crankshaft.turn', message)
        self.assertIn("signal('throttle', ...)", message)
        self.assertIn('abs((crankshaft.turn - 180))', message)
        # Switched in zero time, the rate does not glide: admitted.
        sim = Sim(motors.Cam())
        switched(sim, 'throttle', 2)
        sim.run(1)
        self.assertEqual(sim.node.crankshaft.turn.value, 1200.0)

    def test_a_rate_multiplying_two_sources_gliding_together(self):
        message = self.refused(Sim(motors.ProductRate()),
                               ('key', {'to': 0, 'duration': 1}),
                               ('throttle', {'to': 2, 'duration': 1}))
        self.assertIn('(key, throttle) drives crankshaft.turn', message)
        self.assertIn('key, throttle', message)
        self.assertIn('multiplies', message)
        self.assertIn("signal('throttle', ...)", message)

    def test_a_rate_curved_in_a_gliding_source(self):
        message = self.refused(Sim(motors.SineRateUnread()),
                               ('throttle', {'to': 2, 'duration': 1}))
        self.assertIn('throttle drives crankshaft.turn', message)
        self.assertIn('sin', message)
        self.assertIn('curves as throttle glides', message)
        # Switched in zero time, it is admitted, and exact.
        from machinome.math import sin

        sim = Sim(motors.SineRateUnread())
        switched(sim, 'throttle', 2)
        sim.run(1)
        self.assertEqual(sim.node.crankshaft.turn.value,
                         motors.R * sin(2.0))

    def test_a_motors_part_multiplied_by_a_gliding_input(self):
        message = self.refused(Sim(motors.CubicPart()),
                               ('throttle', {'to': 2, 'duration': 1}),
                               ('gain', {'to': 2, 'duration': 1}))
        self.assertIn('crankshaft.turn', message)
        self.assertIn('gain', message)
        self.assertIn('throttle', message)
        self.assertIn("signal('gain', ...)", message)

    def test_a_part_against_a_stop_that_retreats_more_slowly(self):
        sim = Sim(motors.Astrarium())
        sim.run(20)
        state = sim.state
        snapshot = sim.snapshot()
        stood = sim.node.shaft.turn.value
        sim.signal('wind', to=2, duration=4)
        with self.assertRaises(TooManyEvents) as caught:
            sim.run(4)
        message = str(caught.exception)
        self.assertIn('(enabled, wind, shaft.turn) drives shaft.turn',
                      message)
        self.assertIn('(shaft.turn - wind) < 10', message)
        self.assertIn('retreats more slowly', message)
        self.assertEqual(sim.state, state)
        self.assertEqual(sim.snapshot(), snapshot)
        self.assertEqual(sim.node.shaft.turn.value, stood)


##############################################
# A range after a motor: judged, not refused (ruling 18)

class RangeAfterAMotorTest(BaseNodeTest):
    """A range on a part a `rate=` relation moves, directly or through the
    relations after it, is judged as a range the engine cannot follow
    is: the simulation is built, the range is no stop and halts no
    signal, and a run that ends with the part beyond it, or stands
    beyond it at a `sim.every` instant, is refused naming the joint, the
    side, the bound and the value, committing nothing."""

    def refused(self, sim, seconds):
        from machinome.motion.joints import JointRangeError

        before = (sim.state, sim.snapshot(), sim.commits)
        with self.assertRaises(JointRangeError) as caught:
            sim.run(seconds)
        self.assertEqual((sim.state, sim.snapshot(), sim.commits), before)
        return str(caught.exception)

    def test_a_range_on_a_motors_part_is_judged(self):
        sim = Sim(motors.RangedMotor(), record=10)
        self.assertEqual(sim._machine.bounds, ())
        self.assertEqual([coordinate for coordinate, _why
                          in sim._machine.judged], ['slide.travel'])
        switched(sim, 'on', 1)
        happened = sim.run(4)
        self.assertEqual(happened.stops, ())
        self.assertEqual(sim.node.slide.travel.value, 40.0)
        self.assertEqual(sim.state['presses'], 1)
        message = self.refused(sim, 2)
        self.assertIn('slide', message)
        self.assertIn("joint 'travel'", message)
        self.assertIn('above its high bound', message)
        self.assertIn('50', message)
        self.assertIn('60.0', message)
        self.assertEqual(sim.node.slide.travel.value, 40.0)

    def test_a_shaft_and_the_gear_after_it_are_judged(self):
        sim = Sim(motors.RangedShaft())
        self.assertEqual(sim._machine.bounds, ())
        self.assertEqual(sorted(coordinate for coordinate, _why
                                in sim._machine.judged),
                         ['gear.turn', 'shaft.turn'])
        # The scenario of the requirement: two seconds at thirty a
        # second stand, two more are refused.
        switched(sim, 'on', 1)
        happened = sim.run(2)
        self.assertEqual(happened.stops, ())
        self.assertEqual(sim.node.shaft.turn.value, 60.0)
        self.assertEqual(sim.node.gear.turn.value, -30.0)
        state = sim.state
        message = self.refused(sim, 2)
        self.assertIn('shaft', message)
        self.assertIn('above its high bound', message)
        self.assertIn('120.0', message)
        self.assertEqual(sim.state, state)
        self.assertEqual(sim.node.shaft.turn.value, 60.0)

    def test_the_gear_after_the_motor_is_judged_on_its_own(self):
        sim = Sim(motors.RangedShaft())
        switched(sim, 'on', 1)
        message = self.refused(sim, 2.5)
        # The shaft at 75 stands inside its range; the gear at -37.5
        # does not.
        self.assertIn('gear', message)
        self.assertIn('below its low bound', message)
        self.assertIn('-30', message)
        self.assertIn('-37.5', message)

    def test_it_is_judged_at_each_every_instant(self):
        sim = Sim(motors.RangedShaft())
        seen = []
        sim.every(1.0, lambda: seen.append(sim.node.gear.turn.value))
        switched(sim, 'on', 1)
        message = self.refused(sim, 5)
        self.assertEqual(seen, [-15.0, -30.0])
        self.assertIn('gear', message)
        self.assertIn('-45.0', message)

    def test_it_halts_no_signal(self):
        sim = Sim(motors.RangedShaft())
        sim.signal('on', to=1, duration=1)
        happened = sim.run(1)
        self.assertEqual([(signal.input, signal.status, signal.admitted)
                          for signal in happened.signals],
                         [('on', 'completed', 1.0)])
        self.assertEqual(happened.stops, ())
        self.assertEqual(sim.node.shaft.turn.value, 15.0)

    def test_a_stop_stated_in_the_rate_law_never_meets_the_refusal(self):
        sim = Sim(motors.StoppedShaft())
        self.assertEqual([coordinate for coordinate, _why
                          in sim._machine.judged], ['shaft.turn'])
        switched(sim, 'on', 1)
        sim.every(1.0, lambda: None)
        happened = sim.run(10)
        self.assertEqual(happened.stops, ())
        self.assertEqual(sim.node.shaft.turn.value, 90.0)
        sim.run(10)
        self.assertEqual(sim.node.shaft.turn.value, 90.0)


##############################################
# The scenarios of the requirement

def speed(sources, target):
    return lambda key, throttle: 360 * key * throttle


def at_angle(sources, target):
    return lambda angle, running: angle


def ten_while_running(sources, target):
    return lambda angle, running: 10 * running


class SpeedEngine(AssemblyNode):
    key = Driver(default=0.0, range=(0, 1))
    throttle = Driver(default=0.0, range=(0, 1))
    presses = State(default=0, dtype=int)

    crank = Dial()

    (key & throttle).drives(crank.turn, rate=speed)
    (key & presses).commits(presses, at=motors.pressed, law=motors.one_more)


class SetCrank(AssemblyNode):
    angle = Driver(default=0.0)
    running = Driver(default=0.0, range=(0, 1))
    presses = State(default=0, dtype=int)

    crank = Dial()

    (angle & running).drives(crank.turn, law=at_angle, rate=ten_while_running)
    (running & presses).commits(presses, at=motors.pressed,
                                law=motors.one_more)


class ScenarioTest(BaseNodeTest):

    def test_a_rate_of_several_sources(self):
        sim = Sim(SpeedEngine())
        switched(sim, 'key', 1)
        switched(sim, 'throttle', 0.5)
        sim.run(2)
        self.assertEqual(sim.node.crank.turn.value, 360.0)

    def test_a_gliding_rate_is_exact(self):
        sim = Sim(SpeedEngine())
        switched(sim, 'key', 1)
        sim.run(0)
        sim.signal('throttle', to=1, duration=2)
        sim.run(2)
        self.assertEqual(sim.node.crank.turn.value, 360.0)

    def test_a_position_and_a_rate_on_one_relation(self):
        sim = Sim(SetCrank(), state={'angle': 30.0})
        self.assertEqual(sim.node.crank.turn.value, 30.0)
        switched(sim, 'running', 1)
        sim.run(3)
        self.assertEqual(sim.node.crank.turn.value, 60.0)

    def test_an_event_reads_a_motors_part(self):
        sim = Sim(motors.FastMotor())
        switched(sim, 'enabled', 1)
        ran = sim.run(9)
        self.assertEqual([(commit.time, commit.targets)
                          for commit in ran.commits],
                         [(4.0, {'turns': 1}), (8.0, {'turns': 2})])


##############################################
# A run is never refused for being long (ruling 20)

class LongRunTest(BaseNodeTest):
    """A motor's events and a rate's switches are as many as the time a
    run covers honestly holds, and none is refused for their number;
    a part against a stop that retreats more slowly than it advances,
    which switches with no time passing between, still is."""

    def test_a_minute_of_a_motor_turning_sixty_times_a_second(self):
        sim = Sim(motors.SixtyHertz())
        ran = sim.run(60)
        self.assertEqual(len(ran.commits), 3600)
        self.assertEqual(sim.state['turns'], 3600)
        self.assertEqual(sim.node.shaft.turn.value, motors.SIXTY * 60)
        # Each turn lands at the representable instant nearest its exact
        # one on the far side, k / 60 seconds.
        for index, commit in enumerate(ran.commits, start=1):
            exact = float(F(index, 60))
            self.assertLessEqual(abs(commit.time - exact),
                                 2 * math.ulp(exact))
            self.assertEqual(commit.targets, {'turns': index})
        self.assertEqual(ran.commits[-1].time, 60.0)

    def test_a_rate_that_switches_at_every_turn_over_a_long_run(self):
        # An even turn takes 360 / QUICK seconds and an odd one twice
        # that, so ten seconds hold 666 pairs of turns, one more turn and
        # half of the next: 1333 switches at a whole turn and 666 at a
        # whole pair, 1999 in all.
        sim = Sim(motors.Alternating())
        sim.run(10)
        self.assertAlmostEqual(sim.node.shaft.turn.value,
                               666 * 720 + 360 + 180, places=6)

    def test_a_part_against_a_slower_stop_says_what_it_does(self):
        sim = Sim(motors.Astrarium())
        sim.run(20)
        state = sim.state
        sim.signal('wind', to=2, duration=4)
        with self.assertRaises(TooManyEvents) as caught:
            sim.run(4)
        message = str(caught.exception)
        self.assertIn('retreats more slowly', message)
        self.assertIn('no time passing', message)
        self.assertNotIn('shorter runs', message)
        self.assertNotIn('on one run', message)
        self.assertEqual(sim.state, state)
