# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""`machinome.math.when`: one choice between two values, only the chosen
one counting.

The originating project is the Pobeda car (`pobeda-car-1955`, in the
catalogue's `engines-reconstruction` repository), whose seat, gear
selector and hand-brake bounds choose by multiplying by a comparison and
whose lamps choose their colours with `color_when` (OpenSpec change
`choose-by-a-condition`).
"""
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import warnings
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from machinome.core.expressions import (bind_expressions, closed_expression,
                                        parse, render)
from machinome.expression_graph import (ExpressionNode, GraphValue,
                                        SymbolicTruthError, restore_scalar,
                                        symbol)
import machinome.math as m
from machinome.math import asin, sqrt
from machinome.parameters import DimensionError, Flag, Length, Scalar

ON = '#ff4b22'
OFF = '#682e2a'
TRAVEL = 20.0

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
FIXTURES = PACKAGE.parent / 'machinome-viewer/tests/fixtures/state-color'


class ConditionTest(TestCase):
    """A condition is true when it is not zero."""

    def test_a_plain_condition_returns_the_chosen_object_itself(self):
        a = symbol('a') * 2
        b = 3.0
        self.assertIs(m.when(True, a, b), a)
        self.assertIs(m.when(False, a, b), b)
        self.assertIs(m.when(1, a, b), a)
        self.assertIs(m.when(0, a, b), b)
        self.assertIs(m.when(-0.0, a, b), b)
        self.assertIs(m.when(0.25, a, b), a)

    def test_not_a_number_and_infinity_are_not_zero(self):
        for condition in (math.nan, math.inf, -math.inf):
            with self.subTest(condition=condition):
                self.assertEqual(m.when(condition, 1.0, 2.0), 1.0)

    def test_the_seat_line_chooses_its_stop(self):
        bound = lambda x, h: m.when(h >= 1, -TRAVEL, x)  # noqa: E731
        self.assertEqual(bound(7.0, 0.0), 7.0)
        self.assertEqual(bound(7.0, 1.0), -TRAVEL)
        published = bound(symbol('x'), symbol('h'))
        self.assertIsInstance(published, GraphValue)
        self.assertEqual(published.evaluate({'x': 7.0, 'h': 0.0}), 7.0)
        self.assertEqual(published.evaluate({'x': 7.0, 'h': 1.0}), -TRAVEL)

    def test_a_symbolic_condition_is_never_asked_its_truth(self):
        # `GraphValue.__bool__` raises; a result at all says it was not
        # asked.
        result = m.when(symbol('h') >= 1, -20.0, symbol('x'))
        self.assertEqual(str(result), '((h >= 1) ? -20.0 : x)')

    def test_a_condition_that_is_not_a_comparison_is_published_as_one(self):
        self.assertEqual(str(m.when(symbol('lever'), 10, 0)),
                         '((lever != 0) ? 10 : 0)')
        self.assertEqual(str(m.when(symbol('a') + 1, 10, 0)),
                         '(((a + 1) != 0) ? 10 : 0)')

    def test_a_declaration_is_not_a_condition(self):
        for condition in (Flag(False), Length(3.0)):
            with self.subTest(condition=type(condition).__name__), \
                    self.assertRaisesRegex(TypeError, 'declaration'):
                m.when(condition, 1.0, 2.0)

    def test_anything_else_is_refused_naming_it(self):
        for condition in (None, 'x', [1], (1,), complex(1)):
            with self.subTest(condition=condition), \
                    self.assertRaisesRegex(TypeError, 'condition'):
                m.when(condition, 1.0, 2.0)

    def test_the_parameters_are_positional_only(self):
        with self.assertRaises(TypeError):
            m.when(True, something=1.0, otherwise=2.0)
        with self.assertRaises(TypeError):
            m.when(condition=True, something=1.0, otherwise=2.0)


class KindTest(TestCase):
    """The two values are of one kind, whatever the condition chooses."""

    CONDITIONS = (True, False, 0.0, 1.0)

    def every_condition(self):
        return self.CONDITIONS + (symbol('c') > 0,)

    def test_scalars_mix_freely(self):
        x = symbol('x')
        self.assertEqual(m.when(True, 1, 2.5), 1)
        self.assertIs(m.when(False, 1, x), x)
        self.assertIsInstance(m.when(symbol('c') > 0, 1, x), GraphValue)
        self.assertIsInstance(m.when(symbol('c') > 0, x, x * 2), GraphValue)

    def test_a_bool_value_is_refused(self):
        for condition in self.every_condition():
            with self.subTest(condition=condition), \
                    self.assertRaisesRegex(TypeError, 'True'):
                m.when(condition, True, False)

    def test_two_kinds_are_refused_naming_both(self):
        for something, otherwise in ((1.0, '#ff0000'), ('#ff0000', 1.0),
                                     (None, 1.0), (1.0, None),
                                     ((1, 2), (3, 4)), ([1], [2]),
                                     (Length(1.0), symbol('x'))):
            for condition in self.every_condition():
                with self.subTest(values=(something, otherwise),
                                  condition=condition), \
                        self.assertRaises(TypeError) as caught:
                    m.when(condition, something, otherwise)
                self.assertNotIsInstance(caught.exception, DimensionError)

    def test_declarations_of_one_dimension_choose(self):
        long, short = Length(3.0), Length(1.0)
        self.assertIs(m.when(True, long, short), long)
        self.assertIs(m.when(0, long, short), short)
        dimensionless = Scalar(1.0)
        self.assertIs(m.when(True, dimensionless, 0.0), dimensionless)

    def test_a_dimension_mismatch_is_refused_whatever_the_condition(self):
        for condition in self.every_condition():
            with self.subTest(condition=condition):
                with self.assertRaises(DimensionError) as caught:
                    m.when(condition, Length(3.0), 0.0)
                self.assertIn('when', str(caught.exception))

    def test_an_unchecked_declaration_chooses_with_anything(self):
        scalar, length = Scalar(1.0), Length(3.0)
        self.assertIs(m.when(True, length, scalar), length)
        self.assertIs(m.when(False, length, scalar), scalar)

    def test_a_symbolic_condition_over_declarations_is_refused(self):
        with self.assertRaisesRegex(TypeError, 'declaration'):
            m.when(symbol('c') > 0, Length(3.0), Length(1.0))

    def test_two_colours_choose_a_colour(self):
        self.assertEqual(m.when(True, ON, OFF), ON)
        self.assertEqual(m.when(0, ON, OFF), OFF)

    def test_a_colour_that_is_not_six_digit_hex_is_refused(self):
        for bad in ('red', '#123', '123456', '#12345z'):
            for condition in self.every_condition():
                with self.subTest(bad=bad, condition=condition), \
                        self.assertRaisesRegex(ValueError, 'otherwise'):
                    m.when(condition, ON, bad)
                with self.subTest(bad=bad, condition=condition), \
                        self.assertRaisesRegex(ValueError, 'something'):
                    m.when(condition, bad, OFF)

    def test_a_colour_chosen_by_state_is_color_whens_choice(self):
        from machinome.color import _ColorChoice

        condition = symbol('live') > 0.5
        chosen = m.when(condition, ON, OFF)
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            from machinome.color import color_when
            old = color_when(condition, on=ON, off=OFF)
        self.assertIsInstance(chosen, _ColorChoice)
        self.assertIs(chosen.condition, old.condition)
        self.assertEqual((chosen.on, chosen.off), (old.on, old.off))

    def test_a_chosen_colour_cannot_be_chosen_again_by_state(self):
        choice = m.when(symbol('a') > 0, ON, OFF)
        self.assertIs(m.when(True, choice, OFF), choice)
        self.assertEqual(m.when(False, choice, OFF), OFF)
        with self.assertRaisesRegex(TypeError, 'colour'):
            m.when(symbol('b') > 0, choice, OFF)
        with self.assertRaisesRegex(TypeError, 'colour'):
            m.when(symbol('b') > 0, ON, choice)


class PublishedFormTest(TestCase):
    """`(C ? A : B)`, OpenSCAD's own conditional, read and written."""

    def round_trip(self, text):
        return render(parse(text))

    def test_render_and_parse_agree(self):
        for text in ('((h >= 1) ? -20.0 : x)',
                     '((a > 0) ? ((b > 0) ? 1 : 2) : 3)',
                     '((((a > 0) ? a : b) > 1) ? (2 * a) : 0)',
                     'max(((a > 0) ? a : 0), 1)',
                     '(1 + ((a < 0) ? (-a) : a))'):
            with self.subTest(text=text):
                self.assertEqual(self.round_trip(text), text)

    def test_the_conditional_is_the_lowest_and_right_associative(self):
        self.assertEqual(self.round_trip('a < b ? c + 1 : d'),
                         '((a < b) ? (c + 1) : d)')
        self.assertEqual(self.round_trip('a ? b : c ? d : e'),
                         '(a ? b : (c ? d : e))')
        self.assertEqual(self.round_trip('a ? b ? c : d : e'),
                         '(a ? (b ? c : d) : e)')

    def test_a_let_closure_reads_it(self):
        self.assertEqual(
            self.round_trip('let(_s0 = sqrt(x)) ((x > 0) ? _s0 : (_s0 + 1))'),
            '((x > 0) ? sqrt(x) : (sqrt(x) + 1))')

    def test_a_value_round_trips_through_its_text(self):
        x = symbol('x')
        shared = sqrt(x) * 2
        value = m.when(x > 0, shared + 1, shared - 1)
        text = str(value)
        self.assertTrue(text.startswith('let('), text)
        restored = restore_scalar(text)
        for point in (4.0, 9.0):
            self.assertEqual(restored.evaluate({'x': point}),
                             value.evaluate({'x': point}))

    def test_a_sides_subexpression_is_shared_through_bindings(self):
        x = symbol('x')
        shared = sqrt(x) * 2
        value = m.when(x > 0, shared + 1, shared - 1)
        rewritten, bindings, warned = bind_expressions([value], ['x'])
        self.assertEqual(warned, [])
        self.assertEqual([(entry['name'], entry['expression'])
                          for entry in bindings],
                         [('_b0', 'sqrt(x)'), ('_b1', '(_b0 * 2)')])
        self.assertEqual(rewritten, ['((x > 0) ? (_b1 + 1) : (_b1 - 1))'])

    def test_a_text_holding_the_conditional_is_no_longer_verbatim(self):
        rewritten, bindings, warned = bind_expressions(
            ['((t > 0.5) ? (t * 2) : 0)', '((t > 0.5) ? (t * 2) : 0)'], [])
        self.assertEqual(warned, [])


def published(text):
    """A published text with its bindings resolved, as Python reads it."""
    return restore_scalar(text)


class EvaluationTest(TestCase):
    """Only the chosen side counts, in Python's evaluation of a symbolic
    value."""

    def test_the_chosen_side_is_the_value(self):
        x = symbol('x')
        value = m.when(x > 0, sqrt(x), 0)
        self.assertEqual(value.evaluate({'x': 4.0}), 2.0)
        self.assertEqual(value.evaluate({'x': -4.0}), 0.0)

    def test_a_side_not_chosen_raises_nothing(self):
        x, y = symbol('x'), symbol('y')
        for value, point, expected in (
                (m.when(x != 0, 1 / x, 7), {'x': 0.0}, 7.0),
                (m.when(x <= 1, asin(x), 0), {'x': 2.0}, 0.0),
                (m.when(x > 0, y, 3), {'x': -1.0}, 3.0),
                (m.when(x > 0, sqrt(x), sqrt(-x)), {'x': -9.0}, 3.0)):
            with self.subTest(value=str(value), point=point):
                self.assertEqual(value.evaluate(point), expected)

    def test_a_shared_subexpression_of_a_side_not_chosen(self):
        x = symbol('x')
        shared = 1 / x
        value = m.when(x != 0, shared + shared * 2, 5)
        text = str(value)
        self.assertIn('let(', text)
        self.assertEqual(published(text).evaluate({'x': 0.0}), 5.0)
        rewritten, bindings, _ = bind_expressions([value], ['x'])
        definitions = ', '.join(f"{b['name']} = {b['expression']}"
                                for b in bindings)
        self.assertEqual(
            published(f'let({definitions}) {rewritten[0]}').evaluate(
                {'x': 0.0}), 5.0)

    def test_the_published_text_not_chosen_out_of_domain(self):
        for text, point, expected in (
                ('((x > 0) ? sqrt(x) : 0)', {'x': -4.0}, 0.0),
                ('((x != 0) ? (1 / x) : 2)', {'x': 0.0}, 2.0),
                ('((x <= 1) ? asin(x) : 0)', {'x': 2.0}, 0.0),
                ('let(_s0 = sqrt(x)) ((x > 0) ? _s0 : 1)', {'x': -1.0}, 1.0)):
            with self.subTest(text=text):
                self.assertEqual(published(text).evaluate(point), expected)

    def test_a_chosen_side_that_fails_raises_its_own_failure(self):
        x = symbol('x')
        with self.assertRaisesRegex(ValueError, 'math domain'):
            m.when(x > 0, sqrt(x - 10), 0).evaluate({'x': 4.0})
        with self.assertRaises(ZeroDivisionError):
            m.when(x > 0, 1 / (x - 4), 1 / x).evaluate({'x': 4.0})

    def test_a_failing_condition_raises(self):
        x = symbol('x')
        with self.assertRaises(ZeroDivisionError):
            m.when(1 / x > 0, 1, 2).evaluate({'x': 0.0})

    def test_a_graph_with_no_conditional_raises_as_before(self):
        x = symbol('x')
        with self.assertRaises(ZeroDivisionError):
            (1 / x + sqrt(x - 10)).evaluate({'x': 0.0})
        with self.assertRaisesRegex(ValueError, 'math domain'):
            (sqrt(x - 10) + 1 / x).evaluate({'x': 0.0})

    def test_float_of_a_closed_conditional(self):
        one = GraphValue(ExpressionNode('num', text='1'))
        self.assertEqual(float(m.when(one > 0, 2.5, 1.0)), 2.5)
        self.assertEqual(float(m.when(one - 1, 2.5, 1.0)), 1.0)


def shared_choice():
    from machinome.node.assembly import AssemblyNode
    from machinome.simulation import Driver

    from .running_project.parts import Arbor

    class SharedChoice(AssemblyNode):
        """Two parts placed by ONE conditional: it is published once, as
        a `bindings` entry, and both operations read the entry's name."""
        lever = Driver(default=0.0, range=(0.0, 1.0))
        left = Arbor()
        right = Arbor()

        def simulate(self):
            shift = m.when(self.lever > 0.5, 10, 0)
            self.left.translate([shift, 0, 0])
            self.right.translate([shift, 5, 0])
    SharedChoice.__module__ = __name__
    return SharedChoice


class BindingsVersionTest(TestCase):
    """A conditional published only in a `bindings` entry counts for the
    document's version."""

    def test_a_conditional_only_in_bindings_declares_version_15(self):
        from machinome.simulation.enumeration import bind_declared_defaults

        from .test_state_color import document

        node = shared_choice()()
        bind_declared_defaults(node)
        published = document(node)
        operations = [operation for child in published['root']['children']
                      for operation in child['operations']]
        self.assertTrue(operations)
        self.assertFalse(any('?' in json.dumps(operation)
                             for operation in operations), operations)
        entries = {entry['name']: entry['expression']
                   for entry in published['bindings']}
        conditional = [text for text in entries.values() if '?' in text]
        self.assertEqual(len(conditional), 1, entries)
        # Its condition is shared too, and is the comparison itself.
        condition = conditional[0][1:].split(' ? ')[0]
        self.assertEqual(conditional[0], f'({condition} ? 10 : 0)')
        self.assertEqual(entries[condition], '(lever > 0.5)')
        self.assertEqual(published['version'], 15)
        self.assertNotIn('program', published)
        self.assertNotIn('clocked', published)


class PlainNumbersTest(TestCase):
    """Called with plain numbers, Python computes both arguments first."""

    def test_a_side_that_cannot_be_computed_raises_before_when(self):
        x = -4
        with self.assertRaises(ValueError) as expected:
            sqrt(-4)
        with self.assertRaises(ValueError) as caught:
            m.when(x > 0, sqrt(x), 0)
        self.assertEqual(str(caught.exception), str(expected.exception))

    def test_the_domain_limited_functions_are_unchanged(self):
        with self.assertRaisesRegex(ValueError, 'math domain'):
            sqrt(-1)
        with self.assertRaises(ValueError):
            asin(2)


class SymbolicTruthTest(TestCase):

    def test_the_refusal_names_when(self):
        t = symbol('$t')
        with self.assertRaises(SymbolicTruthError) as caught:
            1 if t < 0.5 else 2
        self.assertIn('machinome.math.when(condition, something, otherwise)',
                      str(caught.exception))
        self.assertNotIsInstance(caught.exception, TypeError)


class ColorWhenTest(TestCase):
    """`color_when` is deprecated, warns at its caller's line and wraps
    `when`."""

    def test_it_warns_at_the_callers_line(self):
        from machinome.color import color_when

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            line = sys._getframe().f_lineno + 1
            result = color_when(True, on=ON, off=OFF)
        self.assertEqual(result, ON)
        deprecations = [w for w in caught if w.category is FutureWarning]
        self.assertEqual(len(deprecations), 1)
        self.assertEqual(deprecations[0].filename, __file__)
        self.assertEqual(deprecations[0].lineno, line)
        self.assertEqual(
            str(deprecations[0].message),
            'color_when is deprecated and will be removed; write '
            'when(condition, on, off) from machinome.math')

    def test_its_refusals_are_unchanged_after_warning(self):
        from machinome.color import color_when

        for arguments, error in (((math.nan,), ValueError),
                                 ((math.inf,), ValueError),
                                 (('x',), TypeError), ((None,), TypeError)):
            with self.subTest(arguments=arguments), \
                    warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always')
                with self.assertRaisesRegex(error, 'color_when condition'):
                    color_when(*arguments, on=ON, off=OFF)
            self.assertEqual([w.category for w in caught], [FutureWarning])
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            with self.assertRaisesRegex(ValueError, 'color_when on'):
                color_when(1, on='red', off=OFF)
        self.assertEqual([w.category for w in caught], [FutureWarning])

    def test_it_returns_what_when_returns(self):
        from machinome.color import color_when

        condition = symbol('live') > 0.5
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            old = color_when(condition, on=ON, off=OFF)
            self.assertEqual(color_when(0, on=ON, off=OFF), OFF)
        new = m.when(condition, ON, OFF)
        self.assertEqual((old.condition, old.on, old.off),
                         (new.condition, new.on, new.off))


class ImportCostTest(TestCase):
    """`machinome.math` imports neither the colour module nor SolidPython
    until a string is met."""

    def test_the_colour_kind_is_imported_on_a_string(self):
        program = (
            'import sys\n'
            'import machinome.math as m\n'
            'print(sorted(n for n in sys.modules if n == "machinome.color"'
            ' or n.split(".")[0] == "solid2"))\n'
            'm.when(True, 1.0, 2.0)\n'
            'print("machinome.color" in sys.modules)\n'
            'm.when(True, "#ffffff", "#000000")\n'
            'print("machinome.color" in sys.modules)\n')
        output = subprocess.run([sys.executable, '-c', program],
                                capture_output=True, text=True, check=True,
                                cwd=PACKAGE).stdout.split('\n')
        self.assertEqual(output[:3], ['[]', 'False', 'True'])


def neutral(document_bytes):
    """A manifest with its two machine-local fields neutralised: every
    `mtime`, the source file's modification time, and `source`, the
    checkout's revision and dirtiness."""
    document = json.loads(document_bytes)

    def scrub(value):
        if isinstance(value, dict):
            return {key: (0 if key == 'mtime' else scrub(item))
                    for key, item in value.items() if key != 'source'}
        if isinstance(value, list):
            return [scrub(item) for item in value]
        return value
    return json.dumps(scrub(document), indent=2)


NAMES = ('posed', 'powered', 'clocked', 'running', 'invalid-clocked',
         'relation-property', 'clocked-state', 'publication-safe',
         'publication-unsafe')


class ColorWhenIdentityTest(TestCase):
    """The nine standard colour exports keep their bytes: those committed
    before this change, `mtime` and `source` aside, which record the
    machine and the checkout rather than the model. Written with `when`,
    they publish the same."""

    @classmethod
    def setUpClass(cls):
        from machinome.core import builder

        cls.directory = PACKAGE / 'tests/_build_color_identity/suite'
        shutil.rmtree(cls.directory, ignore_errors=True)
        cls.directory.mkdir(parents=True)
        cls.environment = patch.dict(
            os.environ, SOLID_BUILD_DIR=str(cls.directory / '_solid_build'))
        cls.anchor = patch.object(builder, '_anchor', None)
        cls.environment.start()
        cls.anchor.start()

    @classmethod
    def tearDownClass(cls):
        cls.anchor.stop()
        cls.environment.stop()

    def classes(self):
        from .color_project.model import (
            ClockedStateColor, Clocked, InvalidClocked, Posed, Powered,
            PropertyPosed, PublicationChoice, Running)
        return dict(zip(NAMES, (
            Posed, Powered, Clocked, Running, InvalidClocked, PropertyPosed,
            ClockedStateColor, lambda: PublicationChoice(unsafe=False),
            lambda: PublicationChoice(unsafe=True))))

    def export(self, label):
        from machinome.core.export import export_node
        from machinome.simulation.enumeration import bind_declared_defaults

        found = {}
        for name, factory in self.classes().items():
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('default')
                node = factory()
                bind_declared_defaults(node)
                result = export_node(node, str(self.directory / label / name),
                                     widget=False)
            folder = self.directory / label / name
            found[name] = {
                'version': result['version'],
                'manifest': neutral((folder / 'manifest.json').read_bytes()),
                'models': {
                    str(path.relative_to(folder)):
                    hashlib.sha256(path.read_bytes()).hexdigest()
                    for path in sorted((folder / 'models').rglob('*.stl'))},
                'warnings': [(w.filename, w.lineno) for w in caught
                             if w.category is FutureWarning],
            }
        return found

    def test_the_exports_keep_their_bytes_and_warn_at_their_lines(self):
        receipt = json.loads((FIXTURES / 'receipt.json').read_text())
        model = HERE / 'color_project/model.py'
        calls = {number for number, line in enumerate(
            model.read_text().splitlines(), 1) if 'color_when(' in line
            and not line.lstrip().startswith(('from', 'import'))}
        exported = self.export('deprecated')
        for name in NAMES:
            with self.subTest(fixture=name):
                found = exported[name]
                self.assertEqual(found['version'], 14)
                committed = neutral(
                    (FIXTURES / name / 'manifest.json').read_bytes())
                self.assertEqual(found['manifest'], committed)
                self.assertEqual(found['models'],
                                 receipt['documents'][name]['models'])
                # Python's default filter shows a warning once per line
                # until a library mutates the filters, which resets that
                # memory; so every warning is checked to come from a line
                # that calls color_when, and not counted.
                self.assertTrue(found['warnings'])
                for filename, line in found['warnings']:
                    self.assertEqual(Path(filename).resolve(), model)
                    self.assertIn(line, calls)

    def test_the_same_classes_written_with_when_publish_the_same(self):
        from .color_project import model

        def with_when(condition, *, on, off):
            return m.when(condition, on, off)

        deprecated = self.export('deprecated-twin')
        with patch.object(model, 'color_when', with_when):
            written = self.export('when')
        for name in NAMES:
            with self.subTest(fixture=name):
                self.assertEqual(written[name]['manifest'],
                                 deprecated[name]['manifest'])
                self.assertEqual(written[name]['models'],
                                 deprecated[name]['models'])
                # `when` over two colour strings warns once at the line
                # that calls it (OpenSpec change
                # `make-a-part-of-a-material`): `with_when`'s, and no other.
                for filename, line in written[name]['warnings']:
                    self.assertEqual(Path(filename).resolve(),
                                     Path(__file__).resolve())
                    self.assertEqual(line,
                                     with_when.__code__.co_firstlineno + 1)
