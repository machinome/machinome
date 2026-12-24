# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The Blender leaf: one mesh object of a committed `.blend` as a part
(OpenSpec change `wrap-a-blend-part`, capability `blend-import`).

The part is what Blender itself evaluates, run as an external program found
as `blender` on PATH, only when the artifact is stale. The tests that need
Blender skip where there is none, with the reason "the blender command is
not on PATH", as CI runs them (design.md Decision 11); the others always
run: the declaration and its admission, construction without Blender, the
program's refusals through a stand-in `blender`, the units rule, the
winding, and every refusal's wording from a recorded result. No `.blend` is
committed: Blender writes the fixtures from `tests/blend_fixtures.py` once
per session (design.md Decision 10).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import trimesh

from machinome.node.openscad.binary import openscad_binary

import machinome.node.blender as blender
from machinome.node.blender import BlenderNode

from .blend_project import handed, parts
from .blender_support import (PROJECT, requires_blender, write_edited,
                              write_fixtures)
from .utils import edit_source

PARTS_MODULE = os.path.realpath(parts.__file__)
PLACEHOLDER = os.path.join(PROJECT, 'placeholder.blend')


def master(name):
    return os.path.join(PROJECT, name)


def setUpModule():
    with open(PLACEHOLDER, 'wb') as stream:
        stream.write(b'not a Blender file\n')
    write_fixtures()


def refuse(*args, **kwargs):
    raise AssertionError('a process was started')


def extents(mesh):
    return mesh.bounds[1] - mesh.bounds[0]


def forget_readings():
    """Empty the readings the node keeps for this process (design.md
    Decision 6), as if a new build process had started."""
    blender._readings.clear()


class BuildDirTestCase(TestCase):

    def setUp(self):
        # The suite is one process: no reading made by one test answers
        # another's, and every test's first build starts Blender.
        forget_readings()
        self.addCleanup(forget_readings)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.previous_build_dir = os.environ.get('SOLID_BUILD_DIR')
        os.environ['SOLID_BUILD_DIR'] = self.directory.name

    def tearDown(self):
        if self.previous_build_dir is None:
            os.environ.pop('SOLID_BUILD_DIR', None)
        else:
            os.environ['SOLID_BUILD_DIR'] = self.previous_build_dir

    def keep_times(self, path):
        """Restore a source file's timestamps after a test moves them."""
        times = (os.path.getatime(path), os.path.getmtime(path))
        self.addCleanup(os.utime, path, times)

    def built(self, NodeClass, **parameters):
        node = NodeClass(**parameters)
        node.assemble()
        return node

    def refused(self, NodeClass, exception=ValueError):
        """Build `NodeClass` expecting `exception`; return its message, and
        check no artifact was written."""
        node = NodeClass()
        with self.assertRaises(exception) as raised:
            node.assemble()
        self.assertIs(type(raised.exception), exception, raised.exception)
        self.assertFalse(os.path.exists(node.stl_file), node.stl_file)
        return str(raised.exception)

    def put_path(self, value):
        """Set PATH for this test, and only PATH back after it.

        Not `patch.dict(os.environ, ...)`: its stop restores the whole
        environment as it was when it started, after `tearDown`, and would
        put back this test's own `SOLID_BUILD_DIR`, a directory removed by
        then, for every test that runs after it."""
        previous = os.environ.get('PATH')

        def restore():
            if previous is None:
                os.environ.pop('PATH', None)
            else:
                os.environ['PATH'] = previous

        os.environ['PATH'] = value
        self.addCleanup(restore)

    def without_blender(self):
        """Put an empty directory alone on PATH."""
        empty = tempfile.mkdtemp(prefix='no-blender-')
        self.addCleanup(shutil.rmtree, empty, ignore_errors=True)
        self.put_path(empty)

    def stand_in(self, body):
        """Put a `blender` that runs `body` (Python) first on PATH."""
        directory = tempfile.mkdtemp(prefix='blender-stand-in-')
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        path = os.path.join(directory, 'blender')
        with open(path, 'w') as stream:
            stream.write(f'#!{sys.executable}\n' + textwrap.dedent(body))
        os.chmod(path, 0o755)
        self.put_path(directory + os.pathsep + os.environ.get('PATH', ''))
        return directory

    def spied(self):
        """A spy around `subprocess.run` that calls the real one."""
        spy = patch.object(subprocess, 'run', wraps=subprocess.run)
        mock = spy.start()
        self.addCleanup(spy.stop)
        return mock

    def blender_starts(self, spy):
        return sum(1 for call in spy.call_args_list
                   if os.path.basename(call.args[0][0]) == 'blender')


def realpaths(node):
    return {os.path.realpath(path) for path in node.files}


#: A project of two Blender parts, imported and constructed in a child
#: process whose PATH holds no `blender` and which refuses every process.
CONSTRUCT_WITHOUT_BLENDER = '''
import json, os, shutil, subprocess, sys
def refuse(*args, **kwargs):
    raise AssertionError('a process was started')
subprocess.Popen = refuse
subprocess.run = refuse
os.system = refuse
sys.path.insert(0, os.getcwd())
import machinome.node.blender as blender
import model
node = model.Model()
print(json.dumps([shutil.which('blender'), blender.BlenderNode.__module__,
                  [type(node.wing).__name__, type(node.top).__name__],
                  [os.path.basename(node.wing.src),
                   os.path.basename(node.top.src)]]))
'''

MODEL = '''
from machinome.node.assembly import AssemblyNode
from machinome.node.blender import BlenderNode


class Wing(BlenderNode):
    blend_source = 'skin/wing.blend'


class Top(BlenderNode):
    blend_source = 'skin/canopy.blend'
    blend_object = 'Roof, cant rails and rear pillars'


class Model(AssemblyNode):
    wing = Wing()
    top = Top()
'''


class DeclarationTest(BuildDirTestCase):
    """A Blender file is declared and admitted as a part's source; nothing
    of it is read and no process is started until the part is built."""

    def test_the_declared_file_resolves_beside_the_wrapper_module(self):
        node = parts.Placeholder()

        self.assertEqual(node.get_source_file(), PLACEHOLDER)
        self.assertEqual(os.path.realpath(node.src), PLACEHOLDER)
        self.assertEqual(node.basedir, PROJECT)
        self.assertEqual(os.path.basename(node.build_dir),
                         os.path.basename(PROJECT))
        self.assertTrue(node.stl_file.startswith(self.directory.name))

    def test_an_undeclared_source_is_refused_by_name(self):
        with patch('subprocess.run', refuse), \
                patch('subprocess.Popen', refuse):
            with self.assertRaises(ValueError) as raised:
                parts.Undeclared()

        message = str(raised.exception)
        for part in ('Undeclared', 'blend_source', PARTS_MODULE,
                     'does not declare'):
            self.assertIn(part, message)

    def test_a_missing_master_is_refused_at_construction(self):
        with patch('subprocess.run', refuse):
            with self.assertRaises(FileNotFoundError) as raised:
                parts.Absent()

        message = str(raised.exception)
        for part in ('Absent', 'blend_source', "'no-such-master.blend'",
                     master('no-such-master.blend'), 'does not exist'):
            self.assertIn(part, message)

    def test_a_directory_is_refused_as_not_a_file(self):
        directory = master('a_directory')
        os.mkdir(directory)
        self.addCleanup(os.rmdir, directory)

        with self.assertRaises(ValueError) as raised:
            parts.Directory()

        self.assertIn('blend_source', str(raised.exception))
        self.assertIn('is not a file', str(raised.exception))

    def test_a_master_outside_the_project_is_refused(self):
        root = os.path.dirname(PROJECT)
        outside = os.path.realpath(os.path.join(root, '..', 'pyproject.toml'))

        with patch('subprocess.run', refuse):
            with self.assertRaises(ValueError) as raised:
                parts.Escaping()

        message = str(raised.exception)
        for part in ('Escaping', 'blend_source', outside, root,
                     'outside the project'):
            self.assertIn(part, message)

    def test_construction_looks_for_no_blender(self):
        with patch('shutil.which', side_effect=AssertionError(
                'looked for a program')), \
                patch('subprocess.run', refuse), \
                patch('subprocess.Popen', refuse):
            node = parts.Placeholder()

        self.assertFalse(os.path.exists(node.stl_file))

    def test_a_model_of_blender_parts_constructs_without_blender(self):
        """Imported, declared and constructed in a fresh interpreter whose
        PATH holds no `blender` and which refuses every process: the
        module imports, `BlenderNode` is defined, and the model
        constructs."""
        project = tempfile.mkdtemp(prefix='blend-model-')
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        os.mkdir(os.path.join(project, 'skin'))
        with open(os.path.join(project, 'pyproject.toml'), 'w') as stream:
            stream.write('[tool.machinome]\nmodel = "model:Model"\n')
        with open(os.path.join(project, 'model.py'), 'w') as stream:
            stream.write(MODEL)
        for name in ('wing', 'canopy'):
            with open(os.path.join(project, 'skin', f'{name}.blend'),
                      'wb') as stream:
                stream.write(b'any bytes\n')
        empty = tempfile.mkdtemp(prefix='no-blender-')
        self.addCleanup(shutil.rmtree, empty, ignore_errors=True)

        run = subprocess.run(
            [sys.executable, '-c', CONSTRUCT_WITHOUT_BLENDER], cwd=project,
            env={'PATH': empty, 'HOME': os.environ.get('HOME', project),
                 'SOLID_BUILD_DIR': self.directory.name},
            capture_output=True, text=True, timeout=300)

        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(json.loads(run.stdout.strip().splitlines()[-1]),
                         [None, 'machinome.node.blender', ['Wing', 'Top'],
                          ['wing.blend', 'canopy.blend']])


class SelectionTest(BuildDirTestCase):
    """The part is one mesh object, named or the only one that renders."""

    @requires_blender
    def test_a_file_with_one_rendered_part_needs_no_selection(self):
        node = self.built(parts.Wing)

        self.assertTrue(node.mesh.is_watertight)
        self.assertGreater(node.mesh.volume, 0)
        # The cutter's boolean opened a window through the +X wall, x from
        # 5 to 15 and y and z within 3 of the axis: no vertex is left inside
        # it, where the middle of that wall was, and the rest of the wall
        # stands as far out as the -X wall.
        vertices = node.mesh.vertices
        inside = ((vertices[:, 0] > 5 + 1e-6)
                  & (np.abs(vertices[:, 1]) < 3 - 1e-6)
                  & (np.abs(vertices[:, 2]) < 3 - 1e-6))
        self.assertFalse(inside.any(), vertices[inside][:3])
        self.assertGreater(node.mesh.bounds[1][0], 7)
        self.assertLess(node.mesh.bounds[0][0], -7)

    @requires_blender
    def test_a_file_of_several_parts_asks_which_one(self):
        message = self.refused(parts.Unselected)

        self.assertTrue(message.startswith(
            f'Unselected: {master("trio.blend")} holds 3 mesh objects that '
            'render, so Unselected must say which one it is. Declare '
            "blend_object = '<name>' naming one object of this inventory:\n"),
            message)
        lines = message.split('\n')[1:]
        self.assertEqual(
            [line.split("'")[1] for line in lines],
            ['Centre  •  block', 'Cutter', 'Front  •  block', 'Guide',
             'Rear  •  block'])
        self.assertTrue(lines[0].startswith(
            "  'Centre  •  block': MESH; renders; modifiers SUBSURF; "
            'bounds ('), lines[0])
        self.assertTrue(lines[1].startswith(
            "  'Cutter': MESH; does not render; no modifiers; bounds "
            '(-2.000, -32.000, -2.000)..(2.000, -28.000, 2.000)'), lines[1])
        self.assertEqual(lines[2],
                         "  'Front  •  block': MESH; renders; no modifiers; "
                         'bounds (-35.000, -5.000, -5.000)..'
                         '(-25.000, 5.000, 5.000)')
        self.assertEqual(lines[3], "  'Guide': CURVE; renders; no modifiers")

    @requires_blender
    def test_a_named_object_is_the_part(self):
        """Three classes over one file, their names holding double spaces
        and a bullet, each its own object where it sits."""
        front = self.built(parts.Front)
        top = self.built(parts.Top)
        rear = self.built(parts.Rear)

        np.testing.assert_allclose(front.mesh.centroid, [-30, 0, 0],
                                   atol=1e-6)
        np.testing.assert_allclose(top.mesh.centroid, [0, 0, 0], atol=1e-6)
        np.testing.assert_allclose(rear.mesh.centroid, [30, 0, 0], atol=1e-6)
        self.assertAlmostEqual(front.mesh.volume, 1000, places=6)
        self.assertAlmostEqual(rear.mesh.volume, 1000, places=6)
        self.assertEqual(len({front.stl_file, top.stl_file, rear.stl_file}),
                         3)

    @requires_blender
    def test_three_classes_over_one_file_are_three_artifacts(self):
        nodes = [parts.Front(), parts.Top(), parts.Rear()]

        self.assertEqual(len({node.uniq_id for node in nodes}), 3)
        self.assertEqual(len({node.stl_file for node in nodes}), 3)

    @requires_blender
    def test_a_named_object_that_does_not_render_is_still_found(self):
        node = self.built(parts.Cutter)

        self.assertAlmostEqual(node.mesh.volume, 64, places=6)
        np.testing.assert_allclose(node.mesh.centroid, [0, -30, 0],
                                   atol=1e-6)

    @requires_blender
    def test_an_unknown_name_lists_the_inventory(self):
        message = self.refused(parts.Unknown)

        self.assertTrue(message.startswith(
            f"Unknown: {master('trio.blend')} has no object named 'Roof'. "
            "Declare blend_object = '<name>' naming one object of this "
            'inventory:\n'), message)
        self.assertIn("  'Guide': CURVE; renders; no modifiers", message)

    @requires_blender
    def test_a_curve_is_refused_as_not_a_mesh(self):
        message = self.refused(parts.Rail)

        self.assertTrue(message.startswith(
            f"Rail: 'Guide' in {master('trio.blend')} is a CURVE object, not "
            'a mesh; BlenderNode reads mesh objects only. Convert it to a '
            'mesh in Blender, or name a mesh object of this inventory:\n'),
            message)
        self.assertIn("  'Front  •  block': MESH; renders;", message)

    @requires_blender
    def test_an_object_disabled_in_the_viewport_is_refused(self):
        """Blender evaluates nothing for it: its subdivision would be
        dropped and its bare cage handed over. The node refuses it rather
        than writing that cage."""
        message = self.refused(parts.Hidden)

        self.assertEqual(
            message,
            f"Hidden: 'Cube' in {master('hidden.blend')} is disabled in the "
            "viewport (its own switch, its collection's, or its collection "
            'excluded from the view layer), so Blender does not evaluate '
            'its modifiers. Enable it in the viewport and save the file.')

    @requires_blender
    def test_an_object_that_evaluates_to_nothing_is_refused(self):
        message = self.refused(parts.Nothing)

        self.assertEqual(
            message,
            f"Nothing: 'Nothing' in {master('empty.blend')} evaluates to no "
            'triangles.')

    @requires_blender
    def test_a_file_whose_mesh_does_not_render_asks_for_a_name(self):
        message = self.refused(parts.Unrendered)

        self.assertEqual(
            message,
            f'Unrendered: {master("nothing.blend")} holds no mesh object '
            "that renders. Declare blend_object = '<name>' naming one "
            'object of this inventory:\n'
            "  'Cube': MESH; does not render; no modifiers; bounds "
            '(-10.000, -10.000, -10.000)..(10.000, 10.000, 10.000)')


class EvaluationTest(BuildDirTestCase):
    """The part is the object as Blender evaluates it, in millimetres."""

    @requires_blender
    def test_a_millimetre_file_comes_through_unchanged(self):
        """The unit scale Blender stores for 0.001 counts as 0.001: every
        coordinate is Blender's, bit for bit, and the 20 mm cube measures
        20 mm."""
        node = parts.Block()
        result, vertices, triangles = node._evaluated()
        node.assemble()
        artifact = trimesh.load(node.stl_file, force='mesh', process=False)

        self.assertEqual(result['unit_system'], 'METRIC')
        self.assertEqual(result['scale_length'], 0.0010000000474974513)
        self.assertEqual(vertices.dtype, np.float32)
        np.testing.assert_array_equal(
            np.asarray(artifact.triangles, dtype=np.float32),
            vertices[triangles])
        np.testing.assert_array_equal(extents(node.mesh), [20, 20, 20])

    @requires_blender
    def test_a_file_in_metres_arrives_in_millimetres(self):
        node = self.built(parts.Metres)

        np.testing.assert_allclose(extents(node.mesh), [20, 20, 20],
                                   atol=1e-5)

    @requires_blender
    def test_an_imperial_file_in_feet_arrives_in_millimetres(self):
        node = self.built(parts.Feet)

        np.testing.assert_allclose(extents(node.mesh), [304.8] * 3,
                                   atol=1e-4)

    @requires_blender
    def test_a_file_without_units_is_read_as_millimetres(self):
        node = self.built(parts.Unitless)

        np.testing.assert_array_equal(extents(node.mesh), [20, 20, 20])

    @requires_blender
    def test_modifiers_are_applied_as_the_viewport_shows_them(self):
        """Viewport level 1, render level 2: the level-1 subdivision of a
        cube, 24 quads, not the level-2 one's 96."""
        node = self.built(parts.Top)

        self.assertEqual(len(node.mesh.faces), 48)
        self.assertEqual(len(node.mesh.vertices), 26)

    @requires_blender
    def test_a_mirrored_object_stays_a_closed_solid(self):
        node = self.built(parts.Mirrored)

        self.assertTrue(node.mesh.is_watertight)
        self.assertAlmostEqual(node.mesh.volume, 8000, places=6)
        np.testing.assert_allclose(node.mesh.bounds,
                                   [[20, -10, -10], [40, 10, 10]], atol=1e-9)


#: The measured float32 unit scales and the millimetres per Blender unit
#: each counts as (design.md Decision 4).
SCALES = (
    (0.0010000000474974513, 1.0),
    (0.009999999776482582, 10.0),
    (0.02539999969303608, 25.4),
    (0.30480000376701355, 304.8),
    (float(np.float32(0.1)), 100.0),
    (1.0, 1000.0),
    (float(np.float32(1e-6)), 0.001),
)


class UnitsAndPlacementTest(TestCase):
    """The rules of geometry the node applies to what Blender hands back,
    tested without Blender."""

    def test_the_unit_factor_counts_the_stored_scale_as_its_decimal(self):
        for stored, factor in SCALES:
            for system in ('METRIC', 'IMPERIAL'):
                with self.subTest(stored=stored, system=system):
                    self.assertEqual(
                        blender._millimetres_per_unit(system, stored), factor)

    def test_a_file_without_units_reads_no_scale(self):
        for stored, _factor in SCALES:
            with self.subTest(stored=stored):
                self.assertEqual(
                    blender._millimetres_per_unit('NONE', stored), 1.0)

    def test_the_placement_moves_and_scales_the_coordinates(self):
        vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]],
                            dtype=np.float32)
        triangles = np.array([[0, 1, 2]], dtype=np.int32)
        matrix = [1, 0, 0, 5, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]

        placed, faces = blender._placed(vertices, triangles, matrix, 10.0)

        np.testing.assert_array_equal(placed,
                                      [[50, 0, 0], [60, 0, 0], [50, 10, 0]])
        np.testing.assert_array_equal(faces, [[0, 1, 2]])

    def test_a_factor_of_one_and_no_placement_change_nothing(self):
        vertices = np.array([[0.1, 0.2, 0.3], [-512.00006, 7, 9],
                             [1e-7, 3, -4]], dtype=np.float32)
        triangles = np.array([[0, 1, 2]], dtype=np.int32)
        identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]

        placed, _faces = blender._placed(vertices, triangles, identity, 1.0)

        np.testing.assert_array_equal(placed.astype(np.float32), vertices)

    def test_a_negative_matrix_reverses_the_winding(self):
        """Mirrored by its placement, a closed mesh would point its faces
        inward and enclose a negative volume; the node reverses each
        triangle, as Blender's own export flips the normals."""
        cube = trimesh.creation.box((2, 2, 2))
        vertices = cube.vertices.astype(np.float32)
        triangles = cube.faces.astype(np.int32)
        mirror = [-1, 0, 0, 30, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]

        placed, faces = blender._placed(vertices, triangles, mirror, 1.0)
        mesh = trimesh.Trimesh(placed, faces)

        np.testing.assert_array_equal(faces, triangles[:, ::-1])
        self.assertTrue(mesh.is_watertight)
        self.assertAlmostEqual(mesh.volume, 8.0, places=9)
        np.testing.assert_allclose(mesh.centroid, [30, 0, 0], atol=1e-9)


#: A result as the worker writes it, for a file of three rendered parts, a
#: curve and a hidden cutter; each test replaces what it needs.
RECORDED = {
    'blender': '4.0.2',
    'unit_system': 'METRIC',
    'scale_length': 0.0010000000474974513,
    'python_not_run': False,
    'python_report': '',
    'inventory': [
        {'name': 'Centre  •  block', 'type': 'MESH', 'renders': True,
         'modifiers': ['SUBSURF', 'SOLIDIFY', 'BOOLEAN'],
         'bounds': [[-10, -10, -10], [10, 10, 10]]},
        {'name': 'Cutter', 'type': 'MESH', 'renders': False,
         'modifiers': [], 'bounds': [[-2, -32, -2], [2, -28, 2]]},
        {'name': 'Front  •  block', 'type': 'MESH', 'renders': True,
         'modifiers': [], 'bounds': [[-35, -5, -5], [-25, 5, 5]]},
        {'name': 'Guide', 'type': 'CURVE', 'renders': True,
         'modifiers': [], 'bounds': None},
    ],
    'outcome': 'part',
    'object': None,
    'object_type': None,
    'rendered': 2,
    'matrix': [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    'vertices': 8,
    'triangles': 12,
}

#: The inventory of `RECORDED`, as every refusal that carries one lists
#: it, written out independently of the node.
INVENTORY = (
    "  'Centre  •  block': MESH; renders; modifiers SUBSURF, SOLIDIFY, "
    'BOOLEAN; bounds (-10.000, -10.000, -10.000)..(10.000, 10.000, 10.000)\n'
    "  'Cutter': MESH; does not render; no modifiers; bounds "
    '(-2.000, -32.000, -2.000)..(2.000, -28.000, 2.000)\n'
    "  'Front  •  block': MESH; renders; no modifiers; bounds "
    '(-35.000, -5.000, -5.000)..(-25.000, 5.000, 5.000)\n'
    "  'Guide': CURVE; renders; no modifiers")


class WordingTest(BuildDirTestCase):
    """Every refusal of a file's content, in its words (design.md Decisions
    5 and 8), from a recorded result: no Blender."""

    def judged(self, **changes):
        node = parts.Placeholder()
        with self.assertRaises(ValueError) as raised:
            node._judge({**RECORDED, **changes})
        return str(raised.exception)

    def test_several_rendered_parts_ask_which_one(self):
        self.assertEqual(
            self.judged(outcome='several', rendered=3),
            f'Placeholder: {PLACEHOLDER} holds 3 mesh objects that render, '
            'so Placeholder must say which one it is. Declare blend_object '
            "= '<name>' naming one object of this inventory:\n" + INVENTORY)

    def test_no_rendered_part_asks_for_a_name(self):
        self.assertEqual(
            self.judged(outcome='none', rendered=0),
            f'Placeholder: {PLACEHOLDER} holds no mesh object that renders. '
            "Declare blend_object = '<name>' naming one object of this "
            'inventory:\n' + INVENTORY)

    def test_an_unknown_name_is_named(self):
        self.assertEqual(
            self.judged(outcome='unknown', object='Roof'),
            f"Placeholder: {PLACEHOLDER} has no object named 'Roof'. "
            "Declare blend_object = '<name>' naming one object of this "
            'inventory:\n' + INVENTORY)

    def test_an_object_that_is_not_a_mesh_is_named_with_its_type(self):
        self.assertEqual(
            self.judged(outcome='not_mesh', object='Guide',
                        object_type='CURVE'),
            f"Placeholder: 'Guide' in {PLACEHOLDER} is a CURVE object, not "
            'a mesh; BlenderNode reads mesh objects only. Convert it to a '
            'mesh in Blender, or name a mesh object of this inventory:\n'
            + INVENTORY)

    def test_an_object_blender_does_not_evaluate_is_refused(self):
        self.assertEqual(
            self.judged(outcome='not_evaluated', object='Cutter'),
            f"Placeholder: 'Cutter' in {PLACEHOLDER} is disabled in the "
            "viewport (its own switch, its collection's, or its collection "
            'excluded from the view layer), so Blender does not evaluate '
            'its modifiers. Enable it in the viewport and save the file.')

    def test_python_blender_did_not_run_is_refused_first(self):
        """Judged before the selection: whatever the selection found, a
        file whose Python Blender did not run is refused."""
        report = "Driver 'bpy.context.scene.frame_current * 2'"
        self.assertEqual(
            self.judged(python_not_run=True, python_report=report,
                        outcome='several', rendered=3),
            f'Placeholder: {PLACEHOLDER} carries Python that Blender did not '
            f'run (Blender reports {report}), so the part could differ from '
            'what Blender shows its author. BlenderNode never runs a '
            "file's Python: remove the script, or rewrite the driver as an "
            'expression Blender evaluates without Python, and save the '
            'file.')

    def test_a_part_is_admitted(self):
        node = parts.Placeholder()

        self.assertIsNone(node._judge({**RECORDED, 'object': 'Cutter'}))


class BlenderProgramTest(BuildDirTestCase):
    """Blender is an external program found as `blender` on PATH, run only
    to produce the artifact, and every failure of it is refused."""

    def test_building_without_blender_names_what_to_install(self):
        self.without_blender()

        message = self.refused(parts.Placeholder, RuntimeError)

        self.assertEqual(
            message,
            f'Placeholder: its part is read from {PLACEHOLDER} by Blender, '
            "and no 'blender' command was found on PATH. Install Blender "
            '(this node is measured with Blender 4.0.2) and put its '
            "'blender' command on PATH.")

    def test_a_failing_blender_is_reported_with_its_output(self):
        self.stand_in('''
            import sys
            print('Read blend: the stand-in reads nothing')
            print('Error: the stand-in cannot read this file', file=sys.stderr)
            sys.exit(1)
            ''')

        message = self.refused(parts.Placeholder, RuntimeError)

        self.assertTrue(message.startswith(
            f'Placeholder: Blender could not read {PLACEHOLDER} (exit status '
            '1). Its last output:\n'), message)
        self.assertIn('Error: the stand-in cannot read this file', message)
        self.assertIn('Read blend: the stand-in reads nothing', message)

    def test_a_blender_that_does_not_finish_is_stopped(self):
        self.stand_in('''
            import time
            time.sleep(60)
            ''')
        started = time.monotonic()

        with patch.object(blender, '_TIMEOUT_SECONDS', 0.5):
            message = self.refused(parts.Placeholder, RuntimeError)

        self.assertLess(time.monotonic() - started, 30)
        self.assertEqual(
            message,
            f'Placeholder: Blender did not finish reading {PLACEHOLDER} '
            'within 0.5 seconds and was stopped.')

    def test_blender_runs_in_the_background_on_one_thread_with_scripts_off(
            self):
        """The command of design.md Decision 8, recorded by a stand-in that
        writes no result, which is itself refused as a failure."""
        directory = self.stand_in('''
            import json, os, sys
            record = os.path.join(os.path.dirname(sys.argv[0]), 'argv.json')
            with open(record, 'w') as stream:
                json.dump([sys.argv[1:], os.getcwd()], stream)
            ''')

        message = self.refused(parts.Placeholder, RuntimeError)

        self.assertIn('(exit status 0)', message)
        with open(os.path.join(directory, 'argv.json')) as stream:
            arguments, working = json.load(stream)
        worker = arguments[8]
        self.assertEqual(arguments[:8], [
            '--background', '--threads', '1', '--factory-startup',
            '--disable-autoexec', '--python-exit-code', '1', '--python'])
        self.assertEqual(arguments[9], '--')
        self.assertEqual(len(arguments), 11)
        self.assertTrue(worker.endswith(
            os.path.join('machinome', 'node', 'blender', 'worker.py')),
            worker)
        self.assertTrue(os.path.isfile(worker))
        self.assertEqual(os.path.dirname(arguments[10]), working)
        self.assertTrue(os.path.basename(working).startswith(
            'machinome-blender-'), working)
        self.assertFalse(os.path.exists(working))

    @requires_blender
    def test_python_in_the_file_does_not_run(self):
        marker = master('with_script.ran')
        self.assertFalse(os.path.exists(marker))

        message = self.refused(parts.Scripted)

        self.assertFalse(os.path.exists(marker))
        self.assertEqual(
            message,
            f'Scripted: {master("with_script.blend")} carries Python that '
            "Blender did not run (Blender reports Text 'on_load.py'), so the "
            'part could differ from what Blender shows its author. '
            "BlenderNode never runs a file's Python: remove the script, or "
            'rewrite the driver as an expression Blender evaluates without '
            'Python, and save the file.')

    @requires_blender
    def test_a_driver_that_needs_python_refuses_the_part(self):
        message = self.refused(parts.Driven)

        self.assertIn(
            f'Driven: {master("driven.blend")} carries Python that Blender '
            "did not run (Blender reports Driver "
            "'bpy.context.scene.frame_current * 2'), so the part could "
            'differ from what Blender shows its author.', message)

    @requires_blender
    def test_a_driver_blender_evaluates_without_python_is_applied(self):
        """Stored at level 0, driven to 2 by the scene's frame, 1: the
        level-2 subdivision of a cube, 96 quads."""
        node = self.built(parts.SimplyDriven)

        self.assertEqual(len(node.mesh.faces), 192)
        self.assertEqual(len(node.mesh.vertices), 98)

    @requires_blender
    def test_rebuilding_gives_the_same_part(self):
        """Blender runs for both builds: the reading is forgotten between
        them, or the second would be the first's reading again."""
        spy = self.spied()
        node = self.built(parts.Wing)
        first = trimesh.load(node.stl_file, force='mesh', process=False)
        os.remove(node.stl_file)
        forget_readings()

        again = self.built(parts.Wing)
        second = trimesh.load(again.stl_file, force='mesh', process=False)

        self.assertEqual(self.blender_starts(spy), 2)
        self.assertEqual(again.stl_file, node.stl_file)
        np.testing.assert_array_equal(second.vertices, first.vertices)
        np.testing.assert_array_equal(second.faces, first.faces)


class ArtifactTest(BuildDirTestCase):
    """The node owns its artifact, produced only when it is stale."""

    @requires_blender
    def test_a_current_artifact_runs_no_blender(self):
        self.built(parts.Wing)

        second = parts.Wing()
        with patch('subprocess.run', refuse):
            presented = second.present(second.render())

        self.assertIn(second.local_stl, str(presented))
        self.assertTrue(second._up_to_date(second.stl_file))

    @requires_blender
    def test_editing_the_master_rebuilds_the_part(self):
        """`edited.blend` is this test's own: rewritten larger, the part is
        stale and the next build writes the larger one. The next session
        writes it again."""
        built = self.built(parts.Edited)
        np.testing.assert_allclose(extents(built.mesh), [10, 10, 10])

        write_edited(30)
        future = time.time() + 10
        os.utime(master('edited.blend'), (future, future))

        self.assertFalse(parts.Edited()._up_to_date(built.stl_file))
        rebuilt = self.built(parts.Edited)
        np.testing.assert_allclose(extents(rebuilt.mesh), [30, 30, 30])

    @requires_blender
    def test_editing_the_wrapper_rebuilds_the_part(self):
        self.keep_times(PARTS_MODULE)
        built = self.built(parts.Wing)
        self.assertTrue(built._up_to_date(built.stl_file))

        edit_source(self, PARTS_MODULE)
        future = time.time() + 10
        os.utime(PARTS_MODULE, (future, future))

        self.assertFalse(parts.Wing()._up_to_date(built.stl_file))

    @requires_blender
    def test_touching_the_master_does_not_rebuild_the_part(self):
        self.keep_times(master('single.blend'))
        built = self.built(parts.Wing)

        future = time.time() + 10
        os.utime(master('single.blend'), (future, future))

        again = parts.Wing()
        with patch('subprocess.run', refuse):
            again.assemble()
        self.assertTrue(again._up_to_date(built.stl_file))

    @requires_blender
    def test_a_handed_pair_is_two_artifacts(self):
        right = self.built(handed.Skin)
        left = self.built(handed.Skin, left=True)

        self.assertNotEqual(right.uniq_id, left.uniq_id)
        self.assertNotEqual(right.stl_file, left.stl_file)
        mirrored = right.mesh.copy().apply_transform(parts.MIRROR_Y)
        np.testing.assert_allclose(left.mesh.bounds, mirrored.bounds,
                                   atol=1e-9)
        self.assertAlmostEqual(left.mesh.volume, right.mesh.volume, places=6)
        self.assertTrue(left.mesh.is_watertight)

    @requires_blender
    def test_the_tracked_sources_are_the_master_and_the_wrapper(self):
        node = parts.Wing()

        self.assertEqual(os.path.realpath(node.src), master('single.blend'))
        self.assertIn(PARTS_MODULE, realpaths(node))
        self.assertIn(master('single.blend'), realpaths(node))

    @requires_blender
    def test_the_artifact_is_written_in_binary(self):
        node = self.built(parts.Wing)

        with open(node.stl_file, 'rb') as stream:
            head = stream.read(5)
        faces = len(trimesh.load(node.stl_file, force='mesh').faces)

        self.assertNotEqual(head, b'solid')
        self.assertEqual(os.path.getsize(node.stl_file), 84 + 50 * faces)


class GateAndHookTest(BuildDirTestCase):
    """The watertight gate and the adjust hook are the STL leaf's."""

    @requires_blender
    def test_an_open_mesh_is_refused(self):
        message = self.refused(parts.Sheet)

        self.assertEqual(
            message,
            f"Sheet: 'Sheet' in {master('open.blend')} is not watertight -- "
            '4 open edges leave the surface unclosed, so the mesh encloses '
            'no solid. Repair the mesh, or declare `require_watertight = '
            'False` on Sheet to admit it knowingly.')

    @requires_blender
    def test_the_escape_hatch_admits_an_open_mesh(self):
        node = self.built(parts.AdmittedSheet)

        self.assertEqual(len(node.mesh.faces), 2)
        self.assertFalse(node.mesh.is_watertight)
        np.testing.assert_allclose(extents(node.mesh), [20, 20, 0])

    @requires_blender
    def test_a_correction_reaches_the_artifact(self):
        plain = self.built(parts.Wing)
        corrected = self.built(parts.MirroredWing)

        on_disk = trimesh.load(corrected.stl_file, force='mesh')
        mirrored = plain.mesh.copy().apply_transform(parts.MIRROR_Y)
        np.testing.assert_allclose(on_disk.bounds, mirrored.bounds,
                                   atol=1e-5)
        self.assertTrue(on_disk.is_watertight)
        self.assertGreater(on_disk.volume, 0)

    def test_the_admission_flag_stays_out_of_artifact_identity(self):
        strict = parts.Placeholder()
        with patch.object(parts.Placeholder, 'require_watertight', False):
            lenient = parts.Placeholder()

        self.assertEqual(strict.uniq_id, lenient.uniq_id)
        self.assertEqual(strict.stl_file, lenient.stl_file)

    def test_the_node_offers_no_scale_unit_recentering_or_axis(self):
        for name in ('scale', 'units', 'unit', 'recenter', 'axis',
                     'up_axis', 'forward_axis'):
            with self.subTest(name=name):
                self.assertFalse(hasattr(BlenderNode, name))


class MeshOnlyTest(BuildDirTestCase):
    """A Blender part is a mesh."""

    def test_the_node_does_not_declare_brep(self):
        self.assertFalse(object.__new__(BlenderNode).brep)

    def test_it_exposes_no_shape(self):
        with self.assertRaises(RuntimeError):
            parts.Placeholder().shape()

    @requires_blender
    def test_a_project_of_blender_parts_builds_without_openscad(self):
        real_which = shutil.which

        def which(name, *args, **kwargs):
            if name == 'openscad':
                return None
            return real_which(name, *args, **kwargs)

        openscad_binary.cache_clear()
        self.addCleanup(openscad_binary.cache_clear)
        with patch('shutil.which', side_effect=which), \
                patch('machinome.node.openscad.leaf.Popen',
                      side_effect=AssertionError('OpenSCAD was started')):
            node = parts.Shelf()
            node.build_stls()

        for child in node.children:
            with self.subTest(child=child.name):
                self.assertTrue(os.path.exists(child.stl_file))
                self.assertTrue(child._up_to_date(child.stl_file))


def inventory_entry(name, type_='MESH', renders=True, modifiers=(),
                    bounds=None):
    return {'name': name, 'type': type_, 'renders': renders,
            'modifiers': list(modifiers), 'bounds': bounds}


class SelectionRuleTest(TestCase):
    """The selection rule, the node's own since one run reads a file for
    all its parts: applied to a recorded inventory, no Blender."""

    def select(self, name, inventory=None):
        if inventory is None:
            inventory = RECORDED['inventory']
        return blender._select(inventory, name)

    def test_the_one_mesh_that_renders_is_the_part(self):
        inventory = [entry for entry in RECORDED['inventory']
                     if entry['name'] != 'Front  •  block']

        entry, outcome, rendered = self.select(None, inventory)

        self.assertEqual((entry['name'], outcome, rendered),
                         ('Centre  •  block', 'part', 1))

    def test_several_meshes_that_render_are_counted(self):
        self.assertEqual(self.select(None), (None, 'several', 2))

    def test_no_mesh_that_renders_is_none(self):
        inventory = [entry for entry in RECORDED['inventory']
                     if not entry['name'].endswith('block')]

        self.assertEqual(self.select(None, inventory), (None, 'none', 0))

    def test_an_unknown_name_is_unknown(self):
        self.assertEqual(self.select('Roof'), (None, 'unknown', 2))

    def test_a_curve_is_not_a_mesh(self):
        entry, outcome, rendered = self.select('Guide')

        self.assertEqual((entry['name'], entry['type'], outcome, rendered),
                         ('Guide', 'CURVE', 'not_mesh', 2))

    def test_a_named_mesh_that_does_not_render_is_the_part(self):
        entry, outcome, rendered = self.select('Cutter')

        self.assertEqual((entry['name'], entry['renders'], outcome, rendered),
                         ('Cutter', False, 'part', 2))

    def test_names_are_compared_exactly(self):
        self.assertEqual(self.select('Front • block'),
                         (None, 'unknown', 2))


#: Where each object of the stand-in's file sits, its cube 10 mm on a side
#: (20 mm once the file is rewritten "larger").
PLACES = {
    'Centre  •  block': (0, 0, 0),
    'Cutter': (0, -30, 0),
    'Front  •  block': (-30, 0, 0),
    'Rear  •  block': (30, 0, 0),
}

#: A `blender` that answers as the worker does, over any file: it counts
#: its starts in `starts` beside itself (one line per start, the object
#: its request names), reads what `reading.json` beside itself says the
#: file holds, and writes a reading in the worker's format -- the object
#: the request names and every mesh that renders, each a cube where
#: `PLACES` puts it, `<k>.f32` and `<k>.i32` for the k-th object read.
#: `reading.json` may make an object not evaluated, empty, or raise when
#: read (into `unread`, or exit 1 when it is the requested one), report
#: Python not run, or fail given starts; and it may hang an object on a
#: skeleton, or make its reading at rest raise. No object has a material
#: slot, the file holds no material, and the fresh Principled BSDF it
#: reports has no input (OpenSpec changes `read-a-blend-parts-surface` and
#: `pose-a-figure-by-its-bones`).
STAND_IN = '''
    import json, os, sys
    from array import array
    here = os.path.dirname(os.path.abspath(sys.argv[0]))
    with open(os.path.join(here, 'reading.json')) as stream:
        spec = json.load(stream)
    with open(sys.argv[sys.argv.index('--') + 1]) as stream:
        request = json.load(stream)
    with open(os.path.join(here, 'starts'), 'a') as stream:
        stream.write(json.dumps(request['object']) + '\\n')
    with open(os.path.join(here, 'starts')) as stream:
        start = len(stream.readlines())
    if start in spec['failing_starts']:
        print(f'Error: the stand-in fails its start {start}', file=sys.stderr)
        sys.exit(1)
    with open(request['source'], 'rb') as stream:
        size = 20 if b'larger' in stream.read() else 10
    wanted = sorted(entry['name'] for entry in spec['inventory']
                    if entry['type'] == 'MESH'
                    and (entry['renders'] or entry['name'] == request['object']))
    objects, unread, at_rest = [], [], {}
    for name in wanted:
        if name in spec['raising']:
            if name == request['object']:
                print(f'Error: reading {name!r} raised', file=sys.stderr)
                sys.exit(1)
            unread.append(name)
            continue
        k = len(objects)
        if name in spec['not_evaluated']:
            objects.append({'name': name, 'evaluated': False, 'matrix': None,
                            'vertices': 0, 'triangles': 0, 'materials': []})
            continue
        empty = name in spec['empty']
        vertices = array('f', [] if empty else
                         [size * value for value in spec['cube_vertices']])
        triangles = array('i', [] if empty else spec['cube_triangles'])
        for suffix, values in (('f32', vertices), ('i32', triangles)):
            with open(os.path.join(request['output'], f'{k}.{suffix}'),
                      'wb') as stream:
                values.tofile(stream)
        x, y, z = spec['places'][name]
        objects.append({'name': name, 'evaluated': True,
                        'matrix': [1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z,
                                   0, 0, 0, 1],
                        'vertices': len(vertices) // 3,
                        'triangles': len(triangles) // 3,
                        'materials': []})
        if name in spec['raising_at_rest']:
            at_rest[name] = {'error': 'RuntimeError: no reading at rest'}
        elif name in spec['hung']:
            # At rest it stands 100 higher, all of it on one bone.
            count = len(vertices) // 3
            for suffix, values in (
                    ('rest.f32', vertices), ('rest.i32', triangles),
                    ('normals.f32', array('f', [0, 0, 1] * len(triangles))),
                    ('counts.i32', array('i', [1] * count)),
                    ('groups.i32', array('i', [0] * count)),
                    ('weights.f32', array('f', [1] * count))):
                with open(os.path.join(request['output'], f'{k}.{suffix}'),
                          'wb') as stream:
                    values.tofile(stream)
            at_rest[name] = {
                'matrix': [1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z + 100,
                           0, 0, 0, 1],
                'vertices': count, 'triangles': len(triangles) // 3,
                'armature': 'Skeleton',
                'armature_matrix': [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0,
                                    0, 0, 0, 1],
                'bones': [{'name': 'hip', 'parent': None, 'head': [0, 0, 0],
                           'deform': True, 'segments': 1,
                           'envelope_multiply': False}],
                'groups': ['hip'],
                'modifiers': [{'name': 'Armature', 'type': 'ARMATURE',
                               'viewport': True, 'armature': 'Skeleton',
                               'preserve_volume': False,
                               'multi_modifier': False, 'vertex_group': '',
                               'vertex_groups': True}]}
    report = spec['python_report']
    with open(os.path.join(request['output'], 'result.json'), 'w') as stream:
        json.dump({'blender': '4.0.2', 'unit_system': 'METRIC',
                   'scale_length': 0.0010000000474974513,
                   'python_not_run': bool(report), 'python_report': report,
                   'inventory': spec['inventory'], 'objects': objects,
                   'unread': unread, 'at_rest': at_rest, 'materials': {},
                   'principled': {'inputs': []}}, stream)
    '''


class SharedReadingTest(BuildDirTestCase):
    """The stale parts of one file built together share one run of Blender
    (design.md Decision 6), counted without Blender by a stand-in that
    answers in the worker's format over `placeholder.blend`."""

    def recording_blender(self, failing_starts=(), raising=(),
                          not_evaluated=(), empty=(), python_report='',
                          hung=(), raising_at_rest=()):
        directory = self.stand_in(STAND_IN)
        cube = trimesh.creation.box((1, 1, 1))
        inventory = [
            inventory_entry(name, renders=name != 'Cutter', bounds=[
                [value - 5 for value in place],
                [value + 5 for value in place]])
            for name, place in sorted(PLACES.items())]
        inventory.append(inventory_entry('Guide', type_='CURVE'))
        with open(os.path.join(directory, 'reading.json'), 'w') as stream:
            json.dump({
                'inventory': sorted(inventory, key=lambda e: e['name']),
                'places': PLACES,
                'cube_vertices': [float(value) for value in
                                  cube.vertices.reshape(-1)],
                'cube_triangles': [int(value) for value in
                                   cube.faces.reshape(-1)],
                'failing_starts': list(failing_starts),
                'raising': list(raising),
                'not_evaluated': list(not_evaluated),
                'empty': list(empty),
                'hung': list(hung),
                'raising_at_rest': list(raising_at_rest),
                'python_report': python_report}, stream)
        self.starts_file = os.path.join(directory, 'starts')
        return directory

    def starts(self):
        """The object each start's request named, in order."""
        if not os.path.exists(self.starts_file):
            return []
        with open(self.starts_file) as stream:
            return [json.loads(line) for line in stream]

    def assertCube(self, node, name, side=10):
        np.testing.assert_allclose(node.mesh.centroid, PLACES[name],
                                   atol=1e-9)
        self.assertAlmostEqual(node.mesh.volume, side ** 3, places=6)
        self.assertTrue(node.mesh.is_watertight)

    def test_several_stale_parts_of_one_file_start_blender_once(self):
        self.recording_blender()

        shelf = parts.PlaceholderShelf()
        shelf.build_stls()

        self.assertEqual(len(self.starts()), 1, self.starts())
        built = {type(child).__name__: child for child in shelf.children}
        self.assertCube(built['PlaceholderFront'], 'Front  •  block')
        self.assertCube(built['PlaceholderCentre'], 'Centre  •  block')
        self.assertCube(built['PlaceholderRear'], 'Rear  •  block')
        self.assertEqual(len({child.stl_file for child in shelf.children}),
                         3)

    def test_a_named_object_that_does_not_render_needs_one_more_run(self):
        self.recording_blender()
        parts.PlaceholderShelf().build_stls()

        cutter = self.built(parts.PlaceholderCutter)

        starts = self.starts()
        self.assertEqual(len(starts), 2, starts)
        self.assertEqual(starts[1], 'Cutter')
        self.assertCube(cutter, 'Cutter')

    def test_an_object_not_evaluated_refuses_its_own_part_only(self):
        self.recording_blender(not_evaluated=['Front  •  block'])

        message = self.refused(parts.PlaceholderFront)
        centre = self.built(parts.PlaceholderCentre)

        self.assertEqual(
            message,
            f"PlaceholderFront: 'Front  •  block' in {PLACEHOLDER} is "
            "disabled in the viewport (its own switch, its collection's, or "
            'its collection excluded from the view layer), so Blender does '
            'not evaluate its modifiers. Enable it in the viewport and save '
            'the file.')
        self.assertCube(centre, 'Centre  •  block')
        self.assertEqual(len(self.starts()), 1, self.starts())

    def test_an_object_with_no_triangles_refuses_its_own_part_only(self):
        self.recording_blender(empty=['Rear  •  block'])

        message = self.refused(parts.PlaceholderRear)
        front = self.built(parts.PlaceholderFront)

        self.assertEqual(
            message,
            f"PlaceholderRear: 'Rear  •  block' in {PLACEHOLDER} evaluates "
            'to no triangles.')
        self.assertCube(front, 'Front  •  block')
        self.assertEqual(len(self.starts()), 1, self.starts())

    def test_python_blender_did_not_run_refuses_every_part_of_the_file(self):
        report = "Driver 'bpy.context.scene.frame_current * 2'"
        self.recording_blender(python_report=report)

        for NodeClass in (parts.PlaceholderFront, parts.PlaceholderCentre):
            with self.subTest(node=NodeClass.__name__):
                message = self.refused(NodeClass)
                self.assertEqual(
                    message,
                    f'{NodeClass.__name__}: {PLACEHOLDER} carries Python '
                    f'that Blender did not run (Blender reports {report}), '
                    'so the part could differ from what Blender shows its '
                    "author. BlenderNode never runs a file's Python: remove "
                    'the script, or rewrite the driver as an expression '
                    'Blender evaluates without Python, and save the file.')

        self.assertEqual(len(self.starts()), 1, self.starts())

    def test_an_object_whose_reading_raised_gets_its_own_run(self):
        """The run reading the file for another part could not read it;
        that part builds, and this one starts a run of its own, which
        fails in the failure's own words."""
        self.recording_blender(raising=['Rear  •  block'])

        front = self.built(parts.PlaceholderFront)
        message = self.refused(parts.PlaceholderRear, RuntimeError)

        self.assertCube(front, 'Front  •  block')
        starts = self.starts()
        self.assertEqual(starts, ['Front  •  block', 'Rear  •  block'])
        self.assertTrue(message.startswith(
            f'PlaceholderRear: Blender could not read {PLACEHOLDER} (exit '
            'status 1). Its last output:\n'), message)
        self.assertIn("Error: reading 'Rear  •  block' raised", message)

    def test_a_failed_run_is_not_reused(self):
        self.recording_blender(failing_starts=[1])

        message = self.refused(parts.PlaceholderFront, RuntimeError)
        centre = self.built(parts.PlaceholderCentre)

        self.assertTrue(message.startswith(
            f'PlaceholderFront: Blender could not read {PLACEHOLDER} (exit '
            'status 1). Its last output:\n'), message)
        self.assertIn('Error: the stand-in fails its start 1', message)
        self.assertCube(centre, 'Centre  •  block')
        self.assertEqual(len(self.starts()), 2, self.starts())

    def test_a_changed_file_is_read_again(self):
        with open(PLACEHOLDER, 'rb') as stream:
            original = stream.read()

        def restore():
            with open(PLACEHOLDER, 'wb') as stream:
                stream.write(original)

        self.addCleanup(restore)
        self.recording_blender()
        front = self.built(parts.PlaceholderFront)

        with open(PLACEHOLDER, 'wb') as stream:
            stream.write(b'not a Blender file either, and larger\n')
        centre = self.built(parts.PlaceholderCentre)

        self.assertCube(front, 'Front  •  block')
        self.assertCube(centre, 'Centre  •  block', side=20)
        self.assertEqual(len(self.starts()), 2, self.starts())


    def figure(self, *part_classes):
        """A figure of one part of each class, named for it."""
        class Figure(blender.FigureNode):
            for each in part_classes:
                locals()[each.__name__.lower()] = each()
            del each

        return Figure()

    def test_a_figure_and_a_rigid_part_of_one_object_share_a_run(self):
        """The figure's part stands at rest, the rigid one as the file
        does, each with its own artifact."""
        name = 'Front  •  block'
        self.recording_blender(hung=[name])

        figure = self.figure(parts.PlaceholderFront)
        figure.build_stls()
        rigid = self.built(parts.PlaceholderFront)

        self.assertEqual(len(self.starts()), 1, self.starts())
        self.assertCube(rigid, name)
        np.testing.assert_allclose(
            figure.placeholderfront.mesh.centroid,
            np.add(PLACES[name], (0, 0, 100)), atol=1e-6)
        kept = [entry for _, _, names in os.walk(self.directory.name)
                for entry in names]
        self.assertEqual(sum(entry.endswith('.stl') for entry in kept), 1)
        self.assertEqual(sum(entry.endswith('.skin') for entry in kept), 1)

    def test_a_figures_object_that_does_not_render_is_read_at_rest_too(self):
        self.recording_blender(hung=['Cutter'])
        self.built(parts.PlaceholderFront)

        figure = self.figure(parts.PlaceholderCutter)
        figure.build_stls()

        self.assertEqual(len(self.starts()), 2, self.starts())
        np.testing.assert_allclose(figure.placeholdercutter.mesh.centroid,
                                   np.add(PLACES['Cutter'], (0, 0, 100)),
                                   atol=1e-6)

    def test_a_reading_at_rest_that_raised_fails_only_a_figure(self):
        name = 'Front  •  block'
        self.recording_blender(raising_at_rest=[name])

        with self.assertRaises(ValueError) as raised:
            self.figure(parts.PlaceholderFront).build_stls()
        rigid = self.built(parts.PlaceholderFront)

        for word in ('placeholderfront', repr(name), 'rest position',
                     'RuntimeError: no reading at rest'):
            self.assertIn(word, str(raised.exception))
        self.assertCube(rigid, name)
        self.assertEqual(len(self.starts()), 1, self.starts())

    def test_an_object_on_no_skeleton_is_refused_by_a_figure_only(self):
        self.recording_blender()

        with self.assertRaises(ValueError) as raised:
            self.figure(parts.PlaceholderFront).build_stls()

        self.assertIn('no Armature modifier', str(raised.exception))
        self.assertCube(self.built(parts.PlaceholderFront),
                        'Front  •  block')


class SharedReadingWithBlenderTest(BuildDirTestCase):
    """The same, with Blender: its starts counted by a spy around
    `subprocess.run` that calls the real one."""

    @requires_blender
    def test_the_parts_of_one_file_built_together_start_blender_once(self):
        spy = self.spied()

        trio = parts.Trio()
        trio.build_stls()

        self.assertEqual(self.blender_starts(spy), 1)
        built = {type(child).__name__: child for child in trio.children}
        np.testing.assert_allclose(built['Front'].mesh.centroid, [-30, 0, 0],
                                   atol=1e-6)
        np.testing.assert_allclose(built['Top'].mesh.centroid, [0, 0, 0],
                                   atol=1e-6)
        np.testing.assert_allclose(built['Rear'].mesh.centroid, [30, 0, 0],
                                   atol=1e-6)

        cutter = self.built(parts.Cutter)

        self.assertLessEqual(self.blender_starts(spy), 2)
        self.assertAlmostEqual(cutter.mesh.volume, 64, places=6)
        np.testing.assert_allclose(cutter.mesh.centroid, [0, -30, 0],
                                   atol=1e-6)

    @requires_blender
    def test_a_part_built_with_others_is_the_part_built_alone(self):
        spy = self.spied()
        trio = parts.Trio()
        trio.build_stls()
        top = next(child for child in trio.children
                   if type(child).__name__ == 'Top')
        first = trimesh.load(top.stl_file, force='mesh', process=False)
        self.assertEqual(self.blender_starts(spy), 1)

        os.remove(top.stl_file)
        forget_readings()
        alone = self.built(parts.Top)
        second = trimesh.load(alone.stl_file, force='mesh', process=False)

        self.assertEqual(self.blender_starts(spy), 2)
        self.assertEqual(alone.stl_file, top.stl_file)
        np.testing.assert_array_equal(second.vertices, first.vertices)
        np.testing.assert_array_equal(second.faces, first.faces)

    @requires_blender
    def test_one_class_choosing_its_object_per_instance(self):
        """One class declaring the file, its constructor taking the
        object's name: two instances are two artifacts, each its own
        object, read in one run."""
        spy = self.spied()

        front = parts.Panel('Front  •  block')
        front.assemble()
        rear = parts.Panel('Rear  •  block')
        rear.assemble()

        self.assertEqual(self.blender_starts(spy), 1)
        self.assertNotEqual(front.stl_file, rear.stl_file)
        np.testing.assert_allclose(front.mesh.centroid, [-30, 0, 0],
                                   atol=1e-6)
        np.testing.assert_allclose(rear.mesh.centroid, [30, 0, 0], atol=1e-6)
