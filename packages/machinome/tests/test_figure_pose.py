# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""How a figure bends and what a test reads of it (OpenSpec change
`pose-a-figure-by-its-bones`, design Decisions 3, 8 and 9), on a body made by
hand: a square column of seven rings on four bones, two of its rings shared
by the bones that meet there, and a sleeve over it. No test here needs
Blender.
"""

import os
from math import cos, radians, sin
from unittest.mock import patch

import numpy as np

import machinome.node.figure as figure_module
from machinome.node.assembly import AssemblyNode
from machinome.node.blender import BlenderNode, Bone, FigureNode

from .blend_project import figures
from .figure_support import (BONES, LEVELS, SHARES, ReadByHand, bone, column,
                             decoded, hung, sleeve, trunk)
from .test_blender_node import BuildDirTestCase
from .test_blender_node import setUpModule  # noqa: F401 - the placeholder

HEADS = {name: np.array(head) for name, _, head in BONES}


def turn(angle, axis):
    """The rotation matrix by the right-hand rule, written out."""
    x, y, z = np.asarray(axis, dtype=float) / np.linalg.norm(axis)
    c, s = cos(radians(angle)), sin(radians(angle))
    return np.array([
        [c + x * x * (1 - c), x * y * (1 - c) - z * s,
         x * z * (1 - c) + y * s],
        [y * x * (1 - c) + z * s, c + y * y * (1 - c),
         y * z * (1 - c) - x * s],
        [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s,
         c + z * z * (1 - c)]])


def about(head, matrix):
    """The motion turning by `matrix` about `head`."""
    return lambda points: (np.asarray(points) - head) @ matrix.T + head


def skins(directory):
    return sorted(os.path.join(where, name)
                  for where, _, names in os.walk(directory)
                  for name in names if name.endswith('.skin'))


class FigurePoseTestCase(ReadByHand, BuildDirTestCase):

    def figure(self, *turns, objects=()):
        self.read_by_hand(*objects)
        return self.turned(self.built(figures.ByHand()), *turns)

    def rest(self):
        return np.array(column(LEVELS)[0], dtype=float)

    def ring(self, points, level):
        """The four vertices of the column's ring at `level`."""
        at = 4 * LEVELS.index(level)
        return np.asarray(points)[at:at + 4]


class PoseTest(FigurePoseTestCase):

    def test_a_figure_at_rest_stands_as_its_file(self):
        figure = self.figure()

        np.testing.assert_allclose(figure.trunk.mesh.vertices, self.rest(),
                                   atol=1e-5)
        self.assertTrue(figure.trunk.mesh.is_watertight)
        self.assertGreater(figure.trunk.mesh.volume, 0)

    def test_a_turned_bone_carries_the_bones_attached_to_it(self):
        figure = self.figure(('upper', 90, (1, 0, 0)))

        moved = about(HEADS['upper'], turn(90, (1, 0, 0)))
        np.testing.assert_allclose(figure.trunk.mesh.vertices,
                                   moved(self.rest()), atol=1e-5)

    def test_each_bone_turns_about_its_own_carried_head(self):
        """Bone after bone: the hand's own turn is made at rest, then
        carried by the lower bone's, then by the upper's."""
        turns = {'upper': (30, (1, 0, 0)), 'lower': (-50, (0, 1, 0)),
                 'hand': (70, (0.6, 0.0, 0.8))}
        figure = self.figure(*((name, *one) for name, one in turns.items()))
        own = {name: about(HEADS[name], turn(*one))
               for name, one in turns.items()}
        carried = {'upper': own['upper'],
                   'lower': lambda p: own['upper'](own['lower'](p)),
                   'hand': lambda p: own['upper'](own['lower'](
                       own['hand'](p)))}
        carried['stub'] = carried['hand']
        rest = self.rest()
        expected = np.vstack([
            sum(weight * carried[name](rest[4 * k:4 * k + 4])
                for name, weight in share.items())
            for k, share in enumerate(SHARES)])

        np.testing.assert_allclose(figure.trunk.mesh.vertices, expected,
                                   atol=1e-5)

    def test_all_four_bones_of_a_vertex_move_it(self):
        """The top ring shared by the four bones, each turned: every share
        counts, the smallest too."""
        share = {'upper': 0.4, 'lower': 0.3, 'hand': 0.2, 'stub': 0.1}
        vertices, triangles = column(LEVELS)
        self.read_by_hand(hung('Trunk', vertices, triangles, [
            one for one in (*SHARES[:-1], share) for _ in range(4)]))

        class Alone(figures.TurningFigure):
            trunk = figures.Trunk()

            upper, lower = Bone('upper'), Bone('lower')
            hand, stub = Bone('hand'), Bone('stub')

        turns = {'upper': (30, (1, 0, 0)), 'lower': (-50, (0, 1, 0)),
                 'hand': (70, (0, 0, 1)), 'stub': (90, (1, 0, 0))}
        figure = self.turned(self.built(Alone()), *(
            (name, *one) for name, one in turns.items()))
        carried, moved = self.ring(self.rest(), 120), {}
        for name in share:
            points = carried
            for one in reversed(list(share)[:list(share).index(name) + 1]):
                points = about(HEADS[one], turn(*turns[one]))(points)
            moved[name] = points

        np.testing.assert_allclose(
            self.ring(figure.trunk.mesh.vertices, 120),
            sum(share[name] * moved[name] for name in share), atol=1e-5)

    def test_two_turns_of_one_bone_are_a_parts_two_turns(self):
        """A part standing at the head, given the same two calls."""
        turns = ((30, (1, 0, 0)), (40, (0, 0, 1)))
        figure = self.figure(*(('lower', *one) for one in turns))

        class Beside(AssemblyNode):
            part = figures.Trunk()

            def simulate(self):
                for angle, axis in turns:
                    self.part.rotate(angle, axis)

        beside = Beside()
        beside.render()
        placed = np.eye(4)
        for operation in beside.part.operations:
            placed = operation.matrix() @ placed
        moved = about(HEADS['lower'], placed[:3, :3])

        np.testing.assert_allclose(
            self.ring(figure.trunk.mesh.vertices, 60),
            moved(self.ring(self.rest(), 60)), atol=1e-5)
        other = about(HEADS['lower'], turn(*turns[0]) @ turn(*turns[1]))
        self.assertGreater(np.abs(
            self.ring(figure.trunk.mesh.vertices, 60)
            - other(self.ring(self.rest(), 60))).max(), 1)

    def test_a_turn_not_stated_again_is_gone(self):
        figure = self.figure(('upper', 90, (1, 0, 0)))

        self.turned(figure)

        np.testing.assert_allclose(figure.trunk.mesh.vertices, self.rest(),
                                   atol=1e-5)
        self.assertEqual(figure.upper.operations, [])

    def test_the_part_is_placed_after_it_is_bent(self):
        class Placed(figures.ByHand):
            def render(self):
                self.sleeve.translate((0, 0, 3))

            def simulate(self):
                super().simulate()
                self.trunk.rotate(90, (0, 0, 1))

        class Machine(AssemblyNode):
            worker = Placed()

            def render(self):
                self.worker.rotate(90, (1, 0, 0)).translate((500, 0, 0))

        self.read_by_hand()
        machine = self.built(Machine())
        worker = self.turned(machine.worker, ('upper', 45, (0, 1, 0)))

        bent = about(HEADS['upper'], turn(45, (0, 1, 0)))
        def world(points):
            return points @ turn(90, (1, 0, 0)).T + (500, 0, 0)
        np.testing.assert_allclose(
            worker.trunk.mesh.vertices,
            world(bent(self.rest()) @ turn(90, (0, 0, 1)).T), atol=1e-4)
        cloth = np.array(column((55, 85, 110), half=12.0)[0], dtype=float)
        np.testing.assert_allclose(worker.sleeve.mesh.vertices,
                                   world(bent(cloth) + (0, 0, 3)), atol=1e-4)

    def test_units_scale_and_a_mirrored_placement(self):
        """Metres, a mirrored and stretched object, an armature that stands
        elsewhere: heads and vertices each by their own matrix."""
        mirrored = [-0.001, 0, 0, 0.002, 0, 0.002, 0, 0,
                    0, 0, 0.001, 0, 0, 0, 0, 1]
        standing = [0, -0.002, 0, 0.01, 0.002, 0, 0, 0,
                    0, 0, 0.002, 0.03, 0, 0, 0, 1]
        objects = (trunk(matrix=mirrored, armature_matrix=standing),)
        self.read_by_hand(*objects, scale_length=1.0)

        class Alone(figures.TurningFigure):
            trunk = figures.Trunk()

        figure = self.built(Alone())
        rest = self.rest() * (-1, 2, 1) + (2, 0, 0)
        found = decoded(*skins(self.directory.name))

        np.testing.assert_allclose(figure.trunk.mesh.vertices, rest,
                                   atol=1e-5)
        self.assertGreater(figure.trunk.mesh.volume, 0)
        np.testing.assert_allclose(
            [one['head'] for one in found['header']['bones']],
            [(-2 * y + 10, 2 * x, 2 * z + 30) for x, y, z in
             (HEADS[name] for name, _, _ in BONES)], atol=1e-5)
        corners = rest[found['corners']]
        faces = found['triangles'].astype(int)
        across = np.cross(corners[faces[:, 1]] - corners[faces[:, 0]],
                          corners[faces[:, 2]] - corners[faces[:, 0]])
        across /= np.linalg.norm(across, axis=1)[:, None]
        for k in range(3):
            np.testing.assert_allclose(found['normals'][faces[:, k]], across,
                                       atol=1e-6)

    def test_a_normal_turns_by_the_inverse_transpose(self):
        """A slanted direction under a stretch: carried by the matrix it
        would lean the wrong way."""
        slant = np.array([1.0, 0.0, 1.0]) / np.sqrt(2)
        vertices, triangles = column(LEVELS)
        self.read_by_hand(hung(
            'Trunk', vertices, triangles,
            [share for share in SHARES for _ in range(4)],
            normals=np.tile(slant, (3 * len(triangles), 1)),
            matrix=[4, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]))

        class Alone(figures.TurningFigure):
            trunk = figures.Trunk()

        self.built(Alone())
        found = decoded(*skins(self.directory.name))

        self.assertEqual(found['header']['corners'],
                         found['header']['vertices'])
        np.testing.assert_allclose(
            found['normals'],
            np.tile(np.array([0.25, 0, 1]) / np.hypot(0.25, 1),
                    (len(found['normals']), 1)), atol=1e-6)


class SkinFileTest(FigurePoseTestCase):
    """The bytes of the design's Decision 9, read by a reader written from
    its table."""

    def test_every_field_is_where_the_table_says(self):
        """A flat column: each vertex stands on two of its sides, and the
        eight of the first and last rings on an end too."""
        self.figure()
        body, = [path for path in skins(self.directory.name)
                 if decoded(path)['header']['object'] == 'Trunk']
        found = decoded(body)
        header = found['header']

        self.assertEqual((found['mark'], found['format'], found['rest']),
                         (b'MSKN', 1, b''))
        self.assertEqual((12 + found['header_length']) % 4, 0)
        self.assertEqual(
            {key: header[key] for key in
             ('object', 'armature', 'open_edges', 'vertices', 'corners',
              'triangles')},
            {'object': 'Trunk', 'armature': 'Skeleton', 'open_edges': 0,
             'vertices': 28, 'corners': 28 * 2 + 4 + 4,
             'triangles': 52})
        self.assertEqual(header['bones'], [
            {'name': 'upper', 'head': [0.0, 0.0, 0.0]},
            {'name': 'lower', 'head': [0.0, 0.0, 40.0], 'parent': 0},
            {'name': 'hand', 'head': [5.0, 0.0, 85.0], 'parent': 1},
            {'name': 'stub', 'head': [5.0, 0.0, 120.0], 'parent': 2}])
        np.testing.assert_array_equal(found['vertices'], self.rest())
        self.assertEqual(found['bones'][8].tolist(), [0, 1, 0, 0])
        self.assertEqual(found['weights'][8].tolist(), [0.5, 0.5, 0, 0])
        np.testing.assert_allclose(found['weights'].sum(axis=1), 1,
                                   atol=1e-6)
        np.testing.assert_allclose(
            np.linalg.norm(found['normals'], axis=1), 1, atol=1e-6)
        points = found['vertices'][found['corners']]
        faces = points[found['triangles']]
        across = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
        across /= np.linalg.norm(across, axis=1)[:, None]
        np.testing.assert_allclose(
            found['normals'][found['triangles'][:, 0]], across, atol=1e-6)

    def test_the_four_largest_weights_share_one(self):
        five = [bone(f'b{k}', None, (0, 0, 0)) for k in range(5)]
        weights = [{'b0': 0.1, 'b1': 0.4, 'b2': 0.3, 'b3': 0.9, 'b4': 0.4}
                   for _ in range(len(column(LEVELS)[0]))]
        weights[0] = {'b2': 0.2, 'b4': 0.0}
        self.read_by_hand(hung('Trunk', *column(LEVELS), weights,
                               bones=five))

        class Alone(FigureNode):
            trunk = figures.Trunk()

        self.built(Alone())
        found = decoded(*skins(self.directory.name))

        self.assertEqual(found['bones'][1].tolist(), [3, 1, 4, 2])
        np.testing.assert_allclose(found['weights'][1],
                                   [0.45, 0.2, 0.2, 0.15], atol=1e-6)
        self.assertEqual(found['bones'][0].tolist(), [2, 0, 0, 0])
        self.assertEqual(found['weights'][0].tolist(), [1, 0, 0, 0])

    def test_bones_come_after_the_bone_they_are_attached_to(self):
        shuffled = [bone(*BONES[k]) for k in (3, 2, 0, 1)]
        self.read_by_hand(trunk(bones=shuffled), sleeve(bones=shuffled))
        figure = self.turned(self.built(figures.ByHand()),
                             ('lower', 90, (1, 0, 0)))

        header = decoded(skins(self.directory.name)[0])['header']
        names = [one['name'] for one in header['bones']]
        for k, one in enumerate(header['bones']):
            self.assertLess(one.get('parent', -1), k)
        self.assertEqual(
            {one['name']: names[one['parent']] for one in header['bones']
             if 'parent' in one},
            {'lower': 'upper', 'hand': 'lower', 'stub': 'hand'})
        np.testing.assert_allclose(
            self.ring(figure.trunk.mesh.vertices, 100),
            about(HEADS['lower'], turn(90, (1, 0, 0)))(
                self.ring(self.rest(), 100)), atol=1e-5)

    def test_vertices_that_stand_together_and_move_together_are_one(self):
        """A rigid part whose halves meet unwelded is admitted as closed; so
        is a figure's part, and its hand is closed too."""
        vertices, triangles = column(LEVELS)
        weights = [dict(share) for share in SHARES for _ in range(4)]
        split = len(vertices)
        apart = [(tuple(k + split for k in face) if min(face) >= 12 else face)
                 for face in triangles]
        self.read_by_hand(hung('Trunk', vertices * 2, apart, weights * 2),
                          sleeve())

        figure = self.built(figures.ByHand())
        found = [decoded(path) for path in skins(self.directory.name)]
        body, = [one for one in found if one['header']['object'] == 'Trunk']

        self.assertEqual(body['header']['open_edges'], 0)
        self.assertTrue(figure.trunk.mesh.is_watertight)
        self.assertTrue(figure.lower.mesh.is_watertight)


class BoneMeshTest(FigurePoseTestCase):

    def test_a_hand_is_measured_where_it_is(self):
        figure = self.figure(('upper', 90, (1, 0, 0)))
        figure.translate((0, 0, 1000))

        hand = figure.hand.mesh

        self.assertTrue(hand.is_watertight)
        self.assertGreater(hand.volume, 0)
        moved = about(HEADS['upper'], turn(90, (1, 0, 0)))
        low, high = hand.bounds
        corners = moved(np.array([[-12, -12, 85], [12, 12, 120]]))
        np.testing.assert_allclose(low, corners.min(axis=0) + (0, 0, 1000),
                                   atol=1e-4)
        np.testing.assert_allclose(high, corners.max(axis=0) + (0, 0, 1000),
                                   atol=1e-4)

    def test_the_pieces_share_nothing_and_hold_everything(self):
        figure = self.figure(('lower', 40, (0, 1, 0)))
        body = np.vstack([part.mesh.triangles
                          for part in (figure.trunk, figure.sleeve)])

        def keys(triangles):
            return [tuple(sorted(map(tuple, np.round(one, 4).tolist())))
                    for one in triangles]

        whole = keys(body)
        self.assertEqual(len(set(whole)), len(whole))
        held = []
        for name in ('upper', 'lower', 'hand'):
            piece = getattr(figure, name).mesh
            self.assertTrue(piece.is_watertight, name)
            self.assertTrue(piece.is_winding_consistent, name)
            held += [key for key in keys(piece.triangles) if key in
                     set(whole)]
        self.assertEqual(sorted(held), sorted(whole))

    def test_a_tie_goes_to_the_earlier_bone(self):
        """The rings 20 to 40 and 40 to 60: a triangle whose three weights
        come to one and a half on each bone."""
        even = [{'upper': 0.5, 'lower': 0.5} for _ in range(28)]
        even[0] = {'upper': 0.1, 'lower': 0.9}
        even[1] = {'upper': 0.9, 'lower': 0.1}
        self.read_by_hand(hung('Trunk', *column(LEVELS), even), sleeve())

        class Alone(FigureNode):
            trunk = figures.Trunk()
            upper = Bone('upper')
            lower = Bone('lower')

        alone = self.built(Alone())
        whole = column(LEVELS)[1]
        # Of the triangles, the ones that hold the vertex 0 and not the
        # vertex 1 lean to `lower`; every other is even or leans to `upper`.
        leaning = [face for face in whole if 0 in face and 1 not in face]
        self.assertGreater(len(leaning), 0)

        rests = {tuple(point) for point in np.round(
            alone.trunk.mesh.vertices, 4).tolist()}

        def own(piece):
            return [face for face in np.round(piece.triangles, 4).tolist()
                    if all(tuple(point) in rests for point in face)]

        self.assertEqual(len(own(alone.lower.mesh)), len(leaning))
        self.assertEqual(len(own(alone.upper.mesh)),
                         len(whole) - len(leaning))

    def test_a_bone_with_no_surface_is_refused(self):
        figure = self.figure()

        with self.assertRaisesRegex(ValueError,
                                    "ByHand.*'stub'.*no triangle"):
            figure.stub.mesh

    def test_an_omitted_part_is_not_in_the_piece(self):
        class Bare(figures.ByHand):
            def render(self):
                self.sleeve.omit()

        self.read_by_hand()
        bare = self.built(Bare())
        dressed = self.built(figures.ByHand())

        self.assertAlmostEqual(np.ptp(bare.hand.mesh.vertices[:, 0]), 20,
                               places=4)
        self.assertAlmostEqual(np.ptp(dressed.hand.mesh.vertices[:, 0]), 24,
                               places=4)

    def test_a_piece_that_does_not_close_is_refused_by_its_part(self):
        """Two triangles over each other: an edge of four faces."""
        vertices, triangles = column(LEVELS)
        self.read_by_hand(hung(
            'Trunk', vertices, triangles + [triangles[0], triangles[0]],
            [share for share in SHARES for _ in range(4)]))

        class Folded(BlenderNode):
            blend_source = 'placeholder.blend'
            blend_object = 'Trunk'
            require_watertight = False

        Folded.__module__ = figures.__name__

        class Alone(FigureNode):
            trunk = Folded()
            upper = Bone('upper')

        figure = self.built(Alone())

        with self.assertRaisesRegex(ValueError, "'upper'.*trunk.*close"):
            figure.upper.mesh

    def test_twenty_bones_cost_one_bending(self):
        figure = self.figure(('upper', 10, (1, 0, 0)))

        with patch.object(figure_module, '_bent',
                          wraps=figure_module._bent) as bent:
            for _ in range(20):
                figure.hand.mesh
                figure.lower.mesh
                figure.trunk.mesh
            self.assertEqual(bent.call_count, 2)
            self.turned(figure, ('upper', 10, (1, 0, 0)))
            figure.hand.mesh
            self.assertEqual(bent.call_count, 2)
            self.turned(figure, ('upper', 11, (1, 0, 0)))
            figure.hand.mesh
            self.assertEqual(bent.call_count, 4)

    def test_the_caller_may_change_a_mesh(self):
        figure = self.figure()
        for take in (lambda: figure.hand.mesh, lambda: figure.trunk.mesh):
            first = take()
            expected = first.vertices.copy()
            first.apply_scale(3)
            np.testing.assert_allclose(take().vertices, expected)


class AgreementTest(FigurePoseTestCase):
    """What the parts of one figure must agree on, judged when the file has
    been read."""

    def refusal(self, *objects, Figure=figures.ByHand):
        self.read_by_hand(*objects)
        with self.assertRaises(ValueError) as raised:
            Figure().build_stls()
        return str(raised.exception)

    def test_a_misspelt_bone_lists_the_ones_there_are(self):
        class Misspelt(FigureNode):
            trunk = figures.Trunk()
            elbow = Bone('Lower')

        message = self.refusal(Figure=Misspelt)

        for word in ('Misspelt', 'elbow', "'Lower'", "'Skeleton'",
                     "'upper'", "'lower'", "'hand'", "'stub'"):
            self.assertIn(word, message)
        self.assertEqual(skins(self.directory.name), [])

    def test_two_armatures_are_refused(self):
        message = self.refusal(trunk(), sleeve(armature='Other'))

        for word in ('ByHand', 'trunk', 'sleeve', "'Skeleton'", "'Other'"):
            self.assertIn(word, message)

    def test_vertices_no_bone_moves_are_counted(self):
        vertices, triangles = column(LEVELS)
        weights = [dict(share) for share in SHARES for _ in range(4)]
        for k in range(8):
            weights[k] = {'upper': 0.0} if k % 2 else {}
        message = self.refusal(hung('Trunk', vertices, triangles, weights),
                               sleeve())

        for word in ('trunk', "'Trunk'", '8 vertices'):
            self.assertIn(word, message)
        self.assertEqual(skins(self.directory.name), [])

    def test_a_wrong_name_is_refused_at_a_mesh_too(self):
        self.figure()

        class Late(figures.ByHand):
            elbow = Bone('elbow')

        late = Late()
        late.render()

        with self.assertRaisesRegex(ValueError, "elbow.*'elbow'"):
            late.elbow.mesh
