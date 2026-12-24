# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A document carries a figure's bones and its parts' geometry (OpenSpec
change `pose-a-figure-by-its-bones`, design Decision 9): `bones` with their
`turns`, `skin`, the shared `bindings`, what an input moves, the files of a
build and of an export, one layer, and version 18 for every document. The
body is made by hand; no test here needs Blender.
"""

import json
import os
from unittest.mock import patch

import cadquery as cq

from machinome import currency
from machinome.core.builder import Builder
from machinome.core.export import export_node
from machinome.core.serializer import DOCUMENT_VERSION, serialize_node
from machinome.layers import Layer
from machinome.material import Color
from machinome.motion.ports import RotationalPort
from machinome.node.assembly import AssemblyNode
from machinome.node.blender import Bone, FigureNode
from machinome.node.cadquery import CadQueryNode
from machinome.simulation import Driver
from machinome.simulation.enumeration import bind_declared_defaults

from .base import published_document
from .blend_project import figures
from .figure_support import ReadByHand, decoded
from .test_blender_node import BuildDirTestCase, refuse
from .test_blender_node import setUpModule  # noqa: F401 - the placeholder
from .test_figure_pose import skins

COATS = Layer('coats', label='Coats')


class Wheel(CadQueryNode):
    def render(self):
        return cq.Workplane('XY').box(10, 10, 10)


class Coat(figures.Sleeve):
    blend_source = 'blend_project/placeholder.blend'
    layers = COATS


class Worker(FigureNode):
    """Turns two of its four bones by one port."""

    lift = RotationalPort()
    bow = RotationalPort()

    trunk = figures.Trunk()
    coat = Coat()

    lower = Bone('lower')
    hand = Bone('hand')

    def simulate(self):
        self.lower.rotate(self.bow.value, (0, 1, 0))
        self.hand.rotate(self.lift.value * 2 + 5, (1, 0, 0))
        self.hand.rotate(self.lift.value * 2 + 5, (0, 0, 1))


class Shop(AssemblyNode):
    """`lift` turns bones and nothing else; `bow` turns the wheel too."""

    lift = Driver(default=10.0, range=(0.0, 90.0))
    bow = Driver(default=0.0, range=(0.0, 90.0))
    idle = Driver(default=0.0, range=(0.0, 1.0))

    wheel = Wheel()
    first = Worker()
    second = Worker()

    def render(self):
        self.first.color = Color('#112233')
        self.second.color = Color('#445566')
        self.second.translate((300, 0, 0))

    def simulate(self):
        self.wheel.rotate(self.bow, (0, 0, 1))
        for worker in (self.first, self.second):
            self.connect(self.lift, worker.lift)
            self.connect(self.bow, worker.bow)


class Geared(AssemblyNode):
    """A wheel and a hand turned by one expression."""

    lift = Driver(default=10.0, range=(0.0, 90.0))
    wheel = Wheel()
    worker = Worker()

    def simulate(self):
        self.wheel.rotate(self.lift * 2 + 5, (0, 0, 1))
        self.connect(self.lift, self.worker.lift)
        self.worker.bow = 0


class Empty(AssemblyNode):
    lift = Driver(default=10.0, range=(0.0, 90.0))
    wheel = Wheel()

    def simulate(self):
        self.wheel.rotate(self.lift, (0, 0, 1))


def child(entry, *names):
    for name in names:
        entry, = [one for one in entry['children'] if one['name'] == name]
    return entry


class DocumentTestCase(ReadByHand, BuildDirTestCase):

    def shop(self, Class=Shop):
        self.read_by_hand()
        node = Class()
        bind_declared_defaults(node)
        return self.built(node)

    def exported(self, node, **options):
        directory = os.path.join(self.directory.name, 'made')
        export_node(node, directory, widget=False, **options)
        with open(os.path.join(directory, 'manifest.json')) as stream:
            manifest = json.load(stream)
        files = sorted(
            os.path.relpath(os.path.join(where, name), directory)
            for where, _, names in os.walk(directory) for name in names)
        return manifest, files, directory

    def published(self, node):
        builder = Builder('model.py', build_dir=self.directory.name,
                          watch=False)
        builder.node = node
        builder._write_viewer_snapshot()
        with open(os.path.join(self.directory.name, 'viewer.json')) as stream:
            return builder, json.load(stream)


class BonesTest(DocumentTestCase):

    def test_a_figure_lists_its_bones_and_the_turns_of_two(self):
        manifest, files, directory = self.exported(self.shop())
        first = child(manifest['root'], 'first')

        self.assertEqual(
            [{key: value for key, value in one.items() if key != 'turns'}
             for one in first['bones']],
            [{'name': 'upper', 'head': [0.0, 0.0, 0.0]},
             {'name': 'lower', 'head': [0.0, 0.0, 40.0], 'parent': 0},
             {'name': 'hand', 'head': [5.0, 0.0, 85.0], 'parent': 1},
             {'name': 'stub', 'head': [5.0, 0.0, 120.0], 'parent': 2}])
        self.assertEqual([one.get('turns') is not None
                          for one in first['bones']],
                         [False, True, True, False])
        self.assertEqual(first['bones'][1]['turns'],
                         [['r', 'bow', [0, 1, 0]]])
        self.assertEqual([turn[2] for turn in first['bones'][2]['turns']],
                         [[1, 0, 0], [0, 0, 1]])
        self.assertEqual(first['type'], manifest['root']['type'])
        self.assertNotIn('model', first)

    def test_a_part_names_a_file_and_no_model_and_no_piece(self):
        manifest, files, directory = self.exported(self.shop())
        figures_ = [child(manifest['root'], name)
                    for name in ('first', 'second')]

        for figure in figures_:
            for entry, name in zip(figure['children'], ('Trunk', 'Sleeve')):
                self.assertEqual(set(entry) & {
                    'model', 'piece', 'flexible', 'children', 'bones'}, set())
                self.assertEqual(set(entry['skin']), {'model', 'mtime'})
                path = os.path.join(directory, entry['skin']['model'])
                self.assertEqual(decoded(path)['header']['object'], name)
                self.assertEqual(entry['skin']['mtime'], os.stat(
                    os.path.join(os.path.dirname(figures.__file__),
                                 'placeholder.blend')).st_mtime)
        self.assertEqual([one['skin'] for one in figures_[0]['children']],
                         [one['skin'] for one in figures_[1]['children']])
        self.assertEqual([path for path in files if path.endswith('.skin')],
                         sorted({one['skin']['model']
                                 for one in figures_[0]['children']}))
        self.assertEqual(len([path for path in files
                              if path.endswith('.stl')]), 1)
        self.assertEqual(len(manifest['pieces']), 1)

    def test_a_formula_of_a_turn_is_shared_with_an_operation(self):
        """The two turns of a hand and the turn of a wheel by one
        expression: published once, named, and read in each place."""
        document = published_document(self.shop(Geared))

        *_, whole = document['bindings']
        shared = whole['name']
        self.assertIn('+ 5', whole['expression'])
        hand, = [one for one in child(document['root'], 'worker')['bones']
                 if one['name'] == 'hand']
        self.assertEqual([turn[1] for turn in hand['turns']],
                         [shared, shared])
        self.assertEqual(child(document['root'], 'wheel')['operations'],
                         [['r', shared, (0, 0, 1)]])

    def test_a_tree_never_built_gives_its_declared_bones(self):
        node = Shop()
        bind_declared_defaults(node)

        with patch('subprocess.run', refuse):
            tree = serialize_node(node, lambda rigid: rigid.name)

        first = child(tree, 'first')
        self.assertEqual([one['name'] for one in first['bones']],
                         ['lower', 'hand'])
        self.assertTrue(all('head' not in one for one in first['bones']))
        self.assertNotIn('skin', child(first, 'trunk'))

    def test_an_input_only_bones_read_places_the_figure(self):
        from machinome.core.serializer import compiled_machine
        from machinome.simulation.executor import _position_reads

        node = Shop()
        bind_declared_defaults(node)
        machine, _ = compiled_machine(node)

        reads = _position_reads(node, machine)

        self.assertEqual(reads, {'bow': 'wheel', 'lift': 'first'})


class BuildTest(DocumentTestCase):

    def test_the_build_names_and_spares_the_files(self):
        node = self.shop()
        builder, document = self.published(node)

        kept = skins(self.directory.name)
        self.assertEqual(len(kept), 2)
        self.assertEqual(
            sorted(os.path.join(self.directory.name, one['skin']['model'])
                   for one in child(document['root'], 'first')['children']),
            kept)
        self.assertTrue(all(os.path.exists(currency.sidecar(path))
                            for path in kept))
        self.assertTrue(builder._artifacts_are_current())

    def test_a_lost_file_makes_the_build_stale(self):
        node = self.shop()
        builder, _ = self.published(node)

        os.remove(skins(self.directory.name)[0])

        self.assertFalse(builder._artifacts_are_current())

    def test_a_file_no_figure_uses_is_removed(self):
        self.published(self.shop())
        self.assertEqual(len(skins(self.directory.name)), 2)

        node = Empty()
        bind_declared_defaults(node)
        self.published(self.built(node))

        self.assertEqual(skins(self.directory.name), [])


class OneLayerTest(DocumentTestCase):

    def test_the_layer_of_a_coat(self):
        manifest, files, directory = self.exported(self.shop(),
                                                   layer='coats')
        first = child(manifest['root'], 'first')

        self.assertEqual([one['name'] for one in first['children']],
                         ['coat'])
        self.assertEqual(len(first['bones']), 4)
        path, = [path for path in files if path.endswith('.skin')]
        self.assertEqual(decoded(os.path.join(directory, path))['header'][
            'object'], 'Sleeve')
        self.assertEqual(manifest['pieces'], [])

    def test_a_figure_alone_in_its_group_keeps_its_bones(self):
        class Room(AssemblyNode):
            worker = Worker()

        class House(AssemblyNode):
            wheel = Wheel()
            room = Room()

            def simulate(self):
                self.room.worker.lift = 10
                self.room.worker.bow = 20

        manifest, _, _ = self.exported(self.shop(House), layer='coats')
        entry = manifest['root']
        while 'bones' not in entry:
            entry, = entry['children']

        self.assertEqual([one['name'] for one in entry['bones']],
                         ['upper', 'lower', 'hand', 'stub'])
        self.assertEqual([one['name'] for one in entry['children']],
                         ['coat'])


class VersionTest(DocumentTestCase):

    def test_every_document_is_of_version_18(self):
        self.assertEqual(DOCUMENT_VERSION, 18)
        self.assertEqual(published_document(self.shop())['version'], 18)
        self.assertEqual(published_document(self.shop(Empty))['version'], 18)

    def test_a_document_without_a_figure_holds_no_word_of_one(self):
        text = json.dumps(published_document(self.shop(Empty)))

        for word in ('bones', 'skin', 'turns'):
            self.assertNotIn(f'"{word}"', text)


class PresentedTest(DocumentTestCase):

    def test_a_part_is_presented_as_it_is_posed(self):
        """The presentation of an instant imports the posed mesh, one file
        for each pose; the next build removes it."""
        from machinome.node.presentation import ArtifactImport
        import trimesh

        node = self.shop()
        trunk = node.first.trunk
        described = {}
        for lift in (0, 60):
            node.set_state(lift=lift)
            described[lift] = trunk.present(trunk)
            self.assertIsInstance(described[lift], ArtifactImport)
            path = os.path.join(self.directory.name, described[lift].path)
            self.assertRegex(os.path.basename(path), '^' + os.path.basename(
                trunk.basepath) + r'-[0-9a-f]{12}\.stl$')
            standing = trunk.base_mesh()
            self.assertAlmostEqual(trimesh.load(path).volume,
                                   standing.volume, delta=1)
        self.assertNotEqual(described[0], described[60])

        self.published(node)

        self.assertFalse(os.path.exists(path))


