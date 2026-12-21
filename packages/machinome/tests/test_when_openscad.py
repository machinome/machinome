# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""OpenSCAD reads the published conditional and evaluates its chosen side
only.

The language machinome publishes is OpenSCAD's own, and the OpenSCAD
writer writes a symbolic value's text into the `.scad` file it renders, so
the conditional `(C ? A : B)` reaches OpenSCAD as it is published
(OpenSpec change `choose-by-a-condition`, design section 9). Each case
over the root's `phase` driver alone is echoed by OpenSCAD at a few
settings, the driver given to OpenSCAD as a variable of its name, and
compared with the value the framework computed for it. A qualified driver
id is not an OpenSCAD name, so a case reading one is left to the parity
fixture.

Skipped, and reported as skipped, where `openscad` is not installed.
"""
import math
import re
import shutil
import subprocess
from pathlib import Path
from unittest import TestCase, skipIf

from machinome.core.expressions import closed_expression
from machinome.core.serializer import serialize_node, symbolic_document
from machinome.expression_graph import free_names, symbol, symbolic
from machinome.simulation.enumeration import bind_declared_defaults

OPENSCAD = shutil.which('openscad')
BUILD = Path(__file__).resolve().parent / '_build_when_openscad'
INSTANTS = (0.1, 0.3, 0.5, 0.6, 0.9)


def scalars(node):
    found = {}

    def visit(data, path):
        for index, operation in enumerate(data['operations']):
            values = ([operation[1]] if operation[0] == 'r'
                      else list(operation[1]))
            for slot, value in enumerate(values):
                found[f'{path}#{index}.{slot}'] = value
        for child in data.get('children', ()):
            visit(child, f'{path}/{child["name"]}')

    visit(node, node['name'])
    return found


def time_cases(factory):
    """Every operation slot of `factory()`'s tree that holds a conditional
    over the `phase` driver alone: its published text and, per setting,
    the value the framework computed for it with plain numbers."""
    tree = factory()
    bind_declared_defaults(tree)
    with symbolic_document(tree):
        published = scalars(serialize_node(tree, lambda rigid: rigid.name,
                                           graph_values=True))
    cases = {}
    for key, value in published.items():
        node = symbolic(value)
        if node is None or free_names(node) != {'phase'}:
            continue
        text = closed_expression(node)
        if '?' not in text:
            continue
        cases[key] = {'text': text, 'expected': {}}
    for instant in INSTANTS:
        tree = factory()
        bind_declared_defaults(tree)
        tree.set_state(phase=instant)
        numeric = scalars(serialize_node(tree, lambda rigid: rigid.name))
        for key, case in cases.items():
            case['expected'][instant] = float(numeric[key])
    return cases


def echoed(lines, instant):
    """Run OpenSCAD on `lines` with `phase = instant` and return its
    echoes."""
    BUILD.mkdir(exist_ok=True)
    source = BUILD / f'cases-{instant}.scad'
    source.write_text('\n'.join(lines) + '\n')
    output = BUILD / f'cases-{instant}.echo'
    subprocess.run([OPENSCAD, '-o', str(output), '-D', f'phase={instant!r}',
                    str(source)], check=True, capture_output=True,
                   timeout=120)
    return output.read_text()


@skipIf(OPENSCAD is None, 'openscad is not installed')
class OpenScadTest(TestCase):

    def judged(self, cases, instant):
        """Each case echoed as whether OpenSCAD's value is the expected
        one, to the parity fixture's own bound, and the value itself."""
        lines = []
        for index, (key, case) in enumerate(sorted(cases.items())):
            expected = case['expected'][instant]
            lines.append(
                f'echo(case{index} = abs(({case["text"]}) - {expected!r}) '
                f'<= 1e-9 * max(1, abs({expected!r})), '
                f'value{index} = ({case["text"]}));')
        text = echoed(lines, instant)
        found = {}
        for index, key in enumerate(sorted(cases)):
            match = re.search(rf'case{index} = (\w+), value{index} = (\S+)',
                              text)
            self.assertIsNotNone(match, f'{key} at {instant}: {text}')
            found[key] = (match.group(1), match.group(2))
        return found

    def assert_agrees(self, cases):
        self.assertTrue(cases)
        for instant in INSTANTS:
            for key, (verdict, value) in self.judged(cases, instant).items():
                with self.subTest(case=key, instant=instant):
                    self.assertEqual(
                        verdict, 'true',
                        f'{cases[key]["text"]} at phase={instant}: OpenSCAD '
                        f'{value}, framework '
                        f'{cases[key]["expected"][instant]!r}')

    def test_the_parity_trees_time_cases(self):
        from .expression_project.conditional import ConditionalTree

        cases = time_cases(ConditionalTree)
        self.assertGreaterEqual(len(cases), 3)
        self.assert_agrees(cases)

    def test_the_lamps_marker(self):
        from .when_project.model import Lamp

        self.assert_agrees(time_cases(Lamp))

    def test_a_side_not_chosen_that_cannot_be_computed(self):
        import machinome.math as m

        t = symbol('phase')
        cases = {}
        for key, value, chosen in (
                ('root', m.when(t > 0.5, m.sqrt(t - 0.5), 0),
                 lambda at: math.sqrt(at - 0.5) if at > 0.5 else 0.0),
                ('division', m.when(t != 0.3, 1 / (t - 0.3), -1),
                 lambda at: 1 / (at - 0.3) if at != 0.3 else -1.0),
                ('arcsine', m.when(t < 0.5, m.asin(t * 2), 7),
                 lambda at: math.degrees(math.asin(at * 2)) if at < 0.5
                 else 7.0),
                ('shared', m.when(t > 0.5, m.sqrt(t - 0.5) * 2
                                  + m.sqrt(t - 0.5), 3),
                 lambda at: 3 * math.sqrt(at - 0.5) if at > 0.5 else 3.0)):
            cases[key] = {'text': str(value),
                          'expected': {at: chosen(at) for at in INSTANTS}}
        self.assertIn('let(', cases['shared']['text'])
        self.assert_agrees(cases)
