# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The instant of a test: elapsed seconds of the machine's clock.

`@testing_instant(t)` and `@testing_steps(n, end=)` name instants the
runner hands to `set_keyframe` unchanged, and `set_keyframe(t)` builds
the machine at rest -- every input where its snapshot states it, the
memory at its defaults -- and runs it to `t` with the signals that are
on by default and nothing sent, every event on the way committed.
`set_state(**inputs)` states where the inputs stand when the machine
starts, and `time=t` in the same call runs it from there.
"""

from unittest import TestCase

from machinome.math import floor
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Sim, State
from machinome.simulation.enumeration import bind_declared_defaults
# Aliased on import: pytest's default python_functions prefix ("test")
# would otherwise try to collect these factories themselves as tests,
# since they're plain module-level callables whose names start with it.
from machinome.test import testing_steps as make_steps, testing_instant as make_instant

from .base import BaseNodeTest
from .machine_project.parts import Dial


def whole_turns(sources, targets):
    return lambda crank, turns: floor(crank / 360)


def one_more(sources, targets):
    return lambda crank, turns: turns + 1


class Clock(AssemblyNode):
    """A hand a motor turns six degrees a second from the moment the
    machine is built, beside a `crank` input that poses a dial."""

    on = Driver(default=1.0, range=(0, 1))
    crank = Driver(default=0.0)

    hand = Dial()
    dial = Dial()

    on.drives(hand.turn, rate=6)
    crank.drives(dial.turn)


class Counter(AssemblyNode):
    """A crank a motor turns ninety degrees a second, and the whole
    turns it has made counted by a committing relation."""

    on = Driver(default=1.0, range=(0, 1))
    turns = State(default=0, dtype=int)

    crank = Dial()

    on.drives(crank.turn, rate=90)
    (crank.turn & turns).commits(turns, at=whole_turns, law=one_more)


class Wound(AssemblyNode):
    """A crank INPUT whose whole turns are counted: a start may state
    the crank where the count, at its default, disagrees with it."""

    crank = Driver(default=0.0)
    turns = State(default=0, dtype=int)

    dial = Dial()

    crank.drives(dial.turn)
    (crank & turns).commits(turns, at=whole_turns, law=one_more)


def loaded(factory):
    node = factory()
    bind_declared_defaults(node)
    return node


class TestingStepsTest(TestCase):

    def test_the_end_is_required(self):
        def method(): pass

        with self.assertRaises(TypeError) as caught:
            make_steps(3)(method)

        message = str(caught.exception)
        self.assertIn('@testing_steps(3)', message)
        self.assertIn('@testing_steps(3, end=seconds)', message)

    def test_steps_run_from_zero_to_the_end(self):
        def method(): pass
        method = make_steps(4, end=2.0)(method)

        self.assertEqual(method.testing_instants, [0, 2 / 3, 4 / 3, 2.0])

    def test_respects_nonzero_start(self):
        # Regression for B5: instants were computed as `i * step`,
        # entirely ignoring `start`, so a non-zero start was silently
        # dropped and the range was shifted back to [0, ...].
        def method(): pass
        method = make_steps(3, start=0.5, end=1.0)(method)

        instants = method.testing_instants
        self.assertEqual(len(instants), 3)
        for actual, expected in zip(instants, [0.5, 0.75, 1.0]):
            self.assertAlmostEqual(actual, expected)

    def test_last_instant_lands_exactly_on_end(self):
        # Float drift from repeated addition of `step` must not leave
        # the last instant short of (or past) `end`.
        def method(): pass
        method = make_steps(7, start=0.1, end=0.7)(method)

        self.assertEqual(method.testing_instants[-1], 0.7)

    def test_testing_instant_single_value(self):
        def method(): pass
        method = make_instant(0.3)(method)

        self.assertEqual(method.testing_instants, [0.3])


class InstantTest(BaseNodeTest):
    """An instant is the machine run from rest to it (ruling 10)."""

    def test_a_default_on_motor_stands_where_its_time_puts_it(self):
        node = loaded(Clock)
        node.set_keyframe(2.5)
        self.assertEqual(node.hand.turn.value, 15.0)

    def test_the_events_on_the_way_are_committed(self):
        # Ninety degrees a second: three whole turns by 13 seconds.
        node = loaded(Counter)
        node.set_keyframe(13.0)
        self.assertEqual(node.crank.turn.value, 1170.0)
        self.assertEqual(node._states['turns'], 3)
        # As a run of the same seconds from rest commits them.
        sim = Sim(Counter())
        sim.run(13.0)
        self.assertEqual(sim.state['turns'], 3)

    def test_each_instant_of_a_sweep_is_a_run_from_rest(self):
        def method(): pass
        instants = make_steps(4, end=2.0)(method).testing_instants
        swept = loaded(Clock)
        for instant in instants:
            swept.set_keyframe(instant)
            fresh = loaded(Clock)
            fresh.set_keyframe(instant)
            with self.subTest(instant=instant):
                self.assertEqual(swept.hand.turn.value,
                                 fresh.hand.turn.value)
                self.assertEqual(swept.hand.turn.value, 6 * instant)

    def test_instant_zero_is_rest(self):
        node = loaded(Counter)
        node.set_keyframe(13.0)
        node.set_keyframe(0)
        self.assertEqual(node.crank.turn.value, 0.0)
        self.assertEqual(node._states['turns'], 0)

    def test_an_instant_that_is_no_instant_is_refused(self):
        node = loaded(Clock)
        for instant in (-1.0, float('nan'), float('inf')):
            with self.subTest(instant=instant):
                with self.assertRaises(ValueError) as caught:
                    node.set_keyframe(instant)
                self.assertIn(repr(instant), str(caught.exception))


class StartTest(BaseNodeTest):
    """`set_state` says where the inputs stand when the machine starts
    (ruling 17)."""

    def test_a_start_is_not_a_motion(self):
        node = loaded(Wound)
        node.set_state(crank=30.0)
        self.assertEqual(node.dial.turn.value, 30.0)
        self.assertEqual(node._states['turns'], 0)

    def test_a_start_and_an_instant_together(self):
        node = loaded(Clock)
        node.set_state(time=10.0, crank=30.0)
        self.assertEqual(node.dial.turn.value, 30.0)
        self.assertEqual(node.hand.turn.value, 60.0)

    def test_an_instant_alone_is_a_keyframe(self):
        stated, keyframed = loaded(Clock), loaded(Clock)
        stated.set_state(time=2.5)
        keyframed.set_keyframe(2.5)
        self.assertEqual(
            [op.serialized for op in stated.hand.operations],
            [op.serialized for op in keyframed.hand.operations])
        for node in (stated, keyframed):
            node.clear_keyframe()
            self.assertEqual(node.hand.turn.value, 0.0)

    def test_an_instant_runs_from_the_start_stated(self):
        node = loaded(Clock)
        node.set_state(crank=30.0)
        node.set_keyframe(1.0)
        self.assertEqual(node.dial.turn.value, 30.0)
        self.assertEqual(node.hand.turn.value, 6.0)
        node.clear_keyframe()
        self.assertEqual(node.dial.turn.value, 30.0)
        self.assertEqual(node.hand.turn.value, 0.0)


class DisagreeingStartTest(BaseNodeTest):
    """A start the memory at its defaults disagrees with: the crank two
    turns in and the turn counter at zero (known point 7). What the
    engine does with it, shown."""

    def test_no_event_is_found_at_the_start(self):
        node = loaded(Wound)
        node.set_state(crank=720.0, time=1.0)
        self.assertEqual(node.dial.turn.value, 720.0)
        self.assertEqual(node._states['turns'], 0)
        sim = Sim(Wound(), state={'crank': 720.0}, record=10)
        self.assertEqual(sim.state['turns'], 0)
        self.assertEqual(sim.run(1).commits, ())

    def test_the_count_goes_on_from_its_default(self):
        sim = Sim(Wound(), state={'crank': 720.0}, record=10)
        sim.signal('crank', by=360.0)
        ran = sim.run(1)
        # One whole turn is crossed, at 1080, and the count reads one,
        # where a crank started at zero and turned three turns reads
        # three.
        self.assertEqual([commit.signals for commit in ran.commits],
                         [{'crank': 1080.0}])
        self.assertEqual(sim.state['turns'], 1)
