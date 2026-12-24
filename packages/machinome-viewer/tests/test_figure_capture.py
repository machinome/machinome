# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A still of a machine with a figure carries the files the figure bends.

OpenSpec `draw-a-figure`, design Decision 8. The figure is made of the
framework's own figure and leaf bases, its part's file put in the build by
the test, so nothing here needs Blender. The picture is drawn in Chromium:
one post, whose upper half a bone lays over, seen from the front.
"""

import importlib
import importlib.util
import io
import json
import math
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from machinome.core.builder import get_build_dir
from machinome.core.serializer import serialize_node
from machinome.node.figure import skin_file
from machinome.viewer import ViewerError
from machinome.viewer.web.capture import Capture, mount_options
from tests.support import needs_bundle, needs_pil, needs_playwright

try:
    from PIL import Image
except ImportError:  # pragma: no cover - guarded by needs_pil
    Image = None

# The module, not the package's operation of the same name (`viewer-seam`).
stage_module = importlib.import_module('machinome.viewer.web.stage')


def post():
    """The bytes of a square post 20 wide and 200 high, flat, its rings at
    0, 100 and 200: `low` holds the lower two and `high` the upper."""
    rings = (0, 100, 200)
    vertices = [(x, y, z) for z in rings for x, y in ((-10, -10), (10, -10), (10, 10), (-10, 10))]
    faces, normals = [], []
    for ring in (0, 1):
        for k, normal in enumerate(((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))):
            a, b = 4 * ring + k, 4 * ring + (k + 1) % 4
            faces += [(a, b, b + 4), (a, b + 4, a + 4)]
            normals += [normal] * 2
    faces += [(2, 1, 0), (3, 2, 0), (8, 9, 10), (8, 10, 11)]
    normals += [(0, 0, -1)] * 2 + [(0, 0, 1)] * 2
    corners = [vertex for face in faces for vertex in face]
    header = json.dumps({
        'object': 'Post', 'armature': 'Skeleton', 'open_edges': 0,
        'bones': [{'name': 'low', 'head': [0, 0, 0]},
                  {'name': 'high', 'head': [0, 0, 100], 'parent': 0}],
        'vertices': len(vertices), 'corners': len(corners), 'triangles': len(faces)}).encode()
    header += b' ' * (-len(header) % 4)
    flat = [value for vertex in vertices for value in vertex]
    return b''.join((
        b'MSKN', struct.pack('<II', 1, len(header)), header,
        struct.pack(f'<{len(flat)}f', *flat),
        *(struct.pack('<4H', int(z > 100), 0, 0, 0) for _, _, z in vertices),
        struct.pack('<4f', 1, 0, 0, 0) * len(vertices),
        struct.pack(f'<{len(corners)}I', *corners),
        *(struct.pack('<3f', *normal) * 3 for normal in normals),
        struct.pack(f'<{len(corners)}I', *range(len(corners)))))


#: The project the still is of: two figures over the post's one file, each
#: with its upper half laid over toward the right.
SCENE = '''
from machinome.node.assembly import AssemblyNode
from machinome.node.figure import Figure, FigureBone, holds
from machinome.node.leaf import LeafNode


class Post(LeafNode):
    pass


class Body(Figure):
    post = Post()
    high = FigureBone('high')

    def simulate(self):
        self.high.rotate(90, (0, 1, 0))


holds(Body, Post, lambda part: 'Post')


class Scene(AssemblyNode):
    first = Body()
    second = Body()

    def render(self):
        self.second.translate((300, 0, 0))
'''


class FigureStagingTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='viewer-figure-stage-')
        self.addCleanup(temporary.cleanup)
        project = Path(os.path.realpath(temporary.name))
        (project / 'pyproject.toml').write_text('[tool.machinome]\n')
        module = project / 'scene_of_figures.py'
        module.write_text(SCENE)
        spec = importlib.util.spec_from_file_location(module.stem, module)
        loaded = sys.modules[module.stem] = importlib.util.module_from_spec(spec)
        self.addCleanup(sys.modules.pop, module.stem)
        spec.loader.exec_module(loaded)
        self.build = get_build_dir(str(module))
        self.scene = loaded.Scene()
        # Walked once, without a file, so each part knows its figure.
        serialize_node(self.scene, str)
        self.source = Path(skin_file(self.scene.first.post))
        self.source.write_bytes(post())

    def staged(self):
        staging = stage_module.stage(self.scene, self.build)
        self.addCleanup(stage_module.remove_stage, staging)
        return Path(staging)

    def test_the_files_a_figure_bends_are_staged_beside_the_document(self):
        staging = self.staged()
        document = json.loads((staging / 'viewer.json').read_text())
        named = {part['skin']['model'] for figure in document['root']['children']
                 for part in figure['children']}
        self.assertEqual(named, {self.source.name})
        self.assertEqual((staging / self.source.name).read_bytes(), self.source.read_bytes())
        self.assertEqual(sorted(one.name for one in staging.iterdir()),
                         sorted([self.source.name, 'viewer.json']))
        self.assertEqual(document['pieces'], [])

    def test_a_file_that_is_missing_is_refused_by_its_name(self):
        """The file swept away between the document and its copy."""
        isfile = os.path.isfile
        with patch.object(stage_module.os.path, 'isfile',
                          lambda path: path != str(self.source) and isfile(path)):
            with self.assertRaisesRegex(ViewerError, f'Figure artifact is missing: {self.source.name}'):
                stage_module.stage(self.scene, self.build)

    @needs_bundle
    @needs_playwright
    @needs_pil
    def test_the_still_shows_the_figure_as_the_node_poses_it(self):
        """Each post stands 100 high and lies 100 to the right of its
        joint; where the upper half was at rest there is nothing."""
        staging = self.staged()
        output = staging.parent / 'still.png'
        Capture(str(staging)).render(str(output), (600, 300), mount_options(
            view=((200, -1200, 80), (200, 0, 80)), up=(0, 0, 1), fov=22.5))
        picture = Image.open(io.BytesIO(output.read_bytes())).convert('RGBA')
        keep = os.environ.get('MACHINOME_FIGURE_PICTURES')
        if keep:
            picture.save(Path(keep) / 'the-still.png')
        # Pixels a millimetre at the posts' front, 10 before the target.
        scale = 150 / (1190 * math.tan(math.radians(22.5 / 2)))

        def drawn(x, z):
            return picture.getpixel((round(300 + (x - 200) * scale), round(150 - (z - 80) * scale)))[3] > 0
        for foot in (0, 300):
            self.assertTrue(drawn(foot, 50), 'the lower half')
            self.assertTrue(drawn(foot + 85, 100), 'the upper half, laid over')
            self.assertFalse(drawn(foot, 170), 'the upper half at rest')


if __name__ == '__main__':
    unittest.main()
