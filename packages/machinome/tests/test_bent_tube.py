# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A part bent from round tube (OpenSpec change `bend-a-tube`, capability
`bent-tube-parts`).

The bent tube runs on the kernel Machinome declares, so every test here
runs in CI; it is also run by hand where build123d 0.14 runs on OCP 8.0,
where a bent sheet folds.

The stand hoop and the straight spreader are the manual's examples,
`docs/howto/bent_tube/`; the test-only shapes are
`tests/bent_tube_project/tubes.py`.
"""

import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase

import build123d as b3d

from machinome.engine.brep import bounds, solid_count, solid_volume

ROOT = Path(__file__).resolve().parents[1]
MANUAL_PROJECT = ROOT / 'docs' / 'howto' / 'bent_tube'

#: The stand hoop's bend file, as the pilot was shown it (design.md
#: Decision 6).
HOOP_BEND_FILE = (b'Round tube 28 x 2 mm, cut length 2452.8 mm\n'
                  b'feed 1132.152, rotation 0, bend 135, radius 80\n'
                  b'feed 1132.152\n')

SPREADER_BEND_FILE = (b'Round tube 28 x 2 mm, cut length 1278 mm\n'
                      b'feed 1278\n')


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


def _manual_module(name):
    if str(MANUAL_PROJECT) not in sys.path:
        sys.path.insert(0, str(MANUAL_PROJECT))
    import importlib
    return importlib.import_module(name)


def _tubes():
    from tests.bent_tube_project import tubes
    return tubes


def bend_file(node):
    path, = node.kept_artifacts()
    return path


def bend_bytes(node):
    with open(bend_file(node), 'rb') as handle:
        return handle.read()


def table(node):
    """The bend file read back: the stock line's three numbers, and each
    following line as a dictionary of its named fields."""
    lines = bend_bytes(node).decode('ascii').splitlines()
    stock = lines[0].split()
    head = (float(stock[2]), float(stock[4]), float(stock[8]))
    rows = []
    for line in lines[1:]:
        fields = {}
        for field in line.split(', '):
            name, value = field.split(' ')
            fields[name] = float(value)
        rows.append(fields)
    return head, rows


def section_area(outside_diameter, wall):
    outside = outside_diameter / 2
    return math.pi * (outside ** 2 - (outside - wall) ** 2)


def read_brep(node):
    """The node's `.brep` read back by build123d, independently of the
    node's own conversion."""
    return b3d.import_brep(node.brep_file)


def surface_kinds(shape):
    return {face.geom_type.name for face in shape.faces()}


def written(value, places):
    """design.md Decision 6's number rule, spelled out independently."""
    text = f'{round(value, places):.{places}f}'.rstrip('0').rstrip('.')
    return '0' if text in ('-0', '') else text


def _hoop_variants():
    """The stand hoop without its `adjust()`, and its ideal centreline,
    ending at the feet."""
    from machinome.node.build123d import Build123dBentTubeNode, RoundTube
    hoop = _manual_module('hoop')

    class BareHoop(Build123dBentTubeNode):
        render = hoop.Hoop.render

    class IdealHoop(Build123dBentTubeNode):

        def render(self):
            foot_y = ((hoop.APEX_HEIGHT - hoop.FOOT_HEIGHT)
                      * math.tan(math.radians(hoop.LEG_ANGLE)))
            centreline = b3d.FilletPolyline(
                (0, -foot_y, hoop.FOOT_HEIGHT), (0, 0, hoop.APEX_HEIGHT),
                (0, foot_y, hoop.FOOT_HEIGHT), radius=hoop.BEND_RADIUS)
            return RoundTube(centreline,
                             outside_diameter=hoop.OUTSIDE_DIAMETER,
                             wall=hoop.WALL)

    return BareHoop, IdealHoop


##############################################
# The names and the type

class NamesTest(TestCase):

    def test_making_a_round_tube_imports_no_build123d(self):
        result = subprocess.run(
            [sys.executable, '-c',
             'import sys; from machinome.node.build123d import '
             'Build123dBentTubeNode, RoundTube; '
             'tube = RoundTube("a line", outside_diameter=28, wall=2); '
             'print("build123d" in sys.modules, tube.centreline, '
             'tube.outside_diameter, tube.wall)'],
            capture_output=True, text=True, check=True)

        self.assertEqual(result.stdout.strip(), 'False a line 28 2')

    def test_a_round_tube_is_read_only_and_its_sizes_keyword_only(self):
        from machinome.node.build123d import RoundTube

        tube = RoundTube('a line', outside_diameter=28, wall=2)
        for name in ('centreline', 'outside_diameter', 'wall'):
            with self.subTest(name=name):
                with self.assertRaises(AttributeError):
                    setattr(tube, name, 1)
        with self.assertRaises(TypeError):
            RoundTube('a line', 28, 2)

    def test_the_four_build123d_types_are_distinct(self):
        from machinome.node.build123d import (Build123dBentSheetNode,
                                              Build123dBentTubeNode,
                                              Build123dNode,
                                              Build123dSheetNode)
        types = (Build123dBentSheetNode, Build123dBentTubeNode,
                 Build123dNode, Build123dSheetNode)
        for first in types:
            for second in types:
                if first is not second:
                    with self.subTest(first=first, second=second):
                        self.assertFalse(issubclass(first, second))
                        self.assertFalse(isinstance(
                            object.__new__(first), second))

    def test_both_names_are_in_the_build123d_row(self):
        from machinome.node.supported import NODE_TYPES

        classes = NODE_TYPES['build123d'].classes
        self.assertIn('Build123dBentTubeNode', classes)
        self.assertIn('RoundTube', classes)

    def test_the_node_root_refuses_both_naming_their_module(self):
        for name in ('Build123dBentTubeNode', 'RoundTube'):
            with self.subTest(name=name):
                with self.assertRaises(ImportError) as raised:
                    exec(f'from machinome.node import {name}', {})
                self.assertIn('machinome.node.build123d',
                              str(raised.exception))

    def test_it_is_a_brep_leaf_without_rendering(self):
        from machinome.node.build123d import Build123dBentTubeNode

        self.assertTrue(object.__new__(Build123dBentTubeNode).brep)

    def test_render_says_what_to_return(self):
        from machinome.node.build123d import Build123dBentTubeNode

        with self.assertRaises(NotImplementedError) as raised:
            object.__new__(Build123dBentTubeNode).render()

        self.assertIn('RoundTube(centreline, outside_diameter=..., '
                      'wall=...)', str(raised.exception))


##############################################
# The stand hoop and the spreader of the manual

class HoopTest(BuildDirTestCase):

    def test_the_ideal_centreline_s_table(self):
        _, IdealHoop = _hoop_variants()
        node = IdealHoop()
        node.assemble()
        (diameter, wall, length), rows = table(node)

        self.assertEqual((diameter, wall), (28, 2))
        self.assertAlmostEqual(length, 2441.20, delta=0.01)
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows[0]['feed'], 1126.35, delta=0.01)
        self.assertEqual(rows[0]['rotation'], 0)
        self.assertEqual(rows[0]['bend'], 135)
        self.assertEqual(rows[0]['radius'], 80)
        self.assertEqual(list(rows[1]), ['feed'])
        self.assertAlmostEqual(rows[1]['feed'], 1126.35, delta=0.01)
        centreline = node.render().centreline
        self.assertAlmostEqual((centreline @ 0 - centreline @ 1).length,
                               1009.89, delta=0.01)

    def test_the_stock_is_the_section_swept_along_the_centreline(self):
        BareHoop, _ = _hoop_variants()
        node = BareHoop()
        node.assemble()
        length = node.render().centreline.length

        self.assertAlmostEqual(length, 2452.79995, delta=1e-4)
        self.assertEqual(solid_count(node.shape()), 1)
        self.assertTrue(read_brep(node).is_valid)
        self.assertAlmostEqual(solid_volume(node.shape()),
                               section_area(28, 2) * length, delta=0.1)

    def test_the_adjusted_hoop(self):
        hoop = _manual_module('hoop').Hoop()
        hoop.assemble()
        shape = hoop.shape()

        self.assertEqual(solid_count(shape), 1)
        solid = read_brep(hoop)
        self.assertTrue(solid.is_valid)
        self.assertAlmostEqual(bounds(shape)[0][2], 10, delta=0.001)
        self.assertEqual(surface_kinds(solid), {'CYLINDER', 'TORUS', 'PLANE'})

    def test_its_shape_is_what_adjust_returned(self):
        module = _manual_module('hoop')
        hoop = module.Hoop()
        hoop.assemble()
        path = hoop.render().centreline
        stock = b3d.sweep((path ^ 0) * (b3d.Circle(14) - b3d.Circle(12)),
                          path)
        adjusted = hoop.adjust(stock)

        self.assertAlmostEqual(solid_volume(hoop.shape()),
                               solid_volume(adjusted.wrapped), places=3)
        self.assertLess(solid_volume(hoop.shape()),
                        solid_volume(stock.wrapped) - 1)

    def test_the_hoop_s_bend_file(self):
        hoop = _manual_module('hoop').Hoop()
        hoop.assemble()

        self.assertEqual(bend_file(hoop), f'{hoop.basepath}.bend.txt')
        self.assertEqual(bend_bytes(hoop), HOOP_BEND_FILE)

    def test_adjust_does_not_change_the_bend_file(self):
        BareHoop, _ = _hoop_variants()
        node = BareHoop()
        node.assemble()

        self.assertEqual(bend_bytes(node), HOOP_BEND_FILE)

    def test_the_straight_spreader(self):
        spreader = _manual_module('spreader').Spreader()
        spreader.assemble()
        shape = spreader.shape()
        low, high = bounds(shape)

        self.assertEqual(solid_count(shape), 1)
        self.assertTrue(read_brep(spreader).is_valid)
        self.assertAlmostEqual(high[0] - low[0], 1278, delta=0.001)
        self.assertAlmostEqual(solid_volume(shape),
                               section_area(28, 2) * 1278, delta=0.1)
        self.assertEqual(bend_bytes(spreader), SPREADER_BEND_FILE)


##############################################
# The bend table of the test-only shapes

class TableTest(BuildDirTestCase):

    def built(self, name):
        node = getattr(_tubes(), name)()
        node.assemble()
        return node

    def test_a_bend_out_of_plane_takes_the_right_hand_sign(self):
        for name, rotation in (('OutOfPlaneUp', 90),
                               ('OutOfPlaneDown', -90)):
            with self.subTest(name=name):
                node = self.built(name)
                _, rows = table(node)
                self.assertEqual([row.get('rotation') for row in rows],
                                 [0, rotation, None])
                self.assertEqual(solid_count(node.shape()), 1)

    def test_the_whole_file_of_two_bends_out_of_plane(self):
        node = self.built('OutOfPlaneUp')
        cut = written(3 * 100 - 4 * 20 + 2 * math.pi * 20 / 2, 3)

        self.assertEqual(
            bend_bytes(node).decode('ascii'),
            f'Round tube 28 x 2 mm, cut length {cut} mm\n'
            'feed 80, rotation 0, bend 90, radius 20\n'
            'feed 60, rotation 90, bend 90, radius 20\n'
            'feed 80\n')

    def test_bends_in_one_plane_turning_opposite_ways(self):
        _, rows = table(self.built('PlanarS'))

        self.assertEqual([row.get('rotation') for row in rows],
                         [0, 180, None])

    def test_a_bend_of_180_degrees_has_a_plane(self):
        node = self.built('UTurnThenUp')
        cut = written(100 + 50 + 50 + math.pi * 20 + math.pi * 20 / 2, 3)

        self.assertEqual(
            bend_bytes(node).decode('ascii'),
            f'Round tube 28 x 2 mm, cut length {cut} mm\n'
            'feed 100, rotation 0, bend 180, radius 20\n'
            'feed 50, rotation 90, bend 90, radius 20\n'
            'feed 50\n')
        self.assertEqual(solid_count(node.shape()), 1)

    def test_values_finer_than_the_file_writes(self):
        tubes = _tubes()
        node = self.built('FineValues')
        cut = 2 * tubes.FINE_FEED + tubes.FINE_RADIUS * math.radians(
            tubes.FINE_ANGLE)

        self.assertEqual(
            bend_bytes(node).decode('ascii'),
            f'Round tube 21.3 x 2.6 mm, cut length {written(cut, 3)} mm\n'
            f'feed 33.333, rotation 0, bend 37.12, radius 12.346\n'
            f'feed 33.333\n')

    def test_the_file_is_ascii_lines_each_ending_in_a_line_feed(self):
        content = bend_bytes(self.built('UTurnThenUp'))

        text = content.decode('ascii')
        self.assertTrue(text.endswith('\n'))
        self.assertNotIn('\r', text)
        numbers = re.findall(r'[-+.\deE]*\d[-+.\deE]*', text)
        self.assertTrue(numbers)
        for number in numbers:
            with self.subTest(number=number):
                self.assertRegex(number, r'^-?\d+(\.\d*[1-9])?$')


##############################################
# Refused results

class RefusedTest(BuildDirTestCase):

    def refused(self, name, kind):
        node = getattr(_tubes(), name)()
        with self.assertRaises(kind) as raised:
            node.assemble()
        self.assertEqual(self.artifacts(), [])
        message = str(raised.exception)
        self.assertTrue(message.startswith(f'{node.name} ({name})'),
                        message)
        return message

    def test_a_part(self):
        message = self.refused('ReturnsPart', TypeError)

        self.assertIn(
            'is a bent tube and its render() returned '
            'build123d.topology.composite.Part: return RoundTube('
            'centreline, outside_diameter=..., wall=...), the tube\'s '
            'centreline with its stock. The node sweeps the solid from '
            'it; trim and drill it in adjust().', message)

    def test_none_is_refused_by_the_inherited_check(self):
        node = _tubes().ReturnsNone()
        with self.assertRaises(Exception) as raised:
            node.assemble()

        self.assertIn('is a LeafNode and its render() returned None',
                      str(raised.exception))
        self.assertEqual(self.artifacts(), [])

    def test_a_size_of_zero(self):
        message = self.refused('ZeroDiameter', ValueError)

        self.assertIn('returned a RoundTube of outside diameter 0 and wall '
                      '2: both are positive lengths in millimetres.',
                      message)

    def test_a_wall_as_thick_as_the_radius(self):
        message = self.refused('WallAsThickAsTheRadius', ValueError)

        self.assertIn('returned a RoundTube whose wall, 14, is not thinner '
                      'than its outside radius, 14: a tube\'s wall is less '
                      'than half its outside diameter.', message)

    def test_a_centreline_that_is_not_a_curve(self):
        message = self.refused('NotACurve', TypeError)

        self.assertIn('returned a RoundTube whose centreline is '
                      'build123d.objects_sketch.Rectangle: give a build123d '
                      'Wire, Edge or Curve, or the BuildLine builder it was '
                      'drawn in.', message)

    def test_two_paths(self):
        message = self.refused('TwoPaths', ValueError)

        self.assertIn("'s centreline is 2 separate paths: a bent tube is "
                      "one length of stock, bent along one open path.",
                      message)

    def test_a_closed_path(self):
        message = self.refused('ClosedPath', ValueError)

        self.assertIn("'s centreline is closed: a bent tube is one length "
                      "of stock, bent along one open path.", message)

    def test_a_spline(self):
        message = self.refused('SplinePath', ValueError)

        self.assertIn("'s centreline has a BSPLINE edge, edge 1 from its "
                      "start: a tube bender makes straight runs and "
                      "circular bends only, so draw the centreline of lines "
                      "and tangent arcs.", message)

    def test_a_kink(self):
        message = self.refused('Kinked', ValueError)
        angle = written(math.degrees(math.atan2(80, 50)), 2)

        self.assertIn(f"'s centreline turns {angle}° between edges 1 and "
                      f"2, at (100, 0, 0), with no arc: a bender turns a "
                      f"tube only around a bend radius, so join the runs "
                      f"with a tangent arc (FilletPolyline's radius).",
                      message)

    def test_a_bend_radius_the_tube_cannot_turn(self):
        for name, radius in (('AtOutsideRadius', 14),
                             ('UnderOutsideRadius', 10)):
            with self.subTest(name=name):
                message = self.refused(name, ValueError)
                self.assertIn(f"'s bend 1 has a centreline radius of "
                              f"{radius}, not larger than the tube's "
                              f"outside radius, 14: the inside of the bend "
                              f"would cut through itself.", message)

    def test_adjust_returning_three_solids(self):
        message = self.refused('AdjustInThree', ValueError)

        self.assertIn("'s adjust() returned 3 solids: one bent tube is one "
                      "piece.", message)

    def test_adjust_returning_no_solid(self):
        for name, kind in (('AdjustToCurve', 'build123d.objects_curve.Line'),
                           ('AdjustToNone', 'builtins.NoneType')):
            with self.subTest(name=name):
                message = self.refused(name, TypeError)
                self.assertIn(f"'s adjust() returned {kind}: return the "
                              f"tube as one build123d solid, trimmed and "
                              f"drilled.", message)


##############################################
# Currency

class CurrencyTest(BuildDirTestCase):

    @staticmethod
    def observed(path):
        status = os.stat(path)
        return status.st_ino, status.st_mtime_ns, status.st_size

    def test_a_current_part_rewrites_nothing(self):
        Hoop = _manual_module('hoop').Hoop
        first = Hoop()
        first.assemble()
        paths = (first.stl_file, first.brep_file, bend_file(first))
        before = [self.observed(path) for path in paths]

        second = Hoop()
        self.assertTrue(second._prepare_can_be_skipped())
        second.assemble()

        self.assertEqual([self.observed(path) for path in paths], before)

    def test_a_lost_bend_file_alone_comes_back(self):
        Hoop = _manual_module('hoop').Hoop
        first = Hoop()
        first.assemble()
        os.remove(bend_file(first))
        solid = (self.observed(first.stl_file),
                 self.observed(first.brep_file))

        second = Hoop()
        self.assertFalse(second._prepare_can_be_skipped())
        second.assemble()

        self.assertTrue(second._up_to_date(bend_file(second)))
        self.assertEqual(bend_bytes(second), HOOP_BEND_FILE)
        self.assertEqual((self.observed(second.stl_file),
                          self.observed(second.brep_file)), solid)


class ProjectBuildTest(TestCase):
    """`machinome build` of the manual's project keeps the bend files
    through the publication and its sweep, and writes a lost one again."""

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

    def bend_files(self):
        return sorted(path.name for path in
                      (self.project / '_build').rglob('*.bend.txt'))

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.project = Path(directory.name) / 'bent_tube'
        shutil.copytree(MANUAL_PROJECT, self.project,
                        ignore=shutil.ignore_patterns('_build',
                                                      '__pycache__'))

    def test_the_bend_file_is_kept_and_a_lost_one_written_again(self):
        self.build()
        files = self.bend_files()
        self.assertEqual(len(files), 2, files)

        self.build()
        self.assertEqual(self.bend_files(), files)

        (self.project / 'hoop.py').touch()
        self.build()
        self.assertEqual(self.bend_files(), files)

        for path in (self.project / '_build').rglob('*.bend.txt'):
            path.unlink()
        self.build()
        self.assertEqual(self.bend_files(), files)


##############################################
# A fusion

class FusionTest(BuildDirTestCase):

    def test_a_fusion_with_a_cadquery_part_is_one_brep_solid(self):
        fusion = _tubes().TubeAndBlock()
        fusion.assemble()

        self.assertTrue(fusion.brep)
        self.assertEqual(solid_count(fusion.shape()), 1)
