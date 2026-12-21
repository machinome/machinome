# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""A conditional in the one engine, and the version of a document that
publishes one.

The originating project is the Pobeda car (`pobeda-car-1955`, in the
catalogue's `engines-reconstruction` repository): its seat is held where
it stands until the lever is lifted, a bound its builder could state only
by multiplying by a comparison (OpenSpec change `choose-by-a-condition`).
`tests/when_project` holds the seat written both ways.
"""
import math

import machinome.math as m
from machinome.motion.joints import Bound, Prismatic
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Sim, State
from machinome.simulation.enumeration import bind_declared_defaults
from machinome.simulation.solving import UnsupportedLaw
from machinome.units.label import Label

from .base import BaseNodeTest
from .running_project.parts import Arbor, Carriage, Pin


def document(node):
    from .test_state_color import document as published
    return published(node)


#: One script of signals for both benches, each run for its second: the
#: lever down, then lifted, then down again; each slide asks for more
#: than the travel allows.
SEAT_SCRIPT = (
    ('slide', {'by': 5.0}),
    ('slide', {'to': -3.0}),
    ('lift', {'to': 1.0}),
    ('slide', {'by': 30.0}),
    ('slide', {'to': -30.0}),
    ('slide', {'to': 4.0}),
    ('lift', {'to': 0.0}),
    ('slide', {'by': 3.0}),
    ('slide', {'by': -3.0}),
)


def seat_record(cls):
    node = cls()
    bind_declared_defaults(node)
    sim = Sim(node)
    found = []
    for input_id, request in SEAT_SCRIPT:
        sim.signal(input_id, **request)
        result = sim.run(1)
        signal, = result.signals
        found.append({
            'bank': dict(sim.state),
            'admitted': signal.admitted,
            'commits': [(list(one.relations), one.time, one.signals,
                         dict(one.targets)) for one in result.commits],
            'stops': [(one.coordinate, one.side, one.bound, one.value,
                       one.time, one.signals) for one in result.stops],
        })
    return found


class SeatTest(BaseNodeTest):
    """The seat written with `when` is the seat the car writes."""

    def test_the_two_benches_agree_request_for_request(self):
        from .when_project.model import Bench, IdiomBench

        written = seat_record(Bench)
        idiom = seat_record(IdiomBench)
        self.assertEqual(written, idiom)
        # The script exercises the catch: held while the lever is down,
        # stopped at either end of the travel once it is lifted.
        self.assertEqual(written[0]['admitted'], 0.0)
        self.assertTrue(written[0]['stops'])
        sides = {stop[1] for step in written for stop in step['stops']}
        self.assertEqual(sides, {'low', 'high'})
        self.assertIn(20.0, [stop[2] for step in written[3:5]
                             for stop in step['stops']])
        self.assertIn(-20.0, [stop[2] for step in written[3:5]
                              for stop in step['stops']])


class RangeBoundTest(BaseNodeTest):
    """A declared range whose bounds hold a conditional."""

    def test_a_range_bound_holding_a_conditional(self):
        from .running_project.machine import LatchedSeat

        sim = Sim(LatchedSeat())
        sim.signal('slide', by=5.0, duration=0.1)
        held, = sim.run(0.2).signals
        self.assertEqual(held.status, 'blocked')
        self.assertEqual(sim.node.seat.travel.value, 0.0)
        sim.signal('handle', to=1.0, duration=0.1)
        sim.run(0.2)
        sim.signal('slide', by=30.0, duration=0.2)
        freed, = sim.run(0.3).signals
        self.assertEqual(freed.status, 'blocked')
        self.assertAlmostEqual(sim.node.seat.travel.value, 20.0, places=9)


def divided(x, f):
    """`x` divided by the sign of `f` where `f` has one, and `x` itself
    where it has none: the side not chosen divides by zero, and its kink,
    `abs`, has a level that cannot be computed there."""
    s = m.sign(f)
    return m.when(s != 0, m.abs(x / s), x)


class KinkInASide(AssemblyNode):
    x = Driver(default=0.0, unit=Label('mm'))
    # Not zero at first: the machine is posed with plain numbers when it
    # is built, and there Python computes both sides.
    f = Driver(default=1.0, unit=None)
    out = Carriage(travel=Prismatic(axis=(1, 0, 0), range=(None, 4.0)))
    (x & f).drives(out.travel, law=lambda sources, targets: divided)


def refused_bound(bound):
    class RefusedBench(AssemblyNode):
        slide = Driver(default=0.0, range=(-20.0, 20.0), unit=Label('mm'))
        lift = Driver(default=0.0, range=(0.0, 1.0))
        lifts = State(default=0, dtype=int)
        seat = Carriage(travel=Prismatic(axis=(1, 0, 0), range=(
            -20.0, Bound(bound, reads=(lift,)))))
        (lift & lifts).commits(
            lifts, at=lambda sources, targets: lambda lift, count: lift >= 1,
            law=lambda sources, targets: lambda lift, count: count + 1)
        slide.drives(seat.travel)
    return RefusedBench


class JumpInASideTest(BaseNodeTest):
    """A side of a conditional cannot itself jump in a planned law."""

    def test_a_clocked_bound_with_a_jump_inside_a_side_is_refused(self):
        bench = refused_bound(lambda x, h: m.when(h >= 1, m.floor(x), x))
        with self.assertRaises(UnsupportedLaw) as caught:
            Sim(bench())
        message = str(caught.exception)
        self.assertIn("seat.travel", message)
        self.assertIn('side of a conditional', message)
        self.assertIn('floor', message)

    def test_a_clocked_event_level_holding_a_conditional_is_refused(self):
        """An event level keeps its rule of exactly one jump node, which
        a conditional's condition beside the level's own comparison
        exceeds."""
        from machinome.simulation.clocked import ClockedError

        class Chosen(AssemblyNode):
            lift = Driver(default=0.0, range=(0.0, 1.0))
            lifts = State(default=0, dtype=int)
            (lift & lifts).commits(
                lifts,
                at=lambda sources, targets: lambda lift, count: m.when(
                    count > 0, lift, 2 * lift) >= 1,
                law=lambda sources, targets: lambda lift, count: count + 1)

        with self.assertRaises(ClockedError) as caught:
            Sim(Chosen())
        message = str(caught.exception)
        self.assertIn('its at= is not ONE jump node', message)
        self.assertIn('[>, >=]', message)

    def test_a_conditional_in_a_condition_is_accepted(self):
        law = lambda a, b: m.when(m.when(a > 0, a, b) > 1, 2 * a, 0)  # noqa

        class Conditioned(AssemblyNode):
            a = Driver(default=0.0)
            b = Driver(default=0.0)
            out = Arbor()
            (a & b).drives(out.turn, law=lambda sources, targets: law)

        sim = Sim(Conditioned())
        sim.signal('a', to=3.0, duration=0.2)
        sim.run(0.3)
        self.assertEqual(sim.state['a'], 3.0)
        self.assertEqual(sim.node.out.turn.value, 6.0)

    def test_a_commit_law_is_not_planned_and_not_refused(self):
        class Committed(AssemblyNode):
            lift = Driver(default=0.0, range=(0.0, 1.0))
            lifts = State(default=0, dtype=int)
            (lift & lifts).commits(
                lifts,
                at=lambda sources, targets: lambda lift, count: lift >= 1,
                law=lambda sources, targets: lambda lift, count: m.when(
                    lift >= 1, count + m.floor(lift), count))
        sim = Sim(Committed())
        sim.signal('lift', to=1.0)
        sim.run(1)
        self.assertEqual(sim.state['lifts'], 1)


class PlainNumbersTest(BaseNodeTest):
    """Where the framework runs a model's own code on plain numbers, Python
    computes both sides before `when` receives them, so a side that cannot
    be computed there raises, chosen or not: the limit the manual states.
    These pin a limit that exists; they do not test a change."""

    def test_a_machine_whose_unchosen_side_cannot_be_computed_at_its_start(
            self):
        def started(law, at=0.0):
            class Divided(AssemblyNode):
                a = Driver(default=at, unit=Label('mm'))
                follower = Carriage()
                a.drives(follower.travel,
                         law=lambda sources, targets: law)
            return Divided

        written = lambda a: m.when(a > 1, 1 / a, 0)  # noqa: E731
        with self.assertRaises(ZeroDivisionError):
            Sim(started(written)())
        # As the same law written without `when` would.
        with self.assertRaises(ZeroDivisionError):
            Sim(started(lambda a: (a > 1) * (1 / a))())
        # Started where the side can be computed, the machine builds, and
        # its steps then pass the zero, where only the side chosen counts.
        sim = Sim(started(written, at=2.0)())
        sim.signal('a', to=-1.0, duration=0.3)
        sim.run(0.4)
        self.assertEqual(sim.state['a'], -1.0)

    def test_a_posed_model_at_its_drivers_values(self):
        def rooted(at):
            class Rooted(AssemblyNode):
                lever = Driver(default=at, range=(0.0, 1.0))
                part = Arbor()

                def simulate(self):
                    self.part.translate(
                        [m.when(self.lever > 0.5,
                                m.sqrt(self.lever - 0.5), 0), 0, 0])
            return Rooted

        with self.assertRaisesRegex(ValueError, 'math domain error'):
            bind_declared_defaults(rooted(0.0)())
        # Posed where the side can be computed, it is not refused.
        bind_declared_defaults(rooted(1.0)())


class Placed(AssemblyNode):
    lever = Driver(default=0.0, range=(0.0, 1.0))
    part = Arbor()

    def simulate(self):
        self.part.translate([m.when(self.lever > 0.5, 10, 0), 0, 0])


class Bare(AssemblyNode):
    lever = Driver(default=0.0, range=(0.0, 1.0))
    part = Arbor()

    def simulate(self):
        self.part.translate([m.when(self.lever, 10, 0), 0, 0])


class AtOnce(AssemblyNode):
    lever = Driver(default=0.0, range=(0.0, 1.0))
    part = Arbor()

    def simulate(self):
        self.part.translate([m.when(True, 10, 0) + self.lever,
                             m.when(0, 5.0, 7.5), 0])


class Literal(AssemblyNode):
    lever = Driver(default=0.0, range=(0.0, 1.0))
    part = Arbor()

    def simulate(self):
        self.part.translate([10 + self.lever, 7.5, 0])


def published_of(cls):
    node = cls()
    bind_declared_defaults(node)
    return document(node)


class VersionTest(BaseNodeTest):
    """A document that publishes a conditional declares version 15."""

    def test_a_posed_placement_chosen_by_a_driver(self):
        result = published_of(Placed)
        self.assertEqual(result['version'], 15)
        self.assertNotIn('program', result)
        self.assertNotIn('clocked', result)
        operation = result['root']['children'][0]['operations'][0]
        self.assertEqual(operation[1][0], '((lever > 0.5) ? 10 : 0)')

    def test_a_condition_that_is_not_a_comparison(self):
        operation = published_of(Bare)['root']['children'][0]['operations'][0]
        self.assertEqual(operation[1][0], '((lever != 0) ? 10 : 0)')

    def test_a_machine_with_and_without_a_state_keeps_its_payload(self):
        from .when_project.model import Bench, Lamp

        for cls, payload in ((Lamp, None), (Bench, 'clocked')):
            with self.subTest(kind=cls.__name__):
                result = published_of(cls)
                self.assertEqual(result['version'], 15)
                self.assertEqual('program' in result, payload == 'program')
                self.assertEqual('clocked' in result, payload == 'clocked')

    def test_a_colour_choice_alone_keeps_version_14(self):
        from .when_project.model import IdiomLamp, Lamp

        idiom = published_of(IdiomLamp)
        written = published_of(Lamp)
        self.assertEqual(idiom['version'], 14)
        self.assertEqual(written['version'], 15)
        self.assertEqual(written['root']['children'][0]['color'],
                         idiom['root']['children'][0]['color'])
        self.assertEqual(set(written['root']['children'][0]['color']),
                         {'when', 'on', 'off'})

    def test_a_model_whose_choices_were_made_at_once_does_not_move(self):
        at_once = published_of(AtOnce)
        literal = published_of(Literal)
        self.assertEqual(at_once['version'], literal['version'])
        self.assertEqual(at_once['root']['children'],
                         literal['root']['children'])
        for key in ('drivers', 'instructions', 'bindings'):
            self.assertEqual(at_once.get(key), literal.get(key), key)
