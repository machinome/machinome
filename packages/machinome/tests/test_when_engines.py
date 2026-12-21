# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""A conditional in the running and clocked engines, and the version
of a document that publishes one.

The originating project is the Pobeda car (`pobeda-car-1955`, in the
catalogue's `engines-reconstruction` repository): its seat is held where
it stands until the lever is lifted, a bound its builder could state only
by multiplying by a comparison (OpenSpec change `choose-by-a-condition`).
`tests/when_project` holds the seat written both ways.
"""
import math

import machinome.math as m
from machinome.motion.joints import Bound, Prismatic
from machinome.motion.ports import Time
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Sim, State
from machinome.simulation.enumeration import bind_declared_defaults
from machinome.simulation.program import UnsupportedLaw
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


class RunningLawTest(BaseNodeTest):
    """A running law whose side not chosen leaves its domain."""

    def test_no_tick_is_refused_and_the_jump_is_subtracted(self):
        from .running_project.machine import Feed

        node = Feed()
        sim = Sim(node, 0.05, record=20)
        start = sim.state['follower.travel']
        # A third of 0.05 a tick: the condition flips inside the second
        # tick, and the root of a negative is the side not chosen from
        # the fourth on.
        sim.move('feed', to=0.2, duration=0.3)
        sim.run(0.4)
        self.assertAlmostEqual(sim.state['feed'], 0.2, places=12)
        self.assertAlmostEqual(sim.state['follower.travel'] - start,
                               math.sqrt(0.05) - math.sqrt(0.1), places=12)
        self.assertEqual([one.primitive for one in sim.crossings], ['<'])

    def test_a_range_bound_holding_a_conditional(self):
        from .running_project.machine import LatchedSeat

        sim = Sim(LatchedSeat(), 0.05)
        held = sim.move('slide', by=5.0, duration=0.1)
        sim.run(0.2)
        self.assertEqual(held.status, 'blocked')
        self.assertEqual(sim.state['seat.travel'], 0.0)
        sim.move('handle', to=1.0, duration=0.1)
        sim.run(0.2)
        freed = sim.move('slide', by=30.0, duration=0.2)
        sim.run(0.3)
        self.assertEqual(freed.status, 'blocked')
        self.assertAlmostEqual(sim.state['seat.travel'], 20.0, places=9)


def fed_by(law):
    """A `Feed`-like running machine whose one law is `law(feed)`."""
    class Fed(AssemblyNode):
        time = Time.running()
        feed = Driver(default=0.0, unit=Label('mm'))
        follower = Carriage()
        feed.drives(follower.travel, law=lambda source, target: law)
    return Fed


class ClassificationTest(BaseNodeTest):
    """A conditional over two affine sides is classified affine, over a
    kinked side kinked, and over a curved side not at all: the published
    `affine` flag the viewer counts, and the shape the run solves by."""

    def classified(self, law):
        published = document(fed_by(law)())
        edges = [entry for entry in published['program']['edges']
                 if entry['kind'] == 'law']
        self.assertEqual(len(edges), 1)
        self.assertIsNotNone(edges[0]['plans'][0])
        sim = Sim(fed_by(law)(), 0.05)
        key = sim._run.keys['follower.travel']
        edge = sim._run.program.determiner[key]
        return edges[0]['affine'], edge.shapes[edge.gives.index(key)]

    def test_both_sides_affine(self):
        self.assertEqual(self.classified(
            lambda feed: m.when(feed < 0.05, 2 * feed, 0.1 - feed)),
            ([True], 'affine'))

    def test_one_side_kinked(self):
        self.assertEqual(self.classified(
            lambda feed: m.when(feed < 0.05, m.abs(feed - 0.02), feed)),
            ([False], 'kinked'))

    def test_one_side_curved(self):
        self.assertEqual(self.classified(
            lambda feed: m.when(feed < 0.05, m.sqrt(0.1 - feed), 0)),
            ([False], None))


def divided(x, f):
    """`x` divided by the sign of `f` where `f` has one, and `x` itself
    where it has none: the side not chosen divides by zero, and its kink,
    `abs`, has a level that cannot be computed there."""
    s = m.sign(f)
    return m.when(s != 0, m.abs(x / s), x)


class KinkInASide(AssemblyNode):
    time = Time.running()
    x = Driver(default=0.0, unit=Label('mm'))
    # Not zero at first: the machine is posed with plain numbers when it
    # is built, and there Python computes both sides.
    f = Driver(default=1.0, unit=None)
    out = Carriage(travel=Prismatic(axis=(1, 0, 0), range=(None, 4.0)))
    (x & f).drives(out.travel, law=lambda sources, targets: divided)


class KinkInASideTest(BaseNodeTest):
    """A kink inside a side whose level cannot be evaluated at a point
    cuts nothing there."""

    def test_the_stop_is_solved_past_a_kink_not_chosen(self):
        sim = Sim(KinkInASide(), 0.05, record=20)
        key = sim._run.keys['out.travel']
        edge = sim._run.program.determiner[key]
        self.assertEqual(edge.shapes[edge.gives.index(key)], 'kinked')
        sim.move('f', to=0.0, duration=0.1)
        sim.run(0.2)
        self.assertEqual(sim.state['f'], 0.0)
        moved = sim.move('x', by=10.0, duration=0.2)
        sim.run(0.3)
        self.assertEqual(moved.status, 'blocked')
        self.assertAlmostEqual(sim.state['out.travel'], 4.0, places=9)
        # Inside a tick (2.5 a tick), so the stop is located by the law's
        # cuts: the kink not chosen cuts nothing, and the side chosen,
        # `x`, is solved.
        self.assertEqual([(stop.coordinate, stop.bound, stop.value)
                          for stop in sim.stops],
                         [('out.travel', 'high', 4.0)])
        self.assertAlmostEqual(sim.stops[0].t, 0.6, places=9)


class StandingSide(AssemblyNode):
    """A running range bound whose side not chosen fails in its STANDING
    part only: `sqrt(5 - x)` reads the bounded coordinate's own value,
    which a bound searched along a tick reads where the tick began, so
    once the seat stands past 5 it is the root of a negative on every
    point of every tick in which the push moves. The seat starts at 0,
    because the machine is posed with plain numbers when it is built,
    and there Python computes both sides."""
    time = Time.running()
    slide = Driver(default=0.0, unit=Label('mm'))
    handle = Driver(default=2.0, unit=Label('mm'))
    push = Driver(default=0.0, unit=Label('mm'))
    lever = Pin()
    other = Pin()
    seat = Carriage(travel=Prismatic(axis=(1, 0, 0), range=(None, Bound(
        lambda x, h, p: m.when(h > 1, 20.0, 10.0 + p * m.sqrt(5 - x)),
        reads=(lever.lift, other.lift)))))
    slide.drives(seat.travel, ratio=1.0)
    handle.drives(lever.lift, ratio=1.0)
    push.drives(other.lift, ratio=1.0)


class MovingSide(AssemblyNode):
    """A running range bound whose side not chosen fails in its MOVING
    part only: `sqrt(3 - p)` moves with the push, and fails at the points
    of a tick after the push passes 3."""
    time = Time.running()
    slide = Driver(default=0.0, unit=Label('mm'))
    handle = Driver(default=2.0, unit=Label('mm'))
    push = Driver(default=0.0, unit=Label('mm'))
    lever = Pin()
    other = Pin()
    seat = Carriage(travel=Prismatic(axis=(1, 0, 0), range=(None, Bound(
        lambda x, h, p: m.when(h > 1, 20.0, 10.0 + m.sqrt(3 - p)),
        reads=(lever.lift, other.lift)))))
    slide.drives(seat.travel, ratio=1.0)
    handle.drives(lever.lift, ratio=1.0)
    push.drives(other.lift, ratio=1.0)


class SideNotChosenInARangeBoundTest(BaseNodeTest):
    """A side not chosen raises nothing and contributes nothing, in a
    running range bound searched along the tick's path: whether it fails
    in the part that stands still over the tick, or in the part that
    moves, from a point inside a tick or from a tick's first point."""

    def pushed_then_slid(self, cls, push, seat=0.0):
        sim = Sim(cls(), 0.05, record=40)
        self.assertEqual(sim.state['lever.lift'], 2.0)
        if seat:
            sim.move('slide', to=seat, duration=0.1)
            sim.run(0.2)
        self.assertEqual(sim.state['seat.travel'], seat)
        # The push moves a read of the bound, 0.875 a tick, while the
        # seat and the lever stand: the bound is searched on each tick.
        pushed = sim.move('push', by=push, duration=push / 0.875 * 0.05)
        sim.run(push / 0.875 * 0.05 + 0.1)
        self.assertEqual(pushed.status, 'completed')
        self.assertAlmostEqual(sim.state['other.lift'], push, places=9)
        self.assertEqual(sim.state['seat.travel'], seat)
        self.assertEqual(sim.stops, [])
        # The side chosen is the stop.
        slid = sim.move('slide', by=30.0, duration=0.2)
        sim.run(0.3)
        self.assertEqual(slid.status, 'blocked')
        self.assertAlmostEqual(sim.state['seat.travel'], 20.0, places=9)

    def test_a_standing_part_that_fails(self):
        # The seat stands at 8; eight ticks of push, each binding a
        # standing part that fails.
        self.pushed_then_slid(StandingSide, 7.0, seat=8.0)

    def test_a_moving_part_that_fails_inside_a_tick(self):
        # Four ticks of push: only the last passes 3, after its first
        # point, so no tick begins where the side not chosen fails.
        self.pushed_then_slid(MovingSide, 3.5)

    def test_a_moving_part_that_fails_from_a_ticks_first_point(self):
        # Eight ticks of push: from the fifth on, each tick begins past 3,
        # where the standing part the tick before left is the same.
        self.pushed_then_slid(MovingSide, 7.0)


def refused_law(law):
    class Refused(AssemblyNode):
        time = Time.running()
        a = Driver(default=0.0)
        b = Driver(default=0.0)
        out = Arbor()
        (a & b).drives(out.turn, law=lambda sources, targets: law)
    return Refused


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

    def test_a_running_law_with_a_jump_inside_a_side_is_refused(self):
        for law, jump in (
                (lambda a, b: m.when(a > 0, m.floor(b), 0), 'floor'),
                (lambda a, b: m.when(a > 0, m.when(b > 0, 1, 2) + a, 0), '>'),
                (lambda a, b: m.when(a > 0, a, b % 3), '%')):
            with self.subTest(jump=jump):
                with self.assertRaises(UnsupportedLaw) as caught:
                    Sim(refused_law(law)(), 0.05)
                message = str(caught.exception)
                self.assertIn('Refused', message)
                self.assertIn('out.turn', message)
                self.assertIn('side of a conditional', message)
                self.assertIn(jump, message)

    def test_a_clocked_bound_with_a_jump_inside_a_side_is_refused(self):
        bench = refused_bound(lambda x, h: m.when(h >= 1, m.floor(x), x))
        with self.assertRaises(UnsupportedLaw) as caught:
            Sim(bench())
        message = str(caught.exception)
        self.assertIn("seat.travel", message)
        self.assertIn('side of a conditional', message)
        self.assertIn('floor', message)

    def test_a_running_range_bound_admits_a_jump_inside_a_side(self):
        """A running machine's declared range bound is evaluated at a
        point and its stop searched, not planned: a jump inside a side of
        a conditional there is admitted as any jump there is."""
        class SteppedSeat(AssemblyNode):
            time = Time.running()
            slide = Driver(default=0.0, unit=Label('mm'))
            handle = Driver(default=0.0, unit=Label('mm'))
            lever = Pin()
            seat = Carriage(travel=Prismatic(axis=(1, 0, 0), range=(
                None, Bound(lambda x, h: m.when(h >= 1, 20.0 * m.floor(h), x),
                            reads=(lever.lift,)))))
            slide.drives(seat.travel, ratio=1.0)
            handle.drives(lever.lift, ratio=1.0)

        sim = Sim(SteppedSeat(), 0.05, record=40)
        held = sim.move('slide', by=5.0, duration=0.1)
        sim.run(0.2)
        self.assertEqual(held.status, 'blocked')
        self.assertEqual(sim.state['seat.travel'], 0.0)
        sim.move('handle', to=1.0, duration=0.1)
        sim.run(0.2)
        freed = sim.move('slide', by=30.0, duration=0.2)
        sim.run(0.3)
        self.assertEqual(freed.status, 'blocked')
        self.assertAlmostEqual(sim.state['seat.travel'], 20.0, places=9)
        self.assertEqual([(stop.coordinate, stop.bound, stop.value)
                          for stop in sim.stops][-1],
                         ('seat.travel', 'high', 20.0))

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
        sim = Sim(refused_law(law)(), 0.05)
        sim.move('a', to=3.0, duration=0.2)
        sim.run(0.3)
        self.assertEqual(sim.state['a'], 3.0)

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


def one_sided(sources, targets):
    return lambda crank, shift, other: m.when(shift > 0.5, crank,
                                              other + crank)


def other_sided(sources, targets):
    return lambda crank, shift, other: m.when(shift <= 0.5, crank,
                                              other + crank)


def selected_block():
    class Selected(AssemblyNode):
        """Two laws that each read the other in one side only, on the
        sides of one selection that never meet: a cycle in their union,
        an order on every piece."""
        time = Time.running()
        crank = Driver(default=0.0, unit=Label('deg'))
        shift = Driver(default=0.0, unit=None)
        p = Arbor()
        q = Arbor()
        (crank & shift & q.turn).drives(p.turn, law=one_sided)
        (crank & shift & p.turn).drives(q.turn, law=other_sided)

        def simulate(self):
            if self.p.turn.value is None:
                self.p.turn = 0.0
            if self.q.turn.value is None:
                self.q.turn = 0.0
    return Selected


class BlockTest(BaseNodeTest):
    """A conditional reads, for the order of a block, every coordinate its
    condition or either of its sides reads: the union, as the viewer
    reads it."""

    def test_two_laws_reading_each_other_in_sides_never_chosen_together(
            self):
        with self.assertRaises(UnsupportedLaw) as caught:
            Sim(selected_block()(), 0.05)
        message = str(caught.exception)
        self.assertIn('form a cycle the run cannot order', message)
        self.assertIn('drives p.turn', message)
        self.assertIn('drives q.turn', message)


class PlainNumbersTest(BaseNodeTest):
    """Where the framework runs a model's own code on plain numbers, Python
    computes both sides before `when` receives them, so a side that cannot
    be computed there raises, chosen or not: the limit the manual states.
    These pin a limit that exists; they do not test a change."""

    def test_a_machine_whose_unchosen_side_cannot_be_computed_at_its_start(
            self):
        def started(law, at=0.0):
            class Divided(AssemblyNode):
                time = Time.running()
                a = Driver(default=at, unit=Label('mm'))
                follower = Carriage()
                a.drives(follower.travel,
                         law=lambda sources, targets: law)
            return Divided

        written = lambda a: m.when(a > 1, 1 / a, 0)  # noqa: E731
        with self.assertRaises(ZeroDivisionError):
            Sim(started(written)(), 0.05)
        # As the same law written without `when` would.
        with self.assertRaises(ZeroDivisionError):
            Sim(started(lambda a: (a > 1) * (1 / a))(), 0.05)
        # Started where the side can be computed, the machine builds, and
        # its steps then pass the zero, where only the side chosen counts.
        sim = Sim(started(written, at=2.0)(), 0.05)
        sim.move('a', to=-1.0, duration=0.3)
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

    def test_each_execution_kind_keeps_its_payload(self):
        from .running_project.machine import Feed
        from .when_project.model import Bench, Lamp

        for cls, payload in ((Lamp, None), (Feed, 'program'),
                             (Bench, 'clocked')):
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
