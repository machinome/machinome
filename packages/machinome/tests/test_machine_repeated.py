# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A joint on a repeated child, a list-held child, or under a node whose
name is not an identifier, on the one engine.

The engine's table of joint coordinates names such a joint by the
part's path of linked names and the joint's, joined by dots, as a
message prints a node (`Column 9.earth_beads-3.travel`). Such a name is
a label: what the machine publishes reads only the bank. What a
developer addresses by name -- a driver or a state declared on such a
child, a bound's read of its coordinate, a motor's part whose memory is
kept under its name -- stays refused by name.
"""

from machinome.expression_graph import as_node, free_names
from machinome.motion.joints import JointRangeError
from machinome.node.qualified import DriverIdError
from machinome.simulation import MachineError, Sim

from .base import BaseNodeTest
from .machine_project.repeated import (DriverOnARepeat, MotorAcross,
                                       ReadAcross, Soroban, StateOnAList,
                                       TwinSoroban)


def travels(sim):
    """Every bead's travel, column by column, from the left."""
    node = sim.node
    if isinstance(node, Soroban):
        columns = list(node.bank.places) + [node.ninth]
        return [[bead.travel.value for bead in column.earth_beads]
                for column in columns]
    columns = list(node.bank.places) + [node.ninth]
    return [[getattr(column, f'bead_{index}').travel.value
             for index in range(4)] for column in columns]


def placements(sim):
    """Every bead's last placement, as the tree serializes it."""
    node = sim.node
    if isinstance(node, Soroban):
        beads = [bead for column in list(node.bank.places) + [node.ninth]
                 for bead in column.earth_beads]
    else:
        beads = [getattr(column, f'bead_{index}')
                 for column in list(node.bank.places) + [node.ninth]
                 for index in range(4)]
    return [bead.operations[-1].serialized for bead in beads]


def signalled(sim, **targets):
    for name, value in targets.items():
        sim.signal(name, to=value)
    return sim.run(1.0)


class BuiltTest(BaseNodeTest):

    def test_the_simulation_is_built(self):
        sim = Sim(Soroban())
        self.assertEqual(sim.state, {'earth_1': 0.0, 'earth_2': 0.0,
                                     'earth_9': 0.0, 'time': 0.0})
        self.assertEqual(
            sorted({bound.coordinate for bound in sim._machine.bounds}),
            [f'Column 9.earth_beads-{index}.travel' for index in range(4)])
        self.assertEqual(
            [coordinate for coordinate, _why in sim._machine.judged],
            [f'Columns.Column 1.earth_beads-{index}.travel'
             for index in range(4)])

    def test_a_run_places_every_part_where_the_twin_does(self):
        targets = {'earth_2': 2.5, 'earth_1': 0.5, 'earth_9': 0.5}
        sim, twin = Sim(Soroban()), Sim(TwinSoroban())
        happened = signalled(sim, **targets)
        expected = signalled(twin, **targets)
        self.assertEqual(travels(sim), travels(twin))
        self.assertEqual(travels(sim), [[0.0, 3.5, 7.0, 7.0],
                                        [0.0, 0.0, 0.0, 3.5],
                                        [0.0, 0.0, 0.0, 3.5]])
        self.assertEqual(placements(sim), placements(twin))
        self.assertEqual(sim.state, twin.state)
        self.assertEqual(
            [(entry.input, entry.status, entry.admitted)
             for entry in happened.signals],
            [(entry.input, entry.status, entry.admitted)
             for entry in expected.signals])

    def test_the_stop_halts_its_signal_and_is_named_by_its_path(self):
        sim, twin = Sim(Soroban()), Sim(TwinSoroban())
        happened = signalled(sim, earth_9=4.0, earth_2=1.0)
        expected = signalled(twin, earth_9=4.0, earth_2=1.0)
        self.assertEqual(
            [(stop.coordinate, stop.side, stop.bound, stop.time)
             for stop in happened.stops],
            [('Column 9.earth_beads-3.travel', 'high', 5.0,
              expected.stops[0].time)])
        self.assertEqual(expected.stops[0].coordinate, 'ninth.bead_3.travel')
        self.assertEqual({entry.input: entry.status
                          for entry in happened.signals},
                         {'earth_9': 'blocked', 'earth_2': 'completed'})
        self.assertEqual(sim.state, twin.state)
        self.assertEqual(sim.node.ninth.earth_beads[3].travel.value, 5.0)
        self.assertEqual(travels(sim), travels(twin))

    def test_a_range_the_engine_cannot_follow_is_judged_at_the_pose(self):
        sim = Sim(Soroban())
        sim.signal('earth_1', to=4.0)
        before = (sim.state, sim.snapshot())
        with self.assertRaises(JointRangeError) as caught:
            sim.run(1.0)
        self.assertEqual((sim.state, sim.snapshot()), before)
        message = str(caught.exception)
        self.assertIn("Columns.Column 1.earth_beads-0: joint 'travel'",
                      message)
        self.assertIn('7.0 is outside it, above its high bound', message)

    def test_what_it_publishes_reads_only_the_bank(self):
        sim = Sim(Soroban())
        machine = sim._machine
        block = machine.published()
        names = machine.published_names()
        self.assertEqual(len(block['bounds']), 8)
        for bound in block['bounds']:
            for slot in ('value', 'bound'):
                if isinstance(bound[slot], float):
                    continue
                with self.subTest(coordinate=bound['coordinate'], slot=slot):
                    self.assertLessEqual(
                        free_names(as_node(bound[slot])), names)
        self.assertEqual(block['commits'], [])


class StillRefusedTest(BaseNodeTest):
    """What a developer addresses by name stays refused by name."""

    def test_a_driver_on_a_repeated_child(self):
        with self.assertRaises(DriverIdError) as caught:
            Sim(DriverOnARepeat())
        message = str(caught.exception)
        self.assertIn("driver 'push'", message)
        self.assertIn("'rods-0'", message)

    def test_a_state_on_a_list_held_child(self):
        with self.assertRaises(DriverIdError) as caught:
            Sim(StateOnAList())
        message = str(caught.exception)
        self.assertIn("'count'", message)
        self.assertIn("'Tally 1'", message)

    def test_a_bound_reading_such_a_coordinate(self):
        with self.assertRaises(MachineError) as caught:
            Sim(ReadAcross())
        message = str(caught.exception)
        self.assertIn("'Gate 1.plate.lift'", message)
        self.assertIn('does not bank', message)

    def test_a_motor_moving_such_a_part(self):
        with self.assertRaises(MachineError) as caught:
            Sim(MotorAcross())
        message = str(caught.exception)
        self.assertIn('Gate 1.plate.lift', message)
        self.assertIn('no qualified id', message)
