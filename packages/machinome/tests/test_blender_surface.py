# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A Blender part shows the surface its object has in the file (OpenSpec
change `read-a-blend-parts-surface`, capability `blend-import`).

The originating project is the Pobeda car (`pobeda-car-1955`, in the
catalogue's `engines-reconstruction` repository), whose 227 coachwork
panels each carry one material in its Blender master and say it again in
Python. The tests that read a file need Blender and skip where there is
none; the rules of keeping, currency and wording are also held without it,
by a stand-in `blender` that answers in the worker's format over
`placeholder.blend` and counts its starts. The fixtures are written by
Blender from `tests/blend_fixtures.py` once per session (design.md
Decision 8).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from unittest import TestCase
from unittest.mock import patch

import trimesh

from machinome.core.serializer import serialize_node

import machinome.node.blender as blender
from machinome.node.blender import BlenderNode

from .blend_project import parts, surfaces
from .blender_support import (PROJECT, requires_blender, write_fixtures,
                              write_painted)
from .test_blender_node import (CONSTRUCT_WITHOUT_BLENDER, MODEL,
                                PLACEHOLDER, BuildDirTestCase, refuse)

SURFACES = os.path.join(PROJECT, 'surfaces.blend')
PAINTED_FILE = os.path.join(PROJECT, 'painted.blend')

#: The ten fields of a surface the node keeps, in `SurfaceMaterial`'s
#: order.
FIELDS = ('name', 'base_color', 'metallic', 'roughness',
          'transmission_weight', 'coat_weight', 'coat_roughness',
          'sheen_weight', 'sheen_roughness', 'sheen_tint')

#: What the car's Baltic blue reads as, as a `SurfaceMaterial`'s fields
#: after its name.
PAINTED = {'base_color': '#5288a4', 'metallic': 0.15, 'roughness': 0.27,
           'transmission_weight': 0.0, 'coat_weight': 0.5,
           'coat_roughness': 0.03, 'sheen_weight': 0.0,
           'sheen_roughness': 0.5, 'sheen_tint': '#ffffff'}

#: The look the document publishes for it.
LACQUER_LOOK = {'base_color': '#5288a4', 'metallic': 0.15,
                'roughness': 0.27, 'transmission_weight': 0.0,
                'coat_weight': 0.5, 'coat_roughness': 0.03}


def setUpModule():
    with open(PLACEHOLDER, 'wb') as stream:
        stream.write(b'not a Blender file\n')
    write_fixtures()


def to_srgb(linear):
    """One linear channel as a level of 0 to 255, by the sRGB curve of IEC
    61966-2-1, written independently of the framework's code."""
    c = 12.92 * linear if linear <= 0.0031308 \
        else 1.055 * linear ** (1 / 2.4) - 0.055
    return min(255, max(0, round(c * 255)))


def hex_of(*linear):
    return '#' + ''.join(f'{to_srgb(value):02x}' for value in linear)


def surface(name, **fields):
    from machinome.material import SurfaceMaterial
    return SurfaceMaterial(name, **fields)


def own(node):
    """The node's own `color` as the document publishes it."""
    return serialize_node(node, lambda leaf: leaf.name)['color']


def kept_path(node):
    return f'{node.basepath}.surface.json'


def forget_kept():
    """Empty the kept surfaces the node keeps for this process, as if a new
    build process had started. A node that keeps none has none to empty."""
    getattr(blender, '_kept', {}).clear()


def prefix(node, name):
    return f'{node}: {name!r} in {SURFACES}: '


def several(n, names):
    return (f'no surface is read: as Blender evaluates it, its material '
            f'slots hold {n} materials ({names}), and a part\'s surface is '
            'read from an object whose slots hold one material. Remove the '
            'slots it does not draw with, or give them all the same '
            'material; a boolean modifier whose materials are set to '
            "Transfer adds its cutter's.")


def shader(material, what):
    return (f'no surface is read: its material {material!r} {what}, and a '
            "part's surface is read from a Principled BSDF on the Surface "
            'output.')


class SurfaceTestCase(BuildDirTestCase):

    def setUp(self):
        super().setUp()
        forget_kept()
        self.addCleanup(forget_kept)

    def said(self, NodeClass):
        """A part of `NodeClass` built and its look published: the node, its
        own published look, and every warning said for its surface
        meanwhile. Its look is first read by the build itself."""
        with self.assertLogs('node.blender', 'WARNING') as logs:
            node = self.built(NodeClass)
            look = own(node)
        return node, look, [record.getMessage() for record in logs.records]

    def silent(self, part):
        """A part built from its class, or a node as it is, and its own
        published look, nothing said meanwhile."""
        with self.assertNoLogs('node.blender', 'WARNING'):
            node = self.built(part) if isinstance(part, type) else part
            return node, own(node)


##############################################
# Decision 1: the file's surface is the node's own `color`


class FileSurfaceTest(SurfaceTestCase):
    """A part shows its object's surface with nothing written, and
    anything written in Python takes its place."""

    @requires_blender
    def test_a_part_declaring_nothing_shows_its_objects_surface(self):
        node, look = self.silent(surfaces.Painted)

        self.assertEqual(node.color, surface('Painted', **PAINTED))
        self.assertEqual(look, LACQUER_LOOK)

    @requires_blender
    def test_what_python_writes_takes_the_files_place(self):
        bright = '#e1e5de'
        chrome = {'base_color': '#e0e5e6', 'metallic': 1.0,
                  'roughness': 0.14, 'transmission_weight': 0.0}
        for NodeClass, expected in (
                (surfaces.BodyColoured, bright),
                (surfaces.BodyString, bright),
                (surfaces.AssignedColour, bright),
                (surfaces.Chromed, chrome)):
            with self.subTest(part=NodeClass.__name__):
                node, look = self.silent(NodeClass)
                self.assertTrue(os.path.isfile(kept_path(node)))
                self.assertEqual(look, expected)

    @requires_blender
    def test_a_colour_chosen_by_state_takes_the_files_place(self):
        from machinome.simulation.enumeration import bind_declared_defaults
        from .test_state_color import document
        lamp = surfaces.Lamp()
        bind_declared_defaults(lamp)
        lamp.build_stls()
        self.assertTrue(os.path.isfile(kept_path(lamp.shade)))

        with self.assertNoLogs('node.blender', 'WARNING'):
            shade = document(lamp)['root']['children'][0]['color']
        self.assertEqual(shade['off'], '#e1e5de')
        self.assertEqual(shade['on']['base_color'], '#e0e5e6')

    @requires_blender
    def test_none_in_the_class_body_shows_no_surface(self):
        node, look = self.silent(surfaces.Uncoloured)

        self.assertIsNone(node.color)
        self.assertIsNone(look)

    @requires_blender
    def test_none_assigned_keeps_the_files_surface(self):
        _, look = self.silent(surfaces.NoneAssigned)

        self.assertEqual(look, LACQUER_LOOK)

    @requires_blender
    def test_before_the_node_is_made_its_colour_reads_nothing(self):
        self.built(surfaces.Early)

        early = surfaces.Early()

        self.assertIsNone(early.seen)
        self.assertEqual(own(early), LACQUER_LOOK)

    @requires_blender
    def test_a_material_lies_beneath_the_files_surface(self):
        opaque = self.built(surfaces.GlassOnSteel)
        alone = self.built(surfaces.Glass)
        steel = self.built(surfaces.PaintedOnSteel)
        glass = self.built(surfaces.PaintedOnGlass)

        self.assertEqual(own(alone)['transmission_weight'], 0.91)
        self.assertEqual(own(opaque)['transmission_weight'], 0.0)
        self.assertEqual(own(steel), LACQUER_LOOK)
        self.assertEqual(own(glass), LACQUER_LOOK)

    @requires_blender
    def test_an_assemblys_surface_reaches_only_a_part_without_a_material(self):
        showcase = surfaces.Showcase()
        showcase.build_stls()

        published = serialize_node(showcase, lambda leaf: leaf.name)
        children = {child['name']: child['color']
                    for child in published['children']}
        self.assertEqual(children['painted'], LACQUER_LOOK)
        self.assertIsNone(children['bare'])
        self.assertEqual(published['color'],
                         {'base_color': '#20242a', 'metallic': 0.0,
                          'roughness': 0.3, 'transmission_weight': 0.0})

    def test_a_declared_surface_is_accepted_beside_the_nodes_colour(self):
        from machinome.material import _look
        node = surfaces.Chromed()

        self.assertEqual(_look(node).base_color, '#e0e5e6')

    @requires_blender
    def test_nothing_held_on_a_part_showing_its_surface_is_refused(self):
        from machinome.material import _look
        for NodeClass in (surfaces.Painted, surfaces.AssignedColour):
            with self.subTest(part=NodeClass.__name__):
                node = self.built(NodeClass)
                self.assertIsNotNone(_look(node))


##############################################
# Decision 2: what was read is kept beside the mesh


#: The worker's report of a fresh Principled BSDF, the inputs a stand-in
#: needs: the nine a surface carries, two outside them and one disabled.
PRINCIPLED = [
    ('Base Color', 'RGBA', True, [0.8, 0.8, 0.8, 1.0]),
    ('Metallic', 'VALUE', True, 0.0),
    ('Roughness', 'VALUE', True, 0.5),
    ('IOR', 'VALUE', True, 1.45),
    ('Normal', 'VECTOR', True, [0.0, 0.0, 0.0]),
    ('Subsurface IOR', 'VALUE', False, 1.4),
    ('Transmission Weight', 'VALUE', True, 0.0),
    ('Coat Weight', 'VALUE', True, 0.0),
    ('Coat Roughness', 'VALUE', True, 0.029999999329447746),
    ('Sheen Weight', 'VALUE', True, 0.0),
    ('Sheen Roughness', 'VALUE', True, 0.5),
    ('Sheen Tint', 'RGBA', True, [1.0, 1.0, 1.0, 1.0]),
]

#: The car's Baltic blue, as its master writes it.
LACQUER_VALUES = {'Base Color': [0.0843762, 0.2462013, 0.3712377, 1.0],
                  'Metallic': 0.15000000596046448,
                  'Roughness': 0.27000001072883606,
                  'Coat Weight': 0.5}

#: A stand-in `blender` in the worker's format: it records each start's
#: requested object in `starts`, reads `reading.json` beside itself, and
#: writes every object `slots` names as a 10 mm cube at the origin, with
#: the materials and the fresh Principled BSDF the spec gives.
SURFACE_STAND_IN = '''
    import json, os, sys
    from array import array
    here = os.path.dirname(os.path.abspath(sys.argv[0]))
    with open(os.path.join(here, 'reading.json')) as stream:
        spec = json.load(stream)
    with open(sys.argv[sys.argv.index('--') + 1]) as stream:
        request = json.load(stream)
    with open(os.path.join(here, 'starts'), 'a') as stream:
        stream.write(json.dumps(request['object']) + '\\n')
    objects = []
    for name in sorted(spec['slots']):
        k = len(objects)
        vertices = array('f', [10 * value for value in spec['cube_vertices']])
        triangles = array('i', spec['cube_triangles'])
        for suffix, values in (('f32', vertices), ('i32', triangles)):
            with open(os.path.join(request['output'], f'{k}.{suffix}'),
                      'wb') as stream:
                values.tofile(stream)
        objects.append({'name': name, 'evaluated': True,
                        'matrix': [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0,
                                   0, 0, 0, 1],
                        'vertices': len(vertices) // 3,
                        'triangles': len(triangles) // 3,
                        'materials': spec['slots'][name]})
    inventory = [{'name': name, 'type': 'MESH', 'renders': True,
                  'modifiers': [], 'bounds': [[-5, -5, -5], [5, 5, 5]]}
                 for name in sorted(spec['slots'])]
    with open(os.path.join(request['output'], 'result.json'), 'w') as stream:
        json.dump({'blender': spec['blender'], 'unit_system': 'METRIC',
                   'scale_length': 0.0010000000474974513,
                   'python_not_run': False, 'python_report': '',
                   'inventory': inventory, 'objects': objects,
                   'unread': [], 'at_rest': {},
                   'materials': spec['materials'],
                   'principled': spec['principled']}, stream)
    '''


def principled_material(values=LACQUER_VALUES, linked=None, without=()):
    """A material in the worker's format: a Principled BSDF on its Surface,
    its inputs Blender's defaults but `values`, `linked` naming the label
    of the node feeding an input, and the inputs `without` absent."""
    linked = linked or {}
    inputs = [{'name': name, 'type': kind, 'enabled': enabled,
               'value': values.get(name, value), 'linked': linked.get(name)}
              for name, kind, enabled, value in PRINCIPLED
              if name not in without]
    return {'use_nodes': True, 'diffuse_color': [0.8, 0.8, 0.8, 1.0],
            'metallic': 0.0, 'roughness': 0.4,
            'surface': {'node': 'ShaderNodeBsdfPrincipled',
                        'label': 'Principled BSDF', 'muted': False,
                        'nothing': None, 'inputs': inputs}}


class StandInTestCase(SurfaceTestCase):
    """Builds over `placeholder.blend` read by the surface stand-in."""

    def recording_blender(self, materials=None, slots=None, without=(),
                          version='4.0.2'):
        directory = self.stand_in(SURFACE_STAND_IN)
        cube = trimesh.creation.box((1, 1, 1))
        with open(os.path.join(directory, 'reading.json'), 'w') as stream:
            json.dump({
                'blender': version,
                'slots': slots or {'Lacquered': ['Lacquer'], 'Plain': []},
                'materials': materials or {'Lacquer': principled_material(
                    without=without)},
                'principled': {'inputs': [
                    {'name': name, 'type': kind, 'enabled': enabled,
                     'value': value}
                    for name, kind, enabled, value in PRINCIPLED
                    if name not in without]},
                'cube_vertices': [float(value) for value in
                                  cube.vertices.reshape(-1)],
                'cube_triangles': [int(value) for value in
                                   cube.faces.reshape(-1)],
            }, stream)
        self.starts_file = os.path.join(directory, 'starts')
        return directory

    def starts(self):
        if not os.path.exists(self.starts_file):
            return 0
        with open(self.starts_file) as stream:
            return len(stream.readlines())


def observed(path):
    status = os.stat(path)
    return status.st_ino, status.st_mtime_ns, status.st_size


class KeptSurfaceTest(StandInTestCase):
    """What was read is kept beside the mesh, published before it, and read
    whenever it is there (design.md Decision 2)."""

    def test_the_kept_file_is_written_beside_the_stl(self):
        self.recording_blender()

        node = self.built(surfaces.PlaceholderLacquered)

        self.assertEqual(node.kept_artifacts(), (kept_path(node),))
        self.assertEqual(os.path.dirname(kept_path(node)),
                         os.path.dirname(node.stl_file))
        with open(kept_path(node)) as stream:
            text = stream.read()
        kept = {'object': 'Lacquered', 'reports': [],
                'surface': {'name': 'Lacquer', **PAINTED}}
        self.assertEqual(text, json.dumps(kept, sort_keys=True))
        self.assertTrue(node._up_to_date(kept_path(node)))

    def test_a_part_without_a_material_keeps_a_file_too(self):
        self.recording_blender()

        node, look = self.silent(surfaces.PlaceholderPlain)

        with open(kept_path(node)) as stream:
            self.assertEqual(json.load(stream),
                             {'object': 'Plain', 'reports': [],
                              'surface': None})
        self.assertIsNone(look)

    def test_a_second_build_runs_no_blender_and_shows_the_same(self):
        self.recording_blender()
        first = self.built(surfaces.PlaceholderLacquered)
        shown = own(first)

        blender._readings.clear()
        forget_kept()
        second = self.built(surfaces.PlaceholderLacquered)

        self.assertEqual(self.starts(), 1)
        self.assertEqual(own(second), shown)
        self.assertEqual(shown, LACQUER_LOOK)

    def test_a_part_prepared_on_every_build_runs_blender_only_when_stale(self):
        """`optimize = False` prepares a part on every build, current or
        not; with both artifacts current nothing is written, so nothing is
        read."""
        self.recording_blender()
        with patch.object(surfaces.PlaceholderLacquered, 'optimize', False):
            first = self.built(surfaces.PlaceholderLacquered)
            stl, kept = observed(first.stl_file), observed(kept_path(first))
            blender._readings.clear()
            forget_kept()

            second = self.built(surfaces.PlaceholderLacquered)

        self.assertEqual(self.starts(), 1)
        self.assertEqual(observed(second.stl_file), stl)
        self.assertEqual(observed(kept_path(second)), kept)
        self.assertEqual(own(second), LACQUER_LOOK)

    def built_before_this_change(self):
        """A part built with no recipe and no kept surface, as a build made
        before this change left it."""
        with patch.object(BlenderNode, 'source_recipe', None):
            old = self.built(surfaces.PlaceholderLacquered)
        os.remove(kept_path(old))
        blender._readings.clear()
        forget_kept()
        return old

    def test_a_part_built_before_this_change_is_prepared_once(self):
        self.recording_blender()
        old = self.built_before_this_change()
        with open(old.stl_file, 'rb') as stream:
            mesh = stream.read()
        stamp = os.stat(old.stl_file).st_mtime_ns

        again = surfaces.PlaceholderLacquered()
        self.assertFalse(again._up_to_date(again.stl_file))
        again.assemble()

        self.assertEqual(self.starts(), 2)
        with open(again.stl_file, 'rb') as stream:
            self.assertEqual(stream.read(), mesh)
        self.assertEqual(os.stat(again.stl_file).st_mtime_ns, stamp)
        self.assertTrue(again._up_to_date(again.stl_file))
        self.assertTrue(os.path.isfile(kept_path(again)))
        self.assertEqual(own(again), LACQUER_LOOK)

        third = surfaces.PlaceholderLacquered()
        with patch('subprocess.run', refuse):
            third.assemble()
        self.assertEqual(self.starts(), 2)

    def test_a_part_built_before_this_change_needs_blender_once(self):
        self.recording_blender()
        self.built_before_this_change()
        self.without_blender()

        again = surfaces.PlaceholderLacquered()
        with self.assertRaises(RuntimeError) as raised:
            again.assemble()

        self.assertIn("no 'blender' command was found on PATH",
                      str(raised.exception))

    def test_the_recipe_moves_no_name(self):
        with patch.object(BlenderNode, 'source_recipe', None):
            bare = surfaces.PlaceholderLacquered()
            bare_digest = bare.source_digest
            bare_fingerprint = bare.source_fingerprint
        node = surfaces.PlaceholderLacquered()

        self.assertIsInstance(BlenderNode.source_recipe, str)
        self.assertIn('surface', BlenderNode.source_recipe)
        self.assertEqual(node.basepath, bare.basepath)
        self.assertEqual(node.stl_file, bare.stl_file)
        self.assertEqual(node.local_stl, bare.local_stl)
        self.assertEqual(
            serialize_node(node, lambda leaf: leaf.local_stl)['model'],
            serialize_node(bare, lambda leaf: leaf.local_stl)['model'])
        self.assertNotEqual(node.source_digest, bare_digest)
        self.assertNotEqual(node.source_fingerprint, bare_fingerprint)

    def test_the_kept_file_is_published_before_the_stl(self):
        self.recording_blender()
        node = surfaces.PlaceholderLacquered()

        with patch.object(trimesh.Trimesh, 'export',
                          side_effect=OSError('the disk is full')):
            with self.assertRaises(OSError):
                node.assemble()

        self.assertTrue(node._up_to_date(kept_path(node)))
        self.assertFalse(os.path.exists(node.stl_file))

        again = self.built(surfaces.PlaceholderLacquered)
        self.assertTrue(again._up_to_date(again.stl_file))
        self.assertEqual(own(again), LACQUER_LOOK)

    def test_a_kept_file_lost_alone_is_not_written_again(self):
        self.recording_blender()
        node = self.built(surfaces.PlaceholderLacquered)
        stl = observed(node.stl_file)
        os.remove(kept_path(node))
        blender._readings.clear()
        forget_kept()

        again, look = self.silent(surfaces.PlaceholderLacquered)

        self.assertEqual(self.starts(), 1)
        self.assertEqual(observed(again.stl_file), stl)
        self.assertFalse(os.path.exists(kept_path(again)))
        self.assertIsNone(look)

    def test_a_part_not_built_shows_no_surface_and_runs_nothing(self):
        node = surfaces.PlaceholderLacquered()

        with patch('subprocess.run', refuse), \
                patch('subprocess.Popen', refuse):
            self.assertIsNone(node.color)
            self.assertIsNone(self.silent(node)[1])

    def test_the_kept_file_is_read_whenever_it_is_there(self):
        """The kept file of a build is shown though its sources changed
        since: no currency question is asked of it."""
        self.recording_blender()
        node = self.built(surfaces.PlaceholderLacquered)
        future = time.time() + 10
        os.utime(kept_path(node), (future, future))
        forget_kept()

        again = surfaces.PlaceholderLacquered()
        with patch.object(BlenderNode, 'source_recipe', 'another recipe'):
            self.assertFalse(again._up_to_date(kept_path(again)))
            with patch('subprocess.run', refuse):
                self.assertEqual(own(again), LACQUER_LOOK)

    def test_the_sweep_keeps_it_while_the_part_is_in_the_tree(self):
        from machinome import currency
        from machinome.core.builder import Builder
        self.recording_blender()

        def publish(node):
            builder = Builder('model.py', build_dir=self.directory.name,
                              watch=False)
            builder.node = node
            builder._write_viewer_snapshot()

        pair = surfaces.PlaceholderPair()
        pair.build_stls()
        publish(pair)
        lacquered, plain = pair.children
        for child in (lacquered, plain):
            self.assertTrue(os.path.isfile(kept_path(child)))

        one = surfaces.PlaceholderOne()
        one.build_stls()
        publish(one)

        self.assertTrue(os.path.isfile(kept_path(lacquered)))
        self.assertTrue(os.path.isfile(currency.sidecar(kept_path(lacquered))))
        self.assertFalse(os.path.exists(kept_path(plain)))
        self.assertFalse(os.path.exists(currency.sidecar(kept_path(plain))))
        self.assertFalse(os.path.exists(plain.stl_file))


class KeptSurfaceWithBlenderTest(SurfaceTestCase):
    """The same rules with Blender, where a file is saved again."""

    def repaint(self, colour):
        write_painted(colour)
        self.addCleanup(write_painted, '5288a4')
        future = time.time() + 10
        os.utime(PAINTED_FILE, (future, future))

    @requires_blender
    def test_only_the_material_changed_runs_blender_again(self):
        spy = self.spied()
        first = self.built(surfaces.Repainted)
        self.assertEqual(own(first)['base_color'], '#5288a4')
        with open(first.stl_file, 'rb') as stream:
            mesh = stream.read()

        self.repaint('b0453a')
        repainted = self.blender_starts(spy)
        again = surfaces.Repainted()
        self.assertFalse(again._up_to_date(again.stl_file))
        again.assemble()

        self.assertEqual(self.blender_starts(spy), repainted + 1)
        self.assertEqual(own(again)['base_color'], '#b0453a')
        with open(again.stl_file, 'rb') as stream:
            self.assertEqual(stream.read(), mesh)

    @requires_blender
    def test_a_part_changed_since_its_build_shows_what_it_kept(self):
        first = self.built(surfaces.Repainted)
        self.repaint('b0453a')
        forget_kept()

        again = surfaces.Repainted()
        with patch('subprocess.run', refuse), \
                patch('subprocess.Popen', refuse):
            published = serialize_node(again, lambda leaf: leaf.stl_file)

        self.assertEqual(published['color']['base_color'], '#5288a4')
        self.assertEqual(published['model'], first.stl_file)

    @requires_blender
    def test_a_refused_mesh_publishes_neither(self):
        node = parts.Sheet()

        with self.assertRaises(ValueError):
            node.assemble()

        self.assertFalse(os.path.exists(node.stl_file))
        self.assertFalse(os.path.exists(kept_path(node)))


class LazyTest(TestCase):
    """Importing, declaring, constructing and serializing without a build
    need no Blender and import no `machinome.material`."""

    def test_a_model_constructs_and_serializes_without_either(self):
        project = tempfile.mkdtemp(prefix='blend-model-')
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        build = tempfile.mkdtemp(prefix='blend-build-')
        self.addCleanup(shutil.rmtree, build, ignore_errors=True)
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
        program = CONSTRUCT_WITHOUT_BLENDER + (
            "from machinome.core.serializer import serialize_node\n"
            "before = 'machinome.material' in sys.modules\n"
            "published = serialize_node(node, lambda leaf: leaf.name)\n"
            "print(json.dumps([before, 'machinome.material' in sys.modules,\n"
            "                  [child['color'] for child in "
            "published['children']]]))\n")

        run = subprocess.run(
            [sys.executable, '-c', program], cwd=project,
            env={'PATH': empty, 'HOME': os.environ.get('HOME', project),
                 'SOLID_BUILD_DIR': build},
            capture_output=True, text=True, timeout=300)

        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(json.loads(run.stdout.strip().splitlines()[-1]),
                         [False, False, [None, None]])


##############################################
# Decision 3: the reading, judged by the node


class ReadingTest(SurfaceTestCase):
    """Which material is read, from which output, and how each input is
    converted, on `surfaces.blend`."""

    def read(self, NodeClass):
        """A part built, nothing said, and the surface it shows."""
        node, _ = self.silent(NodeClass)
        return node, node.color

    @requires_blender
    def test_the_slots_give_the_material(self):
        for NodeClass, name in ((surfaces.PastTheSlot, 'Past the slot'),
                                (surfaces.ObjectSlot, 'Painted twin'),
                                (surfaces.SameTwice, 'Painted twin')):
            with self.subTest(part=NodeClass.__name__):
                _, read = self.read(NodeClass)
                self.assertEqual(read, surface(name, **PAINTED))

    @requires_blender
    def test_no_slot_or_an_empty_one_is_no_material_and_nothing_said(self):
        for NodeClass in (surfaces.EmptySlot, surfaces.Bare):
            with self.subTest(part=NodeClass.__name__):
                node, read = self.read(NodeClass)
                self.assertIsNone(read)
                self.assertIsNone(own(node))

    @requires_blender
    def test_slots_holding_several_materials_give_no_surface(self):
        for NodeClass, n, names in (
                (surfaces.TwoMaterials, 2, "'Painted twin', 'Another'"),
                (surfaces.UnusedSlot, 2, "'Painted twin', 'Another'"),
                (surfaces.HalfEmpty, 2, "'Painted twin', no material"),
                (surfaces.Cut, 2, "'Painted twin', 'Cutter paint'")):
            with self.subTest(part=NodeClass.__name__):
                _, look, said = self.said(NodeClass)
                self.assertIsNone(look)
                self.assertEqual(said, [
                    prefix(NodeClass.__name__, NodeClass.blend_object)
                    + several(n, names)])

    @requires_blender
    def test_a_material_without_nodes(self):
        _, read = self.read(surfaces.NoNodes)

        self.assertEqual(read, surface('No nodes', base_color='#3c5963',
                                       metallic=0, roughness=0.4))

    @requires_blender
    def test_every_input_read(self):
        _, read = self.read(surfaces.EveryInput)

        self.assertEqual(read, surface(
            'Every input', base_color=hex_of(0.5, 0.1, 0.05), metallic=0.3,
            roughness=0.2, transmission_weight=0.4, coat_weight=0.6,
            coat_roughness=0.1, sheen_weight=0.7, sheen_roughness=0.25,
            sheen_tint=hex_of(0.2, 0.4, 0.8)))
        self.assertEqual((read.base_color, read.sheen_tint),
                         ('#bc593f', '#7caae7'))

    @requires_blender
    def test_the_cars_glass(self):
        _, read = self.read(surfaces.Glass)

        self.assertEqual(read, surface('Glass', base_color='#a3c4cc',
                                       roughness=0.09,
                                       transmission_weight=0.91))

    @requires_blender
    def test_numbers_are_rounded_to_six_digits(self):
        _, read = self.read(surfaces.Painted)

        self.assertEqual((read.metallic, read.roughness,
                          read.coat_roughness), (0.15, 0.27, 0.03))

    @requires_blender
    def test_a_colour_above_one_is_clamped(self):
        _, read = self.read(surfaces.Bright)

        self.assertEqual(read.base_color, '#ffbc00')

    @requires_blender
    def test_a_reroute_is_followed(self):
        _, read = self.read(surfaces.Rerouted)

        self.assertEqual(read, surface('Rerouted', **PAINTED))

    @requires_blender
    def test_the_real_time_renderers_output(self):
        _, read = self.read(surfaces.TwoOutputs)

        self.assertEqual(read, surface('Two outputs', **PAINTED))

    @requires_blender
    def test_a_disabled_input_is_not_named(self):
        _, read = self.read(surfaces.DisabledInput)

        self.assertEqual(read, surface('Disabled input', **PAINTED))


##############################################
# Decision 4: what the build says, and when


class WordsTest(SurfaceTestCase):
    """Each row's words, in the node's voice; the build succeeds in every
    row."""

    def check(self, NodeClass, read, *words):
        node, look, said = self.said(NodeClass)
        self.assertEqual(node.color, read)
        self.assertEqual(said, [prefix(NodeClass.__name__,
                                       NodeClass.blend_object) + word
                                for word in words])
        return look

    @requires_blender
    def test_inputs_outside_the_nine_set_away_from_their_defaults(self):
        self.check(
            surfaces.Outside, surface('Outside', **PAINTED),
            "its material 'Outside' sets 'IOR', 'Emission Strength' away "
            "from Blender's defaults, which a part's surface does not carry; "
            'the part shows the rest of the material without them.')

    @requires_blender
    def test_an_input_outside_the_nine_fed_by_a_node(self):
        look = self.check(
            surfaces.NormalMapped, surface('Normal mapped', **PAINTED),
            "its material 'Normal mapped' feeds 'Normal' of the Principled "
            "BSDF from other nodes (Bump), which a part's surface does not "
            'carry; the part shows the rest of the material without them.')
        self.assertEqual(look, LACQUER_LOOK)

    @requires_blender
    def test_one_of_the_nine_fed_by_a_node(self):
        self.check(
            surfaces.Textured, None,
            "no surface is read: in its material 'Textured', 'Base Color' of "
            'the Principled BSDF is fed by other nodes (Noise Texture), and a '
            "part's surface is read from plain values only.")

    @requires_blender
    def test_what_is_not_a_principled_bsdf_on_the_surface(self):
        for NodeClass, what in (
                (surfaces.Mixed, 'has a Mix Shader on its Surface output'),
                (surfaces.NothingOnTheSurface,
                 'has nothing on its Surface output'),
                (surfaces.MutedLink, 'has its Surface link muted'),
                (surfaces.MutedNode, 'has its Principled BSDF muted'),
                (surfaces.CyclesOnly, 'has no material output for EEVEE')):
            with self.subTest(part=NodeClass.__name__):
                self.check(NodeClass, None,
                           shader(NodeClass.blend_object, what))

    @requires_blender
    def test_a_value_the_surface_refuses(self):
        self.check(
            surfaces.OverOne, None,
            "no surface is read: its material 'Over one' gives "
            'SurfaceMaterial.coat_weight must be a number from 0 to 1, not '
            '1.5')

    @requires_blender
    def test_nothing_is_said_when_python_takes_its_place(self):
        _, look = self.silent(surfaces.OutsideColoured)

        self.assertEqual(look, '#e1e5de')

    @requires_blender
    def test_said_again_by_a_build_that_runs_nothing(self):
        spy = self.spied()
        first, _, said = self.said(surfaces.Outside)
        with self.assertNoLogs('node.blender', 'WARNING'):
            own(first)
        self.assertEqual(len(said), 1)

        blender._readings.clear()
        forget_kept()
        _, _, again_said = self.said(surfaces.Outside)

        self.assertEqual(again_said, said)
        self.assertEqual(self.blender_starts(spy), 1)

    @requires_blender
    def test_said_once_for_two_instances(self):
        _, _, said = self.said(surfaces.Outside)
        second = surfaces.Outside()

        with self.assertNoLogs('node.blender', 'WARNING'):
            own(second)
        self.assertEqual(len(said), 1)


class StandInWordsTest(StandInTestCase):
    """The words no fixture of this Blender can give, from the stand-in."""

    def test_a_principled_bsdf_lacking_one_of_the_nine(self):
        self.recording_blender(without=('Coat Weight',), version='3.6.5')
        _, look, said = self.said(surfaces.PlaceholderLacquered)

        self.assertIsNone(look)
        self.assertEqual(said, [
            f"PlaceholderLacquered: 'Lacquered' in {PLACEHOLDER}: no surface "
            'is read: the Principled BSDF of Blender 3.6.5 has no input '
            "'Coat Weight' of the kind this node reads, which it reads by the "
            'input names of Blender 4.0.'])

    def test_both_outside_words_the_fed_one_first(self):
        values = {**LACQUER_VALUES, 'IOR': 1.5}
        self.recording_blender(materials={'Lacquer': principled_material(
            values, linked={'Normal': 'Bump', 'Subsurface IOR': 'Value'})})
        _, look, said = self.said(surfaces.PlaceholderLacquered)

        self.assertEqual(look, LACQUER_LOOK)
        start = f"PlaceholderLacquered: 'Lacquered' in {PLACEHOLDER}: "
        self.assertEqual(said, [
            start + "its material 'Lacquer' feeds 'Normal' of the Principled "
            "BSDF from other nodes (Bump), which a part's surface does not "
            'carry; the part shows the rest of the material without them.',
            start + "its material 'Lacquer' sets 'IOR' away from Blender's "
            "defaults, which a part's surface does not carry; the part shows "
            'the rest of the material without them.'])

    def test_a_material_blender_could_not_read(self):
        self.recording_blender(materials={
            'Lacquer': {'error': 'RuntimeError: broken'}})
        node, look, said = self.said(surfaces.PlaceholderLacquered)

        self.assertIsNone(look)
        self.assertTrue(os.path.isfile(node.stl_file))
        self.assertEqual(said, [
            f"PlaceholderLacquered: 'Lacquered' in {PLACEHOLDER}: no surface "
            "is read: Blender could not read its material 'Lacquer' "
            '(RuntimeError: broken).'])

    def test_a_material_the_reading_does_not_hold(self):
        self.recording_blender(materials={'Other': principled_material()})
        node, look, said = self.said(surfaces.PlaceholderLacquered)

        self.assertIsNone(look)
        self.assertTrue(os.path.isfile(node.stl_file))
        self.assertEqual(said, [
            f"PlaceholderLacquered: 'Lacquered' in {PLACEHOLDER}: no surface "
            "is read: Blender could not read its material 'Lacquer' (the "
            'file reports no material of that name).'])

    def test_several_inputs_of_the_nine_fed_by_nodes(self):
        self.recording_blender(materials={'Lacquer': principled_material(
            linked={'Base Color': 'Image Texture', 'Roughness': 'Math'})})
        _, look, said = self.said(surfaces.PlaceholderLacquered)

        self.assertIsNone(look)
        self.assertEqual(said, [
            f"PlaceholderLacquered: 'Lacquered' in {PLACEHOLDER}: no surface "
            "is read: in its material 'Lacquer', 'Base Color', 'Roughness' "
            'of the Principled BSDF are fed by other nodes (Image Texture, '
            "Math), and a part's surface is read from plain values only."])


##############################################
# The worker: one material that cannot be read


class WorkerMaterialsTest(TestCase):
    """The worker's reading of the file's materials, on stand-in materials:
    one whose reading raises is recorded with its error, and the others
    are read, so no part of the file fails to build for it."""

    def worker(self):
        import importlib.util
        path = os.path.join(os.path.dirname(blender.__file__), 'worker.py')
        spec = importlib.util.spec_from_file_location('blend_worker', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_a_material_whose_reading_raises_is_recorded(self):
        class Plain:
            name = 'Plain'
            use_nodes = False
            node_tree = None
            diffuse_color = (0.045, 0.1, 0.126, 1.0)
            metallic = 0.0
            roughness = 0.4

        class Broken:
            name = 'Broken'

            @property
            def use_nodes(self):
                raise RuntimeError('broken')

        with patch('traceback.print_exc'):
            read = self.worker()._materials([Plain(), Broken()])

        self.assertEqual(read, {
            'Plain': {'use_nodes': False,
                      'diffuse_color': [0.045, 0.1, 0.126, 1.0],
                      'metallic': 0.0, 'roughness': 0.4, 'surface': None},
            'Broken': {'error': 'RuntimeError: broken'}})


##############################################
# Decision 9: the package's own sRGB curve


class SrgbTest(TestCase):
    """The package's sRGB function gives the core's level on every value,
    so the colours a file gives and the colours the core mixes agree."""

    def test_the_package_curve_is_the_cores(self):
        from machinome.material import _to_linear, _to_srgb
        values = ([_to_linear(k) for k in range(256)]
                  + [k / 4096 for k in range(4097)]
                  + [-1.0, -0.1, -1e-9, 1 + 1e-9, 1.5, 2.0, 1e6])
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(blender._srgb(value), _to_srgb(value))

    def test_each_level_comes_back_as_itself(self):
        from machinome.material import _to_linear
        self.assertEqual([blender._srgb(_to_linear(k)) for k in range(256)],
                         list(range(256)))
