# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Instructions, signals and runs over a machine with no `State`.

A simulation is what turns declarations into the snapshots the node
layer binds. Two properties are worth more than the rest and are pinned
hardest here: an instant is a number of seconds, exact wherever it
falls, and a cadence's instants are computed as `k * period`, never
accumulated; and a scheduled action is a DEFERRED callable, because the
ADR's original sketch -- `sim.at(2.5).assertEqual(sim.state['x'], 0)`
-- evaluates its arguments at registration time and asserts on the
wrong instant (spike/FINDINGS.md seam 3).

The instruction cases are the other spike seam: a maker states a
target in millimetres and the microstep driver has to receive whole
microsteps, converted once through the driver's declared scale.

These tests run real assemblies but build no meshes -- what a run
produces is a snapshot, and the assertions here are about the
snapshot. Geometry is the scenario tests' subject.
"""

from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Instruction, Sim
from machinome.units.label import Label

from .base import BaseNodeTest
from .meta_project.machine import Machine
from .meta_project.parts import Cube


# GT2 belt on a 20-tooth pulley: 40mm/rev over 200 steps x 16 microsteps.
MM_PER_USTEP = 40.0 / (200 * 16)
#: The instant a cadence records at, as the stepped loop's tick was.
DT = 0.02


class Carriage(AssemblyNode):
    """A microstep-counting axis with a home instruction stated, as a
    maker would state it, in millimetres."""

    # DESIGN-unit travel (240mm) beside native state, as ADR-056 stage
    # 3c pins it; the instruction targets below read the same way.
    motor = Driver(default=8000, range=(0, 240.0), unit=Label('ustep'), dtype=int,
                   scale=MM_PER_USTEP)

    instructions = {
        'Home X': Instruction({'motor': 0.0}, duration=2.0),
        'Park X': Instruction({'motor': 50.0}, duration=2.0),
    }

    def __init__(self):
        self.cube = Cube()
        super().__init__()

    def render(self):
        self.cube.translate([self.motor * MM_PER_USTEP, 0, 0])
        return [self.cube]


def homing(sim):
    sim.at(0.0).signal('Home X')
    sim.run(3.0)
    return sim


def recorded(sim, seconds, period=DT):
    """`sim.state['motor']`-style snapshots at every multiple of
    `period` a run of `seconds` passes, oldest first."""
    seen = []
    sim.every(period, lambda: seen.append((sim.time, sim.state)))
    sim.run(seconds)
    return seen


class SimConstructionTest(BaseNodeTest):

    def test_a_step_is_refused_before_binding_the_node(self):
        for value in (0.02, 0, -0.1, float('nan'), True, '0.1', None):
            with self.subTest(dt=value):
                node = Carriage()

                with self.assertRaises(TypeError) as caught:
                    Sim(node, value)

                self.assertIn('Sim(model)', str(caught.exception))
                self.assertIn('sim.run(seconds)', str(caught.exception))
                self.assertEqual(node._states, {})

    def test_a_step_given_by_name_is_refused(self):
        with self.assertRaises(TypeError) as caught:
            Sim(Carriage(), dt=DT)

        self.assertIn('dt=0.02', str(caught.exception))

    def test_defaults_bind_before_the_first_render(self):
        node = Carriage()

        sim = Sim(node)

        self.assertEqual(sim.state, {'motor': 8000, 'time': 0.0})
        self.assertEqual(node.motor, 8000)
        self.assertEqual([op.serialized for op in node.cube.operations],
                         [['t', ['100.0', '0', '0']]])

    def test_two_simulations_of_one_class_stay_independent(self):
        first = Sim(Carriage())
        second = Sim(Carriage())

        first.at(0.0).signal('Home X')
        first.run(1.0)
        second.at(0.0).signal('Park X')
        second.run(1.0)

        self.assertEqual(first.state, {'motor': 4000, 'time': 1.0})
        self.assertEqual(second.state, {'motor': 6000, 'time': 1.0})
        self.assertEqual(Carriage.motor.default, 8000)

    def test_two_fresh_runs_compare_exactly_equal(self):
        def run():
            sim = Sim(Carriage())
            sim.at(0.0).signal('Home X')
            return recorded(sim, 3.0)

        first, second = run(), run()

        self.assertEqual(len(first), 150)
        self.assertEqual(first, second)

    def test_the_states_along_a_run_are_read_at_instants(self):
        seen = recorded(homing_sent(Sim(Carriage())), 3.0)

        self.assertEqual([instant for instant, _ in seen],
                         [k * DT for k in range(1, 151)])
        self.assertEqual(seen[0][1]['motor'], 7920)
        self.assertEqual(seen[99][1]['motor'], 0)


def homing_sent(sim):
    sim.signal('Home X')
    return sim


class InstantValidationTest(BaseNodeTest):

    def test_non_finite_time_arguments_are_rejected_by_name(self):
        sim = Sim(Carriage())
        calls = (
            ('instant', lambda value: sim.at(value)),
            ('period', lambda value: sim.every(value, lambda: None)),
            ('sim.run', lambda value: sim.run(value)),
        )
        for what, call in calls:
            for value in (float('inf'), float('-inf'), float('nan'),
                          True, '1.0'):
                with self.subTest(boundary=what, value=value):
                    with self.assertRaisesRegex(ValueError, what):
                        call(value)

    def test_any_instant_is_an_instant(self):
        sim = Sim(Carriage())
        at, every = [], []

        sim.at(0.05).run(lambda s: at.append(s.time))
        sim.every(0.07, lambda: every.append(sim.time))
        sim.run(0.3)

        self.assertEqual(at, [0.05])
        self.assertEqual(every, [k * 0.07 for k in range(1, 5)])

    def test_a_round_instant_is_reached_exactly(self):
        sim = Sim(Carriage())
        seen = []

        sim.at(0.3).run(lambda s: seen.append(s.time))
        sim.run(0.5)

        self.assertEqual(seen, [0.3])

    def test_an_instant_before_the_current_one_is_rejected(self):
        sim = Sim(Carriage())
        sim.run(10 * DT)
        pending = dict(sim._at)

        with self.assertRaisesRegex(ValueError, 'instant.*current'):
            sim.at(9 * DT)

        self.assertEqual(sim.time, 10 * DT)
        self.assertEqual(sim._at, pending)

    def test_the_current_instant_can_fire_in_a_zero_duration_run(self):
        sim = Sim(Carriage())
        sim.run(10 * DT)
        state = sim.state
        seen = []

        sim.at(10 * DT).run(lambda current: seen.append(current.time))
        sim.run(0)

        self.assertEqual(seen, [10 * DT])
        self.assertEqual(sim.time, 10 * DT)
        self.assertEqual(sim.state, state)


class DeferredActionTest(BaseNodeTest):

    def test_a_negative_run_is_rejected_without_firing_or_moving(self):
        sim = Sim(Carriage())
        seen = []
        sim.at(0).run(lambda current: seen.append(current.time))
        sim.every(DT, lambda: None)
        state = sim.state

        with self.assertRaisesRegex(ValueError, 'stands at 0.0'):
            sim.run(-DT)

        self.assertEqual(sim.time, 0)
        self.assertEqual(sim.state, state)
        self.assertEqual(seen, [])
        self.assertIn(0, sim._at)
        self.assertEqual(sim.cadence_costs[0].calls, 0)

    def test_a_deferred_action_runs_once_and_sees_the_signalled_state(self):
        sim = Sim(Carriage())
        seen = []

        sim.at(0.0).signal('Home X')
        sim.at(0.5).run(lambda s: seen.append((s.time, s.state['motor'])))
        sim.run(3.0)

        self.assertEqual(seen, [(0.5, 6000)])

    def test_an_action_sees_the_tree_posed_at_its_instant(self):
        sim = Sim(Carriage())
        seen = []

        sim.at(0.0).signal('Home X')
        sim.at(2.0).run(lambda s: seen.append(s.node.motor))
        sim.run(3.0)

        self.assertEqual(seen, [0])

    def test_a_signal_sent_at_an_instant_starts_there(self):
        sim = Sim(Carriage())
        seen = []

        sim.at(1.0).signal('Home X')
        sim.at(1.0 + DT).run(lambda s: seen.append(s.state['motor']))
        sim.run(1.0)
        held = sim.state['motor']
        sim.run(2.0)

        self.assertEqual(held, 8000)
        self.assertEqual(seen, [7920])
        self.assertEqual(sim.state['motor'], 0)

    def test_a_signal_returns_nothing(self):
        sim = Sim(Carriage())

        self.assertIsNone(sim.signal('Home X'))
        sim.run(2.0)
        self.assertEqual(sim.state['motor'], 0)

    def test_an_unknown_instruction_is_reported_by_name(self):
        sim = Sim(Carriage())

        with self.assertRaises(ValueError) as caught:
            sim.signal('Home Y')

        self.assertIn('Home Y', str(caught.exception))
        self.assertIn('Home X', str(caught.exception))


class CadenceTest(BaseNodeTest):

    def test_a_cadence_runs_at_its_own_instants(self):
        sim = Sim(Carriage())
        instants = []

        sim.every(0.1, lambda: instants.append(sim.time))
        sim.run(1.0)

        self.assertEqual(instants, [k * 0.1 for k in range(1, 11)])

    def test_a_cadence_action_receives_its_declared_arguments(self):
        sim = Sim(Carriage())
        seen = []

        sim.every(0.5, seen.append, 'checked')
        sim.run(1.0)

        self.assertEqual(seen, ['checked', 'checked'])

    def test_cost_is_accounted_per_slot(self):
        sim = Sim(Carriage())

        sim.every(0.1, lambda: None)
        sim.every(0.5, lambda: None)
        sim.run(1.0)

        costs = sim.cadence_costs
        self.assertEqual([cost.period_ticks for cost in costs], [0.1, 0.5])
        self.assertEqual([cost.calls for cost in costs], [10, 2])
        self.assertTrue(all(cost.seconds >= 0 for cost in costs))
        self.assertEqual(sim.assertion_stats[0], 12)

    def test_a_period_of_no_time_is_rejected(self):
        sim = Sim(Carriage())

        with self.assertRaises(ValueError) as caught:
            sim.every(0.0, lambda: None)

        self.assertIn('period', str(caught.exception))
        self.assertIn('0.0', str(caught.exception))

    def test_a_failing_cadence_assertion_stops_the_run(self):
        sim = Sim(Carriage())

        def check():
            raise AssertionError('interference')

        sim.every(0.1, check)

        with self.assertRaises(AssertionError):
            sim.run(1.0)

        self.assertEqual(sim.time, 0.1)


class InstructionTest(BaseNodeTest):

    def test_invalid_instruction_durations_are_rejected_by_name(self):
        for duration in (-1, float('inf'), float('-inf'), float('nan'),
                         True, '1.0'):
            with self.subTest(duration=duration):
                with self.assertRaisesRegex(ValueError, 'duration'):
                    Instruction({'motor': 0}, duration=duration)

    def test_a_zero_duration_instruction_on_a_positioned_input_is_refused(
            self):
        """A part's position reads the motor, and nothing moves in zero
        time: the instruction constructs, and is refused when it is
        signalled, nothing changed."""
        class InstantCarriage(Carriage):
            instructions = {
                'Jump': Instruction({'motor': 0.0}, duration=0),
            }

        node = InstantCarriage()
        sim = Sim(node)

        with self.assertRaisesRegex(ValueError, 'zero time'):
            sim.signal('Jump')

        self.assertEqual(sim.state['motor'], 8000)
        self.assertEqual(node.motor, 8000)
        self.assertEqual(sim.time, 0)

    def test_a_zero_duration_instruction_on_an_unpositioned_input_lands(
            self):
        """An input no part's position reads may change in no time: sent
        at an instant, it moves in the run that starts there, the clock
        standing still."""
        class ArmedCarriage(Carriage):
            armed = Driver(default=0)
            instructions = {
                'Arm': Instruction({'armed': 1}, duration=0),
            }

        sim = Sim(ArmedCarriage())
        sim.at(0).signal('Arm')

        sim.run(0)

        self.assertEqual(sim.state['armed'], 1)
        self.assertEqual(sim.state['motor'], 8000)
        self.assertEqual(sim.time, 0)

    def test_a_millimetre_target_reaches_an_integer_microstep_driver(self):
        sim = homing(Sim(Carriage()))

        self.assertEqual(sim.state['motor'], 0)
        self.assertEqual(sim.node.motor, 0)

    def test_a_signal_lands_on_the_converted_target(self):
        sim = Sim(Carriage())

        sim.at(0.0).signal('Park X')
        sim.run(2.0)

        self.assertEqual(sim.state['motor'], 4000)
        self.assertEqual(sim.node.motor, 4000)

    def test_an_instruction_targeting_an_undeclared_driver_is_reported(self):
        class Broken(Carriage):
            instructions = {'Bad': Instruction({'spindle': 1.0}, duration=1.0)}

        with self.assertRaises(Exception) as caught:
            Sim(Broken()).signal('Bad')

        self.assertIn('spindle', str(caught.exception))


class QualifiedSimTest(BaseNodeTest):
    """A machine whose drivers live only on duplicated children: the
    root declares nothing, so a root-class-only bank would be empty and
    the very first render would fail on an unbound driver."""

    def test_a_driverless_root_with_declaring_children_simulates(self):
        machine = Machine()

        sim = Sim(machine)

        self.assertEqual(sim.state, {'time': 0.0, 'x_axis.motor': 8000,
                                     'y_axis.motor': 8000})
        self.assertEqual(machine.x_axis.motor, 8000)

    def test_a_signal_addresses_each_instance_independently(self):
        machine = Machine()
        sim = Sim(machine)

        sim.signal('x_axis.motor', to=0.0, duration=10 * DT)
        sim.run(10 * DT)

        self.assertEqual(sim.state, {'time': 10 * DT, 'x_axis.motor': 0,
                                     'y_axis.motor': 8000})
        self.assertEqual(machine.x_axis.motor, 0)
        self.assertEqual(machine.y_axis.motor, 8000)

    def test_the_state_is_keyed_by_qualified_id(self):
        sim = Sim(Machine())

        seen = recorded(sim, 2 * DT)

        instant, states = seen[-1]
        self.assertEqual(instant, 2 * DT)
        self.assertEqual(sorted(states),
                         ['time', 'x_axis.motor', 'y_axis.motor'])


class QualifiedInstructionTest(BaseNodeTest):

    def test_a_childs_instruction_homes_only_that_child(self):
        machine = Machine()
        sim = Sim(machine)

        sim.at(0.0).signal('x_axis.Home')
        sim.run(2.0)

        self.assertEqual(sim.state['x_axis.motor'], 0)
        self.assertEqual(sim.state['y_axis.motor'], 8000)

    def test_an_unknown_signal_lists_the_known_qualified_names(self):
        sim = Sim(Machine())

        with self.assertRaises(ValueError) as caught:
            sim.signal('Home')

        message = str(caught.exception)
        self.assertIn('x_axis.Home', message)
        self.assertIn('y_axis.Home', message)

    def test_a_root_declared_instruction_keeps_its_bare_name(self):
        sim = Sim(Carriage())

        sim.at(0.0).signal('Home X')
        sim.run(2.0)

        self.assertEqual(sim.state['motor'], 0)


class SimulationClockTest(BaseNodeTest):
    """The clock of a simulation is in SECONDS, banked as `time`, and
    only a run moves it."""

    def test_a_run_moves_the_clock_by_its_seconds(self):
        sim = Sim(Carriage())

        sim.run(2.5)

        self.assertEqual(sim.time, 2.5)
        self.assertEqual(sim.state['time'], 2.5)

    def test_a_deferred_action_reads_the_simulation_clock(self):
        sim = Sim(Carriage())
        seen = []

        sim.at(2.5).run(lambda s: seen.append(s.time))
        sim.run(3.0)

        self.assertEqual(seen, [2.5])

    def test_a_cadence_instant_is_computed_not_accumulated(self):
        sim = Sim(Carriage())

        seen = recorded(sim, 1.0)

        self.assertEqual(seen[-1][0], 50 * DT)
        self.assertEqual(len(seen), 50)

    def test_construction_opens_the_clock_at_zero(self):
        sim = Sim(Carriage())

        self.assertEqual(sim.time, 0.0)


class MeshesWithoutPresentationTest(BaseNodeTest):
    """(`openscad-out`, 2.14) `Sim(meshes=True)` builds every rigid STL and
    composes no presentation: `assemble()` is not called."""

    def test_meshes_are_built_without_assembling(self):
        import os
        from unittest.mock import patch

        node = Carriage()

        def refuse(*arguments, **keywords):
            raise AssertionError('assemble() was called')

        with patch.object(Carriage, 'assemble', refuse):
            Sim(node, meshes=True)

        self.assertTrue(os.path.exists(node.cube.stl_file))


class SteppedWordsTest(BaseNodeTest):
    """The stepped loop's words are refused, each saying what to write,
    and the simulation is unchanged."""

    def test_each_stepped_word_says_what_to_write(self):
        sim = Sim(Carriage())
        state = sim.state
        cases = (
            ('sim.tick', lambda: sim.tick, 'sim.time'),
            ('sim.dt', lambda: sim.dt, 'sim.time'),
            ('sim.trajectory', lambda: sim.trajectory, 'sim.every'),
            ("sim.trigger('Home X')", lambda: sim.trigger('Home X'),
             "sim.signal('Home X')"),
            ("sim.at(0.5).trigger('Home X')",
             lambda: sim.at(0.5).trigger('Home X'),
             "sim.at(0.5).signal('Home X')"),
        )
        for written, call, write in cases:
            with self.subTest(written=written):
                with self.assertRaises(TypeError) as caught:
                    call()

                self.assertIn(written.split('(')[0], str(caught.exception))
                self.assertIn(write, str(caught.exception))
        self.assertEqual(sim.state, state)
        self.assertEqual(sim._at, {})
