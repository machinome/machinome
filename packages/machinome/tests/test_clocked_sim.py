# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The clocked simulation: `Sim(model)`, and a run that solves its own
events.

A clocked simulation has no `dt`. It holds a BANK of every driver, every
state and the clock, poses the tree exactly as the build path poses a
driven model outside a simulation, and lets time pass in runs, every
input with a signal on its way moving along a straight path -- committing
every rising event on it, in path order, each reading what the one before
it left.

Task 6 of the change `declare-the-state`, with the construction refusals
of task 4 beside it. The originating project is
`projects/Calculators/Curta-Type-I-3x`.
"""

from machinome.motion.joints import JointRangeError
from machinome.node.assembly import AssemblyNode
from machinome.expression_graph import GraphValue
from machinome.simulation import Sim
from machinome.simulation.clocked import ClockedError
from machinome.units.label import Label

from .base import BaseNodeTest
from .clocked_project.counter import Counter, Stateless
from .clocked_project.units import (JumpsOnly, NEARLY_NINE, Rounded, Scaled,
                                    Timed, TimedTwin, Unrounded)
from .clocked_project import unsupported


def moved(sim, input_id, **words):
    """`input_id` signalled, and run for its one second."""
    sim.signal(input_id, **words)
    return sim.run(1)


def outcome(ran, input_id):
    """What `ran` says of the one signal on `input_id`."""
    found, = [one for one in ran.signals if one.input == input_id]
    return found


class ConstructionTest(BaseNodeTest):
    """Task 6.1: what a clocked `Sim` is constructed with."""

    def test_a_clocked_sim_takes_no_dt_and_holds_the_bank(self):
        sim = Sim(Counter())
        self.assertEqual(sim.state, {'crank': 0, 'tens': 0, 'time': 0.0,
                                     'units': 0})
        self.assertFalse(sim.running)
        self.assertTrue(sim.clocked)
        # Posed once, at the declared defaults.
        self.assertEqual(sim.node.units_dial.turn.value, 0.0)

    def test_a_dt_over_a_clocked_root_is_refused(self):
        node = Counter()
        with self.assertRaises(TypeError) as caught:
            Sim(node, 0.02)
        message = str(caught.exception)
        self.assertIn('dt', message)
        self.assertIn('sim.signal', message)

    def test_a_stateless_root_constructs_with_no_dt(self):
        """Every tree constructed with no dt is taken by the one engine
        (design section 17 of ``unify-the-simulation-model``): this
        test held the refusal of a stateless root given none."""
        sim = Sim(Stateless())
        self.assertEqual(sim.time, 0.0)
        self.assertIn('time', sim.state)

    def test_state_binds_declared_drivers_and_states(self):
        sim = Sim(Counter(), state={'crank': 90.0, 'units': 3})
        self.assertEqual(sim.state['crank'], 90.0)
        self.assertEqual(sim.state['units'], 3)
        self.assertEqual(sim.node.units_dial.turn.value, 3 * 36.0)

    def test_an_unknown_state_name_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            Sim(Counter(), state={'nonesuch': 1})
        self.assertIn('nonesuch', str(caught.exception))


class ConstructionRefusalTest(BaseNodeTest):
    """Tasks 4.5 and 6.1: what a simulation refuses about a clocked
    tree, which no class body could have seen."""

    def test_a_curved_at_is_refused_naming_the_driver_and_primitive(self):
        with self.assertRaises(ClockedError) as caught:
            Sim(unsupported.Curved())
        message = str(caught.exception)
        self.assertIn('crank', message)
        self.assertIn('sin', message)
        self.assertIn('SOLVED', message)

    def test_a_compound_at_is_refused(self):
        with self.assertRaises(ClockedError) as caught:
            Sim(unsupported.Compound())
        self.assertIn('one surface family', str(caught.exception))

    def test_a_remainder_at_is_refused(self):
        with self.assertRaises(ClockedError) as caught:
            Sim(unsupported.Remainder())
        self.assertIn('one surface family', str(caught.exception))

    def test_a_bare_arithmetic_at_is_refused(self):
        with self.assertRaises(ClockedError) as caught:
            Sim(unsupported.Arithmetic())
        self.assertIn('one surface family', str(caught.exception))

    def test_raw_text_in_an_at_is_refused(self):
        with self.assertRaises(ClockedError) as caught:
            Sim(unsupported.Textual())
        self.assertIn('$mystery', str(caught.exception))

    def test_a_law_returning_the_wrong_number_of_values_is_refused(self):
        with self.assertRaises(ClockedError) as caught:
            Sim(unsupported.WrongShape())
        message = str(caught.exception)
        self.assertIn('value', message)
        self.assertIn('ONE target', message)

    def test_a_state_nothing_writes_is_refused(self):
        with self.assertRaises(ClockedError) as caught:
            Sim(unsupported.Unwritten())
        message = str(caught.exception)
        self.assertIn('spare', message)
        self.assertIn('nothing writes it', message)

    def test_two_relations_of_the_tree_may_write_one_state(self):
        """Closure 1, C2: the root and the child both write the child's
        digit, at two different events on two different inputs. That is
        the Curta's stroke-and-clearing shape, and it is admitted; the
        one-event conflict is refused by the REQUEST."""
        sim = Sim(unsupported.TwoWriters())
        moved(sim, 'child.crank', by=360.0)
        self.assertEqual(sim.state['child.digit'], 1)
        moved(sim, 'ring', by=360.0)
        self.assertEqual(sim.state['child.digit'], 2)

    def test_a_relation_no_driver_can_reach_is_refused(self):
        """Closure 1, C4: every source a state, so nothing a request
        moves enters its level and it could never fire."""
        with self.assertRaises(ClockedError) as caught:
            Sim(unsupported.Unreachable())
        message = str(caught.exception)
        self.assertIn('shadow', message)
        self.assertIn('no declared driver', message)

    def test_an_instruction_targeting_a_state_is_refused(self):
        with self.assertRaises(ClockedError) as caught:
            Sim(unsupported.Instructed())
        message = str(caught.exception)
        self.assertIn('Reset', message)
        self.assertIn('value', message)

    def test_a_commit_law_made_entirely_of_jumps_is_admitted(self):
        """Task 4.3: the asymmetry with a running law, which refuses that
        shape as arithmetic -- a commit is evaluated at ONE POINT and
        never integrated, so a law of jumps is a perfectly good one."""
        sim = Sim(JumpsOnly())
        moved(sim, 'crank', by=360.0 * 12)
        # floor(4320 / 360) % 10 == 12 % 10 == 2, computed by hand.
        self.assertEqual(sim.state['value'], 2)


class RequestTest(BaseNodeTest):
    """Task 6.3: what a run of one signal is and what it moves."""

    def test_one_request_fires_one_event(self):
        sim = Sim(Counter())
        ran = moved(sim, 'crank', by=360.0)
        self.assertEqual([one.input for one in ran.signals], ['crank'])
        self.assertEqual(len(ran.commits), 1)
        self.assertEqual(sim.state['units'], 1)
        self.assertEqual(sim.state['crank'], 360.0)

    def test_ten_events_in_one_request_equal_ten_requests_of_one(self):
        once = Sim(Counter())
        once.signal('crank', by=3600.0, duration=10)
        long_run = once.run(10)

        many = Sim(Counter())
        short = [moved(many, 'crank', by=360.0) for _ in range(10)]

        self.assertEqual(len(long_run.commits), 10)
        self.assertEqual(once.state, many.state)
        self.assertEqual([commit.signals for commit in long_run.commits],
                         [commit.signals
                          for ran in short for commit in ran.commits])
        # The carry, computed by hand: ten strokes from zero leave the
        # units back at zero and the tens at one.
        self.assertEqual(once.state['units'], 0)
        self.assertEqual(once.state['tens'], 1)

    def test_the_carry_is_the_hand_computed_one(self):
        sim = Sim(Counter(), state={'units': 8, 'tens': 3})
        moved(sim, 'crank', by=360.0)
        self.assertEqual((sim.state['units'], sim.state['tens']), (9, 3))
        moved(sim, 'crank', by=360.0)
        self.assertEqual((sim.state['units'], sim.state['tens']), (0, 4))

    def test_to_moves_to_the_value(self):
        sim = Sim(Counter())
        ran = moved(sim, 'crank', to=1080.0)
        self.assertEqual(len(ran.commits), 3)
        self.assertEqual(sim.state['crank'], 1080.0)

    def test_a_backwards_request_moves_the_crank_and_fires_nothing(self):
        sim = Sim(Counter(), state={'crank': 3600.0, 'units': 9})
        moved(sim, 'crank', by=-3600.0)
        self.assertEqual(sim.state['crank'], 0.0)
        self.assertEqual(sim.state['units'], 9)
        # The pose follows the crank and the state, which is all a pose
        # is a function of.
        self.assertEqual(sim.node.units_dial.turn.value, 9 * 36.0)

    def test_a_request_naming_a_state_is_refused(self):
        sim = Sim(Counter())
        with self.assertRaises(ValueError) as caught:
            sim.signal('units', by=1)
        message = str(caught.exception)
        self.assertIn('units', message)
        self.assertIn('State', message)

    def test_a_request_naming_a_joint_coordinate_is_refused(self):
        sim = Sim(Counter())
        with self.assertRaises(ValueError) as caught:
            sim.signal('units_dial.turn', by=1.0)
        self.assertIn('units_dial.turn', str(caught.exception))

    def test_a_request_stating_both_by_and_to_is_refused(self):
        sim = Sim(Counter())
        with self.assertRaises(ValueError):
            sim.signal('crank', by=1.0, to=1.0)
        with self.assertRaises(ValueError):
            sim.signal('crank')

    def test_the_commit_record_names_the_relation_and_the_targets(self):
        sim = Sim(Counter())
        commit = moved(sim, 'crank', by=360.0).commits[0]
        self.assertIn('commits', commit.relation)
        self.assertEqual(commit.targets, {'units': 1, 'tens': 0})
        self.assertEqual(commit.signals, {'crank': 360.0})
        self.assertEqual(commit.time, 1.0)


class AtomicityTest(BaseNodeTest):
    """Task 6.5: a refused request commits nothing."""

    def test_a_law_raising_on_the_third_event_leaves_everything_alone(self):
        sim = Sim(unsupported.Exploding())
        before = dict(sim.state)
        posed = sim.node.face.turn.value
        sim.signal('crank', by=360.0 * 5)
        with self.assertRaises(Exception):
            sim.run(1)
        self.assertEqual(sim.state, before)
        self.assertEqual(sim.node.face.turn.value, posed)
        self.assertEqual(sim.commits, ())


class SessionSetupTest(BaseNodeTest):
    """Task 6.7: snapshot, restore, initial, reset, record."""

    def test_snapshot_and_restore_carry_the_states(self):
        sim = Sim(Counter())
        moved(sim, 'crank', by=1080.0)
        saved = sim.snapshot()
        moved(sim, 'crank', by=360.0)
        self.assertEqual(sim.state['units'], 4)
        sim.restore(saved)
        self.assertEqual(sim.state['units'], 3)
        self.assertEqual(sim.state['crank'], 1080.0)
        self.assertEqual(sim.node.units_dial.turn.value, 3 * 36.0)

    def test_reset_returns_to_the_initial_snapshot(self):
        sim = Sim(Counter(), state={'units': 2})
        self.assertEqual(sim.initial.values['units'], 2)
        moved(sim, 'crank', by=720.0)
        sim.reset()
        self.assertEqual(sim.state['units'], 2)
        self.assertEqual(sim.state['crank'], 0.0)

    def test_restore_refuses_a_snapshot_from_another_model(self):
        one = Sim(Counter())
        other = Sim(Scaled())
        saved = other.snapshot()
        before = dict(one.state)
        with self.assertRaises(ValueError):
            one.restore(saved)
        self.assertEqual(one.state, before)

    def test_record_keeps_a_bounded_ring(self):
        sim = Sim(Counter(), record=3)
        moved(sim, 'crank', by=3600.0)
        self.assertEqual(len(sim.commits), 3)
        self.assertEqual([commit.signals['crank'] for commit in sim.commits],
                         [2880.0, 3240.0, 3600.0])

    def test_without_record_the_request_is_still_complete(self):
        sim = Sim(Counter())
        ran = moved(sim, 'crank', by=1080.0)
        self.assertEqual(sim.commits, ())
        self.assertEqual(len(ran.commits), 3)


class SignalSessionTest(BaseNodeTest):
    """A snapshot carries the bank and not the signals on their way; a
    restore and a reset end every signal on its way, which the next run
    reports `cancelled`, and clear the records."""

    def outcomes(self, ran):
        return [(one.input, one.status, one.admitted) for one in ran.signals]

    def test_a_snapshot_carries_the_bank_and_not_the_signals(self):
        sim = Sim(Counter())
        sim.signal('crank', by=360.0, duration=4)
        sim.run(1)
        saved = sim.snapshot()
        self.assertEqual(saved.values, sim.state)
        self.assertEqual(saved, sim.snapshot())
        sim.run(1)
        self.assertEqual(sim.state['crank'], 180.0)
        sim.restore(saved)
        self.assertEqual(sim.state, saved.values)
        self.assertEqual((sim.state['crank'], sim.time), (90.0, 1.0))
        # The signal ended at the restore, where its input stood then.
        after = sim.run(1)
        self.assertEqual(self.outcomes(after),
                         [('crank', 'cancelled', 180.0)])
        self.assertEqual(sim.state['crank'], 90.0)
        self.assertEqual(self.outcomes(sim.run(1)), [])

    def test_reset_ends_every_signal_and_clears_the_records(self):
        sim = Sim(Counter(), record=8)
        sim.signal('crank', by=720.0, duration=2)
        sim.run(1.5)
        self.assertEqual(len(sim.commits), 1)
        sim.reset()
        self.assertEqual(sim.snapshot(), sim.initial)
        self.assertEqual(sim.time, 0.0)
        self.assertEqual(sim.commits, ())
        self.assertEqual(sim.stops, ())
        after = sim.run(1)
        self.assertEqual(self.outcomes(after),
                         [('crank', 'cancelled', 540.0)])
        self.assertEqual(sim.state['crank'], 0)
        self.assertEqual(after.commits, ())

    def test_a_refused_restore_leaves_the_signals_on_their_way(self):
        from machinome.simulation.clocked import ClockedSnapshot

        sim = Sim(unsupported.Bounded())
        sim.signal('crank', by=360.0, duration=2)
        sim.run(1)
        saved = sim.snapshot()
        impossible = ClockedSnapshot(saved.model,
                                     dict(saved.values, crank=0.0, value=3),
                                     saved.identity)
        with self.assertRaises(JointRangeError):
            sim.restore(impossible)
        ran = sim.run(1)
        self.assertEqual(self.outcomes(ran), [('crank', 'completed', 360.0)])
        self.assertEqual(sim.state['crank'], 360.0)


class CadenceRefusalTest(BaseNodeTest):
    """Task 6.9: a clocked model has no clock."""

    # `stops` is deliberately NOT here: the change
    # ``a-bound-stops-the-request`` LIFTS cycle 1's refusal of that name,
    # because a clocked model has no clock but it does have stops.
    # `trigger` is not here either, since `play-the-instruction`: an
    # instruction under a clocked root is ONE REQUEST, which is the one
    # verb of this list with a meaning here. `time` and `run` are not
    # here either: every machine banks its clock, `sim.time` reads it,
    # and `sim.run(seconds)` lets machine time pass. Nor are `at` and
    # `every`, which schedule at exact instants on every machine.
    REFUSED = ('tick', 'rate', 'commands', 'program', 'crossings')

    #: How each refused name is reached: a property is read, and a
    #: method is called with arguments it would otherwise accept.
    CALLS = {'rate': ('crank', 1.0)}

    def test_every_cadence_name_is_refused(self):
        sim = Sim(Counter())
        for name in self.REFUSED:
            with self.subTest(name=name):
                with self.assertRaises(TypeError) as caught:
                    found = getattr(sim, name)
                    if name in self.CALLS:
                        found(*self.CALLS[name])
                message = str(caught.exception)
                self.assertIn(name, message)
                self.assertIn('CLOCKED', message)

    def test_the_clocked_surface_is_admitted(self):
        sim = Sim(Counter())
        for name in ('snapshot', 'restore', 'reset', 'initial', 'state',
                     'commits', 'stops', 'time', 'signal', 'run', 'at',
                     'every'):
            with self.subTest(name=name):
                self.assertTrue(hasattr(sim, name))
        self.assertEqual(sim.time, 0.0)
        self.assertEqual(sim.run(0.0).commits, ())

    def test_trigger_is_not_refused_as_a_cadence(self):
        """`trigger` is refused as a removed word, naming the named
        signal to write -- never by the cadence refusal."""
        sim = Sim(Counter())
        with self.assertRaises(TypeError) as caught:
            sim.trigger('Home')
        message = str(caught.exception)
        self.assertIn('Home', message)
        self.assertIn("sim.signal('Home')", message)
        self.assertNotIn('CLOCKED', message)


class BoundTest(BaseNodeTest):
    """Task 6.11: a violated bound is still an impossible POSE.

    This test RECORDS the cycle-2 gap rather than hiding it: a request
    that would drive a mechanism through a stop is refused WHOLE, rather
    than being clipped where the machine stops and keeping what it
    committed on the way. Closure 1 (C3) is the "whole" part: the pose is
    the last step of a request, and a refused pose is a refused request.
    """

    def test_a_violated_range_raises_on_the_pose_the_request_ends_at(self):
        sim = Sim(unsupported.Bounded())
        sim.signal('crank', by=360.0 * 3)
        with self.assertRaises(JointRangeError):
            sim.run(1)

    def test_a_request_whose_final_pose_is_refused_commits_nothing(self):
        sim = Sim(unsupported.Bounded(), record=8)
        # Two strokes stand inside the stop: 2 * 36 = 72 of 90 degrees.
        moved(sim, 'crank', by=360.0 * 2)
        before = sim.state
        posed = sim.node.face.turn.value
        sim.signal('crank', by=360.0 * 2)
        with self.assertRaises(JointRangeError):
            sim.run(1)
        self.assertEqual(sim.state, before)
        self.assertEqual(sim.state['crank'], 720.0)
        self.assertEqual(sim.state['value'], 2)
        # The tree is still posed where it was, and the ring of
        # recorded events did not grow.
        self.assertEqual(sim.node.face.turn.value, posed)
        self.assertEqual(len(sim.commits), 2)

    def test_a_restore_whose_pose_is_refused_changes_nothing(self):
        from machinome.simulation.clocked import ClockedSnapshot

        sim = Sim(unsupported.Bounded())
        moved(sim, 'crank', by=360.0)
        before = sim.state
        posed = sim.node.face.turn.value
        saved = sim.snapshot()
        impossible = ClockedSnapshot(saved.model,
                                     {'crank': 0.0, 'value': 3, 'time': 0.0},
                                     saved.identity)
        with self.assertRaises(JointRangeError):
            sim.restore(impossible)
        self.assertEqual(sim.state, before)
        self.assertEqual(sim.node.face.turn.value, posed)


class UnitsTest(BaseNodeTest):
    """Task 6.13: native in, native out, one rounding."""

    def test_a_scaled_state_is_committed_unrescaled(self):
        sim = Sim(Scaled())
        moved(sim, 'crank', by=360.0)
        self.assertEqual(sim.state['value'], 4.0)
        # The pose reads the design value through the scale exactly
        # once: a second conversion would give 0.4.
        self.assertEqual(sim.node.face.turn.value, 40.0)

    def test_an_integer_state_rounds_once_at_the_commit(self):
        sim = Sim(Rounded())
        moved(sim, 'crank', by=360.0)
        self.assertEqual(sim.state['value'], 9)
        self.assertIsInstance(sim.state['value'], int)

    def test_a_float_state_keeps_what_the_law_returned(self):
        sim = Sim(Unrounded())
        moved(sim, 'crank', by=360.0)
        self.assertEqual(sim.state['value'], NEARLY_NINE)


class NonFiniteCommitTest(BaseNodeTest):
    """A commit value that is not a finite number refuses the request.

    Follow-up of 2026-09-17 to the change ``publish-the-clocked-machine``
    (ADR-128). The export requirement "A published commit says what it
    reads, writes and fires on" states that a CONSUMER computing a
    non-finite commit value refuses the request rather than banking it,
    because a document cannot express a raise. The framework is the
    other runtime of that same contract, and was banking one: the
    Curta's registers would then hold a value no pose, no bound and no
    later event can read.
    """

    def refusal(self, node, expected):
        sim = Sim(node)
        before = dict(sim.state)
        posed = sim.node.face.turn.value
        sim.signal('crank', by=360.0)
        with self.assertRaises(ClockedError) as caught:
            sim.run(1)
        message = str(caught.exception)
        # By NAME: the relation as written, the state, and the value.
        self.assertIn('commits', message)
        self.assertIn('value', message)
        self.assertIn(expected, message)
        # ADR-125's atomicity: bank, pose and record stand.
        self.assertEqual(sim.state, before)
        self.assertEqual(sim.node.face.turn.value, posed)
        self.assertEqual(sim.commits, ())

    def test_an_infinite_commit_refuses_the_request(self):
        self.refusal(unsupported.Infinite(), 'inf')

    def test_a_nan_commit_refuses_the_request(self):
        self.refusal(unsupported.NotANumber(), 'nan')

    def test_an_integer_state_is_judged_before_it_is_rounded(self):
        """`round(float('inf'))` raises `OverflowError`, which names
        neither the relation nor the state: the finiteness judgement
        runs first, so an integer state refuses exactly as a float one
        does."""
        self.refusal(unsupported.InfiniteCount(), 'inf')

    def test_a_finite_commit_is_untouched(self):
        sim = Sim(Unrounded())
        moved(sim, 'crank', by=360.0)
        self.assertEqual(sim.state['value'], NEARLY_NINE)


class TimeTest(BaseNodeTest):
    """Task 6.15: a clocked pose leaves `time` symbolic."""

    def test_the_banked_clock_is_not_bound_into_the_pose(self):
        """Every machine banks its clock, and a pose binds no node's
        time: a model reads none."""
        sim = Sim(Timed())
        self.assertEqual(sim.state['time'], 0.0)
        self.assertIsInstance(sim.node.face.turn.value, GraphValue)

    def test_the_pose_reads_the_symbolic_animation_variable(self):
        sim = Sim(Timed())
        before = sim.node.face.turn.value
        self.assertIsInstance(before, GraphValue)
        moved(sim, 'crank', by=360.0 * 3)
        after = sim.node.face.turn.value
        self.assertIsInstance(after, GraphValue)
        self.assertNotEqual(str(before), str(after))

    def test_the_posed_expression_matches_the_driver_twin(self):
        sim = Sim(Timed())
        moved(sim, 'crank', by=360.0 * 3)
        value = sim.state['value']

        twin = TimedTwin()
        twin.set_state(**{'crank': 0.0, 'value': value})
        self.assertEqual(str(sim.node.face.turn.value),
                         str(twin.face.turn.value))


class TriggerTest(BaseNodeTest):
    """An instruction is a named signal, sent over its declared duration
    in machine seconds.

    The originating project is
    `projects/Calculators/Curta-Type-I-3x`, whose `ClockedCurta`
    declares `'Turn crank': Instruction(by={'crank_rotation': 360},
    duration=2)`. `Calculator` carries that instruction on its own
    crank, and its ABSOLUTE twin over an integer driver.
    """

    def fixture(self):
        from .clocked_project.calculator import Calculator

        return Sim(Calculator())

    def same(self, found, want, where):
        """Field for field, and EXACTLY: two runs of one signal from one
        bank differ in no float."""
        self.assertEqual((found.origin, found.end), (want.origin, want.end),
                         where)
        self.assertEqual(found.commits, want.commits, where)
        self.assertEqual(found.stops, want.stops, where)
        self.assertEqual(found.signals, want.signals, where)

    def test_a_relative_instruction_is_the_move_it_states(self):
        """`by={'crank': 360.0}` over two seconds IS `signal('crank',
        by=360.0, duration=2.0)`, sent from the same bank."""
        pressed = self.fixture()
        moved_ = self.fixture()
        pressed.signal('Stroke')
        found = pressed.run(2)
        moved_.signal('crank', by=360.0, duration=2.0)
        want = moved_.run(2)
        self.same(found, want, 'Stroke')
        self.assertEqual(pressed.state, moved_.state)
        # And it really fired the stroke: one commit, the register at 1.
        self.assertEqual(len(found.commits), 1)
        self.assertEqual(pressed.state['w0.digit'], 1)

    def test_an_absolute_instruction_is_the_move_it_states(self):
        """The `targets=` branch, over an `int` driver."""
        pressed = self.fixture()
        moved_ = self.fixture()
        pressed.signal('Set four')
        found = pressed.run(0.5)
        moved_.signal('operand', to=4, duration=0.5)
        want = moved_.run(0.5)
        self.same(found, want, 'Set four')
        self.assertEqual(pressed.state, moved_.state)
        self.assertEqual(pressed.state['operand'], 4)

    def test_the_declared_duration_does_not_reach_the_machine(self):
        """The declared duration IS machine time: two roots differing
        ONLY in it carry the crank the same travel, the one over two
        seconds and the other at once, and stand alike when both have
        arrived."""
        from machinome.simulation import Driver, Instruction, State

        from .clocked_project.counter import advance, strokes
        from .clocked_project.parts import Dial

        def root(duration):
            class Timed(AssemblyNode):
                crank = Driver(default=0, unit=Label('deg'))
                units = State(default=0, range=(0, 9), dtype=int)
                tens = State(default=0, range=(0, 9), dtype=int)

                units_dial = Dial()
                tens_dial = Dial()

                instructions = {'Stroke': Instruction(by={'crank': 720.0},
                                                      duration=duration)}

                (crank & units & tens).commits((units, tens), at=strokes,
                                               law=advance)

                units.drives(units_dial.turn, ratio=36.0)
                tens.drives(tens_dial.turn, ratio=36.0)

            return Sim(Timed())

        slow, instant = root(2.0), root(0.0)
        slow.signal('Stroke')
        instant.signal('Stroke')
        halfway, at_once = slow.run(1), instant.run(1)
        self.assertEqual([commit.time for commit in halfway.commits], [1.0])
        self.assertEqual([commit.time for commit in at_once.commits],
                         [0.0, 0.0])
        self.assertEqual((slow.state['crank'], instant.state['crank']),
                         (360.0, 720.0))
        slow.run(1)
        instant.run(1)
        self.assertEqual(slow.state, instant.state)

    def test_an_unknown_instruction_is_refused_by_name(self):
        """The bank and the pose stand, and the refusal lists the
        declared inputs and instructions."""
        sim = self.fixture()
        before = dict(sim.state)
        posed = sim.node.crank_dial.turn.value
        with self.assertRaises(ValueError) as caught:
            sim.signal('nothing')
        message = str(caught.exception)
        self.assertIn('nothing', message)
        self.assertIn('Stroke', message)
        self.assertIn('Set four', message)
        self.assertEqual(sim.state, before)
        self.assertEqual(sim.node.crank_dial.turn.value, posed)

    def test_a_child_declared_instruction_keeps_its_qualified_name(self):
        """The resolution is the EXISTING one: an instruction declared
        on a child is `child.Name` and its class-local target resolves
        against the declaring node's own path."""
        from machinome.simulation import Driver, Instruction, State

        from .clocked_project.counter import advance, strokes
        from .clocked_project.parts import Dial

        class Wheel(AssemblyNode):
            crank = Driver(default=0, unit=Label('deg'))
            units = State(default=0, range=(0, 9), dtype=int)
            tens = State(default=0, range=(0, 9), dtype=int)

            units_dial = Dial()
            tens_dial = Dial()

            instructions = {'Stroke': Instruction(by={'crank': 360.0},
                                                  duration=1.0)}

            (crank & units & tens).commits((units, tens), at=strokes,
                                           law=advance)

            units.drives(units_dial.turn, ratio=36.0)
            tens.drives(tens_dial.turn, ratio=36.0)

        class Pair(AssemblyNode):
            left = Wheel()
            right = Wheel()

        sim = Sim(Pair())
        sim.signal('left.Stroke')
        ran = sim.run(1)
        self.assertEqual([one.input for one in ran.signals], ['left.crank'])
        self.assertEqual(sim.state['left.units'], 1)
        self.assertEqual(sim.state['right.units'], 0)
        self.assertEqual(sim.state['right.crank'], 0)


class PathEndsTest(BaseNodeTest):
    """What a run reports of a signal's two ends: where its input stood
    before and after, read from the bank in the input's own NATIVE units
    -- the units every commit's `signals` speak -- and the travel
    `admitted` in design units."""

    def test_a_request_from_a_non_zero_start_reports_both_ends(self):
        """Every commit's value lies between where the input stood
        before the run and where it stands after it."""
        from .clocked_project.calculator import Calculator

        sim = Sim(Calculator())
        moved(sim, 'crank', by=100.0)
        before = sim.state['crank']
        self.assertEqual(before, 100.0)
        ran = moved(sim, 'crank', by=740.0)
        after = sim.state['crank']
        self.assertEqual(after, 840.0)
        self.assertEqual(outcome(ran, 'crank').admitted, 740.0)
        self.assertTrue(ran.commits)
        for commit in ran.commits:
            self.assertGreaterEqual(commit.signals['crank'], before)
            self.assertLessEqual(commit.signals['crank'], after)

    def test_a_clipped_request_ends_at_the_stop_and_not_at_the_ask(self):
        """The lift is asked for 12 mm and halted at 9."""
        from .clocked_project.pawl import Stroke

        sim = Sim(Stroke())
        ran = moved(sim, 'lift', by=12.0)
        self.assertTrue(ran.stops)
        lift = outcome(ran, 'lift')
        self.assertEqual((lift.status, lift.admitted), ('blocked', 9.0))
        self.assertEqual(ran.stops[0].signals, {'lift': 9.0})
        self.assertEqual(sim.state['lift'], 9.0)

    def test_a_request_admitted_at_zero_travel_reports_one_value_twice(self):
        """Nothing moved, so the input stands where it stood."""
        from .clocked_project.calculator import Standing

        sim = Sim(Standing())
        before = sim.state['feed']
        ran = moved(sim, 'feed', by=-1.0)
        self.assertEqual(outcome(ran, 'feed').admitted, 0.0)
        self.assertTrue(ran.stops)
        self.assertEqual(ran.stops[0].signals, {'feed': before})
        self.assertEqual(sim.state['feed'], before)

    def test_an_absolute_request_over_an_int_driver_ends_native(self):
        """The input ends at the CONVERTED native value, not the design
        one the caller asked for."""
        from .clocked_project.calculator import Calculator

        sim = Sim(Calculator())
        self.assertEqual(sim.state['operand'], 1)
        ran = moved(sim, 'operand', to=4)
        self.assertEqual(outcome(ran, 'operand').admitted, 3)
        self.assertEqual(sim.state['operand'], 4)
        self.assertIsInstance(sim.state['operand'], int)

    def test_a_scaled_request_ends_in_native_units_while_admitted_is_design(
            self):
        """The documented asymmetry, PROVED: `admitted` speaks the units
        `by=` speaks and the bank speaks native ones."""
        from .clocked_project.pawl import ScaledStroke

        sim = Sim(ScaledStroke())
        ran = moved(sim, 'lift', by=3.0)
        self.assertEqual(outcome(ran, 'lift').admitted, 3.0)
        self.assertEqual(sim.state['lift'], 6.0)
