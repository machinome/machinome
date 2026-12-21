# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The work the engine does, counted.

The counters are a private seam of the executor, off unless a test turns
them on and imported by no public module. They count work that does not
depend on the machine the suite runs on -- relations examined, calls to
the event locator, evaluations of an event level and of a bound level,
solves, poses -- so the cost of the engine is pinned by numbers a test
can state exactly, where milliseconds could only be recorded.

`TODAY` is what a fixed script of requests on the fixtures of
`tests/clocked_project/` cost the executor when this file was written,
taken from the executor before signals and runs existed. Every later
change to the engine is held to those numbers.
"""

from machinome.simulation import Sim
from machinome.simulation.clocked import _counting

from .base import BaseNodeTest
from .clocked_project.clearing import Clearer
from .clocked_project.counter import Counter, KinkedCounter
from .clocked_project.pawl import Pawl, Stroke
from .clocked_project.register import Register


#: The counters the executor keeps, every one present from the moment a
#: counting context opens.
COUNTERS = ('requests', 'events', 'commits', 'relations_examined',
            'next_event_calls', 'level_evaluations', 'solves',
            'quadratic_solves', 'kink_cut_calls', 'bound_clips',
            'bound_evaluations', 'poses')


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


def requested(sim, steps):
    """Today's requests of one script, each through the engine's own
    request path (`sim.move` before it was refused on these machines),
    as the records `RECORDS` holds."""
    found = []
    for name, how, value in steps:
        request = sim._clocked.move(name, **{how: value})
        found.append((
            tuple((commit.value, dict(sorted(commit.targets.items())))
                  for commit in request.commits),
            tuple((stop.coordinate, stop.side) for stop in request.stops),
            inputs_and_states(sim)))
    return found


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


class TodayTest(BaseNodeTest):
    """The script, as today's requests, costs what it cost."""

    def test_the_script_costs_what_it_cost(self):
        for fixture, (model, state, steps) in SCRIPT.items():
            with self.subTest(fixture=fixture):
                sim = Sim(model(), state=state)
                with _counting() as counts:
                    found = requested(sim, steps)
                self.assertEqual(counts, TODAY[fixture])
                self.assertEqual(found, RECORDS[fixture])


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

        from .clocked_project.motors import motor_class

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
