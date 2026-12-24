# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""What the tests of figures share (OpenSpec change
`pose-a-figure-by-its-bones`): a reading of `placeholder.blend` made by hand,
in the form the Blender node keeps one, so a figure is built, posed and
published with no Blender; and a reader of the `.skin` file written from the
table of the design's Decision 9 alone, so a test never reads the file with
the code that wrote it."""

import json
import struct
from unittest.mock import patch

import numpy as np

from machinome.node.blender import BlenderNode

IDENTITY = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]

#: The skeleton by hand: `upper` at the origin, `lower` 40 above it, `hand`
#: on `lower` and not touching it, `stub` on `hand`, which moves no vertex
#: the most.
BONES = (('upper', None, (0.0, 0.0, 0.0)),
         ('lower', 'upper', (0.0, 0.0, 40.0)),
         ('hand', 'lower', (5.0, 0.0, 85.0)),
         ('stub', 'hand', (5.0, 0.0, 120.0)))


def bone(name, parent, head, **settings):
    return {'name': name, 'parent': parent, 'head': list(head),
            'deform': True, 'segments': 1, 'envelope_multiply': False,
            **settings}


def armature_modifier(on='Skeleton', **settings):
    return {'name': 'Armature', 'type': 'ARMATURE', 'viewport': True,
            'armature': on, 'preserve_volume': False,
            'multi_modifier': False, 'vertex_group': '',
            'vertex_groups': True, **settings}


def column(levels, half=10.0):
    """A closed square column: a ring of four vertices at each of `levels`,
    every face outwards."""
    vertices = [(x, y, z) for z in levels
                for x, y in ((-half, -half), (half, -half), (half, half),
                             (-half, half))]
    triangles = []
    for ring in range(len(levels) - 1):
        for k in range(4):
            a, b = 4 * ring + k, 4 * ring + (k + 1) % 4
            triangles += [(a, b, b + 4), (a, b + 4, a + 4)]
    top = 4 * (len(levels) - 1)
    triangles += [(2, 1, 0), (3, 2, 0),
                  (top, top + 1, top + 2), (top, top + 2, top + 3)]
    return vertices, triangles


def facets(vertices, triangles):
    """One direction a triangle, given to its three corners: flat."""
    points = np.asarray(vertices, dtype=float)[np.asarray(triangles)]
    across = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    across /= np.linalg.norm(across, axis=1)[:, None]
    return np.repeat(across, 3, axis=0)


def hung(name, vertices, triangles, weights, *, bones=BONES,
         armature='Skeleton', modifiers=None, normals=None,
         matrix=IDENTITY, armature_matrix=IDENTITY):
    """One object by hand: (the first reading's entry, the second's).
    `weights` is each vertex's weights by group."""
    vertices = np.asarray(vertices, dtype='<f4').reshape(-1, 3)
    triangles = np.asarray(triangles, dtype='<i4').reshape(-1, 3)
    groups = sorted({group for one in weights for group in one})
    if normals is None:
        normals = facets(vertices, triangles)
    first = ({'name': name, 'evaluated': True, 'matrix': matrix,
              'vertices': len(vertices), 'triangles': len(triangles),
              'materials': []}, vertices, triangles)
    second = {
        'matrix': matrix, 'armature': armature,
        'armature_matrix': armature_matrix,
        'bones': [bone(*one) if isinstance(one, tuple) else one
                  for one in bones],
        'groups': groups,
        'modifiers': ([armature_modifier(armature)] if modifiers is None
                      else modifiers),
        'vertices': vertices, 'triangles': triangles,
        'normals': np.asarray(normals, dtype='<f4').reshape(-1, 3, 3),
        'counts': np.array([len(one) for one in weights], dtype='<i4'),
        'indices': np.array([groups.index(group) for one in weights
                             for group in one], dtype='<i4'),
        'weights': np.array([weight for one in weights
                             for weight in one.values()], dtype='<f4')}
    return name, first, second


#: The column's rings, and what moves each: the rings at 40 and 85 are
#: shared by the bones that meet there.
LEVELS = (0, 20, 40, 60, 85, 100, 120)
SHARES = ({'upper': 1.0}, {'upper': 1.0}, {'upper': 0.5, 'lower': 0.5},
          {'lower': 1.0}, {'lower': 0.5, 'hand': 0.5}, {'hand': 1.0},
          {'hand': 0.75, 'stub': 0.25})


def trunk(**settings):
    vertices, triangles = column(LEVELS)
    return hung('Trunk', vertices, triangles,
                [share for share in SHARES for _ in range(4)], **settings)


def sleeve(**settings):
    vertices, triangles = column((55, 85, 110), half=12.0)
    return hung('Sleeve', vertices, triangles,
                [share for share in ({'lower': 1.0},
                                     {'lower': 0.5, 'hand': 0.5},
                                     {'hand': 1.0}) for _ in range(4)],
                **settings)


def reading(*objects, scale_length=0.001):
    """The reading of a file holding `objects`, as the node keeps one."""
    return {
        'facts': {
            'blender': '4.0.2', 'unit_system': 'METRIC',
            'scale_length': scale_length, 'python_not_run': False,
            'python_report': '',
            'inventory': [{'name': name, 'type': 'MESH', 'renders': True,
                           'modifiers': [], 'bounds': None}
                          for name, _, _ in objects],
            'materials': {}, 'principled': {'inputs': []}},
        'objects': {name: first for name, first, _ in objects},
        'unread': [],
        'at_rest': {name: second for name, _, second in objects
                    if second is not None}}


class ReadByHand:
    """For a test case: the reading Blender would have made, given by hand,
    and how many times it was asked for."""

    def read_by_hand(self, *objects, **facts):
        made = reading(*(objects or (trunk(), sleeve())), **facts)
        self.runs = []

        def read(node, wanted):
            self.runs.append(wanted)
            return made

        standing = patch.object(BlenderNode, '_read', read)
        standing.start()
        self.addCleanup(standing.stop)
        return made

    def built(self, node):
        """`node` prepared as a build prepares it."""
        node.build_stls()
        return node

    def turned(self, figure, *turns):
        """`figure` standing with `turns`, each `(attribute, angle,
        axis)`."""
        figure._turns = turns
        figure.render()
        return figure


def decoded(path):
    """A `.skin` file read by the table of the design's Decision 9: its
    header and its arrays by name, and the bytes left after them."""
    with open(path, 'rb') as stream:
        content = stream.read()
    mark, version, length = struct.unpack_from('<4sII', content, 0)
    header = json.loads(content[12:12 + length].decode('utf-8'))
    at = 12 + length
    found = {'mark': mark, 'format': version, 'header_length': length,
             'header': header}
    for name, rows, columns, kind in (
            ('vertices', header['vertices'], 3, '<f4'),
            ('bones', header['vertices'], 4, '<u2'),
            ('weights', header['vertices'], 4, '<f4'),
            ('corners', header['corners'], 1, '<u4'),
            ('normals', header['corners'], 3, '<f4'),
            ('triangles', header['triangles'], 3, '<u4')):
        found[name] = np.frombuffer(content, kind, rows * columns,
                                    at).reshape(rows, columns)
        at += found[name].nbytes
    found['corners'] = found['corners'].reshape(-1)
    found['rest'] = content[at:]
    return found
