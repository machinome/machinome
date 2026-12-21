# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Driver declarations, and the state a simulation keeps of them.

A driver is a declared input, and the spike (spike/FINDINGS.md seam 2)
showed what happens when the declaration holds its state: driver
instances live as class attributes, so every node of that class shares
one value and the loop has to reset() its way out. These tests pin the
split instead -- the declaration is frozen class metadata, the state is
kept per simulation and moved by signals -- and pin that a signal lands
exactly on its target, so two runs compare with `==`.

Nothing here builds a mesh: what a declaration, a state bank and a
signal produce is numbers, and an STL would only make the suite slower
without answering a single question asked below.
"""

from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Sim
from machinome.simulation.driver import declared_drivers
from machinome.units.label import Label

from .base import BaseNodeTest
from .meta_project.parts import Cube


# GT2 belt on a 20-tooth pulley: 40mm/rev over 200 steps x 16 microsteps.
MM_PER_USTEP = 40.0 / (200 * 16)


class Axis(AssemblyNode):
    """One discrete driver and one continuous one: the stepper counts
    whole microsteps and declares what a microstep is worth in design
    units, while the lift is millimetres all the way down."""

    # 240mm of travel, stated in DESIGN units beside a native default:
    # the two readings the `scale` relates.
    motor = Driver(default=8000, range=(0, 240.0), unit=Label('ustep'), dtype=int,
                   scale=MM_PER_USTEP)
    lift = Driver(default=2.5, unit=Label('mm'))

    def __init__(self):
        self.cube = Cube()
        super().__init__()

    def render(self):
        self.cube.translate([self.motor * MM_PER_USTEP, 0, self.lift])
        return [self.cube]


class LongAxis(Axis):
    """A subclass redeclaring an inherited driver: the base-first walk
    must let this one win without disturbing the base class."""

    motor = Driver(default=0, range=(0, 480.0), unit=Label('ustep'), dtype=int,
                   scale=MM_PER_USTEP)


class DriverDeclarationTest(BaseNodeTest):

    def test_declared_drivers_are_discoverable_without_instantiating(self):
        drivers = declared_drivers(Axis)

        self.assertEqual(sorted(drivers), ['lift', 'motor'])
        self.assertEqual(drivers['motor'].default, 8000)
        self.assertEqual(drivers['motor'].range, (0, 240.0))
        self.assertEqual(drivers['motor'].unit, 'ustep')
        self.assertIs(drivers['motor'].dtype, int)
        self.assertEqual(drivers['motor'].scale, MM_PER_USTEP)
        self.assertEqual(drivers['lift'].default, 2.5)
        self.assertIsNone(drivers['lift'].range)
        self.assertIsNone(drivers['lift'].dtype)
        self.assertIsNone(drivers['lift'].scale)

    def test_a_subclass_redeclaration_wins_and_leaves_the_base_alone(self):
        self.assertEqual(declared_drivers(LongAxis)['motor'].default, 0)
        self.assertEqual(declared_drivers(LongAxis)['motor'].range, (0, 480.0))
        self.assertEqual(declared_drivers(Axis)['motor'].default, 8000)

    def test_a_declaration_holds_no_mutable_state(self):
        declaration = declared_drivers(Axis)['motor']

        with self.assertRaises(Exception):
            declaration.default = 0

        self.assertFalse(hasattr(declaration, 'value'))
        self.assertFalse(hasattr(declaration, 'program'))

    def test_an_integer_driver_rejects_a_fractional_default(self):
        with self.assertRaises(TypeError):
            Driver(default=0.5, dtype=int)

    def test_a_design_unit_target_converts_through_the_declared_scale(self):
        motor = declared_drivers(Axis)['motor']

        self.assertEqual(motor.native(0.0), 0)
        self.assertEqual(motor.native(100.0), 8000)
        # Rounded once, to a whole microstep: 0.02mm is 1.6 microsteps
        # and no state between two microsteps exists on the machine.
        self.assertEqual(motor.native(0.02), 2)

    def test_a_driver_without_a_scale_takes_the_target_verbatim(self):
        self.assertEqual(declared_drivers(Axis)['lift'].native(1.25), 1.25)

    def test_a_scaled_drivers_range_reads_in_design_units(self):
        """ADR-056 stage 3c pins what `range` is expressed in: DESIGN
        units, the units a maker thinks in and an instruction target is
        stated in, whatever the state underneath is counted in. The
        motor below counts microsteps and travels 240mm; a presenter
        relates the two through `scale`, exactly as a target is
        converted, and the declaration states neither twice."""
        motor = declared_drivers(Axis)['motor']

        self.assertEqual(motor.range, (0, 240.0))
        # The same two ends as native state, through the declared scale
        # -- the conversion a slider performs, and the only one there is.
        self.assertEqual(motor.native(motor.range[0]), 0)
        self.assertEqual(motor.native(motor.range[1]), 19200)

    def test_an_unscaled_drivers_range_is_already_native(self):
        """`scale` is what makes design and native units differ; with
        none declared the two readings are the same numbers, which is
        why the rule costs an unscaled declaration nothing."""
        lift = Driver(default=2.5, range=(0, 40.0), unit=Label('mm'))

        self.assertEqual(lift.native(lift.range[1]), 40.0)

    def test_nothing_clamps_driver_state_to_the_declared_range(self):
        """A machine can be driven past its travel -- that is what a
        crash is. `range` is presentation metadata, so a state outside
        it survives every instant of the signal that put it there."""
        sim = Sim(Axis())
        target = declared_drivers(Axis)['motor'].native(-5.0)
        values = []

        sim.signal('motor', to=-5.0)
        sim.every(0.1, lambda: values.append(sim.state['motor']))
        sim.run(1)

        self.assertEqual(target, -400)
        self.assertEqual(sim.state['motor'], -400)
        self.assertTrue(min(values) < 0)


class DriverStateTest(BaseNodeTest):
    """The state of a driver is the simulation's, moved by signals."""

    def test_state_starts_at_the_declared_default(self):
        sim = Sim(Axis())

        self.assertEqual(sim.state['motor'], 8000)
        self.assertEqual(sim.state['lift'], 2.5)

    def test_two_state_banks_of_one_class_never_share_a_value(self):
        one = Sim(Axis())
        other = Sim(Axis())

        one.signal('motor', to=0.0)
        one.run(1)

        self.assertEqual(one.state['motor'], 0)
        self.assertEqual(other.state['motor'], 8000)
        self.assertEqual(declared_drivers(Axis)['motor'].default, 8000)

    def test_a_driver_with_no_signal_holds_its_state(self):
        sim = Sim(Axis())

        sim.signal('motor', to=0.0)
        sim.run(1)

        self.assertEqual(sim.state['lift'], 2.5)

    def test_a_completed_signal_is_done(self):
        sim = Sim(Axis())
        sim.signal('motor', to=0.0)

        sim.run(1)
        later = sim.run(1)

        self.assertEqual(sim.state['motor'], 0)
        self.assertEqual(later.signals, ())


class SignalTest(BaseNodeTest):
    """A signal carries a driver straight to its target over its
    duration and lands on it exactly."""

    def test_an_integer_driver_lands_exactly_on_its_target(self):
        sim = Sim(Axis())

        sim.signal('motor', to=0.0, duration=2)
        sim.run(2)

        self.assertEqual(sim.state['motor'], 0)

    def test_an_indivisible_target_still_lands_exactly(self):
        sim = Sim(Axis())

        sim.signal('motor', by=7 * MM_PER_USTEP, duration=3)
        sim.run(3)

        self.assertEqual(sim.state['motor'], 8007)

    def test_a_float_signal_passes_the_values_of_its_straight_path(self):
        sim = Sim(Axis())
        values = []

        sim.signal('lift', to=5.0, duration=5)
        sim.every(1, lambda: values.append(sim.state['lift']))
        sim.run(5)

        self.assertEqual(values, [3.0, 3.5, 4.0, 4.5, 5.0])

    def test_a_signal_holds_its_target_past_its_end(self):
        sim = Sim(Axis())

        sim.signal('motor', to=0.0, duration=2)
        sim.run(2.8)

        self.assertEqual(sim.state['motor'], 0)

    def test_a_zero_duration_signal_on_a_positioned_driver_is_refused(self):
        """A step of no time on an input a part's position reads is
        refused: nothing moves in zero time."""
        sim = Sim(Axis())

        with self.assertRaises(ValueError) as caught:
            sim.signal('motor', to=0.0, duration=0)

        self.assertIn("'motor'", str(caught.exception))
        self.assertIn('zero time', str(caught.exception))
        self.assertEqual(sim.state['motor'], 8000)

    def test_the_same_signal_produces_the_same_values_every_time(self):
        def values():
            sim = Sim(Axis())
            seen = []
            sim.signal('motor', to=0.0, duration=2)
            sim.every(0.02, lambda: seen.append(sim.state['motor']))
            sim.run(2)
            return seen

        self.assertEqual(values(), values())
