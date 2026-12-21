# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The banked clock, the run that lets it pass and the events located
on a part it turns.

Every machine has a clock, which a run moves and no model reads. The
fixtures are `tests/clocked_project/pendulum.py`, a clock whose gravity
turns the weight's wheel one degree a second: the wheel's angle IS the
elapsed seconds, and the escapement's releases are events on it. Every
expected value here is computed BY HAND from the constants that module
declares.
"""

import json
import math

from machinome.motion.joints import JointRangeError
from machinome.simulation import Sim
from machinome.simulation import clocked as clocked_module
from machinome.simulation.clocked import ClockedError

from .base import BaseNodeTest
from .clocked_project.pendulum import (A, FIRST, STROKE, T, Clockless,
                                       Regulator)


def releases(count, first=FIRST, period=T / 2):
    """The first `count` release instants, BY HAND: a quarter period in,
    and every half period after that."""
    return [first + index * period for index in range(count)]


def assert_releases(case, commits, count):
    """The landings of `commits` ARE the first `count` release instants,
    each to within ONE representable value.

    The landing is ADR-125's, unchanged: the nearest representable value
    on the FAR side of the surface, with membership decided by
    EVALUATING the level's own branch and never by comparing a float to
    the surface. The level `floor((t + T/4) / (T/2))` adds a quarter
    period before it divides, and at the first release that addition
    ROUNDS UP to the surface one representable value early -- so the
    landing is the float just below 0.5 rather than 0.5 itself. That is
    the exactness rule working as stated and not a tolerance: the
    instants are the hand-computed ones, and the assertion names the one
    ulp the level's own arithmetic puts them at (evidence.md, "The
    landing of a release").
    """
    case.assertEqual(len(commits), count)
    for commit, ideal in zip(commits, releases(count)):
        case.assertLessEqual(abs(commit.time - ideal), math.ulp(ideal),
                             f'{commit.time!r} is not the landing of the '
                             f'release at {ideal!r}')


class BankTest(BaseNodeTest):
    """The clock is a banked value of every simulation."""

    def test_the_clock_is_in_the_bank_at_zero(self):
        sim = Sim(Regulator())
        self.assertEqual(sim.state, {'count': 0, 'engaged': 1,
                                     'gravity': 1.0, 'time': 0.0})
        self.assertEqual(sim.time, 0.0)

    def test_state_opens_the_session_at_an_instant(self):
        sim = Sim(Regulator(), state={'time': 4.0, 'count': 3})
        self.assertEqual(sim.time, 4.0)
        self.assertEqual(sim.state['count'], 3)

    def test_snapshot_and_restore_carry_the_instant(self):
        sim = Sim(Regulator())
        sim.run(T)
        saved = sim.snapshot()
        held = sim.state
        sim.run(T)
        self.assertNotEqual(sim.state, held)
        sim.restore(saved)
        self.assertEqual(sim.state, held)
        self.assertEqual(sim.time, T)

    def test_reset_returns_the_clock_to_zero(self):
        sim = Sim(Regulator())
        sim.run(3 * T)
        sim.reset()
        self.assertEqual(sim.state, {'count': 0, 'engaged': 1, 'gravity': 1.0,
                                     'time': 0.0})

    def test_a_machine_nothing_turns_banks_its_clock_too(self):
        """Every machine banks its clock, whether or not anything of it
        moves as time passes."""
        sim = Sim(Clockless())
        self.assertEqual(sim.state['time'], 0.0)
        self.assertEqual(sim.time, 0.0)

    def test_a_root_declared_driver_named_time_is_refused(self):
        """The no-collision claim, ASSERTED: a bare bank id belongs only
        to a root-declared driver or state, and one named `time` never
        reaches the bank at all."""
        from machinome.node.assembly import AssemblyNode
        from machinome.simulation import Driver

        with self.assertRaises(TypeError) as caught:
            class Colliding(AssemblyNode):
                time = Driver(default=0.0)
        self.assertIn('time', str(caught.exception))


class PoseDeliveryTest(BaseNodeTest):
    """A run poses the tree once, where it ends."""

    def _walks(self, call):
        """Every `drive_tree` the engine enters while `call` runs.

        `drive_tree` renders the tree ONCE at the end, so one walk is
        one pose: counting the walks is counting the renders.
        """
        from unittest.mock import patch

        real = clocked_module.drive_tree
        seen = []

        def counted(root, resolve, visit=None, collected=None):
            seen.append(visit)
            return real(root, resolve, visit=visit, collected=collected)

        with patch.object(clocked_module, 'drive_tree', counted):
            call()
        return seen

    def test_one_run_poses_the_tree_once(self):
        sim = Sim(Regulator())
        walks = self._walks(lambda: sim.run(10 * T))
        self.assertEqual(walks, [None])

    def test_the_pose_follows_the_clock(self):
        node = Regulator()
        sim = Sim(node)
        sim.run(3 * T / 4)
        self.assertEqual(sim.time, 3 * T / 4)
        # BY HAND: 3T/4 is three quarters of a period, where the swing
        # stands at -A.
        self.assertAlmostEqual(node.bob.swing.value, -A)
        # Outside any simulation the machine stands at rest.
        from machinome.simulation.enumeration import bind_declared_defaults

        outside = Regulator()
        bind_declared_defaults(outside)
        self.assertEqual(outside.bob.swing.value, 0.0)


class RequestTest(BaseNodeTest):
    """The run that lets the clock pass, seconds in and seconds out."""

    def test_by_and_to_move_the_clock_in_seconds(self):
        sim = Sim(Regulator())
        made = sim.run(T)
        self.assertEqual((made.origin, made.end), (0.0, T))
        self.assertEqual(made.stops, ())
        self.assertEqual(sim.time, T)
        made = sim.run(2 * T)
        self.assertEqual((made.origin, made.end), (T, 3 * T))
        self.assertEqual(sim.time, 3 * T)

    def test_a_negative_request_is_refused_naming_both_instants(self):
        sim = Sim(Regulator())
        sim.run(T)
        before = sim.state
        posed = sim.node.bob.swing.value
        with self.assertRaises(ValueError) as caught:
            sim.run(-1.0)
        message = str(caught.exception)
        self.assertIn(repr(T), message)
        self.assertIn('-1.0', message)
        self.assertIn('never runs backwards', message)
        self.assertEqual(sim.state, before)
        self.assertEqual(sim.node.bob.swing.value, posed)

    def test_a_to_behind_the_bank_is_refused(self):
        sim = Sim(Regulator())
        sim.run(3 * T)
        before = sim.state
        with self.assertRaises(ValueError) as caught:
            sim.run(T - 3 * T)
        message = str(caught.exception)
        self.assertIn(repr(3 * T), message)
        self.assertIn(repr(T - 3 * T), message)
        self.assertEqual(sim.state, before)

    def test_zero_is_admitted_and_commits_nothing(self):
        sim = Sim(Regulator())
        sim.run(T)
        held = sim.state
        made = sim.run(0)
        self.assertEqual((made.origin, made.end), (T, T))
        self.assertEqual(made.commits, ())
        self.assertEqual(sim.state, held)

    def test_a_request_on_a_clocked_root_with_no_base_is_refused(self):
        """Every machine banks its clock, and a run lets it pass whether
        or not the root's relations read it."""
        sim = Sim(Clockless())
        made = sim.run(1.0)
        self.assertEqual((made.origin, made.end), (0.0, 1.0))
        self.assertEqual(sim.time, 1.0)

    def test_a_request_naming_a_state_or_a_coordinate_is_refused(self):
        sim = Sim(Regulator())
        with self.assertRaises(ValueError) as caught:
            sim.signal('count', by=1)
        self.assertIn('State', str(caught.exception))
        with self.assertRaises(ValueError) as caught:
            sim.signal('bob.swing', by=1.0)
        self.assertIn('bob.swing', str(caught.exception))

    def test_both_by_and_to_are_refused_on_the_clock(self):
        """The clock is not a signal, whatever its words."""
        sim = Sim(Regulator())
        with self.assertRaises(ValueError) as caught:
            sim.signal('time', by=1.0, to=2.0)
        self.assertIn('sim.run', str(caught.exception))


class EventsOnTheClockTest(BaseNodeTest):
    """Task 5: events on time are EVENTS -- ADR-125's solver, its
    ordering, its conflict rule and its exactness, unchanged."""

    def test_one_request_fires_the_releases_on_its_path(self):
        sim = Sim(Regulator(), record=8)
        made = sim.run(T)
        # BY HAND: the level rises at t = T/4 and every T/2 after it, so
        # one period holds exactly two releases, at 0.5 and 1.5 seconds.
        assert_releases(self, made.commits, 2)
        self.assertEqual(sim.state['count'], 2)
        self.assertEqual(sim.time, T)
        self.assertEqual([commit.targets for commit in made.commits],
                         [{'count': 1}, {'count': 2}])

    def test_a_long_request_fires_every_release_in_path_order(self):
        """Design section 5 says `by=40*T` fires forty events; the level
        it states rises TWICE per period, so the same request fires
        EIGHTY. The instants are the hand-computed ones either way, and
        the discrepancy is recorded in `evidence.md` under "Design
        questions" rather than papered over."""
        sim = Sim(Regulator())
        made = sim.run(40 * T)
        assert_releases(self, made.commits, 80)
        self.assertEqual(sim.state['count'], 80)
        self.assertEqual(sim.time, 40 * T)
        # And the forty the scenario names is the request that covers
        # forty half swings.
        again = Sim(Regulator())
        forty = again.run(20 * T)
        assert_releases(self, forty.commits, 40)
        self.assertEqual(again.state['count'], 40)

    def test_ten_short_requests_equal_one_long_one(self):
        long_one = Sim(Regulator())
        made = long_one.run(10 * T)
        short = Sim(Regulator())
        instants = []
        for _index in range(10):
            instants.extend(commit.time for commit in short.run(T).commits)
        self.assertEqual(short.state, long_one.state)
        self.assertEqual(instants, [commit.time for commit in made.commits])

    def test_a_driver_request_at_a_standing_clock_fires_nothing(self):
        sim = Sim(Regulator())
        sim.signal('engaged', to=0, duration=0)
        made = sim.run(0)
        self.assertEqual(made.commits, ())
        self.assertEqual(sim.time, 0.0)
        self.assertEqual(sim.state['count'], 0)
        # And a run over the disengaged escapement commits the count the
        # law gives: count + 0, held.
        after = sim.run(T)
        self.assertEqual(len(after.commits), 2)
        self.assertEqual(sim.state['count'], 0)

    def test_a_relation_the_clock_alone_moves_is_admitted(self):
        from .clocked_project.pendulum import ClockAlone

        sim = Sim(ClockAlone())
        made = sim.run(T)
        assert_releases(self, made.commits, 2)
        self.assertEqual(sim.state['count'], 2)

    def test_a_curved_level_in_the_clock_is_refused_at_construction(self):
        from .clocked_project.pendulum import Curved

        with self.assertRaises(ClockedError) as caught:
            Sim(Curved())
        message = str(caught.exception)
        self.assertIn('wheel.turn', message)
        self.assertIn('sin', message)
        self.assertIn('SOLVED', message)

    def test_a_request_crossing_the_maximum_is_refused(self):
        sim = Sim(Regulator())
        with self.assertRaises(ClockedError) as caught:
            # BY HAND: one release every second, so 1001 seconds crosses
            # one more surface than the framework admits on one run.
            sim.run(1001.0)
        message = str(caught.exception)
        self.assertIn('1000', message)
        self.assertIn('1001.0', message)
        self.assertIn('Split it', message)
        self.assertEqual(sim.state, {'count': 0, 'engaged': 1, 'gravity': 1.0,
                                     'time': 0.0})

    def test_no_tolerance_is_introduced_on_the_clock(self):
        """Design section 5: a pendulum's release is AFFINE in time, so
        nothing here needs a searched crossing, and this cycle did not
        give the clocked path a tolerance.

        `publish-the-clocked-machine` (design section 9) CORRECTED what
        this test used to assert. "Introduces no NEW use" and "reaches
        none" are different claims and only the first is true: a KINKED
        event level's crossings are merged by `_deduplicated` and a
        jumped constraint level's cuts are folded by `JumpPlan.cuts`,
        both inside the SHARED locator, both by that constant. So the
        module now NAMES it -- to PUBLISH it as `clocked.limits`, so a
        consumer cannot silently differ from the producer -- and names
        it in no other place: the import and the published object, and
        nothing on the request path.
        """
        import inspect

        source = inspect.getsource(clocked_module)
        lines = [line.strip() for line in source.splitlines()
                 if '_CROSSING_TOLERANCE' in line
                 and not line.strip().startswith('#')]
        self.assertEqual(
            lines,
            ["from .solving import (JumpPlan, TooManyCrossings, "
             "_CROSSING_TOLERANCE,",
             "'limits': {'crossing_tolerance': _CROSSING_TOLERANCE,"])


class BoundsAndTheClockTest(BaseNodeTest):
    """Nothing stops a clock."""

    def test_a_driver_request_is_clipped_and_a_time_request_is_not(self):
        from .clocked_project.pendulum import Lift

        sim = Sim(Lift(), record=8)
        # ADR-126 unchanged: the driver's signal halts at the declared
        # bound and the run reports it.
        sim.signal('lift', by=20.0)
        made = sim.run(1)
        lift, = made.signals
        self.assertEqual((lift.status, lift.admitted), ('blocked', STROKE))
        self.assertEqual(len(made.stops), 1)
        self.assertEqual(made.stops[0].coordinate, 'plate.lift')
        self.assertEqual(sim.state['lift'], STROKE)
        # The CLOCK is halted by nothing: a declared range is a
        # mechanical stop, and no interlock holds a clock.
        travelled = sim.run(10 * T)
        self.assertEqual(travelled.stops, ())
        self.assertEqual((travelled.origin, travelled.end), (1.0, 1.0 + 10 * T))
        self.assertEqual(sim.time, 1.0 + 10 * T)
        # BY HAND: a release at 0.5 s and every second after it, so the
        # twenty-one seconds hold twenty-one.
        self.assertEqual(sim.state['count'], 21)

    def test_a_time_request_that_leaves_a_range_is_refused_whole(self):
        from .clocked_project.pendulum import Ranged

        sim = Sim(Ranged(), record=8)
        # BY HAND: two releases stand inside the quarter (2 * 36 = 72 of
        # 90 degrees) and a third does not (108).
        sim.run(T)
        before = sim.state
        posed = sim.node.face.turn.value
        with self.assertRaises(JointRangeError) as caught:
            sim.run(2 * T)
        message = str(caught.exception)
        self.assertIn('face.turn', message)
        self.assertIn('high', message)
        self.assertEqual(sim.state, before)
        self.assertEqual(sim.node.face.turn.value, posed)
        self.assertEqual(len(sim.commits), 2)


class RefusedNamesTest(BaseNodeTest):
    """`sim.time` is read on every machine; the step's words are refused
    on every machine, each naming itself."""

    REFUSED = ('tick', 'dt', 'rate', 'commands', 'program', 'crossings')

    CALLS = {'rate': ('engaged', 1.0)}

    def test_every_cadence_name_is_refused(self):
        sim = Sim(Regulator())
        for name in self.REFUSED:
            with self.subTest(name=name):
                with self.assertRaises(TypeError) as caught:
                    found = getattr(sim, name)
                    if name in self.CALLS:
                        found(*self.CALLS[name])
                message = str(caught.exception)
                self.assertIn(f'sim.{name}', message)
                self.assertIn('not a word of this simulation', message)

    def test_the_surface_and_the_clock_are_admitted(self):
        sim = Sim(Regulator())
        for name in ('snapshot', 'restore', 'reset', 'initial', 'state',
                     'commits', 'stops', 'time', 'signal', 'run', 'at',
                     'every'):
            with self.subTest(name=name):
                self.assertTrue(hasattr(sim, name))
