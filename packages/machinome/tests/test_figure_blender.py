# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A figure read from a file by Blender (OpenSpec change
`pose-a-figure-by-its-bones`, capability `figures`): the posed body against
Blender's own answer for the same turns, the file's saved pose and action
left alone, the directions its corners are lit by, every setting refused, and
the one file a build keeps for each object. The files are written by
`tests/blend_fixtures.py`, which describes them.
"""

import json
import os
import shutil
from unittest.mock import patch

import numpy as np
import trimesh

import machinome.node.blender as blender
from machinome.material import Color
from machinome.node.assembly import AssemblyNode
from machinome.node.blender import BlenderNode, FigureNode

from .blend_project import figures
from .blender_support import PROJECT, requires_blender
from .figure_support import decoded
from .test_blender_node import BuildDirTestCase, forget_readings
from .test_blender_node import setUpModule  # noqa: F401 - the fixtures
from .test_figure_pose import skins

#: The attribute of `Posable` each bone of `figure.blend` is declared under.
ATTRIBUTES = {'hip': 'hip', 'chest': 'chest', 'arm.L': 'arm'}

#: How far a posed vertex may stand from Blender's, in millimetres.
AGREEMENT = 0.01


def told(turns):
    """One state of `figure_posed.json` as `Posable._turns`."""
    return tuple((ATTRIBUTES[bone], angle, tuple(axis))
                 for bone, given in turns.items() for angle, axis in given)


def answer():
    with open(os.path.join(PROJECT, 'figure_posed.json')) as stream:
        return json.load(stream)


@requires_blender
class FigureBlenderTestCase(BuildDirTestCase):

    def built(self, node):
        node.build_stls()
        return node

    def worker(self):
        """A worker built with the arm hanging."""
        worker = figures.Worker()
        worker.lift = 0
        return self.built(worker)

    def posed(self, figure, turns):
        figure._turns = turns
        figure.render()
        return figure

    def apart(self, mesh, points):
        """The largest distance between a mesh's vertices and Blender's,
        vertex by vertex."""
        self.assertEqual(len(mesh.vertices), len(points))
        return np.linalg.norm(mesh.vertices - np.array(points), axis=1).max()


class PosedAsBlenderTest(FigureBlenderTestCase):

    def test_every_vertex_stands_where_blender_puts_it(self):
        said = answer()
        figure = self.built(figures.Posable())
        parts = {'Body': figure.body, 'Shirt': figure.shirt}
        for name, part in parts.items():
            with self.subTest(state='rest', part=name):
                self.assertLess(self.apart(
                    part.mesh, said['rest'][name]['vertices']), AGREEMENT)
        for state in said['states']:
            self.posed(figure, told(state['turns']))
            for name, part in parts.items():
                with self.subTest(turns=state['turns'], part=name):
                    self.assertLess(self.apart(part.mesh, state[name]),
                                    AGREEMENT)
                    self.assertTrue(part.mesh.is_watertight)
                    self.assertGreater(part.mesh.volume, 0)
                    self.assertGreater(np.linalg.norm(
                        np.array(state[name])
                        - said['rest'][name]['vertices'], axis=1).max(), 100)

    def test_a_saved_pose_and_an_action_are_not_read(self):
        """The same scene with a pose and an action, and without them: one
        body, at rest and turned."""
        held = self.built(figures.Posable())
        bare = self.built(figures.Resting())
        for turns in ((), (('hip', 20, (1, 0, 0)), ('arm', 75, (0, 1, 0)))):
            with self.subTest(turns=turns):
                np.testing.assert_allclose(
                    self.posed(held, turns).body.mesh.vertices,
                    self.posed(bare, turns).body.mesh.vertices, atol=1e-4)

    def test_each_bone_carries_a_closed_piece(self):
        figure = self.built(figures.Posable())
        for turns in ((), told(answer()['states'][1]['turns'])):
            self.posed(figure, turns)
            for attribute in ATTRIBUTES.values():
                with self.subTest(turns=turns, bone=attribute):
                    piece = getattr(figure, attribute).mesh
                    self.assertTrue(piece.is_watertight)
                    self.assertGreater(piece.volume, 0)

    def test_the_part_shows_its_files_surface(self):
        figure = self.worker()

        self.assertEqual(figure.body.color.name, 'Skin')
        self.assertIsNone(figure.shirt.color)


class DirectionTest(FigureBlenderTestCase):

    def skin(self, name):
        found, = [one for one in map(decoded, skins(self.directory.name))
                  if one['header']['object'] == name]
        return found

    def test_a_body_shaded_smooth_has_one_direction_a_vertex(self):
        self.worker()
        found = self.skin('Body')

        self.assertEqual(found['header']['corners'],
                         found['header']['vertices'])
        said = np.array(answer()['rest']['Body']['normals'])
        np.testing.assert_allclose(found['normals'],
                                   said[found['corners']], atol=1e-3)

    def test_a_shirt_shaded_flat_has_one_direction_a_facet(self):
        """Every facet's own direction, outwards though the object is
        mirrored and stretched. A quad Blender splits in two is lit as one,
        so its two triangles are compared with their plane."""
        self.worker()
        found = self.skin('Shirt')
        faces = found['triangles'].astype(int)
        points = found['vertices'].astype(float)[found['corners']]
        across = np.cross(points[faces[:, 1]] - points[faces[:, 0]],
                          points[faces[:, 2]] - points[faces[:, 0]])
        across /= np.linalg.norm(across, axis=1)[:, None]

        self.assertGreater(found['header']['corners'],
                           2 * found['header']['vertices'])
        for k in range(3):
            np.testing.assert_allclose(found['normals'][faces[:, k]], across,
                                       atol=1e-3)
        self.assertGreater(trimesh.Trimesh(
            found['vertices'], found['corners'][faces],
            process=False).volume, 0)


class RefusedFileTest(FigureBlenderTestCase):
    """Each setting that bends an object otherwise than a figure does,
    refused by the part, the object and the setting, with nothing of the
    figure kept."""

    def refusal(self, *names, **options):
        Figure = figures.holding(*names, **options)
        with self.assertRaises(ValueError) as raised:
            Figure().build_stls()
        self.assertEqual(
            [path for path in skins(self.directory.name)
             if decoded(path)['header']['object'] == names[-1]], [])
        return str(raised.exception)

    def test_each_setting_by_its_name(self):
        for name, words in {
                'Subdivided after': ("'Subdivision'", 'after', 'last'),
                'Preserving volume': ('Preserve Volume',),
                'Multi': ('Multi Modifier',),
                'Masked': ('Vertex Group', "'mask'"),
                'Groups off': ('Vertex Groups',),
                'Twice': ("'Armature'", "'Second armature'"),
                'Unattached': ('no Armature modifier', 'attach'),
                'Attached off': ('no Armature modifier', 'viewport'),
                'Attached to nothing': ('no Armature modifier', 'attach'),
                'Unweighted': ('8 vertices',),
                'Uncarried': ('4 vertices',),
                'Segmented': ("'chest'", '4 segments'),
                'Enveloped': ("'hip'", 'Envelope Multiply'),
                'Open': ('not watertight', '4 open edges',
                         'require_watertight = False')}.items():
            with self.subTest(name=name):
                message = self.refusal(name)
                for word in ('first', repr(name), 'figure_refused.blend',
                             *words):
                    self.assertIn(word, message)

    def test_what_does_not_bend_the_part_is_admitted(self):
        for name in ('Hidden after', 'Beside the segments', 'Controlled'):
            with self.subTest(name=name):
                figure = self.built(figures.holding(name)())
                self.assertTrue(figure.first.mesh.is_watertight)

    def test_a_group_whose_bone_does_not_deform_moves_nothing(self):
        self.built(figures.holding('Controlled')())
        found = decoded(*skins(self.directory.name))

        self.assertEqual([one['name'] for one in found['header']['bones']],
                         ['hip', 'chest', 'control'])
        self.assertEqual(set(found['bones'][:, :2].reshape(-1).tolist()),
                         {0, 1})
        np.testing.assert_allclose(found['weights'][:, :2], 0.5, atol=1e-6)

    def test_two_skeletons_are_refused(self):
        message = self.refusal('Hidden after', 'Elsewhere')

        for word in ('first', 'second', "'Skeleton'", "'Second skeleton'"):
            self.assertIn(word, message)

    def test_a_misspelt_bone_lists_the_ones_there_are(self):
        message = self.refusal('Hidden after', bones={'elbow': 'Chest'})

        for word in ('elbow', "'Chest'", "'Skeleton'", "'hip'", "'chest'"):
            self.assertIn(word, message)

    def test_one_refused_part_leaves_the_others_of_its_file(self):
        spy = self.spied()
        self.refusal('Unweighted')

        self.built(figures.holding('Hidden after')())

        self.assertEqual(self.blender_starts(spy), 1)


class RigidBeside(BlenderNode):
    """The worker's body as a part that stands by itself."""

    blend_source = 'figure.blend'
    blend_object = 'Body'


class Studio(AssemblyNode):
    worker = figures.Worker()
    other = figures.Worker()
    statue = RigidBeside()

    def simulate(self):
        self.worker.lift = 0
        self.other.lift = 30


RigidBeside.__module__ = figures.__name__


class KeptOnceTest(FigureBlenderTestCase):

    def files(self, suffix):
        return {name: self.observed(os.path.join(where, name))
                for where, _, names in os.walk(self.directory.name)
                for name in names if name.endswith(suffix)}

    def observed(self, path):
        with open(path, 'rb') as stream:
            content = stream.read()
        status = os.stat(path)
        return status.st_ino, status.st_mtime_ns, content

    def test_one_run_serves_a_files_figures_and_its_rigid_parts(self):
        spy = self.spied()
        studio = self.built(Studio())

        self.assertEqual(self.blender_starts(spy), 1)
        first = self.files('.skin')
        self.assertEqual(len(first), 2, sorted(first))
        self.assertEqual(len(self.files('.stl')), 1)
        self.assertTrue(studio.statue.rigid)

        forget_readings()
        self.built(Studio())
        self.assertEqual(self.blender_starts(spy), 1)
        self.assertEqual(self.files('.skin'), first)

    def test_the_rigid_part_stands_in_the_pose_its_file_is_saved_in(self):
        studio = self.built(Studio())
        said = np.array(answer()['rest']['Body']['vertices'])

        self.assertGreater(np.abs(studio.statue.mesh.bounds
                                  - [said.min(axis=0), said.max(axis=0)]
                                  ).max(), 100)
        np.testing.assert_allclose(studio.worker.body.mesh.bounds,
                                   [said.min(axis=0), said.max(axis=0)],
                                   atol=AGREEMENT)

    def test_a_lost_file_comes_back(self):
        self.worker()
        first = self.files('.skin')
        os.remove(next(path for path in skins(self.directory.name)
                       if decoded(path)['header']['object'] == 'Body'))
        forget_readings()

        self.worker()

        self.assertEqual(
            {name: content for name, (_, _, content) in
             self.files('.skin').items()},
            {name: content for name, (_, _, content) in first.items()})

    def test_a_changed_file_is_read_again_and_a_touched_one_is_not(self):
        source = os.path.join(PROJECT, 'figure.blend')
        kept = os.path.join(self.directory.name, 'figure.blend.kept')
        shutil.copy2(source, kept)
        self.addCleanup(shutil.copy2, kept, source)
        spy = self.spied()
        self.worker()
        first = self.files('.skin')

        os.utime(source, ns=(1, 1_700_000_000_000_000_000))
        forget_readings()
        self.worker()
        self.assertEqual(self.blender_starts(spy), 1)

        shutil.copyfile(os.path.join(PROJECT, 'figure_at_rest.blend'),
                        source)
        forget_readings()
        self.worker()
        self.assertEqual(self.blender_starts(spy), 2)
        self.assertEqual(set(self.files('.skin')), set(first))
        for name, (_, changed, _) in self.files('.skin').items():
            self.assertNotEqual(changed, first[name][1])

    def test_it_is_not_the_classs(self):
        """Another class, another module, other parameters, a class recipe
        of its own: one file, and no run of Blender for it."""
        self.worker()
        first = self.files('.skin')
        surfaces = len(self.files('.surface.json'))

        class Other(figures.Body):
            blend_source = 'blend_project/figure.blend'
            source_recipe = 'another reading'
            color = Color('#102030')

        class Dressed(FigureNode):
            body = Other(name='trunk')

        self.built(Dressed())

        self.assertEqual(self.files('.skin'), first)
        self.assertEqual(len(self.files('.surface.json')), surfaces + 1)
        for name in first:
            self.assertRegex(name, r'^figure-[0-9a-f]{12}\.skin$')

    def test_each_part_judges_the_open_edges_on_every_build(self):
        """A class that asks for a closed mesh beside one that does not,
        over one object: refused though the file is current."""
        self.built(figures.OpenFigure())
        self.assertEqual(len(skins(self.directory.name)), 1)

        class Closed(FigureNode):
            limb = figures.ClosedLimb()

        spy = self.spied()
        with patch.object(blender, '_readings', dict(blender._readings)):
            with self.assertRaisesRegex(ValueError, '4 open edges'):
                Closed().build_stls()
        self.assertEqual(self.blender_starts(spy), 0)
