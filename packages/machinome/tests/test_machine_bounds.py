# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A bound STOPS a run on its path.

The originating project is `projects/Calculators/Curta-Type-I-3x`, whose
eight interlocks are each a `Bound` on a joint and none of which needs a
framework idea this change does not already have. What the framework
could not do before this cycle was OBEY them: a request that would drive
a mechanism through a stop was refused WHOLE and committed nothing, which
is a machine no maker can operate.

The whole of the change is one step in FRONT of cycle 1's event loop: the
request's travel is CLIPPED to the largest fraction at which every
compiled constraint is still satisfied, and the events are then located
on the clipped path exactly as they are today. The stop is SOLVED, CUT or
PARTITIONED and never searched, and no tolerance is introduced anywhere.

Every expected number here is computed BY HAND. A test that asked the
implementation what the answer is would pass whatever the implementation
did.

OpenSpec change ``a-bound-stops-the-request``.
"""

import math
from fractions import Fraction
from itertools import permutations

from solid2 import cube

from machinome.expression_graph import free_names
from machinome.expression_graph import as_node
from machinome.motion.joints import Bound, Prismatic
from machinome.node.assembly import AssemblyNode
from machinome.node.frames import Frame
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver, Sim, State
from machinome.units.label import Label

from .base import BaseNodeTest
from .machine_project.bounds_unsupported import (Chattering, Curved,
                                                 HandBound,
                                                 OpaqueChain, PortRead,
                                                 SelfReadChain,
                                                 UnreachedRead)
from .machine_project.decorative import Decorative, Untouchable
from .machine_project.gate import Gate, Shut, hundredth, reaches, shuts
from .machine_project.lock import Kinked, Lock
from .machine_project.calculator import Standing
from .machine_project.outside import Outside
from .machine_project.freeze import Freeze
from .machine_project.pawl import (PITCH, Pawl, ScaledStroke, Stroke,
                                   TwoInputs, TwoStops)
from .machine_project.stops import (LEVER_REST, PLAY, SEAT, SHORT, SHORTER,
                                    SUMMED_RESTS, SUMMED_TARGETS, TARGET,
                                    Latches, LiftedLever, Pinned, PinnedByTwo,
                                    Seated, SeatedByTwo, ahead, behind,
                                    beside, lacking, lever, levers, paired,
                                    shared, summed, together)


def signalled(sim, input_id, **words):
    """One signal on `input_id`, run for its one second: the run, and
    what it says of the signal."""
    sim.signal(input_id, **words)
    ran = sim.run(1)
    found, = [one for one in ran.signals if one.input == input_id]
    return ran, found


def signalled_together(sim, seconds, **targets):
    """One signal to each of `targets`, sent at once and run for their
    `seconds`: the run, and what it says of each signal, by input."""
    for name, to in targets.items():
        sim.signal(name, to=to, duration=seconds)
    ran = sim.run(seconds)
    return ran, {one.input: one for one in ran.signals}


class CompileTest(BaseNodeTest):
    """Task 2.1: what construction compiles, and over what."""

    def test_the_pawl_compiles_one_constraint_over_the_bank(self):
        sim = Sim(Pawl())
        compiled = sim._machine.bounds
        self.assertEqual([(entry.coordinate, entry.side)
                          for entry in compiled],
                         [('crank_dial.turn', 'low')])
        # The chain is the composition of the relations that determine
        # the coordinate, down to the bank's own ids -- which for a dial
        # the crank drives directly is the crank and nothing else.
        self.assertEqual(free_names(as_node(compiled[0].chain)), {'crank'})

    def test_a_plain_numeric_range_compiles_both_sides(self):
        sim = Sim(Stroke())
        compiled = sim._machine.bounds
        self.assertEqual([(entry.coordinate, entry.side)
                          for entry in compiled],
                         [('plate.lift', 'low'), ('plate.lift', 'high')])
        self.assertEqual(free_names(as_node(compiled[0].chain)), {'lift'})


class RefusalTest(BaseNodeTest):
    """Task 2.3: what a stop cannot follow, refused BY NAME at
    construction -- and what the framework already refuses earlier."""

    def refusal(self, model):
        with self.assertRaises(Exception) as caught:
            Sim(model())
        return str(caught.exception)

    def judged(self, model):
        """What the machine says of the ranges it cannot follow, which it
        judges at the pose where a run ends (ruling 13 of
        ``unify-the-simulation-model``): these were refused at
        construction before it."""
        sim = Sim(model())
        return sim, dict(sim._machine.judged)

    def test_a_bounded_coordinate_bound_by_hand_is_judged(self):
        sim, judged = self.judged(HandBound)
        self.assertEqual(sorted(judged), ['plate.lift'])
        self.assertNotIn('plate.lift',
                         [bound.coordinate for bound in sim._machine.bounds])
        self.assertIn("the coordinate 'plate.lift'", judged['plate.lift'])
        self.assertIn('bound BY HAND', judged['plate.lift'])
        self.assertIn('HandBound.simulate()', judged['plate.lift'])

    def test_a_chain_through_a_law_that_is_not_an_expression_is_refused(self):
        message = self.refusal(OpaqueChain)
        self.assertIn("the coordinate 'plate.lift'", message)
        self.assertIn('cannot be applied to symbols', message)
        self.assertIn('machinome.math', message)

    def test_a_bound_reading_a_coordinate_bound_by_hand_is_judged(self):
        from machinome.motion.joints import JointRangeError

        sim, judged = self.judged(UnreachedRead)
        self.assertEqual(sorted(judged), ['slide.travel'])
        self.assertIn("its read 'plate.lift'", judged['slide.travel'])
        self.assertIn('bound BY HAND', judged['slide.travel'])
        self.assertIn('UnreachedRead.simulate()', judged['slide.travel'])
        # `9 - lift` with the lift at 2: judged where the run ends.
        sim.signal('feed', to=8.0)
        with self.assertRaises(JointRangeError) as caught:
            sim.run(1.0)
        self.assertIn('above its high bound', str(caught.exception))
        self.assertEqual(sim.state['feed'], 0.0)
        sim.signal('feed', to=6.0)
        sim.run(1.0)
        self.assertEqual(sim.node.slide.travel.value, 6.0)

    def test_a_bound_reading_a_plain_port_is_refused(self):
        message = self.refusal(PortRead)
        self.assertIn("reads 'belt.turn'", message)
        self.assertIn('the simulation does not bank', message)
        self.assertIn('a plain port or a derived coordinate', message)

    def test_a_curved_level_is_refused_by_name(self):
        message = self.refusal(Curved)
        self.assertIn("joint 'travel'", message)
        self.assertIn("the coordinate 'slide.travel'", message)
        self.assertIn('high bound', message)
        self.assertIn("CURVES as 'crank' moves", message)
        self.assertIn('sin', message)

    def test_a_self_read_chain_is_refused_before_the_machine_compile(self):
        # The row design section 3 states for a chain that reads the
        # coordinate it drives is a BACKSTOP: the relation layer refuses
        # a self-read under every non-running root long before the
        # machine's compile is reached, and this asserts the message a
        # maker actually sees.
        message = self.refusal(SelfReadChain)
        self.assertIn('reads wheel.turn, the coordinate it drives',
                      message)

    def test_a_commit_out_of_a_mates_range_names_the_mate(self):
        # OpenSpec change ``name-what-is-refused``: `Shut` with its
        # shutter placed by a mate whose freedom carries the range. The
        # refusal names the mate on the assembly that states it, never
        # the joint the mate installed on the shutter; the coordinate's
        # bank id is quoted as before.
        from machinome.motion.joints import JointRangeError

        sim = Sim(MatedShut(), record=8)
        sim.signal('crank', by=400.0)
        with self.assertRaises(JointRangeError) as caught:
            sim.run(1)
        message = str(caught.exception)
        self.assertIn("mate 'travel' -- the coordinate 'shutter.travel' --",
                      message)
        self.assertIn('high bound of 0.0', message)
        self.assertIn('committed nothing', message)
        self.assertNotIn('shutter: joint', message)


class MatedCarriage(Solid2Node):
    """`Slide`'s body with a connector at its own origin."""

    origin = Frame()

    def render(self):
        return cube([20, 6, 6], center=True)


class MatedShut(AssemblyNode):
    """`tests/machine_project/gate.py`'s `Shut`, its shutter placed by a
    mate whose freedom carries the range."""

    crank = Driver(default=0.0, unit=Label('deg'))
    shutting = State(default=0, dtype=int)

    seat = Frame()
    shutter = MatedCarriage()
    travel = shutter.origin.on(seat, Prismatic(
        axis=(1, 0, 0),
        range=(0, Bound(lambda travel, shut: 3 - 3 * shut,
                        reads=(shutting,)))))

    (crank & shutting).commits(shutting, at=reaches, law=shuts)

    crank.drives(travel, law=hundredth)


class AuthorityNameTest(BaseNodeTest):
    """Task 2.5: the shared bound compile says which authority its
    refusal speaks for."""

    def test_the_machine_refusal_differs_only_in_the_authority(self):
        with self.assertRaises(ValueError) as caught:
            Sim(PortRead())
        self.assertEqual(
            str(caught.exception),
            "Slide.travel: its upper bound -- the range of the coordinate "
            "'slide.travel' -- reads 'belt.turn', which the simulation "
            "does not bank. A bound reads the STATE -- a joint "
            "coordinate or a declared input -- and a plain port or a "
            "derived coordinate is a calculation the enumeration "
            "recomputes from it on every tick. Read the joint the port "
            "follows.")


def constraint(sim, coordinate, side):
    for entry in sim._machine.bounds:
        if entry.coordinate == coordinate and entry.side == side:
            return entry
    raise AssertionError(f'no {side} constraint for {coordinate}')


class ClassificationTest(BaseNodeTest):
    """Task 3.1 and 3.3: the level's shape in each driver that moves
    it, decided ONCE and structurally."""

    def test_an_affine_level_is_classified_per_driver(self):
        sim = Sim(Stroke())
        entry = constraint(sim, 'plate.lift', 'high')
        self.assertEqual(entry.shapes, {'lift': 'affine'})
        # The crank moves the registers and the dials, and cannot move
        # this level at all: it is not examined for it.
        self.assertFalse(entry.moves_with('crank'))

    def test_a_kinked_level_is_classified_kinked_and_carries_its_cuts(self):
        sim = Sim(Kinked())
        entry = constraint(sim, 'knob.travel', 'high')
        self.assertEqual(entry.shapes['crank'], 'kinked')
        self.assertTrue(entry.kinks['crank'])
        # The selector enters the same level affinely.
        self.assertEqual(entry.shapes['selector'], 'affine')

    def test_a_jumped_level_classifies_by_its_skeleton(self):
        sim = Sim(Lock())
        entry = constraint(sim, 'knob.travel', 'high')
        # The bound is a comparison against a `floor` of the crank: the
        # skeleton holds one branch per piece and is CONSTANT in the
        # crank there, while the level itself genuinely steps.
        self.assertEqual(entry.shapes['crank'], 'constant')
        self.assertEqual(len(entry.plans['crank'].jumps), 2)
        self.assertEqual(entry.shapes['selector'], 'affine')

    def test_a_level_no_driver_moves_is_examined_for_none_of_them(self):
        sim = Sim(Decorative())
        entries = sim._machine.bounds
        self.assertEqual([(entry.coordinate, entry.side) for entry in entries],
                         [('plate.lift', 'low'), ('plate.lift', 'high')])
        for entry in entries:
            self.assertEqual(entry.plans, {})
            self.assertFalse(entry.moves_with('crank'))

    def test_a_path_past_more_surfaces_than_the_maximum_is_admitted(self):
        """Ruling 20: a signal carrying the crank past some 16,000 teeth
        of the bound over a second is not refused for their number; the
        slide meets its bound at the first tooth's edge, and the crank's
        signal is halted there."""
        sim = Sim(Chattering(), state={'feed': 20.0})
        sim.signal('crank', by=100000.0)
        ran = sim.run(1)
        self.assertEqual([(stop.coordinate, stop.side, stop.bound)
                          for stop in ran.stops],
                         [('slide.travel', 'high', 54.0)])
        self.assertEqual([(entry.input, entry.status)
                          for entry in ran.signals], [('crank', 'blocked')])
        self.assertEqual(sim.state['crank'], math.nextafter(1.0, 0.0))


class ClipTest(BaseNodeTest):
    """Tasks 4.1 to 4.6: where the request stops, and how exactly."""

    def test_the_own_coordinate_is_read_at_the_requests_start(self):
        # A single long backwards request and ten short ones from the
        # same bank end at the SAME value -- the last seated tooth --
        # because the second short request starts ON that tooth, where
        # the bound evaluates to the tooth itself and the request admits
        # ZERO travel. One tooth of backlash either way, which is what a
        # ratchet does.
        seated = PITCH * math.floor(1000.0 / PITCH)
        self.assertEqual(seated, 996.0)

        long = Sim(Pawl(), state={'crank': 1000.0})
        ran, crank = signalled(long, 'crank', by=-3600.0)
        self.assertEqual(long.state['crank'], seated)
        self.assertEqual(crank.admitted, seated - 1000.0)
        self.assertEqual(crank.status, 'blocked')
        self.assertEqual(ran.commits, ())

        short = Sim(Pawl(), state={'crank': 1000.0})
        admissions = [signalled(short, 'crank', by=-360.0)[1].admitted
                      for _ in range(10)]
        self.assertEqual(short.state['crank'], seated)
        self.assertEqual(admissions, [seated - 1000.0] + [0.0] * 9)

    def test_a_request_from_a_seated_tooth_admits_nothing(self):
        sim = Sim(Pawl(), state={'crank': 996.0})
        ran, crank = signalled(sim, 'crank', by=-360.0)
        self.assertEqual((crank.admitted, crank.status), (0.0, 'blocked'))
        self.assertEqual(sim.state['crank'], 996.0)
        self.assertEqual(len(ran.stops), 1)
        self.assertEqual(ran.stops[0].coordinate, 'crank_dial.turn')
        self.assertEqual(ran.stops[0].side, 'low')
        # Halted at zero travel: at once, at the run's first instant.
        self.assertEqual(ran.stops[0].time, ran.origin)

    def test_the_threshold_frees_a_bank_standing_outside_a_bound(self):
        # The plate NOTHING binds gives the read its rest constant, so
        # the level is a real one and the slide stands at 20 where its
        # bound is 9. The threshold is `max(0, g(0))`, read at the start
        # of EACH request: standing outside, the machine may move
        # inward freely and may not go further out; once it has come
        # back inside, the ordinary bound is what holds it.
        sim = Sim(Outside(), state={'feed': 20.0})

        standing, feed = signalled(sim, 'feed', to=20.0)
        self.assertEqual((feed.admitted, feed.status), (0.0, 'completed'))
        self.assertEqual(standing.stops, ())

        further, feed = signalled(sim, 'feed', by=5.0)
        self.assertEqual((feed.admitted, feed.status), (0.0, 'blocked'))
        self.assertEqual(sim.state['feed'], 20.0)
        self.assertEqual(len(further.stops), 1)
        self.assertEqual(further.stops[0].coordinate, 'slide.travel')
        self.assertEqual(further.stops[0].side, 'high')

        _inward, feed = signalled(sim, 'feed', by=-15.0)
        self.assertEqual(feed.admitted, -15.0)
        self.assertEqual(sim.state['feed'], 5.0)

        # And back out, from INSIDE, only as far as the bound itself:
        # design section 7's threshold is the level the RUN started at,
        # and this run started legal (evidence.md, design question 1).
        _back, feed = signalled(sim, 'feed', by=15.0)
        self.assertEqual((feed.admitted, feed.status), (4.0, 'blocked'))
        self.assertEqual(sim.state['feed'], 9.0)

    def test_a_stop_from_a_coordinate_standing_at_zero_admits_nothing(self):
        """Closure 1(b) of the machine's publication: the low-side
        mirror of the test above, from a coordinate whose value is
        exactly `0.0`.

        `Standing` rests with `slide.travel` at 0 and its low bound at
        3, so the bank stands OUTSIDE and a request pushing further out
        must admit zero travel and report its stop -- exactly what
        `Outside` does at its high bound. The landing walk scaled its
        first step by the ulp of the value it started from, and the ulp
        of zero is a denormal: two hundred doublings of it reach about
        1e-263, never a distance this segment can express, so the walk
        found no bracket and the clip raised its own broken-invariant
        error instead of stopping. This cycle's corpus is what found it.
        """
        sim = Sim(Standing())
        self.assertEqual(sim.state['feed'], 0.0)
        further, feed = signalled(sim, 'feed', by=-1.0)
        self.assertEqual((feed.admitted, feed.status), (0.0, 'blocked'))
        self.assertEqual(sim.state['feed'], 0.0)
        self.assertEqual(len(further.stops), 1)
        self.assertEqual(further.stops[0].coordinate, 'slide.travel')
        self.assertEqual(further.stops[0].side, 'low')
        # And it may still come back inside, from zero, as freely as the
        # high-bound fixture does.
        _inward, feed = signalled(sim, 'feed', by=5.0)
        self.assertEqual((feed.admitted, feed.status), (5.0, 'completed'))
        self.assertEqual(sim.state['feed'], 5.0)

    def test_a_constant_level_outside_its_pair_stops_nothing(self):
        sim = Sim(Untouchable())
        ran, crank = signalled(sim, 'crank', by=720.0)
        self.assertEqual((crank.admitted, crank.status), (720.0, 'completed'))
        self.assertEqual(ran.stops, ())

    def test_a_bound_met_exactly_at_a_representable_value_lands_on_it(self):
        sim = Sim(Gate())
        _ran, crank = signalled(sim, 'crank', by=1000.0)
        # travel = crank / 100, and the shut gate's bound is 3 mm: the
        # last crank value at which travel <= 3 is exactly 300.
        self.assertEqual(crank.admitted, 300.0)
        self.assertEqual(sim.state['crank'], 300.0)

    def test_a_jumped_level_lands_on_the_last_float_before_its_surface(self):
        sim = Sim(Lock(), state={'selector': 3.0})
        _ran, crank = signalled(sim, 'crank', by=360.0)
        # The sketch's bound is 54 while `phase < 1` and 0 from there
        # on, and the knob stands at 18: the last crank value at which
        # the phase is still below one degree.
        self.assertEqual(sim.state['crank'], math.nextafter(1.0, 0.0))
        self.assertEqual(crank.admitted, math.nextafter(1.0, 0.0))

    def test_a_kinked_level_is_solved_at_its_breakpoint(self):
        sim = Sim(Kinked(), state={'selector': 3.0})
        _ran, crank = signalled(sim, 'crank', by=100.0)
        # The bound stands at 54 - 30 = 24 until the crank reaches 30
        # and falls with it after that; the knob's 18 mm is reached at
        # exactly 54 - 18 = 36 degrees.
        self.assertEqual(crank.admitted, 36.0)
        self.assertEqual(sim.state['crank'], 36.0)


class ShortOfTheTargetTest(BaseNodeTest):
    """A bound one unit in the last place short of where a signal is
    sent stops the signal there, as any other bound does: the landing is
    compared with the target and never as a rounded fraction of the
    travel."""

    def test_a_high_bound_just_below_the_target_blocks_the_signal(self):
        self.assertEqual((SHORT - LEVER_REST) / (TARGET - LEVER_REST), 1.0)
        sim = Sim(lever(None, SHORT)())
        ran, height = signalled(sim, 'height', to=TARGET)
        self.assertEqual((height.status, height.admitted),
                         ('blocked', SHORT - LEVER_REST))
        self.assertEqual(sim.state['height'], SHORT)
        self.assertEqual([(stop.coordinate, stop.side, stop.bound,
                           stop.value, stop.signals) for stop in ran.stops],
                         [('slide.travel', 'high', SHORT, SHORT,
                           {'height': SHORT})])
        self.assertEqual((ran.end, sim.time), (1.0, 1.0))

    def test_a_low_bound_just_above_the_target_blocks_the_signal(self):
        sim = Sim(lever(-SHORT, None, rest=-LEVER_REST)())
        ran, height = signalled(sim, 'height', to=-TARGET)
        self.assertEqual((height.status, height.admitted),
                         ('blocked', LEVER_REST - SHORT))
        self.assertEqual(sim.state['height'], -SHORT)
        self.assertEqual([(stop.coordinate, stop.side, stop.bound,
                           stop.value, stop.signals) for stop in ran.stops],
                         [('slide.travel', 'low', -SHORT, -SHORT,
                           {'height': -SHORT})])

    def test_the_target_is_read_and_not_the_start_plus_the_travel(self):
        """From -0.12 the travel to the target rounds, and added to the
        start gives the bound itself; from just above the lever's rest it
        gives a number beyond the target. The signal ends at its target,
        so the first is stopped at the bound and the second, whose target
        is the bound, arrives."""
        self.assertEqual(-0.12 + (TARGET - -0.12), SHORT)
        sim = Sim(lever(None, SHORT, rest=-0.12)())
        ran, height = signalled(sim, 'height', to=TARGET)
        self.assertEqual((height.status, sim.state['height']),
                         ('blocked', SHORT))
        self.assertEqual(len(ran.stops), 1)

        above = math.nextafter(LEVER_REST, 0.0)
        self.assertGreater(above + (TARGET - above), TARGET)
        sim = Sim(lever(None, TARGET, rest=above)())
        ran, height = signalled(sim, 'height', to=TARGET)
        self.assertEqual((height.status, sim.state['height']),
                         ('completed', TARGET))
        self.assertEqual(ran.stops, ())

    def test_the_nearer_of_two_bounds_one_unit_apart_stops_the_signal(self):
        """Both landings are the whole travel as a rounded fraction, and
        the nearer is the stop whichever is declared first."""
        for first, second, nearer in ((SHORT, SHORTER, 'back.travel'),
                                      (SHORTER, SHORT, 'front.travel')):
            with self.subTest(nearer=nearer):
                sim = Sim(paired(first, second)())
                ran, height = signalled(sim, 'height', to=TARGET)
                self.assertEqual((height.status, sim.state['height']),
                                 ('blocked', SHORTER))
                self.assertEqual([(stop.coordinate, stop.bound)
                                  for stop in ran.stops],
                                 [(nearer, SHORTER)])

    def test_the_clock_does_not_pass_the_end_of_the_path(self):
        """The plate is stopped at 9 mm of 39.2 in 1.3 s, and from that
        instant the rest of the 1.3 s, added to it, gives a number beyond
        1.3: the lever's stop, short of its target by less than the
        travel can say, stands at the run's end and not past it."""
        instant = 1.3 * (9.0 / 39.2)
        self.assertGreater(instant + (1.3 - instant), 1.3)
        sim = Sim(LiftedLever())
        sim.signal('lift', by=39.2, duration=1.3)
        sim.signal('height', to=TARGET, duration=1.3)
        ran = sim.run(1.3)
        self.assertEqual([(stop.coordinate, stop.time) for stop in ran.stops],
                         [('plate.lift', instant), ('slide.travel', 1.3)])
        self.assertEqual({one.input: one.status for one in ran.signals},
                         {'lift': 'blocked', 'height': 'blocked'})
        self.assertEqual(sim.state['height'], SHORT)
        self.assertEqual((ran.end, sim.time), (1.3, 1.3))

    def test_two_signals_are_stopped_an_instant_before_their_end(self):
        """Two signals carry one slide, and its bound is the last number
        short of the sum of their targets. Their path is landed in the
        clock: from 1.11 s the last instant before the end of 2.68 s is
        the whole of the way there as a rounded fraction, and the stop
        is at that instant."""
        began, seconds = 1.11, 2.68
        end = began + seconds
        last = math.nextafter(end, 0.0)
        self.assertEqual((last - began) / (end - began), 1.0)
        bound = math.nextafter(sum(SUMMED_TARGETS), -math.inf)
        for way, limits in ((1.0, (None, bound)), (-1.0, (-bound, None))):
            with self.subTest(way=way):
                sim = Sim(summed([way * rest for rest in SUMMED_RESTS],
                                 *limits)())
                sim.run(began)
                ring, sleeve = [way * to for to in SUMMED_TARGETS]
                ran, found = signalled_together(sim, seconds, ring=ring,
                                                sleeve=sleeve)
                self.assertEqual({name: one.status
                                  for name, one in found.items()},
                                 {'ring': 'blocked', 'sleeve': 'blocked'})
                stop, = ran.stops
                self.assertEqual((stop.coordinate, stop.bound, stop.time),
                                 ('slide.travel', way * bound, last))
                self.assertLessEqual(way * stop.value, bound)
                self.assertEqual(stop.value,
                                 sim.state['ring'] + sim.state['sleeve'])
                self.assertEqual((ran.end, sim.time), (end, end))


#: Levers as `(rest, bound, target)` in millimetres, each bound met half
#: way: the nearest number to where its lever stands at half its path.
HALF_WAY = ((-1.0, 2.85, 6.7), (-1.8, 3.1999999999999997, 8.2),
            (-4.8, -0.04999999999999982, 4.7), (-4.2, 2.1, 8.4))


def part(rest, bound, target):
    """How much of the way from `rest` to `target` it is to `bound`,
    exactly."""
    rest, bound, target = map(Fraction, (rest, bound, target))
    return (bound - rest) / (target - rest)


class AtOneInstantTest(BaseNodeTest):
    """Several inputs, each stopped by a bound of its own, all of them at
    one instant: each is stopped where its own bound lands it, whatever
    fraction of the path another one's stop is.

    The first stop halts the piece, and where it puts the other inputs is
    a rounding: past their own bounds, or short of them with no time left
    for the run to carry them there."""

    def beyond(self, sim, coordinate, name, target):
        """What the level of the bound of `coordinate` on the way to
        `target` reads with `name` where it stands, and one number
        further."""
        entry = constraint(sim, coordinate,
                           'high' if target > sim.state[name] else 'low')
        values = {read: sim.state[read] for read in entry.names}
        here = entry.level.evaluate(values)
        values[name] = math.nextafter(sim.state[name], target)
        return here, entry.level.evaluate(values)

    def landed(self, sim, coordinate, name, target):
        """That `name` stands at the last value its own bound admits on
        the way to `target`: satisfied there, and at the next number
        not."""
        here, further = self.beyond(sim, coordinate, name, target)
        self.assertLessEqual(here, 0.0)
        self.assertGreater(further, 0.0)

    def both_stopped(self, model, seconds, began=0.0, **targets):
        """The two levers of `model` sent together, each `blocked` where
        its own bound lands it, both stops listed; the run."""
        sim = Sim(model())
        if began:
            sim.run(began)
        ran, found = signalled_together(sim, seconds, **targets)
        self.assertEqual({name: one.status for name, one in found.items()},
                         {'ring': 'blocked', 'sleeve': 'blocked'})
        self.assertEqual({(stop.coordinate, stop.bound, stop.value,
                           *stop.signals.items()) for stop in ran.stops},
                         {(coordinate, sim.state[name], sim.state[name],
                           (name, sim.state[name]))
                          for coordinate, name in (('one.travel', 'ring'),
                                                   ('two.travel', 'sleeve'))})
        self.landed(sim, 'one.travel', 'ring', targets['ring'])
        self.landed(sim, 'two.travel', 'sleeve', targets['sleeve'])
        self.assertEqual(sim.time, ran.end)
        return sim, ran

    def test_two_inputs_stopped_half_way_at_one_instant(self):
        for one, two in permutations(HALF_WAY, 2):
            for lever in (one, two):
                self.assertLess(abs(part(*lever) - Fraction(1, 2)),
                                Fraction(1, 2 ** 52))
            rests, limits, targets = zip(one, two)
            for way in (1.0, -1.0):
                with self.subTest(one=one, two=two, way=way):
                    sim, ran = self.both_stopped(
                        levers(rests, limits, way), 1.0,
                        ring=way * targets[0], sleeve=way * targets[1])
                    self.assertEqual((sim.state['ring'], sim.state['sleeve']),
                                     (way * limits[0], way * limits[1]))
                    for stop in ran.stops:
                        self.assertLessEqual(abs(stop.time - 0.5),
                                             math.ulp(0.5))

    def test_two_inputs_stopped_at_the_end_of_their_path(self):
        """Each bound is the last number short of its target. The way to
        each is the whole of its path as a rounded fraction; or the clock
        is, so that the run is over where the first is stopped, the second
        a rounding short of its own bound."""
        for began, seconds, rests, targets in (
                (0.0, 1.0, (LEVER_REST, LEVER_REST), (TARGET, TARGET)),
                (2.9, 1.4, (-1.1, -8.1), (1.7, 2.3)),
                (3.0, 1.5, (-8.9, -1.5), (2.7, 2.5)),
                (1.9, 2.6, (-1.5, -4.7), (5.9, 1.8))):
            limits = [math.nextafter(to, -math.inf) for to in targets]
            for way in (1.0, -1.0):
                with self.subTest(began=began, way=way):
                    sim, ran = self.both_stopped(
                        levers(rests, limits, way), seconds, began,
                        ring=way * targets[0], sleeve=way * targets[1])
                    self.assertEqual((sim.state['ring'], sim.state['sleeve']),
                                     (way * limits[0], way * limits[1]))
                    self.assertEqual([stop.time for stop in ran.stops],
                                     [ran.end, ran.end])

    def test_a_signal_another_ones_stop_leaves_at_its_target(self):
        """The same path with no bound on the second slide, whose signal
        is `completed` and so stands at its target; in a run that ends
        there and in one that goes on."""
        for began, seconds, rests, targets in (
                (3.0, 1.5, (-8.9, -1.5), (2.7, 2.5)),
                (1.9, 2.6, (-1.5, -4.7), (5.9, 1.8))):
            limit = math.nextafter(targets[0], -math.inf)
            for over in (seconds, 2 * seconds):
                with self.subTest(began=began, over=over):
                    sim = Sim(levers(rests, (limit, None))())
                    sim.run(began)
                    sim.signal('ring', to=targets[0], duration=seconds)
                    sim.signal('sleeve', to=targets[1], duration=seconds)
                    ran = sim.run(over)
                    self.assertEqual({one.input: one.status
                                      for one in ran.signals},
                                     {'ring': 'blocked',
                                      'sleeve': 'completed'})
                    self.assertEqual((sim.state['ring'], sim.state['sleeve']),
                                     (limit, targets[1]))

    def test_a_stop_in_an_input_and_one_in_the_clock(self):
        """The ring carries one slide alone and a second one with the
        sleeve, whose bound is therefore landed in the clock: both bounds
        are met half way. The ring stands at its own, and the sleeve
        where the second is at its limit with the ring there: a sum that
        reads its limit admits no more, though its last place may be
        coarser than the sleeve's."""
        for rests, limits, targets in (
                ((-2.6, -7.1), (2.5, 1.6500000000000001), (7.6, 5.4)),
                ((-5.4, -1.8), (-0.5500000000000003, 2.8), (4.3, 8.5)),
                ((-2.9, -0.4), (2.45, 3.55), (7.8, 2.6))):
            self.assertLess(abs(part(rests[0], limits[0], targets[0])
                                - Fraction(1, 2)), Fraction(1, 2 ** 52))
            self.assertLess(abs(part(sum(map(Fraction, rests)), limits[1],
                                     sum(map(Fraction, targets)))
                                - Fraction(1, 2)), Fraction(1, 2 ** 52))
            for way in (1.0, -1.0):
                with self.subTest(rests=rests, way=way):
                    sim = Sim(shared(rests, limits, together, way)())
                    ran, found = signalled_together(
                        sim, 1.0, ring=way * targets[0],
                        sleeve=way * targets[1])
                    self.assertEqual({name: one.status
                                      for name, one in found.items()},
                                     {'ring': 'blocked', 'sleeve': 'blocked'})
                    self.assertEqual(sim.state['ring'], way * limits[0])
                    self.assertEqual({stop.coordinate for stop in ran.stops},
                                     {'one.travel', 'two.travel'})
                    self.landed(sim, 'one.travel', 'ring', way * math.inf)
                    here, further = self.beyond(sim, 'two.travel', 'sleeve',
                                                way * math.inf)
                    self.assertLessEqual(here, 0.0)
                    self.assertTrue(here == 0.0 or further > 0.0,
                                    (here, further))

    def test_a_stop_in_the_clock_beside_one_in_an_input(self):
        """The two slides share no input, and each bound is the last
        number short of where its slide is sent."""
        for began, seconds, rests, targets in (
                (0.7, 2.5, (-8.8, -0.3, -7.2), (8.1, 1.2, 4.5)),
                (1.2, 2.7, (-4.0, -3.9, -2.9), (7.7, 8.3, 3.8))):
            limits = [math.nextafter(targets[0], -math.inf),
                      math.nextafter(targets[1] + targets[2], -math.inf)]
            for way in (1.0, -1.0):
                with self.subTest(began=began, way=way):
                    sim = Sim(beside(rests, limits, way)())
                    sim.run(began)
                    lift, ring, sleeve = [way * to for to in targets]
                    ran, found = signalled_together(
                        sim, seconds, lift=lift, ring=ring, sleeve=sleeve)
                    self.assertEqual({name: one.status
                                      for name, one in found.items()},
                                     dict.fromkeys(('lift', 'ring', 'sleeve'),
                                                   'blocked'))
                    self.assertEqual({stop.coordinate for stop in ran.stops},
                                     {'one.travel', 'two.travel'})
                    self.assertEqual(sim.state['lift'], way * limits[0])
                    self.landed(sim, 'one.travel', 'lift', way * math.inf)
                    clock, = [stop for stop in ran.stops
                              if stop.coordinate == 'two.travel']
                    self.assertEqual(clock.time,
                                     math.nextafter(ran.end, 0.0))
                    self.assertEqual(clock.signals,
                                     {'ring': sim.state['ring'],
                                      'sleeve': sim.state['sleeve']})
                    self.assertLessEqual(way * clock.value, limits[1])

    def test_a_level_two_inputs_move_is_inside_where_one_is_held_back(self):
        """The second bound holds how far one input stands ahead of the
        other. The ring held at its own bound, the sleeve where the same
        fraction of its path puts it may stand a rounding too far ahead,
        or the ring itself may: neither is carried so far."""
        for law, rests, limits, targets in (
                (ahead, (-0.8, -8.1), (3.85, -6.05), (8.5, 3.7)),
                (ahead, (-8.0, -5.5), (-2.35, 2.75), (3.3, 6.3)),
                (behind, (-2.9, -0.4), (2.45, 1.3499999999999999),
                 (7.8, 2.6)),
                (behind, (-9.0, -7.1),
                 (-0.8999999999999999, 1.7999999999999998), (7.2, 1.7))):
            for way in (1.0, -1.0):
                with self.subTest(law=law.__name__, rests=rests, way=way):
                    sim = Sim(shared(rests, limits, law, way)())
                    ran, found = signalled_together(
                        sim, 1.0, ring=way * targets[0],
                        sleeve=way * targets[1])
                    self.assertEqual({name: one.status
                                      for name, one in found.items()},
                                     {'ring': 'blocked', 'sleeve': 'blocked'})
                    ring, sleeve = sim.state['ring'], sim.state['sleeve']
                    apart = law(None, None)(ring, sleeve)
                    self.assertLessEqual(way * ring, limits[0])
                    self.assertLessEqual(way * apart, limits[1])
                    self.assertLess(limits[0] - way * ring, 1e-14)
                    self.assertLess(limits[1] - way * apart, 1e-14)
                    self.assertIn('two.travel',
                                  {stop.coordinate for stop in ran.stops})

    def test_an_input_a_level_is_flat_in_is_not_carried_back_along_it(self):
        """Past a quarter of its way the sleeve no longer moves the second
        slide, whose bound is a number or two short of the first one's. The
        ring held at its own bound would leave the second above its limit
        until the sleeve were back at the kink: the ring comes back a
        rounding instead, and the sleeve stands half way."""
        for rests, limits, targets, kink in (
                ((-2.6, -7.5), (0.44999999999999996, 0.44999999999999984),
                 (3.5, 6.0), -4.1),
                ((-6.7, -8.8), (-1.4000000000000001, -1.4000000000000004),
                 (3.9, 1.7), -6.2)):
            with self.subTest(rests=rests):
                short = limits[1]
                sim = Sim(shared(rests, limits, lacking(kink))())
                ran, found = signalled_together(sim, 1.0, ring=targets[0],
                                                sleeve=targets[1])
                self.assertEqual({name: one.status
                                  for name, one in found.items()},
                                 {'ring': 'blocked', 'sleeve': 'blocked'})
                self.assertLessEqual(sim.state['ring'], short)
                self.assertLess(short - sim.state['ring'], 1e-14)
                self.assertLess(abs(sim.state['sleeve']
                                    - (rests[1] + targets[1]) / 2), 1e-14)
                self.assertEqual({stop.coordinate for stop in ran.stops},
                                 {'two.travel'})

    def test_a_part_resting_against_one_that_is_stopped(self):
        """The sleeve rests against the ring and both travel alike; the
        ring meets a wall, and the sleeve, which nothing else stops, is
        stopped against it at the same instant."""
        for rest, wall, target in ((-7.9, -0.3, 1.1), (-7.9, -1.3, 3.1)):
            for way in (1.0, -1.0):
                with self.subTest(wall=wall, way=way):
                    sim = Sim(shared((rest, rest), (wall, 0.0), ahead,
                                     way)())
                    ran, found = signalled_together(
                        sim, 1.0, ring=way * target, sleeve=way * target)
                    self.assertEqual({name: one.status
                                      for name, one in found.items()},
                                     {'ring': 'blocked', 'sleeve': 'blocked'})
                    self.assertLessEqual(way * sim.state['ring'], wall)
                    self.assertLessEqual(way * sim.state['sleeve'],
                                         way * sim.state['ring'])
                    self.assertLess(wall - way * sim.state['sleeve'], 1e-14)

    def test_two_signals_of_no_duration_are_each_carried_to_their_own(self):
        """Nothing passes between the two stops of signals of no
        duration, so neither is before the other: each latch goes to its
        own stop at 2 mm, or to its target where that is nearer."""
        for left, right in ((5.0, 2.5), (2.5, 5.0), (4.0, 4.0), (5.0, 1.0),
                            (1.0, 5.0), (1.0, 1.5)):
            with self.subTest(left=left, right=right):
                sim = Sim(Latches())
                sim.run(0.25)
                sim.signal('left', to=left, duration=0)
                sim.signal('right', to=right, duration=0)
                ran = sim.run(1)
                stopped = {name: to for name, to in
                           (('left', left), ('right', right)) if to > 2.0}
                self.assertEqual({one.input: (one.status, one.admitted)
                                  for one in ran.signals},
                                 {name: ('blocked', 2.0) if to > 2.0
                                  else ('completed', to)
                                  for name, to in (('left', left),
                                                   ('right', right))})
                self.assertEqual((sim.state['left'], sim.state['right']),
                                 (min(left, 2.0), min(right, 2.0)))
                self.assertEqual([(stop.time, stop.signals)
                                  for stop in ran.stops],
                                 [(0.25, {name: 2.0}) for name in stopped])

    def test_two_stops_apart_are_met_in_their_order(self):
        """The ring is stopped at 1 mm of 2, half way, and the sleeve, on
        a path twice as long, a number of units in the last place of the
        instant later: two pieces, the stops in the order they are met,
        whichever is declared first."""
        for units in (1, 2, 1000, 1000000):
            later = 2.0 + units * 2.0 ** -51
            for order in ('ring', 'sleeve'):
                with self.subTest(units=units, first=order):
                    near, far = (1.0, 2.0), (later, 4.0)
                    first, second = ((near, far) if order == 'ring'
                                     else (far, near))
                    sim = Sim(levers((0.0, 0.0), (first[0], second[0]))())
                    ran, found = signalled_together(
                        sim, 1.0, ring=first[1], sleeve=second[1])
                    self.assertEqual({one.status for one in found.values()},
                                     {'blocked'})
                    self.assertEqual(
                        [(stop.bound, stop.value, stop.time)
                         for stop in ran.stops],
                        [(1.0, 1.0, 0.5),
                         (later, later, 0.5 + units * 2.0 ** -53)])


class RisingFromAKinkTest(BaseNodeTest):
    """A bound that stands at its limit along the first stretch of a
    path and rises from a kink stops the signal at the kink.

    The kink is solved, so the level is read a rounding past it, where
    the bound has begun to rise: `PLAY` is chosen so that it is, for
    every travel below, and `residue` says so before any signal is
    sent. The play ends at `PLAY` exactly, the last number at which the
    bound still reads `SEAT`; the next number up reads two units of
    `SEAT`'s last place more."""

    def residue(self, sim, target):
        """What the level reads above its limit at the first kink of
        the path to `target`, the level standing at or inside its limit
        halfway there."""
        entry = constraint(sim, 'carriage.travel', 'low')
        values = entry.standing(sim._machine.bank)
        self.assertEqual(values['ring'], 0.0)
        limit = entry.threshold(values)
        self.assertEqual(limit, 0.0)

        def at(fraction):
            return dict(values, ring=target * fraction)

        kink = entry.kinks['ring'].between(at, 0.0, 1.0)[0]
        self.assertLessEqual(entry.level.evaluate(at(kink / 2.0)), limit)
        return entry.level.evaluate(at(kink)) - limit

    def test_the_signal_is_stopped_where_the_bound_rises(self):
        for target in (2.5, 3.0, 5.0, 10.0):
            for way in (1.0, -1.0):
                with self.subTest(target=way * target):
                    sim = Sim(Seated())
                    residue = self.residue(sim, way * target)
                    self.assertGreater(residue, 0.0)
                    self.assertLess(residue, 1e-15)
                    ran, ring = signalled(sim, 'ring', to=way * target)
                    self.assertEqual((ring.status, ring.admitted),
                                     ('blocked', way * PLAY))
                    self.assertEqual(sim.state['ring'], way * PLAY)
                    self.assertEqual(
                        [(stop.coordinate, stop.side, stop.bound, stop.value,
                          stop.signals) for stop in ran.stops],
                        [('carriage.travel', 'low', SEAT, SEAT,
                          {'ring': way * PLAY})])

    def test_a_path_ending_a_rounding_past_the_kink_is_stopped_at_it(self):
        """No kink lies inside this path: its own end reads the
        residue."""
        past = math.nextafter(PLAY, math.inf)
        for way in (1.0, -1.0):
            with self.subTest(way=way):
                sim = Sim(Seated())
                _ran, ring = signalled(sim, 'ring', to=way * past)
                self.assertEqual((ring.status, sim.state['ring']),
                                 ('blocked', way * PLAY))

    def test_the_play_itself_is_admitted_whole(self):
        for target in (1.0, PLAY, -1.0, -PLAY):
            with self.subTest(target=target):
                sim = Sim(Seated())
                ran, ring = signalled(sim, 'ring', to=target)
                self.assertEqual((ring.status, sim.state['ring']),
                                 ('completed', target))
                self.assertEqual(ran.stops, ())

    def test_a_bound_rising_from_the_start_admits_nothing(self):
        """At the end of the play the bound rises from the start of the
        path, through a kink where it steepens or with none ahead."""
        for way in (1.0, -1.0):
            for target in (math.nextafter(PLAY, math.inf), 2.0, 5.0):
                with self.subTest(target=way * target):
                    sim = Sim(Seated(), state={'ring': way * PLAY})
                    ran, ring = signalled(sim, 'ring', to=way * target)
                    self.assertEqual((ring.status, ring.admitted),
                                     ('blocked', 0.0))
                    self.assertEqual(sim.state['ring'], way * PLAY)
                    self.assertEqual(ran.stops[0].time, ran.origin)
            _ran, ring = signalled(sim, 'ring', to=0.0)
            self.assertEqual((ring.status, sim.state['ring']),
                             ('completed', 0.0))

    def test_a_rounding_inside_the_limit_does_not_pass_the_pin(self):
        """The carriage stands one unit in the last place above its
        bound. The residue at the kink then places the crossing halfway
        along the play, from where a walk of doubling strides steps over
        the narrow pin: to the target, or to the wall behind it."""
        lifted = math.nextafter(SEAT, math.inf)
        for target in (2.4, 3.0, 10.0):
            for way in (1.0, -1.0):
                with self.subTest(target=way * target):
                    sim = Sim(Pinned(), state={'lift': lifted})
                    self.assertGreater(self.residue(sim, way * target), 0.0)
                    ran, ring = signalled(sim, 'ring', to=way * target)
                    self.assertEqual((ring.status, sim.state['ring']),
                                     ('blocked', way * PLAY))
                    self.assertEqual([stop.coordinate for stop in ran.stops],
                                     ['carriage.travel'])


#: Where a ring and a sleeve are sent together, in degrees: past the play
#: as one sum, the two of a sign or against each other.
TOGETHER = ((2.0, 1.0), (4.0, 1.0), (1.25, 1.25), (5.0, 5.0), (4.0, -1.0))


class RisingFromAKinkTogetherTest(BaseNodeTest):
    """The same bound with two signals moving its level together: both
    are stopped where it rises, at the last instant the two stand inside
    the play.

    The kink is solved here as a fraction of the path, and the pairs of
    `TOGETHER` are chosen as `PLAY` is: each reads the bound already
    risen at it, which `residue` says before any signal is sent."""

    def residue(self, sim, **targets):
        """What the level reads above its limit at the first kink of
        the path to `targets`, the level standing at or inside its limit
        halfway there."""
        entry = constraint(sim, 'carriage.travel', 'low')
        values = entry.standing(sim._machine.bank)
        limit = entry.threshold(values)
        self.assertEqual(limit, 0.0)

        def at(fraction):
            return dict(values, **{
                name: values[name] + (to - values[name]) * fraction
                for name, to in targets.items()})

        _plan, kinks, _shape = entry.together(tuple(targets))
        kink = kinks.between(at, 0.0, 1.0)[0]
        self.assertLessEqual(entry.level.evaluate(at(kink / 2.0)), limit)
        return entry.level.evaluate(at(kink)) - limit

    def halted(self, sim, seconds=1.0, **targets):
        """Both signals sent together and both `blocked` by the
        carriage's one stop, at the last instant at which the ring and
        the sleeve, each a fraction of its way, add to no more than the
        play."""
        rests = {name: sim.state[name] for name in targets}
        began = sim.time

        def turn(instant):
            if instant == ran.end:
                return abs(sum(targets.values()))
            part = (instant - began) / (ran.end - began)
            return abs(sum(rests[name] + (to - rests[name]) * part
                           for name, to in targets.items()))

        ran, found = signalled_together(sim, seconds, **targets)
        self.assertEqual({name: one.status for name, one in found.items()},
                         {'ring': 'blocked', 'sleeve': 'blocked'})
        stop, = ran.stops
        self.assertEqual((stop.coordinate, stop.side, stop.bound, stop.value),
                         ('carriage.travel', 'low', SEAT, sim.state['lift']))
        self.assertLessEqual(turn(stop.time), PLAY)
        self.assertGreater(
            turn(math.nextafter(stop.time, math.inf)), PLAY,
            f'stopped at {stop.time} s inside the play, '
            f'{[one.admitted for one in found.values()]} admitted')
        self.assertEqual(stop.signals,
                         {name: sim.state[name] for name in targets})
        self.assertEqual(abs(sum(stop.signals.values())), turn(stop.time))
        self.assertEqual(sim.time, ran.end)

    def test_both_are_stopped_where_the_bound_rises(self):
        for ring, sleeve in TOGETHER:
            for way in (1.0, -1.0):
                with self.subTest(ring=way * ring, sleeve=way * sleeve):
                    sim = Sim(SeatedByTwo())
                    targets = {'ring': way * ring, 'sleeve': way * sleeve}
                    residue = self.residue(sim, **targets)
                    self.assertGreater(residue, 0.0)
                    self.assertLess(residue, 1e-15)
                    self.halted(sim, **targets)

    def test_the_narrow_pin_is_not_passed(self):
        """With the carriage at its limit, and one unit in the last
        place above it, where the residue would place the crossing
        halfway along the play and the walk would step over the pin."""
        for lift in (SEAT, math.nextafter(SEAT, math.inf)):
            for ring, sleeve in TOGETHER:
                for way in (1.0, -1.0):
                    with self.subTest(lift=lift, ring=way * ring,
                                      sleeve=way * sleeve):
                        sim = Sim(PinnedByTwo(), state={'lift': lift})
                        targets = {'ring': way * ring, 'sleeve': way * sleeve}
                        self.assertGreater(self.residue(sim, **targets), 0.0)
                        self.halted(sim, **targets)

    def test_a_path_ending_a_rounding_past_the_kink_is_stopped_at_it(self):
        """The path ends at the first number past the play, and starts
        at rest or at an instant from which the last two instants of the
        path are one rounded distance away: there the stop is short of
        the end by less than the fraction of the path can say."""
        rests = {'ring': 0.418, 'sleeve': 0.392}
        past = math.nextafter(PLAY, math.inf)
        targets = {'ring': 0.445, 'sleeve': past - 0.445}
        self.assertEqual(sum(targets.values()), past)
        fine = 0.5 + 3 * 2.0 ** -53
        end = fine + 1.25
        self.assertEqual((math.nextafter(end, 0.0) - fine) / (end - fine), 1.0)
        for began, seconds in ((0.0, 1.0), (fine, 1.25)):
            for way in (1.0, -1.0):
                with self.subTest(began=began, way=way):
                    sim = Sim(SeatedByTwo(), state={
                        name: way * rest for name, rest in rests.items()})
                    if began:
                        sim.run(began)
                    self.halted(sim, seconds, **{
                        name: way * to for name, to in targets.items()})

    def test_the_play_itself_is_admitted_whole(self):
        for ring, sleeve in ((1.0, 0.5), (1.0, 0.95), (3.0, -1.1),
                             (-1.0, -0.95)):
            with self.subTest(ring=ring, sleeve=sleeve):
                sim = Sim(SeatedByTwo())
                ran, found = signalled_together(sim, 1.0, ring=ring,
                                                sleeve=sleeve)
                self.assertEqual({name: (one.status, sim.state[name])
                                  for name, one in found.items()},
                                 {'ring': ('completed', ring),
                                  'sleeve': ('completed', sleeve)})
                self.assertEqual(ran.stops, ())

    def test_a_bound_rising_from_the_start_admits_nothing(self):
        """At the end of the play the bound rises from the start of the
        path, through a kink where it steepens or with none ahead."""
        self.assertEqual(1.0 + 0.95, PLAY)
        for way in (1.0, -1.0):
            for ring, sleeve in ((1.01, 0.96), (3.0, 0.5), (5.0, 5.0)):
                with self.subTest(ring=way * ring, sleeve=way * sleeve):
                    sim = Sim(SeatedByTwo(), state={'ring': way * 1.0,
                                                    'sleeve': way * 0.95})
                    ran, found = signalled_together(
                        sim, 1.0, ring=way * ring, sleeve=way * sleeve)
                    self.assertEqual({name: (one.status, one.admitted)
                                      for name, one in found.items()},
                                     {'ring': ('blocked', 0.0),
                                      'sleeve': ('blocked', 0.0)})
                    self.assertEqual(ran.stops[0].time, ran.origin)
            _ran, found = signalled_together(sim, 1.0, ring=0.0, sleeve=0.0)
            self.assertEqual({one.status for one in found.values()},
                             {'completed'})


class RequestTest(BaseNodeTest):
    """Tasks 5.1 to 5.8: what a halted signal does, and what its run
    reports."""

    def test_the_clip_precedes_the_events(self):
        # The gate's events are at every 200 degrees, so the whole
        # travel of 1000 would cross five surfaces; the halt admits 300,
        # and exactly ONE event fires, at the same landing the short
        # signal fires it at.
        long = Sim(Gate())
        ran, _crank = signalled(long, 'crank', by=1000.0)
        self.assertEqual([commit.signals for commit in ran.commits],
                         [{'crank': 200.0}])
        short = Sim(Gate())
        ran, _crank = signalled(short, 'crank', by=300.0)
        self.assertEqual([commit.signals for commit in ran.commits],
                         [{'crank': 200.0}])

    def test_a_request_stopped_at_zero_travel_is_admitted(self):
        sim = Sim(Freeze(), state={'crank': 180.0, 'selector': 3.0})
        before = sim.state
        ran, selector = signalled(sim, 'selector', by=3.0)
        self.assertEqual((selector.admitted, selector.status),
                         (0.0, 'blocked'))
        self.assertEqual(ran.commits, ())
        self.assertEqual(sim.state, dict(before, time=1.0))
        self.assertEqual(len(ran.stops), 1)
        stop = ran.stops[0]
        self.assertEqual(stop.coordinate, 'knob.travel')
        self.assertEqual(stop.side, 'high')
        self.assertEqual(stop.bound, 18.0)
        self.assertEqual(stop.value, 18.0)
        self.assertEqual(stop.signals, {'selector': 3.0})
        self.assertEqual(stop.time, 0.0)

    def test_admitted_is_in_design_units_on_a_scaled_driver(self):
        sim = Sim(ScaledStroke())
        _ran, lift = signalled(sim, 'lift', by=20.0)
        # The bank holds native units, where the plate's stop is 9; the
        # driver's scale is 0.5 design units per native unit.
        self.assertEqual(sim.state['lift'], 9.0)
        self.assertEqual(lift.admitted, 4.5)

    def test_two_constraints_at_one_landing_are_two_entries(self):
        sim = Sim(TwoStops())
        ran, lift = signalled(sim, 'lift', by=20.0)
        self.assertEqual(lift.admitted, 9.0)
        self.assertEqual(sorted((stop.coordinate, stop.side)
                                for stop in ran.stops),
                         [('back.lift', 'high'), ('front.lift', 'high')])
        self.assertEqual([stop.signals for stop in ran.stops],
                         [{'lift': 9.0}, {'lift': 9.0}])
        self.assertEqual({stop.time for stop in ran.stops}, {9.0 / 20.0})

    def test_a_whole_travel_reports_no_stop(self):
        sim = Sim(Stroke())
        ran, lift = signalled(sim, 'lift', by=5.0)
        self.assertEqual((lift.admitted, lift.status), (5.0, 'completed'))
        self.assertEqual(ran.stops, ())

    def test_sim_stops_is_a_bounded_ring_under_record(self):
        sim = Sim(Stroke(), record=2)
        self.assertEqual(sim.stops, ())
        for _ in range(3):
            signalled(sim, 'lift', by=20.0)
            signalled(sim, 'lift', by=-20.0)
        self.assertEqual(len(sim.stops), 2)
        self.assertEqual({stop.coordinate for stop in sim.stops},
                         {'plate.lift'})

    def test_sim_stops_is_empty_without_record(self):
        sim = Sim(Stroke())
        signalled(sim, 'lift', by=20.0)
        self.assertEqual(sim.stops, ())


#: Every fixture the agreement test samples, as
#: `(model, state, input, travel)`.
SAMPLED = (
    (Pawl, {'crank': 1000.0}, 'crank', -120.0),
    (Stroke, None, 'lift', 5.0),
    (ScaledStroke, None, 'lift', 8.0),
    (Lock, {'selector': 3.0}, 'selector', 2.0),
    (Freeze, {'selector': 3.0}, 'crank', 300.0),
    (Kinked, {'selector': 3.0}, 'crank', 20.0),
    (Gate, None, 'crank', 250.0),
    (Outside, {'feed': 20.0}, 'feed', -8.0),
    (Decorative, None, 'crank', 300.0),
)


class AgreementTest(BaseNodeTest):
    """Task 6.1: the compiled chain agrees with the POSE.

    The composition is substitution and never simplification, so the
    chain performs arithmetic equivalent to the enumeration's over the
    identical native values. Compared with `math.isclose` rather than bit
    for bit: bit-for-bit is a claim about evaluation ORDER that neither
    this design nor ADR-113's makes, and the bug this test exists to
    catch -- a composition that simplified -- is orders of magnitude
    wide, not an ulp (design section 10).
    """

    def test_every_chain_agrees_with_the_tree_it_poses(self):
        from machinome.motion.ports import machine_marking, get_coordinate

        for model, state, input_id, travel in SAMPLED:
            with self.subTest(model=model.__name__):
                sim = Sim(model(), state=state)
                machine = sim._machine
                origin = machine.bank[input_id]
                for step in range(21):
                    bank = dict(machine.bank)
                    bank[input_id] = origin + travel * (step / 20.0)
                    with machine_marking(machine.marks):
                        machine.pose(bank)
                    for entry in machine.bounds:
                        held = {name: bank[name]
                                for name in entry.chain_names}
                        chained = entry.chain.evaluate(held)
                        node, name = (entry.node, entry.joint.name)
                        posed = get_coordinate(node, name)._value
                        posed = 0.0 if posed is None else posed
                        self.assertTrue(
                            math.isclose(chained, posed, rel_tol=1e-12,
                                         abs_tol=1e-12),
                            f'{entry.coordinate}: chain {chained!r} '
                            f'against pose {posed!r}')


class AuthorityTest(BaseNodeTest):
    """Task 6.3 and 6.5: ONE authority judges one binding."""

    def spy(self):
        """Both judgement sites' consultation of the MARK, recorded."""
        from machinome.motion import couplings as couplings_module
        from machinome.motion import joints as joints_module

        seen = []
        originals = {}
        for module in (joints_module, couplings_module):
            originals[module] = module.machine_owned

            def recorded(node, name, _module=module,
                         _original=originals[module]):
                answer = _original(node, name)
                seen.append((_module.__name__.rsplit('.', 1)[-1], name,
                             answer))
                return answer

            module.machine_owned = recorded
        self.addCleanup(
            lambda: [setattr(module, 'machine_owned', original)
                     for module, original in originals.items()])
        return seen

    def test_a_request_marks_the_coordinates_it_compiled(self):
        seen = self.spy()
        sim = Sim(Gate())
        # Construction is NOT a run: nothing is marked there.
        self.assertTrue(all(not answer for _site, _name, answer in seen))
        seen.clear()
        _ran, crank = signalled(sim, 'crank', by=1000.0)
        # The halt landed the shutter EXACTLY on its inclusive bound and
        # the pose accepted it, without the enumeration judging it.
        self.assertEqual(crank.admitted, 300.0)
        self.assertIn(('joints', 'travel', True), seen)
        self.assertIn(('couplings', 'travel', True), seen)

    def test_a_pose_that_is_not_a_request_is_judged_by_the_enumeration(self):
        sim = Sim(Gate())
        signalled(sim, 'crank', by=1000.0)
        taken = sim.snapshot()
        seen = self.spy()
        sim.restore(taken)
        self.assertTrue(seen)
        self.assertTrue(all(not answer for _site, _name, answer in seen))

    def test_the_mark_is_inert_for_a_binding_outside_a_simulation(self):
        from .running_project.machine import GateBody

        seen = self.spy()
        GateBody().set_state(**{'feed': 10.0, 'twist': 0.0, 'time': 0.0})
        self.assertTrue(seen)
        self.assertTrue(all(not answer for _site, _name, answer in seen))

    def test_a_commit_out_of_range_refuses_the_request_by_name(self):
        from machinome.motion.joints import JointRangeError

        sim = Sim(Shut(), record=8)
        before = sim.state
        posed = sim.node.shutter.travel.value
        sim.signal('crank', by=400.0)
        with self.assertRaises(JointRangeError) as caught:
            sim.run(1)
        message = str(caught.exception)
        self.assertIn("joint 'travel'", message)
        self.assertIn("the coordinate 'shutter.travel'", message)
        self.assertIn('high bound of 0.0', message)
        self.assertIn('sim.run(1)', message)
        self.assertIn('committed nothing', message)
        # The bank, the tree and the record stand exactly as they did.
        self.assertEqual(sim.state, before)
        self.assertEqual(sim.node.shutter.travel.value, posed)
        self.assertEqual(sim.commits, ())
        self.assertEqual(sim.stops, ())


class AcceptanceTest(BaseNodeTest):
    """Task 7: the shapes the Curta's interlocks actually take."""

    def test_the_freeze_frees_the_knob_at_rest_and_holds_it_off_rest(self):
        at_rest = Sim(Freeze(), state={'selector': 3.0})
        free, selector = signalled(at_rest, 'selector', by=3.0)
        self.assertEqual(selector.admitted, 3.0)
        self.assertEqual(free.stops, ())
        self.assertEqual(at_rest.node.knob.travel.value, 36.0)

        off_rest = Sim(Freeze(), state={'crank': 180.0, 'selector': 3.0})
        held, selector = signalled(off_rest, 'selector', by=3.0)
        self.assertEqual(selector.admitted, 0.0)
        self.assertEqual(len(held.stops), 1)

    def test_the_freeze_lets_the_crank_run_where_the_sketch_stops_it(self):
        # THIS is the correction of design section 4, as evidence rather
        # than as an opinion: the same request, the same knob setting,
        # the two declarations side by side.
        freeze = Sim(Freeze(), state={'selector': 3.0})
        ran, crank = signalled(freeze, 'crank', by=360.0)
        self.assertEqual(crank.admitted, 360.0)
        self.assertEqual(ran.stops, ())
        self.assertEqual([commit.signals for commit in ran.commits],
                         [{'crank': 360.0}])
        self.assertEqual(freeze.state['count'], 1)

        sketch = Sim(Lock(), state={'selector': 3.0})
        stopped, crank = signalled(sketch, 'crank', by=360.0)
        self.assertEqual(crank.admitted, math.nextafter(1.0, 0.0))
        self.assertEqual(stopped.commits, ())
        self.assertEqual(len(stopped.stops), 1)
        self.assertEqual(sketch.state['count'], 0)

    def test_a_plain_numeric_range_stops_a_request_of_twenty_at_nine(self):
        sim = Sim(Stroke())
        _ran, lift = signalled(sim, 'lift', by=20.0)
        self.assertEqual(lift.admitted, 9.0)
        self.assertEqual(sim.state['lift'], 9.0)
        # Inclusive, and the pose accepts it.
        self.assertEqual(sim.node.plate.lift.value, 9.0)

    def test_the_gate_shows_the_coarseness_of_one_clip_per_request(self):
        # The bounds are read ONCE, over the bank the run STARTED from:
        # the long run is halted against the gate as the maker found it,
        # and the split pair lets the first run's commit open the gate
        # before the second reads it. Deliberate coarseness (design
        # section 8), not a defect.
        long = Sim(Gate())
        self.assertEqual(signalled(long, 'crank', by=1000.0)[1].admitted,
                         300.0)

        split = Sim(Gate())
        _first, first = signalled(split, 'crank', by=200.0)
        _second, second = signalled(split, 'crank', by=800.0)
        self.assertEqual(first.admitted, 200.0)
        self.assertEqual(second.admitted, 800.0)
        self.assertEqual(split.state['crank'], 1000.0)
        self.assertEqual(split.state['opened'], 1)

    def test_a_ranged_joint_nothing_binds_admits_every_request(self):
        sim = Sim(Decorative())
        ran, crank = signalled(sim, 'crank', by=3600.0)
        self.assertEqual(crank.admitted, 3600.0)
        self.assertEqual(ran.stops, ())
        self.assertEqual(sim.state['count'], 10)


class HaltTest(BaseNodeTest):
    """A stop halts the signals its level reads, never the clock: the
    other signals go on, a later stop may halt another signal in the
    same run, and a halted signal does not resume."""

    def test_a_halt_stops_only_the_signals_its_level_reads(self):
        sim = Sim(Stroke())
        sim.signal('lift', by=20.0)
        sim.signal('crank', by=360.0)
        ran = sim.run(1)
        stop, = ran.stops
        self.assertEqual((stop.coordinate, stop.time, stop.signals),
                         ('plate.lift', 9.0 / 20.0, {'lift': 9.0}))
        outcomes = {one.input: (one.status, one.admitted)
                    for one in ran.signals}
        self.assertEqual(outcomes, {'lift': ('blocked', 9.0),
                                    'crank': ('completed', 360.0)})
        commit, = ran.commits
        self.assertEqual((commit.time, commit.signals),
                         (1.0, {'crank': 360.0}))
        self.assertEqual(sim.time, 1.0)

    def test_a_later_stop_halts_another_signal_in_the_same_run(self):
        sim = Sim(TwoInputs())
        sim.signal('lift', by=20.0)
        sim.signal('feed', by=10.0)
        ran = sim.run(1)
        self.assertEqual([(stop.coordinate, stop.time, stop.signals)
                          for stop in ran.stops],
                         [('plate.lift', 9.0 / 20.0, {'lift': 9.0}),
                          ('slide.travel', 0.5, {'feed': 5.0})])
        self.assertEqual({one.input: (one.status, one.admitted)
                          for one in ran.signals},
                         {'lift': ('blocked', 9.0),
                          'feed': ('blocked', 5.0)})
        self.assertEqual(sim.time, 1.0)

    def test_a_halted_signal_does_not_resume(self):
        sim = Sim(Stroke(), state={'lift': 5.0})
        _ran, lift = signalled(sim, 'lift', by=10.0)
        self.assertEqual((lift.status, lift.admitted), ('blocked', 4.0))
        later = sim.run(10)
        self.assertEqual(later.signals, ())
        self.assertEqual(sim.state['lift'], 9.0)
        # A new signal is accepted at once, and halted at once with
        # nothing admitted where it pushes into the same stop.
        again, lift = signalled(sim, 'lift', by=10.0)
        self.assertEqual((lift.status, lift.admitted), ('blocked', 0.0))
        self.assertEqual(again.stops[0].time, again.origin)
        _back, lift = signalled(sim, 'lift', by=-4.0)
        self.assertEqual((lift.status, lift.admitted), ('completed', -4.0))
        self.assertEqual(sim.state['lift'], 5.0)


class ZeroBehaviourChangeTest(BaseNodeTest):
    """Task 8: what this cycle must not have moved.

    The whole existing suite is the first assertion (task 8.1) and it is
    not repeated here; these are the three statements design section 15
    makes that deserve naming, and `tests/test_machine_publication.py`'s
    own `ZeroBehaviourChangeTest` carries task 8.5 -- a stateless tree
    enters no path of the engine, and its published document is the recorded
    one, byte for byte.
    """

    def test_a_posed_binding_outside_a_bound_is_still_refused(self):
        from machinome.motion.joints import JointRangeError

        from .running_project.machine import GateBody, SweptBody

        # The close-of-enumeration judgement: the pin tumbler's plug may
        # not turn while the pins stand unseated, judged when the pass
        # that bound them closes.
        with self.assertRaises(JointRangeError) as caught:
            GateBody().set_state(feed=10.0, twist=45.0, time=0.0)
        self.assertIn('plug', str(caught.exception))
        # And the bind-time judgement of a plain numeric range.
        with self.assertRaises(JointRangeError) as caught:
            SweptBody().set_state(steer=60.0, motor=0.0)
        self.assertIn('travel', str(caught.exception))
        self.assertIn('60', str(caught.exception))

    def test_a_machine_fixture_with_no_ranged_joint_is_cycle_ones(self):
        from .machine_project.counter import Counter

        sim = Sim(Counter(), record=8)
        self.assertEqual(sim._machine.bounds, ())
        self.assertEqual(sim._machine.marks, frozenset())
        ran, crank = signalled(sim, 'crank', by=1080.0)
        self.assertEqual(crank.admitted, 1080.0)
        self.assertEqual(ran.stops, ())
        self.assertEqual([commit.signals['crank'] for commit in ran.commits],
                         [360.0, 720.0, 1080.0])
        self.assertEqual(sim.state, {'crank': 1080.0, 'tens': 0, 'time': 1.0,
                                     'units': 3})
        self.assertEqual(sim.stops, ())
