# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A unit is a label: `machinome.units.label.Label`.

OpenSpec change ``write-a-unit-as-a-label``, turn 1 of
`workflow/ongoing/units.md`. `unit=` on every declaration that takes one
is text printed beside a number and never used in a calculation. It now
has a type, `units.label.Label('digit')`, and a string is the same label
spelled the deprecated way: it keeps working, reads back as itself and
warns once, at its author's own line.

`Label` is reached through `label()` and `label_class()` rather than
imported at module scope, so each test here fails for its own reason
before the package exists instead of all of them failing on one import.
The string spellings in this module are written on purpose: each one is
inside a test that asserts its warning.
"""

import copy
import json
import os
import pickle
import sys
import warnings
from contextlib import contextmanager

from solid2 import cube, cylinder

from machinome.motion.joints import (Bound, Free, JointRangeError, Orbit,
                                     Prismatic, Revolute)
from machinome.motion.ports import (Port, RotationalPort, SignalPort,
                                    TranslationalPort, declared_ports)
from machinome.node.assembly import AssemblyNode
from machinome.node.frames import Frame
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver, Sim, State

from .base import BaseNodeTest
from .import_probe import probe
from .unit_label_roots import document, roots

HERE = os.path.abspath(__file__).replace('.pyc', '.py')

STRING_WARNING = (
    "{keyword}={text!r} is a string. Write "
    "{keyword}=units.label.Label({text!r}) to keep it as the label it is. "
    "A string will be refused in the next version.")

EMPTY_NO_UNIT = (
    "{keyword}='' is an empty string. Leave {keyword} out to show no unit. "
    "A string will be refused in the next version.")

EMPTY_DEFAULT = (
    "{keyword}='' is an empty string. Leave {keyword} out to show "
    "{default!r}, the default of a {kind}, or write "
    "{keyword}=units.label.Label('...'). A string will be refused in the "
    "next version.")


def label_class():
    from machinome.units.label import Label

    return Label


def label(text):
    return label_class()(text)


def here():
    """The line of the statement that calls this."""
    return sys._getframe(1).f_lineno


@contextmanager
def recorded(action='always'):
    """Every warning issued inside, under `action` for all of them."""
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter(action)
        yield seen


def unit_warnings(seen):
    """The unit-string warnings among `seen`."""
    return [one for one in seen
            if issubclass(one.category, FutureWarning)
            and ('is a string. Write' in str(one.message)
                 or 'is an empty string' in str(one.message))]


def where(seen):
    """`(file, line, text)` of each unit-string warning."""
    return [(os.path.abspath(one.filename), one.lineno, str(one.message))
            for one in unit_warnings(seen)]


class Wheel(Solid2Node):
    """A leaf with a class joint written with no unit."""

    turn = Revolute(axis=(0, 0, 1))

    def render(self):
        return cylinder(r=10, h=3)


class Lug(Solid2Node):
    """A part with one connector and nothing else, for a mate."""

    eye = Frame(at=(0, 0, 5), z=(0, 1, 0), x=(1, 0, 0))

    def render(self):
        return cube(2, center=True)


##############################################
# 2.1 The package and the label


class PackageTest(BaseNodeTest):

    def test_the_label_is_reached_through_the_package(self):
        from machinome import units
        from machinome.units.label import Label

        self.assertIs(units.label.Label, Label)
        self.assertEqual(units.label.Label('digit').text, 'digit')

    def test_the_package_loads_its_submodule(self):
        import machinome.units

        self.assertIn('machinome.units.label', sys.modules)
        self.assertEqual(machinome.units.label.__all__, ('Label',))

    def test_the_package_exports_no_name_of_its_own(self):
        import machinome
        import machinome.units

        with self.assertRaises(AttributeError):
            machinome.units.Label
        with self.assertRaises(ImportError):
            from machinome.units import Label  # noqa: F401
        self.assertEqual(list(machinome.units.__all__), [])
        self.assertFalse(hasattr(machinome, 'Label'))

    def test_the_label_module_imports_no_other_machinome_module(self):
        result = probe(
            'import sys\n'
            'import machinome\n'
            'before = set(sys.modules)\n'
            'import machinome.units.label\n'
            'print(sorted(name for name in set(sys.modules) - before\n'
            "             if name.split('.')[0] == 'machinome'))\n").check()
        self.assertEqual(result.stdout.strip(),
                         "['machinome.units', 'machinome.units.label']")

    def test_the_core_distribution_ships_the_package(self):
        from importlib.resources import files

        from setuptools import find_packages

        package = files('machinome.units')
        self.assertTrue(package.joinpath('__init__.py').is_file())
        self.assertTrue(package.joinpath('label.py').is_file())
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        found = find_packages(where=root,
                              include=['machinome', 'machinome.*'])
        self.assertIn('machinome.units', found)


class LabelTest(BaseNodeTest):

    def test_labels_compare_by_their_text(self):
        deg = label('deg')
        self.assertTrue(deg == label('deg'))
        self.assertTrue(deg == 'deg')
        self.assertTrue('deg' == deg)
        self.assertFalse(deg != label('deg'))
        self.assertFalse(deg != 'deg')
        self.assertFalse('deg' != deg)
        self.assertFalse(deg == label('degrees'))
        self.assertTrue(deg != label('degrees'))
        self.assertFalse(deg == 'degrees')
        self.assertTrue('degrees' != deg)
        self.assertFalse(deg == 3)
        self.assertFalse(deg == None)  # noqa: E711

    def test_a_label_hashes_as_its_text(self):
        self.assertEqual(hash(label('deg')), hash('deg'))
        self.assertEqual(len({'deg', label('deg')}), 1)
        self.assertEqual(len({label('deg'): 1, 'deg': 2}), 1)
        self.assertEqual({label('deg'): 1, 'deg': 2}['deg'], 2)

    def test_a_label_prints_its_text(self):
        unit = label('digit')
        self.assertEqual(f'{3} {unit}', '3 digit')
        self.assertEqual(str(unit), 'digit')
        self.assertEqual(f"{unit or 'units'}", 'digit')
        self.assertEqual(repr(unit), "Label('digit')")
        self.assertEqual(unit.text, 'digit')

    def test_a_label_prints_its_text_under_a_format_specification(self):
        """A readout pads its unit: `f'{unit:>5}'` reads as it does for
        the string (checkpoint review of `write-a-unit-as-a-label`)."""
        self.assertEqual(f"{label('deg'):>5}", '  deg')
        self.assertEqual(format(label('deg'), ''), 'deg')

    def test_a_label_cannot_be_changed(self):
        from dataclasses import FrozenInstanceError

        unit = label('deg')
        with self.assertRaises(FrozenInstanceError):
            unit.text = 'rad'
        self.assertEqual(unit.text, 'deg')

    def test_a_label_copies_and_pickles_as_itself(self):
        Label = label_class()
        unit = label('deg')
        for twin in (copy.copy(unit), copy.deepcopy(unit),
                     pickle.loads(pickle.dumps(unit))):
            self.assertIs(type(twin), Label)
            self.assertEqual(twin.text, 'deg')
            self.assertEqual(twin, unit)

    def test_an_empty_or_foreign_text_is_refused(self):
        Label = label_class()
        with self.assertRaises(TypeError) as empty:
            Label('')
        self.assertEqual(
            str(empty.exception),
            "Label text must be a non-empty string, not ''. To show no "
            "unit, leave unit out.")
        for value in (None, 3):
            with self.assertRaises(TypeError) as refused:
                Label(value)
            self.assertEqual(
                str(refused.exception),
                f'Label text must be a non-empty string, not {value!r}.')


##############################################
# 2.2 Every declaration takes a label


class DeclarationTest(BaseNodeTest):

    def test_a_driver_takes_a_label(self):
        digit = label('digit')
        with recorded() as seen:
            class Root(AssemblyNode):
                digit_ = Driver(default=0, range=(0, 9), unit=digit)
        self.assertIs(Root.digit_.unit, digit)
        self.assertEqual(Root.digit_.unit, 'digit')
        self.assertEqual(unit_warnings(seen), [])

    def test_each_declaration_kind_takes_a_label(self):
        deg, mm = label('deg'), label('mm')
        step, ratio = label('step'), label('ratio')
        with recorded() as seen:
            class Pinned(Solid2Node):
                spin = Revolute(axis=(0, 0, 1), unit=deg)

                def render(self):
                    return cube(2, center=True)

            class Root(AssemblyNode):
                count = State(default=0, unit=step)
                plain = Port(unit=ratio)
                angle = RotationalPort(unit=deg)
                height = TranslationalPort(unit=mm)
                level = SignalPort(unit=ratio)
                turn = Revolute(axis=(0, 0, 1), unit=deg)
                lift = Prismatic(axis=(0, 0, 1), unit=mm)
                swing = Orbit(axis=(0, 0, 1), carries=(5, 0, 0), unit=deg)
                pose = Free(angle_unit=deg, length_unit=mm)

            class Mated(AssemblyNode):
                pin = Frame(at=(0, 0, 10), z=(0, 0, 1))
                lug = Lug()
                site = Pinned(spin=Revolute(axis=(1, 0, 0), unit=deg))
                hinge = lug.eye.on(pin, Revolute(unit=deg))

            Mated()
        self.assertEqual(unit_warnings(seen), [])
        self.assertIs(Root.count.unit, step)
        for name, unit in (('plain', ratio), ('angle', deg), ('height', mm),
                           ('level', ratio), ('turn', deg), ('lift', mm),
                           ('swing', deg)):
            self.assertIs(vars(Root)[name].unit, unit, name)
        self.assertIs(Root.pose.angle_unit, deg)
        self.assertIs(Root.pose.length_unit, mm)
        ports = declared_ports(Root)
        for name, unit in (('turn', deg), ('lift', mm), ('swing', deg),
                           ('pose.roll', deg), ('pose.pitch', deg),
                           ('pose.yaw', deg), ('pose.x', mm), ('pose.y', mm),
                           ('pose.z', mm)):
            self.assertIs(ports[name].unit, unit, name)
        self.assertIs(declared_ports(Mated)['hinge'].unit, deg)
        self.assertIs(vars(Mated)['hinge'].freedom.unit, deg)
        self.assertIs(vars(Mated)['hinge'].joint.unit, deg)

    def test_the_defaults_read_back_as_strings_and_do_not_warn(self):
        with recorded() as seen:
            class Root(AssemblyNode):
                turn = Revolute(axis=(0, 0, 1))
                lift = Prismatic(axis=(1, 0, 0))
                swing = Orbit(axis=(0, 0, 1), carries=(5, 0, 0))
                pose = Free()
                drift = Free(angle_unit=None, length_unit=None)
                speed = Driver(default=0)
                count = State(default=0)
                plain = RotationalPort()
        self.assertEqual(unit_warnings(seen), [])
        for name, unit in (('turn', 'deg'), ('lift', 'mm'),
                           ('swing', 'deg')):
            self.assertEqual(vars(Root)[name].unit, unit)
            self.assertIs(type(vars(Root)[name].unit), str)
        for name in ('pose', 'drift'):
            joint = vars(Root)[name]
            self.assertEqual((joint.angle_unit, joint.length_unit),
                             ('deg', 'mm'), name)
            self.assertIs(type(joint.angle_unit), str)
            self.assertIs(type(joint.length_unit), str)
        self.assertIsNone(Root.speed.unit)
        self.assertIsNone(Root.count.unit)
        self.assertIsNone(vars(Root)['plain'].unit)

    def test_free_with_none_reads_back_its_defaults(self):
        """The one change of meaning: `None` stands for the default, as
        `Revolute(unit=None)` already does."""
        joint = Free(angle_unit=None, length_unit=None)
        self.assertEqual(joint.angle_unit, 'deg')
        self.assertEqual(joint.length_unit, 'mm')
        for name in ('roll', 'pitch', 'yaw'):
            self.assertEqual(joint.coordinates[name].unit, 'deg')
        for name in ('x', 'y', 'z'):
            self.assertEqual(joint.coordinates[name].unit, 'mm')

    def test_a_unit_of_another_type_is_refused(self):
        cases = (
            (lambda: Driver(default=0, unit=3), 'Driver', 'unit', 3),
            (lambda: State(default=0, unit=3.5), 'State', 'unit', 3.5),
            (lambda: Port(unit=('deg',)), 'Port', 'unit', ('deg',)),
            (lambda: RotationalPort(unit=1), 'RotationalPort', 'unit', 1),
            (lambda: TranslationalPort(unit=b'mm'), 'TranslationalPort',
             'unit', b'mm'),
            (lambda: SignalPort(unit=0), 'SignalPort', 'unit', 0),
            (lambda: Revolute(axis=(0, 0, 1), unit=b'deg'), 'Revolute',
             'unit', b'deg'),
            (lambda: Prismatic(axis=(0, 0, 1), unit=2), 'Prismatic', 'unit',
             2),
            (lambda: Orbit(axis=(0, 0, 1), unit=[]), 'Orbit', 'unit', []),
            (lambda: Free(angle_unit=1), 'Free', 'angle_unit', 1),
            (lambda: Free(length_unit=2), 'Free', 'length_unit', 2),
        )
        for make, kind, keyword, value in cases:
            with self.subTest(kind=kind, keyword=keyword):
                with self.assertRaises(TypeError) as refused:
                    make()
                self.assertEqual(
                    str(refused.exception),
                    f"{kind}: {keyword}={value!r} is not a label. Write "
                    f"{keyword}=units.label.Label('...') with the text to "
                    f"print, or leave {keyword} out.")


##############################################
# 2.3 A string warns at its author's line


class WarningTest(BaseNodeTest):

    def assertWarned(self, seen, expected):
        """`expected`: `(line, text)` pairs, each in this file."""
        self.assertEqual(sorted(where(seen)),
                         sorted((HERE, line, text) for line, text in expected))

    def test_a_driver_string_warns_at_its_line(self):
        with recorded() as seen:
            line = here() + 3

            class Root(AssemblyNode):
                digit = Driver(default=0, range=(0, 9), unit='digit')
        self.assertWarned(seen, [(line, STRING_WARNING.format(
            keyword='unit', text='digit'))])
        self.assertEqual(
            str(unit_warnings(seen)[0].message),
            "unit='digit' is a string. Write unit=units.label.Label('digit') "
            "to keep it as the label it is. A string will be refused in the "
            "next version.")
        self.assertIs(type(Root.digit.unit), str)
        self.assertEqual(Root.digit.unit, 'digit')

    def test_every_declaration_kind_warns_at_its_line_once(self):
        def text(keyword, value):
            return STRING_WARNING.format(keyword=keyword, text=value)

        with recorded() as seen:
            first = here() + 2

            class Pinned(Solid2Node):  # first + 0
                spin = Revolute(axis=(0, 0, 1), unit='deg')  # first + 1

                def render(self):
                    return cube(2, center=True)

            class Root(AssemblyNode):  # first + 6
                count = State(default=0, unit='step')  # first + 7
                plain = Port(unit='p')  # first + 8
                angle = RotationalPort(unit='deg')  # first + 9
                height = TranslationalPort(unit='mm')  # first + 10
                level = SignalPort(unit='ratio')  # first + 11
                turn = Revolute(axis=(0, 0, 1), unit='deg')  # first + 12
                lift = Prismatic(axis=(0, 0, 1), unit='mm')  # first + 13
                swing = Orbit(axis=(0, 0, 1), carries=(5, 0, 0), unit='deg')  # noqa: E501 first + 14
                pose = Free(angle_unit='deg', length_unit='mm')  # first + 15

            class Mated(AssemblyNode):  # first + 17
                pin = Frame(at=(0, 0, 10), z=(0, 0, 1))  # first + 18
                seat = Frame(at=(0, 10, 0))  # first + 19
                lug = Lug()  # first + 20
                rider = Lug()  # first + 21
                wheel = Wheel()  # first + 22
                site = Pinned(spin=Revolute(axis=(1, 0, 0), unit='deg'))  # noqa: E501 first + 23
                hinge = lug.eye.on(pin, Revolute(unit='deg'))  # first + 24
                slide = rider.eye.on(seat, Prismatic(axis=(0, 1, 0), unit='mm'))  # noqa: E501 first + 25
                total = hinge + wheel.turn  # first + 26

            Mated()
        self.assertWarned(seen, [
            (first + 1, text('unit', 'deg')),
            (first + 7, text('unit', 'step')),
            (first + 8, text('unit', 'p')),
            (first + 9, text('unit', 'deg')),
            (first + 10, text('unit', 'mm')),
            (first + 11, text('unit', 'ratio')),
            (first + 12, text('unit', 'deg')),
            (first + 13, text('unit', 'mm')),
            (first + 14, text('unit', 'deg')),
            (first + 15, text('angle_unit', 'deg')),
            (first + 15, text('length_unit', 'mm')),
            (first + 23, text('unit', 'deg')),
            (first + 24, text('unit', 'deg')),
            (first + 25, text('unit', 'mm')),
        ])
        # What the framework built from them carries the strings, silently.
        self.assertEqual(declared_ports(Mated)['hinge'].unit, 'deg')
        self.assertEqual(vars(Mated)['hinge'].joint.unit, 'deg')
        self.assertEqual(vars(Mated)['slide'].joint.unit, 'mm')
        self.assertEqual(declared_ports(Mated)['total'].unit, 'deg')

    def test_a_helper_function_is_named_at_its_own_line(self):
        def joint(unit):
            return Revolute(axis=(0, 0, 1), unit=unit)  # the helper's line

        line = here() - 2
        with recorded() as seen:
            class Root(AssemblyNode):
                turn = joint('deg')
        self.assertWarned(seen, [(line, STRING_WARNING.format(
            keyword='unit', text='deg'))])

    def test_a_subclass_is_named_where_it_is_constructed(self):
        class Hinge(Revolute):
            def __init__(self, unit=None):
                super().__init__(axis=(0, 0, 1), unit=unit)

        with recorded() as seen:
            line = here() + 3

            class Root(AssemblyNode):
                turn = Hinge(unit='deg')
        self.assertWarned(seen, [(line, STRING_WARNING.format(
            keyword='unit', text='deg'))])

    def test_a_line_run_twice_warns_once(self):
        def declare():
            return Driver(default=0, unit='deg')

        with recorded('default') as seen:
            declare()
            declare()
        self.assertEqual(len(unit_warnings(seen)), 1)

    def test_an_empty_string_keeps_working_and_says_to_leave_it_out(self):
        with recorded() as seen:
            first = here() + 2

            class Root(AssemblyNode):
                wave = Driver(default=0.0, range=(0.0, 1.0), unit='')
                level = SignalPort(unit='')
                count = State(default=0, unit='')
                turn = Revolute(axis=(0, 0, 1), unit='')
                pose = Free(angle_unit='')
                lift = Prismatic(axis=(1, 0, 0), unit='')
        self.assertWarned(seen, [
            (first + 1, EMPTY_NO_UNIT.format(keyword='unit')),
            (first + 2, EMPTY_NO_UNIT.format(keyword='unit')),
            (first + 3, EMPTY_NO_UNIT.format(keyword='unit')),
            (first + 4, EMPTY_DEFAULT.format(keyword='unit', default='deg',
                                             kind='Revolute')),
            (first + 5, EMPTY_DEFAULT.format(keyword='angle_unit',
                                             default='deg', kind='Free')),
            (first + 6, EMPTY_DEFAULT.format(keyword='unit', default='mm',
                                             kind='Prismatic')),
        ])
        self.assertEqual(
            str(unit_warnings(seen)[0].message),
            "unit='' is an empty string. Leave unit out to show no unit. A "
            "string will be refused in the next version.")
        self.assertEqual(
            EMPTY_DEFAULT.format(keyword='unit', default='deg',
                                 kind='Revolute'),
            "unit='' is an empty string. Leave unit out to show 'deg', the "
            "default of a Revolute, or write unit=units.label.Label('...'). "
            "A string will be refused in the next version.")
        from machinome.core.serializer import drivers_table

        self.assertEqual(Root.wave.unit, '')
        self.assertEqual(vars(Root)['level'].unit, '')
        self.assertEqual(vars(Root)['turn'].unit, '')
        self.assertEqual(drivers_table({'wave': Root.wave})['wave']['unit'],
                         '')

    def test_a_label_or_no_unit_does_not_warn(self):
        with recorded() as seen:
            class Root(AssemblyNode):
                digit = Driver(default=0, unit=label('digit'))
                speed = Driver(default=0)
                turn = Revolute(axis=(0, 0, 1))
                pose = Free()
        self.assertEqual(unit_warnings(seen), [])


##############################################
# 2.4 The three comparisons


class ComparisonTest(BaseNodeTest):

    def derived(self, first, second):
        """A derived coordinate over two joints of units `first` and
        `second`; a string among them warns, and that warning is
        `WarningTest`'s subject, not this one's."""
        with recorded():
            class Left(Solid2Node):
                turn = Revolute(axis=(0, 0, 1), unit=first)

                def render(self):
                    return cube(2, center=True)

            class Right(Solid2Node):
                turn = Revolute(axis=(0, 0, 1), unit=second)

                def render(self):
                    return cube(2, center=True)

            class Root(AssemblyNode):
                left = Left()
                right = Right()
                total = left.turn + right.turn
        return Root

    def refusal(self, first, second):
        with self.assertRaises(TypeError) as refused:
            self.derived(first, second)
        return str(refused.exception)

    def test_two_spellings_stay_refused_with_the_strings_text(self):
        expected = self.refusal('deg', 'degrees')
        self.assertIn("states the unit 'deg' and", expected)
        self.assertIn("states 'degrees', so the two cannot be terms of one "
                      "derived coordinate. Convert with a relation, whose "
                      "ratio is the conversion.", expected)
        self.assertEqual(self.refusal(label('deg'), 'degrees'), expected)
        self.assertEqual(self.refusal('deg', label('degrees')), expected)
        self.assertEqual(self.refusal(label('deg'), label('degrees')),
                         expected)

    def test_one_spelling_stays_accepted(self):
        for first, second in ((label('deg'), label('deg')),
                              ('deg', label('deg')),
                              (label('deg'), 'deg')):
            Root = self.derived(first, second)
            self.assertEqual(declared_ports(Root)['total'].unit, 'deg')

    def constraint(self, unit):
        from .constraint_project import Drive, limited_machine
        from .running_project.parts import Arbor

        with recorded():
            class ChangedDrive(Drive):
                disc = Arbor(turn=Revolute(axis=(0, 0, 1), unit=unit))
        base = limited_machine()

        class Changed(base):
            drive = ChangedDrive()
        return Changed

    def test_an_inherited_constraint_compares_labels_by_text(self):
        for unit in ('deg', label('deg')):
            self.constraint(unit)
        refusals = []
        for unit in ('rad', label('rad')):
            with self.assertRaises(TypeError) as refused:
                self.constraint(unit)
            refusals.append(str(refused.exception))
        self.assertEqual(refusals[0], refusals[1])
        self.assertIn('incompatible joint type or unit', refusals[0])

    def bound_read(self, unit):
        from .constraint_project import ShaftBank, nested_machine
        from .running_project.parts import Arbor

        with recorded():
            class ChangedBank(ShaftBank):
                ones = Arbor(turn=Revolute(axis=(0, 0, 1), unit=unit))
        base = nested_machine()

        class Changed(base):
            bank = ChangedBank()
        return Changed

    def test_a_bound_read_compares_labels_by_text(self):
        for unit in ('deg', label('deg')):
            self.bound_read(unit)
        refusals = []
        for unit in ('rad', label('rad')):
            with self.assertRaises(TypeError) as refused:
                self.bound_read(unit)
            refusals.append(str(refused.exception))
        self.assertEqual(refusals[0], refusals[1])
        self.assertIn('incompatible', refusals[0])


##############################################
# 2.5 Publication and readouts


def spelled(spell):
    """The three roots of `unit_label_roots`, written `spell(text)`."""
    with recorded():
        return roots(spell)


class PublicationTest(BaseNodeTest):

    def test_a_label_publishes_its_text(self):
        posed, running, clocked = spelled(label)
        drivers = document(posed())['drivers']
        self.assertEqual(drivers['digit']['unit'], 'digit')
        self.assertIs(type(drivers['digit']['unit']), str)
        published = document(running())
        coordinates = published['program']['coordinates']
        self.assertEqual(coordinates['arbor.turn']['unit'], 'deg')
        self.assertEqual(coordinates['carriage.travel']['unit'], 'mm')
        self.assertEqual(coordinates['eccentric.swing']['unit'], 'deg')
        self.assertEqual(coordinates['pin.swing']['unit'], 'deg')
        self.assertEqual(coordinates['floater.pose.z']['unit'], 'mm')
        for entry in coordinates.values():
            self.assertIn(type(entry.get('unit')), (str, type(None)))
        published = document(clocked())
        self.assertEqual(published['states']['count']['unit'], 'cycle')
        bounds = published['clocked']['bounds']
        self.assertTrue(bounds)
        for entry in bounds:
            self.assertEqual(entry['unit'], 'mm')
            self.assertIs(type(entry['unit']), str)

    def range_refusal(self, unit):
        with recorded():
            class Root(AssemblyNode):
                turn = Revolute(axis=(0, 0, 1), range=(0, 90), unit=unit)
        node = Root()
        with self.assertRaises(JointRangeError) as refused:
            node.turn = 120
        return str(refused.exception)

    def test_a_range_refusal_prints_the_label(self):
        expected = self.range_refusal('deg')
        self.assertIn('0 to 90 deg, and 120 is outside it', expected)
        self.assertEqual(self.range_refusal(label('deg')), expected)

    def stop_report(self, unit):
        from machinome.math import floor

        from .clocked_project.parts import Slide

        with recorded():
            class Shut(AssemblyNode):
                crank = Driver(default=0.0, unit=unit)
                shutting = State(default=0, dtype=int)

                shutter = Slide(travel=Prismatic(
                    axis=(1, 0, 0), unit=unit,
                    range=(0, Bound(lambda travel, shut: 3 - 3 * shut,
                                    reads=(shutting,)))))

                (crank & shutting).commits(
                    shutting,
                    at=lambda sources, targets:
                        lambda crank, shut: floor(crank / 200.0),
                    law=lambda sources, targets: lambda crank, shut: 1)

                crank.drives(shutter.travel,
                             law=lambda driver, driven:
                                 lambda crank: crank / 100.0)
        sim = Sim(Shut(), record=8)
        sim.signal('crank', by=400.0)
        with self.assertRaises(JointRangeError) as refused:
            sim.run(1)
        return str(refused.exception)

    def test_a_stop_report_prints_the_label(self):
        expected = self.stop_report('quanta')
        self.assertIn('high bound of 0.0 quanta', expected)
        self.assertEqual(self.stop_report(label('quanta')), expected)

    def test_a_running_programs_identity_is_the_same(self):
        from machinome.core.serializer import compiled_program

        identities = []
        for spell in (str, label):
            _posed, running, _clocked = spelled(spell)
            program, _initial = compiled_program(running())
            identities.append(program.identity)
        self.assertEqual(identities[0], identities[1])


##############################################
# 2.6 A string and its label are indistinguishable


class PreservationTest(BaseNodeTest):

    def test_a_string_model_and_a_label_model_publish_the_same_bytes(self):
        with recorded() as written:
            strings = roots(str)
        self.assertTrue(unit_warnings(written))
        with recorded() as labelled:
            labels = roots(label)
        self.assertEqual(unit_warnings(labelled), [])
        for string_root, label_root in zip(strings, labels):
            with self.subTest(root=string_root.__name__):
                with recorded() as seen:
                    first = json.dumps(document(string_root()), indent=2)
                    second = json.dumps(document(label_root()), indent=2)
                self.assertEqual(unit_warnings(seen), [])
                self.assertEqual(first, second)
