# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A page draws a part by the remainder the simulation places it by.

The simulation calls the model's own Python with numbers, and Python's `%`
takes the divisor's sign; the document's takes the dividend's. Published as
written, a part a crank turns back past zero was drawn elsewhere than the
simulation held it, and no test of the model could say so.
"""

from machinome.core.serializer import serialize_node
from machinome.motion.ports import get_coordinate
from machinome.simulation import Sim
from machinome.simulation.solving import qualified_coordinates

from .base import BaseNodeTest, published_document
from .machine_project.remainders import Remainders, Reversed
from .test_machine_document import evaluated


def valued(value, bank):
    """`value`, a published value of numbers, expressions, lists and
    mappings, with every expression evaluated over `bank`."""
    if isinstance(value, str) and not value.startswith('#'):
        try:
            return float(evaluated(value, bank))
        except (KeyError, ValueError):
            return value
    if isinstance(value, dict):
        return {key: valued(item, bank) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [valued(item, bank) for item in value]
    return float(value) if isinstance(value, (int, float)) else value


def drawn(entry, bank):
    """`{part: (operations, colour)}` of a serialized tree over `bank`."""
    found = {}

    def walk(node, path):
        color = node.get('color')
        if isinstance(color, dict) and 'when' in color:
            color = color['on' if evaluated(color['when'], bank) else 'off']
        found['.'.join(path)] = (valued(node['operations'], bank), color)
        for child in node.get('children', ()):
            walk(child, path + (child['name'],))

    walk(entry, ())
    return found


class DrawnRemainderTest(BaseNodeTest):

    CRANKS = (20.0, -20.0, -0.25, -31.5, -360.0, -407.3, 725.0)

    def test_every_part_is_drawn_where_the_simulation_places_it(self):
        document = published_document(Remainders())
        sim = Sim(Remainders())
        sim.signal('current', to=1.0, duration=0.5)
        for pitch, crank in zip((7.0, 7.0, -7.0, 11.0, 3.5, -4.0, -9.0),
                                self.CRANKS):
            with self.subTest(crank=crank, pitch=pitch):
                sim.signal('pitch', to=pitch, duration=0.5)
                sim.signal('crank', to=crank, duration=0.5)
                sim.run(1.0)
                bank = dict(sim.snapshot().values)
                for entry in document.get('bindings', ()):
                    bank[entry['name']] = evaluated(entry['expression'], bank)
                page = drawn(document['root'], bank)
                held = drawn(serialize_node(sim.node, lambda rigid:
                                            rigid.name), {})
                self.assertEqual(set(page), set(held))
                for part, (operations, color) in held.items():
                    self.assertClose(page[part][0], operations, part)
                    self.assertEqual(page[part][1], color, part)
                for part, place in document['places'].items():
                    node, name = qualified_coordinates(sim.node)[part]
                    self.assertClose(
                        valued(place, bank),
                        get_coordinate(node, name).value, part)

    def assertClose(self, found, expected, part):
        if isinstance(expected, (list, tuple)):
            self.assertEqual(len(found), len(expected), part)
            for one, other in zip(found, expected):
                self.assertClose(one, other, part)
        elif isinstance(expected, (int, float)):
            self.assertAlmostEqual(found, float(expected), places=9, msg=part)
        else:
            self.assertEqual(found, expected, part)

    def test_a_positive_divisor_is_written_short(self):
        document = published_document(Reversed())
        turn = document['places']['handle.turn']
        for entry in reversed(document.get('bindings', ())):
            turn = turn.replace(entry['name'], entry['expression'])
        self.assertEqual(turn.count('<'), 1)
        self.assertNotIn('!=', turn)

    def test_a_control_keeps_the_ratio_its_part_turns_by(self):
        entry = published_document(Reversed())['controls']['turn handle']
        self.assertEqual(entry['per_unit'], -1.0)
