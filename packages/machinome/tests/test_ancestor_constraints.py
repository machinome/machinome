# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""An installed obstacle does not reparent the joint it restrains."""

from machinome.motion.joints import Bound, JointRangeError, Revolute
from machinome.node.assembly import AssemblyNode
from machinome.parameters import Angle
from machinome.simulation import Driver, Sim, State
from machinome.simulation.solving import UnsupportedLaw
from machinome.units.label import Label
from .base import BaseNodeTest
from .constraint_project import (Drive, Flat, Machine, NativeDrive, SeveralScopes,
                                 TwoCopies, limited_machine,
                                 nested_machine)
from .running_project.parts import Arbor, Block, Floater, Wheel

def coordinate(sim, identifier):
    """Where the joint coordinate `identifier` stands, read from its
    part."""
    *path, name = identifier.split('.')
    node = sim.node
    for step in path:
        node = getattr(node, step)
    return getattr(node, name).value


def move(sim, input_id, **words):
    """`input_id` signalled, and run for its one second: what the run
    says of the signal."""
    return moved(sim, input_id, **words)[1]


def moved(sim, input_id, **words):
    """`input_id` signalled on a machine with a `State`, and run for its
    one second: the run, and what it says of the signal."""
    sim.signal(input_id, **words)
    ran = sim.run(1)
    found, = [one for one in ran.signals if one.input == input_id]
    return ran, found



class NestedStopTest(BaseNodeTest):
    def test_installed_own_bound_freezes_the_committed_coordinate(self):
        from machinome.math import floor
        class Ratchet(Machine):
            Machine.drive.disc.turn.constrain(
                range=(lambda own: 30*floor(own/30), None))
        sim = Sim(Ratchet())
        move(sim, 'crank', to=75)
        self.assertEqual(move(sim, 'crank', to=0).status, 'blocked')
        self.assertEqual(sim.state['crank'], 60)

    def test_repeated_read_across_contributions_is_a_single_dependency(self):
        base = nested_machine()
        class Twice(base):
            Machine.drive.disc.turn.constrain(range=(None, Bound(
                lambda own, phase: 100+phase, reads=(Machine.bank.ones.turn,))))
        sim = Sim(Twice())
        move(sim, 'crank', to=150)
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 104)
        move(sim, 'phase', to=20)
        self.assertEqual(move(sim, 'crank', to=150).status, 'blocked')
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 120)

    def test_existing_flat_positive_control(self):
        sim = Sim(Flat())
        command = move(sim, 'crank', to=150)
        self.assertEqual(command.status, 'blocked')
        self.assertEqual(coordinate(sim, 'disc.turn'), 124)

    def test_the_same_stop_on_existing_nested_joints(self):
        sim = Sim(nested_machine()())
        command = move(sim, 'crank', to=150)
        self.assertEqual(command.status, 'blocked')
        self.assertEqual(command.admitted, 124)
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 124)
        self.assertEqual(coordinate(sim, 'bank.ones.turn'), 4)
        self.assertEqual(set(sim.state), {'crank', 'phase', 'time'})
        self.assertEqual({bound.coordinate for bound in sim._clocked.bounds},
                         {'drive.disc.turn'})
        self.assertIs(type(sim.node.drive), Machine.drive.node_class)

    def test_moving_read_stops_before_invalidating_a_standing_target(self):
        sim = Sim(nested_machine()())
        move(sim, 'crank', to=124)
        command = move(sim, 'phase', to=-10)
        self.assertEqual(command.status, 'blocked')
        self.assertAlmostEqual(sim.state['phase'], 4)
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 124)

    def test_relief_has_no_backlog_and_replay_is_exact(self):
        sim = Sim(nested_machine()())
        move(sim, 'crank', to=150)
        saved = sim.snapshot()

        def resume():
            move(sim, 'phase', to=20)
            self.assertEqual(coordinate(sim, 'drive.disc.turn'), 124)
            self.assertEqual(move(sim, 'crank', to=150).status, 'blocked')
            self.assertEqual(coordinate(sim, 'drive.disc.turn'), 140)
        resume()
        expected = sim.snapshot()
        sim.restore(saved)
        resume()
        self.assertEqual(sim.snapshot(), expected)

    def test_reverse_is_free_and_does_not_move_the_stationary_support(self):
        node = nested_machine()()
        sim = Sim(node)
        before = tuple(node.drive.fixed.operations)
        move(sim, 'crank', to=150)
        self.assertEqual(move(sim, 'crank', to=100).status, 'completed')
        self.assertEqual(tuple(node.drive.fixed.operations), before)
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 100)

    def test_native_stop_is_never_relaxed(self):
        class Native(Machine):
            drive = NativeDrive()
            drive.disc.turn.constrain(range=(-10, 120))
        sim = Sim(Native())
        self.assertEqual(move(sim, 'crank', to=150).status, 'blocked')
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 90)
        self.assertEqual(move(sim, 'crank', to=-10).status, 'blocked')
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 0)

    def test_original_and_installed_reads_retain_their_scopes(self):
        sim = Sim(SeveralScopes())
        move(sim, 'crank', to=150)
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 100)
        move(sim, 'local', to=50)
        move(sim, 'crank', to=150)
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 124)

    def test_two_copies_and_multiple_ancestors_stay_independent(self):
        node = TwoCopies()
        sim = Sim(node)
        move(sim, 'left.request', to=40)
        move(sim, 'right.request', to=40)
        self.assertEqual(coordinate(sim, 'left.disc.turn'), 12)
        self.assertEqual(coordinate(sim, 'right.disc.turn'), 15)
        move(sim, 'right.phase', to=20)
        move(sim, 'right.request', to=40)
        self.assertEqual(coordinate(sim, 'right.disc.turn'), 30)
        self.assertEqual(coordinate(sim, 'left.disc.turn'), 12)
        self.assertIs(type(node.left.disc), type(node.right.disc))

    def test_inherited_constraints_are_additive(self):
        base = limited_machine(90)
        class Narrower(base):
            Machine.drive.disc.turn.constrain(range=(None, 70))
        sim = Sim(Narrower())
        move(sim, 'crank', to=100)
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 70)

    def test_parameter_bound_resolves_in_its_declaring_ancestor(self):
        class Adjustable(Machine):
            stop = Angle(30)
            Machine.drive.disc.turn.constrain(range=(0, stop))
        for limit in (30, 60):
            sim = Sim(Adjustable(stop=limit))
            move(sim, 'crank', to=100)
            self.assertEqual(coordinate(sim, 'drive.disc.turn'), limit)

    def test_reenumeration_does_not_duplicate_limits_or_placement(self):
        sim = Sim(nested_machine()())
        move(sim, 'crank', to=124)
        node = sim.node
        before = len(node.drive.disc.operations)
        for _ in range(3):
            node.render()
        self.assertEqual(len(node.drive.disc.operations), before)
        self.assertEqual(len(node.drive.disc._range_constraints['turn']), 1)
        sim.reset()
        self.assertEqual(coordinate(sim, 'drive.disc.turn'), 0)


class PosingTest(BaseNodeTest):
    def test_clocked_scoped_read_stops_its_own_request(self):
        base = limited_machine(200, clocked=True)
        class Clocked(base):
            Machine.drive.disc.turn.constrain(range=(None, Bound(
                lambda own, phase: 120+phase, reads=(Machine.bank.ones.turn,))))
        sim = Sim(Clocked())
        self.assertEqual(moved(sim, 'crank', to=150)[1].admitted, 124)
        self.assertEqual(moved(sim, 'phase', to=-10)[1].admitted, 0)
        self.assertEqual(sim.state['phase'], 4)
        moved(sim, 'phase', to=20)
        self.assertEqual(moved(sim, 'crank', to=150)[1].admitted, 16)
        self.assertEqual(sim.state['crank'], 140)

    def test_clocked_curved_level_remains_unsupported(self):
        from machinome.math import sin
        from machinome.simulation.clocked import ClockedError
        base = limited_machine(200, clocked=True)
        class Curved(base):
            Machine.drive.disc.turn.constrain(range=(None, Bound(
                lambda own, phase: 120+sin(phase), reads=(Machine.bank.ones.turn,))))
        with self.assertRaisesRegex(ClockedError, 'CURVES'):
            Sim(Curved())

    def test_a_bound_curving_in_its_read_is_refused_at_construction(self):
        """The one engine solves a bound's level and never searches it,
        so a bound that curves in what it reads is refused by name before
        any run, where a searching engine refused the request that met
        it."""
        from machinome.simulation.clocked import ClockedError

        class InvalidEndpoint(Machine):
            Machine.drive.disc.turn.constrain(range=(None, Bound(
                lambda own, phase: 100+1/(phase-5), reads=(Machine.bank.ones.turn,))))
        with self.assertRaisesRegex(ClockedError, 'CURVES'):
            Sim(InvalidEndpoint(), record=4)

    def test_added_numeric_limit_refuses_an_untimed_pose(self):
        node = limited_machine(90)()
        node.set_state(crank=90, phase=4)
        with self.assertRaisesRegex(JointRangeError, 'drive.disc.turn.*90'):
            node.set_state(crank=100, phase=4)

    def test_scoped_reads_are_judged_after_sibling_relations(self):
        class Posed(Machine):
            Machine.drive.disc.turn.constrain(range=(None, Bound(
                lambda own, phase: 120+phase, reads=(Machine.bank.ones.turn,))))
        node = Posed()
        node.set_state(crank=124, phase=4)
        with self.assertRaisesRegex(JointRangeError, 'bank.ones.turn.*4'):
            node.set_state(crank=130, phase=4)
        node.set_state(crank=130, phase=20)

    def test_unknown_read_does_not_disable_a_known_installed_limit(self):
        class Unknown(AssemblyNode):
            crank = Driver(default=0)
            drive = Drive()
            other = Arbor()
            crank.drives(drive.disc.turn)
            drive.disc.turn.constrain(range=(0, 90))
            drive.disc.turn.constrain(range=(None, Bound(
                lambda own, phase: 120+phase, reads=(other.turn,))))
        with self.assertRaisesRegex(JointRangeError, '90'):
            Unknown().set_state(crank=100)

    def test_clocked_request_stops_and_restores(self):
        sim = Sim(limited_machine(90, clocked=True)())
        saved = sim.snapshot()
        result, crank = moved(sim, 'crank', to=150)
        self.assertEqual(crank.admitted, 90)
        self.assertTrue(result.stops)
        expected = sim.state
        sim.restore(saved)
        moved(sim, 'crank', to=150)
        self.assertEqual(sim.state, expected)


class RefusalTest(BaseNodeTest):
    def test_omitted_target_is_not_an_inert_constraint(self):
        base = limited_machine(90)
        class Omitted(base):
            def render(self):
                self.drive.omit()
        with self.assertRaisesRegex(Exception, '(descendant|reach|omit|linked|tree)'):
            Omitted().set_state(crank=0, phase=4)

    def test_incompatible_inherited_unit(self):
        class ChangedDrive(Drive):
            disc = Arbor(turn=Revolute(axis=(0, 0, 1), unit=Label('rad')))
        base = limited_machine()
        with self.assertRaisesRegex(TypeError, 'incompatible joint type or unit'):
            class Bad(base):
                drive = ChangedDrive()

    def test_statement_outside_class_body(self):
        with self.assertRaisesRegex(TypeError, 'class body'):
            Machine.drive.disc.turn.constrain(range=(0, 90))

    def test_plain_port_target(self):
        with self.assertRaisesRegex(TypeError, 'scalar descendant joint'):
            class Bad(AssemblyNode):
                wheel = Wheel()
                wheel.turn.constrain(range=(0, 90))

    def test_repeated_target(self):
        with self.assertRaisesRegex(TypeError, 'broadcast'):
            class Bad(AssemblyNode):
                wheels = Arbor().repeat(2)
                wheels.turn.constrain(range=(0, 90))

    def test_free_component_target(self):
        with self.assertRaisesRegex(TypeError, 'scalar descendant joint'):
            class Bad(AssemblyNode):
                body = Floater()
                body.pose.roll.constrain(range=(0, 90))

    def test_self_read_and_duplicate_read(self):
        with self.assertRaisesRegex(TypeError, 'OWN'):
            class SelfRead(Machine):
                Machine.drive.disc.turn.constrain(range=(None, Bound(
                    lambda own, again: again, reads=(Machine.drive.disc.turn,))))
        with self.assertRaisesRegex(TypeError, 'twice'):
            class Duplicate(Machine):
                Machine.drive.disc.turn.constrain(range=(None, Bound(
                    lambda own, a, b: a+b,
                    reads=(Machine.bank.ones.turn, Machine.bank.ones.turn))))

    def test_foreign_scope(self):
        with self.assertRaisesRegex(TypeError, 'not a child'):
            class Bad(AssemblyNode):
                Machine.drive.disc.turn.constrain(range=(0, 90))

    def test_malformed_or_empty_range(self):
        for span in (None, (None, None), (1,), '12', lambda node: (0, 1)):
            with self.subTest(span=span), self.assertRaisesRegex(TypeError, 'pair'):
                class Bad(Machine):
                    Machine.drive.disc.turn.constrain(range=span)

    def test_incompatible_inherited_target(self):
        base = limited_machine()
        class Missing(AssemblyNode):
            disc = Wheel()
        with self.assertRaisesRegex(TypeError, 'scalar descendant joint'):
            class Bad(base):
                drive = Missing()

    def test_unused_read_cannot_hide_behind_a_tighter_stop(self):
        class Bad(Machine):
            Machine.drive.disc.turn.constrain(range=(0, 10))
            Machine.drive.disc.turn.constrain(range=(None, Bound(
                lambda own, phase: own+200, reads=(Machine.bank.ones.turn,))))
        with self.assertRaisesRegex(UnsupportedLaw, 'never reads'):
            Sim(Bad())

    def test_numeric_intersection_cannot_be_empty(self):
        with self.assertRaisesRegex(JointRangeError, 'empty'):
            class Bad(Machine):
                Machine.drive.disc.turn.constrain(range=(0, 10))
                Machine.drive.disc.turn.constrain(range=(20, 30))
            Bad()

    def test_new_limit_changes_identity_and_restore_is_atomic(self):
        first = Sim(limited_machine(90)())
        second = Sim(limited_machine(80)())
        saved = second.snapshot()
        with self.assertRaises(Exception):
            second.restore(first.snapshot())
        self.assertEqual(second.snapshot(), saved)

    def test_plain_port_read_is_not_silently_banked(self):
        class Bad(Machine):
            wheel = Wheel()
            Machine.phase.drives(wheel.turn)
            Machine.drive.disc.turn.constrain(range=(None, Bound(
                lambda own, phase: 120+phase, reads=(wheel.turn,))))
        with self.assertRaisesRegex(UnsupportedLaw, 'does not bank'):
            Sim(Bad())


class PublicationTest(BaseNodeTest):
    def test_an_equivalent_native_span_publishes_the_same_machine(self):
        class Native(Machine):
            drive = NativeDrive()
        added_class = limited_machine(90)
        # Compare two declarations of the same named model. Root class
        # identity is deliberately part of a machine's identity.
        Native.__module__ = added_class.__module__
        Native.__qualname__ = added_class.__qualname__
        native = Sim(Native())._clocked
        added = Sim(added_class())._clocked
        self.assertEqual(native.described(), added.described())
        self.assertEqual(native.identity, added.identity)
