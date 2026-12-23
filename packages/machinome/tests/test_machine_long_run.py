# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""One long run and the same time in pieces, where an event on the way
moves a part, or the limit it runs to.

Ruling 20: a run is never refused for being long. A state an event
writes is read by the stops of the rest of the run, so a signal is halted
where a run begun at that event halts it. Every expected value here is
computed by hand.
"""

from machinome.motion.joints import JointRangeError
from machinome.simulation import Sim
from machinome.simulation.executor import _counting

from .base import BaseNodeTest
from .machine_project.gate import Shut
from .machine_project.winder import Shutter, Winder


def went(sim, runs):
    """What consecutive runs did, as one run of the same time says it:
    the events, the stops, the last status of each signal and where the
    machine stands."""
    statuses = {}
    for ran in runs:
        for outcome in ran.signals:
            statuses[outcome.input] = (outcome.status, outcome.admitted)
    return {'state': sim.state,
            'commits': [commit for ran in runs for commit in ran.commits],
            'stops': [stop for ran in runs for stop in ran.stops],
            'signals': statuses}


def in_pieces(model, seconds, count, *signals):
    """The machine sent `signals` together and run for `seconds` in
    `count` equal runs."""
    sim = Sim(model())
    for name, words in signals:
        sim.signal(name, **words)
    return sim, [sim.run(seconds / count) for _ in range(count)]


class WinderTest(BaseNodeTest):
    """A weight whose thread runs out inside the run, in a turn that
    begins after the run does."""

    #: Eight turns in eight seconds, whose thread is out in the fifth.
    SIGNAL = ('crank', {'by': 2880.0, 'duration': 8})

    def test_one_run_is_the_same_as_its_pieces(self):
        whole = went(*in_pieces(Winder, 8, 1, self.SIGNAL))
        self.assertEqual(whole['state'],
                         {'crank': 1530.0, 'turns': 4, 'time': 8.0})
        self.assertEqual(whole['signals'], {'crank': ('blocked', 1530.0)})
        self.assertEqual([(commit.time, commit.targets)
                          for commit in whole['commits']],
                         [(1.0, {'turns': 1}), (2.0, {'turns': 2}),
                          (3.0, {'turns': 3}), (4.0, {'turns': 4})])
        stop, = whole['stops']
        self.assertEqual((stop.coordinate, stop.side, stop.bound, stop.value,
                          stop.time, stop.signals),
                         ('weight.travel', 'high', 42.5, 42.5, 4.25,
                          {'crank': 1530.0}))
        for count in (2, 4, 8, 16, 32):
            with self.subTest(pieces=count):
                self.assertEqual(
                    went(*in_pieces(Winder, 8, count, self.SIGNAL)), whole)

    def test_the_machine_stands_at_the_stop(self):
        sim, _runs = in_pieces(Winder, 8, 1, self.SIGNAL)
        self.assertEqual(sim.node.weight.travel.value, 42.5)
        # And the thread holds the next signal, and lets the crank back.
        sim.signal('crank', by=90.0)
        outcome, = sim.run(1).signals
        self.assertEqual((outcome.status, outcome.admitted), ('blocked', 0.0))
        sim.signal('crank', by=-45.0)
        outcome, = sim.run(1).signals
        self.assertEqual((outcome.status, outcome.admitted),
                         ('completed', -45.0))

    def test_a_run_split_at_its_instants_is_the_same(self):
        sim = Sim(Winder())
        sim.signal('crank', by=2880.0, duration=8)
        seen = []
        sim.every(2, lambda: seen.append(sim.node.weight.travel.value))
        ran = sim.run(8)
        self.assertEqual(went(sim, [ran]),
                         went(*in_pieces(Winder, 8, 1, self.SIGNAL)))
        self.assertEqual(seen, [20.0, 40.0, 42.5, 42.5])


class ShutterTest(BaseNodeTest):
    """A limit an event of one input moves, before a slide others
    carry."""

    #: Carried at 8 mm a second, the slide stands at 2 mm where the crank
    #: closes the limit and reaches its 3 mm an eighth of a second later.
    FEED = ('feed', {'to': 8.0})
    CLOSING = ('crank', {'by': 90.0, 'duration': 0.25})

    def same(self, *signals):
        """What one run of a second did, the same as in pieces of it."""
        whole = went(*in_pieces(Shutter, 1, 1, *signals))
        for count in (2, 4, 8, 16):
            with self.subTest(pieces=count):
                self.assertEqual(
                    went(*in_pieces(Shutter, 1, count, *signals)), whole)
        return whole

    def test_a_limit_closed_on_the_way_halts_the_slide(self):
        whole = self.same(self.CLOSING, self.FEED)
        self.assertEqual(whole['signals'], {'crank': ('completed', 90.0),
                                            'feed': ('blocked', 3.0)})
        self.assertEqual([commit.time for commit in whole['commits']], [0.25])
        stop, = whole['stops']
        self.assertEqual((stop.bound, stop.value, stop.time, stop.signals),
                         (3.0, 3.0, 0.375, {'feed': 3.0}))
        self.assertEqual((whole['state']['feed'], whole['state']['time']),
                         (3.0, 1.0))

    def test_a_limit_closed_and_opened_again_is_not_passed(self):
        """The crank closes it from a quarter of a second to half of one,
        where the slide would be at 4 mm: the slide is not carried through
        it because it stands open again where the run ends."""
        whole = self.same(('crank', {'by': 360.0}), self.FEED)
        self.assertEqual(whole['signals'], {'crank': ('completed', 360.0),
                                            'feed': ('blocked', 3.0)})
        self.assertEqual([commit.time for commit in whole['commits']],
                         [0.25, 0.5, 0.75, 1.0])
        self.assertEqual([stop.time for stop in whole['stops']], [0.375])

    def test_a_limit_opened_again_before_the_slide_comes_to_it(self):
        """Closed from a quarter of a second to half of one, and the
        slide comes to 3 mm at three quarters: nothing halts it."""
        whole = self.same(('crank', {'by': 180.0, 'duration': 0.5}),
                          ('feed', {'to': 4.0}))
        self.assertEqual(whole['signals'], {'crank': ('completed', 180.0),
                                            'feed': ('completed', 4.0)})
        self.assertEqual(whole['stops'], [])

    def test_two_slides_come_to_one_closed_limit_in_turn(self):
        whole = self.same(self.CLOSING, self.FEED, ('push', {'to': 4.0}))
        self.assertEqual([(stop.coordinate, stop.bound, stop.time,
                           stop.signals) for stop in whole['stops']],
                         [('slide.travel', 3.0, 0.375, {'feed': 3.0}),
                          ('tray.travel', 3.0, 0.75, {'push': 3.0})])

    def test_the_second_slide_goes_on_where_the_limit_opens_between(self):
        """The slide is halted at 0.375 s, the limit opens at half a
        second, and the tray passes 3 mm at three quarters."""
        whole = self.same(('crank', {'by': 180.0, 'duration': 0.5}),
                          self.FEED, ('push', {'to': 4.0}))
        self.assertEqual(whole['signals'], {'crank': ('completed', 180.0),
                                            'feed': ('blocked', 3.0),
                                            'push': ('completed', 4.0)})
        self.assertEqual([stop.time for stop in whole['stops']], [0.375])

    def test_two_signals_that_move_the_slide_together_are_both_halted(self):
        whole = self.same(self.CLOSING, ('feed', {'to': 4.0}),
                          ('trim', {'to': 4.0}))
        self.assertEqual(whole['signals'], {'crank': ('completed', 90.0),
                                            'feed': ('blocked', 1.5),
                                            'trim': ('blocked', 1.5)})
        stop, = whole['stops']
        self.assertEqual((stop.time, stop.signals),
                         (0.375, {'feed': 1.5, 'trim': 1.5}))

    def test_a_stop_met_after_the_slide_is_halted_is_listed_once(self):
        """The drawer's limit reads the shutter as the slide's does, and
        does not move when the crank closes it."""
        whole = self.same(self.CLOSING, self.FEED, ('draw', {'to': 10.0}))
        self.assertEqual([(stop.coordinate, stop.bound, stop.time,
                           stop.signals) for stop in whole['stops']],
                         [('slide.travel', 3.0, 0.375, {'feed': 3.0}),
                          ('drawer.travel', 5.0, 0.5, {'draw': 5.0})])

    def test_an_event_of_a_signal_of_no_duration_is_read_by_the_time_after(
            self):
        whole = self.same(('latch', {'to': 1.0, 'duration': 0}), self.FEED)
        self.assertEqual(whole['signals'], {'latch': ('completed', 1.0),
                                            'feed': ('blocked', 3.0)})
        self.assertEqual([stop.time for stop in whole['stops']], [0.375])

    def test_a_part_a_halted_signal_turns_goes_on_as_in_pieces(self):
        """The fan turns at a degree a second for each millimetre of the
        feed: 0.5625 while the feed rises to 3 mm, 1.875 after."""
        for count in (1, 2, 4, 8):
            with self.subTest(pieces=count):
                sim, _runs = in_pieces(Shutter, 1, count, self.CLOSING,
                                       self.FEED)
                self.assertAlmostEqual(sim.node.fan.turn.value, 2.4375,
                                       places=12)

    def test_a_slide_brought_back_inside_is_admitted(self):
        """The limit closes behind the slide, which its own signal
        carries back inside before the run ends."""
        sim = Sim(Shutter(), state={'feed': 8.0})
        sim.signal('crank', by=90.0, duration=0.25)
        sim.signal('feed', to=0.0)
        ran = sim.run(1)
        self.assertEqual({one.input: one.status for one in ran.signals},
                         {'crank': 'completed', 'feed': 'completed'})
        self.assertEqual(ran.stops, ())
        self.assertEqual(sim.state['feed'], 0.0)


class CarriedOutTest(BaseNodeTest):
    """An event that itself leaves a part outside its range refuses the
    run, however short: the refusal says so, and does not ask for shorter
    runs."""

    def test_the_run_is_refused_and_its_message_asks_for_no_split(self):
        for seconds in (1, 0.5):
            with self.subTest(seconds=seconds):
                sim = Sim(Shut())
                sim.signal('crank', by=400.0)
                before = (sim.state, sim.snapshot())
                with self.assertRaises(JointRangeError) as caught:
                    sim.run(seconds)
                message = str(caught.exception)
                self.assertIn('An event', message)
                self.assertIn('committed nothing', message)
                self.assertNotIn('plit', message)
                self.assertEqual((sim.state, sim.snapshot()), before)


class CostTest(BaseNodeTest):
    """What reading the stops again costs."""

    def test_only_the_stops_that_read_what_an_event_changed_are_read(self):
        # Two sides of one range, clipped where the run starts and at each
        # of the four turns that end in it; the last finds the stop.
        sim = Sim(Winder())
        sim.signal('crank', by=2880.0, duration=8)
        with _counting() as counts:
            sim.run(8)
        self.assertEqual((counts['events'], counts['bound_clips'],
                          counts['poses']), (4, 10, 1))
