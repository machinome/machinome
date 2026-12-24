# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The document says where each part stands, by the name the model gives it.

A page knew its machine's inputs and states and drew every part, and could
ask where none of them stood: it wrote the part's law, or a motor's pace, a
second time. `places` gives each joint coordinate's place as an expression
over the bank, the one the part is drawn at.
"""

import json
import os
import tempfile

from solid2 import cube

from machinome.core.expressions import Interner, bind_expressions
from machinome.core.export import export_node
from machinome.motion.ports import get_coordinate
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Sim
from machinome.simulation.enumeration import bind_declared_defaults
from machinome.simulation.solving import qualified_coordinates

from .base import BaseNodeTest, published_document
from .machine_project import motors, placed, plays
from .machine_project.parts import Dial
from .test_machine_document import evaluated


def stood_at(document, bank):
    """Every place `document` publishes, in the bank `bank`."""
    values = dict(bank)
    for entry in document.get('bindings', ()):
        try:
            values[entry['name']] = evaluated(entry['expression'], values)
        except KeyError:
            # What only a bound reads, its own coordinate among them.
            continue
    return {part: place if isinstance(place, (int, float))
            else evaluated(place, values)
            for part, place in document['places'].items()}


class PlacesTest(BaseNodeTest):

    def compared(self, machine, *steps):
        """Run `steps` on `machine`, comparing after each what the document
        says with where the simulation holds the part."""
        document = published_document(machine())
        sim = Sim(machine())
        coordinates = qualified_coordinates(sim.node)
        moved = set()
        rest = None
        for words, seconds in steps:
            sim.signal(**words)
            sim.run(seconds)
            here = stood_at(document, sim.snapshot().values)
            rest = rest or here
            self.assertLessEqual(set(here), set(coordinates))
            for part, place in here.items():
                node, coordinate = coordinates[part]
                self.assertAlmostEqual(
                    place, get_coordinate(node, coordinate).value, places=9)
                if place != rest[part]:
                    moved.add(part)
        return moved

    def test_a_law_a_port_a_derived_coordinate_and_a_mate(self):
        crank = {'name': 'crank', 'to': 50, 'duration': 1}
        hand = dict(crank, name='hand')
        self.assertEqual(
            self.compared(placed.Through, (hand, 0.25), (hand, 0.5)),
            {'wheel.turn', 'pointer.turn'})
        self.assertEqual(
            self.compared(placed.Hinged, (crank, 0.25), (crank, 0.5)),
            {'arm.hinge'})
        self.assertEqual(
            self.compared(placed.CrankNoted, (crank, 0.25), (crank, 0.5)),
            {'slide.travel'})

    def test_a_motors_part_and_the_gear_after_it(self):
        self.assertEqual(self.compared(
            placed.GearTrain,
            ({'name': 'current', 'to': 1, 'duration': 0}, 1.5),
            ({'name': 'current', 'to': 0.5, 'duration': 2}, 1),
            ({'name': 'current', 'to': 0, 'duration': 0}, 3)),
            {'shaft.turn', 'gear.turn'})

    def test_the_follower_of_a_play(self):
        self.assertEqual(self.compared(
            placed.Backlash,
            ({'name': 'crank', 'to': 30, 'duration': 1}, 1),
            ({'name': 'crank', 'to': 10, 'duration': 1}, 1)),
            {'follower.travel'})

    def test_a_joint_no_relation_moves_stands_at_its_number(self):
        class Still(AssemblyNode):
            wheel = Dial()

            def simulate(self):
                self.wheel.turn = 12.5

        self.assertEqual(published_document(Still())['places'],
                         {'wheel.turn': 12.5})

    def test_a_model_with_no_joint_publishes_none(self):
        class Block(Solid2Node):
            def render(self):
                return cube(5)

        class Plain(AssemblyNode):
            block = Block()

        self.assertNotIn('places', published_document(Plain()))


class NothingElseTest(BaseNodeTest):
    """The table is added, and nothing the document said before changes."""

    def test_the_rest_is_what_it_was(self):
        from machinome.core import serializer

        for machine in (placed.Carriage, placed.GearTrain, placed.Through,
                        plays.BoundedTrain, motors.SwitchMotor):
            with self.subTest(machine.__name__):
                now = published_document(machine())
                places = serializer.part_places
                serializer.part_places = lambda node: {}
                try:
                    before = published_document(machine())
                finally:
                    serializer.part_places = places
                self.assertTrue(now.pop('places'))
                self.assertNotIn('places', before)
                kept = len(before.get('bindings', ()))
                self.assertEqual(now.get('bindings', [])[:kept],
                                 before.pop('bindings', []))
                now.pop('bindings', None)
                self.assertEqual(json.dumps(now), json.dumps(before))

    def test_the_order_of_the_keys(self):
        keys = list(published_document(placed.GearTrain()))
        self.assertEqual(keys[-3:], ['machine', 'places', 'root'])


class SharingTest(BaseNodeTest):
    """What only the later expressions share is named after the table the
    others made, and theirs is left as it was."""

    def test_a_name_of_the_table_is_used_and_none_is_changed(self):
        first = ['(2 * a) + b', '(2 * a) - b', '(3 * a) + 1']
        after = ['2 * a', '((3 * a) + 1) * 2', '((3 * a) + 1) * 5', 'a', 4.0]
        texts, table, _ = bind_expressions(first, ['a', 'b'])
        both, longer, _ = bind_expressions(first, ['a', 'b'], after)
        self.assertEqual(both[:len(first)], texts)
        self.assertEqual(longer[:len(table)], table)
        self.assertEqual([entry['name'] for entry in longer], ['_b0', '_b1'])
        self.assertEqual(both[len(first):],
                         ['_b0', '(_b1 * 2)', '(_b1 * 5)', 'a', 4.0])

    def test_a_long_chain_nothing_draws_stays_short(self):
        """Each of forty places reads the one before it twice: written
        out, the last would be a million million terms."""
        links = []
        interner = Interner()
        node = interner.leaf('name', 'a')
        for _ in range(40):
            node = interner.compound('binop', '+', (node, node))
            links.append(node)
        texts, table, _ = bind_expressions([], ['a'], links)
        self.assertLess(sum(map(len, map(str, texts))), 400)
        self.assertEqual(len(table), 39)


class ProducersTest(BaseNodeTest):

    def test_an_export_and_a_build_carry_them_and_a_capture_does_not(self):
        with tempfile.TemporaryDirectory(prefix='part-places-') as out:
            node = placed.GearTrain()
            bind_declared_defaults(node)
            export_node(node, out, widget=False)
            with open(os.path.join(out, 'manifest.json')) as handle:
                exported = json.load(handle)
        self.assertEqual(exported['places'],
                         published_document(placed.GearTrain())['places'])
        self.assertEqual(list(exported['places']), ['shaft.turn', 'gear.turn'])
