# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The work the engine does, counted.

The counters are a private seam of the executor, off unless a test turns
them on and imported by no public module. They count work that does not
depend on the machine the suite runs on -- relations examined, calls to
the event locator, evaluations of an event level and of a bound level,
solves, poses, nodes of the published tree -- so the cost of the engine
is pinned by numbers a test can state exactly, where milliseconds could
only be recorded.

`TODAY` is what a fixed script of requests on the fixtures of
`tests/machine_project/` cost the executor when this file was written,
taken from the executor before signals and runs existed, and `RECORDS`
what the script did. Every later change to the engine is held to those
numbers by the same script sent as signals and runs.
"""

from machinome.simulation import Driver, Sim
from machinome.simulation.executor import _counting
from machinome.units.label import Label

from .base import BaseNodeTest
from .machine_project.clearing import Clearer
from .machine_project.counter import Counter, KinkedCounter
from .machine_project.gate import Gate
from .machine_project.parts import Dial
from .machine_project.pawl import Pawl, Stroke
from .machine_project.plays import PlayTrain, Pressed
from .machine_project.register import Register


#: The counters the executor keeps, every one present from the moment a
#: counting context opens.
COUNTERS = ('requests', 'events', 'commits', 'relations_examined',
            'next_event_calls', 'level_evaluations', 'solves',
            'quadratic_solves', 'kink_cut_calls', 'bound_clips',
            'bound_evaluations', 'poses', 'position_nodes')


#: The fixed script: per fixture, the model, the bank it starts from and
#: the requests made, each an input, `by` or `to`, and a value in design
#: units. Events rising and falling, a kinked level, a surface that reads
#: the state it commits, a register written by two inputs, a request
#: clipped by a ratchet, one stopped at zero travel and one stopped by a
#: plain range.
SCRIPT = {
    'counter': (Counter, None, (
        ('crank', 'by', 540.0),
        ('crank', 'by', 1080.0),
        ('crank', 'to', 3.0),
        ('crank', 'by', 3.0),
        ('crank', 'by', 3.0),
        ('crank', 'by', 3.0),
        ('crank', 'by', 720.0),
    )),
    'kinked': (KinkedCounter, None, (
        ('crank', 'by', -100.0),
        ('crank', 'by', 800.0),
    )),
    'register': (Register, None, (
        ('operand', 'to', 7),
        ('crank', 'by', 360.0),
        ('crank', 'by', 720.0),
        ('ring', 'by', 350.0),
        ('ring', 'to', 0.0),
        ('crank', 'by', 360.0),
    )),
    'clearing': (Clearer, {'dial.digit': 7}, (
        ('ring', 'by', 60.0),
        ('ring', 'to', 0.0),
        ('ring', 'by', 60.0),
    )),
    'pawl': (Pawl, None, (
        ('crank', 'by', 720.0),
        ('crank', 'by', -10.0),
        ('crank', 'by', 3.0),
        ('crank', 'by', 3.0),
        ('crank', 'by', 365.0),
    )),
    'stroke': (Stroke, None, (
        ('lift', 'by', 12.0),
        ('crank', 'by', 360.0),
        ('lift', 'by', -5.0),
    )),
}


#: What the script cost today, per fixture.
TODAY = {'counter': {'requests': 7,
                     'events': 6,
                     'commits': 6,
                     'relations_examined': 13,
                     'next_event_calls': 13,
                     'level_evaluations': 99,
                     'solves': 13,
                     'quadratic_solves': 0,
                     'kink_cut_calls': 0,
                     'bound_clips': 0,
                     'bound_evaluations': 0,
                     'poses': 7},
         'kinked': {'requests': 2,
                    'events': 1,
                    'commits': 1,
                    'relations_examined': 3,
                    'next_event_calls': 3,
                    'level_evaluations': 22,
                    'solves': 4,
                    'quadratic_solves': 0,
                    'kink_cut_calls': 3,
                    'bound_clips': 0,
                    'bound_evaluations': 0,
                    'poses': 2},
         'register': {'requests': 6,
                      'events': 7,
                      'commits': 7,
                      'relations_examined': 40,
                      'next_event_calls': 20,
                      'level_evaluations': 145,
                      'solves': 20,
                      'quadratic_solves': 0,
                      'kink_cut_calls': 0,
                      'bound_clips': 0,
                      'bound_evaluations': 0,
                      'poses': 6},
         'clearing': {'requests': 3,
                      'events': 3,
                      'commits': 3,
                      'relations_examined': 6,
                      'next_event_calls': 6,
                      'level_evaluations': 39,
                      'solves': 6,
                      'quadratic_solves': 0,
                      'kink_cut_calls': 0,
                      'bound_clips': 0,
                      'bound_evaluations': 0,
                      'poses': 3},
         'pawl': {'requests': 5,
                  'events': 3,
                  'commits': 3,
                  'relations_examined': 6,
                  'next_event_calls': 6,
                  'level_evaluations': 39,
                  'solves': 6,
                  'quadratic_solves': 0,
                  'kink_cut_calls': 0,
                  'bound_clips': 5,
                  'bound_evaluations': 10,
                  'poses': 5},
         'stroke': {'requests': 3,
                    'events': 1,
                    'commits': 1,
                    'relations_examined': 3,
                    'next_event_calls': 1,
                    'level_evaluations': 9,
                    'solves': 1,
                    'quadratic_solves': 0,
                    'kink_cut_calls': 0,
                    'bound_clips': 6,
                    'bound_evaluations': 10,
                    'poses': 3}}


#: What the script did today, per fixture and request: each event's
#: landing and the targets it wrote, the stops met by coordinate and
#: side, and the drivers and states after the request.
RECORDS = {'counter': [(((360.0, {'tens': 0, 'units': 1}),),
                        (),
                        {'crank': 540.0, 'tens': 0, 'units': 1}),
                       (((720.0, {'tens': 0, 'units': 2}),
                         (1080.0, {'tens': 0, 'units': 3}),
                         (1440.0, {'tens': 0, 'units': 4})),
                        (),
                        {'crank': 1620.0, 'tens': 0, 'units': 4}),
                       ((), (), {'crank': 3.0, 'tens': 0, 'units': 4}),
                       ((), (), {'crank': 6.0, 'tens': 0, 'units': 4}),
                       ((), (), {'crank': 9.0, 'tens': 0, 'units': 4}),
                       ((), (), {'crank': 12.0, 'tens': 0, 'units': 4}),
                       (((360.0, {'tens': 0, 'units': 5}),
                         (720.0, {'tens': 0, 'units': 6})),
                        (),
                        {'crank': 732.0, 'tens': 0, 'units': 6})],
           'kinked': [((), (), {'crank': -100.0, 'tens': 0, 'units': 0}),
                      (((360.0, {'tens': 0, 'units': 1}),),
                       (),
                       {'crank': 700.0, 'tens': 0, 'units': 1})],
           'register': [((),
                         (),
                         {'crank': 0,
                          'operand': 7,
                          'ring': 0.0,
                          'w0.digit': 0,
                          'w1.digit': 0,
                          'w2.digit': 0}),
                        (((360.0, {'w0.digit': 7, 'w1.digit': 0, 'w2.digit': 0}),),
                         (),
                         {'crank': 360.0,
                          'operand': 7,
                          'ring': 0.0,
                          'w0.digit': 7,
                          'w1.digit': 0,
                          'w2.digit': 0}),
                        (((720.0, {'w0.digit': 4, 'w1.digit': 1, 'w2.digit': 0}),
                          (1080.0, {'w0.digit': 1, 'w1.digit': 2, 'w2.digit': 0})),
                         (),
                         {'crank': 1080.0,
                          'operand': 7,
                          'ring': 0.0,
                          'w0.digit': 1,
                          'w1.digit': 2,
                          'w2.digit': 0}),
                        (((14.0, {'w0.digit': 0}),
                          (118.0, {'w1.digit': 0}),
                          (210.0, {'w2.digit': 0})),
                         (),
                         {'crank': 1080.0,
                          'operand': 7,
                          'ring': 350.0,
                          'w0.digit': 0,
                          'w1.digit': 0,
                          'w2.digit': 0}),
                        ((),
                         (),
                         {'crank': 1080.0,
                          'operand': 7,
                          'ring': 0.0,
                          'w0.digit': 0,
                          'w1.digit': 0,
                          'w2.digit': 0}),
                        (((1440.0, {'w0.digit': 7, 'w1.digit': 0, 'w2.digit': 0}),),
                         (),
                         {'crank': 1440.0,
                          'operand': 7,
                          'ring': 0.0,
                          'w0.digit': 7,
                          'w1.digit': 0,
                          'w2.digit': 0})],
           'clearing': [(((22.0, {'dial.digit': 0}), (50.0, {'dial.digit': 0})),
                         (),
                         {'dial.digit': 0, 'ring': 60.0}),
                        ((), (), {'dial.digit': 0, 'ring': 0.0}),
                        (((50.0, {'dial.digit': 0}),),
                         (),
                         {'dial.digit': 0, 'ring': 60.0})],
           'pawl': [(((360.0, {'tens': 0, 'units': 1}),
                      (720.0, {'tens': 0, 'units': 2})),
                     (),
                     {'crank': 720.0, 'tens': 0, 'units': 2}),
                    ((),
                     (('crank_dial.turn', 'low'),),
                     {'crank': 720.0, 'tens': 0, 'units': 2}),
                    ((), (), {'crank': 723.0, 'tens': 0, 'units': 2}),
                    ((), (), {'crank': 726.0, 'tens': 0, 'units': 2}),
                    (((1080.0, {'tens': 0, 'units': 3}),),
                     (),
                     {'crank': 1091.0, 'tens': 0, 'units': 3})],
           'stroke': [((),
                       (('plate.lift', 'high'),),
                       {'crank': 0, 'lift': 9.0, 'tens': 0, 'units': 0}),
                      (((360.0, {'tens': 0, 'units': 1}),),
                       (),
                       {'crank': 360.0, 'lift': 9.0, 'tens': 0, 'units': 1}),
                      ((), (), {'crank': 360.0, 'lift': 4.0, 'tens': 0, 'units': 1})]}


def signalled(sim, steps):
    """The same script as signals of the same travel, each followed by a
    run of its duration, as the records `RECORDS` holds: an event's
    landing is where the signalled input stood at it."""
    found = []
    for name, how, value in steps:
        sim.signal(name, **{how: value})
        ran = sim.run(1)
        found.append((
            tuple((commit.signals[name], dict(sorted(commit.targets.items())))
                  for commit in ran.commits),
            tuple((stop.coordinate, stop.side) for stop in ran.stops),
            inputs_and_states(sim)))
    return found


def inputs_and_states(sim):
    """The bank without the clock, which today's requests never move."""
    return {name: value for name, value in sim.state.items()
            if name != 'time'}


class CountingTest(BaseNodeTest):
    """The seam: a counting context of the executor."""

    def test_one_request_is_counted(self):
        sim = Sim(Counter())
        sim.signal('crank', by=540.0)
        with _counting() as counts:
            sim.run(1)
        self.assertEqual(sorted(counts), sorted(COUNTERS))
        self.assertEqual(counts['requests'], 1)
        self.assertEqual(counts['events'], 1)
        self.assertEqual(counts['poses'], 1)
        self.assertEqual(counts['relations_examined'], 2)
        self.assertEqual(counts['next_event_calls'], 2)
        self.assertEqual(counts['quadratic_solves'], 0)
        self.assertEqual(counts['bound_evaluations'], 0)
        self.assertGreater(counts['level_evaluations'], 0)

    def test_nothing_is_counted_outside_a_context(self):
        sim = Sim(Counter())
        with _counting() as counts:
            pass
        sim.signal('crank', by=540.0)
        sim.run(1)
        self.assertEqual(set(counts.values()), {0})


#: The counters a run with one signal on its way pins to today's: the
#: work of locating events. `bound_clips` and `bound_evaluations` are
#: bookkeeping a run may do less of, never more.
PINNED = ('events', 'commits', 'relations_examined', 'next_event_calls',
          'level_evaluations', 'solves', 'quadratic_solves',
          'kink_cut_calls')


class SignalledTest(BaseNodeTest):
    """The script as signals and runs costs what today's requests cost,
    and finds what they found."""

    def test_signals_find_what_requests_found(self):
        for fixture, (model, state, steps) in SCRIPT.items():
            with self.subTest(fixture=fixture):
                sim = Sim(model(), state=state)
                self.assertEqual(signalled(sim, steps), RECORDS[fixture])
                self.assertEqual(sim.time, float(len(steps)))

    def test_signals_cost_what_requests_cost(self):
        for fixture, (model, state, steps) in SCRIPT.items():
            with self.subTest(fixture=fixture):
                sim = Sim(model(), state=state)
                with _counting() as counts:
                    signalled(sim, steps)
                today = TODAY[fixture]
                self.assertEqual({name: counts[name] for name in PINNED},
                                 {name: today[name] for name in PINNED})
                # One pose a run, and one run a request.
                self.assertEqual(counts['requests'], today['requests'])
                self.assertEqual(counts['poses'], today['poses'])
                self.assertLessEqual(counts['bound_clips'],
                                     today['bound_clips'])
                self.assertLessEqual(counts['bound_evaluations'],
                                     today['bound_evaluations'])

    def test_a_run_with_nothing_on_its_way_does_no_work(self):
        """On a fixture where nothing reads the clock, a run with no
        signal on its way examines no relation and evaluates no level:
        it moves the clock and poses once."""
        for fixture, (model, state, _steps) in SCRIPT.items():
            with self.subTest(fixture=fixture):
                sim = Sim(model(), state=state)
                with _counting() as counts:
                    sim.run(10.0)
                self.assertEqual(counts, dict(
                    dict.fromkeys(COUNTERS, 0), requests=1, poses=1))


class MotorTest(BaseNodeTest):
    """A motor nothing reads costs a run nothing but its pose, however
    fast it turns and however the time is cut, and its part stands
    exactly where its rate has carried it."""

    def test_a_motor_nothing_reads_costs_nothing(self):
        from fractions import Fraction

        from .machine_project.motors import motor_class

        for rate in (6.0, 6000.0):
            model = motor_class(rate)
            for runs, seconds in ((1, 10.0), (1, 1000.0), (60, 1 / 60),
                                  (6000, 1 / 60)):
                with self.subTest(rate=rate, runs=runs, seconds=seconds):
                    sim = Sim(model())
                    sim.signal('current', to=1, duration=0)
                    sim.run(0)
                    with _counting() as counts:
                        for _ in range(runs):
                            sim.run(seconds)
                    self.assertEqual(counts, dict(
                        dict.fromkeys(COUNTERS, 0), requests=runs,
                        poses=runs))
                    self.assertEqual(
                        sim.node.shaft.turn.value,
                        float(Fraction(rate) * Fraction(sim.time)))


class StandingMotorTest(BaseNodeTest):
    """A motor that stands still costs a run nothing but its pose, an
    event that reads its part included: nothing the clock reaches moves,
    so no such event is looked for."""

    #: Machines whose motor stands still where they are built, all but the
    #: first two with an event reading the part it would move.
    STANDING = ('Flywheel', 'TwoMotors', 'OneTurnClutch', 'FastMotor',
                'MarbleCrank', 'Engine', 'ReversibleEngine')

    def resting(self, sim, runs=10):
        """What `runs` runs cost a machine nothing moves, asserted to be
        their poses alone, every part standing where it stood."""
        def standing():
            return {name: value for name, value in sim.snapshot().values
                    .items() if name != 'time'}

        before = standing()
        with _counting() as counts:
            for _ in range(runs):
                sim.run(1 / 60)
        self.assertEqual(counts, dict(
            dict.fromkeys(COUNTERS, 0), requests=runs, poses=runs))
        self.assertEqual(standing(), before)

    def test_a_motor_that_has_not_turned(self):
        from .machine_project import motors

        for name in self.STANDING:
            with self.subTest(machine=name):
                self.resting(Sim(getattr(motors, name)()))

    def test_a_motor_an_input_stops(self):
        from .machine_project.motors import FastMotor

        sim = Sim(FastMotor())
        sim.signal('enabled', to=1, duration=0.25)
        sim.run(5)
        turns = sim.state['turns']
        self.assertGreater(turns, 0)
        with _counting() as counts:
            sim.run(1)
        self.assertGreater(counts['level_evaluations'], 0)
        sim.signal('enabled', to=0, duration=0.25)
        sim.run(1)
        stopped = sim.node.shaft.turn.value
        self.resting(sim)
        self.assertEqual(sim.node.shaft.turn.value, stopped)

    def test_a_motor_an_event_stops(self):
        from .machine_project.motors import OneTurnClutch

        sim = Sim(OneTurnClutch())
        sim.signal('pedal', to=1, duration=0.25)
        # One run holds the press, the whole turn and the stop.
        self.assertEqual(len(sim.run(2).commits), 2)
        stopped = sim.node.shaft.turn.value
        self.assertAlmostEqual(stopped, 360, places=9)
        self.resting(sim)
        self.assertEqual(sim.node.shaft.turn.value, stopped)

    def test_its_event_is_found_again_when_it_turns(self):
        from .machine_project.motors import FastMotor

        rested, fresh = Sim(FastMotor()), Sim(FastMotor())
        for _ in range(64):
            rested.run(1 / 64)
        fresh.run(1)
        for sim in (rested, fresh):
            sim.signal('enabled', to=1, duration=0.25)
        found, wanted = rested.run(9), fresh.run(9)
        self.assertGreater(len(found.commits), 0)
        self.assertEqual([(one.relations, one.time, one.targets)
                          for one in found.commits],
                         [(one.relations, one.time, one.targets)
                          for one in wanted.commits])
        self.assertEqual(rested.snapshot().values, fresh.snapshot().values)


def train(parts, terms):
    """A machine of `parts` dials turned by one shaft, and the shaft by
    the crank through a law of `terms` additions: every dial's position
    is one multiplication over the shaft's whole expression. Its button
    places no part."""
    def long(source, target):
        def law(crank):
            turned = crank
            for term in range(1, terms + 1):
                turned = turned + term
            return turned
        return law

    class Train(Pressed):
        crank = Driver(default=0.0, unit=Label('deg'))
        shaft = Dial()
        dials = Dial().repeat(parts)

        crank.drives(shaft.turn, law=long)
        shaft.turn.drives(dials.turn, ratio=2.0)

    return Train


class PositionReadsTest(BaseNodeTest):
    """What the first signal of no duration asks: which inputs the
    parts' positions read, each with the first part that reads it."""

    def visited(self, parts, terms):
        """The nodes of the published tree the first signal of no
        duration visits."""
        sim = Sim(train(parts, terms)())
        with _counting() as counts:
            sim.signal('button', to=1, duration=0)
        return counts['position_nodes']

    def test_a_shared_expression_is_visited_once(self):
        """The shaft's expression, one name and two nodes a term, is
        visited once whatever the dials over it; a dial adds its own
        multiplication and ratio."""
        for parts, terms in ((5, 50), (10, 50), (20, 50), (20, 100)):
            with self.subTest(parts=parts, terms=terms):
                self.assertEqual(self.visited(parts, terms),
                                 1 + 2 * terms + 2 * parts)

    def test_it_is_asked_once(self):
        sim = Sim(train(5, 50)())
        sim.signal('button', to=1, duration=0)
        with _counting() as counts:
            sim.signal('button', to=1, duration=0)
            with self.assertRaises(ValueError):
                sim.signal('crank', to=1, duration=0)
        self.assertEqual(counts['position_nodes'], 0)

    def test_the_first_part_is_named_for_each_input(self):
        """The shaft for the crank, though every dial after it reads it
        too, in the words a refusal has."""
        sim = Sim(train(3, 4)())
        self.assertEqual(list(sim._machine._placed().items()),
                         [('crank', 'shaft')])
        with self.assertRaises(ValueError) as caught:
            sim.signal('crank', by=90, duration=0)
        self.assertEqual(
            str(caught.exception),
            "signal('crank', ...) gives duration=0, and the position of "
            "'shaft' reads 'crank': nothing moves in zero time. Give the "
            "signal a duration; a signal of zero duration is for an input "
            "that only triggers events.")

    def test_a_part_reads_what_an_earlier_part_does_not(self):
        """Three parts over one expression, each with an input of its
        own beside it: the first part answers for what they share, each
        for its own, a flexible part among them."""
        from .flexible_project.spring import Spring

        class Rig(Pressed):
            lift = Driver(default=0.0, unit=Label('mm'))
            preload = Driver(default=0.0, unit=Label('mm'))
            trim = Driver(default=0.0, unit=Label('deg'))
            first = Dial()
            spring = Spring()
            last = Dial()

            lift.drives(first.turn, law=lambda a, b: lambda x: 2 * x + 1)
            (first.turn & preload).drives(
                spring.height, law=lambda a, b: lambda x, y: 40 - x - y)
            (spring.height & trim).drives(
                last.turn, law=lambda a, b: lambda x, y: x + y)

        self.assertEqual(list(Sim(Rig())._machine._placed().items()),
                         [('lift', 'first'), ('preload', 'spring'),
                          ('trim', 'last')])

    def test_a_play_and_a_shared_quotient(self):
        """A follower reads its source and what the play holds; the
        gate's shutter reads the crank through an expression its
        document publishes apart."""
        self.assertEqual(list(Sim(PlayTrain())._machine._placed().items()),
                         [('_play0_held', 'y'), ('x', 'y'),
                          ('_play1_held', 'z')])
        self.assertEqual(list(Sim(Gate())._machine._placed().items()),
                         [('crank', 'shutter')])
