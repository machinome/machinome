# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A part folded from sheet stock (OpenSpec change `bend-a-sheet`,
capability `bent-sheet-parts`).

build123d first released its sheet-metal operations in 0.14.0, which runs
on OCP 8.0; Machinome declares build123d 0.10 on OCP 7.8. So the tests
fall in three groups: those that hold on every kernel, the refusal, which
runs where the operations are absent (the declared kernel, and CI), and the
folding, which runs where they are present and is skipped elsewhere with a
reason naming the versions. Nothing in CI folds a sheet.

The folded parts are the manual's examples, `docs/howto/bent_sheet/`, and
the test-only shapes of `tests/bent_sheet_project/`; both import the
sheet-metal operations, so they are imported only by the folding tests.
"""

import importlib.metadata
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase, skipIf, skipUnless

import build123d as b3d
import OCP

from machinome.engine.brep import bounds, solid_count, solid_volume

ROOT = Path(__file__).resolve().parents[1]
MANUAL_PROJECT = ROOT / 'docs' / 'howto' / 'bent_sheet'

SHEET_OPERATIONS = ('BuildSheet', 'SheetMetalParameters', 'unfold')
HAS_SHEET_OPERATIONS = all(hasattr(b3d, name) for name in SHEET_OPERATIONS)
FOUND = (f"build123d {importlib.metadata.version('build123d')} on OCP "
         f"{OCP.__version__}")
NEEDS = ("needs build123d's sheet-metal operations, first released in "
         f"build123d 0.14.0 on OCP 8.0, which this environment's {FOUND} "
         "lacks; Machinome declares neither")
HAS = ("this environment has build123d's sheet-metal operations; the "
       "refusal is tested where they are absent")

LAYERS = ('CUT', 'BEND_UP', 'BEND_DOWN', 'NOTES')
TEXT_HEIGHT = 2.5


class BuildDirTestCase(TestCase):

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        previous = os.environ.get('SOLID_BUILD_DIR')
        os.environ['SOLID_BUILD_DIR'] = self.directory.name
        self.addCleanup(self.restore, previous)

    @staticmethod
    def restore(previous):
        if previous is None:
            os.environ.pop('SOLID_BUILD_DIR', None)
        else:
            os.environ['SOLID_BUILD_DIR'] = previous

    def artifacts(self):
        return sorted(os.listdir(self.directory.name))


##############################################
# Every kernel

class EveryKernelTest(TestCase):

    def test_importing_the_module_imports_no_build123d(self):
        result = subprocess.run(
            [sys.executable, '-c',
             'import sys; from machinome.node.build123d import '
             'Build123dBentSheetNode; print("build123d" in sys.modules)'],
            capture_output=True, text=True, check=True)

        self.assertEqual(result.stdout.strip(), 'False')

    def test_the_three_build123d_types_are_distinct(self):
        from machinome.node.build123d import (Build123dBentSheetNode,
                                              Build123dNode,
                                              Build123dSheetNode)
        for first in (Build123dBentSheetNode, Build123dNode,
                      Build123dSheetNode):
            for second in (Build123dBentSheetNode, Build123dNode,
                           Build123dSheetNode):
                if first is not second:
                    with self.subTest(first=first, second=second):
                        self.assertFalse(issubclass(first, second))

    def test_the_node_root_refuses_it_naming_its_module(self):
        with self.assertRaises(ImportError) as raised:
            from machinome.node import Build123dBentSheetNode  # noqa: F401

        self.assertIn('machinome.node.build123d', str(raised.exception))

    def test_it_is_a_brep_leaf_without_rendering(self):
        from machinome.node.build123d import Build123dBentSheetNode

        self.assertTrue(object.__new__(Build123dBentSheetNode).brep)

    def test_a_note_s_number_is_written_as_stated(self):
        from machinome.node.build123d import _note_number

        for value, places, written in (
                (90.0, 2, '90'), (89.99999999999, 2, '90'),
                (22.5, 2, '22.5'), (12.5, 3, '12.5'), (0.8, 3, '0.8'),
                (0.44, 3, '0.44'), (1.25, 3, '1.25'), (1.0004, 3, '1'),
                (1 / 3, 3, '0.333'), (-0.0, 3, '0'), (-0.0001, 3, '0'),
                (1e-9, 2, '0'), (1234567.5, 3, '1234567.5'),
                (0.1 + 0.2, 3, '0.3')):
            with self.subTest(value=value, places=places):
                self.assertEqual(_note_number(value, places), written)


##############################################
# The refusal, where the operations are absent

@skipIf(HAS_SHEET_OPERATIONS, HAS)
class RefusalTest(BuildDirTestCase):

    def test_defining_a_bent_sheet_names_the_versions(self):
        from machinome.node.build123d import Build123dBentSheetNode

        with self.assertRaises(ImportError) as raised:

            class Hood(Build123dBentSheetNode):

                def render(self):
                    return None

        message = str(raised.exception)
        for words in (f'{__name__}.', 'Hood cannot be defined',
                      'a Build123dBentSheetNode folds and unfolds its sheet',
                      'build123d 0.14.0', 'OCP 8.0',
                      f'This environment has {FOUND}',
                      'Machinome declares build123d 0.10 and OCP 7.8'):
            with self.subTest(words=words):
                self.assertIn(words, message)

    def test_the_other_classes_of_the_module_still_build(self):
        from build123d import Box, Rectangle
        from machinome.node.build123d import (Build123dNode,
                                              Build123dSheetNode)

        class Block(Build123dNode):

            def render(self):
                return Box(2, 3, 4)

        class Panel(Build123dSheetNode):
            thickness = 2

            def profile(self):
                return Rectangle(10, 5)

        for node, volume in ((Block(), 24), (Panel(), 100)):
            with self.subTest(node=node.name):
                node.assemble()
                self.assertAlmostEqual(solid_volume(node.shape()), volume,
                                       places=6)


##############################################
# Folding, where the operations are present

def _manual_module(name):
    if str(MANUAL_PROJECT) not in sys.path:
        sys.path.insert(0, str(MANUAL_PROJECT))
    import importlib
    return importlib.import_module(name)


def _sheets():
    from tests.bent_sheet_project import sheets
    return sheets


def flat_file(node):
    flat, = node.kept_artifacts()
    return flat


def read_flat(node):
    import ezdxf
    return ezdxf.readfile(flat_file(node))


def on_layer(document, layer, kind=None):
    return [entity for entity in document.modelspace()
            if entity.dxf.layer == layer
            and (kind is None or entity.dxftype() == kind)]


def cut_extent(document):
    from ezdxf import bbox
    box = bbox.extents(on_layer(document, 'CUT'))
    return box.extmin, box.extmax


def texts(document):
    return [entity.dxf.text for entity in on_layer(document, 'NOTES', 'TEXT')]


def size(shape):
    low, high = bounds(shape)
    return tuple(top - bottom for bottom, top in zip(low, high))


@skipUnless(HAS_SHEET_OPERATIONS, NEEDS)
class HoodTest(BuildDirTestCase):
    """The hood of the manual, in both modes."""

    def hoods(self):
        return {'builder': _manual_module('hood_builder').Hood(),
                'algebra': _manual_module('hood_algebra').Hood()}

    def test_the_solid_in_both_modes(self):
        volumes = []
        for mode, hood in self.hoods().items():
            with self.subTest(mode=mode):
                hood.assemble()
                shape = hood.shape()
                self.assertEqual(solid_count(shape), 1)
                for measured, expected in zip(size(shape),
                                              (253, 201, 12.5)):
                    self.assertAlmostEqual(measured, expected, delta=0.01)
                volumes.append(solid_volume(shape))
        self.assertAlmostEqual(volumes[0], volumes[1], places=6)

    def test_the_flat_in_both_modes(self):
        for mode, hood in self.hoods().items():
            with self.subTest(mode=mode):
                hood.assemble()
                low, high = cut_extent(read_flat(hood))
                self.assertAlmostEqual(high.x - low.x, 274.71, delta=0.01)
                self.assertAlmostEqual(high.y - low.y, 222.71, delta=0.01)
                self.assertEqual(texts(read_flat(hood)),
                                 ['90° R1'] * 4
                                 + ['Thickness 1 mm, K-factor 0.5'])

    def test_the_flat_is_seen_from_above_not_mirrored(self):
        """The opening, drawn centred on (-31, 23), is cut centred on
        (-31, 23): the flat is the part seen from above, not mirrored."""
        module = _manual_module('hood_builder')
        x, y = module.OPENING_CENTRE
        half_width = module.OPENING_WIDTH / 2
        half_depth = module.OPENING_DEPTH / 2
        for mode, hood in self.hoods().items():
            with self.subTest(mode=mode):
                hood.assemble()
                lines = [line for line in
                         on_layer(read_flat(hood), 'CUT', 'LINE')
                         if all(abs(point.x - x) <= half_width + 1e-6
                                and abs(point.y - y) <= half_depth + 1e-6
                                for point in (line.dxf.start, line.dxf.end))]
                self.assertEqual(len(lines), 4)
                xs = [point.x for line in lines
                      for point in (line.dxf.start, line.dxf.end)]
                ys = [point.y for line in lines
                      for point in (line.dxf.start, line.dxf.end)]
                self.assertAlmostEqual((min(xs) + max(xs)) / 2, x, places=6)
                self.assertAlmostEqual((min(ys) + max(ys)) / 2, y, places=6)
                self.assertAlmostEqual(max(xs) - min(xs), 2 * half_width,
                                       places=6)
                self.assertAlmostEqual(max(ys) - min(ys), 2 * half_depth,
                                       places=6)

    def test_the_k_factor_reaches_the_flat_and_not_the_solid(self):
        sheets = _sheets()
        reference = _manual_module('hood_builder').Hood()
        reference.assemble()
        for node in (sheets.BuilderHoodSoftK(), sheets.AlgebraHoodSoftK()):
            with self.subTest(node=type(node).__name__):
                node.assemble()
                self.assertAlmostEqual(solid_volume(node.shape()),
                                       solid_volume(reference.shape()),
                                       places=6)
                for measured, expected in zip(size(node.shape()),
                                              size(reference.shape())):
                    self.assertAlmostEqual(measured, expected, places=6)
                document = read_flat(node)
                low, high = cut_extent(document)
                self.assertAlmostEqual(high.x - low.x, 274.08, delta=0.01)
                self.assertAlmostEqual(high.y - low.y, 222.08, delta=0.01)
                self.assertEqual(texts(document)[-1],
                                 'Thickness 1 mm, K-factor 0.3')

    def test_the_flat_file_read_back(self):
        hood = self.hoods()['builder']
        hood.assemble()
        document = read_flat(hood)

        self.assertEqual(document.dxfversion, 'AC1027')
        self.assertEqual(document.header.get('$INSUNITS'), 4)
        layers = {layer.dxf.name for layer in document.layers}
        self.assertLessEqual(set(LAYERS), layers)
        self.assertEqual({entity.dxf.layer
                          for entity in document.modelspace()},
                         {'CUT', 'BEND_DOWN', 'NOTES'})
        for layer, kind, count in (('CUT', 'LINE', 24),
                                   ('BEND_DOWN', 'LINE', 4),
                                   ('BEND_UP', None, 0),
                                   ('NOTES', 'TEXT', 5)):
            with self.subTest(layer=layer):
                self.assertEqual(len(on_layer(document, layer, kind)), count)
                self.assertEqual(len(on_layer(document, layer)), count)
        for layer, colour in zip(LAYERS, (7, 5, 1, 8)):
            with self.subTest(linetype=layer):
                self.assertEqual(document.layers.get(layer).dxf.linetype,
                                 'CONTINUOUS')
                self.assertEqual(document.layers.get(layer).dxf.color,
                                 colour)

    def test_no_cut_line_where_a_bend_strip_meets_a_flat(self):
        hood = self.hoods()['builder']
        hood.assemble()
        document = read_flat(hood)
        # A strip is the neutral arc unrolled: 1.5 mm at 90 degrees.
        half_strip = 1.5 * math.pi / 2 / 2
        for bend in on_layer(document, 'BEND_DOWN', 'LINE'):
            start, end = bend.dxf.start, bend.dxf.end
            vertical = abs(start.x - end.x) < 1e-9
            for line in on_layer(document, 'CUT', 'LINE'):
                a, b = line.dxf.start, line.dxf.end
                if vertical and abs(a.x - b.x) < 1e-9:
                    distance = abs(a.x - start.x)
                elif not vertical and abs(a.y - b.y) < 1e-9:
                    distance = abs(a.y - start.y)
                else:
                    continue
                with self.subTest(bend=(start, end), line=(a, b)):
                    self.assertGreater(abs(distance - half_strip), 0.05)

    def test_the_notes_are_placed_by_the_rule(self):
        hood = self.hoods()['builder']
        hood.assemble()
        document = read_flat(hood)
        expected = set()
        for bend in on_layer(document, 'BEND_DOWN', 'LINE'):
            start, end = bend.dxf.start, bend.dxf.end
            dx, dy = end.x - start.x, end.y - start.y
            angle = math.degrees(math.atan2(dy, dx))
            if angle <= -90 or angle > 90:
                dx, dy = -dx, -dy
                angle = math.degrees(math.atan2(dy, dx))
            length = math.hypot(dx, dy)
            point = ((start.x + end.x) / 2 - dy / length * TEXT_HEIGHT,
                     (start.y + end.y) / 2 + dx / length * TEXT_HEIGHT)
            expected.add((round(point[0], 6), round(point[1], 6),
                          round(angle, 6)))
        placed = set()
        notes = on_layer(document, 'NOTES', 'TEXT')
        for note in notes[:-1]:
            alignment, point, _ = note.get_placement()
            self.assertEqual(alignment.name, 'MIDDLE_CENTER')
            self.assertEqual(note.dxf.height, TEXT_HEIGHT)
            self.assertTrue(-90 < note.dxf.rotation <= 90)
            placed.add((round(point[0], 6), round(point[1], 6),
                        round(note.dxf.rotation, 6)))
        self.assertEqual(placed, expected)
        low, _ = cut_extent(document)
        alignment, point, _ = notes[-1].get_placement()
        self.assertEqual(alignment.name, 'TOP_LEFT')
        self.assertAlmostEqual(point[0], low.x, places=6)
        self.assertAlmostEqual(point[1], low.y - TEXT_HEIGHT, places=6)

    def test_a_fusion_with_a_cadquery_part_is_one_brep_solid(self):
        fusion = _sheets().HoodAndBlock()
        fusion.assemble()

        self.assertTrue(fusion.brep)
        self.assertEqual(solid_count(fusion.shape()), 1)


@skipUnless(HAS_SHEET_OPERATIONS, NEEDS)
class FlatTest(BuildDirTestCase):

    def test_each_fold_keeps_its_radius_and_its_direction(self):
        """The +90° R1 fold is at the plate's -X end and the -60° R4 fold
        at its +X end: each bend line on its layer at its side of the
        plate, and the note beside it saying which fold it is."""
        node = _sheets().TwoRadii()
        node.assemble()
        document = read_flat(node)

        up, = on_layer(document, 'BEND_UP', 'LINE')
        down, = on_layer(document, 'BEND_DOWN', 'LINE')
        up_x = (up.dxf.start.x + up.dxf.end.x) / 2
        down_x = (down.dxf.start.x + down.dxf.end.x) / 2
        self.assertLess(up_x, 0)
        self.assertGreater(down_x, 0)
        notes = on_layer(document, 'NOTES', 'TEXT')[:-1]
        beside = {note.dxf.text: note.get_placement()[1][0] for note in notes}
        self.assertEqual(sorted(beside), ['60° R4', '90° R1'])
        self.assertAlmostEqual(abs(beside['90° R1'] - up_x), TEXT_HEIGHT,
                               places=6)
        self.assertAlmostEqual(abs(beside['60° R4'] - down_x), TEXT_HEIGHT,
                               places=6)

    def test_non_integer_values_are_written_as_stated(self):
        node = _sheets().NonInteger()
        node.assemble()

        self.assertEqual(texts(read_flat(node)),
                         ['22.5° R12.5', 'Thickness 0.8 mm, K-factor 0.44'])

    def test_a_round_hole_is_cut_as_a_circle(self):
        sheets = _sheets()
        node = sheets.RoundHole()
        node.assemble()
        circles = on_layer(read_flat(node), 'CUT', 'CIRCLE')

        self.assertEqual(len(circles), 1)
        self.assertAlmostEqual(circles[0].dxf.radius, sheets.HOLE_RADIUS,
                               places=6)

    def test_a_plate_with_no_bend(self):
        node = _sheets().PlainPlate()
        node.assemble()
        document = read_flat(node)

        self.assertEqual(len(on_layer(document, 'CUT', 'LINE')), 4)
        self.assertEqual(on_layer(document, 'BEND_UP'), [])
        self.assertEqual(on_layer(document, 'BEND_DOWN'), [])
        self.assertEqual(texts(document), ['Thickness 2 mm, K-factor 0.5'])
        self.assertLessEqual(set(LAYERS),
                             {layer.dxf.name for layer in document.layers})

    def test_the_reference_surface_places_the_solid(self):
        sheets = _sheets()
        thickness = sheets.PLATE_THICKNESS
        for inside, outside in ((sheets.InsideShell, sheets.OutsideShell),
                                (sheets.InsideBuilder,
                                 sheets.OutsideBuilder)):
            with self.subTest(mode=inside.__name__):
                first, second = inside(), outside()
                first.assemble()
                second.assemble()
                self.assertAlmostEqual(bounds(first.shape())[0][2],
                                       -thickness, places=6)
                self.assertAlmostEqual(bounds(second.shape())[0][2], 0,
                                       places=6)
                self.assertAlmostEqual(solid_volume(first.shape()),
                                       solid_volume(second.shape()),
                                       places=6)


@skipUnless(HAS_SHEET_OPERATIONS, NEEDS)
class ParametersTest(BuildDirTestCase):

    def test_found_under_any_name_and_through_a_plain_mixin(self):
        sheets = _sheets()
        for node in (sheets.InsideShell(), sheets.FromMixin()):
            with self.subTest(node=type(node).__name__):
                node.assemble()
                self.assertEqual(texts(read_flat(node))[-1],
                                 'Thickness 2 mm, K-factor 0.5')

    def test_two_declarations_are_refused_naming_both(self):
        from build123d import SheetMetalParameters
        from machinome.node.build123d import Build123dBentSheetNode

        with self.assertRaises(TypeError) as raised:

            class Twice(Build123dBentSheetNode):
                steel = SheetMetalParameters(thickness=1.0)
                aluminium = SheetMetalParameters(thickness=2.0)

        message = str(raised.exception)
        self.assertIn('Twice declares two SheetMetalParameters', message)
        self.assertIn('Twice.steel = SheetMetalParameters(', message)
        self.assertIn('Twice.aluminium = SheetMetalParameters(', message)

    def test_one_object_under_two_names_is_one_declaration(self):
        from build123d import SheetMetalParameters
        from machinome.node.build123d import Build123dBentSheetNode

        stock = SheetMetalParameters(thickness=1.0)

        class Aliased(Build123dBentSheetNode):
            steel = stock
            same = stock

        self.assertIsNotNone(Aliased)

    def test_a_shadowed_declaration_is_not_seen(self):
        node = _sheets().Undeclared()

        with self.assertRaises(TypeError) as raised:
            node.assemble()

        self.assertIn('declares no SheetMetalParameters',
                      str(raised.exception))
        self.assertEqual(self.artifacts(), [])


@skipUnless(HAS_SHEET_OPERATIONS, NEEDS)
class RefusedResultTest(BuildDirTestCase):

    def refused(self, name, kind):
        node = getattr(_sheets(), name)()
        with self.assertRaises(kind) as raised:
            node.assemble()
        self.assertEqual(self.artifacts(), [])
        message = str(raised.exception)
        self.assertTrue(message.startswith(f'{node.name} ({name})'),
                        message)
        return message

    def test_a_builder_and_a_declaration(self):
        message = self.refused('BuilderAndDeclared', TypeError)

        self.assertIn('returned a BuildSheet builder and also declares '
                      'BuilderAndDeclared.stock = SheetMetalParameters(',
                      message)
        self.assertIn('Remove the declaration, or return the folded Shell',
                      message)

    def test_a_shell_without_a_declaration(self):
        message = self.refused('ShellWithout', TypeError)

        self.assertIn('returned a folded Shell and declares no '
                      'SheetMetalParameters', message)
        self.assertIn('or return the BuildSheet builder', message)

    def test_a_solid(self):
        message = self.refused('ReturnsSolid', TypeError)

        self.assertIn('is a bent sheet and its render() returned '
                      'build123d.topology.composite.Part', message)
        self.assertIn('return the BuildSheet builder the sheet was folded '
                      'in, or the folded sheet as a build123d Shell', message)

    def test_an_empty_builder(self):
        message = self.refused('EmptyBuilder', ValueError)

        self.assertIn('returned a BuildSheet builder that holds no sheet',
                      message)

    def test_a_builder_holding_two_sheets(self):
        message = self.refused('TwoPlacements', ValueError)

        self.assertIn('returned a BuildSheet builder that holds 2 sheets, '
                      'one per placement: one bent sheet is one piece',
                      message)

    def test_a_sheet_build123d_cannot_unfold(self):
        message = self.refused('SharpBox', ValueError)

        self.assertIn('build123d could not unfold its sheet', message)
        self.assertIn('give the fold a bend radius', message)


@skipUnless(HAS_SHEET_OPERATIONS, NEEDS)
class CurrencyTest(BuildDirTestCase):

    @staticmethod
    def observed(path):
        status = os.stat(path)
        return status.st_ino, status.st_mtime_ns, status.st_size

    def test_a_current_part_rewrites_nothing(self):
        Hood = _manual_module('hood_builder').Hood
        first = Hood()
        first.assemble()
        paths = (first.stl_file, first.brep_file, flat_file(first))
        before = [self.observed(path) for path in paths]

        second = Hood()
        self.assertTrue(second._prepare_can_be_skipped())
        second.assemble()

        self.assertEqual([self.observed(path) for path in paths], before)

    def test_a_lost_flat_alone_comes_back(self):
        Hood = _manual_module('hood_algebra').Hood
        first = Hood()
        first.assemble()
        os.remove(flat_file(first))
        solid = (self.observed(first.stl_file),
                 self.observed(first.brep_file))

        second = Hood()
        self.assertFalse(second._prepare_can_be_skipped())
        second.assemble()

        self.assertTrue(second._up_to_date(flat_file(second)))
        self.assertEqual((self.observed(second.stl_file),
                          self.observed(second.brep_file)), solid)


@skipUnless(HAS_SHEET_OPERATIONS, NEEDS)
class ProjectBuildTest(TestCase):
    """`machinome build` of the manual's project keeps the flat through the
    publication and its sweep, and writes a lost one again."""

    def build(self):
        # The project's own build directory, whatever an earlier test of the
        # same process left in the environment.
        environment = {key: value for key, value in os.environ.items()
                       if key != 'SOLID_BUILD_DIR'}
        result = subprocess.run(
            [sys.executable, '-c',
             'from machinome.cli import manage; manage()', 'build', '--all'],
            cwd=self.project, capture_output=True, text=True,
            env=environment)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])

    def flats(self):
        return sorted(path.name for path in
                      (self.project / '_build').rglob('*.dxf'))

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.project = Path(directory.name) / 'bent_sheet'
        shutil.copytree(MANUAL_PROJECT, self.project,
                        ignore=shutil.ignore_patterns('_build',
                                                      '__pycache__'))

    def test_the_flat_is_kept_and_a_lost_one_written_again(self):
        self.build()
        flats = self.flats()
        self.assertEqual(len(flats), 2, flats)

        self.build()
        self.assertEqual(self.flats(), flats)

        (self.project / 'hood_builder.py').touch()
        self.build()
        self.assertEqual(self.flats(), flats)

        for path in (self.project / '_build').rglob('*.dxf'):
            path.unlink()
        self.build()
        self.assertEqual(self.flats(), flats)
